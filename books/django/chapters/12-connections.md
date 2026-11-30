# Conexiones y base de datos

Con SQLAlchemy, la conexión es algo que ves: creas un `Engine`, que tiene un *pool*, y cada `Session` pide una conexión prestada y la devuelve (capítulo 11 de *SQLAlchemy y Pydantic*). En Django no creas nada. Escribes `Producto.objects.get(...)` y alguien, en algún sitio, abrió una conexión, decidió cuándo cerrarla y si reutilizarla en la siguiente petición. Ese alguien es la causa de errores muy concretos: `too many connections` al escalar *workers*, `server closed the connection unexpectedly` tras un reinicio de la base de datos o `SynchronousOnlyOperation` en una vista async.

En este capítulo vas a ver dónde viven las conexiones (`ConnectionHandler` y una conexión por alias y por hilo), cómo las abre y cierra Django en cada petición con las señales `request_started` y `request_finished`, qué hacen `CONN_MAX_AGE` y `CONN_HEALTH_CHECKS`, cómo funciona el *pool* de psycopg que llegó en Django 5.1 y cómo se reparten las consultas entre varias bases de datos con *routers*. Lo que solo existe en PostgreSQL lo he probado a mano contra un PostgreSQL 18.7 con psycopg 3.

## El banco de pruebas

Dos bases de datos SQLite en fichero (el directorio de trabajo es temporal): `default` para los clientes y `analitica` para los eventos. El *router* que decide adónde va cada modelo se define antes de `settings.configure`, porque `DATABASE_ROUTERS` admite instancias además de rutas de importación:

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

class AnaliticaRouter:
    """Los eventos van a 'analitica'; el resto, a lo que decida el siguiente router."""
    def db_for_read(self, model, **hints):
        return "analitica" if model._meta.model_name == "evento" else None
    db_for_write = db_for_read
    def allow_migrate(self, db, app_label, model_name=None, **hints):
        if model_name == "evento":
            return db == "analitica"
        return db == "default"

settings.configure(
    DEBUG=True,
    SECRET_KEY="solo-para-ejemplos",
    ALLOWED_HOSTS=["testserver"],
    INSTALLED_APPS=["tienda.apps.TiendaConfig"],
    DATABASES={
        "default": {"ENGINE": "django.db.backends.sqlite3", "NAME": "principal.sqlite3"},
        "analitica": {"ENGINE": "django.db.backends.sqlite3", "NAME": "analitica.sqlite3"},
    },
    DATABASE_ROUTERS=[AnaliticaRouter()],
    ROOT_URLCONF=__name__,
    MIDDLEWARE=[],
)
django.setup()

from django.db import connection, connections, models, router

class Cliente(models.Model):
    nombre = models.CharField(max_length=20)
    class Meta:
        app_label = "tienda"

class Evento(models.Model):
    cliente_id = models.IntegerField()
    tipo = models.CharField(max_length=20)
    class Meta:
        app_label = "tienda"
```

## `connections`: una conexión por alias y por hilo

`from django.db import connection, connections` importa dos objetos que se crean en `django/db/__init__.py` al importar el módulo:

- `connections` es un `ConnectionHandler` (`django/db/utils.py`). Funciona como un diccionario de alias: `connections["default"]` devuelve un `DatabaseWrapper` del *backend*, el objeto que envuelve **una** conexión DB-API.
- `connection` es un `ConnectionProxy`, un objeto que reenvía cada atributo a `connections["default"]`.

```python
print(type(connections).__name__, type(connection).__name__)  # => ConnectionHandler ConnectionProxy
print(connections["default"] is connections["default"])  # => True
print(connections["default"].connection)  # => None
```

El tercer `print` dice mucho: tener el `DatabaseWrapper` no es tener una conexión. El atributo `connection` (la conexión DB-API de verdad) es `None` hasta la primera consulta. Cada cursor pasa por `ensure_connection()`, que, si no hay conexión, llama a `connect()`: reinicia el estado de transacciones, calcula cuándo debe cerrarse (`close_at`, lo verás enseguida), llama a `get_new_connection` del *backend* y envía la señal `connection_created`.

¿Por qué `connections["default"] is connections["default"]` y aun así «una por hilo»? Porque `BaseConnectionHandler` (en `django/utils/connection.py`) guarda los *wrappers* en un `asgiref.local.Local(thread_critical=True)`: un almacén que se comporta como `threading.local`. Cada hilo que pide `connections["default"]` por primera vez recibe un `DatabaseWrapper` **nuevo**, con su propia conexión. Y si intentas usar el de otro hilo, `validate_thread_sharing` lo impide:

```python
import threading

