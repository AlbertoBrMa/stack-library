# asyncio por dentro

Si trabajas con FastAPI, escribes `async def` y `await` constantemente. Este capítulo explica qué hacen de verdad, por qué un solo hilo puede atender miles de peticiones y por qué una sola línea mal puesta puede congelar toda tu API.

## La idea: un solo hilo que nunca espera

En el capítulo 20 viste que los hilos sirven para trabajo de E/S: mientras uno espera, otro avanza. `asyncio` consigue lo mismo **con un único hilo**. La idea:

- Hay un **bucle de eventos** (*event loop*) que gestiona muchas tareas.
- Cada tarea se ejecuta hasta que tiene que esperar algo (una respuesta de red, un temporizador…). En ese momento, **cede el control voluntariamente** al bucle, diciéndole "despiértame cuando llegue esto".
- El bucle ejecuta otra tarea que esté lista.
- Cuando llega lo que la primera esperaba, el bucle la reanuda justo donde se quedó.

Es la imagen del camarero del capítulo anterior: uno solo, que nunca se queda parado delante de la cocina.

La diferencia con los hilos es **quién decide cuándo cambiar**. Con hilos, el sistema (y el GIL) puede cambiar de hilo en cualquier momento: es multitarea *preventiva*. Con `asyncio`, solo se cambia de tarea en los `await`: es multitarea *cooperativa*. Esto tiene una ventaja enorme (entre dos `await`, tu código no puede ser interrumpido, así que muchas condiciones de carrera desaparecen) y un riesgo enorme (si una tarea no cede, nadie más avanza).

## Corrutinas: funciones que se pausan

Una función definida con `async def` es una **función corrutina**. Igual que con los generadores (capítulo 14), llamarla **no ejecuta su código**: devuelve un objeto **corrutina**.

```python
import asyncio

async def saluda():
    return "hola"

c = saluda()
print(type(c).__name__)  # => coroutine
print(asyncio.run(c))  # => hola
```

Para ejecutarla hace falta un bucle de eventos. `asyncio.run()` crea uno, ejecuta la corrutina hasta que termina y lo cierra. En FastAPI no lo ves porque Uvicorn ya tiene el bucle en marcha y llama a tus endpoints dentro de él.

Si llamas a una corrutina y olvidas el `await`, no se ejecuta nunca, y Python te avisa: `RuntimeWarning: coroutine '...' was never awaited`. Es uno de los errores más comunes.

Los generadores asíncronos (`async def` con `yield`, recorridos con `async for`) y los gestores de contexto asíncronos (`async with`) son la misma idea aplicada a iteradores y a `with`; los tienes en el capítulo 14 y en el 15.

## Qué hace `await`

`await algo` significa: "ejecuta `algo` y, si tiene que esperar, **suspende esta corrutina y devuelve el control al bucle** hasta que esté listo".

Por dentro, las corrutinas están construidas sobre la misma maquinaria que los generadores: un marco que se aparca y se reanuda. Cuando, al fondo de una cadena de `await`, algo tiene que esperar de verdad (por ejemplo, un socket sin datos), se **cede hacia arriba** un objeto *future* ("un resultado que llegará"). Quien lo recoge no es el bucle, sino la **tarea** (`asyncio.Task`) que está ejecutando la corrutina: la tarea le cuelga al future un *callback* ("cuando te resuelvas, reanúdame") y devuelve el control al bucle. Cuando alguien resuelve el future (por ejemplo, porque llegaron los datos), ese callback pone a la tarea en la cola de pendientes del bucle, que la reanuda justo después del `await`.

¿Y cómo sabe el bucle que han llegado datos al socket? Pregunta al sistema operativo con un mecanismo de notificación (`epoll` en Linux, `kqueue` en macOS) a través del módulo `selectors`: "de estos 5 000 sockets, avísame cuando cualquiera tenga datos". Una sola llamada vigila miles de conexiones. Esa es la razón por la que un proceso asíncrono puede manejar tantas conexiones simultáneas. (En Windows, el bucle por defecto usa otro mecanismo, IOCP, en el `ProactorEventLoop`.)

