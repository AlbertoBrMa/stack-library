# Testing

En *SQLAlchemy y Pydantic* (capítulo 23) montaste a mano lo que necesita un test con base de datos: una conexión, una transacción externa, una sesión unida a ella con *savepoints* y un `rollback` al final. Django trae todo eso hecho, y algo más: una base de datos de pruebas que crea y destruye él, un cliente HTTP que recorre la cadena de middleware sin servidor, un contador de consultas y un ejecutor que ordena los tests según cuánto ensucian.

Lo cómodo tiene un precio: si no sabes qué hace `TestCase` por debajo, te sorprenderá que un `on_commit` no se ejecute nunca, que `DEBUG` sea `False` en los tests aunque tus ajustes digan `True` o que un test pase solo cuando se ejecuta junto a otros. Al terminar este capítulo sabrás qué hacen `django/test/runner.py`, `testcases.py`, `client.py` y `utils.py`, y cómo se traduce todo a pytest con pytest-django.

## Los ejemplos de este capítulo

Django arranca dentro del script, esta vez con sesiones y autenticación para el cliente de pruebas, y plantillas en memoria (el cargador `locmem`):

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
    INSTALLED_APPS=["django.contrib.contenttypes", "django.contrib.auth",
                    "django.contrib.sessions", "tienda.apps.TiendaConfig"],
    DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}},
    ROOT_URLCONF=__name__,
    MIDDLEWARE=["django.contrib.sessions.middleware.SessionMiddleware",
                "django.middleware.csrf.CsrfViewMiddleware",
                "django.contrib.auth.middleware.AuthenticationMiddleware"],
    TEMPLATES=[{"BACKEND": "django.template.backends.django.DjangoTemplates",
                "OPTIONS": {"loaders": [("django.template.loaders.locmem.Loader",
                                         {"pedidos.html": "{{ cliente.nombre }}: {{ pedidos|length }} pedidos"})]}}],
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],  # rápido: solo para tests
)
django.setup()

from django.core.management import call_command
from django.db import connection, models, transaction

class Cliente(models.Model):
    nombre = models.CharField(max_length=50)
    class Meta:
        app_label = "tienda"

class Pedido(models.Model):
    cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE, related_name="pedidos")
    total = models.IntegerField()
    class Meta:
        app_label = "tienda"

call_command("migrate", run_syncdb=True, verbosity=0)  # auth, contenttypes, sessions
with connection.schema_editor() as e:
    e.create_model(Cliente)
    e.create_model(Pedido)
```

Para ejecutar clases de test dentro del script usaremos directamente el ejecutor de `unittest`, la pieza que `manage.py test` usa al final:

```python
import io, re, unittest

def ejecutar(*clases):
    suite = unittest.TestSuite()
    for clase in clases:
        suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(clase))
    salida = io.StringIO()
    r = unittest.TextTestRunner(stream=salida, verbosity=0).run(suite)
    return r.testsRun, len(r.failures) + len(r.errors), salida.getvalue()
```

## Qué hace `manage.py test`

La orden `test` es un `BaseCommand` (capítulo 2) que carga `TEST_RUNNER`, por defecto `django.test.runner.DiscoverRunner`, y llama a su `run_tests()`. Estos son sus pasos:

1. **`setup_test_environment()`** (en `django/test/utils.py`):
   - añade `"testserver"` a `ALLOWED_HOSTS`;
   - fija `DEBUG` al valor de `--debug-mode`, que por defecto es `False`;
   - cambia el *backend* de correo por el de memoria (`locmem`, que guarda los mensajes en `mail.outbox`);
   - sustituye `Template._render` por `instrumented_test_render`, que emite la señal `template_rendered` antes de renderizar.
2. **`build_suite()`**: descubre los tests con el `TestLoader` de `unittest` y los **reordena**. Primero van los `TestCase`, después el resto de tests de Django (`TransactionTestCase` y `SimpleTestCase`) y al final los de `unittest` puros.
3. **`setup_databases()`**: crea una base de datos de pruebas por cada alias que usen los tests. En PostgreSQL se llama `test_` más el nombre (el prefijo `TEST_DATABASE_PREFIX` de `django/db/backends/base/creation.py`). En SQLite, si no indicas otra cosa, es una base de datos en memoria compartida. Después ejecuta `migrate` sobre ella: **tus migraciones se aplican en cada ejecución**.
4. **`run_checks()`**: las comprobaciones del sistema, como `manage.py check`.
5. **`run_suite()`**: el `TextTestRunner` de `unittest`.
6. Destruye las bases de datos y deshace el paso 1.

Este bloque escribe un proyecto mínimo en el directorio actual y lanza `python -m django test` en un subproceso. Las clases empiezan por A, B y C para que se vea el reordenamiento:

```python
import subprocess
from pathlib import Path

