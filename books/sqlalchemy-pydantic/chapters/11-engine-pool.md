# Engine, conexiones y pool

Casi todos los incidentes de base de datos que no son "la consulta es lenta" tienen que ver con conexiones: una API colgada 30 segundos porque el pool se agotó, un `server closed the connection unexpectedly` tras reiniciar PostgreSQL o datos que "se guardaron" sin `commit`. Todo eso ocurre en tres objetos de Core: el `Engine`, la `Connection` y el pool.

En *FastAPI por dentro* (capítulo 23) viste lo básico: un engine por proceso, el `QueuePool` con sus 5 + 10 conexiones y el `TimeoutError` cuando se agota. Aquí bajas un nivel: qué hace `create_engine` de verdad, cómo empieza y termina una transacción, cómo decide el pool si te da una conexión, abre otra o te hace esperar, cómo detecta conexiones muertas y cómo se controlan el aislamiento y el *autocommit* del driver. Los ejemplos usan SQLite en un fichero, porque con un fichero SQLAlchemy usa el mismo `QueuePool` que con PostgreSQL.

## Qué hace `create_engine` (y qué no)

`create_engine`, en `sqlalchemy/engine/create.py`, hace esto:

1. Convierte la URL en un objeto `URL`, busca la clase del dialecto, importa el driver (`import_dbapi()`) y crea el **dialecto**.
2. Calcula los argumentos de conexión (`dialect.create_connect_args(u)`) y les suma tu `connect_args`.
3. Crea el **pool** con una función que llama al driver. La clase la elige el dialecto si no pasas `poolclass`, y los parámetros con prefijo se traducen (`pool_timeout` → `timeout`, `pool_pre_ping` → `pre_ping`…).
4. Crea el `Engine(pool, dialect, url)` y registra en el pool un evento `connect` que se ejecuta una sola vez (`_once_unless_exception=True`) y llama a `dialect.initialize()` con la primera conexión.

Lo que **no** hace es conectarse:

```python
from sqlalchemy import create_engine, event, exc, text

motor = create_engine("sqlite:///tienda.db")
print(type(motor.pool).__name__)  # => QueuePool
print(motor.pool.status())  # => Pool size: 5  Connections in pool: 0 Current Overflow: -5 Current Checked out connections: 0
```

El pool está vacío. Por eso un `create_engine` con una contraseña equivocada no falla al arrancar, sino en la primera petición; si quieres fallar pronto, abre y cierra una conexión en el *lifespan* (capítulo 14 de *FastAPI por dentro*). En PostgreSQL, con `echo=True`, verás que esa primera conexión lanza consultas que no escribiste: `select pg_catalog.version()`, `select current_schema()` y `show standard_conforming_strings`. Es `PGDialect.initialize()`, y solo ocurre una vez por engine.

El `Engine` agrupa el dialecto, el pool y la caché de SQL compilado (capítulo 12), es seguro entre hilos y debe vivir lo que vive el proceso. Crear uno por petición es un error grave.

## La `Connection` y el *autobegin*

`motor.connect()` crea una `Connection` (en `sqlalchemy/engine/base.py`), cuyo `__init__` saca una conexión del pool con `engine.raw_connection()`. La transacción no empieza al conectar, sino al **ejecutar la primera sentencia**: cada `execute` llama a `_autobegin()`, que hace `begin()` si no hay transacción. Mira el orden de los eventos:

```python
traza = []

def anota(nombre):
    return lambda *args: traza.append(nombre)

for nombre in ["connect", "checkout", "begin", "commit", "rollback", "reset", "checkin"]:
    event.listen(motor, nombre, anota(nombre))

with motor.connect() as conn:
    print(conn.in_transaction())  # => False
    conn.execute(text("CREATE TABLE IF NOT EXISTS pedidos (id INTEGER PRIMARY KEY, total INTEGER)"))
    print(conn.in_transaction())  # => True
    conn.execute(text("INSERT INTO pedidos (total) VALUES (10)"))
    conn.commit()
    conn.execute(text("INSERT INTO pedidos (total) VALUES (20)"))

print(traza)  # => ['connect', 'checkout', 'begin', 'commit', 'begin', 'rollback', 'reset', 'checkin']

with motor.connect() as conn:
    print(conn.execute(text("SELECT total FROM pedidos")).all())  # => [(10,)]
```

