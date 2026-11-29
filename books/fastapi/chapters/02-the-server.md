# El servidor: de bytes en un socket a una petición

Tu endpoint recibe un `int` ya convertido y devuelve un modelo de Pydantic. Pero por la red no viajan enteros ni modelos: viajan bytes por una conexión TCP, que llegan en trozos de tamaño arbitrario. Alguien tiene que aceptar esa conexión, juntar los trozos, entender HTTP/1.1, decidir si la conexión sigue abierta después de responder y convertir tu respuesta otra vez en bytes. Ese alguien es el servidor, y en FastAPI casi siempre es **Uvicorn**.

En el capítulo 23 de *Python por dentro* escribiste un servidor con sockets. Aquí verás cómo lo hace uno de verdad (protocolos de asyncio, parsers, keep-alive, señales y workers) ejecutando el código real de Uvicorn 0.55 sin abrir ningún puerto.

## Qué hace un servidor y por qué va aparte

El trabajo de un servidor HTTP es mecánico, pero tiene muchos detalles:

- aceptar conexiones, con una cola (`backlog`) para las ráfagas;
- reconstruir mensajes HTTP con bytes que llegan partidos, y rechazar con un 400 lo que no es HTTP;
- traducir la petición para la aplicación, llamarla y convertir su respuesta en bytes;
- mantener la conexión abierta (*keep-alive*) y cerrarla si se queda inactiva;
- apagarse sin cortar peticiones a medias y repartir el trabajo entre procesos.

Nada de eso depende de tu aplicación. Por eso, desde WSGI (2003), en Python servidor y framework van separados y se hablan con un contrato estándar. Con ASGI (capítulo 3), el contrato es una sola llamada: `await app(scope, receive, send)`. Uvicorn no importa nada de FastAPI, y FastAPI no importa nada de Uvicorn. Puedes servir la misma app con Hypercorn (que soporta HTTP/2 y HTTP/3), Daphne (el de Django Channels) o Granian (escrito en Rust), y probarla con `TestClient`, que hace de servidor falso.

## Del socket al protocolo: el modelo de asyncio

La forma más intuitiva de escribir un servidor asíncrono es una corrutina por conexión que lee y escribe con `await`:

```py
import asyncio

async def atender(reader, writer):
    datos = await reader.readuntil(b"\r\n\r\n")  # espera a tener las cabeceras
    writer.write(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok")
    await writer.drain()
    writer.close()

async def main():
    servidor = await asyncio.start_server(atender, "127.0.0.1", 8000)
    async with servidor:
        await servidor.serve_forever()

asyncio.run(main())
```

Funciona, pero Uvicorn usa el nivel de debajo, **protocolos y transportes**, que se ahorra una capa de búferes y corrutinas. `loop.create_server(fabrica, sock=..., backlog=2048)` crea un *protocolo* por conexión, y el bucle llama a sus métodos:

- `connection_made(transport)`: hay una conexión nueva. El transporte es el objeto con el que se escribe (`transport.write(bytes)`) y se cierra.
- `data_received(data)`: han llegado bytes. Pueden ser media cabecera o tres peticiones seguidas.
- `connection_lost(exc)`: el cliente se ha ido.

Son métodos normales, no corrutinas: hacen su trabajo rápido y vuelven. Cuando el protocolo tiene las cabeceras de una petición, crea una **tarea** de asyncio que ejecuta tu app.

Con `--loop auto` (por defecto), Uvicorn usa **uvloop** si está instalado: el bucle de asyncio reimplementado sobre libuv, la librería en C de Node.js. Viene con `uvicorn[standard]`, salvo en Windows, y para tu código sigue siendo asyncio.

## Parsear HTTP/1.1: h11 y httptools

TCP es un flujo de bytes, no de mensajes: un `data_received` puede traer media cabecera. Juntar los trozos es el trabajo del parser. Uvicorn usa normalmente uno de estos dos (`--http auto` elige `httptools` si está instalado y, si no, `h11`):

- **h11**: Python puro, sin E/S. Le das bytes y te devuelve eventos. Es una dependencia obligatoria de Uvicorn.
- **httptools**: un envoltorio de `llhttp`, el parser en C de Node.js. Más rápido, funciona con *callbacks*. Viene con `uvicorn[standard]`.

