# Del objeto Python al SQL

Cuando escribes `select(usuarios).where(usuarios.c.edad >= 18)`, no estás ejecutando nada ni generando texto: estás construyendo un **árbol de objetos** que describe una sentencia. Ese árbol se convierte en SQL más tarde, al ejecutarlo, y el SQL que sale depende de la base de datos: `?` en SQLite, `%(edad_1)s::INTEGER` en PostgreSQL con psycopg. Entre medias hay una caché que evita repetir el trabajo y un mecanismo de parámetros que es la razón por la que el código de SQLAlchemy no sufre inyección SQL… salvo cuando te lo saltas.

Este capítulo recorre ese camino: la sobrecarga de operadores que construye el árbol, el compilador de cada dialecto, los parámetros enlazados, la caché de compilación y `text()` y `tstring()`. Es la base para entender el SQL que genera el ORM (parte III).

## El árbol de expresiones

Empieza con una tabla de Core (los detalles de `Table` y `Column`, en el capítulo 13) y una comparación:

```python
from sqlalchemy import (
    Column, Integer, MetaData, String, Table, and_, create_engine, event, exc,
    insert, select, text,
)
from sqlalchemy.dialects import postgresql, sqlite

md = MetaData()
usuarios = Table(
    "usuarios", md,
    Column("id", Integer, primary_key=True),
    Column("nombre", String(50)),
    Column("edad", Integer),
)

expr = usuarios.c.nombre == "Ana"
print(type(expr).__name__)  # => BinaryExpression
print(type(expr.left).__name__, type(expr.right).__name__)  # => Column BindParameter
print(expr.right.value, expr.right.type)  # => Ana VARCHAR(50)
print(expr.operator.__name__)  # => eq
```

`==` no devuelve `True` ni `False`: devuelve un `BinaryExpression` con tres piezas, la columna a la izquierda, un **`BindParameter`** con el valor a la derecha y el operador (`operator.eq`, el mismo de la biblioteca estándar). Fíjate en el tipo del parámetro: `VARCHAR(50)`. SQLAlchemy lo ha copiado de la columna, porque es el tipo el que sabe cómo convertir el valor Python cuando llegue el momento (capítulo 13).

¿Cómo consigue `==` construir un objeto? Con la sobrecarga de operadores que viste en el capítulo 12 de *Python por dentro*. `Column` hereda de `ColumnOperators` (en `sqlalchemy/sql/operators.py`), cuyo `__eq__` llama a `self.operate(operators.eq, other)`. `ColumnElement.operate` (en `sqlalchemy/sql/elements.py`) delega en el **comparador del tipo**: `op(self.comparator, *other)`. El comparador base, `TypeEngine.Comparator.operate` (en `sqlalchemy/sql/type_api.py`), busca el operador en la tabla `operator_lookup` de `sqlalchemy/sql/default_comparator.py` y llama a la función que construye el nodo (`_boolean_compare` para `==`, `_binary_operate` para `+`…).

Que decida el tipo tiene consecuencias visibles. El mismo `+` significa cosas distintas:

```python
def sql(stmt, dialecto=None, **opciones):
    compilado = stmt.compile(dialect=dialecto, compile_kwargs=opciones)
    return " ".join(str(compilado).split())

print(sql(usuarios.c.edad + 1))  # => usuarios.edad + :edad_1
print(sql(usuarios.c.nombre + "!"))  # => usuarios.nombre || :nombre_1
```

El comparador de los tipos de texto (`Concatenable`, en `sqlalchemy/sql/sqltypes.py`) cambia `operators.add` por `operators.concat_op` en su `_adapt_expression`. Y luego el dialecto decide cómo se escribe la concatenación: `||` en SQLite y PostgreSQL, `+` en SQL Server. La función `sql()` que acabas de definir compila (con opciones de compilación si se las pasas) y junta los espacios, para que la salida quepa en una línea; la usarás en todo el capítulo.

### Las trampas de la sobrecarga

Python no deja sobrecargar todo, y las expresiones de SQLAlchemy no son booleanos:

```python
try:
    if usuarios.c.edad > 18:
        pass
except TypeError as e:
    print(e)  # => Boolean value of this clause is not defined

print(sql(usuarios.c.nombre == None))  # => usuarios.nombre IS NULL
print(usuarios.c.nombre is None)  # => False
print(sql(and_(usuarios.c.edad > 18, usuarios.c.nombre.like("A%"))))  # => usuarios.edad > :edad_1 AND usuarios.nombre LIKE :nombre_1
```

- `ClauseElement.__bool__` lanza `TypeError` a propósito: si `if expr:` funcionara, siempre sería verdadero.
- `== None` se convierte en `IS NULL` (el comparador lo detecta), pero `is None` no se puede sobrecargar: compara identidad de objetos Python y siempre da `False`. Si un linter te pide cambiar `== None` por `is None` en una consulta, ignóralo en esa línea (o usa `.is_(None)`).
- `and`, `or` y `not` tampoco se sobrecargan, porque llaman a `__bool__`. Se usan `and_()`, `or_()` y `not_()`, o `&`, `|` y `~` con paréntesis.

Hay una excepción traicionera, `==` y `!=`, que verás en el ejercicio 1.

## La compilación: un visitante por dialecto

El árbol no sabe escribirse a sí mismo. Lo escribe un **compilador**, un objeto que recorre el árbol con el patrón visitante. Cada clase de nodo declara un `__visit_name__` (`"binary"` para `BinaryExpression`, `"bindparam"` para `BindParameter`, `"select"` para `Select`) y, al definirse la clase, `Visitable.__init_subclass__` (en `sqlalchemy/sql/visitors.py`) genera su método `_compiler_dispatch`, que hace esto:

```py
def _compiler_dispatch(self, visitor, **kw):
    meth = getattr(visitor, "visit_" + self.__visit_name__)   # p. ej. visit_binary
    return meth(self, **kw)
```

El compilador (`SQLCompiler`, en `sqlalchemy/sql/compiler.py`) tiene un `visit_*` por tipo de nodo, y cada uno llama a `self.process(hijo)` para sus hijos. `visit_binary`, por ejemplo, busca el operador en la tabla `OPERATORS` (`operators.eq` → `" = "`) y junta el texto de la izquierda, el operador y el de la derecha. Cada dialecto hereda de `SQLCompiler` y sobrescribe lo que su base de datos escribe distinto:

```python
consulta = (
    select(usuarios.c.id, usuarios.c.nombre)
    .where(usuarios.c.edad >= 18)
    .order_by(usuarios.c.nombre)
    .limit(10)
)
print(type(consulta.compile(dialect=sqlite.dialect())).__name__)  # => SQLiteCompiler
print(type(consulta.compile(dialect=postgresql.dialect())).__name__)  # => PGCompiler_psycopg
print(sql(consulta, sqlite.dialect()))  # => SELECT usuarios.id, usuarios.nombre FROM usuarios WHERE usuarios.edad >= ? ORDER BY usuarios.nombre LIMIT ? OFFSET ?
print(sql(consulta, postgresql.dialect()))  # => SELECT usuarios.id, usuarios.nombre FROM usuarios WHERE usuarios.edad >= %(edad_1)s::INTEGER ORDER BY usuarios.nombre LIMIT %(param_1)s::INTEGER
```

Tres diferencias en una consulta pequeña:

- **El estilo de parámetro** sale del `paramstyle` del driver (capítulo 10): `qmark` en `sqlite3`, `pyformat` en psycopg. Están en el diccionario `BIND_TEMPLATES` de `compiler.py`.
- **El `OFFSET`**: el compilador de SQLite lo añade siempre que hay `LIMIT` (aquí, con valor 0).
- **Los `::INTEGER`**: el dialecto psycopg declara `bind_typing = BindTyping.RENDER_CASTS`. psycopg 3 envía los parámetros al servidor por separado, y el tipo en el SQL evita que PostgreSQL tenga que adivinarlo. Con psycopg2, que interpolaba en el cliente, no salen.

Compilar con un dialecto no necesita servidor: es la mejor forma de ver qué SQL recibirá PostgreSQL desde un test con SQLite. `str(consulta)`, sin dialecto, usa un compilador genérico (`StrSQLCompiler`), útil para leer pero no siempre válido en ninguna base de datos.

### Tu propio nodo: `@compiles`

Con `sqlalchemy.ext.compiler` puedes añadir un nodo al árbol y decirle a cada dialecto cómo escribirlo:

```python
from sqlalchemy import DateTime
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.sql.expression import FunctionElement

class ahora_utc(FunctionElement):
    type = DateTime()
    inherit_cache = True

@compiles(ahora_utc)
def _ahora_generico(element, compiler, **kw):
    return "CURRENT_TIMESTAMP"

@compiles(ahora_utc, "postgresql")
def _ahora_pg(element, compiler, **kw):
    return "TIMEZONE('utc', CURRENT_TIMESTAMP)"

@compiles(ahora_utc, "sqlite")
def _ahora_sqlite(element, compiler, **kw):
    return "datetime('now')"

print(sql(select(ahora_utc()), sqlite.dialect()))  # => SELECT datetime('now') AS anon_1
print(sql(select(ahora_utc()), postgresql.dialect()))  # => SELECT TIMEZONE('utc', CURRENT_TIMESTAMP) AS anon_1
```

`@compiles` sustituye el `_compiler_dispatch` de la clase por uno que elige la función según `compiler.dialect.name`. El `inherit_cache = True` se explica en la sección de la caché.

## Parámetros enlazados: por qué no hay inyección

El SQL compilado lleva marcadores, y los valores van aparte, en `compiled.params`:

```python
compilado = consulta.compile(dialect=sqlite.dialect())
print(compilado.params)  # => {'edad_1': 18, 'param_1': 10, 'param_2': 0}
print(compilado.positiontup)  # => ['edad_1', 'param_1', 'param_2']
```

Como `sqlite3` es posicional, `positiontup` guarda el orden de los nombres para convertir el diccionario en tupla. Al final, SQLAlchemy llama a `cursor.execute(sql, parámetros)` con **el texto y los valores por separado**, y ningún driver los pega ingenuamente: `sqlite3` los enlaza con la API de SQLite, psycopg 3 los envía al servidor como parámetros del protocolo y psycopg2 los escapaba en el cliente.

Por eso un valor malicioso es solo un valor. Un evento `before_cursor_execute` te enseña lo que recibe el driver:

```python
motor = create_engine("sqlite://")
md.create_all(motor)
enviado = []
event.listen(motor, "before_cursor_execute",
             lambda conn, cursor, sentencia, params, contexto, many: enviado.append((sentencia, params)))

malicioso = "x' OR '1'='1"
with motor.begin() as conn:
    conn.execute(insert(usuarios), [{"nombre": "Ana", "edad": 30}, {"nombre": "Luis", "edad": 17}])
    print(conn.execute(select(usuarios.c.nombre).where(usuarios.c.nombre == malicioso)).all())  # => []
    print(conn.execute(text(f"SELECT nombre FROM usuarios WHERE nombre = '{malicioso}'")).all())  # => [('Ana',), ('Luis',)]

print(enviado[1])  # => ('SELECT usuarios.nombre \nFROM usuarios \nWHERE usuarios.nombre = ?', ("x' OR '1'='1",))
print(enviado[2])  # => ("SELECT nombre FROM usuarios WHERE nombre = 'x' OR '1'='1'", ())
```

La primera consulta busca a alguien que se llame literalmente `x' OR '1'='1` y no encuentra a nadie. La segunda mete el valor en el texto con una f-string, y el `OR '1'='1'` pasa a ser SQL: devuelve todas las filas. `text()` no te protege si el texto ya viene contaminado. Las reglas:

- **Los valores, siempre como parámetros**: con expresiones de Core o con `:nombre` en `text()`.
- **Los identificadores no se pueden parametrizar.** Un nombre de columna o la dirección de un `ORDER BY` que venga del usuario se valida con una lista blanca (ejercicio 2).
- **`literal_column()` y `literal_binds` meten texto o valores en línea**, con el escapado de SQLAlchemy y no el del driver: sirven para depurar o generar scripts, no para datos de usuarios.

En código generado por IA, las f-strings dentro de `text()` son la forma más habitual de colar una inyección.

### `IN` y los parámetros que se expanden

Una lista de valores en `IN` plantea un problema: si cada longitud generara un SQL distinto, `IN` de 3 y de 5 elementos serían sentencias diferentes. SQLAlchemy usa un **parámetro expansivo**: compila un marcador especial y lo sustituye por tantos `?` como haga falta justo antes de ejecutar.

