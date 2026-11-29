# Bases de datos con FastAPI

FastAPI no sabe nada de bases de datos. No trae ORM, ni pool, ni transacciones: los pones tú, normalmente con SQLAlchemy, y los enchufas con piezas que ya conoces: dependencias con `yield` (capítulo 13), el lifespan (capítulo 14) y los modelos de respuesta (capítulo 11). Por eso los bugs de datos de una API con FastAPI no suelen estar en el ORM, sino en la costura: una sesión compartida entre peticiones, un `commit` que se ejecuta cuando el cliente ya recibió un 201, o un listado que lanza cien consultas sin que nadie lo note.

Este capítulo recorre esa costura con SQLAlchemy 2.1 y SQLite en memoria. El ORM a fondo (mapeos, migraciones con Alembic) es otro libro.

## Engine, pool y sesión: tres cosas distintas

`create_engine(url)` no abre ninguna conexión: crea un **engine**, que habla el dialecto de tu base de datos y contiene un **pool**. Las conexiones se abren bajo demanda y, al cerrarlas, vuelven al pool, porque abrir una a PostgreSQL cuesta un viaje TCP, un *handshake* TLS y una autenticación.

La **sesión** (`Session`) es la *unidad de trabajo* del ORM: recuerda los objetos cargados (el *identity map*), acumula cambios y los envía en un `flush`. Toma una conexión del pool **la primera vez que la necesita** y la devuelve con `commit`, `rollback` o `close`.

La regla: **un engine por proceso, una sesión por petición**. El engine es caro y seguro entre hilos; la sesión es barata y **no** lo es. Una sesión global mezcla los cambios de un usuario con los de otro.

## El pool por dentro

El pool por defecto de casi todos los dialectos es `QueuePool`, con `pool_size=5`, `max_overflow=10` y `pool_timeout=30` (míralo en `QueuePool.__init__`, en `sqlalchemy/pool/impl.py`): hasta 5 conexiones abiertas, 10 más temporales con carga y, si las 15 están ocupadas, la siguiente **espera hasta 30 segundos** y falla. Con un pool diminuto se ve enseguida:

```python
from sqlalchemy import create_engine, exc, text
from sqlalchemy.pool import QueuePool

engine = create_engine("sqlite://", poolclass=QueuePool,
                       pool_size=2, max_overflow=1, pool_timeout=0.1)
conexiones = [engine.connect() for _ in range(3)]
print(engine.pool.checkedout())  # => 3

try:
    engine.connect()
except exc.TimeoutError as e:
    print(str(e).split(" (")[0])  # => QueuePool limit of size 2 overflow 1 reached, connection timed out, timeout 0.10

conexiones[0].close()  # vuelve al pool, no se cierra
print(engine.pool.checkedout())  # => 2
```

Conéctalo con el capítulo 4: los endpoints `def` corren en el pool de hilos de AnyIO, de 40 hilos. Si 40 peticiones síncronas retienen una conexión cada una, 25 esperan; el síntoma son latencias que saltan a 30 segundos y acaban en `TimeoutError`. Hay que **devolver pronto la conexión**.

SQLite en memoria tiene una trampa: cada conexión a `sqlite://` es **una base de datos distinta**. SQLAlchemy usa por defecto `SingletonThreadPool` (una conexión por hilo), así que si creas las tablas en un hilo y consultas desde otro obtienes `no such table`. Como FastAPI usa varios hilos, en ejemplos y tests (capítulo 24) se usa `StaticPool` (**una única conexión**) con `check_same_thread=False`, para que `sqlite3` acepte usarla desde otro hilo.

## Una sesión por petición con `yield`

Los modelos del ORM, con el estilo tipado de SQLAlchemy 2:

```python
from sqlalchemy import ForeignKey, String, select
from sqlalchemy.orm import (DeclarativeBase, Mapped, Session, mapped_column,
                            relationship, sessionmaker)
from sqlalchemy.pool import StaticPool

class Base(DeclarativeBase):
    pass

class Autor(Base):
    __tablename__ = "autores"
    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100), unique=True)
    libros: Mapped[list["Libro"]] = relationship(back_populates="autor")

class Libro(Base):
    __tablename__ = "libros"
    id: Mapped[int] = mapped_column(primary_key=True)
    titulo: Mapped[str]
    autor_id: Mapped[int] = mapped_column(ForeignKey("autores.id"))
    autor: Mapped[Autor] = relationship(back_populates="libros")
```

