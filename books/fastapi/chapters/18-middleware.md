# Middleware

Hay cosas que tienen que pasar en **todas** las peticiones: medir cuánto tardan, añadir un id de petición, comprimir la respuesta, responder a los *preflight* de CORS, rechazar cabeceras `Host` falsas. Podrías ponerlas en cada endpoint, pero lo natural es envolver la aplicación entera en una capa que las haga. Eso es un middleware.

En FastAPI hay dos formas de escribirlo: como una aplicación ASGI que envuelve a otra, o con `BaseHTTPMiddleware` (y su atajo `@app.middleware("http")`), que te da un `Request` y una función `call_next`. La segunda es más cómoda y es la que genera casi siempre una IA, pero tiene trampas que solo se entienden mirando cómo está hecha. En este capítulo vas a ver las dos por dentro, cómo se ordena la pila, qué hacen los middleware que vienen de serie y cuándo conviene una dependencia en lugar de un middleware.

## Un middleware es una app ASGI que envuelve a otra

Recuerda el protocolo ASGI (capítulo 3): una aplicación es un invocable `app(scope, receive, send)`. Un middleware es **una aplicación que recibe otra aplicación al construirse** y que, al ser llamada, hace algo antes, después o alrededor de llamar a la interna. Puede:

- leer o modificar el `scope` (ruta, cabeceras, cliente);
- envolver `receive` para ver o cambiar el cuerpo de la petición;
- envolver `send` para ver o cambiar los mensajes de la respuesta;
- no llamar a la app interna y responder él (un 400, una redirección).

Este middleware mide el tiempo hasta que la aplicación empieza a responder y lo añade como cabecera:

```python
import time
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.datastructures import MutableHeaders

class Cronometro:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        inicio = time.perf_counter()

        async def send_con_tiempo(mensaje):
            if mensaje["type"] == "http.response.start":
                cabeceras = MutableHeaders(scope=mensaje)
                cabeceras["X-Tiempo-Ms"] = f"{(time.perf_counter() - inicio) * 1000:.1f}"
            await send(mensaje)

        await self.app(scope, receive, send_con_tiempo)

app = FastAPI()
app.add_middleware(Cronometro)

@app.get("/")
def raiz():
    return {"ok": True}

r = TestClient(app).get("/")
print(r.json(), float(r.headers["x-tiempo-ms"]) >= 0)  # => {'ok': True} True
```

Fíjate en tres detalles que separan un middleware ASGI correcto de uno que da problemas:

1. **Deja pasar lo que no entiende.** El `if scope["type"] != "http"` es obligatorio: por la misma pila pasan los mensajes de `lifespan` y los WebSockets.
2. **Las cabeceras se cambian en `http.response.start`**, que es cuando viajan. Después ya se han enviado. Por eso el cronómetro mide el tiempo hasta las cabeceras, no hasta el último byte: para una respuesta en streaming son cosas muy distintas.
3. **No acumula el cuerpo.** Cada mensaje sigue su camino en cuanto llega. El middleware no añade memoria ni latencia, y el streaming sigue funcionando.

`MutableHeaders(scope=mensaje)` es una utilidad de Starlette que edita en sitio la lista de pares de bytes `message["headers"]`, que es como ASGI representa las cabeceras.

## La pila y el orden

`app.add_middleware(Clase, **opciones)` no construye nada todavía: guarda un `Middleware(Clase, **opciones)` en `app.user_middleware`. La pila de verdad se construye una vez, al llegar la primera petición o el `lifespan`, en `build_middleware_stack()`, y desde entonces es fija: añadir un middleware después lanza `RuntimeError("Cannot add middleware after an application has started")`.

El orden tiene una regla que hay que memorizar: **`add_middleware` inserta al principio de la lista** (`user_middleware.insert(0, ...)`). El último que añades queda más **fuera**: es el primero que ve la petición y el último que ve la respuesta.

