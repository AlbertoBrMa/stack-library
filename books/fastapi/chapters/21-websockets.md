# WebSockets

Con SSE (capítulo 20), el servidor puede hablar cuando quiera, pero el cliente solo puede contestar abriendo otra petición. Para un chat, un editor colaborativo o un juego, eso se queda corto: los dos lados necesitan enviar mensajes en cualquier momento por la misma conexión. Eso es un **WebSocket**: una conexión TCP que empieza siendo HTTP y, tras un apretón de manos, se convierte en un canal bidireccional de mensajes.

Vas a ver el apretón de manos, los mensajes ASGI, la clase `WebSocket`, las desconexiones, la difusión a varios clientes (y por qué falla con dos workers), dependencias y seguridad (0.144) y las pruebas con `TestClient.websocket_connect`.

## El *upgrade*: de HTTP a WebSocket

Un WebSocket empieza con una petición HTTP/1.1 normal, con unas cabeceras especiales:

```text
GET /chat HTTP/1.1
Host: api.ejemplo.com
Upgrade: websocket
Connection: Upgrade
Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==
Sec-WebSocket-Version: 13
Sec-WebSocket-Protocol: chat.v1
```

Si el servidor acepta, contesta `101 Switching Protocols` y, a partir de ahí, por ese socket ya no viaja HTTP, sino **tramas** WebSocket (texto, binario, *ping*, *pong*, cierre):

```text
HTTP/1.1 101 Switching Protocols
Upgrade: websocket
Connection: Upgrade
Sec-WebSocket-Accept: s3pPLMBiTxaQ9kYGzzhZRbK+xOo=
Sec-WebSocket-Protocol: chat.v1
```

`Sec-WebSocket-Accept` demuestra que el servidor entiende el protocolo y no es un servidor HTTP cualquiera que devuelve la cabecera por error. Se calcula con un GUID fijo definido en el RFC 6455:

```python
import base64
import hashlib

GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
clave = "dGhlIHNhbXBsZSBub25jZQ=="
aceptacion = base64.b64encode(hashlib.sha1((clave + GUID).encode()).digest()).decode()
print(aceptacion)  # => s3pPLMBiTxaQ9kYGzzhZRbK+xOo=
```

No es seguridad (cualquiera puede calcularlo): solo protege contra confusiones entre protocolos. Todo esto lo hace el servidor. Uvicorn delega el protocolo en la librería `websockets` (o en `wsproto`; se elige con `--ws`). Tu aplicación nunca ve tramas ni cabeceras `Sec-WebSocket-*`. Ve mensajes ASGI.

## Los mensajes ASGI de un WebSocket

En el capítulo 3 viste los tipos de `scope`. Una conexión WebSocket llega con `scope["type"] == "websocket"` y vive mientras la función de la app no termine. El intercambio es:

| Dirección | Mensaje | Cuándo |
|---|---|---|
| servidor → app | `websocket.connect` | llegó la petición de *upgrade* |
| app → servidor | `websocket.accept` | la app acepta: el servidor responde `101` |
| app → servidor | `websocket.close` | antes de aceptar: rechazo (el servidor responde `403`); después: cierre |
| servidor → app | `websocket.receive` | llegó un mensaje (`text` o `bytes`) |
| app → servidor | `websocket.send` | enviar un mensaje |
| servidor → app | `websocket.disconnect` | el cliente cerró, con su `code` |

Una app de eco sin framework, probada con una cola como `receive`:

```python
import asyncio

async def eco(scope, receive, send):
    assert scope["type"] == "websocket"
    await receive()  # websocket.connect
    await send({"type": "websocket.accept"})
    while True:
        mensaje = await receive()
        if mensaje["type"] == "websocket.disconnect":
            return
        await send({"type": "websocket.send", "text": mensaje["text"].upper()})

async def probar():
    entrada = asyncio.Queue()
    for m in [
        {"type": "websocket.connect"},
        {"type": "websocket.receive", "text": "hola"},
        {"type": "websocket.disconnect", "code": 1000},
    ]:
        entrada.put_nowait(m)
    salida = []

    async def send(m):
        salida.append(m)

    await eco({"type": "websocket", "path": "/"}, entrada.get, send)
    return salida

print(asyncio.run(probar()))  # => [{'type': 'websocket.accept'}, {'type': 'websocket.send', 'text': 'HOLA'}]
```