for alias in connections:
    with connections[alias].schema_editor() as e:
        for modelo in (Cliente, Evento):
            if router.allow_migrate_model(alias, modelo):
                e.create_model(modelo)

del_principal = connections["default"]
visto = {}

def en_otro_hilo():
    visto["mismo"] = connections["default"] is del_principal
    visto["clientes"] = Cliente.objects.count()       # abre su propia conexión
    try:
        del_principal.cursor()
    except Exception as e:
        visto["error"] = str(e).split(". The object")[0]

hilo = threading.Thread(target=en_otro_hilo)
hilo.start(); hilo.join()
print(visto["mismo"], visto["clientes"])  # => False 0
print(visto["error"])  # => DatabaseWrapper objects created in a thread can only be used in that same thread
```

Es la diferencia de fondo con SQLAlchemy: allí el `Engine` es compartido y su *pool* presta conexiones a quien las pida; en Django no hay *pool* por defecto, sino una conexión fija por hilo y alias. Con un servidor WSGI de hilos (gunicorn con `--threads`, capítulo 26), cada hilo tiene la suya; con procesos, cada proceso la suya. El número de conexiones abiertas es, como mucho, *workers* × hilos × alias.

!!! nota "Hilos propios: cierra lo que abras"
    Si lanzas hilos tú (un `ThreadPoolExecutor` en un comando de gestión, por ejemplo), cada hilo que toca el ORM abre su conexión, y Django no la cierra por ti: el ciclo de cierre de la siguiente sección solo funciona en el hilo que atiende la petición. Llama a `connection.close()` (o a `django.db.close_old_connections()`) en un `finally` al final del trabajo de cada hilo.

## El ciclo de una petición: `request_started` y `request_finished`

¿Quién cierra la conexión de una petición? `django/db/__init__.py` conecta dos receptores a las señales del *handler* (capítulo 3):

- `reset_queries` a `request_started`: vacía `connection.queries`, para que con `DEBUG=True` el registro no crezca sin fin.
- `close_old_connections` a `request_started` **y** a `request_finished`: para cada conexión ya inicializada **del hilo actual**, llama a `close_if_unusable_or_obsolete()`.

`WSGIHandler.__call__` envía `request_started` al empezar, y `request_finished` lo envía `HttpResponse.close()`, que el servidor WSGI llama tras mandar la respuesta. `close_if_unusable_or_obsolete` (en `django/db/backends/base/base.py`) cierra la conexión en tres casos: si el autocommit no es el configurado (alguien dejó una transacción manual a medias), si hubo un error de base de datos y la conexión ya no responde, o si se pasó su tiempo de vida (`close_at`). Ahí entra `CONN_MAX_AGE`, que `connect()` traduce a `close_at`:

- `0` (por defecto): `close_at = ahora`; la conexión se cierra al final de **cada** petición.
- `N` segundos: se reutiliza entre peticiones del mismo hilo hasta que pasen N segundos.
- `None`: no caduca nunca.

Lo vemos con un `WSGIHandler` de verdad y un `environ` construido con `RequestFactory`, para que el ciclo de señales sea el real. (El `Client` de pruebas desconecta `close_old_connections` mientras envía las señales, precisamente para que los tests no pierdan la conexión; lo puedes ver en `django/test/client.py`.)

```python
from django.core.handlers.wsgi import WSGIHandler
from django.http import HttpResponse
from django.test import RequestFactory
from django.urls import path