Con h11 se ve muy bien el problema de los trozos. Aquí la cabecera `Content-Length` llega partida por la mitad:

```python
import h11

conn = h11.Connection(h11.SERVER)
conn.receive_data(b"POST /pedidos?pagina=2 HTTP/1.1\r\nHost: api.local\r\nContent-Le")
print(conn.next_event())  # => NEED_DATA

conn.receive_data(b'ngth: 15\r\n\r\n{"unidades": 2}')
peticion = conn.next_event()
print(peticion.method, peticion.target)  # => b'POST' b'/pedidos?pagina=2'
print(list(peticion.headers))  # => [(b'host', b'api.local'), (b'content-length', b'15')]
print(bytes(conn.next_event().data))  # => b'{"unidades": 2}'
print(type(conn.next_event()).__name__)  # => EndOfMessage
```

Fíjate en que h11 ya devuelve los nombres de cabecera en minúsculas: HTTP/1.1 no distingue mayúsculas en ellos, y ASGI los exige en minúsculas.

`httptools` hace lo mismo, pero en vez de devolverte eventos llama a métodos de un objeto tuyo:

```python
import httptools

class Oyente:
    def __init__(self):
        self.eventos = []
    def on_url(self, url):
        self.eventos.append(url)
    def on_headers_complete(self):
        self.eventos.append("cabeceras completas")
    def on_body(self, trozo):
        self.eventos.append(trozo)
    def on_message_complete(self):
        self.eventos.append("mensaje completo")

oyente = Oyente()
parser = httptools.HttpRequestParser(oyente)
parser.feed_data(b"POST /pedidos HTTP/1.1\r\nHost: api.local\r\nContent-Length: 4\r\n\r\nho")
parser.feed_data(b"la")
print(oyente.eventos)  # => [b'/pedidos', 'cabeceras completas', b'ho', b'la', 'mensaje completo']
print(parser.get_method(), parser.should_keep_alive())  # => b'POST' True
```

El cuerpo llega en dos trozos, como llegó por la red; así Uvicorn puede pasárselo a tu app por partes (capítulo 3).

En el código de la 0.55 hay una tercera opción, `zttp`, la única con la que Uvicorn habla HTTP/2 (`http2=True`); necesita un paquete aparte. Lo habitual sigue siendo que el proxy hable HTTP/2 con los clientes y HTTP/1.1 con Uvicorn.

## Uvicorn por dentro, con un transporte falso

`HttpToolsProtocol` (`uvicorn/protocols/http/httptools_impl.py`) solo necesita un transporte donde escribir: dale uno falso y verás qué bytes produce. Son clases internas: sirven para aprender, no para tus tests.

```python
import asyncio
from uvicorn.config import Config
from uvicorn.protocols.http.httptools_impl import HttpToolsProtocol
from uvicorn.server import ServerState

class TransporteFalso:
    """Lo mínimo de un asyncio.Transport: guarda lo que se escribe."""
    def __init__(self, ip_cliente="10.0.0.7"):
        self.escrito = b""
        self.cerrado = False
        self.ip_cliente = ip_cliente
    def get_extra_info(self, nombre, default=None):
        return {"sockname": ("127.0.0.1", 8000), "peername": (self.ip_cliente, 50123)}.get(nombre, default)
    def write(self, datos):
        self.escrito += datos
    def is_closing(self):
        return self.cerrado
    def close(self):
        self.cerrado = True
    def pause_reading(self):
        pass
    def resume_reading(self):
        pass

async def conversacion(app, *trozos, ip_cliente="10.0.0.7"):
    config = Config(app=app, lifespan="off", log_level="critical")
    config.load()
    protocolo = HttpToolsProtocol(config=config, server_state=ServerState(), app_state={})
    transporte = TransporteFalso(ip_cliente)
    protocolo.connection_made(transporte)
    for trozo in trozos:
        protocolo.data_received(trozo)
        await asyncio.sleep(0.01)  # deja que la tarea de la app avance
    return transporte

async def saluda(scope, receive, send):
    if scope["path"] == "/falla":
        raise RuntimeError("un bug")
    cuerpo = f"hola desde {scope['path']}".encode()
    await send({"type": "http.response.start", "status": 200,
                "headers": [(b"content-type", b"text/plain"), (b"content-length", str(len(cuerpo)).encode())]})
    await send({"type": "http.response.body", "body": cuerpo})

t = asyncio.run(conversacion(saluda, b"GET /uno HTTP/1.1\r\nHost: x\r\n\r\n"))
print(t.escrito.decode().splitlines())  # => ['HTTP/1.1 200 OK', 'content-type: text/plain', 'content-length: 15', '', 'hola desde /uno']
print(t.cerrado)  # => False
```

