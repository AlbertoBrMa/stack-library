# Starlette, el framework de debajo

Cuando escribes `class FastAPI(...)` en tu cabeza, conviene imaginar otra cosa: `class FastAPI(Starlette)`. FastAPI no implementa el enrutado, ni los objetos `Request` y `Response`, ni la pila de middleware, ni el manejo de excepciones. Todo eso es **Starlette**, un framework ASGI pequeño y muy legible sobre el que FastAPI añade la introspección de firmas, la validación con Pydantic, la inyección de dependencias y OpenAPI.

En este capítulo vas a leer las piezas de Starlette que usas todos los días sin saberlo: cómo `Request` envuelve el `scope` y el canal `receive` del capítulo 3, cómo una `Response` se convierte en dos mensajes ASGI, cómo el `Router` elige una ruta con expresiones regulares, y cómo se construye la pila de middleware que rodea a tu aplicación. Todo está comprobado contra el código de Starlette 1.10 (`starlette/applications.py`, `routing.py`, `requests.py` y `responses.py`). Al final verás qué cambia FastAPI al heredar de ella.

## Una aplicación Starlette sin FastAPI

Empecemos por ver Starlette sola. Un endpoint es una función que recibe un `Request` y devuelve una `Response`; las rutas se declaran en una lista:

```python
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, PlainTextResponse
from starlette.routing import Route
from starlette.testclient import TestClient

async def saludo(request: Request):
    nombre = request.path_params["nombre"]
    return JSONResponse({"hola": nombre, "q": request.query_params.get("q")})

def solo_post(request: Request):
    return PlainTextResponse("creado")

app = Starlette(routes=[
    Route("/hola/{nombre}", saludo),
    Route("/items", solo_post, methods=["POST"]),
])

cliente = TestClient(app)
r = cliente.get("/hola/ana?q=x")
print(r.status_code, r.json())  # => 200 {'hola': 'ana', 'q': 'x'}
print(r.headers["content-type"], r.headers["content-length"])  # => application/json 22
```

Fíjate en lo que **no** hay: ni validación de tipos, ni conversión de la query a `int`, ni documentación. `path_params` y `query_params` son cadenas (salvo que uses un convertidor en la ruta, como verás). Todo lo que hace que un endpoint de FastAPI reciba `item_id: int` ya validado es trabajo de FastAPI encima de esto.

También fíjate en `solo_post`, que es un `def`: Starlette, igual que FastAPI, lo manda al pool de hilos con `run_in_threadpool` (capítulo 4). Lo hace `request_response`, en `starlette/routing.py`, que convierte tu función en una app ASGI.

## `Request`: una vista perezosa sobre el `scope`

`Request` no copia ni procesa nada al crearse. Hereda de `HTTPConnection`, que es un `Mapping` sobre el `scope`: `request["path"]` es `scope["path"]`. Sus propiedades (`url`, `headers`, `query_params`, `cookies`) se calculan la primera vez que las pides y se guardan. Puedes crear uno a mano con un `scope` y un `receive` como los del capítulo 3:

```python
import asyncio
from starlette.requests import Request

scope = {
    "type": "http", "method": "POST", "path": "/pedidos", "root_path": "",
    "scheme": "http", "server": ("api.local", 80),
    "query_string": b"tag=a&tag=b&page=2",
    "headers": [(b"content-type", b"application/json"), (b"x-request-id", b"7")],
}
trozos = [
    {"type": "http.request", "body": b'{"total":', "more_body": True},
    {"type": "http.request", "body": b' 30}', "more_body": False},
]

async def receive():
    return trozos.pop(0)

async def demo():
    request = Request(scope, receive)
    print(request.method, request.url)  # => POST http://api.local/pedidos?tag=a&tag=b&page=2
    print(request.query_params.getlist("tag"), request.headers["X-Request-ID"])  # => ['a', 'b'] 7
    datos = await request.json()
    crudo = await request.body()  # no vuelve a leer: devuelve lo guardado
    print(datos, crudo)  # => {'total': 30} b'{"total": 30}'

asyncio.run(demo())
```

Tres detalles que se ven aquí y explican comportamientos de FastAPI:

- **Las cabeceras no distinguen mayúsculas.** `Headers` guarda la lista cruda de pares en bytes del `scope` y compara en minúsculas, porque en HTTP los nombres de cabecera no distinguen mayúsculas (y en HTTP/2 viajan siempre en minúsculas).
- **El cuerpo llega en trozos.** `request.stream()` llama a `receive()` hasta que un mensaje trae `more_body: False`; `body()` junta los trozos y **los guarda** en `request._body`. Por eso `json()` y luego `body()` funcionan: la segunda llamada no vuelve a leer del canal.
- **El canal solo se puede leer una vez.** Si alguien consume `stream()` sin guardar el resultado, una segunda lectura lanza `RuntimeError("Stream consumed")`. Es la raíz de un clásico: un middleware que lee el cuerpo para registrarlo y deja al endpoint sin él. Lo verás en el capítulo 18.

Si en mitad de la lectura llega un mensaje `http.disconnect`, `stream()` lanza `ClientDisconnect`. Y `request.state` envuelve el `scope["state"]` de cada petición: el servidor lo rellena con una copia superficial del estado que devolvió el lifespan (vacío si no hay), y los middlewares pueden añadir ahí cosas para el endpoint (capítulo 14).

## `Response`: de un objeto a dos mensajes ASGI

Una `Response` hace dos cosas: al **construirse**, prepara el cuerpo en bytes y las cabeceras; al **llamarse** como app ASGI, los envía. Lo esencial de `starlette/responses.py`:

```py
class Response:
    media_type = None
    charset = "utf-8"

    def __init__(self, content=None, status_code=200, headers=None, media_type=None, background=None):
        self.status_code = status_code
        ...
        self.body = self.render(content)   # str -> bytes con self.charset
        self.init_headers(headers)          # añade content-length y content-type

    async def __call__(self, scope, receive, send):
        await send({"type": "http.response.start", "status": self.status_code, "headers": self.raw_headers})
        await send({"type": "http.response.body", "body": self.body})
        if self.background is not None:
            await self.background()
```

Las subclases solo cambian `media_type` y `render`. `JSONResponse.render` llama a `json.dumps` con `ensure_ascii=False`, `allow_nan=False` y separadores compactos. Puedes llamarla a mano y ver los mensajes:

```python
import asyncio
from starlette.responses import JSONResponse

enviados = []

async def send(mensaje):
    enviados.append(mensaje)

asyncio.run(JSONResponse({"año": 2026}, status_code=201)({"type": "http"}, receive, send))
inicio, cuerpo = enviados
print(inicio["status"], inicio["headers"])  # => 201 [(b'content-length', b'13'), (b'content-type', b'application/json')]
print(cuerpo["body"])  # => b'{"a\xc3\xb1o":2026}'
```

Fíjate en que `content-length` es 13 aunque el JSON tiene 12 caracteres: cuenta **bytes**, y la `ñ` ocupa dos en UTF-8. Las cabeceras se guardan ya en bytes, que es lo que exige ASGI (Starlette las codifica en latin-1). Y las tareas en segundo plano (`background`) se ejecutan **después** de enviar el cuerpo, dentro de la misma llamada: el cliente ya tiene su respuesta, pero la tarea de ASGI sigue viva (capítulo 22).

`StreamingResponse` sobrescribe `__call__` para mandar un `http.response.body` por cada trozo que produce un iterador, con `more_body: True`. Para detectar que el cliente se ha ido, si el servidor anuncia la especificación ASGI 2.4 o posterior confía en que `send` falle; con versiones anteriores, escucha `http.disconnect` en una tarea paralela (capítulo 20). `FileResponse` lee el fichero por bloques e implementa las cabeceras `Range`.

## El `Router`: expresiones regulares y tres tipos de coincidencia

Cada `Route` compila su ruta a una expresión regular al crearse, con `compile_path`. Los parámetros `{nombre}` se convierten en grupos con nombre, y el tipo opcional (`{id:int}`) elige un **convertidor** que aporta la regex y la conversión:

```python
from starlette.routing import compile_path

regex, formato, convertidores = compile_path("/items/{id:int}/fotos/{nombre}")
print(regex.pattern)  # => ^/items/(?P<id>[0-9]+)/fotos/(?P<nombre>[^/]+)$
print(formato)  # => /items/{id}/fotos/{nombre}
print({k: type(v).__name__ for k, v in convertidores.items()})  # => {'id': 'IntegerConvertor', 'nombre': 'StringConvertor'}
```