def vista(request):
    return HttpResponse(str(Cliente.objects.count()))

urlpatterns = [path("clientes/", vista)]
handler = WSGIHandler()

def peticion():
    respuesta = handler(RequestFactory().get("/clientes/").environ, lambda *args: None)
    respuesta.close()        # lo que hace el servidor WSGI: dispara request_finished

peticion()
print(connection.connection)  # => None
```

Con `CONN_MAX_AGE = 0` la conexión se abrió en la vista y se cerró al terminar. Ahora con conexiones persistentes. Cambio el diccionario de ajustes del *wrapper* a mano, cosa que en un proyecto no harías (se configura en `DATABASES`), y luego adelanto el reloj tocando `close_at`, que es un detalle interno:

```python
connection.settings_dict["CONN_MAX_AGE"] = 60
peticion()
primera = connection.connection
peticion()
print(connection.connection is primera)  # => True
connection.close_at -= 61                 # como si hubiera pasado un minuto
peticion()
print(connection.connection is primera)  # => False
connection.settings_dict["CONN_MAX_AGE"] = 0
```

La segunda petición reutilizó la conexión; la tercera, ya caducada, la cerró al empezar y abrió otra. Abrir una conexión a PostgreSQL cuesta del orden de milisegundos (TCP, autenticación, un proceso nuevo en el servidor), así que reutilizarla compensa cuando hay mucho tráfico. A cambio, tienes conexiones abiertas aunque no haya peticiones y, como no se miran hasta que una petición las usa, pueden estar rotas.

## `CONN_HEALTH_CHECKS`: conexiones persistentes que se rompen

Una conexión persistente puede morir sin que Django lo sepa: la base de datos se reinicia, un balanceador corta conexiones inactivas o un administrador las termina. Para verlo, abrí una conexión persistente en una petición, la maté desde otra sesión con `pg_terminate_backend` y repetí dos peticiones, primero con la configuración por defecto y luego con `"CONN_HEALTH_CHECKS": True` (las dos con `CONN_MAX_AGE = None`):

```py
for alias in ("default", "sano"):               # "sano" lleva CONN_HEALTH_CHECKS=True
    request_started.send(sender=None)
    p1 = pid(alias)                             # SELECT pg_backend_pid()
    request_finished.send(sender=None)
    admin.execute("SELECT pg_terminate_backend(%s)", (p1,))
    for intento in (1, 2):
        request_started.send(sender=None)
        try:
            print(alias, intento, "ok, pid nuevo:", pid(alias) != p1)
        except Exception as e:
            print(alias, intento, type(e).__name__, str(e).splitlines()[0])
        request_finished.send(sender=None)
