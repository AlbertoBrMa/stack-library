# Streaming, SSE y JSON Lines

Hasta ahora, cada endpoint del libro calculaba un resultado completo y lo devolvía de una vez. Ese modelo falla en tres casos: cuando la respuesta tarda en generarse (los tokens de un LLM: el usuario mira una pantalla en blanco aunque la primera palabra esté lista), cuando es enorme (exportar un millón de filas obliga a tener el cuerpo entero en memoria) y cuando no termina nunca (un panel de notificaciones en vivo). La solución es enviar la respuesta **por trozos**, a medida que se produce. El precio: el código de estado y las cabeceras salen **antes** de saber si todo irá bien.

En este capítulo vas a ver el streaming a nivel ASGI, `StreamingResponse`, los endpoints con `yield` que emiten JSON Lines (0.134) y Server-Sent Events (0.135), qué pasa cuando el cliente se va y cómo encajan las dependencias con `yield`.

## El streaming en ASGI: varios mensajes `http.response.body`

Una respuesta ASGI (capítulo 3) es un `http.response.start` con el estado y las cabeceras y uno o más `http.response.body`. Mientras `more_body` valga `True`, el servidor sabe que vienen más trozos y los va escribiendo en el socket (en HTTP/1.1, con `Transfer-Encoding: chunked`). Puedes verlo llamando a un `StreamingResponse` a mano, con un `send` que solo apunta los mensajes:

```python
import asyncio
from starlette.responses import StreamingResponse

async def trozos():
    yield b"uno,"
    yield "dos,"
    yield b"tres"

mensajes = []

async def send(mensaje):
    mensajes.append(mensaje)

async def receive():
    await asyncio.sleep(10)  # el cliente nunca se desconecta en esta prueba

scope = {"type": "http", "asgi": {"spec_version": "2.4"}}
asyncio.run(StreamingResponse(trozos(), media_type="text/plain")(scope, receive, send))

print([m["type"] for m in mensajes])  # => ['http.response.start', 'http.response.body', 'http.response.body', 'http.response.body', 'http.response.body']
print([m.get("body") for m in mensajes[1:]])  # => [b'uno,', b'dos,', b'tres', b'']
print([m.get("more_body") for m in mensajes[1:]])  # => [True, True, True, False]
```

`StreamingResponse` (en `starlette/responses.py`) acepta iteradores asíncronos y síncronos; los síncronos los envuelve con `iterate_in_threadpool`, así que cada `next()` corre en el pool de hilos (capítulo 4). Los `str` se codifican con el `charset` (UTF-8) y el último mensaje va vacío con `more_body=False`.

## `StreamingResponse` en un endpoint

La forma clásica es devolver un `StreamingResponse` desde el endpoint:

```python
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from fastapi.testclient import TestClient

app = FastAPI()

@app.get("/export.csv")
def exportar():
    def filas():
        yield "id,nombre\n"
        for i in range(3):
            yield f"{i},cliente-{i}\n"
    return StreamingResponse(filas(), media_type="text/csv")

client = TestClient(app)
with client.stream("GET", "/export.csv") as r:
    print(r.headers["content-type"])  # => text/csv; charset=utf-8
    print(list(r.iter_lines()))  # => ['id,nombre', '0,cliente-0', '1,cliente-1', '2,cliente-2']
```

`client.stream(...)` no lee el cuerpo de golpe: te deja iterar con `iter_bytes()`, `iter_text()` o `iter_lines()`. Desde Starlette 1.9, el `TestClient` hace streaming de verdad (cada trozo llega al test cuando la app lo envía), lo que permite probar desconexiones. Fíjate en que aquí no hay validación ni `response_model`: lo que entregas a `StreamingResponse` sale tal cual.

## Endpoints con `yield`: JSON Lines (0.134)

Desde la 0.134, FastAPI permite escribir el endpoint directamente como un generador. Si la función tiene `yield` y no le pones `response_class`, FastAPI emite **JSON Lines** (`application/jsonl`): un documento JSON por línea.

