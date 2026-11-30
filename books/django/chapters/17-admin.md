# El admin por dentro

Con FastAPI, un panel interno para que soporte vea pedidos o corrija un email es un proyecto aparte: endpoints, *frontend*, autenticación, permisos. Con Django son cinco líneas de `admin.py`. También es una fuente habitual de listados que tardan diez segundos y de fugas de datos entre clientes.

Nada de eso es magia. El admin es una app normal (`django.contrib.admin`) que, a partir del `_meta` de tus modelos (capítulo 7) y de una clase `ModelAdmin`, genera URLs (capítulo 4), vistas (capítulo 5) y formularios (capítulo 16). Vas a seguir ese camino con `sites.py` y `options.py` delante: registro, URLs, permisos, el listado y su N+1, y por qué `get_queryset` es el punto que más importa.

## La app de pruebas

El admin necesita más piezas que los capítulos anteriores: las apps `admin`, `sessions` y `messages`, su middleware y el motor de plantillas con sus procesadores de contexto. El *hasher* MD5 es solo para que los ejemplos vayan rápido (capítulo 18): no lo uses fuera de los tests.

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
    INSTALLED_APPS=[
        "django.contrib.admin", "django.contrib.contenttypes", "django.contrib.auth",
        "django.contrib.sessions", "django.contrib.messages", "tienda.apps.TiendaConfig",
    ],
    DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}},
    ROOT_URLCONF=__name__,
    MIDDLEWARE=[
        "django.contrib.sessions.middleware.SessionMiddleware",
        "django.contrib.auth.middleware.AuthenticationMiddleware",
        "django.contrib.messages.middleware.MessageMiddleware",
    ],
    TEMPLATES=[{
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "APP_DIRS": True,
        "OPTIONS": {"context_processors": [
            "django.template.context_processors.request",
            "django.contrib.auth.context_processors.auth",
            "django.contrib.messages.context_processors.messages",
        ]},
    }],
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
)
django.setup()

from django.core.management import call_command
call_command("migrate", run_syncdb=True, verbosity=0)  # tablas de auth, sessions, admin...
```

Y los modelos: libros con autor, el país del autor, reseñas y el usuario que edita cada libro.

```python
from django.contrib.auth.models import Permission, User
from django.contrib.contenttypes.models import ContentType
from django.db import connection, models

class Pais(models.Model):
    nombre = models.CharField(max_length=50)
    class Meta:
        app_label = "tienda"
    def __str__(self):
        return self.nombre

class Autor(models.Model):
    nombre = models.CharField(max_length=50)
    pais = models.ForeignKey(Pais, on_delete=models.PROTECT)
    class Meta:
        app_label = "tienda"
    def __str__(self):
        return self.nombre

class Libro(models.Model):
    titulo = models.CharField(max_length=100)
    autor = models.ForeignKey(Autor, on_delete=models.CASCADE)
    editor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    class Meta:
        app_label = "tienda"
    def __str__(self):
        return self.titulo

class Resena(models.Model):
    libro = models.ForeignKey(Libro, on_delete=models.CASCADE, related_name="resenas")
    nota = models.IntegerField()
    class Meta:
        app_label = "tienda"

with connection.schema_editor() as e:
    for modelo in (Pais, Autor, Libro, Resena):
        e.create_model(modelo)
```

## El registro: un diccionario en un objeto perezoso

Todo empieza en `admin.site`, que no es un `AdminSite`, sino un `DefaultAdminSite`: un `LazyObject` (el mismo truco que `settings`, capítulo 2) que crea el sitio de verdad la primera vez que lo usas, con la clase que diga `AdminConfig.default_site`. Así puedes sustituir el sitio por defecto sin tocar los `admin.py` de nadie.

Registrar un modelo es meter una **instancia** de `ModelAdmin` en un diccionario:

```python
from django.contrib import admin

print(type(admin.site).__name__)  # => DefaultAdminSite

@admin.register(Libro)
class LibroAdmin(admin.ModelAdmin):
    list_display = ["titulo", "autor", "pais_del_autor"]

    @admin.display(description="País")
    def pais_del_autor(self, obj):
        return obj.autor.pais.nombre