Los convertidores de serie están en `starlette/convertors.py`: `str` (`[^/]+`, el de por defecto), `int`, `float`, `uuid` y `path` (`.*`, que sí acepta barras). Un `{id:int}` no casa con `/items/abc/...`: no es un 422, es que la ruta no coincide.

Cuando llega una petición, `Router.app` recorre `self.routes` **en orden** y pregunta a cada una `route.matches(scope)`, que devuelve un `Match`:

- `Match.FULL`: la ruta y el método coinciden. Se usa esta y se deja de buscar.
- `Match.PARTIAL`: la ruta coincide pero el método no. Se apunta la primera y se sigue buscando por si otra coincide del todo.
- `Match.NONE`: no coincide.

```python
from starlette.routing import Match, Route

ruta = Route("/items", solo_post, methods=["POST"])
resultado, _ = ruta.matches({"type": "http", "method": "GET", "path": "/items", "root_path": ""})
print(resultado is Match.PARTIAL)  # => True
print(sorted(Route("/items", solo_post).methods))  # => ['GET', 'HEAD']
```

Si al final solo hubo una coincidencia parcial, el router llama a esa ruta, que responde **405** con la cabecera `Allow`. Si no hubo ninguna y `redirect_slashes` está activo (lo está por defecto), prueba la misma ruta con o sin la barra final; si así casa, responde con una **redirección 307**. Si nada funciona, 404. Y si una ruta no declara métodos, acepta `GET`, y Starlette añade `HEAD` siempre que esté `GET`.

```python
print(cliente.get("/items").status_code, cliente.get("/items").headers["allow"])  # => 405 POST
r = cliente.get("/hola/ana/", follow_redirects=False)
print(r.status_code, r.headers["location"])  # => 307 http://testserver/hola/ana
print(cliente.get("/nada").status_code)  # => 404
```

Dos consecuencias prácticas que retomarás en el capítulo 7:

- **El orden importa.** Si declaras `/usuarios/{nombre}` antes que `/usuarios/yo`, la petición a `/usuarios/yo` casa con la primera (`nombre="yo"`) y la segunda no se alcanza nunca.
- **El enrutado es lineal.** Para cada petición se prueban las regex una a una. Con decenas o cientos de rutas no se nota frente al resto del trabajo, pero no es un árbol de prefijos.

### `Mount`: sub-aplicaciones y `root_path`

Un `Mount` agrupa rutas (o cualquier app ASGI) bajo un prefijo. Compila `prefijo + "/{path:path}"`, y cuando casa no reescribe `path`: añade el prefijo a `root_path` en el `scope` hijo. Las rutas de dentro calculan su ruta relativa restando `root_path` (con `get_route_path`).

```python
from starlette.routing import Mount

async def usuario(request):
    return JSONResponse({"id": request.path_params["id"], "root_path": request.scope["root_path"]})

app_mount = Starlette(routes=[Mount("/api/v1", routes=[Route("/usuarios/{id:int}", usuario)])])
print(TestClient(app_mount).get("/api/v1/usuarios/7").json())  # => {'id': 7, 'root_path': '/api/v1'}
```

Así puedes montar dentro de tu app otra app ASGI completa (otra Starlette, una app WSGI adaptada, `StaticFiles`), y esta verá su propio "mundo" sin saber dónde la montaron. Es el mismo `root_path` que usan los proxies (capítulo 26).

## La pila de middleware

Un middleware ASGI es una app ASGI que envuelve a otra: recibe `app` al construirse y, al llamarse, hace algo antes y después de `await self.app(scope, receive, send)`. Starlette no llama directamente al router: lo envuelve en capas. Este es `build_middleware_stack` de `starlette/applications.py` (1.10), entero:

```py
def build_middleware_stack(self) -> ASGIApp:
    debug = self.debug
    error_handler = None
    exception_handlers = {}

    for key, value in self.exception_handlers.items():
        if key in (500, Exception):
            error_handler = value
        else:
            exception_handlers[key] = value

    middleware = [Middleware(ServerErrorMiddleware, handler=error_handler, debug=debug)]
    if self.max_body_size is not None:
        middleware.append(Middleware(RequestBodyLimitMiddleware, max_body_size=self.max_body_size))
    middleware += self.user_middleware
    middleware.append(Middleware(ExceptionMiddleware, handlers=exception_handlers, debug=debug))

    app = self.router
    for cls, args, kwargs in reversed(middleware):
        app = cls(app, *args, **kwargs)
    return app
```

