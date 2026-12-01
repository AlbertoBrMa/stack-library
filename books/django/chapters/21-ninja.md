# Django Ninja

Si vienes de FastAPI, Django Ninja te resultará familiar en cinco minutos: `@api.get`, parámetros con tipos, Pydantic para el cuerpo y la respuesta, 422 cuando algo no valida y `/docs`. Esa familiaridad es su ventaja y su trampa, porque debajo no hay Starlette: hay vistas, URLs y ORM de Django, y lo que en FastAPI resolvían las dependencias aquí lo resuelven otras piezas, o nadie.

Vas a ver cómo Ninja convierte una función en una URL de Django, cómo lee la firma, qué hace con la respuesta, una comparación con FastAPI comprobada en el código de la 1.8, y tres temas que se ganan o se pierden en producción: autenticación, async y paginación.

## El laboratorio

Ninja no necesita estar en `INSTALLED_APPS`, pero hay que **importarlo después de `django.setup()`**: al importarse, `ninja/conf.py` valida los ajustes con un modelo de Pydantic (`Settings.model_validate(django_settings)`) y `ninja/security/session.py` lee `settings.SESSION_COOKIE_NAME`. Antes de configurar Django, el import falla con un `ValidationError` de Pydantic que envuelve un `ImproperlyConfigured`. Con `manage.py` no lo notas; en un script o un test, sí.

```python
import asyncio
import functools
import logging
import sys
import types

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
    ALLOWED_HOSTS=["testserver"],
    INSTALLED_APPS=[
        "django.contrib.contenttypes", "django.contrib.auth",
        "django.contrib.sessions", "tienda.apps.TiendaConfig",
    ],
    # en un fichero, no en memoria: el ORM async usa otro hilo, con su propia conexión
    DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": "tienda.sqlite3"}},
    ROOT_URLCONF=__name__,
    MIDDLEWARE=[
        "django.contrib.sessions.middleware.SessionMiddleware",
        "django.contrib.auth.middleware.AuthenticationMiddleware",
    ],
)
django.setup()
logging.disable(logging.WARNING)  # silencia los avisos "Not Found: /…" de django.request

from django.contrib.auth.models import User
from django.core.management import call_command
from django.db import connection, models
from django.test import AsyncClient, Client
from django.urls import clear_url_caches, path

from ninja import Field, ModelSchema, NinjaAPI, Router, Schema, Status  # después de setup()

call_command("migrate", run_syncdb=True, verbosity=0)

class Libro(models.Model):
    titulo = models.CharField(max_length=100)
    paginas = models.PositiveIntegerField()
    autor = models.ForeignKey(User, on_delete=models.CASCADE)

    class Meta:
        app_label = "tienda"

with connection.schema_editor() as editor:
    editor.create_model(Libro)
ana = User.objects.create_user("ana", password="x")
```

El comentario de `DATABASES` importa. Con SQLite en memoria, cada conexión es una base de datos distinta, y como las conexiones de Django son por hilo (capítulo 12), las consultas que `sync_to_async` ejecuta en otro hilo no verían las tablas.

## De la función a la URL de Django

```python
api = NinjaAPI()

class LibroIn(Schema):
    titulo: str = Field(max_length=100)
    paginas: int = Field(gt=0)

class LibroOut(Schema):
    id: int
    titulo: str
    autor: str = Field(alias="autor.username")

@api.post("/libros", response={201: LibroOut})
def crear(request, datos: LibroIn):
    return Status(201, Libro.objects.create(autor=ana, **datos.model_dump()))

@api.get("/libros", response=list[LibroOut])
def listar(request, minimo: int = 0):
    return Libro.objects.filter(paginas__gte=minimo).order_by("id")

@api.get("/libros/{int:libro_id}", response=LibroOut)
def detalle(request, libro_id: int):
    return Libro.objects.get(pk=libro_id)

urlpatterns = [path("api/", api.urls)]
for patron in api.urls[0]:
    print(repr(str(patron.pattern)), patron.name)
```

```text
'openapi.json' openapi-json
'docs' openapi-view
'libros' crear
'libros' listar
'libros/<int:libro_id>' detalle
'' api-root
```

Por dentro (`ninja/main.py`, `ninja/router.py` y `ninja/operation.py`) pasa esto:

1. `@api.get` delega en el `Router` por defecto de la API, cuyo `add_api_operation` guarda la función en un `PathView`, uno por ruta. Cada `PathView` tiene una lista de `Operation`, una por método.
2. `api.urls` devuelve la tupla `(patrones, "ninja", espacio_de_nombres)` que espera `path(..., include)`. Por eso se monta con `path("api/", api.urls)`, sin `include()`. Es una propiedad: los patrones se generan al leerla, y a partir de ese momento los *routers* quedan congelados.
3. `replace_path_param_notation` cambia `{` por `<`: `{int:libro_id}` es literalmente el convertidor `<int:libro_id>` de Django (capítulo 4).
4. Cada `PathView` produce una función de vista, marcada `csrf_exempt`, que busca en su lista la operación del método de la petición (si no hay, 405) y llama a su `run`.

Fíjate en `'libros'` repetido: hay un `URLPattern` por operación, pero los dos apuntan al mismo `PathView`. El *resolver* siempre se queda con el primero, que reparte por método.

Del punto 3 sale una diferencia con FastAPI. Allí, `/libros/abc` con un `libro_id: int` da un 422; aquí, el convertidor `int` de Django no casa y el *resolver* devuelve un **404** sin que Ninja llegue a enterarse. Y si no pones convertidor (`{libro_id}`), Django acepta cualquier texto y es Ninja quien valida, con 422.

## La firma como contrato

Al registrar la operación, `ViewSignature` (`ninja/signature/details.py`) lee la firma con anotaciones y clasifica cada parámetro:

- `request` se salta: **siempre** es el primer argumento, a diferencia de FastAPI, donde pides `Request` solo si lo necesitas.
- Si el valor por defecto es `Query(...)`, `Path(...)`, `Body(...)`, `Header(...)`… (o va en `Annotated`), manda eso.
- Si el nombre aparece en la ruta, es de ruta.
- Si el tipo es un modelo de Pydantic o una colección, es del cuerpo.
- Todo lo demás es de consulta.

Son las mismas reglas que FastAPI. Lo propio de Ninja es lo siguiente: `_create_models` agrupa los parámetros por origen y crea **una clase de Pydantic por grupo** con `type()` (`PathParams`, `QueryParams`, `BodyParams`…). En cada petición, `Operation._get_values` resuelve cada modelo contra la petición, acumula los `ValidationError` de todos y, si hay alguno, lanza un error que se convierte en 422:

```python
print([m.__name__ for m in detalle._ninja_operation.models])  # => ['PathParams']
print([m.__name__ for m in crear._ninja_operation.models])  # => ['BodyParams']

cliente = Client()
r = cliente.post("/api/libros", {"titulo": "Dune", "paginas": 600}, content_type="application/json")
print(r.status_code, r.json())  # => 201 {'id': 1, 'titulo': 'Dune', 'autor': 'ana'}
r = cliente.post("/api/libros", {"titulo": "X", "paginas": 0}, content_type="application/json")
print(r.status_code, r.json()["detail"][0]["loc"])  # => 422 ['body', 'datos', 'paginas']
print(cliente.get("/api/libros?minimo=x").json()["detail"][0]["type"])  # => int_parsing
print(cliente.get("/api/libros/abc").status_code)  # => 404
```

El `loc` dice de dónde venía el dato (`body`), qué parámetro era (`datos`) y qué campo falló, como en FastAPI. La validación ocurre entera **antes** de llamar a tu función: no pasa lo de DRF, donde el error del cuerpo saltaba dentro del método (capítulo 20).

## *Schemas* y respuesta

`ninja.Schema` es un `BaseModel` de Pydantic con `from_attributes=True` y una metaclase propia. Al validar un objeto, Ninja no se lo da tal cual a Pydantic: lo envuelve en un `DjangoGetter` (`ninja/schema.py`) que adapta Django a Pydantic:

- Si el atributo no existe, prueba con la resolución de variables de las plantillas (`django.template.Variable`). Por eso `alias="autor.username"` funciona: es la misma sintaxis de puntos que `{{ libro.autor.username }}`.
- Si el valor es un *manager* o un `QuerySet`, lo convierte en lista; si es invocable, lo llama; si es un `FieldFile`, devuelve su URL.
- Los métodos estáticos `resolve_<campo>` del *schema* calculan campos a medida.

La respuesta la trata `Operation._result_to_response`:

- Si la función devuelve un `HttpResponse`, sale tal cual.
- `Status(codigo, valor)` (1.6) elige el código. La tupla `(201, valor)` que se usaba antes sigue funcionando, con un `DeprecationWarning`.
- Con `response=`, Ninja crea al registrar un modelo envoltorio, `NinjaResponseSchema`, con un único campo `response` del tipo declarado; valida el resultado con él y hace `model_dump()["response"]`. El envoltorio es lo que permite declarar `list[LibroOut]` o `dict[str, int]` igual que un modelo.
- Si el código devuelto no está en `response={...}`, lanza `ConfigError`: no hay "respuesta sin declarar".

El efecto práctico es el mismo `response_model` de FastAPI: la respuesta **filtra** los campos. Si el modelo de Django tiene `password` y el *schema* no, no sale.

`ModelSchema` genera los campos desde el modelo, como `ModelSerializer`, pero no lo traslada todo:

```python
class LibroSchema(ModelSchema):
    class Meta:
        model = Libro
        fields = ["id", "titulo", "paginas"]

propiedades = LibroSchema.model_json_schema()["properties"]
print(propiedades["titulo"]["maxLength"], "minimum" in propiedades["paginas"])  # => 100 False
print(propiedades["id"]["default"], LibroSchema.model_json_schema()["required"])  # => None ['titulo', 'paginas']
```

`max_length` llega, pero el `PositiveIntegerField` sale como entero sin mínimo: un `-5` pasaría la validación y fallaría después en la base de datos (con la `CHECK` que pone Django). Y `id` es opcional, porque al crear no lo tienes. Para la entrada, un *schema* escrito a mano como `LibroIn` suele ser más honesto.

## Comparación con FastAPI

Lo que sigue está comprobado en el código de Ninja 1.8 y de Django 6.1, no en la documentación de marketing:

| | FastAPI | Django Ninja 1.8 |
|---|---|---|
| Parámetros por la firma, cuerpo con Pydantic, 422 | Sí | Sí |
| Modelos de respuesta que filtran | `response_model` | `response=`, también por código |
| OpenAPI y `/docs` | Sí | Sí (Swagger por defecto, Redoc opcional) |
| Manejadores de excepciones | `exception_handler` | `@api.exception_handler` |
| Inyección de dependencias (`Depends`) | Sí, con caché y `yield` | **No existe** |
| `dependency_overrides` en tests | Sí | No |
| *Lifespan* | Sí | **No**: el `ASGIHandler` de Django rechaza todo lo que no sea `http` |
| Tareas en segundo plano | `BackgroundTasks` | No (capítulo 23) |
| WebSockets | Sí | No (en Django hace falta Channels) |
| *Streaming* JSON Lines y SSE | Sí | Sí, desde la 1.6 |
| Endpoints síncronos | Al pool de hilos de AnyIO | Los ejecuta Django (capítulo 6) |
| Validación de la ruta | Pydantic (422) | Convertidores de Django (404) |

La ausencia que más se nota es `Depends`. En `ninja/` no aparece ni la palabra. ¿Qué haces con lo que en FastAPI eran dependencias?

- **La sesión de base de datos** no hace falta: el ORM de Django gestiona la conexión por hilo y la cierra con `request_finished` (capítulo 12). Las transacciones, con `transaction.atomic` o `ATOMIC_REQUESTS`.
- **El usuario actual** lo da la autenticación de Ninja en `request.auth` (siguiente sección).
- **La configuración**, `django.conf.settings`.
- **Lo transversal** (cabeceras, medir tiempos, cachés) va en un decorador. `decorate_view` aplica a una operación cualquier decorador de vista de Django, y `api.add_decorator` o `router.add_decorator` lo aplican a todas. Con `mode="view"` envuelven `operation.run` (antes de autenticar y validar; reciben y devuelven respuestas HTTP), y con `mode="operation"`, tu función (después de validar; reciben lo que devuelves).
- **El resto** son funciones normales que llamas desde la vista. Pierdes la resolución automática y la caché por petición; ganas que no hay magia.

