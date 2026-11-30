# QuerySets perezosos

`Libro.objects.filter(anio__gte=2020).exclude(precio=0).order_by("titulo")` no toca la base de datos. Tampoco la toca si lo guardas en una variable, lo pasas a una función o le añades diez filtros más. La consulta sale cuando alguien pide los datos: un `for`, un `len()`, un `if`, un `print`. Y, una vez sale, el QuerySet guarda los resultados y no vuelve a preguntar, salvo cuando sí lo hace.

Ese "salvo cuando sí" es el origen de buena parte de las consultas de más que ves en una aplicación Django. En este capítulo abres `django/db/models/query.py` y `django/db/models/sql/` para ver las tres piezas de un QuerySet: la **clonación** que lo hace inmutable por fuera, la **caché de resultados** que decide cuándo se repite una consulta y el par **`Query` + `SQLCompiler`** que convierte tus filtros en SQL. Al final verás `iterator()`, para cuando los resultados no caben en memoria, y lo compararás con `select()` de SQLAlchemy.

## Preparar el entorno

El arranque es el de siempre (capítulo 7): una app `tienda` en memoria y SQLite. El modelo de este capítulo es un `Libro` con un orden por defecto, y una función `sql()` que ejecuta un bloque de código y devuelve las consultas que lanzó.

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

from decimal import Decimal
from django.db import connection, models
from django.test.utils import CaptureQueriesContext

class Libro(models.Model):
    titulo = models.CharField(max_length=200)
    anio = models.PositiveIntegerField()
    precio = models.DecimalField(max_digits=6, decimal_places=2)

    class Meta:
        app_label = "tienda"
        ordering = ["titulo"]

    def __str__(self):
        return self.titulo

with connection.schema_editor() as editor:
    editor.create_model(Libro)

Libro.objects.bulk_create([
    Libro(titulo="Dune", anio=1965, precio=Decimal("12.00")),
    Libro(titulo="Neuromante", anio=1984, precio=Decimal("9.50")),
    Libro(titulo="Proyecto Hail Mary", anio=2021, precio=Decimal("21.90")),
    Libro(titulo="Klara y el Sol", anio=2021, precio=Decimal("19.00")),
])

class sql:
    """Context manager: captura las consultas y las deja en .lista."""
    def __enter__(self):
        self.ctx = CaptureQueriesContext(connection).__enter__()
        return self
    def __exit__(self, *exc):
        self.ctx.__exit__(*exc)
        self.lista = [q["sql"] for q in self.ctx.captured_queries]
```

## Construir no es ejecutar

Un QuerySet es, por dentro, un objeto con tres cosas: el modelo, un `django.db.models.sql.Query` (la descripción de la consulta) y `_result_cache`, que empieza en `None`. Los métodos que **devuelven un QuerySet** (`filter`, `exclude`, `order_by`, `select_related`, `annotate`, `values`…) no ejecutan nada:

```python
with sql() as s:
    recientes = Libro.objects.filter(anio__gte=2000)
    baratos = recientes.filter(precio__lt=20)
print(len(s.lista))  # => 0
print(baratos is recientes, recientes._result_cache)  # => False None
print(type(baratos.query).__module__, type(baratos.query).__name__)  # => django.db.models.sql.query Query
```

Cada llamada devuelve un objeto **nuevo**. En `query.py`, `_filter_or_exclude` hace `clone = self._chain()` y luego `clone._query.add_q(Q(...))`. `_chain()` llama a `_clone()`, que crea un QuerySet con `query=self.query.chain()` y copia unos pocos atributos (`_iterable_class`, `_prefetch_related_lookups`, `_fetch_mode`…), **pero no `_result_cache`**: el clon nace sin resultados. `Query.clone()` copia el `__dict__` y hace copias explícitas solo de lo que se modifica (el árbol `where`, el mapa de alias, las anotaciones): una copia superficial a medida, más barata que `copy.deepcopy`.

Por eso puedes reutilizar un QuerySet como base sin miedo a que otro código lo modifique:

```python
print(recientes.count(), baratos.count())  # => 2 1
```

Perezoso en la ejecución no significa perezoso en todo: `add_q` resuelve `anio__gte` en un campo y un *lookup*, monta los JOIN y crea el árbol de condiciones **en el momento**. Por eso un nombre de campo erróneo falla en `filter()`, no al iterar:

```python
from django.core.exceptions import FieldError

