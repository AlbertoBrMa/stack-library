# El arranque

En FastAPI, el arranque es tu código: creas `app`, incluyes routers, y lo que pase al importar cada módulo lo decides tú. En Django hay una fase previa que no ves: antes de que exista ningún modelo, Django lee los ajustes, recorre `INSTALLED_APPS`, importa cada app y sus modelos en un orden concreto y avisa a cada app de que ya puede terminar de prepararse. Si tu código se adelanta a esa secuencia, aparecen los errores más desconcertantes de Django: `AppRegistryNotReady`, `Requested setting…`, imports circulares entre apps o señales que nunca se disparan.

En este capítulo vas a ver esa secuencia por dentro: el proxy perezoso `settings`, `django.setup()` y las tres fases de `Apps.populate()`, qué debe y qué no debe hacer `AppConfig.ready()`, y qué pasa entre que escribes `python manage.py migrate` y se ejecuta el comando.

## Una app de verdad, en disco

Aquí no basta con módulos falsos en `sys.modules`: queremos ver qué se importa y cuándo. El primer bloque escribe en el directorio de trabajo un proyecto mínimo, con `config/settings.py` y una app `tienda`. Cada fichero anota en una lista compartida (el módulo `bitacora`) cuándo se ejecuta:

```python
import os, sys
from pathlib import Path

sys.path.insert(0, os.getcwd())                 # el script se ejecuta con python -I
os.environ.pop("DJANGO_SETTINGS_MODULE", None)  # empezamos sin configurar nada

def escribe(ruta, texto):
    p = Path(ruta)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(texto, encoding="utf-8")

escribe("bitacora.py", "eventos = []\n")
escribe("config/__init__.py", "")
escribe("config/settings.py", '''
import bitacora
bitacora.eventos.append("config/settings.py")
SECRET_KEY = "solo-para-ejemplos"
DEBUG = True
INSTALLED_APPS = ["django.contrib.contenttypes", "django.contrib.auth", "tienda"]
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
TIME_ZONE = "Europe/Madrid"
recargo = 10   # en minúsculas: Django lo ignora
''')
escribe("tienda/__init__.py", 'import bitacora\nbitacora.eventos.append("tienda/__init__.py")\n')
escribe("tienda/apps.py", '''
import bitacora
from django.apps import AppConfig, apps
bitacora.eventos.append("tienda/apps.py")

class TiendaConfig(AppConfig):
    name = "tienda"

    def ready(self):
        bitacora.eventos.append(f"ready(): models_ready={apps.models_ready}")
''')
escribe("tienda/models.py", '''
import bitacora
from django.apps import apps
from django.db import models
bitacora.eventos.append(f"tienda/models.py: apps_ready={apps.apps_ready} models_ready={apps.models_ready}")

class Producto(models.Model):
    nombre = models.CharField(max_length=100)
    stock = models.IntegerField(default=0)
''')
import bitacora
```

Es exactamente la estructura que generan `startproject` y `startapp` (capítulo 1), reducida a lo imprescindible.

## `settings`: un proxy perezoso

`from django.conf import settings` no lee ningún fichero. Lo que importas es una instancia de `LazySettings`, una subclase de `LazyObject` (en `django/utils/functional.py`): un objeto que guarda el objeto real en `_wrapped` y, mientras no exista, tiene ahí el centinela `empty`. Hasta que alguien pide un ajuste, no hay ajustes:

```python
from django.conf import settings

print(repr(settings), settings.configured)  # => <LazySettings [Unevaluated]> False
try:
    settings.DEBUG
except Exception as e:
    print(type(e).__name__, str(e).split(",")[0])  # => ImproperlyConfigured Requested setting DEBUG
```

La pereza resuelve un problema de orden: medio Django hace `from django.conf import settings` al importarse, y si eso leyera la configuración, no podrías importar nada sin tenerla lista.

Ese primer acceso pasa por `LazySettings.__getattr__`, en `django/conf/__init__.py`. Si `_wrapped` está vacío, llama a `_setup()`, que lee la variable de entorno `DJANGO_SETTINGS_MODULE` y crea un `Settings(nombre_del_modulo)`. La clase `Settings` hace tres cosas:

1. Copia todos los ajustes en **mayúsculas** de `django/conf/global_settings.py`, los valores por defecto.
2. Importa tu módulo con `importlib.import_module` y copia encima sus atributos en mayúsculas, apuntando cuáles has definido tú en `_explicit_settings`.
3. Valida algunos (`INSTALLED_APPS` o `ALLOWED_HOSTS` tienen que ser listas o tuplas) y, si hay `TIME_ZONE`, la escribe en `os.environ["TZ"]` y llama a `time.tzset()`.

```python
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"

print(settings.DEBUG, repr(settings))  # => True <LazySettings "config.settings">
print(settings.LANGUAGE_CODE, settings.is_overridden("LANGUAGE_CODE"))  # => en-us False
print(hasattr(settings, "recargo"), os.environ["TZ"])  # => False Europe/Madrid
print("DEBUG" in settings.__dict__, "ALLOWED_HOSTS" in settings.__dict__)  # => True False
```

Cuatro consecuencias:

- **Solo cuentan las mayúsculas.** `recargo = 10` es una variable del módulo que Django no copia.
- **Lo que no defines, existe igualmente.** `LANGUAGE_CODE` vale `"en-us"` porque viene de `global_settings`; `is_overridden()` te dice si lo pusiste tú (es lo que usa `manage.py diffsettings`).
- **El arranque afecta a todo el proceso.** Sin `TIME_ZONE` se usa `"America/Chicago"`, y Django lo escribe en la variable `TZ`: cambia la hora local de cualquier otra librería del proceso.
- **Cada ajuste se cachea** en el `__dict__` del proxy al leerlo. `override_settings` (capítulo 25) sustituye `_wrapped` entero y emite la señal `setting_changed`, porque hay componentes que leyeron un ajuste y lo guardaron, y solo se enteran así. Asignar `settings.ALGO = ...` en tiempo de ejecución no avisa a nadie.

La otra vía es `settings.configure(**ajustes)`, que usamos en el resto del libro: en vez de un `Settings`, mete en `_wrapped` un `UserSettingsHolder` que responde con tus valores y, para lo que falte, con `global_settings`. Solo se puede llamar mientras `_wrapped` esté vacío; si ya se leyó algún ajuste, lanza `RuntimeError("Settings already configured.")`. A diferencia de pydantic-settings (capítulo 7 de *SQLAlchemy y Pydantic*), no valida tipos ni lee el entorno: eso lo haces tú en `settings.py` (capítulo 26).

## Antes de tiempo: `AppRegistryNotReady`

Con los ajustes ya cargados, intentemos importar el modelo sin haber arrancado Django:

```python
from django.core.exceptions import AppRegistryNotReady

try:
    from tienda.models import Producto
except AppRegistryNotReady as e:
    print(e)  # => Apps aren't loaded yet.
print(bitacora.eventos)  # => ['config/settings.py', 'tienda/__init__.py', 'tienda/models.py: apps_ready=False models_ready=False']
print("tienda.models" in sys.modules)  # => False
```

`tienda/models.py` empezó a ejecutarse, pero reventó en `class Producto(models.Model)`. La culpable es la metaclase `ModelBase` (capítulo 7; las metaclases, en el capítulo 12 de *Python por dentro*): para saber a qué app pertenece el modelo llama a `apps.get_containing_app_config(module)`, que empieza con `check_apps_ready()`. Como el import falló, Python quitó el módulo a medio ejecutar de `sys.modules`: el siguiente intento empezará de cero.

Es lo que ves cuando un script suelto, la configuración de Celery o un `conftest.py` importa modelos antes de `django.setup()`. La solución no es reordenar imports a ciegas, sino garantizar que el arranque ocurra primero: `django.setup()` en scripts, `get_wsgi_application()` en `wsgi.py`, pytest-django en los tests, o un comando de gestión.

## `django.setup()` y las tres fases de `populate()`

`django.setup()`, en `django/__init__.py`, son pocas líneas:

1. `configure_logging(...)`: aplica el *logging* por defecto de Django y después el tuyo (`LOGGING`).
2. `set_script_prefix(...)`: el prefijo de las URL, por si el proyecto se sirve en una subcarpeta (capítulo 4). `get_wsgi_application()` pasa `set_prefix=False` porque el prefijo lo pone cada petición.
3. `apps.populate(settings.INSTALLED_APPS)`: el registro de apps. Aquí está todo el interés.

```python
import django

bitacora.eventos.clear()
django.setup()
print(bitacora.eventos[0])  # => tienda/apps.py
print(bitacora.eventos[1])  # => tienda/models.py: apps_ready=True models_ready=False
print(bitacora.eventos[2])  # => ready(): models_ready=True

from tienda.models import Producto
print(Producto._meta.label, Producto._meta.app_config.verbose_name)  # => tienda.Producto Tienda
```

`Apps.populate()`, en `django/apps/registry.py`, recorre `INSTALLED_APPS` tres veces, y cada pasada desbloquea algo:

**Fase 1: configuraciones de las apps.** `AppConfig.create(entrada)` importa el módulo de la app (`"tienda"`) y busca en su submódulo `apps` una **única** subclase de `AppConfig` (o la marcada con `default = True`); si no la hay, usa una genérica. También acepta la ruta de la clase (`"tienda.apps.TiendaConfig"`). Al final comprueba que no se repiten etiquetas ni nombres y pone `apps_ready = True`. (`tienda/__init__.py` no sale en la bitácora porque ya se importó en el intento fallido.)

**Fase 2: modelos.** `import_models()` importa `<app>.models` si existe, y `ModelBase` registra cada clase con `apps.register_model()`. Ahora `apps_ready` es `True` (ya se pueden crear modelos) pero `models_ready` es `False`: los de otras apps pueden faltar. Al acabar, `models_ready = True`.

**Fase 3: `ready()`.** Llama a `ready()` de cada `AppConfig`, en el orden de `INSTALLED_APPS`. Al acabar, `ready = True`.

Todo ocurre bajo un `threading.RLock`, porque algunos servidores crean hilos antes de cargar la aplicación y dos podrían arrancar a la vez. Es idempotente, pero **no reentrante**: un `ready()` que llame a `django.setup()` obtiene `RuntimeError("populate() isn't reentrant")`.

## Imports circulares y referencias perezosas

La fase 2 explica por qué las relaciones entre apps se escriben **como cadenas**. Si `pedidos/models.py` importa `Cliente` y `clientes/models.py` importa `Pedido`, tienes un import circular (capítulo 17 de *Python por dentro*). Con `ForeignKey("clientes.Cliente")` no hay import: Django apunta una **operación pendiente** y la completa cuando el modelo referenciado se registre.

```python
from django.apps import apps
from django.db import models

class Linea(models.Model):
    producto = models.ForeignKey("tienda.Oferta", on_delete=models.CASCADE)

    class Meta:
        app_label = "tienda"

campo = Linea._meta.get_field("producto")
print(campo.remote_field.model, ("tienda", "oferta") in apps._pending_operations)  # => tienda.Oferta True

class Oferta(models.Model):
    class Meta:
        app_label = "tienda"

print(campo.remote_field.model is Oferta, len(apps._pending_operations))  # => True 0
```

Mientras `Oferta` no existe, `remote_field.model` es una cadena, y el registro guarda en `_pending_operations` (interno) una función que la sustituirá por la clase en cuanto `register_model()` registre `Oferta`. Es la misma idea que `relationship("Clase")` en SQLAlchemy, pero resuelta al registrar el modelo y no al configurar los *mappers*.

Fuera de los modelos vale lo mismo: si un módulo que se importa durante el arranque necesita un modelo, que se lo pida al registro cuando lo use.

```python
print(apps.get_model("tienda", "Producto") is Producto)  # => True
print(apps.get_model("tienda.producto") is Producto)  # => True
```

El caso típico es el usuario: en un `ForeignKey` usa la cadena `settings.AUTH_USER_MODEL`; `get_user_model()`, que devuelve la clase, es para cuando las apps ya están cargadas (capítulo 18).

