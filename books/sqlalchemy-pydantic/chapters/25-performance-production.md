# Rendimiento y producción

En desarrollo, la capa de datos casi nunca da problemas: una base de datos pequeña, un solo usuario y consultas de un milisegundo. Los problemas llegan en producción, casi siempre con la misma cara: la API "va lenta a ratos", el pool se agota en hora punta o una consulta inocente tarda diez segundos cuando la tabla crece. Para entonces leer el código sirve de poco: hay que **medir** qué SQL se lanza, cuánto tarda, cuánto se retiene cada conexión y qué plan elige la base de datos.

La metodología general de medir está en el capítulo 22 de *Python por dentro*, y la observabilidad de una API (OpenTelemetry, percentiles, spans por consulta), en el capítulo 27 de *FastAPI por dentro*. Aquí se baja una capa: el logging del motor, los eventos para medir, la caché de compilación vista desde producción, el tamaño del pool, los *statement timeouts* y el plan de ejecución pedido desde Python.

## Ver el SQL: `echo` y el logging

`create_engine(..., echo=True)` imprime el SQL, pero en producción no quieres `echo` y sí poder activar lo mismo sin tocar código. SQLAlchemy usa `logging` con loggers por componente: `sqlalchemy.engine.Engine` (el SQL en `INFO`, las filas en `DEBUG`) y `sqlalchemy.pool` (préstamos de conexiones, lo que activa `echo_pool=True`).

`echo=True` es solo un atajo. En `sqlalchemy/log.py`, `InstanceLogger` sube el nivel de ese motor a `INFO` (o `DEBUG` con `echo="debug"`) y, **si el logger no tiene manejadores**, le añade uno que escribe en `sys.stdout` (`_add_default_handler`). De ahí una trampa conocida: si tu aplicación ya configura el logging raíz, cada línea sale dos veces, por el manejador de `echo` y por propagación al raíz. Con un manejador propio se ve lo que escribe el motor:

```python
import logging

from sqlalchemy import ForeignKey, String, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Cliente(Base):
    __tablename__ = "clientes"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(200), unique=True)
    pedidos: Mapped[list["Pedido"]] = relationship(back_populates="cliente")


class Pedido(Base):
    __tablename__ = "pedidos"
    id: Mapped[int] = mapped_column(primary_key=True)
    cliente_id: Mapped[int] = mapped_column(ForeignKey("clientes.id"))
    total: Mapped[int]
    cliente: Mapped[Cliente] = relationship(back_populates="pedidos")


class Recolector(logging.Handler):
    def __init__(self):
        super().__init__()
        self.lineas = []

    def emit(self, record):
        self.lineas.append(record.getMessage())


recolector = Recolector()
log_sql = logging.getLogger("sqlalchemy.engine")
log_sql.addHandler(recolector)
log_sql.setLevel(logging.INFO)

motor = create_engine("sqlite://")
Base.metadata.create_all(motor)
recolector.lineas.clear()
with Session(motor) as sesion:
    sesion.scalars(select(Cliente).where(Cliente.id == 1)).all()
    sesion.scalars(select(Cliente).where(Cliente.id == 2)).all()

print(recolector.lineas[0])  # => BEGIN (implicit)
print(recolector.lineas[1].splitlines()[-1])  # => WHERE clientes.id = ?
print(recolector.lineas[2].startswith("[generated in"), recolector.lineas[2].endswith("(1,)"))  # => True True
print(recolector.lineas[4].startswith("[cached since"), recolector.lineas[4].endswith("(2,)"))  # => True True

log_sql.removeHandler(recolector)
log_sql.setLevel(logging.WARNING)
```

Cada sentencia produce dos líneas: el SQL y, entre corchetes, el estado de la caché de compilación (capítulo 12) seguido de los parámetros. Dos opciones de `create_engine` que sí van a producción: `hide_parameters=True`, que quita los parámetros del log **y de los mensajes de excepción** (para no mandar emails ni tokens a tu agregador de errores), y `logging_name`, que da un logger propio a cada motor cuando hay varios.

