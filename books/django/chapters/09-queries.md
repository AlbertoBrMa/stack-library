# Consultas

En el capítulo 8 viste que un QuerySet guarda un `Query` y que el `Query` guarda **objetos**, no texto: *lookups*, columnas, expresiones. Este capítulo trata de esos objetos. Qué pasa cuando escribes `fecha__year=2026`, por qué `F("total")` no es un valor sino una columna, cómo se combinan condiciones con `Q`, qué SQL sale de `annotate()` y por qué un `Count` puede devolver el triple de lo que debería.

Todo lo que se puede poner en una consulta de Django es una **expresión**: un objeto con `resolve_expression()` (que lo ata a un `Query` concreto) y `as_sql()` (que lo convierte en SQL). Los *lookups*, los *transforms*, `F`, los agregados, `Subquery` y las funciones de ventana son casos de lo mismo. Cuando lo veas así, escribir uno propio deja de ser magia. Los ficheros de referencia son `django/db/models/lookups.py`, `expressions.py`, `aggregates.py`, `query_utils.py` y `sql/query.py`.

## Preparar el entorno

Arranque habitual (capítulo 7), con tres modelos: clientes, sus pedidos y sus reseñas. La función `ejecutar()` evalúa un QuerySet y devuelve las filas y el SQL que llegó a la base de datos.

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

from datetime import date
from decimal import Decimal
from django.db import connection, models
from django.test.utils import CaptureQueriesContext

class Cliente(models.Model):
    nombre = models.CharField(max_length=50)
    ciudad = models.CharField(max_length=50)

    class Meta:
        app_label = "tienda"

class Pedido(models.Model):
    cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE, related_name="pedidos")
    total = models.DecimalField(max_digits=8, decimal_places=2)
    pagado = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    fecha = models.DateField()

    class Meta:
        app_label = "tienda"

class Resena(models.Model):
    cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE, related_name="resenas")
    puntos = models.PositiveSmallIntegerField()

    class Meta:
        app_label = "tienda"

with connection.schema_editor() as editor:
    for modelo in (Cliente, Pedido, Resena):
        editor.create_model(modelo)

ana, bea, carlos, dani = [
    Cliente.objects.create(nombre=n, ciudad=c)
    for n, c in [("Ana", "Madrid"), ("Bea", "Sevilla"), ("Carlos", "Madrid"), ("Dani", "Bilbao")]
]
for cliente, total, pagado, fecha in [
    (ana, 30, 30, date(2026, 1, 10)), (ana, 50, 0, date(2026, 3, 5)), (ana, 20, 20, date(2026, 3, 20)),
    (bea, 100, 40, date(2026, 2, 1)), (carlos, 15, 15, date(2026, 3, 11)), (carlos, 45, 0, date(2026, 3, 28)),
]:
    Pedido.objects.create(cliente=cliente, total=total, pagado=pagado, fecha=fecha)
for cliente, puntos in [(ana, 5), (ana, 4), (bea, 3)]:
    Resena.objects.create(cliente=cliente, puntos=puntos)

def ejecutar(qs):
    with CaptureQueriesContext(connection) as ctx:
        filas = list(qs)
    return filas, ctx.captured_queries[-1]["sql"]
```

## De `fecha__year=2026` a SQL: *lookups* y *transforms*

Una clave como `cliente__ciudad__iexact` es una ruta separada por `__`. `Query.solve_lookup_type()` la parte y `names_to_path()` recorre los trozos mientras sean **campos** (`cliente` añade un JOIN y sigue en `Cliente`; `ciudad` es un campo). Lo que sobra son *lookups* y *transforms*, y de ellos se encarga `Query.build_lookup()`:

```py
*transforms, lookup_name = lookups or ["exact"]
for name in transforms:
    lhs = self.try_transform(lhs, name, lookups)