```python
en_lista = select(usuarios.c.nombre).where(usuarios.c.id.in_([1, 2, 3]))
print(sql(en_lista, sqlite.dialect()))  # => SELECT usuarios.nombre FROM usuarios WHERE usuarios.id IN (__[POSTCOMPILE_id_1])
print(sql(en_lista, sqlite.dialect(), render_postcompile=True))  # => SELECT usuarios.nombre FROM usuarios WHERE usuarios.id IN (?, ?, ?)

with motor.connect() as conn:
    conn.execute(en_lista)
print(enviado[-1][1])  # => (1, 2, 3)
```

`__[POSTCOMPILE_id_1]` es el marcador que guarda la caché. En la ejecución, `SQLCompiler._process_parameters_for_postcompile` lo expande, y al driver le llegan los tres valores sueltos. La opción `render_postcompile` hace esa expansión al compilar, para verla.

## La caché de compilación

Compilar no es gratis: en mis pruebas, un `SELECT` sencillo tarda del orden de cien microsegundos, y una petición del ORM puede ejecutar decenas de sentencias. Desde la 1.4, SQLAlchemy cachea el resultado. La clave no puede ser el texto (es lo que quiere obtener) ni el objeto (cada petición crea uno nuevo): es una **clave estructural**, una tupla que describe la forma de la sentencia **sin los valores**.

```python
a = select(usuarios).where(usuarios.c.nombre == "Ana")
b = select(usuarios).where(usuarios.c.nombre == "Luis")
c = select(usuarios).where(usuarios.c.edad == 30)

clave_a, clave_b, clave_c = a._generate_cache_key(), b._generate_cache_key(), c._generate_cache_key()
print(type(clave_a).__name__)  # => CacheKey
print(clave_a.key == clave_b.key, clave_a.key == clave_c.key)  # => True False
print([p.value for p in clave_a.bindparams], [p.value for p in clave_b.bindparams])  # => ['Ana'] ['Luis']
```

`_generate_cache_key()` es interno, pero muestra el mecanismo: un `CacheKey` (en `sqlalchemy/sql/cache_key.py`) con la tupla estructural (`key`) y los parámetros extraídos (`bindparams`). `a` y `b` comparten clave; `c` compara otra columna y tiene otra.

Cada clase de nodo declara qué atributos forman parte de su estructura en `_traverse_internals` (por ejemplo, `BinaryExpression` incluye la izquierda, la derecha, el operador y el tipo), y la clave se construye recorriendo el árbol por esos atributos. En la 2.1 ese recorrido se movió a la extensión de Cython (`sql/_cache_key_cy.py`), y el *changelog* mide entre 1,5 y 2,2 veces más velocidad generando claves.

Al ejecutar, `ClauseElement._compile_w_cache` (en `sqlalchemy/sql/elements.py`) calcula la clave y busca en la caché del engine con la tupla `(dialecto, clave, nombres de columnas, ...)`. Si está, reutiliza el compilado y solo aplica los valores nuevos. El log de `echo=True` lo dice en cada sentencia:

```python
import io
import logging

registro = io.StringIO()
log = logging.getLogger("sqlalchemy.engine.Engine")
log.addHandler(logging.StreamHandler(registro))
log.setLevel(logging.INFO)

antes = len(motor._compiled_cache)
with motor.connect() as conn:
    for nombre in ["Ana", "Luis", "Eva"]:
        conn.execute(select(usuarios).where(usuarios.c.nombre == nombre))
    for nombre in ["Ana", "Luis"]:
        conn.execute(text(f"SELECT * FROM usuarios WHERE nombre = '{nombre}'"))

log.setLevel(logging.WARNING)
marcas = [linea.split()[0] for linea in registro.getvalue().splitlines() if linea.startswith("[")]
print(marcas)  # => ['[generated', '[cached', '[cached', '[generated', '[generated']
print(len(motor._compiled_cache) - antes, motor._compiled_cache.capacity)  # => 3 500
```

Las tres consultas de Core comparten entrada: la primera se compila (`[generated in ...]`) y las otras dos la reutilizan (`[cached since ...]`). Las de `text()` con f-string son textos distintos y, por tanto, claves distintas: cada una se compila y ocupa su sitio: cinco ejecuciones, tres entradas nuevas en la caché.

