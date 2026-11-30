# Proyecto: un QuerySet de juguete

En este proyecto vas a construir, sobre `sqlite3` y sin Django, la pieza más usada de su ORM: el **QuerySet**. Uno que no ejecuta nada hasta que lo recorres, que devuelve un objeto nuevo en cada `filter()` sin tocar el anterior, que entiende *lookups* como `edad__gte=18` o `nombre__icontains="ana"`, que combina condiciones con `Q` y `|`, `&` y `~`, que traduce un recorte `[10:20]` a `LIMIT` y `OFFSET`, y que guarda los resultados para no repetir la consulta. Son las ideas de los capítulos 8 (QuerySets perezosos, clonación y caché) y 9 (*lookups*, `Q` y `exclude`).

No es el ORM de juguete del capítulo 21 de *SQLAlchemy y Pydantic*: allí construiste el mapeo de clases y la unidad de trabajo. Aquí no hay modelos ni escritura; las filas salen como diccionarios y todo el interés está en el **lado de la lectura**: cómo un objeto inmutable acumula una consulta y cuándo decide ejecutarla. Al terminar, entenderás por qué `qs.filter(...)` en un bucle no cuesta nada, por qué `if qs:` seguido de `for x in qs:` hace una sola consulta pero `qs.exists()` seguido de `for x in qs:` hace dos, y por qué `exclude()` no es simplemente un `NOT`.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Las pistas de cada etapa están plegadas; ábrelas solo si te atascas. La solución completa está al final. Tu código tiene que ofrecer dos piezas: `QuerySet(conn, tabla, columnas)` y `Q`. Las pruebas crean su propia tabla en memoria y cuentan las consultas que llegan a SQLite.

## Qué vas a construir

```py
import sqlite3

conn = sqlite3.connect("agenda.db")
personas = QuerySet(conn, "personas", ["id", "nombre", "edad", "ciudad"])

adultos = personas.filter(edad__gte=18)            # no ejecuta nada
de_madrid = adultos.filter(ciudad="Madrid")        # otro QuerySet; adultos no cambia
de_madrid.sql()                                    # ('SELECT ... WHERE (edad >= ?) AND (ciudad = ?)', (18, 'Madrid'))

for p in de_madrid:                                # aquí, y solo aquí, se ejecuta el SELECT
    print(p["nombre"])
len(de_madrid)                                     # sin otra consulta: usa la caché

personas.filter(Q(ciudad="Madrid") | Q(edad__lt=18))
personas.exclude(ciudad="Madrid")                  # incluye a quien no tiene ciudad (NULL), como Django
personas.filter(nombre__icontains="ana").order_by("-edad", "nombre")[:10]
personas.filter(ciudad=None)                       # ciudad IS NULL
personas.filter(edad__in=[17, 45]).count()         # SELECT COUNT(*) ...
personas.order_by("-edad").first()                 # {'id': 6, 'nombre': ..., ...}
```

## Las pruebas

Como en el capítulo 21 de *SQLAlchemy y Pydantic*, las pruebas registran cada sentencia con `Connection.set_trace_callback` y cuentan los `SELECT`. Así comprueban qué devuelve tu QuerySet y también **cuándo y cuántas veces** consulta, que es justo lo que define a un QuerySet perezoso.

