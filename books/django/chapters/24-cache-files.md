# Caché y ficheros

Una página de catálogo hace doce consultas y tarda 150 ms en generarse. La piden mil personas por minuto y cambia dos veces al día. Generarla mil veces para producir mil copias idénticas es tirar CPU y conexiones a la base de datos. La caché resuelve eso, y a cambio trae el problema más famoso de la informática: decidir cuándo lo guardado deja de ser verdad.

Este capítulo junta dos temas que en Django comparten diseño: la caché y los ficheros (estáticos y subidos). En los dos, Django define una interfaz con *backends* intercambiables por alias (`CACHES` y `STORAGES`), como con `DATABASES` y `TASKS` (capítulo 23). Vas a ver cómo se construyen las claves, por qué `cache_page` a veces sirve la página de otro usuario, cómo invalidar, qué hace `collectstatic` y por qué `ManifestStaticFilesStorage` renombra tus ficheros, y cómo se guarda un fichero subido sin que un nombre malicioso escriba fuera de su carpeta.

## El arranque del capítulo

El script crea dos ficheros estáticos de ejemplo en el directorio de trabajo y luego configura Django con `LocMemCache` y `ManifestStaticFilesStorage`.

```python
import os, sys, types
import django
from django.apps import AppConfig
from django.conf import settings

class TiendaConfig(AppConfig):
    name = "tienda"
    label = "tienda"
    path = "."

modulo = types.ModuleType("tienda"); modulo.__path__ = []
apps_mod = types.ModuleType("tienda.apps"); apps_mod.TiendaConfig = TiendaConfig
sys.modules["tienda"] = modulo; sys.modules["tienda.apps"] = apps_mod

BASE = os.getcwd()
os.makedirs(f"{BASE}/assets/css", exist_ok=True)
with open(f"{BASE}/assets/css/app.css", "w") as f:
    f.write('body { background: url("../img/fondo.png"); }\n')
os.makedirs(f"{BASE}/assets/img", exist_ok=True)
with open(f"{BASE}/assets/img/fondo.png", "wb") as f:
    f.write(b"\x89PNG imagen de mentira")

settings.configure(
    DEBUG=True,
    SECRET_KEY="solo-para-ejemplos",
    ALLOWED_HOSTS=["testserver"],
    INSTALLED_APPS=["django.contrib.contenttypes", "django.contrib.auth",
                    "django.contrib.staticfiles", "tienda.apps.TiendaConfig"],
    DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}},
    ROOT_URLCONF=__name__,
    MIDDLEWARE=[],
    CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache",
                        "LOCATION": "principal"}},
    TEMPLATES=[{"BACKEND": "django.template.backends.django.DjangoTemplates"}],
    STATIC_URL="/static/",
    STATIC_ROOT=f"{BASE}/publicado",
    STATICFILES_DIRS=[f"{BASE}/assets"],
    MEDIA_ROOT=f"{BASE}/media",
    MEDIA_URL="/media/",
    TIME_ZONE="Europe/Madrid",
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.ManifestStaticFilesStorage"},
    },
)
django.setup()
```

## La API de caché y sus claves

`django.core.cache.caches` es un `CacheHandler`, otro `BaseConnectionHandler` como el de las bases de datos: crea un *backend* por alias de `CACHES` y lo guarda por hilo. `cache` es un `ConnectionProxy` al alias `"default"`. La API es la de un diccionario con caducidad:

```python
from django.core.cache import cache, caches

cache.set("portada", {"titulo": "Ofertas"}, timeout=60)
print(cache.get("portada"))  # => {'titulo': 'Ofertas'}
print(cache.get("no-existe"), cache.get("no-existe", "por defecto"))  # => None por defecto
print(cache.add("portada", "otra cosa"), cache.get("portada")["titulo"])  # => False Ofertas
cache.set("visitas", 10)
print(cache.incr("visitas"), cache.incr("visitas", 5))  # => 11 16
print(cache.make_key("portada"))  # => :1:portada
```