lookup_class = lhs.get_lookup(lookup_name)
```

- Si no hay nada después del campo, el *lookup* es `exact`.
- Los trozos intermedios son *transforms*: funciones sobre la columna (`year`, `lower`, `date`…).
- El último se busca primero como *lookup* (una comparación: `exact`, `gt`, `in`…) y, si no existe, como *transform* seguido de `exact`. Por eso `fecha__year=2026` funciona sin `__exact`.

`get_lookup()` y `get_transform()` vienen de `RegisterLookupMixin` y miran un registro por clase de campo: `DateField` registra `year`, `month`…; `CharField`, `icontains`, `startswith`…

```python
mes = Pedido.objects.filter(fecha__year=2026, fecha__month=3).order_by().values_list("id", flat=True)
filas, sql = ejecutar(mes)
print(filas)  # => [2, 3, 5, 6]
print(sql.split("WHERE ")[1])  # => (django_date_extract('month', "tienda_pedido"."fecha") = 3 AND "tienda_pedido"."fecha" BETWEEN '2026-01-01' AND '2026-12-31')
```

Las dos condiciones no son simétricas. `month` se compila como una función sobre la columna (`django_date_extract` la registra en Python el *backend* de SQLite). `year`, en cambio, se reescribe como un `BETWEEN` (`YearLookup.year_lookup_bounds`), porque una función sobre la columna impide usar un índice normal sobre `fecha` y un rango no.

Dos reglas de `build_lookup` que conviene conocer:

- `filter(campo=None)` se convierte en `IS NULL`. Cualquier otro *lookup* con `None` (`campo__gt=None`) lanza `ValueError: Cannot use None as a query value`.
- Si el lado derecho es un QuerySet, se convierte en subconsulta: `filter(cliente__in=Cliente.objects.filter(ciudad="Madrid"))` es **una** consulta con `IN (SELECT ...)`, no dos.

## Un *lookup* y un *transform* propios

Un *lookup* es una clase con `lookup_name` y un `as_sql()` que compila sus dos lados. Django no trae "distinto de" como *lookup* (se usa `exclude()`), pero escribirlo son seis líneas:

```python
from django.db.models import Field, Lookup

@Field.register_lookup
class Distinto(Lookup):
    lookup_name = "ne"

    def as_sql(self, compiler, connection):
        lhs, lhs_params = self.process_lhs(compiler, connection)
        rhs, rhs_params = self.process_rhs(compiler, connection)
        return f"{lhs} <> {rhs}", (*lhs_params, *rhs_params)

filas, sql = ejecutar(Cliente.objects.filter(ciudad__ne="Madrid").values_list("nombre", flat=True))
print(filas)  # => ['Bea', 'Dani']
print(sql.split("WHERE ")[1])  # => "tienda_cliente"."ciudad" <> 'Madrid'
```

`process_lhs()` compila la columna (con sus *transforms*); `process_rhs()` prepara el valor con el campo y devuelve `%s` con el parámetro aparte: tú decides la forma, y los valores nunca entran en el texto (el `'Madrid'` que ves lo pone el *backend* al registrar la consulta). Registrado en `Field`, vale para todos los campos.

Un *transform* es una `Func` con `lookup_name`. Muchas funciones de `django.db.models.functions` ya lo son, aunque no estén registradas. `Lower` tiene `lookup_name = "lower"`, así que basta registrarlo:

```python
from django.db.models import CharField
from django.db.models.functions import Lower

