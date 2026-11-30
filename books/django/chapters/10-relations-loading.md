# Relaciones y carga

Una vista que lista cincuenta libros con su autor hace en producción 51 consultas por petición. Nadie escribió SQL en un bucle: lo hizo la plantilla, o el *serializer*, al leer `libro.autor.nombre`. Es el N+1 que viste con SQLAlchemy (capítulo 18 de *SQLAlchemy y Pydantic*), más fácil aún de provocar en Django porque cada instancia es *active record*: va a la base de datos por su cuenta, sin una `Session` que lo haga visible.

Vas a ver cómo están hechas las relaciones (descriptores, cachés por instancia y *related managers* creados al vuelo), qué hacen `select_related`, `prefetch_related` y `Prefetch` y cuántas consultas cuesta cada uno, los *fetch modes* de Django 6.1 (`FETCH_PEERS` y `FETCH_RAISE`) y cómo `only` y `defer` cargan columnas a medias. Todo el SQL lo ha generado Django 6.1.3.

## El banco de pruebas

Editoriales, autores, libros y etiquetas: un muchos a uno que puede ser nulo (autor → editorial), otro obligatorio (libro → autor) y un muchos a muchos (libro ↔ etiqueta). La configuración es la de siempre (capítulo 2), con la app `tienda` sin paquete en disco:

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
    INSTALLED_APPS=["django.contrib.contenttypes", "django.contrib.auth", "tienda.apps.TiendaConfig"],
    DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}},
)
django.setup()

from django.db import connection, models
from django.test.utils import CaptureQueriesContext

class Editorial(models.Model):
    nombre = models.CharField(max_length=50)
    class Meta:
        app_label = "tienda"

class Autor(models.Model):
    nombre = models.CharField(max_length=50)
    bio = models.TextField(default="")
    editorial = models.ForeignKey(Editorial, null=True, on_delete=models.SET_NULL)
    class Meta:
        app_label = "tienda"

class Etiqueta(models.Model):
    nombre = models.CharField(max_length=20)
    class Meta:
        app_label = "tienda"

class Libro(models.Model):
    titulo = models.CharField(max_length=80)
    precio = models.IntegerField()
    autor = models.ForeignKey(Autor, on_delete=models.CASCADE, related_name="libros")
    etiquetas = models.ManyToManyField(Etiqueta, related_name="libros")
    class Meta:
        app_label = "tienda"
        ordering = ["id"]

with connection.schema_editor() as e:
    for modelo in (Editorial, Autor, Etiqueta, Libro):
        e.create_model(modelo)  # crea también la tabla intermedia del M2M

alba, brisa = Editorial.objects.create(nombre="Alba"), Editorial.objects.create(nombre="Brisa")
autores = [Autor.objects.create(nombre="Ana", editorial=alba),
           Autor.objects.create(nombre="Bea", editorial=brisa),
           Autor.objects.create(nombre="Carla")]          # sin editorial
python_, web = Etiqueta.objects.create(nombre="python"), Etiqueta.objects.create(nombre="web")
for i in range(6):
    libro = Libro.objects.create(titulo=f"L{i}", precio=10 + 5 * i, autor=autores[i % 3])
    libro.etiquetas.add(python_ if i % 2 else web)