## El bucle por dentro

Quitando detalles, el bucle de eventos de asyncio (`BaseEventLoop._run_once`) guarda tres cosas y repite un ciclo:

- una **cola de pendientes** (`_ready`, un `deque`): callbacks que pueden ejecutarse ya, por ejemplo "reanuda esta tarea";
- un **montículo de temporizadores** (`_scheduled`, con `heapq`, capítulo 8): callbacks programados para una hora, como el despertar de un `asyncio.sleep`;
- el **selector**: los sockets vigilados.

En cada vuelta mira cuánto falta para el próximo temporizador, llama a `selector.select()` con ese tiempo como máximo (ahí es donde el proceso duerme si no hay nada que hacer), pasa a la cola los callbacks de los sockets listos y de los temporizadores vencidos, y ejecuta los de la cola uno detrás de otro. Ninguno se interrumpe: por eso un callback lento retrasa a todos.

Puedes construir lo esencial con generadores, que son la base de las corrutinas. Aquí `yield segundos` hace el papel de `await asyncio.sleep(segundos)`:

```python
import heapq
import time
from collections import deque

class Bucle:
    def __init__(self):
        self.listas = deque()  # tareas que pueden avanzar ya
        self.dormidas = []     # montículo de (hora de despertar, n, tarea)
        self.n = 0             # desempate para el montículo

    def crear_tarea(self, gen):
        self.listas.append(gen)

    def ejecutar(self):
        while self.listas or self.dormidas:
            ahora = time.monotonic()
            while self.dormidas and self.dormidas[0][0] <= ahora:
                self.listas.append(heapq.heappop(self.dormidas)[2])
            if not self.listas:  # nada que hacer: dormir hasta el próximo temporizador
                time.sleep(self.dormidas[0][0] - ahora)  # aquí asyncio llama a select()
                continue
            gen = self.listas.popleft()
            try:
                segundos = next(gen)  # ejecuta la tarea hasta su siguiente yield
            except StopIteration:
                continue  # la tarea ha terminado
            self.n += 1
            heapq.heappush(self.dormidas, (time.monotonic() + segundos, self.n, gen))

def tarea(nombre, pausas, registro):
    for pausa in pausas:
        registro.append(nombre)
        yield pausa  # el equivalente de "await asyncio.sleep(pausa)"

registro = []
bucle = Bucle()
bucle.crear_tarea(tarea("A", [0.1, 0.1], registro))
bucle.crear_tarea(tarea("B", [0.05, 0.05], registro))
inicio = time.monotonic()
bucle.ejecutar()
print(registro)  # => ['A', 'B', 'B', 'A']
print(time.monotonic() - inicio < 0.28)  # => True
```

Las dos tareas se intercalan y el total es lo que tarda la más larga (0,2 s), no la suma (0,3 s), con un solo hilo. A este bucle le faltan el selector, los futures y la cancelación para ser asyncio.

## Concurrencia con `gather` y `TaskGroup`

Si haces `await` de una corrutina detrás de otra, se ejecutan **una tras otra**:

```python
import asyncio
import time

async def consulta(nombre, segundos):
    await asyncio.sleep(segundos)  # simula esperar a una API
    return nombre

async def secuencial():
    a = await consulta("usuarios", 0.2)
    b = await consulta("pedidos", 0.2)
    return [a, b]

inicio = time.perf_counter()
print(asyncio.run(secuencial()))  # => ['usuarios', 'pedidos']
print(time.perf_counter() - inicio >= 0.4)  # => True
```

Para que avancen **a la vez**, hay que convertirlas en **tareas**. Una tarea (`asyncio.Task`) es una corrutina registrada en el bucle, que avanza por su cuenta. `asyncio.gather` lo hace por ti:

```python
import asyncio
import time

async def consulta(nombre, segundos):
    await asyncio.sleep(segundos)
    return nombre

async def concurrente():
    return await asyncio.gather(
        consulta("usuarios", 0.2),
        consulta("pedidos", 0.2),
        consulta("stock", 0.2),
    )

inicio = time.perf_counter()
print(asyncio.run(concurrente()))  # => ['usuarios', 'pedidos', 'stock']
print(time.perf_counter() - inicio < 0.35)  # => True
```

Tres esperas de 0,2 s en unos 0,2 s. Desde la 3.11, la forma recomendada es `asyncio.TaskGroup`, que además gestiona bien los errores: si una tarea falla, cancela las demás y lanza un `ExceptionGroup` (capítulo 15).

```python
import asyncio

async def consulta(nombre):
    await asyncio.sleep(0.01)
    return nombre.upper()

async def main():
    async with asyncio.TaskGroup() as tg:
        t1 = tg.create_task(consulta("a"))
        t2 = tg.create_task(consulta("b"))
    return t1.result(), t2.result()

print(asyncio.run(main()))  # => ('A', 'B')
```

Al salir del `async with`, todas las tareas del grupo han terminado: nada queda corriendo "por detrás". En la 3.15, `tg.cancel()` termina el grupo antes de tiempo (por ejemplo, en cuanto una tarea encuentra lo que buscabais todas).

## No pierdas tus tareas: `create_task` y las referencias débiles

`asyncio.create_task(corrutina)` registra una tarea en el bucle y vuelve enseguida. Es tentador usarla para "lanzar y olvidar" (enviar un email, apuntar una métrica):

```py
async def alta(usuario):
    await guardar(usuario)
    asyncio.create_task(enviar_bienvenida(usuario))  # nadie guarda la tarea
    return {"ok": True}
```

Este código tiene un bug intermitente. El bucle solo guarda **referencias débiles** a las tareas (capítulo 7): una tarea que nadie más referencia puede ser recogida por el recolector de basura a mitad de ejecución, y el email no se envía nunca, sin ningún error (la documentación oficial lo avisa). Y si falla, la excepción solo sale en el log como `Task exception was never retrieved`. La solución es guardar la referencia hasta que termine:

```py
tareas_en_marcha = set()

tarea = asyncio.create_task(enviar_bienvenida(usuario))
tareas_en_marcha.add(tarea)
tarea.add_done_callback(tareas_en_marcha.discard)  # se borra sola al acabar
```

Mejor aún, usa algo que ya lo gestione: un `TaskGroup` cuando el trabajo debe terminar dentro de la función, o las `BackgroundTasks` de FastAPI, que se ejecutan después de enviar la respuesta.

## Limitar la concurrencia: `Semaphore` y `Queue`

`gather` con 10 000 corrutinas abre 10 000 conexiones a la vez, y la API externa te responderá con un 429 o tu pool de base de datos se agotará. Un `asyncio.Semaphore(n)` deja entrar como mucho a `n` tareas en su bloque; las demás esperan en el `async with`, cediendo el bucle:

```python
import asyncio

activas = maximo = 0
limite = asyncio.Semaphore(3)

async def llamar_api(i):
    global activas, maximo
    async with limite:  # como mucho 3 dentro a la vez
        activas += 1
        maximo = max(maximo, activas)
        await asyncio.sleep(0.01)
        activas -= 1
    return i

async def main():
    return await asyncio.gather(*(llamar_api(i) for i in range(10)))

print(len(asyncio.run(main())))  # => 10
print(maximo)  # => 3
```

Fíjate en que `activas += 1` no necesita candado: entre dos `await` nada interrumpe a la tarea. Para trabajos que llegan poco a poco (un flujo de mensajes, un rastreador web), el patrón es una `asyncio.Queue(maxsize=...)` con un número fijo de tareas trabajadoras, igual que el productor-consumidor con hilos del capítulo 20. El `maxsize` es la contrapresión: si los trabajadores no dan abasto, `await cola.put(...)` espera en lugar de llenar la memoria.