`add()` solo escribe si la clave no existe (la base de los cerrojos sencillos). `incr()` es atómico en Redis y Memcached; `LocMemCache` usa un cerrojo del proceso.

La última línea enseña la clave **de verdad**: `BaseCache.make_key` la pasa por `default_key_func`, que devuelve `"%s:%s:%s" % (key_prefix, version, key)`. `KEY_PREFIX` sirve para que dos proyectos compartan un Redis, y `VERSION`, para invalidar todo de golpe al cambiar el formato de los datos. También puedes pasar `version=` en cada llamada:

```python
cache.set("config", "vieja", version=1)
cache.set("config", "nueva", version=2)
print(cache.get("config"), cache.get("config", version=2))  # => vieja nueva
```

`timeout` vale por defecto el `TIMEOUT` del alias (300 segundos); `None` es "para siempre" y `0`, "caduca ya". Y **los valores se serializan con `pickle`**, incluso en `LocMemCache`: lo que sacas es una copia, y una instancia de modelo guardada es una foto del momento en que la guardaste:

```python
lista = [1, 2]
cache.set("lista", lista)
copia = cache.get("lista")
copia.append(3)
print(cache.get("lista"), copia is lista)  # => [1, 2] False
```

### Los *backends* y el problema de `LocMemCache`

En `django/core/cache/backends/` hay seis: `locmem`, `redis` (desde la 4.0), `memcached`, `db` (una tabla creada con `createcachetable`), `filebased` y `dummy` (no guarda nada).

`LocMemCache`, el de por defecto, vive **en la memoria de cada proceso**: con cuatro *workers* de gunicorn (capítulo 26) tienes cuatro cachés. Invalidas en uno y los otros tres siguen sirviendo el dato viejo. En producción, Redis o Memcached:

```py
# settings.py en producción (redis-py instalado; no está en el entorno del libro)
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": os.environ["REDIS_URL"],
        "KEY_PREFIX": "tienda",
        "TIMEOUT": 600,
    }
}
```

Memcached no acepta claves de más de 250 caracteres ni con espacios, y lanza `InvalidCacheKey`. Para que no te enteres en producción, el resto de *backends* avisan con un `CacheKeyWarning` (`BaseCache.validate_key`):

```python
import warnings

with warnings.catch_warnings(record=True) as avisos:
    warnings.simplefilter("always")
    cache.set("producto 15", 1)
print(avisos[0].category.__name__)  # => CacheKeyWarning
```

Si construyes claves con datos del usuario (una búsqueda, un email), pásalas por un *hash* antes de usarlas.

## Cachear un dato: *cache-aside* e invalidación

Lo más útil suele ser cachear datos concretos y caros con *cache-aside*: si no está en la caché, calcúlalo y guárdalo. `get_or_set` lo hace en una línea, con un *callable* para no calcular si ya estaba:

```python
from django.db import connection, models
from django.test.utils import CaptureQueriesContext

class Producto(models.Model):
    nombre = models.CharField(max_length=100)
    precio = models.DecimalField(max_digits=8, decimal_places=2)

    class Meta:
        app_label = "tienda"

with connection.schema_editor() as editor:
    editor.create_model(Producto)
Producto.objects.bulk_create([Producto(nombre=f"p{i}", precio=i) for i in range(1, 6)])

def total_catalogo():
    return cache.get_or_set(
        "catalogo:total",
        lambda: str(sum(p.precio for p in Producto.objects.all())),
        timeout=300,
    )

with CaptureQueriesContext(connection) as consultas:
    print(total_catalogo(), total_catalogo())  # => 15.00 15.00
print(len(consultas))  # => 1
```

La segunda llamada no consulta la base de datos. Ahora cambia un precio:

```python
Producto.objects.filter(nombre="p1").update(precio=100)
print(total_catalogo())  # => 15.00
```