La traza cuenta la historia: el pool abre una conexión DBAPI y la presta (`connect`, `checkout`); el primer `execute` empieza la transacción y `conn.commit()` la confirma; el segundo `INSERT` abre otra que nadie confirma, y al salir del `with`, `Connection.close()` la deshace (`rollback`). Al devolver, el pool dispara `reset`, pero sabe que la transacción ya se deshizo (le llega `transaction_was_reset=True`) y no repite el `ROLLBACK`.

El segundo `INSERT` se ha perdido sin ningún error. Es la regla del estilo 2.x: **lo que no confirmas, se deshace**. Y es el bug más típico en código migrado de 1.x o generado por IA: un `conn.execute(insert(...))` sin `conn.commit()` que "funciona" en un test que mira dentro de la misma conexión y no guarda nada en producción.

Hay dos estilos, y no se mezclan:

- ***Commit as you go***: `with motor.connect() as conn:` y `conn.commit()` cuando toque. Tras un `commit`, el siguiente `execute` empieza otra transacción.
- ***Begin once***: `with motor.begin() as conn:` abre conexión y transacción; al salir hace `COMMIT`, o `ROLLBACK` si hubo excepción. Es el que deberías usar por defecto para operaciones cortas.

`conn.begin()` explícito solo vale antes del *autobegin*:

```python
with motor.connect() as conn:
    conn.execute(text("SELECT 1"))
    try:
        conn.begin()
    except exc.InvalidRequestError as e:
        print(str(e).split(";")[0])  # => This connection has already initialized a SQLAlchemy Transaction() object via begin() or autobegin
```

### Qué hace el driver por debajo

Busca `do_begin` en `DefaultDialect` (`sqlalchemy/engine/default.py`):

```py
def do_begin(self, dbapi_connection):
    pass
```

SQLAlchemy **no envía `BEGIN`**. Se apoya en el PEP 249: la conexión DBAPI está siempre en una transacción implícita que el driver abre cuando le parece, y `commit()`/`rollback()` la cierran. El `begin` de SQLAlchemy es una marca de estado y un evento; `do_commit` y `do_rollback` sí llaman a los métodos del driver.

Así que el comportamiento real depende del driver. psycopg envía `BEGIN` antes de cualquier primera sentencia. `sqlite3`, en su modo heredado (`LEGACY_TRANSACTION_CONTROL`, el de por defecto todavía en Python 3.14 y 3.15), solo la abre antes de `INSERT`, `UPDATE`, `DELETE` y `REPLACE`: un `CREATE TABLE` inicial se confirma solo. Desde Python 3.12 puedes pedir el modo correcto con `connect_args={"autocommit": False}`, como recomienda la documentación del dialecto:

```python
import os

def ddl_tras_rollback(**kwargs):
    if os.path.exists("ddl.db"):
        os.remove("ddl.db")
    m = create_engine("sqlite:///ddl.db", **kwargs)
    with m.connect() as conn:
        conn.execute(text("CREATE TABLE efimera (x INTEGER)"))
        conn.rollback()
    with m.connect() as conn:
        existe = conn.execute(text("SELECT count(*) FROM sqlite_master WHERE name = 'efimera'")).scalar()
    m.dispose()
    return existe

print(ddl_tras_rollback())  # => 1
print(ddl_tras_rollback(connect_args={"autocommit": False}))  # => 0
```

Con el modo heredado, la tabla sobrevive al `ROLLBACK`, algo que importa en los tests (capítulo 23).

## El pool por dentro: `QueuePool`

