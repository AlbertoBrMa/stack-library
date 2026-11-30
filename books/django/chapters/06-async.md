# async en Django

Django nació síncrono: una petición, un hilo, y todo el código (middleware, vista, ORM, plantillas) ejecutándose de arriba abajo en ese hilo. Desde la 3.0 habla ASGI, desde la 3.1 acepta vistas `async def` y desde la 4.1 el ORM tiene métodos `aget`, `acount` y compañía. Pero el núcleo sigue siendo síncrono: el ORM usa drivers bloqueantes, las plantillas se renderizan de forma síncrona y casi todo el middleware de terceros es síncrono. Lo que Django ha construido es un **puente** entre los dos mundos, y lo que necesitas saber es cuándo lo cruzas y cuánto cuesta.

Si vienes de FastAPI ya conoces media historia: allí un endpoint `def` se ejecuta en el pool de hilos de AnyIO y uno `async def` en el bucle de eventos (capítulo 4 de *FastAPI por dentro*). Django añade una pieza que FastAPI no tiene: el modo `thread_sensitive` de `asgiref`, que obliga a que el código síncrono de una petición se ejecute siempre **en el mismo hilo**. Vas a ver por qué hace falta, cómo lo consiguen `sync_to_async`, `async_to_sync` y `CurrentThreadExecutor`, qué cuesta mezclar middleware síncrono con vistas asíncronas y qué es de verdad el ORM async de la 6.1.

## La configuración de los ejemplos

`default` es un fichero SQLite, para que lo vean varios hilos; `memoria`, una base en memoria que servirá para demostrar algo sobre las conexiones:

```python
import asyncio, inspect, logging, sys, threading, time, types
import django
from django.apps import AppConfig
from django.conf import settings

class TiendaConfig(AppConfig):
    name = "tienda"
    label = "tienda"
    path = "."  # la app no tiene paquete en disco

modulo = types.ModuleType("tienda"); modulo.__path__ = []
apps_mod = types.ModuleType("tienda.apps"); apps_mod.TiendaConfig = TiendaConfig
sys.modules["tienda"] = modulo; sys.modules["tienda.apps"] = apps_mod

settings.configure(
    DEBUG=True,
    SECRET_KEY="solo-para-ejemplos",
    ALLOWED_HOSTS=["testserver"],
    INSTALLED_APPS=["django.contrib.contenttypes", "django.contrib.auth", "tienda.apps.TiendaConfig"],
    DATABASES={
        "default": {"ENGINE": "django.db.backends.sqlite3", "NAME": "c06.sqlite3"},
        "memoria": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"},
    },
    ROOT_URLCONF=__name__,
    MIDDLEWARE=[],
)
django.setup()

from asgiref.sync import async_to_sync, sync_to_async
from django.core.exceptions import SynchronousOnlyOperation
from django.db import connections, models, transaction
```

Y dos modelos con una relación, creados en las dos bases:

```python
class Categoria(models.Model):
    nombre = models.CharField(max_length=50)

    class Meta:
        app_label = "tienda"

class Producto(models.Model):
    nombre = models.CharField(max_length=50)
    categoria = models.ForeignKey(Categoria, on_delete=models.CASCADE)
    stock = models.IntegerField(default=0)

    class Meta:
        app_label = "tienda"

for alias in ["default", "memoria"]:
    with connections[alias].schema_editor() as editor:
        editor.create_model(Categoria)
        editor.create_model(Producto)

perifericos = Categoria.objects.create(nombre="periféricos")
Producto.objects.create(nombre="teclado", categoria=perifericos, stock=5)
```

Para saber en qué hilo se ejecuta cada cosa basta una función. `asyncio.run` ejecuta el bucle en el hilo principal, así que, con un bucle en marcha, "hilo principal" equivale a "hilo del bucle":

```python
def en_hilo_principal():
    return threading.current_thread() is threading.main_thread()
```

## Por qué no basta con un pool de hilos

Muchos recursos de Django están **atados a un hilo**. El más importante es la conexión: `django.db.connections` (un `ConnectionHandler`, en `django/db/utils.py`) guarda las conexiones en un `asgiref.local.Local(thread_critical=True)`, que se comporta como un `threading.local`. Cada hilo tiene su conexión, y con ella su transacción, sus *savepoints* y su estado de `atomic`.

