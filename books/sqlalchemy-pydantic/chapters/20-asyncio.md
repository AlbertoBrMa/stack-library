# SQLAlchemy con asyncio

En el capítulo 23 de *FastAPI por dentro* usaste `AsyncSession` con aiosqlite y te encontraste con su error más famoso, `MissingGreenlet`, al tocar una relación sin cargar. La receta era clara (`expire_on_commit=False` y carga ansiosa), pero el porqué quedó en una frase: "el ORM se ejecuta dentro de un greenlet". Este capítulo abre esa frase: SQLAlchemy no tiene un ORM asíncrono, sino **el mismo ORM síncrono** de los capítulos 14 a 19 sobre un puente de pocas decenas de líneas que convierte cada E/S del driver en un `await`.

Al terminar sabrás qué es un greenlet, qué recorrido hace un `await session.execute(...)` hasta el driver, dónde se esconde la E/S que provoca `MissingGreenlet`, cómo usar `awaitable_attrs`, `run_sync` y `WriteOnlyMapped`, y cuándo async no te aporta nada.

## El problema: un ORM síncrono en un mundo async

El ORM hace E/S sin que lo pidas: el *autoflush* (capítulo 15), la carga perezosa de `autor.libros` (capítulo 18), la recarga de atributos expirados tras un `commit`. Y la hace a muchas capas de profundidad: el `__get__` de un descriptor (capítulo 14) llama al cargador, que llama a `Connection.execute`, que llama al cursor del driver.

Con asyncio (capítulo 21 de *Python por dentro*), solo una `async def` puede esperar E/S, y solo otra `async def` puede llamarla con `await`. Es el problema de los "colores" de funciones: si el cursor es asíncrono, también tienen que serlo `Connection.execute`, el cargador y el `__get__`... pero `autor.libros` no lleva `await`. Reescribir el ORM en async habría duplicado decenas de miles de líneas.

SQLAlchemy eligió otra vía: arriba, `AsyncSession` y `AsyncConnection` son `async`; abajo, el adaptador del driver también; y en medio, el ORM y el Core de siempre siguen siendo síncronos. Lo que une los dos extremos es **greenlet**.

## greenlet en cinco minutos

Un greenlet es una función con **su propia pila** que puede ceder el control a otro greenlet desde cualquier profundidad y retomarlo después donde estaba. Es una corrutina *con pila* (*stackful*); las de `async def` son *sin pila*: solo se suspenden en un `await` escrito en su propio cuerpo.

La API mínima: `greenlet(fn)` lo crea, `g.switch(valor)` salta a él pasándole un valor y `getcurrent()` dice en cuál estás:

```python
from greenlet import greenlet, getcurrent

traza = []

def hijo(x):
    traza.append(f"hijo recibe {x}")
    y = principal.switch(x * 2)       # cede el control y espera
    traza.append(f"hijo recibe {y}")
    return "fin"

principal = getcurrent()
g = greenlet(hijo)
traza.append(f"principal recibe {g.switch(10)}")   # arranca hijo(10)
traza.append(f"principal recibe {g.switch(100)}")  # lo reanuda con 100
print(traza[0], "|", traza[1])  # => hijo recibe 10 | principal recibe 20
print(traza[2], "|", traza[3])  # => hijo recibe 100 | principal recibe fin
print(g.dead, g.parent is principal)  # => True True
```

La clave: `principal.switch(...)` es una llamada **normal**, sin `await`, y funcionaría igual diez niveles más abajo. Cuando la función termina, su retorno va al `parent` (por defecto, el greenlet que lo creó) y el greenlet queda `dead`.

greenlet es una extensión en C que no está en la biblioteca estándar ni tiene *wheels* para todas las plataformas: por eso, **desde la 2.1, SQLAlchemy ya no lo instala por defecto**. Hay que instalar `sqlalchemy[asyncio]`; si falta, el primer uso falla así (el mensaje está en `sqlalchemy/util/concurrency.py`):

```text
ImportError: The SQLAlchemy asyncio module requires that the Python 'greenlet' library is installed.  In order to ensure this dependency is available, use the 'sqlalchemy[asyncio]' install target:  'pip install sqlalchemy[asyncio]'
```

Si tus dependencias decían `sqlalchemy` a secas, al subir a la 2.1 es lo primero que se rompe.