```python
from collections.abc import AsyncIterable
from pydantic import BaseModel

class Pedido(BaseModel):
    id: int
    total: float

app = FastAPI()

@app.get("/pedidos/stream")
async def pedidos() -> AsyncIterable[Pedido]:
    for i in range(1, 4):
        yield Pedido(id=i, total=i * 9.5)

client = TestClient(app)
with client.stream("GET", "/pedidos/stream") as r:
    print(r.headers["content-type"])  # => application/jsonl
    print(list(r.iter_lines()))  # => ['{"id":1,"total":9.5}', '{"id":2,"total":19.0}', '{"id":3,"total":28.5}']
```

Por dentro, al registrar la ruta (`get_request_handler` y el constructor de `APIRoute` en `fastapi/routing.py`):

1. FastAPI detecta que el endpoint es una función generadora (con `_is_async_gen_callable` o `_is_gen_callable`) y que `response_class` es el valor por defecto. Marca la ruta con `is_json_stream = True`.
2. Del tipo de retorno `AsyncIterable[Pedido]` (o `Iterable[Pedido]` si el generador es síncrono) extrae el **tipo de cada elemento**, `Pedido`, y crea con él un campo de Pydantic (`stream_item_field`). Ya no hay `response_model` para la respuesta entera: el modelo se aplica a **cada elemento**.
3. En cada petición, envuelve tu generador en otro que valida y serializa cada elemento, le añade `\n` y lo pasa a un `StreamingResponse` con `media_type="application/jsonl"`.

Como con las respuestas normales (capítulo 11), el tipo de cada elemento valida, filtra y documenta. En OpenAPI aparece como `itemSchema`:

```python
respuesta = app.openapi()["paths"]["/pedidos/stream"]["get"]["responses"]["200"]
print(respuesta["content"])  # => {'application/jsonl': {'itemSchema': {'$ref': '#/components/schemas/Pedido'}}}
```

Si no anotas el tipo de retorno, cada elemento pasa por `jsonable_encoder` y `json.dumps`, sin validar. Los atributos internos (`is_json_stream`, `stream_item_field`) son detalles de implementación de la 0.165: no te apoyes en ellos.

### Un error a mitad del flujo

Aquí aparece el precio del streaming. Si un elemento no cumple el modelo, FastAPI lanza `ResponseValidationError`, pero el `200` y los elementos anteriores **ya se han enviado**. No hay forma de convertir eso en un 500: el servidor corta la conexión y el cliente recibe un cuerpo truncado.

```python
@app.get("/roto")
async def roto() -> AsyncIterable[Pedido]:
    yield Pedido(id=1, total=1.0)
    yield {"id": 2, "total": "mucho"}

client = TestClient(app, raise_server_exceptions=False)
lineas = []
try:
    with client.stream("GET", "/roto") as r:
        estado = r.status_code
        for linea in r.iter_lines():
            lineas.append(linea)
except Exception as e:
    error = type(e).__name__
print(estado, lineas)  # => 200 ['{"id":1,"total":1.0}']
```

El `TestClient` lanza una excepción al cortarse la conexión; un navegador da el cuerpo por incompleto. Y no te salvas comprobando "antes del primer `yield`": el cuerpo de un generador no se ejecuta hasta que alguien le pide el primer elemento, y `StreamingResponse` envía `http.response.start` **antes** de empezar a iterar. Una `HTTPException` en la primera línea del generador llega tarde:

```python
from fastapi import HTTPException

@app.get("/tarde")
async def tarde() -> AsyncIterable[Pedido]:
    raise HTTPException(404, "no existe")
    yield  # convierte la función en generador

with client.stream("GET", "/tarde") as r:
    print(r.status_code, list(r.iter_lines()))  # => 200 []
```

La consecuencia práctica: todo lo que pueda acabar en un 4xx (permisos, existencia del recurso, parámetros) se comprueba **fuera del generador**, en dependencias, que se resuelven antes de llamar al endpoint. Y en el cliente, trata un flujo que se corta sin su "mensaje final" como un error.

### Streaming binario con `yield`

