# Qué es Django y en qué se diferencia de FastAPI

Con FastAPI montas tu propio framework: eliges servidor, ORM, sistema de migraciones, validación, autenticación y gestor de tareas, y los unes con dependencias. Con Django la conversación empieza al revés: casi todo eso ya viene dentro, conectado de una manera concreta, y tu trabajo consiste en encajar tu código en los huecos que deja. Eso es muy cómodo mientras entiendes la forma de esos huecos, y muy frustrante cuando no: un `AppRegistryNotReady` al importar un modelo, un middleware que nunca ve la excepción de tu vista, una consulta que se ejecuta cuando menos te lo esperas.

Este capítulo es el mapa del libro: qué piezas forman Django y cómo se organizan, cómo arrancarlo dentro de un solo script (así funcionan todos los ejemplos), el recorrido de una petición de principio a fin y en qué se parece a FastAPI y SQLAlchemy. Cerramos con las versiones y con cómo leer su código fuente.

## Un framework con las baterías puestas

Django nació en la redacción de un periódico y se publicó en 2005, y se nota: estaba pensado para sacar webs con base de datos, formularios y panel de administración en días. De ahí su lema, *batteries included*. Comparado con FastAPI, que delega casi todo en otros proyectos (Starlette, Pydantic, Uvicorn; capítulo 1 de *FastAPI por dentro*), Django es un único paquete que trae:

- **Su propio ORM**, con migraciones automáticas (parte II).
- **Un motor de plantillas** y **formularios** con validación (capítulos 15 y 16).
- **El admin**: una interfaz de gestión generada a partir de tus modelos (capítulo 17).
- **Usuarios, sesiones, permisos** y protección **CSRF**, **XSS** y *clickjacking* de serie (capítulos 18 y 19).
- **Caché, ficheros estáticos, correo, traducciones**, una **API de tareas** (desde la 6.0) y un **cliente de pruebas** (capítulos 23 a 25).

Y para todo eso necesita muy poco de fuera:

```python
from importlib.metadata import requires, version

print(version("django"))  # => 6.1.3
print([r for r in requires("django") if "extra" not in r and "win32" not in r])  # => ['asgiref>=3.9.1', 'sqlparse>=0.5.0']
```

`asgiref` hace de puente entre el mundo síncrono y el asíncrono (capítulo 6) y `sqlparse` solo formatea SQL para mostrarlo. Los drivers de base de datos los instalas tú según el motor.

La otra cara es que las baterías **están conectadas entre sí**: el admin usa el ORM, los formularios y la autenticación, que a su vez usa las sesiones. Cambiar una pieza es posible, pero no tan barato como en FastAPI.

## Proyecto y apps

Un **proyecto** es la configuración de un sitio concreto. Es lo que genera `django-admin startproject config .`:

```text
manage.py           ← la línea de órdenes del proyecto (capítulo 2)
config/
    settings.py     ← los ajustes: apps instaladas, base de datos, middleware…
    urls.py         ← la URLconf raíz (capítulo 4)
    wsgi.py         ← el punto de entrada para servidores WSGI (capítulo 3)
    asgi.py         ← el punto de entrada para servidores ASGI (capítulo 3)
```

Una **app** es un paquete de Python reutilizable con una parte del dominio: sus modelos, migraciones, vistas, admin y plantillas. Es lo que genera `python manage.py startapp tienda`:

```text
tienda/
    apps.py         ← la clase AppConfig: nombre, etiqueta, ready() (capítulo 2)
    models.py       ← los modelos (capítulo 7)
    migrations/     ← las migraciones (capítulo 13)
    admin.py  views.py  tests.py
```

Una app no existe para Django hasta que aparece en `INSTALLED_APPS`. Esa lista decide qué modelos existen, qué tablas crean las migraciones y dónde se buscan plantillas, comandos y estáticos, y en qué orden. El propio Django está hecho de apps: `django.contrib.auth` o `django.contrib.admin` son apps como la tuya.

Lo más parecido en FastAPI sería un `APIRouter` con sus modelos y su carpeta de Alembic, con una diferencia de fondo: allí tú importas e incluyes las piezas; aquí las descubre el framework recorriendo `INSTALLED_APPS` al arrancar (capítulo 2).

