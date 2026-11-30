# Autenticación y sesiones

HTTP no recuerda nada: cada petición llega sola. En *FastAPI por dentro* (capítulo 19) lo resolviste con un JWT: el cliente guarda un *token* firmado y lo manda en cada petición, y el servidor no guarda nada. Django, que nació para webs con HTML, elige lo contrario: el servidor guarda los datos de cada visitante (la **sesión**) y el navegador solo lleva una *cookie* con una clave aleatoria. Sobre esa sesión se monta la autenticación: «este navegador es Ana» es una entrada más del diccionario de la sesión.

Vas a ver las dos piezas con su código delante (`django/contrib/sessions/` y `django/contrib/auth/`) y, por el camino, varios bugs clásicos: un carrito que pierde productos y un permiso por objeto que siempre dice que no.

## Un usuario propio desde el primer día

La documentación recomienda empezar **todo** proyecto con un modelo de usuario propio, aunque sea idéntico a `User`: `AUTH_USER_MODEL` lo referencian las FK y migraciones de todas tus apps, y cambiarlo cuando ya hay tablas es una migración manual delicada. Además se lee al arrancar (`AuthConfig.ready()` llama a `get_user_model()`), así que el modelo tiene que existir antes de `django.setup()` (capítulo 2). Por eso esta vez la app es un paquete real en el directorio de trabajo:

```python
import os, sys, pathlib
import django
from django.conf import settings

pathlib.Path("cuentas").mkdir(exist_ok=True)
pathlib.Path("cuentas/__init__.py").write_text("")
pathlib.Path("cuentas/models.py").write_text('''
from django.contrib.auth.models import AbstractUser
from django.db import models

class Usuario(AbstractUser):
    email = models.EmailField(unique=True)
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]
''')
sys.path.insert(0, os.getcwd())  # python -I no añade el directorio de trabajo

settings.configure(
    DEBUG=True,
    SECRET_KEY="solo-para-ejemplos",
    ALLOWED_HOSTS=["testserver"],
    INSTALLED_APPS=["django.contrib.contenttypes", "django.contrib.auth", "django.contrib.sessions", "cuentas"],
    DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}},
    ROOT_URLCONF=__name__,
    AUTH_USER_MODEL="cuentas.Usuario",
    LOGIN_URL="/entrar/",
    MIDDLEWARE=[
        "django.contrib.sessions.middleware.SessionMiddleware",
        "django.contrib.auth.middleware.AuthenticationMiddleware",
        "django.contrib.auth.middleware.LoginRequiredMiddleware",
    ],
)
django.setup()

from django.core.management import call_command
from django.db import connection
from cuentas.models import Usuario

call_command("migrate", run_syncdb=True, verbosity=0)
print(sorted(t for t in connection.introspection.table_names() if t.startswith(("cuentas", "django_session"))))  # => ['cuentas_usuario', 'cuentas_usuario_groups', 'cuentas_usuario_user_permissions', 'django_session']
```

`AbstractUser` es `AbstractBaseUser` (`password`, `last_login`, `set_password`, `check_password`, `get_session_auth_hash`) más `PermissionsMixin` (`is_superuser`, grupos, permisos, `has_perm`) más nombre, email, `is_staff`, `is_active` y `date_joined`. Aquí solo hacemos el email único y lo usamos para entrar (`USERNAME_FIELD`). Si tu usuario no se parece a `User`, heredas de las dos primeras y escribes un *manager* con `create_user`. En el código, `get_user_model()`; en las FK, `settings.AUTH_USER_MODEL`.

## `SessionMiddleware`: un diccionario perezoso

El middleware de sesiones (`django/contrib/sessions/middleware.py`) es corto. En la ida:

```py
def process_request(self, request):
    session_key = request.COOKIES.get(settings.SESSION_COOKIE_NAME)
    request.session = self.SessionStore(session_key)
```

No carga nada: crea un `SessionStore` (la clase del *backend* de `SESSION_ENGINE`) con la clave de la *cookie*, si la hay. El diccionario real está detrás de la propiedad `_session` de `SessionBase` (`backends/base.py`), que lo carga la primera vez que lo tocas y marca `accessed = True`. Escribir con `session[k] = v` marca además `modified = True`.

A la vuelta, `process_response` decide con esos dos indicadores:

- Si la sesión se ha **vaciado** y había *cookie*: la borra.
- Si se ha **accedido**: añade `Vary: Cookie`, porque la respuesta depende de quién la pide y una caché compartida no debe servírsela a otro.
- Si se ha **modificado** (o `SESSION_SAVE_EVERY_REQUEST = True`) y la respuesta no es un 5xx: guarda la sesión y envía la *cookie*.

Míralo con tres vistas:

```python
from django.contrib.auth.decorators import login_not_required
from django.http import HttpResponse, JsonResponse
from django.test import Client
from django.test.utils import CaptureQueriesContext
from django.urls import path

@login_not_required
def portada(request):
    return HttpResponse("hola")

@login_not_required
def visitas(request):
    request.session["visitas"] = request.session.get("visitas", 0) + 1
    return HttpResponse(str(request.session["visitas"]))

@login_not_required
def leer(request):
    return HttpResponse(str(request.session.get("visitas")))

def privado(request):
    return HttpResponse(f"hola {request.user.email}")

urlpatterns = [path("", portada), path("visitas/", visitas), path("leer/", leer), path("privado/", privado)]

c = Client()
with CaptureQueriesContext(connection) as q:
    r = c.get("/")
print(list(r.cookies), r.get("Vary"), len(q))  # => [] None 0
r = c.get("/visitas/")
print(r.content, r["Vary"])  # => b'1' Cookie
print(r.cookies["sessionid"]["httponly"], r.cookies["sessionid"]["samesite"], r.cookies["sessionid"]["max-age"])  # => True Lax 1209600
c.get("/visitas/")
with CaptureQueriesContext(connection) as q:
    r = c.get("/leer/")
print(r.content, "sessionid" in r.cookies, len(q))  # => b'2' False 1
```

La portada no toca la sesión: ni consultas, ni *cookie*, ni `Vary`. La primera escritura crea la fila y envía la *cookie* con `HttpOnly` (el JavaScript no puede leerla), `SameSite=Lax` y dos semanas de vida; `Secure` lo activas en producción con `SESSION_COOKIE_SECURE` (capítulo 19). Leer cuesta una consulta y no reenvía la *cookie*.

### El carrito que pierde productos

`modified` solo se activa con `__setitem__`, `__delitem__`, `pop`, `setdefault` (si añade la clave) y similares. Si modificas **un objeto que está dentro** de la sesión, la sesión no se entera:

```python
@login_not_required
def carrito(request):
    productos = request.session.setdefault("carrito", [])
    productos.append(request.GET["p"])
    return JsonResponse(request.session["carrito"], safe=False)

urlpatterns.append(path("carrito/", carrito))
from django.urls import clear_url_caches
clear_url_caches()

cliente = Client()
print(cliente.get("/carrito/?p=libro").content)  # => b'["libro"]'
print(cliente.get("/carrito/?p=taza").content)  # => b'["libro", "taza"]'
print(cliente.get("/carrito/?p=boli").content)  # => b'["libro", "boli"]'
```

La primera petición guarda porque `setdefault` creó la clave. En la segunda, `append` cambia la lista en memoria y la respuesta la enseña… pero no se guarda: la taza desaparece. Reasigna (`request.session["carrito"] = productos + [p]`) o pon `request.session.modified = True`. Quien vigila los cambios solo ve las asignaciones, no las mutaciones (capítulo 4 de *Python por dentro*).

## Los *backends* de sesión

`SESSION_ENGINE` elige dónde viven los datos. Todos heredan de `SessionBase` e implementan `load`, `save`, `create`, `exists` y `delete`:

| *Backend* | Dónde | Notas |
|---|---|---|
| `db` (por defecto) | tabla `django_session` | una consulta por petición que use la sesión; hay que limpiar las caducadas con `clearsessions` |
| `cache` | la caché (`CACHES`) | rápido; si la caché se vacía o expulsa claves, la gente pierde la sesión |
| `cached_db` | caché y base de datos | lee de la caché y escribe en ambas; el término medio habitual |
| `file` | ficheros en disco | solo para un servidor |
| `signed_cookies` | la propia *cookie* | sin estado en el servidor, como un JWT |

Con el *backend* `db`, la fila guarda los datos **firmados, no cifrados**:

```python
from django.contrib.sessions.models import Session

fila = Session.objects.get(session_key=c.cookies["sessionid"].value)
print(fila.session_data.split(":")[0], fila.get_decoded())  # => eyJ2aXNpdGFzIjoyfQ {'visitas': 2}
```