admin.site.register(Autor, list_display=["nombre", "pais"])

print(sorted(m.__name__ for m in admin.site._registry))  # => ['Autor', 'Group', 'Libro', 'User']
print(admin.site._registry[Libro].model is Libro)  # => True
autor_admin = admin.site._registry[Autor]
print(type(autor_admin).__name__, type(autor_admin).__bases__[0].__name__)  # => AutorAdmin ModelAdmin
```

`AdminSite.register` (en `django/contrib/admin/sites.py`) rechaza modelos abstractos, modelos con `CompositePrimaryKey` (el admin todavía no los admite en la 6.1) y modelos ya registrados (`AlreadyRegistered`). Si le pasas opciones sueltas, como en `Autor`, fabrica una subclase al vuelo con `type("AutorAdmin", (ModelAdmin,), opciones)`. Al final hace `self._registry[model] = admin_class(model, self)`: **una sola instancia por modelo y sitio, compartida por todas las peticiones**. Igual que con los campos de formulario del capítulo 16, guardar estado de la petición en `self` dentro de un `ModelAdmin` es un bug: lo verían las peticiones de otros usuarios.

`User` y `Group` aparecen porque `django.contrib.auth` tiene su propio `admin.py`, que importa `AdminConfig.ready()` al llamar a `autodiscover()`: importa el módulo `admin` de cada app instalada (capítulo 2). Por eso un error en un `admin.py` impide arrancar el proyecto. `SimpleAdminConfig` hace lo mismo sin `autodiscover`.

## De registro a URLs

En `urls.py` escribes `path("admin/", admin.site.urls)`. `urls` es una propiedad que devuelve la tupla `(self.get_urls(), "admin", self.name)`: lista de patrones, nombre de la app y nombre de la instancia, lo mismo que `include()` (capítulo 4). Por eso todas las URLs del admin viven en el *namespace* `admin`.

```python
from django.urls import path, resolve, reverse

urlpatterns = [path("admin/", admin.site.urls)]

print(admin.site.urls[1:])  # => ('admin', 'admin')
m = resolve("/admin/tienda/libro/7/change/")
print(m.view_name, m.func.__name__, m.kwargs)  # => admin:tienda_libro_change change_view {'object_id': '7'}
print(m.func.model_admin is admin.site._registry[Libro])  # => True
print(reverse("admin:tienda_libro_changelist"))  # => /admin/tienda/libro/
print(len(LibroAdmin(Libro, admin.site).get_urls()))  # => 6
```

`AdminSite.get_urls` monta las vistas del sitio (índice, *login*, *logout*…) y, por cada modelo, un `include(model_admin.urls)` bajo `<app_label>/<model_name>/`. Cada `ModelAdmin.get_urls` aporta seis patrones (listado, alta, historial, borrado, edición y una redirección antigua) con nombres `<app>_<modelo>_<acción>`.

Dos detalles que explican bugs reales:

- `get_urls` se ejecuta **cuando se evalúa `admin.site.urls`**, es decir, al importar tu `urls.py`. Un modelo registrado después (desde código que se importa tarde) no tiene URLs aunque esté en `_registry`. Si registras en `admin.py`, `autodiscover` garantiza el orden.
- Las vistas son métodos **ligados a la instancia** registrada (`m.func.model_admin`). Si haces `unregister` y `register` en caliente, las URLs viejas siguen apuntando al `ModelAdmin` viejo hasta que recargues el *resolver*. En este capítulo lo haremos con `clear_url_caches()`.

## Lo que comprueba cada vista

Cada vista pasa por `AdminSite.admin_view` antes de llegar a tu `ModelAdmin`. Ese decorador hace tres cosas:

1. Llama a `has_permission(request)`, que por defecto es `request.user.is_active and request.user.is_staff`. Si falla, redirige al *login* del admin con `?next=`.
2. Añade `never_cache` (salvo que la vista se marque como cacheable): ninguna página del admin debe quedarse en una caché compartida.
3. Añade `csrf_protect`, para que el admin esté protegido aunque quites `CsrfViewMiddleware` (capítulo 19).

Pasar ese filtro solo significa «puedes entrar al admin». Lo que ves dentro lo deciden los permisos por modelo: `has_view_permission`, `has_add_permission`, `has_change_permission` y `has_delete_permission`, que por defecto preguntan `request.user.has_perm("tienda.view_libro")` y compañía (capítulo 18).

```python
from django.test import Client

