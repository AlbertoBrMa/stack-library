# Django REST Framework por dentro

Django REST Framework (DRF) es la forma más extendida de hacer APIs con Django: si heredas un proyecto con API, lo más probable es que sea DRF. Viniendo de FastAPI parece mucha ceremonia (clases de vista, de *serializer*, de permisos, *routers*, y ningún tipo anotado), pero todo cuelga de un único método, `APIView.dispatch`, la versión DRF del recorrido del capítulo 3.

Vas a seguir ese recorrido: cómo `APIView` envuelve la vista de Django, cuándo se parsea el cuerpo, por qué sin credenciales a veces da 401 y a veces 403, dónde se comprueban los permisos por objeto (y dónde **no**), cómo valida un *serializer* frente a Pydantic, qué genera un `ModelSerializer`, cómo un *router* convierte un *viewset* en URLs y en qué estado está el proyecto.

## El laboratorio

DRF es una app de Django: necesita `"rest_framework"` en `INSTALLED_APPS`, y su configuración va en un único ajuste, `REST_FRAMEWORK`, que lee `rest_framework.settings.api_settings` de forma perezosa.

```python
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
    DEBUG=True,
    SECRET_KEY="solo-para-ejemplos",
    ALLOWED_HOSTS=["testserver"],
    INSTALLED_APPS=[
        "django.contrib.contenttypes", "django.contrib.auth",
        "rest_framework", "tienda.apps.TiendaConfig",
    ],
    DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}},
    ROOT_URLCONF=__name__,
    MIDDLEWARE=[],
    REST_FRAMEWORK={"DEFAULT_THROTTLE_RATES": {"busquedas": "2/min"}},
)
django.setup()

import logging
logging.disable(logging.WARNING)  # silencia los avisos "Unauthorized: /…" de django.request

from django.contrib.auth.models import User
from django.core.management import call_command
from django.db import connection, models
from django.urls import clear_url_caches, include, path
from rest_framework import authentication, exceptions, permissions, serializers
from rest_framework.response import Response
from rest_framework.test import APIClient
from rest_framework.views import APIView

call_command("migrate", run_syncdb=True, verbosity=0)
ana = User.objects.create_user("ana")
luis = User.objects.create_user("luis")
```

## `APIView`: una vista de Django con su propio ciclo

`APIView` hereda de `django.views.View` (capítulo 5), así que `as_view()` sigue devolviendo una función que el *resolver* de URLs llama con un `HttpRequest`. Pero el `as_view` de DRF (`rest_framework/views.py`) añade tres cosas antes de devolverla:

- Si la clase tiene un `queryset`, le sustituye `_fetch_all` por una función que lanza `RuntimeError`: ese `queryset` se comparte entre peticiones, y si alguien lo evaluara, su caché (capítulo 8) serviría los datos de la primera petición para siempre. Hay que usar `.all()` o `get_queryset()`.
- Pone `login_required = False`, para que `LoginRequiredMiddleware` (capítulo 18) no la toque: eso es cosa de los permisos.
- La envuelve en `csrf_exempt`; el CSRF lo comprueba `SessionAuthentication` (capítulo 19).

Luego, `dispatch` hace el trabajo. Simplificado, es esto:

```py
def dispatch(self, request, *args, **kwargs):
    request = self.initialize_request(request, *args, **kwargs)  # HttpRequest -> Request
    try:
        self.initial(request, *args, **kwargs)  # negociación, versión, auth, permisos, throttling
        handler = getattr(self, request.method.lower(), self.http_method_not_allowed)
        response = handler(request, *args, **kwargs)
    except Exception as exc:
        response = self.handle_exception(exc)  # APIException -> Response con su código
    self.response = self.finalize_response(request, response, *args, **kwargs)
    return self.response
```

Toda la política de la API (cómo se autentica, quién puede pasar, cuántas veces) ocurre en `initial`, **antes** de tu método, y cualquier excepción de cualquier fase acaba en `handle_exception`. Vamos a verlo con una autenticación propia por cabecera y un permiso que deja rastro:

```python
traza = []

class CabeceraAuth(authentication.BaseAuthentication):
    def authenticate(self, request):
        traza.append("autenticar")
        nombre = request.headers.get("X-Usuario")
        if nombre is None:
            return None  # "no es para mí": prueba el siguiente autenticador
        try:
            return (User.objects.get(username=nombre), None)  # (user, auth)
        except User.DoesNotExist:
            raise exceptions.AuthenticationFailed("usuario desconocido")

    def authenticate_header(self, request):
        return "X-Usuario"

class Autenticado(permissions.BasePermission):
    def has_permission(self, request, view):
        traza.append("permisos")
        return request.user.is_authenticated

class Eco(APIView):
    authentication_classes = [CabeceraAuth]
    permission_classes = [Autenticado]

    def post(self, request):
        traza.append("handler")
        return Response({"usuario": request.user.username, "datos": request.data})

urlpatterns = [path("eco/", Eco.as_view())]
cliente = APIClient()

r = cliente.post("/eco/", {"x": 1}, format="json", headers={"X-Usuario": "ana"})
print(r.status_code, r.json())  # => 200 {'usuario': 'ana', 'datos': {'x': 1}}
print(traza)  # => ['autenticar', 'permisos', 'handler']
print(Eco.as_view().csrf_exempt)  # => True
```

## `Request`: un envoltorio perezoso

`initialize_request` envuelve el `HttpRequest` en un `rest_framework.request.Request`. No es una subclase: guarda el original en `_request` y le reenvía con `__getattr__` lo que no tiene. Añade `query_params` (el `GET` con un nombre más honesto), `data` (el cuerpo parseado) y `user`/`auth`.

`data`, `user` y `auth` son **perezosas**. `request.data` elige un *parser* la primera vez que la tocas, comparando el `Content-Type` con los `parser_classes` (por defecto, JSON, formulario y *multipart*). Si nadie la toca, el cuerpo no se parsea, y los errores aparecen **en ese momento**, dentro de tu método:

```python
traza.clear()
r = cliente.post("/eco/", "x=1", content_type="text/plain", headers={"X-Usuario": "ana"})
print(r.status_code, r.json())  # => 415 {'detail': 'Unsupported media type "text/plain" in request.'}
print(traza)  # => ['autenticar', 'permisos', 'handler']

r = cliente.post("/eco/", "{malo", content_type="application/json", headers={"X-Usuario": "ana"})
print(r.status_code, r.json()["detail"].startswith("JSON parse error"))  # => 400 True
```

Fíjate en la traza del 415: el *handler* llegó a ejecutarse. El error saltó al leer `request.data` dentro de él. Si tu método hiciera algo antes de leer el cuerpo (escribir en la base de datos, llamar a otro servicio), ese algo ya habría pasado. Es la diferencia con FastAPI, que valida el cuerpo **antes** de llamar a tu función (capítulo 9 de *FastAPI por dentro*).

`Response` también es perezosa: guarda datos de Python y no los convierte a bytes hasta que `finalize_response` le asigna el *renderer* que ganó la negociación (JSON o la API navegable en HTML).

## Autenticación: ¿401 o 403?

`request.user` llama a `_authenticate`, que recorre los autenticadores en orden. El que devuelve `(user, auth)` gana; `None` significa "no es de mi tipo" y se prueba el siguiente; `AuthenticationFailed` corta la petición (era de su tipo, pero mala). Si ninguno gana, el usuario es anónimo. `perform_authentication` solo hace `request.user`, para forzar ese recorrido antes de que `check_permissions` pregunte a cada permiso y lance `NotAuthenticated` o `PermissionDenied`.

¿401 o 403? Según HTTP, un 401 **tiene que** llevar `WWW-Authenticate`, que le dice al cliente cómo autenticarse. `handle_exception` pregunta al **primer** autenticador con `authenticate_header()`: si devuelve algo, 401 con esa cabecera; si devuelve `None`, 403:

```python
traza.clear()
r = cliente.post("/eco/", {"x": 1}, format="json")
print(r.status_code, r.headers["WWW-Authenticate"], r.json())  # => 401 X-Usuario {'detail': 'Authentication credentials were not provided.'}
print(traza)  # => ['autenticar', 'permisos']

r = cliente.post("/eco/", {"x": 1}, format="json", headers={"X-Usuario": "pepe"})
print(r.status_code, r.json())  # => 401 {'detail': 'usuario desconocido'}
```