## El puente: `greenlet_spawn` y `await_`

La idea del puente: desde código async lanzas la función síncrona en un greenlet hijo. Cuando necesita E/S, llama a `mi_await(corrutina)`, que **salta al padre** entregándole la corrutina. El padre, que está en una función `async`, hace el `await` de verdad (y el bucle atiende otras tareas mientras tanto) y salta de vuelta al hijo con el resultado. Para la función síncrona, `mi_await` fue una llamada bloqueante más. En versión de juguete:

```python
import asyncio
from greenlet import greenlet, getcurrent

class Puente(greenlet):
    es_puente = True

def mi_await(awaitable):
    actual = getcurrent()
    if not getattr(actual, "es_puente", False):
        raise RuntimeError("E/S fuera del puente")
    return actual.parent.switch(awaitable)   # entrega la corrutina al padre

async def mi_spawn(fn, *args):
    hijo = Puente(fn, getcurrent())
    resultado = hijo.switch(*args)           # corre hasta el primer mi_await
    while not hijo.dead:
        try:
            valor = await resultado          # el await de verdad
        except BaseException as e:
            resultado = hijo.throw(e)        # la excepción aparece en mi_await
        else:
            resultado = hijo.switch(valor)   # el hijo sigue con el resultado
    return resultado
```

Dos funciones **síncronas**, sin un solo `await`, se ejecutan intercaladas en el mismo bucle porque cada `mi_await` cede el control:

```python
orden = []

def consulta_sincrona(nombre, espera):
    orden.append(f"{nombre}: empieza")
    mi_await(asyncio.sleep(espera))           # parece bloqueante, pero cede el bucle
    orden.append(f"{nombre}: termina")
    return nombre.upper()

async def principal():
    return await asyncio.gather(mi_spawn(consulta_sincrona, "a", 0.02),
                                mi_spawn(consulta_sincrona, "b", 0.01))

print(asyncio.run(principal()))  # => ['A', 'B']
print(orden)  # => ['a: empieza', 'b: empieza', 'b: termina', 'a: termina']
try:
    consulta_sincrona("c", 0)
except RuntimeError as e:
    print(e)  # => E/S fuera del puente
```

La última llamada es tu primer `MissingGreenlet`: E/S sin que nadie lanzara la función con `mi_spawn`, sin padre async al que entregar la corrutina.

### La versión real

En la 2.1, el puente está en `sqlalchemy/util/concurrency.py` (en la 2.0 vivía en `util/_concurrency_py3k.py`). Es un **detalle interno**, no API pública, y puede cambiar. Las piezas son las de tu juguete:

- `_AsyncIoGreenlet` es tu `Puente`: un `greenlet` con `__sqlalchemy_greenlet_provider__ = True` que además copia el `gr_context` del padre, así que las `contextvars` (capítulo 21 de *Python por dentro*) de tu código async se ven dentro del ORM.
- `await_(awaitable)` es tu `mi_await`. En la 2.0 se llamaba `await_only`; la 2.1 lo renombró y eliminó `await_fallback` y el modo `async_fallback`. Fuera del puente, cierra la corrutina y lanza `MissingGreenlet`.
- `greenlet_spawn(fn, *args, _require_await=False, **kw)` es tu `mi_spawn`, con el mismo bucle `while not context.dead`. Con `_require_await=True` exige al menos un salto: si no lo hubo, el driver no era asíncrono y lanza `AwaitRequired`.
- `in_greenlet()` dice si estás dentro del puente.

```python
from sqlalchemy import exc
from sqlalchemy.util.concurrency import await_, greenlet_spawn, in_greenlet

def sincrona():
    return await_(asyncio.sleep(0, result="uno")) + await_(asyncio.sleep(0, result="dos"))

print(asyncio.run(greenlet_spawn(sincrona)))  # => unodos
try:
    sincrona()
except exc.MissingGreenlet:
    print("MissingGreenlet", in_greenlet())  # => MissingGreenlet False
```

## Del `await session.execute()` al driver

Sigue una consulta de principio a fin:

1. **`AsyncSession`** es un *proxy* (`ReversibleProxy`) de una `Session` normal, `async_session.sync_session`. Casi todos sus métodos son una línea: `await greenlet_spawn(self.sync_session.execute, statement, ...)`, y lo mismo `commit`, `get`, `refresh` o `close`.
2. Dentro del greenlet corre la `Session` de siempre: *autoflush*, compilación con caché (capítulo 12), pool y `Connection.execute`.
3. Abajo, el dialecto habla con un **adaptador** que imita la DBAPI síncrona (PEP 249, capítulo 10). Desde la 2.1, **todos los dialectos asíncronos** (asyncpg, psycopg, aiosqlite, aiomysql, asyncmy, aioodbc) usan el mismo, en `sqlalchemy/connectors/asyncio.py`: `AsyncAdapt_dbapi_connection` y `AsyncAdapt_dbapi_cursor`.
4. `AsyncAdapt_dbapi_cursor.execute()` es síncrono por fuera: `return await_(self._execute_async(operation, parameters))`. Ahí salta el greenlet al bucle.
5. `_execute_async` toma un `asyncio.Lock` de la conexión (`_execute_mutex`), espera el `execute` del driver y, si hay filas, **las lee todas** con `await cursor.fetchall()`. Por eso `result.all()` no necesita `await`.

Consecuencia: `execute` no hace *streaming*. Para un cursor de servidor que traiga filas por lotes, usa `stream()`/`stream_scalars()`, que devuelven un `AsyncResult` para `async for`; si pides `stream_results` a `execute`, `_ensure_sync_result` (en `ext/asyncio/result.py`) lo rechaza con `AsyncMethodRequired`.

Con un evento (capítulo 25) puedes ver que el Core corre dentro del puente y que las `contextvars` lo cruzan. Se registra en `engine.sync_engine`, el `Engine` síncrono que lo dispara:

```python
import contextvars
from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import create_async_engine

peticion = contextvars.ContextVar("peticion", default="-")

async def ver_por_dentro():
    engine = create_async_engine("sqlite+aiosqlite://")
    vistos = []

    @event.listens_for(engine.sync_engine, "before_cursor_execute")
    def anotar(conn, cursor, sql, params, contexto, many):
        vistos.append((sql, in_greenlet(), peticion.get()))

    peticion.set("req-42")
    async with engine.connect() as conn:
        await conn.execute(text("SELECT 1"))
    await engine.dispose()
    return vistos, type(engine.pool).__name__, engine.dialect.is_async

print(asyncio.run(ver_por_dentro()))  # => ([('SELECT 1', True, 'req-42')], 'StaticPool', True)
```

Con la base en memoria, el dialecto aiosqlite elige `StaticPool` (en `get_pool_class`) para que todo vea la misma base; con un fichero, `AsyncAdaptedQueuePool`, el `QueuePool` del capítulo 11 con una cola de asyncio en lugar de `threading.Lock`. Y un driver síncrono se rechaza al crear el motor:

```python
from sqlalchemy.exc import InvalidRequestError

try:
    create_async_engine("sqlite://")
except InvalidRequestError as e:
    print(e)  # => The asyncio extension requires an async driver to be used. The loaded 'pysqlite' is not async.
```

### Las excepciones del driver

aiosqlite lanza las de `sqlite3`, como en síncrono. asyncpg no sigue la PEP 249, así que su adaptador **emula** la jerarquía DBAPI con clases que heredan de `EmulatedDBAPIException` (nuevo en la 2.1) y deja el error original en `e.driver_exception`. psycopg 3 tiene excepciones DBAPI propias y no necesita emulación. En PostgreSQL 18, comprobado a mano:

```py
engine = create_async_engine("postgresql+psycopg://postgres:libro@127.0.0.1:55432/libro")
print(type(engine.dialect).__name__)  # PGDialectAsync_psycopg: elige la variante async sola
async with engine.connect() as conn:
    try:
        await conn.execute(text("SELECT 1/0"))
    except exc.DBAPIError as e:
        print(type(e).__name__, type(e.orig))   # DataError <class 'psycopg.errors.DivisionByZero'>
        print(e.driver_exception is e.orig)     # True: no hay emulación
```

`e.driver_exception` te da la excepción del driver con cualquier adaptador.

## La API en la práctica

Este es el modelo que usarás en el resto del capítulo. `AsyncAttrs` es una *mixin* que añade `awaitable_attrs` a todos los modelos:

```python
from sqlalchemy import ForeignKey, func, select
from sqlalchemy.orm import (DeclarativeBase, Mapped, WriteOnlyMapped, mapped_column,
                            relationship, selectinload)
from sqlalchemy.ext.asyncio import AsyncAttrs, async_sessionmaker

class Base(AsyncAttrs, DeclarativeBase):
    pass

class Autor(Base):
    __tablename__ = "c20_autores"
    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str]
    libros: Mapped[list["Libro"]] = relationship(back_populates="autor")
    resenas: WriteOnlyMapped["Resena"] = relationship()

class Libro(Base):
    __tablename__ = "c20_libros"
    id: Mapped[int] = mapped_column(primary_key=True)
    titulo: Mapped[str]
    autor_id: Mapped[int] = mapped_column(ForeignKey("c20_autores.id"))
    autor: Mapped[Autor] = relationship(back_populates="libros")

class Resena(Base):
    __tablename__ = "c20_resenas"
    id: Mapped[int] = mapped_column(primary_key=True)
    texto: Mapped[str]
    autor_id: Mapped[int] = mapped_column(ForeignKey("c20_autores.id"))

engine = create_async_engine("sqlite+aiosqlite:///c20.db")
Sesion = async_sessionmaker(engine)          # expire_on_commit=True, el valor por defecto

async def preparar():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    async with Sesion() as s:
        ana = Autor(nombre="Ana", libros=[Libro(titulo="Redes"), Libro(titulo="Pools")])
        s.add_all([ana, Autor(nombre="Luis", libros=[Libro(titulo="Locks")])])
        ana.resenas.add(Resena(texto="Clarísimo"))
        await s.commit()
    async with Sesion() as s:
        autores = (await s.scalars(select(Autor).options(selectinload(Autor.libros))
                                   .order_by(Autor.id))).all()
        return {a.nombre: [l.titulo for l in a.libros] for a in autores}

print(asyncio.run(preparar()))  # => {'Ana': ['Redes', 'Pools'], 'Luis': ['Locks']}
```

`create_all` es síncrono: `conn.run_sync(fn)` lo ejecuta dentro del puente con la `Connection` síncrona (más abajo, la sección sobre `run_sync`). `scalars(...)` lleva `await`, pero `.all()` no, porque las filas ya se leyeron. Y el fichero `c20.db` da un `AsyncAdaptedQueuePool` con conexiones independientes.

## `MissingGreenlet`: dónde se esconde la E/S

La regla, con su porqué: **la E/S solo puede ocurrir dentro de una llamada que esperas con `await`**, porque solo esas pasan por `greenlet_spawn`. Fuera, llega a `await_` sin puente y falla, envuelta en un `StatementError` (con el SQL) cuyo `orig` es el `MissingGreenlet`.

```python
async def tropezar():
    errores = []
    async with Sesion() as s:
        ana = await s.scalar(select(Autor).where(Autor.nombre == "Ana"))
        try:
            ana.libros                       # 1. carga perezosa
        except exc.StatementError as e:
            errores.append(type(e.orig).__name__)
        await s.commit()
        try:
            ana.nombre                       # 2. atributo expirado tras commit
        except exc.StatementError as e:
            errores.append(type(e.orig).__name__)
    return errores

print(asyncio.run(tropezar()))  # => ['MissingGreenlet', 'MissingGreenlet']
```

```text
sqlalchemy.exc.StatementError: (sqlalchemy.exc.MissingGreenlet) greenlet_spawn has not been called; can't call await_() here. Was IO attempted in an unexpected place?
[SQL: SELECT c20_libros.id, ... WHERE ? = c20_libros.autor_id]
```

Dónde aparece, de más a menos frecuente:

- **Relaciones perezosas** (`lazy="select"`, el valor por defecto) que no cargaste.
- **Atributos expirados** tras `commit()` (con `expire_on_commit=True`), `expire()` o un `rollback`.
- **Columnas diferidas** (`deferred()`, `load_only`).
- **Código que lee atributos sin que lo veas**: un `__repr__` con relaciones, un `model_validate(obj, from_attributes=True)` (capítulo 24), el `response_model` de FastAPI.
- Con la sesión ya cerrada, el error es otro: `DetachedInstanceError`.

Al revisar código async generado por IA, busca un `return obj` con `response_model` que incluye relaciones no cargadas, o un `__repr__` que las toca.