## Django en un solo fichero

Normalmente Django lee su configuración del módulo que indica la variable de entorno `DJANGO_SETTINGS_MODULE`. Los ejemplos del libro usan la otra vía oficial, `settings.configure()`, que recibe los ajustes como argumentos. La app de ejemplo, `tienda`, ni siquiera existe en disco: se registra en `sys.modules`, donde Python busca antes de ir al sistema de ficheros (capítulo 17 de *Python por dentro*).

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
    DEBUG=True,
    SECRET_KEY="solo-para-ejemplos",
    ALLOWED_HOSTS=["testserver"],
    INSTALLED_APPS=["django.contrib.contenttypes", "django.contrib.auth", "tienda.apps.TiendaConfig"],
    DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}},
    ROOT_URLCONF=__name__,          # las urlpatterns se definen más abajo, en este mismo script
    MIDDLEWARE=[],
)
django.setup()
```

Tres detalles, que desarrolla el capítulo 2:

- `settings.configure()` solo se puede llamar **una vez** por proceso; una segunda llamada lanza `RuntimeError("Settings already configured.")`.
- `django.setup()` es el arranque de verdad: configura el *logging* y **carga las apps** de `INSTALLED_APPS`, en orden. Antes de esa llamada no puedes definir modelos.
- `ROOT_URLCONF=__name__` indica que las rutas están en la variable `urlpatterns` de este mismo módulo. Django no la busca hasta la primera petición.

Después del arranque, el **registro de apps** ya sabe qué hay instalado:

```python
from django.apps import apps

print([a.label for a in apps.get_app_configs()])  # => ['contenttypes', 'auth', 'tienda']
print(apps.get_app_config("auth").name)  # => django.contrib.auth
print(apps.ready)  # => True
```

Fíjate en la diferencia entre `name` (la ruta del paquete, `django.contrib.auth`) y `label` (el identificador corto, `auth`). La etiqueta es la que aparece en los nombres de tabla (`auth_user`), en las migraciones y en las referencias como `"auth.User"`, y tiene que ser única en el proyecto.

## Un modelo y una consulta

Para el recorrido nos hace falta un modelo. En un proyecto real crearías la tabla con `makemigrations` y `migrate`; aquí la crea directamente el *schema editor*, la pieza que usan las migraciones por dentro (capítulo 13):

```python
from django.db import connection, models

class Producto(models.Model):
    nombre = models.CharField(max_length=100)
    precio = models.DecimalField(max_digits=8, decimal_places=2)

    class Meta:
        app_label = "tienda"

with connection.schema_editor() as editor:
    editor.create_model(Producto)

p = Producto(nombre="Teclado", precio="49.90")
p.save()
print(p.pk, Producto.objects.count())  # => 1 1
print(Producto._meta.db_table)  # => tienda_producto
```

Es el estilo **active record**: el objeto sabe guardarse (`p.save()`) y la clase lleva un *manager* (`Producto.objects`) del que salen las consultas. En SQLAlchemy el objeto no sabe nada de la base de datos: lo añades a una `Session`, con su unidad de trabajo y su mapa de identidad, y ella decide cuándo escribir (capítulo 15 de *SQLAlchemy y Pydantic*). Django no tiene sesión: cada `save()` es un `INSERT` o un `UPDATE` inmediato, y dos consultas que devuelven la misma fila te dan **dos objetos distintos**:

```python
a = Producto.objects.get(pk=1)
b = Producto.objects.get(pk=1)
print(a == b, a is b)  # => True False
```

`a == b` es `True` porque `Model.__eq__` compara clase y clave primaria, no identidad. No hay mapa de identidad que los unifique: si cambias `a.precio` y guardas, `b` sigue con el precio viejo hasta que lo recargues con `b.refresh_from_db()`. Es más simple en una petición corta y más peligroso cuando varios trozos de código manejan «el mismo» objeto (parte II).

## El viaje de una petición

Esta sección hace de índice. Montamos una vista, una URL, un middleware que deja traza y dos receptores de señales, y lanzamos una petición con el cliente de pruebas de Django, que la construye como un servidor WSGI pero sin red (capítulo 25):

```python
from django.core.signals import request_finished, request_started
from django.http import JsonResponse
from django.test import Client, override_settings
from django.urls import path

