# Proyecto: una API REST con DRF

En este proyecto vas a construir con Django REST Framework una API de marcadores (enlaces guardados), con las mismas decisiones que tiene cualquier API de empresa: quién puede ver qué, dónde se valida cada regla, qué código de estado se devuelve cuando algo falla, cómo se pagina y se filtra un listado y cómo se comprueba todo sin levantar un servidor. Es la versión Django del proyecto final de *FastAPI por dentro* (capítulo 28 de ese libro), y comparar las dos soluciones es la mejor forma de ver en qué se parecen y en qué no.

Repasa antes estos capítulos: relaciones y carga (capítulo 10), escribir datos y restricciones (capítulo 11), autenticación (capítulo 18) y, sobre todo, DRF por dentro (capítulo 20): el ciclo de `APIView` (autenticación, permisos, *throttling*), los *serializers* y los *viewsets* con *routers*.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Pide ayuda solo para entender conceptos (con el botón de cada sección), no para escribir el código. Lo que se practica aquí es justo lo que más falla en el código de API generado por IA: la autorización por objeto, la validación que depende del usuario y las consultas N+1 al serializar. Las pistas están plegadas y la solución, al final.

## Qué vas a construir

Un modelo `Marcador` y un `ModelViewSet` registrado en un `DefaultRouter` bajo `/api/marcadores/`. Cada marcador tiene `url`, `titulo`, una `etiqueta` opcional, si es `publico` y la fecha de creación, y pertenece a un usuario. Desde fuera se usa así:

```text
$ curl -u ana:clave -X POST localhost:8000/api/marcadores/ -H 'Content-Type: application/json' \
       -d '{"url": "https://docs.djangoproject.com/", "titulo": "Docs de Django", "etiqueta": "django"}'
{"id":1,"url":"https://docs.djangoproject.com/","titulo":"Docs de Django","etiqueta":"django",
 "publico":false,"autor":"ana","creado":"2026-11-29T11:15:02.113402+01:00"}                       ← 201

$ curl localhost:8000/api/marcadores/?etiqueta=django
{"count":0,"next":null,"previous":null,"results":[]}         ← anónimo: solo ve lo público
```

Las reglas:

| Petición | Qué hace | Respuestas |
|---|---|---|
| `GET /api/marcadores/` | Lista paginada (5 por página, `page_size` hasta 50), lo más reciente primero. Anónimos: solo públicos. Usuarios: públicos y suyos. Filtros `etiqueta`, `q` (en el título) y `mios=1` | 200, 404 si la página no existe |
| `POST /api/marcadores/` | Crea un marcador del usuario autenticado. `url` solo `http`/`https`; `titulo` no vacío; la misma `url` no se repite para el mismo usuario | 201, 400, 401 |
| `GET /api/marcadores/{id}/` | Un marcador visible para quien lo pide | 200, 404 |
| `PATCH`/`PUT /api/marcadores/{id}/` | Solo su dueño | 200, 400, 401, 403, 404 |
| `DELETE /api/marcadores/{id}/` | Solo su dueño | 204, 401, 403, 404 |

La autenticación es HTTP Basic. El dueño **nunca** sale del cuerpo de la petición, sino del usuario autenticado, y en las respuestas aparece como `autor` (su nombre de usuario).

## Las pruebas

`comprobar` recibe tu modelo `Marcador`. Crea los usuarios, habla con la API mediante `APIClient` de DRF (capítulo 20) y consulta la base de datos solo para comprobar lo que la API no enseña, como quién es el dueño real. `force_authenticate` se salta la autenticación para que las pruebas no dependan de contraseñas, salvo en la etapa 2, que prueba Basic de verdad:

```python
def comprobar(Marcador):
    import base64
    from django.contrib.auth import get_user_model
    from django.db import connection
    from django.test.utils import CaptureQueriesContext
    from rest_framework.test import APIClient

    User = get_user_model()
    Marcador.objects.all().delete()
    User.objects.all().delete()
    ana = User.objects.create_user("ana", password="clave-de-ana")
    beto = User.objects.create_user("beto", password="clave-de-beto")
    c_ana, c_beto, anonimo = APIClient(), APIClient(), APIClient()
    c_ana.force_authenticate(ana)
    c_beto.force_authenticate(beto)
    URL = "/api/marcadores/"

    # Etapa 1: modelo, serializer y CRUD
    r = c_ana.post(URL, {"url": "https://docs.djangoproject.com/", "titulo": "Docs de Django",
                         "etiqueta": "django", "propietario": beto.id}, format="json")
    assert r.status_code == 201, r.data
    m = r.json()
    assert set(m) == {"id", "url", "titulo", "etiqueta", "publico", "autor", "creado"}, set(m)
    assert m["autor"] == "ana" and m["publico"] is False
    assert Marcador.objects.get(id=m["id"]).propietario == ana, "el dueño sale de la petición, no del cuerpo"
    r = c_ana.post(URL, {"url": "ftp://ejemplo.com/", "titulo": "FTP"}, format="json")
    assert r.status_code == 400 and "url" in r.json()
    r = c_ana.post(URL, {"url": "https://ejemplo.com/", "titulo": "   "}, format="json")
    assert r.status_code == 400 and "titulo" in r.json()
    r = c_ana.post(URL, {"url": "https://docs.djangoproject.com/", "titulo": "Otra vez"}, format="json")
    assert r.status_code == 400 and "non_field_errors" in r.json(), "url repetida para el mismo usuario"
    r = c_beto.post(URL, {"url": "https://docs.djangoproject.com/", "titulo": "También mía"}, format="json")
    assert r.status_code == 201, "otro usuario puede guardar la misma url"
    r = c_ana.patch(f"{URL}{m['id']}/", {"titulo": "Documentación"}, format="json")
    assert r.status_code == 200 and r.json()["titulo"] == "Documentación" and r.json()["url"] == m["url"]

    # Etapa 2: autenticación y permisos por objeto
    r = anonimo.post(URL, {"url": "https://ejemplo.com/", "titulo": "Anónimo"}, format="json")
    assert r.status_code == 401 and r.headers["WWW-Authenticate"] == 'Basic realm="api"'
    basic = APIClient()
    basic.credentials(HTTP_AUTHORIZATION="Basic " + base64.b64encode(b"ana:clave-de-ana").decode())
    assert basic.get(URL).status_code == 200
    basic.credentials(HTTP_AUTHORIZATION="Basic " + base64.b64encode(b"ana:mala").decode())
    assert basic.get(URL).status_code == 401
    privado = m["id"]
    publico = c_ana.post(URL, {"url": "https://www.django-rest-framework.org/", "titulo": "DRF",
                               "etiqueta": "drf", "publico": True}, format="json").json()["id"]
    assert c_beto.get(f"{URL}{privado}/").status_code == 404, "lo privado de otro no existe para ti"
    assert c_beto.get(f"{URL}{publico}/").status_code == 200
    assert anonimo.get(f"{URL}{publico}/").status_code == 200
    assert anonimo.get(f"{URL}{privado}/").status_code == 404
    assert c_beto.patch(f"{URL}{publico}/", {"titulo": "Mío"}, format="json").status_code == 403
    assert c_beto.delete(f"{URL}{publico}/").status_code == 403
    assert {x["id"] for x in anonimo.get(URL).json()["results"]} == {publico}
    r = c_ana.delete(f"{URL}{privado}/")
    assert r.status_code == 204 and not Marcador.objects.filter(id=privado).exists()

    # Etapa 3: paginación, orden y filtros
    for i in range(7):
        c_ana.post(URL, {"url": f"https://ejemplo.com/{i}", "titulo": f"Ejemplo {i}",
                         "etiqueta": "python" if i % 2 else "web"}, format="json")
    r = c_ana.get(URL).json()
    assert set(r) == {"count", "next", "previous", "results"}
    assert r["count"] == 8 and len(r["results"]) == 5 and r["previous"] is None
    assert r["results"][0]["titulo"] == "Ejemplo 6", "los más recientes primero"
    assert "page=2" in r["next"]
    assert len(c_ana.get(URL, {"page": 2}).json()["results"]) == 3
    assert len(c_ana.get(URL, {"page_size": 3}).json()["results"]) == 3
    assert len(c_ana.get(URL, {"page_size": 500}).json()["results"]) == 8
    assert c_ana.get(URL, {"page": 99}).status_code == 404
    assert c_ana.get(URL, {"etiqueta": "python"}).json()["count"] == 3
    assert c_ana.get(URL, {"q": "drf"}).json()["count"] == 1, "q busca en el título sin distinguir mayúsculas"
    assert c_beto.get(URL).json()["count"] == 2, "lo suyo y lo público"
    assert c_beto.get(URL, {"mios": "1"}).json()["count"] == 1

    # Etapa 4: sin N+1
    for i in range(10):
        c_beto.post(URL, {"url": f"https://beto.dev/{i}", "titulo": f"B{i}", "publico": True}, format="json")
    with CaptureQueriesContext(connection) as pocas:
        assert len(anonimo.get(URL, {"page_size": 2}).json()["results"]) == 2
    with CaptureQueriesContext(connection) as muchas:
        assert len(anonimo.get(URL, {"page_size": 50}).json()["results"]) == 11
    assert len(pocas) == len(muchas) == 2, (len(pocas), len(muchas))
    return "todas las pruebas superadas"
```