Cada conexión es **una llamada a la app que dura lo que dura la conexión**, minutos u horas. Mil clientes conectados son mil corrutinas vivas en el worker: barato en asyncio (capítulo 4), pero cada una retiene su memoria y lo que haya abierto.

## `WebSocket` en FastAPI

FastAPI registra estas rutas con `@app.websocket(...)`, que crea un `APIWebSocketRoute`. Su manejador (`get_websocket_app` en `fastapi/routing.py`) resuelve las dependencias igual que en HTTP y llama a tu función con un objeto `WebSocket`, que es la clase de Starlette reexportada en `fastapi`:

```python
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.testclient import TestClient

app = FastAPI()
eventos = []

@app.websocket("/eco")
async def eco_ws(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            texto = await websocket.receive_text()
            await websocket.send_text(f"eco: {texto}")
    except WebSocketDisconnect as e:
        eventos.append(f"el cliente se fue con código {e.code}")

client = TestClient(app)
with client.websocket_connect("/eco") as ws:
    ws.send_text("hola")
    print(ws.receive_text())  # => eco: hola
print(eventos)  # => ['el cliente se fue con código 1000']
```

`WebSocket` es una máquina de estados (`starlette/websockets.py`) que envuelve los mensajes ASGI:

- `accept(subprotocol=None, headers=None)`: espera el `websocket.connect` si aún no llegó y envía `websocket.accept`.
- `receive_text()`, `receive_bytes()` y `receive_json()`: esperan un `websocket.receive`. Si llega `websocket.disconnect`, **lanzan `WebSocketDisconnect`** con el código de cierre.
- `iter_text()`, `iter_bytes()` e `iter_json()`: generadores asíncronos que **capturan** `WebSocketDisconnect` y terminan sin error. Con ellos, un `async for` acaba solo cuando el cliente se va.
- `send_text()`, `send_bytes()` y `send_json()`. `send_json` usa `json.dumps` con separadores compactos y `ensure_ascii=False`: no pasa por Pydantic. Si envías modelos, serialízalos tú con `model_dump_json()` o `model_dump(mode="json")`.
- `close(code=1000, reason=None)`.

Además, como `Request`, hereda de `HTTPConnection`: tiene `headers`, `query_params`, `path_params`, `cookies`, `url`, `client` y `state`.

Los parámetros de la función se resuelven como en HTTP: path, query, cabeceras y cookies (no hay cuerpo). Si no validan, FastAPI cierra con el código **1008** (*policy violation*) y los errores en el motivo. Ojo: como el cierre llega antes del `accept`, con Uvicorn el cliente real no ve ese código, sino un `403` en el *upgrade* (la tabla de arriba). El `TestClient` sí te lo enseña:

```python
@app.websocket("/sala/{sala_id}")
async def sala(websocket: WebSocket, sala_id: int, nick: str):
    await websocket.accept()
    await websocket.send_json({"sala": sala_id, "nick": nick})
    await websocket.close()

with client.websocket_connect("/sala/7?nick=ana") as ws:
    print(ws.receive_json())  # => {'sala': 7, 'nick': 'ana'}

try:
    with client.websocket_connect("/sala/siete?nick=ana") as ws:
        pass
except WebSocketDisconnect as e:
    print(e.code)  # => 1008
```

El motivo del cierre (`e.reason`) lleva la lista de errores de validación, generada por `websocket_request_validation_exception_handler` en `fastapi/exception_handlers.py`.

### Subprotocolos y códigos de cierre

El cliente puede proponer subprotocolos (`Sec-WebSocket-Protocol`) y el servidor elige uno en `accept`. Los códigos de cierre 4000–4999 son para tu aplicación; 1000 es cierre normal y 1008, violación de política.

```python
@app.websocket("/v1")
async def v1(websocket: WebSocket):
    await websocket.accept(subprotocol="chat.v1")
    await websocket.close(code=4000, reason="sesión caducada")

with client.websocket_connect("/v1", subprotocols=["chat.v1"]) as ws:
    print(ws.accepted_subprotocol)  # => chat.v1
    try:
        ws.receive_text()
    except WebSocketDisconnect as e:
        print(e.code, e.reason)  # => 4000 sesión caducada
```

## Detectar que el cliente se ha ido

En HTTP, una desconexión era un caso raro. En WebSockets es **el final normal** de toda conexión, y llega de tres formas:

1. **Cierre limpio**: el cliente envía una trama de cierre. Tu `receive_*` lanza `WebSocketDisconnect` con su código (1000, 1001 si el navegador cambia de página…).
2. **Conexión rota**: el móvil pierde la cobertura y no llega trama de cierre. El sistema operativo puede tardar mucho en notarlo. Por eso Uvicorn envía *pings* de protocolo cada 20 segundos (`ws_ping_interval`) y cierra si no recibe el *pong* en otros 20 (`ws_ping_timeout`). Entonces tu `receive_*` recibe la desconexión. Y si es el servidor el que se apaga (un despliegue), Uvicorn cierra las conexiones con 1012 (*service restart*).
3. **Al enviar**: si escribes en una conexión ya cerrada, Uvicorn lanza `ClientDisconnected` (una subclase de `OSError`) y Starlette la convierte en `WebSocketDisconnect(code=1006)`.

La consecuencia práctica: **una corrutina que solo envía no se entera de que el cliente se ha ido** hasta que intenta enviar. Si tu endpoint solo emite (cotizaciones, notificaciones) y nunca llama a `receive`, no verá un cierre limpio del cliente. El patrón robusto es tener siempre a alguien escuchando: un grupo de tareas con una que recibe y otra que envía, de forma que cuando una termina, se cancela la otra.

```py
import asyncio

@app.websocket("/cotizaciones")
async def cotizaciones(websocket: WebSocket):
    await websocket.accept()

    async def escuchar():
        async for _ in websocket.iter_text():  # termina con el cierre
            pass

    async def emitir():
        while True:
            await websocket.send_json(await siguiente_cotizacion())

    tareas = [asyncio.create_task(escuchar()), asyncio.create_task(emitir())]
    hechas, pendientes = await asyncio.wait(tareas, return_when=asyncio.FIRST_COMPLETED)
    for t in pendientes:
        t.cancel()
```

(Es la misma idea que `StreamingResponse` con `listen_for_disconnect`, en el capítulo 20.)

Uvicorn tiene más límites que conviene conocer: `ws_max_size` (16 MiB por mensaje por defecto) y `ws_max_queue` (32 mensajes recibidos en cola por defecto). Si tu código no lee, la cola se llena y el servidor deja de leer del socket: es la contrapresión del lado de entrada.

## Difundir a varios clientes

El ejemplo clásico es un chat: lo que escribe uno lo reciben todos. Necesitas recordar las conexiones abiertas, y lo normal es un **gestor de conexiones**:

```python
class GestorConexiones:
    def __init__(self):
        self.activas: set[WebSocket] = set()

    async def conectar(self, websocket: WebSocket):
        await websocket.accept()
        self.activas.add(websocket)

    def desconectar(self, websocket: WebSocket):
        self.activas.discard(websocket)

    async def difundir(self, texto: str):
        for ws in list(self.activas):  # copia: el conjunto puede cambiar mientras esperamos
            try:
                await ws.send_text(texto)
            except WebSocketDisconnect:
                self.desconectar(ws)

gestor = GestorConexiones()
app = FastAPI()

@app.websocket("/chat/{nombre}")
async def chat(websocket: WebSocket, nombre: str):
    await gestor.conectar(websocket)
    try:
        async for texto in websocket.iter_text():
            await gestor.difundir(f"{nombre}: {texto}")
    finally:
        gestor.desconectar(websocket)
        await gestor.difundir(f"{nombre} se ha ido")

with TestClient(app) as client:
    with client.websocket_connect("/chat/ana") as ana:
        with client.websocket_connect("/chat/luis") as luis:
            ana.send_text("hola")
            print(ana.receive_text(), "|", luis.receive_text())  # => ana: hola | ana: hola
        print(ana.receive_text())  # => luis se ha ido
    print(len(gestor.activas))  # => 0
```

`with TestClient(app) as client:` importa aquí: así todas las conexiones del test comparten el mismo bucle de eventos, como en un worker de verdad. El `finally` garantiza que la conexión sale del conjunto pase lo que pase.

Funciona, pero tiene tres límites que conviene ver antes de que te los encuentres en producción:

- **Un cliente lento frena a todos.** `difundir` espera cada `send_text` en secuencia. Si el búfer de un cliente está lleno, `send` se queda esperando (contrapresión) y los demás no reciben nada. Con muchos clientes, envía en paralelo con un `TaskGroup` y un *timeout* por cliente, o dale a cada conexión su propia cola acotada y una tarea que la vacía, y desconecta a quien no dé abasto.
- **El estado vive en un proceso.** `gestor.activas` es un objeto de Python en la memoria de **un** worker. Con `fastapi run --workers 4` (capítulo 26) tienes cuatro gestores, y cada cliente está conectado a uno solo: Ana, en el worker 1, no recibe lo que escribe Luis, en el worker 3. Y si escalas a varias máquinas, peor.
- **Se pierde al reiniciar.** Un despliegue cierra todas las conexiones. Los clientes tienen que reconectarse (con espera exponencial) y recuperar lo que se perdieron.

La solución estándar para el segundo punto es un **bus de mensajes** compartido: cada worker publica lo que recibe y se suscribe para reenviar a sus propios clientes. Redis Pub/Sub es lo más habitual (Postgres `LISTEN/NOTIFY` o NATS también sirven):

```py
import redis.asyncio as redis

r = redis.from_url("redis://localhost")

async def publicar(texto: str):
    await r.publish("chat", texto)

async def reenviar_a_mis_clientes():  # una tarea por worker, lanzada en el lifespan
    async with r.pubsub() as ps:
        await ps.subscribe("chat")
        async for m in ps.listen():
            if m["type"] == "message":
                await gestor.difundir(m["data"].decode())
```

(Este bloque necesita un servidor Redis y la librería `redis`, que no forman parte de `fastapi[standard]`.) El endpoint ya no llama a `gestor.difundir` directamente, sino a `publicar`, y cada worker reenvía lo que llega a sus conexiones. Pub/Sub no guarda nada: si necesitas historial o entrega garantizada, usa Redis Streams o una base de datos.

## Dependencias y seguridad

Las dependencias funcionan en WebSockets igual que en HTTP (capítulo 12), con una diferencia de tiempos: las dependencias con `yield` salen **cuando termina tu función**, es decir, cuando se cierra la conexión. Una sesión de base de datos obtenida con `Depends` en un WebSocket queda abierta durante toda la conexión, que pueden ser horas. Abre sesiones cortas dentro del bucle, por mensaje.

```python
from typing import Annotated
from fastapi import Depends

traza = []

async def recurso():
    traza.append("abre")
    yield "r"
    traza.append("cierra")

@app.websocket("/con-recurso")
async def con_recurso(websocket: WebSocket, r: Annotated[str, Depends(recurso)]):
    await websocket.accept()
    async for texto in websocket.iter_text():
        traza.append(texto)
    traza.append("fin del endpoint")

with TestClient(app).websocket_connect("/con-recurso") as ws:
    ws.send_text("msg")
print(traza)  # => ['abre', 'msg', 'fin del endpoint', 'cierra']
```

Para la autenticación hay una restricción del navegador: la API `WebSocket` de JavaScript **no permite añadir cabeceras**, así que no puedes enviar `Authorization: Bearer …` desde el navegador. Las opciones habituales son:

- una cookie de sesión (el navegador la envía en el *upgrade*), con la comprobación de `Origin` correspondiente, porque **CORS no se aplica a WebSockets**: el navegador conecta a cualquier origen y es tu servidor quien debe rechazar orígenes ajenos;
- un *token* de un solo uso y vida corta en la query (`/ws?ticket=…`), obtenido antes con una petición HTTP autenticada (los tokens en la URL acaban en los logs: por eso se usan de un solo uso);
- autenticarse con el primer mensaje tras `accept`.

Desde la 0.144, las clases de `fastapi.security` aceptan cualquier `HTTPConnection`, así que funcionan también en WebSockets. Si faltan las credenciales lanzan la misma `HTTPException(401)` que en HTTP. Como aún no se ha aceptado la conexión, Starlette la envía como una **respuesta HTTP de rechazo** usando la extensión ASGI *WebSocket Denial Response* (mensajes `websocket.http.response.start`/`body`), que Uvicorn anuncia en el `scope`. El cliente recibe un 401 de verdad en lugar del `403` genérico que produce un `close` antes de aceptar. En el `TestClient` aparece como `WebSocketDenialResponse`, que es a la vez un `WebSocketDisconnect` y una respuesta de httpx:

```python
from fastapi.security import APIKeyQuery

clave_api = APIKeyQuery(name="ticket")

@app.websocket("/privado")
async def privado(websocket: WebSocket, ticket: Annotated[str, Depends(clave_api)]):
    await websocket.accept()
    await websocket.send_text("dentro")

client = TestClient(app)
try:
    with client.websocket_connect("/privado"):
        pass
except WebSocketDisconnect as e:
    print(type(e).__name__, e.status_code, e.json())  # => WebSocketDenialResponse 401 {'detail': 'Not authenticated'}

with client.websocket_connect("/privado?ticket=abc") as ws:
    print(ws.receive_text())  # => dentro
```

También puedes lanzar `WebSocketException` con un código propio desde la dependencia. Antes del `accept`, ese cierre se convierte en Uvicorn en un `403` genérico (el código y el motivo solo los ve el `TestClient`); después del `accept`, el cliente recibe el código. Por eso, si el frontend necesita distinguir motivos, acepta y cierra con un código 4xxx. Ten en cuenta también que la API `WebSocket` del navegador no expone el estado HTTP de un rechazo: solo ve un error y un cierre 1006. El 401 sirve a otros clientes (móviles, servicios) y a tus logs.

```python
from fastapi import Query, WebSocketException, status

async def usuario_ws(ticket: Annotated[str | None, Query()] = None) -> str:
    if ticket != "t-123":
        raise WebSocketException(code=status.WS_1008_POLICY_VIOLATION, reason="ticket inválido")
    return "ana"

@app.websocket("/perfil")
async def perfil(websocket: WebSocket, usuario: Annotated[str, Depends(usuario_ws)]):
    await websocket.accept()
    await websocket.send_text(f"hola, {usuario}")

try:
    with client.websocket_connect("/perfil?ticket=falso"):
        pass
except WebSocketDisconnect as e:
    print(e.code, e.reason)  # => 1008 ticket inválido
```

Ojo: la autenticación solo se comprueba en el *upgrade*. Si el token caduca o revocas al usuario a mitad de una conexión de tres horas, nadie se entera. Si eso importa, vuelve a comprobarlo periódicamente o al procesar acciones sensibles, y cierra con un código propio (4001, por ejemplo) para que el cliente sepa que tiene que volver a autenticarse.

## Probar WebSockets con `TestClient`

`client.websocket_connect(url, subprotocols=..., headers=...)` devuelve un `WebSocketTestSession`, que se usa como gestor de contexto. Por dentro (`starlette/testclient.py`), lanza tu app en un portal de AnyIO con dos *memory object streams* como `receive` y `send` (el capítulo 24 explica el portal). Al entrar envía `websocket.connect` y espera la respuesta. Si la app cierra sin aceptar, lanza `WebSocketDisconnect`; si envía una respuesta de rechazo, lanza `WebSocketDenialResponse`. Al salir del `with`, envía un cierre con código 1000.

Recomendaciones para los tests:

- Usa siempre `with`, para que la conexión se cierre aunque falle un `assert`.
- `receive_text()` **bloquea** hasta que llegue un mensaje. Si la app nunca envía, el test se cuelga. Diseña el protocolo para que haya siempre una respuesta que esperar, o cierra desde el servidor.
- Para varios clientes que comparten estado, usa `with TestClient(app) as client`, que además ejecuta el lifespan.
- Prueba los caminos de error, no solo el feliz: parámetros no válidos (1008), autenticación (401) y la desconexión a mitad de la conversación (la limpieza del `finally`).

## Resumen

- Un WebSocket empieza como una petición HTTP con `Upgrade: websocket`; el servidor responde `101` y la conexión pasa a llevar tramas. `Sec-WebSocket-Accept` solo evita confusiones de protocolo.
- En ASGI: `websocket.connect` → `accept` → `receive`/`send` → `disconnect`/`close`. Cada conexión es una llamada a la app que dura lo que dura la conexión.
- `receive_*` lanza `WebSocketDisconnect`; `iter_*` la captura y termina. `send_json` no usa Pydantic.
- Un endpoint que solo envía no ve el cierre del cliente: escucha siempre en paralelo. Uvicorn manda *pings* cada 20 s para detectar conexiones muertas.
- Un gestor de conexiones en memoria vale para un worker. Con varios workers o máquinas necesitas un bus compartido (Redis Pub/Sub). Ojo con los clientes lentos al difundir.
- Las dependencias con `yield` salen al cerrar la conexión: no retengas sesiones de base de datos durante horas.
- Desde la 0.144, la seguridad de `fastapi.security` funciona en WebSockets; un fallo antes de aceptar produce un rechazo HTTP 401. `WebSocketException` cierra con el código que elijas, aunque antes del `accept` Uvicorn lo convierte en un 403. CORS no protege WebSockets: comprueba `Origin`.
- `TestClient.websocket_connect` prueba todo sin red; usa `with TestClient(app)` para compartir estado entre clientes.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un endpoint WebSocket envía notificaciones con <code>while True: await ws.send_json(await cola.get())</code> y nunca llama a <code>receive</code>. Los usuarios cierran la pestaña, pero el número de corrutinas vivas en el servidor no baja. ¿Por qué?</summary>