print(Libro.objects.count(), Libro.etiquetas.through.objects.count())  # => 6 6
```

`create_model(Libro)` creó también la tabla intermedia `tienda_libro_etiquetas`, que tiene detrás un modelo generado automáticamente: `Libro.etiquetas.through`.

## Quién guarda la columna y quién pone el atributo

Una relación de Django es **un campo en un lado y un descriptor en cada lado**. En el capítulo 7 viste que los campos se instalan en la clase con `contribute_to_class`; los campos de relación, además, instalan un descriptor en el **otro** modelo cuando este ya existe (`contribute_to_related_class`). El resultado, mirado desde las clases:

```python
print(type(Libro.__dict__["autor"]).__name__)      # => ForwardManyToOneDescriptor
print(type(Libro.__dict__["autor_id"]).__name__)   # => ForeignKeyDeferredAttribute
print(type(Autor.__dict__["libros"]).__name__)     # => ReverseManyToOneDescriptor
print(type(Libro.__dict__["etiquetas"]).__name__)  # => ManyToManyDescriptor
print(type(Etiqueta.__dict__["libros"]).__name__)  # => ManyToManyDescriptor
print([f.name for f in Libro.etiquetas.through._meta.fields])  # => ['id', 'libro', 'etiqueta']
```

- La **columna** solo existe en `tienda_libro` (`autor_id`), y leer `libro.autor_id` no consulta nada.
- `libro.autor` es un descriptor de datos (capítulo 12 de *Python por dentro*): su `__get__` busca el autor en una caché de la instancia y, si no está, lo carga.
- `autor.libros` no devuelve libros, sino un ***related manager***; el M2M usa el mismo descriptor por los dos lados, con un indicador `reverse`.

Frente a SQLAlchemy, donde declaras `relationship()` en cada lado que quieras navegar (capítulo 17 de *SQLAlchemy y Pydantic*), aquí declaras la clave ajena una vez y el lado inverso aparece solo, con el nombre de `related_name` o `<modelo>_set`.

## La caché de la relación

¿Cuántas consultas cuesta leer `libro.autor` dos veces? El descriptor guarda el objeto cargado en `instancia._state.fields_cache`, un diccionario por instancia, y las lecturas siguientes salen de ahí:

```python
libro = Libro.objects.get(titulo="L0")
with CaptureQueriesContext(connection) as q:
    libro.autor_id
    print(libro.autor.nombre, libro.autor.nombre)  # => Ana Ana
print(len(q), list(libro._state.fields_cache))  # => 1 ['autor']
```

Leer `autor_id` no cuesta nada; la primera lectura de `autor` hace un `SELECT` y la segunda, ninguno. Esta caché vive **en la instancia**, no en un mapa de identidad como el de la `Session` (capítulo 15 de *SQLAlchemy y Pydantic*): si cargas el mismo libro dos veces, tienes dos objetos `Libro` y dos autores distintos en memoria, cada uno con su propia caché. Y si asignas otra clave a mano, Django descarta la caché para que no te devuelva el autor viejo:

```python
libro.autor_id = autores[1].pk
print(Libro.autor.is_cached(libro))  # => False
print(libro.autor.nombre)  # => Bea
```

Lo hace `ForeignKeyDeferredAttribute.__set__`, que borra la entrada de `fields_cache` si el valor cambia. Al revés no hay aviso: si el autor cambia **en la base de datos**, la instancia sigue mostrando el antiguo hasta que llames a `refresh_from_db()`.

## Los *related managers*, fabricados al vuelo

`autor.libros` devuelve un objeto con la interfaz de un manager (`all`, `filter`, `create`…) que ya trae el filtro `autor = <este autor>`. Su clase no está escrita en ningún sitio: la fabrica una función, `create_reverse_many_to_one_manager` (o `create_forward_many_to_many_manager` para el M2M), que crea una subclase del manager por defecto del modelo relacionado. Por eso los métodos de tu manager propio también están disponibles en `autor.libros`.

```python
ana = Autor.objects.get(nombre="Ana")
gestor = ana.libros
print(type(gestor).__name__, type(gestor).__mro__[1].__name__)  # => RelatedManager Manager
print(gestor.core_filters)  # => {'autor': <Autor: Autor object (1)>}
with CaptureQueriesContext(connection) as q:
    gestor.all().count(); gestor.all().count()
print(len(q))  # => 2
```

Dos detalles importan. El primero: `ana.libros.all()` es un QuerySet **nuevo** cada vez, perezoso y sin caché compartida (capítulo 8). Leer la relación inversa dos veces cuesta dos consultas, salvo que la hayas precargado (lo verás con `prefetch_related`). El segundo: los métodos que escriben hacen SQL directo, y cuál depende de quién escucha. En un muchos a muchos, `add` elige un plan en `_get_add_plan`:

```python
from django.db.models.signals import m2m_changed

def sentencias(operacion):
    with CaptureQueriesContext(connection) as q:
        operacion()
    return [c["sql"].split()[0] for c in q]