`saluda` es una app ASGI escrita a mano (capítulo 3). Por dentro:

1. Los *callbacks* del parser rellenan el `scope`: `on_message_begin` crea el diccionario (`type`, `client`, `server`, `scheme`…), `on_header` añade cada cabecera en minúsculas y `on_headers_complete`, el método, la ruta descodificada y la `query_string` en bytes.
2. En `on_headers_complete`, quizá sin cuerpo todavía, crea un `RequestResponseCycle` y lanza una tarea con `cycle.run_asgi(app)`.
3. `cycle.send` es una **máquina de estados**: primero `http.response.start` (línea de estado y cabeceras), después `http.response.body`. Otro orden lanza `RuntimeError`.
4. La conexión sigue abierta: HTTP/1.1 es keep-alive por defecto.

Faltan `date` y `server`: las calcula el bucle principal del servidor, que aquí no hemos arrancado.

Si tu app no manda `content-length`, Uvicorn usa `transfer-encoding: chunked`: cada trozo va precedido de su tamaño y uno vacío marca el final. Es lo que pasa con un `StreamingResponse` (capítulo 20).

Si la app lanza una excepción antes de empezar la respuesta, `run_asgi` la registra en el log, envía un 500 genérico con `connection: close` y cierra. Si la petición ni siquiera es HTTP, el parser falla y el protocolo responde 400 y cierra:

```python
t = asyncio.run(conversacion(saluda, b"GET /falla HTTP/1.1\r\nHost: x\r\n\r\n"))
print(t.escrito.decode().splitlines()[0], t.cerrado)  # => HTTP/1.1 500 Internal Server Error True
t = asyncio.run(conversacion(saluda, b"esto no es HTTP\r\n\r\n"))
print(t.escrito.decode().splitlines()[0], t.cerrado)  # => HTTP/1.1 400 Bad Request True
```

Con FastAPI casi nunca verás este 500, porque `ServerErrorMiddleware` captura antes la excepción (capítulo 17). Pero si falla a mitad de un streaming, el código de estado ya se envió: Uvicorn solo puede cortar la conexión.

## Keep-alive, pipelining y control de flujo

Abrir una conexión TCP (y más aún TLS) cuesta varias idas y vueltas, así que HTTP/1.1 la reutiliza:

```python
t = asyncio.run(conversacion(
    saluda,
    b"GET /uno HTTP/1.1\r\nHost: x\r\n\r\n",
    b"GET /dos HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n",
))
print(t.escrito.count(b"HTTP/1.1 200 OK"), t.cerrado)  # => 2 True
```

Dos respuestas por la misma conexión; la segunda pedía `Connection: close` y Uvicorn cerró. Más decisiones del mismo fichero:

- **Timeout de inactividad.** Tras cada respuesta, `on_response_complete` programa con `loop.call_later` el cierre si no llega nada en `timeout_keep_alive` segundos (5 por defecto). Si el proxy reutiliza una conexión que Uvicorn acaba de cerrar, verás 502 esporádicos (capítulo 26).
- **Pipelining.** Si llega una petición antes de responder la anterior, Uvicorn la encola: las respuestas deben salir en orden.
- **Control de flujo.** Si se acumulan más de 64 KiB de cuerpo sin leer (`HIGH_WATER_LIMIT`), Uvicorn llama a `transport.pause_reading()` y TCP frena al cliente. Al escribir, si el búfer se llena, `send` espera (`await self.flow.drain()`). Así un cliente lento no llena la memoria.
- **Límite de concurrencia.** Con `--limit-concurrency N`, si hay `N` conexiones o tareas en marcha, la siguiente petición recibe un 503 sin llegar a tu app.

