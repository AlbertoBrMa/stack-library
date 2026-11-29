# Tareas en segundo plano

Un usuario se registra y tu API tiene que enviarle un correo de bienvenida. El servidor SMTP tarda dos segundos en contestar. ¿Debe esperar el usuario esos dos segundos para ver "cuenta creada"? No: el correo no cambia la respuesta. Lo razonable es responder ya y enviar el correo **después**. Para eso existe `BackgroundTasks`.

Es una herramienta cómoda y engañosamente simple. En este capítulo vas a ver dónde y cuándo se ejecutan exactamente estas tareas (dentro de la misma petición, en el mismo proceso), en qué orden respecto a la salida de las dependencias con `yield`, qué pasa cuando fallan, qué garantías **no** te dan y cuándo hay que pasar a una cola externa (Celery, arq, RQ) o a `asyncio.create_task`, con sus propios riesgos.

## `BackgroundTasks` en dos minutos

Declaras un parámetro de tipo `BackgroundTasks` y le añades funciones con sus argumentos:

```python
from typing import Annotated

from fastapi import BackgroundTasks, Depends, FastAPI
from fastapi.testclient import TestClient

app = FastAPI()
enviados = []

def enviar_bienvenida(email: str, nombre: str):
    enviados.append(f"bienvenida a {nombre} <{email}>")

@app.post("/usuarios", status_code=201)
def registrar(email: str, tareas: BackgroundTasks):
    tareas.add_task(enviar_bienvenida, email, nombre="Ana")
    return {"email": email}

client = TestClient(app)
r = client.post("/usuarios", params={"email": "ana@ejemplo.com"})
print(r.status_code, r.json())  # => 201 {'email': 'ana@ejemplo.com'}
print(enviados)  # => ['bienvenida a Ana <ana@ejemplo.com>']
```

`add_task(func, *args, **kwargs)` no ejecuta nada: guarda la función y sus argumentos en una lista. La función puede ser `def` o `async def`.

## De dónde sale el objeto y quién lo ejecuta

`BackgroundTasks` es casi la clase de Starlette (`starlette/background.py`). FastAPI la hereda en `fastapi/background.py` solo para documentar `add_task` y abrir un *span* de OpenTelemetry por tarea (capítulo 27). El mecanismo es corto:

- `BackgroundTask(func, *args, **kwargs)` guarda la llamada. Al ejecutarla, si la función es asíncrona hace `await func(...)`; si es síncrona, la manda al pool de hilos con `run_in_threadpool` (capítulo 4).
- `BackgroundTasks` es una lista de `BackgroundTask` que se ejecutan **una detrás de otra**, en el orden en que se añadieron.

¿Quién crea la lista? `solve_dependencies` (en `fastapi/dependencies/utils.py`). Cuando una función de la petición, sea el endpoint o cualquier dependencia, declara un parámetro `BackgroundTasks`, crea **un único objeto por petición** y lo comparte con todos. Así, una dependencia de auditoría y el endpoint pueden añadir tareas a la misma lista:

```python
def auditoria(tareas: BackgroundTasks):
    tareas.add_task(enviados.append, "auditoría registrada")

@app.post("/pedidos")
def crear_pedido(tareas: BackgroundTasks, _: Annotated[None, Depends(auditoria)]):
    tareas.add_task(enviados.append, "confirmación enviada")
    return {"ok": True}

enviados.clear()
client.post("/pedidos")
print(enviados)  # => ['auditoría registrada', 'confirmación enviada']
```

La dependencia se resuelve antes que el endpoint, así que su tarea va primero.

Después, `get_request_handler` (en `fastapi/routing.py`) pasa esa lista como `background=` a la respuesta. Y la respuesta la ejecuta en su `__call__`, **después** de enviar el último trozo del cuerpo:

```py
# starlette/responses.py, Response.__call__ (simplificado)
await send({"type": "http.response.start", ...})
await send({"type": "http.response.body", "body": self.body})
if self.background is not None:
    await self.background()
```