traza = []

def espia(get_response):              # fábrica: se llama una vez, al cargar el middleware
    def middleware(request):          # se llama en cada petición
        traza.append("middleware: entra")
        respuesta = get_response(request)
        traza.append("middleware: sale")
        return respuesta
    return middleware

def detalle(request, pk):
    traza.append(f"vista: pk={pk!r}")
    p = Producto.objects.get(pk=pk)
    return JsonResponse({"nombre": p.nombre, "precio": str(p.precio)})

urlpatterns = [path("productos/<int:pk>/", detalle)]

request_started.connect(lambda **kw: traza.append("señal: request_started"), weak=False)
request_finished.connect(lambda **kw: traza.append("señal: request_finished"), weak=False)

with override_settings(MIDDLEWARE=["__main__.espia"]):
    r = Client().get("/productos/1/")
print(r.status_code, r.json())  # => 200 {'nombre': 'Teclado', 'precio': '49.90'}
print(traza[:2])  # => ['señal: request_started', 'middleware: entra']
print(traza[2:])  # => ['vista: pk=1', 'middleware: sale', 'señal: request_finished']
```

Detrás de esa traza pasa esto, y cada paso tiene su capítulo:

1. **El servidor** (gunicorn, uvicorn, Granian, o `runserver` en desarrollo) llama a `application` en `wsgi.py` o `asgi.py`: un `WSGIHandler` o un `ASGIHandler` creado por `get_wsgi_application()`/`get_asgi_application()`, que antes llaman a `django.setup()` (capítulos 2 y 3).
2. **El *handler*** emite la señal `request_started` y construye un `HttpRequest` (un `WSGIRequest` o un `ASGIRequest`). La petición es perezosa: no lee el cuerpo ni analiza el formulario hasta que alguien lo pide (capítulo 3).
3. **La cadena de middleware**, construida una sola vez al crear el *handler*, envuelve todo lo demás como capas de cebolla. Cada middleware recibe el siguiente como `get_response` (capítulo 3).
4. **El *resolver*** busca la ruta en la URLconf raíz, convierte `<int:pk>` en el entero `1` y devuelve la vista con sus argumentos (capítulo 4).
5. **La vista**, que es una función o una clase convertida en función (capítulo 5), síncrona o asíncrona (capítulo 6), hace su trabajo.
6. **El ORM** traduce `Producto.objects.get(pk=1)` a SQL al evaluarlo (capítulos 7 a 11), sobre una conexión por hilo que Django cierra o reutiliza según `CONN_MAX_AGE`, escuchando precisamente `request_started` y `request_finished` (capítulo 12).
7. **La respuesta** vuelve por la cadena de middleware en orden inverso, el *handler* la convierte en estado, cabeceras y cuerpo para el servidor y, cuando el servidor la cierra, se emite `request_finished` (capítulo 3).

Eso es la parte I. La II abre el ORM; la III, la web con HTML (plantillas, formularios, admin, autenticación, seguridad); la IV, las APIs con DRF y Ninja; y la V, tareas, caché, tests y producción.

Fíjate también en que **no hay inyección de dependencias**: la vista recibe `request` y los argumentos de la URL, nada más. Lo que en FastAPI pedirías con `Depends` aquí cuelga de la petición (`request.user`, que pone un middleware; capítulo 18) o es un objeto global (`settings`, `connection`, el *manager*).

## Django frente a FastAPI

Con el recorrido delante, las diferencias se ven mejor:

| | FastAPI | Django |
|---|---|---|
| Protocolo de origen | ASGI, async primero | WSGI, síncrono primero; ASGI y vistas `async` desde la 3.x |
| Vistas | funciones con parámetros tipados | `vista(request, **kwargs)` que devuelve un `HttpResponse` |
| Validación de entrada | Pydantic, a partir de la firma | formularios (capítulo 16) o *serializers* de DRF (capítulo 20); Pydantic con Ninja (capítulo 21) |
| Base de datos | lo que elijas (SQLAlchemy, normalmente) | su ORM *active record*, sin sesión |
| Contexto de la petición | `Depends` | atributos de `request` y objetos globales |
| Configuración | lo que elijas (pydantic-settings) | `settings`, un objeto global perezoso |
| Errores | excepciones que suben hasta los manejadores | cada capa convierte excepciones en respuestas (capítulo 3) |
| OpenAPI | automático | no viene de serie (DRF con extensiones, o Ninja) |

Dos matices importantes, porque son los que más confunden al pasar de un mundo a otro.

El primero es el **async**. En FastAPI, un `async def` corre en el bucle de eventos y un `def` en el *pool* de hilos (capítulo 4 de *FastAPI por dentro*). En Django la vista puede ser de los dos tipos, pero el núcleo sigue siendo síncrono: los métodos `aget`, `acount` y compañía del ORM son, por dentro, llamadas síncronas lanzadas en un hilo con `sync_to_async`. Cada salto entre el mundo síncrono y el asíncrono cuesta, y bajo WSGI una vista `async` no gana nada (capítulo 6).

El segundo es **dónde vive el estado**. FastAPI te empuja a pasar las cosas explícitamente; Django te da objetos globales (`settings`, `connection`, `apps`). Es cómodo, pero el orden de arranque importa y, para cambiar un ajuste en un test, hay que usar `override_settings`, como arriba, para que se enteren los componentes que lo cachean (los dos, en el capítulo 2).

En código generado por IA, estas dos diferencias explican muchos errores: vistas `async` que llaman al ORM síncrono y revientan con `SynchronousOnlyOperation`, y asignaciones `settings.ALGO = ...` en tiempo de ejecución.

## Versiones, LTS y el nuevo calendario

Django publica una versión de funcionalidades cada unos ocho meses, con el esquema `A.B`, y cada tres versiones una es **LTS** (*long-term support*), con unos tres años de parches de seguridad. Las demás reciben arreglos durante unos ocho meses y seguridad unos meses más. A día de hoy (finales de 2026):

| Versión | Salió | Soporte | Python |
|---|---|---|---|
| 5.2 LTS | abril de 2025 | seguridad hasta abril de 2028 | 3.10–3.14 (la última con 3.10 y 3.11) |
| 6.0 | diciembre de 2025 | seguridad hasta abril de 2027 | 3.12–3.14 |
| 6.1 | agosto de 2026 | arreglos hasta abril de 2027, seguridad hasta diciembre de 2027 | 3.12–3.15 (la 3.15 desde la 6.1.3) |

La siguiente es la **6.2 LTS**, prevista para abril de 2027. El libro usa la 6.1.3 e indica lo que es reciente («desde la 5.1», «nuevo en la 6.1»), porque en la 5.2 LTS no lo tendrás.

A partir de 2028 el calendario cambia. La **DEP 20**, aprobada en agosto de 2026, pasa a **una versión al año, numerada por el año** (`2028.0`, `2029.0`…), con tres años de soporte cada una. Lo que iba a ser la 7.0 será la 2028. Ya se nota en el código: las advertencias de obsolescencia que antes se llamaban `RemovedInDjango70Warning` ahora se llaman `RemovedInDjango2028Warning`, y el nombre antiguo se conserva como alias:

```python
from django.utils import deprecation