client = Client()
r = client.get("/admin/tienda/libro/")
print(r.status_code, r["Location"])  # => 302 /admin/login/?next=/admin/tienda/libro/

eva = User.objects.create_user("eva", password="x", is_staff=True)
client.force_login(eva)
print(client.get("/admin/tienda/libro/").status_code)  # => 403
r = client.get("/admin/")
print(r.status_code, b"Libros" in r.content)  # => 200 False

# En un proyecto, post_migrate crea estos permisos; aquí la app no tiene módulo de modelos
ct = ContentType.objects.get_for_model(Libro)
for accion in ("view", "change"):
    eva.user_permissions.add(Permission.objects.create(
        codename=f"{accion}_libro", name=f"Can {accion} libro", content_type=ct))
eva = User.objects.get(pk=eva.pk)  # sin la caché de permisos del objeto anterior
client.force_login(eva)
r = client.get("/admin/tienda/libro/")
print(r.status_code, r["Cache-Control"])  # => 200 max-age=0, no-cache, no-store, must-revalidate, private
```

Eva es *staff*: entra en el índice, pero no ve ningún modelo y el listado le da 403 (`PermissionDenied`). Con `view_libro` y `change_libro`, entra. Hay que volver a cargar el usuario porque `ModelBackend` guarda los permisos en caché en el propio objeto (capítulo 18).

## El listado por dentro

`changelist_view` construye un `ChangeList` (en `django/contrib/admin/views/main.py`). Su `get_queryset` es el corazón del listado y sigue estos pasos:

1. Parte de `ModelAdmin.get_queryset(request)`: el manager por defecto con la ordenación del admin.
2. Aplica los filtros de `list_filter` y los parámetros que queden en la *query string* (`?autor__id__exact=3`), solo si `lookup_allowed` los admite.
3. Si el QuerySet aún no tiene `select_related`, aplica `apply_select_related`.
4. Ordena según la columna pulsada (`?o=2`).
5. Aplica la búsqueda (`get_search_results`, con `search_fields`) y añade `distinct()` si un filtro o la búsqueda pueden duplicar filas.

Luego `get_results` pagina: un `COUNT(*)` para el paginador, **otro** `COUNT(*)` sin filtros para el «N en total» (salvo que pongas `show_full_result_count = False`) y la página de resultados. Y después la plantilla pinta cada fila llamando a cada entrada de `list_display`. Veamos cuántas consultas son con 20 libros de 20 autores distintos:

```python
from django.test.utils import CaptureQueriesContext

espana = Pais.objects.create(nombre="España")
for i in range(20):
    a = Autor.objects.create(nombre=f"Autor {i}", pais=espana)
    Libro.objects.create(titulo=f"Libro {i}", autor=a, editor=eva if i < 5 else None)

root = User.objects.create_superuser("root", password="x")
client.force_login(root)

def consultas(url):
    with CaptureQueriesContext(connection) as q:
        r = client.get(url)
    return r.status_code, [x["sql"] for x in q.captured_queries]