## Medir con eventos

El log dice qué SQL se envía, no cuánto tarda ni a qué petición pertenece. Los eventos de Core `before_cursor_execute` y `after_cursor_execute` (capítulo 10) se disparan alrededor de `cursor.execute()` del driver y reciben el mismo **contexto de ejecución**, un objeto que vive lo que dura la sentencia y sirve para llevar datos de un evento a otro.

El capítulo 27 de *FastAPI por dentro* los usaba para abrir y cerrar spans. Aquí, un medidor propio que atribuye cada consulta a su petición. Los eventos son globales del motor, así que la atribución se hace con una `ContextVar` (capítulo 21 de *Python por dentro*): cada tarea de asyncio y cada hilo lanzado por AnyIO lleva su copia del contexto, y dos peticiones simultáneas no se mezclan.

```python
import time
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass

from sqlalchemy import event


@dataclass
class Consulta:
    sql: str
    segundos: float
    cache: str


consultas_actuales: ContextVar[list[Consulta] | None] = ContextVar("consultas_actuales", default=None)


@event.listens_for(motor, "before_cursor_execute")
def _empieza(conn, cursor, sql, parametros, contexto, executemany):
    contexto._medida_inicio = time.perf_counter()


@event.listens_for(motor, "after_cursor_execute")
def _termina(conn, cursor, sql, parametros, contexto, executemany):
    lista = consultas_actuales.get()
    if lista is not None:
        duracion = time.perf_counter() - contexto._medida_inicio
        lista.append(Consulta(sql, duracion, contexto.cache_hit.name))


@contextmanager
def medir():
    lista = []
    token = consultas_actuales.set(lista)
    try:
        yield lista
    finally:
        consultas_actuales.reset(token)


with Session(motor) as sesion:
    sesion.add_all([Cliente(email=f"c{i}@example.com", pedidos=[Pedido(total=10), Pedido(total=25)])
                    for i in range(3)])
    sesion.commit()

with Session(motor) as sesion, medir() as consultas:
    totales = {c.email: sum(p.total for p in c.pedidos) for c in sesion.scalars(select(Cliente))}

print(totales["c0@example.com"], len(consultas))  # => 35 4
print([c.cache for c in consultas])  # => ['CACHE_MISS', 'CACHE_MISS', 'CACHE_HIT', 'CACHE_HIT']
print(all(c.segundos > 0 for c in consultas))  # => True
```

Cuatro consultas: el `SELECT` de clientes y tres cargas perezosas, un N+1 de libro (capítulo 18). Fíjate en la caché: la primera carga perezosa se compila y las siguientes salen de la caché. Por eso un N+1 no se ve en un perfil de CPU de Python: compilar sale gratis tras la primera vez; lo que cuesta es el viaje a la base de datos multiplicado por N.

En una API, `medir()` va en un middleware o en una dependencia con `yield` que publica dos métricas por ruta: consultas por petición y tiempo en base de datos. Un N+1 aparece como una ruta con 50 consultas; una consulta sin índice, como una sola con mucho tiempo.

`contexto.cache_hit` contiene un miembro del enum `CacheStats` (`sqlalchemy/engine/interfaces.py`) y es lo que usa el propio motor para la etiqueta del log (`_get_cache_stats`, en `engine/default.py`). No es API documentada: úsalo para métricas, no para lógica.

Los eventos del motor ven SQL; no saben si una consulta es una carga perezosa. El evento de sesión `do_orm_execute` sí: recibe un `ORMExecuteState` con `is_select`, `is_relationship_load` o `lazy_loaded_from`. Escuchado en un `sessionmaker`, afecta solo a las sesiones de esa fábrica:

```python
from sqlalchemy.orm import sessionmaker

fabrica = sessionmaker(motor)
cargas_perezosas = []


@event.listens_for(fabrica, "do_orm_execute")
def _vigilar(estado):
    if estado.is_relationship_load and estado.lazy_loaded_from is not None:
        cargas_perezosas.append(type(estado.lazy_loaded_from.obj()).__name__)


with fabrica() as sesion:
    for cliente in sesion.scalars(select(Cliente)):
        cliente.pedidos  # noqa: B018 (acceso para disparar la carga)

print(cargas_perezosas)  # => ['Cliente', 'Cliente', 'Cliente']
```

Es la versión amable del `raiseload("*")` del capítulo 18: en lugar de romper código que ya está en producción, cuenta las cargas perezosas por ruta y por clase y te dice dónde falta un `selectinload`.

## La caché de compilación en producción

El capítulo 12 explicó el mecanismo: cada sentencia calcula una **clave de caché** con su estructura (sin los valores) y el motor guarda el SQL compilado para esa clave. En la 2.1 la clave se genera en Cython (entre 1,5 y 2,2 veces más rápido, según las notas de la versión). En producción importa otra cosa: saber cuándo la caché **no** funciona. Las etiquetas del log son el diagnóstico:

| Etiqueta | Significado |
|---|---|
| `[generated in 0.00012s]` | Estructura nueva: se compiló y se guardó. |
| `[cached since 35.2s ago]` | Salió de la caché; el número es la edad de la entrada. |
| `[no key 0.00003s]` | La sentencia no sabe generar su clave: DDL o elementos propios sin `inherit_cache`. |
| `[caching disabled 0.0001s]` | Caché apagada (`query_cache_size=0` u opción `compiled_cache=None`). |
| `[raw sql]` | `exec_driver_sql()`: no hay nada que compilar. |

Tras el calentamiento, casi todo debería ser `cached since`. Si ves `generated in` en peticiones que se repiten, algo fabrica sentencias distintas cada vez. Los dos culpables habituales ya los viste en el capítulo 12: valores pegados con f-strings en `text()`, que meten cada valor en la clave (y abren la puerta a la inyección), y construcciones propias con `@compiles` sin `inherit_cache = True`, que salen como `no key` y se compilan en cada ejecución. Con el medidor de la sección anterior los cuentas por ruta: `contexto.cache_hit` vale `CACHE_MISS` o `NO_CACHE_KEY` en lugar de `CACHE_HIT`. Y que los `SAWarning` lleguen a los logs, o conviértelos en errores en los tests (`-W error::sqlalchemy.exc.SAWarning`): el aviso `cprf` de una clase sin `inherit_cache` es tu única pista antes de producción.

Dos detalles que solo importan en producción. La caché es **por proceso**: tras un despliegue, cada worker calienta la suya, y las primeras peticiones de cada ruta pagan la compilación. Y es un LRU de `query_cache_size` entradas (500 por defecto, capítulo 12): si el log de `INFO` muestra a menudo `Compiled cache size pruning from ... items to ...`, o tienes de verdad cientos de sentencias distintas (posible con muchos filtros opcionales combinables) o, más probable, algo genera SQL dinámico.

## El pool frente a los workers

El capítulo 26 de *FastAPI por dentro* hizo la cuenta: réplicas × workers × (`pool_size` + `max_overflow`) conexiones posibles, frente a las 100 de PostgreSQL por defecto. El capítulo 11 de este libro explicó los parámetros de `QueuePool`. Falta la pregunta de diseño: **¿cuántas conexiones necesita un worker?**

Por la ley de Little, las conexiones ocupadas de media son las peticiones por segundo multiplicadas por el **tiempo que cada una retiene la conexión**: no lo que tarda la consulta, sino lo que pasa entre que la sesión toma la conexión del pool y la devuelve. Se mide con los eventos del pool `checkout` y `checkin`:

```python
from sqlalchemy import text
from sqlalchemy.pool import QueuePool

motor_pool = create_engine("sqlite://", poolclass=QueuePool, pool_size=2, max_overflow=0)
retenciones = []


@event.listens_for(motor_pool, "checkout")
def _prestada(dbapi_conexion, registro, proxy):
    registro.info["prestada_en"] = time.perf_counter()


@event.listens_for(motor_pool, "checkin")
def _devuelta(dbapi_conexion, registro):
    inicio = registro.info.pop("prestada_en", None)
    if inicio is not None:
        retenciones.append(time.perf_counter() - inicio)


def llamar_api_externa():
    time.sleep(0.05)  # una llamada HTTP a otro servicio


def endpoint_que_retiene():
    with Session(motor_pool) as sesion:
        sesion.execute(text("SELECT 1"))
        llamar_api_externa()  # con la conexión todavía prestada


def endpoint_que_libera():
    with Session(motor_pool) as sesion:
        sesion.execute(text("SELECT 1"))
    llamar_api_externa()  # la sesión ya devolvió la conexión


endpoint_que_retiene()
endpoint_que_libera()
print(retenciones[0] >= 0.05, retenciones[1] < 0.01)  # => True True


def conexiones_necesarias(peticiones_por_segundo, segundos_retenida):
    return peticiones_por_segundo * segundos_retenida


print(round(conexiones_necesarias(200, 0.05), 2), round(conexiones_necesarias(200, 0.002), 2))  # => 10.0 0.4
```

Mismo trabajo, pero la primera retiene la conexión 25 veces más: a 200 peticiones por segundo necesita 10 conexiones de media y la segunda menos de una. Antes de subir `pool_size`, busca **quién retiene**: casi siempre una llamada a otra API o un `await` lento con la sesión abierta. `registro.info` es un diccionario público que vive lo que la conexión DBAPI.

Reglas que salen de ahí:

- **El pool limita la concurrencia del worker**, tanto con los 40 hilos de los endpoints `def` como con corrutinas sin límite en un worker asíncrono (capítulo 23 de *FastAPI por dentro*). Publica `motor.pool.checkedout()` como métrica junto a la retención.
- **`pool_timeout` corto**: los 30 s por defecto superan el plazo de casi cualquier proxy. Unos pocos segundos hacen que falle rápido y con un error claro.
- **Margen en el servidor**: de las 100 conexiones, PostgreSQL 18 reserva 3 a superusuarios (`superuser_reserved_connections`, comprobado con `SHOW`); resta además migraciones, tareas programadas y tu `psql` de emergencia.
- **Con muchas réplicas, un *pooler***: PgBouncer en modo transacción reparte pocas conexiones reales entre muchos clientes, y la aplicación usa `NullPool` o un pool pequeño. El precio: lo que vive en la sesión de PostgreSQL (`SET` sin `LOCAL`, bloqueos *advisory*, `LISTEN` y, según versiones, las sentencias preparadas) deja de ser fiable.

## *Statement timeout*: que la base de datos corte

`pool_timeout` limita la espera **por una conexión**; nada en SQLAlchemy limita lo que tarda una consulta ya enviada. Si el proxy corta con un 504, la consulta sigue en el servidor, con su conexión y quizá con bloqueos, para un cliente que ya se fue. Cancelar la tarea en Python tampoco basta: el plazo tiene que ponerlo **el servidor**. En PostgreSQL:

- `statement_timeout`: cancela la sentencia que dura demasiado.
- `lock_timeout`: cancela la que espera demasiado un bloqueo (clave en migraciones, capítulo 22).
- `idle_in_transaction_session_timeout`: cierra la sesión con una transacción abierta y ociosa.
- `transaction_timeout` (PostgreSQL 17+): limita la transacción entera.

Lo más simple es el parámetro `options` de libpq en `connect_args`, que psycopg (el driver por defecto de PostgreSQL en la 2.1) acepta. Comprobado a mano con PostgreSQL 18:

```py
motor_pg = create_engine(
    "postgresql+psycopg://app:secreto@db/app",
    connect_args={"options": "-c statement_timeout=500ms -c lock_timeout=2s"},
)

with motor_pg.connect() as conexion:
    conexion.execute(text("SELECT pg_sleep(2)"))
# sqlalchemy.exc.OperationalError: (psycopg.errors.QueryCanceled)
#     canceling statement due to statement timeout
```