CharField.register_lookup(Lower)
filas, sql = ejecutar(Cliente.objects.filter(nombre__lower__startswith="c").values_list("nombre", flat=True))
print(filas)  # => ['Carlos']
print(sql.split("WHERE ")[1])  # => LOWER("tienda_cliente"."nombre") LIKE 'c%' ESCAPE '\'
```

La cadena se lee de izquierda a derecha: `nombre`, luego `LOWER(nombre)`, luego `LIKE 'c%'` sobre el resultado. Esto es lo que te permite, en PostgreSQL, crear un índice funcional sobre `LOWER(nombre)` (con `Meta.indexes` e `Index(Lower("nombre"), ...)`) y que la consulta lo use.

!!! nota "Registro global"
    `register_lookup` modifica la **clase** del campo para todo el proceso. En una aplicación, hazlo una vez en `AppConfig.ready()` (capítulo 2). En tests, `django.test.utils.register_lookup` es un gestor de contexto que lo registra y lo quita al salir.

## `F`: una columna, no un valor

`filter(pagado__lt=100)` compara con una constante. Para comparar dos columnas de la misma fila, el lado derecho tiene que ser una referencia:

```python
from django.db.models import F

pendientes = Pedido.objects.filter(pagado__lt=F("total")).values_list("id", flat=True)
filas, sql = ejecutar(pendientes)
print(filas)  # => [2, 4, 6]
print(sql.split("WHERE ")[1])  # => "tienda_pedido"."pagado" < ("tienda_pedido"."total")
```

`F` es casi vacía: guarda un nombre. Su `resolve_expression()` es una línea, `return query.resolve_ref(self.name, ...)`, que busca el nombre en el `Query` (siguiendo JOIN si hay `__`) y devuelve una columna (`Col`). Por eso `F` no sabe nada hasta que la usas en una consulta concreta.

`F` hereda de `Combinable`, que define `+`, `-`, `*`, `/` y compañía para producir `CombinedExpression`. Con eso puedes calcular en la base de datos:

```python
from django.db.models import DecimalField, ExpressionWrapper

deuda = ExpressionWrapper(F("total") - F("pagado"), output_field=DecimalField())
filas, sql = ejecutar(Pedido.objects.annotate(deuda=deuda).filter(deuda__gt=0).values_list("id", "deuda"))
print(filas)  # => [(2, Decimal('50')), (4, Decimal('60')), (6, Decimal('45'))]
```

`ExpressionWrapper` fija el tipo del resultado (`output_field`), que decide el conversor y los *lookups* disponibles. Hace falta al mezclar tipos, y el error `Expression contains mixed types` te lo recordará. El uso más importante de `F` está en las escrituras: `update(stock=F("stock") - 1)` evita la actualización perdida (capítulo 11).

## `Q`: condiciones que se combinan

Los argumentos de `filter()` se unen siempre con `AND`. Para `OR`, `NOT` o condiciones que se construyen por partes, está `Q`. Es un nodo de árbol (`django.utils.tree.Node`) con un conector, una lista de hijos y un indicador de negación:

```python
from django.db.models import Q

q = (Q(ciudad="Madrid") | Q(nombre__startswith="B")) & ~Q(nombre="Carlos")
print(q.connector, len(q.children), q.children[1].negated)  # => AND 2 True

filas, sql = ejecutar(Cliente.objects.filter(q).values_list("nombre", flat=True))
print(filas)  # => ['Ana', 'Bea']
print(sql.split("WHERE ")[1])  # => (("tienda_cliente"."ciudad" = 'Madrid' OR "tienda_cliente"."nombre" LIKE 'B%' ESCAPE '\') AND NOT ("tienda_cliente"."nombre" = 'Carlos'))
```

`|`, `&` y `~` solo construyen un árbol nuevo. Al filtrar, `Query.add_q()` lo recorre y convierte cada hoja en un *lookup* con `build_filter()`; el árbol de `Q` se traduce casi uno a uno en el `WhereNode` del capítulo 8.

Donde `Q` brilla es en los filtros dinámicos, típicos de un *endpoint* de búsqueda:

```python
import operator
from functools import reduce

def buscar(texto, ciudades):
    condiciones = [Q(ciudad=c) for c in ciudades]
    qs = Cliente.objects.filter(nombre__icontains=texto)
    if condiciones:
        qs = qs.filter(reduce(operator.or_, condiciones))
    return list(qs.values_list("nombre", flat=True))