Lo ves con la base `memoria`: una base SQLite `:memory:` existe solo en la conexión que la creó. Las tablas se crearon desde el hilo principal; otro hilo abre su propia conexión, y con ella una base vacía:

```python
async def contar_en_memoria():
    try:
        return await Producto.objects.using("memoria").acount()
    except Exception as e:
        return type(e).__name__

print(asyncio.run(contar_en_memoria()))  # => OperationalError
print(Producto.objects.using("memoria").count())  # => 0
```

Desde el hilo principal la tabla existe; desde el hilo donde `acount` ejecuta el SQL, no. Primera pista: los métodos async del ORM **no se ejecutan en el hilo del bucle**.

Con un pool de hilos normal, como el de FastAPI para los endpoints `def`, el `save()` de una línea y el `commit` de la siguiente podrían caer en hilos (y conexiones) distintos, y `transaction.atomic` no protegería nada. Django necesita **todo el código síncrono de una petición en un único hilo**. Eso es `thread_sensitive=True`, el valor por defecto de `sync_to_async`.

## `sync_to_async` por dentro

`sync_to_async(f)` devuelve un `SyncToAsync` (en `asgiref/sync.py`). Su `__call__` elige un *executor*, copia el contexto (`contextvars`, capítulo 21 de *Python por dentro*) y ejecuta la función con `loop.run_in_executor`. Con `thread_sensitive=False`, el *executor* es el que le pases o el del bucle, un pool normal. Con `thread_sensitive=True` (por defecto), prueba en orden:

1. **Si hay un `async_to_sync` más arriba en la pila**, usa su `CurrentThreadExecutor`: el código vuelve al hilo síncrono del que salió (lo ves en la siguiente sección).
2. **Si hay un `ThreadSensitiveContext` activo**, usa el *executor* de ese contexto, un `ThreadPoolExecutor(max_workers=1)` creado bajo demanda. El `ASGIHandler` de Django abre uno por petición.
3. **Si el bucle lo arrancó un `async_to_sync`**, reutiliza su *executor*.
4. **Si no hay nada de lo anterior**, usa `SyncToAsync.single_thread_executor`, un único hilo compartido por todo el proceso.

En todos los casos del modo sensible, el *executor* tiene **un solo hilo**. Compruébalo:

```python
hilos = []

def anotar():
    hilos.append(threading.current_thread())

async def tres_llamadas():
    await sync_to_async(anotar)()
    await sync_to_async(anotar)()
    await sync_to_async(anotar, thread_sensitive=False)()

asyncio.run(tres_llamadas())
print(hilos[0] is hilos[1])  # => True
print(hilos[2] is hilos[0])  # => False
print(any(h is threading.main_thread() for h in hilos))  # => False
```

Las dos sensibles comparten hilo; la otra no; y ninguna ocupa el hilo del bucle. El precio: con un solo hilo, **las llamadas sensibles concurrentes se ejecutan en fila**, aunque uses `asyncio.gather`:

```python
async def tres_esperas(sensible):
    inicio = time.perf_counter()
    await asyncio.gather(*(sync_to_async(time.sleep, thread_sensitive=sensible)(0.2) for _ in range(3)))
    return time.perf_counter() - inicio

print(asyncio.run(tres_esperas(True)) >= 0.6)  # => True
print(asyncio.run(tres_esperas(False)) < 0.5)  # => True
```

Tres esperas de 0,2 s tardan 0,6 s en modo sensible y unos 0,2 s en el otro: dentro de una petición, `asyncio.gather` sobre llamadas al ORM **no paraleliza nada**. Y sin `ThreadSensitiveContext` (opción 4), la fila es **de todo el proceso**; por eso el `ASGIHandler` abre un contexto por petición. `thread_sensitive=False` vale para lo que no toca nada atado a un hilo (un cálculo, una librería de red sin estado global); nunca para el ORM.

## `async_to_sync` y `CurrentThreadExecutor`

El puente contrario sirve para llamar a una función `async` desde código síncrono (un comando, una señal, una vista `def`). `AsyncToSync.__call__` hace esto:

1. Comprueba que en este hilo **no** hay un bucle en marcha. Si lo hay, lanza `RuntimeError`: desde código async, la función se espera con `await`, sin puentes.
2. Crea un `CurrentThreadExecutor` atado al hilo actual y lo guarda en `AsyncToSync.executors.current`, un `Local`.
3. Si este hilo lo creó un `sync_to_async` (lo sabe por un `threading.local`), manda la corrutina al bucle original con `call_soon_threadsafe`. Si no, crea un bucle nuevo en un hilo nuevo, con `asyncio.run`.
4. Mientras tanto, el hilo actual ejecuta `current_executor.run_until_future(...)`: espera trabajos en una cola y los ejecuta hasta que la corrutina termina.

El punto 4 es la clave. Si la corrutina llama a `sync_to_async` en modo sensible, la opción 1 encuentra el `CurrentThreadExecutor` y **mete el trabajo en la cola del hilo original**. El código síncrono vuelve al hilo del que salió:

```python
def vista_sincrona():
    async def parte_async():
        en_otro_hilo = not en_hilo_principal()
        vuelta = await sync_to_async(en_hilo_principal)()
        return en_otro_hilo, vuelta
    return async_to_sync(parte_async)()

print(vista_sincrona())  # => (True, True)
```

La parte async corre en el hilo del bucle nuevo; la síncrona de dentro vuelve al principal y, con él, a su conexión y su transacción. `CurrentThreadExecutor` (en `asgiref/current_thread_executor.py`) es solo una `deque` protegida por un `threading.Condition`, que guarda además el *executor* anterior para soportar puentes anidados. La regla 1 te la encontrarás alguna vez:

```python
async def desde_async():
    try:
        async_to_sync(asyncio.sleep)(0)
    except RuntimeError as e:
        return "just await the async function directly" in str(e)

print(asyncio.run(desde_async()))  # => True
```

### `Local`: el estado que cruza el puente

El estado "de la petición actual" (el URLconf activo del capítulo 4, el idioma activo) no puede vivir en un `threading.local`, porque una petición ASGI salta entre hilos. `asgiref.local.Local` lo guarda en una `ContextVar`, y los dos puentes copian el contexto en cada cruce y lo restauran a la vuelta (`_restore_context`): lo fijado antes de cruzar se ve al otro lado. Con `thread_critical=True`, en cambio, es un `threading.local` de verdad: lo que usan las conexiones, que **no** deben cruzar.

## Vistas async y la cadena de middleware

`BaseHandler.load_middleware` (capítulo 3) recorre `MIDDLEWARE` de dentro afuera, mira `sync_capable` y `async_capable` (por defecto, solo síncrono) y, si el modo no coincide con el del eslabón que envuelve, adapta con `adapt_method_mode`:

```py
if is_async:
    if not method_is_async:
        return sync_to_async(method, thread_sensitive=True)
elif method_is_async:
    return async_to_sync(method)
return method
```

Con `DEBUG=True`, cada adaptación deja un mensaje `DEBUG` en el *logger* `django.request`. Con eso, dos middleware y un servidor ASGI de mentira se ve cada cruce:

```python
from django.core.handlers.asgi import ASGIHandler
from django.http import HttpResponse
from django.test import override_settings
from django.urls import path
from django.utils.decorators import async_only_middleware

traza = []

class MiddlewareSincrono:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        traza.append(("mw sync", en_hilo_principal()))
        return self.get_response(request)

@async_only_middleware
def middleware_asincrono(get_response):
    async def middleware(request):
        traza.append(("mw async", en_hilo_principal()))
        return await get_response(request)
    return middleware

async def vista_async(request):
    traza.append(("vista async", en_hilo_principal()))
    return HttpResponse("ok")

def vista_sync(request):
    traza.append(("vista sync", en_hilo_principal()))
    return HttpResponse("ok")

urlpatterns = [path("a/", vista_async), path("s/", vista_sync)]
```

Para llamar a la aplicación ASGI sin servidor basta un `scope` y dos funciones `receive` y `send` (capítulo 3 de *FastAPI por dentro*). Los ejemplos crean el *handler* con `ASGIHandler()` y no con `get_asgi_application()`, que vuelve a llamar a `django.setup()` y reconfiguraría el *logging*:

```python
async def llamar(app, ruta):
    mensajes = [{"type": "http.request", "body": b"", "more_body": False}]
    enviados = []

    async def receive():
        if mensajes:
            return mensajes.pop()
        await asyncio.Event().wait()

    async def send(mensaje):
        enviados.append(mensaje)

    scope = {
        "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1",
        "method": "GET", "scheme": "http", "path": ruta, "root_path": "",
        "query_string": b"", "headers": [(b"host", b"testserver")],
        "server": ("testserver", 80), "client": ("127.0.0.1", 5000),
    }
    await app(scope, receive, send)
    return enviados[0]["status"]

class Captura(logging.Handler):
    def __init__(self):
        super().__init__()
        self.mensajes = []

    def emit(self, registro):
        self.mensajes.append(registro.getMessage())

captura = Captura()
log = logging.getLogger("django.request")
log.setLevel(logging.DEBUG)
log.addHandler(captura)
log.propagate = False
```

Primero, una cadena con un middleware síncrono por fuera y uno asíncrono por dentro, con la vista async:

```python
with override_settings(MIDDLEWARE=[f"{__name__}.MiddlewareSincrono", f"{__name__}.middleware_asincrono"]):
    app = ASGIHandler()
    print(captura.mensajes)  # => ['Asynchronous handler adapted for middleware __main__.MiddlewareSincrono.']
    print(asyncio.run(llamar(app, "/a/")))  # => 200
print(traza)  # => [('mw sync', False), ('mw async', True), ('vista async', True)]
```

De fuera adentro: como el eslabón externo es síncrono, `load_middleware` envuelve la cadena con un `sync_to_async` final (sin mensaje); `MiddlewareSincrono` se ejecuta **fuera del bucle**; para llamar a su `get_response`, asíncrono, hace falta el `async_to_sync` del mensaje, que devuelve la corrutina **al bucle original**, donde corren el middleware async y la vista. Dos cruces por petición, y el hilo de `MiddlewareSincrono` queda **bloqueado** en `run_until_future` durante toda la vista: es `async`, pero ocupa un hilo entero.

Con una vista síncrona, `_get_response_async` la envuelve con `sync_to_async(..., thread_sensitive=True)`:

```python
traza.clear()
with override_settings(MIDDLEWARE=[f"{__name__}.middleware_asincrono"]):
    asyncio.run(llamar(ASGIHandler(), "/s/"))
print(traza)  # => [('mw async', True), ('vista sync', False)]
```

### Un hilo por petición

¿Qué hilo es "el hilo de la petición"? `ASGIHandler.__call__` envuelve cada petición en `async with ThreadSensitiveContext()`, así que todo el código sensible de una petición comparte un *executor* de un hilo, creado para ella y cerrado al terminar:

```python
hilos_peticion = []

class MiddlewareHilo:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        hilos_peticion.append(threading.current_thread())
        return self.get_response(request)

def vista_hilo(request):
    hilos_peticion.append(threading.current_thread())
    return HttpResponse("ok")

urlpatterns.append(path("h/", vista_hilo))

async def dos_peticiones(app):
    await llamar(app, "/h/")
    await llamar(app, "/h/")

with override_settings(MIDDLEWARE=[f"{__name__}.MiddlewareHilo"]):
    asyncio.run(dos_peticiones(ASGIHandler()))

print(hilos_peticion[0] is hilos_peticion[1])  # => True
print(hilos_peticion[1] is hilos_peticion[2])  # => False
```

Middleware y vista de la primera petición comparten hilo; la segunda tiene otro. Cada petición ve siempre su conexión y no bloquea a las demás, a cambio de crear un hilo por petición que toque código síncrono.

### Cuánto cuesta cruzar

Cada cruce envía un trabajo a otro hilo, despierta al bucle y copia el contexto. En mis pruebas (CPython 3.14, Django 6.1.3, el `llamar` de arriba, media de 300 peticiones a la vista async):

```py
for mw in ([], [asincrono], [sincrono], [sincrono] * 3):
    with override_settings(MIDDLEWARE=mw):
        app = ASGIHandler()
        ...  # 300 peticiones a "/a/" y media en microsegundos
```