Se recorre la lista **al revés** envolviendo: el último (`ExceptionMiddleware`) envuelve directamente al router, y el primero (`ServerErrorMiddleware`) queda fuera del todo. La pila se construye **perezosamente**, en la primera llamada a `Starlette.__call__`; por eso `add_middleware` lanza `RuntimeError` si la app ya ha empezado. Y `add_middleware` hace `insert(0, ...)`: cada middleware que añades queda **por fuera** de los anteriores.

```python
from starlette.middleware import Middleware
from starlette.routing import Router

orden = []

class Traza:
    def __init__(self, app, nombre):
        self.app, self.nombre = app, nombre

    async def __call__(self, scope, receive, send):
        orden.append(f"entra {self.nombre}")
        await self.app(scope, receive, send)
        orden.append(f"sale {self.nombre}")

app_mw = Starlette(
    routes=[Route("/", solo_post, methods=["GET"])],
    middleware=[Middleware(Traza, nombre="A"), Middleware(Traza, nombre="B")],
)
app_mw.add_middleware(Traza, nombre="C")

capa, capas = app_mw.build_middleware_stack(), []
while not isinstance(capa, Router):
    capas.append(getattr(capa, "nombre", type(capa).__name__))
    capa = capa.app
print(capas)  # => ['ServerErrorMiddleware', 'C', 'A', 'B', 'ExceptionMiddleware']

TestClient(app_mw).get("/")
print(orden)  # => ['entra C', 'entra A', 'entra B', 'sale B', 'sale A', 'sale C']
```

La lista `middleware=[A, B]` se lee de fuera hacia dentro: A ve la petición antes que B y la respuesta después. `add_middleware(C)` coloca a C por fuera de los dos.

### Por qué hay dos middleware de errores

La pila siempre tiene un middleware de errores **en cada extremo**, y no es redundante:

- **`ExceptionMiddleware`, el más interno**, maneja las excepciones "esperadas": `HTTPException` y las clases que registres en `exception_handlers`. Busca el manejador recorriendo el MRO de la excepción (`_lookup_exception_handler` en `starlette/_exception_handler.py`), así que un manejador para una clase base vale para sus hijas. Al estar justo encima del router, convierte la excepción en una respuesta normal **antes** de que la vean tus middleware: para ellos, un 404 lanzado como excepción es una respuesta 404 más.
- **`ServerErrorMiddleware`, el más externo**, captura cualquier otra excepción que haya atravesado toda la pila, incluidas las lanzadas por tus middleware. Responde 500 (o el traceback en HTML si `debug=True`, o tu manejador para `500`/`Exception`) y **vuelve a lanzar la excepción**, para que el servidor la registre en el log.

```python
from starlette.exceptions import HTTPException

async def falla(request):
    raise ValueError("bug")

async def recurso_no_encontrado(request, exc):
    return JSONResponse({"error": exc.detail}, status_code=exc.status_code)

app_err = Starlette(
    routes=[Route("/falla", falla)],
    exception_handlers={404: recurso_no_encontrado},
)
cliente_err = TestClient(app_err, raise_server_exceptions=False)
print(cliente_err.get("/falla").status_code, cliente_err.get("/falla").text)  # => 500 Internal Server Error
print(cliente_err.get("/no-existe").json())  # => {'error': 'Not Found'}
```

El 404 de una ruta inexistente pasa por tu manejador porque `Router.not_found`, cuando la app es Starlette (`"app" in scope`), **lanza** `HTTPException(404)` en lugar de responder directamente, para que llegue a `ExceptionMiddleware`. Por defecto, `TestClient` relanza en tu test las excepciones que llegan a `ServerErrorMiddleware`; con `raise_server_exceptions=False` ves la respuesta 500 que recibiría el cliente.

Hay una trampa: si la respuesta **ya ha empezado** a enviarse (por ejemplo, en mitad de un streaming), ya no se puede cambiar el código de estado. Los dos middleware llevan la cuenta con un `send` envuelto que marca `response_started` al ver `http.response.start`; en ese caso, `ServerErrorMiddleware` no envía nada y solo relanza. Lo verás en los capítulos 17 y 20.

## Qué eliminó Starlette 1.0

