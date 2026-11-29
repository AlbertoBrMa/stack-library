# async en un servidor web

En FastAPI puedes escribir un endpoint con `def` o con `async def`, y los dos funcionan. Esa comodidad esconde una decisión importante: cada variante se ejecuta en un sitio distinto. Un `async def` corre dentro del bucle de eventos, compartido por todas las peticiones del proceso; un `def` se manda a un hilo de un pool. Si eliges mal, una sola línea (un `time.sleep`, una llamada con `requests`, una consulta con un driver síncrono) puede dejar a todo el proceso sin atender a nadie durante lo que tarde esa línea.

Aquí verás qué pasa por dentro en cada caso: qué es AnyIO, cómo van las funciones síncronas al pool de hilos, cuántos hilos hay y qué ocurre cuando se agotan, y cómo medir que estás bloqueando el bucle. No se vuelve a explicar asyncio (capítulo 21 de *Python por dentro*) ni el GIL (capítulo 20 de *Python por dentro*).

## Un solo bucle para todas las peticiones

Recuerda lo que viste en el capítulo 2: Uvicorn arranca **un bucle de eventos por proceso** y, por cada conexión, crea una tarea que lee bytes, construye el `scope` y llama a tu aplicación ASGI (capítulo 3). Todas las peticiones que atiende ese proceso son tareas **del mismo bucle, en el mismo hilo**.

Funciona porque las tareas cooperan: cada `await` que tiene que esperar devuelve el control al bucle, que avanza otra tarea. Mientras una petición espera 50 ms a PostgreSQL, el bucle atiende cientos más.

La otra cara es que **el bucle solo cambia de tarea en un `await`**. Si una tarea ejecuta código que tarda y no cede (un `time.sleep`, un bucle de cálculo, una llamada de red con una librería síncrona), el bucle se queda parado ahí. No es que esa petición vaya lenta: es que **ninguna** otra petición del proceso avanza, ni siquiera las que solo devuelven `{"ok": true}`.

Uvicorn usa `uvloop` si está instalado (viene con `fastapi[standard]`): `auto_loop_factory`, en `uvicorn/loops/auto.py`, intenta importarlo y, si no puede, usa el bucle de asyncio. `uvloop` es más rápido, pero las reglas son idénticas: un hilo, cambio de tarea solo en los `await`.

## AnyIO: la capa que hay debajo de Starlette

Si lees el código de Starlette, verás muy poco `asyncio` y mucho `anyio`. AnyIO es una biblioteca que ofrece una API asíncrona única (grupos de tareas, cancelación, hilos, sincronización) que funciona sobre dos motores: asyncio y Trio. Starlette la usa para no atarse a uno de ellos, y FastAPI la hereda (es una de sus dependencias directas).

Con Uvicorn tu app corre sobre asyncio, y AnyIO es una capa fina por encima. Te interesa porque la ejecución de funciones síncronas en hilos es `anyio.to_thread.run_sync`, el límite de hilos lo pone un `CapacityLimiter` de AnyIO y `TestClient` usa un "portal" de AnyIO (capítulo 24).

Este es el código entero de `run_in_threadpool` en `starlette/concurrency.py` (Starlette 1.10):

```py
async def run_in_threadpool(func: Callable[P, T], *args: P.args, **kwargs: P.kwargs) -> T:
    func = functools.partial(func, *args, **kwargs)
    return await anyio.to_thread.run_sync(func)
```

Empaqueta los argumentos con `functools.partial` y delega en AnyIO. FastAPI no tiene su propia versión: `fastapi/concurrency.py` simplemente reexporta la de Starlette.

## `def` frente a `async def`: dónde se ejecuta cada uno

Cuando FastAPI prepara una ruta, mira si tu función es una corrutina. En `fastapi/routing.py`, `run_endpoint_function` lo deja claro (versión 0.165; es un detalle interno, pero muy estable):

