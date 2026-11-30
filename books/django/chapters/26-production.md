# Producción

Una aplicación de Django que funciona con `runserver` está a unos pocos ajustes de funcionar en producción, y esos ajustes son justo los que fallan en silencio: un `DEBUG=False` que convierte cada petición en un 400 porque falta un dominio en `ALLOWED_HOSTS`, una redirección a HTTPS que entra en bucle detrás del balanceador o un error 500 cuya traza no aparece en ningún sitio. Nada de eso da un error al arrancar.

En *FastAPI por dentro* (capítulo 26) viste el modelo de procesos de Uvicorn y Gunicorn. Aquí vas a ver lo que cambia con Django: qué es exactamente el `application` que les das, cuándo compensa ASGI, cómo leer la configuración del entorno, qué comprueba `check --deploy`, qué hace el *logging* por defecto (y lo que no hace) y cómo encontrar las consultas lentas una vez desplegado.

## Los ejemplos de este capítulo

Arrancamos con `DEBUG=False`, como en producción, y una vista que falla a propósito:

```python
import sys, types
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
    DEBUG=False,
    SECRET_KEY="solo-para-ejemplos",
    ALLOWED_HOSTS=["tienda.example.com", "testserver"],
    INSTALLED_APPS=["django.contrib.contenttypes", "django.contrib.auth", "tienda.apps.TiendaConfig"],
    DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}},
    ROOT_URLCONF=__name__,
    MIDDLEWARE=[],
)
django.setup()

from django.db import connection, models
from django.http import HttpResponse
from django.urls import path

class Producto(models.Model):
    nombre = models.CharField(max_length=50, db_index=True)
    precio = models.IntegerField()
    class Meta:
        app_label = "tienda"

with connection.schema_editor() as e:
    e.create_model(Producto)

def hola(request):
    return HttpResponse(f"hola desde {request.get_host()}")

def falla(request):
    return 1 / 0

urlpatterns = [path("hola/", hola), path("falla/", falla)]
```

## `runserver` no es un servidor de producción

`runserver` arranca con un aviso que conviene leer: *"WARNING: This is a development server. Do not use it in a production setting. Use a production WSGI or ASGI server instead."* (`on_bind`, en `django/core/management/commands/runserver.py`). Basta mirar de qué está hecho:

- **El servidor HTTP es el de la biblioteca estándar.** `django/core/servers/basehttp.py` hereda de `wsgiref.simple_server`, una implementación de referencia escrita para ser sencilla, no rápida ni resistente a clientes hostiles.
- **Un hilo por petición, sin límite.** Usa `socketserver.ThreadingMixIn` con `daemon_threads = True`. Cien conexiones lentas son cien hilos.
- **El recargador.** `autoreload.run_with_reloader` reinicia un proceso hijo cada vez que cambia un fichero.
- **Los ficheros estáticos.** El `runserver` de `django.contrib.staticfiles` envuelve la aplicación en un `StaticFilesHandler`, pero solo con `DEBUG=True` (o con `--insecure`). En producción, `collectstatic` y un servidor web o WhiteNoise (capítulo 24).

En producción, como con FastAPI: un **servidor de aplicaciones** (Gunicorn, Uvicorn…) que gestiona procesos, detrás de un **proxy inverso** (Nginx, Caddy, el balanceador) que termina TLS y sirve los estáticos.

## WSGI: lo que llama Gunicorn

Cuando ejecutas `gunicorn tienda.wsgi:application`, Gunicorn importa el módulo `tienda/wsgi.py` que creó `startproject`, que hace esto:

```py
import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "tienda.settings")
application = get_wsgi_application()
```

Y `get_wsgi_application()`, en `django/core/wsgi.py`, son dos líneas: `django.setup(set_prefix=False)` (el arranque del capítulo 2) y `return WSGIHandler()` (el *handler* del capítulo 3). Ese objeto es un invocable WSGI: recibe el `environ` y una función `start_response`, y devuelve un iterable con el cuerpo. Es lo único que Gunicorn sabe de Django, y puedes hacer tú lo mismo que él:

```python
from wsgiref.util import setup_testing_defaults
from django.core.wsgi import get_wsgi_application

application = get_wsgi_application()
environ = {"PATH_INFO": "/hola/", "HTTP_HOST": "tienda.example.com"}
setup_testing_defaults(environ)  # rellena el resto de claves obligatorias de WSGI
respuestas = []
cuerpo = application(environ, lambda estado, cabeceras: respuestas.append(estado))
print(type(application).__name__, respuestas[0], b"".join(cuerpo))  # => WSGIHandler 200 OK b'hola desde tienda.example.com'
```

Gunicorn no está instalado en el entorno de este libro, así que va sin ejecutar. Su modelo es el de *FastAPI por dentro*: un maestro (el *arbiter*) que arranca *workers* con `fork`, los vigila y sustituye al que muere o se cuelga.

```bash
# --workers: procesos, el paralelismo real con vistas síncronas
# --threads: hilos por proceso (worker gthread), útil si la vista espera E/S
# --timeout: el maestro mata al worker que tarda más en responder
# --max-requests: recicla cada worker tras N peticiones (fugas de memoria)
# --max-requests-jitter: con algo de azar, para que no se reinicien todos a la vez
gunicorn tienda.wsgi:application \
    --bind 0.0.0.0:8000 \
    --workers 5 \
    --threads 4 \
    --timeout 30 \
    --max-requests 2000 \
    --max-requests-jitter 200 \
    --access-logfile -
```

Lo que importa de Django en esta configuración:

- **Una vista síncrona ocupa un hilo** de principio a fin, incluida la espera a la base de datos. Con `--workers 5 --threads 4` atiendes 20 peticiones a la vez; la siguiente espera. La documentación de Gunicorn propone empezar con `(2 × núcleos) + 1` *workers* y ajustar midiendo.
- **Cada hilo tiene su conexión a la base de datos** (capítulo 12). Con 5 *workers* × 4 hilos × 3 máquinas, son 60 conexiones posibles a PostgreSQL. Haz la cuenta antes de subir `--threads` y antes de activar el *pool* de psycopg (capítulo 12), que es por proceso.
- **`--preload`** importa la aplicación en el maestro antes del `fork`: arranca antes y comparte memoria, pero una conexión abierta al arrancar (por ejemplo, en un `AppConfig.ready()` que consulta) se hereda en todos los *workers*.

## ASGI: cuándo compensa

`django/core/asgi.py` es simétrico: `get_asgi_application()` llama a `django.setup()` y devuelve un `ASGIHandler`, una corrutina con la firma `(scope, receive, send)` del capítulo 3 de *FastAPI por dentro*. Cómo llamarla a mano con un `scope` y dos funciones `receive` y `send`, y cómo vigila la desconexión del cliente, lo viste en los capítulos 3 y 6.

La vista `hola` es síncrona. Bajo ASGI, `ASGIHandler.__call__` abre un `ThreadSensitiveContext` por petición, y la vista se ejecuta con `sync_to_async(thread_sensitive=True)` (capítulo 6). Funciona, pero cada vista síncrona paga el salto del bucle de eventos a un hilo y vuelta. La regla práctica:

- **Casi todo síncrono** (la mayoría de proyectos con ORM, admin y plantillas): **WSGI** con Gunicorn. Es lo más probado y no pagas ningún cambio de contexto.
- **Vistas async de verdad**, que esperan a APIs externas, *streaming*, SSE o conexiones largas: **ASGI** con Uvicorn (`uvicorn tienda.asgi:application --workers 4`) o Gunicorn con *workers* de Uvicorn. El módulo `uvicorn.workers` está obsoleto en la 0.55 (avisa con un `DeprecationWarning` al importarlo) y apunta al paquete `uvicorn-worker`. Para WebSockets hace falta Channels, que no viene con Django.
- **Mezclado**: el mismo proyecto, servido con WSGI para el grueso y con ASGI en un despliegue aparte para las rutas async.

Con ASGI, recuerda lo del capítulo 6: el ORM async es `sync_to_async` por dentro, y la documentación recomienda `CONN_MAX_AGE = 0` con un *pool* de conexiones, porque las conexiones persistentes por hilo no encajan con los hilos que crea y destruye `asgiref`.