```

```text
default 1 OperationalError terminating connection due to administrator command
default 2 ok, pid nuevo: True
sano 1 ok, pid nuevo: True
sano 2 ok, pid nuevo: True
```

Sin comprobación, la primera petición tras el corte **falla** con un 500. Django marca `errors_occurred`, y al terminar esa petición `close_if_unusable_or_obsolete` descubre que la conexión no sirve y la cierra; la siguiente ya funciona. Con `CONN_HEALTH_CHECKS`, la primera vez que una petición pide un cursor, `close_if_health_check_failed` llama a `is_usable()`, que en PostgreSQL ejecuta un `SELECT 1`; si falla, cierra y abre otra antes de tu consulta. Cuesta un viaje de ida y vuelta por petición (solo el primer cursor; `health_check_done` evita repetirlo), y solo tiene sentido con conexiones persistentes. En SQLite, `is_usable()` devuelve siempre `True`.

## El *pool* de psycopg (Django 5.1)

Las conexiones persistentes tienen un límite de diseño: son una por hilo, y se quedan abiertas aunque el hilo no haga nada. Django 5.1 añadió, solo para PostgreSQL con psycopg 3, un *pool* de verdad. Se activa en `OPTIONS`:

```py
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        # ... HOST, NAME, USER ...
        "OPTIONS": {
            "pool": {"min_size": 2, "max_size": 4, "timeout": 10},   # o simplemente True
        },
    },
}
```

Por dentro (`DatabaseWrapper.pool` en `django/db/backends/postgresql/base.py`):

- El *pool* es un `psycopg_pool.ConnectionPool` creado con `open=False` la primera vez que se pide `connection.pool`, con tus opciones y los parámetros de conexión. Se guarda en `_connection_pools`, un diccionario **de clase**: hay un *pool* por alias y **por proceso**, que comparten todos sus hilos.
- `get_new_connection` ya no conecta: abre el *pool* si hace falta y llama a `pool.getconn()`. Y `_close` no cierra: devuelve la conexión con `putconn()`. Para el resto de Django, «abrir» y «cerrar» una conexión siguen siendo lo mismo, y el ciclo de `request_finished` de antes ahora **devuelve** la conexión al *pool* al final de cada petición.
- Con `CONN_HEALTH_CHECKS`, se pasa `check=ConnectionPool.check_connection` al *pool*, que comprueba cada conexión al prestarla; por eso `close_if_health_check_failed` no hace nada cuando hay *pool*.

Lo comprobé contra PostgreSQL 18.7 con psycopg-pool 3.3.3, con dos alias: `default` con `"pool": True` y `chico` con `{"min_size": 1, "max_size": 2, "timeout": 1}`. `pid()` hace `SELECT pg_backend_pid()` con un cursor de Django:

```py
c = connections["default"]
p = c.pool
print(p.min_size, p.max_size, p.timeout, p.closed)
for i in range(3):
    request_started.send(sender=None)
    pid("default")
    print("durante:", c.connection is not None)
    request_finished.send(sender=None)
    print("tras:", c.connection)