El dato está **obsoleto** hasta que caduque. Hay tres estrategias: **caducidad corta** (si unos minutos de retraso valen; nunca falla por olvido), **borrar al escribir** (`cache.delete` en **todos** los sitios que escriben: admin, `update()` masivos, comandos…) y **claves versionadas** (un número de "generación" dentro de la clave, que incrementas al escribir; las claves viejas caducan solas).

Para borrar al escribir, lo habitual es una señal `post_save` (capítulo 11):

```python
from django.db.models.signals import post_save

def invalidar_catalogo(sender, **kwargs):
    cache.delete("catalogo:total")

post_save.connect(invalidar_catalogo, sender=Producto)
cache.delete("catalogo:total")
print(total_catalogo())  # => 114.00

p2 = Producto.objects.get(nombre="p2")
p2.precio = 200
p2.save()
print(total_catalogo())  # => 312.00

Producto.objects.filter(nombre="p3").update(precio=300)
print(total_catalogo())  # => 312.00
```

El último total es falso: `update()` no envía la señal. Es un olvido muy típico, también en código generado por IA, que añade la señal y da el tema por cerrado.

Las claves versionadas evitan buscar todas las claves derivadas de un dato: basta con incrementar un número.

```python
def generacion():
    return cache.get_or_set("catalogo:gen", 1, timeout=None)

def total_catalogo_v():
    return cache.get_or_set(f"catalogo:total:g{generacion()}",
                            lambda: str(sum(p.precio for p in Producto.objects.all())))

def tocar_catalogo():
    try:
        cache.incr("catalogo:gen")
    except ValueError:          # la generación no existía (caducó o se perdió)
        cache.set("catalogo:gen", 1, timeout=None)

print(total_catalogo_v())  # => 609.00
Producto.objects.filter(nombre="p4").update(precio=400)
tocar_catalogo()
print(total_catalogo_v())  # => 1005.00
```

Ojo con la "estampida": cuando caduca una clave muy pedida, cientos de peticiones recalculan a la vez. `get_or_set` no lo evita; para datos muy caros, un cerrojo con `cache.add("lock:…", 1, timeout=30)`.

## `cache_page`: cachear la respuesta entera

Cuando la página entera es igual para todos, `cache_page` guarda la `HttpResponse` completa. Contemos cuántas veces se ejecuta la vista:

```python
from django.http import HttpResponse
from django.urls import path
from django.views.decorators.cache import cache_page
from django.views.decorators.vary import vary_on_cookie
from django.test import Client

ejecuciones = {"catalogo": 0, "perfil": 0}

@cache_page(60)
def catalogo(request):
    ejecuciones["catalogo"] += 1
    return HttpResponse(f"catálogo, página {request.GET.get('page', '1')}")

@cache_page(60)
@vary_on_cookie
def perfil(request):
    ejecuciones["perfil"] += 1
    return HttpResponse(f"hola, {request.COOKIES.get('usuario', 'anónimo')}")

urlpatterns = [path("catalogo/", catalogo), path("perfil/", perfil)]

c = Client()
r1 = c.get("/catalogo/"); r2 = c.get("/catalogo/"); c.get("/catalogo/?page=2")
c.post("/catalogo/")
print(ejecuciones["catalogo"])  # => 3
print(r2["Cache-Control"], "Expires" in r2)  # => max-age=60 True
```

Tres ejecuciones para cuatro peticiones: la segunda `GET /catalogo/` salió de la caché, `?page=2` es otra URL y otra entrada, y el `POST` nunca se cachea. Además, `cache_page` añade `Cache-Control: max-age=60` y `Expires`, así que también los navegadores y los *proxies* guardarán la página.

### Cómo construye la clave

