# Vistas

Para Django, una vista es cualquier invocable que recibe un `HttpRequest` (y los argumentos capturados por la URL) y devuelve un `HttpResponse`. Ese contrato tan pequeño es todo lo que el *handler* sabe de tu código. Sobre él, Django construye dos mundos que conviven en casi todos los proyectos: las vistas como funciones, explícitas y fáciles de leer, y las vistas basadas en clases, que reparten el trabajo en métodos pequeños que se sobrescriben y se combinan con *mixins*. Las segundas son potentes y, a la vez, la parte de Django que más gente usa sin entender: cuando una `UpdateView` hace algo inesperado, la respuesta está en una cadena de cinco clases y en el MRO.

Vas a ver qué hace Django con lo que devuelve tu vista, qué fabrica `as_view()`, cómo recorren `setup` y `dispatch` la petición, cómo se montan `ListView` y `DetailView` con *mixins* y cómo se decoran las clases. La diferencia de fondo con FastAPI: allí el *endpoint* declara lo que necesita y se lo inyectan (capítulo 12 de *FastAPI por dentro*); aquí la vista recibe la petición entera, busca lo que necesita y reutiliza por herencia.

## La configuración de los ejemplos

Este capítulo necesita una app con un modelo y dos plantillas, que viven en memoria gracias al cargador `locmem`:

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

PLANTILLAS = {
    "tienda/producto_list.html":
        "{% for p in producto_list %}{{ p.nombre }};{% endfor %} pág. {{ page_obj.number }}/{{ paginator.num_pages }}",
    "tienda/producto_detail.html": "{{ producto.nombre }}: {{ object.precio }} €",
}

settings.configure(
    DEBUG=True,
    SECRET_KEY="solo-para-ejemplos",
    ALLOWED_HOSTS=["testserver"],
    INSTALLED_APPS=["django.contrib.contenttypes", "django.contrib.auth", "tienda.apps.TiendaConfig"],
    DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}},
    ROOT_URLCONF=__name__,
    MIDDLEWARE=[],
    TEMPLATES=[{
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "OPTIONS": {"loaders": [("django.template.loaders.locmem.Loader", PLANTILLAS)]},
    }],
)
django.setup()
```

El modelo (el capítulo 7 cuenta qué pasa por dentro al declararlo) y unos datos:

```python
from django.db import connection, models

class Producto(models.Model):
    nombre = models.CharField(max_length=50)
    slug = models.SlugField(unique=True)
    precio = models.IntegerField()

    class Meta:
        app_label = "tienda"
        ordering = ["nombre"]

with connection.schema_editor() as editor:
    editor.create_model(Producto)

for nombre, slug, precio in [("ratón", "raton", 20), ("teclado", "teclado", 45), ("monitor", "monitor", 180)]:
    Producto.objects.create(nombre=nombre, slug=slug, precio=precio)

from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404
from django.test import Client, RequestFactory
from django.urls import clear_url_caches, path

urlpatterns = []
cliente = Client()
```

## La vista como función: el contrato

Una vista funcional es la forma más directa de cumplir el contrato:

```python
def detalle_json(request, slug):
    producto = get_object_or_404(Producto, slug=slug)
    return JsonResponse({"nombre": producto.nombre, "precio": producto.precio})

urlpatterns += [path("api/productos/<slug:slug>/", detalle_json)]