```python
def comprobar(QuerySet, Q):
    import sqlite3

    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE personas (id INTEGER PRIMARY KEY, nombre TEXT NOT NULL, edad INTEGER, ciudad TEXT)")
    conn.executemany(
        "INSERT INTO personas (nombre, edad, ciudad) VALUES (?, ?, ?)",
        [("Ana", 34, "Madrid"), ("Luis", 17, "Sevilla"), ("Marta", 45, "Madrid"),
         ("ana belén", 28, None), ("Pedro", None, "Bilbao"), ("Descuento 50%", 60, "Valencia")],
    )
    conn.commit()
    selects = []
    conn.set_trace_callback(lambda sql: selects.append(sql) if sql.lstrip().upper().startswith("SELECT") else None)
    personas = QuerySet(conn, "personas", ["id", "nombre", "edad", "ciudad"])

    def nombres(qs):
        return [fila["nombre"] for fila in qs]

    def consultas(funcion):
        marca = len(selects)
        resultado = funcion()
        return resultado, len(selects) - marca

    # Etapa 1: perezoso y clonable, con igualdades
    de_madrid = personas.filter(ciudad="Madrid")
    con_34 = de_madrid.filter(edad=34)
    assert selects == [], "construir QuerySets no ejecuta SQL"
    assert de_madrid is not personas and con_34 is not de_madrid
    assert sorted(nombres(de_madrid)) == ["Ana", "Marta"], "filtrar no modifica el original"
    assert nombres(con_34) == ["Ana"]
    sql, params = personas.filter(ciudad="Madrid", edad=45).sql()
    assert isinstance(params, tuple) and set(params) == {"Madrid", 45} and "Madrid" not in sql
    assert list(personas.filter(nombre="x' OR '1'='1")) == [], "los valores van como parámetros"
    assert "x' OR '1'='1" in personas.filter(nombre="x' OR '1'='1").sql()[1]
    assert nombres(personas.filter(ciudad=None)) == ["ana belén"], "=None es IS NULL"
    fila = next(iter(personas.filter(nombre="Luis")))
    assert fila == {"id": 2, "nombre": "Luis", "edad": 17, "ciudad": "Sevilla"}, fila
    assert len(personas.all()) == 6 and personas.all() is not personas
    for malo in ({"apellido": "x"}, {"edad__aprox": 3}):
        try:
            personas.filter(**malo)
            raise AssertionError(f"debería fallar al filtrar: {malo}")
        except ValueError:
            pass

    # Etapa 2: lookups
    def buscar(**filtro):
        return sorted(nombres(personas.filter(**filtro)))
    assert buscar(edad__gt=34) == ["Descuento 50%", "Marta"]
    assert buscar(edad__gte=34) == ["Ana", "Descuento 50%", "Marta"]
    assert buscar(edad__lt=18) == ["Luis"], "NULL no es menor que nada"
    assert buscar(edad__lte=17, edad__exact=17) == ["Luis"]
    assert buscar(edad__in=[17, 45]) == ["Luis", "Marta"]
    assert buscar(edad__in=[]) == []
    assert buscar(nombre__contains="an") == ["ana belén"], "contains distingue mayúsculas"
    assert buscar(nombre__icontains="AN") == ["Ana", "ana belén"]
    assert buscar(nombre__contains="%") == ["Descuento 50%"], "% es un carácter, no un comodín"
    assert buscar(nombre__icontains="_") == []
    assert buscar(nombre__startswith="Ma") == ["Marta"]
    assert buscar(nombre__istartswith="ANA") == ["Ana", "ana belén"]
    assert buscar(ciudad__isnull=True) == ["ana belén"]
    assert len(buscar(ciudad__isnull=False)) == 5

    # Etapa 3: exclude y Q
    assert buscar() == sorted(nombres(personas))
    def buscar_q(*qs, **filtro):
        return sorted(nombres(personas.filter(*qs, **filtro)))
    assert buscar_q(Q(ciudad="Madrid") | Q(edad__lt=18)) == ["Ana", "Luis", "Marta"]
    assert nombres(personas.filter(Q(ciudad="Madrid") | Q(edad__lt=18), edad__gt=40)) == ["Marta"]
    assert buscar_q(Q(edad__gt=40) & (Q(ciudad="Madrid") | Q(ciudad="Valencia"))) == ["Descuento 50%", "Marta"]
    assert sorted(nombres(personas.exclude(ciudad="Madrid"))) == ["Descuento 50%", "Luis", "Pedro", "ana belén"], \
        "exclude conserva las filas con NULL, como Django"
    assert sorted(nombres(personas.exclude(edad__gte=18))) == ["Luis", "Pedro"]
    assert buscar_q(~Q(edad__lt=18) & ~Q(ciudad="Madrid")) == ["Descuento 50%", "Pedro", "ana belén"]
    assert nombres(personas.filter(~~Q(edad__gt=50))) == ["Descuento 50%"]
    assert sorted(nombres(personas.exclude(ciudad="Madrid", edad=34))) == ["Descuento 50%", "Luis", "Marta", "Pedro", "ana belén"]
    q = Q(ciudad="Madrid")
    combinada = q | Q(edad__lt=18)
    assert len(personas.filter(q)) == 2 and len(personas.filter(combinada)) == 3, "combinar no modifica los Q"
    try:
        personas.filter(Q(apellido="x") | Q(edad=1))
        raise AssertionError("los campos de un Q también se validan")
    except ValueError:
        pass

    # Etapa 4: order_by, recortes, count, exists y first
    assert nombres(personas.order_by("-edad", "nombre")) == ["Descuento 50%", "Marta", "Ana", "ana belén", "Luis", "Pedro"]
    assert nombres(personas.order_by("nombre").order_by("-id"))[0] == "Descuento 50%", "order_by sustituye"
    marca = len(selects)
    trozo = personas.order_by("id")[1:3]
    assert len(selects) == marca and isinstance(trozo, QuerySet), "recortar es perezoso"
    assert "LIMIT" in trozo.sql()[0].upper()
    assert nombres(trozo) == ["Luis", "Marta"]
    assert nombres(personas.order_by("id")[1:5][1:2]) == ["Marta"], "recortes encadenados"
    assert nombres(personas.order_by("id")[4:]) == ["Pedro", "Descuento 50%"]
    primera, n = consultas(lambda: personas.order_by("-edad")[0])
    assert primera["nombre"] == "Descuento 50%" and n == 1
    for accion, error in ((lambda: personas.filter(edad__gt=100)[0], IndexError),
                          (lambda: personas[-1], ValueError),
                          (lambda: personas.all()[:3].filter(edad=1), TypeError),
                          (lambda: personas.all()[:3].order_by("id"), TypeError),
                          (lambda: personas.order_by("apellido"), ValueError)):
        try:
            accion()
            raise AssertionError("debería fallar")
        except error:
            pass
    total, n = consultas(lambda: personas.filter(ciudad="Madrid").count())
    assert total == 2 and n == 1
    assert personas.order_by("id")[1:3].count() == 2
    assert personas.filter(ciudad="Bilbao").exists() and not personas.filter(ciudad="Lima").exists()
    assert personas.first()["nombre"] == "Ana", "sin orden, first ordena por la primera columna"
    assert personas.order_by("-edad").first()["nombre"] == "Descuento 50%"
    assert personas.filter(edad__gt=100).first() is None

    # Etapa 5: la caché de resultados
    madrid = personas.filter(ciudad="Madrid")
    _, n = consultas(lambda: (list(madrid), list(madrid), len(madrid), bool(madrid), madrid.count(), madrid[0], madrid[:1]))
    assert n == 1, f"una sola consulta para todo, hubo {n}"
    assert isinstance(madrid[:1], list), "recortar un QuerySet evaluado devuelve una lista"
    conn.execute("INSERT INTO personas (nombre, edad, ciudad) VALUES ('Eva', 30, 'Madrid')")
    _, n = consultas(lambda: len(madrid))
    assert len(madrid) == 2 and n == 0, "la caché no ve los cambios"
    fresco, n = consultas(lambda: len(madrid.all()))
    assert fresco == 3 and n == 1, "un clon empieza sin caché"
    _, n = consultas(lambda: len(madrid.filter(edad__gt=40)))
    assert n == 1
    vacio = personas.filter(edad__gt=100)
    _, n = consultas(lambda: (bool(vacio), bool(vacio)))
    assert n == 1, "una caché vacía también es caché"
    return "todas las pruebas superadas"
```

