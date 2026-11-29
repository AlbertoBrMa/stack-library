# Testing por dentro

`client.get("/items")` en un test parece magia: sin servidor ni puerto, la petición pasa por el middleware, el router, las dependencias y la serialización, igual que en producción. Casi siempre funciona, hasta que el lifespan no se ejecuta, un pool async se queja de "otro bucle de eventos", una excepción aparece en el test en vez de un 500, o los datos de un test se cuelan en el siguiente.

Todo eso se entiende al ver qué hay debajo: un cliente HTTP (de httpx2) con un transporte que, en lugar de abrir un socket, construye el `scope` ASGI (capítulo 3) y llama a tu app en un bucle de eventos que vive en otro hilo. Lo vas a desmontar, construir uno propio y luego ver `AsyncClient` con `ASGITransport`, `dependency_overrides`, el lifespan y una base de datos de prueba que se limpia sola. Los fundamentos de pytest están en el capítulo 19 de *Python por dentro*.

## `TestClient` es un cliente de httpx2

`fastapi.testclient.TestClient` no es de FastAPI: el módulo entero es una línea que reexporta el de Starlette (`starlette/testclient.py`). Y ese `TestClient` es una subclase de `Client` de **httpx2**, la siguiente generación de httpx (se desarrolla en la organización de Pydantic en GitHub). En la 1.10, `starlette/testclient.py` empieza con `import httpx2 as httpx`; si no está, recurre a `httpx` con un `StarletteDeprecationWarning`. `fastapi[standard]` instala los dos, y la API es la misma, así que lo que sigue vale para ambos.

```python
import asyncio
import threading
import httpx2
from fastapi.testclient import TestClient

async def eco(scope, receive, send):  # una app ASGI sin framework
    mensaje = await receive()
    datos = {k: scope[k] for k in ("method", "path", "query_string", "client", "server")}
    datos["cuerpo"] = mensaje["body"]
    await send({"type": "http.response.start", "status": 200, "headers": []})
    await send({"type": "http.response.body", "body": repr(datos).encode()})

client = TestClient(eco)
print([f"{k.__module__}.{k.__name__}" for k in type(client).__mro__][:2])  # => ['starlette.testclient.TestClient', 'httpx2.Client']
print(type(client._transport).__name__, client.base_url)  # => _TestClientTransport http://testserver
print(client.post("/eco?x=1", json={"a": 1}).text)  # => {'method': 'POST', 'path': '/eco', 'query_string': b'x=1', 'client': ('testclient', 50000), 'server': ['testserver', 80], 'cuerpo': b'{"a":1}'}
```

httpx2, como httpx, separa el **cliente** (cabeceras, cookies, redirecciones, `base_url`) del **transporte**, que es quien de verdad envía una `httpx.Request` y devuelve una `Response`. Normalmente el transporte abre una conexión TCP. `TestClient` le pasa a `httpx2.Client` un `_TestClientTransport`, cuyo `handle_request` hace tres cosas:

1. **Traduce la petición a un `scope`**, con valores inventados para lo que no existe sin red: por eso `request.client.host` vale `"testclient"` y el host es `testserver`.
2. **Construye `receive` y `send`**: `receive` entrega el cuerpo en un `http.request`; `send` recoge `http.response.start` y los `http.response.body`.
3. **Ejecuta la app** y monta una `httpx2.Response` con lo recogido.

Todo lo demás es httpx2: `client.cookies`, `client.stream(...)` o `follow_redirects` (que `TestClient` activa por defecto, al revés que httpx2).

## El portal de AnyIO: async desde un test síncrono

El paso 3 tiene un problema: tu test es una función normal y la app es una corrutina. Alguien tiene que ejecutar un bucle de eventos. `TestClient` usa un **portal bloqueante** de AnyIO: `anyio.from_thread.start_blocking_portal()` arranca un bucle en **un hilo nuevo**, y `portal.call(funcion, *args)` envía una corrutina a ese bucle y bloquea el hilo que llama hasta tener el resultado.

```python
import anyio
from anyio.from_thread import start_blocking_portal

async def doble(x):
    await anyio.sleep(0.01)
    return threading.current_thread() is threading.main_thread(), x * 2

with start_blocking_portal() as portal:
    print(portal.call(doble, 21))  # => (False, 42)
```

