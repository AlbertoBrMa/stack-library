# Seguridad

Django tiene fama de ser "seguro por defecto", y es merecida, pero engañosa si no sabes qué hay detrás: un middleware que exige un *token* en cada POST, otro que añade cabeceras, una validación de `Host` que solo se ejecuta si alguien la pide, un ORM que parametriza. Cada pieza tiene condiciones en las que deja de proteger, y suelen ser las de un código que "funcionaba en local".

En *FastAPI por dentro* (capítulo 19) viste CORS y JWT: APIs con *tokens* en cabeceras. Django nació para formularios y cookies de sesión, y su seguridad gira alrededor de ese modelo. Vas a ver por dentro el CSRF (y por qué el *token* cambia en cada página), `ALLOWED_HOSTS`, `SecurityMiddleware`, el *clickjacking*, la CSP de la 6.0, la inyección SQL con `raw()` y `extra()`, y `check --deploy`.

## El laboratorio

Los ejemplos usan los cuatro middleware de seguridad del capítulo, en el orden que recomienda la documentación: `SecurityMiddleware` el primero, porque puede redirigir a HTTPS antes de hacer ningún otro trabajo.

```python
import io
import logging
import re
import sys
import types

import django
from django.apps import AppConfig
from django.conf import settings
from django.utils.csp import CSP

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
    ALLOWED_HOSTS=["testserver", "tienda.example"],
    INSTALLED_APPS=["django.contrib.contenttypes", "django.contrib.auth", "tienda.apps.TiendaConfig"],
    DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}},
    ROOT_URLCONF=__name__,
    MIDDLEWARE=[
        "django.middleware.security.SecurityMiddleware",
        "django.middleware.csp.ContentSecurityPolicyMiddleware",
        "django.middleware.csrf.CsrfViewMiddleware",
        "django.middleware.clickjacking.XFrameOptionsMiddleware",
    ],
    TEMPLATES=[{
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "OPTIONS": {"context_processors": ["django.template.context_processors.csp"]},
    }],
    SECURE_CSP={"default-src": [CSP.SELF], "script-src": [CSP.SELF, CSP.NONCE]},
)
django.setup()

from django.http import HttpResponse
from django.middleware.csrf import get_token, _unmask_cipher_token
from django.test import Client, RequestFactory, override_settings
from django.urls import clear_url_caches, path

def formulario(request):
    return HttpResponse(get_token(request))  # lo que pondría {% csrf_token %} en el HTML

def guardar(request):
    return HttpResponse("guardado")

urlpatterns = [path("form/", formulario), path("guardar/", guardar)]
```

`_unmask_cipher_token` es interno (empieza por guion bajo); lo importo solo para enseñarte el mecanismo.

## El problema del CSRF

Una cookie de sesión se envía sola. Si estás autenticado en `tienda.example` y visitas `malo.example`, esa página puede enviar con JavaScript un formulario oculto que hace POST a `https://tienda.example/transferir/`. El navegador adjunta tu cookie y el servidor ve una petición autenticada. Eso es CSRF (*cross-site request forgery*): el atacante no lee nada, solo consigue que tu navegador actúe en tu nombre.

La defensa es exigir un valor que la otra página **no puede conocer**: `malo.example` puede *enviar* peticiones a tu dominio, pero no *leer* tus cookies ni tus páginas. Si el formulario legítimo lleva un secreto que también está en una cookie, y el servidor exige que coincidan, el atacante no puede fabricar uno válido.

¿Y `SameSite`? Django pone `"Lax"` por defecto en la cookie CSRF y en la de sesión, y con `Lax` los navegadores actuales no envían la cookie en un POST que viene de otro sitio. Ayuda mucho, pero no sustituye al *token*: "mismo sitio" no es "mismo origen" (`blog.tienda.example` es el mismo sitio que `tienda.example`, así que un subdominio comprometido puede atacar al principal), `Lax` deja pasar las navegaciones GET (por eso un GET nunca debe cambiar datos) y no todos los clientes lo respetan igual.

Con JWT en la cabecera `Authorization`, como en FastAPI, esto no te afectaba: el navegador no añade esa cabecera solo. El CSRF es el precio de autenticar con cookies.