Path("ajustes.py").write_text('''
SECRET_KEY = "solo-para-tests"
INSTALLED_APPS = ["django.contrib.contenttypes", "django.contrib.auth", "catalogo"]
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": "catalogo.sqlite3"}}
DEBUG = True
''')
Path("catalogo").mkdir(exist_ok=True)
Path("catalogo/__init__.py").write_text("")
Path("catalogo/models.py").write_text('''
from django.db import models

class Libro(models.Model):
    titulo = models.CharField(max_length=100)
''')
Path("catalogo/tests.py").write_text('''
from django.conf import settings
from django.db import connection
from django.test import SimpleTestCase, TestCase, TransactionTestCase
from catalogo.models import Libro

class A_Transaccional(TransactionTestCase):
    def test_vacia(self):
        self.assertEqual(Libro.objects.count(), 0)

class B_ConBaseDeDatos(TestCase):
    def test_entorno(self):
        self.assertFalse(settings.DEBUG)  # aunque ajustes.py diga True
        self.assertIn("memorydb", connection.settings_dict["NAME"])

class C_SinBaseDeDatos(SimpleTestCase):
    def test_no_puede_consultar(self):
        with self.assertRaisesMessage(AssertionError, "not allowed in SimpleTestCase"):
            Libro.objects.count()
''')
r = subprocess.run([sys.executable, "-m", "django", "test", "catalogo", "--settings=ajustes", "-v", "2"],
                   capture_output=True, text=True)
print(r.returncode, "memorydb_default" in r.stderr)  # => 0 True
print([linea.split()[0] for linea in r.stderr.splitlines() if linea.startswith("test_")])  # => ['test_entorno', 'test_vacia', 'test_no_puede_consultar']
```

Tres sorpresas:

- **`DEBUG` es `False`**, para que los tests se parezcan a producción. Por eso `connection.queries` está vacío en un test aunque en desarrollo funcione: cuenta consultas con las herramientas de la sección "Contar consultas".
- **`catalogo.sqlite3` no se toca.** En SQLite, sin `TEST["NAME"]`, la base de datos de pruebas es `file:memorydb_default?mode=memory&cache=shared` (`_get_test_db_name` en `django/db/backends/sqlite3/creation.py`): en memoria y compartida entre hilos.
- **El orden no es el del fichero.** El `TestCase` va primero (`reorder_by = (TestCase, SimpleTestCase)`), porque un `TransactionTestCase` deja las tablas vacías y un `TestCase` posterior podría echar en falta datos creados por una migración.

El `SimpleTestCase` no tiene acceso a la base de datos: `_add_databases_failures` sustituye los métodos de la conexión por objetos `_DatabaseFailure` que lanzan ese `AssertionError`. El permiso se pide con el atributo `databases`, que vale `{"default"}` en `TestCase` y `TransactionTestCase`.

## `TestCase`: una transacción por clase y un *savepoint* por test

Cada test tiene que empezar con la base de datos como estaba, sin pagar el coste de recrearla. La solución es la del capítulo 23 de *SQLAlchemy y Pydantic*: transacciones que nunca se confirman. `django/test/testcases.py` lo hace en dos niveles:

1. **Por clase.** `setUpClass` abre un `transaction.atomic()` por base de datos (`_enter_atomics`) y, dentro, llama a `setUpTestData`. Lo que crees ahí existe para todos los tests de la clase.
2. **Por test.** `_fixture_setup` abre otro `atomic()`. Como ya hay una transacción en curso, este segundo bloque es un ***savepoint*** (capítulo 11). Al terminar, `_fixture_teardown` marca el bloque para deshacerse con `transaction.set_rollback(True)` y lo cierra: `ROLLBACK TO SAVEPOINT`.
3. Al final de la clase, `tearDownClass` deshace la transacción exterior, y con ella los datos de `setUpTestData`.

Míralo con un `execute_wrapper` (lo verás a fondo en el capítulo 26), que apunta el principio de cada sentencia:

```python
from django.test import TestCase, TransactionTestCase