La corrutina corre fuera del hilo principal, pero quien la llama la ve como una función síncrona. La pregunta importante es **cuándo se crea el portal**, y lo decide `_portal_factory` en `TestClient`: si el cliente está dentro de un `with`, reutiliza el portal que abrió `__enter__`; si no, **abre uno nuevo para cada petición**, con su hilo y su bucle, y lo cierra al terminar.

```python
from fastapi import FastAPI

app = FastAPI()
bucles = []

@app.get("/bucle")
async def bucle():
    bucles.append(asyncio.get_running_loop())
    return {}

sin_with = TestClient(app)
sin_with.get("/bucle"); sin_with.get("/bucle")
print(bucles[0] is bucles[1])  # => False

bucles.clear()
with TestClient(app) as con_with:
    con_with.get("/bucle"); con_with.get("/bucle")
print(bucles[0] is bucles[1])  # => True
```

Sin `with`, cada petición corre en un bucle distinto, y cualquier objeto atado a un bucle (un `asyncio.Lock`, el pool de asyncpg) creado en una petición y usado en otra falla. Además, `__enter__` lanza la app con un `scope` de tipo `lifespan` y espera a `lifespan.startup.complete`, y `__exit__` envía `lifespan.shutdown`: **sin `with`, tu lifespan no se ejecuta.** Usa siempre `with TestClient(app) as client`, normalmente en una fixture.

## Un `TestClient` de juguete

Con esas dos piezas puedes escribir tu propio transporte. Es una versión mínima de `_TestClientTransport`: sin streaming, sin WebSockets, sin lifespan.

```python
from anyio.from_thread import start_blocking_portal

class TransporteASGI(httpx2.BaseTransport):
    def __init__(self, app):
        self.app = app

    def handle_request(self, request):
        scope = {
            "type": "http", "http_version": "1.1", "method": request.method,
            "scheme": "http", "path": request.url.path, "root_path": "",
            "raw_path": request.url.raw_path.split(b"?")[0],
            "query_string": request.url.query,
            "headers": [(k.lower(), v) for k, v in request.headers.raw],
            "server": ("testserver", 80), "client": ("mitest", 1),
        }
        cuerpo = request.read()
        inicio, partes = {}, []

        async def receive():
            return {"type": "http.request", "body": cuerpo, "more_body": False}

        async def send(mensaje):
            if mensaje["type"] == "http.response.start":
                inicio.update(mensaje)
            elif mensaje["type"] == "http.response.body":
                partes.append(mensaje.get("body", b""))

        with start_blocking_portal() as portal:
            portal.call(self.app, scope, receive, send)
        return httpx2.Response(inicio["status"], headers=inicio["headers"],
                              content=b"".join(partes))
```

Y funciona con una app de FastAPI de verdad, validación incluida:

```python
from pydantic import BaseModel

class Item(BaseModel):
    nombre: str

@app.post("/items")
async def crear_item(item: Item, q: int = 0):
    return {"nombre": item.nombre.upper(), "q": q}

mio = httpx2.Client(transport=TransporteASGI(app), base_url="http://testserver")
r = mio.post("/items?q=3", json={"nombre": "taza"})
print(r.status_code, r.json())  # => 200 {'nombre': 'TAZA', 'q': 3}
print(mio.post("/items", json={}).json()["detail"][0]["type"])  # => missing
```

El de Starlette añade lo que falta: el cuerpo viaja por un *stream* de memoria de tamaño 0, así que `client.stream()` recibe los trozos según se envían (desde Starlette 1.9); `receive` devuelve `http.disconnect` al acabar la respuesta; las URL `ws://` acaban en una `WebSocketTestSession` (capítulo 21); y, al cerrar, espera a que termine la tarea de la app. Por esto último, las tareas en segundo plano (capítulo 22) terminan **antes** de que `client.post(...)` vuelva.

## Las excepciones de la app llegan al test

En producción, una excepción no capturada se convierte en un 500 en `ServerErrorMiddleware` (capítulo 17). En los tests, por defecto, **la ves tal cual**:

```python
@app.get("/roto")
def roto():
    return 1 / 0

try:
    TestClient(app).get("/roto")
except ZeroDivisionError:
    print("la excepción llega al test")  # => la excepción llega al test

print(TestClient(app, raise_server_exceptions=False).get("/roto").status_code)  # => 500
```