`SessionAuthentication` no tiene cabecera que proponer (no hay forma estándar de decir "inicia sesión en un formulario"), así que su `authenticate_header` devuelve `None`. Como es la primera de `DEFAULT_AUTHENTICATION_CLASSES` por defecto, una API con la configuración por defecto responde **403** a las peticiones sin credenciales, no 401. Si tus clientes esperan un 401 para refrescar un *token*, pon primero el autenticador de *tokens*.

Al final, el `exception_handler` (configurable) convierte `Http404` y el `PermissionDenied` de Django en errores de DRF y llama a `set_rollback()`: con `ATOMIC_REQUESTS` (capítulo 11) marca la transacción para deshacerla, porque la excepción no llega a Django y el `atomic` no se enteraría. Lo que no sea `APIException` se relanza: un 500 normal.

## Permisos y *throttling*

Las clases de permisos tienen dos métodos: `has_permission(request, view)`, que se llama en `initial` para toda petición, y `has_object_permission(request, view, obj)`, que se llama **solo** cuando alguien invoca `self.check_object_permissions(request, obj)`. En las vistas genéricas eso lo hace `get_object()`, que usan `retrieve`, `update` y `destroy`. El listado no llama a `get_object()`, así que **los permisos por objeto no filtran listados**. Lo vas a ver fallar en la sección de *viewsets*.

Los permisos se combinan con `&`, `|` y `~` gracias a una metaclase (`BasePermissionMetaclass`) que sobrecarga esos operadores en las clases, de forma que `IsAuthenticated & EsPropietario` es a su vez algo que se puede instanciar.

El *throttling* (`rest_framework/throttling.py`) limita cuántas peticiones acepta la vista por cliente. `SimpleRateThrottle` guarda en la caché de Django, bajo una clave por ámbito y cliente, la **lista de instantes** de las peticiones recientes. En cada petición descarta los que han salido de la ventana y, si quedan tantos como el límite, rechaza con un 429 y la cabecera `Retry-After`. `ScopedRateThrottle` toma el ámbito del atributo `throttle_scope` de la vista, y desde la 3.18 hay un decorador para las vistas de función:

```python
from rest_framework.decorators import api_view, throttle_classes, throttle_scope
from rest_framework.throttling import ScopedRateThrottle

@api_view(["GET"])
@throttle_classes([ScopedRateThrottle])
@throttle_scope("busquedas")
def buscar(request):
    return Response({"ok": True})

urlpatterns.append(path("buscar/", buscar))
clear_url_caches()

print([cliente.get("/buscar/").status_code for _ in range(3)])  # => [200, 200, 429]
print(cliente.get("/buscar/").headers["Retry-After"])  # => 60
print(buscar.cls.__mro__[1].__name__, buscar.cls.throttle_scope)  # => APIView busquedas
```

`@api_view` crea al vuelo una subclase de `APIView` (`buscar.cls`) que llama a tu función, y copia los atributos que ponen los demás decoradores. Antes de usar el *throttling* como límite de seguridad, mira cómo está hecho:

- **Vive en la caché.** Con `LocMemCache` (la de por defecto) cada proceso tiene la suya: con cuatro *workers*, el límite real se multiplica por cuatro.
- **No es atómico.** Lee, modifica y escribe la lista: dos peticiones simultáneas pueden pasar las dos.
- **Identifica a los anónimos por IP** (`REMOTE_ADDR`, o `X-Forwarded-For` con `NUM_PROXIES`). Detrás de un *proxy* sin configurar, todos comparten la IP del *proxy*.

La documentación lo dice: sirve para controlar el uso, no para protegerte de ataques.

## *Serializers*: validación en tres pisos

Un *serializer* convierte datos de entrada en datos validados y objetos en datos para el *renderer*. Por dentro se parece a los formularios del capítulo 16, no a Pydantic: una metaclase, `SerializerMetaclass`, saca de la clase los atributos que son `Field`, los ordena por un contador de creación y los guarda en `_declared_fields`.

`is_valid()` llama a `run_validation(initial_data)`, que hace tres pisos de validación:

1. **`to_internal_value`**: para cada campo escribible, `campo.run_validation(valor)` (conversión de tipo y validadores del campo, como `max_length`) y, si existe, tu método `validate_<campo>(valor)`. Los errores de cada campo se acumulan en un diccionario.
2. **`run_validators`**: los validadores de la clase (`Meta.validators`, como `UniqueTogetherValidator`).
3. **`validate(attrs)`**: tu validación entre campos. Lo que lance aquí va a `non_field_errors`.

