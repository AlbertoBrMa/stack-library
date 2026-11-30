# URLs

En el capítulo 3 dejaste la petición justo antes de llegar a la vista: el *handler* había montado el `HttpRequest`, la había pasado por la cadena de middleware y llamaba a `resolve_request`. Ahí Django tiene que contestar una pregunta concreta: dada la cadena `/pedidos/42/`, ¿qué función se ejecuta y con qué argumentos? Y la pregunta simétrica, que aparece en cada plantilla y cada redirección: dado el nombre `pedido` y el valor `42`, ¿cuál es la URL?

Django responde a las dos con la misma estructura de datos, un árbol de `URLResolver` y `URLPattern` construido a partir de tu `urls.py`. Vas a ver cómo se convierte `path("pedidos/<int:pk>/", …)` en una expresión regular, cómo se recorre el árbol, por qué `reverse()` construye un índice aparte (y qué pasa si dos rutas comparten nombre), para qué sirven los *namespaces* y qué se cachea. Buena parte te sonará al registro de rutas de Starlette (capítulo 7 de *FastAPI por dentro*); las diferencias están en los detalles.

## La configuración de los ejemplos

Todos los ejemplos del capítulo forman un único script que configura Django sin proyecto en disco, con `ROOT_URLCONF` apuntando al propio script (el capítulo 2 explica cada línea):

```python
import datetime
import django
from django.conf import settings

settings.configure(
    DEBUG=True,
    SECRET_KEY="solo-para-ejemplos",
    ALLOWED_HOSTS=["testserver"],
    INSTALLED_APPS=["django.contrib.contenttypes", "django.contrib.auth"],
    DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}},
    ROOT_URLCONF=__name__,          # las urlpatterns se definen en este mismo script
    MIDDLEWARE=["django.middleware.common.CommonMiddleware"],
)
django.setup()

from django.http import HttpResponse, JsonResponse
from django.test import Client
from django.urls import (
    clear_url_caches, get_resolver, include, path,
    register_converter, resolve, reverse, reverse_lazy,
)
```

La vista de los ejemplos devuelve en JSON lo que ha recibido, con el tipo de cada valor:

```python
def eco(request, **kwargs):
    return JsonResponse({k: f"{type(v).__name__}:{v}" for k, v in kwargs.items()})

productos = [
    path("", eco, name="lista"),
    path("<int:pk>/", eco, name="detalle"),
]

urlpatterns = [
    path("pedidos/<int:pk>/", eco, name="pedido"),
    path("tienda/", include((productos, "tienda"), namespace="tienda")),
    path("v2/tienda/", include((productos, "tienda"), namespace="tienda-v2")),
]
```

## `path()` por dentro: de la ruta a una expresión regular

`path()` es una función pequeña de `django/urls/conf.py`. En realidad es `partial(_path, Pattern=RoutePattern)`, y `re_path` es la misma función con `Pattern=RegexPattern`. `_path` mira el segundo argumento:

- si es una lista o tupla (lo que devuelve `include()`), crea un **`URLResolver`**, un nodo interno del árbol;
- si es invocable, crea un **`URLPattern`**, una hoja que apunta a una vista;
- si es una *instancia* de `View`, lanza un `TypeError` que te pide `.as_view()` (capítulo 5).

El trabajo interesante lo hace `RoutePattern`, que en su `__init__` llama a `_route_to_regex` (en `django/urls/resolvers.py`, detalle interno). Esa función sustituye cada `<conversor:nombre>` por un grupo con nombre con la expresión regular del conversor y escapa el texto fijo:

```python
from django.urls.resolvers import _route_to_regex

print(_route_to_regex("pedidos/<int:pk>/", True)[0])  # => ^pedidos/(?P<pk>[0-9]+)/\Z
print(_route_to_regex("tienda/", False)[0])  # => ^tienda/
```

Dos detalles de la salida:

- **Las rutas finales acaban en `\Z`** y las de un `include` no. El segundo argumento es `is_endpoint`: una hoja tiene que consumir toda la ruta; un prefijo solo tiene que coincidir con el principio, y lo que sobra se le pasa a los hijos.
- **No hay `/` inicial.** El resolutor raíz consume la primera barra (enseguida lo ves), así que tus rutas nunca deben empezar por `/`. Si lo haces, `manage.py check` te avisa con `urls.W002`.