print(cliente.get("/api/productos/teclado/").json())  # => {'nombre': 'teclado', 'precio': 45}
print(cliente.get("/api/productos/sofa/").status_code)  # => 404
```

Fíjate en lo que **no** hace Django por ti, comparado con FastAPI:

- **No serializa lo que devuelves.** En FastAPI devuelves un `dict` y el *framework* lo convierte en JSON (capítulo 11 de *FastAPI por dentro*). Aquí construyes la respuesta: `JsonResponse` hace `json.dumps` con `DjangoJSONEncoder` (que sabe de fechas, `Decimal` y `UUID`) y pone el `Content-Type`.
- **No valida la entrada.** `slug` llega convertido por la URL (capítulo 4), pero la *query*, el cuerpo y las cabeceras los lees de `request.GET`, `request.POST` o `request.body` (capítulo 3) y los validas con un formulario (capítulo 16), un *serializer* (capítulo 20) o un *schema* de Ninja (capítulo 21).
- **No inyecta nada.** No hay `Depends`. Lo que la vista necesita lo busca ella: el usuario en `request.user`, la sesión en `request.session`, la base de datos a través de los modelos.

Lo que sí hace el *handler*, después de llamar a tu vista, es comprobar el resultado con `BaseHandler.check_response`. Si devuelves `None`, que es lo que pasa cuando olvidas el `return` en una rama, lanza un `ValueError` con un mensaje que nombra la vista:

```python
def olvidadiza(request):
    if request.GET.get("formato") == "json":
        return JsonResponse({})
    HttpResponse("sin return")          # falta el return

urlpatterns += [path("olvido/", olvidadiza)]
clear_url_caches()

try:
    cliente.get("/olvido/")
except ValueError as e:
    print("didn't return an HttpResponse object" in str(e))  # => True
```

`check_response` también detecta que devuelvas una corrutina sin esperar, por ejemplo `return otra_vista_async(request)` sin `await`.

¿Y el 404 de antes? `get_object_or_404` convierte `DoesNotExist` en `Http404`. La excepción sube hasta el envoltorio `convert_exception_to_response` (capítulo 3), y `response_for_exception` la traduce: con `DEBUG=True`, la página técnica de 404; con `DEBUG=False`, la vista `handler404` de tu URLconf. Lo mismo ocurre con `PermissionDenied` (403), `BadRequest` y `SuspiciousOperation` (400). Es el equivalente de `HTTPException` en FastAPI: lanzas, y el *framework* lo convierte en respuesta.

## Vistas basadas en clases: qué fabrica `as_view()`

Una clase no es una vista: el *handler* necesita un invocable con la firma `(request, *args, **kwargs)`. `View.as_view()` (en `django/views/generic/base.py`) fabrica ese invocable. Simplificado, es esto:

```py
@classonlymethod
def as_view(cls, **initkwargs):
    for key in initkwargs:                       # validación al arrancar
        if key in cls.http_method_names: raise TypeError(...)
        if not hasattr(cls, key): raise TypeError(...)

    def view(request, *args, **kwargs):          # se ejecuta en cada petición
        self = cls(**initkwargs)                 # una instancia NUEVA por petición
        self.setup(request, *args, **kwargs)
        return self.dispatch(request, *args, **kwargs)

    view.view_class = cls
    view.view_initkwargs = initkwargs
    view.__dict__.update(cls.dispatch.__dict__)  # copia atributos como csrf_exempt
    if cls.view_is_async:
        markcoroutinefunction(view)
    return view
```

Cada pieza responde a un problema concreto:

- **Una instancia por petición.** Las vistas guardan estado en `self` (`self.request`, `self.kwargs`, `self.object`). Con una instancia compartida, dos peticiones concurrentes se pisarían ese estado.
- **Los `initkwargs` se validan al importar el URLconf**: solo se aceptan atributos que ya existan en la clase, para que una errata no pase desapercibida.
- **`view_class`** deja que otras herramientas (el resolutor, DRF, los depuradores) sepan de qué clase salió la función.
- **`classonlymethod`** es un descriptor (capítulo 12 de *Python por dentro*) que lanza `AttributeError` si lo llamas desde una instancia.

```python
from django.views.generic import DetailView, ListView, View

class Detalle(DetailView):
    model = Producto

vista = Detalle.as_view()
print(vista.view_class is Detalle, vista.__name__)  # => True view

try:
    Detalle.as_view(modelo=Producto)            # errata: el atributo es "model"