Si pones un `response_class` explícito que no sea de SSE, por ejemplo `StreamingResponse`, FastAPI pasa tu generador tal cual a esa clase, sin serializar nada. Es la forma de servir binario con `yield`:

```python
@app.get("/fichero", response_class=StreamingResponse)
async def fichero():
    yield b"\x89PNG"
    yield b"..."

r = TestClient(app).get("/fichero")
print(r.content)  # => b'\x89PNG...'
```

## Server-Sent Events (0.135)

JSON Lines va bien con un cliente que controlas. Para el navegador hay un estándar con más ayudas: **Server-Sent Events**, el formato `text/event-stream` que entiende la API `EventSource`. Cada evento es un bloque de líneas `campo: valor` terminado en una línea en blanco:

```text
event: pedido
data: {"id":1}
id: 1
retry: 5000

```

`EventSource` se reconecta solo si la conexión se cae y, al reconectar, envía la cabecera `Last-Event-ID` con el último `id` que recibió. El servidor puede usarla para retomar el flujo donde se quedó.

Desde la 0.135, FastAPI lo trae de serie en `fastapi.sse`. Marcas el endpoint con `response_class=EventSourceResponse` y cada `yield` se convierte en un evento:

```python
from typing import Annotated
from fastapi import Header
from fastapi.sse import EventSourceResponse, ServerSentEvent

app = FastAPI()

@app.get("/eventos", response_class=EventSourceResponse)
async def eventos(last_event_id: Annotated[int | None, Header()] = None) -> AsyncIterable[Pedido]:
    inicio = (last_event_id or 0) + 1
    for i in range(inicio, inicio + 2):
        yield Pedido(id=i, total=10.0)

client = TestClient(app)
r = client.get("/eventos")
print(r.headers["content-type"])  # => text/event-stream; charset=utf-8
print(r.headers["cache-control"], r.headers["x-accel-buffering"])  # => no-cache no
print(repr(r.text))  # => 'data: {"id":1,"total":10.0}\n\ndata: {"id":2,"total":10.0}\n\n'
print(repr(client.get("/eventos", headers={"Last-Event-ID": "5"}).text))  # => 'data: {"id":6,"total":10.0}\n\ndata: {"id":7,"total":10.0}\n\n'
```

Si devuelves objetos normales, van en el campo `data`, validados y serializados con el tipo del elemento, igual que en JSON Lines. Para controlar el resto de campos, haz `yield` de un `ServerSentEvent`:

```python
@app.post("/chat", response_class=EventSourceResponse)
async def chat() -> AsyncIterable[ServerSentEvent]:
    yield ServerSentEvent(comment="inicio")
    yield ServerSentEvent(data={"token": "Hola"}, event="token", id="1", retry=3000)
    yield ServerSentEvent(data="hola")
    yield ServerSentEvent(raw_data="línea 1\nlínea 2", event="texto")

print(repr(client.post("/chat").text))  # => ': inicio\n\nevent: token\ndata: {"token": "Hola"}\nid: 1\nretry: 3000\n\ndata: "hola"\n\nevent: texto\ndata: línea 1\ndata: línea 2\n\n'
```

Lo que conviene saber de `ServerSentEvent` (es un modelo de Pydantic definido en `fastapi/sse.py`):

- `data` **siempre** se serializa a JSON, también los `str`: `"hola"` sale con comillas. Si quieres texto sin tocar (HTML, CSV), usa `raw_data`. Son excluyentes.
- Un valor con saltos de línea se parte en varias líneas `data:`, como pide el estándar. El navegador las vuelve a unir con `\n`.
- `event` e `id` tienen que ser de una sola línea; si no, el propio modelo da error de validación. `retry` (milisegundos) no puede ser negativo.
- `comment` produce líneas que empiezan por `:`. `EventSource` las ignora.
- Funciona con **cualquier método**, no solo `GET`. Es lo que usan protocolos como MCP. Eso sí: la API `EventSource` del navegador solo hace `GET`; para un `POST` tendrás que leer el flujo con `fetch`.

### Lo que hace FastAPI por debajo