La caché es un LRU por engine con capacidad `query_cache_size` (500 por defecto; al pasar de 750 entradas se poda a 500). En los logs puedes ver dos marcas más:

- **`[no key ...]`**: la sentencia contiene algo que no sabe generar clave, como un nodo propio sin `inherit_cache` o un `TypeDecorator` sin `cache_ok` (capítulo 13). Se compila **cada vez**.
- **`[dialect ... does not support caching ...]`**: un dialecto de terceros que no declara `supports_statement_cache = True`.

Si construyes un nodo con `@compiles` y olvidas `inherit_cache`, `_generate_cache_key()` devuelve `None` y SQLAlchemy emite un aviso con el código `cprf` ("Class ... will not make use of SQL compilation caching as it does not set the 'inherit_cache' attribute to ``True``").

Consecuencias para producción (capítulo 25 vuelve a esto): muchos `[generated]` en un servicio que lleva horas arrancado indican claves que no se repiten; las f-strings en SQL, además de abrir la puerta a la inyección, llenan la caché de entradas que expulsan a las útiles; y como la caché es del engine, un engine por petición la empieza siempre vacía.

En la 2.1, `Select.params()` (para dar valor a un `bindparam("x")` con nombre) ya no clona el árbol: guarda los valores en la sentencia y los aplica en la compilación o al generar la clave.

## `text()`: SQL a mano, parámetros con nombre

`text()` envuelve SQL escrito a mano. SQLAlchemy lo analiza para encontrar los parámetros `:nombre` y crea un `BindParameter` por cada uno; el resto del texto pasa tal cual. El estilo `:nombre` se traduce al del driver al compilar:

```python
por_nombre = text("SELECT id, nombre FROM usuarios WHERE nombre = :nombre")
print(sql(por_nombre, postgresql.dialect()))  # => SELECT id, nombre FROM usuarios WHERE nombre = %(nombre)s

mayores = (
    text("SELECT id, nombre FROM usuarios WHERE edad > :edad")
    .bindparams(edad=18)
    .columns(id=Integer, nombre=String)
)
print(type(mayores).__name__)  # => TextualSelect
with motor.connect() as conn:
    print(conn.execute(mayores).all())  # => [(1, 'Ana')]
    try:
        conn.execute(por_nombre)
    except exc.StatementError as e:
        print(str(e).splitlines()[0])  # => (sqlalchemy.exc.InvalidRequestError) A value is required for bind parameter 'nombre'
```

`.bindparams()` da valores o tipos a los parámetros (también puedes pasarlos al ejecutar: `conn.execute(por_nombre, {"nombre": "Ana"})`). `.columns()` declara las columnas y sus tipos y convierte el texto en un `TextualSelect`, que se puede usar como subconsulta y cuyas filas pasan por los procesadores de esos tipos. Un parámetro sin valor falla al ejecutar, no al construir.

Hay una trampa con PostgreSQL. La sintaxis `valor::tipo` tiene dos puntos, y el analizador de `text()` tiene que decidir qué es un parámetro:

```python
fechas = text("SELECT * FROM pedidos WHERE creado > :desde::date AND hora = '10:30'")
print(sql(fechas, postgresql.dialect()))  # => SELECT * FROM pedidos WHERE creado > :desde::date AND hora = '10:30'
print(list(fechas._bindparams))  # => []
```

Desde la 2.1.2 (y la 2.0.55), un nombre seguido de `:` (como en `:desde::date`) **no** se considera parámetro: queda como texto y PostgreSQL daría un error de sintaxis. Escribe `CAST(:desde AS date)`. El `'10:30'` se respeta porque `:30` no es un nombre válido; un `:` literal que sí lo parezca se escapa con `\:`.

## `tstring()`: *template strings* de Python 3.14

Python 3.14 añadió las *template strings* (PEP 750): `t"..."` se parece a una f-string, pero produce un objeto `Template` que guarda por separado los trozos de texto y los valores interpolados. Justo lo que hace falta para SQL, y la 2.1 lo aprovecha con `tstring()`:

```python
from sqlalchemy import literal_column, table, tstring

edad_minima = 18
consulta_t = tstring(
    t"SELECT {usuarios.c.nombre} FROM {usuarios} "
    t"WHERE {usuarios.c.edad} >= {edad_minima} AND {usuarios.c.nombre} != {malicioso}"
)
print(type(consulta_t).__name__)  # => TString
print(sql(consulta_t, sqlite.dialect()))  # => SELECT usuarios.nombre FROM usuarios WHERE usuarios.edad >= ? AND usuarios.nombre != ?
print(sql(consulta_t, postgresql.dialect()))  # => SELECT usuarios.nombre FROM usuarios WHERE usuarios.edad >= %(param_1)s::INTEGER AND usuarios.nombre != %(param_2)s::VARCHAR
with motor.connect() as conn:
    print(conn.execute(consulta_t).all())  # => [('Ana',)]
```

`TString` (en `sqlalchemy/sql/elements.py`) recorre las interpolaciones del `Template`:

- Los **trozos de texto** se escriben tal cual; desde la 2.1.2 no se buscan en ellos parámetros `:nombre`.
- Las **expresiones de SQLAlchemy** (columnas, tablas, funciones) se insertan como nodos del árbol.
- Los **valores Python** se envuelven en `literal()`, un `BindParameter`: `{malicioso}` es un parámetro, no texto.

Como los valores son parámetros, dos `tstring()` con la misma plantilla comparten clave de caché, y `.columns()` funciona como en `text()`.

Dos trampas. La primera, olvidar la `t`: una f-string ya es un `str` con los valores pegados, y `tstring()` la rechaza (`ArgumentError: pep-750 Tstring (e.g. t'...') expected`). Es exactamente la protección que quieres. La segunda, interpolar un nombre de tabla como cadena:

```python
nombre_tabla = "usuarios"
print(sql(tstring(t"SELECT count(*) FROM {nombre_tabla}")))  # => SELECT count(*) FROM :param_1
print(sql(tstring(t"SELECT count(*) FROM {table(nombre_tabla)}")))  # => SELECT count(*) FROM usuarios
```

Una cadena es un **valor** y se convierte en parámetro, lo que da SQL inválido. Para un identificador, pasa un objeto (`table()`, `column()`), validado con una lista blanca si viene del usuario. Antes de Python 3.14, `text()` con `:nombre` sigue siendo la opción.

## Resumen

- Las expresiones de Core construyen un árbol: `columna == valor` devuelve un `BinaryExpression` con un `BindParameter`. La sobrecarga pasa por el comparador del tipo, que decide qué significa cada operador.
- Las expresiones no son booleanos: usa `and_`/`or_`/`not_` (o `&`, `|`, `~`), `== None` o `.is_(None)`, nunca `is None`.
- Un compilador por dialecto recorre el árbol con el patrón visitante (`__visit_name__` → `visit_*`). `stmt.compile(dialect=postgresql.dialect())` muestra el SQL de PostgreSQL sin servidor; psycopg añade casts `::TIPO` a los parámetros.
- Los valores viajan separados del SQL hasta el driver: no hay inyección salvo que metas datos en el texto (f-strings en `text()`, `literal_column`, `literal_binds`). Los identificadores no se parametrizan: lista blanca.
- `in_()` usa un parámetro expansivo (`__[POSTCOMPILE_...]`) que se convierte en `?, ?, ?` al ejecutar.
- La caché de compilación usa una clave estructural sin valores (`CacheKey`), un LRU por engine de 500 entradas. Los logs marcan `[generated]`, `[cached]` y `[no key]`. Los nodos propios necesitan `inherit_cache = True`.
- `text()` analiza `:nombre`; `.bindparams()` y `.columns()` le dan valores y tipos. Desde la 2.1.2, `:x::date` no es un parámetro: usa `CAST`.
- `tstring()` (2.1, Python 3.14+) usa *template strings*: texto literal, expresiones como nodos y valores como parámetros.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un endpoint filtra con <code>select(usuarios.c.nombre).where(usuarios.c.nombre == "Ana" and usuarios.c.edad &gt; 18)</code>. No da ningún error, pero devuelve usuarios menores de edad. ¿Qué SQL genera y por qué?</summary>