## El pecado capital: bloquear el bucle

Como todo corre en un solo hilo, **si una tarea hace algo que bloquea sin `await`, el bucle entero se para**. Ninguna otra petición avanza hasta que termine. Mira la diferencia:

```python
import asyncio
import time

async def mala():
    time.sleep(0.2)  # bloquea el hilo: el bucle no puede hacer nada más

async def buena():
    await asyncio.sleep(0.2)  # cede el control mientras espera

async def mide(func):
    inicio = time.perf_counter()
    await asyncio.gather(*(func() for _ in range(3)))
    return time.perf_counter() - inicio

print(asyncio.run(mide(mala)) >= 0.6)  # => True
print(asyncio.run(mide(buena)) < 0.35)  # => True
```

Con `time.sleep`, las tres tareas se ejecutan una detrás de otra: 0,6 s. En una API real, eso significa que **una petición lenta congela a todos los usuarios**.

Cosas que bloquean el bucle y que verás en código real (también en código generado por IA):

- `time.sleep()` en lugar de `await asyncio.sleep()`.
- `requests.get()` en lugar de un cliente asíncrono como `httpx.AsyncClient`.
- Drivers de base de datos síncronos (`psycopg2`, el `Session` síncrono de SQLAlchemy) dentro de `async def`.
- Leer ficheros grandes o hacer cálculos pesados (procesar una imagen, generar un PDF) dentro de `async def`.

Si tienes que llamar a algo bloqueante desde código asíncrono, mándalo a un hilo con `asyncio.to_thread`, que devuelve algo que sí puedes esperar con `await`:

```python
import asyncio
import time

def informe_lento():
    time.sleep(0.2)  # código síncrono que no podemos cambiar
    return "informe listo"

async def main():
    return await asyncio.gather(
        asyncio.to_thread(informe_lento),
        asyncio.to_thread(informe_lento),
    )

inicio = time.perf_counter()
print(asyncio.run(main()))  # => ['informe listo', 'informe listo']
print(time.perf_counter() - inicio < 0.35)  # => True
```

## Detectar un bucle bloqueado

¿Cómo encuentras el `requests.get` escondido en un `async def` de un proyecto grande? asyncio trae un **modo de depuración** (`asyncio.run(..., debug=True)` o la variable `PYTHONASYNCIODEBUG=1`) que, entre otras cosas, mide cada callback y avisa por `logging` de los que tardan más de 100 ms (`loop.slow_callback_duration`):

```python
import asyncio
import logging
import time

avisos = []

class Recoge(logging.Handler):
    def emit(self, registro):
        avisos.append(registro.getMessage())

logging.getLogger("asyncio").addHandler(Recoge())

async def endpoint_con_fallo():
    time.sleep(0.15)  # bloquea el bucle

asyncio.run(endpoint_con_fallo(), debug=True)
print(any("took 0.1" in a for a in avisos))  # => True
```

El aviso real dice `Executing <Task … coro=<endpoint_con_fallo() …>> took 0.150 seconds`: el nombre de la corrutina culpable. Actívalo en desarrollo y en los tests; en producción tiene un coste.

Para un proceso que ya está colgado, la 3.14 añade `python -m asyncio ps PID` y `python -m asyncio pstree PID`, que se enganchan al proceso en marcha y muestran sus tareas y en qué `await` está cada una. Con un programa que lanza dos tareas desde un `TaskGroup` y se queda esperando a la base de datos, `pstree` muestra esto (rutas recortadas):

```text
└── (T) Task-1
    └──  main colgado.py:7
        └──  TaskGroup._aexit …/asyncio/taskgroups.py:121
            ├── (T) peticion-0
            │   └──  atender colgado.py:5
            │       └──  consulta_bd colgado.py:3
            │           └──  sleep …/asyncio/tasks.py:716
            └── (T) peticion-1  …
```