`EventSourceResponse` es casi solo una marca (una subclase de `StreamingResponse` con `media_type = "text/event-stream"`). El trabajo está en `get_request_handler`:

- Añade `Cache-Control: no-cache` y `X-Accel-Buffering: no`. La segunda le pide a Nginx que no acumule la respuesta en su búfer, que es la causa número uno de "en local funciona, en producción los eventos llegan todos de golpe".
- Si tu generador pasa **15 segundos** sin producir nada, envía un comentario `: ping`. Así los proxies y balanceadores no cortan la conexión por inactividad.

Para el *ping*, FastAPI no puede envolver tu `__anext__` en un *timeout*: cancelarlo finalizaría tu generador. Por eso lanza una tarea productora que lee de tu generador y deja cada evento en un `anyio` *memory object stream* de capacidad 1. Otra tarea lee de ahí con `anyio.fail_after(15)` y, si se agota el tiempo, inserta el *ping*. El intervalo vive en una variable privada, `_PING_INTERVAL`, que se importa en `fastapi.routing`. Cambiarla en un test permite ver el mecanismo, pero es un detalle interno:

```python
import fastapi.routing

fastapi.routing._PING_INTERVAL = 0.05  # interno: solo para verlo en un ejemplo

@app.get("/lento", response_class=EventSourceResponse)
async def lento() -> AsyncIterable[dict]:
    await asyncio.sleep(0.12)
    yield {"fin": True}

texto = client.get("/lento").text
print(texto.startswith(": ping\n\n"), texto.endswith('data: {"fin":true}\n\n'))  # => True True
fastapi.routing._PING_INTERVAL = 15.0
```

## Cuando el cliente se va

En un stream, si el cliente se va, tu generador podría seguir produciendo para nadie, consultando la base de datos o gastando tokens de un LLM. ¿Cómo se entera? Depende de la versión del protocolo ASGI que anuncie el servidor en `scope["asgi"]["spec_version"]`. Uvicorn 0.55 anuncia `"2.3"` en HTTP. Con una versión menor que 2.4, `StreamingResponse.__call__` abre un grupo de tareas con dos tareas: una envía los trozos y la otra (`listen_for_disconnect`) espera en `receive()` hasta que llega `http.disconnect`. La primera que termina cancela a la otra. Así que, cuando el cliente se va, **tu generador recibe una cancelación** en el `await` en el que esté. Con 2.4 o superior, Starlette confía en que `send` lance `OSError` al escribir en un socket cerrado.

Por eso el `finally` (o un `async with`) es el sitio de la limpieza:

```python
log = []

@app.get("/infinito")
async def infinito() -> AsyncIterable[int]:
    i = 0
    try:
        while True:
            yield i
            i += 1
            await asyncio.sleep(0.01)
    finally:
        log.append(f"limpieza tras {i}")

with client.stream("GET", "/infinito") as r:
    for n, linea in enumerate(r.iter_lines()):
        if n == 2:
            break  # el cliente cierra la conexión

print(len(log), log[0].startswith("limpieza tras"))  # => 1 True
```

Tres matices:

- La cancelación solo llega en un punto de espera. FastAPI ya añade un `await anyio.sleep(0)` después de cada elemento en los generadores asíncronos para que siempre haya uno, incluso si tu generador nunca espera.
- Un generador **síncrono** corre en el pool de hilos y no se puede interrumpir a mitad de un `next()`. Se detendrá al pedirle el siguiente elemento. Para flujos largos o infinitos, usa `async def`.
- No captures la cancelación para seguir trabajando. Si la capturas, relánzala (capítulo 21 de *Python por dentro*).

También puedes preguntar con `await request.is_disconnected()`, que hace un `receive()` cancelado al instante si no hay mensaje: comprueba sin bloquear.

## Contrapresión: cuando el cliente es lento

El problema contrario: el cliente lee más despacio de lo que produces. Si el servidor aceptara cada trozo sin más, la memoria crecería sin límite. Lo impide la **contrapresión** (*backpressure*), implícita en ASGI: `await send(...)` puede tardar en volver.