## Etapa 1: el modelo, el *serializer* y el CRUD

El arranque te lo doy hecho, porque no es lo que practicas: la app `marcadores` sin paquete en disco, DRF en `INSTALLED_APPS` y las tablas de `auth`. Fíjate en `PASSWORD_HASHERS`: desde la 6.1, PBKDF2 hace 1,5 millones de iteraciones por contraseña, y en unas pruebas que crean usuarios eso se nota. Un *hasher* rápido e inseguro es aceptable **solo** en los ajustes de tests.

```python
import sys, types
import django
from django.apps import AppConfig
from django.conf import settings

class MarcadoresConfig(AppConfig):
    name = "marcadores"
    label = "marcadores"
    path = "."  # la app no tiene paquete en disco

modulo = types.ModuleType("marcadores"); modulo.__path__ = []
apps_mod = types.ModuleType("marcadores.apps"); apps_mod.MarcadoresConfig = MarcadoresConfig
sys.modules["marcadores"] = modulo; sys.modules["marcadores.apps"] = apps_mod

settings.configure(
    DEBUG=True,
    SECRET_KEY="solo-para-ejemplos",
    ALLOWED_HOSTS=["testserver"],
    INSTALLED_APPS=["django.contrib.contenttypes", "django.contrib.auth",
                    "rest_framework", "marcadores.apps.MarcadoresConfig"],
    DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}},
    ROOT_URLCONF=__name__,          # las urlpatterns van en tu solución, en este mismo script
    MIDDLEWARE=[],
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],  # solo en tests
)
django.setup()

from django.core.management import call_command
call_command("migrate", run_syncdb=True, verbosity=0)
```

Lo que tienes que hacer:

- **El modelo `Marcador`**, con `app_label = "marcadores"`: `propietario` (clave ajena a `auth.User`), `url` (`URLField`), `titulo`, `etiqueta` (opcional), `publico` (falso por defecto) y `creado` (se rellena solo). Una `UniqueConstraint` sobre `propietario` y `url`, y un orden por defecto de más reciente a más antiguo. Crea la tabla con `connection.schema_editor()`.
- **El *serializer***, un `ModelSerializer` cuya salida tenga exactamente los campos `id`, `url`, `titulo`, `etiqueta`, `publico`, `autor` y `creado`. `autor` es de solo lectura; `propietario` no se lee del cuerpo.
- **El *viewset*** (`ModelViewSet`) y un `DefaultRouter` con el prefijo `marcadores`, incluido bajo `api/` en `urlpatterns`.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo pongo el dueño sin aceptarlo del cliente?</summary>

Hay dos formas, y solo una hace funcionar la prueba del duplicado. La habitual en los tutoriales es dejar `propietario` fuera del *serializer* y pasarlo al guardar, sobrescribiendo `perform_create(self, serializer)` con `serializer.save(propietario=self.request.user)`. Funciona para crear, pero el *serializer* no sabe quién es el dueño mientras valida, así que no puede comprobar la `UniqueConstraint(propietario, url)`: el duplicado llega a la base de datos como `IntegrityError`, que DRF no captura, y acaba en un 500.

La otra es declarar `propietario = serializers.HiddenField(default=serializers.CurrentUserDefault())`. Un `HiddenField` nunca se lee del cuerpo ni sale en la respuesta: su valor es siempre el `default`, y `CurrentUserDefault` lo toma de `self.context["request"].user` (los *viewsets* pasan la petición en el contexto). Como el campo forma parte del *serializer*, `ModelSerializer` ve que `propietario` y `url` están en una restricción única y añade solo un `UniqueTogetherValidator` en `Meta.validators`. Compruébalo con `print(repr(MarcadorSerializer()))`.
</details>