## Las salidas: cargar antes, esperar la carga o no cargar nunca

Cinco herramientas:

1. **Carga ansiosa** (`selectinload`, `joinedload`, capítulo 18): con `AsyncSession`, casi siempre la respuesta.
2. **`expire_on_commit=False`**: los objetos conservan sus valores tras el `commit` (capítulo 23 de *FastAPI por dentro*).
3. **`await obj.awaitable_attrs.relacion`**: carga perezosa explícita. Por dentro es `greenlet_spawn(getattr, self._instance, name)`: el mismo `getattr` que fallaba, pero dentro del puente.
4. **`await session.refresh(obj, ["relacion"])`**: recarga atributos concretos, también relaciones.
5. **`WriteOnlyMapped`**: una relación que **nunca** se carga entera. `autor.resenas.add(...)` encola inserciones y `autor.resenas.select()` te da un `select` que ejecutas tú. Encaja muy bien con async porque no esconde E/S.

```python
async def salidas():
    async with Sesion(expire_on_commit=False) as s:
        ana = await s.scalar(select(Autor).where(Autor.nombre == "Ana"))
        libros = await ana.awaitable_attrs.libros              # 3
        resenas = (await s.scalars(ana.resenas.select())).all()  # 5
        await s.commit()
        nombre = ana.nombre                                    # 2: sin SELECT
        luis = await s.scalar(select(Autor).where(Autor.nombre == "Luis"))
        await s.refresh(luis, ["libros"])                      # 4
        return [l.titulo for l in libros], resenas[0].texto, nombre, len(luis.libros)

print(asyncio.run(salidas()))  # => (['Redes', 'Pools'], 'Clarísimo', 'Ana', 1)
```

Como red de seguridad, `lazy="raise"` (o `raiseload("*")` en la consulta) convierte la carga perezosa en un error inmediato, también en síncrono, que nombra la relación: `'Autor.libros' is not available due to lazy='raise'`. Con él, `awaitable_attrs` también falla (es el mismo `getattr`), pero `refresh` y la carga ansiosa funcionan.

## `run_sync`: código síncrono dentro de async

`AsyncSession.run_sync(fn, *args)` (y el de `AsyncConnection`) ejecuta una función síncrona tuya dentro del puente, pasándole la `Session` síncrona. Dentro vale todo, cargas perezosas incluidas.

```python
from sqlalchemy.orm import Session

def informe(sesion: Session) -> list[str]:
    # código síncrono de siempre: la carga perezosa de .libros funciona
    autores = sesion.scalars(select(Autor).order_by(Autor.id)).all()
    return [f"{a.nombre}: {len(a.libros)}" for a in autores]

async def usar_run_sync():
    async with Sesion() as s:
        return await s.run_sync(informe)

print(asyncio.run(usar_run_sync()))  # => ['Ana: 2', 'Luis: 1']
```

Ese informe hace tres consultas: el N+1 del capítulo 18, silencioso otra vez. `run_sync` sirve para reutilizar código síncrono, para `create_all` y para el `Inspector` (capítulo 13), pero no para esquivar `MissingGreenlet`: escondería las consultas que el error te enseñaba. Y **no es un hilo**: corre en el hilo del bucle y solo cede en las E/S, así que el trabajo de CPU dentro bloquea el bucle (capítulo 21 de *Python por dentro*).

## Una sesión por tarea

Una `AsyncSession` **no es segura entre tareas**, igual que una `Session` entre hilos (capítulo 15). El error típico del código generado por IA es "acelerar" consultas con `gather` sobre la misma sesión:

```py
async with Sesion() as s:
    usuarios, pedidos = await asyncio.gather(
        s.execute(select(Usuario)), s.execute(select(Pedido)))   # MAL
```

Si la sesión aún no tenía conexión, la segunda tarea encuentra la transacción a medio abrir. En mis pruebas con la 2.1.9 y aiosqlite:

```text
sqlalchemy.exc.InvalidRequestError: This session is provisioning a new connection; concurrent operations are not permitted
```

Y la sesión queda rota (`IllegalStateChangeError` al cerrarla). Si **ya** tenía conexión, el `gather` "funciona", pero las dos consultas van por la misma conexión, en fila por el `_execute_mutex` del adaptador: no ganas nada y compartes transacción y mapa de identidad entre dos tareas. La regla: **una `AsyncSession` por tarea**; para concurrencia real, una sesión (y una conexión) en cada una.