En Uvicorn, cuando el búfer de escritura del socket supera su límite, asyncio llama a `pause_writing()` del protocolo, y el siguiente `send` se queda esperando en `flow.drain()` hasta que el socket se vacía (`uvicorn/protocols/http/flow_control.py`). Mientras tanto, tu generador está parado en su `yield`, porque `StreamingResponse` solo le pide el siguiente trozo después de enviar el anterior. El flujo entero avanza al ritmo del cliente sin que escribas nada.

Lo rompe meter en medio una cola sin límite, por ejemplo una tarea que vuelca un LLM en un `asyncio.Queue()` sin `maxsize`: seguirá produciendo aunque el cliente no lea. Pon siempre un tamaño máximo (el productor de SSE de FastAPI usa capacidad 1). Y cuidado con los intermediarios que acumulan el cuerpo: proxies y algunos middleware (capítulo 18). `GZipMiddleware` excluye `text/event-stream` por defecto y comprime los demás flujos trozo a trozo.

## Streaming y dependencias con `yield`

En el capítulo 13 viste que, desde la 0.118, el código de salida de una dependencia con `yield` (con el `scope="request"` por defecto) se ejecuta **después de enviar la respuesta**. En un stream, eso significa después del último trozo. Es justo lo que quieres si el generador usa una sesión de base de datos:

```python
from fastapi import Depends

log = []

async def sesion():
    log.append("abrir sesión")
    yield "sesión"
    log.append("cerrar sesión")

async def sesion_corta():
    log.append("abrir corta")
    yield "corta"
    log.append("cerrar corta")

app = FastAPI()

@app.get("/filas")
async def filas(s: Annotated[str, Depends(sesion)]) -> AsyncIterable[str]:
    for i in range(2):
        log.append(f"fila {i} con {s}")
        yield f"fila {i}"

@app.get("/filas-mal")
async def filas_mal(s: Annotated[str, Depends(sesion_corta, scope="function")]) -> AsyncIterable[str]:
    log.append(f"uso {s}")
    yield "x"
```

```python
client = TestClient(app)
client.get("/filas")
print(log)  # => ['abrir sesión', 'fila 0 con sesión', 'fila 1 con sesión', 'cerrar sesión']
log.clear()
client.get("/filas-mal")
print(log)  # => ['abrir corta', 'cerrar corta', 'uso corta']
```

El segundo caso es un bug real: con `scope="function"`, la salida se ejecuta cuando la función del endpoint "vuelve", y una función generadora vuelve **en cuanto se crea el generador**, antes de producir nada. El cuerpo del generador se ejecuta después, con la sesión ya cerrada. Para streaming, deja el *scope* por defecto.

La otra cara: una conexión SSE de diez minutos retiene su sesión, y su conexión del pool, diez minutos; con cien clientes puedes agotar el pool (capítulo 23). Para flujos largos, abre sesiones cortas por lote dentro del generador. Las tareas en segundo plano (capítulo 22) también esperan a que termine el stream.

## Resumen

- Hacer streaming en ASGI es enviar varios `http.response.body` con `more_body=True`. El estado y las cabeceras salen antes que nada.
- `StreamingResponse` acepta iteradores síncronos (en el pool de hilos) y asíncronos y no valida nada.
- Desde la 0.134, un endpoint con `yield` y sin `response_class` emite JSON Lines (`application/jsonl`). El tipo del elemento de `AsyncIterable[T]`/`Iterable[T]` valida, filtra, serializa y aparece como `itemSchema` en OpenAPI.
- Con un `response_class` explícito, como `StreamingResponse`, el generador pasa tal cual: sirve para binario.
- Un error dentro del generador, incluso en su primera línea, ya no puede convertirse en un 4xx o un 500: el `200` ha salido. Valida en dependencias.
- Desde la 0.135, `response_class=EventSourceResponse` emite SSE. `ServerSentEvent` controla `data` (siempre JSON), `raw_data`, `event`, `id`, `retry` y `comment`. FastAPI añade `Cache-Control: no-cache`, `X-Accel-Buffering: no` y un `: ping` tras 15 s de silencio.
- La desconexión llega a tu generador como una cancelación: limpia en `finally`. Prefiere generadores `async` para flujos largos.
- La contrapresión es automática mientras no metas colas sin límite.
- Las dependencias con `yield` de *scope* `"request"` se cierran tras el último trozo. Con `scope="function"` se cierran antes de que empiece el stream.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un endpoint SSE funciona en local, pero en producción, detrás de un Nginx, los eventos llegan todos juntos al final. Además, a los 60 segundos de silencio la conexión se corta. Explica las dos cosas.</summary>