El engine, una fábrica de sesiones y la dependencia:

```python
from typing import Annotated
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, ConfigDict

engine = create_engine("sqlite://", poolclass=StaticPool,
                       connect_args={"check_same_thread": False})
Base.metadata.create_all(engine)
SessionLocal = sessionmaker(engine, expire_on_commit=False)

def get_db():
    with SessionLocal() as session:
        yield session

DB = Annotated[Session, Depends(get_db)]

class AutorCrear(BaseModel):
    nombre: str

class AutorLeer(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nombre: str

app = FastAPI()

@app.post("/autores", status_code=201)
def crear_autor(datos: AutorCrear, db: DB) -> AutorLeer:
    autor = Autor(nombre=datos.nombre)
    db.add(autor)
    db.commit()
    return autor

@app.get("/autores/{autor_id}")
def leer_autor(autor_id: int, db: DB) -> AutorLeer:
    return db.get(Autor, autor_id)

client = TestClient(app)
r = client.post("/autores", json={"nombre": "Ursula K. Le Guin"})
print(r.status_code, r.json())  # => 201 {'id': 1, 'nombre': 'Ursula K. Le Guin'}
print(client.get("/autores/1").json())  # => {'id': 1, 'nombre': 'Ursula K. Le Guin'}
```

Por dentro, `solve_dependencies` (capítulo 12) envuelve el generador síncrono `get_db` con `contextmanager_in_threadpool` (en `fastapi/concurrency.py`): la parte hasta el `yield` corre en un hilo del pool y el endpoint `def` quizá en otro, así que la sesión no puede atarse a un hilo. Al terminar, el `with` cierra la sesión aunque haya excepción, y la conexión vuelve al pool.

`expire_on_commit=False` merece explicación. Por defecto, tras un `commit`, SQLAlchemy **expira** los objetos de la sesión: el siguiente acceso a un atributo lanza un `SELECT` para recargarlo, por si otro proceso lo cambió. En una API, justo después del `commit` serializas el objeto; recargarlo es una consulta inútil y, en async, un error, como verás.

## Transacciones: dónde va el `commit`

Arriba, el endpoint (o mejor, la capa de servicio, capítulo 25) hace `db.commit()`. Lo tentador es que lo haga la dependencia, con `rollback` si hay excepción, que es lo que hace `sessionmaker.begin()`:

```python
def get_db_tx():
    with SessionLocal.begin() as session:  # commit al salir; rollback si hay excepción
        yield session
```

El problema es **cuándo** se ejecuta esa salida: desde la 0.118, por defecto, **después de enviar la respuesta**. En `request_response` (`fastapi/routing.py`) se hace `await response(scope, receive, send)` dentro de la pila de salida de la petición, que se cierra después. Si el `commit` falla, el cliente ya tiene su 201:

```python
app2 = FastAPI()

@app2.post("/autores", status_code=201)
def crear_mal(datos: AutorCrear, db: Annotated[Session, Depends(get_db_tx)]) -> dict:
    db.add(Autor(nombre=datos.nombre))
    return {"ok": True}

@app2.post("/v2/autores", status_code=201)
def crear_bien(datos: AutorCrear,
               db: Annotated[Session, Depends(get_db_tx, scope="function")]) -> dict:
    db.add(Autor(nombre=datos.nombre))
    return {"ok": True}

c2 = TestClient(app2, raise_server_exceptions=False)
repetido = {"nombre": "Ursula K. Le Guin"}  # viola la restricción unique
r = c2.post("/autores", json=repetido)
print(r.status_code, r.json())  # => 201 {'ok': True}
r = c2.post("/v2/autores", json=repetido)
print(r.status_code, r.text)  # => 500 Internal Server Error
```

En el primer caso, el `IntegrityError` salta con la respuesta ya enviada: el cliente cree que el autor existe y no es así. Con `scope="function"` (0.121), la salida se ejecuta al volver el endpoint, **antes** de responder, y el error es un 500 de verdad (o un 409, con un manejador, capítulo 17). Así que: `commit` explícito o `scope="function"`. Y deja el `rollback` al `with`; si capturas con `except`, tienes que relanzar (capítulo 13).