`SessionBase.encode` llama a `signing.dumps(datos, salt=..., serializer=JSONSerializer, compress=True)`: JSON en Base64 (comprimido si así ocupa menos) y una firma HMAC con `SECRET_KEY`. La firma impide alterar los datos sin la clave; no impide leerlos. En el *backend* `db` eso da igual, porque los datos no salen del servidor; con `signed_cookies`, el contenido de la sesión **es la *cookie***:

```python
import base64
from django.contrib.sessions.backends.signed_cookies import SessionStore as CookieStore

s = CookieStore()
s["carrito"] = ["libro"]
s.save()
datos = s.session_key.split(":")[0]
print(base64.urlsafe_b64decode(datos + "=" * (-len(datos) % 4)))  # => b'{"carrito":["libro"]}'
print(CookieStore(s.session_key)["carrito"], CookieStore(s.session_key[:-1] + "x").get("carrito"))  # => ['libro'] None
```

Cualquiera la lee, nadie la falsifica (con un carácter cambiado, la sesión sale vacía). Tiene los límites de un JWT: no se revoca en el servidor, ocupa como mucho unos 4 KB y un `logout` no invalida copias robadas. Y como el serializador es JSON (el de *pickle* se eliminó: con la `SECRET_KEY` robada era ejecución remota de código), un `Decimal`, un `datetime` o un modelo no caben en la sesión; guarda el id o la cadena.

## `AuthenticationMiddleware`: `request.user` perezoso

El middleware de autenticación no autentica nada. Su `process_request` (en `django/contrib/auth/middleware.py`) es:

```py
request.user = SimpleLazyObject(lambda: get_user(request))
request.auser = partial(auser, request)
```

`SimpleLazyObject` es un *proxy* que ejecuta la función la primera vez que tocas un atributo y guarda el resultado. `auth.get_user(request)` lee de la sesión `_auth_user_id` y `_auth_user_backend`, pide el usuario a ese *backend* con `backend.get_user(id)` y, si no hay nada, devuelve un `AnonymousUser`. Por eso:

- Si la vista no toca `request.user`, no hay consultas (lo viste con la portada).
- Si lo toca, son **dos**: cargar la sesión y cargar el usuario.
- En una vista async no puedes tocar `request.user` (haría ORM síncrono): usa `await request.auser()`, que llama a `aget_user` (capítulo 6).

Y requiere que `SessionMiddleware` esté **antes** en `MIDDLEWARE`; si no, lanza `ImproperlyConfigured` en la primera petición.

## `authenticate` y `login`

Son dos pasos distintos. `authenticate(request, **credenciales)` comprueba credenciales; `login(request, usuario)` las recuerda en la sesión.

`authenticate` (en `django/contrib/auth/__init__.py`) recorre `AUTHENTICATION_BACKENDS`, probando solo los que aceptan esas credenciales según su firma (`signature(...).bind`). El primero que devuelve un usuario gana (y le pone `user.backend`); un `PermissionDenied` corta la búsqueda; si nadie lo acepta, envía `user_login_failed` y devuelve `None`.

`ModelBackend` busca con `get_by_natural_key` (por `USERNAME_FIELD`), comprueba la contraseña y rechaza usuarios con `is_active=False`. Fíjate en lo que hace cuando el usuario **no existe**:

```python
import time
from django.contrib.auth import authenticate

Usuario.objects.create_user(email="ana@example.com", username="ana", password="s3creta-larga")
print(authenticate(email="ana@example.com", password="mala"))  # => None
print(authenticate(email="ana@example.com", password="s3creta-larga").backend)  # => django.contrib.auth.backends.ModelBackend

def cronometrar(**credenciales):
    t = time.perf_counter()
    authenticate(**credenciales)
    return time.perf_counter() - t

no_existe = cronometrar(email="nadie@example.com", password="x")
existe = cronometrar(email="ana@example.com", password="x")
print(0.5 < no_existe / existe < 2)  # => True
```

Tardan lo mismo. `check_password_with_timing_attack_mitigation` calcula un *hash* de la contraseña aunque el usuario no exista (`get_user_model()().set_password(password)`), para que el tiempo de respuesta no revele qué emails están registrados. Si escribes tu propio *backend* y haces `return None` en cuanto el usuario no existe, abres esa fuga.

`login(request, user)` hace cuatro cosas:

1. **Cambia la clave de sesión** (`cycle_key`, o `flush` si la sesión era de otro usuario). Conserva los datos, pero con una clave nueva: así un atacante que plantó una clave de sesión conocida en tu navegador (*session fixation*) no hereda tu sesión autenticada.
2. Guarda en la sesión el id del usuario, la ruta del *backend* y el **hash de sesión**.
3. Rota el *token* CSRF (`rotate_token`, capítulo 19).
4. Envía `user_logged_in`, cuyo receptor por defecto actualiza `last_login`.

```python
from django.contrib.auth import login

@login_not_required
def entrar(request):
    user = authenticate(request, email=request.POST["email"], password=request.POST["password"])
    if user is None:
        return HttpResponse("credenciales incorrectas", status=401)
    login(request, user)
    return HttpResponse("ok")

urlpatterns.append(path("entrar/", entrar))
clear_url_caches()

ana = Client()
ana.get("/visitas/")
antes = ana.cookies["sessionid"].value
ana.post("/entrar/", {"email": "ana@example.com", "password": "s3creta-larga"})
despues = ana.cookies["sessionid"].value
print(antes != despues, Session.objects.filter(session_key=antes).exists())  # => True False
print(sorted(Session.objects.get(session_key=despues).get_decoded()))  # => ['_auth_user_backend', '_auth_user_hash', '_auth_user_id', 'visitas']
with CaptureQueriesContext(connection) as q:
    r = ana.get("/privado/")
print(r.content, len(q))  # => b'hola ana@example.com' 2
```

La clave anterior ya no existe, `visitas` sobrevive y `/privado/` cuesta las dos consultas de `request.user`. `logout` hace lo contrario: `user_logged_out`, `session.flush()` (borra la fila y cambia la clave) y `AnonymousUser`.

## El hash de sesión: cambiar la contraseña cierra las demás sesiones

¿Qué es `_auth_user_hash`? Es `user.get_session_auth_hash()`: un HMAC-SHA256 del **hash de la contraseña** con la `SECRET_KEY` (`AbstractBaseUser._get_session_auth_hash`). En cada petición, `get_user` lo recalcula y lo compara con el guardado en la sesión. Si la contraseña cambia, el hash cambia y la sesión se vacía:

```python
movil = Client()
movil.post("/entrar/", {"email": "ana@example.com", "password": "s3creta-larga"})
print(movil.get("/privado/").status_code)  # => 200

u = Usuario.objects.get(email="ana@example.com")
u.set_password("otra-clave-larga")
u.save()
print(movil.get("/privado/").status_code, ana.get("/privado/").status_code)  # => 302 302
```

Ana cambia la contraseña porque cree que le han robado el móvil, y todas sus sesiones abiertas (incluida la del ladrón) dejan de valer, sin una tabla de sesiones revocadas. Es la ventaja de las sesiones en servidor sobre un JWT, que sigue siendo válido hasta que caduca (capítulo 19 de *FastAPI por dentro*). La sesión desde la que se cambia la contraseña también caería; por eso la vista de cambio de contraseña llama a `update_session_auth_hash(request, user)`, que guarda el hash nuevo en la sesión actual.

Como el HMAC usa `SECRET_KEY`, cambiarla cierra **todas** las sesiones de todos los usuarios. Para rotarla sin echar a nadie, pon la vieja en `SECRET_KEY_FALLBACKS`: `get_user` prueba también con `get_session_auth_fallback_hash()` y, si coincide, regenera la clave de sesión y guarda el hash nuevo.

## Los *hashers*: PBKDF2 con 1,5 millones de iteraciones

Una contraseña nunca se guarda: se guarda el resultado de una función lenta y con sal. El formato es `algoritmo$iteraciones$sal$hash`:

```python
from django.contrib.auth.hashers import get_hasher, identify_hasher, make_password

h = make_password("x")
algoritmo, iteraciones, sal, resumen = h.split("$")
print(algoritmo, iteraciones, len(sal), len(resumen))  # => pbkdf2_sha256 1500000 22 44
print(make_password("x") != make_password("x"))  # => True
print(identify_hasher(h).algorithm, get_hasher().iterations)  # => pbkdf2_sha256 1500000
```

La sal aleatoria hace que dos contraseñas iguales den *hashes* distintos. La lentitud es deliberada: 1.500.000 iteraciones de HMAC-SHA256 en la 6.1 (la 6.0 usaba 1.200.000; sube en cada versión), unos 0,17 s por *hash* en mis pruebas. Lo paga el atacante con la base de datos robada y también tu servidor en cada *login*; por eso los tests suelen usar `MD5PasswordHasher`, rápido e inseguro (capítulo 25).