`cache_page` es `CacheMiddleware` (`django/middleware/cache.py`) convertido en decorador con `decorator_from_middleware_with_args`. Las claves salen de `django/utils/cache.py` y respetan la cabecera `Vary`. Al **guardar**, `learn_cache_key` apunta la lista de cabeceras de `Vary` en `views.decorators.cache.cache_header.<prefijo>.<md5 de la URL>` y guarda la respuesta en `views.decorators.cache.cache_page.<prefijo>.<método>.<md5 de la URL>.<md5 de esas cabeceras>`. Al **leer**, `get_cache_key` recupera esa lista y reconstruye la clave con los valores de la petición actual. Con `USE_I18N` y `USE_TZ`, se añaden el idioma y la zona horaria.

```python
from django.test import RequestFactory
from django.utils.cache import get_cache_key

rf = RequestFactory()
clave = get_cache_key(rf.get("/catalogo/"))
print(clave.startswith("views.decorators.cache.cache_page..GET."))  # => True
print(clave.split(".")[-2:])  # => ['en-us', 'Europe/Madrid']
print(get_cache_key(rf.get("/nunca-visitada/")))  # => None
```

La URL entra completa en el *hash* (`build_absolute_uri`), con el *host* y la *query string*: `?page=2` y `?page=2&utm_source=x` son entradas distintas.

### La página de otro usuario

Ahora el fallo clásico. Una vista que muestra datos del usuario y se cachea "porque es lenta". `perfil` lleva `@vary_on_cookie`, que añade `Vary: Cookie`, así que la cookie entra en la clave:

```python
c.cookies["usuario"] = "ana"
print(c.get("/perfil/").content.decode())  # => hola, ana
c.cookies["usuario"] = "beto"
print(c.get("/perfil/").content.decode())  # => hola, beto
print(ejecuciones["perfil"])  # => 2
```

Sin `@vary_on_cookie`, Beto recibiría "hola, ana". Con sesiones, `SessionMiddleware` añade `Vary: Cookie` al acceder a la sesión (capítulo 18), pero basta un dato del usuario que no pase por ella (una cabecera propia, un *token* leído a mano) para servir la página de uno a otro. `UpdateCacheMiddleware.process_response` tiene defensas: no cachea *streaming* ni estados distintos de 200/304, ni respuestas que ponen una *cookie* variando por `Cookie`, ni las marcadas `private`, `no-cache` o `no-store`; y si la petición traía `Authorization` y la respuesta no es `public`, añade `Vary: Authorization` (importa en APIs con DRF o Ninja, capítulos 20 y 21).

La regla práctica: **cachea páginas enteras solo si son iguales para todos**. Si tienen un trozo personal, cachea los trozos comunes. Y lo personal, con `@never_cache` o `@cache_control(private=True)`.

Al actualizar a la 6.1, las claves de las páginas y fragmentos que varían por cabeceras o argumentos cambian (lo dicen sus notas de versión): la primera petición a cada una será un fallo de caché.

### El middleware para todo el sitio

`cache_page` es la versión por vista. Para todo el sitio se usan dos middleware, en un orden que parece al revés:

```py
MIDDLEWARE = [
    "django.middleware.cache.UpdateCacheMiddleware",     # primero: guarda la respuesta al salir
    "django.contrib.sessions.middleware.SessionMiddleware",
    # ...
    "django.middleware.cache.FetchFromCacheMiddleware",  # último: busca en la caché al entrar
]
```

La petición recorre la cadena de arriba abajo y la respuesta al revés (capítulo 3): `FetchFromCacheMiddleware` es el último en ver la petición, cuando sesión e idioma ya están puestos, y `UpdateCacheMiddleware` el último en ver la respuesta, con todas las cabeceras `Vary`. En la práctica se usa poco: un CDN o nginx lo hacen mejor.

## Caché de fragmentos de plantilla

Entre cachear un dato y cachear la página está cachear un **trozo de plantilla** con la etiqueta `{% cache %}` de `django.templatetags.cache`. Recibe el tiempo, un nombre y, opcionalmente, valores de los que depende el fragmento:

```python
from django.template import engines
from django.core.cache.utils import make_template_fragment_key

plantilla = engines["django"].from_string(
    "{% load cache %}{% cache 300 lateral idioma %}{{ total }} productos{% endcache %}"
)
print(plantilla.render({"total": 5, "idioma": "es"}))  # => 5 productos
print(plantilla.render({"total": 99, "idioma": "es"}))  # => 5 productos
print(plantilla.render({"total": 99, "idioma": "en"}))  # => 99 productos

clave = make_template_fragment_key("lateral", ["es"])
print(clave.startswith("template.cache.lateral."))  # => True
cache.delete(clave)
print(plantilla.render({"total": 99, "idioma": "es"}))  # => 99 productos
```

La segunda vez, el `5` sale de la caché aunque el contexto dice `99`. Lo que no esté entre los argumentos de `{% cache %}` **no** forma parte de la clave: si el fragmento muestra algo del usuario, mete `request.user.id` en la lista o mostrarás a todos el fragmento del primero. Para invalidar desde Python, `make_template_fragment_key(nombre, valores)` reconstruye la clave exacta (`template.cache.<nombre>.<md5 de los valores>`).

## Ficheros estáticos: *finders* y `collectstatic`

Los **estáticos** (CSS, JavaScript, imágenes de la interfaz) son código: van en el repositorio. Los **media** los suben los usuarios: son datos. Cada tipo tiene su alias en `STORAGES`: `"staticfiles"` y `"default"`.

Los estáticos están repartidos entre las carpetas `static/` de cada app y las de `STATICFILES_DIRS`. Los ***finders*** (`django/contrib/staticfiles/finders.py`) los buscan: `FileSystemFinder` en `STATICFILES_DIRS` y `AppDirectoriesFinder` en las apps, por orden de `INSTALLED_APPS`. Gana el primero que lo encuentra, así que un fichero de tu proyecto puede sustituir a uno del admin con la misma ruta.

```python
from django.contrib.staticfiles import finders

ruta = finders.find("css/app.css")
print(ruta == f"{BASE}/assets/css/app.css")  # => True
print(finders.find("css/no-existe.css"))  # => None
```

En desarrollo, `runserver` los sirve directamente con los *finders*. En producción, nginx, WhiteNoise o un CDN sirven **una sola carpeta**, `STATIC_ROOT`, que llena `collectstatic`: recorre los *finders*, copia cada fichero al almacenamiento `"staticfiles"` y llama a su `post_process`.

```python
from io import StringIO
from django.core.management import call_command

salida = StringIO()
call_command("collectstatic", interactive=False, stdout=salida)
ultima = salida.getvalue().strip().splitlines()[-1]
print(ultima.replace(BASE, "<BASE>"))  # => 2 static files copied to '<BASE>/publicado', 2 post-processed.
```

## `ManifestStaticFilesStorage`: nombres con *hash*

Con `max-age` largo, el navegador no vuelve a pedir `app.css` en un año. Si despliegas un CSS nuevo, tus usuarios siguen con el viejo. La solución clásica es que **el nombre del fichero cambie cuando cambia su contenido**, así que la URL vieja puede cachearse para siempre y la nueva es otra URL. Eso hace `ManifestStaticFilesStorage` en su `post_process` (`HashedFilesMixin`, en `django/contrib/staticfiles/storage.py`):

```python
import json

publicado = sorted(os.listdir(f"{BASE}/publicado/css"))
print(publicado)  # => ['app.0d2a1acec002.css', 'app.css']
manifiesto = json.load(open(f"{BASE}/publicado/staticfiles.json"))
print(manifiesto["paths"])  # => {'css/app.css': 'css/app.0d2a1acec002.css', 'img/fondo.png': 'img/fondo.babf21f1533a.png'}
print(open(f"{BASE}/publicado/css/app.0d2a1acec002.css").read().strip())  # => body { background: url("../img/fondo.babf21f1533a.png"); }
```

Tres cosas a mirar:

- **El *hash*** son los 12 primeros caracteres del MD5 del contenido (`file_hash`), insertados antes de la extensión. Se conservan también los originales.
- **Reescribe las referencias dentro del CSS**: el `url("../img/fondo.png")` apunta ahora a la versión con *hash*. Para eso `post_process` procesa los ficheros en varias pasadas (hasta `max_post_process_passes = 5`), porque el *hash* del CSS depende del *hash* de la imagen que cita. Las expresiones regulares de `patterns` buscan `url()`, `@import` y `sourceMappingURL` en CSS y los `import` de módulos en JavaScript.
- **El manifiesto** `staticfiles.json` guarda la correspondencia. En ejecución, la etiqueta `{% static %}` no recalcula nada: busca el nombre en el manifiesto.

```python
from django.templatetags.static import static
from django.test import override_settings

print(static("css/app.css"))  # => /static/css/app.css
with override_settings(DEBUG=False):
    print(static("css/app.css"))  # => /static/css/app.0d2a1acec002.css
    try:
        static("css/olvidado.css")
    except ValueError as e:
        print(e)  # => Missing staticfiles manifest entry for 'css/olvidado.css'
```

Con `DEBUG=True`, `url()` devuelve el nombre sin *hash* (para que el desarrollo funcione sin `collectstatic`). Con `DEBUG=False` usa el manifiesto, y como `manifest_strict = True`, un fichero que no esté **lanza `ValueError`**, lo que convierte la plantilla en un error 500. Es el clásico "en local funciona y en producción da 500": olvidaste ejecutar `collectstatic` en el despliegue, o la plantilla cita un fichero que no existe. Hazlo parte del paso de construcción (en el `Dockerfile`, capítulo 26), nunca a mano.

Desde la 4.2 todo esto va en `STORAGES` (`STATICFILES_STORAGE` y `DEFAULT_FILE_STORAGE` se eliminaron en la 5.1). WhiteNoise (no instalado aquí) sirve `STATIC_ROOT` desde el propio Django con cabeceras de caché largas para los ficheros con *hash*.

## Ficheros subidos: `Storage` y `FileField`

Los ficheros de los usuarios pasan por el alias `"default"`, por defecto `FileSystemStorage` sobre `MEDIA_ROOT`. `Storage` (`django/core/files/storage/base.py`) define la interfaz (`save`, `open`, `delete`, `exists`, `url`…), y `default_storage` es un `LazyObject` que la resuelve al usarla. Guardar sobre un nombre existente **no sobrescribe**:

```python
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage

n1 = default_storage.save("facturas/f1.pdf", ContentFile(b"%PDF uno"))
n2 = default_storage.save("facturas/f1.pdf", ContentFile(b"%PDF dos"))
print(n1)  # => facturas/f1.pdf
print(n2 != n1, n2.startswith("facturas/f1_"), n2.endswith(".pdf"))  # => True True True
print(default_storage.url(n1))  # => /media/facturas/f1.pdf
```

`save()` llama a `get_available_name`, que mientras el nombre esté ocupado añade `_` y siete caracteres aleatorios antes de la extensión (`get_alternative_name`). Por eso **usa siempre el nombre que devuelve `save()`**, no el que le pasaste. Si de verdad quieres sobrescribir, `FileSystemStorage(allow_overwrite=True)` existe desde la 5.1.

El nombre que llega en una subida lo elige el cliente, y es una entrada hostil. `Storage` lo limpia en dos sitios: `generate_filename` y `get_valid_name` se quedan con el nombre base y quitan caracteres raros (`get_valid_filename`), y tanto ellos como `save()` rechazan las rutas con `..` (`SuspiciousFileOperation`):

```python
from django.core.exceptions import SuspiciousFileOperation

print(default_storage.generate_filename("mis fotos/vacaciones (1).jpg"))  # => mis fotos/vacaciones_1.jpg
try:
    default_storage.save("../../etc/passwd", ContentFile(b"x"))
except SuspiciousFileOperation as e:
    print(e)  # => Detected path traversal attempt in '../../etc/passwd'
```