Tras la cancelación, la transacción queda abortada: la siguiente sentencia falla con `InFailedSqlTransaction` hasta el `rollback`, como tras cualquier error en PostgreSQL. Para un plazo distinto en una transacción (un informe largo), `SET LOCAL`; pero `SET` no admite parámetros enlazados (psycopg da `syntax error at or near "$1"`), así que con un valor variable usa `text("SELECT set_config('statement_timeout', :plazo, true)")`: el `true` equivale a `LOCAL`. Si pasas por PgBouncer, comprueba si tu versión acepta `options`; lo que funciona siempre es fijarlo en el rol (`ALTER ROLE app SET statement_timeout = '5s'`).

SQLite no tiene *statement timeout* (su `timeout` es la espera por un bloqueo de escritura), pero `sqlite3` permite construir uno: `set_progress_handler` llama a una función cada N instrucciones de su máquina virtual y, si devuelve verdadero, interrumpe la sentencia. Con un evento y una opción de ejecución propia:

```python
from sqlalchemy import exc

motor_plazos = create_engine("sqlite://")


@event.listens_for(motor_plazos, "before_cursor_execute")
def _poner_plazo(conn, cursor, sql, parametros, contexto, executemany):
    plazo = contexto.execution_options.get("plazo_s")
    dbapi = conn.connection.dbapi_connection
    if plazo is None:
        dbapi.set_progress_handler(None, 0)
        return
    limite = time.monotonic() + plazo
    dbapi.set_progress_handler(lambda: time.monotonic() > limite, 10_000)


consulta_eterna = text(
    "WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n WHERE i < 1000000000) "
    "SELECT count(*) FROM n"
)
with motor_plazos.connect() as conexion:
    inicio = time.perf_counter()
    try:
        conexion.execution_options(plazo_s=0.05).execute(consulta_eterna)
    except exc.OperationalError as e:
        print(type(e.orig).__name__, e.orig.args[0])  # => OperationalError interrupted
    print(time.perf_counter() - inicio < 1)  # => True
    print(conexion.execute(text("SELECT 1")).scalar())  # => 1
motor_plazos.dispose()
```

El patrón sirve igual para PostgreSQL: leer una opción de ejecución (que en la 2.1 también se puede fijar en la `Session` o el `sessionmaker`) y traducirla al mecanismo del servidor. La idea de fondo: **todo camino hacia la base de datos tiene un plazo**, y lo pone quien puede cortar de verdad.

## `EXPLAIN` desde Python

Cuando una sola consulta es lenta, la pregunta es qué hace la base de datos con ella, y conviene preguntarlo con el SQL exacto que genera tu código. Cómo elige el plan el optimizador es tema del libro previsto *Bases de datos relacionales por dentro*; aquí, solo cómo obtenerlo.

`stmt.compile(conexion)` da el SQL del dialecto y `construct_params()`, los valores. Dos detalles: las listas de `in_()` se compilan como un marcador `POSTCOMPILE` que se expande al ejecutar (hay que pedir `render_postcompile=True`), y unos drivers usan parámetros posicionales (`?` en `sqlite3`) y otros con nombre (`%(nombre)s` en psycopg), lo que dice `compilado.positional`:

```python
from sqlalchemy import Index


def explicar(conexion, sentencia, prefijo="EXPLAIN QUERY PLAN "):
    compilado = sentencia.compile(conexion, compile_kwargs={"render_postcompile": True})
    valores = compilado.construct_params()
    if compilado.positional:
        valores = tuple(valores[nombre] for nombre in compilado.positiontup)
    filas = conexion.exec_driver_sql(prefijo + str(compilado), valores)
    return [fila[-1] for fila in filas]


de_un_cliente = select(Pedido).where(Pedido.cliente_id == 7).order_by(Pedido.id.desc())
with motor.connect() as conexion:
    print(explicar(conexion, de_un_cliente))  # => ['SCAN pedidos']
    Index("ix_pedidos_cliente_id", Pedido.cliente_id).create(conexion)
    print(explicar(conexion, de_un_cliente))  # => ['SEARCH pedidos USING INDEX ix_pedidos_cliente_id (cliente_id=?)']
    print(explicar(conexion, select(Cliente).where(Cliente.email == "c1@example.com")))  # => ['SEARCH clientes USING COVERING INDEX sqlite_autoindex_clientes_1 (email=?)']
```