with sql() as s:
    try:
        Libro.objects.filter(autor="Herbert")
    except FieldError as e:
        print(str(e).split(".")[0])  # => Cannot resolve keyword 'autor' into field
print(len(s.lista))  # => 0
```

## Cuándo se evalúa un QuerySet

Un QuerySet se evalúa cuando necesita los resultados. En `query.py`, todos estos caminos acaban en `_fetch_all()`:

- `__iter__`: un `for`, `list(qs)`, `tuple(qs)` o `x in qs`.
- `__len__`: `len(qs)`.
- `__bool__`: `if qs:`.
- `__getstate__`: hacer *pickle* de un QuerySet (por ejemplo, al meterlo en caché) lo evalúa entero antes.
- `__getitem__` con un *slice* con paso (`qs[::2]`).

`_fetch_all` es muy corto:

```py
def _fetch_all(self):
    if self._result_cache is None:
        self._result_cache = list(self._iterable_class(self))
    if self._prefetch_related_lookups and not self._prefetch_done:
        self._prefetch_related_objects()
```

Si la caché está vacía, ejecuta la consulta y guarda **todas** las filas como objetos en una lista. A partir de ahí, iterar, `len()` o `bool()` leen de la lista:

```python
qs = Libro.objects.filter(anio=2021)
with sql() as s:
    if qs:
        for libro in qs:
            pass
    total = len(qs)
print(len(s.lista), total)  # => 1 2
print(s.lista[0])  # => SELECT "tienda_libro"."id", "tienda_libro"."titulo", "tienda_libro"."anio", "tienda_libro"."precio" FROM "tienda_libro" WHERE "tienda_libro"."anio" = 2021 ORDER BY "tienda_libro"."titulo" ASC
```

Una consulta para las tres operaciones. Fíjate en el `ORDER BY`: lo pone el `ordering` de `Meta`, aunque no lo pidieras. Ordenar tiene un coste en la base de datos; si no te importa el orden, `order_by()` sin argumentos lo quita.

Hay otros métodos que **no** devuelven un QuerySet, sino un valor: `count()`, `exists()`, `get()`, `first()`, `aggregate()`, `update()`, `delete()`. Ninguno llena la caché; si no la encuentran llena, lanzan su propia consulta. Algunos la miran antes: `count()` devuelve `len(self._result_cache)` y `exists()`, `bool(self._result_cache)` si ya está llena:

```python
qs = Libro.objects.filter(anio=2021)
with sql() as s:
    qs.count()
    qs.exists()
    list(qs)
    qs.count()
    qs.exists()
print(len(s.lista))  # => 3
print(s.lista[0][:48])  # => SELECT COUNT(*) AS "__count" FROM "tienda_libro"
print(s.lista[1].startswith('SELECT 1 AS "a"'), s.lista[1].endswith("LIMIT 1"))  # => True True
```

Tres consultas: el `COUNT(*)`, el `SELECT 1 ... LIMIT 1` de `exists()` y el `SELECT` completo de `list()`. El segundo `count()` y el segundo `exists()` salieron gratis de la caché. Si inviertes el orden (primero `list()`), solo hay una. La regla práctica:

- Si **vas a usar** los objetos, evalúa el QuerySet una vez (`list()` o un `for`) y trabaja con eso. `len(qs)` y `if qs:` son entonces gratis.
- Si **solo** necesitas saber si hay filas o cuántas, usa `exists()` o `count()`, que piden a la base de datos un número en lugar de todas las filas.

### Indexar y cortar

`qs[0]` y `qs[10:20]` se traducen a `LIMIT`/`OFFSET`, pero solo si el QuerySet no está evaluado. Si lo está, `__getitem__` corta la lista en memoria:

```python
qs = Libro.objects.all()
with sql() as s:
    primero = qs[0]
    otra_vez = qs[0]