Esa es la clave de todo el capítulo: las tareas en segundo plano **no** van a otro hilo ni a otro proceso. Se ejecutan en la misma corrutina que atendió la petición, justo después de enviar la respuesta. El cliente ya tiene su `201`; tu aplicación ASGI, en cambio, no ha terminado de procesar la petición.

## El orden exacto: dependencias con `yield`, respuesta y tareas

En el capítulo 13 viste las dos pilas de salida de las dependencias con `yield`: la de `scope="function"`, que se cierra al volver el endpoint, y la de `scope="request"` (por defecto), que se cierra después de enviar la respuesta. Las tareas en segundo plano caen **entre medias**:

```python
traza = []

def tarea(nombre: str):
    traza.append(f"tarea {nombre}")

async def dep_request(tareas: BackgroundTasks):
    traza.append("request: entra")
    tareas.add_task(tarea, "de la dependencia")
    yield
    traza.append("request: sale")

async def dep_function():
    traza.append("function: entra")
    yield
    traza.append("function: sale")

app = FastAPI()

@app.post("/orden")
async def orden(
    tareas: BackgroundTasks,
    _r: Annotated[None, Depends(dep_request)],
    _f: Annotated[None, Depends(dep_function, scope="function")],
):
    tareas.add_task(tarea, "del endpoint")
    traza.append("endpoint")
    return {"ok": True}

TestClient(app).post("/orden")
print(traza[:4])  # => ['request: entra', 'function: entra', 'endpoint', 'function: sale']
print(traza[4:])  # => ['tarea de la dependencia', 'tarea del endpoint', 'request: sale']
```

Comprobado en código (`request_response` en `fastapi/routing.py`): FastAPI abre una pila `AsyncExitStack` para el *scope* `"request"` y, dentro, otra para `"function"`. Llama al endpoint, cierra la de `"function"`, hace `await response(...)` (que envía y luego ejecuta las tareas) y, al salir del bloque, cierra la de `"request"`.

Las consecuencias prácticas:

- Una tarea en segundo plano **puede usar** recursos de dependencias `"request"`, como una sesión de base de datos: siguen abiertos. Esto es así desde la 0.118. De la 0.106 a la 0.117, la salida de las dependencias se ejecutaba antes de enviar la respuesta y las tareas encontraban la sesión cerrada (capítulo 13).
- Pero eso significa que la sesión, y su conexión del pool, **sigue ocupada mientras dura la tarea**. Una tarea de 30 segundos retiene una conexión 30 segundos. Muchas veces es mejor que la tarea abra su propia sesión corta.
- Un recurso de *scope* `"function"` ya está cerrado cuando la tarea corre: no se lo pases.

Con una respuesta en streaming (capítulo 20), las tareas esperan a que termine el último trozo.

## Una trampa: devolver tu propia `Response`

Si el endpoint devuelve directamente un objeto `Response`, FastAPI solo le engancha las tareas inyectadas **si esa respuesta no tiene ya un `background` propio**:

```python
from fastapi.responses import JSONResponse
from starlette.background import BackgroundTask

app = FastAPI()
hechas = []

@app.get("/trampa")
def trampa(tareas: BackgroundTasks):
    tareas.add_task(hechas.append, "inyectada")
    return JSONResponse({"ok": True}, background=BackgroundTask(hechas.append, "propia"))

TestClient(app).get("/trampa")
print(hechas)  # => ['propia']
```

La tarea inyectada se pierde **sin ningún aviso**. Es una línea de `get_request_handler`: `if raw_response.background is None: raw_response.background = solved_result.background_tasks`. Usa un mecanismo u otro, nunca los dos.

## Cuando una tarea falla

La respuesta ya ha salido con un `200`. ¿Qué pasa si la tarea lanza una excepción?