```python
class TareaIn(serializers.Serializer):
    titulo = serializers.CharField(max_length=20)
    prioridad = serializers.IntegerField(min_value=1, max_value=5, default=3)
    etiquetas = serializers.ListField(child=serializers.CharField(), required=False)

    def validate_titulo(self, valor):
        return valor.capitalize()

    def validate(self, datos):
        if datos["prioridad"] == 5 and not datos.get("etiquetas"):
            raise serializers.ValidationError("las urgentes llevan etiqueta")
        return datos

def errores(s):
    return {campo: [str(e) for e in lista] for campo, lista in s.errors.items()}

s = TareaIn(data={"titulo": "  comprar pan ", "prioridad": "4"})
print(s.is_valid(), dict(s.validated_data))  # => True {'titulo': 'Comprar pan', 'prioridad': 4}

s = TareaIn(data={"titulo": "x" * 30, "prioridad": 9})
print(s.is_valid(), list(s.errors))  # => False ['titulo', 'prioridad']

s = TareaIn(data={"titulo": "a", "prioridad": 5})
print(s.is_valid(), errores(s))  # => False {'non_field_errors': ['las urgentes llevan etiqueta']}
print("titulo" in TareaIn._declared_fields, hasattr(TareaIn, "titulo"))  # => True False
```

`CharField` recorta los espacios antes de tu `validate_titulo`, `"4"` se convierte en `4`, y `validate()` solo se ejecuta si todos los campos pasaron.

Con `many=True` ocurre un truco de Python: `BaseSerializer.__new__` intercepta el argumento y, en vez de tu clase, devuelve un `ListSerializer` que tiene tu *serializer* como hijo. Desde la 3.18, sus errores son un diccionario indexado por posición, con solo los elementos que fallan (antes era una lista con un `{}` por cada elemento correcto, y se puede recuperar con `LIST_SERIALIZER_ERRORS_AS_DICT = False`, ya obsoleto):

```python
lista = TareaIn(data=[{"titulo": "a"}, {"titulo": ""}], many=True)
print(type(lista).__name__, lista.is_valid())  # => ListSerializer False
print({i: list(e) for i, e in lista.errors.items()})  # => {1: ['titulo']}
```

## *Serializers* frente a Pydantic

Ya conoces Pydantic a fondo (capítulos 1–9 de *SQLAlchemy y Pydantic*). Las diferencias que importan:

| | Serializer de DRF | Pydantic |
|---|---|---|
| Declaración | Objetos `Field` como atributos | Anotaciones de tipo |
| Motor | Python puro, campo a campo | `pydantic-core`, en Rust |
| Resultado | Un `dict` en `validated_data` | Una instancia del modelo |
| Salida | `to_representation` | `model_dump` / serializadores |
| Persistencia | `save()` llama a `create`/`update` | No sabe nada de la base de datos |
| Errores | Diccionario de listas de `ErrorDetail` | Lista de errores con `loc`, `type`… |

Las reglas de conversión tampoco son las mismas. Pydantic, en modo laxo, rechaza un entero donde espera un `str` pero acepta `True` como entero (es un `int` en Python). DRF hace lo contrario: convierte `123` en `"123"` y rechaza `True` en un `IntegerField`:

```python
from pydantic import BaseModel, Field, ValidationError

class TareaPy(BaseModel):
    titulo: str = Field(max_length=20)
    prioridad: int = Field(3, ge=1, le=5)

s = TareaIn(data={"titulo": 123, "prioridad": True})
print(s.is_valid(), errores(s))  # => False {'prioridad': ['A valid integer is required.']}
try:
    TareaPy(titulo=123, prioridad=True)
except ValidationError as e:
    print([(err["loc"][0], err["type"]) for err in e.errors()])  # => [('titulo', 'string_type')]
```

Y la velocidad: en mis pruebas con 3.14 y 3.15, un *serializer* de dos campos valida unas 45 veces más despacio que el modelo equivalente de Pydantic. Suele pesar más la base de datos, pero en listados grandes con anidados, DRF aparece arriba en el perfil (cómo perfilar, en el capítulo 22 de *Python por dentro*).