print(len(s.lista), primero == otra_vez, primero is otra_vez)  # => 2 True False
print(s.lista[0].endswith("LIMIT 1"))  # => True

list(qs)
with sql() as s:
    primero = qs[0]
print(len(s.lista))  # => 0
```

Sin evaluar, cada `qs[0]` es una consulta nueva y un objeto nuevo (el capítulo 7 explicó que no hay mapa de identidad). Un *slice* sin paso (`qs[:10]`) devuelve otro QuerySet perezoso con límites; uno con paso (`qs[:10:2]`) se evalúa, porque SQL no sabe saltar de dos en dos. Y un QuerySet cortado ya no se puede filtrar: `qs[:10].filter(...)` lanza `TypeError`, porque "filtrar los diez primeros" y "los diez primeros de los filtrados" son consultas distintas y Django no adivina cuál querías.

### El `repr` también consulta

```python
with sql() as s:
    texto = repr(Libro.objects.all())
print(texto)  # => <QuerySet [<Libro: Dune>, <Libro: Klara y el Sol>, <Libro: Neuromante>, <Libro: Proyecto Hail Mary>]>
print(s.lista[0].endswith("LIMIT 21"))  # => True
```

`QuerySet.__repr__` hace `list(self[:REPR_OUTPUT_SIZE + 1])`, con `REPR_OUTPUT_SIZE = 20`, sobre un clon cortado (no llena la caché). Ese `LIMIT 21` aparece en los registros cada vez que un *log* o un depurador muestra un QuerySet. `get()` usa el mismo truco (`MAX_GET_RESULTS = 21`) para detectar `MultipleObjectsReturned` sin leer la tabla entera.

## La caché no se actualiza sola

La caché es una foto del momento de la evaluación. Si la base de datos cambia después, el QuerySet no se entera:

```python
qs = Libro.objects.filter(anio=2021)
print(len(qs))  # => 2
Libro.objects.create(titulo="Babel", anio=2021, precio=Decimal("22.00"))
print(len(qs), qs.count(), len(qs.all()))  # => 2 2 3
```

`len(qs)` y `qs.count()` responden 2 porque la caché está llena (y `count()` la consulta primero). `qs.all()` devuelve un **clon**, que nace con la caché vacía y vuelve a preguntar. Esa es la manera idiomática de "refrescar" un QuerySet.

Aquí tienes el motivo de un patrón que verás en todas partes. En una vista basada en clases o un *viewset* de DRF, `queryset = Libro.objects.all()` es un atributo de **clase**, que se crea una vez al importar el módulo y se comparte entre todas las peticiones. Si alguien lo evaluara directamente, la primera petición llenaría la caché y las siguientes devolverían datos viejos (y compartidos entre hilos). Por eso `MultipleObjectMixin.get_queryset()` en Django y `GenericAPIView.get_queryset()` en DRF hacen `self.queryset.all()` antes de usarlo: cada petición trabaja con un clon vacío. Si sobrescribes `get_queryset()`, no devuelvas `self.queryset` tal cual.

## De `Query` a SQL: `SQLCompiler`

Un QuerySet sabe *qué* quieres; el SQL lo escribe otro objeto:

- `QuerySet` (`models/query.py`): la API pública, la clonación, la caché y la conversión de filas a objetos.
- `Query` (`models/sql/query.py`): la descripción de la consulta, independiente de la base de datos: el árbol `where` (un `WhereNode`), los JOIN (`alias_map`), el orden, los límites (`low_mark`/`high_mark`), las anotaciones y la agrupación.
- `SQLCompiler` (`models/sql/compiler.py`): convierte un `Query` en `(sql, params)` para **una** conexión concreta.

Mira el árbol de condiciones de un filtro:

```python
qs = Libro.objects.filter(anio=2021, precio__lt=20)
where = qs.query.where
print(where.connector, [type(c).__name__ for c in where.children])  # => AND ['IntegerFieldExact', 'LessThan']
cond = where.children[1]
print(cond.lhs.target.name, cond.rhs)  # => precio 20
```

Cada condición es un objeto *lookup* (`IntegerFieldExact` es la variante de `Exact` que `IntegerField` registra para vigilar desbordamientos), con una columna (`Col`) a la izquierda y el valor a la derecha. El `Query` guarda **objetos**, no texto; el capítulo 9 entra en los *lookups*.

El compilador sale de la conexión, y cada *backend* puede tener su módulo de compiladores (`DatabaseOperations.compiler_module`): SQLite usa el genérico y PostgreSQL, `django.db.backends.postgresql.compiler`.

```python
compilador = qs.query.get_compiler(using="default")
print(type(compilador).__module__, type(compilador).__name__)  # => django.db.models.sql.compiler SQLCompiler
sentencia, params = compilador.as_sql()
print(sentencia)  # => SELECT "tienda_libro"."id", "tienda_libro"."titulo", "tienda_libro"."anio", "tienda_libro"."precio" FROM "tienda_libro" WHERE ("tienda_libro"."anio" = %s AND "tienda_libro"."precio" < %s) ORDER BY "tienda_libro"."titulo" ASC
print(params)  # => (2021, Decimal('20'))
```

`as_sql()` hace el trabajo en este orden:

1. `pre_sql_setup()` calcula las columnas del `SELECT` con `get_select()` (y `klass_info`, que dirá qué columnas son de qué modelo), el `ORDER BY`, la separación del `where` en `WHERE`, `HAVING` y `QUALIFY` (`split_having_qualify()`) y el `GROUP BY`.
2. Compila cada pieza con `self.compile(nodo)`.
3. Monta el `FROM` con sus JOIN (`get_from_clause()`), añade `LIMIT`/`OFFSET` y `FOR UPDATE` si toca.

`compile()` es donde entra la parte específica de cada base de datos:

```py
def compile(self, node):
    vendor_impl = getattr(node, "as_" + self.connection.vendor, None)
    if vendor_impl:
        sql, params = vendor_impl(self, self.connection)
    else:
        sql, params = node.as_sql(self, self.connection)
    return sql, params