Lo primero es el **búfer del proxy**: Nginx acumula por defecto la respuesta del backend antes de reenviarla. FastAPI envía `X-Accel-Buffering: no` en las respuestas SSE para desactivarlo. Si aun así pasa, busca otro intermediario (un CDN, un middleware que lee el cuerpo entero) o comprueba si el flujo es JSON Lines o un `StreamingResponse` a mano, que no llevan esa cabecera: añádela tú o configura `proxy_buffering off` en esa ruta.

Lo segundo es el **timeout de inactividad** del proxy (`proxy_read_timeout` en Nginx, 60 s por defecto). El `: ping` que FastAPI envía tras 15 s de silencio lo evita; con un `StreamingResponse` a mano tendrás que emitir tú esos comentarios.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un endpoint JSON Lines que valide el parámetro antes de empezar a emitir y devuelva un 404 limpio si el recurso no existe. Pruébalo con <code>TestClient</code>.</summary>

La idea es separar la comprobación (una función normal, que puede lanzar `HTTPException` antes de que salga el `200`) del generador. Una dependencia es el sitio natural: se resuelve antes de llamar al endpoint.

```python
from fastapi import HTTPException

app = FastAPI()
CATALOGOS = {"libros": ["a", "b"], "discos": ["c"]}

def catalogo_existente(nombre: str) -> list[str]:
    if nombre not in CATALOGOS:
        raise HTTPException(404, "catálogo no encontrado")
    return CATALOGOS[nombre]

@app.get("/catalogos/{nombre}/items")
async def items(cat: Annotated[list[str], Depends(catalogo_existente)]) -> AsyncIterable[str]:
    for item in cat:
        yield item

client = TestClient(app)
print(client.get("/catalogos/libros/items").text.splitlines())  # => ['"a"', '"b"']
r = client.get("/catalogos/peliculas/items")
print(r.status_code, r.json())  # => 404 {'detail': 'catálogo no encontrado'}
```

Si la comprobación estuviera dentro del generador, aunque fuera en su primera línea, ya no podrías devolver un 404: el cuerpo del generador no se ejecuta hasta que `StreamingResponse` le pide el primer elemento, y para entonces el `200` ya ha salido. Con la dependencia, el error se produce durante `solve_dependencies`, antes de construir la respuesta.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: un endpoint reenvía al navegador los tokens de un LLM con SSE. Un compañero lo ha escrito con una tarea que llena un <code>asyncio.Queue()</code> sin límite y un generador que lee de esa cola. Los costes del proveedor del LLM se disparan aunque los usuarios cierren la pestaña. ¿Qué falla y cómo lo arreglas?</summary>

Fallan dos cosas:

1. **La tarea productora no se entera de la desconexión.** Al cerrar la pestaña, el servidor cancela el generador del endpoint, pero la tarea que lee del LLM es independiente: nadie la cancela y sigue pidiendo tokens hasta el final.
2. **La cola sin límite rompe la contrapresión**: la tarea la llena a la velocidad del LLM, lea o no el cliente.

El arreglo es consumir el stream del LLM **dentro del generador** (`async for token in llm.stream(...): yield token`), para que la cancelación llegue al `await` del cliente del LLM y cierre su conexión. Si necesitas una tarea aparte, cancélala en el `finally` del generador (o créala en un `asyncio.TaskGroup` dentro de él) y usa `asyncio.Queue(maxsize=1)`. Compruébalo con un test: abre el flujo con `client.stream`, rompe el bucle tras unos eventos y verifica con un registro que el productor se detuvo.
</details>