## `ModelSerializer`

Igual que `ModelForm`, `ModelSerializer` genera los campos a partir del modelo. Su `get_fields()` lee `Meta.model._meta` (capítulo 7) y, para cada campo, `build_field` elige la clase de DRF a partir de un mapa (`serializer_field_mapping`) y le pasa las restricciones del modelo. La mejor forma de ver qué ha generado es `repr()`:

```python
class Tarea(models.Model):
    titulo = models.CharField(max_length=100, unique=True)
    hecha = models.BooleanField(default=False)
    propietario = models.ForeignKey(User, on_delete=models.CASCADE, related_name="tareas")

    class Meta:
        app_label = "tienda"

with connection.schema_editor() as editor:
    editor.create_model(Tarea)

class TareaSerializer(serializers.ModelSerializer):
    propietario = serializers.ReadOnlyField(source="propietario.username")

    class Meta:
        model = Tarea
        fields = ["id", "titulo", "hecha", "propietario"]

print(repr(TareaSerializer()))
```

```text
TareaSerializer():
    id = BigIntegerField(label='ID', read_only=True)
    titulo = CharField(max_length=100, validators=[<UniqueValidator(queryset=Tarea.objects.all())>])
    hecha = BooleanField(required=False)
    propietario = ReadOnlyField(source='propietario.username')
```

- `id` es `BigIntegerField` porque desde la 6.0 `DEFAULT_AUTO_FIELD` es `BigAutoField`.
- `unique=True` se ha convertido en un `UniqueValidator`, que **consulta** en cada validación y tiene una carrera: dos peticiones simultáneas pueden pasarlo, y la segunda fallará con un `IntegrityError` (un 500) al guardar. La garantía es la restricción de la base de datos; el validador solo da un buen mensaje en el caso normal.
- `source="propietario.username"` accede a `tarea.propietario`: una consulta por fila si no lo has cargado antes (capítulo 10).

## *Viewsets* y *routers*

Un *viewset* agrupa las acciones de un recurso (`list`, `create`, `retrieve`, `update`, `partial_update`, `destroy`) en lugar de métodos HTTP. El puente es `ViewSetMixin.as_view(actions)`: recibe un diccionario como `{"get": "list"}` y, al crear la instancia, **asigna** cada acción a su método HTTP (`setattr(self, "get", self.list)`). Después, `dispatch` funciona como siempre.

Ese diccionario lo escribe el *router*: `SimpleRouter` tiene una lista de rutas con su plantilla de URL y su mapa de métodos, y `get_urls()` genera los `URLPattern`. `DefaultRouter` añade una vista raíz y sufijos de formato (`.json`):

```python
from rest_framework import routers, viewsets

class EsPropietario(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        return obj.propietario == request.user

class TareaViewSet(viewsets.ModelViewSet):
    serializer_class = TareaSerializer
    permission_classes = [permissions.IsAuthenticated & EsPropietario]
    queryset = Tarea.objects.all()

    def perform_create(self, serializer):
        serializer.save(propietario=self.request.user)

router = routers.SimpleRouter()
router.register("tareas", TareaViewSet)
for patron in router.urls:
    print(patron.pattern, patron.name, patron.callback.actions)
```

```text
^tareas/$ tarea-list {'get': 'list', 'post': 'create'}
^tareas/(?P<pk>[^/.]+)/$ tarea-detail {'get': 'retrieve', 'put': 'update', 'patch': 'partial_update', 'delete': 'destroy'}
```

El nombre (`tarea-…`) sale del modelo del `queryset`; si no hay `queryset` de clase, hay que pasar `basename`. `perform_create` es el gancho para añadir lo que no viene del cliente: `serializer.save(propietario=…)` mezcla ese argumento con `validated_data` antes de llamar a `create`.

Ahora, el fallo que te había anunciado. Ana crea una tarea; Luis no puede abrirla, pero sí la ve en el listado:

```python
urlpatterns.append(path("api/", include(router.urls)))
clear_url_caches()

de_ana = APIClient(); de_ana.force_authenticate(ana)
de_luis = APIClient(); de_luis.force_authenticate(luis)

r = de_ana.post("/api/tareas/", {"titulo": "Pan"}, format="json")
print(r.status_code, r.json())  # => 201 {'id': 1, 'titulo': 'Pan', 'hecha': False, 'propietario': 'ana'}
print(de_ana.post("/api/tareas/", {"titulo": "Pan"}, format="json").json())  # => {'titulo': ['tarea with this titulo already exists.']}
print(de_luis.get("/api/tareas/1/").status_code)  # => 403
print(de_luis.get("/api/tareas/").json())  # => [{'id': 1, 'titulo': 'Pan', 'hecha': False, 'propietario': 'ana'}]
```

`retrieve` pasa por `get_object()` y `check_object_permissions`; `list` hace `filter_queryset(get_queryset())` y serializa, sin preguntar por cada objeto. **Qué filas existen** para un usuario se decide en `get_queryset()`; los permisos por objeto deciden **qué puede hacer** con las que ve. Es el fallo de autorización más común en DRF, y el código generado por IA lo repite a menudo porque "ya tiene permisos".

El listado tiene, además, un N+1:

```python
from django.test.utils import CaptureQueriesContext

for i in range(3):
    Tarea.objects.create(titulo=f"tarea {i}", propietario=luis)
with CaptureQueriesContext(connection) as consultas:
    de_luis.get("/api/tareas/")
print(len(consultas))  # => 5
```

Una consulta para las cuatro tareas y una por tarea para leer `propietario.username`. Los dos arreglos van en el mismo sitio, `get_queryset()`; lo harás en el ejercicio 3.

## El estado del proyecto

DRF está **congelado en funcionalidades**: sus mantenedores (Encode) lo consideran completo y solo publican arreglos de compatibilidad con Django y de seguridad. La 3.17 quitó el soporte de coreapi y la 3.18 trajo los errores de `many=True` como diccionario y `@throttle_scope`; las versiones 3.17.2 y 3.18.2 fueron de seguridad. La 3.18.3 admite Django 5.2, 6.0 y 6.1.

Lo que no va a llegar es lo que le falta frente a herramientas más nuevas. La carencia más visible es **async**: no hay ni una función `async` en el paquete. `dispatch` es síncrono, y si escribes un `async def get`, recibes la corrutina sin esperar:

```python
class Asincrona(APIView):
    async def get(self, request):
        return Response({"ok": True})

urlpatterns.append(path("asincrona/", Asincrona.as_view()))
clear_url_caches()
try:
    APIClient().get("/asincrona/")
except AssertionError as e:
    print(str(e).split("but ")[1])  # => received a `<class 'coroutine'>`
```

Tampoco hay tipado, y para OpenAPI se suele recurrir al paquete `drf-spectacular`. Aun así, DRF es estable, lo conoce todo el mundo y tiene un ecosistema enorme: en un proyecto que ya lo usa, cambiar casi nunca compensa. Para uno nuevo, si quieres Pydantic, tipado y async, la alternativa natural es Django Ninja (capítulo 21).

## Resumen

- `APIView.as_view()` protege el `queryset` de clase, salta `LoginRequiredMiddleware` y marca la vista `csrf_exempt`; el CSRF lo hace `SessionAuthentication`.
- `dispatch`: `Request`, `initial` (negociación, autenticación, permisos, *throttling*), *handler*, `handle_exception` y `finalize_response`.
- `request.data` se parsea al tocarlo: el 415 o el 400 saltan dentro de tu método.
- El 401 solo sale si el primer autenticador propone `WWW-Authenticate`; con `SessionAuthentication` primero, es 403.
- `has_object_permission` solo se llama desde `get_object()`: lo que un usuario puede ver se decide en `get_queryset()`.
- El *throttling* vive en la caché: por proceso con `LocMemCache`, no atómico y por IP para los anónimos.
- Un *serializer* valida campos y `validate_<campo>`, validadores de clase y `validate()`. Frente a Pydantic: Python puro, mucho más lento, otras reglas de conversión y `save()`.
- `ModelSerializer` genera campos y validadores desde `_meta`; `UniqueValidator` consulta y tiene carreras.
- El *router* escribe el mapa de acciones que `ViewSetMixin.as_view` asigna a los métodos HTTP.
- DRF está congelado en funcionalidades y no admite vistas async.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Con la configuración por defecto de DRF y <code>permission_classes = [IsAuthenticated]</code>, una petición sin credenciales recibe un 403. Al poner <code>authentication_classes = [BasicAuthentication, SessionAuthentication]</code>, recibe un 401. ¿Por qué? Compruébalo.</summary>