Starlette 1.0 salió el 22 de marzo de 2026, tras años en 0.x, y aprovechó para quitar las APIs que llevaban tiempo marcadas como obsoletas. Si encuentras código antiguo (o generado por una IA entrenada con él), verás:

| Eliminado | Se usa ahora |
|---|---|
| `on_startup=`, `on_shutdown=`, `@app.on_event()`, `add_event_handler()` | `lifespan=` (capítulo 14) |
| `@app.route()`, `@app.websocket_route()` | `routes=[Route(...), WebSocketRoute(...)]` |
| `@app.exception_handler()` | `exception_handlers={...}` |
| `@app.middleware("http")` | `middleware=[Middleware(...)]` |
| `TemplateResponse(name, context)` | `TemplateResponse(request, name, context)` |

Siguen existiendo `add_route`, `add_middleware`, `add_exception_handler` y `mount`. Esto afecta a Starlette usada directamente. FastAPI conserva sus decoradores (`@app.get`, `@app.middleware`, `@app.exception_handler`) porque los implementa ella misma; incluso reimplementó `on_event` (0.128.3), aunque está obsoleto y lo recomendado es `lifespan=`.

## FastAPI como subclase de Starlette

Ahora puedes leer FastAPI con otros ojos. Las clases principales son subclases directas:

```python
from fastapi import APIRouter, FastAPI
from fastapi.routing import APIRoute

print(issubclass(FastAPI, Starlette), issubclass(APIRouter, Router), issubclass(APIRoute, Route))  # => True True True
```

- `APIRoute` hereda de `Route`: reutiliza `compile_path`, `matches` y el 405, pero sustituye la app de la ruta por una que resuelve dependencias, valida con Pydantic y serializa (capítulo 7).
- `APIRouter` hereda de `Router`: añade `@router.get` y compañía, y el árbol de routers de `include_router` (capítulo 7).
- `FastAPI` hereda de `Starlette`: crea un `APIRouter` como `self.router` y registra manejadores por defecto para `HTTPException` y `RequestValidationError`, que son los que producen el JSON `{"detail": ...}` y el 422 (capítulos 10 y 17).

Y sobrescribe `build_middleware_stack` para meter capas propias. En la 0.165 la pila de una app vacía es esta (los nombres de las capas internas son detalles de implementación y han cambiado entre versiones):

```python
app_fastapi = FastAPI()
capa, capas = app_fastapi.build_middleware_stack(), []
while not isinstance(capa, Router):
    capas.append(type(capa).__name__)
    capa = capa.app
print(capas[0], capas[-2:])  # => ServerErrorMiddleware ['ExceptionMiddleware', 'AsyncExitStackMiddleware']
print(capas)  # => ['ServerErrorMiddleware', 'ExceptionTelemetryMiddleware', 'AppBodyLimitMiddleware', 'ExceptionMiddleware', 'AsyncExitStackMiddleware']
```

El esqueleto es el de Starlette: `ServerErrorMiddleware` fuera, tu middleware en medio, `ExceptionMiddleware` dentro. FastAPI añade la telemetría de excepciones (OpenTelemetry, capítulo 27) y el límite de tamaño del cuerpo (`max_body_size`, capítulo 9) cerca del exterior, y un `AsyncExitStackMiddleware` **por dentro de tu middleware**, que hoy se usa para cerrar ficheros subidos; el comentario del código explica que va ahí para compartir el contexto de `contextvars` con el endpoint.

La consecuencia práctica es que todo Starlette está disponible en FastAPI: puedes recibir un `Request` como parámetro, devolver cualquier `Response`, montar una app con `app.mount(...)` o usar cualquier middleware ASGI. Cuando algo de FastAPI te sorprenda, muchas veces la explicación está una capa más abajo, en estos cuatro ficheros de Starlette.

## Resumen