pid("default"); raw = c.connection
c.close(); time.sleep(0.5)
print("close():", c.connection, raw.closed, p.get_stats()["pool_available"], p.get_stats()["pool_size"])
```

```text
4 4 30.0 True
durante: True
tras: None
durante: True
tras: None
durante: True
tras: None
close(): None False 4 4
```

- **`"pool": True`** usa los valores por defecto de psycopg-pool: 4 conexiones fijas (`min_size = max_size = 4`) y 30 segundos de espera máxima. El *pool* existe pero está cerrado hasta la primera consulta; al abrirse, rellena las 4 conexiones en segundo plano.
- **Cada petición toma y devuelve una conexión**: dentro de la vista `connection.connection` es una conexión prestada (`getconn`) y, tras `request_finished`, vuelve a ser `None` porque `close_old_connections` la devolvió (`putconn`). En mis ejecuciones, peticiones seguidas recibieron conexiones con `pg_backend_pid()` distintos: no cuentes con «tu» conexión entre peticiones (nada de `SET` de sesión que esperes encontrar después).
- **`connection.close()` no cierra nada en el servidor**: la conexión DB-API sigue abierta (`raw.closed` es `False`) y vuelve a estar disponible en el *pool*. Para cerrar de verdad todas las conexiones existe `connection.close_pool()`.

El agotamiento, con el alias `chico` (`max_size=2`, `timeout=1`): dos hilos piden una conexión cada uno y no la sueltan, y un tercero intenta consultar:

```text
django.db.utils OperationalError couldn't get a connection after 1.00 sec 1.0
tras liberar: True
```

El tercero espera exactamente `timeout` segundos y recibe un `OperationalError` de Django (el `PoolTimeout` de psycopg-pool envuelto por `wrap_database_errors`); en cuanto los otros dos devuelven sus conexiones, todo vuelve a funcionar. Con `"pool": True` esa espera sería de 30 segundos, más que el *timeout* de muchos balanceadores: en producción, pon un `timeout` explícito y corto.

Y el reparto, con un hilo que pide `connections["default"]`:

```text
mismo pool en otro hilo: True | mismo DatabaseWrapper: False | mismo pool que 'chico': False
_connection_pools: ['chico', 'default']
```

Cada hilo sigue teniendo su propio `DatabaseWrapper`, pero todos comparten el *pool* del alias, guardado en el diccionario de clase `_connection_pools`: un *pool* por alias y por proceso (otro proceso, otro intérprete, otro diccionario).

Dos errores de configuración, también comprobados:

```text
ImproperlyConfigured Pooling doesn't support persistent connections.
ImproperlyConfigured Error loading psycopg_pool module. | Did you install psycopg[pool]?
```

El primero sale con `"pool": True` y `CONN_MAX_AGE = 60`: *pool* y conexiones persistentes son excluyentes, porque una conexión persistente nunca volvería al *pool*. El segundo, si falta el paquete (`pip install "psycopg[pool]"`).

La cuenta que tienes que hacer en producción es la misma que en el capítulo 11 de *SQLAlchemy y Pydantic*: **procesos × `max_size`** tiene que caber en `max_connections` del servidor (100 por defecto en PostgreSQL 18, también en el de mis pruebas), dejando margen para migraciones, tareas y administración. Con muchos procesos o varios servidores, un *pooler* externo como PgBouncer en modo transacción sigue siendo la opción habitual; Django ya está preparado: por defecto desactiva los *prepared statements* de psycopg (`prepare_threshold=None` en `get_connection_params`) y enlaza los parámetros en el cliente salvo que actives `server_side_binding`, justo para que funcione detrás de esos *poolers*.

## Conexiones y async

Todo lo anterior es síncrono. Los métodos del *backend* que tocan la conexión (`ensure_connection`, `create_cursor`…) llevan el decorador `@async_unsafe` (`django/utils/asyncio.py`), que comprueba si hay un bucle de eventos en marcha en el hilo actual y, si lo hay, lanza `SynchronousOnlyOperation`. Los métodos `a…` del ORM funcionan porque, por dentro, son `sync_to_async` de los síncronos (capítulo 6):

```python
import asyncio
from django.core.exceptions import SynchronousOnlyOperation

async def main():
    try:
        Cliente.objects.count()
    except SynchronousOnlyOperation as e:
        print(e)  # => You cannot call this from an async context - use a thread or sync_to_async.
    return await Cliente.objects.acount()

print(asyncio.run(main()))  # => 0
```

La conexión que usa `acount()` pertenece al hilo en el que `sync_to_async` ejecuta el código, no a la corrutina. Y `close_old_connections`, que en ASGI se envía con `Signal.asend` y también pasa por `sync_to_async`, solo ve las conexiones de su hilo. Con conexiones persistentes eso deja conexiones abiertas en hilos que el ciclo de la petición no controla; por eso la documentación de Django recomienda, con ASGI, desactivar las conexiones persistentes (`CONN_MAX_AGE = 0`) y usar el *pool* del *backend* o uno externo.

## Varias bases de datos y *routers*

`DATABASES` admite tantos alias como quieras: una réplica de lectura, una base de datos de analítica, una heredada. Cada consulta tiene que acabar en uno, y Django lo decide así:

1. Si lo dices explícitamente, manda eso: `Modelo.objects.using("alias")`, `obj.save(using="alias")`, `transaction.atomic(using="alias")`.
2. Si no, `ConnectionRouter` pregunta a cada *router* de `DATABASE_ROUTERS`, en orden, por `db_for_read` o `db_for_write`; el primero que devuelve algo distinto de `None` gana.
3. Si ninguno decide y hay una instancia en las pistas (`hints`), se usa la base de datos de la que salió (`instance._state.db`); si no, `default`.

```python
cliente = Cliente.objects.create(nombre="Ana")
evento = Evento.objects.create(cliente_id=cliente.pk, tipo="alta")
print(cliente._state.db, evento._state.db)  # => default analitica
print(router.db_for_read(Evento), router.db_for_write(Cliente))  # => analitica default