except TypeError as e:
    print("invalid keyword 'modelo'" in str(e))  # => True
```

El nombre sigue siendo `view` a propósito: para identificar la vista se mira `view_class`.

### La instancia es nueva; la clase, no

La instancia por petición protege lo que guardas en `self` durante `dispatch`. No protege los **atributos de clase**, que son compartidos por todas las peticiones del proceso. Este bug aparece de vez en cuando en código real y en código generado:

```python
class Contador(View):
    vistos = []                     # atributo de CLASE: una sola lista por proceso

    def get(self, request):
        self.vistos.append(request.path)   # muta la lista compartida
        return HttpResponse(str(len(self.vistos)))

urlpatterns += [path("contador/", Contador.as_view())]
clear_url_caches()

print(cliente.get("/contador/").content, cliente.get("/contador/").content)  # => b'1' b'2'
```

`self.vistos` no encuentra el atributo en la instancia, lo busca en la clase y muta la lista de todos. En un servidor con hilos, además, es una condición de carrera. Lo mismo vale para `queryset`: Django lo protege llamando a `self.queryset.all()` en `get_queryset()`, que clona el QuerySet en cada petición (capítulo 8); si sobrescribes `get_queryset` y devuelves `self.queryset` tal cual, compartes su caché de resultados entre peticiones.

## `setup` y `dispatch`

`setup()` guarda `request`, `args` y `kwargs` en la instancia, y hace algo más: si la clase tiene `get` pero no `head`, asigna `self.head = self.get`. Por eso toda vista con `get` responde a `HEAD` sin que escribas nada (el servidor descarta el cuerpo).

Es el sitio para inicializar lo que necesiten todos los métodos HTTP. Si lo sobrescribes, llama a `super().setup(...)`: si no, `as_view` lanza un `AttributeError` porque falta `self.request`.

`dispatch()` es el enrutador interno. Pasa el método HTTP a minúsculas y lo busca en `http_method_names`:

```py
def dispatch(self, request, *args, **kwargs):
    method = request.method.lower()
    if method in self.http_method_names:
        handler = getattr(self, method, self.http_method_not_allowed)
    else:
        handler = self.http_method_not_allowed
    return handler(request, *args, **kwargs)
```

Si la clase no define el método, responde `http_method_not_allowed`, un 405 con la cabecera `Allow` calculada a partir de los métodos que sí existen. `View` define además `options()`, que devuelve esa misma lista:

```python
r = cliente.post("/contador/")
print(r.status_code, r["Allow"])  # => 405 GET, HEAD, OPTIONS
print(cliente.options("/contador/")["Allow"])  # => GET, HEAD, OPTIONS
```

`dispatch` es también **el punto de extensión para lo que afecta a todos los métodos**: comprobar permisos, abrir una transacción, medir tiempos. `LoginRequiredMixin` y `PermissionRequiredMixin` de `django.contrib.auth.mixins` hacen exactamente eso: sobrescriben `dispatch`, comprueban, y llaman a `super().dispatch()` o devuelven una redirección o un 403.

## Vistas genéricas: *mixins* y MRO

Las vistas genéricas resuelven el código repetido de las vistas CRUD: buscar un objeto o una lista, meterlo en el contexto y renderizar una plantilla. Django no las escribe como clases monolíticas, sino como una pila de *mixins*, cada uno con una responsabilidad. Lo ves en el MRO (el orden de resolución de métodos, capítulo 12 de *Python por dentro*):

```python
print([c.__name__ for c in DetailView.__mro__][1:-1])  # => ['SingleObjectTemplateResponseMixin', 'TemplateResponseMixin', 'BaseDetailView', 'SingleObjectMixin', 'ContextMixin', 'View']
print(len(ListView.__mro__))  # => 8
```

Cada clase aporta una pieza:

| Clase | Responsabilidad | Métodos clave |
|---|---|---|
| `View` | despachar por método HTTP | `setup`, `dispatch` |
| `ContextMixin` | construir el contexto | `get_context_data` |
| `SingleObjectMixin` | encontrar *un* objeto | `get_queryset`, `get_object`, `get_context_object_name` |
| `BaseDetailView` | el flujo del GET | `get` |
| `TemplateResponseMixin` | renderizar | `render_to_response`, `get_template_names` |
| `SingleObjectTemplateResponseMixin` | deducir la plantilla | `get_template_names` |

El flujo completo de un GET a una `DetailView` es este:

1. `as_view` → `setup` → `dispatch` → `BaseDetailView.get`.
2. `get` llama a `self.get_object()`, que llama a `self.get_queryset()`. Este devuelve `self.queryset.all()` o, si no hay, `self.model._default_manager.all()`.
3. `get_object` filtra por `pk` o por `slug` según los kwargs de la URL (`pk_url_kwarg` y `slug_url_kwarg`) y hace `queryset.get()`. Si no existe, lanza `Http404`.
4. `get` llama a `get_context_data(object=…)`. `SingleObjectMixin` añade `object` y el nombre del modelo en minúsculas (`producto`) y llama a `super()`, que llega a `ContextMixin` y añade `view`.
5. `render_to_response` crea un `TemplateResponse` con la plantilla que deduce `get_template_names`: `<app_label>/<model_name>_detail.html`, aquí `tienda/producto_detail.html`.

```python
urlpatterns += [path("productos/<slug:slug>/", Detalle.as_view())]
clear_url_caches()