`handle_exception` pregunta por la cabecera `WWW-Authenticate` solo al **primer** autenticador. `SessionAuthentication` devuelve `None` (no hay un esquema HTTP para "inicia sesión"), así que `NotAuthenticated` se convierte en 403. `BasicAuthentication` devuelve `Basic realm="api"`, y el error se queda en 401 con esa cabecera.

```python
class PorDefecto(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response({"ok": True})

class BasicPrimero(PorDefecto):
    authentication_classes = [authentication.BasicAuthentication, authentication.SessionAuthentication]

urlpatterns += [path("ej1a/", PorDefecto.as_view()), path("ej1b/", BasicPrimero.as_view())]
clear_url_caches()
print(cliente.get("/ej1a/").status_code)  # => 403
r = cliente.get("/ej1b/")
print(r.status_code, r.headers["WWW-Authenticate"])  # => 401 Basic realm="api"
```

El orden no cambia quién entra, pero sí lo que ve el cliente: un *frontend* que refresca el *token* al recibir un 401 se bloqueará con un 403.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un <i>serializer</i> <code>ReservaIn</code> con <code>entrada</code> y <code>salida</code> (fechas) y <code>personas</code> (entre 1 y 6). La salida tiene que ser posterior a la entrada, y el error debe aparecer en el campo <code>salida</code>, no en <code>non_field_errors</code>.</summary>

La validación entre campos va en `validate()`, que recibe los datos ya convertidos (fechas de verdad, no cadenas). Para que el error salga en un campo concreto, lanza `ValidationError` con un diccionario:

```python
class ReservaIn(serializers.Serializer):
    entrada = serializers.DateField()
    salida = serializers.DateField()
    personas = serializers.IntegerField(min_value=1, max_value=6)

    def validate(self, datos):
        if datos["salida"] <= datos["entrada"]:
            raise serializers.ValidationError({"salida": "debe ser posterior a la entrada"})
        return datos

s = ReservaIn(data={"entrada": "2026-12-01", "salida": "2026-11-30", "personas": 2})
print(s.is_valid(), errores(s))  # => False {'salida': ['debe ser posterior a la entrada']}
s = ReservaIn(data={"entrada": "2026-12-01", "salida": "2026-12-03", "personas": 2})
print(s.is_valid(), s.validated_data["salida"] - s.validated_data["entrada"])  # => True 2 days, 0:00:00
```

`run_validation` pasa la excepción por `as_serializer_error`: un diccionario se respeta campo a campo; una cadena o una lista va a `non_field_errors`.
</details>

<details class="ej" markdown="1">
<summary>3. Arregla <code>TareaViewSet</code> para que cada usuario solo vea sus tareas y el listado no haga N+1. ¿Qué código recibe Luis ahora al pedir la tarea de Ana?</summary>

Las dos cosas van en `get_queryset()`, que usan tanto `list` como `get_object`:

```python
class TareaViewSetBien(TareaViewSet):
    def get_queryset(self):
        return Tarea.objects.filter(propietario=self.request.user).select_related("propietario")

router_bien = routers.SimpleRouter()
router_bien.register("tareas", TareaViewSetBien, basename="tarea-bien")
urlpatterns.append(path("api2/", include(router_bien.urls)))
clear_url_caches()

print([t["titulo"] for t in de_luis.get("/api2/tareas/").json()])  # => ['tarea 0', 'tarea 1', 'tarea 2']
with CaptureQueriesContext(connection) as consultas:
    de_luis.get("/api2/tareas/")
print(len(consultas))  # => 1
print(de_luis.get("/api2/tareas/1/").status_code)  # => 404
```

El listado ya no incluye la tarea de Ana, y `select_related` trae al propietario con un JOIN: una consulta en total. Luis recibe ahora un **404**, no un 403, porque `get_object()` busca en el `queryset` filtrado y la tarea no existe para él. Es lo preferible: un 403 confirma que el identificador existe, y eso ya es información. `EsPropietario` sigue siendo útil como segunda línea de defensa si algún día alguien cambia `get_queryset`.
</details>