from django.db import OperationalError
try:
    Cliente.objects.using("analitica").exists()
except OperationalError as e:
    print(e)  # => no such table: tienda_cliente
```

Al principio creé cada tabla solo donde `router.allow_migrate_model` lo permitía, que es lo que hace `migrate --database=...`. Por eso `using("analitica")` con `Cliente`, que se salta el *router*, falla. `allow_migrate` decide **dónde se crean las tablas** y `db_for_read`/`db_for_write` **adónde van las consultas**: son decisiones separadas, y un *router* que implementa una sin la otra es la fuente de bugs más común con varias bases de datos.

Tres cosas más que conviene saber antes de montar una réplica de lectura:

- **Las relaciones no cruzan bases de datos.** Django no puede hacer un JOIN entre dos conexiones, ni crear claves ajenas entre ellas. `allow_relation` decide si permite asignar un objeto de una base de datos a una relación de otro (por defecto, solo si son la misma), por eso `Evento` guarda `cliente_id` como un entero.
- **Las transacciones son por alias.** `transaction.atomic()` sin `using` protege solo `default`: escribir en dos bases de datos dentro del mismo bloque no es atómico entre ellas.
- **La réplica va con retraso.** Si `db_for_read` manda las lecturas a una réplica, un usuario que acaba de guardar algo puede no verlo en la página siguiente. Las soluciones habituales son leer del primario lo que el usuario acaba de escribir (un `using("default")` explícito o un *router* que mire una marca en la sesión) y enviar al primario todo lo que vaya dentro de una transacción.

## Resumen

- `connections` es un `ConnectionHandler`; `connections[alias]` devuelve un `DatabaseWrapper` por alias **y por hilo** (`Local(thread_critical=True)`), y `connection` es un *proxy* a `default`. La conexión DB-API se abre con la primera consulta.
- Usar el *wrapper* de otro hilo lanza `DatabaseError`. Los hilos que lances tú deben cerrar sus conexiones.
- `close_old_connections` se ejecuta en `request_started` y `request_finished` y cierra la conexión si caducó (`CONN_MAX_AGE`, que `connect()` convierte en `close_at`), si el autocommit quedó cambiado o si hubo errores y ya no responde.
- `CONN_MAX_AGE = 0` cierra en cada petición; `N` o `None` reutilizan la conexión del hilo. Con conexiones persistentes, `CONN_HEALTH_CHECKS` evita el 500 tras un corte con un `SELECT 1` al principio de cada petición.
- El *pool* de psycopg (5.1, `OPTIONS["pool"]`) es por alias y por proceso; «abrir» es `getconn()` y «cerrar» es `putconn()`. Es incompatible con `CONN_MAX_AGE` distinto de 0 y necesita `psycopg[pool]`. Haz la cuenta: procesos × `max_size` ≤ `max_connections`.
- En código async, el acceso síncrono a la base de datos lanza `SynchronousOnlyOperation`; con ASGI, mejor sin conexiones persistentes y con *pool*.
- Con varias bases de datos, `using()` manda sobre los *routers* y estos sobre `_state.db`; `allow_migrate` decide dónde se crean las tablas, no adónde van las consultas. Ni JOIN ni transacciones entre alias.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Tu API corre con gunicorn, 4 procesos y 8 hilos cada uno, <code>CONN_MAX_AGE = 60</code> y una sola base de datos. ¿Cuántas conexiones puede llegar a tener abiertas? ¿Y si cambias a <code>OPTIONS["pool"] = {"max_size": 4}</code>?</summary>

Con conexiones persistentes, cada hilo que atiende peticiones tiene su propio `DatabaseWrapper` y lo mantiene abierto hasta 60 segundos después de abrirlo, aunque esté ocioso: hasta 4 × 8 = 32 conexiones, y se quedan ocupadas aunque no haya tráfico.

Con el *pool*, el límite es por proceso (`_connection_pools` es un atributo de clase compartido por todos los hilos): 4 × 4 = 16 como máximo. Si los 8 hilos de un proceso piden conexión a la vez, 4 esperan a que otra petición la devuelva al terminar (`putconn` en `request_finished`) y, si pasa el `timeout` del *pool* (30 segundos por defecto), fallan con `OperationalError: couldn't get a connection after ... sec`. Es justo lo que quieres: la base de datos ve una carga acotada y la espera ocurre en tu aplicación, no en el servidor. Recuerda quitar `CONN_MAX_AGE`, o Django lanza `ImproperlyConfigured`.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un <em>router</em> que envíe las lecturas de <code>Cliente</code> a una réplica, salvo que se esté dentro de una transacción en <code>default</code>, y comprueba su decisión sin réplica real.</summary>