print(buscar("a", ["Madrid", "Bilbao"]))  # => ['Ana', 'Carlos', 'Dani']
print(buscar("e", []))  # => ['Bea']
```

Los valores del usuario van siempre como parámetros. Lo que **no** debes hacer es tomar de él los nombres de campo (`Q(**{request.GET["campo"]: valor})`): podría filtrar por `usuario__password__startswith` y adivinar *hashes* carácter a carácter.

## Expresiones: el árbol común

`F`, `Q` dentro de `When`, los *lookups*, `Value`, `Func`, los agregados: todos heredan de `BaseExpression` (directamente o a través de `Expression`, `Func` o `Lookup`). El contrato es corto:

- `resolve_expression(query, ...)`: devuelve una copia resuelta contra un `Query` (nombres a columnas, JOIN añadidos).
- `as_sql(compiler, connection)`: devuelve `(sql, params)`. Puede haber variantes `as_postgresql`, `as_sqlite`… (capítulo 8).
- `get_source_expressions()`: los hijos, para que Django recorra el árbol.
- `output_field`: el tipo del resultado.

Con `Func` basta con dar el nombre de la función SQL y una plantilla, si hace falta:

```python
from django.db.models import Case, Func, Value, When

class Redondear(Func):
    function = "ROUND"
    template = "%(function)s(%(expressions)s, 0)"

filas, sql = ejecutar(
    Pedido.objects.annotate(
        tramo=Case(When(total__gte=50, then=Value("alto")), default=Value("bajo")),
        iva=Redondear(F("total") * Decimal("0.21"), output_field=DecimalField()),
    ).filter(cliente=ana).values_list("total", "tramo", "iva")
)
print(filas)  # => [(Decimal('30.00'), 'bajo', Decimal('6')), (Decimal('50.00'), 'alto', Decimal('11')), (Decimal('20.00'), 'bajo', Decimal('4'))]
```

Ojo con la aritmética en SQLite: guarda `30.00` como el entero `30`, así que `F("total") / 7` hace división **entera** y da `Decimal('4')`. En PostgreSQL, con una columna `numeric`, daría `4.2857…`. Prueba estas expresiones contra la base de datos de producción, no solo contra la de los tests.

`Case`/`When` produce un `CASE WHEN ... THEN ... ELSE ... END`; cada `When` acepta las mismas condiciones que `filter()`.

## `aggregate()` y `annotate()`

Las dos aceptan agregados (`Count`, `Sum`, `Avg`, `Max`, `Min`, `StringAgg`…), pero producen cosas distintas. `aggregate()` resume **todo** el QuerySet en un diccionario y ejecuta en el acto:

```python
from django.db.models import Avg, Count, Sum