## Configuración por entorno

Tener `settings_dev.py`, `settings_prod.py` y `settings_test.py` encadenados con `from .base import *` funciona, pero los secretos acaban en el repositorio. El patrón que se ha impuesto es el de la *twelve-factor app*: **un único `settings.py` que lee del entorno lo que cambia entre despliegues** y tiene valores seguros por defecto para lo demás.

Ya conoces la herramienta: pydantic-settings (capítulo 7 de *SQLAlchemy y Pydantic*). Valida al arrancar, convierte tipos y nunca imprime un `SecretStr`:

```python
import os
from pydantic import SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

class Entorno(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="TIENDA_")
    debug: bool = False                       # seguro por defecto
    secret_key: SecretStr                     # obligatorio: sin él no arranca
    allowed_hosts: list[str] = []
    db_host: str = "localhost"
    conn_max_age: int = 60

try:
    Entorno()
except ValidationError as e:
    print(e.errors()[0]["loc"], e.errors()[0]["type"])  # => ('secret_key',) missing

os.environ.update(TIENDA_SECRET_KEY="k" * 50, TIENDA_ALLOWED_HOSTS='["tienda.example.com"]')
entorno = Entorno()
print(entorno.debug, entorno.allowed_hosts, entorno.secret_key)  # => False ['tienda.example.com'] **********
```

Y en `settings.py`:

```py
entorno = Entorno()  # falla al arrancar si falta algo: mejor que fallar en la primera petición
DEBUG = entorno.debug
SECRET_KEY = entorno.secret_key.get_secret_value()
ALLOWED_HOSTS = entorno.allowed_hosts
DATABASES = {"default": {"ENGINE": "django.db.backends.postgresql", "HOST": entorno.db_host,
                         "CONN_MAX_AGE": entorno.conn_max_age, ...}}
```

Tres detalles específicos de Django:

- **`DEBUG` por defecto `False`.** Con `DEBUG=True`, Django enseña trazas con código y ajustes y guarda cada consulta en `connection.queries` (hasta 9.000 por conexión).
- **`ALLOWED_HOSTS`** no es opcional con `DEBUG=False`: si la cabecera `Host` no encaja, `request.get_host()` lanza `DisallowedHost` y la respuesta es un 400 (capítulo 19). 
- **Rotar `SECRET_KEY`** invalida sesiones, enlaces de restablecimiento de contraseña y todo lo firmado. Para no echar a nadie, pon la antigua en `SECRET_KEY_FALLBACKS`: Django firma con la nueva y acepta las dos al verificar.

## `check --deploy`

El sistema de comprobaciones (`django/core/checks/`) es un registro de funciones decoradas con `@register(...)`. Las de seguridad para producción se registran con `deploy=True` y solo se ejecutan con `manage.py check --deploy`, o con `run_checks(include_deployment_checks=True)` desde código. Cada una es una función pequeña que mira un ajuste y devuelve una lista de avisos. Por ejemplo, `check_debug` en `django/core/checks/security/base.py` devuelve `[W018]` si `DEBUG` es cierto. Con nuestros ajustes de ejemplo:

```python
from django.core.checks import run_checks
from django.test import override_settings

print(sorted(aviso.id for aviso in run_checks(include_deployment_checks=True)))  # => ['security.W001', 'security.W002', 'security.W003', 'security.W009']
```

Faltan los tres middleware de seguridad (`SecurityMiddleware`, `XFrameOptionsMiddleware` y `CsrfViewMiddleware`) y la clave es corta. Así sale la orden con una configuración más parecida a la de `startproject`, con esos middleware puestos pero sin ajustar (salida real, con Django 6.1.3; con `DEBUG=True` saldría además `W018`):