Dentro de un `atomic`, `connections["default"].in_atomic_block` es `True`; en ese caso hay que leer del primario para ver lo que la propia transacción ha escrito.

```python
from django.db import transaction
from django.db.utils import ConnectionRouter

class ReplicaRouter:
    def db_for_read(self, model, **hints):
        if model is Cliente and not connections["default"].in_atomic_block:
            return "replica"
        return None

enrutador = ConnectionRouter([ReplicaRouter()])
print(enrutador.db_for_read(Cliente))  # => replica
with transaction.atomic():
    print(enrutador.db_for_read(Cliente))  # => default
print(enrutador.db_for_write(Cliente))  # => default
```

`ConnectionRouter` acepta la lista de *routers* en el constructor, así que puedes probarlo sin tocar los ajustes. Al no implementar `db_for_write`, las escrituras caen en el comportamiento por defecto: `default`. En un proyecto real añadirías `"replica"` a `DATABASES` (apuntando a la réplica, con `"TEST": {"MIRROR": "default"}` para los tests) y un `allow_migrate` que devuelva `False` para ella, porque la réplica recibe el esquema por replicación.
</details>

<details class="ej" markdown="1">
<summary>3. Tras un reinicio programado de PostgreSQL a las 4:00, cada noche aparecen unos cuantos errores 500 con <code>OperationalError: terminating connection due to administrator command</code> y luego todo vuelve a funcionar. Tu proyecto usa <code>CONN_MAX_AGE = None</code>. Explica la secuencia y dos formas de arreglarlo.</summary>

Cada hilo de cada proceso guarda una conexión persistente. El reinicio las mata a todas, pero Django no lo sabe hasta que las usa: la primera petición que atiende cada hilo tras el reinicio ejecuta su consulta sobre una conexión muerta y falla. Esa petición marca `errors_occurred`; al terminar, `close_old_connections` llama a `is_usable()`, ve que no responde y la cierra, así que la siguiente petición de ese hilo abre una nueva. Por eso hay tantos 500 como hilos, y luego nada.

Arreglos:

- `"CONN_HEALTH_CHECKS": True`: antes de la primera consulta de cada petición, `SELECT 1`; si falla, reconecta. Cuesta un viaje por petición.
- Cambiar a `OPTIONS["pool"]` con `CONN_HEALTH_CHECKS` (y `CONN_MAX_AGE = 0`): el *pool* comprueba cada conexión al prestarla con `check_connection` y descarta las muertas.

Poner `CONN_MAX_AGE` a un valor finito no basta: reduce la ventana, pero una conexión de 10 minutos también puede morir en el minuto 3.
</details>