Es `raise_server_exceptions=True`, el valor por defecto: el transporte relanza en el hilo del test la excepción de la tarea de la app. Casi siempre es lo que quieres, porque tienes la traza en vez de un 500 mudo.

## `AsyncClient` con `ASGITransport`

Si tus tests son `async def` (con `@pytest.mark.anyio`, el plugin de pytest que trae AnyIO), `TestClient` lanzaría la app en otro bucle, distinto del de tus fixtures async. La alternativa es el transporte ASGI de httpx2 (httpx tiene uno idéntico):

```python
async def main():
    transporte = httpx2.ASGITransport(app=app)
    async with httpx2.AsyncClient(transport=transporte, base_url="http://test") as ac:
        r = await ac.post("/items", json={"nombre": "plato"})
        return r.status_code, r.json()

print(asyncio.run(main()))  # => (200, {'nombre': 'PLATO', 'q': 0})
```

`ASGITransport.handle_async_request` (`httpx2/_transports/asgi.py`; en httpx, `httpx/_transports/asgi.py`, con el mismo código) hace lo mismo que el transporte de juguete, pero con `await self.app(...)` en el **mismo bucle** que el test. Diferencias con `TestClient`:

- **No ejecuta el lifespan.** Puedes envolver el cliente en `async with app.router.lifespan_context(app):`, que arranca y para el lifespan, pero el estado que devuelve el `yield` no llega a `request.state`, porque `ASGITransport` no pone `state` en el `scope`. La biblioteca externa `asgi-lifespan` (`LifespanManager`) cubre ese hueco.
- **Acumula el cuerpo entero** antes de devolver la respuesta: no sirve para probar streaming de verdad.
- Por lo demás, mismas reglas: es un cliente httpx2 normal, y `raise_app_exceptions=True` por defecto.

## `dependency_overrides`: cambiar una pieza del grafo

La forma idiomática de aislar un test en FastAPI no es `mock.patch`, sino sustituir dependencias. `app.dependency_overrides` es un diccionario normal: la clave es la función original y el valor, la que se usará en su lugar.

```python
from typing import Annotated
from fastapi import Depends, Header, HTTPException

def usuario_actual(authorization: Annotated[str | None, Header()] = None):
    if authorization != "Bearer token-valido":
        raise HTTPException(401, "No autenticado")
    return {"nombre": "ana", "rol": "admin"}

@app.get("/perfil")
def perfil(usuario: Annotated[dict, Depends(usuario_actual)]):
    return usuario

with TestClient(app) as c:
    print(c.get("/perfil").status_code)  # => 401
    app.dependency_overrides[usuario_actual] = lambda: {"nombre": "test", "rol": "lector"}
    print(c.get("/perfil").json())  # => {'nombre': 'test', 'rol': 'lector'}
    app.dependency_overrides.clear()
    print(c.get("/perfil").status_code)  # => 401
```

El mecanismo (dónde lo consulta `solve_dependencies`, por qué la clave es la identidad de la función y qué pasa con los parámetros del sustituto) está en el capítulo 13. Para los tests importan dos consecuencias: se consulta en cada petición, así que puedes cambiarlo entre dos llamadas, como arriba; y el diccionario es estado global de la app, así que persiste de un test al siguiente. Ponlo siempre en una fixture que lo limpie en un `finally`, como la de la sección siguiente.

## Base de datos de prueba y fixtures

El patrón más robusto para la base de datos: **cada test corre dentro de una transacción que se deshace al final**. No hay que borrar tablas ni recrear la base de datos, y los tests no se ven entre sí aunque el código haga `commit`. En pytest, con el engine y `get_db` del capítulo 23, queda así:

```py
# conftest.py
@pytest.fixture(scope="session")
def engine_test():
    engine = create_engine("sqlite://", poolclass=StaticPool,
                           connect_args={"check_same_thread": False, "autocommit": False})
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()

@pytest.fixture
def sesion(engine_test):
    with engine_test.connect() as conn:
        transaccion = conn.begin()
        s = Session(bind=conn, join_transaction_mode="create_savepoint")
        yield s
        s.close()
        transaccion.rollback()

@pytest.fixture
def client(sesion):
    app.dependency_overrides[get_db] = lambda: sesion
    try:
        with TestClient(app) as c:
            yield c
    finally:
        app.dependency_overrides.clear()

# test_tareas.py
def test_crear_tarea(client):
    r = client.post("/tareas", json={"titulo": "Escribir tests"})
    assert r.status_code == 201
```