`and` de Python no se puede sobrecargar: evalúa la izquierda como booleano y, si es falsa, devuelve la izquierda sin mirar la derecha. Normalmente `__bool__` de una expresión lanza `TypeError`, pero `BinaryExpression.__bool__` responde para `==` y `!=` comparando el `hash` de los operandos (para poder usar columnas como claves de diccionario). Columna y parámetro son objetos distintos, así que `bool(usuarios.c.nombre == "Ana")` es `False`, y `and` devuelve esa primera condición. La de la edad desaparece sin aviso:

```python
print(bool(usuarios.c.nombre == "Ana"))  # => False
print(sql(select(usuarios.c.nombre).where(usuarios.c.nombre == "Ana" and usuarios.c.edad > 18)))  # => SELECT usuarios.nombre FROM usuarios WHERE usuarios.nombre = :nombre_1
print(sql(select(usuarios.c.nombre).where(usuarios.c.nombre == "Ana", usuarios.c.edad > 18)))  # => SELECT usuarios.nombre FROM usuarios WHERE usuarios.nombre = :nombre_1 AND usuarios.edad > :edad_1
```

Con `or` pasa lo contrario: como la izquierda es "falsa", `or` devuelve la derecha y se pierde la primera condición. La regla es no usar nunca `and`/`or`/`not` con expresiones: pasa varias condiciones a `where()` (se unen con `AND`), o usa `and_()`, `or_()`, `not_()` o `&`, `|`, `~` con paréntesis. Un test que compruebe el SQL o los resultados lo detecta; leer el código, a menudo no.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una función <code>listado(conn, ordenar_por, descendente)</code> para un endpoint que recibe del cliente el campo de ordenación (<code>"nombre"</code> o <code>"edad"</code>) y la dirección. Debe rechazar cualquier otro campo y no puede construir SQL con cadenas.</summary>

Un `ORDER BY` lleva identificadores, que no se pueden parametrizar, así que hay que traducir la entrada a objetos de columna con una lista blanca:

```python
ORDENABLES = {"nombre": usuarios.c.nombre, "edad": usuarios.c.edad}

def listado(conn, ordenar_por, descendente=False):
    try:
        columna = ORDENABLES[ordenar_por]
    except KeyError:
        raise ValueError(f"campo no ordenable: {ordenar_por!r}") from None
    orden = columna.desc() if descendente else columna.asc()
    return conn.execute(select(usuarios.c.nombre).order_by(orden)).scalars().all()

with motor.connect() as conn:
    print(listado(conn, "edad"))  # => ['Luis', 'Ana']
    print(listado(conn, "nombre", descendente=True))  # => ['Luis', 'Ana']
    try:
        listado(conn, "nombre; DROP TABLE usuarios")
    except ValueError as e:
        print(e)  # => campo no ordenable: 'nombre; DROP TABLE usuarios'
```

El texto del usuario nunca llega al SQL: solo elige entre objetos que tú has definido, y solo habrá cuatro entradas en la caché.
</details>

<details class="ej" markdown="1">
<summary>3. En producción, el log muestra que la consulta del listado de productos aparece casi siempre como <code>[generated in ...]</code>, aunque el servicio lleva horas arrancado. El código hace <code>conn.execute(text(f"SELECT * FROM productos WHERE categoria_id IN ({ids})"))</code>, con <code>ids</code> construido como <code>",".join(map(str, lista))</code>. ¿Qué problemas hay y cómo lo reescribes?</summary>

Cada combinación de ids produce un texto distinto, es decir, una clave nueva: se compila siempre y esas entradas expulsan del LRU a sentencias útiles. Y hay una inyección latente: hoy `ids` son enteros, pero el patrón invita a interpolar otra cosa mañana.

La reescritura usa un parámetro expansivo, con Core o con `text()`:

```python
from sqlalchemy import bindparam

por_ids = text("SELECT nombre FROM usuarios WHERE id IN :ids").bindparams(bindparam("ids", expanding=True))
with motor.connect() as conn:
    print(conn.execute(por_ids, {"ids": [1, 2]}).scalars().all())  # => ['Ana', 'Luis']
    print(conn.execute(select(usuarios.c.nombre).where(usuarios.c.id.in_([2]))).scalars().all())  # => ['Luis']
```

La clave de caché ya no depende de los valores ni de cuántos hay, y el log mostrará `[cached since ...]` tras la primera ejecución.
</details>