## `ready()`: qué poner y qué no

`ready()` es para la inicialización que necesita **todos los modelos cargados**: conectar señales (capítulo 11) o registrar comprobaciones del sistema. El patrón canónico:

```py
# tienda/apps.py
class TiendaConfig(AppConfig):
    name = "tienda"

    def ready(self):
        from . import signals  # noqa: F401  (el import conecta los receptores)
```

El import va **dentro** de `ready()`: `apps.py` se importa en la fase 1, cuando aún no se pueden tocar modelos.

Lo que **no** debe hacer `ready()`:

- **Consultar la base de datos.** Se ejecuta en cada arranque, también con `migrate` sobre una base vacía o con `collectstatic` en una máquina sin base de datos. Django lo vigila: si se ejecuta una consulta antes de que el registro esté listo, `CursorWrapper` (en `django/db/backends/utils.py`) emite un `RuntimeWarning` con el texto «Accessing the database during app initialization is discouraged».
- **Asumir que se ejecuta una sola vez.** Con `runserver`, el proceso que vigila los ficheros y su proceso hijo hacen cada uno su `django.setup()` (lo verás en `ManagementUtility.execute`); con gunicorn, una vez por *worker*.
- **Ser lento.** Lo pagas en cada arranque, cada comando y cada test.

## `manage.py` por dentro

El `manage.py` que genera `startproject` se reduce a esto:

```py
def main():
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
    from django.core.management import execute_from_command_line
    execute_from_command_line(sys.argv)
```

Respecto a `django-admin`, solo añade fijar `DJANGO_SETTINGS_MODULE` (con `setdefault`: una variable ya definida gana) y, al ejecutarse desde la raíz, poner esa carpeta en `sys.path`. `execute_from_command_line` crea un `ManagementUtility(argv)` y llama a su `execute()`, en `django/core/management/__init__.py`:

1. **Preanaliza** `--settings` y `--pythonpath`, porque cambian qué ajustes y qué comandos existen. `--settings=config.prod` simplemente sobrescribe `DJANGO_SETTINGS_MODULE`.
2. **Toca `settings.INSTALLED_APPS`** para forzar la carga de los ajustes y guarda el error, si lo hay, para enseñarlo después.
3. **Arranca Django** con `django.setup()`. Con `runserver` lo hace dentro de `autoreload.check_errors`, para que un error en tu código no impida arrancar el vigilante de ficheros: lo arreglas, guardas y se recarga.
4. **Busca el comando**: `fetch_command(nombre)` consulta `get_commands()`, un diccionario `{comando: app}`.
5. **Lo ejecuta** con `run_from_argv(argv)`.

`get_commands()` construye ese diccionario con los comandos de `django/core/management/commands/` y, después, con los de cada app instalada, recorriendo `INSTALLED_APPS` **al revés**: así, si dos apps definen el mismo comando, gana la que aparece **antes** en la lista. Por eso `django.contrib.staticfiles` puede sustituir el `runserver` del núcleo por el suyo, que además sirve estáticos. Y como el resultado se guarda con `functools.cache`, se calcula una vez por proceso.

Cada comando es un módulo `<app>/management/commands/<nombre>.py` con una clase `Command`. `run_from_argv` crea un `argparse` con las opciones comunes (`--verbosity`, `--traceback`…) más las tuyas y llama a `execute()`. Un `CommandError` se escribe en `stderr` y termina con `sys.exit(1)`; cualquier otra excepción sale con su traza. Al final, siempre, `connections.close_all()`.

## Escribir un comando propio

Un comando es una subclase de `BaseCommand` con dos métodos: `add_arguments(parser)`, que recibe un `argparse.ArgumentParser` normal, y `handle(*args, **options)`, que hace el trabajo. Vamos a crear uno que lista los productos con poco stock:

```python
escribe("tienda/management/__init__.py", "")
escribe("tienda/management/commands/__init__.py", "")
escribe("tienda/management/commands/inventario.py", '''
from django.core.management.base import BaseCommand, CommandError
from tienda.models import Producto

class Command(BaseCommand):
    help = "Lista los productos con menos stock del indicado."

    def add_arguments(self, parser):
        parser.add_argument("--minimo", type=int, default=5)

    def handle(self, *args, minimo, **options):
        if minimo < 0:
            raise CommandError("--minimo no puede ser negativo")
        for p in Producto.objects.filter(stock__lt=minimo).order_by("nombre"):
            self.stdout.write(f"{p.nombre}: {p.stock}")
''')

from django.db import connection
with connection.schema_editor() as editor:
    editor.create_model(Producto)
Producto.objects.create(nombre="Ratón", stock=2)
Producto.objects.create(nombre="Teclado", stock=10)
```

El comando importa el modelo arriba sin problemas: cuando se importa, el arranque ya ha terminado. Y escribe con `self.stdout.write`, no con `print`: es un `OutputWrapper` que añade el salto de línea, aplica estilos y se puede redirigir. Así lo ejecutarías desde la terminal (simulada construyendo el `ManagementUtility` a mano):

```python
import contextlib, io
from django.core.management import ManagementUtility, call_command, get_commands

print(get_commands()["inventario"], get_commands()["migrate"])  # => tienda django.core

salida = io.StringIO()
with contextlib.redirect_stdout(salida):
    ManagementUtility(["manage.py", "inventario", "--minimo", "20"]).execute()
print(salida.getvalue().splitlines())  # => ['Ratón: 2', 'Teclado: 10']

errores = io.StringIO()
with contextlib.redirect_stderr(errores):
    try:
        ManagementUtility(["manage.py", "inventario", "--minimo", "-1"]).execute()
    except SystemExit as fin:
        print(fin.code, errores.getvalue().strip())  # => 1 CommandError: --minimo no puede ser negativo
```

Desde código (tests, otros comandos, una tarea programada) se usa `call_command`, la API pública para esto:

```python
salida = io.StringIO()
call_command("inventario", minimo=3, stdout=salida)
print(repr(salida.getvalue()))  # => 'Ratón: 2\n'

try:
    call_command("inventario", minimo=-1)
except Exception as e:
    print(type(e).__name__, e)  # => CommandError --minimo no puede ser negativo
try:
    call_command("inventario", maximo=1)
except TypeError as e:
    print(str(e)[:46])  # => Unknown option(s) for inventario command: maxi
```

Tres diferencias entre los dos caminos que conviene conocer:

- `call_command` **no captura** `CommandError` ni llama a `sys.exit`: la excepción te llega a ti, que es lo que quieres en un test.
- `call_command` pone `skip_checks=True` salvo que digas lo contrario. Desde la terminal, en cambio, `execute()` ejecuta las comprobaciones del sistema (`requires_system_checks`, que por defecto es `"__all__"`) antes de `handle()`. Un comando que en la terminal falla por un error de configuración puede funcionar en los tests.
- Las opciones se pasan por su `dest` (`minimo=3`), y `call_command` comprueba los nombres: una errata da `TypeError` en vez de ignorarse en silencio.

## Resumen

- `settings` es un `LazySettings`: un proxy que no lee nada hasta el primer acceso. Entonces importa el módulo de `DJANGO_SETTINGS_MODULE` y lo superpone a `global_settings`.
- Solo cuentan los ajustes en **mayúsculas**; los no definidos toman el valor por defecto (`is_overridden` te dice cuáles pusiste tú). `TIME_ZONE` se escribe en la variable `TZ` del proceso.
- Cada ajuste leído se cachea en el proxy; para cambiarlos en tests se usa `override_settings`, que además avisa con la señal `setting_changed`.
- `django.setup()` configura el *logging*, el prefijo de URL y llama a `apps.populate()`.
- `populate()` tiene tres fases: configuraciones de las apps (`apps_ready`), modelos (`models_ready`) y `ready()` (`ready`). Es segura entre hilos e idempotente, pero no reentrante.
- `AppRegistryNotReady` aparece al definir o importar modelos antes del arranque: la metaclase de los modelos necesita el registro.
- Las relaciones como cadena (`"app.Modelo"`) y `apps.get_model()` evitan imports circulares: el registro resuelve las referencias pendientes al registrar cada modelo.
- `ready()` es para conectar señales y registrar comprobaciones, con los imports dentro del método. Nada de consultas ni de trabajo que asuma una única ejecución.
- `manage.py` fija `DJANGO_SETTINGS_MODULE` y delega en `ManagementUtility`, que arranca Django, busca el comando (gana la app que va antes en `INSTALLED_APPS`) y lo ejecuta.
- Un comando es una subclase de `BaseCommand` con `add_arguments` y `handle`; se prueba con `call_command`, que no captura `CommandError` y se salta las comprobaciones del sistema por defecto.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Explica qué falla en este <code>settings.py</code> y por qué no da ningún error: <code>debug = False</code>, <code>ALLOWED_HOSTS = "api.ejemplo.com"</code> y, en otro módulo, <code>settings.DEBUG = False</code> al arrancar la vista.</summary>