libro = Libro.objects.get(titulo="L0")
print(sentencias(lambda: libro.etiquetas.add(python_)))  # => ['BEGIN', 'INSERT', 'COMMIT']

def avisar(sender, action, pk_set, **kwargs):
    print(action, pk_set)

m2m_changed.connect(avisar, sender=Libro.etiquetas.through)
print(sentencias(lambda: libro.etiquetas.add(python_, web)))
m2m_changed.disconnect(avisar, sender=Libro.etiquetas.through)
```

```text
pre_add set()
post_add set()
['BEGIN', 'SELECT', 'COMMIT']
```

Sin receptores de `m2m_changed`, y con una tabla intermedia automática, Django inserta directamente con `INSERT OR IGNORE` (en PostgreSQL, `ON CONFLICT DO NOTHING`): los duplicados los descarta la base de datos. Si alguien escucha la señal, tiene que decirle qué claves se añaden de verdad (`pk_set`), así que primero hace un `SELECT` de las que ya existen y solo inserta las que faltan; aquí las dos estaban ya, `pk_set` llega vacío y no hay `INSERT`. Conectar un receptor cambia el SQL de toda la aplicación: es una de las trampas de las señales que verás en el capítulo 11. `set()` calcula la diferencia y hace los `DELETE` e `INSERT` justos, y `clear()` borra las filas intermedias. En una relación inversa normal (`autor.libros.add(libro)`), `add` hace un único `UPDATE` de la clave ajena de los libros, sin llamar a su `save()` salvo que pases `bulk=False`.

## El N+1, contado

La forma más corta de provocarlo es recorrer libros y leer su autor:

```python
def nombres(libros):
    return [libro.autor.nombre for libro in libros]

with CaptureQueriesContext(connection) as q:
    nombres(Libro.objects.all())
print(len(q))  # => 7
```

Una consulta para los seis libros y una más por libro: `ForwardManyToOneDescriptor.__get__` no encuentra el autor en la caché de cada instancia y lanza su propio `SELECT ... WHERE id = %s`. Da igual que solo haya tres autores distintos: no existe un mapa de identidad que reaproveche el autor de la iteración anterior. Con 50 libros por página son 51 consultas; con la relación inversa (`autor.libros.all()` para cada autor) o con el M2M, lo mismo.

Lo malo es que no se ve: en una plantilla es `{{ libro.autor.nombre }}`; en un *serializer* de DRF, `autor = AutorSerializer()` (capítulo 20). Al revisar código generado por IA que pinta o serializa una lista, pregúntate qué relaciones lee cada elemento y quién las cargó antes del bucle.

## `select_related`: un JOIN

`select_related("autor")` le pide al compilador que añada un JOIN y las columnas del autor al mismo `SELECT`. Es para relaciones que devuelven **un** objeto: clave ajena hacia delante y uno a uno (en los dos sentidos).

```python
from django.core.exceptions import FieldError

with CaptureQueriesContext(connection) as q:
    print(nombres(Libro.objects.select_related("autor")))  # => ['Ana', 'Bea', 'Carla', 'Ana', 'Bea', 'Carla']
print(len(q))  # => 1
print(str(Libro.objects.select_related("autor__editorial").query).split("FROM")[1])
try:
    Libro.objects.select_related("etiquetas").first()
except FieldError as e:
    print(e)  # => Invalid field name(s) given in select_related: 'etiquetas'. Choices are: autor
```

```text
 "tienda_libro" INNER JOIN "tienda_autor" ON ("tienda_libro"."autor_id" = "tienda_autor"."id") LEFT OUTER JOIN "tienda_editorial" ON ("tienda_autor"."editorial_id" = "tienda_editorial"."id") ORDER BY "tienda_libro"."id" ASC
