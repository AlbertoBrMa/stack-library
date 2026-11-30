# Del servidor a la vista

Entre que gunicorn o uvicorn reciben una petición y tu vista empieza a ejecutarse, Django convierte lo que le da el servidor en un `HttpRequest`, lo pasa por una cadena de middleware construida al arrancar, resuelve la URL, llama a la vista y deshace el camino con la respuesta. Casi todo lo raro que pasa en esa franja se explica con unas pocas funciones: por qué tu middleware no ve la excepción de la vista, por qué `request.POST` llega vacío con un JSON, por qué leer `request.body` en un middleware rompe una subida de ficheros o por qué una vista `async` detrás de middleware síncrono va más lenta.

En este capítulo recorres esa franja por dentro: `WSGIHandler` y `ASGIHandler`, la cadena de middleware de `BaseHandler.load_middleware`, la mezcla de capas síncronas y asíncronas, la pereza de `HttpRequest` y las dos familias de respuesta. Lo compararás con lo que ya sabes de ASGI y Starlette (capítulos 3 y 5 de *FastAPI por dentro*).

## WSGI: una función y un diccionario

Arrancamos Django en el script como siempre, esta vez sin app propia, porque aquí no hacen falta modelos:

```python
import django
from django.conf import settings

settings.configure(
    DEBUG=True,
    SECRET_KEY="solo-para-ejemplos",
    ALLOWED_HOSTS=["testserver"],
    INSTALLED_APPS=["django.contrib.contenttypes", "django.contrib.auth"],
    DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}},
    ROOT_URLCONF=__name__,
    MIDDLEWARE=[],
)
django.setup()

from django.http import Http404, HttpResponse, StreamingHttpResponse
from django.urls import path

def hola(request):
    return HttpResponse(f"hola, {request.GET.get('nombre', 'desconocido')}")

def falla(request):
    raise ValueError("algo se ha roto")

def no_existe(request):
    raise Http404("no está")

def flujo(request):
    def trozos():
        eventos.append("genera 1")
        yield "uno,"
        eventos.append("genera 2")
        yield "dos"
    return StreamingHttpResponse(trozos(), content_type="text/plain")

urlpatterns = [path("hola/", hola), path("falla/", falla), path("no/", no_existe), path("flujo/", flujo)]
eventos = []
```

WSGI (PEP 3333) es el contrato síncrono que Django usa desde siempre: el servidor llama a la aplicación con un diccionario `environ` (variables CGI más claves `wsgi.*`, como `wsgi.input`, el cuerpo) y una función `start_response(estado, cabeceras)`; la aplicación devuelve un iterable de `bytes`. ASGI cambia esa llamada única por mensajes asíncronos (capítulo 3 de *FastAPI por dentro*). Podemos hacer de servidor nosotros mismos:

```python
from wsgiref.util import setup_testing_defaults
from django.core.signals import request_finished
from django.core.wsgi import get_wsgi_application

request_finished.connect(lambda **kw: eventos.append("request_finished"), weak=False)

aplicacion = get_wsgi_application()
print(type(aplicacion).__name__)  # => WSGIHandler

def peticion(ruta, consulta=""):
    environ = {"PATH_INFO": ruta, "QUERY_STRING": consulta, "HTTP_HOST": "testserver"}
    setup_testing_defaults(environ)   # completa REQUEST_METHOD, wsgi.input, etc.
    capturado = {}
    def start_response(estado, cabeceras):
        capturado["estado"], capturado["cabeceras"] = estado, cabeceras
    cuerpo = aplicacion(environ, start_response)
    return capturado, cuerpo

capturado, cuerpo = peticion("/hola/", "nombre=Ana")
print(capturado["estado"], capturado["cabeceras"])  # => 200 OK [('Content-Type', 'text/html; charset=utf-8')]
print(b"".join(cuerpo), eventos)  # => b'hola, Ana' []
cuerpo.close()
print(eventos)  # => ['request_finished']
```

Dos detalles que sorprenden la primera vez:

- **Django no añade `Content-Length`.** Lo pone `CommonMiddleware` si está instalado; si no, decide el servidor.
- **`request_finished` se emite al cerrar la respuesta, no al devolverla.** WSGI obliga al servidor a llamar a `close()` al terminar de enviar, y `HttpResponseBase.close()` ejecuta los `_resource_closers` (ficheros, `request.close`) y envía la señal, de la que cuelga el cierre de las conexiones a la base de datos (capítulo 12).