```python
orden = []

def capa(nombre):
    class Capa:
        def __init__(self, app):
            self.app = app
        async def __call__(self, scope, receive, send):
            if scope["type"] == "http":
                orden.append(f"{nombre} entra")
            await self.app(scope, receive, send)
            if scope["type"] == "http":
                orden.append(f"{nombre} sale")
    return Capa

app = FastAPI()
app.add_middleware(capa("A"))
app.add_middleware(capa("B"))

@app.get("/")
def raiz():
    orden.append("endpoint")
    return {}

TestClient(app).get("/")
print(orden)  # => ['B entra', 'A entra', 'endpoint', 'A sale', 'B sale']
```

Si los pasas con el parámetro `FastAPI(middleware=[Middleware(A), Middleware(B)])`, el orden es el de la lista: el primero queda más fuera. Las dos formas son equivalentes; elige una y no las mezcles, para no tener que pensar.

Y tus middleware no están solos. Puedes recorrer la pila construida siguiendo el atributo `.app` de cada capa:

```python
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.middleware.cors import CORSMiddleware
from fastapi.routing import APIRouter

app = FastAPI()
app.add_middleware(GZipMiddleware)
app.add_middleware(CORSMiddleware, allow_origins=["https://app.ejemplo.com"])

capa_actual, nombres = app.build_middleware_stack(), []
while not isinstance(capa_actual, APIRouter):
    nombres.append(type(capa_actual).__name__)
    capa_actual = capa_actual.app
print(nombres[3:5])  # => ['CORSMiddleware', 'GZipMiddleware']
print(nombres[0], nombres[-2:])  # => ServerErrorMiddleware ['ExceptionMiddleware', 'AsyncExitStackMiddleware']
```

La pila completa de la 0.165 es: `ServerErrorMiddleware` → `ExceptionTelemetryMiddleware` → `AppBodyLimitMiddleware` → **tus middleware** → `ExceptionMiddleware` → `AsyncExitStackMiddleware` → router. Las dos capas internas de FastAPI (telemetría y límite de cuerpo, capítulos 27 y 9) son detalles de implementación; lo que importa es la posición de tus middleware: **por encima de `ExceptionMiddleware`** y **por debajo de `ServerErrorMiddleware`** (capítulo 17).

Consecuencias prácticas del orden:

- **CORS va el más externo de los tuyos** (añádelo el último). Así, las respuestas que produzcan otros middleware (un 400 de `TrustedHost`, un 429 de un limitador) también llevan las cabeceras CORS y el navegador deja leerlas.
- **GZip, por dentro de lo que añada cabeceras al final.** Si un middleware externo modifica el cuerpo después de comprimirlo, lo rompe.
- **Lo que lances en tu middleware no lo atrapan tus manejadores de excepciones.** Responde tú directamente (por ejemplo, con un `JSONResponse(...)` como app ASGI) en lugar de lanzar `HTTPException`.

## `BaseHTTPMiddleware` y `@app.middleware("http")`

Escribir ASGI a mano es incómodo. Starlette ofrece `BaseHTTPMiddleware` (`starlette/middleware/base.py`): heredas y escribes un método `dispatch(request, call_next)` que recibe un `Request` y devuelve una `Response`.

```python
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware

class IdDePeticion(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        respuesta = await call_next(request)
        respuesta.headers["X-Request-Id"] = request.headers.get("X-Request-Id", "generado")
        return respuesta

app = FastAPI()
app.add_middleware(IdDePeticion)

@app.middleware("http")
async def cabecera_version(request: Request, call_next):
    respuesta = await call_next(request)
    respuesta.headers["X-Version"] = "2"
    return respuesta

@app.get("/")
def raiz():
    return {}

r = TestClient(app).get("/")
print(r.headers["x-request-id"], r.headers["x-version"])  # => generado 2
```

El decorador `@app.middleware("http")` no es más que `self.add_middleware(BaseHTTPMiddleware, dispatch=func)`. Starlette 1.0 lo eliminó de su clase `Starlette`, pero **FastAPI lo mantiene** en la 0.165 reimplementándolo en `fastapi/applications.py`.