```

`INNER JOIN` para `autor`, que no admite nulos, y `LEFT OUTER` para `editorial`, que sí (con `INNER`, los libros de Carla desaparecerían). Por dentro, `SQLCompiler.get_related_selections` anota en qué posiciones de la fila van las columnas de cada modelo; al leer, un `RelatedPopulator` por relación construye el autor con su trozo de fila y lo deja en `fields_cache`. Con un M2M o una relación inversa, cada libro tendría varias filas, y Django lo rechaza listando las relaciones válidas.

!!! nota "`select_related()` sin argumentos está obsoleto"
    Sin nombres, sigue todas las claves ajenas no nulas a cualquier profundidad y produce `SELECT` enormes que nadie pidió. En la 6.1 emite `RemovedInDjango2028Warning` y en el futuro será un `TypeError`; igual pasa con `list_select_related = True` en el admin (capítulo 17). Nombra siempre las relaciones.

## `prefetch_related`: una consulta por relación

Para lo que devuelve varios objetos (relación inversa y M2M) está `prefetch_related`. No hace JOIN: ejecuta la consulta principal, reúne las claves de los objetos obtenidos y lanza **una** consulta más por relación con `WHERE ... IN (...)`. Luego reparte los resultados en Python.

```python
with CaptureQueriesContext(connection) as q:
    autores_ = list(Autor.objects.prefetch_related("libros"))
    print([len(a.libros.all()) for a in autores_])  # => [2, 2, 2]
print(len(q))  # => 2
print(q[1]["sql"].split("WHERE")[1])  # =>  "tienda_libro"."autor_id" IN (1, 2, 3) ORDER BY "tienda_libro"."id" ASC
```

Para un M2M, la segunda consulta hace JOIN con la tabla intermedia para saber a qué libro pertenece cada etiqueta:

```python
with CaptureQueriesContext(connection) as q:
    print([sorted(e.nombre for e in l.etiquetas.all()) for l in Libro.objects.prefetch_related("etiquetas")][:2])  # => [['python', 'web'], ['python']]
print(len(q), "INNER JOIN" in q[1]["sql"])  # => 2 True
```

Por dentro, `prefetch_related_objects` (en `query.py`) pide al descriptor `get_prefetch_querysets(instances)`: el QuerySet de los relacionados filtrado por `IN` y dos funciones que sacan la clave de cada lado. `prefetch_one_level` ejecuta la consulta, agrupa por clave y deja a cada instancia un QuerySet con la caché ya rellena (`qs._result_cache = vals`) en `_prefetched_objects_cache`, que el *related manager* consulta antes de ir a la base de datos.

La trampa más común: esa caché solo sirve para `all()`. Cualquier otro método crea otro QuerySet y vuelve a consultar:

```python
with CaptureQueriesContext(connection) as q:
    for a in Autor.objects.prefetch_related("libros"):
        list(a.libros.filter(precio__gt=20))
print(len(q))  # => 5
```

Dos consultas del *prefetch* que no sirven para nada y tres más, una por autor. Filtrar en Python sobre `a.libros.all()` o, mejor, usar `Prefetch` con el filtro dentro.

## `Prefetch`: decidir qué se precarga

`Prefetch(búsqueda, queryset=..., to_attr=...)` es la forma larga de `prefetch_related`. Con `queryset` decides la consulta de los relacionados (filtros, orden, su propio `select_related`); con `to_attr`, el resultado se guarda como **lista** en un atributo con ese nombre, en lugar de en la caché del manager:

```python
from django.db.models import Prefetch

caros = Prefetch("libros", queryset=Libro.objects.filter(precio__gt=20), to_attr="caros")
with CaptureQueriesContext(connection) as q:
    for a in Autor.objects.prefetch_related(caros):
        print(a.nombre, [l.titulo for l in a.caros])
print(len(q))  # => 2
```

```text
Ana ['L3']
Bea ['L4']
Carla ['L5']
```

Usa `to_attr` siempre que filtres: sin él, el QuerySet filtrado ocuparía la caché de `libros` y `a.libros.all()` devolvería solo los caros, algo que sorprende al siguiente que lea el código.

Las búsquedas también se encadenan. `"libros__etiquetas"` precarga los libros de cada autor y, después, las etiquetas de todos esos libros: una consulta por nivel, sin importar cuántos objetos haya.

```python
with CaptureQueriesContext(connection) as q:
    datos = {
        a.nombre: sorted({e.nombre for l in a.libros.all() for e in l.etiquetas.all()})
        for a in Autor.objects.select_related("editorial").prefetch_related("libros__etiquetas")
    }