Las piezas clave:

- `sesion` abre una transacción **externa**, y `join_transaction_mode="create_savepoint"` hace que la sesión trabaje con *savepoints* dentro de ella: el `commit()` del endpoint libera un savepoint, la transacción externa sigue abierta y el `rollback()` final lo deshace todo.
- `"autocommit": False` es cosa de SQLite: en su modo heredado, el driver `sqlite3` no emite `BEGIN` antes de un `SAVEPOINT` y el `rollback` no deshace nada. La documentación de SQLAlchemy 2.1 ("Transactions with SQLite and the sqlite3 driver") recomienda este parámetro desde Python 3.12. Con PostgreSQL no hace falta.

Lo mismo sin pytest, con la fixture como generador ejecutado a mano:

```python
from pydantic import BaseModel
from sqlalchemy import String, create_engine, func, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker
from sqlalchemy.pool import StaticPool

class Base(DeclarativeBase):
    pass

class Tarea(Base):
    __tablename__ = "tareas"
    id: Mapped[int] = mapped_column(primary_key=True)
    titulo: Mapped[str] = mapped_column(String(200))

def get_db():  # la de producción; en el test se sustituye
    raise RuntimeError("en los tests no se usa la base de datos real")

class TareaIn(BaseModel):
    titulo: str

@app.post("/tareas", status_code=201)
def crear_tarea(datos: TareaIn, db: Annotated[Session, Depends(get_db)]):
    db.add(Tarea(titulo=datos.titulo))
    db.commit()
    return {"total": db.scalar(select(func.count()).select_from(Tarea))}

engine_test = create_engine("sqlite://", poolclass=StaticPool,
                            connect_args={"check_same_thread": False, "autocommit": False})
Base.metadata.create_all(engine_test)

def sesion():
    with engine_test.connect() as conn:
        transaccion = conn.begin()
        s = Session(bind=conn, join_transaction_mode="create_savepoint")
        yield s
        s.close()
        transaccion.rollback()

def un_test():
    gen = sesion()
    s = next(gen)
    app.dependency_overrides[get_db] = lambda: s
    try:
        with TestClient(app) as c:
            return c.post("/tareas", json={"titulo": "Escribir tests"}).json()["total"]
    finally:
        app.dependency_overrides.clear()
        next(gen, None)  # cierra la fixture: rollback

print(un_test(), un_test())  # => 1 1
with Session(engine_test) as s:
    print(s.scalar(select(func.count()).select_from(Tarea)))  # => 0
```

Cada "test" empieza con la tabla vacía aunque el endpoint hizo `commit`. Sin `"autocommit": False`, la salida sería `1 2` y `2`: tests contaminados.

Ojo: SQLite no es PostgreSQL. Para lo que dependa del motor, usa en CI la misma base de datos que en producción.

## Qué testear

Un reparto razonable:

- **El contrato, por HTTP**: códigos de estado, forma de la respuesta, campos que **no** deben salir (el hash de la contraseña), 401 y 403 (capítulo 19) y tus reglas de validación. No pruebes que FastAPI rechaza `"abc"` en un `int`: eso ya lo prueba FastAPI.
- **La lógica de negocio, sin HTTP**, llamando a la capa de servicio (capítulo 25).
- **Lo que se rompe en silencio**: el número de consultas de un listado (capítulo 23) o el esquema OpenAPI comparado con una copia guardada (capítulo 16).
- **Los caminos de error**: un `IntegrityError` que debe ser 409 y no 500, o un 201 mentiroso por un `commit` tras el `yield` (capítulo 23).

## Resumen

- `TestClient` es un `httpx2.Client` (httpx si no tienes httpx2, con aviso de obsolescencia) con un transporte (`_TestClientTransport`) que construye el `scope` ASGI y llama a la app sin red.
- La app corre en un bucle de AnyIO en otro hilo, a través de un **portal bloqueante**. Sin `with`, cada petición abre un portal (y un bucle) nuevo y el lifespan no se ejecuta; con `with`, un solo bucle y lifespan completo.
- `raise_server_exceptions=True` hace que las excepciones de la app lleguen al test; las tareas en segundo plano terminan antes de que vuelva la llamada.
- Para tests async, `httpx2.AsyncClient(transport=httpx2.ASGITransport(app=app))`: mismo bucle que el test, pero sin lifespan y sin streaming real.
- `app.dependency_overrides` se consulta en cada petición dentro de `solve_dependencies`, usa la identidad de la función como clave y hay que limpiarlo al terminar.
- Transacción externa + `join_transaction_mode="create_savepoint"` aísla cada test aunque el código haga `commit`; con `sqlite3`, añade `autocommit=False`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Tu lifespan crea un <code>asyncio.Lock</code> que comparten los endpoints. Los tests pasan con <code>with TestClient(app)</code>, pero alguien escribe uno sin <code>with</code> y falla. ¿Qué está pasando, en orden?</summary>