## Etapa 1: un QuerySet perezoso que se clona

Crea `QuerySet(conn, tabla, columnas)` y una primera versión de `Q` que solo guarde los filtros que recibe como argumentos con nombre. El QuerySet necesita:

- `filter(**filtros)` con igualdades (`ciudad="Madrid"`), que devuelve un **QuerySet nuevo** con la condición añadida (unida con `AND` a las anteriores) y deja el original intacto. Con varios filtros, todos se cumplen a la vez.
- `all()`, que devuelve un clon sin cambios.
- `sql()`, que devuelve `(sql, params)` sin ejecutar nada. Los valores van siempre como parámetros `?` en una **tupla**; nunca pegados al texto.
- La evaluación: `__iter__`, `__len__` y `__bool__` ejecutan el `SELECT` y devuelven las filas como diccionarios `columna → valor`.
- `campo=None` significa `campo IS NULL`, porque `campo = NULL` nunca es verdadero en SQL.
- Un campo que no está en `columnas` lanza `ValueError` **al llamar a `filter`**, no al evaluar.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo devuelvo un objeto nuevo sin copiar todo a mano?</summary>

Con `copy.copy(self)`: una copia superficial comparte las listas y árboles del original, así que el truco está en **no mutar nunca** esos atributos. En lugar de `nuevo._donde.append(...)`, asigna un objeto nuevo: `nuevo._donde = self._donde & q`. Django hace lo mismo en `QuerySet._chain()`, que llama a `_clone()`, que a su vez llama a `self.query.chain()`: el `Query` sí se copia (con `Query.clone()`), porque Django lo modifica en sitio al añadir filtros (capítulo 8).
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué validar los campos en <code>filter</code> y no al ejecutar?</summary>