```python
@api.exception_handler(Libro.DoesNotExist)
def no_existe(request, exc):
    return api.create_response(request, {"detail": "no existe"}, status=404)

def marcar(func):
    @functools.wraps(func)
    def envoltorio(request, *args, **kwargs):
        respuesta = func(request, *args, **kwargs)
        respuesta["X-Api"] = "ninja"
        return respuesta
    return envoltorio

api2 = NinjaAPI(urls_namespace="api2")
api2.add_exception_handler(Libro.DoesNotExist, no_existe)
api2.add_router("", api.default_router)  # un router se puede montar en varias APIs (1.6)
api2.add_decorator(marcar, mode="view")
urlpatterns.append(path("api2/", api2.urls))
clear_url_caches()

r = cliente.get("/api2/libros/99")
print(r.status_code, r.json(), r.headers["X-Api"])  # => 404 {'detail': 'no existe'} ninja
# @api.exception_handler también registró el manejador en `api`: para ver qué pasa sin él,
# una tercera API con las mismas rutas y sin manejador.
api3 = NinjaAPI(urls_namespace="api3")
api3.add_router("", api.default_router)
urlpatterns.append(path("api3/", api3.urls))
clear_url_caches()
try:
    cliente.get("/api3/libros/99")
except Libro.DoesNotExist:
    print("sin manejador: la excepción llega a Django")  # => sin manejador: la excepción llega a Django
```

Sin manejador, `DoesNotExist` no es un 404: con `DEBUG = False`, el manejador por defecto de Ninja relanza la excepción "para que Django se encargue", y eso es un 500 (con `DEBUG = True`, Ninja devuelve él mismo un 500 con la traza en texto). `Http404`, en cambio, sí tiene manejador: usa `get_object_or_404`, como en una vista normal.

## Autenticación

En Ninja, una autenticación es **cualquier invocable** que recibe la petición y devuelve algo verdadero (el usuario, el *token*, lo que quieras) o algo falso. `Operation._run_authentication` prueba los de la lista en orden; el primero que devuelve algo verdadero gana y su resultado queda en `request.auth`. Si ninguno, `AuthenticationError`, que es un 401. Se puede poner en la API, en un *router* o en cada operación, y `auth=None` la quita en una operación concreta.

Las clases de `ninja.security` son plantillas: `HttpBearer` lee `Authorization: Bearer …` y llama a tu `authenticate(request, token)`; `APIKeyHeader`, `APIKeyQuery` y `APIKeyCookie` leen una clave; y `django_auth` (una instancia de `SessionAuth`) devuelve `request.user` si está autenticado. Esta última necesita `SessionMiddleware` y `AuthenticationMiddleware`.

Como todas las vistas de Ninja son `csrf_exempt`, el CSRF (capítulo 19) lo comprueba la autenticación por cookie: `APIKeyCookie._get_key` llama a `ninja.utils.check_csrf`, que ejecuta a mano `CsrfViewMiddleware`. Las autenticaciones por cabecera no lo hacen, y es correcto.

```python
from ninja.security import HttpBearer, django_auth

class TokenFijo(HttpBearer):
    def authenticate(self, request, token):
        return ana if token == "secreto" else None

privada = NinjaAPI(urls_namespace="privada", auth=[TokenFijo(), django_auth])

@privada.get("/yo")
def yo(request):
    return {"usuario": request.auth.username}

@privada.post("/yo")
def yo_post(request):
    return {"usuario": request.auth.username}

@privada.get("/salud", auth=None)
def salud(request):
    return {"ok": True}

urlpatterns.append(path("privada/", privada.urls))
clear_url_caches()

print(cliente.get("/privada/yo").status_code, cliente.get("/privada/salud").json())  # => 401 {'ok': True}
print(cliente.get("/privada/yo", headers={"Authorization": "Bearer secreto"}).json())  # => {'usuario': 'ana'}

navegador = Client(enforce_csrf_checks=True)
navegador.force_login(ana)
print(navegador.get("/privada/yo").json())  # => {'usuario': 'ana'}
r = navegador.post("/privada/yo")
print(r.status_code, r.json())  # => 403 {'detail': 'CSRF check Failed'}
```

El POST con sesión y sin *token* CSRF se rechaza. A diferencia de DRF, Ninja no tiene capa de permisos: "solo el dueño puede editar" lo compruebas tú, filtrando por el usuario en la consulta (capítulo 20).

## async

Si la función es `async def`, `PathView.add_operation` crea una `AsyncOperation` y marca el `PathView` como asíncrono; su función de vista es una corrutina, y Django la ejecuta sin cambio de contexto bajo ASGI (capítulo 6). Si en la misma ruta conviven una operación síncrona y otra asíncrona, la síncrona se ejecuta con `sync_to_async`.

Pero ojo con dónde ocurre cada cosa. En `AsyncOperation.run`, tu corrutina se espera con `await`, y después `_result_to_response` valida la respuesta **de forma síncrona, dentro del bucle de eventos**. Si el *schema* toca una relación que no está cargada, Django tendría que hacer una consulta síncrona en un contexto async, y lo prohíbe:

```python
import pydantic

asincrona = Router()

@asincrona.get("/mal/{int:libro_id}", response=LibroOut)
async def detalle_mal(request, libro_id: int):
    return await Libro.objects.aget(pk=libro_id)

@asincrona.get("/bien/{int:libro_id}", response=LibroOut)
async def detalle_bien(request, libro_id: int):
    return await Libro.objects.select_related("autor").aget(pk=libro_id)

api_async = NinjaAPI(urls_namespace="async")
api_async.add_router("", asincrona)
urlpatterns.append(path("async/", api_async.urls))
clear_url_caches()

async def probar():
    cliente_async = AsyncClient()
    try:
        await cliente_async.get("/async/mal/1")
    except pydantic.ValidationError as e:
        print(type(e).__name__, "SynchronousOnlyOperation" in str(e))
    r = await cliente_async.get("/async/bien/1")
    print(r.status_code, r.json())

asyncio.run(probar())
print(type(detalle_bien._ninja_operation).__name__)  # => AsyncOperation
```

```text
ValidationError True
200 {'id': 1, 'titulo': 'Dune', 'autor': 'ana'}
```

La consulta de `aget` funciona (por dentro es `sync_to_async(self.get)`, como viste en el capítulo 6); lo que falla es `alias="autor.username"`, que, al no estar cargado el autor, intenta una consulta síncrona. Fíjate en cómo llega el error: Pydantic captura la `SynchronousOnlyOperation` al leer el atributo y la convierte en un `ValidationError` del `NinjaResponseSchema` ("Error extracting attribute"), que acaba en un 500. Si ves ese mensaje en una vista async, ya sabes qué buscar. La regla en vistas async: **carga todo lo que el *schema* va a leer** (`select_related`, `prefetch_related`) o devuelve ya datos planos. Y recuerda que el ORM async de Django es `sync_to_async` por dentro: una vista async que solo consulta la base de datos no es más rápida que una síncrona, y puede ser algo más lenta. Compensa cuando la vista espera a algo externo (otra API con `httpx`, un LLM) y quieres no ocupar un hilo mientras tanto.

## Paginación

`@paginate` (`ninja/pagination.py`) envuelve tu función: la tuya devuelve un `QuerySet` entero, y el envoltorio lo corta y cuenta. Para que aparezcan `limit` y `offset` en la firma sin escribirlos, usa el mecanismo interno `_ninja_contribute_args`, que añade parámetros a la operación, y cambia el modelo de respuesta por uno con `items` y `count`. Por defecto usa `LimitOffsetPagination` (configurable con `NINJA_PAGINATION_CLASS`); hay también `PageNumberPagination` y, desde la 1.6, `CursorPagination`.

```python
from django.test.utils import CaptureQueriesContext
from ninja.pagination import paginate

Libro.objects.bulk_create([Libro(titulo=f"L{i}", paginas=100 + i, autor=ana) for i in range(5)])
paginada = Router()

@paginada.get("/", response=list[LibroOut])
@paginate
def todos(request):
    return Libro.objects.select_related("autor").order_by("id")

api_pag = NinjaAPI(urls_namespace="pag")
api_pag.add_router("", paginada)
urlpatterns.append(path("pag/", api_pag.urls))
clear_url_caches()

r = cliente.get("/pag/?limit=2&offset=1").json()
print([l["titulo"] for l in r["items"]], r["count"])  # => ['L0', 'L1'] 6
with CaptureQueriesContext(connection) as consultas:
    cliente.get("/pag/?limit=2")
print(len(consultas))  # => 2
print(cliente.get("/pag/?limit=1000000").status_code)  # => 200
```

Dos consultas: la página y el `COUNT(*)`, que en tablas grandes puede costar más que la página (por eso existe `CursorPagination`, que no cuenta).

La última línea es el aviso importante: `NINJA_PAGINATION_MAX_LIMIT` vale infinito por defecto, así que **cualquiera puede pedir un millón de filas**. En producción, ponle un tope (`NINJA_PAGINATION_MAX_LIMIT = 100`) o pasa `max_limit` a la clase de paginación.

## Tests