En un modelo, `FileField` hace todo esto por ti: `upload_to` decide la carpeta (puede ser una función que reciba la instancia y el nombre original), y en la base de datos se guarda **solo el nombre relativo**, nunca el contenido. Con un formulario o un *serializer*, el fichero llega en `request.FILES` (capítulo 3) como `UploadedFile`:

```python
import uuid
from django.core.files.uploadedfile import SimpleUploadedFile

def ruta_avatar(instancia, nombre):
    extension = os.path.splitext(nombre)[1].lower()
    return f"avatares/{instancia.usuario}/{uuid.uuid4().hex}{extension}"

class Perfil(models.Model):
    usuario = models.CharField(max_length=50)
    avatar = models.FileField(upload_to=ruta_avatar)

    class Meta:
        app_label = "tienda"

with connection.schema_editor() as editor:
    editor.create_model(Perfil)

subida = SimpleUploadedFile("Mi Foto.PNG", b"\x89PNG...", content_type="image/png")
perfil = Perfil.objects.create(usuario="ana", avatar=subida)
fila = Perfil.objects.values_list("avatar", flat=True).get()
print(fila.startswith("avatares/ana/"), fila.endswith(".png"), len(fila))  # => True True 49
print(perfil.avatar.url == f"/media/{fila}", perfil.avatar.size)  # => True 7
```

Generar el nombre con `uuid4` en `upload_to` evita colisiones y, sobre todo, que las URLs sean adivinables. Aun así, **`MEDIA_URL` es público**: quien tenga la URL descarga el fichero. Para ficheros privados (facturas, documentos de identidad), no los sirvas desde `MEDIA_URL`: sírvelos desde una vista que compruebe permisos, delegando el envío en nginx con `X-Accel-Redirect`, o usa URLs firmadas que caducan.

Tres reglas más para producción:

- **Django no sirve `MEDIA_ROOT` en producción.** El `static()` de `django.conf.urls.static` solo funciona con `DEBUG=True`.
- **Con varios servidores, el disco local no sirve.** Usa S3 o compatible con `django-storages` (no instalado aquí), que implementa la misma interfaz `Storage`: tu código no cambia.
- **En los tests**, `InMemoryStorage` (desde la 4.2) evita llenar el disco: ponlo en el alias `"default"` con `override_settings(STORAGES=...)`.

Y valida el contenido, no solo el nombre: `content_type` lo manda el cliente y puede mentir.

## Resumen

- `CACHES` y `STORAGES` siguen el patrón de alias con *backends* intercambiables. `cache` y `default_storage` son *proxies* perezosos al alias por defecto.
- Las claves reales son `prefijo:versión:clave`. Los valores se guardan con `pickle`, así que recuperas copias. `LocMemCache` es por proceso: en producción, Redis o Memcached.
- Para cachear datos, *cache-aside* con `get_or_set`. Invalida con caducidad corta, borrando al escribir (cuidado: `update()` no envía señales) o con claves versionadas.
- `cache_page` guarda la respuesta entera con una clave que depende de la URL completa y de las cabeceras de `Vary`. Solo para páginas iguales para todos; lo personal, con `Vary`, `private` o fragmentos.
- `{% cache %}` cachea trozos de plantilla, y la clave solo incluye los valores que le pases.
- `collectstatic` usa los *finders* para copiar los estáticos a `STATIC_ROOT`. `ManifestStaticFilesStorage` añade el *hash* del contenido al nombre, reescribe las referencias del CSS y guarda `staticfiles.json`. Sin manifiesto, `{% static %}` da error con `DEBUG=False`.
- `Storage.save()` no sobrescribe (añade un sufijo aleatorio), limpia el nombre y rechaza `..`. Usa el nombre que devuelve, genera nombres no adivinables y no sirvas ficheros privados desde `MEDIA_URL`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Con cuatro workers de gunicorn y <code>LocMemCache</code>, un administrador cambia un precio y la señal <code>post_save</code> borra la clave. ¿Qué ven los usuarios durante los cinco minutos siguientes?</summary>