```

Cada nodo (columna, *lookup*, función, agregado) sabe compilarse con `as_sql()` y puede tener variantes `as_sqlite`, `as_postgresql`, `as_mysql` u `as_oracle`. Los operadores, además, los define cada *backend* en una tabla (`DatabaseWrapper.operators`): `titulo__icontains="sol"` produce `LIKE %s ESCAPE '\'` en SQLite y `UPPER(...) LIKE UPPER(%s)` en PostgreSQL, sin que el `Query` cambie.

Fíjate en los parámetros: el SQL lleva `%s` y los valores viajan aparte hasta el *driver*. El ORM no mete los valores en el texto de la consulta, y eso te protege de la inyección SQL (capítulo 19). `str(qs.query)` sí los sustituye, pero solo para leerlo: el *docstring* de `Query.__str__` avisa de que las comillas no son fiables.

```python
print(str(Libro.objects.filter(titulo="Dune").query).split("WHERE ")[1])  # => "tienda_libro"."titulo" = Dune ORDER BY "tienda_libro"."titulo" ASC
```

Ni comillas alrededor de `Dune`. Para ver el SQL que llegó a la base de datos, usa `connection.queries` (con `DEBUG=True`) o `CaptureQueriesContext`.

!!! nota "Sin caché de compilación"
    SQLAlchemy guarda en caché el SQL compilado de cada forma de consulta (capítulo 12 de *SQLAlchemy y Pydantic*). Django no: cada evaluación de un QuerySet vuelve a llamar a `as_sql()`.

## De filas a objetos: los iterables