print(deprecation.RemovedInDjango70Warning is deprecation.RemovedInDjango2028Warning)  # => True
print(deprecation.RemovedInDjango2028Warning.__mro__[1].__name__)  # => PendingDeprecationWarning
```

Lo que te protege al actualizar es la política de obsolescencia: una API pública que se va a quitar avisa primero durante al menos dos versiones. Ejecuta los tests con `python -Wd` antes de saltar de versión: lo que hoy es un aviso será un error mañana.

## Cómo leer el código de Django

Leer el código fuente es la forma más rápida de resolver un «¿por qué hace esto?», y Django se lee bien: es Python puro, sin extensiones en C, y con comentarios generosos. Está donde lo instaló tu entorno:

```python
import inspect
from pathlib import Path
from django.core.handlers.base import BaseHandler

raiz = Path(django.__file__).parent
print(sorted(p.name for p in raiz.iterdir() if p.is_dir() and not p.name.startswith("_"))[:8])  # => ['apps', 'conf', 'contrib', 'core', 'db', 'dispatch', 'forms', 'http']
print(Path(inspect.getsourcefile(BaseHandler)).relative_to(raiz).as_posix())  # => core/handlers/base.py
```

El mapa de paquetes que vas a visitar en el libro:

- `conf/` (`settings` y `global_settings.py`), `apps/` (el registro) y `core/management/` (los comandos): capítulo 2.
- `core/handlers/` (`WSGIHandler`, `ASGIHandler`, la cadena de middleware) y `http/` (petición y respuesta): capítulo 3.
- `urls/` y `views/`: capítulos 4 y 5.
- `db/models/`: el ORM. Dentro, `query.py` (el `QuerySet`), `sql/query.py` (el árbol de la consulta) y `sql/compiler.py` (de ese árbol a SQL). Parte II.
- `db/migrations/`: capítulo 13; `template/`, `forms/` y `contrib/`: parte III.

Una advertencia para todo el libro: **lo documentado es la API pública; lo demás puede cambiar**. `get_wsgi_application()` está documentado, y su docstring dice que existe precisamente para no convertir `WSGIHandler` en API pública. Cuando veas `BaseHandler._middleware_chain` o `Query.where`, es para entender el mecanismo: si un nombre empieza por `_` o no está en la documentación de referencia, no dependas de él en producción.

Y cuando algo cambie entre versiones, las notas de versión (*release notes*) explican qué y por qué, con enlaces a los *tickets* donde se discutió.

## Resumen

- Django es un framework con las **baterías puestas**: ORM, migraciones, plantillas, formularios, admin, autenticación y seguridad en un solo paquete, con solo `asgiref` y `sqlparse` como dependencias.
- Un **proyecto** es la configuración de un sitio (`settings`, URLconf raíz, `wsgi.py`/`asgi.py`); una **app** es un paquete reutilizable con modelos y migraciones, que solo existe si está en `INSTALLED_APPS`.
- Cada app tiene un `name` (ruta del paquete) y un `label` (identificador corto y único que aparece en tablas y referencias).
- `settings.configure()` + `django.setup()` permite usar Django en un único script; así funcionan los ejemplos del libro.
- El ORM es **active record** y **sin sesión**: `save()` escribe al momento y dos consultas a la misma fila dan dos objetos distintos.
- Una petición recorre servidor → *handler* → `HttpRequest` → middleware → *resolver* → vista → ORM → respuesta → middleware → servidor, con las señales `request_started` y `request_finished` en los extremos.
- No hay inyección de dependencias: el contexto vive en `request` y en objetos globales como `settings`.
- Hay una LTS cada tres versiones (5.2 ahora, 6.2 en abril de 2027); desde 2028, una versión al año numerada por el año (DEP 20).
- Lee el código en `django/`: lo documentado es público; lo que empieza por `_` o no está documentado puede cambiar.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Qué diferencia hay entre <code>name</code> y <code>label</code> en una <code>AppConfig</code>? ¿Por qué Django exige que el <code>label</code> sea único y no le basta con el <code>name</code>?</summary>

`name` es la ruta completa del paquete de Python (`django.contrib.auth`); `label` es un identificador corto (`auth`) que, si no lo defines, Django toma de la última parte del `name`. El `name` ya es único por construcción (dos paquetes no pueden tener la misma ruta), pero el `label` es el que se usa **fuera de Python**: en los nombres de tabla (`auth_user`), en las migraciones (`dependencies = [("auth", "0012_…")]`), en las referencias perezosas a modelos (`"auth.User"`) y en `apps.get_app_config("auth")`.

Por eso dos apps con el mismo último componente chocan aunque sus paquetes sean distintos:

```python
from django.apps.registry import Apps
from django.core.exceptions import ImproperlyConfigured