Los conversores incluidos están en `django/urls/converters.py`: `str` (`[^/]+`, el de por defecto), `int` (`[0-9]+`, sin signo: `/pedidos/-1/` da 404), `slug`, `uuid` (solo en minúsculas) y `path` (`.+`, que incluye `/`). Cuando llega una petición, `RoutePattern.match()` busca con la expresión compilada y después llama a `to_python` de cada conversor. Si la ruta **no tiene conversores**, ni siquiera usa la expresión regular: compara cadenas con `==` (hojas) o con `startswith` (prefijos).

```python
cliente = Client()
print(cliente.get("/pedidos/42/").json())  # => {'pk': 'int:42'}
print(cliente.get("/pedidos/abc/").status_code)  # => 404
```

La vista recibe un `int`, no la cadena `"42"`. En FastAPI, la ruta captura una cadena y la valida Pydantic después, así que `/pedidos/abc` da un **422** que explica el error. En Django la conversión forma parte de la *búsqueda*: si `abc` no encaja con `[0-9]+`, esa ruta no existe y el resultado es un **404**.

## Conversores propios

Un conversor es cualquier objeto con `regex`, `to_python` y `to_url`. Este acepta fechas ISO y entrega a la vista un `datetime.date`:

```python
class FechaConverter:
    regex = r"[0-9]{4}-[0-9]{2}-[0-9]{2}"

    def to_python(self, value):
        return datetime.date.fromisoformat(value)   # ValueError si la fecha no existe

    def to_url(self, value):
        return value.isoformat()

register_converter(FechaConverter, "fecha")
```

`register_converter` instancia la clase, la guarda en `REGISTERED_CONVERTERS` y vacía las cachés de `get_converters()` y de `_route_to_regex` (que lleva `functools.lru_cache`). Como `RoutePattern` traduce la ruta al construirse, **el registro tiene que ocurrir antes de crear las rutas que lo usan**, normalmente al principio del propio `urls.py`; si no, salta `ImproperlyConfigured` con "uses invalid converter".

El contrato tiene una sutileza que cambia el comportamiento: si `to_python` lanza `ValueError`, `RoutePattern.match()` devuelve `None`. No es un error: **ese patrón no coincide y Django sigue probando los siguientes**. Fíjate en lo que pasa con una fecha bien formada pero inexistente:

```python
def vista_texto(request, texto):
    return HttpResponse(f"texto:{texto}")

urlpatterns += [
    path("dia/<fecha:dia>/", eco, name="dia"),
    path("dia/<str:texto>/", vista_texto, name="dia-texto"),
]
clear_url_caches()

print(cliente.get("/dia/2026-11-29/").json())  # => {'dia': 'date:2026-11-29'}
print(cliente.get("/dia/2026-02-30/").content)  # => b'texto:2026-02-30'
```

El 30 de febrero pasa la expresión regular, `fromisoformat` lo rechaza, y la petición acaba en la segunda ruta. Esto se puede usar a propósito (rutas alternativas según el formato) y es también un bug clásico: si tu conversor lanza `ValueError` por un error tuyo, no lo verás nunca; verás un 404 o, peor, otra vista respondiendo. Cualquier otra excepción sí se propaga.

En el otro sentido, `to_url` puede lanzar `ValueError` para decir "este valor no sirve para esta ruta", y `reverse()` probará la siguiente posibilidad.

## El árbol: `URLResolver`, `URLPattern` e `include`

`get_resolver()` devuelve la raíz del árbol, que Django construye así (en `_get_cached_resolver`):

```py
URLResolver(RegexPattern(r"^/"), urlconf)
```

Es decir, un resolutor cuyo patrón es la barra inicial y cuyo `urlconf_name` es el valor de `ROOT_URLCONF` (una cadena con la ruta del módulo; aquí, `"__main__"`). Ese módulo **no se importa al crear el resolutor**: `urlconf_module` y `url_patterns` son `cached_property`, así que el `import` ocurre la primera vez que alguien resuelve o invierte una URL (o cuando `manage.py check` revisa las rutas).

`include()` hace muy poco: si le pasas una cadena, importa el módulo; lee su `urlpatterns` y su `app_name`, y devuelve una tupla `(módulo_o_lista, app_name, namespace)`. Es `path()` quien, al ver la tupla, crea el `URLResolver` hijo.

`URLResolver.resolve(path)` es un recorrido en profundidad muy directo:

1. Aplica su propio patrón; si no coincide, lanza `Resolver404`.
2. Con **el resto de la ruta**, prueba cada hijo **en orden**.
3. El primer hijo que coincide gana: fusiona los argumentos capturados en cada nivel y devuelve un `ResolverMatch`.
4. Si ninguno coincide, lanza `Resolver404` con la lista de lo que probó.