sql = []

def espia(execute, sentencia, params, many, contexto):
    palabras = re.sub(r'"s\d+_x(\d+)"', r"s\1", sentencia).split()  # nombre del savepoint, sin el id del hilo
    sql.append(" ".join(palabras[:3] if palabras[0] in ("SAVEPOINT", "ROLLBACK", "RELEASE") else palabras[:1]))
    return execute(sentencia, params, many, contexto)

class TestPedidos(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ana = Cliente.objects.create(nombre="Ana")

    def test_crea(self):
        Pedido.objects.create(cliente=self.ana, total=10)
        self.assertEqual(Pedido.objects.count(), 1)

    def test_no_ve_lo_anterior(self):
        self.assertEqual(Pedido.objects.count(), 0)

with connection.execute_wrapper(espia):
    print(ejecutar(TestPedidos)[:2])  # => (2, 0)
print(sql[:2])  # => ['BEGIN', 'INSERT']
print(sql[2:7])  # => ['SAVEPOINT s1', 'INSERT', 'SELECT', 'PRAGMA', 'ROLLBACK TO SAVEPOINT']
print(Cliente.objects.count(), Pedido.objects.count())  # => 0 0
```

Primero, `BEGIN` y el `INSERT` de `setUpTestData`, una vez por clase. Después, cada test entre su `SAVEPOINT` y su `ROLLBACK TO SAVEPOINT`. El `PRAGMA` es `check_constraints()`, que hace fallar el test si deja una clave ajena rota aunque la restricción sea diferida. El `ROLLBACK` final no aparece porque se hace con el `rollback()` de la conexión DB-API, sin cursor, pero el último `print` lo demuestra: no queda nada.

Un detalle fino: los objetos de `setUpTestData` (`cls.ana`) se comparten entre tests, y si uno cambiara `self.ana.nombre`, el siguiente lo vería cambiado aunque la base de datos se haya deshecho. Por eso `setUpClass` envuelve cada atributo nuevo en el descriptor `TestData` (capítulo 12 de *Python por dentro*), cuyo `__get__` devuelve una **copia profunda** por test.

### Lo que `TestCase` no puede probar

Dentro de una transacción que nunca se confirma, el test no ve algunas cosas:

- **`transaction.on_commit`** no se ejecuta nunca, porque nunca hay *commit* (lo arregla la siguiente sección).
- Un **`select_for_update`** no bloquea a nadie, porque solo hay una conexión.
- El código que abre **otro hilo** usa otra conexión (capítulo 12) y no ve los datos de la transacción del test, que no están confirmados.
- Un **`IntegrityError`** deja la transacción marcada como rota. Dentro de `TestCase` tienes que provocarlo dentro de su propio `atomic()`, o el resto del test fallará con `TransactionManagementError`.

## `on_commit` en los tests

El capítulo 11 recomendaba enviar correos y encolar tareas con `transaction.on_commit`, precisamente para no avisar de algo que luego se deshace. En un `TestCase`, esa función se guarda en la lista `connection.run_on_commit` y se descarta con el *rollback* final. `captureOnCommitCallbacks` (un método de clase) mira esa lista: apunta su longitud al entrar, recoge lo que se añadió al salir y, con `execute=True`, lo ejecuta:

```python
avisos = []

def alta_pedido(cliente, total):
    with transaction.atomic():
        pedido = Pedido.objects.create(cliente=cliente, total=total)
        transaction.on_commit(lambda: avisos.append(pedido.pk))
    return pedido

class TestAvisos(TestCase):
    def setUp(self):
        avisos.clear()

    def test_sin_capturar_no_se_avisa(self):
        alta_pedido(Cliente.objects.create(nombre="Bea"), 5)
        self.assertEqual(avisos, [])

    def test_capturando(self):
        with self.captureOnCommitCallbacks(execute=True) as callbacks:
            alta_pedido(Cliente.objects.create(nombre="Bea"), 5)
        self.assertEqual(len(callbacks), 1)
        self.assertEqual(len(avisos), 1)

print(ejecutar(TestAvisos)[:2])  # => (2, 0)
```

Ojo con el primer test: en un `TestCase`, «no se ha enviado nada» es lo que pasa siempre, así que un test que comprueba un aviso tiene que capturar.

## `TransactionTestCase`: vaciar en lugar de deshacer

`TransactionTestCase` no envuelve nada: tu código usa las transacciones de verdad, con sus *commits*. Para dejar la base de datos limpia, `_fixture_teardown` llama al comando `flush` tras **cada** test, que vacía todas las tablas (en PostgreSQL, con `TRUNCATE`). Es correcto para todo lo que la sección anterior no podía probar, pero es mucho más lento. Y tiene una consecuencia: los datos que crearon las migraciones (una migración de datos con `RunPython`, capítulo 13) desaparecen tras el primer test. Si los necesitas, `serialized_rollback = True` hace que Django los guarde serializados al crear la base de datos y los recargue después del `flush`.

```python
class TestReal(TransactionTestCase):
    def test_on_commit_de_verdad(self):
        avisos.clear()
        alta_pedido(Cliente.objects.create(nombre="Eva"), 7)
        self.assertEqual(len(avisos), 1)  # hubo commit: se ejecutó

print(ejecutar(TestReal)[:2])  # => (1, 0)
print(Cliente.objects.count())  # => 0
```

La regla práctica: `TestCase` siempre, y `TransactionTestCase` solo para lo que necesita *commits* reales (bloqueos entre conexiones, código con hilos, el comportamiento exacto de `on_commit`).

## El cliente de pruebas por dentro

`django.test.Client` no abre ningún *socket*. Es un `RequestFactory` (que construye peticiones) unido a un `ClientHandler`, que es un `BaseHandler` (capítulo 3) como el de WSGI. `Client.request()` hace esto:

1. Construye un `environ` de WSGI (`_base_environ`) con `SERVER_NAME="testserver"` y las *cookies* guardadas en `HTTP_COOKIE`.
2. Conecta receptores a `template_rendered` (plantillas y contextos) y a `got_request_exception` (la excepción de la vista).
3. El `ClientHandler` carga la cadena de middleware y crea un `WSGIRequest` con `_dont_enforce_csrf_checks = True` (salvo con `Client(enforce_csrf_checks=True)`): por eso un `POST` de prueba pasa `CsrfViewMiddleware` sin *token*.
4. Envía `request_started` y `request_finished` **desconectando** `close_old_connections`, que en un servidor cierra conexiones caducadas (capítulo 12) y en un test se llevaría por delante la transacción.
5. Devuelve la respuesta con extras (`wsgi_request`, `templates`, `context`, `resolver_match`, `json()`) y guarda sus *cookies*: la sesión se mantiene entre peticiones.

```python
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.urls import path

def pedidos_cliente(request, pk):
    cliente = get_object_or_404(Cliente, pk=pk)
    return render(request, "pedidos.html", {"cliente": cliente, "pedidos": list(cliente.pedidos.all())})

def yo(request):
    return JsonResponse({"usuario": request.user.username, "anonimo": request.user.is_anonymous})

def roto(request):
    raise ZeroDivisionError("la vista ha fallado")

urlpatterns = [path("clientes/<int:pk>/", pedidos_cliente), path("yo/", yo), path("roto/", roto)]

from django.test import Client

luis = Cliente.objects.create(nombre="Luis")
Pedido.objects.create(cliente=luis, total=30)
c = Client()
r = c.get(f"/clientes/{luis.pk}/")
print(r.status_code, r.text)  # => 200 Luis: 1 pedidos
print(r.templates, r.context)  # => [] None
print(r.resolver_match.func.__name__, r.wsgi_request.get_host())  # => pedidos_cliente testserver
```

`templates` está vacío porque no hemos llamado a `setup_test_environment()`, que es quien instala el renderizado instrumentado (el ejecutor de Django y pytest-django lo hacen por ti). Si lo activamos, el cliente ve la plantilla y su contexto:

```python
from django.test.utils import setup_test_environment

setup_test_environment(debug=True)  # sin el argumento, respeta settings.DEBUG
r = c.get(f"/clientes/{luis.pk}/")
print([t.name for t in r.templates], r.context["cliente"].nombre)  # => ['pedidos.html'] Luis
```

Si la vista lanza una excepción, `got_request_exception` la guarda y `check_exception` la **vuelve a lanzar** en el test. Así ves la traza original y no un 500 opaco. Si lo que quieres probar es la respuesta de error, crea el cliente con `raise_request_exception=False`:

```python
try:
    c.get("/roto/")
except ZeroDivisionError as e:
    print("en el test:", e)  # => en el test: la vista ha fallado
r = Client(raise_request_exception=False).get("/roto/")
print(r.status_code, type(r.exc_info[1]).__name__)  # => 500 ZeroDivisionError
```

### Usuarios: `login` frente a `force_login`

`c.login(username=..., password=...)` llama a `authenticate()` y al *hasher*: PBKDF2 con 1,5 millones de iteraciones en la 6.1 (capítulo 18), lento a propósito. `force_login(usuario)` se salta la comprobación: llama a `login()` sobre un `HttpRequest` falso, guarda la sesión y copia su *cookie* al cliente. Úsalo en todo test que no pruebe el inicio de sesión, y pon un *hasher* rápido en los ajustes de tests (`create_user` también calcula el *hash*):

```python
from django.contrib.auth.models import User

ana = User.objects.create_user("ana", password="secreta")
print(c.get("/yo/").json())  # => {'usuario': '', 'anonimo': True}
c.force_login(ana)
print(c.get("/yo/").json())  # => {'usuario': 'ana', 'anonimo': False}
print(Client().login(username="ana", password="mala"))  # => False
```

## `RequestFactory`: la vista sin middleware

`RequestFactory` es la mitad de abajo del cliente: construye el `WSGIRequest` y no lo pasa por el middleware. Lo que este haría lo haces tú; por ejemplo, poner `request.user`:

```python
from django.contrib.auth.models import AnonymousUser
from django.test import RequestFactory

peticion = RequestFactory().get("/yo/")
print(hasattr(peticion, "user"))  # => False
peticion.user = AnonymousUser()
print(yo(peticion).content)  # => b'{"usuario": "", "anonimo": true}'
```

Es útil para middleware y decoradores (les pasas una petición fabricada y una `get_response` de mentira). Para las vistas, prefiere `Client`: muchos bugs viven en la frontera con el middleware y las URLs, y `RequestFactory` no los ve.

## Contar consultas

El N+1 del capítulo 10 no rompe ningún test funcional: la página sale bien, con 101 consultas. La defensa es **convertir el número de consultas en una afirmación**. `assertNumQueries(n)` devuelve un `_AssertNumQueriesContext`, subclase de `CaptureQueriesContext` (`django/test/utils.py`):

- Al entrar, pone `connection.force_debug_cursor = True`. La conexión registra las consultas si `force_debug_cursor` o `DEBUG` son ciertos, así que funciona con `DEBUG=False`.
- Apunta la longitud de `connection.queries_log`, un `deque` con un máximo de 9.000 entradas (`queries_limit`).
- Desconecta `reset_queries` de `request_started`, para que una petición del cliente de pruebas no borre el registro a mitad de la medida.
- Al salir, compara cuántas consultas se añadieron y, si no cuadra, las lista en el mensaje de error.

```python
class TestPresupuesto(TestCase):
    def test_listado(self):
        for n in range(3):
            Pedido.objects.create(cliente=Cliente.objects.create(nombre=f"C{n}"), total=n)
        with self.assertNumQueries(1):
            [p.cliente.nombre for p in Pedido.objects.all()]

n, fallos, informe = ejecutar(TestPresupuesto)
lineas = informe[informe.index("AssertionError"):].splitlines()
print(lineas[0])  # => AssertionError: 5 != 1 : 5 queries executed, 1 expected
print(lineas[3].split(" WHERE ")[0])  # => 2. SELECT "tienda_cliente"."id", "tienda_cliente"."nombre" FROM "tienda_cliente"
```

El mensaje lo dice todo: una consulta para los pedidos y una por cada cliente. Son cuatro clientes, no tres, porque el pedido de Luis, creado antes y fuera de cualquier test, está confirmado en la base de datos y el *savepoint* no lo deshace. Con `select_related("cliente")` el test pasa.

Un número exacto es frágil: cualquier cambio legítimo (una consulta de permisos, un `prefetch_related` nuevo) lo rompe. La técnica más robusta es comprobar que el número **no crece con los datos**: se mide con `CaptureQueriesContext` (que sirve también fuera de los tests) con N filas y con 2N, y se exige el mismo número. Lo harás en el ejercicio 2.

Desde la 6.1 tienes además los *fetch modes* (capítulo 10): un `Pedido.objects.fetch_mode(models.FETCH_RAISE)` en el test convierte cualquier carga perezosa en una excepción `FieldFetchBlocked`. Es más estricto que contar, y el error señala la línea exacta.

## pytest-django por dentro

Viniendo de FastAPI, escribirás los tests con pytest (capítulo 24 de *FastAPI por dentro*). pytest-django no reimplementa nada: **adapta lo que acabas de ver a fixtures**. Según `pytest_django/plugin.py` y `fixtures.py` (4.14):

- **Arranque.** Lee `--ds` o `DJANGO_SETTINGS_MODULE`, llama a `django.setup()` y, en la fixture de sesión `django_test_environment`, a `setup_test_environment()`: `DEBUG` vuelve a ser `False` (lo cambia la opción `django_debug_mode`).
- **El bloqueo.** Por defecto, la base de datos está **prohibida**: `DjangoDbBlocker.block()` sustituye `BaseDatabaseWrapper.ensure_connection` por una función que lanza `RuntimeError("Database access not allowed…")`.
- **`django_db_setup`** (ámbito de sesión) llama a la misma `setup_databases()` del ejecutor de Django.
- **`@pytest.mark.django_db`, o la fixture `db`**, activan `_django_db_helper`, que crea **al vuelo una subclase de `TestCase`** (o de `TransactionTestCase` con `transaction=True`), llama a su `_pre_setup()`, hace `yield` y llama a `_post_teardown()`: el *savepoint* por test, sin el nivel de clase.
- **El resto envuelve lo que ya conoces:** `client` y `rf` son `Client()` y `RequestFactory()`; `settings` usa `override_settings`; `django_assert_num_queries` es un `CaptureQueriesContext` con una afirmación, y `django_capture_on_commit_callbacks` es directamente `TestCase.captureOnCommitCallbacks`.

```python
Path("conftest.py").write_text('''
import itertools
import pytest
from catalogo.models import Libro

@pytest.fixture
def crear_libro(db):  # pedir db basta para tener acceso
    numeros = itertools.count(1)
    def crear(**campos):
        campos.setdefault("titulo", f"Libro {next(numeros)}")
        return Libro.objects.create(**campos)
    return crear
''')
Path("test_catalogo.py").write_text('''
import pytest
from django.db import transaction
from catalogo.models import Libro

def test_sin_marca_no_hay_base_de_datos():
    with pytest.raises(RuntimeError, match="Database access not allowed"):
        Libro.objects.count()

@pytest.mark.django_db
def test_con_marca():
    Libro.objects.create(titulo="Dune")
    assert Libro.objects.count() == 1

def test_factoria(crear_libro, django_assert_num_queries):
    crear_libro()
    crear_libro(titulo="Solaris")
    with django_assert_num_queries(1):
        assert sorted(Libro.objects.values_list("titulo", flat=True)) == ["Libro 1", "Solaris"]

def test_on_commit(db, django_capture_on_commit_callbacks):
    avisos = []
    with django_capture_on_commit_callbacks(execute=True) as callbacks:
        with transaction.atomic():
            transaction.on_commit(lambda: avisos.append("enviado"))
    assert len(callbacks) == 1 and avisos == ["enviado"]

def test_ajustes(settings):
    settings.TAMANO_PAGINA = 50
    assert settings.TAMANO_PAGINA == 50
''')
r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--ds=ajustes",
                    "test_catalogo.py"], capture_output=True, text=True)