## El ciclo de vida del proceso

`uvicorn.run(...)` y `fastapi run` acaban en `Server.run()` (`uvicorn/server.py`), que hace `asyncio_run(self.serve(), loop_factory=...)` con el bucle elegido. Dentro, tres fases:

1. **Arranque** (`startup`): envía a la app el evento de *lifespan* de arranque y espera a que termine (es donde se abren los pools de conexiones, capítulo 14). Si falla, el proceso sale. Después, `loop.create_server(...)` con la fábrica de protocolos y empieza a aceptar conexiones.
2. **Bucle principal** (`main_loop`): duerme 0,1 s y llama a `on_tick`, una y otra vez. Cada diez ticks actualiza las cabeceras `date` y `server`. También comprueba si debe salir: porque ha llegado una señal o porque se ha alcanzado `--limit-max-requests`.
3. **Apagado** (`shutdown`): al recibir `SIGINT` (Ctrl+C) o `SIGTERM` (lo que manda Docker o Kubernetes), deja de aceptar conexiones, pide a las existentes que cierren al terminar su respuesta, espera a que acaben las tareas en curso (con `--timeout-graceful-shutdown` como máximo) y envía el evento de lifespan de apagado. Un segundo Ctrl+C fuerza la salida.

Eso permite desplegar sin cortar peticiones, si el orquestador espera lo suficiente entre `SIGTERM` y `SIGKILL`.

## Workers y recarga

Un proceso de Uvicorn es un bucle de eventos en un hilo. Puede atender miles de conexiones que esperan E/S, pero solo usa un núcleo para ejecutar Python: el GIL no deja que dos hilos ejecuten bytecode a la vez (capítulo 20 de *Python por dentro*; la 3.14 tiene una versión sin GIL, capítulo 4). Para usar varios núcleos, Uvicorn lanza **varios procesos**:

```bash
fastapi run --workers 4
# equivale a: uvicorn mi_api.main:app --host 0.0.0.0 --workers 4
```

Con más de un worker, `uvicorn.run` no crea un `Server` sino un supervisor `Multiprocess`:

- el proceso padre abre **un solo socket** y lo pasa a los hijos, que se crean con el método `spawn` de `multiprocessing`: cada hijo arranca un intérprete nuevo, importa tu app y ejecuta su propio `Server.run()`;
- el sistema operativo reparte las conexiones nuevas entre los procesos que esperan en ese socket;
- el padre comprueba cada medio segundo que los hijos responden (un *ping* por una tubería) y sustituye a los que han muerto o se han colgado;
- también atiende señales: `SIGHUP` reinicia los workers uno a uno, y `SIGTTIN`/`SIGTTOU` añaden o quitan uno.

Consecuencia: **cada worker tiene su propia copia de todo**. Una caché global, un contador o la lista de WebSockets conectados (capítulo 21) existen por separado en cada proceso. El estado compartido va fuera: Redis, la base de datos.

La recarga de `fastapi dev` usa otro supervisor (`ChangeReload`, con `watchfiles`): el padre vigila los ficheros y, cuando cambian, detiene al hijo y arranca otro que vuelve a importar tu código. Por eso recarga y workers son incompatibles.

## Resumen

- El servidor reconstruye mensajes HTTP a partir de trozos de bytes, llama a la app con ASGI y convierte su respuesta en bytes. No sabe nada de tu framework.
- Uvicorn usa protocolos de asyncio: un objeto por conexión con `connection_made`, `data_received` y `connection_lost`, y una tarea por petición.
- Parsers: `httptools` (C, por *callbacks*) si está instalado; si no, `h11` (Python puro, por eventos). Bucle: uvloop si está instalado.
- Sin `content-length`, la respuesta va en *chunked*. Si la app falla antes de responder, Uvicorn envía un 500; si falla a mitad, corta la conexión.
- Keep-alive con 5 s de inactividad por defecto, pipelining en orden, control de flujo a partir de 64 KiB y 503 con `--limit-concurrency`.
- Ante `SIGTERM`, Uvicorn deja de aceptar, espera a las peticiones en curso y ejecuta el lifespan de apagado.
- Con `--workers N` hay N procesos independientes compartiendo un socket: nada de lo que guardes en memoria se comparte entre ellos.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un endpoint cuenta las visitas en una variable global y la devuelve. En local funciona; en producción, con `--workers 4`, el número sube a saltos y a veces baja. ¿Por qué?</summary>

