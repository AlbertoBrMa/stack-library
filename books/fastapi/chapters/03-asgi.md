# ASGI por dentro

Entre Uvicorn y FastAPI hay un contrato de una sola línea: `await app(scope, receive, send)`. Todo lo que hace FastAPI se construye encima de esa llamada. Si entiendes ASGI, entiendes por qué un middleware no puede leer el cuerpo "gratis", por qué una respuesta en streaming no puede cambiar su código de estado a medias o cómo `TestClient` prueba tu API sin red.

Vas a escribir aplicaciones ASGI sin framework y a llamarlas a mano con `asyncio.run`, haciendo tú de servidor: HTTP, WebSocket, lifespan y, al final, una app de FastAPI.

## El punto de partida: WSGI

El contrato anterior es WSGI (PEP 3333): la aplicación es una función síncrona que recibe la petición en un diccionario (`environ`) y una función para empezar la respuesta (`start_response`), y devuelve el cuerpo como un iterable de bytes:

```python
def app_wsgi(environ, start_response):
    nombre = environ["PATH_INFO"].strip("/") or "mundo"
    start_response("200 OK", [("Content-Type", "text/plain")])
    return [f"hola, {nombre}".encode()]

estado = {}
def start_response(status, headers):
    estado["status"] = status

cuerpo = b"".join(app_wsgi({"REQUEST_METHOD": "GET", "PATH_INFO": "/ana"}, start_response))
print(estado["status"], cuerpo)  # => 200 OK b'hola, ana'
```

Django y Flask nacieron sobre WSGI, pero el modelo tiene dos límites de diseño:

- **Una petición ocupa un hilo de principio a fin.** Mientras espera a la base de datos, el hilo está bloqueado: 1.000 peticiones esperando son 1.000 hilos.
- **Solo existe petición → respuesta.** No hay forma de modelar una conexión que dura (un WebSocket), ni de avisar de que el cliente se ha ido.

ASGI nació en Django Channels para quitar esos límites: la app es una **corrutina** que **intercambia mensajes** con el servidor mientras dura la conexión.

## La firma: `scope`, `receive` y `send`

Una aplicación ASGI 3 es cualquier cosa que se pueda llamar así:

```py
async def app(scope: dict, receive: Callable[[], Awaitable[dict]], send: Callable[[dict], Awaitable[None]]) -> None: ...
```

- **`scope`** describe la conexión: tipo (`"http"`, `"websocket"` o `"lifespan"`), método, ruta, cabeceras… En HTTP hay uno por petición.
- **`receive()`** devuelve el siguiente **evento entrante**: un trozo del cuerpo, un mensaje del WebSocket, la desconexión.
- **`send(mensaje)`** emite un **evento saliente**: el inicio de la respuesta, un trozo del cuerpo…

Los mensajes son diccionarios con una clave `"type"`. Haz tú de servidor:

```python
import asyncio

async def saluda(scope, receive, send):
    assert scope["type"] == "http"
    nombre = scope["path"].strip("/") or "mundo"
    await send({"type": "http.response.start", "status": 200,
                "headers": [(b"content-type", b"text/plain")]})
    await send({"type": "http.response.body", "body": f"hola, {nombre}".encode()})

async def receive_vacio():
    return {"type": "http.request", "body": b"", "more_body": False}

enviados = []
async def guardar(mensaje):
    enviados.append(mensaje)

scope = {"type": "http", "method": "GET", "path": "/ana", "query_string": b"", "headers": []}
asyncio.run(saluda(scope, receive_vacio, guardar))
print([m["type"] for m in enviados])  # => ['http.response.start', 'http.response.body']
print(enviados[0]["status"], enviados[1]["body"])  # => 200 b'hola, ana'
```

Es lo que hacen Uvicorn (capítulo 2) y `TestClient`, y por eso `TestClient` funciona con cualquier app ASGI. (En ASGI 2, la versión anterior, la app se instanciaba con el `scope` y luego se llamaba con `receive` y `send`; Uvicorn aún la adapta.)

## El `scope` de una petición HTTP

Un servidor, o `TestClient`, rellena muchas más claves. Una app espía:

```python
from starlette.testclient import TestClient

visto = {}

async def espia(scope, receive, send):
    visto.update(scope)
    await send({"type": "http.response.start", "status": 204, "headers": []})
    await send({"type": "http.response.body", "body": b""})

r = TestClient(espia).get("/buscar/caf%C3%A9?q=a%20b&q=c", headers={"X-Token": "abc"})
print(r.status_code)  # => 204
print(visto["method"], visto["path"], visto["raw_path"])  # => GET /buscar/café b'/buscar/caf%C3%A9'
print(visto["query_string"])  # => b'q=a%20b&q=c'
print([h for h in visto["headers"] if h[0] == b"x-token"])  # => [(b'x-token', b'abc')]
```

- **`path` va descodificado** (`café`); el original queda en `raw_path`.
- **`query_string` va en bytes, sin interpretar.** Que `q` aparezca dos veces o que `%20` sea un espacio lo resuelve el framework: Starlette en `request.query_params`, FastAPI al decidir si `q` es `str` o `list[str]` (capítulo 8).
- **Las cabeceras son una lista de pares de bytes** en minúsculas: lista porque HTTP permite repetirlas (`Set-Cookie`), bytes porque HTTP no garantiza ninguna codificación.
- **`client`** y **`server`** son `(host, puerto)`; `root_path` es el prefijo bajo el que se monta la app (capítulo 26); `state` es una copia del estado del lifespan.

Uvicorn añade además `"asgi": {"version": "3.0", ...}`; `TestClient` no.

## Leer el cuerpo: `http.request` y `more_body`

El cuerpo no está en el `scope`: puede no haber llegado o ser enorme. `receive()` lo entrega en mensajes `http.request`, con `more_body=True` mientras queden trozos:

```python
def http_scope(metodo, ruta, query=b"", headers=()):
    return {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1",
            "method": metodo, "scheme": "http", "path": ruta, "raw_path": ruta.encode(),
            "query_string": query, "root_path": "", "headers": list(headers),
            "client": ("127.0.0.1", 50000), "server": ("127.0.0.1", 8000)}

async def llamar(app, scope, trozos=(b"",)):
    """Hace de servidor: entrega el cuerpo en trozos y guarda lo que envía la app."""
    entrantes = [{"type": "http.request", "body": t, "more_body": i < len(trozos) - 1}
                 for i, t in enumerate(trozos)]
    enviados = []
    async def receive():
        return entrantes.pop(0) if entrantes else {"type": "http.disconnect"}
    async def send(mensaje):
        enviados.append(mensaje)
    await app(scope, receive, send)
    return enviados

async def contar(scope, receive, send):
    total, mensajes = 0, 0
    while True:
        mensaje = await receive()
        total += len(mensaje.get("body", b""))
        mensajes += 1
        if not mensaje.get("more_body", False):
            break
    cuerpo = f"{total} bytes en {mensajes} mensajes".encode()
    await send({"type": "http.response.start", "status": 200,
                "headers": [(b"content-length", str(len(cuerpo)).encode())]})
    await send({"type": "http.response.body", "body": cuerpo})

salida = asyncio.run(llamar(contar, http_scope("POST", "/subir"), [b"hola ", b"desde ", b"ASGI"]))
print(salida[1]["body"])  # => b'15 bytes en 3 mensajes'
```

Consecuencias:

- **El cuerpo se puede procesar sin tenerlo entero en memoria**, trozo a trozo. `request.stream()` de Starlette es este bucle.
- **El cuerpo solo se puede leer una vez.** Cada `receive()` consume un mensaje: si un middleware lo lee, la app de debajo se queda sin él (ejercicio 3). La caché de `request.body()` vive en el objeto `Request`, no viaja a otras capas.
- **`http.disconnect`** avisa de que el cliente cerró la conexión; así funciona `request.is_disconnected()` (capítulo 20).

## Responder: `http.response.start` y `http.response.body`

La respuesta es un `http.response.start` con `status` y `headers` y uno o más `http.response.body`; con `more_body=True`, vendrán más. Así se hace streaming:

```python
async def cuenta_atras(scope, receive, send):
    await send({"type": "http.response.start", "status": 200,
                "headers": [(b"content-type", b"text/plain")]})
    for n in (3, 2, 1):
        await send({"type": "http.response.body", "body": f"{n}...".encode(), "more_body": True})
        await asyncio.sleep(0.01)  # aquí podría haber una consulta lenta
    await send({"type": "http.response.body", "body": b"despegue"})

r = TestClient(cuenta_atras).get("/")
print(r.text, r.headers.get("content-length"))  # => 3...2...1...despegue None
```

Uvicorn la enviaría con `transfer-encoding: chunked` (capítulo 2). Regla importante: **tras `http.response.start`, el estado y las cabeceras ya no se pueden cambiar**. Si la app falla a mitad, el cliente ya recibió un 200.