print(datos)  # => {'Ana': ['python', 'web'], 'Bea': ['python', 'web'], 'Carla': ['python', 'web']}
print(len(q))  # => 3
```

Tres consultas: autores con editorial (JOIN), sus libros y las etiquetas de esos libros. Si ya tienes una lista de instancias, `prefetch_related_objects(lista, "libros")` hace lo mismo sobre ella. Para una clave ajena puedes usar cualquiera de las dos estrategias: `select_related` ahorra un viaje pero repite las columnas del autor en cada fila; es la discusión de `joinedload` frente a `selectinload` (capítulo 18 de *SQLAlchemy y Pydantic*), y se decide midiendo.

## *Fetch modes* (6.1): `FETCH_PEERS` y `FETCH_RAISE`

Todo lo anterior exige saber de antemano qué relaciones se leerán, y una plantilla que cambia lo rompe en silencio. Django 6.1 añade otra palanca: decidir qué pasa **cuando** se lee un campo no cargado. Es `QuerySet.fetch_mode()`, con tres modos (`django/db/models/fetch_modes.py`):

- `FETCH_ONE` (el de siempre y el valor por defecto): carga el campo solo para esa instancia.
- `FETCH_PEERS`: carga el campo para **todas** las instancias que salieron de la misma consulta.
- `FETCH_RAISE`: lanza `FieldFetchBlocked`.

```python
from django.db.models import FETCH_PEERS, FETCH_RAISE
from django.core.exceptions import FieldFetchBlocked

with CaptureQueriesContext(connection) as q:
    nombres(Libro.objects.fetch_mode(FETCH_PEERS))
print(len(q))  # => 2
print(q[1]["sql"].split("WHERE")[1])  # =>  ("tienda_autor"."id") IN ((1), (2), (3))
```

Dos consultas en lugar de siete. Con `track_peers = True`, `ModelIterable.__iter__` guarda en `obj._state.peers` una lista compartida de referencias débiles a todas las instancias de la consulta. Al leer `libro.autor` sin caché, el descriptor llama a `instance._state.fetch_mode.fetch(self, instance)`; `FetchPeers.fetch` reúne los compañeros vivos y llama a `fetch_many`, que en una clave ajena es `prefetch_related_objects(compañeros_sin_caché, "autor")`: un *prefetch* hecho justo cuando hace falta. El modo se hereda, así que leer además `libro.autor.editorial` en el bucle suma una sola consulta. `FETCH_RAISE` hace lo contrario: convierte lo no precargado en un error.

```python
libro = Libro.objects.fetch_mode(FETCH_RAISE).get(titulo="L0")
print(libro.autor_id)  # => 1
try:
    libro.autor
except FieldFetchBlocked as e:
    print(e)  # => Fetching of Libro.autor blocked.
libro = Libro.objects.fetch_mode(FETCH_RAISE).select_related("autor").get(titulo="L0")
print(libro.autor.nombre)  # => Ana
```

Es el `raiseload` de SQLAlchemy, ideal en tests: el fallo nombra el campo exacto. Pero ojo con lo que cubren. La llamada a `fetch_mode.fetch` está en la clave ajena hacia delante, en el uno a uno inverso (`related_descriptors.py`) y en los campos diferidos (`DeferredAttribute`). Los *related managers* de las relaciones inversas y M2M **no** la usan; solo pasan el modo a los objetos que cargan:

```python
with CaptureQueriesContext(connection) as q:
    for a in Autor.objects.fetch_mode(FETCH_PEERS):
        list(a.libros.all())
print(len(q))  # => 4
```

Para `autor.libros` y para los M2M sigues necesitando `prefetch_related`. Si quieres que un modo sea el de todo un modelo, ponlo en su manager:

```python
class LibroManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().fetch_mode(FETCH_PEERS)

class LibroPeers(Libro):
    objects = LibroManager()
    class Meta:
        proxy = True
        app_label = "tienda"

with CaptureQueriesContext(connection) as q:
    nombres(LibroPeers.objects.all())