## `WSGIHandler.__call__` paso a paso

`WSGIHandler`, en `django/core/handlers/wsgi.py`, es corto. Su `__init__` llama a `self.load_middleware()`: la cadena de middleware se construye **una vez**, al crear la aplicación. Su `__call__` hace esto:

1. `set_script_prefix(...)`: guarda el prefijo de la URL para que `reverse()` funcione si el sitio está en una subcarpeta (capítulo 4).
2. `request_started.send(...)`: la señal de inicio, que escucha `close_old_connections` (capítulo 12).
3. `WSGIRequest(environ)`: copia ruta y método, analiza el `Content-Type` y envuelve `wsgi.input` en un `LimitedStream` que no deja leer más allá de `CONTENT_LENGTH`. No lee el cuerpo.
4. `self.get_response(request)`: fija la URLconf, llama a `self._middleware_chain(request)`, registra `request.close` para el cierre y, si el estado es 400 o más, lo anota en el *logger* `django.request`.
5. `start_response(...)`, con las cookies convertidas en cabeceras `Set-Cookie`, y devuelve la respuesta. Un `FileResponse` se entrega a `wsgi.file_wrapper` si el servidor lo ofrece, para enviarlo sin pasar por Python.

## La cadena de middleware

Un middleware de Django es una **fábrica**: se llama una vez con `get_response` (lo siguiente de la cadena) y devuelve algo que se llama en cada petición con `request`. Puede ser una función que devuelve otra o una clase con `__init__(get_response)` y `__call__(request)`. La cadena la construye `BaseHandler.load_middleware()`, en `django/core/handlers/base.py`, de dentro hacia fuera:

```py
# Simplificado de BaseHandler.load_middleware()
handler = convert_exception_to_response(self._get_response)   # el centro: resolver URL y llamar a la vista
for ruta in reversed(settings.MIDDLEWARE):
    fabrica = import_string(ruta)
    instancia = fabrica(handler)                  # cada capa recibe la siguiente
    handler = convert_exception_to_response(instancia)
self._middleware_chain = handler
```

Recorre `MIDDLEWARE` **al revés**, así que el primero de la lista queda como capa exterior: la misma cebolla que en Starlette (capítulo 18 de *FastAPI por dentro*). Veámoslo con dos capas que dejan traza, y fíjate en cuándo se llama a cada fábrica:

```python
from django.test import Client, override_settings

traza, fabricas = [], []

def capa(nombre):
    def fabrica(get_response):
        fabricas.append(nombre)
        def middleware(request):
            traza.append(f"{nombre} >")
            try:
                respuesta = get_response(request)
            except Exception as e:
                traza.append(f"{nombre} ve {type(e).__name__}")
                raise
            traza.append(f"{nombre} < {respuesta.status_code}")
            return respuesta
        return middleware
    return fabrica

exterior, interior = capa("exterior"), capa("interior")

with override_settings(MIDDLEWARE=["__main__.exterior", "__main__.interior"]):
    cliente = Client(raise_request_exception=False)
    print(fabricas)  # => []
    cliente.get("/hola/")
    cliente.get("/hola/")
    print(fabricas)  # => ['interior', 'exterior']
    print(traza[:4])  # => ['exterior >', 'interior >', 'interior < 200', 'exterior < 200']
```

Las fábricas se llaman **una sola vez**, en orden inverso, en la primera petición del `Client` (su `ClientHandler` carga el middleware de forma perezosa; un servidor real lo hace al arrancar). El código de la fábrica es, por tanto, el sitio para la configuración que no cambia entre peticiones. Y si la fábrica decide que el middleware no hace falta, puede lanzar `MiddlewareNotUsed` para que `load_middleware` lo salte.

## Las excepciones no cruzan las capas

Mira ahora qué ve el middleware cuando la vista falla:

```python
traza.clear()
with override_settings(MIDDLEWARE=["__main__.exterior", "__main__.interior"]):
    print(cliente.get("/falla/").status_code, traza)  # => 500 ['exterior >', 'interior >', 'interior < 500', 'exterior < 500']
    traza.clear()
    print(cliente.get("/no/").status_code, traza)  # => 404 ['exterior >', 'interior >', 'interior < 404', 'exterior < 404']
```

El `except` de nuestras capas no se ejecuta nunca. `load_middleware` pone `convert_exception_to_response` (en `django/core/handlers/exception.py`) **alrededor de cada capa** y del centro: captura cualquier `Exception` y la convierte en respuesta con `response_for_exception`, según el tipo:

- `Http404` → 404; `PermissionDenied` → 403.
- `BadRequest`, `MultiPartParserError` y `SuspiciousOperation` (que incluye `DisallowedHost` y `RequestDataTooBig`) → 400, registradas en el *logger* `django.security.<Clase>`.
- Cualquier otra → señal `got_request_exception` y un 500: la página técnica con `DEBUG=True` o la vista `handler500` sin él.

Cada capa recibe **una respuesta, nunca una excepción**. En Starlette, en cambio, las excepciones que no son `HTTPException` suben por tu middleware hasta `ServerErrorMiddleware` (capítulo 17 de *FastAPI por dentro*). En Django, para reaccionar a errores, mira el `status_code`, conéctate a `got_request_exception` o usa los **ganchos** de middleware, métodos opcionales que `load_middleware` recoge en listas aparte:

- `process_view(request, vista, args, kwargs)`: tras resolver la URL y antes de la vista, en el orden de `MIDDLEWARE`. Si devuelve una respuesta, la vista no se ejecuta. `CsrfViewMiddleware` lo usa para saber si la vista está marcada con `csrf_exempt`.
- `process_exception(request, excepcion)`: si la vista lanza, en orden **inverso**. La primera respuesta gana; si no hay ninguna, la excepción sigue hasta `convert_exception_to_response`.
- `process_template_response(request, respuesta)`: para respuestas con `render()` diferido (capítulo 15).

```python
class Ganchos:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, vista, args, kwargs):
        traza.append(f"process_view: {vista.__name__}")

    def process_exception(self, request, excepcion):
        traza.append(f"process_exception: {excepcion}")
        return HttpResponse("mantenimiento", status=503)

traza.clear()
with override_settings(MIDDLEWARE=["__main__.Ganchos"]):
    r = Client().get("/falla/")
print(r.status_code, traza)  # => 503 ['process_view: falla', 'process_exception: algo se ha roto']
```

Estos ganchos se ejecutan dentro de `_get_response`, el centro de la cebolla: `process_exception` solo ve excepciones **de la vista** (y del renderizado), no las de otro middleware.

## Síncrono y asíncrono en la misma cadena

Cada fábrica declara lo que admite con `sync_capable` (por defecto `True`) y `async_capable` (por defecto `False`): una función como nuestra `capa` es solo síncrona. `load_middleware(is_async=...)` recibe el modo del *handler* (`False` para WSGI, `True` para ASGI), elige el centro (`_get_response` o `_get_response_async`) y, para cada capa, decide su modo (síncrono si el siguiente eslabón lo es y la capa lo admite; si no, asíncrono). Si el siguiente eslabón no casa, lo **adapta** con `adapt_method_mode`, envolviéndolo con `async_to_sync` o `sync_to_async(..., thread_sensitive=True)` de `asgiref`.

Cada adaptación es un cambio de contexto por petición, y con `DEBUG=True` Django la anota en el *logger* `django.request`. Lo vemos llamando directamente a `ASGIHandler`, con nuestras propias `receive` y `send`:

```python
import asyncio, logging
from django.core.handlers.asgi import ASGIHandler

class Recolector(logging.Handler):
    def __init__(self):
        super().__init__()
        self.mensajes = []
    def emit(self, registro):
        self.mensajes.append(registro.getMessage())

recolector = Recolector()
registro = logging.getLogger("django.request")
registro.addHandler(recolector)
registro.setLevel(logging.DEBUG)

async def llamar_asgi(handler, ruta, consulta=b""):
    pendientes = [{"type": "http.request", "body": b"", "more_body": False}]
    enviados = []
    async def receive():
        if pendientes:
            return pendientes.pop(0)
        await asyncio.Event().wait()      # nunca llega una desconexión
    async def send(mensaje):
        enviados.append(mensaje)
    scope = {"type": "http", "method": "GET", "path": ruta, "query_string": consulta,
             "headers": [(b"host", b"testserver")]}
    await handler(scope, receive, send)
    return enviados

with override_settings(MIDDLEWARE=["__main__.exterior"]):
    asgi = ASGIHandler()
print(recolector.mensajes)  # => ['Asynchronous handler adapted for middleware __main__.exterior.']
print(type(asgi._middleware_chain).__name__)  # => SyncToAsync

mensajes = asyncio.run(llamar_asgi(asgi, "/hola/", b"nombre=Eva"))
print([m["type"] for m in mensajes])  # => ['http.response.start', 'http.response.body']
print(mensajes[0]["status"], mensajes[1]["body"])  # => 200 b'hola, Eva'
```