```text
sin middleware                 ~470 µs
un middleware async            ~475 µs
un middleware sync             ~600 µs
tres middleware sync seguidos  ~610 µs
```

Las cifras absolutas dependen de la máquina; importan las diferencias. Un middleware síncrono añade unos 130 µs por los dos cruces, y tres seguidos cuestan casi lo mismo que uno, porque solo se adapta en las **fronteras** entre modos. Consecuencias:

- **Con vistas async, todo el middleware debería admitir async.** Los de Django heredan de `MiddlewareMixin`, que declara las dos capacidades y tiene `__acall__`; los de terceros, revísalos. Los síncronos inevitables, juntos.
- **Con WSGI, las vistas async salen caras**: `_get_response` las envuelve con `async_to_sync`, que crea un bucle nuevo en un hilo nuevo **en cada petición**. Async en Django tiene sentido con un servidor ASGI (capítulo 26).

## El ORM async: qué es de verdad

La 6.1 tiene versión `a…` de todos los métodos del QuerySet que ejecutan SQL, de `Model.asave`, `adelete` y `arefresh_from_db`, de los *related managers* (`aadd`, `aset`…) y `async for`. Lo que **no** tiene es un driver asíncrono:

```python
from django.db.models import QuerySet

metodos = [n for n in dir(QuerySet) if n.startswith("a") and inspect.iscoroutinefunction(getattr(QuerySet, n))]
print(len(metodos))  # => 18
print(all("sync_to_async" in inspect.getsource(getattr(QuerySet, n)) for n in metodos))  # => True
print(inspect.getsource(QuerySet.aget).splitlines()[1].strip())  # => return await sync_to_async(self.get)(*args, **kwargs)
```

Los 18 son envoltorios de `sync_to_async`, en modo sensible, sobre su versión síncrona; `__aiter__` hace `sync_to_async(self._fetch_all)`. Por eso el `acount` de antes no veía las tablas de `memoria`. `AsyncSession` de SQLAlchemy con `asyncpg` habla con PostgreSQL sin hilos, con *greenlets* (capítulo 20 de *SQLAlchemy y Pydantic*); Django salta de hilo en cada consulta, y las consultas de una petición van en fila.

### `SynchronousOnlyOperation`: la red de seguridad

Los métodos de `BaseDatabaseWrapper` que tocan la conexión (`connect`, `ensure_connection`, `cursor`…) llevan `@async_unsafe` (en `django/utils/asyncio.py`): si hay un bucle en marcha en el hilo actual, lanzan `SynchronousOnlyOperation`:

```python
async def errores_tipicos():
    resultados = []
    try:
        Producto.objects.get(nombre="teclado")           # ORM síncrono en el bucle
    except SynchronousOnlyOperation:
        resultados.append("get síncrono")
    producto = await Producto.objects.aget(nombre="teclado")
    try:
        producto.categoria                                # FK sin cargar: hace una consulta
    except SynchronousOnlyOperation:
        resultados.append("relación perezosa")
    return resultados

print(asyncio.run(errores_tipicos()))  # => ['get síncrono', 'relación perezosa']
```

El segundo es el que te encontrarás de verdad: una clave foránea sin cargar dispara una consulta (capítulo 10), prohibida en código async. Es el N+1 convertido en excepción. Se carga en la consulta original:

```python
async def con_select_related():
    producto = await Producto.objects.select_related("categoria").aget(nombre="teclado")
    return producto.categoria.nombre

print(asyncio.run(con_select_related()))  # => periféricos
```

La variable de entorno `DJANGO_ALLOW_ASYNC_UNSAFE` desactiva la comprobación, pensando en Jupyter. En un servidor significaría consultas bloqueantes en el hilo del bucle, deteniendo todas las peticiones. No la uses fuera de un cuaderno.

### Transacciones

`transaction.atomic` no tiene versión async en la 6.1: no implementa `async with`, y un `with` en una corrutina choca con `@async_unsafe` al pedir la conexión:

```python
async def atomic_en_async():
    try:
        with transaction.atomic():
            pass
    except SynchronousOnlyOperation:
        return "with: SynchronousOnlyOperation"

print(asyncio.run(atomic_en_async()))  # => with: SynchronousOnlyOperation
```