El resultado es un `ResolverMatch`, que es todo lo que Django sabe sobre la coincidencia:

```python
m = resolve("/tienda/7/")
print(m.func is eco, m.kwargs)  # => True {'pk': 7}
print(m.url_name, m.view_name)  # => detalle tienda:detalle
print(m.route)  # => tienda/<int:pk>/
print(m.namespaces, m.app_names)  # => ['tienda'] ['tienda']
print(len(m.tried))  # => 3
```

`route` es la plantilla de la ruta, unida a lo largo de todos los niveles. Es el valor ideal para métricas: agrupar por `request.resolver_match.route` da una serie por *endpoint*; agrupar por `request.path`, una por cada id.

`tried` guarda los caminos que Django probó, incluido el que coincidió. Que haya **tres** revela algo que conviene tener claro: la resolución es **lineal**. Django probó `pedidos/<int:pk>/`, después entró en `tienda/` y probó `""` antes de dar con `<int:pk>/`. No hay un árbol de prefijos ni un índice: es una lista de expresiones regulares recorrida de arriba abajo, igual que en Starlette.

Consecuencias prácticas:

- **El orden importa.** Si pones `path("<str:slug>/", …)` antes que `path("nuevo/", …)`, la segunda no se alcanza nunca: `"nuevo"` es un `str` válido. Las rutas específicas van primero.
- **Los `include` podan.** Si el prefijo `tienda/` no coincide, Django no mira ninguno de sus hijos. Aun así, el coste de resolver suele ser de microsegundos: casi nunca es tu cuello de botella.

Cuando nada coincide, el `Resolver404` lleva en `args[0]` un diccionario con `tried` y `path`. Es lo que pinta la página amarilla de 404 de `DEBUG=True` con la lista de patrones probados:

```python
from django.urls import Resolver404

try:
    resolve("/no-existe/")
except Resolver404 as e:
    print(sorted(e.args[0]))  # => ['path', 'tried']
```

## `resolve()` dentro de una petición

En el *handler*, la llamada vive en `BaseHandler.resolve_request` (en `django/core/handlers/base.py`):

```py
def resolve_request(self, request):
    if hasattr(request, "urlconf"):
        urlconf = request.urlconf
        set_urlconf(urlconf)
        resolver = get_resolver(urlconf)
    else:
        resolver = get_resolver()
    resolver_match = resolver.resolve(request.path_info)
    request.resolver_match = resolver_match
    return resolver_match
```

Tres cosas que salen de aquí:

- **Se resuelve `path_info`, no `path`.** Si tu aplicación se sirve bajo un prefijo (`SCRIPT_NAME`, por ejemplo `/api` detrás de un proxy), `path_info` es la parte que queda después del prefijo. `reverse()` lo vuelve a añadir con `get_script_prefix()`.
- **Un middleware puede cambiar el URLconf de una petición** asignando `request.urlconf`. Así se hacen, por ejemplo, URLs distintas por subdominio en una aplicación multiinquilino. `set_urlconf` lo guarda en un `asgiref.local.Local` (el capítulo 6 explica por qué no un `threading.local`), para que el `reverse()` de esa misma petición use ese URLconf; una señal `request_finished` lo restablece al terminar.
- **`request.resolver_match` queda disponible** para la vista y las plantillas. Pero la resolución ocurre *dentro* de la cadena de middleware, en `_get_response`: un middleware que mira la petición antes de llamar a `get_response` todavía no la ve. Para saber qué vista se va a ejecutar, usa `process_view`.

### `APPEND_SLASH`: la redirección que no pediste

`CommonMiddleware`, que está en casi todos los proyectos, añade un comportamiento que confunde a quien viene de FastAPI: si la ruta no termina en `/`, no se resuelve, y **con la barra sí se resolvería**, responde con un **301** hacia la versión con barra.

```python
r = cliente.get("/pedidos/42")
print(r.status_code, r["Location"])  # => 301 /pedidos/42/
```

`CommonMiddleware.should_redirect_with_slash` llama a `is_valid_path` dos veces: con la ruta original y con la barra añadida. El caso peligroso es un **POST** sin barra: la mayoría de clientes convierten el 301 en un GET y el cuerpo se pierde. Con `DEBUG=True`, Django lanza un `RuntimeError` que lo explica; con `DEBUG=False`, tu POST se pierde en silencio. En una API consumida por otros programas, decide una política de barras y mantenla, o desactiva `APPEND_SLASH`.