estado, sql = consultas("/admin/tienda/libro/")
print(estado, len(sql))  # => 200 25
print(sum("FROM \"tienda_pais\"" in s for s in sql))  # => 20
print("INNER JOIN \"tienda_autor\"" in sql[4])  # => True
```

Veinticinco consultas: la sesión y el usuario (capítulo 18), los dos `COUNT`, la página… y **veinte** consultas a `tienda_pais`, una por fila. El N+1 de siempre (capítulo 10).

## N+1 en `list_display`

La consulta de la página ya trae un `JOIN` con `tienda_autor`: `apply_select_related` lo añade solo. Con `list_select_related = False` (el valor por defecto), `get_select_related_fields` recorre `list_display` y, por cada nombre que sea una FK directa del modelo (un campo, no un método ni una ruta con `__` como `"autor__pais"`), lo añade a `select_related`. En la 6.1 eso se limita a las FK que aparecen en `list_display`; antes se hacía `select_related()` sin argumentos y traía todas las FK, útiles o no.

Pero `pais_del_autor` es un método, y el admin no puede saber qué relaciones toca por dentro. `obj.autor.pais` no está cargado, y cada fila lanza su consulta. Es el caso típico: columnas calculadas que recorren relaciones (`obj.cliente.empresa.nombre`), contadores (`obj.lineas.count()`) o `__str__` de una FK que a su vez usa otra FK.

Tienes tres arreglos, según el caso.

**Decir qué relaciones cargar.** `list_select_related` acepta una lista de rutas, como `select_related`:

```python
LibroAdmin.list_select_related = ["autor__pais"]
estado, sql = consultas("/admin/tienda/libro/")
print(estado, len(sql))  # => 200 5
LibroAdmin.list_select_related = False
```

Puedes cambiar el atributo en caliente porque la instancia registrada lee el de su clase en cada petición. `list_select_related = True` (`select_related()` sin argumentos) está obsoleto desde la 6.1 y lanzará un error a partir de Django 2028 (`RemovedInDjango2028Warning`).

**Los *fetch modes* de la 6.1** (capítulo 10). Si las columnas tocan relaciones variadas y no quieres mantener la lista, `FETCH_PEERS` en `get_queryset` carga la relación que falta para **todas** las filas de la página de una vez:

```python
from django.db.models import FETCH_PEERS

class LibroPeersAdmin(LibroAdmin):
    def get_queryset(self, request):
        return super().get_queryset(request).fetch_mode(FETCH_PEERS)

from django.urls import clear_url_caches

def registrar(model_admin):
    global urlpatterns
    admin.site.unregister(Libro)
    admin.site.register(Libro, model_admin)
    urlpatterns = [path("admin/", admin.site.urls)]
    clear_url_caches()

registrar(LibroPeersAdmin)
estado, sql = consultas("/admin/tienda/libro/")
print(estado, len(sql))  # => 200 6
print(sql[-1])  # => SELECT "tienda_pais"."id", "tienda_pais"."nombre" FROM "tienda_pais" WHERE ("tienda_pais"."id") IN ((1))
```

Seis consultas: las cinco de antes más una con `IN` para todos los países de la página, como haría `prefetch_related`, pero sin tener que decirlo de antemano.

**Anotar en lugar de contar por fila.** Para agregados sobre relaciones inversas (cuántas reseñas tiene cada libro) no hay `select_related` que valga. La solución es calcularlo en la consulta con `annotate` (capítulo 9) y leer el atributo:

```python
from django.db.models import Count

class LibroResenasAdmin(admin.ModelAdmin):
    list_display = ["titulo", "num_resenas"]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(n_resenas=Count("resenas"))

    @admin.display(description="Reseñas", ordering="n_resenas")
    def num_resenas(self, obj):
        return obj.n_resenas

registrar(LibroResenasAdmin)
print(len(consultas("/admin/tienda/libro/")[1]))  # => 5
print(len(consultas("/admin/tienda/libro/?o=2")[1]))  # => 5
```

Con `obj.resenas.count()` habrían sido 20 consultas más. `ordering="n_resenas"` hace además que la columna se pueda ordenar (`?o=2`), porque el admin ordena por la anotación en SQL.

Para que no vuelva a pasar, un test con `assertNumQueries` (capítulo 25) con 2 y con 20 filas. Y en tablas enormes de PostgreSQL, el `COUNT(*)` sin filtros es lento por sí solo: `show_full_result_count = False` lo quita.

## `get_queryset`: el punto que lo decide todo

`ModelAdmin.get_queryset` no solo alimenta el listado. Lo usan también `get_object` (y con él las vistas de edición, borrado e historial), las acciones y el autocompletado. Eso lo convierte en el sitio correcto para **restringir qué objetos ve cada usuario**: si Eva solo debe ver los libros que edita, se filtra ahí y el resto del admin hereda la regla.

```python
class LibroPorEditorAdmin(admin.ModelAdmin):
    list_display = ["titulo"]

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(editor=request.user)