<details class="ej" markdown="1">
<summary>Pista: <code>URLField</code> ya valida la URL, ¿por qué falla con <code>ftp://</code>?</summary>

Porque `URLValidator` de Django admite por defecto los esquemas `http`, `https`, `ftp` y `ftps`. La regla "solo web" es tuya: un método `validate_url(self, valor)` en el *serializer* (DRF llama a `validate_<campo>` después de la validación del propio campo, capítulo 20) que lance `serializers.ValidationError`. Para el título no hace falta nada: `CharField` de DRF recorta los espacios (`trim_whitespace=True`) y, sin `allow_blank`, `"   "` queda vacío y se rechaza.
</details>

<details class="ej" markdown="1">
<summary>Pista: el mensaje del duplicado sale en inglés</summary>

El mensaje genérico de `UniqueTogetherValidator` es "The fields propietario, url must make a unique set.", que no le dice nada a un usuario. DRF usa el `violation_error_message` de la `UniqueConstraint` si lo defines, así que el mensaje vive junto a la regla, en el modelo, y vale igual para el admin y los formularios (capítulo 16).
</details>

## Etapa 2: autenticación y permisos por objeto

- Autenticación HTTP Basic en el *viewset* (`authentication_classes`). Un anónimo que intenta escribir recibe **401** con la cabecera `WWW-Authenticate: Basic realm="api"`.
- Los anónimos leen; solo los usuarios autenticados escriben.
- Un usuario solo puede modificar o borrar **sus** marcadores (403 si intenta tocar uno público de otro).
- Lo privado de otro usuario **no existe** para ti: 404, también en el listado.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué 401 y no 403 al anónimo?</summary>

Cuando un permiso falla, `APIView.permission_denied` lanza `NotAuthenticated` si la petición no se autenticó y `PermissionDenied` si sí. Luego `handle_exception` convierte `NotAuthenticated` en 401 **solo si la primera clase de autenticación devuelve algo en `authenticate_header`**; si no, la deja en 403. `BasicAuthentication` devuelve `Basic realm="api"`; `SessionAuthentication` no devuelve nada, y por eso una API solo con sesiones responde 403 a los anónimos. Lo que decide el código es el orden de `authentication_classes`, no el permiso.
</details>

<details class="ej" markdown="1">
<summary>Pista: <code>has_object_permission</code> no se llama en el listado</summary>

Los permisos por objeto (`has_object_permission`) solo se comprueban en `get_object()`, es decir, en las rutas de detalle. El listado no pasa por ahí: si un permiso fuera la única barrera, `GET /api/marcadores/` enseñaría los marcadores privados de todo el mundo. La visibilidad va en `get_queryset()`, filtrando por `Q(publico=True) | Q(propietario=usuario)`. Y como `get_object()` busca dentro de `get_queryset()`, lo privado de otro da 404 también en el detalle sin escribir nada más. El permiso solo tiene que resolver la otra regla: "lo veo, pero no es mío" (403 para métodos que no sean `SAFE_METHODS`).

Son dos mecanismos para dos preguntas distintas: el *queryset* decide **qué existe para ti** y el permiso decide **qué puedes hacer con lo que existe**. En FastAPI hacías las dos cosas en la dependencia `nota_propia`; en DRF, separarlas es lo idiomático, y olvidar el *queryset* es el fallo BOLA (*broken object level authorization*) de siempre.
</details>

<details class="ej" markdown="1">
<summary>Pista: <code>IsAuthenticatedOrReadOnly</code> y mi permiso, ¿se combinan?</summary>

Sí: `permission_classes` es una lista y **todas** tienen que dar `True`. `IsAuthenticatedOrReadOnly` implementa `has_permission` (para toda la vista) y tu clase implementa `has_object_permission`. `BasePermission` devuelve `True` por defecto en los dos métodos, así que cada clase solo restringe lo que define.
</details>

## Etapa 3: paginación, orden y filtros

- Paginación por número de página: 5 por página por defecto, el cliente puede pedir otro tamaño con `page_size` hasta un máximo de 50. La respuesta lleva `count`, `next`, `previous` y `results`. Una página fuera de rango da 404.
- Orden: lo más reciente primero.
- Filtros en la *query string*: `etiqueta` (exacta), `q` (en el título, sin distinguir mayúsculas) y `mios=1` (solo los del usuario).

<details class="ej" markdown="1">
<summary>Pista: dónde configurar la paginación</summary>