Con FastAPI, la dependencia con `yield` del capítulo 23 de *FastAPI por dentro* ya da una sesión por petición. Lo que añade este capítulo:

- **Las tareas en segundo plano** (capítulo 22 de *FastAPI por dentro*) se ejecutan con la sesión de la petición ya cerrada: abre una nueva dentro de la tarea.
- **`async_scoped_session`** existe (con `scopefunc=asyncio.current_task`), pero te obliga a llamar a `remove()` al final de cada tarea o el registro se queda con sesiones de tareas ya terminadas. Pasar la sesión explícitamente, como hace una dependencia, es más sencillo.
- **La cancelación** puede llegar mientras la sesión se cierra. Desde la 2.1.2, los `async with` esperan a que el cierre termine antes de propagarla (`_run_to_completion` en `ext/asyncio/base.py`, con `asyncio.shield`), para que la conexión no vuelva después a un pool ya cerrado. Usa siempre `async with`, no `close()` a mano.
- **Varias bases de datos**: la 2.1 añade `AsyncSession.get_async_bind()`, `bind_mapper()` y `bind_table()`.

## Cuándo no compensa

async no acelera una consulta: hace que, **mientras una petición espera a la base de datos, el proceso atienda otras** sin un hilo por cada una. Compensa con mucha concurrencia y latencia de red (PostgreSQL en otra máquina, cientos de clientes).

El puente cuesta poco: en mis pruebas (CPython 3.14 y 3.15), un viaje `await_` a una corrutina trivial costaba unos 0,7 µs frente a 0,07 µs de un `await` directo, nada frente a una E/S real. Lo que cuesta es el driver. aiosqlite no es asíncrono de verdad: ejecuta cada llamada a SQLite en un **hilo propio**. Leyendo una fila por clave primaria 3.000 veces, la sesión síncrona tardaba unos 63 µs por consulta, la async unos 230 µs y `run_sync` unos 200 µs, porque el salto de hilo seguía ahí. Con SQLite, async es para tests o prototipos de una app async, no por rendimiento.

Y async no da más conexiones: con `pool_size=5, max_overflow=0`, diez tareas que ejecutan `SELECT pg_sleep(0.2)` en PostgreSQL tardan 0,4 s, dos tandas de cinco. El límite lo pone el pool (capítulos 11 y 25).

| Situación | Mejor opción |
|---|---|
| Endpoints `def`, tráfico moderado | Sesión síncrona en el pool de hilos de FastAPI |
| Endpoints `async def` que llaman a otras APIs y a la base de datos | `AsyncSession` con asyncpg o psycopg |
| SQLite | Síncrono, salvo para probar una app que ya es async |
| Código síncrono heredado dentro de una app async | `run_sync` como transición, no como norma |

Mezclar es normal: sesión async para la API y síncrona para scripts y migraciones (capítulo 22).

```python
async def cerrar():
    await engine.dispose()

asyncio.run(cerrar())
```

## Resumen

- SQLAlchemy ejecuta el ORM síncrono dentro de un **greenlet**, una función con pila propia que cede el control desde cualquier profundidad.
- `greenlet_spawn` lanza el código síncrono; `await_` salta al padre, que hace el `await` real. Es interno (`sqlalchemy/util/concurrency.py`).
- En la 2.1: greenlet ya no se instala por defecto (`sqlalchemy[asyncio]`), `await_only` es `await_`, no hay `async_fallback` y todos los dialectos async comparten el adaptador de `connectors/asyncio.py`.
- `AsyncSession` es un proxy de `Session`; los eventos van en `engine.sync_engine`. `execute` lee todas las filas; para *streaming*, `stream()`.
- `MissingGreenlet` es "E/S fuera de un `await`": cargas perezosas, atributos expirados, columnas diferidas.
- Salidas: carga ansiosa, `expire_on_commit=False`, `awaitable_attrs`, `refresh` y `WriteOnlyMapped`; `lazy="raise"` como red.
- `run_sync` no es un hilo y puede esconder N+1. Una `AsyncSession` por tarea.
- async compensa con mucha concurrencia y latencia de red; no acelera consultas ni da más conexiones, y con aiosqlite es más lento.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Con la sesión síncrona, <code>print(autor)</code> con un <code>__repr__</code> que muestra <code>len(self.libros)</code> funciona. Con <code>AsyncSession</code>, falla con <code>MissingGreenlet</code>. Explica la cadena de llamadas que lleva al error.</summary>