Las respuestas de Starlette (y de FastAPI) son, ellas mismas, **apps ASGI** que envían esos dos mensajes:

```python
from starlette.responses import JSONResponse

salida = asyncio.run(llamar(JSONResponse({"ok": True}, status_code=201), http_scope("GET", "/")))
print(salida[0]["status"], salida[0]["headers"])  # => 201 [(b'content-length', b'11'), (b'content-type', b'application/json')]
print(salida[1]["body"])  # => b'{"ok":true}'
```

Tras enviar el cuerpo, `Response.__call__` ejecuta sus tareas en segundo plano: por eso `BackgroundTasks` corre cuando el cliente ya tiene la respuesta (capítulo 22).

## Una API sin framework

Con esto ya puedes escribir una API con rutas, JSON, 404 y 405, sin framework:

```python
import json

tareas = []

async def responder(send, status, datos):
    cuerpo = json.dumps(datos).encode()
    await send({"type": "http.response.start", "status": status,
                "headers": [(b"content-type", b"application/json"),
                            (b"content-length", str(len(cuerpo)).encode())]})
    await send({"type": "http.response.body", "body": cuerpo})

async def leer_cuerpo(receive):
    partes = []
    while True:
        mensaje = await receive()
        partes.append(mensaje.get("body", b""))
        if not mensaje.get("more_body", False):
            return b"".join(partes)

async def api(scope, receive, send):
    if scope["type"] != "http":
        return
    if scope["path"] != "/tareas":
        return await responder(send, 404, {"detail": "Not Found"})
    if scope["method"] == "GET":
        return await responder(send, 200, tareas)
    if scope["method"] == "POST":
        tarea = json.loads(await leer_cuerpo(receive))
        tareas.append(tarea)
        return await responder(send, 201, tarea)
    await responder(send, 405, {"detail": "Method Not Allowed"})

cliente = TestClient(api)
print(cliente.post("/tareas", json={"titulo": "leer el capítulo 3"}).status_code)  # => 201
print(cliente.get("/tareas").json())  # => [{'titulo': 'leer el capítulo 3'}]
print(cliente.delete("/tareas").status_code, cliente.get("/otra").status_code)  # => 405 404
```

Falta mucho: un JSON inválido acaba en 500 y no hay validación ni parámetros en la ruta. El capítulo 6 lo convierte en un micro-framework.

Un **middleware ASGI** es lo mismo: una app que envuelve a otra y, si quiere cambiar la respuesta, envuelve también `send` (ejercicio 2). Así están escritos `CORSMiddleware`, `GZipMiddleware` y los middlewares de serie de FastAPI (capítulo 18).

## WebSocket: una conversación, no una petición

En un WebSocket, `scope["type"]` es `"websocket"` y la conexión dura lo que quieran las dos partes. Mensajes:

- entrantes: `websocket.connect`, `websocket.receive` (con `text` o `bytes`) y `websocket.disconnect` (con un `code`);
- salientes: `websocket.accept`, `websocket.send` y `websocket.close`.

Un eco en mayúsculas, conducido a mano:

```python
async def eco(scope, receive, send):
    assert scope["type"] == "websocket"
    assert (await receive())["type"] == "websocket.connect"
    await send({"type": "websocket.accept"})
    while True:
        mensaje = await receive()
        if mensaje["type"] == "websocket.disconnect":
            return
        await send({"type": "websocket.send", "text": mensaje["text"].upper()})

async def conversar(app, textos):
    entrantes = [{"type": "websocket.connect"}]
    entrantes += [{"type": "websocket.receive", "text": t} for t in textos]
    entrantes.append({"type": "websocket.disconnect", "code": 1000})
    enviados = []
    async def receive():
        return entrantes.pop(0)
    async def send(mensaje):
        enviados.append(mensaje)
    await app({"type": "websocket", "path": "/eco", "headers": []}, receive, send)
    return enviados

salida = asyncio.run(conversar(eco, ["hola", "adiós"]))
print([m.get("text", m["type"]) for m in salida])  # => ['websocket.accept', 'HOLA', 'ADIÓS']
```

La app decide si acepta: si envía `websocket.close` en lugar de `websocket.accept`, Uvicorn rechaza el *upgrade* con un 403. Así se autentican los WebSockets (capítulo 21).

## Lifespan: arrancar y apagar la aplicación