La última pieza es `_iterable_class`, que decide qué sale de cada fila. Por defecto es `ModelIterable`; `values()` la cambia por `ValuesIterable` (diccionarios), `values_list()` por `ValuesListIterable` (tuplas) o `FlatValuesListIterable` (con `flat=True`).

```python
print(Libro.objects.all()._iterable_class.__name__)  # => ModelIterable
print(Libro.objects.values_list("titulo", flat=True)._iterable_class.__name__)  # => FlatValuesListIterable
print(list(Libro.objects.filter(anio=1984).values("titulo", "precio")))  # => [{'titulo': 'Neuromante', 'precio': Decimal('9.50')}]
```

`ModelIterable.__iter__` encadena tres iteradores, como explica el comentario de `QuerySet.__iter__`:

1. `compiler.execute_sql()` ejecuta la consulta y lee las filas con `cursor.fetchmany()` en bloques de `GET_ITERATOR_CHUNK_SIZE` (100).
2. `compiler.results_iter()` aplica los **conversores** de cada columna (por ejemplo, el texto de SQLite a `Decimal`).
3. El bucle de `ModelIterable` llama a `Model.from_db()` por fila (capítulo 7), rellena las relaciones de `select_related` y las anotaciones y, en la 6.1, apunta a cada objeto la lista de sus "compañeros" si el *fetch mode* lo pide (capítulo 10).

Cuando no necesitas objetos, `values_list()` se ahorra el paso 3 entero: ni `__init__`, ni `_state`, ni señales `post_init`. Para exportar cien mil filas a CSV, la diferencia es grande.

## `iterator()`: cuando los resultados no caben en memoria

En la evaluación normal, `execute_sql` hace `return list(result)` (lee **todas** las filas) y `_fetch_all` construye **todos** los objetos en `_result_cache`. Un millón de filas son un millón de objetos vivos a la vez.

`iterator()` cambia dos cosas:

- **No usa la caché.** Devuelve un generador que entrega los objetos según se crean, sin guardarlos en `_result_cache`. Cuando terminas con uno, el recolector puede liberarlo.
- **Lee por bloques** (`chunked_fetch=True`). Pide un `connection.chunked_cursor()` y lee `chunk_size` filas cada vez (2000 por defecto).

```python
qs = Libro.objects.filter(anio__lt=2000)
with sql() as s:
    titulos = [libro.titulo for libro in qs.iterator(chunk_size=1)]
    titulos_otra_vez = [libro.titulo for libro in qs.iterator(chunk_size=1)]
print(titulos, len(s.lista), qs._result_cache)  # => ['Dune', 'Neuromante'] 2 None
```

Dos recorridos, dos consultas y la caché sigue vacía. Es el precio: si vas a recorrer los resultados dos veces, `iterator()` consulta dos veces.

Qué significa "por bloques" depende de la base de datos:

- **PostgreSQL**: `chunked_cursor()` crea un **cursor con nombre** del lado del servidor (`DECLARE ... CURSOR`), y el servidor envía las filas de `chunk_size` en `chunk_size`. Ni el *driver* ni Python tienen nunca todas las filas. En *autocommit*, Django lo crea `WITH HOLD` para que sobreviva al final de la transacción. Detrás de PgBouncer en modo *transaction pooling*, el siguiente `FETCH` puede caer en otra conexión del servidor, donde el cursor no existe; la documentación pide entonces envolver la iteración en `transaction.atomic()` o poner `DISABLE_SERVER_SIDE_CURSORS = True` en `DATABASES`, y con esto último vuelves a tener todas las filas en el *driver*.
- **SQLite y MySQL**: `chunked_cursor()` es un cursor normal (la implementación base devuelve `self.cursor()`). Django sigue leyendo con `fetchmany()` y sin caché, así que te ahorras la lista de objetos, pero el *driver* puede tener el resultado entero en memoria.