Necesitas permiso para inspeccionar el proceso: en muchas distribuciones Linux, `sudo` (salvo para procesos hijos tuyos), y en Docker, la capacidad `SYS_PTRACE`. Usa la misma infraestructura que el perfilador del capítulo 22.

## `def` frente a `async def` en FastAPI

Esto es importante y muy poca gente lo sabe:

- Si declaras un endpoint con **`async def`**, FastAPI lo ejecuta **directamente en el bucle de eventos**. Todo lo que haga tiene que ser asíncrono; cualquier llamada bloqueante congela el servidor.
- Si lo declaras con **`def`** normal, FastAPI lo ejecuta **en un pool de hilos**, precisamente para que no bloquee el bucle.

Así que un endpoint con `def` que usa `requests` y un driver síncrono está **bien**. Un endpoint con `async def` que hace lo mismo está **mal**, y es peor que si no fuera asíncrono. La regla práctica:

- ¿Todo lo que llamas es asíncrono (tiene `await`)? → `async def`.
- ¿Usas alguna biblioteca síncrona? → `def`, o `async def` con `asyncio.to_thread` para la parte bloqueante.

## Timeouts y cancelación

Una tarea se puede **cancelar**: el bucle lanza una excepción `CancelledError` dentro de ella, en el `await` en el que esté parada. Así funcionan los timeouts:

```python
import asyncio

async def api_lenta():
    await asyncio.sleep(10)
    return "nunca llega"

async def main():
    try:
        async with asyncio.timeout(0.1):
            return await api_lenta()
    except TimeoutError:
        return "timeout"

print(asyncio.run(main()))  # => timeout
```

Pon siempre timeouts a las llamadas externas. Sin ellos, un servicio caído puede dejar tareas esperando para siempre.

### Cancelar bien

`CancelledError` hereda de `BaseException` precisamente para que `except Exception:` no la capture. Si la capturas tú (para registrar algo o limpiar), **relánzala siempre**. Una tarea que se traga su cancelación sigue viva cuando quien la canceló cree que ha terminado, y rompe los timeouts y los `TaskGroup`, que dependen de ella. La limpieza va en un `finally`, y ahí sí puedes hacer `await` (cerrar una conexión, devolverla al pool):

```python
import asyncio

eventos = []

async def descarga():
    try:
        await asyncio.sleep(10)
    except asyncio.CancelledError:
        eventos.append("cancelada")
        raise  # relanzar: imprescindible
    finally:
        await asyncio.sleep(0)  # en la limpieza se puede esperar (cerrar una conexión…)
        eventos.append("conexión cerrada")

async def main():
    tarea = asyncio.create_task(descarga())
    await asyncio.sleep(0.01)
    tarea.cancel()
    try:
        await tarea
    except asyncio.CancelledError:
        eventos.append("main ve la cancelación")
    return tarea.cancelled()

print(asyncio.run(main()))  # => True
print(eventos)  # => ['cancelada', 'conexión cerrada', 'main ve la cancelación']
```

`tarea.cancel()` no detiene nada en el momento: marca la tarea, y en su siguiente paso el bucle lanza `CancelledError` dentro de ella, en el `await` en el que estaba parada. Por eso no se puede cancelar código síncrono: un bucle de CPU sin `await` no tiene dónde recibirla.

¿Y cómo sabe `asyncio.timeout` si la cancelación que llega es suya o de otro (por ejemplo, el servidor cancelando la petición porque el cliente se fue)? Cada tarea lleva un contador de cancelaciones pedidas (`tarea.cancelling()`). Al vencer, el timeout cancela la tarea; al salir del bloque, llama a `tarea.uncancel()` para descontar la suya, y solo si no queda ninguna pendiente convierte el `CancelledError` en `TimeoutError`. Si queda alguna, deja pasar la cancelación. `TaskGroup` usa el mismo mecanismo.

A veces quieres lo contrario: que una operación termine **aunque** cancelen a quien la espera. Un pago que ya se está guardando no debería quedarse a medias porque el cliente cortó la conexión. Para eso está `asyncio.shield`:

```python
import asyncio

hechos = []

async def guardar_pago():
    await asyncio.sleep(0.05)
    hechos.append("pago guardado")

async def main():
    tarea = asyncio.create_task(guardar_pago())
    try:
        async with asyncio.timeout(0.01):
            await asyncio.shield(tarea)
    except TimeoutError:
        hechos.append("timeout para el cliente")
    await tarea  # la tarea protegida sigue viva
    return hechos

print(asyncio.run(main()))  # => ['timeout para el cliente', 'pago guardado']
```

El timeout cancela la espera, no la tarea protegida, que sigue necesitando que alguien guarde su referencia.

## `contextvars`: variables por petición

En un servidor asíncrono, cien peticiones comparten hilo. ¿Dónde guardas "el id de la petición actual" para que cada línea de log lo lleve, sin pasarlo como parámetro por todas las funciones? Una variable global no sirve (la pisarían las demás peticiones), y `threading.local` (capítulo 20) tampoco, porque todas están en el mismo hilo.

La respuesta es `contextvars.ContextVar`. Cada tarea de asyncio se crea con una **copia del contexto** actual y se ejecuta siempre dentro de esa copia, así que lo que una tarea fija con `set()` no lo ven las demás:

```python
import asyncio
import contextvars

id_peticion = contextvars.ContextVar("id_peticion", default="-")

def log(mensaje):
    return f"[{id_peticion.get()}] {mensaje}"

async def consulta_bd():
    await asyncio.sleep(0.01)  # mientras, se ejecuta la otra petición
    return log("consulta hecha")

async def atender(rid):
    id_peticion.set(rid)  # lo que haría un middleware al empezar
    return await consulta_bd()

async def main():
    return await asyncio.gather(atender("req-1"), atender("req-2"))

print(asyncio.run(main()))  # => ['[req-1] consulta hecha', '[req-2] consulta hecha']
print(id_peticion.get())  # => -
```

Las dos peticiones se intercalan en el `await` y cada una ve su id; fuera de ellas, la variable conserva su valor por defecto. `asyncio.to_thread` también copia el contexto al hilo. Así funcionan los ids de petición en los logs y las trazas de OpenTelemetry: un middleware hace `set()` al empezar cada petición y el resto del código, `get()`.

## Elegir el bucle: uvloop y `loop_factory`

**uvloop** sustituye al bucle estándar (escrito en Python) por uno sobre libuv, la biblioteca de Node.js, normalmente más rápido en E/S de red. Uvicorn lo usa si está instalado (`uvicorn[standard]`). En tu código, el bucle se elige así:

```py
import asyncio
import uvloop

asyncio.run(main(), loop_factory=uvloop.new_event_loop)
```

En código antiguo verás `asyncio.set_event_loop_policy(uvloop.EventLoopPolicy())`. El sistema de *políticas* está obsoleto desde la 3.14 y se eliminará en la 3.16, así que usa `loop_factory` (o `asyncio.Runner(loop_factory=...)`). Por la misma limpieza, `asyncio.get_event_loop()` sin un bucle en marcha lanza `RuntimeError` desde la 3.14: dentro de una corrutina, usa `asyncio.get_running_loop()`.

## Resumen

- `asyncio` usa un solo hilo y un bucle de eventos; las tareas ceden el control en cada `await`.
- `async def` devuelve una corrutina; no se ejecuta hasta que se espera con `await` o se convierte en tarea.
- El bucle es una cola de pendientes, un montículo de temporizadores y un selector (`epoll`/`kqueue`) que vigila miles de sockets a la vez.
- `gather` y `TaskGroup` ejecutan corrutinas concurrentemente; guarda la referencia de cada `create_task`, porque el bucle solo guarda referencias débiles.
- `Semaphore` y `Queue(maxsize)` limitan cuántas cosas haces a la vez.
- Una llamada bloqueante dentro de `async def` congela todo; usa bibliotecas asíncronas o `asyncio.to_thread`, y encuéntrala con el modo de depuración o `python -m asyncio ps`.
- En FastAPI, `def` va a un pool de hilos y `async def` al bucle de eventos.
- Si capturas `CancelledError`, relánzala; limpia en `finally`, protege lo que deba terminar con `shield`.
- `contextvars` da a cada tarea su propia copia del contexto: así viajan los ids de petición.
- Elige el bucle con `loop_factory`; las políticas están obsoletas desde la 3.14.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Revisa este endpoint. ¿Qué problema tiene?</summary>