`PASSWORD_HASHERS` es una lista: el **primero** se usa para crear *hashes*; todos sirven para comprobarlos. Y en cada *login* correcto, `check_password` (en `hashers.py`) mira si el *hash* guardado usa otro algoritmo o menos iteraciones que el preferido y, si es así, llama al *setter* que `AbstractBaseUser.check_password` le pasa, que vuelve a calcularlo y lo guarda:

```python
u.password = make_password("clave", hasher="pbkdf2_sha1")  # un hash «antiguo»
u.save()
print(u.password.split("$")[0])  # => pbkdf2_sha1
print(u.check_password("clave"), u.password.split("$")[0])  # => True pbkdf2_sha256
```

Así se migra a un algoritmo mejor sin forzar a nadie a cambiar la contraseña: cada usuario se actualiza la próxima vez que entra. Si quieres Argon2 (el que usa `pwdlib` en *FastAPI por dentro*, y el que recomienda OWASP), instala `argon2-cffi` y pon `Argon2PasswordHasher` el primero de la lista; los *hashes* PBKDF2 existentes se irán convirtiendo solos.

## Permisos

Los permisos de Django son filas de `auth_permission`: una por modelo y acción (`add`, `change`, `delete`, `view`), creadas por la señal `post_migrate` tras cada `migrate`. Se asignan a usuarios directamente o a grupos, y se comprueban con la cadena `"<app_label>.<codename>"` (que la 6.1 expone como `Permission.user_perm_str`).

`PermissionsMixin.has_perm(perm, obj=None)` devuelve `True` directamente si el usuario es superusuario activo. Si no, pregunta a cada *backend* con `has_perm` y vale con que uno diga que sí. `ModelBackend` carga **todos** los permisos del usuario y de sus grupos la primera vez, los guarda en caché **en el propio objeto** (`_user_perm_cache`, `_group_perm_cache`, `_perm_cache`) y responde desde ahí:

```python
from django.contrib.auth.models import Group, Permission

bea = Usuario.objects.create_user(email="bea@example.com", username="bea", password="x")
soporte = Group.objects.create(name="soporte")
cambiar = Permission.objects.get(codename="change_usuario")
print(cambiar.user_perm_str)  # => cuentas.change_usuario
soporte.permissions.add(cambiar)
bea.groups.add(soporte)

with CaptureQueriesContext(connection) as q:
    print(bea.has_perm("cuentas.change_usuario"), bea.has_perm("cuentas.delete_usuario"))  # => True False
print(len(q) > 0)  # => True
with CaptureQueriesContext(connection) as q:
    bea.has_perm("cuentas.view_usuario")
print(len(q))  # => 0
print(bea.has_perm("cuentas.change_usuario", obj=u))  # => False
```

Dos trampas:

- **La caché vive en el objeto.** Si quitas un permiso a Bea, `bea.has_perm` sigue diciendo que sí hasta que vuelvas a cargar el usuario. En una petición nueva no hay problema (cada petición carga su usuario), pero en un test o en un proceso largo, sí.
- **`ModelBackend` no hace permisos por objeto.** Con `obj=...`, `_get_permissions` devuelve un conjunto vacío: Bea puede cambiar usuarios en general, pero `has_perm(..., obj=u)` es `False`. No es un fallo: es la API para que otro *backend* (por ejemplo, `django-guardian`, o uno tuyo) responda por objeto. Si no tienes ese *backend*, la regla «solo puede editar sus propios pedidos» se escribe en tu código: en `get_queryset` (capítulo 17) o comprobando `pedido.autor == request.user`.

Para las vistas tienes `@permission_required("cuentas.change_usuario")` y `PermissionRequiredMixin`. En el admin, los métodos `has_*_permission` (capítulo 17).

## `LoginRequiredMiddleware`

Desde la 5.1, en lugar de poner `@login_required` en cada vista (y olvidarlo en una), puedes invertir la regla: `LoginRequiredMiddleware` exige usuario autenticado **en todas** y marcas las públicas con `@login_not_required`. Por eso todas las vistas públicas de este capítulo llevan el decorador, y `privado` no:

```python
r = Client().get("/privado/")
print(r.status_code, r["Location"])  # => 302 /entrar/?next=/privado/
```