Son tres problemas distintos, y solo uno da error:

- `debug = False` está en minúsculas. `Settings.__init__` solo copia atributos con `setting.isupper()`, así que esa línea no hace nada y `DEBUG` sigue con el valor que tuviera (en `global_settings` es `False`, pero el `settings.py` de `startproject` lo pone a `True` unas líneas más arriba). Es un fallo silencioso y peligroso: crees haber desactivado el modo de depuración en producción.
- `ALLOWED_HOSTS = "api.ejemplo.com"` **sí da error**, pero solo con un módulo de ajustes: `Settings` comprueba que `ALLOWED_HOSTS`, `INSTALLED_APPS` y otros sean listas o tuplas, porque una cadena es iterable y `"api.ejemplo.com"` se recorrería letra a letra. Lanza `ImproperlyConfigured: The ALLOWED_HOSTS setting must be a list or a tuple.`
- `settings.DEBUG = False` en tiempo de ejecución cambia el valor del proxy, pero los componentes que ya lo leyeron y guardaron no se enteran, y en un servidor con varios procesos solo afecta al proceso que ejecutó la línea. Para los tests existe `override_settings`; en producción, los ajustes se deciden antes de arrancar.

Puedes ver la regla de las mayúsculas en el proyecto de este capítulo:

```python
print(settings.is_overridden("DEBUG"), hasattr(settings, "recargo"))  # => True False
import config.settings as modulo_ajustes
print(modulo_ajustes.recargo)  # => 10
```

El valor existe en el módulo, pero no en `settings`. Un ajuste propio va en mayúsculas (`RECARGO = 10`); en una app reutilizable, léelo con `getattr(settings, "RECARGO", 10)` para no obligar a todos los proyectos a definirlo.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un comando <code>reponer</code> que reciba uno o varios nombres de producto como argumentos posicionales y una opción <code>--cantidad</code>, sume esa cantidad al stock de cada uno y falle con <code>CommandError</code> si algún producto no existe. Pruébalo con <code>call_command</code>.</summary>

Los argumentos posicionales se declaran con `nargs="+"` y llegan a `handle` en `options` con el nombre que les des (o en `*args` si usas el nombre especial `args`). Para que el comando sea todo o nada, todas las actualizaciones van dentro de una transacción (capítulo 11):

```python
escribe("tienda/management/commands/reponer.py", '''
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import F
from tienda.models import Producto

class Command(BaseCommand):
    help = "Suma stock a uno o varios productos."

    def add_arguments(self, parser):
        parser.add_argument("nombres", nargs="+")
        parser.add_argument("--cantidad", type=int, default=1)

    def handle(self, *args, nombres, cantidad, **options):
        with transaction.atomic():
            for nombre in nombres:
                n = Producto.objects.filter(nombre=nombre).update(stock=F("stock") + cantidad)
                if n == 0:
                    raise CommandError(f"No existe el producto {nombre!r}")
        self.stdout.write(f"Repuestos {len(nombres)} productos")
''')
from django.core.management import CommandError
get_commands.cache_clear()   # el comando es nuevo: hay que recalcular la caché

salida = io.StringIO()
call_command("reponer", "Ratón", "Teclado", cantidad=5, stdout=salida)
print(salida.getvalue().strip())  # => Repuestos 2 productos
print(list(Producto.objects.order_by("nombre").values_list("stock", flat=True)))  # => [7, 15]

try:
    call_command("reponer", "Ratón", "Monitor", cantidad=5)
except CommandError as e:
    print(e)  # => No existe el producto 'Monitor'
print(Producto.objects.get(nombre="Ratón").stock)  # => 7
```