## `CsrfViewMiddleware` por dentro

El middleware (`django/middleware/csrf.py`) trabaja en tres momentos.

**`process_request`** lee el secreto de la cookie `csrftoken` (o de la sesión, con `CSRF_USE_SESSIONS`), comprueba su formato y lo deja en `request.META["CSRF_COOKIE"]`.

**`get_token(request)`**, que es lo que llama `{% csrf_token %}`, genera un secreto si no lo hay (32 caracteres alfanuméricos aleatorios), marca que la respuesta debe llevar la cookie y devuelve el secreto **enmascarado**.

**`process_view`** decide si la petición pasa, en este orden:

1. Si la vista tiene `csrf_exempt`, pasa.
2. Si el método es seguro (`GET`, `HEAD`, `OPTIONS`, `TRACE`), pasa.
3. Si hay cabecera `Origin`, tiene que coincidir con el propio host o con `CSRF_TRUSTED_ORIGINS`.
4. Si no hay `Origin` y la petición es HTTPS, el `Referer` es obligatorio y tiene que ser HTTPS y del mismo dominio.
5. Por último, `_check_token`: tiene que haber cookie, y el *token* del campo `csrfmiddlewaretoken` (o de la cabecera `X-CSRFToken`) tiene que corresponder al secreto.

Y **`process_response`** pone la cookie si hace falta y añade `Vary: Cookie`.

El cliente de pruebas desactiva el CSRF por defecto; para verlo actuar hay que crearlo con `enforce_csrf_checks=True`:

```python
cliente = Client(enforce_csrf_checks=True)
r = cliente.get("/form/")
token = r.content.decode()
secreto = r.cookies["csrftoken"].value

print(len(secreto), len(token))  # => 32 64
print(cliente.post("/guardar/").status_code)  # => 403
print(cliente.post("/guardar/", {"csrfmiddlewaretoken": token}).status_code)  # => 200
print(cliente.post("/guardar/", HTTP_X_CSRFTOKEN=secreto).status_code)  # => 200
```

La cookie lleva 32 caracteres y el *token* del formulario, 64, y los dos sirven: `_check_token` acepta el enmascarado o el secreto tal cual, porque un cliente JavaScript puede leer la cookie (`CSRF_COOKIE_HTTPONLY` es `False` a propósito) y mandarla en la cabecera.

Al rechazar, el middleware devuelve un 403 de `CSRF_FAILURE_VIEW` y escribe el motivo en el *logger* `django.security.csrf`. Es lo primero que tienes que mirar cuando un formulario da 403 en producción:

```python
registro = io.StringIO()
logging.getLogger("django.security.csrf").addHandler(logging.StreamHandler(registro))

Client(enforce_csrf_checks=True).post("/guardar/")
cliente.post("/guardar/", {"csrfmiddlewaretoken": token}, HTTP_ORIGIN="https://malo.example")
cliente.post("/guardar/", {"csrfmiddlewaretoken": token}, secure=True)

for linea in registro.getvalue().splitlines():
    print(linea)
```

```text
Forbidden (CSRF cookie not set.): /guardar/
Forbidden (Origin checking failed - https://malo.example does not match any trusted origins.): /guardar/
Forbidden (Referer checking failed - no Referer.): /guardar/
```

- **"CSRF cookie not set"**: Django exige cookie en *todos* los POST, también en el de login, aunque no haya sesión. Así evita el *login CSRF*: que el atacante te inicie sesión en su cuenta para que guardes ahí tus datos.
- **"Origin checking failed"**: típico con un *frontend* en otro dominio. Desde la 4.0, `CSRF_TRUSTED_ORIGINS` lleva esquema: `["https://app.tienda.example"]`.
- **"Referer checking failed"**: una petición HTTPS sin `Origin` ni `Referer`.

Detrás de un *proxy* que termina TLS, el segundo error aparece con tu propio dominio: Django ve HTTP y espera `http://…`. La solución es `SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")`, solo si el *proxy* sobrescribe siempre esa cabecera.

## Por qué se enmascara el *token*

El secreto dura (`CSRF_COOKIE_AGE` es un año), pero cada `get_token` devuelve un *token* distinto:

```python
token2 = cliente.get("/form/").content.decode()

print(token2 != token)  # => True
print(_unmask_cipher_token(token) == secreto)  # => True
print(_unmask_cipher_token(token2) == secreto)  # => True
```

El motivo es **BREACH** (2013). Si las respuestas van comprimidas y la página incluye un secreto fijo junto a algo que controla el atacante (un parámetro reflejado en el HTML), el tamaño comprimido revela cuántos caracteres coinciden: cuanto más coincide, mejor comprime. Midiendo tamaños en muchas peticiones se reconstruye el secreto sin romper TLS.

La defensa es que el secreto **nunca aparezca dos veces igual**. `_mask_cipher_secret` genera una máscara aleatoria de 32 caracteres y suma cada carácter del secreto con el de la máscara, módulo 62 (el tamaño del alfabeto); el *token* es la máscara seguida del cifrado, y `_unmask_cipher_token` resta. Con la máscara a la vista no oculta nada, pero cada página lleva una cadena distinta, y la compresión no tiene nada repetido que aprovechar.

Además, `rotate_token(request)`, que llama `login()` (capítulo 18), genera un secreto nuevo para que uno conseguido antes del login no sirva después.

## CSRF en APIs: quién lo comprueba

Una SPA que llama a la API con la cookie de sesión también necesita CSRF; el *token* viaja en `X-CSRFToken`. Lo que cambia es quién lo comprueba:

- **Vistas de Django**: el middleware, salvo `@csrf_exempt`.
- **DRF** (capítulo 20): `APIView.as_view()` envuelve la vista en `csrf_exempt`. La comprobación la hace `SessionAuthentication.enforce_csrf`, que ejecuta a mano un `CSRFCheck` (una subclase del middleware), **solo si el usuario se autenticó por sesión**. Con *tokens* o JWT no hay CSRF, y es correcto.
- **Django Ninja** (capítulo 21): también marca sus vistas como `csrf_exempt`; comprueba la autenticación por cookie (`APIKeyCookie`, y por tanto `django_auth`) con `ninja.utils.check_csrf`.

Un `@csrf_exempt` puesto "para que funcione el POST desde React" en una vista con sesión es un agujero: si autenticas con cookie, manda el *token*.

## `ALLOWED_HOSTS` y la cabecera `Host`

La cabecera `Host` la manda el cliente, y puede poner lo que quiera. El problema aparece cuando la usas para construir URLs absolutas. El caso clásico es el correo de "recupera tu contraseña": si el enlace sale de `request.build_absolute_uri()` y el atacante pide el reseteo de tu cuenta con `Host: atacante.example`, recibes un enlace a su dominio con tu *token* dentro.

`ALLOWED_HOSTS` es la lista de nombres aceptados, y la comprobación está en `HttpRequest.get_host()`:

```python
rf = RequestFactory()
peticion = rf.get("/", HTTP_HOST="atacante.example")
print(peticion.META["HTTP_HOST"])  # => atacante.example
try:
    peticion.get_host()
except Exception as e:
    print(type(e).__name__)  # => DisallowedHost
print(rf.get("/", HTTP_HOST="tienda.example:8443").get_host())  # => tienda.example:8443
```

Crear la petición no falla: la validación solo ocurre cuando alguien llama a `get_host()`. `DisallowedHost` es una `SuspiciousOperation`, que el manejador de excepciones convierte en un 400. ¿Quién la llama? `CommonMiddleware`, la comprobación de `Origin` del CSRF, `build_absolute_uri()`… pero no necesariamente nadie en cada petición:

```python
def eco(request):
    return HttpResponse("ok")

urlpatterns.append(path("eco/", eco))
clear_url_caches()

print(Client().get("/eco/", HTTP_HOST="atacante.example").status_code)  # => 200
with override_settings(MIDDLEWARE=["django.middleware.common.CommonMiddleware"]):
    print(Client().get("/eco/", HTTP_HOST="atacante.example").status_code)  # => 400
```

Con nuestros cuatro middleware, un GET con host falso llega a la vista; con `CommonMiddleware` (que trae `startproject`), se corta al principio. Las reglas:

- **Nunca leas `request.META["HTTP_HOST"]`**: te saltas la validación. Usa `request.get_host()`.
- `".tienda.example"` acepta el dominio y sus subdominios; `"*"` lo acepta todo y anula la protección.
- Con `DEBUG = True` y la lista vacía se aceptan `localhost`, `127.0.0.1` y `[::1]`; con `DEBUG = False`, nada. Es el 400 de tu primer despliegue.
- `USE_X_FORWARDED_HOST` solo si el *proxy* pone siempre `X-Forwarded-Host`. Y mejor aún, que el *proxy* rechace los hosts desconocidos.

## `SecurityMiddleware`: cabeceras y HTTPS

`django/middleware/security.py` lee los ajustes **una vez, en `__init__`**, cuando se construye la cadena de middleware (capítulo 3). Después, `process_request` redirige a `https://` con un 301 si `SECURE_SSL_REDIRECT` está activo, y `process_response` añade cabeceras con `setdefault`, sin pisar las que haya puesto la vista:

```python
r = cliente.get("/eco/")
print(r.headers["X-Content-Type-Options"], r.headers["Referrer-Policy"])  # => nosniff same-origin
print(r.headers["Cross-Origin-Opener-Policy"])  # => same-origin
print("Strict-Transport-Security" in r.headers)  # => False
```

Estas tres salen por defecto: `nosniff` impide ejecutar como script un fichero que dice ser una imagen, `Referrer-Policy` evita filtrar tus URLs a otros dominios y COOP aísla tu ventana de las de otro origen.

HSTS (`Strict-Transport-Security`, "durante N segundos, a este dominio solo por HTTPS") no sale porque `SECURE_HSTS_SECONDS` es 0, y aunque no lo fuera, el código solo la añade si `request.is_secure()`:

```python
with override_settings(SECURE_HSTS_SECONDS=3600, SECURE_SSL_REDIRECT=True):
    c = Client()  # cliente nuevo: el middleware lee los ajustes al construirse
    r = c.get("/eco/")
    print(r.status_code, r.headers["Location"])  # => 301 https://testserver/eco/
    print(c.get("/eco/", secure=True).headers["Strict-Transport-Security"])  # => max-age=3600
```

HSTS da miedo con razón: con un año e `includeSubDomains`, si un subdominio aún no tiene HTTPS, los navegadores de tus usuarios se negarán a abrirlo durante un año, y no se puede retirar desde el servidor. Empieza con una hora o un día y súbelo cuando estés seguro.

## *Clickjacking*

El *clickjacking* carga tu página en un `<iframe>` transparente sobre otra que invita a hacer clic: el usuario cree pulsar el botón del atacante y pulsa tu "borrar cuenta". La defensa es prohibir que tu página vaya en un *frame* ajeno.

`XFrameOptionsMiddleware` pone `X-Frame-Options` con el valor de `X_FRAME_OPTIONS` (`"DENY"` por defecto), salvo que la respuesta ya la traiga o tenga el atributo `xframe_options_exempt`, que es lo que pone el decorador del mismo nombre:

```python
from django.views.decorators.clickjacking import xframe_options_exempt

@xframe_options_exempt
def widget(request):
    return HttpResponse("se puede incrustar")

urlpatterns.append(path("widget/", widget))
clear_url_caches()
print(cliente.get("/eco/").headers["X-Frame-Options"])  # => DENY
print("X-Frame-Options" in cliente.get("/widget/").headers)  # => False
```

`X-Frame-Options` solo admite `DENY` o `SAMEORIGIN`. La versión moderna es la directiva `frame-ancestors` de la CSP, que admite una lista de orígenes y tiene prioridad en los navegadores actuales.

## CSP: la política de contenido (6.0)

La Content Security Policy le dice al navegador de dónde puede cargar cada tipo de recurso. Su gran valor es contra el XSS: si alguien consigue inyectar `<script>robar()</script>` en tu HTML (el autoescapado del capítulo 15 lo evita casi siempre, pero basta un `mark_safe` mal puesto), una política sin `'unsafe-inline'` impide que se ejecute.

Hasta la 5.2 hacía falta el paquete `django-csp`. Desde la 6.0 está en el núcleo:

- **`SECURE_CSP` y `SECURE_CSP_REPORT_ONLY`**: diccionarios de directiva a valores. El segundo informa sin bloquear, para estrenar una política sin romper la web.
- **`django.utils.csp.CSP`**, un `StrEnum` con los valores ya entrecomillados (`CSP.SELF` es `"'self'"`), porque olvidar las comillas simples es el error típico.
- **`ContentSecurityPolicyMiddleware`**: en `process_request` pone un `LazyNonce` en `request._csp_nonce` y en `process_response` construye la cabecera con `build_policy`.
- **Los decoradores** `csp_override` y `csp_report_only_override`, y el procesador de contexto `csp`, que lleva el *nonce* a las plantillas.

`build_policy` es una función pura:

```python
from django.utils.csp import build_policy

politica = {
    "default-src": [CSP.SELF],
    "img-src": {CSP.SELF, "https://cdn.example"},
    "upgrade-insecure-requests": True,
    "script-src": [CSP.SELF, CSP.NONCE],
}
print(build_policy(politica))  # => default-src 'self'; img-src 'self' https://cdn.example; upgrade-insecure-requests; script-src 'self'
print(build_policy({"script-src": [CSP.SELF, CSP.NONCE]}, nonce="abc"))  # => script-src 'self' 'nonce-abc'
```

Los conjuntos se ordenan (para que la cabecera sea estable y no rompa cachés), `True` produce la directiva sin valor y el marcador `CSP.NONCE` desaparece si no hay *nonce*.

Un *nonce* es un valor aleatorio por respuesta: la política dice `script-src 'nonce-XYZ'` y solo se ejecutan los `<script nonce="XYZ">`, porque quien inyecta un script no conoce el valor. `LazyNonce` es un `SimpleLazyObject` que no genera nada hasta que alguien lo usa, y como booleano es `False` mientras tanto. Si la página no usa el *nonce*, la cabecera no lo lleva. La etiqueta `{% csp_nonce_attr %}` (6.1) escribe el atributo `nonce="…"` y, al hacerlo, lo genera:

```python
from django.template import engines

plantilla = engines["django"].from_string("<script {% csp_nonce_attr %}>iniciar()</script>")

def con_script(request):
    return HttpResponse(plantilla.render({}, request))

urlpatterns.append(path("script/", con_script))
clear_url_caches()

r = cliente.get("/script/")
nonce = re.search(r'nonce="([^"]+)"', r.content.decode()).group(1)
print(f"'nonce-{nonce}'" in r.headers["Content-Security-Policy"])  # => True
print(cliente.get("/eco/").headers["Content-Security-Policy"])  # => default-src 'self'; script-src 'self'
```

Sin el procesador de contexto `csp`, el *nonce* va en la cabecera pero no llega a la plantilla, y tus propios scripts quedan bloqueados (`check` lo avisa con `security.W027`). Y una página con *nonce* cambia en cada respuesta: no la metas en una caché compartida.

Los decoradores ponen un atributo en la respuesta (`_csp_config`) que el middleware consulta antes que el ajuste global:

```python
from django.views.decorators.csp import csp_override

@csp_override({"default-src": [CSP.NONE], "frame-ancestors": [CSP.NONE]})
def descarga(request):
    return HttpResponse("datos")

urlpatterns.append(path("descarga/", descarga))
clear_url_caches()
print(cliente.get("/descarga/").headers["Content-Security-Policy"])  # => default-src 'none'; frame-ancestors 'none'
```

## Inyección SQL: dónde deja de protegerte el ORM

El ORM nunca mete valores en el texto SQL: los pasa como parámetros al *driver*, como SQLAlchemy (capítulo 12 de *SQLAlchemy y Pydantic*). La inyección vuelve en cuanto escribes SQL a mano y lo construyes con formato de cadenas:

```python
from django.db import connection, models

class Producto(models.Model):
    nombre = models.CharField(max_length=50)
    oculto = models.BooleanField(default=False)

    class Meta:
        app_label = "tienda"

with connection.schema_editor() as editor:
    editor.create_model(Producto)
Producto.objects.bulk_create([
    Producto(nombre="Lápiz"), Producto(nombre="Cuaderno"), Producto(nombre="Prototipo", oculto=True),
])

def buscar_mal(nombre):
    sql = f"SELECT * FROM tienda_producto WHERE oculto = 0 AND nombre = '{nombre}'"
    return [p.nombre for p in Producto.objects.raw(sql)]

def buscar_bien(nombre):
    sql = "SELECT * FROM tienda_producto WHERE oculto = 0 AND nombre = %s"
    return [p.nombre for p in Producto.objects.raw(sql, [nombre])]

ataque = "x' OR '1'='1"
print(buscar_mal("Lápiz"))  # => ['Lápiz']
print(buscar_mal(ataque))  # => ['Lápiz', 'Cuaderno', 'Prototipo']
print(buscar_bien(ataque))  # => []
```

La comilla del ataque cierra la cadena y el `OR '1'='1'` hace verdadera la condición (el `AND` se evalúa antes), así que sale hasta el producto oculto. La versión buena pasa el valor como parámetro, y el *driver* lo trata como dato. El marcador es `%s` **sin comillas**: con `'%s'` deja de ser un marcador, y la tentación de "arreglarlo" con una f-string es exactamente el agujero.

Lo mismo vale para `connection.cursor().execute(sql, params)`, para `RawSQL("precio * %s", [2])` y para `QuerySet.extra(where=..., params=...)`, la API más antigua, que la documentación presenta como último recurso (en código nuevo, usa expresiones):

```python
print([p.nombre for p in Producto.objects.extra(where=["nombre = '%s'" % ataque])])  # => ['Lápiz', 'Cuaderno', 'Prototipo']
print([p.nombre for p in Producto.objects.extra(where=["nombre = %s"], params=[ataque])])  # => []
```

Dos trampas frecuentes en código generado por IA:

- **`str(qs.query)` no es el SQL que se ejecuta**: muestra los parámetros sin comillas, solo para depurar (capítulo 8). Copiarlo para ejecutarlo reintroduce la inyección:

```python
print(str(Producto.objects.filter(nombre=ataque).query).split("WHERE ")[1])  # => "tienda_producto"."nombre" = x' OR '1'='1
```

- **Nombres de tabla o columna y el sentido de un `ORDER BY` no pueden ser parámetros.** `order_by(valor)` rechaza lo que no sea un campo (`FieldError`), pero en SQL crudo tienes que validar contra una lista blanca.

## `check --deploy`

Las comprobaciones de seguridad (`django/core/checks/security/`) se registran con `deploy=True`: solo corren con `check --deploy`, porque en desarrollo darían falsos positivos.

```python
from django.core import checks
from django.core.management import call_command

salida = io.StringIO()
call_command("check", deploy=True, stdout=salida, stderr=salida)
print(sorted(m.id for m in checks.run_checks(include_deployment_checks=True)))  # => ['security.W004', 'security.W008', 'security.W009', 'security.W016']
```

Faltan HSTS (W004) y `SECURE_SSL_REDIRECT` (W008), la `SECRET_KEY` es débil (W009: menos de 50 caracteres, menos de 5 distintos o prefijo `django-insecure-`) y la cookie CSRF no es `Secure` (W016). `DEBUG` (W018), `ALLOWED_HOSTS` (W020) y los middleware (W001, W002) ya están bien. Con los ajustes de las secciones anteriores (HSTS, redirección, cookies `Secure` y una clave larga), la lista se vacía; la salida completa de la orden y cómo dejarla a cero con una configuración de producción están en el capítulo 26.

`check --deploy` revisa **ajustes**, no código: no encuentra un `raw()` con f-string ni un `csrf_exempt` de más. Algunos avisos dependen de lo instalado (`SESSION_COOKIE_SECURE` solo se revisa si usas sesiones). Lánzalo en el CI con los ajustes de producción y `--fail-level WARNING` (capítulo 26).

## Resumen