registrar(LibroPorEditorAdmin)
client.force_login(eva)
r = client.get("/admin/tienda/libro/")
print(r.status_code, r.content.count(b'class="field-titulo"'))  # => 200 5
ajeno = Libro.objects.filter(editor=None).first()
r = client.get(f"/admin/tienda/libro/{ajeno.pk}/change/")
print(r.status_code, r["Location"])  # => 302 /admin/
```

Eva ve sus cinco libros y, si escribe a mano la URL de uno ajeno, `get_object` hace `self.get_queryset(request).get(pk=...)`, no lo encuentra y la vista redirige al índice con el mensaje «no existe; ¿quizá se borró?». No hay un 403 que confirme que el objeto existe.

Si en vez de filtrar en `get_queryset` hubieras sobrescrito solo `changelist_view` o un filtro de `list_filter`, el listado estaría bien y la edición abierta para cualquiera que adivine un id. Es exactamente el fallo de autorización que hay que buscar cuando revisas un `admin.py` generado por una IA.

Lo que `get_queryset` **no** filtra son las opciones de las FK en el formulario: el desplegable de `autor` muestra todos los autores, de todos los clientes. Para eso está `formfield_for_foreignkey(db_field, request, **kwargs)`, donde puedes pasar un `queryset` filtrado. Con muchas filas, además, ese `<select>` pinta miles de `<option>`: usa `raw_id_fields` o `autocomplete_fields`.

## Guardar: formulario, transacción y registro

La vista de alta y la de edición son la misma, `changeform_view`. En un POST la envuelve en `transaction.atomic` y llama a `_changeform_view`, que hace lo que ya conoces del capítulo 16 con unos ganchos más:

1. `get_form` construye un `ModelForm` con `modelform_factory`, a partir de `fieldsets`, `fields`, `exclude` y `readonly_fields`. Si el usuario no tiene permiso de cambio, excluye todos los campos: la página se ve, pero no se puede editar.
2. Valida el formulario y los *formsets* de los *inlines*.
3. Si todo es válido: `save_form` (un `form.save(commit=False)`), `save_model` (`obj.save()`), `save_related` (M2M e *inlines*) y `log_addition` o `log_change`, que escriben un `LogEntry`.
4. Redirige al listado, o vuelve a pintar el formulario con errores.

`save_model(request, obj, form, change)` es el gancho para rellenar lo que no viene del formulario, como el editor:

```python
from django.contrib.admin.models import LogEntry

class LibroEditableAdmin(admin.ModelAdmin):
    fields = ["titulo", "autor"]

    def save_model(self, request, obj, form, change):
        if not change:
            obj.editor = request.user
        super().save_model(request, obj, form, change)