```text
System check identified some issues:

WARNINGS:
?: (security.W004) You have not set a value for the SECURE_HSTS_SECONDS setting. If your entire site is served only over SSL, you may want to consider setting a value and enabling HTTP Strict Transport Security. Be sure to read the documentation first; enabling HSTS carelessly can cause serious, irreversible problems.
?: (security.W008) Your SECURE_SSL_REDIRECT setting is not set to True. Unless your site should be available over both SSL and non-SSL connections, you may want to either set this setting True or configure a load balancer or reverse-proxy server to redirect all connections to HTTPS.
?: (security.W009) Your SECRET_KEY has less than 50 characters, less than 5 unique characters, or it's prefixed with 'django-insecure-' indicating that it was generated automatically by Django. Please generate a long and random value, otherwise many of Django's security-critical features will be vulnerable to attack.
?: (security.W012) SESSION_COOKIE_SECURE is not set to True. Using a secure-only session cookie makes it more difficult for network traffic sniffers to hijack user sessions.
?: (security.W016) You have 'django.middleware.csrf.CsrfViewMiddleware' in your MIDDLEWARE, but you have not set CSRF_COOKIE_SECURE to True. Using a secure-only CSRF cookie makes it more difficult for network traffic sniffers to steal the CSRF token.

System check identified 5 issues (0 silenced).
```

Con los ajustes que pide, la lista queda vacía:

```python
PRODUCCION = dict(
    SECRET_KEY="una-clave-larga-y-aleatoria-de-verdad-0123456789-abcdefghijk",
    MIDDLEWARE=["django.middleware.security.SecurityMiddleware",
                "django.middleware.csrf.CsrfViewMiddleware",
                "django.middleware.clickjacking.XFrameOptionsMiddleware"],
    SECURE_SSL_REDIRECT=True,
    SECURE_HSTS_SECONDS=31_536_000, SECURE_HSTS_INCLUDE_SUBDOMAINS=True, SECURE_HSTS_PRELOAD=True,
    SESSION_COOKIE_SECURE=True, CSRF_COOKIE_SECURE=True,
)
with override_settings(**PRODUCCION):
    print(run_checks(include_deployment_checks=True))  # => []
```

`check --deploy` es un buen paso de CI, pero entiende cada ajuste antes de ponerlo: qué hace cada cabecera, y por qué HSTS se empieza con un valor corto (no se puede deshacer desde el servidor), lo tienes en el capítulo 19.

### HTTPS detrás de un proxy

`SECURE_SSL_REDIRECT=True` hace que `SecurityMiddleware` redirija a `https://` toda petición en la que `request.is_secure()` sea falso. Detrás de un proxy que termina TLS, **todas** las peticiones llegan a Django por HTTP. Así que Django redirige a HTTPS, el navegador vuelve por HTTPS al proxy, el proxy reenvía por HTTP… y el bucle no acaba nunca. La solución es decirle a Django en qué cabecera confiar:

```python
from django.test import Client

https = {"host": "tienda.example.com", "x-forwarded-proto": "https"}
with override_settings(MIDDLEWARE=["django.middleware.security.SecurityMiddleware"], SECURE_SSL_REDIRECT=True):
    r = Client().get("/hola/", headers=https)
    print(r.status_code, r["Location"])  # => 301 https://tienda.example.com/hola/
    with override_settings(SECURE_PROXY_SSL_HEADER=("HTTP_X_FORWARDED_PROTO", "https")):
        print(Client().get("/hola/", headers=https).status_code)  # => 200
```

Solo pon `SECURE_PROXY_SSL_HEADER` si el proxy **siempre** escribe esa cabecera, sobrescribiendo la que mande el cliente. Si no, cualquiera puede enviar `X-Forwarded-Proto: https` y hacer que Django crea que la conexión es segura.

## *Logging*: lo que Django configura y lo que no

`django.setup()` llama a `configure_logging(settings.LOGGING_CONFIG, settings.LOGGING)`, en `django/utils/log.py`. Esa función aplica **primero** `DEFAULT_LOGGING` y **después** tu `LOGGING`, si lo tienes. La configuración por defecto es esta, resumida:

- El *logger* `django` tiene dos *handlers*: `console` (nivel `INFO`, con el filtro `require_debug_true`) y `mail_admins` (nivel `ERROR`, con el filtro `require_debug_false`), que manda un correo a `ADMINS`.
- El *logger* `django.server` escribe las líneas de acceso de `runserver`.