La solución que propone la documentación: la unidad de trabajo, en **una función síncrona** que cruza entera de una vez:

```python
@sync_to_async
@transaction.atomic
def vender(nombre):
    producto = Producto.objects.select_for_update().get(nombre=nombre)
    producto.stock -= 1
    producto.save(update_fields=["stock"])
    return producto.stock

print(asyncio.run(vender("teclado")))  # => 4
```

Un cruce, una conexión, la transacción completa, y más rápido que varios `await` sueltos. Por lo mismo, `ATOMIC_REQUESTS=True` con una vista async hace que `make_view_atomic` lance `RuntimeError`.

### Conexiones con código async

Como el `ASGIHandler` crea un hilo por petición, cada petición abre su conexión, y las conexiones persistentes (`CONN_MAX_AGE` > 0), pensadas para hilos de larga vida, se acumulan sin reutilizarse. Con async, la documentación recomienda `CONN_MAX_AGE = 0` y un *pool*: el de psycopg 3 (`OPTIONS["pool"]`, desde la 5.1) o PgBouncer (capítulo 12).

## Cuándo compensa async

**Compensa** cuando la vista pasa el tiempo **esperando algo que no es el ORM**: llamadas HTTP a otros servicios, *streaming* largo (SSE), WebSockets (con Django Channels, que este libro no cubre). Ahí sí puedes paralelizar esperas:

```python
async def servicio_externo(nombre, segundos):
    await asyncio.sleep(segundos)                    # en la vida real: await httpx.AsyncClient().get(...)
    return nombre

async def vista_agregadora(request):
    precios, stock, envio = await asyncio.gather(
        servicio_externo("precios", 0.2),
        servicio_externo("stock", 0.2),
        servicio_externo("envío", 0.2),
    )
    return HttpResponse(f"{precios},{stock},{envio}")

urlpatterns.append(path("agregada/", vista_agregadora))

async def medir_agregada():
    inicio = time.perf_counter()
    with override_settings(MIDDLEWARE=[]):
        estado = await llamar(ASGIHandler(), "/agregada/")
    return estado, time.perf_counter() - inicio < 0.5

print(asyncio.run(medir_agregada()))  # => (200, True)
```

Tres esperas de 0,2 s en algo más de 0,2 s; con `requests` serían 0,6 s y un hilo bloqueado.

**No compensa** cuando la vista solo usa la base de datos: cada `await` del ORM es un cruce y las consultas van en fila. Una vista síncrona hace lo mismo con menos saltos.

En código generado por IA, que pone `async def` por defecto, busca **llamadas bloqueantes en corrutinas** (`requests.get`, `time.sleep`, SDK síncronos), que paran todas las peticiones del *worker*; **ORM síncrono "arreglado"** con `DJANGO_ALLOW_ASYNC_UNSAFE`; y **varios `await` del ORM que deberían ser una transacción**. El resto de la API async (`await request.auser()`, `alogin`, `alogout`, `Signal.asend()`) es, por dentro, el mismo puente.

## Resumen

- La conexión, con su transacción, vive en un `Local(thread_critical=True)`: por eso `thread_sensitive=True` lleva todo el código síncrono de un contexto a **un único hilo**, y esas llamadas van en fila, incluso con `gather`.
- El *executor* sensible es el `CurrentThreadExecutor` de un `async_to_sync` superior, el del `ThreadSensitiveContext` (uno por petición en el `ASGIHandler`) o un hilo global.
- `async_to_sync` atiende su `CurrentThreadExecutor` mientras espera: el código síncrono anidado vuelve a su hilo. Desde un bucle en marcha lanza `RuntimeError`.
- `adapt_method_mode` adapta en cada frontera de modos: un middleware síncrono ante una vista async son dos cruces y un hilo bloqueado; con WSGI, cada vista async crea un bucle.
- El ORM async son envoltorios de `sync_to_async`; `@async_unsafe` lanza `SynchronousOnlyOperation` con el ORM síncrono o una relación sin cargar. Las transacciones, en una función síncrona cruzada una vez.
- Async compensa para solapar esperas externas, no para vistas que solo usan el ORM.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una vista síncrona se sirve con ASGI y llama a <code>async_to_sync(enviar_metricas)()</code>, que hace <code>await sync_to_async(guardar)()</code>. ¿En qué hilo se ejecuta <code>guardar</code>? ¿Ve la transacción abierta por la vista?</summary>