Con `prefetch_related()`, `iterator()` exige un `chunk_size` (si no, `ValueError`) y hace el *prefetch* bloque a bloque. Su versión async, `aiterator()`, cruza a un hilo por bloque con `sync_to_async`; en cambio, `async for libro in qs` llama a `__aiter__`, que hace `await sync_to_async(self._fetch_all)()`: carga **todo** y luego lo entrega. El capítulo 6 explica por qué el ORM async de Django es, por dentro, el síncrono en un hilo.

## Comparación con `select()` de SQLAlchemy

SQLAlchemy 2.x separa lo que Django junta en el QuerySet:

```py
stmt = select(Libro).where(Libro.anio >= 2000).order_by(Libro.titulo)  # descripción
libros = session.scalars(stmt).all()                                   # ejecución
```

| | Django `QuerySet` | SQLAlchemy `Select` |
|---|---|---|
| Inmutabilidad | cada método clona (`_chain`) | cada método clona (`@_generative`, `_generate()`) |
| ¿Sabe ejecutarse? | sí: iterar lo ejecuta | no: lo ejecuta una `Session` o `Connection` |
| Caché de resultados | sí, en `_result_cache` | no; el `Result` se consume una vez |
| Caché de SQL compilado | no | sí, por la forma de la sentencia |
| Identidad de objetos | ninguna | mapa de identidad de la sesión |
| Streaming | `iterator()` | `yield_per()` / `execution_options(stream_results=True)` |

Los dos son *builders* inmutables y árboles de objetos que un compilador recorre nodo a nodo (`as_sql` en Django, `visit_*` en SQLAlchemy). La diferencia está en quién ejecuta. Una sentencia de SQLAlchemy es un valor puro: nunca lanzará una consulta por accidente. Un QuerySet lleva el ejecutor dentro, así que un `{% if libros %}` en una plantilla o un `print` en un *log* lanzan SQL sin que se vea en la vista; y si consulta o no dos veces depende de si es el mismo objeto o un clon.

## Qué mirar al revisar código con QuerySets

Estos patrones lanzan consultas de más y son muy comunes en código generado por IA:

- **`if qs.count() > 0:` seguido de un `for` sobre `qs`**: dos consultas. O `exists()` si solo quieres saberlo, o evalúa una vez con `list()` y pregunta a la lista.
- **`len(qs)` para contar** sin usar después los objetos: trae todas las filas para contarlas. Usa `count()`.
- **`Libro.objects.filter(...)` repetido** en varios sitios de la misma función en lugar de guardar el QuerySet evaluado. Cada línea es un QuerySet nuevo y, por tanto, una consulta nueva.
- **`qs[0]` dos veces** sobre un QuerySet sin evaluar: dos consultas y dos objetos distintos.
- **`for x in qs:` sobre una tabla enorme**: todos los objetos a la vez en memoria. `iterator()` o, si no necesitas objetos, `values_list()`.
- **Un `get_queryset()` que devuelve `self.queryset` sin `.all()`**: la caché se compartiría entre peticiones.

## Resumen

- Los métodos que devuelven QuerySet (`filter`, `exclude`, `order_by`…) clonan con `_chain()`/`_clone()` y `Query.chain()`; el clon nace sin caché. Construir no ejecuta, pero sí valida los nombres de campos.
- Un QuerySet se evalúa al iterar, con `len()`, `bool()`, *pickle* o un *slice* con paso; todos pasan por `_fetch_all()`, que guarda todos los objetos en `_result_cache`.
- `count()`, `exists()`, `get()`, `first()` y `aggregate()` no llenan la caché; `count()` y `exists()` la usan si ya está llena, y si no lanzan su propia consulta.
- La caché es una foto: `qs.all()` crea un clon que vuelve a consultar. Por eso las vistas genéricas y DRF clonan el `queryset` de clase en cada petición.
- `Query` describe la consulta como un árbol de objetos; `SQLCompiler.as_sql()` lo convierte en `(sql, params)` para una conexión, y `compile()` elige `as_<vendor>()` o `as_sql()` en cada nodo. Los valores van siempre aparte, como parámetros.
- `iterator()` no usa la caché y lee por bloques; solo en PostgreSQL (cursores con nombre) evita de verdad tener todas las filas en el cliente.
- Frente a SQLAlchemy: ambos son *builders* inmutables compilados por un *visitor*, pero el QuerySet se ejecuta solo y cachea resultados, y no cachea el SQL compilado.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Cuántas consultas lanza este código y por qué? <code>qs = Libro.objects.all(); a = qs.first(); b = list(qs); c = qs.first()</code></summary>