```py
async def run_endpoint_function(*, dependant, values, is_coroutine):
    if is_coroutine:
        return await dependant.call(**values)
    else:
        return await run_in_threadpool(_run_sync_endpoint, function=dependant.call, arguments=values)
```

Es decir:

- `async def`: se llama **directamente en el bucle**. FastAPI confía en que tú harás `await` de todo lo que espere.
- `def`: se manda a un **hilo del pool** con `run_in_threadpool`. El bucle queda libre mientras tu función se ejecuta en otro hilo, y cuando termina, el bucle recoge el resultado.

Lo mismo hace con las dependencias (en `solve_dependencies`, de `fastapi/dependencies/utils.py`): las dependencias `def` también van al pool. E incluso la validación del valor de retorno: `serialize_response` la ejecuta en el pool cuando el endpoint era síncrono.

Vamos a comprobarlo. Necesitamos varias peticiones **a la vez**, así que no basta con `TestClient` (que hace una petición detrás de otra). Usamos `httpx2.AsyncClient` con `ASGITransport`, que llama a la app ASGI dentro del mismo bucle, sin red. httpx2 es la siguiente generación de httpx, del equipo de Pydantic: es el cliente que usa `TestClient` por debajo y tiene la misma API que httpx (lo verás a fondo en el capítulo 24):

```python
import asyncio
import threading
import time

import httpx2
from fastapi import FastAPI

app = FastAPI()

@app.get("/async-bloqueante")
async def async_bloqueante():
    time.sleep(0.1)  # error: bloquea el bucle
    return {"hilo": threading.current_thread().name}

@app.get("/async-correcto")
async def async_correcto():
    await asyncio.sleep(0.1)  # cede el control mientras espera
    return {"hilo": threading.current_thread().name}

@app.get("/sincrono")
def sincrono():
    time.sleep(0.1)  # bloquea, pero un hilo del pool, no el bucle
    return {"hilo": threading.current_thread().name}

async def cinco_a_la_vez(ruta):
    transporte = httpx2.ASGITransport(app=app)
    async with httpx2.AsyncClient(transport=transporte, base_url="http://test") as cliente:
        inicio = time.perf_counter()
        respuestas = await asyncio.gather(*(cliente.get(ruta) for _ in range(5)))
        duracion = time.perf_counter() - inicio
    return duracion, {r.json()["hilo"] for r in respuestas}

duracion, hilos = asyncio.run(cinco_a_la_vez("/async-bloqueante"))
print(duracion >= 0.5, hilos)  # => True {'MainThread'}

duracion, hilos = asyncio.run(cinco_a_la_vez("/async-correcto"))
print(duracion < 0.3, hilos)  # => True {'MainThread'}

duracion, hilos = asyncio.run(cinco_a_la_vez("/sincrono"))
print(duracion < 0.3, hilos)  # => True {'AnyIO worker thread'}
```

Los tres endpoints "tardan" 0,1 s, pero el comportamiento con cinco peticiones simultáneas es muy distinto:

- `async def` con `time.sleep`: las cinco se atienden **en fila**, 0,5 s en total. Mientras una duerme, el bucle está bloqueado y no puede ni empezar la siguiente. Fíjate en el hilo: `MainThread`, el del bucle.
- `async def` con `await asyncio.sleep`: las cinco esperan a la vez, unos 0,1 s en total. Mismo hilo, pero cediendo.
- `def` con `time.sleep`: también unos 0,1 s, porque cada petición duerme en su propio hilo del pool (`AnyIO worker thread`), y el bucle sigue libre.

La conclusión es contraintuitiva: **un `def` mal elegido cuesta poco; un `async def` mal escrito cuesta muchísimo**. Si vas a usar algo síncrono que espera, escribe el endpoint con `def`.

## El pool de hilos: 40 por defecto