Fíjate en los filtros: con `DEBUG=False`, `console` no escribe nada, y `mail_admins` no envía nada si `ADMINS` está vacío (`AdminEmailHandler.emit` sale al principio). Como el *logger* `django` ya tiene *handlers*, Python tampoco usa su *handler* de último recurso. **Con la configuración por defecto y `DEBUG=False`, la traza de un error 500 no va a ningún sitio:**

```python
import contextlib, io, logging

print([h.name for h in logging.getLogger("django").handlers])  # => ['console', 'mail_admins']
errores = io.StringIO()
with contextlib.redirect_stderr(errores):
    r = Client(raise_request_exception=False).get("/falla/")
print(r.status_code, repr(errores.getvalue()))  # => 500 ''
```

El error se registra (`response_for_exception` llama a `log_response`, que emite un `ERROR` en el *logger* `django.request` con la excepción), pero nadie lo escribe. Con Gunicorn, su *log* de errores tampoco lo verá: es Django quien captura la excepción y devuelve el 500.

La solución es definir `LOGGING`. Y aquí hay una segunda trampa: si no pones `"disable_existing_loggers": False`, `dictConfig` **desactiva todos los *loggers* que ya existen** y que tu configuración no nombra. Eso incluye `django.request` y cualquier `logging.getLogger(__name__)` de tus módulos que se haya importado antes:

```python
from django.utils.log import configure_logging

registro = io.StringIO()
pagos = logging.getLogger("tienda.pagos")  # un logger de tu código, creado al importar
LOGGING = {
    "version": 1,
    "formatters": {"simple": {"format": "{levelname} {name} {message}", "style": "{"}},
    "handlers": {"salida": {"class": "logging.StreamHandler", "formatter": "simple",
                            "stream": "ext://__main__.registro"}},  # en producción: ext://sys.stdout
    "root": {"handlers": ["salida"], "level": "INFO"},
}
configure_logging("logging.config.dictConfig", LOGGING)
print(pagos.disabled, logging.getLogger("django.request").disabled)  # => True True
Client(raise_request_exception=False).get("/falla/")
print(repr(registro.getvalue()))  # => ''

LOGGING["disable_existing_loggers"] = False
configure_logging("logging.config.dictConfig", LOGGING)
Client(raise_request_exception=False).get("/falla/")
print(registro.getvalue().splitlines()[0])  # => ERROR django.request Internal Server Error: /falla/
print("ZeroDivisionError" in registro.getvalue())  # => True
```

La configuración que funciona en un contenedor es la de este ejemplo con `"stream": "ext://sys.stdout"` y `disable_existing_loggers` en `False`: todo al *root*, a la salida estándar, y que la plataforma (Docker, systemd, Kubernetes) recoja y envíe las líneas. Si tu plataforma lee JSON, cambia el formateador por uno que escriba JSON, por ejemplo el de python-json-logger (no instalado aquí). Un detalle de seguridad que viene de serie: `log_message` escapa los argumentos de texto con `unicode_escape`, para que una URL con saltos de línea no pueda inyectar líneas falsas en el *log*.

## Encontrar consultas lentas

En desarrollo tienes `connection.queries` y el *logger* `django.db.backends` (a nivel `DEBUG`), que solo funcionan con `DEBUG=True` o `force_debug_cursor` (capítulo 25), y la Django Debug Toolbar (no instalada aquí), con un panel de consultas por página. Ninguna sirve en producción.

En producción hay dos niveles. El primero está en la base de datos y no toca tu código. En PostgreSQL, `log_min_duration_statement` escribe en su *log* toda sentencia que tarde más de lo indicado, y la extensión `pg_stat_statements` acumula tiempos por consulta normalizada: es la forma más directa de saber qué consultas suman más tiempo total.

El segundo está en Django: `connection.execute_wrapper` (ya lo usaste en el capítulo 25) funciona con cualquier valor de `DEBUG`, porque envuelve la ejecución en lugar de depender del cursor de depuración. Un middleware que lo usa puede contar las consultas de cada petición, medir su tiempo y avisar de las lentas:

```python
import time

lentas = logging.getLogger("tienda.sql_lento")

def medir_consultas(get_response):
    def middleware(request):
        datos = {"n": 0, "tiempo": 0.0}
        def envolver(execute, sql, params, many, contexto):
            inicio = time.perf_counter()
            try:
                return execute(sql, params, many, contexto)
            finally:
                duracion = time.perf_counter() - inicio
                datos["n"] += 1
                datos["tiempo"] += duracion
                if duracion > 0.2:
                    lentas.warning("%.0f ms %s", duracion * 1000, sql[:200])
        with connection.execute_wrapper(envolver):
            respuesta = get_response(request)
        respuesta["X-Consultas"] = str(datos["n"])
        return respuesta
    return middleware

def productos(request):
    caros = [p.nombre for p in Producto.objects.filter(precio__gt=50)]
    return HttpResponse(f"{len(caros)} caros de {Producto.objects.count()}")

urlpatterns.append(path("productos/", productos))
Producto.objects.bulk_create([Producto(nombre=f"p{i}", precio=i) for i in range(100)])
with override_settings(MIDDLEWARE=[f"{__name__}.medir_consultas"]):
    r = Client().get("/productos/")
print(r.text, r["X-Consultas"])  # => 49 caros de 100 2
```

Una página que pasa de 3 a 300 consultas es un N+1 nuevo (capítulo 10). En un proyecto real, el recuento iría a tu sistema de métricas, o usarías OpenTelemetry (capítulo 27 de *FastAPI por dentro*).

Cuando ya sabes cuál es la consulta lenta, `QuerySet.explain()` te enseña el plan de la base de datos sin salir de Python. En SQLite, la diferencia entre recorrer la tabla y usar el índice de `nombre`:

```python
print("SCAN tienda_producto" in Producto.objects.filter(precio__gt=50).explain())  # => True
print("USING INDEX" in Producto.objects.filter(nombre="p3").explain())  # => True
```

En PostgreSQL, `explain(analyze=True)` ejecuta la consulta y da los tiempos reales de cada nodo del plan.

## Lista de despliegue

El orden de un despliegue sin sorpresas:

1. **Ajustes del entorno validados al arrancar**: `SECRET_KEY`, `ALLOWED_HOSTS`, `DEBUG=False` por defecto y la base de datos.
2. **`manage.py check --deploy`** en CI, con los ajustes de producción.
3. **`collectstatic`** en la construcción de la imagen, no al arrancar (capítulo 24).
4. **`migrate` como paso aparte**, una sola vez y antes de arrancar los *workers* nuevos, con migraciones compatibles con el código viejo (capítulo 13).
5. **El servidor de aplicaciones** con *workers*, tiempo máximo por petición y reciclado, detrás de un proxy que termina TLS. Con `SECURE_PROXY_SSL_HEADER` si hace falta.
6. **Conexiones**: `CONN_MAX_AGE` y `CONN_HEALTH_CHECKS`, o el *pool* de psycopg, con la cuenta de conexiones totales hecha (capítulo 12).
7. **`LOGGING`** a la salida estándar, con `disable_existing_loggers: False`, y un sistema que avise de los errores 500.
8. **Rutas de salud**: una sin base de datos (¿vive el proceso?) y otra con ella (¿puede atender?).

## Resumen

- `runserver` está hecho sobre `wsgiref.simple_server`, con un hilo por petición, recargador y estáticos solo con `DEBUG=True`: no es para producción.
- `get_wsgi_application()` y `get_asgi_application()` son `django.setup()` más un `WSGIHandler` o un `ASGIHandler`: lo único que el servidor ve de Django.
- Con vistas síncronas, WSGI y Gunicorn: *workers* × hilos dan la concurrencia y también las conexiones a la base de datos. ASGI compensa con vistas async de verdad.
- La configuración se lee del entorno y se valida al arrancar, con `DEBUG=False` por defecto. `SECRET_KEY_FALLBACKS` permite rotar la clave.
- `check --deploy` ejecuta las comprobaciones con `deploy=True`. Detrás de un proxy que termina TLS, `SECURE_SSL_REDIRECT` necesita `SECURE_PROXY_SSL_HEADER`.
- Con `DEBUG=False` y sin `LOGGING`, la traza de un 500 se pierde; con `LOGGING`, pon `disable_existing_loggers: False`.
- En producción, las consultas lentas se buscan en la base de datos y con `execute_wrapper`, que no depende de `DEBUG`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Tras desplegar, todas las peticiones devuelven 400 y el <i>log</i> de Gunicorn no muestra ningún error. ¿Qué miras primero y por qué Gunicorn no dice nada?</summary>