Un único middleware síncrono bajo ASGI provoca **dos** saltos: el centro asíncrono se adapta a síncrono para nuestra capa (el mensaje) y la cadena, ya síncrona, se adapta otra vez a asíncrona para el *handler* (de ahí el `SyncToAsync`). El capítulo 6 mide cuánto cuesta.

La salida es middleware que admita los dos modos. Heredar de `MiddlewareMixin` (`django.utils.deprecation`) lo da hecho: si recibe un `get_response` asíncrono, se marca como corrutina y usa su `__acall__`. Con funciones, el patrón es este:

```python
from asgiref.sync import iscoroutinefunction
from django.utils.decorators import sync_and_async_middleware

@sync_and_async_middleware
def doble(get_response):
    if iscoroutinefunction(get_response):
        async def middleware(request):
            respuesta = await get_response(request)
            respuesta["X-Modo"] = "async"
            return respuesta
    else:
        def middleware(request):
            respuesta = get_response(request)
            respuesta["X-Modo"] = "sync"
            return respuesta
    return middleware

recolector.mensajes.clear()
with override_settings(MIDDLEWARE=["__main__.doble"]):
    asgi = ASGIHandler()
    print(Client().get("/hola/")["X-Modo"])  # => sync
mensajes = asyncio.run(llamar_asgi(asgi, "/hola/"))
print(dict(mensajes[0]["headers"])[b"X-Modo"], recolector.mensajes)  # => b'async' []
```

`sync_and_async_middleware` solo pone las dos capacidades a `True`; la fábrica elige la versión según `get_response`, y el recolector queda vacío.

## `ASGIHandler`: lo que cambia

`ASGIHandler`, en `django/core/handlers/asgi.py`, hace lo mismo con mensajes ASGI, con diferencias que conviene conocer:

- **Solo atiende `http`.** Un `scope` `websocket` da `ValueError` (para eso está Channels, un proyecto aparte), y tampoco gestiona `lifespan`, a diferencia de Starlette (capítulo 14 de *FastAPI por dentro*).
- **Lee el cuerpo entero antes de la vista**, en un `SpooledTemporaryFile` que pasa a disco al superar `FILE_UPLOAD_MAX_MEMORY_SIZE`. No hay equivalente a `request.stream()` de Starlette.
- **Vigila la desconexión** con una tarea de un `asyncio.TaskGroup`; si llega `http.disconnect`, lanza `RequestAborted` y cancela el trabajo pendiente.
- **Todo corre en un `ThreadSensitiveContext`** de `asgiref`: el código síncrono de una petición usa siempre el mismo hilo (capítulo 6).
- **Descarta las cabeceras con guion bajo** (`X_User`): en `META`, `X-User` y `X_User` serían ambas `HTTP_X_USER`, y un atacante podría suplantar una cabecera que el proxy sí filtró.

## `HttpRequest`: perezoso a propósito

La petición que llega a la vista no ha leído el cuerpo. `HttpRequest` (en `django/http/request.py`) calcula cada cosa al pedirla: `GET` a partir de `QUERY_STRING`, `body` leyendo el *stream* entero, `POST` y `FILES` con `_load_post_and_files()`, y también `COOKIES` y `headers`. Las reglas de `_load_post_and_files()` explican muchos «¿por qué está vacío?». Las vemos con `RequestFactory`, que construye objetos `WSGIRequest` sin pasar por el *handler* (capítulo 25):

```python
import json
from django.test import RequestFactory

rf = RequestFactory()

r = rf.post("/x/", {"nombre": "Ana", "tags": ["a", "b"]})
print(r.content_type, hasattr(r, "_post"))  # => multipart/form-data False
print(r.POST["tags"], r.POST.getlist("tags"))  # => b ['a', 'b']

r = rf.put("/x/", "nombre=Ana", content_type="application/x-www-form-urlencoded")
print(r.POST, r.body)  # => <QueryDict: {}> b'nombre=Ana'

r = rf.post("/x/", json.dumps({"a": 1}), content_type="application/json")
print(r.POST, json.loads(r.body))  # => <QueryDict: {}> {'a': 1}
```