Abrir el pool de la base de datos al arrancar no pertenece a ninguna petición. Para eso está el `scope` `"lifespan"`, que el servidor abre **una vez por proceso**, antes de aceptar conexiones. Entran `lifespan.startup` y `lifespan.shutdown`; la app responde `lifespan.startup.complete` y `lifespan.shutdown.complete` (o `.failed`):

```python
async def con_lifespan(scope, receive, send):
    if scope["type"] == "lifespan":
        while True:
            mensaje = await receive()
            if mensaje["type"] == "lifespan.startup":
                scope["state"]["pool"] = "pool abierto"
                await send({"type": "lifespan.startup.complete"})
            elif mensaje["type"] == "lifespan.shutdown":
                await send({"type": "lifespan.shutdown.complete"})
                return
    elif scope["type"] == "http":
        await responder(send, 200, {"pool": scope["state"]["pool"]})

async def servidor_de_juguete(app):
    estado = {}
    eventos = asyncio.Queue()
    respuestas = []
    async def receive():
        return await eventos.get()
    async def send(mensaje):
        respuestas.append(mensaje["type"])
    tarea = asyncio.create_task(app({"type": "lifespan", "state": estado}, receive, send))
    await eventos.put({"type": "lifespan.startup"})
    await asyncio.sleep(0.01)
    peticion = http_scope("GET", "/") | {"state": estado.copy()}  # como hace Uvicorn
    salida = await llamar(app, peticion)
    await eventos.put({"type": "lifespan.shutdown"})
    await tarea
    return respuestas, salida[1]["body"]

print(asyncio.run(servidor_de_juguete(con_lifespan)))  # => (['lifespan.startup.complete', 'lifespan.shutdown.complete'], b'{"pool": "pool abierto"}')
```

Dos detalles copiados de Uvicorn. La tarea de lifespan vive todo el tiempo, esperando el `shutdown`: por eso encaja un `@asynccontextmanager`, con el arranque antes del `yield` y el apagado después (capítulo 14). Y cada petición recibe una **copia superficial** de `state`: sus claves son propias, pero el objeto pool es el mismo para todas.

Si la app falla con el `scope` de lifespan, Uvicorn (en modo `auto`) sigue sin él. `TestClient` solo lo envía dentro de `with TestClient(app) as client:`.

## FastAPI también es solo una app ASGI

Puedes llamar a una app de FastAPI con el mismo `llamar`:

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/doble/{n}")
async def doble(n: int):
    return {"resultado": n * 2}