Casi seguro `ALLOWED_HOSTS`. Si la cabecera `Host` no está en la lista, `request.get_host()` lanza `DisallowedHost` (una `SuspiciousOperation`), que `response_for_exception` convierte en un 400 y registra en `django.security.DisallowedHost`.

Gunicorn no dice nada porque, para él, Django ha devuelto una respuesta normal. Y Django no lo escribe en ningún sitio: con `DEBUG=False`, el *handler* `console` está mudo. Con un `LOGGING` a la salida estándar verías `Invalid HTTP_HOST header: '...'. You may need to add '...' to ALLOWED_HOSTS.`

Las causas típicas: un dominio nuevo que nadie añadió, o un balanceador que comprueba la salud con la IP del contenedor como `Host`. Para eso, mejor que añadir IPs que cambian, una ruta de salud que responda el proxy o un middleware de salud colocado antes de cualquier llamada a `get_host()`.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un <code>LOGGING</code> para producción en el que los errores 500 salgan por la salida estándar con su traza y los avisos de <code>django.security</code> también, pero sin las líneas <code>INFO</code> de cada consulta. Compruébalo.</summary>

Todo al *root* por la salida estándar, con nivel `INFO`, sin desactivar los *loggers* existentes. `django.db.backends` solo emite a nivel `DEBUG`, así que con `INFO` en el *root* no saldrá aunque alguien active `force_debug_cursor`; para dejarlo claro, se le pone su propio nivel:

```python
registro = io.StringIO()
configure_logging("logging.config.dictConfig", {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"simple": {"format": "{levelname} {name} {message}", "style": "{"}},
    "handlers": {"salida": {"class": "logging.StreamHandler", "formatter": "simple",
                            "stream": "ext://__main__.registro"}},  # ext://sys.stdout en producción
    "root": {"handlers": ["salida"], "level": "INFO"},
    "loggers": {"django.db.backends": {"level": "WARNING"}},
})
Client(raise_request_exception=False).get("/falla/")
Client(raise_request_exception=False).get("/hola/", headers={"host": "intruso.example.com"})
lineas = [l for l in registro.getvalue().splitlines() if l.startswith(("ERROR", "WARNING", "INFO"))]
print(lineas[0])  # => ERROR django.request Internal Server Error: /falla/
print(lineas[1].split(":")[0])  # => ERROR django.security.DisallowedHost Invalid HTTP_HOST header
print(len(lineas))  # => 2
```

El 400 del *host* no permitido sale una sola vez, en `django.security.DisallowedHost` y como `ERROR`, no en `django.request`: `log_response` marca la respuesta con `_has_been_logged` para no registrarla dos veces. No hace falta tocar los *handlers* de Django (`console` y `mail_admins`): siguen filtrados por `DEBUG`, y los mensajes se propagan al *root*.
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero propone pasar el proyecto (admin, plantillas, ORM síncrono, una API con DRF) a ASGI con Uvicorn «porque es más moderno y más rápido». ¿Qué le contestas?</summary>

Que, para ese proyecto, probablemente sea **más lento**. Sus vistas son síncronas, y bajo ASGI Django las ejecuta con `sync_to_async(thread_sensitive=True)`: el bucle recibe la petición, la pasa a un hilo y espera. Ese salto se paga en cada petición y en cada middleware síncrono (capítulo 6), sin ganar nada, porque el ORM sigue bloqueando un hilo mientras espera a la base de datos.

ASGI compensa con vistas async que esperan sin ocupar un hilo: APIs externas con `httpx.AsyncClient`, *streaming*, SSE o WebSockets con Channels. Si solo una parte lo necesita, despliégala aparte con `asgi.py` y deja el resto en `wsgi.py`.

Antes de decidir, mide el mismo endpoint con los dos servidores, con carga realista. Y con ASGI, revisa `CONN_MAX_AGE`: la documentación recomienda desactivarlo y usar un *pool*.
</details>