print(r.returncode, "5 passed" in r.stdout)  # => 0 True
```

La fixture `crear_libro` es una **factoría**: devuelve una función que crea objetos con valores por defecto. Como pide `db`, el test que la usa tiene acceso a la base de datos sin marcarlo.

## Datos de prueba: fixtures y factorías

Las **fixtures de Django** (`fixtures = ["clientes.json"]`, cargadas con `loaddata`) son ficheros JSON con filas y claves primarias fijas: se rompen con cada migración que añade un campo obligatorio, y nadie sabe qué test depende de qué fila. Las **factorías** ganaron porque cada test crea lo que necesita y solo escribe lo que le importa, como `crear_libro(titulo="Solaris")`. La librería habitual es factory_boy, que no está instalada en el entorno de este libro, así que va sin ejecutar:

```py
import factory

class PedidoFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Pedido
    cliente = factory.SubFactory(ClienteFactory)  # crea el cliente si no se lo das
    total = 100

PedidoFactory.create_batch(3)        # 3 pedidos con 3 clientes
PedidoFactory(cliente=ana, total=0)  # solo lo que importa en este test
```

Su trampa es la contraria a la de las fixtures: un `SubFactory` en cadena puede crear diez filas por cada objeto que pides, y la suite se vuelve lenta sin que se note. Cuando muchos tests leen los mismos datos, créalos una vez en `setUpTestData`.

## Tests más rápidos

Una suite de Django lenta casi siempre lo es por las mismas razones:

- **Las migraciones**, que se aplican en cada ejecución. `manage.py test --keepdb` (o `pytest --reuse-db`) conserva la base de datos de pruebas. `pytest --no-migrations` crea las tablas desde los modelos: es más rápido, pero no prueba tus migraciones, así que en CI ejecútalas al menos una vez.
- **El *hasher***: con PBKDF2, cada `create_user` cuesta cientos de milisegundos. En los ajustes de tests, `MD5PasswordHasher`; nunca en producción.
- **El paralelismo**: `manage.py test --parallel` reparte las clases entre procesos, cada uno con su copia de la base de datos (`clone_test_db`). Con pytest, pytest-xdist (`-n`), que añade un sufijo por *worker* al nombre de la base de datos.
- **`TransactionTestCase` de más**: cada test hace un `flush` de todas las tablas.

## Resumen

- `DiscoverRunner.run_tests` prepara el entorno (`DEBUG=False`, correo en memoria, plantillas instrumentadas), crea la base de datos de pruebas aplicando las migraciones y ejecuta primero los `TestCase`.
- `TestCase` aísla con una transacción por clase (`setUpTestData`) y un *savepoint* por test que siempre se deshace. Por eso `on_commit` no se ejecuta sin `captureOnCommitCallbacks(execute=True)`, y los bloqueos o los hilos no se comportan como en producción.
- `TransactionTestCase` usa transacciones reales y vacía las tablas con `flush` tras cada test: correcto pero lento.
- `Client` recorre el middleware sin servidor, desactiva CSRF, conserva las *cookies*, relanza las excepciones de la vista y añade `templates` y `context`. `RequestFactory` fabrica peticiones sin middleware.
- `assertNumQueries` y `CaptureQueriesContext` cuentan consultas aunque `DEBUG` sea `False`. Lo más robusto es exigir que el número no crezca con los datos.
- pytest-django traduce todo a fixtures: bloquea la base de datos por defecto y `django_db` crea al vuelo un `TestCase` por test.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un test con <code>TestCase</code> comprueba que, al crear un pedido, se envía un correo con <code>transaction.on_commit</code>. En local pasa, pero tu compañero dice que el test «no prueba nada». ¿Tiene razón?</summary>

Depende. Si comprueba `len(mail.outbox) == 1` **sin** capturar, solo puede pasar si el correo **no** se envía con `on_commit` sino directamente: justo el bug que se quería evitar. Si comprueba `len(mail.outbox) == 0` como «lo esperado», no prueba nada, porque en un `TestCase` cualquier `on_commit` da cero. La versión correcta captura:

```py
with self.captureOnCommitCallbacks(execute=True) as callbacks:
    crear_pedido(...)