Depende del *worker* que les toque. La señal se ejecutó en el proceso que atendió al administrador, así que solo **ese** *worker* borró su copia; los otros tres siguen sirviendo el precio viejo hasta que caduque. Al recargar, el precio salta de un valor a otro: parece un bug aleatorio.

`LocMemCache` solo es correcta cuando a nadie le importa que cada proceso tenga su copia (un cálculo puro que nunca se invalida). Para invalidar entre procesos hace falta Redis o Memcached, y por lo mismo, `incr` y `add` en `LocMemCache` no limitan nada entre *workers*.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una función <code>cachear(timeout)</code>, un decorador para funciones con argumentos simples que use claves seguras para Memcached y una generación para invalidar.</summary>

La clave combina el nombre de la función, la generación y un *hash* de los argumentos, para que sea corta y sin espacios aunque los argumentos sean textos largos:

```python
import hashlib, functools

def cachear(timeout=300):
    def decorador(func):
        gen_key = f"gen:{func.__qualname__}"

        def clave(args, kwargs):
            datos = repr((args, sorted(kwargs.items()))).encode()
            gen = cache.get_or_set(gen_key, 1, timeout=None)
            return f"fn:{func.__qualname__}:g{gen}:{hashlib.sha256(datos).hexdigest()[:32]}"

        @functools.wraps(func)
        def envoltorio(*args, **kwargs):
            return cache.get_or_set(clave(args, kwargs), lambda: func(*args, **kwargs), timeout)

        def invalidar():
            try:
                cache.incr(gen_key)
            except ValueError:
                cache.set(gen_key, 1, timeout=None)

        envoltorio.invalidar = invalidar
        return envoltorio
    return decorador

llamadas = []

@cachear(timeout=60)
def buscar(texto):
    llamadas.append(texto)
    return texto.upper()

print(buscar("zapatillas de correr"), buscar("zapatillas de correr"), len(llamadas))  # => ZAPATILLAS DE CORRER ZAPATILLAS DE CORRER 1
buscar.invalidar()
print(buscar("zapatillas de correr"), len(llamadas))  # => ZAPATILLAS DE CORRER 2
```

Limitación: `repr` solo da claves estables para tipos simples; con objetos sin `__repr__` propio entraría la dirección de memoria y nunca acertarías.
</details>

<details class="ej" markdown="1">
<summary>3. Tras un despliegue, la home da error 500 solo en producción con <code>ValueError: Missing staticfiles manifest entry for 'js/app.js'</code>. En local funciona. ¿Qué ha pasado y cómo lo evitas?</summary>

En local tienes `DEBUG=True`, y `HashedFilesMixin._url` devuelve el nombre sin *hash* sin mirar el manifiesto. En producción, con `DEBUG=False`, `{% static "js/app.js" %}` busca la entrada en `staticfiles.json`, y como `manifest_strict = True`, la ausencia lanza `ValueError`. Las causas habituales:

1. **No se ejecutó `collectstatic`** en este despliegue, o se ejecutó en otra imagen: el manifiesto es viejo.
2. **El fichero no existe con ese nombre**: un error de mayúsculas (en macOS funciona, en Linux no) o un fichero del *build* de frontend que no llegó a `STATICFILES_DIRS`.

Para evitarlo, ejecuta `collectstatic --noinput` al construir la imagen, no a mano, y añade un test con `override_settings(DEBUG=False)` que renderice las plantillas principales tras un `collectstatic` en una carpeta temporal, como en este capítulo. No pongas `manifest_strict = False`: cambiarías el 500 por una URL sin *hash* que el navegador cacheará mal.
</details>