print(len(q))  # => 2
```

(El *proxy* es solo para no tocar `Libro`.) Es una buena red de seguridad, pero no sustituye a pensar la consulta, y en código async no ayuda: ahí cualquier carga perezosa lanza `SynchronousOnlyOperation` (capítulo 6).

## `only` y `defer`: columnas a medias

A veces el problema no son las filas, sino las columnas: un `TextField` con la biografía entera, un `JSONField` grande, cuando solo vas a pintar el nombre. `only("nombre")` carga solo esas columnas (y la clave primaria, siempre); `defer("bio")` carga todas menos esas. Las que faltan se convierten en **campos diferidos**:

```python
with CaptureQueriesContext(connection) as q:
    a = Autor.objects.only("nombre").get(nombre="Ana")
    print(sorted(a.get_deferred_fields()))  # => ['bio', 'editorial_id']
    a.bio
print(len(q))  # => 2
print(q[1]["sql"])
```

```text
SELECT "tienda_autor"."id", "tienda_autor"."bio" FROM "tienda_autor" WHERE "tienda_autor"."id" = 1 LIMIT 21
```

Un campo es diferido si su `attname` no está en `instancia.__dict__` (`Model.from_db` no lo mete). Al leerlo, `DeferredAttribute` (capítulo 7) llama al *fetch mode*; con `FETCH_ONE`, `refresh_from_db(fields=[...])`, una consulta por instancia. Es el mismo N+1, en columnas:

```python
with CaptureQueriesContext(connection) as q:
    [a.bio for a in Autor.objects.only("nombre")]
print(len(q))  # => 4
with CaptureQueriesContext(connection) as q:
    [a.bio for a in Autor.objects.only("nombre").fetch_mode(FETCH_PEERS)]
print(len(q))  # => 2
```

Con `FETCH_PEERS`, la segunda consulta trae `bio` de los tres a la vez. Tres trampas más:

- **`save()` con campos diferidos** se convierte en `save(update_fields=<los cargados>)` (lo hace `Model.save`): si un campo diferido se calculaba en `save()`, no se escribe.
- **`only` con `select_related`** tiene que incluir la relación: diferir `autor` y seguirlo a la vez es contradictorio.
- Si solo vas a leer valores, `values()`/`values_list()` no crean instancias que consulten por su cuenta.

```python
try:
    list(Libro.objects.select_related("autor").only("titulo"))
except FieldError as e:
    print(e)  # => Field Libro.autor cannot be both deferred and traversed using select_related at the same time.