- **Solo se analiza con el método `POST`.** Con `PUT` o `PATCH`, `request.POST` está vacío aunque el cuerpo sea un formulario: para Django, `POST` significa «formulario HTML».
- **Solo con `multipart/form-data` y `application/x-www-form-urlencoded`.** Un JSON lo lees tú de `request.body`. FastAPI mira tu firma para saber qué parsear; por eso DRF y Ninja traen sus propios *parsers* (capítulos 20 y 21).
- `QueryDict` es un `MultiValueDict`: `["tags"]` da el **último** valor y `getlist()` todos. Y es inmutable; para modificarlo, `.copy()`.

Lo más delicado es el orden entre `body` y `POST`. Con `multipart/form-data`, si nadie ha leído `body`, el analizador consume el *stream* trozo a trozo, sin cargarlo en memoria. Pero un *stream* solo se lee una vez:

```python
from django.core.files.uploadedfile import SimpleUploadedFile

r = rf.post("/x/", {"titulo": "t", "fichero": SimpleUploadedFile("notas.txt", b"hola mundo")})
print(type(r.FILES["fichero"]).__name__, r.FILES["fichero"].read())  # => InMemoryUploadedFile b'hola mundo'
try:
    r.body
except Exception as e:
    print(type(e).__name__, e)  # => RawPostDataException You cannot access body after reading from request's data stream
```

Al revés sí funciona: si lees `body` primero, `POST` se analiza desde esa copia. Pero el cuerpo entero pasa a memoria, y `body` lo limita: por encima de `DATA_UPLOAD_MAX_MEMORY_SIZE` (2,5 MB por defecto) lanza `RequestDataTooBig`, que acaba en 400.

Los ficheros los gestionan los ***upload handlers*** de `FILE_UPLOAD_HANDLERS`: `MemoryFileUploadHandler` guarda en memoria los de hasta `FILE_UPLOAD_MAX_MEMORY_SIZE` (también 2,5 MB) y `TemporaryFileUploadHandler` escribe los demás en un temporal en disco:

```python
with override_settings(FILE_UPLOAD_MAX_MEMORY_SIZE=10):
    r = rf.post("/x/", {"fichero": SimpleUploadedFile("grande.bin", b"x" * 100)})
    subido = r.FILES["fichero"]
    print(type(subido).__name__, subido.size)  # => TemporaryUploadedFile 100
```

Puedes cambiar los *handlers* de una petición (`request.upload_handlers = [...]`), por ejemplo para medir el progreso, pero solo antes de que alguien toque `POST` o `FILES`; como `CsrfViewMiddleware` lee `request.POST`, esas vistas necesitan `csrf_exempt` y `csrf_protect` juntos.

## `HttpResponse` y `StreamingHttpResponse`

La respuesta es el otro extremo, y Django tiene dos familias que heredan de `HttpResponseBase` (en `django/http/response.py`):

```python
from decimal import Decimal
from django.http import JsonResponse

r = HttpResponse("hola", content_type="text/plain")
r["X-Version"] = "1"
print(r["content-type"], r.content, r.text)  # => text/plain b'hola' hola
print(JsonResponse({"precio": Decimal("9.90")}).content)  # => b'{"precio": "9.90"}'
try:
    JsonResponse([1, 2])
except TypeError as e:
    print(str(e)[:37])  # => In order to allow non-dict objects to
```

`HttpResponse` guarda el cuerpo en memoria como lista de `bytes` y las cabeceras en un diccionario sin distinción de mayúsculas. `JsonResponse` usa `DjangoJSONEncoder` (convierte `Decimal`, fechas y `UUID`) y, por un ataque de navegadores antiguos, solo acepta diccionarios salvo que pases `safe=False`.

`StreamingHttpResponse` recibe un iterador y no tiene `content`: el cuerpo no existe hasta que alguien lo recorre. Con nuestra `aplicacion` WSGI se ve cuándo:

```python
eventos.clear()
capturado, cuerpo = peticion("/flujo/")
print(capturado["estado"], eventos)  # => 200 OK []
trozos = iter(cuerpo)                 # lo que hace el servidor
print(next(trozos), eventos)  # => b'uno,' ['genera 1']
print(next(trozos), eventos)  # => b'dos' ['genera 1', 'genera 2']
cuerpo.close()
print(eventos)  # => ['genera 1', 'genera 2', 'request_finished']
try:
    cuerpo.content
except AttributeError as e:
    print(str(e)[:52])  # => This StreamingHttpResponse instance has no `content`
```