Una subclase de `PageNumberPagination` con `page_size`, `page_size_query_param` y `max_page_size`, asignada en el *viewset* con `pagination_class`. Si superas el máximo, DRF no da error: recorta al máximo. La paginación necesita un orden estable; sin él, el `Paginator` de Django emite un `UnorderedObjectListWarning` y las páginas pueden repetir o saltarse filas. Con `creado` solo no basta (dos marcadores creados en el mismo instante); añade `-id` como desempate en `Meta.ordering`.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿hace falta <code>django-filter</code>?</summary>

Para tres filtros, no. Léelos de `self.request.query_params` (un alias de `request.GET`, capítulo 20) dentro de `get_queryset()` y ve encadenando `filter()`: los *QuerySets* son perezosos y cada `filter` añade una condición sin consultar nada (capítulo 8). `django-filter` (no instalado en el entorno del libro) compensa cuando hay muchos filtros, porque los declara, los valida y los documenta en el esquema OpenAPI.
</details>

## Etapa 4: sin N+1

La última prueba cuenta las consultas del listado con `CaptureQueriesContext`: pidiendo 2 marcadores o 11, tiene que haber exactamente dos consultas (el `COUNT` del paginador y el `SELECT` de la página). Si `autor` lee `propietario.username`, cada fila sin precargar dispara un `SELECT` del usuario.

<details class="ej" markdown="1">
<summary>Pista: dónde poner <code>select_related</code></summary>

En `get_queryset()`, con `select_related("propietario")`: el *serializer* recorre los objetos que le da el *viewset* y no puede arreglarlo después. Es una relación de muchos a uno, así que un `JOIN` es lo correcto (capítulo 10). Si hubiese etiquetas como relación muchos a muchos, serían un `prefetch_related`. En la 6.1 también puedes usar `fetch_mode(FETCH_PEERS)` para que el primer acceso cargue la relación de todos los objetos de la página, pero en una API, que el *queryset* diga explícitamente lo que necesita sigue siendo lo más claro.
</details>

## Para ir más allá

- Lleva las pruebas a pytest-django (capítulo 25): una fixture `api` que devuelva un `APIClient` autenticado, `@pytest.mark.django_db` y `django_assert_num_queries` para la etapa 4.
- Añade una acción `@action(detail=True, methods=["post"])` `publicar` que haga público un marcador, y comprueba que hereda los permisos por objeto.
- Cambia la paginación a `CursorPagination` y piensa qué ganas con listados que cambian mientras alguien pagina.
- Añade *throttling* por usuario (`UserRateThrottle`) y prueba que devuelve 429 con la cabecera `Retry-After`.
- Escribe la misma API con Django Ninja (capítulo 21) y compara cuánto código ocupa la validación y dónde vive la autorización.
- Haz que guardar un marcador encole una tarea que descargue el título de la página (capítulo 23), con `transaction.on_commit`.

## Solución

<details class="ej" markdown="1">
<summary>Ver la solución completa (intenta antes hacerlo tú)</summary>