```py
@app.get("/clima/{ciudad}")
async def clima(ciudad: str):
    r = requests.get(f"https://api.clima.example/{ciudad}", timeout=5)
    return r.json()
```

`requests.get` es bloqueante y está dentro de `async def`, así que mientras espera la respuesta (hasta 5 s), el bucle de eventos no atiende ninguna otra petición. Soluciones: usar `httpx.AsyncClient` con `await`, o declarar el endpoint con `def` para que FastAPI lo ejecute en el pool de hilos.
</details>

<details class="ej" markdown="1">
<summary>2. Tienes que llamar a 3 APIs independientes y combinar los resultados. Escríbelo para que tarde lo que la más lenta, no la suma.</summary>

```python
import asyncio
import time

RETRASOS = [("pagos", 0.05), ("envios", 0.1), ("stock", 0.15)]

async def api(nombre, retraso):
    await asyncio.sleep(retraso)
    return {nombre: "ok"}

async def combina():
    async with asyncio.TaskGroup() as tg:
        tareas = [tg.create_task(api(n, r)) for n, r in RETRASOS]
    resultado = {}
    for t in tareas:
        resultado |= t.result()
    return resultado

inicio = time.perf_counter()
print(asyncio.run(combina()))  # => {'pagos': 'ok', 'envios': 'ok', 'stock': 'ok'}
duracion = time.perf_counter() - inicio
print(0.15 <= duracion < 0.25)  # => True
```

Tarda lo que la más lenta (0,15 s), no la suma (0,3 s). Los resultados salen en el orden en que creaste las tareas, no en el que terminaron, porque recorres tu lista `tareas`. Y si una de las tres lanzara una excepción, `TaskGroup` cancelaría las otras dos y te daría un `ExceptionGroup`: en una API, prefieres fallar rápido a esperar a las que ya no sirven.
</details>

<details class="ej" markdown="1">
<summary>3. ¿Por qué hay menos condiciones de carrera en asyncio que con hilos, pero no ninguna?</summary>

Con asyncio solo se cambia de tarea en un `await`, así que un bloque de código sin `await` se ejecuta de una vez, sin interrupciones. Pero si entre leer un dato y escribirlo hay un `await` (por ejemplo, leer el saldo, `await` una consulta, escribir el saldo nuevo), otra tarea puede ejecutarse en medio y modificar el mismo dato. Para esos casos existe `asyncio.Lock`, y en bases de datos, las transacciones y los bloqueos de fila.
</details>

<details class="ej" markdown="1">
<summary>4. Una IA te propone este bucle de reintentos para un endpoint que consulta un servicio inestable. ¿Qué falla cuando el cliente cierra la conexión o salta un timeout?</summary>

```py
async def consulta_con_reintentos(cliente, url):
    while True:
        try:
            return await cliente.get(url)
        except BaseException:
            await asyncio.sleep(1)  # reintenta pase lo que pase
```

`except BaseException` captura también `CancelledError`. Cuando el servidor cancela la tarea (el cliente se fue) o vence un `asyncio.timeout`, el bucle se traga la cancelación y reintenta: la tarea no termina nunca y el timeout no produce su `TimeoutError`. Captura solo los errores que quieres reintentar (`except httpx.TransportError:`), con un máximo de intentos, y deja pasar `CancelledError`.
</details>