Porque el error debe apuntar a la línea que lo causó. Si lo retrasas, un `filter(apelido="x")` escrito en una función auxiliar estallaría lejos, en la plantilla o en el serializador que recorre el QuerySet. Django valida en el momento: `Query.build_filter` resuelve el nombre contra `_meta` y lanza `FieldError` en la misma llamada a `filter()`. Lo único que se retrasa es la consulta.

Validar también protege del SQL: los nombres de columna no pueden ir como parámetros, así que tienen que salir de tu lista de columnas, nunca del usuario (capítulo 12 de *SQLAlchemy y Pydantic*).
</details>

## Etapa 2: *lookups*

Amplía los filtros con la sintaxis `campo__lookup=valor`. Sin `__`, el *lookup* es `exact`. Tienes que admitir:

- `exact`, `gt`, `gte`, `lt` y `lte`;
- `in`, con una lista (que puede estar vacía);
- `contains` (distingue mayúsculas) e `icontains` (no las distingue);
- `startswith` e `istartswith`;
- `isnull`, con `True` o `False`.

Un *lookup* desconocido es `ValueError`. Y una condición importante: en `contains` y compañía, `%` y `_` son caracteres normales. Buscar `"50%"` no puede devolver todas las filas.

<details class="ej" markdown="1">
<summary>Pista: ¿<code>LIKE</code> o algo mejor?</summary>

`LIKE` trae dos problemas. Trata `%` y `_` como comodines, así que tendrías que escaparlos (`LIKE ? ESCAPE '\'`, con `\%` y `\_` en el valor). Y en SQLite **no distingue mayúsculas en ASCII**, así que no te sirve para `contains`. Django usa `LIKE` en SQLite para los dos, y por eso su `contains` en SQLite no distingue mayúsculas (lo avisa la documentación de las bases de datos).

Hay una alternativa más sencilla: `instr(columna, ?) > 0` busca la subcadena literal y distingue mayúsculas; `instr(lower(columna), lower(?)) > 0` no las distingue; `instr(...) = 1` es "empieza por". Ninguna usa comodines. El precio: no pueden usar índices, igual que `LIKE '%...'`.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿cómo organizo tantos operadores sin un <code>if</code> por cada uno?</summary>

Con un diccionario `lookup → plantilla SQL`, por ejemplo `{"gte": "{col} >= ?"}`. Separa el nombre con `clave.partition("__")`. `in` e `isnull` no encajan en una plantilla fija (uno tiene tantos `?` como valores y el otro ninguno), así que trátalos aparte. Django tiene una clase por *lookup* (`GreaterThanOrEqual`, `IContains`…) registrada en cada tipo de campo (capítulo 9), y cada base de datos aporta su plantilla en `DatabaseWrapper.operators` (capítulo 8).
</details>

## Etapa 3: `Q`, `exclude` y los `NULL`

Convierte `Q` en un árbol:

- `Q(a=1, b=2)` es un nodo `AND` con dos hojas; `q1 | q2` crea un nodo `OR` con los dos; `q1 & q2`, un nodo `AND`; `~q`, la negación. Combinar nunca modifica los operandos.
- `filter()` acepta objetos `Q` como argumentos posicionales, además de los filtros con nombre, y todo se une con `AND`.
- `exclude(**filtros)` es `filter(~Q(**filtros))`.

Y la parte difícil: **los `NULL`**. En SQL, `NOT (ciudad = 'Madrid')` es *desconocido* cuando `ciudad` es `NULL`, y la fila no sale. Django no se comporta así: `exclude(ciudad="Madrid")` devuelve también las filas sin ciudad, porque en Python "no es de Madrid" incluye "no tiene ciudad". Tu QuerySet tiene que hacer lo mismo, tanto con `exclude` como con `~Q`.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo genero los paréntesis sin equivocarme con la precedencia?</summary>

Compila el árbol recursivamente: cada hijo devuelve `(sql, params)` y el padre los une con su conector, **rodeando cada hijo de paréntesis**. Sobran algunos, pero nunca falta uno: `(a = ?) OR (b < ?)` dentro de un `AND` queda `((a = ?) OR (b < ?)) AND (c > ?)`. Los parámetros se concatenan en el mismo orden en que aparecen los `?`. Django lo hace en `WhereNode.as_sql`, un nodo de `django.utils.tree.Node`, igual que `Q`.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿cómo hago que la negación no se coma los <code>NULL</code>?</summary>