El generador se ejecuta mientras el servidor envía, cuando la vista y el middleware ya han terminado. Consecuencias:

- **Un middleware que lee `response.content` rompe** con una respuesta en *streaming*; los de Django miran antes `response.streaming`.
- **Lo que use el generador tiene que seguir vivo.** Una transacción de la vista ya se cerró; la conexión sigue abierta hasta `request_finished`, tras el último trozo.
- **El iterador debe casar con el servidor**: síncrono bajo WSGI, asíncrono bajo ASGI. Si no, Django avisa con un `Warning` y lo consume entero en memoria, lo que anula el *streaming*.

`FileResponse` es la variante para ficheros: pone `Content-Length`, `Content-Type` y `Content-Disposition` y aprovecha `wsgi.file_wrapper`. Django no trae una clase para SSE como FastAPI (capítulo 20 de *FastAPI por dentro*): se hace con un generador asíncrono bajo ASGI.

## Resumen

- `get_wsgi_application()` devuelve un `WSGIHandler`, una aplicación WSGI normal. `request_started` se emite al empezar y `request_finished` **al cerrar la respuesta**.
- La cadena de middleware se construye una vez, al crear el *handler*, recorriendo `MIDDLEWARE` al revés: el primero de la lista es la capa exterior. Las fábricas se llaman una sola vez.
- `convert_exception_to_response` envuelve cada capa: las excepciones se convierten en respuestas (404, 403, 400 o 500) antes de llegar a la capa siguiente. Para reaccionar a errores: `process_exception`, `got_request_exception` o el estado.
- Cada capa declara `sync_capable`/`async_capable`; donde no casan, Django adapta con `asgiref`, con un cambio de contexto por petición. `MiddlewareMixin` o `@sync_and_async_middleware` evitan los saltos.
- `ASGIHandler` lee el cuerpo entero antes de la vista, vigila la desconexión, no atiende WebSockets ni `lifespan` y descarta cabeceras con guion bajo.
- `request.POST` solo se rellena con el método `POST` y con formularios (`multipart` o `urlencoded`). Un JSON se lee de `request.body`.
- Leer `POST` en un `multipart` consume el *stream* (después, `body` lanza `RawPostDataException`); `body` está limitado por `DATA_UPLOAD_MAX_MEMORY_SIZE`. Los ficheros grandes van a disco según los *upload handlers*.
- `StreamingHttpResponse` genera el cuerpo mientras se envía, después de la vista y del middleware; no tiene `content`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero escribe un middleware con <code>try/except Exception</code> alrededor de <code>get_response</code> para avisar a su sistema de alertas, pero el <code>except</code> nunca se ejecuta. Explica por qué y muestra dos formas de enterarse de la excepción.</summary>

Porque `load_middleware` envuelve con `convert_exception_to_response` tanto el centro de la cadena como cada middleware: cuando la excepción de la vista llega a la capa de tu compañero, ya se ha convertido en un `HttpResponse` con estado 500. Su `get_response(request)` devuelve una respuesta; no lanza nada.

Las dos formas idiomáticas son la señal y el gancho. `got_request_exception` se emite en `response_for_exception` para cualquier error que acabe en 500, con la petición como argumento; la excepción es la que se está manejando, así que se obtiene con `sys.exc_info()`. `process_exception` recibe la excepción directamente, pero solo las de la vista:

```python
import sys
from django.core.signals import got_request_exception

alertas = []

def avisar(sender, request, **kwargs):
    alertas.append(("señal", request.path, type(sys.exc_info()[1]).__name__))

got_request_exception.connect(avisar)

class Alertas:
    def __init__(self, get_response):
        self.get_response = get_response
    def __call__(self, request):
        return self.get_response(request)
    def process_exception(self, request, excepcion):
        alertas.append(("gancho", request.path, type(excepcion).__name__))
        return None        # no la maneja: que siga su camino

with override_settings(MIDDLEWARE=["__main__.Alertas"]):
    print(Client(raise_request_exception=False).get("/falla/").status_code)  # => 500
print(alertas)  # => [('gancho', '/falla/', 'ValueError'), ('señal', '/falla/', 'ValueError')]
```