registrar(LibroEditableAdmin)
client.force_login(root)
r = client.post("/admin/tienda/libro/add/", {"titulo": "Terramar", "autor": "1"})
print(r.status_code, r["Location"])  # => 302 /admin/tienda/libro/
nuevo = Libro.objects.get(titulo="Terramar")
print(nuevo.editor.username)  # => root
entrada = LogEntry.objects.latest("action_time")
print(entrada.get_action_flag_display(), entrada.object_repr, entrada.user.username)  # => Addition Terramar root
r = client.post("/admin/tienda/libro/add/", {"titulo": "", "autor": "1"})
print(r.status_code, b"errorlist" in r.content)  # => 200 True
```

El `LogEntry` es el historial que ves en cada objeto. Es útil, pero no es una auditoría: solo registra lo que pasa **por el admin**; un `update()` desde código, una migración o un `shell` no dejan rastro. Y como todo va dentro de `transaction.atomic`, si `save_related` falla, también se deshace el objeto principal.

### Acciones

Las acciones (el desplegable «Eliminar libros seleccionados») son funciones que reciben `(modeladmin, request, queryset)` con los objetos marcados, filtrados por `get_queryset`. En la 6.1, `@admin.action` admite `location`, para que una acción aparezca también en el formulario de edición de un objeto (`ActionLocation.CHANGE_FORM`), y `description_plural`. Una acción que actúa sobre un QuerySet debería usar `queryset.update(...)` y no recorrer los objetos uno a uno, y declarar `permissions=["change"]` para que no la vea quien solo puede mirar.

## Cuándo usarlo y cuándo no

La documentación de Django lo dice sin rodeos: el admin es una herramienta **interna** para gente de confianza, no la interfaz de tus usuarios. De ahí salen los criterios:

- **Sí**: un *back-office* para el equipo (soporte, contenidos, operaciones), ver y corregir datos durante el desarrollo, flujos sencillos de alta y edición. Es difícil hacer algo igual de completo en menos tiempo.
- **Con cuidado**: cuando varios clientes comparten tablas. `get_queryset`, `formfield_for_foreignkey`, `has_*_permission(request, obj)` y las acciones tienen que respetar el *tenant*, y un olvido en cualquiera filtra datos ajenos.
- **No**: como *frontend* de producto para usuarios finales, para flujos de varios pasos o con lógica de negocio compleja, ni como sustituto de una API. Si te encuentras sobrescribiendo plantillas del admin y media docena de métodos de `ModelAdmin`, has llegado al límite: unas vistas propias con formularios (capítulo 16) serán más simples.

En producción, cambia la ruta `admin/` por una menos obvia (quita ruido de bots), exige un segundo factor al personal y, si puedes, limita el acceso por red.

## Resumen

- `admin.site` es un `LazyObject`; `register` guarda **una instancia** de `ModelAdmin` por modelo en `_registry`. No guardes estado de la petición en `self`.
- `autodiscover()`, desde `AdminConfig.ready()`, importa el `admin.py` de cada app al arrancar.
- `admin.site.urls` es `(get_urls(), "admin", nombre)`; cada modelo aporta seis URLs con nombres `<app>_<modelo>_<acción>`. Se calculan al importar `urls.py`.
- `admin_view` exige `is_active` y `is_staff`, añade `never_cache` y `csrf_protect`; dentro, los permisos por modelo (`has_view_permission`…) deciden qué se ve.
- `ChangeList` = `get_queryset` + filtros + `select_related` automático para las FK de `list_display` + orden + búsqueda + dos `COUNT` + página.
- Los métodos de `list_display` que recorren relaciones provocan N+1: `list_select_related` con rutas, `fetch_mode(FETCH_PEERS)` (6.1) o `annotate` en `get_queryset`.
- `get_queryset` restringe listado, edición, borrado y acciones a la vez; las opciones de las FK se filtran aparte, en `formfield_for_foreignkey`.
- Guardar va en `transaction.atomic`: `get_form` → `save_model` → `save_related` → `LogEntry`. El admin es para uso interno.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero dice que no hace falta <code>list_select_related</code> porque «el admin ya hace <code>select_related</code> solo». ¿Cuándo tiene razón y cuándo no? Usa el código de <code>ChangeList.apply_select_related</code> para responder.</summary>

Tiene razón a medias. `apply_select_related` solo actúa si el QuerySet no tiene ya `select_related`, y con `list_select_related = False` llama a `get_select_related_fields`, que recorre `list_display` y añade **solo los nombres que son una FK directa del modelo** (y no su `_id`). Así que:

- `list_display = ["titulo", "autor"]`: hace `select_related("autor")` y pintar `str(obj.autor)` no cuesta nada… salvo que `Autor.__str__` use otra relación, como `f"{self.nombre} ({self.pais})"`: entonces hay una consulta por fila para `pais`.
- Un método como `pais_del_autor` o una propiedad: el admin no puede analizar el código, no añade nada y hay N+1.
- Una ruta con `__` escrita directamente en `list_display`, como `"autor__pais"` (se admite desde la 5.1): `_meta.get_field("autor__pais")` lanza `FieldDoesNotExist`, así que tampoco se añade nada. En mis pruebas con 10 libros, `["titulo", "autor__pais"]` hace 25 consultas (dos por fila, `autor` y `pais`) y `["titulo", "autor"]`, 5.
- Relaciones inversas o M2M (`obj.resenas.count()`, `obj.etiquetas.all()`): `select_related` no sirve en ningún caso; hace falta `annotate` o `prefetch_related` en `get_queryset`.
- Si tu `get_queryset` ya llama a `select_related("editor")`, el automático **no se aplica** (`if not qs.query.select_related`), y pierdes el de `autor` sin darte cuenta.

La forma de salir de dudas es medir: abre el listado con `CaptureQueriesContext` o `assertNumQueries` y comprueba que el número de consultas no crece con las filas.
</details>

<details class="ej" markdown="1">
<summary>2. Añade una acción <code>asignarme</code> al admin de libros que ponga como editor al usuario que la ejecuta, solo para quien tenga permiso de cambio. Ejecútala con el cliente de pruebas y comprueba con cuántas consultas actualiza los libros.</summary>

Una acción recibe el QuerySet de los objetos marcados (ya filtrado por `get_queryset`), así que lo natural es un `update()`: una sola sentencia, sin cargar los objetos. El POST lleva el nombre de la acción en `action` y los ids marcados en `_selected_action`:

```python
class LibroConAccionAdmin(admin.ModelAdmin):
    list_display = ["titulo"]
    actions = ["asignarme"]

    @admin.action(description="Asignarme como editor", permissions=["change"])
    def asignarme(self, request, queryset):
        n = queryset.update(editor=request.user)
        self.message_user(request, f"{n} libros asignados")