Por cada conexión del pool hay dos objetos, en `sqlalchemy/pool/base.py`:

- **`_ConnectionRecord`**: vive lo que vive el pool. Guarda la conexión DBAPI, cuándo se abrió (`starttime`) y un diccionario `info`. Si la conexión se recicla, el registro sigue y cambia la conexión de dentro.
- **`_ConnectionFairy`**: el envoltorio del préstamo (lo que ves en `conn.connection`). Al devolverlo, se descarta.

`QueuePool` (en `sqlalchemy/pool/impl.py`) guarda los registros libres en una cola de tamaño `pool_size` y cuenta las conexiones abiertas en un entero, `_overflow`, que **empieza en `-pool_size`**: con `pool_size=5` vale -5 con el pool vacío, llega a 0 con 5 abiertas, y los valores positivos son el desbordamiento. Es el `Current Overflow: -5` de antes. Pedir una conexión es `_do_get()`; simplificado:

```py
def _do_get(self):
    use_overflow = self._max_overflow > -1
    wait = use_overflow and self._overflow >= self._max_overflow
    try:
        return self._pool.get(wait, self._timeout)   # 1. ¿hay una libre?
    except sqla_queue.Empty:
        pass
    if use_overflow and self._overflow >= self._max_overflow:
        if not wait:
            return self._do_get()                     # alguien devolvió una mientras tanto
        raise exc.TimeoutError("QueuePool limit of size ... reached ...")
    if self._inc_overflow():                          # 2. ¿puedo abrir otra?
        return self._create_connection()
    return self._do_get()                             # otro hilo ganó la carrera
```

Si hay una libre, te la da; solo **espera** (hasta `pool_timeout`) si ya se alcanzó el máximo. Si no hay libres y queda margen, incrementa el contador (con un `threading.Lock`) y abre otra. Al devolver, `_do_return_conn` mete el registro en la cola **sin esperar**; si la cola está llena, la conexión sobrante se **cierra**:

```python
pequeno = create_engine("sqlite:///tienda.db", pool_size=2, max_overflow=1, pool_timeout=0.2)
abiertas, cerradas = [], []
event.listen(pequeno, "connect", lambda dbapi, registro: abiertas.append(1))
event.listen(pequeno, "close", lambda dbapi, registro: cerradas.append(1))

pool = pequeno.pool
prestadas, estados = [], []
for _ in range(3):
    prestadas.append(pequeno.connect())
    estados.append((pool.checkedout(), pool.overflow()))
print(estados)  # => [(1, -1), (2, 0), (3, 1)]
try:
    pequeno.connect()
except exc.TimeoutError as e:
    print(e.code, str(e).split(" (")[0])  # => 3o7r QueuePool limit of size 2 overflow 1 reached, connection timed out, timeout 0.20

for c in prestadas:
    c.close()
print(pool.checkedin(), len(abiertas), len(cerradas))  # => 2 3 1
```

Consecuencias:

- **El pool no se llena de antemano.** Crece bajo demanda; no hay "conexiones mínimas".
- **El desbordamiento se paga.** Con picos frecuentes por encima de `pool_size`, abres y cierras conexiones sin parar. Sube `pool_size`.
- **`max_overflow=-1` o `pool_size=0` quitan el límite**, y un pico de tráfico se convierte en un pico de conexiones al servidor.
- **El error `3o7r`** casi nunca se arregla subiendo el pool: suele significar que algo retiene conexiones (una transacción larga, una sesión sin cerrar, una llamada HTTP lenta con la transacción abierta).

La cola es FIFO: cada préstamo se lleva la conexión que más tiempo lleva libre, así que todas se usan por turnos. Con `pool_use_lifo=True` se reutiliza siempre la última devuelta; en horas tranquilas trabajan pocas y el resto se queda quieto, y si el servidor cierra las inactivas, tienes menos conexiones abiertas. A cambio, necesitas detectar las que murieron.