`SCAN` recorre la tabla entera; `SEARCH ... USING INDEX` va directo a las filas. El ejemplo enseña uno de los fallos más comunes en producción: **`ForeignKey` no crea un índice**. Ni SQLAlchemy ni PostgreSQL lo hacen (solo la clave primaria y `UNIQUE` llevan índice implícito, como se ve con el email), y "los pedidos de un cliente" es justo lo que consultan las relaciones y `selectinload`. Se arregla con `mapped_column(ForeignKey(...), index=True)` y una migración (capítulo 22). El texto de los planes cambia entre versiones de SQLite (estos son de la 3.54): en código, busca palabras (`"USING INDEX" in plan`), no compares planes enteros.

En PostgreSQL vale el mismo `explicar` con el prefijo `"EXPLAIN (ANALYZE, BUFFERS) "`. Ojo: `ANALYZE` **ejecuta** la sentencia; con un `UPDATE` o `DELETE`, hazlo en una transacción que acabe en `rollback`. Comprobado a mano con PostgreSQL 18, 100.000 pedidos, `de_un_cliente.limit(10)` y sin índice en `cliente_id` (salida recortada):

```text
Limit  (cost=0.29..340.09 rows=10 width=12) (actual time=0.102..0.938 rows=10.00 loops=1)
  ->  Index Scan Backward using c25_pedidos_pkey on c25_pedidos  (...)
        Filter: (cliente_id = 7)
        Rows Removed by Filter: 9984
Execution Time: 0.954 ms
```

`Rows Removed by Filter: 9984` delata el problema: para devolver 10 filas leyó casi 10.000. Con el índice, el plan pasó a un `Bitmap Index Scan on ix_c25_pedidos_cliente_id` y a 0,129 ms. En el día a día, `pg_stat_statements` agrega tiempos por consulta normalizada y `auto_explain` registra el plan de las que superan un umbral: tu medidor dice **qué ruta** lanza la consulta; ellos, **qué hace** la base de datos.

## Errores típicos (y en código generado por IA)

Los asistentes generan capas de datos que funcionan en la demo y fallan en producción casi siempre por lo mismo:

- **Un motor por petición**: cada `create_engine` crea un pool. Uno por proceso, creado en el lifespan.
- **`echo=True` en producción**: datos personales en los logs y líneas duplicadas.
- **SQL con f-strings**: inyección y caché inservible.
- **`commit()` dentro de un bucle**: una transacción por fila. Un `commit` al final o inserciones en bloque (capítulo 19).
- **Contar trayendo filas**: `len(sesion.scalars(select(Pedido)).all())` frente a `select(func.count()).select_from(Pedido)`.
- **`.all()` sobre tablas que crecen**, sin paginar ni `yield_per` (capítulo 18).
- **La sesión abierta durante una llamada externa** y **claves ajenas sin índice**, vistas arriba.
- **Seguir usando la sesión tras un error**:

```python
from sqlalchemy import func

with Session(motor) as sesion:
    sesion.add(Cliente(email="c0@example.com"))  # email repetido
    try:
        sesion.flush()
    except exc.IntegrityError:
        pass  # "lo ignoro y sigo"
    try:
        sesion.scalar(select(func.count()).select_from(Cliente))
    except exc.PendingRollbackError:
        print("PendingRollbackError")  # => PendingRollbackError
    sesion.rollback()
    print(sesion.scalar(select(func.count()).select_from(Cliente)))  # => 3
```