El middleware actúa en `process_view`, cuando ya se sabe qué vista se va a ejecutar, y mira `getattr(view_func, "login_required", True)`; `@login_not_required` solo pone ese atributo a `False`. Consecuencias:

- Tiene que ir **después** de `AuthenticationMiddleware`, porque usa `request.user`.
- Las vistas de *login* de `django.contrib.auth.views` ya llevan `login_not_required`; tus vistas de *login*, registro, recuperación de contraseña, *health check* o *webhooks* tienen que llevarlo, o nadie podrá entrar.
- En vistas basadas en clases, decora `dispatch` con `method_decorator(login_not_required, name="dispatch")` o el `as_view()` en la URL.

Es **cerrado por defecto**: una vista nueva olvidada queda protegida en lugar de expuesta. Las APIs con DRF o Ninja tienen su propia autenticación (capítulos 20 y 21), así que deben quedar fuera del middleware para que decida el *framework*. DRF lo hace solo (`APIView.as_view()` pone `login_required = False`); Django Ninja 1.8, no: en mis pruebas, un *endpoint* de Ninja con `LoginRequiredMiddleware` activo responde a un anónimo con un 302 al *login*, en lugar del 401 de su autenticación. Como las vistas de Ninja las genera `api.urls`, no puedes decorarlas una a una; una salida es una subclase de `LoginRequiredMiddleware` cuyo `process_view` deje pasar las rutas de la API.

## Resumen

- Empieza cada proyecto con un `AUTH_USER_MODEL` propio; en el código usa `get_user_model()` y en las FK `settings.AUTH_USER_MODEL`.
- `SessionMiddleware` crea un `SessionStore` perezoso; guarda solo si la sesión se **modificó**, añade `Vary: Cookie` si se **accedió** y borra la *cookie* si quedó vacía.
- Mutar un objeto dentro de la sesión no la marca como modificada: reasigna o pon `session.modified = True`.
- Los datos de sesión van firmados, no cifrados, y solo admiten JSON. `signed_cookies` es un JWT con sus mismos límites; `db` o `cached_db` para casi todo.
- `request.user` es un `SimpleLazyObject`: sin consultas si no se toca, dos si se toca. En async, `await request.auser()`.
- `authenticate` recorre los *backends*; `ModelBackend` iguala el tiempo con usuarios inexistentes. `login` cambia la clave de sesión, guarda id, *backend* y hash de sesión y rota el CSRF.
- El hash de sesión es un HMAC del hash de la contraseña: cambiarla invalida todas las sesiones (`update_session_auth_hash` conserva la actual).
- PBKDF2 con 1,5 millones de iteraciones en la 6.1; los *hashes* antiguos se actualizan solos en el *login*.
- `has_perm` cachea en el objeto y `ModelBackend` no hace permisos por objeto. `LoginRequiredMiddleware` + `@login_not_required` = cerrado por defecto.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Explica, siguiendo el código de <code>SessionMiddleware.process_response</code>, por qué una página que solo lee <code>request.user</code> lleva <code>Vary: Cookie</code> pero no <code>Set-Cookie</code>, y qué pasaría con una caché compartida (un CDN) si no llevara ese <code>Vary</code>.</summary>

Leer `request.user` dispara `get_user`, que lee `_auth_user_id` de la sesión: eso pasa por la propiedad `_session`, que pone `accessed = True`. No se escribe nada, así que `modified` sigue en `False`. En `process_response`:

- `need_vary_cookie = accessed` → `True`, y al final `patch_vary_headers(response, ("Cookie",))`.
- La rama que guarda y envía `Set-Cookie` exige `modified or SESSION_SAVE_EVERY_REQUEST`, que es falso.

```python
@login_not_required
def saludo(request):
    return HttpResponse("hola " + (request.user.email if request.user.is_authenticated else "anónimo"))

urlpatterns.append(path("saludo/", saludo))
clear_url_caches()
nuevo = Client()
nuevo.post("/entrar/", {"email": "bea@example.com", "password": "x"})
r = nuevo.get("/saludo/")
print(r.content, r["Vary"], "sessionid" in r.cookies)  # => b'hola bea@example.com' Cookie False
```