print(Pedido.objects.aggregate(suma=Sum("total"), media=Avg("total")))  # => {'suma': Decimal('260'), 'media': Decimal('43.3333333333333')}
```

Un detalle: el alias no puede coincidir con un campo que usa otro agregado. `aggregate(total=Sum("total"), media=Avg("total"))` lanza `FieldError: Cannot compute Avg('total'): 'total' is an aggregate`, porque el nombre `total` pasa a referirse al agregado.

`annotate()` añade un valor **por fila**. Si el valor es un agregado sobre una relación, Django añade el JOIN y un `GROUP BY` por todas las columnas del modelo:

```python
filas, sql = ejecutar(Cliente.objects.annotate(n=Count("pedidos")).values_list("nombre", "n"))
print(filas)  # => [('Ana', 3), ('Bea', 1), ('Carlos', 2), ('Dani', 0)]
print(sql)  # => SELECT "tienda_cliente"."nombre" AS "nombre", COUNT("tienda_pedido"."id") AS "n" FROM "tienda_cliente" LEFT OUTER JOIN "tienda_pedido" ON ("tienda_cliente"."id" = "tienda_pedido"."cliente_id") GROUP BY "tienda_cliente"."id", 1, "tienda_cliente"."ciudad"
```

`LEFT OUTER JOIN` para que Dani salga con 0. Y si pones `values()` **antes** de `annotate()`, cambias el agrupamiento: se agrupa por los campos de `values()`.

```python
por_ciudad = Pedido.objects.values("cliente__ciudad").annotate(gasto=Sum("total")).order_by("cliente__ciudad")
print([(f["cliente__ciudad"], f["gasto"]) for f in por_ciudad])  # => [('Madrid', Decimal('160')), ('Sevilla', Decimal('100'))]
```

## La trampa de los JOIN con agregados

Ahora pide dos agregados sobre **dos relaciones distintas** a la vez:

```python
qs = Cliente.objects.annotate(n=Count("pedidos"), r=Count("resenas")).values_list("nombre", "n", "r")
filas, sql = ejecutar(qs)
print(filas)  # => [('Ana', 6, 6), ('Bea', 1, 1), ('Carlos', 2, 0), ('Dani', 0, 0)]
```

Ana tiene 3 pedidos y 2 reseñas, y el resultado dice 6 y 6. El SQL lo explica: Django une `tienda_pedido` **y** `tienda_resena` a `tienda_cliente` en la misma consulta, y el `JOIN` produce el producto cartesiano: cada uno de los 3 pedidos de Ana se combina con cada una de sus 2 reseñas, 6 filas, y `COUNT` cuenta filas. La documentación de Django lo reconoce: combinar varias agregaciones sobre relaciones multivaluadas da resultados incorrectos, y no lo corrige por ti.

Para `Count` hay un arreglo barato, `distinct=True`, que cuenta ids distintos:

```python
qs = Cliente.objects.annotate(n=Count("pedidos", distinct=True), r=Count("resenas", distinct=True))
print(list(qs.values_list("nombre", "n", "r")))  # => [('Ana', 3, 2), ('Bea', 1, 1), ('Carlos', 2, 0), ('Dani', 0, 0)]
```

Para `Sum` no sirve: `Sum("pedidos__total")` junto a `Count("resenas")` da 200 para Ana en lugar de 100, y `Sum(..., distinct=True)` sumaría valores distintos, de modo que dos pedidos de 50 contarían como uno. El arreglo general es calcular cada agregado en su propia **subconsulta**, que no multiplica filas. Es lo que viene a continuación.

## `Subquery`, `OuterRef` y `Exists`

Una subconsulta correlacionada es un QuerySet que se refiere a la fila de la consulta exterior. Esa referencia es `OuterRef("pk")`: una `F` que, al resolverse, no busca el nombre en la consulta interior, sino que se convierte en `ResolvedOuterRef` y se resuelve después contra la exterior.

```python
from django.db.models import Exists, OuterRef, Subquery

ultimo = Pedido.objects.filter(cliente=OuterRef("pk")).order_by("-fecha").values("fecha")[:1]
filas, sql = ejecutar(Cliente.objects.annotate(ultimo=Subquery(ultimo)).values_list("nombre", "ultimo"))
print(filas[0], filas[3])  # => ('Ana', datetime.date(2026, 3, 20)) ('Dani', None)
print(sql)  # => SELECT "tienda_cliente"."nombre" AS "nombre", (SELECT "U0"."fecha" AS "fecha" FROM "tienda_pedido" "U0" WHERE "U0"."cliente_id" = ("tienda_cliente"."id") ORDER BY 1 DESC LIMIT 1) AS "ultimo" FROM "tienda_cliente"
```

La subconsulta tiene que devolver **una columna** (`values("fecha")`) y, en un `annotate`, **una fila** (`[:1]`). Django renombra sus tablas con el prefijo `U` para que no choquen con las de fuera.

Con eso, la trampa del apartado anterior se arregla así: cada agregado en su subconsulta, agrupada por cliente.

```python
from django.db.models.functions import Coalesce

def suma_por_cliente(modelo, campo):
    return Subquery(
        modelo.objects.filter(cliente=OuterRef("pk"))
        .values("cliente")               # agrupa por cliente
        .annotate(s=Sum(campo))
        .values("s")
    )