El gancho va primero porque actúa dentro de `_get_response`, al capturar la excepción de la vista; la señal, después, al convertirla en 500. En la práctica, el *logger* `django.request` ya registra cada 500 con su traza, y herramientas como Sentry se enganchan a ese *logging* o a la señal.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un middleware <code>cronometro</code> que añada la cabecera <code>X-Tiempo-ms</code> con lo que tardó la petición, que funcione sin adaptaciones tanto bajo WSGI como bajo ASGI. Compruébalo con <code>Client</code> y con <code>ASGIHandler</code>.</summary>

Con `@sync_and_async_middleware` y dos versiones del interior. `time.perf_counter()` es el reloj adecuado para medir intervalos (monotónico y de alta resolución). Como el tiempo varía entre ejecuciones, comprobamos que la cabecera exista y sea un número, no su valor:

```python
import time

@sync_and_async_middleware
def cronometro(get_response):
    def cabecera(respuesta, inicio):
        respuesta["X-Tiempo-ms"] = f"{(time.perf_counter() - inicio) * 1000:.1f}"
        return respuesta

    if iscoroutinefunction(get_response):
        async def middleware(request):
            inicio = time.perf_counter()
            return cabecera(await get_response(request), inicio)
    else:
        def middleware(request):
            inicio = time.perf_counter()
            return cabecera(get_response(request), inicio)
    return middleware

recolector.mensajes.clear()
with override_settings(MIDDLEWARE=["__main__.cronometro"]):
    print(float(Client().get("/hola/")["X-Tiempo-ms"]) >= 0)  # => True
    asgi = ASGIHandler()
cabeceras = dict(asyncio.run(llamar_asgi(asgi, "/hola/"))[0]["headers"])
print(float(cabeceras[b"X-Tiempo-ms"]) >= 0, recolector.mensajes)  # => True []
```

Detalles que merece la pena mirar:

- La lógica común (`cabecera`) es una función normal; solo cambia la llamada a `get_response`. Así no duplicas código, el mayor riesgo de los middlewares duales.
- El recolector vacío confirma que no hubo adaptaciones bajo ASGI.
- Con *streaming*, mide hasta que la vista devuelve la respuesta, no hasta el fin del envío; para eso, el servidor o `request_finished`.
</details>

<details class="ej" markdown="1">
<summary>3. Un asistente de IA añade al proyecto un middleware de auditoría que guarda <code>request.body</code> de cada petición <code>POST</code>. Desde entonces, la subida de documentos de 5 MB responde con un 400. Explica la cadena de causas y propón una solución.</summary>

Sin el middleware, una subida `multipart/form-data` no pasa por `body`: el analizador lee el *stream* por trozos, los *upload handlers* van escribiendo el fichero en disco, y `DATA_UPLOAD_MAX_MEMORY_SIZE` solo se aplica a los campos que no son ficheros. Al leer `request.body`, el middleware obliga a cargar el cuerpo **entero** en memoria, y `body` comprueba antes su tamaño contra `DATA_UPLOAD_MAX_MEMORY_SIZE` (2,5 MB): lanza `RequestDataTooBig`, una `SuspiciousOperation`, que `convert_exception_to_response` convierte en 400.

Reproducido a escala, con un límite de 50 bytes y un fichero de 100:

```python
@sync_and_async_middleware
def auditoria(get_response):
    def middleware(request):
        if request.method == "POST":
            alertas.append(len(request.body))
        return get_response(request)
    return middleware

def subir(request):
    return HttpResponse(str(request.FILES["doc"].size))

urlpatterns.append(path("subir/", subir))
from django.urls import clear_url_caches
clear_url_caches()

doc = lambda: SimpleUploadedFile("doc.pdf", b"x" * 100)
with override_settings(DATA_UPLOAD_MAX_MEMORY_SIZE=50):
    print(Client().post("/subir/", {"doc": doc()}).content)  # => b'100'
    with override_settings(MIDDLEWARE=["__main__.auditoria"]):
        print(Client().post("/subir/", {"doc": doc()}).status_code)  # => 400
```

Y aunque subieras el límite, cada subida pasaría entera por memoria: bajo carga, una forma fácil de tumbar el servidor.

La solución es que la auditoría registre método, ruta, usuario y `CONTENT_LENGTH`, y guarde el cuerpo solo si es JSON y pequeño (`request.content_type == "application/json"`). Si hay que auditar ficheros, el sitio es la vista, tras procesar `request.FILES`, o un *upload handler* propio. Regla de revisión: un middleware que lee `request.body` o `request.POST` cambia el comportamiento de todas las vistas que hay detrás.
</details>