## `reverse()`: el camino de vuelta

Escribir URLs a mano es frágil: el día que cambias `pedidos/` por `ordenes/`, se rompen todos los enlaces. `reverse()` (y la etiqueta `{% url %}`, que la llama) construye la URL a partir del nombre:

```python
print(reverse("pedido", kwargs={"pk": 42}))  # => /pedidos/42/
print(reverse("dia", args=[datetime.date(2026, 11, 29)]))  # => /dia/2026-11-29/
print(reverse("pedido", kwargs={"pk": 7}, query={"vista": "corta"}))  # => /pedidos/7/?vista=corta
```

Los argumentos `query` y `fragment` llegaron en la 5.2.

Invertir no es resolver al revés. Recorrer el árbol buscando un nombre en cada llamada sería caro, así que el resolutor construye un índice la primera vez que se necesita: `_populate()` recorre todos los patrones (incluidos los de los `include`, recursivamente) y rellena tres diccionarios:

- `reverse_dict`: un `MultiValueDict` que asocia cada **nombre** y cada **función de vista** con sus posibles formas;
- `namespace_dict`: cada *namespace* con su prefijo y su sub-resolutor;
- `app_dict`: cada `app_name` con la lista de *namespaces* que lo usan.

Las formas salen de `django.utils.regex_helper.normalize`, que convierte la expresión regular en plantillas como `pedidos/%(pk)s/`. `reverse` rellena los huecos con `to_url` y **comprueba que la URL generada coincide con el patrón**. No puedes generar una URL que tu aplicación no aceptaría:

```python
from django.urls import NoReverseMatch

try:
    reverse("pedido", kwargs={"pk": "abc"})
except NoReverseMatch as e:
    print("1 pattern(s) tried" in str(e))  # => True
```

El índice se calcula por idioma (por las rutas traducidas) y de forma perezosa:

```python
clear_url_caches()
raiz = get_resolver()
print(raiz._populated)  # => False
reverse("pedido", kwargs={"pk": 1})
print(raiz._populated)  # => True
print(get_resolver() is raiz)  # => True
```

### Nombres repetidos: resolver y revertir no coinciden

Aquí hay una asimetría que no avisa. `resolve()` recorre los patrones de arriba abajo y se queda con el **primero** que coincide. Pero `_populate()` los recorre con `reversed(self.url_patterns)` y los añade a la lista en ese orden, así que `reverse()` prueba primero el **último** patrón con ese nombre:

```python
urlpatterns += [
    path("contacto/", eco, name="contacto"),
    path("ayuda/contacto/", eco, name="contacto"),   # nombre repetido, por error
]
clear_url_caches()

print(reverse("contacto"))  # => /ayuda/contacto/
```

Ninguna comprobación del sistema detecta nombres repetidos (sí detecta *namespaces* repetidos, con `urls.W005`). En código generado que copia un bloque de rutas y olvida cambiar el `name`, esto produce enlaces a la página equivocada. Un test de diez líneas lo evita (lo tienes en los ejercicios).

### `reverse_lazy` y los imports circulares

`reverse()` necesita el URLconf ya importado. Si la llamas en un atributo de clase, como `success_url = reverse("lista")` en una vista genérica, se ejecuta *al importar* `views.py`, que suele ocurrir *mientras se importa* `urls.py`: import circular, o un `ImproperlyConfigured` que dice que el URLconf "no parece tener patrones".

`reverse_lazy` es `lazy(reverse, str)`: devuelve un *proxy* que no calcula nada hasta que alguien lo convierte en cadena.

```python
destino = reverse_lazy("pedido", kwargs={"pk": 5})
print(type(destino).__name__)  # => __proxy__
print(str(destino))  # => /pedidos/5/
```

Regla práctica: dentro de funciones, `reverse`; en código que se ejecuta al importar, `reverse_lazy`.

## *Namespaces*: `app_name` y `namespace`

Los nombres de las rutas son globales. Si dos apps definen una ruta llamada `detalle`, una pisa a la otra. Los *namespaces* las separan, y hay **dos tipos** que conviene no mezclar:

- El **namespace de aplicación** (`app_name`) identifica a la app que escribió las rutas. Se declara en el `urls.py` de la app (`app_name = "tienda"`) o con una tupla `(patrones, "tienda")` como en el ejemplo.
- El **namespace de instancia** (`namespace=` en `include`) identifica *una instalación concreta* de esa app. Por defecto es igual que `app_name`.