print(cliente.get("/productos/teclado/").content.decode())  # => teclado: 45 €
print(cliente.get("/productos/sofa/").status_code)  # => 404
```

Las seis clases tienen sentido porque se recombinan. `ListView` comparte `View`, `ContextMixin` y `TemplateResponseMixin`, y cambia el *mixin* de un objeto por `MultipleObjectMixin`, que sabe paginar:

```python
class Lista(ListView):
    model = Producto
    paginate_by = 2

urlpatterns += [path("productos/", Lista.as_view())]
clear_url_caches()

print(cliente.get("/productos/").content.decode())  # => monitor;ratón; pág. 1/2
print(cliente.get("/productos/?page=2").content.decode())  # => teclado; pág. 2/2
print(cliente.get("/productos/?page=9").status_code)  # => 404
```

Una página que no existe da 404 (`paginate_queryset` traduce el `InvalidPage` del paginador en `Http404`). Y la plantilla recibe `producto_list`, `page_obj`, `paginator` e `is_paginated` sin que escribas nada.

### `TemplateResponse`: renderizar tarde

`render_to_response` no devuelve HTML, sino un `TemplateResponse`: una respuesta que guarda la plantilla y el contexto y **todavía no se ha renderizado**. Lo ves llamando a la vista directamente, sin pasar por el *handler*:

```python
fabrica = RequestFactory()
respuesta = Lista.as_view()(fabrica.get("/productos/"))
print(type(respuesta).__name__, respuesta.is_rendered)  # => TemplateResponse False
print(sorted(respuesta.context_data))  # => ['is_paginated', 'object_list', 'page_obj', 'paginator', 'producto_list', 'view']
```

El *handler* la renderiza después de la vista y de los middleware con `process_template_response` (capítulo 3), que aún pueden cambiar plantilla o contexto. En tus tests, con `RequestFactory` compruebas `context_data` sin parsear HTML.

### Sobrescribir los *hooks* sin romper la cadena

La forma de trabajar con las genéricas es sobrescribir el método más pequeño que resuelva tu problema y llamar a `super()`:

```python
class Baratos(ListView):
    model = Producto
    template_name = "tienda/producto_list.html"

    def get_queryset(self):
        maximo = int(self.request.GET.get("max", 50))
        return super().get_queryset().filter(precio__lte=maximo)

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["maximo"] = self.request.GET.get("max", 50)
        return contexto