## Conexiones muertas: *pre-ping*, *recycle* e invalidación

Una conexión puede morir mientras duerme en el pool: PostgreSQL se reinicia, un balanceador corta las inactivas, MySQL aplica `wait_timeout`. Puedes simularlo cerrando la conexión DBAPI a espaldas de SQLAlchemy:

```python
def tras_corte(pre_ping):
    m = create_engine("sqlite:///tienda.db", pool_pre_ping=pre_ping)
    with m.connect() as conn:
        cruda = conn.connection.dbapi_connection
    cruda.close()  # muere mientras está en el pool
    try:
        with m.connect() as conn:
            resultado = conn.execute(text("SELECT 1")).scalar()
    except exc.DBAPIError as e:
        resultado = (type(e).__name__, e.connection_invalidated)
    with m.connect() as conn:
        siguiente = conn.execute(text("SELECT 1")).scalar()
    m.dispose()
    return resultado, siguiente

print(tras_corte(False))  # => (('ProgrammingError', True), 1)
print(tras_corte(True))  # => (1, 1)
```

Sin *pre-ping*, la primera petición falla y la siguiente funciona. Por dentro:

1. `Connection._handle_dbapi_exception` pregunta al dialecto `is_disconnect(e, ...)`, que compara el error con su lista de mensajes de "conexión perdida".
2. Si lo es, invalida esa conexión (`connection_invalidated=True`) y **todo el pool**: `pool._invalidate()` apunta la hora, y cada conexión abierta antes se reciclará en su próximo préstamo (lo ves en `_ConnectionRecord.get_connection`). Si el servidor se reinició, están todas muertas, así que no tiene sentido descubrirlo de una en una.
3. Tu petición recibe el error; la siguiente obtiene una conexión nueva.

Con `pool_pre_ping=True`, `_ConnectionFairy._checkout` ejecuta un `SELECT 1` (el `do_ping` del dialecto) cada vez que presta una conexión que no es recién abierta. Si falla por desconexión, invalida, reconecta y te da la nueva sin que lo notes. Cuesta un viaje de ida y vuelta por préstamo y casi siempre compensa.

`pool_recycle=N` es la alternativa preventiva: al prestar, si la conexión tiene más de `N` segundos (`time.time() - starttime > recycle`), la cierra y abre otra. Sirve cuando conoces el límite del otro lado: pon un valor algo menor. Para verlo sin esperar, adelanta el reloj del registro (un atributo interno, solo para el experimento):

```python
reciclado = create_engine("sqlite:///tienda.db", pool_recycle=3600)
aperturas = []
event.listen(reciclado, "connect", lambda dbapi, registro: aperturas.append(1))

with reciclado.connect() as conn:
    registro = conn.connection._connection_record
registro.starttime -= 7200  # finge que se abrió hace dos horas
with reciclado.connect() as conn:
    conn.execute(text("SELECT 1"))
print(len(aperturas))  # => 2
reciclado.dispose()
```

`engine.dispose()` cierra las conexiones libres y crea un pool nuevo: úsalo al apagar la aplicación, o tras un `fork()` en el proceso hijo con `dispose(close=False)`, para no cerrar las del padre.

### Las conexiones que nadie devuelve

Si olvidas cerrar una `Connection`, el `_ConnectionFairy` tiene registrado (con `weakref.finalize()` desde la 2.1) un finalizador, `_finalize_fairy`. En código síncrono hace `ROLLBACK` y devuelve la conexión al pool:

```python
import gc

devoluciones = []
event.listen(motor, "reset", lambda dbapi, registro, estado: devoluciones.append(estado.transaction_was_reset))

def olvidadiza():
    conn = motor.connect()
    conn.execute(text("SELECT 1"))  # sin close()

olvidadiza()
gc.collect()
print(motor.pool.checkedout(), devoluciones)  # => 0 [False]
```