Lo interesante es qué hace `call_next`. Si lees `BaseHTTPMiddleware.__call__`, verás que:

1. Crea un **canal de memoria** de AnyIO (`anyio.create_memory_object_stream`) y un **grupo de tareas**.
2. `call_next` lanza la app interna **en otra tarea** del grupo, con un `send` que mete los mensajes en el canal.
3. Espera al mensaje `http.response.start` y te devuelve un objeto `_StreamingResponse` cuyo cuerpo es un generador que va sacando mensajes del canal.
4. Cuando devuelves la respuesta desde `dispatch`, Starlette la "ejecuta": envía las cabeceras y va pasando los trozos del cuerpo del canal al cliente.

Es decir, `call_next` no "llama" a la app: la pone a correr en paralelo y te da un tubo por el que salen sus mensajes. De ese diseño salen todas sus trampas.

## Las trampas de `BaseHTTPMiddleware`

### 1. La respuesta no tiene cuerpo que leer

Lo que te devuelve `call_next` es siempre un `_StreamingResponse`, aunque el endpoint haya devuelto un JSON pequeño. No tiene `.body`:

```python
class Espia(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        respuesta = await call_next(request)
        print(type(respuesta).__name__, hasattr(respuesta, "body"))  # => _StreamingResponse False
        return respuesta

app = FastAPI()
app.add_middleware(Espia)
app.get("/")(lambda: {"ok": True})
TestClient(app).get("/")
```

Para leer o cambiar el cuerpo tienes que consumir `respuesta.body_iterator` entero y crear otra respuesta. Eso **acumula en memoria** toda la respuesta: rompe el streaming, el SSE y las descargas grandes, y además la `Content-Length` original deja de valer. Es un patrón que aparece mucho en código generado ("middleware que registra el cuerpo de la respuesta") y que en producción convierte un streaming en una espera de varios segundos.

### 2. Las `contextvars` que pone el endpoint no suben

Como la app interna corre en otra tarea, que tiene su propia copia del contexto, lo que el endpoint guarde en una `ContextVar` no se ve en `dispatch` después de `call_next`. Lo que pone el middleware **antes** sí baja, porque la tarea nueva copia el contexto al crearse. Compáralo con un middleware ASGI puro:

```python
import contextvars

usuario = contextvars.ContextVar("usuario", default="anónimo")
vistos = []

class ConBase(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        respuesta = await call_next(request)
        vistos.append(("base", usuario.get()))
        return respuesta

class Puro:
    def __init__(self, app):
        self.app = app
    async def __call__(self, scope, receive, send):
        await self.app(scope, receive, send)
        if scope["type"] == "http":
            vistos.append(("puro", usuario.get()))

for clase in (ConBase, Puro):
    app = FastAPI()
    app.add_middleware(clase)

    @app.get("/")
    async def raiz():
        usuario.set("ana")
        return {}

    TestClient(app).get("/")

print(vistos)  # => [('base', 'anónimo'), ('puro', 'ana')]
```

Ojo: en el puro funciona porque el endpoint es `async def` y corre en la misma tarea. Un endpoint `def` corre en un hilo con una **copia** del contexto (capítulo 4), y sus cambios tampoco suben. La regla segura con cualquier middleware: las `contextvars` se ponen **de fuera hacia dentro** (el middleware pone el id de petición; el endpoint y los logs lo leen), nunca al revés.

### 3. Las excepciones no pasan por tus manejadores

Ya lo viste en el capítulo 17, pero aquí es donde muerde: un `raise HTTPException(401)` dentro de `dispatch` está por encima de `ExceptionMiddleware`, así que acaba en 500. En un middleware, **devuelve** la respuesta de error:

```python
from fastapi import HTTPException
from fastapi.responses import JSONResponse

class SoloConClave(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        if request.headers.get("X-Clave") != "abc":
            return JSONResponse({"detail": "Falta la clave"}, status_code=401)
        return await call_next(request)

class SoloConClaveMal(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        if request.headers.get("X-Clave") != "abc":
            raise HTTPException(401)
        return await call_next(request)

for clase in (SoloConClave, SoloConClaveMal):
    app = FastAPI()
    app.add_middleware(clase)
    app.get("/")(lambda: {})
    print(clase.__name__, TestClient(app, raise_server_exceptions=False).get("/").status_code)
```