- El CSRF existe porque las cookies se envían solas. `CsrfViewMiddleware` comprueba `Origin` (y `Referer` en HTTPS) y exige un *token* que corresponda al secreto de la cookie. `SameSite=Lax` ayuda, pero no lo sustituye.
- El *token* (64 caracteres) es una máscara aleatoria más el secreto (32) cifrado: cambia en cada página contra BREACH.
- DRF y Ninja son `csrf_exempt` para el middleware; comprueba su autenticación por sesión o cookie.
- `ALLOWED_HOSTS` solo actúa cuando alguien llama a `get_host()`. Nunca leas `HTTP_HOST` directamente.
- `SecurityMiddleware` lee los ajustes al construirse; HSTS solo sale si lo configuras y la petición es HTTPS.
- `X-Frame-Options: DENY` contra el *clickjacking*; `frame-ancestors` es la versión moderna.
- CSP en el núcleo desde la 6.0, con *nonce* perezoso y `{% csp_nonce_attr %}` (6.1).
- En `raw()`, `extra()`, `RawSQL` o `execute`, valores siempre como parámetros y lista blanca para lo demás.
- `check --deploy` revisa ajustes, no código.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero dice: "como el <i>token</i> CSRF de cada página es distinto, el servidor tiene que guardar todos los que emite". ¿Es cierto? ¿Qué guarda Django y dónde?</summary>

No. El único estado es el **secreto** de 32 caracteres, en la cookie `csrftoken` (o en la sesión con `CSRF_USE_SESSIONS`). Cada *token* lleva su máscara en la primera mitad: el servidor la deshace y compara con el secreto. Por eso todos los *tokens* del mismo secreto valen a la vez, también en varias pestañas. La seguridad depende de que el atacante no puede leer tu cookie; la máscara solo evita que el HTML repita la misma cadena (BREACH).
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una vista con <code>@csrf_exempt</code> que acepte un POST y comprueba que pasa sin <i>token</i>. Después haz que una vista sin el decorador acepte el POST mandando el <i>token</i> en la cabecera.</summary>

```python
from django.views.decorators.csrf import csrf_exempt

@csrf_exempt
def webhook(request):
    return HttpResponse("recibido")

def protegida(request):
    return HttpResponse("recibido")

urlpatterns += [path("webhook/", webhook), path("protegida/", protegida)]
clear_url_caches()

c = Client(enforce_csrf_checks=True)
print(c.post("/webhook/").status_code)  # => 200
print(c.post("/protegida/").status_code)  # => 403
c.get("/form/")  # obtiene la cookie csrftoken
print(c.post("/protegida/", HTTP_X_CSRFTOKEN=c.cookies["csrftoken"].value).status_code)  # => 200
```

`csrf_exempt` solo pone `csrf_exempt = True` en la función, y `process_view` lo lee y se retira. Es legítimo en un *webhook* que llega de otro servidor y se autentica con una firma, no con la cookie. Para la vista protegida, el cliente necesita primero la cookie (cualquier respuesta que llame a `get_token`) y luego manda su valor en `X-CSRFToken`, como haría un *frontend* que la lee con JavaScript.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas un PR generado por IA con este buscador: <code>Producto.objects.raw(f"SELECT * FROM tienda_producto WHERE nombre LIKE '%{q}%' ORDER BY {orden}")</code>. ¿Qué problemas tiene y cómo lo reescribirías?</summary>

Dos inyecciones: `q` va dentro del texto (`"' OR 1=1 --"` devuelve toda la tabla, y con `UNION SELECT` se leen otras), y `orden` también, sin que un parámetro pueda arreglarlo, porque una columna no puede ser `%s`. Además, olvida la condición `oculto = 0` y devuelve productos ocultos: al dejar el ORM pierdes también los filtros que el resto del código aplica siempre.

```python
ORDENES = {"nombre", "-nombre"}

def buscar(q, orden):
    if orden not in ORDENES:
        orden = "nombre"
    visibles = Producto.objects.filter(oculto=False)
    return [p.nombre for p in visibles.filter(nombre__icontains=q).order_by(orden)]

print(buscar("", "-nombre"))  # => ['Lápiz', 'Cuaderno']
print(buscar("' OR 1=1 --", "nombre; DROP TABLE x"))  # => []
```

El ORM parametriza `q` y la lista blanca decide la columna. Si de verdad necesitas SQL crudo: `raw("… WHERE nombre LIKE %s ORDER BY " + columna_validada, [f"%{q}%"])`, con el comodín dentro del **valor** del parámetro y la columna sacada solo de la lista blanca.
</details>