Dos, y la respuesta depende de un detalle de `first()`:

```py
def first(self):
    if self.ordered or not self.query.default_ordering:
        queryset = self
    else:
        queryset = self.order_by("pk")
    for obj in queryset[:1]:
        return obj
```

El primer `first()` corta `qs` sin evaluar: `__getitem__` crea un clon con `LIMIT 1` y lanza la primera consulta, sin llenar la caché de `qs`. `list(qs)` lanza la segunda y llena la caché. En el segundo `first()`, `qs` está ordenado (por el `ordering` de `Meta`), así que `queryset` es el propio `qs`, y `qs[:1]` con la caché llena corta la lista en memoria: sin consulta.

```python
qs = Libro.objects.all()
with sql() as s:
    a = qs.first()
    b = list(qs)
    c = qs.first()
print(len(s.lista), a == c)  # => 2 True
```

Si el modelo no tuviera `ordering` y no llamaras a `order_by()`, `first()` haría `self.order_by("pk")`, un **clon** sin caché, y serían tres consultas. Es un buen ejemplo de por qué no conviene razonar "de memoria" sobre la caché: mídelo con `CaptureQueriesContext` o `assertNumQueries` (capítulo 25).
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una función <code>sql_de(qs)</code> que devuelva el SQL y los parámetros de un QuerySet usando el compilador, y úsala para comprobar que <code>exclude()</code> genera un <code>NOT</code>.</summary>

Basta con pedir el compilador de la conexión del QuerySet (`qs.db`) y llamar a `as_sql()`:

```python
def sql_de(qs):
    return qs.query.get_compiler(using=qs.db).as_sql()

sentencia, params = sql_de(Libro.objects.exclude(anio=2021).order_by())
print(sentencia.split("WHERE ")[1])  # => NOT ("tienda_libro"."anio" = %s)
print(params)  # => (2021,)
```

`order_by()` sin argumentos quita el orden de `Meta`, por eso no hay `ORDER BY`. `exclude()` añade `~Q(...)`, un `WhereNode` con `negated=True` que se compila como `NOT (...)`. Y `as_sql()` no ejecuta nada: es lo que hace `str(qs.query)`, pero sin sustituir los parámetros.
</details>

<details class="ej" markdown="1">
<summary>3. Un comando de gestión exporta todos los pedidos a CSV con <code>for p in Pedido.objects.all(): escribir(p.id, p.total, p.fecha)</code> y el proceso muere por memoria con diez millones de filas en PostgreSQL. ¿Qué cambias?</summary>

El bucle evalúa el QuerySet con `_fetch_all()`: diez millones de filas en el *driver* y diez millones de objetos en `_result_cache`. Dos cambios:

```py
filas = Pedido.objects.order_by("pk").values_list("id", "total", "fecha")
for id_, total, fecha in filas.iterator(chunk_size=5000):
    escribir(id_, total, fecha)
```

- `iterator()` evita la caché y, en PostgreSQL, usa un cursor con nombre: el servidor entrega las filas de 5000 en 5000 y la memoria se mantiene plana.
- `values_list()` se salta la construcción de objetos (`from_db`, `_state`, `post_init`), que en una exportación es casi todo el coste de Python.

Si tienes `DISABLE_SERVER_SIDE_CURSORS = True` (por PgBouncer), no hay cursor con nombre y el *driver* vuelve a cargarlo todo; entonces recorre por rangos de clave primaria (`filter(pk__gt=ultimo)[:5000]` en un bucle, con `order_by("pk")`), que funciona con cualquier configuración.
</details>