Los hilos no son gratis ni infinitos. AnyIO limita cuántas funciones síncronas pueden estar ejecutándose a la vez con un **limitador de capacidad** (`CapacityLimiter`): un semáforo con un número de "fichas". Cada llamada a `to_thread.run_sync` coge una ficha antes de usar un hilo y la devuelve al terminar. Si no quedan fichas, espera.

El limitador por defecto se crea en `anyio/_backends/_asyncio.py` (AnyIO 4.16, la que instala FastAPI 0.165):

```py
@classmethod
def current_default_thread_limiter(cls) -> CapacityLimiter:
    try:
        return _default_thread_limiter.get()
    except LookupError:
        limiter = CapacityLimiter(40)
        _default_thread_limiter.set(limiter)
        return limiter
```

**40 fichas**, y `_default_thread_limiter` es un `RunVar`: una variable ligada al bucle de eventos en marcha. Hay un limitador por bucle, y como Uvicorn tiene un bucle por proceso, son 40 hilos síncronos simultáneos **por worker**. Puedes consultarlo desde dentro de un bucle:

```python
import asyncio
import anyio.to_thread

async def fichas():
    return anyio.to_thread.current_default_thread_limiter().total_tokens

print(asyncio.run(fichas()))  # => 40
```

Más detalles del mismo fichero que conviene saber (son de implementación, pueden cambiar):

- Los hilos se crean **bajo demanda** (`WorkerThread`), no al arrancar, y se reutilizan.
- Un hilo que lleva más de `MAX_IDLE_TIME = 10` segundos ocioso se cierra.
- Cada función se ejecuta con una **copia del contexto** (`copy_context()`), así que las `contextvars` que hayas fijado en el bucle (un id de petición, por ejemplo) se ven dentro del hilo.
- Por defecto, la llamada está **protegida frente a cancelación**: si el cliente se desconecta y la tarea se cancela, AnyIO espera a que el hilo termine. Un hilo de Python no se puede interrumpir desde fuera; tu función `def` seguirá corriendo hasta el final aunque ya nadie espere la respuesta.

### Qué pasa cuando se agotan

Las 40 fichas son compartidas por **todo** lo síncrono del proceso: endpoints `def`, dependencias `def`, la validación de respuesta de los endpoints `def`, los manejadores de excepciones síncronos, la lectura de `UploadFile`... Si 40 peticiones están esperando a la vez dentro de funciones `def` (por ejemplo, a una API externa que se ha puesto lenta), la petición 41 no encuentra ficha y **espera en cola**, aunque su endpoint sea trivial.

Vamos a provocarlo con un limitador de 2 fichas para no necesitar 40 peticiones:

```python
import asyncio
import time

import anyio.to_thread
import httpx2
from fastapi import FastAPI

app = FastAPI()

@app.get("/lento")
def lento():
    time.sleep(0.3)  # imagina una API externa que tarda
    return {"ok": True}

@app.get("/ping")
def ping():
    return {"pong": True}

async def latencia_de_ping(fichas):
    anyio.to_thread.current_default_thread_limiter().total_tokens = fichas
    transporte = httpx2.ASGITransport(app=app)
    async with httpx2.AsyncClient(transport=transporte, base_url="http://test") as cliente:
        lentas = [asyncio.create_task(cliente.get("/lento")) for _ in range(2)]
        await asyncio.sleep(0.05)  # deja que las lentas cojan sus fichas
        inicio = time.perf_counter()
        await cliente.get("/ping")
        latencia = time.perf_counter() - inicio
        await asyncio.gather(*lentas)
    return latencia

print(asyncio.run(latencia_de_ping(2)) >= 0.2)  # => True
print(asyncio.run(latencia_de_ping(40)) < 0.1)  # => True
```

Con 2 fichas ocupadas por `/lento`, un `/ping` que no hace nada espera a que se libere una. Con 40, responde al momento. En producción el síntoma es reconocible: la latencia de *todos* los endpoints síncronos sube a la vez cuando una dependencia externa se ralentiza, mientras los `async def` siguen bien.