```python
app = FastAPI()
registro = []

async def con_recurso():
    try:
        yield
    except Exception as e:
        registro.append(f"la dependencia ve {type(e).__name__}")
        raise
    finally:
        registro.append("la dependencia sale")

def correo_que_falla():
    raise ConnectionError("SMTP caído")

def otra_tarea():
    registro.append("otra tarea")

@app.post("/falla")
def falla(tareas: BackgroundTasks, _: Annotated[None, Depends(con_recurso)]):
    tareas.add_task(correo_que_falla)
    tareas.add_task(otra_tarea)
    return {"ok": True}

client = TestClient(app, raise_server_exceptions=False)
r = client.post("/falla")
print(r.status_code, r.json())  # => 200 {'ok': True}
print(registro)  # => ['la dependencia ve ConnectionError', 'la dependencia sale']
```

Fíjate en tres cosas:

1. **El cliente recibe un 200.** No hay forma de avisarle: la respuesta ya se envió.
2. **Las tareas siguientes no se ejecutan.** `otra_tarea` no aparece. `BackgroundTasks.__call__` es un simple `for` con `await`: la primera excepción corta el bucle.
3. **La excepción sube por la pila.** La ve la dependencia con `yield` (que debe relanzarla, capítulo 13) y luego llega a `ServerErrorMiddleware`. Este llama a tu manejador de 500 si tienes uno (útil para alertas), pero no envía su respuesta porque la otra ya empezó, y relanza la excepción. Uvicorn la registra como "Exception in ASGI application". En los tests, el `TestClient` (con `raise_server_exceptions=True`, el valor por defecto) relanza la excepción en tu test.

Así que, en la práctica, **cada tarea tiene que capturar y registrar sus propios errores** si quieres que las demás se ejecuten y que el fallo quede claro en los logs:

```py
import logging

log = logging.getLogger("tareas")

def enviar_bienvenida_seguro(email: str):
    try:
        smtp.enviar(email, "Bienvenida")
    except Exception:
        log.exception("no se pudo enviar la bienvenida a %s", email)
```

## Lo que `BackgroundTasks` no te da

Que se ejecuten en la misma corrutina que la petición tiene consecuencias:

- **Mismo proceso, misma memoria.** Una tarea que consume CPU (redimensionar imágenes, generar un PDF) en una función `async def` bloquea el bucle de eventos y frena **todas** las peticiones de ese worker (capítulo 4). Hecha con `def`, va al pool de hilos y ocupa uno de sus 40 hilos por defecto, los mismos que usan tus endpoints síncronos.
- **Sin persistencia.** Si el proceso muere (un despliegue, un OOM, un `kill -9`) con tareas pendientes, se pierden. Nadie las registró en ningún sitio.
- **Sin reintentos.** Si el SMTP falla, la tarea falla y ya está. No hay *backoff* ni segundo intento, salvo que lo programes tú.
- **Sin visibilidad.** No hay forma de preguntar "¿se envió el correo del usuario 42?" ni de ver cuántas tareas hay pendientes.
- **Sin repartir carga.** La tarea corre en el worker que atendió la petición, aunque otro esté ocioso.

Sobre el apagado: Uvicorn considera la tarea parte de la petición, así que en un apagado ordenado espera a que termine ("Waiting for background tasks to complete") antes de ejecutar el *shutdown* del lifespan. Lo hace indefinidamente, salvo que pongas `--timeout-graceful-shutdown`. Pero tu orquestador no espera para siempre: Docker manda `SIGKILL` a los 10 segundos por defecto y Kubernetes a los 30 (capítulo 26). Una tarea larga en curso durante un despliegue es una tarea perdida.

Con todo esto, la regla práctica: `BackgroundTasks` sirve para trabajo **corto, prescindible o fácil de repetir**. Por ejemplo, un correo de bienvenida, invalidar una caché, registrar una métrica o enviar un webhook sin consecuencias graves si falla. No sirve para trabajo que **tiene que** ocurrir (cobrar, emitir una factura, sincronizar un pedido con el almacén).