Haz lo mismo que `Query.build_filter`: cuando una condición está **dentro de una negación**, compílala como `(condición AND columna IS NOT NULL)`. Entonces, para una fila con `NULL`, el paréntesis es `NULL AND FALSE`, que es `FALSE`, y el `NOT` lo convierte en `TRUE`: la fila sale. Para saber si estás dentro de una negación, pasa un indicador en la recursión. Las condiciones `isnull` y `=None` no necesitan el añadido, porque nunca son desconocidas.

Con `~~Q(edad__gt=50)` el truco sigue funcionando: la condición vale `FALSE` para `NULL` y dos `NOT` la dejan en `FALSE`.
</details>

## Etapa 4: `order_by`, recortes, `count`, `exists` y `first`

- `order_by(*campos)`: con `-` delante, descendente. **Sustituye** el orden anterior, no lo amplía. Campo desconocido, `ValueError`.
- Recortes: `qs[1:3]` devuelve un QuerySet nuevo, sin consultar, con `LIMIT` y `OFFSET` en su SQL. Los recortes se encadenan (`qs[1:5][1:2]` es la tercera fila). `qs[3]` ejecuta una consulta con `LIMIT 1` y devuelve la fila, o lanza `IndexError`. Los índices negativos son `ValueError`, como en Django.
- Tras un recorte, `filter`, `exclude` y `order_by` lanzan `TypeError`.
- `count()` hace `SELECT COUNT(*)` y respeta los recortes. `exists()` consulta si hay al menos una fila. `first()` devuelve la primera fila o `None`; si el QuerySet no tiene orden, ordena por la primera columna (la clave).

<details class="ej" markdown="1">
<summary>Pista: ¿cómo combino dos recortes?</summary>

Guarda dos marcas, `inicio` y `fin` (o `None`), relativas a la consulta sin recortar. Un recorte nuevo `[a:b]` sobre `[inicio:fin]` empieza en `inicio + a` y acaba en `inicio + b`, pero nunca más allá del `fin` que ya había: `min(inicio + b, fin)`. Así lo hace `Query.set_limits`. Al generar el SQL, `LIMIT fin - inicio OFFSET inicio`; y si solo hay `OFFSET`, SQLite exige un `LIMIT`, que puede ser `-1`.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué prohibir <code>filter</code> después de un recorte?</summary>

Porque el significado sería ambiguo. `qs[:10].filter(activo=True)` podría querer decir "de los 10 primeros, los activos" o "los 10 primeros activos", y el SQL natural (`WHERE` antes que `LIMIT`) hace lo segundo. Django prefiere el error (`Cannot filter a query once a slice has been taken.`). Si de verdad quieres lo primero, necesitas una subconsulta.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿cómo hago <code>count()</code> de un QuerySet recortado?</summary>

`SELECT COUNT(*) FROM (<tu SQL completo>)`. Con la subconsulta, el `LIMIT` se aplica antes de contar. Si pusieras el `COUNT(*)` en lugar de las columnas sin más, `qs[1:3].count()` contaría la tabla entera y luego le aplicaría `OFFSET 1`, con lo que devolvería ninguna fila. Django genera la subconsulta solo cuando hace falta (recortes, `distinct`, agregados), en `Query.get_aggregation`.
</details>

## Etapa 5: la caché de resultados

Haz que la primera evaluación guarde las filas en el propio QuerySet y que todo lo demás las reutilice:

- iterar otra vez, `len()`, `bool()`, `count()`, `exists()`, `qs[0]` y `qs[:1]` usan la caché sin consultar (los recortes de un QuerySet evaluado devuelven una **lista**, como en Django);
- una caché vacía también es caché: `bool(qs)` dos veces sobre un resultado vacío, una sola consulta;
- los clones (`all()`, `filter()`…) empiezan **sin** caché;
- la caché no ve los cambios posteriores de la tabla: es una foto.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo distingo "no evaluado" de "evaluado y vacío"?</summary>

Con `None` para "no evaluado" y una lista (quizá vacía) para "evaluado". Es exactamente `QuerySet._result_cache` en Django, y `_fetch_all()` la rellena si vale `None`. El clon pone `_cache = None` explícitamente: si lo olvidas, `copy.copy` compartiría la lista y un `filter()` sobre un QuerySet evaluado devolvería las filas del padre.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿<code>count()</code> o <code>len()</code>?</summary>

Sí la usa, si existe: `QuerySet.count()` empieza por `if self._result_cache is not None: return len(self._result_cache)`. Lo que no hace es **crearla**: un `count()` sobre un QuerySet sin evaluar lanza `SELECT COUNT(*)` y no guarda filas. Por eso, si luego vas a recorrer el QuerySet, `len(qs)` (una consulta que trae las filas y las cachea) es mejor que `qs.count()` seguido de un `for` (dos consultas). Y al revés: si solo quieres el número, `count()` no trae a memoria un millón de filas. La misma lógica vale para `exists()` frente a `if qs:`.
</details>