Si necesitas más hilos (por ejemplo, un driver síncrono con un pool de 50 conexiones), sube el límite en el lifespan (capítulo 14):

```py
from contextlib import asynccontextmanager

import anyio.to_thread
from fastapi import FastAPI

@asynccontextmanager
async def lifespan(app: FastAPI):
    anyio.to_thread.current_default_thread_limiter().total_tokens = 100
    yield

app = FastAPI(lifespan=lifespan)
```

En el lifespan y no al importar el módulo: el limitador está ligado al bucle, y fuera de un bucle `current_default_thread_limiter()` falla. Cada hilo tiene su propia pila de memoria, y con el GIL más hilos no dan más CPU, solo más esperas simultáneas.

## Medir el bloqueo del bucle

Un bucle bloqueado no da errores: solo latencia. Una forma sencilla de verlo es un **latido**: una tarea que pide dormir 10 ms una y otra vez y apunta cuánto se retrasa cada vez. Si el bucle está libre, el retraso es casi cero; si algo lo bloquea, el latido llega tarde exactamente lo que duró el bloqueo.

```python
import asyncio
import time

async def latido(intervalo, retrasos, parar):
    while not parar.is_set():
        antes = time.perf_counter()
        await asyncio.sleep(intervalo)
        retrasos.append(time.perf_counter() - antes - intervalo)

async def peor_retraso(trabajo):
    retrasos, parar = [], asyncio.Event()
    tarea = asyncio.create_task(latido(0.01, retrasos, parar))
    await asyncio.sleep(0.03)
    await trabajo()
    await asyncio.sleep(0.03)
    parar.set()
    await tarea
    return max(retrasos)

async def bloquea():
    time.sleep(0.2)

async def cede():
    await asyncio.sleep(0.2)

async def a_un_hilo():
    await asyncio.to_thread(time.sleep, 0.2)

print(asyncio.run(peor_retraso(bloquea)) >= 0.15)  # => True
print(asyncio.run(peor_retraso(cede)) < 0.05)  # => True
print(asyncio.run(peor_retraso(a_un_hilo)) < 0.05)  # => True
```

En desarrollo, el **modo de depuración** de asyncio (`PYTHONASYNCIODEBUG=1` o `asyncio.run(..., debug=True)`) registra un aviso cuando un paso de una tarea tarda más de `loop.slow_callback_duration` (0,1 s por defecto): así se encuentra el `time.sleep` escondido. En producción, la métrica de *event loop lag* (capítulo 27) se calcula como este latido.

## Librerías síncronas dentro de código async

El caso real casi nunca es un `time.sleep`. Es una de estas cosas, escrita dentro de un `async def`:

- `requests.get(...)`, `urllib`, un SDK de un proveedor que por debajo usa `requests`.
- Un driver de base de datos síncrono: `psycopg2`, `pymysql`, una `Session` síncrona de SQLAlchemy, `sqlite3`.
- Cálculo pesado: hash de contraseñas, generar un PDF, redimensionar imágenes, pandas.
- Leer o escribir un fichero grande con `open()`.

Es muy frecuente en código generado por IA, que escribe `async def` en todos los endpoints "porque FastAPI es async" y luego llama a librerías síncronas dentro. Tienes tres salidas.

**1. Escribir el endpoint con `def`.** Es lo más simple si toda la función es síncrona. FastAPI lo manda al pool.

**2. Mandar solo la parte bloqueante a un hilo**, si el resto del endpoint es async. Con `run_in_threadpool` (o directamente `anyio.to_thread.run_sync`) usas el mismo pool y el mismo límite de 40 que FastAPI:

```python
import asyncio
import threading

from fastapi.concurrency import run_in_threadpool

def informe_sincrono(cliente_id, formato="pdf"):
    # imagina aquí una librería síncrona
    return f"{cliente_id}.{formato}", threading.current_thread().name

async def endpoint():
    nombre, hilo = await run_in_threadpool(informe_sincrono, 42, formato="csv")
    return nombre, hilo != threading.main_thread().name

print(asyncio.run(endpoint()))  # => ('42.csv', True)
```