```text
SoloConClave 401
SoloConClaveMal 500
```

### 4. Las tareas en segundo plano alargan la llamada

Las `BackgroundTasks` (capítulo 22) se ejecutan **después** de enviar el cuerpo, pero **dentro** de la llamada a la app. Lo puedes ver llamando a la aplicación a mano con ASGI:

```python
import asyncio
from fastapi import BackgroundTasks

eventos = []
app = FastAPI()

@app.middleware("http")
async def observa(request: Request, call_next):
    respuesta = await call_next(request)
    eventos.append("dispatch devuelve")
    return respuesta

async def tarea():
    await asyncio.sleep(0.05)
    eventos.append("tarea")

@app.get("/")
async def raiz(bg: BackgroundTasks):
    bg.add_task(tarea)
    return {"ok": True}

async def llamar():
    scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": "GET",
             "scheme": "http", "path": "/", "raw_path": b"/", "root_path": "", "query_string": b"",
             "headers": [], "server": ("prueba", 80), "client": ("cliente", 1)}
    async def receive():
        await asyncio.sleep(1)
        return {"type": "http.disconnect"}
    async def send(mensaje):
        if mensaje["type"] == "http.response.body" and not mensaje.get("more_body"):
            eventos.append("cuerpo enviado")
    await app(scope, receive, send)
    eventos.append("la app termina")

asyncio.run(llamar())
print(eventos)  # => ['dispatch devuelve', 'cuerpo enviado', 'tarea', 'la app termina']
```

El cliente ya tiene su respuesta cuando corre la tarea, pero cualquier middleware que mida "cuánto tardó la app" alrededor de `await self.app(...)` incluirá la tarea. Esto pasa también con middleware ASGI puro; con `BaseHTTPMiddleware` se suma que el grupo de tareas que crea no termina hasta que acaba la tarea. En versiones antiguas de Starlette hubo fallos conocidos con esta combinación; en la 1.10 se comporta como acabas de ver.

### 5. Coste por capa

Cada `BaseHTTPMiddleware` añade a cada petición un grupo de tareas, una tarea, un canal y un `Request`. Es poco, pero se acumula si apilas cinco. Para lógica sencilla (añadir cabeceras, medir, rechazar peticiones) un middleware ASGI puro hace lo mismo sin ese coste y sin las trampas anteriores.

## Los middleware de serie

FastAPI reexporta los de Starlette en `fastapi.middleware.*` (`cors`, `gzip`, `trustedhost`, `httpsredirect`). Son ASGI puro, así que puedes leerlos como ejemplos de cómo escribir uno bien.

**`CORSMiddleware`** responde él mismo a los *preflight* (`OPTIONS` con `Origin` y `Access-Control-Request-Method`) y, en el resto de peticiones, envuelve `send` para añadir `Access-Control-Allow-Origin` si el origen está permitido. En el capítulo 19 verás qué significa de verdad, que es menos de lo que parece.

**`GZipMiddleware`** comprime si el cliente manda `Accept-Encoding: gzip` y el cuerpo supera `minimum_size` (500 bytes por defecto). En la 1.10 excluye por defecto tipos que ya van comprimidos o que no deben acumularse, como imágenes, vídeo y `text/event-stream`:

```python
app = FastAPI()
app.add_middleware(GZipMiddleware, minimum_size=500)

@app.get("/grande")
def grande():
    return {"texto": "x" * 2000}

@app.get("/pequeno")
def pequeno():
    return {"texto": "x"}

cliente = TestClient(app)
r = cliente.get("/grande")
print(r.headers["content-encoding"], int(r.headers["content-length"]) < 2000)  # => gzip True
print(cliente.get("/pequeno").headers.get("content-encoding"))  # => None
```