La distinción existe porque puedes montar la misma app dos veces. En el ejemplo, la tienda está en `/tienda/` y en `/v2/tienda/`, con el mismo `app_name` y dos instancias:

```python
print(reverse("tienda:detalle", kwargs={"pk": 3}))  # => /tienda/3/
print(reverse("tienda-v2:detalle", kwargs={"pk": 3}))  # => /v2/tienda/3/
print(reverse("tienda:detalle", kwargs={"pk": 3}, current_app="tienda-v2"))  # => /v2/tienda/3/
```

Cuando escribes `tienda:detalle`, `reverse` (en `django/urls/base.py`) busca primero `tienda` en `app_dict`. Si es un nombre de aplicación, elige la instancia así:

1. la que indica `current_app`, si es una de las instancias de esa app;
2. si no, la instancia cuyo nombre coincide con el de la app (la "instancia por defecto"; aquí, `tienda`);
3. si no hay ninguna así, la primera que se registró.

Después busca la instancia en `namespace_dict`, acumula su prefijo (`v2/tienda/`) e invierte el nombre dentro de ella.

`current_app` permite que el código de una app enlace a *su propia instancia* sin saber dónde la montaron. Las plantillas lo hacen solas: `{% url %}` usa `request.current_app` si existe y, si no, `request.resolver_match.namespace`. Así, una página servida bajo `/v2/tienda/` genera enlaces a `/v2/tienda/…` con el mismo código. En una vista o un *serializer* tienes que pasarlo tú: `reverse("tienda:detalle", kwargs=…, current_app=request.resolver_match.namespace)`. El admin de Django (capítulo 17) es el gran usuario de este mecanismo: todas sus rutas viven bajo el `app_name` `admin`, y cada `AdminSite` es una instancia.

Si pasas `namespace=` sin `app_name`, `include` lanza `ImproperlyConfigured`: una instancia sin app no tendría a quién pertenecer.

## Las cachés y cuándo se invalidan

Resumiendo lo que se cachea y dónde (todo en `django/urls/`, detalle interno salvo `clear_url_caches`, que es pública):

| Qué | Dónde | Clave |
|---|---|---|
| El resolutor raíz | `_get_cached_resolver`, con `functools.cache` | el valor de `urlconf` |
| La lista de patrones | `URLResolver.url_patterns`, `cached_property` | por resolutor |
| `reverse_dict`, `namespace_dict`, `app_dict` | atributos del resolutor | por idioma |
| Los resolutores por *namespace* | `get_ns_resolver`, con `functools.cache` | prefijo y conversores |

En producción nada de esto se invalida: tus URLs no cambian mientras el proceso vive, así que todo se construye la primera vez y se comparte entre peticiones e hilos.

Hay dos situaciones en las que sí importa:

- **Tests que cambian `ROOT_URLCONF`.** `override_settings(ROOT_URLCONF=…)` dispara la señal `setting_changed`, y un receptor de `django/test/signals.py` llama a `clear_url_caches()` y a `set_urlconf(None)`. No tienes que hacer nada.
- **Modificar `urlpatterns` en caliente**, como hacen los ejemplos de este capítulo. La lista es la misma, pero `reverse_dict` ya está calculado y no ve las rutas nuevas. Hay que llamar a `clear_url_caches()`. Algunos *plugins* que registran rutas dinámicamente necesitan hacer lo mismo, y es una fuente habitual de "en local funciona, en producción no" (cada *worker* tiene sus propias cachés).

Como la clave del resolutor raíz es el *valor* de `urlconf`, en un proyecto multiinquilino conviene asignar a `request.urlconf` siempre la misma cadena por inquilino (por ejemplo, `"tenants.urls_premium"`): así cada URLconf se resuelve y se indexa una sola vez por proceso.

## Resumen

- `path()` crea un `URLPattern` (hoja) o un `URLResolver` (nodo con `include`). `RoutePattern` traduce la ruta a una expresión regular; las hojas acaban en `\Z`.
- Un `ValueError` en `to_python` hace que **ese patrón no coincida** y la búsqueda continúe. Un parámetro con formato incorrecto da 404, no 422 como en FastAPI.
- La resolución es un recorrido lineal y en profundidad: el primer patrón que coincide gana, el orden importa y los `include` podan subárboles. `ResolverMatch.route` es la clave adecuada para métricas.
- El *handler* resuelve `request.path_info` dentro de la cadena de middleware. `APPEND_SLASH` responde con 301 y, con POST, puede perder el cuerpo.
- `reverse()` usa un índice perezoso (`reverse_dict`), pasa los valores por `to_url` y verifica la URL contra el patrón. Con nombres repetidos gana el **último** patrón.
- `reverse_lazy` aplaza el cálculo para el código que se ejecuta al importar.
- `app_name` identifica la app; `namespace`, la instancia. `current_app` y `request.resolver_match.namespace` eligen instancia.
- Todo se cachea por proceso; `clear_url_caches()` lo invalida y `override_settings(ROOT_URLCONF=…)` lo hace por ti.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Con estas rutas, ¿qué vista atiende <code>/libros/nuevo/</code> y qué devuelve <code>reverse("libro")</code>?</summary>