registrar(LibroConAccionAdmin)
client.force_login(root)
ids = [str(pk) for pk in Libro.objects.filter(editor=None).values_list("pk", flat=True)[:3]]
with CaptureQueriesContext(connection) as q:
    r = client.post("/admin/tienda/libro/", {"action": "asignarme", "_selected_action": ids})
print(r.status_code, Libro.objects.filter(editor=root).count())  # => 302 4
print(sum(s["sql"].startswith("UPDATE \"tienda_libro\"") for s in q.captured_queries))  # => 1
```

Son 4 libros de `root` porque ya editaba «Terramar». Un solo `UPDATE` para los tres. `permissions=["change"]` hace que el admin llame a `has_change_permission(request)` antes de mostrar o ejecutar la acción. Ojo: `update()` no llama a `save()` ni envía señales (capítulo 11) y no deja `LogEntry`; si necesitas cualquiera de las dos cosas, recorre los objetos o llama a `self.log_change` tú.
</details>

<details class="ej" markdown="1">
<summary>3. En una aplicación con varias empresas, cada usuario del personal solo debe ver y editar los pedidos de su empresa. Un desarrollador lo ha resuelto con <code>list_filter</code> y un filtro por defecto en la URL del menú. Explica qué está mal y qué métodos de <code>ModelAdmin</code> tendrías que sobrescribir para cerrarlo de verdad.</summary>

Un filtro en la URL es **presentación**, no autorización: basta con quitar `?empresa__id__exact=3` de la barra de direcciones para ver los pedidos de todas, y la vista de edición (`/admin/ventas/pedido/<id>/change/`) ni siquiera mira esos parámetros. Hay que cerrar todos los caminos:

```py
class PedidoAdmin(admin.ModelAdmin):
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs if request.user.is_superuser else qs.filter(empresa=request.user.perfil.empresa)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "cliente" and not request.user.is_superuser:
            kwargs["queryset"] = Cliente.objects.filter(empresa=request.user.perfil.empresa)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def save_model(self, request, obj, form, change):
        if not request.user.is_superuser:
            obj.empresa = request.user.perfil.empresa
        super().save_model(request, obj, form, change)
```

- `get_queryset` cubre listado, edición, borrado, historial y acciones, porque todos pasan por él (`get_object` incluido).
- `formfield_for_foreignkey` (y `formfield_for_manytomany`) evitan que el desplegable ofrezca clientes de otras empresas, y como el `ModelChoiceField` valida contra su `queryset` (capítulo 16), tampoco se puede colar un id ajeno en el POST.
- `save_model` fija la empresa en el servidor: el campo no debe estar en el formulario.
- Los *inlines* tienen su propio `get_queryset` y `formfield_for_foreignkey`; el autocompletado (`autocomplete_fields`) usa el `get_queryset` del admin del modelo **relacionado**, que también hay que filtrar.

Y un test por cada camino: listado, URL de edición de un pedido ajeno (esperas una redirección, no un 200) y un POST con un `cliente` ajeno (esperas un error de validación).
</details>