`print` llama a `__repr__`, que lee `self.libros`. El `__get__` del `InstrumentedAttribute` (capítulo 14) ve la colección sin cargar y llama a la estrategia perezosa, que ejecuta un `SELECT` con la `Session` síncrona interna, hasta el cursor del adaptador: `await_(self._execute_async(...))`. `await_` mira `getcurrent()`: es el greenlet principal, no un `_AsyncIoGreenlet`, porque nadie pasó por `greenlet_spawn`. Sin padre async al que entregar la corrutina, lanza `MissingGreenlet`, envuelto en un `StatementError`.

En síncrono no hay puente: el driver bloquea el hilo y el `__repr__` "funciona", con una consulta por cada `print`. Solución: que el `__repr__` muestre solo columnas, o que compruebe `"libros" in inspect(self).unloaded`.
</details>

<details class="ej" markdown="1">
<summary>2. Amplía el puente de juguete para que, como <code>greenlet_spawn(_require_await=True)</code>, lance un error si la función síncrona terminó sin hacer ninguna E/S.</summary>

Basta con anotar si el bucle `while` se ejecutó al menos una vez:

```python
async def mi_spawn_estricto(fn, *args):
    hijo = Puente(fn, getcurrent())
    resultado = hijo.switch(*args)
    hubo_salto = False
    while not hijo.dead:
        hubo_salto = True
        try:
            valor = await resultado
        except BaseException as e:
            resultado = hijo.throw(e)
        else:
            resultado = hijo.switch(valor)
    if not hubo_salto:
        raise RuntimeError("se esperaba E/S asíncrona y no la hubo")
    return resultado

def sin_es():
    return 42

try:
    asyncio.run(mi_spawn_estricto(sin_es))
except RuntimeError as e:
    print(e)  # => se esperaba E/S asíncrona y no la hubo
print(asyncio.run(mi_spawn_estricto(lambda: mi_await(asyncio.sleep(0, result=7)))))  # => 7
```

`AsyncConnection.execute` lo usa para detectar un driver que no es asíncrono de verdad: si hiciera la E/S bloqueando, no habría ningún `await_` y el bucle se habría bloqueado sin que nadie se enterase. `run_sync` usa `_require_await=False`, porque tu función puede no hacer E/S.
</details>

<details class="ej" markdown="1">
<summary>3. Un endpoint async devuelve un pedido con sus líneas. En los tests funciona; en producción a veces da <code>MissingGreenlet</code> y otras veces no. El código es <code>pedido = await db.get(Pedido, id)</code> y <code>return pedido</code>, con <code>response_model=PedidoConLineas</code>. ¿Por qué es intermitente y cómo lo arreglas?</summary>

`db.get` mira primero el **mapa de identidad** (capítulo 15). Si el pedido ya estaba en la sesión con sus líneas cargadas (otra dependencia lo consultó antes), lo devuelve sin E/S. Si no, hace un `SELECT` solo de `pedidos`, y cuando FastAPI lee `pedido.lineas` para validar `PedidoConLineas` (capítulo 24), la carga perezosa ocurre fuera del puente: `MissingGreenlet`. En los tests funciona porque el pedido se creó en la misma sesión y las líneas siguen en memoria.

El arreglo es declarar qué necesitas en la consulta, para que no dependa del estado de la sesión:

```py
pedido = await db.scalar(
    select(Pedido).where(Pedido.id == id).options(selectinload(Pedido.lineas)))
```

Ojo con `db.get(Pedido, id, options=[selectinload(Pedido.lineas)])`: si el pedido ya está en el mapa de identidad, `get` lo devuelve sin consultar y **sin aplicar las opciones** (en mis pruebas con la 2.1.9, `inspect(pedido).unloaded` seguía conteniendo `'lineas'`). Un `select` siempre va a la base de datos, y el cargador ansioso rellena lo que el objeto existente tenía sin cargar. Y para que el fallo sea determinista también en los tests, pon `lazy="raise"` en `Pedido.lineas`.
</details>