```python
from django.db import connection, models
from django.urls import include, path
from rest_framework import authentication, pagination, permissions, serializers, viewsets
from rest_framework.routers import DefaultRouter

# --- El modelo ---

class Marcador(models.Model):
    propietario = models.ForeignKey("auth.User", on_delete=models.CASCADE,
                                    related_name="marcadores")
    url = models.URLField(max_length=500)
    titulo = models.CharField(max_length=200)
    etiqueta = models.SlugField(max_length=50, blank=True, default="")
    publico = models.BooleanField(default=False)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = "marcadores"
        ordering = ["-creado", "-id"]  # -id desempata: la paginación necesita un orden total
        constraints = [
            models.UniqueConstraint(
                fields=["propietario", "url"], name="marcador_unico_por_usuario",
                violation_error_message="Ya tienes guardada esa URL.",
            ),
        ]


with connection.schema_editor() as editor:
    editor.create_model(Marcador)


# --- El contrato de la API ---

class MarcadorSerializer(serializers.ModelSerializer):
    # Nunca se lee del cuerpo ni se devuelve: siempre es request.user.
    propietario = serializers.HiddenField(default=serializers.CurrentUserDefault())
    autor = serializers.ReadOnlyField(source="propietario.username")

    class Meta:
        model = Marcador
        fields = ["id", "url", "titulo", "etiqueta", "publico", "autor", "creado", "propietario"]
        read_only_fields = ["creado"]

    def validate_url(self, valor):
        if not valor.startswith(("http://", "https://")):
            raise serializers.ValidationError("Solo se admiten URLs http o https.")
        return valor


# --- Autorización ---

class EsPropietarioOSoloLectura(permissions.BasePermission):
    """Lo que ves, lo puedes leer; solo lo tuyo, lo puedes cambiar."""

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return obj.propietario_id == request.user.id


class Paginacion(pagination.PageNumberPagination):
    page_size = 5
    page_size_query_param = "page_size"
    max_page_size = 50


# --- La vista ---

class MarcadorViewSet(viewsets.ModelViewSet):
    serializer_class = MarcadorSerializer
    authentication_classes = [authentication.BasicAuthentication]
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, EsPropietarioOSoloLectura]
    pagination_class = Paginacion

    def get_queryset(self):
        usuario = self.request.user
        qs = Marcador.objects.select_related("propietario")
        if usuario.is_authenticated:
            qs = qs.filter(models.Q(publico=True) | models.Q(propietario=usuario))
        else:
            qs = qs.filter(publico=True)

        params = self.request.query_params
        if etiqueta := params.get("etiqueta"):
            qs = qs.filter(etiqueta=etiqueta)
        if texto := params.get("q"):
            qs = qs.filter(titulo__icontains=texto)
        if params.get("mios") == "1" and usuario.is_authenticated:
            qs = qs.filter(propietario=usuario)
        return qs


router = DefaultRouter()
router.register("marcadores", MarcadorViewSet, basename="marcador")
urlpatterns = [path("api/", include(router.urls))]

print(comprobar(Marcador))  # => todas las pruebas superadas
```

Detalles que merece la pena mirar:

- **El *queryset* es la primera línea de defensa.** `get_queryset()` decide qué existe para cada usuario, y todo lo demás (listado, detalle, `PATCH`, `DELETE`) parte de él. Por eso lo privado de otro da 404 sin una sola línea en el permiso. Un *viewset* con `queryset = Marcador.objects.all()` y solo un permiso por objeto parecería seguro en el detalle y filtraría todo en el listado.
- **El permiso responde a otra pregunta.** `EsPropietarioOSoloLectura` solo se ejecuta sobre objetos que ya ves, y separa leer de escribir. Compara `obj.propietario_id` (la columna, sin consulta) con `request.user.id`, no `obj.propietario == request.user`, que con un objeto sin precargar haría otro `SELECT`.
- **El dueño viene de la petición, siempre.** `HiddenField` con `CurrentUserDefault` hace imposible asignarse marcadores a otro (la prueba lo intenta mandando `propietario` en el cuerpo) y, de paso, deja que `ModelSerializer` genere el `UniqueTogetherValidator` a partir de la `UniqueConstraint`. El duplicado es un 400 con un mensaje claro, no un 500.
- **La restricción sigue en la base de datos.** El validador del *serializer* consulta antes de insertar, así que dos peticiones simultáneas con la misma URL pueden pasar las dos la validación. La `UniqueConstraint` garantiza que solo una llegue a guardarse; la otra fallará con `IntegrityError` (un 500, aceptable en una carrera rara, o convertible en 409 con un manejador de excepciones propio). Es la misma idea que el email duplicado del proyecto de FastAPI: la verdad la tiene la base de datos.
- **401 frente a 403 depende de la autenticación.** Con `BasicAuthentication`, el anónimo recibe 401 y `WWW-Authenticate`; si añadieras `SessionAuthentication` **delante**, recibiría 403, porque DRF mira la cabecera de la primera clase.
- **Sin N+1 y con orden total.** `select_related("propietario")` deja el listado en dos consultas por mucho que crezca la página, y `-id` en el orden evita páginas que repiten o pierden filas. Ningún mecanismo del *serializer* podría arreglar el N+1 después: lo que se carga se decide en el *queryset*.
- **Lo que DRF hace por ti frente a FastAPI.** El *router* genera las URLs de listado y detalle con sus seis acciones, además de la vista raíz; `ModelSerializer` deduce los campos y validadores del modelo, y `PATCH` (`partial_update`) valida solo los campos enviados sin que escribas un modelo de "cambios" como el `NotaCambios` de FastAPI. A cambio, el contrato está menos a la vista: hay que leer `repr(serializer)` para saber qué valida de verdad.
</details>