## El problema N+1

Es el bug de rendimiento más común con un ORM, y en FastAPI se esconde porque ocurre **durante la serialización**. Cuenta las consultas de un listado con un *event listener*: SQLAlchemy emite `before_cursor_execute` antes de cada sentencia.

```python
from sqlalchemy import event
from sqlalchemy.orm import joinedload, selectinload

consultas = []

@event.listens_for(engine, "before_cursor_execute")
def contar(conn, cursor, statement, parameters, context, executemany):
    consultas.append(statement)

with SessionLocal.begin() as s:  # tres autores más, con dos libros cada uno
    for nombre in ["Pratchett", "Jemisin", "Chiang"]:
        s.add(Autor(nombre=nombre,
                    libros=[Libro(titulo=f"{nombre} {n}") for n in (1, 2)]))

class LibroLeer(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    titulo: str

class AutorConLibros(AutorLeer):
    libros: list[LibroLeer]

@app.get("/autores")
def listar(db: DB) -> list[AutorConLibros]:
    return db.scalars(select(Autor)).all()

consultas.clear()
r = client.get("/autores")
print(len(r.json()), len(consultas))  # => 4 5
```

Cuatro autores, cinco consultas: una para los autores y **otra por cada autor**. El endpoint solo hace un `SELECT`; las otras las lanza Pydantic al leer `autor.libros` para construir `AutorConLibros`, porque las relaciones son perezosas por defecto (`lazy="select"`). Con una página de 100 serían 101 viajes a la base de datos. Al revisar código generado por IA, es de lo primero que hay que buscar: un modelo de respuesta con una lista anidada sobre un `select` sin opciones de carga.

La solución es la **carga ansiosa**: decirle a la consulta de antemano qué relaciones vas a necesitar.

```python
@app.get("/v2/autores")
def listar_select(db: DB) -> list[AutorConLibros]:
    return db.scalars(select(Autor).options(selectinload(Autor.libros))).all()

@app.get("/v3/autores")
def listar_join(db: DB) -> list[AutorConLibros]:
    stmt = select(Autor).options(joinedload(Autor.libros))
    return db.scalars(stmt).unique().all()

consultas.clear()
print(len(client.get("/v2/autores").json()), len(consultas))  # => 4 2
consultas.clear()
print(len(client.get("/v3/autores").json()), len(consultas))  # => 4 1
print("JOIN" in consultas[0])  # => True
```

- `selectinload` lanza una segunda consulta, `SELECT … FROM libros WHERE autor_id IN (…)`, con todos los ids de golpe: dos consultas, sea cual sea el tamaño de la página. Es la opción razonable para colecciones.
- `joinedload` lo resuelve con un `LEFT OUTER JOIN`, pero repite las columnas del autor en cada fila de libro; por eso exige `.unique()` al cargar una colección (sin él lanza `InvalidRequestError`). Brilla en relaciones muchos-a-uno, como `Libro.autor`.

Para que no vuelva: `lazy="raise"` en la relación convierte toda carga perezosa en una excepción, y un contador en un test ("como mucho 2 consultas", ejercicio 2) detecta regresiones.

## Async: `AsyncSession` y aiosqlite

Con endpoints `async def`, una sesión síncrona bloquearía el bucle en cada consulta (capítulo 4). `sqlalchemy.ext.asyncio` usa drivers asíncronos (asyncpg o psycopg 3 para PostgreSQL, aiosqlite para SQLite) y necesita `greenlet` (`pip install sqlalchemy[asyncio]`), porque no reescribe el ORM: lo ejecuta dentro de un **greenlet**. Cuando el ORM necesita E/S, el greenlet salta al bucle de eventos, hace el `await` del driver y vuelve. La consecuencia: **la E/S solo puede ocurrir dentro de una llamada que esperas con `await`**.

Con los mismos modelos, declarando `class Base(AsyncAttrs, DeclarativeBase)`, la app queda así:

```py
from sqlalchemy.ext.asyncio import (AsyncAttrs, AsyncSession,
                                    async_sessionmaker, create_async_engine)

engine = create_async_engine("sqlite+aiosqlite://")  # en memoria: StaticPool
SessionAsync = async_sessionmaker(engine, expire_on_commit=False)

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()

async def get_db() -> AsyncIterator[AsyncSession]:
    async with SessionAsync() as session:
        yield session

DB = Annotated[AsyncSession, Depends(get_db)]
app = FastAPI(lifespan=lifespan)

@app.post("/autores", status_code=201)
async def crear(datos: AutorCrear, db: DB) -> AutorLeer:
    autor = Autor(nombre=datos.nombre, libros=[Libro(titulo="Un mago de Terramar")])
    db.add(autor)
    await db.commit()
    return autor

@app.get("/autores/{autor_id}")
async def leer(autor_id: int, db: DB) -> AutorConLibros:
    return await db.get(Autor, autor_id, options=[selectinload(Autor.libros)])
```

El dialecto aiosqlite elige `StaticPool` él solo para la memoria (`get_pool_class` en `sqlalchemy/dialects/sqlite/aiosqlite.py`). Y hay dos consultas escondidas que romperían todo: sin `expire_on_commit=False`, devolver `autor` tras el `commit` obligaría a recargar `nombre` al serializar; sin `selectinload`, serializar `libros` dispararía una carga perezosa. Ninguno de los dos accesos lleva `await`, y el resultado es este error (dentro de FastAPI, envuelto en un `ResponseValidationError`):

```text
sqlalchemy.exc.StatementError: (sqlalchemy.exc.MissingGreenlet) greenlet_spawn has not
been called; can't call await_() here. Was IO attempted in an unexpected place?
```

Para un acceso puntual, `AsyncAttrs` permite esperar la carga perezosa: `libros = await autor.awaitable_attrs.libros`.

¿Síncrono o async? Sesión async si tus endpoints son `async def`; con endpoints `def`, la síncrona va bien en el pool de hilos, dimensionando juntos hilos (40) y conexiones (15).

## Modelos de Pydantic separados de los del ORM

`Autor` es la tabla; `AutorCrear`, `AutorLeer` y `AutorConLibros`, el contrato de la API. No es duplicación: la tabla cambia con el almacenamiento y el contrato con lo que prometes a clientes que no controlas. Con un solo modelo, cada migración es un cambio de API. Y está la seguridad, en las dos direcciones:

```python
class Usuario(Base):
    __tablename__ = "usuarios"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str]
    password_hash: Mapped[str]
    es_admin: Mapped[bool] = mapped_column(default=False)

class UsuarioCrear(BaseModel):
    email: str
    password: str

class UsuarioPublico(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str

u = Usuario(id=7, email="ana@example.com", password_hash="$argon2id$...", es_admin=True)
print(UsuarioPublico.model_validate(u).model_dump())  # => {'id': 7, 'email': 'ana@example.com'}

peticion = {"email": "eva@example.com", "password": "s3creta", "es_admin": True}
print(UsuarioCrear.model_validate(peticion).model_dump())  # => {'email': 'eva@example.com', 'password': 's3creta'}
```

- **Salida**: `from_attributes=True` deja a Pydantic leer atributos en vez de claves, y FastAPI lo usa al validar lo que devuelves (capítulo 11). Con un modelo que reflejara la tabla entera, el hash saldría en el JSON.
- **Entrada**: `UsuarioCrear` ignora `es_admin` (con `extra="forbid"` darías un 422). Con `Usuario(**await request.json())`, un cliente podría hacerse administrador: es el *mass assignment*. Construye la fila campo a campo en el servicio.

## SQLModel, en una línea

SQLModel, del autor de FastAPI y usado en su tutorial oficial, une las dos cosas: una clase `class Heroe(SQLModel, table=True)` es a la vez modelo de SQLAlchemy y de Pydantic. Por debajo sigue siendo SQLAlchemy (engine, pool, sesión y N+1 funcionan igual), y su propia documentación acaba recomendando varios modelos (base, creación, público) por los motivos de la sección anterior.

## Resumen