```py
urlpatterns = [
    path("libros/<slug:slug>/", detalle, name="libro"),
    path("libros/nuevo/", crear, name="libro-nuevo"),
    path("libros/<int:pk>/", detalle_por_id, name="libro"),
]
```

Solución: `/libros/nuevo/` la atiende `detalle`, con `slug="nuevo"`. La resolución es lineal y `nuevo` cumple `[-a-zA-Z0-9_]+`, así que el primer patrón coincide y `crear` no se alcanza nunca. Hay que mover `libros/nuevo/` por encima.

`reverse("libro")` sin argumentos lanza `NoReverseMatch`: los dos patrones con ese nombre necesitan uno. Con argumento es peor: `reverse("libro", args=[5])` prueba primero el último patrón (`_populate()` recorre al revés) y devuelve `/libros/5/`; `reverse("libro", args=["django"])` no pasa la verificación con `[0-9]+`, salta al siguiente y devuelve `/libros/django/`. El resultado depende del tipo del argumento. Dales nombres distintos.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un conversor <code>lista</code> que acepte <code>/etiquetas/python,django,orm/</code> y entregue una lista</summary>

```python
class ListaConverter:
    regex = r"[a-z0-9-]+(?:,[a-z0-9-]+)*"

    def to_python(self, value):
        return value.split(",")

    def to_url(self, value):
        if not value:
            raise ValueError("la lista no puede estar vacía")
        return ",".join(value)

register_converter(ListaConverter, "lista")

def etiquetas(request, nombres):
    return JsonResponse({"n": len(nombres), "primera": nombres[0]})

urlpatterns += [path("etiquetas/<lista:nombres>/", etiquetas, name="etiquetas")]
clear_url_caches()

print(cliente.get("/etiquetas/python,django,orm/").json())  # => {'n': 3, 'primera': 'python'}
print(reverse("etiquetas", args=[["a", "b"]]))  # => /etiquetas/a,b/
```

Detalles:

- La expresión usa un grupo **sin captura**, `(?:…)`. Un grupo con captura también funcionaría (en mis pruebas con la 6.1, resolver e invertir dan lo mismo), pero no aporta nada: `RoutePattern.match()` solo lee los grupos con nombre (`groupdict()`), así que el grupo extra es ruido que alguien tendrá que entender al leer la expresión.
- `to_url` lanza `ValueError` con la lista vacía. Así `reverse` descarta esta ruta en lugar de generar `/etiquetas//`, que de todos modos fallaría la verificación final.
- El registro va antes de definir la ruta, porque `RoutePattern` compila la expresión al construirse.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: un test que detecte nombres de URL repetidos en todo el proyecto</summary>

Tienes un proyecto con veinte apps, y una revisión de código generado por IA te deja la duda de si alguien ha copiado rutas sin cambiar el `name`. Recorre el árbol de resolutores y cuenta los nombres completos (con *namespace*):

```python
from collections import Counter
from django.urls.resolvers import URLPattern, URLResolver

def nombres(patrones, prefijo=""):
    for p in patrones:
        if isinstance(p, URLResolver):
            ns = f"{prefijo}{p.namespace}:" if p.namespace else prefijo
            yield from nombres(p.url_patterns, ns)
        elif isinstance(p, URLPattern) and p.name:
            yield prefijo + p.name

repetidos = [n for n, c in Counter(nombres(get_resolver().url_patterns)).items() if c > 1]
print(sorted(repetidos))  # => ['contacto']
```

En un proyecto real, esto va en un test con `assert not repetidos`. `tienda:detalle` y `tienda-v2:detalle` no cuentan como repetidos: son dos instancias de la misma app, justo lo que los *namespaces* permiten. Es más fiable que buscar `name=` con `grep`, porque encuentra también las rutas registradas desde código, como las de un *router* de DRF (capítulo 20).
</details>