qs = Cliente.objects.annotate(
    gasto=Coalesce(suma_por_cliente(Pedido, "total"), Value(0), output_field=DecimalField()),
    r=Count("resenas"),
)
print(list(qs.values_list("nombre", "gasto", "r")))  # => [('Ana', Decimal('100'), 2), ('Bea', Decimal('100'), 1), ('Carlos', Decimal('60'), 0), ('Dani', Decimal('0'), 0)]
```

Solo queda un JOIN (el de reseñas), así que ya no hay multiplicación. `Coalesce` convierte el `NULL` de Dani en 0.

`Exists` es la subconsulta para filtrar: "clientes con algún pedido pendiente".

```python
pendiente = Pedido.objects.filter(cliente=OuterRef("pk"), pagado__lt=F("total"))
filas, sql = ejecutar(Cliente.objects.filter(Exists(pendiente)).values_list("nombre", flat=True))
print(filas)  # => ['Ana', 'Bea', 'Carlos']
print(sql.split("WHERE ", 1)[1])  # => EXISTS(SELECT 1 AS "a" FROM "tienda_pedido" "U0" WHERE ("U0"."cliente_id" = ("tienda_cliente"."id") AND "U0"."pagado" < ("U0"."total")) LIMIT 1)
```

La alternativa ingenua, `filter(pedidos__pagado__lt=F("pedidos__total"))`, hace un JOIN y repite a Ana por cada pedido pendiente. `Exists` no duplica filas y puede parar en la primera coincidencia.

## Funciones de ventana

Una función de ventana calcula un valor por fila mirando un grupo de filas relacionadas, **sin** colapsarlas como hace `GROUP BY`. "El pedido más caro de cada cliente" es el caso típico:

```python
from django.db.models import Window
from django.db.models.functions import Rank