Sin `Vary: Cookie`, un CDN que cachea por URL guardaría «hola bea@example.com» y se lo serviría a cualquiera que pidiera `/saludo/`, incluidos usuarios anónimos u otros usuarios: una fuga de datos. Con `Vary: Cookie`, la caché trata cada valor de la cabecera `Cookie` como una variante distinta (en la práctica, la mayoría de CDN directamente no cachean esas respuestas). Por eso no conviene tocar la sesión ni `request.user` en páginas que quieras cachear para todos.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un <i>backend</i> de autenticación que permita entrar con el <code>username</code> además de con el email, sin abrir una fuga de tiempos. Pruébalo con <code>override_settings</code>.</summary>

La forma más sencilla es heredar de `ModelBackend` y cambiar solo la búsqueda, reutilizando `check_password_with_timing_attack_mitigation`, que calcula un *hash* aunque el usuario no exista:

```python
from django.contrib.auth import check_password_with_timing_attack_mitigation
from django.contrib.auth.backends import ModelBackend
from django.db.models import Q
from django.test import override_settings

class EmailOUsuarioBackend(ModelBackend):
    def authenticate(self, request, username=None, password=None, **kwargs):
        identificador = username or kwargs.get("email")
        if identificador is None or password is None:
            return None
        user = Usuario.objects.filter(Q(email__iexact=identificador) | Q(username=identificador)).first()
        if check_password_with_timing_attack_mitigation(user, password) and self.user_can_authenticate(user):
            return user
        return None

sys.modules[__name__].EmailOUsuarioBackend = EmailOUsuarioBackend  # para que la ruta se pueda importar
with override_settings(AUTHENTICATION_BACKENDS=[f"{__name__}.EmailOUsuarioBackend"]):
    print(authenticate(username="bea", password="x").email)  # => bea@example.com
    print(authenticate(email="BEA@example.com", password="x").email)  # => bea@example.com
    print(authenticate(username="nadie", password="x"))  # => None
```

Si el usuario no existe, la función de mitigación calcula igualmente un *hash*, así que el tiempo es el mismo que con una contraseña incorrecta; `user_can_authenticate` rechaza a los inactivos. Como el `Q` podría encontrar dos usuarios (el email de uno igual al `username` de otro), en un proyecto real prohibiríamos la `@` en los `username`. Y el *backend* queda guardado en la sesión (`_auth_user_backend`): si lo quitas de `AUTHENTICATION_BACKENDS`, esas sesiones pasan a ser anónimas.
</details>

<details class="ej" markdown="1">
<summary>3. Una app interna usa <code>request.user.has_perm("pedidos.change_pedido", pedido)</code> para que cada comercial solo edite sus pedidos. Funciona en local con un superusuario, pero en producción nadie puede editar nada. ¿Por qué? Propón una solución sin dependencias nuevas.</summary>

Con un superusuario activo, `PermissionsMixin.has_perm` devuelve `True` **sin preguntar a ningún *backend***: por eso en local todo funcionaba. Con un comercial normal, la pregunta llega a `ModelBackend.has_perm`, que acaba en `_get_permissions`, y la primera línea de esa función es:

```py
if not user_obj.is_active or user_obj.is_anonymous or obj is not None:
    return set()
```

Con `obj` distinto de `None`, `ModelBackend` siempre devuelve un conjunto vacío: no implementa permisos por objeto. Ningún otro *backend* responde, así que `has_perm` es `False` para todos.

Hay dos soluciones razonables:

- **Separar las dos preguntas** en el código: el permiso de modelo con `has_perm("pedidos.change_pedido")` (sin `obj`) y la propiedad con una comprobación explícita, `pedido.comercial_id == request.user.id`. Mejor aún, filtrar en la consulta: `get_object_or_404(Pedido, pk=pk, comercial=request.user)`, que además no revela si el pedido existe.
- **Escribir un *backend* de permisos por objeto** y añadirlo a `AUTHENTICATION_BACKENDS` después de `ModelBackend`:

```py
class PropietarioBackend(BaseBackend):
    def has_perm(self, user_obj, perm, obj=None):
        if obj is None or not user_obj.is_active:
            return False
        if perm == "pedidos.change_pedido" and isinstance(obj, Pedido):
            return obj.comercial_id == user_obj.pk and user_obj.has_perm(perm)
        return False
```

Como `_user_has_perm` devuelve `True` en cuanto un *backend* dice que sí, el nuevo responde a las preguntas con objeto y `ModelBackend` sigue respondiendo a las de modelo. Lo importante en los tests: probar siempre con un usuario normal, no con un superusuario, porque el atajo de `is_superuser` se salta toda la lógica de permisos.
</details>