## Para ir más allá

- **`values()` y `values_list()`**: que el QuerySet devuelva solo algunas columnas, en tuplas o diccionarios. ¿Qué cambia en la caché si alguien llama a `values()` sobre un QuerySet ya evaluado? (Pista: en Django, es otro clon.)
- **`iterator(chunk_size=...)`**: recorrer sin llenar la caché, con `fetchmany`. Es lo que necesitas para exportar una tabla enorme sin agotar la memoria (capítulo 8).
- **`F()`**: comparar dos columnas (`filter(edad__gt=F("edad_minima"))`). Tendrás que distinguir en la hoja si el valor es un parámetro o una referencia a columna, y añadir el `IS NOT NULL` también al lado derecho en las negaciones, como hace `build_filter`.
- **`icontains` con acentos**: prueba `filter(nombre__icontains="BELÉN")`. `lower()` de SQLite solo entiende ASCII, y el de Django en SQLite tiene el mismo problema. Arréglalo registrando una función Python con `conn.create_function("py_lower", 1, str.lower, deterministic=True)`.
- **Un `Manager`**: una clase `Persona` con `objects = Manager(...)`, cuyo `get_queryset()` devuelva un QuerySet nuevo cada vez. ¿Por qué no puede ser un QuerySet compartido? (Pista: la caché.)
- **`IS NOT NULL` solo donde hace falta**: tu versión lo añade incluso en columnas `NOT NULL`. Django mira `field.null` y no lo pone si la columna no admite nulos, lo que deja el SQL más limpio y ayuda al planificador.

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```python
import copy
import sqlite3

LOOKUPS = {
    "exact": "{col} = ?",
    "gt": "{col} > ?",
    "gte": "{col} >= ?",
    "lt": "{col} < ?",
    "lte": "{col} <= ?",
    "contains": "instr({col}, ?) > 0",
    "icontains": "instr(lower({col}), lower(?)) > 0",
    "startswith": "instr({col}, ?) = 1",
    "istartswith": "instr(lower({col}), lower(?)) = 1",
}


class Q:
    """Un nodo del árbol de condiciones: hojas (campo__lookup, valor) o subárboles."""

    AND, OR = "AND", "OR"

    def __init__(self, *hijos, _conector=AND, _negado=False, **filtros):
        self.hijos = [*hijos, *sorted(filtros.items())]
        self.conector, self.negado = _conector, _negado

    def _combinar(self, otro, conector):
        if not isinstance(otro, Q):
            raise TypeError(otro)
        if not otro.hijos:
            return copy.copy(self)
        if not self.hijos:
            return copy.copy(otro)
        return Q(self, otro, _conector=conector)

    def __or__(self, otro):
        return self._combinar(otro, Q.OR)

    def __and__(self, otro):
        return self._combinar(otro, Q.AND)

    def __invert__(self):
        return Q(self, _negado=True)

    def __repr__(self):
        signo = "NOT " if self.negado else ""
        return f"<Q {signo}{self.conector}: {self.hijos!r}>"


def compilar_hoja(clave, valor, columnas, dentro_de_not):
    campo, _, lookup = clave.partition("__")
    lookup = lookup or "exact"
    if campo not in columnas:
        raise ValueError(f"campo desconocido: {campo!r}")
    if lookup == "isnull":
        return f"{campo} IS {'' if valor else 'NOT '}NULL", []
    if lookup == "exact" and valor is None:
        return f"{campo} IS NULL", []
    if lookup == "in":
        valores = list(valor)
        if not valores:
            return "0", []
        sql, params = f"{campo} IN ({', '.join('?' for _ in valores)})", valores
    elif lookup in LOOKUPS:
        sql, params = LOOKUPS[lookup].format(col=campo), [valor]
    else:
        raise ValueError(f"lookup desconocido: {lookup!r}")
    if dentro_de_not:
        sql = f"({sql} AND {campo} IS NOT NULL)"  # lógica de tres valores: NULL no debe colarse
    return sql, params


def compilar(nodo, columnas, dentro_de_not=False):
    """Devuelve (sql, params) del árbol; sql vacío si no hay condiciones."""
    dentro_de_not = dentro_de_not or nodo.negado
    partes, params = [], []
    for hijo in nodo.hijos:
        if isinstance(hijo, Q):
            sql, p = compilar(hijo, columnas, dentro_de_not)
        else:
            sql, p = compilar_hoja(*hijo, columnas, dentro_de_not)
        if sql:
            partes.append(sql if len(nodo.hijos) == 1 else f"({sql})")
            params.extend(p)
    sql = f" {nodo.conector} ".join(partes)
    if sql and nodo.negado:
        sql = f"NOT ({sql})"
    return sql, params


class QuerySet:
    def __init__(self, conn, tabla, columnas):
        self._conn, self._tabla, self._columnas = conn, tabla, tuple(columnas)
        self._donde = Q()
        self._orden = ()
        self._inicio, self._fin = 0, None
        self._cache = None

    # --- construir: siempre sobre un clon, nunca ejecuta SQL ---
    def _clonar(self):
        nuevo = copy.copy(self)  # copia superficial: _donde y _orden no se mutan nunca
        nuevo._cache = None
        return nuevo

    def _comprobar_sin_recorte(self, que):
        if self._inicio or self._fin is not None:
            raise TypeError(f"no se puede {que} un QuerySet recortado")

    def all(self):
        return self._clonar()

    def filter(self, *args, **kwargs):
        return self._filtrar(Q(*args, **kwargs))

    def exclude(self, *args, **kwargs):
        return self._filtrar(~Q(*args, **kwargs))

    def _filtrar(self, q):
        self._comprobar_sin_recorte("filtrar")
        compilar(q, self._columnas)  # valida campos y lookups ya, no al evaluar
        nuevo = self._clonar()
        nuevo._donde = self._donde & q
        return nuevo

    def order_by(self, *campos):
        self._comprobar_sin_recorte("reordenar")
        for campo in campos:
            if campo.removeprefix("-") not in self._columnas:
                raise ValueError(f"campo desconocido: {campo!r}")
        nuevo = self._clonar()
        nuevo._orden = campos
        return nuevo

    def __getitem__(self, k):
        if isinstance(k, slice):
            if (k.start or 0) < 0 or (k.stop or 0) < 0 or k.step not in (None, 1):
                raise ValueError("solo recortes positivos y sin paso")
            if self._cache is not None:
                return self._cache[k]
            nuevo = self._clonar()
            nuevo._inicio = self._inicio + (k.start or 0)
            if k.stop is not None:
                fin = self._inicio + k.stop
                nuevo._fin = fin if self._fin is None else min(fin, self._fin)
            if nuevo._fin is not None:
                nuevo._inicio = min(nuevo._inicio, nuevo._fin)
            return nuevo
        if not isinstance(k, int):
            raise TypeError(k)
        if k < 0:
            raise ValueError("no se admiten índices negativos")
        if self._cache is not None:
            return self._cache[k]
        filas = list(self[k : k + 1])
        if not filas:
            raise IndexError(k)
        return filas[0]

    # --- compilar ---
    def sql(self):
        sql = f"SELECT {', '.join(self._columnas)} FROM {self._tabla}"
        donde, params = compilar(self._donde, self._columnas)
        if donde:
            sql += f" WHERE {donde}"
        if self._orden:
            orden = (f"{c[1:]} DESC" if c.startswith("-") else f"{c} ASC" for c in self._orden)
            sql += f" ORDER BY {', '.join(orden)}"
        if self._fin is not None:
            sql += f" LIMIT {self._fin - self._inicio}"
        if self._inicio:
            sql += f" {'' if self._fin is not None else 'LIMIT -1 '}OFFSET {self._inicio}"
        return sql, tuple(params)

    # --- evaluar: aquí, y solo aquí, se ejecuta SQL ---
    def _evaluar(self):
        if self._cache is None:
            sql, params = self.sql()
            cursor = self._conn.execute(sql, params)
            nombres = [d[0] for d in cursor.description]
            self._cache = [dict(zip(nombres, fila)) for fila in cursor]
        return self._cache

    def __iter__(self):
        return iter(self._evaluar())

    def __len__(self):
        return len(self._evaluar())

    def __bool__(self):
        return bool(self._evaluar())

    def count(self):
        if self._cache is not None:
            return len(self._cache)
        sql, params = self.sql()
        return self._conn.execute(f"SELECT COUNT(*) FROM ({sql})", params).fetchone()[0]

    def exists(self):
        if self._cache is not None:
            return bool(self._cache)
        sql, params = self[:1].sql()
        return self._conn.execute(f"SELECT EXISTS ({sql})", params).fetchone()[0] == 1

    def first(self):
        qs = self if self._orden else self.order_by(self._columnas[0])
        for fila in qs[:1]:
            return fila
        return None

    def __repr__(self):
        if self._cache is None:
            return f"<QuerySet sin evaluar: {self.sql()[0]}>"
        return f"<QuerySet {self._cache!r}>"

# Un ejemplo con otra tabla
conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE libros (id INTEGER PRIMARY KEY, titulo TEXT NOT NULL, paginas INTEGER, idioma TEXT)")
conn.executemany("INSERT INTO libros (titulo, paginas, idioma) VALUES (?, ?, ?)",
                 [("Django por dentro", 490, "es"), ("Two Scoops", 530, "en"), ("Notas sueltas", None, None)])
libros = QuerySet(conn, "libros", ["id", "titulo", "paginas", "idioma"])
largos = libros.filter(Q(idioma="es") | Q(paginas__gt=500)).exclude(titulo__icontains="scoops").order_by("-paginas")[:5]
sql, params = largos.sql()
print(sql)
print(params)  # => ('es', 500, 'scoops')
print([libro["titulo"] for libro in largos])  # => ['Django por dentro']
print([libro["titulo"] for libro in libros.exclude(idioma="en")])  # => ['Django por dentro', 'Notas sueltas']

print(comprobar(QuerySet, Q))  # => todas las pruebas superadas
```