`asyncio.to_thread` también funciona, pero usa otro pool (el `ThreadPoolExecutor` por defecto del bucle), no el limitador de AnyIO. En FastAPI, `run_in_threadpool` es lo coherente: un único límite que vigilar.

**3. Cambiar a la librería asíncrona**: `httpx.AsyncClient` en lugar de `requests`, `asyncpg` o SQLAlchemy con `AsyncSession` (capítulo 23). Es lo que da más rendimiento con mucha concurrencia, porque no consume hilos.

Envolver la llamada síncrona en una función `async def` propia no arregla nada: sigue ejecutándose en el hilo del bucle.

### El caso del cálculo pesado

Mandar trabajo de CPU a un hilo libera el bucle, pero no lo hace más rápido. Con el GIL (capítulo 20 de *Python por dentro*), solo un hilo ejecuta bytecode de Python a la vez, así que diez peticiones que calculan en Python puro en diez hilos tardan más o menos lo mismo que en fila. Las librerías en C que **sueltan el GIL** mientras calculan (muchas de compresión, criptografía o NumPy) sí aprovechan varios núcleos desde hilos. Para cálculo en Python puro, las opciones son varios procesos (los workers de Uvicorn, capítulo 26, o un `ProcessPoolExecutor`) o una cola de tareas externa (capítulo 22).

## Y con Python sin GIL

Desde Python 3.13 existe una compilación alternativa del intérprete **sin GIL** (*free-threaded*, PEP 703), que se instala aparte y se ejecuta como `python3.13t` o `python3.14t`. En la 3.13 era experimental; en la 3.14 pasó a estar soportada oficialmente (PEP 779), aunque sigue siendo una compilación opcional y la normal sigue teniendo GIL. FastAPI declara soporte para la 3.14t desde la 0.136.

Para un servidor web, la consecuencia es directa: los endpoints `def` que corren en el pool de AnyIO pueden ejecutar Python **en paralelo de verdad**, en varios núcleos, dentro del mismo proceso. Puedes comprobar en qué intérprete estás:

```py
import sys
import sysconfig

print(sysconfig.get_config_var("Py_GIL_DISABLED"))  # 1 en una compilación free-threaded
print(sys._is_gil_enabled())  # False si el GIL está desactivado de verdad
```

Ojo: el límite de 40 hilos sigue ahí, porque lo pone AnyIO, no el GIL. Y el GIL nunca hizo seguro tu código entre hilos (`cuenta += 1` sobre una global ya era una carrera), pero hacía raras algunas carreras; sin GIL aparecen antes. Protege el estado mutable compartido con un `threading.Lock` o, mejor, no lo compartas. Además, algunas extensiones en C aún no están preparadas y, al importarlas, reactivan el GIL con un aviso.

## Resumen

- Uvicorn ejecuta un bucle de eventos por proceso (con `uvloop` si está instalado) y todas las peticiones de ese proceso son tareas del mismo bucle y del mismo hilo.
- Un `async def` se ejecuta en el bucle: cualquier llamada que bloquee sin `await` congela **todas** las peticiones del proceso.
- Un `def` (endpoint, dependencia o manejador) se ejecuta en un hilo del pool con `run_in_threadpool`, que es `anyio.to_thread.run_sync`.
- El limitador por defecto de AnyIO tiene **40 fichas por bucle** (es decir, por worker). Si se agotan, cualquier función síncrona espera en cola, aunque sea trivial.
- Los hilos del pool se crean bajo demanda, copian el contexto de `contextvars` y no se pueden cancelar: la función termina aunque el cliente se haya ido.
- Mide el bloqueo con un latido o con el modo de depuración de asyncio. Busca librerías síncronas dentro de `async def`, sobre todo en código generado por IA.
- Soluciones: `def`, `await run_in_threadpool(...)` para la parte bloqueante, o una librería asíncrona. Para CPU en Python puro, procesos.
- En Python free-threaded, los `def` corren en paralelo de verdad; revisa el estado compartido entre hilos.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Tienes un endpoint <code>async def</code> que llama a <code>requests.get()</code> a una API que tarda 2 s. Con 100 peticiones simultáneas, ¿cuánto tarda la última en responder? ¿Y si lo cambias a <code>def</code>?</summary>