Puedes probar una API de Ninja con el `Client` de Django, como en todo el capítulo: pasa por el middleware y las URLs, así que prueba lo mismo que verá producción. Ninja trae además `ninja.testing.TestClient` (y `TestAsyncClient`), que recibe una API o un *router*, busca la operación en sus propios patrones y llama a la vista **directamente**, sin middleware ni `ROOT_URLCONF`. Desde la 1.7 construye un `HttpRequest` real, y acepta `user=` para simular el usuario:

```python
from ninja.testing import TestClient

tc = TestClient(privada)
print(tc.get("/yo", user=ana).json())  # => {'usuario': 'ana'}
print(tc.get("/salud").json())  # => {'ok': True}
```

Es cómodo para un *router* aislado, pero no ve el middleware (sesiones, CSRF, `ALLOWED_HOSTS`). Y sin `dependency_overrides`, un servicio externo se sustituye con `unittest.mock.patch` (capítulo 19 de *Python por dentro*).

## Resumen

- Importa Ninja después de `django.setup()`: valida los ajustes al importarse.
- `@api.get` guarda una `Operation` en el `PathView` de su ruta; `api.urls` genera `URLPattern` de Django con vistas `csrf_exempt`. `{int:id}` es un convertidor de Django: lo que no casa es un 404, no un 422.
- `ViewSignature` clasifica los parámetros con las reglas de FastAPI y crea un modelo de Pydantic por origen; todo se valida antes de llamar a tu función.
- `Schema` usa `DjangoGetter`: alias con puntos, *managers* a listas, `resolve_<campo>`. `response=` filtra la salida; `Status` elige el código. `ModelSchema` no traslada todas las restricciones.
- No hay `Depends`, *lifespan*, `dependency_overrides`, tareas en segundo plano ni WebSockets. Usa `request.auth`, el ORM, `settings`, decoradores (`add_decorator`, `decorate_view`) y funciones normales.
- La autenticación es una lista de invocables; el primero que devuelve algo verdadero llena `request.auth`. La de cookie (`django_auth`) comprueba el CSRF. No hay capa de permisos.
- En vistas async, la respuesta se serializa en el bucle: las relaciones sin cargar dan `SynchronousOnlyOperation`. El ORM async es `sync_to_async`.
- `@paginate` añade `limit`/`offset`, hace dos consultas y no tiene tope por defecto.
- `ninja.testing.TestClient` llama a la vista sin middleware; `Client` de Django prueba la pila completa.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero migra un endpoint de FastAPI: <code>def detalle(libro_id: int, db: Session = Depends(get_db))</code>. Lo copia en Ninja como <code>def detalle(request, libro_id: int, db: Session = None)</code>. ¿Qué hace Ninja con <code>db</code>? ¿Cómo debería quedar?</summary>

Ninja no conoce `Depends`, así que aplica sus reglas a `db`: no está en la ruta, y su tipo no es un modelo de Pydantic ni una colección, así que es un **parámetro de consulta** opcional. En el mejor caso, Ninja falla al crear el modelo de Pydantic porque `Session` no es un tipo que sepa validar; en el peor (con un tipo simple), aparece en `/docs` como `?db=` y cualquier cliente puede mandarlo.

En Django no hace falta inyectar la sesión: el ORM ya gestiona la conexión del hilo. Queda así:

```python
from django.shortcuts import get_object_or_404

ej1 = Router()

@ej1.get("/{int:libro_id}", response=LibroOut)
def detalle_ej1(request, libro_id: int):
    return get_object_or_404(Libro.objects.select_related("autor"), pk=libro_id)

api_ej1 = NinjaAPI(urls_namespace="ej1")
api_ej1.add_router("", ej1)
urlpatterns.append(path("ej1/", api_ej1.urls))
clear_url_caches()
print(cliente.get("/ej1/1").json(), cliente.get("/ej1/99").status_code)  # => {'id': 1, 'titulo': 'Dune', 'autor': 'ana'} 404
```

Si lo que hacía `get_db` era abrir una transacción, el equivalente es `transaction.atomic()` dentro de la vista o `ATOMIC_REQUESTS` (capítulo 11).
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una operación <code>PATCH /libros/{id}</code> que solo deje cambiar sus libros al autor autenticado (por sesión), devuelva 404 si el libro no es suyo y acepte campos sueltos con <code>PatchDict</code>. Comprueba que <code>paginas=0</code> se rechaza.</summary>

`PatchDict[Esquema]` acepta cualquier subconjunto de los campos y entrega un diccionario solo con los que llegaron. Filtrar por autor **en la consulta** hace que el libro ajeno no exista para el usuario. Pero hay una trampa, y la última línea la destapa:

```python
from typing import Annotated
from django.shortcuts import get_object_or_404
from ninja import PatchDict

def registrar_edicion(esquema, prefijo):
    edicion = Router(auth=django_auth)

    @edicion.patch("/{int:libro_id}", response=LibroOut)
    def editar(request, libro_id: int, cambios: PatchDict[esquema]):
        libro = get_object_or_404(Libro, pk=libro_id, autor=request.auth)
        for campo, valor in cambios.items():
            setattr(libro, campo, valor)
        libro.save(update_fields=list(cambios))
        return libro

    api_ed = NinjaAPI(urls_namespace=prefijo)
    api_ed.add_router("", edicion)
    urlpatterns.append(path(f"{prefijo}/", api_ed.urls))
    clear_url_caches()

registrar_edicion(LibroIn, "ed")
luis = User.objects.create_user("luis")
de_ana = Client(); de_ana.force_login(ana)
de_luis = Client(); de_luis.force_login(luis)
print(de_ana.patch("/ed/1", {"paginas": 612}, content_type="application/json").json())  # => {'id': 1, 'titulo': 'Dune', 'autor': 'ana'}
print(de_luis.patch("/ed/1", {"paginas": 1}, content_type="application/json").status_code)  # => 404
print(de_ana.patch("/ed/1", {"paginas": 0}, content_type="application/json").status_code)  # => 200
```

¡El `paginas=0` pasa! El motivo está en `ninja/patch_dict.py`: `create_patch_schema` crea una subclase del *schema* en la que redefine cada campo como `Optional[tipo]`, con la anotación original pero **sin el `Field(gt=0)`**, que se pierde. Con `PatchDict`, las restricciones tienen que ir dentro de la anotación, con `Annotated`, para que viajen con el tipo:

```python
class LibroPatch(Schema):
    titulo: Annotated[str, Field(max_length=100)]
    paginas: Annotated[int, Field(gt=0)]

registrar_edicion(LibroPatch, "ed2")
print(de_ana.patch("/ed2/1", {"paginas": 0}, content_type="application/json").status_code)  # => 422
print(de_ana.patch("/ed2/1", {"paginas": 612}, content_type="application/json").status_code)  # => 200
print(Libro.objects.get(pk=1).paginas)  # => 612
```

Es el tipo de detalle que solo se ve leyendo el código o con un test que pruebe el caso inválido: la documentación de `PatchDict` no lo menciona (en la 1.8). `update_fields` limita el `UPDATE` a lo que cambió (capítulo 11). El cliente de pruebas de Django no comprueba el CSRF por defecto; un navegador real tendría que mandar `X-CSRFToken`.
</details>

<details class="ej" markdown="1">
<summary>3. En producción, un endpoint paginado de Ninja tumba la base de datos de vez en cuando. En los logs ves peticiones con <code>?limit=500000</code>. Explica la causa y arréglalo sin tocar los ajustes globales.</summary>

`LimitOffsetPagination` toma su tope de `NINJA_PAGINATION_MAX_LIMIT`, que por defecto es infinito: `paginate_queryset` hace `min(pagination.limit, self.max_limit)`, y con infinito gana el `limit` del cliente. Medio millón de filas se cargan, se convierten en modelos, se validan con Pydantic y se serializan a JSON en un solo proceso.

La clase acepta `max_limit` en el constructor, y `@paginate(Clase, **parametros)` se lo pasa:

```python
from ninja.pagination import LimitOffsetPagination

protegida = Router()

@protegida.get("/", response=list[LibroOut])
@paginate(LimitOffsetPagination, max_limit=3)
def todos_con_tope(request):
    return Libro.objects.select_related("autor").order_by("id")

api_tope = NinjaAPI(urls_namespace="tope")
api_tope.add_router("", protegida)
urlpatterns.append(path("tope/", api_tope.urls))
clear_url_caches()
r = cliente.get("/tope/?limit=500000").json()
print(len(r["items"]), r["count"])  # => 3 6
```

El cliente sigue pudiendo pedir `limit=500000`, pero recibe como mucho tres elementos. En un proyecto real pondrías además `NINJA_PAGINATION_MAX_LIMIT` en los ajustes, para que ningún endpoint nuevo nazca sin tope, y revisarías el `COUNT(*)` si la tabla es grande (`CursorPagination`).
</details>