- FastAPI hereda de Starlette: enrutado, `Request`, `Response`, middleware y excepciones vienen de ella. Pydantic, dependencias y OpenAPI son lo que añade FastAPI.
- `Request` es una vista perezosa del `scope`; el cuerpo se lee de `receive` en trozos, se guarda en `_body` y el canal solo se consume una vez.
- Una `Response` prepara bytes y cabeceras (con `content-length` en bytes) al construirse y envía `http.response.start` y `http.response.body` al llamarse; las tareas en segundo plano van después.
- Cada `Route` compila una regex con convertidores. El `Router` prueba las rutas en orden: `FULL` gana, `PARTIAL` da 405, `redirect_slashes` da 307 y si no, 404.
- `Mount` añade su prefijo a `root_path` para que la sub-app vea rutas relativas.
- `build_middleware_stack` envuelve al router de dentro hacia fuera: `ServerErrorMiddleware` → (límite de cuerpo) → tu middleware → `ExceptionMiddleware` → router. `add_middleware` añade por fuera.
- `ExceptionMiddleware` convierte excepciones esperadas en respuestas antes de que las vea tu middleware; `ServerErrorMiddleware` da el 500 y relanza.
- Starlette 1.0 eliminó `on_startup`/`on_event`, los decoradores de la app y la firma antigua de `TemplateResponse`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un middleware tuyo registra el código de estado de cada respuesta. Un endpoint lanza <code>HTTPException(404)</code> y otro lanza <code>KeyError</code>. ¿Qué código ve tu middleware en cada caso?</summary>

En el primer caso ve un **404** normal. `ExceptionMiddleware` está por dentro de tu middleware: captura la `HTTPException`, ejecuta el manejador y envía una respuesta 404. Para tu middleware es una respuesta como cualquier otra que pasa por su `send`.

En el segundo caso **no ve ningún código**: ve una excepción. Nadie en `ExceptionMiddleware` maneja `KeyError`, así que la excepción sube atravesando tu middleware (el `await self.app(...)` lanza) hasta `ServerErrorMiddleware`, que está por fuera y es quien envía el 500. Si tu middleware quiere registrar también los fallos, tiene que envolver la llamada en `try/except`, registrar y relanzar. O registrar un manejador para `Exception` (que Starlette pasa a `ServerErrorMiddleware`, no a `ExceptionMiddleware`).
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un middleware ASGI puro que añada la cabecera <code>x-tiempo</code> con los milisegundos que tardó la petición, y pruébalo con Starlette y <code>TestClient</code>.</summary>

Como un middleware ASGI no recibe la respuesta como objeto, hay que interceptar el mensaje `http.response.start` envolviendo `send` y añadir la cabecera a su lista (en bytes y en minúsculas). El tiempo hay que medirlo hasta ese momento, porque después ya no se pueden añadir cabeceras.

```python
import time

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
                ms = (time.perf_counter() - inicio) * 1000
                mensaje["headers"] = [*mensaje["headers"], (b"x-tiempo", f"{ms:.1f}".encode())]
            await send(mensaje)

        await self.app(scope, receive, send_con_tiempo)

app_crono = Starlette(routes=[Route("/hola/{nombre}", saludo)], middleware=[Middleware(Cronometro)])
r = TestClient(app_crono).get("/hola/eva")
print(r.json()["hola"], float(r.headers["x-tiempo"]) >= 0)  # => eva True
```

Se deja pasar sin tocar todo lo que no es `http` (lifespan, websocket). Y se crea una lista nueva de cabeceras en lugar de hacer `append` sobre la original, por si otra capa la reutiliza.
</details>

<details class="ej" markdown="1">
<summary>3. Revisando una PR generada por IA ves <code>app = Starlette()</code> seguido de <code>@app.route("/salud")</code> y <code>@app.on_event("startup")</code>. Las pruebas fallan con <code>AttributeError</code>. ¿Por qué y cómo lo reescribes?</summary>

Ese código es de Starlette 0.x. En Starlette 1.0 se eliminaron los decoradores de la aplicación (`route`, `websocket_route`, `exception_handler`, `middleware`) y los eventos `on_startup`/`on_shutdown`/`on_event`. La IA reproduce un patrón que vio mucho en código antiguo. La reescritura usa declaración explícita y lifespan:

```py
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app):
    app.state.pool = await crear_pool()  # antes: @app.on_event("startup")
    yield
    await app.state.pool.close()          # antes: @app.on_event("shutdown")

async def salud(request):
    return JSONResponse({"ok": True})

app = Starlette(routes=[Route("/salud", salud)], lifespan=lifespan)
```

El lifespan tiene una ventaja más allá de la compatibilidad: el arranque y el cierre quedan en una sola función, y el recurso que abres está en el mismo ámbito que el código que lo cierra (capítulo 14). Si el proyecto usa FastAPI, `@app.get("/salud")` sigue funcionando, porque es de FastAPI; lo que conviene cambiar igualmente es el `on_event`.
</details>