class OtraAuth(AppConfig):
    name = "tienda"     # otro paquete…
    label = "auth"      # …con la misma etiqueta que django.contrib.auth
    path = "."

try:
    Apps(installed_apps=["django.contrib.auth", OtraAuth("tienda", modulo)])
except ImproperlyConfigured as e:
    print(e)  # => Application labels aren't unique, duplicates: auth
```

`Apps(installed_apps=...)` crea un registro independiente del global, como hacen las migraciones con sus modelos históricos (capítulo 13); la comprobación está en `Apps.populate`. La solución es definir un `label` propio en tu `AppConfig` antes de crear migraciones: cambiarlo después obliga a renombrar tablas.
</details>

<details class="ej" markdown="1">
<summary>2. Añade al ejemplo de «El viaje de una petición» un segundo middleware y comprueba en qué orden entran y salen. ¿Qué relación hay con el orden de <code>MIDDLEWARE</code>?</summary>

Basta con una fábrica parametrizable que genere middlewares con nombre:

```python
def fabrica(nombre):
    def mw_factory(get_response):
        def mw(request):
            traza.append(f"{nombre} entra")
            r = get_response(request)
            traza.append(f"{nombre} sale")
            return r
        return mw
    return mw_factory

exterior = fabrica("exterior")
interior = fabrica("interior")