`transaction_was_reset=False`: nadie deshizo la transacción, así que el pool hizo el `ROLLBACK` al recuperarla. No te apoyes en esto: si la conexión queda atrapada en un ciclo de referencias (por ejemplo, en una traza de excepción guardada), ocupa su plaza hasta que pase el recolector de ciclos. Con asyncio es peor: el finalizador no puede hacer E/S, así que descarta la conexión y emite un aviso que empieza por "The garbage collector is trying to clean up non-checked-in connection". Si lo ves, tienes una fuga.

## Eventos del pool

El pool dispara eventos en cada paso (`sqlalchemy/pool/events.py`): `connect`, `first_connect`, `checkout`, `checkin`, `reset`, `invalidate`, `soft_invalidate`, `close`, `detach` y `close_detached`. Reciben la conexión DBAPI cruda.

El uso más habitual de `connect` es configurar cada conexión nueva. El ejemplo clásico: SQLite trae las claves foráneas **desactivadas** en cada conexión.

```python
fk = create_engine("sqlite:///tienda.db")

@event.listens_for(fk, "connect")
def activa_fk(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()

with fk.connect() as conn:
    print(conn.execute(text("PRAGMA foreign_keys")).scalar())  # => 1
fk.dispose()
```

`connect` se dispara una vez por conexión física, no por préstamo; también sirve para un `SET TIME ZONE 'UTC'` o un `statement_timeout` en PostgreSQL (capítulo 25). Desde `checkout` puedes lanzar `DisconnectionError` para que el pool descarte la conexión y pruebe otra. Lo que ejecutes en estos eventos no pasa por `before_cursor_execute` ni sale con `echo`.

## Otros pools

Además de `QueuePool` y su variante `AsyncAdaptedQueuePool` (la de `create_async_engine`), `sqlalchemy/pool/impl.py` define:

- **`NullPool`**: abre una conexión en cada préstamo y la cierra al devolverla. Es lo correcto detrás de **PgBouncer** en modo transacción o en procesos cortos (un *job*, una función *serverless*).
- **`StaticPool`**: una sola conexión para todos; su `_do_get` devuelve siempre el mismo registro. Sirve para compartir SQLite en memoria entre hilos en tests, con `check_same_thread=False` (capítulo 24 de *FastAPI por dentro*).
- **`SingletonThreadPool`**: una conexión por hilo. Es la de `sqlite://`, porque cada conexión a `:memory:` es una base de datos distinta.
- **`AssertionPool`**: falla si se presta más de una conexión a la vez; útil en tests.

```python
from sqlalchemy.pool import NullPool

print(type(create_engine("sqlite://").pool).__name__)  # => SingletonThreadPool

sin_pool = create_engine("sqlite:///tienda.db", poolclass=NullPool)
aperturas_null = []
event.listen(sin_pool, "connect", lambda dbapi, registro: aperturas_null.append(1))
for _ in range(3):
    with sin_pool.connect() as conn:
        conn.execute(text("SELECT 1"))
print(len(aperturas_null))  # => 3
```

En la 2.1, elegir el pool de una sola conexión porque la URL lleva `mode=memory` (`sqlite:///file:bd?mode=memory&cache=shared&uri=true`) está obsoleto; en el futuro esas URLs usarán `QueuePool`.

## Aislamiento y *autocommit* del driver

El nivel de aislamiento decide qué ve una transacción de lo que hacen las demás (MVCC y bloqueos quedan para *Bases de datos relacionales por dentro*). Para SQLAlchemy es una **característica de la conexión**: el dialecto implementa `set_isolation_level` y `get_isolation_level` como necesite cada driver. Se fija para el engine o por conexión:

```py
motor = create_engine(URL, isolation_level="REPEATABLE READ")   # todas

with motor.connect().execution_options(isolation_level="SERIALIZABLE") as conn:
    ...                                                           # solo esta
```

Tres reglas, comprobadas con PostgreSQL 18.7 y psycopg 3.3:

1. **No se cambia a mitad de transacción.** Tras un `execute`, `execution_options(isolation_level=...)` lanza `InvalidRequestError: ... isolation_level may not be altered unless rollback() or commit() is called first`.
2. **Se restaura al devolver la conexión.** En el *checkin*, el dialecto llama a `reset_isolation_level`: quien reciba después esa misma conexión física la tendrá en el nivel por defecto (`READ COMMITTED` en PostgreSQL).
3. **Los valores válidos dependen del dialecto.** PostgreSQL acepta `AUTOCOMMIT`, `READ COMMITTED`, `READ UNCOMMITTED`, `REPEATABLE READ` y `SERIALIZABLE`. SQLite, menos:

```python
with motor.connect() as conn:
    print(conn.get_isolation_level())  # => SERIALIZABLE
    print(motor.dialect.get_isolation_level_values(conn.connection.dbapi_connection))  # => ['READ UNCOMMITTED', 'SERIALIZABLE', 'AUTOCOMMIT']
try:
    with motor.connect().execution_options(isolation_level="REPEATABLE READ"):
        pass
except exc.ArgumentError as e:
    print(e)  # => Invalid value 'REPEATABLE READ' for isolation_level. Valid isolation levels for 'sqlite' are READ UNCOMMITTED, SERIALIZABLE, AUTOCOMMIT
```

### `AUTOCOMMIT` no es un nivel de aislamiento

Es el modo del driver en el que cada sentencia se confirma sola. SQLAlchemy lo activa con la API de cada driver (`autocommit = True` en psycopg, `isolation_level = None` en `sqlite3`). Lo necesitas para órdenes que PostgreSQL prohíbe dentro de una transacción, como `CREATE DATABASE`, `VACUUM` o `CREATE INDEX CONCURRENTLY`:

```py
with motor.begin() as conn:
    conn.execute(text("CREATE DATABASE c11_tmp"))
# psycopg.errors.ActiveSqlTransaction: CREATE DATABASE cannot run inside a transaction block

with motor.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
    conn.execute(text("CREATE DATABASE c11_tmp"))   # funciona
```

En este modo, la `Connection` sigue haciendo su *autobegin* y su `commit()`, pero son ceremoniales, y `echo=True` lo dice: `BEGIN (implicit; DBAPI should not BEGIN due to autocommit mode)` y `COMMIT using DBAPI connection.commit(), has no effect due to autocommit mode`. Dos trampas: `conn.get_isolation_level()` consulta el nivel **real** a la base de datos, y PostgreSQL sigue diciendo `READ COMMITTED` (el modo está en `conn.connection.dbapi_connection.autocommit`); y `AUTOCOMMIT` no es "más rápido" para leer: dos `SELECT` seguidos pueden ver datos distintos y no hay `ROLLBACK` si algo falla a medias. Úsalo solo donde hace falta.

## Dimensionar el pool en producción

Cada proceso tiene su propio pool, así que el máximo de conexiones de un despliegue es réplicas × workers × (`pool_size` + `max_overflow`), y tiene que caber en el `max_connections` del servidor (100 por defecto en PostgreSQL). La cuenta está en el capítulo 26 de *FastAPI por dentro*; cuántas conexiones necesita de verdad cada worker, cómo medir cuánto las retiene cada petición y cuándo poner PgBouncer delante, en el capítulo 25.

## Resumen