Detalles que merece mirar:

- `update(stock=F("stock") + cantidad)` hace la suma en la base de datos, sin leer y escribir desde Python, así que no pierde actualizaciones concurrentes (capítulo 11). Además devuelve cuántas filas cambió, que usamos para detectar el producto inexistente.
- El `CommandError` sale de dentro de `atomic()`, así que el `Ratón` ya actualizado se deshace: su stock sigue en 7.
- `get_commands.cache_clear()` solo hace falta porque creamos el fichero con el proceso ya en marcha. En un proyecto real cada ejecución de `manage.py` es un proceso nuevo.
</details>

<details class="ej" markdown="1">
<summary>3. Un asistente de IA te propone conectar una señal así en <code>ready()</code>: define dentro del método una función <code>avisar(sender, instance, **kw)</code> y hace <code>post_save.connect(avisar, sender=Producto)</code>. En tu máquina funciona; en producción el receptor nunca se ejecuta. ¿Por qué? Arréglalo.</summary>

`Signal.connect` guarda por defecto una **referencia débil** al receptor (`weak=True`), para que conectar una señal no impida liberar el objeto que la escucha. Una función definida dentro de `ready()` es un objeto local: cuando `ready()` termina, nadie más la referencia, CPython la libera en el acto por conteo de referencias (capítulo 7 de *Python por dentro*) y la señal descarta el receptor muerto.

¿Por qué funciona en tu máquina? Porque con `DEBUG=True`, `connect` comprueba que el receptor acepte `**kwargs`, y esa comprobación pasa por `_get_func_parameters`, una función de `django/utils/inspect.py` decorada con `functools.lru_cache`. La caché guarda la función como clave: una referencia fuerte que la mantiene viva por casualidad. Con `DEBUG=False` no hay comprobación, ni caché, ni receptor:

```python
from django.db.models.signals import post_save
from django.test import override_settings
from django.utils.inspect import _get_func_parameters

avisos = []

def conectar_mal():
    def avisar(sender, instance, created, **kwargs):
        avisos.append(instance.nombre)
    post_save.connect(avisar, sender=Producto)

with override_settings(DEBUG=False):      # como en producción
    conectar_mal()
Producto.objects.create(nombre="Monitor", stock=1)
print(avisos)  # => []

conectar_mal()                            # DEBUG=True, como en desarrollo
Producto.objects.create(nombre="Altavoz", stock=1)
print(avisos)  # => ['Altavoz']

_get_func_parameters.cache_clear()        # suelta la única referencia fuerte…
Producto.objects.create(nombre="Cable", stock=1)
print(avisos)  # => ['Altavoz']
```

El arreglo es que el receptor viva a nivel de módulo, en `tienda/signals.py`, conectado con el decorador `@receiver` y con un `dispatch_uid`, que evita conectarlo dos veces si el módulo se importa por dos caminos distintos:

```python
from django.dispatch import receiver

@receiver(post_save, sender=Producto, dispatch_uid="tienda.avisar_stock")
def avisar(sender, instance, created, **kwargs):
    avisos.append(instance.nombre)

Producto.objects.create(nombre="Lámpara", stock=1)
print(avisos)  # => ['Altavoz', 'Lámpara']
```

Y en `TiendaConfig.ready()`, solo `from . import signals`. La otra salida, `connect(..., weak=False)`, mantiene viva la función, pero sin `dispatch_uid` un `ready()` que se ejecute dos veces la conectaría dos veces. En una revisión, desconfía de cualquier `connect` con una función local o una `lambda` sin `weak=False`, y de cualquier comportamiento que cambie con `DEBUG`: probar con los ajustes de producción (capítulo 26) es la única forma de ver este fallo antes que tus usuarios.
</details>