Solución: la vista corre en el hilo de la petición (el del `ThreadSensitiveContext`). `async_to_sync` crea un `CurrentThreadExecutor` para ese hilo, manda la corrutina al bucle principal y se queda atendiendo su cola. `sync_to_async(guardar)`, sensible, encuentra ese *executor* y encola `guardar` en el hilo de la petición. Mismo hilo, misma conexión: **sí ve la transacción**, y un *rollback* de la vista también deshace lo suyo. Con `thread_sensitive=False` iría a otro hilo y otra conexión, y sus escrituras se confirmarían aunque la vista fallase.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una vista async que consulte dos servicios en paralelo y después reserve stock en una transacción, con un único cruce al código síncrono</summary>

```python
@sync_to_async
@transaction.atomic
def reservar(nombre, unidades):
    producto = Producto.objects.select_for_update().get(nombre=nombre)
    if producto.stock < unidades:
        return None
    producto.stock -= unidades
    producto.save(update_fields=["stock"])
    return producto.stock

async def vista_reserva(request):
    disponible, cliente_ok = await asyncio.gather(
        servicio_externo(True, 0.1),
        servicio_externo(True, 0.1),
    )
    if not (disponible and cliente_ok):
        return HttpResponse("rechazada", status=409)
    restante = await reservar("teclado", 2)
    if restante is None:
        return HttpResponse("sin stock", status=409)
    return HttpResponse(f"quedan {restante}")

urlpatterns.append(path("reserva/", vista_reserva))
from django.test import AsyncClient

async def probar_reserva():
    with override_settings(MIDDLEWARE=[]):
        respuesta = await AsyncClient().get("/reserva/")
    return respuesta.status_code, respuesta.content

print(asyncio.run(probar_reserva()))  # => (200, b'quedan 2')
```

Detalles: las esperas externas van con `gather`, en el bucle, donde sí hay paralelismo; toda la base de datos está en `reservar` (un cruce, una transacción; `select_for_update` bloquea la fila en PostgreSQL, en SQLite no hace nada, capítulo 11). El orden de los decoradores importa: al revés, `atomic` envolvería una corrutina y no protegería nada. `AsyncClient` no abre `ThreadSensitiveContext`, así que su código síncrono va al hilo global de `asgiref`, lo que en un test da igual.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: tras pasar a ASGI y convertir las vistas en <code>async def</code>, la latencia media empeora y, de vez en cuando, todo el servicio se congela unos segundos. Revisa esta vista</summary>

```py
class AuditoriaMiddleware:                      # de una librería interna, solo síncrono
    def __init__(self, get_response):
        self.get_response = get_response
    def __call__(self, request):
        registrar(request)                       # escribe en la base de datos
        return self.get_response(request)

async def pedido(request, pk):
    p = await Pedido.objects.aget(pk=pk)
    cliente = p.cliente.nombre
    tarifa = requests.get(f"https://tarifas.interno/{p.zona}").json()
    lineas = [l async for l in p.lineas.all()]
    return JsonResponse({...})
```

Solución: cuatro problemas que explican los dos síntomas.

- **`requests.get` en una corrutina** bloquea el bucle: si tarifas tarda, **todas** las peticiones del *worker* esperan. Es la congelación. Usa `httpx.AsyncClient` o `sync_to_async(requests.get, thread_sensitive=False)`.
- **`p.cliente.nombre`** sin cargar lanza `SynchronousOnlyOperation`; si "funciona", alguien activó `DJANGO_ALLOW_ASYNC_UNSAFE` y esa consulta también bloquea el bucle. Va con `select_related("cliente")`.
- **El middleware síncrono** añade dos cruces y un hilo bloqueado por petición: es la latencia. Hazlo compatible con async (`MiddlewareMixin` o `sync_and_async_middleware`).
- **Solo hay ORM y una llamada HTTP**: nada que solapar. Una vista síncrona con `select_related`, `prefetch_related("lineas")` y un *timeout* sería igual de rápida y más simple. `async def` no acelera nada por sí solo.
</details>