respuesta = Baratos.as_view()(fabrica.get("/", {"max": "30"}))
print([p.nombre for p in respuesta.context_data["object_list"]])  # => ['ratón']
```

Las reglas que evitan los errores habituales:

- **Filtra en `get_queryset`, no en `get`.** Todas las demás piezas (paginación, `get_object` en las de detalle, edición y borrado) usan `get_queryset`. Si restringes ahí (por ejemplo, a los objetos del usuario actual), la restricción vale para todo. Si la pones en `get`, el `UpdateView` hermano sigue dejando editar objetos ajenos: un fallo de autorización clásico, también en código generado por IA.
- **Llama siempre a `super().get_context_data()`**. Si construyes el diccionario desde cero, pierdes lo que añaden los *mixins* de más arriba en el MRO y las plantillas dejan de recibir `page_obj` o `object`.
- **Pon tus *mixins* a la izquierda.** `class MiVista(LoginRequiredMixin, DetailView)`: el MRO es de izquierda a derecha, y tu `dispatch` tiene que ejecutarse antes que el de `View`.

## Decoradores de vista

Los decoradores de `django.views.decorators` (`require_http_methods`, `csrf_exempt`, `cache_page`, `never_cache`…) y de `django.contrib.auth.decorators` (`login_required`, `permission_required`) están escritos para **funciones** con la firma de una vista: el primer argumento es la petición. Casi todos comprueban si la vista es `async` (con `inspect.iscoroutinefunction`) y generan un envoltorio síncrono o asíncrono según el caso.

Algunos son middleware disfrazados: `csrf_protect` es `decorator_from_middleware(CsrfViewMiddleware)` y `cache_page` se construye igual sobre `CacheMiddleware`. `make_middleware_decorator` (en `django/utils/decorators.py`) instancia el middleware y llama a mano a sus `process_*` alrededor de la vista.

Con una clase tienes dos opciones. La primera es decorar el resultado de `as_view()` en el URLconf:

```py
path("panel/", login_required(Panel.as_view()))
```

La segunda, que mantiene la protección junto a la clase, es `method_decorator`, que adapta un decorador de funciones para usarlo sobre un método:

```python
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

@method_decorator(csrf_exempt, name="dispatch")
class Webhook(View):
    def post(self, request):
        return HttpResponse("recibido")

print(Webhook.as_view().csrf_exempt)  # => True
```

El problema que resuelve `method_decorator` es la firma: un decorador de vista espera `(request, ...)`, pero un método recibe `(self, request, ...)`. `_multi_decorate` crea un `_wrapper(self, *args, **kwargs)` que, **en cada llamada**, enlaza el método a `self` con `partial(method.__get__(self, type(self)))`, le aplica los decoradores y lo invoca. Así el decorador ve una función con la firma de una vista.

El `True` recorre un camino que explica por qué se decora `dispatch` y no `post`:

1. `csrf_exempt` marca su envoltorio con `csrf_exempt = True`.
2. `method_decorator` copia ese atributo al `_wrapper` que sustituye a `dispatch` (con `_update_method_wrapper`, que decora una función vacía para ver qué atributos añade el decorador).
3. `as_view()` copia `cls.dispatch.__dict__` a la función `view`.
4. `CsrfViewMiddleware.process_view` mira el atributo `csrf_exempt` **de la función que recibe del resolutor**, que es `view`.

Si decoras `post` en lugar de `dispatch`, el atributo se queda en `post`, la función `view` no lo tiene, y el middleware sigue exigiendo el token. Por eso la documentación pide decorar `dispatch` (con `name="dispatch"`) para todo lo que actúe a nivel de vista.

`method_decorator` también acepta una lista de decoradores, que se aplican de forma que **se ejecutan en el orden en que aparecen**: el primero de la lista es el más externo.

```python
@method_decorator([require_http_methods(["GET"]), csrf_exempt], name="dispatch")
class SoloLectura(View):
    def get(self, request):
        return HttpResponse("ok")