- El **engine** es uno por proceso y contiene el **pool**; la **sesión** es la unidad de trabajo, una por petición, y no se comparte entre hilos ni tareas.
- `QueuePool` por defecto: 5 conexiones, 10 de desborde y 30 s de espera. Con endpoints `def` (40 hilos) puedes agotarlo: devuelve pronto las conexiones.
- SQLite en memoria es una base de datos por conexión: en tests con varios hilos, `StaticPool` y `check_same_thread=False`.
- Si haces el `commit` tras el `yield` de la dependencia, con el `scope` por defecto ocurre **después de enviar la respuesta**: usa `scope="function"` o haz el `commit` explícito.
- En async, la E/S solo ocurre dentro de un `await`: `expire_on_commit=False` y carga ansiosa, o tendrás `MissingGreenlet`.
- El **N+1** aparece al serializar relaciones perezosas. Cuéntalo con `before_cursor_execute`; arréglalo con `selectinload` (colecciones) o `joinedload` (muchos-a-uno); `lazy="raise"` lo impide de raíz.
- Los modelos de Pydantic son el contrato; los del ORM, el almacenamiento. Separarlos evita filtrar campos y el *mass assignment*.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Con la sesión síncrona, devolver un objeto tras <code>commit()</code> con <code>expire_on_commit=True</code> funciona (con una consulta de más). Con la async, falla. ¿Por qué?</summary>

Tras el `commit`, los atributos quedan expirados, y cuando Pydantic lee `autor.nombre` para validar el retorno se dispara un `SELECT`. En síncrono, la consulta bloquea el hilo del pool y listo: un viaje de más. En async, ese `SELECT` necesita un `await` sobre el driver, y un acceso a atributo no lo es: el greenlet del ORM solo salta al bucle dentro de llamadas que esperas (`await db.commit()`, `await db.execute(...)`), y fuera lanza `MissingGreenlet`. Por eso `expire_on_commit=False` es casi obligatorio en async; si necesitas recargar, usa `await db.refresh(autor)`.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un gestor de contexto <code>contar_consultas(engine)</code> que cuente las sentencias SQL dentro del <code>with</code> y quite el listener al salir. Úsalo para comprobar que <code>/v2/autores</code> no tiene N+1.</summary>

`event.listen` y `event.remove` son la versión sin decorador de `@event.listens_for`; quitar el listener en el `finally` evita que cada test añada uno más al engine.

```python
from contextlib import contextmanager

@contextmanager
def contar_consultas(eng):
    sentencias = []
    def al_ejecutar(conn, cursor, statement, parameters, context, executemany):
        sentencias.append(statement)
    event.listen(eng, "before_cursor_execute", al_ejecutar)
    try:
        yield sentencias
    finally:
        event.remove(eng, "before_cursor_execute", al_ejecutar)

with contar_consultas(engine) as qs:
    client.get("/v2/autores")
print(len(qs) <= 2)  # => True

client.get("/autores")  # fuera del with: ya no se cuenta
print(len(qs))  # => 2
```

En tu suite, `assert len(qs) <= 2` (con varios autores creados) convierte el N+1 en un test que falla.
</details>

<details class="ej" markdown="1">
<summary>3. Un endpoint <code>def crear_pedido</code> abre la sesión, inserta el pedido, llama por HTTP a la pasarela de pago (2 s) y hace <code>commit</code>. Con carga, todas las peticiones, también las que no tocan pedidos, tardan 30 s y fallan. Explica la cadena y cómo lo arreglarías.</summary>

El `INSERT` toma una conexión y la retiene hasta el `commit`, durante los 2 s de la pasarela. Con 15 conexiones, a partir de unos 7 pedidos por segundo todas esperan a la pasarela; cualquier otra petición que use la base de datos espera `pool_timeout` (30 s) y falla. Y como el endpoint es `def`, cada espera ocupa uno de los 40 hilos, así que se atascan hasta endpoints síncronos sin base de datos.

El arreglo de fondo es **no hacer E/S externa con una transacción abierta**: guarda el pedido como "pendiente" y haz `commit`, llama a la pasarela (con *timeout*) y actualiza el estado en otra transacción corta; si hay reintentos, a una cola (capítulo 22). Subir `pool_size` es lo último, y el límite real es el `max_connections` de PostgreSQL repartido entre los workers (capítulo 26).
</details>