salida = asyncio.run(llamar(app, http_scope("GET", "/doble/21")))
print([m["type"] for m in salida])  # => ['http.response.start', 'http.response.body']
print(salida[0]["status"], salida[1]["body"])  # => 200 b'{"resultado":42}'
salida = asyncio.run(llamar(app, http_scope("GET", "/doble/veinte")))
print(salida[0]["status"])  # => 422
```

Entre `llamar` y `doble` están todas las capas del capítulo 1, pero por fuera FastAPI es una corrutina más.

## WSGI frente a ASGI

| | WSGI | ASGI |
|---|---|---|
| Firma | `app(environ, start_response)` → iterable | `await app(scope, receive, send)` |
| Modelo | síncrono, una petición por hilo | asíncrono, mensajes |
| Cuerpo de la petición | `environ["wsgi.input"]`, fichero bloqueante | mensajes `http.request` |
| Protocolos | solo HTTP | HTTP, WebSocket, lifespan |
| Desconexión del cliente | no se notifica | `http.disconnect` |
| Servidores | Gunicorn, uWSGI, mod_wsgi | Uvicorn, Hypercorn, Daphne, Granian |

ASGI no acelera una petición concreta: mejora cuántas peticiones que esperan E/S atiende un proceso y permite conexiones largas, a cambio de que el código del bucle sea cooperativo (capítulo 4).

Una app WSGI antigua puede montarse dentro de una ASGI con un adaptador que la ejecuta en un pool de hilos. El `WSGIMiddleware` de Starlette (que FastAPI reexporta en `fastapi.middleware.wsgi`) está obsoleto y su aviso recomienda el paquete `a2wsgi`. Uvicorn también sirve WSGI con `--interface wsgi`, con un pool de 10 hilos. Útil para migrar poco a poco.

## Resumen

- ASGI: `await app(scope, receive, send)`. WSGI era síncrono y solo modelaba petición → respuesta.
- `scope` describe la conexión; `receive` trae eventos y `send` los emite, como diccionarios con `"type"`.
- En HTTP, `path` va descodificado; `query_string` y las cabeceras (pares en minúsculas), en bytes.
- El cuerpo llega en mensajes `http.request` con `more_body` y solo se puede leer una vez.
- Respuesta: un `http.response.start` y uno o más `http.response.body`; tras el `start`, el estado ya no cambia.
- Las respuestas de Starlette son apps ASGI; los middlewares, apps que envuelven a otras.
- WebSocket: `connect` → `accept` → `receive`/`send` → `disconnect`/`close`.
- Lifespan: `startup` y `shutdown`, una vez por proceso; su `state` se copia a cada petición.
- FastAPI, por fuera, es una app ASGI más: puedes llamarla a mano.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué ASGI entrega el cuerpo con `receive()` en lugar de pasarlo como un argumento `body: bytes`?</summary>

- **Tiempo.** Al llamar a la app, el servidor solo tiene seguras las cabeceras. Con `receive()`, una app (o un middleware) puede rechazar una petición sin autenticar sin esperar a recibir 100 MB. Ojo: FastAPI lee el cuerpo antes de resolver las dependencias (capítulo 9), así que eso no lo consigue una dependencia.
- **Memoria.** Un `body: bytes` obligaría a acumular el cuerpo entero; con mensajes se procesa por trozos y el servidor aplica control de flujo (capítulo 2).
- **Uniformidad.** El mismo canal avisa de la desconexión y, en WebSocket, trae cada mensaje.

El precio: el cuerpo se consume al leerlo, y quien lo lee primero tiene que reponerlo para los de debajo.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un middleware ASGI que guarde en una lista el método, la ruta y el código de estado de cada respuesta. Pruébalo con la API de tareas.</summary>

El código de estado solo aparece en el mensaje `http.response.start`, así que hay que interceptar `send`:

```python
def registrar(app, registro):
    async def middleware(scope, receive, send):
        if scope["type"] != "http":
            return await app(scope, receive, send)
        async def send_que_anota(mensaje):
            if mensaje["type"] == "http.response.start":
                registro.append((scope["method"], scope["path"], mensaje["status"]))
            await send(mensaje)
        await app(scope, receive, send_que_anota)
    return middleware

registro = []
cliente = TestClient(registrar(api, registro))
cliente.get("/tareas")
cliente.put("/tareas")
cliente.get("/nada")
print(registro)  # => [('GET', '/tareas', 200), ('PUT', '/tareas', 405), ('GET', '/nada', 404)]
```

No toca el cuerpo, así que funciona con streaming: es el patrón de cualquier middleware de métricas.
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero (o una IA) escribe un middleware que lee el cuerpo de cada petición para registrarlo. Desde entonces, los POST se quedan colgados. Reprodúcelo y arréglalo.</summary>

El middleware consume los mensajes `http.request`. Cuando la app llama al mismo `receive`, Uvicorn no tiene nada que darle y espera hasta que el cliente se desconecta: la petición se cuelga. Nuestro servidor de juguete devuelve `http.disconnect` en el acto, así que lo verás como un cuerpo vacío. Hay que pasarle a la app un `receive` nuevo que repita el cuerpo:

```python
def registra_cuerpo_mal(app, vistos):
    async def middleware(scope, receive, send):
        vistos.append(await leer_cuerpo(receive))
        await app(scope, receive, send)  # la app recibe un receive ya vacío
    return middleware

def registra_cuerpo_bien(app, vistos):
    async def middleware(scope, receive, send):
        cuerpo = await leer_cuerpo(receive)
        vistos.append(cuerpo)
        entregado = False
        async def receive_repetido():
            nonlocal entregado
            if not entregado:
                entregado = True
                return {"type": "http.request", "body": cuerpo, "more_body": False}
            return await receive()  # después, lo que diga el servidor (p. ej., la desconexión)
        await app(scope, receive_repetido, send)
    return middleware

vistos = []
salida = asyncio.run(llamar(registra_cuerpo_mal(contar, vistos), http_scope("POST", "/"), [b"hola"]))
print(vistos, salida[1]["body"])  # => [b'hola'] b'0 bytes en 1 mensajes'
salida = asyncio.run(llamar(registra_cuerpo_bien(contar, vistos), http_scope("POST", "/"), [b"hola"]))
print(salida[1]["body"])  # => b'4 bytes en 1 mensajes'
```

Aun así, carga en memoria el cuerpo entero de cada petición y rompe el streaming de subidas. En producción, limita el tamaño o registra solo donde haga falta, por ejemplo con una dependencia (capítulo 18).
</details>