Cada worker es un proceso distinto, creado con `spawn`: importa tu módulo desde cero y tiene su propia variable global. El sistema operativo reparte cada conexión nueva al worker que la acepte, así que cada petición incrementa uno de los cuatro contadores y te devuelve el de ese proceso. Si el cliente reutiliza la conexión (keep-alive), varias peticiones seguidas van al mismo worker y parece que funciona; cuando abre otra conexión, cae en otro worker con otro valor, que puede ser menor.

El estado compartido entre procesos tiene que vivir fuera de ellos: un `INCR` en Redis o un `UPDATE ... SET visitas = visitas + 1` en la base de datos, que además son atómicos.
</details>

<details class="ej" markdown="1">
<summary>2. Con el transporte falso, envía una petición partida en tres trozos, cortando en mitad de la línea de petición y en mitad de una cabecera. Comprueba que la respuesta es la misma que si llega de una vez.</summary>

```python
entera = b"GET /uno HTTP/1.1\r\nHost: x\r\n\r\n"
de_una_vez = asyncio.run(conversacion(saluda, entera))
en_trozos = asyncio.run(conversacion(saluda, b"GET /u", b"no HTTP/1.1\r\nHo", b"st: x\r\n\r\n"))
print(en_trozos.escrito == de_una_vez.escrito)  # => True
print(en_trozos.escrito.endswith(b"hola desde /uno"))  # => True
```

El parser guarda el estado entre llamadas a `data_received`: `on_url` puede llamarse varias veces con trozos de la URL (Uvicorn los concatena en `self.url += url`), y la tarea de la app no se crea hasta `on_headers_complete`. Es exactamente lo que ocurre en una red real, donde TCP no garantiza que cada `recv` coincida con un mensaje HTTP.
</details>

<details class="ej" markdown="1">
<summary>3. Tu API corre en Docker detrás de un Nginx que está en otro contenedor (IP 172.18.0.5) y añade `X-Forwarded-For`. En los logs, `request.client.host` siempre es 172.18.0.5. ¿Qué pasa y cómo se arregla?</summary>

Uvicorn envuelve tu app con `ProxyHeadersMiddleware` (activado por defecto con `proxy_headers=True`), que sustituye `scope["client"]` por la IP de `X-Forwarded-For`, pero **solo si la conexión viene de una IP de confianza**. Por defecto, las IP de confianza son `127.0.0.1` y `::1` (o lo que diga la variable `FORWARDED_ALLOW_IPS`). Nginx en otro contenedor no lo es, así que la cabecera se ignora. Puedes verlo con el transporte falso:

```python
async def espia(scope, receive, send):
    vistos.append(scope["client"][0])
    await send({"type": "http.response.start", "status": 204, "headers": []})
    await send({"type": "http.response.body", "body": b""})

vistos = []
peticion = b"GET / HTTP/1.1\r\nHost: x\r\nX-Forwarded-For: 203.0.113.9\r\n\r\n"
asyncio.run(conversacion(espia, peticion, ip_cliente="172.18.0.5"))
asyncio.run(conversacion(espia, peticion, ip_cliente="127.0.0.1"))
print(vistos)  # => ['172.18.0.5', '203.0.113.9']
```

La solución es declarar el proxy como de confianza: `fastapi run --forwarded-allow-ips 172.18.0.5` (o la red de Docker). No uses `*` si el puerto de Uvicorn es accesible desde fuera: cualquiera podría falsificar su IP con una cabecera, y eso rompe límites de peticiones por IP y registros de auditoría. El capítulo 26 vuelve sobre proxies y `--root-path`.
</details>