Sin `with`, nadie envía el `scope` de tipo `lifespan`: el lock **ni siquiera se crea** y el endpoint falla al buscarlo.

Si lo "arreglas" creándolo en el primer uso, aparece el segundo problema: cada petición abre un portal con **su propio** bucle. Un `asyncio.Lock` se asocia al bucle en el que espera por primera vez, y usarlo desde otro produce `RuntimeError: ... is bound to a different event loop` en cuanto hay contención. Al pool de un driver async como asyncpg le pasa lo mismo, y antes.

La solución está en el test, no en la app: `with TestClient(app) as client` en una fixture, para que lifespan y peticiones compartan un bucle, como en producción.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un gestor de contexto <code>override(app, original, sustituto)</code> que aplique un override y, al salir, deje el diccionario exactamente como estaba (aunque ya hubiera otro override para esa misma dependencia).</summary>

`clear()` es demasiado bruto si otra fixture ya había puesto sus overrides. Hay que recordar el valor anterior, si existía, y restaurarlo:

```python
from contextlib import contextmanager

_FALTA = object()

@contextmanager
def override(aplicacion, original, sustituto):
    anterior = aplicacion.dependency_overrides.get(original, _FALTA)
    aplicacion.dependency_overrides[original] = sustituto
    try:
        yield
    finally:
        if anterior is _FALTA:
            aplicacion.dependency_overrides.pop(original, None)
        else:
            aplicacion.dependency_overrides[original] = anterior

admin = lambda: {"nombre": "root", "rol": "admin"}
with TestClient(app) as c:
    with override(app, usuario_actual, admin):
        with override(app, usuario_actual, lambda: {"nombre": "eva", "rol": "lector"}):
            print(c.get("/perfil").json()["nombre"])  # => eva
        print(c.get("/perfil").json()["nombre"])  # => root
    print(c.get("/perfil").status_code)  # => 401
```

El centinela `_FALTA` distingue "no había override" de uno cuyo valor era `None`, y el `finally` restaura el estado aunque el test falle.
</details>

<details class="ej" markdown="1">
<summary>3. El endpoint <code>POST /registro</code> manda un correo de bienvenida con <code>BackgroundTasks</code> a través de un cliente SMTP que obtiene con <code>Depends(get_correo)</code>. ¿Cómo pruebas que se envía el correo correcto sin enviar correos de verdad?</summary>

Sustituye la dependencia por un **doble** que apunta lo que recibe. Como el cliente llega por `Depends`, no hay nada que parchear.

```python
from fastapi import BackgroundTasks

class Correo:
    def enviar(self, para, asunto):
        raise RuntimeError("esto enviaría un correo real")

def get_correo():
    return Correo()

@app.post("/registro", status_code=201)
def registro(email: str, tareas: BackgroundTasks,
             correo: Annotated[Correo, Depends(get_correo)]):
    tareas.add_task(correo.enviar, email, "Bienvenida")
    return {"email": email}

class CorreoFalso:
    def __init__(self):
        self.enviados = []
    def enviar(self, para, asunto):
        self.enviados.append((para, asunto))

falso = CorreoFalso()
with TestClient(app) as c, override(app, get_correo, lambda: falso):
    r = c.post("/registro", params={"email": "ana@example.com"})
print(r.status_code, falso.enviados)  # => 201 [('ana@example.com', 'Bienvenida')]
```

Puedes comprobar `falso.enviados` justo después de la petición porque `TestClient`, al cerrar la respuesta, espera a que termine la tarea de la app, y las tareas en segundo plano corren dentro de ella. Con un servidor real, el cliente recibiría el 201 antes del envío. Si el correo pasara a una cola (capítulo 22), el doble sería el cliente de la cola.
</details>