self.assertEqual(len(callbacks), 1)
self.assertEqual(len(mail.outbox), 1)
```

Para probar que un pedido que falla **no** avisa, provoca el fallo dentro de la captura y comprueba que `callbacks` está vacío: Django descarta los `on_commit` de un `atomic()` que se deshace.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un test que falle si el listado de pedidos de <code>/clientes/&lt;pk&gt;/</code> hace N+1, sin fijar un número exacto de consultas.</summary>

La idea es medir con pocos datos y con más, y exigir el mismo número. Con `Client` y `CaptureQueriesContext`:

```python
from django.test.utils import CaptureQueriesContext

def consultas_pagina(url):
    with CaptureQueriesContext(connection) as ctx:
        assert Client().get(url).status_code == 200
    return len(ctx)

maria = Cliente.objects.create(nombre="María")
Pedido.objects.create(cliente=maria, total=1)
con_uno = consultas_pagina(f"/clientes/{maria.pk}/")
for total in range(10):
    Pedido.objects.create(cliente=maria, total=total)
print(consultas_pagina(f"/clientes/{maria.pk}/") == con_uno)  # => True
```

Un `Client()` nuevo, sin sesión, deja fuera las consultas de sesión y usuario (que también serían constantes). Si la plantilla leyera `pedido.cliente.nombre`, el test seguiría pasando: un *related manager* deja puesta la relación inversa al cargar. Si leyera otra relación de cada pedido, el segundo número crecería y el test fallaría.
</details>

<details class="ej" markdown="1">
<summary>3. En CI, la suite tarda 9 minutos. La mitad de las clases heredan de <code>TransactionTestCase</code> porque «con <code>TestCase</code> fallaban cosas raras». ¿Qué investigarías y en qué orden?</summary>

Primero, **por qué fallaban con `TestCase`**. Las causas típicas no necesitan `TransactionTestCase`:

1. **Un `on_commit` que no se ejecutaba**: `captureOnCommitCallbacks(execute=True)` en esos tests.
2. **Un `IntegrityError` provocado a propósito**, que rompe la transacción del test: envuelve la operación en su propio `with transaction.atomic():`, que crea un *savepoint* y lo deshace sin tocar el resto.
3. **Datos de un test que aparecen en otro**, guardados en atributos de clase o en cachés de módulo (`lru_cache`, la caché de Django). `TransactionTestCase` no lo arregla: el `flush` vacía las tablas, no tu caché.

Después, mide con `manage.py test --durations 20` (o `pytest --durations=20`). Si dominan los `flush`, volver a `TestCase` es lo que más ahorra; después, el *hasher*, `--keepdb` y `--parallel`. Lo que de verdad necesite *commits* reales, márcalo con `@tag("lento")` y exclúyelo de la ejecución rápida con `--exclude-tag lento`.
</details>