## Cuándo usar una cola externa

Cuando el trabajo tiene que ocurrir sí o sí, es largo o necesita reintentos, la solución es una **cola de tareas**: la API guarda un mensaje en un *broker* (Redis, RabbitMQ) y uno o varios procesos *worker*, separados de la API, lo recogen y lo ejecutan. El mensaje sobrevive a reinicios, los workers escalan aparte y la librería te da reintentos, programación y monitorización.

Las opciones habituales en Python:

- **Celery**: la más veterana y completa (Redis o RabbitMQ, reintentos, tareas periódicas, flujos de tareas). Síncrona de base.
- **RQ** (Redis Queue): simple, sobre Redis y con funciones síncronas. Buena si solo quieres "ejecuta esta función en otro proceso".
- **arq**: sobre Redis y basada en asyncio, con funciones `async def`. Encaja bien con un código que ya es asíncrono.

El patrón, sea cual sea la librería (este bloque no se ejecuta: necesita Redis y arq, que no vienen con FastAPI):

```py
# tareas.py (lo ejecuta el worker: `arq tareas.WorkerSettings`)
async def enviar_factura(ctx, pedido_id: int):
    pedido = await cargar_pedido(pedido_id)  # el worker lee el estado actual
    await servicio_facturas.emitir(pedido)

class WorkerSettings:
    functions = [enviar_factura]
    max_tries = 5

# api.py
@app.post("/pedidos/{pedido_id}/factura", status_code=202)
async def pedir_factura(pedido_id: int, cola: Annotated[ArqRedis, Depends(get_cola)]):
    job = await cola.enqueue_job("enviar_factura", pedido_id)
    return {"job_id": job.job_id}
```

Detalles que marcan la diferencia en producción:

- **Pasa identificadores, no objetos.** El mensaje tiene que serializarse y puede ejecutarse minutos después: el worker debe leer el estado actual de la base de datos.
- **Haz las tareas idempotentes.** Con reintentos, una tarea puede ejecutarse dos veces (falló justo después de emitir la factura, pero antes de confirmarlo). Comprueba "¿ya está hecha?" antes de hacerla.
- **Encola después del *commit*.** Si encolas antes de confirmar la transacción, el worker puede buscar un pedido que aún no existe, o que nunca existirá porque hubo *rollback*. Si necesitas garantía total entre "guardar" y "encolar", usa el patrón *outbox*: guarda el mensaje en una tabla dentro de la misma transacción y que un proceso aparte lo publique.
- Devuelve **202 Accepted** con un identificador del trabajo si el cliente necesita consultar el resultado después.

## `asyncio.create_task`: tentador y peligroso

Entre `BackgroundTasks` y una cola externa hay una tercera vía que aparece mucho en código generado por IA: lanzar una corrutina suelta con `asyncio.create_task(...)` desde el endpoint. La tarea arranca en paralelo, sin esperar a la respuesta. Tiene cuatro riesgos:

1. **Puede desaparecer.** El bucle de eventos solo guarda referencias débiles a las tareas. La documentación de asyncio avisa: si no guardas una referencia, la tarea puede ser recolectada a mitad de ejecución. Hay que guardarla en un conjunto y quitarla al terminar.
2. **Los errores se pierden.** Si nadie hace `await` de la tarea, su excepción solo aparece como "Task exception was never retrieved" en el log, a veces mucho después o nunca.
3. **El servidor no la espera.** Uvicorn espera a las peticiones en curso al apagarse, pero no conoce tus tareas sueltas: cuando el bucle se cierra, se cancelan a mitad.
4. **Nadie limita cuántas hay.** Mil peticiones lanzan mil tareas.

Si lo usas, la versión mínima responsable guarda las referencias, registra los errores y espera a las pendientes en el lifespan (capítulo 14):