traza.clear()
with override_settings(MIDDLEWARE=["__main__.exterior", "__main__.interior"]):
    Client().get("/productos/1/")
print([t for t in traza if "señal" not in t])  # => ['exterior entra', 'interior entra', 'vista: pk=1', 'interior sale', 'exterior sale']
```

El primero de la lista es la capa **más externa**: ve la petición antes que nadie y la respuesta después de todos, como en Starlette (capítulo 18 de *FastAPI por dentro*). Por eso el orden de `MIDDLEWARE` importa: `AuthenticationMiddleware` va **después** de `SessionMiddleware`, porque lee la sesión que este deja en `request`. El capítulo 3 enseña cómo se construye esa cebolla.
</details>

<details class="ej" markdown="1">
<summary>3. Una función de un proyecto hace <code>a = Producto.objects.get(pk=1)</code>, la pasa a un servicio que hace <code>Producto.objects.get(pk=1)</code> otra vez, cambia el precio y guarda; luego la función guarda <code>a</code> para actualizar el nombre. ¿Qué precio queda en la base de datos? ¿Cómo lo arreglas?</summary>

Queda el precio **viejo**: `a` y el objeto del servicio son dos instancias independientes de la misma fila, y `save()` escribe por defecto **todas** las columnas con los valores que tiene la instancia en memoria.

```python
a = Producto.objects.get(pk=1)
servicio = Producto.objects.get(pk=1)
servicio.precio = "39.90"
servicio.save()

a.nombre = "Teclado mecánico"
a.save()                                   # escribe nombre… y el precio viejo
print(Producto.objects.get(pk=1).precio)  # => 49.90
```

En SQLAlchemy esto no pasaría dentro de una misma sesión: el mapa de identidad devolvería el mismo objeto a los dos, y el *flush* solo escribiría las columnas modificadas (capítulo 15 de *SQLAlchemy y Pydantic*). En Django tienes tres arreglos, de más local a más robusto:

- Guardar solo lo que cambiaste: `a.save(update_fields=["nombre"])` genera un `UPDATE` con esa columna.
- Recargar antes de tocar: `a.refresh_from_db()`.
- Si hay concurrencia real entre peticiones, no basta con nada de lo anterior: necesitas `F()`, `select_for_update()` o una transacción con el nivel adecuado (capítulo 11).

```python
a.refresh_from_db()
servicio.precio = "39.90"
servicio.save(update_fields=["precio"])
a.nombre = "Teclado"
a.save(update_fields=["nombre"])
print(Producto.objects.values_list("nombre", "precio").get(pk=1))  # => ('Teclado', Decimal('39.90'))
```

Es un patrón frecuente en código generado por IA: cargar el objeto «por si acaso» y guardarlo entero. En una revisión, cada `save()` sin `update_fields` sobre un objeto cargado hace rato merece una pregunta.
</details>