Tras un fallo en el `flush`, la transacción queda inservible hasta un `rollback` explícito (capítulo 15). Capturar "para seguir" convierte un 409 claro en un 500 confuso unas líneas más abajo. Haz `rollback` (o usa un *savepoint* con `begin_nested`, capítulo 16) y decide qué responder.

## Resumen

- `echo=True` sube el nivel de `sqlalchemy.engine.Engine` y añade un manejador a `stdout` si no hay ninguno; en producción, configuración de logging y `hide_parameters=True`.
- `before_cursor_execute`/`after_cursor_execute` comparten el contexto de ejecución y miden cada sentencia; una `ContextVar` las atribuye a su petición. `do_orm_execute` distingue las cargas perezosas.
- La etiqueta del log (`generated in`, `cached since`, `no key`...) dice si la caché de compilación funciona; las f-strings en `text()` y los elementos propios sin `inherit_cache` la anulan (capítulo 12). Es por proceso: cada worker la calienta tras un despliegue.
- Conexiones necesarias = peticiones por segundo × tiempo de retención. Mide la retención con `checkout`/`checkin` antes de tocar `pool_size`; `pool_timeout` corto.
- Los plazos los pone el servidor: `statement_timeout`, `lock_timeout` e `idle_in_transaction_session_timeout`, por `options` o por rol; `set_config(..., true)` para una transacción.
- `EXPLAIN` desde Python con la sentencia compilada (`render_postcompile`, parámetros posicionales o con nombre). `ForeignKey` no crea índice.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero dice que su endpoint no puede tener un N+1 problemático porque el log muestra <code>[cached since ...]</code> en todas las consultas. ¿Tiene razón?</summary>

No. La etiqueta habla de la **compilación**: el SQL de esa estructura ya estaba en la caché y no hubo que generarlo. Eso ahorra microsegundos de CPU por consulta, pero cada una sigue siendo un viaje completo a la base de datos: enviar la sentencia, planificarla, ejecutarla y recibir las filas, multiplicado por N.

El medidor del capítulo lo muestra: las cargas perezosas a partir de la segunda son `CACHE_HIT`. Que la caché funcione es precisamente por qué el N+1 no aparece en un perfil de CPU y sí en el número de consultas por petición. La solución sigue siendo cargar la relación de una vez (`selectinload`, capítulo 18).
</details>

<details class="ej" markdown="1">
<summary>2. Un compañero propone simplificar el medidor: en lugar de la <code>ContextVar</code>, una lista global que se vacía al empezar cada petición. Demuestra con dos peticiones concurrentes qué cuenta cada versión, y explica qué pasa con los endpoints <code>def</code>, que FastAPI ejecuta en hilos.</summary>

Dos tareas de asyncio hacen de peticiones: una lanza tres consultas y la otra una, y ceden el turno entre consulta y consulta, como haría un `await` real. La lista global se registra con su propio evento y se quita al final:

```python
import asyncio

global_ = []


def _anotar_global(conn, cursor, sql, parametros, contexto, executemany):
    global_.append(sql)


async def peticion(nombre, n):
    with medir() as mias, Session(motor) as sesion:
        for i in range(n):
            sesion.execute(select(Cliente.id).where(Cliente.id == i + 1))
            await asyncio.sleep(0)  # cede el turno a la otra petición
    return nombre, len(mias)


async def dos_peticiones():
    return await asyncio.gather(peticion("a", 3), peticion("b", 1))


event.listen(motor, "after_cursor_execute", _anotar_global)
try:
    print(asyncio.run(dos_peticiones()))  # => [('a', 3), ('b', 1)]
finally:
    event.remove(motor, "after_cursor_execute", _anotar_global)
print(len(global_))  # => 4
```

Con la `ContextVar`, cada tarea ve solo sus consultas: `asyncio.gather` envuelve cada corrutina en una tarea, y cada tarea arranca con una **copia** del contexto, así que el `set` de `medir()` en una no lo ve la otra. La lista global ve las cuatro mezcladas, y vaciarla al empezar cada petición lo empeora: la petición `b` borraría las consultas que `a` ya había anotado. Con tráfico real, las métricas por ruta saldrían cambiadas de una ruta a otra sin ningún error.