**`TrustedHostMiddleware`** rechaza con 400 las peticiones cuya cabecera `Host` no esté en `allowed_hosts` (admite comodines del tipo `*.ejemplo.com`). Protege de ataques que se aprovechan de que la app construya URLs con el `Host` recibido, como los enlaces de "recuperar contraseña":

```python
from fastapi.middleware.trustedhost import TrustedHostMiddleware

app = FastAPI()
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["api.ejemplo.com", "*.ejemplo.com"])
app.get("/")(lambda: {})
cliente = TestClient(app)
print(cliente.get("/", headers={"host": "api.ejemplo.com"}).status_code)  # => 200
print(cliente.get("/", headers={"host": "malo.com"}).text)  # => Invalid host header
```

**`HTTPSRedirectMiddleware`** redirige con un 307 cualquier petición `http`/`ws` a `https`/`wss`:

```python
from fastapi.middleware.httpsredirect import HTTPSRedirectMiddleware

app = FastAPI()
app.add_middleware(HTTPSRedirectMiddleware)
app.get("/")(lambda: {})
r = TestClient(app).get("/pedidos?x=1", follow_redirects=False)
print(r.status_code, r.headers["location"])  # => 307 https://testserver/pedidos?x=1
```

Detrás de un proxy que termina TLS (lo normal en producción), la app ve `http` aunque el cliente use `https`, y este middleware provocaría un bucle de redirecciones. Antes de usarlo, configura Uvicorn para que confíe en las cabeceras `X-Forwarded-Proto` del proxy (capítulo 26), o deja la redirección al propio proxy, que es lo habitual.

## Middleware frente a dependencia

Las dos sirven para "hacer algo en cada petición", pero viven en capas distintas:

| | Middleware | Dependencia |
|---|---|---|
| Dónde corre | Alrededor de toda la app, antes del enrutado | Dentro de la ruta, después de elegirla |
| Qué ve | `scope`, mensajes ASGI; no sabe qué endpoint toca | Parámetros validados, otras dependencias, el endpoint |
| Ámbito | Toda la app (o filtrando a mano por ruta) | App, router o ruta concreta |
| Errores | Debe responder él; `HTTPException` acaba en 500 | `HTTPException` y manejadores funcionan |
| OpenAPI | Invisible | Aparece (parámetros, seguridad) |
| Peticiones 404 | Las ve | No existen para ella |
| Respuesta | Puede modificar cabeceras y cuerpo | Puede añadir cabeceras con `Response`, nada más |

Reglas prácticas:

- **Middleware** para lo transversal que no depende del endpoint: CORS, compresión, `Host` de confianza, id de petición, cabeceras de seguridad, medir latencias y logs de acceso (incluidas las rutas que no existen).
- **Dependencia** para todo lo que depende de la ruta o necesita datos validados: autenticación y permisos, sesión de base de datos, paginación, el *tenant* de un usuario. Las puedes aplicar a un router entero con `APIRouter(dependencies=[...])` (capítulo 12) y aparecen en OpenAPI.

La autenticación en un middleware es un error frecuente: no aparece en `/docs`, no puedes eximir rutas sin una lista de prefijos a mano, no puedes usar las clases de `fastapi.security` y lanzar `HTTPException` da 500. Es justo lo que resuelven las dependencias, como verás en el capítulo 19.

## Resumen

- Un middleware es una app ASGI que envuelve a otra. Uno correcto deja pasar los `scope` que no son suyos, cambia cabeceras en `http.response.start` y no acumula el cuerpo.
- `add_middleware` inserta al principio: el último añadido es el más externo. La pila se construye una vez, al arrancar.
- Tus middleware quedan entre `ServerErrorMiddleware` (fuera) y `ExceptionMiddleware` (dentro). CORS, el más externo de los tuyos.
- `BaseHTTPMiddleware` y `@app.middleware("http")` (que FastAPI mantiene) ejecutan la app en otra tarea y te devuelven un `_StreamingResponse` alimentado por un canal.
- Sus trampas: no hay `.body` y leerlo rompe el streaming; las `contextvars` del endpoint no suben; `HTTPException` acaba en 500; añaden coste por capa.
- Las tareas en segundo plano corren tras enviar el cuerpo, pero dentro de la llamada a la app.
- CORS, GZip, TrustedHost y HTTPSRedirect son ASGI puro. HTTPSRedirect detrás de un proxy TLS necesita configurar las cabeceras reenviadas.
- Middleware para lo transversal; dependencias para lo que depende de la ruta, sobre todo la autenticación.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Añades `CORSMiddleware` y después un middleware propio que devuelve 429 cuando un cliente supera un límite. El frontend recibe un "error de CORS" en lugar del 429. ¿Por qué y cómo se arregla?</summary>