El SQL de `largos` (con `print(sql)`) queda así:

```text
SELECT id, titulo, paginas, idioma FROM libros WHERE ((idioma = ?) OR (paginas > ?)) AND (NOT ((instr(lower(titulo), lower(?)) > 0 AND titulo IS NOT NULL))) ORDER BY paginas DESC LIMIT 5
```

Detalles que merece la pena mirar:

- **Inmutable por fuera, barato por dentro.** Cada método que construye devuelve un clon hecho con `copy.copy`, y ningún atributo se muta después: `_donde` se sustituye por `self._donde & q`, y `Q._combinar` crea un nodo nuevo que apunta a los dos operandos. Compartir subárboles es seguro precisamente porque nadie los modifica. Django no puede permitírselo: su `Query` se modifica en sitio al añadir filtros y *joins*, y por eso cada `_chain()` copia el `Query` con `Query.clone()`. Es la razón de que encadenar cientos de `filter()` en un bucle tenga un coste visible en perfiles de Django.
- **La pereza tiene un único punto de entrada.** Todo pasa por `_evaluar()`, como en Django todo pasa por `_fetch_all()`. Si añades un método nuevo que necesita filas, llama a `_evaluar()` y heredas la caché gratis. Cuando revises código, busca qué operaciones evalúan: iterar, `len`, `bool`, `list`, indexar, `repr` (en Django, el `repr` de la consola evalúa hasta 21 filas) y los recortes con paso.
- **`exclude` no es `NOT`.** El `AND columna IS NOT NULL` dentro de cada negación es lo que hace que la lógica de tres valores de SQL se comporte como la de dos valores de Python. Es la diferencia entre `exclude(ciudad="Madrid")` y un `WHERE ciudad <> 'Madrid'` escrito a mano, que pierde las filas sin ciudad. Cuando migres consultas de SQL a Django, o al revés, ese es el sitio donde aparecen las diferencias.
- **Validar al construir, ejecutar al evaluar.** `_filtrar` compila el `Q` nuevo solo para comprobar campos y *lookups*, y tira el resultado. Es redundante (se compila otra vez al evaluar), pero mueve los errores al sitio donde se cometen. Django paga un coste parecido: `build_filter` resuelve campos y *joins* en cada `filter()`.
- **La caché es una foto, y vive lo que vive el objeto.** En las pruebas, la fila de Eva no aparece en `madrid` hasta que haces `madrid.all()`. En una vista de Django eso no suele importar, porque cada petición crea QuerySets nuevos; sí importa si guardas un QuerySet evaluado en un atributo de clase o a nivel de módulo, donde sirve datos viejos a todas las peticiones siguientes, un bug que aparece a menudo en código generado.
- **`count()` y `exists()` no rellenan la caché.** Por eso `if qs.exists(): for x in qs:` hace dos consultas, y `if qs: for x in qs:`, una. Ninguna es siempre mejor: `exists()` es más barata si luego no vas a recorrer el QuerySet; `bool(qs)` lo es si sí.
- **Los recortes no son listas.** `qs[1:3]` es otra consulta (con `LIMIT`), pero `qs_evaluado[1:3]` es una lista. Django tiene la misma asimetría, y por eso `qs[:5].filter(...)` falla con `TypeError` en un caso y con `AttributeError` en el otro.
</details>