qs = Libro.objects.select_related("autor").only("titulo", "autor__nombre")
print(qs.query.sql_with_params()[0].split("FROM")[0])
```

```text
SELECT "tienda_libro"."id", "tienda_libro"."titulo", "tienda_libro"."autor_id", "tienda_autor"."id", "tienda_autor"."nombre" 
```

`autor_id` aparece aunque no lo pidieras: Django lo necesita para poblar la relación.

En un proyecto, la receta es: escribir cada consulta de lista pensando en lo que se leerá, fijar el número de consultas en los tests con `assertNumQueries` (capítulo 25), usar `FETCH_RAISE` en tests o `FETCH_PEERS` en managers como red, y mirar `connection.queries` o la debug-toolbar en desarrollo (capítulo 26). El N+1 más típico de Django, `list_display` en el admin, lo verás en el capítulo 17.

## Resumen

- Una relación es una columna en un modelo y un descriptor en cada lado: `ForwardManyToOneDescriptor` para `libro.autor`, `ReverseManyToOneDescriptor` y `ManyToManyDescriptor` para los lados «muchos», que devuelven *related managers* fabricados al vuelo.
- `libro.autor_id` no consulta; `libro.autor` consulta una vez y guarda el objeto en `_state.fields_cache`, una caché por instancia, no un mapa de identidad.
- `autor.libros.all()` es un QuerySet nuevo cada vez; solo usa la caché si la relación se precargó, y solo `all()` la aprovecha.
- `select_related` hace JOIN (`INNER` o `LEFT OUTER` según `null`) y solo vale para relaciones de un objeto. Sin argumentos está obsoleto en la 6.1.
- `prefetch_related` hace una consulta por relación con `IN` y reparte en Python; `Prefetch(queryset=..., to_attr=...)` controla qué se carga y dónde.
- Los *fetch modes* de 6.1 deciden qué pasa al leer algo no cargado: `FETCH_ONE` (por defecto), `FETCH_PEERS` (carga para todas las instancias de la misma consulta) y `FETCH_RAISE` (lanza `FieldFetchBlocked`). Cubren claves ajenas, uno a uno inversos y campos diferidos, no los *related managers*.
- `only`/`defer` crean campos diferidos que, leídos en un bucle, producen otro N+1; `save()` sobre una instancia diferida guarda solo los campos cargados.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero dice que, como los libros 0 y 3 tienen el mismo autor, el bucle sin <code>select_related</code> debería hacer 4 consultas y no 7, porque Django «reutiliza» el autor ya cargado. ¿Tiene razón? ¿Y con <code>FETCH_PEERS</code>?</summary>

No. Sin mapa de identidad, el descriptor solo mira la caché de **esa** instancia (`_state.fields_cache`): un `SELECT` por libro, y objetos distintos aunque el `id` coincida.

```python
l0, l3 = Libro.objects.filter(titulo__in=["L0", "L3"])
print(l0.autor_id == l3.autor_id, l0.autor is l3.autor)  # => True False
```

Con `FETCH_PEERS` hay una sola consulta con `IN`, y `prefetch_one_level` reparte el **mismo** objeto `Autor` a los libros que comparten clave:

```python
l0, l3 = Libro.objects.filter(titulo__in=["L0", "L3"]).fetch_mode(FETCH_PEERS)
print(l0.autor is l3.autor)  # => True
```
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una consulta que devuelva, para cada editorial, sus autores y, de cada autor, solo los libros de precio mayor que 15 ordenados de caro a barato, en exactamente 3 consultas.</summary>

La relación inversa `editorial.autor_set` y los libros filtrados necesitan *prefetch*; el filtro y el orden van en un `Prefetch` con `to_attr`, encadenado detrás del primero:

```python
editoriales = Editorial.objects.prefetch_related(
    "autor_set",
    Prefetch(
        "autor_set__libros",
        queryset=Libro.objects.filter(precio__gt=15).order_by("-precio"),
        to_attr="seleccion",
    ),
)
with CaptureQueriesContext(connection) as q:
    resultado = {
        e.nombre: {a.nombre: [l.precio for l in a.seleccion] for a in e.autor_set.all()}
        for e in editoriales
    }
print(resultado)  # => {'Alba': {'Ana': [25]}, 'Brisa': {'Bea': [30]}}
print(len(q))  # => 3
```

Editoriales, sus autores y los libros de esos autores. Carla no sale porque no tiene editorial, y el orden se respeta porque `prefetch_one_level` agrupa los resultados en el orden en que llegan.
</details>

<details class="ej" markdown="1">
<summary>3. Una vista de DRF lista pedidos con <code>PedidoSerializer</code>, que incluye el cliente (clave ajena) y las líneas del pedido (relación inversa), cada una con su producto (clave ajena). En producción tarda dos segundos con 100 pedidos. ¿Qué consulta escribirías en <code>get_queryset</code> y cómo evitarías que vuelva a pasar?</summary>

Sin precarga son 1 + 100 (clientes) + 100 (líneas) + una por línea (productos). La consulta buena junta las dos estrategias, con el `select_related` del producto **dentro** del `Prefetch`:

```py
def get_queryset(self):
    return (
        Pedido.objects.select_related("cliente")
        .prefetch_related(
            Prefetch("lineas", queryset=Linea.objects.select_related("producto"))
        )
    )
```

Dos consultas: pedidos con cliente y líneas con producto, filtradas con `IN`. Para que no vuelva a pasar, un test con `assertNumQueries(2)` sobre el endpoint (capítulo 25) y, si quieres un aviso que nombre el campo, `fetch_mode(FETCH_RAISE)` en los tests. Pero `FETCH_RAISE` no salta con una relación inversa como `lineas`: para esa, la red es el contador.
</details>