Cuando el navegador cierra la pestaña, envía una trama de cierre. El servidor la convierte en un mensaje `websocket.disconnect`, pero ese mensaje se queda esperando a que la app llame a `receive()`, y este endpoint nunca lo hace. La corrutina sigue bloqueada en `cola.get()`. Solo se enterará al intentar el siguiente `send_json`, que fallará con `WebSocketDisconnect(1006)`. Si la cola de ese usuario no recibe nada en horas, la corrutina sigue viva horas, con lo que retenga.

El arreglo es tener siempre una tarea escuchando (`async for _ in ws.iter_text(): pass`) en paralelo con la que envía, y cancelar la que envía cuando la que escucha termina, como en el ejemplo de cotizaciones del capítulo.
</details>

<details class="ej" markdown="1">
<summary>2. Amplía el chat del capítulo para que el primer mensaje de cada cliente sea su nombre. Si no llega un nombre válido (vacío o de más de 20 caracteres), el servidor cierra con el código 4003. Pruébalo.</summary>

El nombre llega como primer mensaje, así que hay que aceptar antes de leerlo. Por eso el rechazo es un `close` tras el `accept`, no una respuesta de rechazo HTTP:

```python
app = FastAPI()
gestor = GestorConexiones()

@app.websocket("/chat2")
async def chat2(websocket: WebSocket):
    await gestor.conectar(websocket)
    nombre = (await websocket.receive_text()).strip()
    if not nombre or len(nombre) > 20:
        gestor.desconectar(websocket)
        await websocket.close(code=4003, reason="nombre no válido")
        return
    try:
        async for texto in websocket.iter_text():
            await gestor.difundir(f"{nombre}: {texto}")
    finally:
        gestor.desconectar(websocket)

with TestClient(app) as client:
    with client.websocket_connect("/chat2") as ws:
        ws.send_text("   ")
        try:
            ws.receive_text()
        except WebSocketDisconnect as e:
            print(e.code, e.reason)  # => 4003 nombre no válido
    with client.websocket_connect("/chat2") as ws:
        ws.send_text("eva")
        ws.send_text("buenas")
        print(ws.receive_text())  # => eva: buenas
```

Dos detalles: el cliente rechazado se quita del gestor **antes** de cerrar, para que ninguna difusión intente escribirle; y el código está en el rango 4000–4999, reservado a las aplicaciones, para que el frontend distinga "nombre no válido" (no reintentes) de "conexión caída" (reintenta).
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: en local, el chat funciona. En producción, con <code>fastapi run --workers 4</code> detrás de un balanceador, los usuarios dicen que "a veces" no ven los mensajes de otros. Explica el fallo y cómo lo arreglarías.</summary>

Cada worker es un proceso distinto, con su propio `gestor` en memoria. El balanceador reparte las conexiones entre los cuatro, así que dos usuarios ven sus mensajes solo si han caído en el mismo worker: con cuatro workers, eso pasa más o menos una de cada cuatro veces. De ahí el "a veces". En local, con un solo proceso, todos comparten gestor y no se nota.

El arreglo es sacar la difusión del proceso: cada worker **publica** los mensajes en un canal compartido (Redis Pub/Sub, `LISTEN/NOTIFY` de Postgres, NATS) y tiene una tarea, arrancada en el lifespan (capítulo 14), **suscrita** a ese canal que reenvía a sus propias conexiones. El gestor en memoria sigue existiendo, pero solo para las conexiones locales.

Las "sesiones pegajosas" del balanceador no ayudan: fijan cada usuario a un worker, pero el problema es que usuarios distintos estén en workers distintos. Y el `TestClient`, de un solo proceso, nunca reproducirá este fallo: hace falta un test de integración con varios procesos.
</details>