urlpatterns += [path("lectura/", SoloLectura.as_view())]
clear_url_caches()
print(cliente.post("/lectura/").status_code)  # => 405
```

Desde la 5.2, `method_decorator` también marca el envoltorio como corrutina si el método es `async`.

## Vistas `async` en clases

Una vista basada en clases es asíncrona si sus métodos HTTP son `async def`. `View.view_is_async` (una `classproperty`) recorre los manejadores definidos, excepto `options`, y exige que **todos** sean del mismo tipo:

```python
from django.core.exceptions import ImproperlyConfigured

class Mixta(View):
    def get(self, request):
        return HttpResponse("sync")

    async def post(self, request):
        return HttpResponse("async")

try:
    Mixta.as_view()
except ImproperlyConfigured as e:
    print(e)  # => Mixta HTTP handlers must either be all sync or all async.
```

El motivo: `as_view` decide **una vez** si marca `view` como corrutina, y el *handler* usa esa marca para ejecutarla en el bucle de eventos o mandarla a un hilo con `sync_to_async`. Una clase mitad y mitad no tendría respuesta. Por eso también `http_method_not_allowed` y `options` devuelven una corrutina en las vistas asíncronas. El capítulo 6 explica qué cuesta cada cruce entre los dos mundos.

## Funciones o clases: cómo elegir

No hay una respuesta oficial. Criterios que funcionan:

- **Vista con lógica propia** (un *webhook*, una exportación, algo que orquesta varias operaciones): función. Se lee de arriba abajo.
- **CRUD estándar sobre un modelo** con plantillas: genéricas.
- **Mismo comportamiento en muchas vistas** (permisos por objeto, auditoría): un *mixin* propio que sobrescriba `dispatch` o `get_queryset`, o un decorador si son funciones.
- **APIs**: DRF (capítulo 20) y Ninja (capítulo 21), que construyen sobre estas piezas (`APIView` hereda de `View`) y añaden serialización y validación.

Al revisar código, desconfía de las jerarquías de cuatro *mixins* propios sobre una genérica: si para entender el orden de ejecución necesitas dibujar el MRO, probablemente era una función.

## Resumen

- Una vista es un invocable `(request, *args, **kwargs) → HttpResponse`. Django no serializa, no valida y no inyecta: la vista busca lo que necesita en `request`.
- `check_response` rechaza `None` y corrutinas sin esperar; `Http404` y compañía se traducen en respuestas.
- `as_view()` valida los `initkwargs`, devuelve una función `view` que **crea una instancia por petición**, y copia `dispatch.__dict__` y la marca de corrutina.
- Los atributos de clase se comparten entre peticiones: no los mutes. `get_queryset` clona `queryset` con `.all()` por esa razón.
- `setup` guarda el estado y crea `head`; `dispatch` busca el método o responde 405. Lo transversal va en `dispatch`.
- Las genéricas son *mixins* combinados. Filtra en `get_queryset`, amplía el contexto con `super().get_context_data()` y pon tus *mixins* a la izquierda.
- `method_decorator(dec, name="dispatch")` adapta decoradores de función a métodos; decorar `dispatch` hace que atributos como `csrf_exempt` lleguen a la función `view`.
- Una clase es `async` si todos sus métodos HTTP lo son; mezclarlos lanza `ImproperlyConfigured`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Está exenta de CSRF esta vista? ¿Y qué problema tiene el atributo <code>ultimo</code>?</summary>

```py
class Formulario(View):
    ultimo = {}

    def dispatch(self, request, *args, **kwargs):
        self.ultimo[request.user.pk] = request.path
        return super().dispatch(request, *args, **kwargs)

    @method_decorator(csrf_exempt)
    def post(self, request):
        ...