ranking = Window(Rank(), partition_by="cliente", order_by=F("total").desc())
qs = Pedido.objects.annotate(puesto=ranking).filter(puesto=1).values_list("cliente__nombre", "total")
filas, sql = ejecutar(qs)
print(filas)  # => [('Ana', Decimal('50.00')), ('Bea', Decimal('100.00')), ('Carlos', Decimal('45.00'))]
print(sql)  # => SELECT "cliente__nombre", "total" FROM ( SELECT * FROM ( SELECT "tienda_cliente"."nombre" AS "cliente__nombre", "tienda_pedido"."total" AS "total", RANK() OVER (PARTITION BY "tienda_pedido"."cliente_id" ORDER BY "tienda_pedido"."total" DESC) AS "qual0" FROM "tienda_pedido" INNER JOIN "tienda_cliente" ON ("tienda_pedido"."cliente_id" = "tienda_cliente"."id") ) "qualify" WHERE "qual0" = 1 ) "qualify_mask"
```

SQL no deja filtrar por una función de ventana en el `WHERE` de la misma consulta, porque se calcula después. Algunas bases de datos tienen la cláusula `QUALIFY` para eso, pero Django no la usa con ningún *backend*: desde la 4.2 la emula: al ver un filtro sobre una anotación con ventana, el compilador separa esa parte del `where` (el `split_having_qualify()` del capítulo 8), envuelve la consulta en una subconsulta (`"qualify"`) y aplica el filtro fuera; una tercera capa (`"qualify_mask"`) deja solo las columnas que pediste, sin la columna auxiliar `qual0`. Antes de la 4.2 tenías que escribir esa subconsulta a mano.

## Comparación con SQLAlchemy

En *SQLAlchemy y Pydantic* (capítulos 12 y 19) escribías lo mismo con otra gramática:

| Django | SQLAlchemy |
|---|---|
| `filter(total__gte=50)` | `where(Pedido.total >= 50)` |
| `F("total")` | `Pedido.total` (el atributo de clase ya es una columna) |
| `Q(a) \| Q(b)`, `~Q(a)` | `or_(a, b)`, `not_(a)` |
| `annotate(n=Count("pedidos"))` | `select(Cliente, func.count(Pedido.id)).outerjoin(...).group_by(Cliente.id)` |
| `Subquery(qs.values("x")[:1])` con `OuterRef` | `select(...).scalar_subquery()` con correlación automática |
| `Exists(qs)` | `exists().where(...)` |
| `Window(Rank(), partition_by=...)` | `func.rank().over(partition_by=...)` |

La diferencia de fondo es quién decide los JOIN. En SQLAlchemy los escribes (`join`, `outerjoin`) y ves en el código que hay dos tablas multiplicando filas. En Django, los JOIN salen implícitos de las rutas con `__`, y por eso la trampa del apartado anterior es tan fácil de pisar: `Count("pedidos")` y `Count("resenas")` parecen dos cosas independientes y no lo son.

## Qué mirar al revisar consultas

- **Varios agregados sobre relaciones multivaluadas distintas en el mismo `annotate()`**: resultados multiplicados. `distinct=True` para `Count`, subconsultas para lo demás.
- **Bucles de Python que suman o cuentan** (`sum(p.total for p in cliente.pedidos.all())`): una consulta por cliente y todas las filas en memoria. Un `annotate` o `aggregate` lo hace en la base de datos.
- **`extra()` o `RawSQL` con *f-strings***: inyección SQL. Si necesitas SQL a medida, una `Func` o un *lookup* propio mantienen los valores como parámetros (capítulo 19).
- **Nombres de campo tomados de la petición** en `filter(**kwargs)` u `order_by(request.GET["orden"])`: valida contra una lista cerrada.
- **`fecha__month`, `nombre__lower` y similares en tablas grandes**: una función sobre la columna no usa un índice normal; mira el SQL y considera un índice funcional.
- **`filter(relacion__x=..., relacion__y=...)` frente a dos `filter()` encadenados**: sobre relaciones multivaluadas no significan lo mismo. En un solo `filter()`, las dos condiciones se aplican al **mismo** objeto relacionado; en dos, cada una puede cumplirla uno distinto (Django añade un segundo JOIN).

## Resumen

- Una ruta `a__b__c` se resuelve en campos (con JOIN) hasta que se acaban; lo que sobra son *transforms* y, al final, un *lookup* (por defecto `exact`). `None` con `exact` es `IS NULL`.
- *Lookups* y *transforms* se registran por clase de campo con `register_lookup`; un *transform* es una `Func` con `lookup_name`.
- `F` es una referencia a una columna que se resuelve contra el `Query`; con `+`, `-`, `*` y `/` crea expresiones que se calculan en la base de datos.
- `Q` es un árbol (`tree.Node`) que se combina con `|`, `&` y `~`; ideal para filtros dinámicos, nunca con nombres de campo del usuario.
- Todo es una expresión con `resolve_expression()` y `as_sql()`.
- `aggregate()` devuelve un diccionario; `annotate()` añade un valor por fila con JOIN y `GROUP BY`. Varios agregados sobre relaciones multivaluadas distintas multiplican filas.
- `Subquery` y `OuterRef` permiten agregados correlacionados sin JOIN; `Exists` filtra sin duplicar filas.
- Desde la 4.2, filtrar por una función de ventana funciona: Django envuelve la consulta y filtra fuera.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué <code>Pedido.objects.filter(fecha__year=2026)</code> puede usar un índice sobre <code>fecha</code> y <code>filter(fecha__month=3)</code> no?</summary>

`YearLookup` calcula los límites del año con `year_lookup_bounds()` y genera `"fecha" BETWEEN '2026-01-01' AND '2026-12-31'`: la columna queda "desnuda" y el planificador puede recorrer el índice por rango.

`month` se compila como `EXTRACT(MONTH FROM "fecha")` en PostgreSQL (`django_date_extract` en SQLite): la condición se aplica al resultado de una función, y un índice que ordena fechas no ordena meses. Si la consulta es frecuente, crea un índice funcional (`Index(ExtractMonth("fecha"), name=...)` en `Meta.indexes`) o, mejor, reformúlala como rango (`fecha__gte=date(2026, 3, 1), fecha__lt=date(2026, 4, 1)`).
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un <em>lookup</em> <code>entre</code> que acepte una tupla <code>(a, b)</code> y genere <code>a &lt;= campo AND campo &lt; b</code> (intervalo semiabierto). Pruébalo con <code>total__entre=(20, 50)</code>.</summary>

El lado derecho es una tupla, así que no conviene pasarlo por `process_rhs` (que esperaría un solo valor). Se preparan los dos extremos con el campo de la izquierda y se devuelven como parámetros:

```python
@Field.register_lookup
class Entre(Lookup):
    lookup_name = "entre"
    prepare_rhs = False

    def as_sql(self, compiler, connection):
        lhs, lhs_params = self.process_lhs(compiler, connection)
        campo = self.lhs.output_field
        a, b = (campo.get_db_prep_value(v, connection) for v in self.rhs)
        return f"({lhs} >= %s AND {lhs} < %s)", (*lhs_params, a, *lhs_params, b)