- `create_engine` crea dialecto, pool y caché, pero no se conecta; `dialect.initialize()` se ejecuta con la primera conexión, una sola vez.
- La transacción empieza con la primera sentencia (*autobegin*); lo que no confirmes se deshace al cerrar. `engine.begin()` confirma o deshace por ti.
- `do_begin` no envía nada: el driver abre la transacción. `sqlite3` en modo heredado no la abre antes de DDL; `connect_args={"autocommit": False}` lo corrige.
- `QueuePool` empieza vacío, guarda hasta `pool_size` libres, abre hasta `max_overflow` más, espera `pool_timeout` y lanza `TimeoutError` (`3o7r`). Las conexiones de desbordamiento se cierran al devolverlas.
- `pool_pre_ping` comprueba cada préstamo; `pool_recycle` renueva las viejas; un error de desconexión invalida todo el pool.
- El evento `connect` configura cada conexión física (`PRAGMA foreign_keys=ON`).
- `NullPool` para PgBouncer o procesos cortos, `StaticPool` para SQLite en memoria compartida.
- El aislamiento se fija en el engine o con `execution_options`, no se cambia a mitad de transacción y se restaura al devolver. `AUTOCOMMIT` es un modo del driver.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Tu API tiene <code>pool_size=5, max_overflow=10</code>. En cada pico, las conexiones abiertas en PostgreSQL suben a 15 por proceso y luego bajan a 5. Un compañero cree que hay una fuga. Explica con el código de <code>QueuePool</code> qué pasa y qué ajustarías.</summary>

No es una fuga. Durante el pico, `_do_get` no encuentra conexiones libres y, mientras `_overflow` sea menor que `max_overflow`, abre más. Al devolverlas, `_do_return_conn` intenta `put(record, False)`; si la cola ya tiene 5, salta `Full`, la conexión se cierra y el contador baja. Por eso vuelve a 5.

Si los picos son frecuentes, cada uno paga abrir y cerrar hasta 10 conexiones. Sube `pool_size` hacia la concurrencia habitual, manteniendo `(pool_size + max_overflow) × procesos` por debajo del límite del servidor.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>con_aislamiento(motor, nivel, sql)</code>, que ejecute una sentencia con un nivel concreto y devuelva el escalar sin afectar a las demás conexiones. Pruébala en SQLite con <code>READ UNCOMMITTED</code> y comprueba que una conexión nueva vuelve a <code>SERIALIZABLE</code>.</summary>

El nivel se fija **antes** de ejecutar nada, y al cerrar, el pool lo restaura:

```python
def con_aislamiento(motor, nivel, sql):
    with motor.connect().execution_options(isolation_level=nivel) as conn:
        valor = conn.execute(text(sql)).scalar()
        conn.commit()
        return valor

print(con_aislamiento(motor, "READ UNCOMMITTED", "PRAGMA read_uncommitted"))  # => 1
with motor.connect() as conn:
    print(conn.get_isolation_level())  # => SERIALIZABLE
```

En SQLite, `READ UNCOMMITTED` es `PRAGMA read_uncommitted = 1`. Al devolver la conexión se llama a `reset_isolation_level`, y la siguiente (que aquí es la misma conexión física) vuelve a `SERIALIZABLE`. Si llamaras a `execution_options` después del primer `execute`, fallaría con `InvalidRequestError`.
</details>

<details class="ej" markdown="1">
<summary>3. Tras un reinicio programado de PostgreSQL, los logs muestran unas cuantas peticiones fallidas con <code>server closed the connection unexpectedly</code> y luego todo va bien. La app usa <code>create_engine(URL)</code> sin opciones y 4 workers. ¿Por qué fallan unas cuantas, y no todas ni solo una? ¿Qué cambiarías?</summary>

Cuando una petición usa una conexión muerta, `is_disconnect` reconoce el error, se invalida esa conexión y `pool._invalidate()` marca como caducadas todas las abiertas antes. Por eso no fallan todas.

Falla más de una porque cada **proceso** tiene su pool y descubre el corte por su cuenta; además, las peticiones concurrentes que tomaron una conexión antes del primer fallo también fallan.

La solución es `pool_pre_ping=True`: antes de prestar, el pool hace `SELECT 1` y, si falla por desconexión, reconecta sin que la petición lo note. Si hay un balanceador que corta inactivas, añade `pool_recycle`. El *pre-ping* no cubre un corte a mitad de consulta, así que las operaciones idempotentes deberían tener reintentos.
</details>