```

Solución: **no está exenta**. `csrf_exempt` está aplicado a `post`, así que el atributo `csrf_exempt = True` queda en el método `post`. `as_view()` solo copia `dispatch.__dict__` a la función `view`, y `CsrfViewMiddleware.process_view` mira el atributo de esa función. Con el middleware activo, cualquier POST sin token recibe un 403. Para eximirla hay que decorar `dispatch`: `@method_decorator(csrf_exempt, name="dispatch")` sobre la clase.

`ultimo` es un diccionario **de clase**. `self.ultimo[...] = ...` no crea un atributo en la instancia: busca `ultimo` en la clase y muta el diccionario compartido por todas las peticiones del proceso. Crece sin límite (una fuga de memoria lenta) y, en un servidor con varios hilos, lo modifican peticiones concurrentes. La instancia por petición protege lo que *asignas* a `self`, no lo que *mutas* a través de él. Si de verdad necesitas estado compartido, va en la caché o en la base de datos, que además se comparten entre procesos.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un <i>mixin</i> <code>LimitePrecioMixin</code> que restrinja cualquier vista genérica a los objetos con precio menor o igual que un límite, y compruébalo con una <code>DetailView</code></summary>

En un proyecto real filtrarías por `propietario=self.request.user`; aquí usamos el precio para no montar autenticación. La clave es sobrescribir `get_queryset`, que comparten detalle, lista, edición y borrado:

```python
class LimitePrecioMixin:
    precio_maximo = 100

    def get_queryset(self):
        return super().get_queryset().filter(precio__lte=self.precio_maximo)

class DetalleLimitado(LimitePrecioMixin, DetailView):
    model = Producto

vista = DetalleLimitado.as_view()
print(vista(fabrica.get("/"), slug="teclado").status_code)  # => 200
try:
    vista(fabrica.get("/"), slug="monitor")
except Http404:
    print("404 para el monitor")  # => 404 para el monitor
```

Detalles:

- El *mixin* va **a la izquierda** de `DetailView`, para que su `get_queryset` esté antes en el MRO y su `super()` llegue a `SingleObjectMixin.get_queryset`.
- Un objeto fuera del límite da **404, no 403**. Es lo deseable cuando restringes por propietario: no confirmas que el objeto existe.
- Al llamar a la vista directamente con `RequestFactory`, el `Http404` sale como excepción, porque no hay *handler* que la convierta. Con `Client` verías el código 404.
- `precio_maximo` es un atributo de clase, pero inmutable: se puede ajustar con `as_view(precio_maximo=50)` sin riesgo.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: una vista generada por IA "funciona", pero el equipo de seguridad dice que cualquiera puede editar productos ajenos. Encuentra el fallo</summary>

```py
class EditarProducto(LoginRequiredMixin, UpdateView):
    model = Producto
    fields = ["nombre", "precio"]

    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        if self.object.propietario != request.user:
            raise PermissionDenied
        return super().get(request, *args, **kwargs)
```

Solución: la comprobación está en `get`, así que solo protege la *página* del formulario. El envío llega por `POST`, que `dispatch` manda a `BaseUpdateView.post`: obtiene el objeto con `get_object()` y procesa el formulario sin pasar por tu `get`. Un POST directo con `curl` edita cualquier producto. Hay que restringir donde se obtiene el objeto:

```py
class EditarProducto(LoginRequiredMixin, UpdateView):
    model = Producto
    fields = ["nombre", "precio"]

    def get_queryset(self):
        return super().get_queryset().filter(propietario=self.request.user)
```

Ahora `get_object()` no encuentra los productos ajenos ni en GET ni en POST y responde 404. Regla de revisión: en las genéricas, **una comprobación de acceso en `get` o en `post` por separado es sospechosa**; va en `get_queryset`, `get_object` o `dispatch`. `LoginRequiredMixin` solo comprueba que haya sesión, no que el objeto sea tuyo.
</details>