`add_middleware` inserta al principio, así que el último añadido (el limitador) queda **por fuera** de CORS. Cuando el limitador responde 429 él mismo, esa respuesta nunca atraviesa `CORSMiddleware`, no lleva `Access-Control-Allow-Origin`, y el navegador impide al JavaScript leerla: lo que ves es un error de CORS.

Solución: añadir CORS **el último**, para que sea la capa más externa de las tuyas y todas las respuestas (las de la app y las de los otros middleware) pasen por ella. Con el parámetro `middleware=[...]`, ponlo el primero de la lista.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un middleware ASGI puro que añada un id de petición: si llega la cabecera `X-Request-Id`, la reutiliza; si no, genera uno. Debe guardarlo en una `ContextVar` (para los logs) y devolverlo en la respuesta.</summary>

```python
import uuid

id_peticion = contextvars.ContextVar("id_peticion", default="-")

class RequestId:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        recibido = dict(scope["headers"]).get(b"x-request-id")
        rid = recibido.decode("latin-1") if recibido else uuid.uuid4().hex
        token = id_peticion.set(rid)

        async def send_con_id(mensaje):
            if mensaje["type"] == "http.response.start":
                MutableHeaders(scope=mensaje)["X-Request-Id"] = rid
            await send(mensaje)

        try:
            await self.app(scope, receive, send_con_id)
        finally:
            id_peticion.reset(token)

app = FastAPI()
app.add_middleware(RequestId)

@app.get("/")
async def raiz():
    return {"id": id_peticion.get()}

c = TestClient(app)
r = c.get("/", headers={"X-Request-Id": "abc123"})
print(r.json(), r.headers["x-request-id"])  # => {'id': 'abc123'} abc123
print(len(c.get("/").headers["x-request-id"]))  # => 32
```

Detalles: las cabeceras del `scope` son pares de bytes con el nombre en minúsculas; la `ContextVar` se pone antes de llamar a la app (de fuera hacia dentro, así la ven el endpoint y los logs) y se restaura con `reset` en el `finally`. En producción conviene validar el id recibido (longitud, caracteres) antes de reflejarlo en logs y cabeceras.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te propone este middleware para auditar: `body = b"".join([c async for c in response.body_iterator])`, registra el cuerpo y devuelve `Response(content=body, ...)`. Tu API tiene un endpoint de exportación en CSV de 200 MB con `StreamingResponse`. ¿Qué pasará?</summary>

El middleware consume `body_iterator` entero antes de devolver nada, así que:

1. **Memoria**: los 200 MB (o más) quedan en RAM, por cada exportación simultánea. Con unos pocos usuarios, el proceso puede quedarse sin memoria y el sistema lo mata.
2. **Latencia**: el cliente no recibe el primer byte hasta que el servidor ha generado el último. El streaming deja de serlo y es fácil que salte el timeout del proxy.
3. **Logs**: escribir 200 MB en el log es otro problema, y puede filtrar datos personales.
4. Aplicado a todo, también rompe SSE: el middleware espera a un final que nunca llega.

Si hace falta auditar, registra metadatos (método, ruta, código, tamaño, duración, usuario) envolviendo `send` en un middleware ASGI puro, sin acumular. Si de verdad necesitas el cuerpo de algunas respuestas, hazlo solo en esas rutas, con un límite de tamaño, o mejor en el propio endpoint.
</details>