```python
import asyncio
from contextlib import asynccontextmanager

pendientes: set[asyncio.Task] = set()
hecho = []

def lanzar(corrutina):
    tarea = asyncio.create_task(corrutina)
    pendientes.add(tarea)              # referencia fuerte

    def al_terminar(t: asyncio.Task):
        pendientes.discard(t)
        if not t.cancelled() and t.exception() is not None:
            hecho.append(f"error: {t.exception()}")  # en tu código: log.exception

    tarea.add_done_callback(al_terminar)

@asynccontextmanager
async def lifespan(app):
    yield
    if pendientes:                     # apagado: espera a las tareas en curso
        await asyncio.wait(pendientes, timeout=5)

async def recalcular_estadisticas():
    await asyncio.sleep(0.1)
    hecho.append("estadísticas recalculadas")

app = FastAPI(lifespan=lifespan)

@app.post("/recalcular", status_code=202)
async def recalcular():
    lanzar(recalcular_estadisticas())
    return {"estado": "en marcha"}

with TestClient(app) as client:
    print(client.post("/recalcular").json())  # => {'estado': 'en marcha'}
    print(hecho)  # => []
print(hecho)  # => ['estadísticas recalculadas']
```

La respuesta sale antes de que termine la tarea (por eso `hecho` está vacío dentro del `with`), y es el *shutdown* del lifespan el que la espera al salir.

Un detalle de los tests que ilustra el riesgo 3: sin `with`, cada llamada del `TestClient` crea y cierra su propio bucle de eventos, así que la tarea suelta se cancela en cuanto termina la petición. Es lo mismo que pasará en producción cuando el proceso se apague, solo que más deprisa.

Aun con todo esto, `create_task` sigue sin persistencia ni reintentos. Úsalo para trabajo asíncrono corto que deba empezar **ya** y no tenga que ver con la respuesta (precalentar una caché, por ejemplo). Para lo demás, `BackgroundTasks` si es prescindible y una cola si no lo es.

## Resumen

- `BackgroundTasks` guarda funciones (`def` o `async def`) que se ejecutan en orden **después de enviar la respuesta**, en la misma corrutina de la petición y en el mismo proceso. Las síncronas van al pool de hilos.
- FastAPI crea un único `BackgroundTasks` por petición y lo comparte entre el endpoint y sus dependencias.
- El orden es: salida de las dependencias `"function"` → envío de la respuesta → tareas → salida de las dependencias `"request"`. Las tareas pueden usar recursos de las dependencias `"request"`, pero los mantienen ocupados.
- Si devuelves una `Response` con su propio `background`, las tareas inyectadas se pierden en silencio.
- Una excepción en una tarea no cambia el `200`, corta las tareas siguientes y llega a las dependencias con `yield` y al log del servidor. Captura y registra los errores dentro de cada tarea.
- Sin persistencia, reintentos, visibilidad ni reparto de carga: úsalo solo para trabajo corto y prescindible.
- Para trabajo que tiene que ocurrir, usa una cola (Celery, RQ, arq): pasa ids, haz tareas idempotentes y encola tras el *commit*.
- `asyncio.create_task` exige guardar referencias, registrar errores y esperar a las tareas en el lifespan. Aun así, no sobrevive a un reinicio.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un endpoint añade dos tareas: primero <code>enviar_correo</code>, que a veces lanza <code>TimeoutError</code>, y luego <code>registrar_auditoria</code>. El equipo de cumplimiento dice que faltan registros de auditoría. Explica por qué y propón dos arreglos.</summary>

`BackgroundTasks` ejecuta las tareas en un `for` secuencial. Cuando `enviar_correo` lanza `TimeoutError`, la excepción sale del bucle y `registrar_auditoria` no llega a ejecutarse. El cliente recibió su `200`, así que nadie lo nota salvo en el log del servidor.

Arreglos:

1. **Que cada tarea capture sus errores**: un `try/except Exception` con `log.exception(...)` dentro de `enviar_correo`. Así un fallo no arrastra a las siguientes.
2. **Sacar la auditoría de las tareas en segundo plano.** Si es obligatoria, no es prescindible: escríbela en la base de datos dentro de la misma transacción que la operación (antes de responder) o encólala en una cola persistente. Además, cambiar el orden (auditoría primero) solo tapa el problema.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un endpoint que registre un pedido y, en segundo plano, guarde una línea en un "almacén" usando la sesión de una dependencia con <code>yield</code>. Demuestra con un test que la sesión sigue abierta cuando corre la tarea y se cierra justo después.</summary>

```python
app = FastAPI()
eventos = []

class Sesion:
    def __init__(self):
        self.abierta = True

    def guardar(self, linea: str):
        assert self.abierta, "sesión cerrada"
        eventos.append(f"guardado: {linea}")

async def obtener_sesion():
    s = Sesion()
    yield s
    s.abierta = False
    eventos.append("sesión cerrada")

def guardar_en_almacen(sesion: Sesion, pedido_id: int):
    sesion.guardar(f"pedido {pedido_id}")

@app.post("/pedidos/{pedido_id}")
def registrar_pedido(
    pedido_id: int,
    tareas: BackgroundTasks,
    sesion: Annotated[Sesion, Depends(obtener_sesion)],
):
    tareas.add_task(guardar_en_almacen, sesion, pedido_id)
    return {"pedido": pedido_id}

r = TestClient(app).post("/pedidos/7")
print(r.json())  # => {'pedido': 7}
print(eventos)  # => ['guardado: pedido 7', 'sesión cerrada']
```

La tarea guarda con la sesión abierta y la salida de la dependencia llega después, porque la pila del *scope* `"request"` se cierra cuando termina `await response(...)`, y eso incluye las tareas. Si cambias la dependencia a `Depends(obtener_sesion, scope="function")`, el `assert` de `guardar` falla: la sesión se cierra al volver el endpoint, antes de enviar la respuesta.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: un asistente de IA te propone esto para procesar vídeos subidos: <code>asyncio.create_task(procesar_video(ruta))</code> en el endpoint, devolviendo 202. El procesado tarda 3 minutos y usa mucha CPU. Enumera los problemas y propón una arquitectura.</summary>

Problemas, de más a menos graves:

- **CPU en el bucle de eventos.** Si `procesar_video` hace el trabajo pesado en Python dentro de una corrutina, bloquea el bucle: el worker deja de atender **todas** las peticiones durante minutos. Aunque lance un subproceso (ffmpeg), sigue compitiendo por CPU con la API.
- **Se pierde en cada despliegue o caída.** Uvicorn no espera a tareas sueltas, y aunque las esperases en el lifespan, el orquestador mata el proceso en 10–30 segundos. Un vídeo a medias no se retoma.
- **La referencia.** Sin guardarla en un conjunto, la tarea puede desaparecer. Sin un callback, sus errores se pierden.
- **Sin límite ni reparto.** Veinte subidas simultáneas son veinte procesados en el mismo worker.
- **Sin estado consultable.** El 202 promete algo que el cliente no puede seguir.

Arquitectura: el endpoint guarda el vídeo en un almacenamiento compartido (S3 o similar, no el disco local del worker), crea una fila `trabajos` con estado `pendiente` en la misma transacción y, tras el *commit*, encola `procesar_video(trabajo_id)` en Celery, RQ o arq. Devuelve `202` con el `trabajo_id`. Workers dedicados, en otras máquinas o contenedores con su propia CPU, procesan con reintentos y actualizan el estado. El cliente consulta `GET /trabajos/{id}` o recibe un evento SSE (capítulo 20) o un webhook al terminar. La tarea es idempotente: si se reintenta, comprueba si el resultado ya existe.
</details>