Con los endpoints `def` también funciona, porque FastAPI los ejecuta con `anyio.to_thread.run_sync`, que corre la función en el hilo con una copia del contexto de quien la llama: si `medir()` se activó en un middleware o en una dependencia async, el hilo ve la misma lista. Lo que no la hereda es un `threading.Thread` creado a mano: en mis pruebas con CPython 3.14 y 3.15 (compilación normal, `sys.flags.thread_inherit_context == 0`), arranca con un contexto vacío, y sus consultas no se atribuyen a nadie. Si lanzas hilos tú, pasa el contexto de forma explícita (`contextvars.copy_context().run`, o el parámetro `context` de `Thread` desde la 3.14).
</details>

<details class="ej" markdown="1">
<summary>3. En producción, cada sentencia SQL aparece dos veces en los logs, y el agregador de errores muestra emails de clientes en las trazas de <code>IntegrityError</code>. La aplicación configura el logging raíz a <code>INFO</code> y crea el motor con <code>create_engine(url, echo=ajustes.debug)</code>, y alguien dejó <code>DEBUG=true</code> en el despliegue. Reprodúcelo y arréglalo.</summary>

Son dos problemas distintos. El primero es el de la primera sección: `echo=True` añade su propio manejador a `stdout` y además el mensaje se propaga al raíz, que tiene el suyo. El segundo no depende del log: el mensaje de la excepción incluye los parámetros de la sentencia, y cualquier herramienta que guarde `str(e)` se los lleva.

```python
import contextlib
import io

from sqlalchemy import exc

salida_raiz, salida_echo = io.StringIO(), io.StringIO()
raiz = logging.getLogger()
manejador_raiz = logging.StreamHandler(salida_raiz)
raiz.addHandler(manejador_raiz)
raiz.setLevel(logging.INFO)

with contextlib.redirect_stdout(salida_echo):  # el manejador de echo apunta a stdout
    motor_debug = create_engine("sqlite://", echo=True)
with motor_debug.connect() as conexion:
    conexion.execute(text("SELECT 1"))
print(len(salida_echo.getvalue().splitlines()), len(salida_raiz.getvalue().splitlines()))  # => 4 4

raiz.removeHandler(manejador_raiz)
raiz.setLevel(logging.WARNING)
logging.getLogger("sqlalchemy.engine.Engine").setLevel(logging.WARNING)


def error_duplicado(motor_):
    with motor_.connect() as conexion:
        conexion.execute(text("CREATE TABLE socios (email TEXT UNIQUE)"))
        conexion.execute(text("INSERT INTO socios VALUES (:email)"), {"email": "ana@example.com"})
        try:
            conexion.execute(text("INSERT INTO socios VALUES (:email)"), {"email": "ana@example.com"})
        except exc.IntegrityError as e:
            return str(e)


print("ana@example.com" in error_duplicado(create_engine("sqlite://")))  # => True
oculto = error_duplicado(create_engine("sqlite://", hide_parameters=True))
print("ana@example.com" in oculto, "hidden due to hide_parameters" in oculto)  # => False True
```

Cuatro líneas por cada lado: `BEGIN`, el SQL, la etiqueta de la caché con los parámetros y el `ROLLBACK`, todas dos veces. Y, de paso, los parámetros del log también son datos de clientes.

El arreglo:

1. **Nunca `echo` en producción**, y menos atado a un ajuste que cualquiera puede cambiar. Si quieres ver el SQL, sube el nivel de `sqlalchemy.engine` en la configuración de logging, donde ya decides formato y destino, y solo durante el diagnóstico.
2. **`hide_parameters=True`** en el motor de producción: quita los parámetros del log y de los mensajes de excepción. El SQL sigue apareciendo, que es lo que necesitas para depurar.
3. Si el motor tiene que separarse de otros en los logs, `logging_name` le da un logger propio en lugar de un manejador nuevo.
</details>