filas, sql = ejecutar(Pedido.objects.filter(total__entre=(20, 50)).order_by("id").values_list("id", flat=True))
print(filas)  # => [1, 3, 6]
print(sql.split("WHERE ")[1])  # => ("tienda_pedido"."total" >= '20' AND "tienda_pedido"."total" < '50') ORDER BY 1 ASC
```

`prepare_rhs = False` evita que Django pase la tupla por `get_prep_value` del campo, que fallaría. Los parámetros del lado izquierdo se repiten porque `{lhs}` aparece dos veces (con un *transform* podría tenerlos). Y el `'20'` entre comillas sale de `get_db_prep_value`, que en SQLite convierte los `Decimal` en texto: por eso conviene preparar los valores con el campo y no pasarlos tal cual.
</details>

<details class="ej" markdown="1">
<summary>3. Un <em>endpoint</em> de informes devuelve, por cliente, el número de pedidos, el gasto total y la media de puntos de sus reseñas. Las cifras de gasto salen infladas para algunos clientes. ¿Qué ha pasado y cómo lo arreglas?</summary>

Casi seguro que la consulta es algo como:

```py
Cliente.objects.annotate(
    n=Count("pedidos"), gasto=Sum("pedidos__total"), media=Avg("resenas__puntos"),
)
```

Dos relaciones multivaluadas en el mismo `annotate()` generan dos `LEFT OUTER JOIN`, y cada pedido se repite tantas veces como reseñas tenga el cliente. `n` y `gasto` se multiplican; los clientes con cero o una reseña salen bien, y por eso el error parece intermitente. (`Avg` sale bien por casualidad: todas las reseñas se repiten el mismo número de veces.) El arreglo es dejar una sola relación en el JOIN y sacar el resto a subconsultas:

```python
qs = Cliente.objects.annotate(
    n=Count("pedidos", distinct=True),
    gasto=Coalesce(suma_por_cliente(Pedido, "total"), Value(0), output_field=DecimalField()),
    media=Subquery(
        Resena.objects.filter(cliente=OuterRef("pk")).values("cliente").annotate(m=Avg("puntos")).values("m")
    ),
).order_by("id")
print([(c.nombre, c.n, c.gasto, c.media) for c in qs])  # => [('Ana', 3, Decimal('100'), 4.5), ('Bea', 1, Decimal('100'), 3.0), ('Carlos', 2, Decimal('60'), None), ('Dani', 0, Decimal('0'), None)]
```

Y añade un test con un cliente con **varios** pedidos y **varias** reseñas: con un pedido y una reseña por cliente, la consulta mala pasa todos los tests.
</details>