Con `async def`, `requests.get()` bloquea el hilo del bucle 2 s y no cede nunca. Las 100 peticiones se atienden una detrás de otra: la última responde a los **200 s** (si antes no salta un timeout). Y durante ese tiempo, cualquier otro endpoint del mismo worker también está congelado.

Con `def`, cada petición va a un hilo del pool, pero solo hay 40 fichas: tandas de 40, 40 y 20. La última responde a unos **6 s**. Mucho mejor, pero más allá de 40 esperas simultáneas por worker se forma cola.

Con `httpx.AsyncClient` y `await`, las 100 esperan a la vez sin consumir hilos: unos **2 s** para todas.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una función <code>es_bloqueante(corrutina_factory)</code> que devuelva <code>True</code> si la corrutina bloquea el bucle más de 50 ms.</summary>

Reutiliza `peor_retraso` de la sección "Medir el bloqueo del bucle": ya lanza el latido, ejecuta el trabajo y devuelve el peor retraso.

```python
def es_bloqueante(fabrica, umbral=0.05):
    return asyncio.run(peor_retraso(fabrica)) > umbral

async def calcula():
    sum(i * i for i in range(3_000_000))  # CPU en Python puro, sin await

async def espera():
    await asyncio.sleep(0.1)

print(es_bloqueante(espera))  # => False
print(es_bloqueante(lambda: asyncio.to_thread(time.sleep, 0.1)))  # => False
```

Recibe una *fábrica* (algo que, al llamarlo, devuelve la corrutina) para que el trabajo empiece **después** de arrancar el latido. Con `calcula` el resultado depende de tu máquina (en la mayoría tarda bastante más de 50 ms y da `True`), por eso no lo comprobamos con un valor fijo. Es un buen test de regresión: si alguien mete una llamada síncrona en un servicio async, falla.
</details>

<details class="ej" markdown="1">
<summary>3. En producción, cuando la API de un proveedor de pagos se pone lenta, sube la latencia de casi todos tus endpoints, también los que no tienen nada que ver con pagos. Todos los endpoints son <code>def</code> y usan una sesión síncrona de SQLAlchemy. ¿Qué está pasando y cómo lo arreglas?</summary>

Es el agotamiento del pool de hilos. Cada petición de pago ocupa una de las 40 fichas de AnyIO todo lo que tarda el proveedor. Con suficientes pagos, las 40 quedan ocupadas y cualquier otro endpoint o dependencia `def` (como la que abre la sesión de base de datos) espera ficha, aunque lo suyo dure 2 ms.

Soluciones:

- Pon un **timeout** corto a la llamada al proveedor. Sin timeout, una ficha puede quedar ocupada indefinidamente.
- Saca la llamada lenta del pool común: escribe ese endpoint con `async def` y usa un cliente asíncrono (`httpx.AsyncClient`), que espera sin consumir hilos. O, si tiene que ser síncrono, dale su propio `CapacityLimiter` con `anyio.to_thread.run_sync(func, limiter=limitador_pagos)`, para que no pueda acaparar las fichas de los demás.
- Si es necesario, sube el límite global en el lifespan, sabiendo que solo amplía el margen y que debe ser coherente con el tamaño del pool de conexiones de la base de datos.
- Mídelo: una métrica con las fichas ocupadas (`limiter.borrowed_tokens`) te habría avisado antes que los usuarios.
</details>
