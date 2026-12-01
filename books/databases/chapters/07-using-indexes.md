# Usar bien los índices

Creas el índice que pedía la consulta lenta y el `EXPLAIN` sigue diciendo `Seq Scan`. O el índice se usa, pero la consulta apenas mejora, porque por cada entrada el motor va igualmente a la tabla. En el capítulo 6 viste cómo es un B-tree; ahora toca saber **cuándo** le sirve al planificador: depende de cuántas filas devuelve la consulta, de dónde están en el *heap*, de si el índice tiene todas las columnas que pides y de que la condición se escriba como el índice la entiende.

Vas a ver las tres formas de leer con un índice, los índices parciales, de expresión y con `INCLUDE`, el *skip scan* de la 18, por qué un índice no se usa y lo que cuesta al escribir. Los planes son reales, de PostgreSQL 19; donde la 18 difiere, está comprobado. Los costes del planificador son tema de los capítulos 10 y 11.

## La tabla de este capítulo

200.000 pedidos generados con aritmética. `cliente_id` reparte los pedidos de cada cliente por toda la tabla (`g % 5000`), `creado` crece con el `id` y solo los 500 últimos están pendientes, como en una tabla real donde lo vivo es lo reciente. Va en una base de datos propia, `c07`, que se borra al final: lo que VACUUM puede marcar como visible depende de las transacciones abiertas en la misma base de datos (capítulo 19), y así no estorban las de otros capítulos:

```python
import os
import re
from decimal import Decimal

import psycopg
from psycopg.conninfo import make_conninfo

DSN = os.environ.get("LIBRO_PG_DSN", "postgresql://postgres:libro@127.0.0.1:55433/libro")
admin = psycopg.connect(DSN, autocommit=True)
admin.execute("DROP DATABASE IF EXISTS c07 WITH (FORCE)")
admin.execute("CREATE DATABASE c07")   # base propia: el visibility map depende de sus transacciones
conn = psycopg.connect(make_conninfo(DSN, dbname="c07"), autocommit=True)
ESQUEMA = "c07"
conn.execute(f"DROP SCHEMA IF EXISTS {ESQUEMA} CASCADE")
conn.execute(f"CREATE SCHEMA {ESQUEMA}")
conn.execute(f"SET search_path = {ESQUEMA}")
conn.execute("SET max_parallel_workers_per_gather = 0")  # planes sin Gather (capítulo 13)

def filas(sql, *params):
    return conn.execute(sql, params).fetchall()

def plan(sql, *params):
    return "\n".join(f[0] for f in conn.execute("EXPLAIN (COSTS OFF) " + sql, params))

def analizar(sql, *params):
    opciones = "ANALYZE, COSTS OFF, TIMING OFF, BUFFERS OFF, SUMMARY OFF"
    return "\n".join(f[0] for f in conn.execute(f"EXPLAIN ({opciones}) " + sql, params))

conn.execute("""
    CREATE TABLE pedidos (
        id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        cliente_id int NOT NULL,
        estado     text NOT NULL,
        creado     timestamptz NOT NULL,
        total      numeric(10, 2) NOT NULL,
        email      text NOT NULL
    )""")
conn.execute("""
    INSERT INTO pedidos (cliente_id, estado, creado, total, email)
    SELECT g % 5000,
           CASE WHEN g > 199500 THEN 'pendiente'
                WHEN g % 10 = 0 THEN 'cancelado'
                WHEN g % 10 < 3 THEN 'enviado'
                ELSE 'entregado' END,
           timestamptz '2026-01-01 00:00+00' + g * interval '2 minutes',
           (g % 1000) + 0.99,
           'Cliente' || (g % 5000) || '@Ejemplo.com'
    FROM generate_series(1, 200000) g""")
conn.execute("CREATE INDEX pedidos_cliente ON pedidos (cliente_id)")
conn.execute("VACUUM ANALYZE pedidos")
print(filas("SELECT relpages FROM pg_class WHERE oid = 'pedidos'::regclass")[0][0] > 2000)  # => True
```

Unas 2.270 páginas de 8 KB (capítulo 2), unas 88 filas por página.

## Tres formas de leer con un índice

Un B-tree guarda, para cada clave, el **TID** de la fila: página y posición en el *heap* (capítulo 6). Lo caro no es encontrar las claves, sino ir a buscar las filas, cada una quizá en una página distinta. Según cuántas haya y cómo estén repartidas, el planificador elige:

```python
print("Index Scan using pedidos_pkey" in plan("SELECT * FROM pedidos WHERE id < 100"))  # => True
print("Bitmap Heap Scan" in plan("SELECT * FROM pedidos WHERE cliente_id = 7"))  # => True
print(plan("SELECT * FROM pedidos WHERE cliente_id < 3000").startswith("Seq Scan"))  # => True
```

- **Index scan.** Por cada entrada del índice, lee la página del *heap*. Los `id` bajos se insertaron seguidos: las 99 filas salen de dos páginas. Desperdigadas, cada entrada sería una lectura aleatoria, cuatro veces más cara que una secuencial para el planificador (`random_page_cost`, capítulo 3).
- **Bitmap scan.** Construye con el índice un mapa de bits de las **páginas** con filas candidatas y las lee **en orden físico**, una vez cada una. Es lo que hace con `cliente_id = 7`: 40 filas en 40 páginas distintas.
- **Seq scan.** Si la consulta devuelve el 60 % de la tabla, leerla entera es lo más barato, haya índice o no.

Lo que separa el primer caso del segundo es la **correlación** entre el orden del índice y el físico de la tabla, que `ANALYZE` mide por columna (capítulo 11): casi 1 para `id`, casi 0 para `cliente_id`. El *bitmap scan*, con `EXPLAIN (ANALYZE, BUFFERS)`:

```text
Bitmap Heap Scan on pedidos (actual rows=40.00 loops=1)
  Recheck Cond: (cliente_id = 7)
  Heap Blocks: exact=40
  Buffers: shared hit=40 read=2
  I/O Timings: shared read=0.015
  ->  Bitmap Index Scan on pedidos_cliente (actual rows=40.00 loops=1)
        Index Cond: (cliente_id = 7)
        Index Searches: 1
        Buffers: shared read=2
        I/O Timings: shared read=0.015
```

`Heap Blocks: exact=40` son las páginas del mapa; `Buffers` del nodo superior incluye a su hijo: 2 páginas de índice leídas fuera del buffer pool y 40 de *heap* que ya estaban. Si el mapa no cabe en `work_mem`, PostgreSQL recuerda solo páginas enteras, sin las filas, y aparece `lossy=N`: por eso existe `Recheck Cond`, que vuelve a evaluar la condición en esas páginas. `Index Searches` (nuevo en la 18) cuenta los descensos por el árbol; lo usarás con el *skip scan*.

Los mapas de bits de varios índices se **combinan** con `BitmapAnd` y `BitmapOr` antes de tocar la tabla:

```python
print("BitmapOr" in plan("SELECT * FROM pedidos WHERE cliente_id = 7 OR id = 8"))  # => True
print("= ANY" in plan("SELECT * FROM pedidos WHERE cliente_id = 7 OR cliente_id = 8"))  # => True
```

Lo segundo es nuevo en la 18: varios `OR` sobre la misma columna se convierten en `= ANY` y se resuelven en una pasada, en lugar de un `BitmapOr` con una rama por `OR`.

## Index-only scan y el visibility map

Si el índice tiene todas las columnas que pide la consulta, ¿para qué ir a la tabla? Por la **visibilidad**. `xmin` y `xmax` viven en la cabecera de la tupla, en el *heap* (capítulo 2), y el índice tiene entradas para versiones vivas, muertas y sin confirmar (capítulo 16): sin ver la tupla, no se sabe si tu transacción debe verla.

La salida es el ***visibility map***, un fichero aparte (`_vm`) con dos bits por página. El bit *all-visible* dice que todas las tuplas de la página son visibles para cualquier transacción. Un *index-only scan* lo consulta para la página de cada TID: si está puesto, se ahorra la visita; si no, va al *heap* y lo cuenta en `Heap Fetches`. Lo pone VACUUM (capítulo 19) y lo quita cualquier modificación de la página.

En una tabla nueva, `visitas` obliga a usar el *index-only scan* (con `SET LOCAL`, que se deshace al terminar la transacción) y devuelve sus `Heap Fetches`:

```python
conn.execute("CREATE TABLE lecturas (id int PRIMARY KEY, valor int)")
conn.execute("INSERT INTO lecturas SELECT g, g FROM generate_series(1, 100000) g")
conn.execute("ANALYZE lecturas")

def visitas(sql):
    with conn.transaction():
        for ajuste in ("enable_seqscan", "enable_bitmapscan", "enable_indexscan"):
            conn.execute(f"SET LOCAL {ajuste} = off")
        texto = analizar(sql)
    assert "Index Only Scan" in texto, texto
    return int(re.search(r"Heap Fetches: (\d+)", texto).group(1))

CUENTA = "SELECT count(*) FROM lecturas WHERE id <= 5000"
primera, segunda = visitas(CUENTA), visitas(CUENTA)
# En la 19: menos de 100 visitas la primera vez y ninguna la segunda. En la 18: 5000 las dos veces.
es_19 = conn.info.server_version >= 190000
print(primera < 100 if es_19 else primera == 5000, segunda == (0 if es_19 else 5000))  # => True True
```

Recién cargada, ninguna página está marcada. En la 18, el *index-only scan* va al *heap* por cada fila, las dos veces, hasta el próximo VACUUM: es un *index scan* con otro nombre. En la 19, la primera vez hace 23 visitas, una por página, y la segunda ninguna: **los escaneos normales pueden marcar páginas como *all-visible*** si, al leerlas, ven que todas sus tuplas son visibles para todos (en mis pruebas, también un `count(*)` secuencial). Es un detalle de implementación nuevo; el mecanismo de siempre es VACUUM:

```python
conn.execute("VACUUM lecturas")
print(visitas(CUENTA))  # => 0
conn.execute("UPDATE lecturas SET valor = valor + 1 WHERE id <= 100")
print(0 < visitas(CUENTA) < 5000)  # => True
conn.execute("VACUUM (INDEX_CLEANUP ON) lecturas")
print(visitas(CUENTA))  # => 0
```

Un `UPDATE` de 100 filas quita el bit de las páginas que toca, y el *index-only scan* visita el *heap* por **todas** las filas de esas páginas. ¿Y el `INDEX_CLEANUP ON`? Con un VACUUM normal no habría vuelto a cero: desde la 14, si las tuplas muertas afectan a menos del 2 % de las páginas, VACUUM se salta la limpieza de índices, los punteros muertos se quedan en el *heap* (los índices aún apuntan a ellos) y esa página no puede marcarse. Consecuencias:

- En una tabla que cambia sin parar, un *index-only scan* puede tener casi tantos `Heap Fetches` como filas; haz que autovacuum pase a menudo (capítulo 19).
- VACUUM solo marca una página si **ninguna** transacción abierta puede necesitar una versión antigua de sus filas. Una transacción olvidada en cualquier conexión deja todos tus *index-only scans* visitando el *heap* (si otra sesión tiene una abierta mientras ejecutas estos ejemplos, lo verás).

## Índices compuestos y ORDER BY con LIMIT

Un B-tree también **ordena**. Los cinco últimos pedidos de un cliente, el clásico de una API:

```python
ULTIMOS = "SELECT * FROM pedidos WHERE cliente_id = 7 ORDER BY creado DESC LIMIT 5"
print("Sort" in plan(ULTIMOS))  # => True
conn.execute("CREATE INDEX pedidos_cliente_creado ON pedidos (cliente_id, creado)")
print("Index Scan Backward using pedidos_cliente_creado" in plan(ULTIMOS), "Sort" in plan(ULTIMOS))  # => True False
conn.execute("DROP INDEX pedidos_cliente_creado")
```

Con `(cliente_id, creado)`, dentro de `cliente_id = 7` las entradas ya están por fecha: el motor recorre el índice hacia atrás y **para en la quinta fila**, en lugar de traer todos los pedidos del cliente y ordenarlos. Es la base de la paginación por *keyset* (capítulo 13).

## Índices parciales

Una cola de trabajo, los pedidos pendientes, los usuarios activos: consultas que miran una fracción pequeña de la tabla. Un índice parcial solo tiene entradas para las filas que cumplen su `WHERE`:

```python
conn.execute("CREATE INDEX pedidos_pendientes ON pedidos (creado) WHERE estado = 'pendiente'")
conn.execute("CREATE INDEX pedidos_creado ON pedidos (creado)")
tam = {i: filas("SELECT pg_relation_size(%s::regclass)", i)[0][0] for i in ("pedidos_pendientes", "pedidos_creado")}
print(tam["pedidos_creado"] > 100 * tam["pedidos_pendientes"])  # => True
conn.execute("DROP INDEX pedidos_creado")
COLA = "SELECT * FROM pedidos WHERE estado = 'pendiente' ORDER BY creado LIMIT 10"
print("Index Scan using pedidos_pendientes" in plan(COLA))  # => True
```

32 KB frente a 4,4 MB, y **solo se mantiene** cuando cambia una fila pendiente. Para usarlo, el planificador tiene que **demostrar** que la condición de la consulta implica la del índice. `estado IN ('pendiente', 'enviado')` no la implica. Y `estado = $1` en un plan genérico, tampoco, porque no conoce el valor:

```python
conn.execute("PREPARE cola(text) AS SELECT * FROM pedidos WHERE estado = $1 ORDER BY creado LIMIT 10")
with conn.transaction():
    conn.execute("SET LOCAL plan_cache_mode = force_generic_plan")
    print("pedidos_pendientes" in plan("EXECUTE cola('pendiente')"))  # => False
print("pedidos_pendientes" in plan("EXECUTE cola('pendiente')"))  # => True
conn.execute("DEALLOCATE cola")
```

Por defecto, PostgreSQL solo pasa al plan genérico si no sale más caro que los personalizados (capítulo 10); aquí no se elige, pero en consultas menos claras puede pasar. Si el valor es fijo, escríbelo como literal. Una variante muy útil es el **índice único parcial**: con borrado lógico, el email no puede repetirse entre los usuarios activos, pero sí entre los borrados.

```sql
CREATE UNIQUE INDEX usuarios_email_activo ON usuarios (email) WHERE borrado_en IS NULL;
```

## Índices de expresión

El login busca el email sin distinguir mayúsculas y el ORM genera `WHERE lower(email) = …`. Un índice sobre `email` no sirve: tiene valores de `email`, y la condición compara otra cosa. Hay que indexar **la expresión**:

```python
LOGIN = "SELECT * FROM pedidos WHERE lower(email) = 'cliente7@ejemplo.com'"
print(plan(LOGIN).startswith("Seq Scan"))  # => True
conn.execute("CREATE INDEX pedidos_email_lower ON pedidos (lower(email))")
conn.execute("ANALYZE pedidos")
print("pedidos_email_lower" in plan(LOGIN))  # => True
print("pedidos_email_lower" in plan("SELECT * FROM pedidos WHERE email = 'Cliente7@Ejemplo.com'"))  # => False
```

El planificador no razona sobre la función: compara árboles de expresiones, así que el índice solo sirve para `lower(email)`. El `ANALYZE` no es decorativo: PostgreSQL guarda estadísticas de cada expresión indexada. La función tiene que ser `IMMUTABLE`; pasar un `timestamptz` a fecha depende de la zona horaria de la sesión:

```python
try:
    conn.execute("CREATE INDEX ON pedidos ((creado::date))")
except psycopg.errors.InvalidObjectDefinition as e:
    print(e.sqlstate, "IMMUTABLE" in str(e))  # => 42P17 True
```

Para «los pedidos del 1 de marzo» no hace falta: un rango (`creado >= '2026-03-01' AND creado < '2026-03-02'`) usa un índice normal sobre `creado`. Si necesitas la fecha, fija la zona: `((creado AT TIME ZONE 'UTC')::date)` sí es inmutable.

## Índices con INCLUDE

Sumar lo que ha gastado un cliente necesita `cliente_id` para buscar y `total` para sumar. Con `INCLUDE`, el índice lleva `total` como **carga útil**:

```python
GASTO = "SELECT sum(total) FROM pedidos WHERE cliente_id = 7"
print("Bitmap Heap Scan" in plan(GASTO))  # => True
conn.execute("CREATE INDEX pedidos_cliente_total ON pedidos (cliente_id) INCLUDE (total)")
print("Index Only Scan using pedidos_cliente_total" in plan(GASTO))  # => True
conn.execute("DROP INDEX pedidos_cliente_total")
```

¿Por qué no `(cliente_id, total)`? Valdría aquí, pero las columnas de `INCLUDE` solo están en las hojas, no en la clave: no sirven para buscar ni para ordenar, a cambio de páginas internas más pequeñas. Y se pueden añadir a un índice único **sin cambiar qué es único**: `UNIQUE (email) INCLUDE (nombre)` sigue exigiendo emails únicos; `UNIQUE (email, nombre)`, no.

## Skip scan (PostgreSQL 18)

Tienes un índice `(estado, creado)` para los listados por estado, y aparece una consulta que filtra solo por fecha. Hasta la 17, sin condición sobre la primera columna, el índice solo servía recorriéndolo **entero**. Desde la 18, el B-tree hace ***skip scan***: trata la primera columna como `estado = ANY (todos sus valores)` y desciende por el árbol una vez por valor, saltándose lo demás:

```python
conn.execute("CREATE INDEX pedidos_estado_creado ON pedidos (estado, creado)")
UN_DIA = "SELECT count(*) FROM pedidos WHERE creado >= '2026-03-01' AND creado < '2026-03-02'"
salida = analizar(UN_DIA)
busquedas = int(re.search(r"Index Searches: (\d+)", salida).group(1))
print("pedidos_estado_creado" in salida, 4 <= busquedas < 20)  # => True True
conn.execute("DROP INDEX pedidos_estado_creado")
```

En el plan, `Index Cond` solo habla de `creado`: el salto es interno, y lo delata `Index Searches: 8`. Con cuatro estados hizo 8 descensos (los estados más las búsquedas del valor siguiente) en lugar de recorrer 200.000 entradas. Solo compensa si la primera columna tiene **pocos valores distintos**: con `(cliente_id, creado)` serían 5.000 descensos y el planificador prefiere el `Seq Scan`. El consejo del capítulo 6 sobre el orden de las columnas sigue en pie, pero un índice que «empieza mal» ya no es inútil para lo demás.

## Por qué no se usa tu índice

Primero, averigua si el índice **puede** usarse: con `enable_seqscan = off`, si el planificador aún elige el escaneo secuencial (y desde la 18 lo marca con `Disabled: true`), el índice no es aplicable. Las causas habituales:

**1. Devuelve demasiadas filas.** El 70 % de los pedidos están entregados; ningún índice ayuda a leer el 70 % de una tabla.

**2. Hay una operación sobre la columna.** El índice tiene `cliente_id`, no `cliente_id + 0`, `creado::date` ni `coalesce(cliente_id, 0)`. Despeja la columna o crea un índice de expresión:

```python
with conn.transaction():
    conn.execute("SET LOCAL enable_seqscan = off")
    print("Disabled: true" in plan("SELECT * FROM pedidos WHERE cliente_id + 0 = 7"))  # => True
```

**3. Los tipos no coinciden.** El más traicionero, porque viene de Python. Al comparar un `int` con un `numeric`, PostgreSQL no convierte el valor (perdería información): convierte **la columna**, y ya es una operación sobre ella. psycopg 3 envía cada valor con su tipo y, para los `int`, elige el más pequeño que sirve:

```python
print(plan("SELECT * FROM pedidos WHERE cliente_id = %s", 7).splitlines()[1].strip())  # => Recheck Cond: (cliente_id = '7'::smallint)
print("(cliente_id)::numeric" in plan("SELECT * FROM pedidos WHERE cliente_id = %s", Decimal("7")))  # => True
print("(cliente_id)::double precision" in plan("SELECT * FROM pedidos WHERE cliente_id = %s", 7.0))  # => True
```

`smallint` contra `integer` no es problema: los enteros comparten familia de operadores en el B-tree. Un `Decimal` o un `float`, sí: un id que llega de un JSON como `1.0` o de un campo de Pydantic mal tipado. Búscalo en el plan: `::numeric` sobre la columna.

**4. `LIKE` y la *collation*.** La base de datos de este libro usa `en_US.utf8`, la habitual en las imágenes de Docker. En esa ordenación, los valores con un prefijo no forman un rango contiguo de bytes, así que un B-tree normal no sirve para `LIKE 'abc%'`. Hace falta `text_pattern_ops` (o `COLLATE "C"`), que compara byte a byte:

```python
conn.execute("CREATE INDEX pedidos_email ON pedidos (email)")
PREFIJO = "SELECT * FROM pedidos WHERE email LIKE %s"
print(plan(PREFIJO, "Cliente7@%").startswith("Seq Scan"))  # => True
conn.execute("CREATE INDEX pedidos_email_patron ON pedidos (email text_pattern_ops)")
print("pedidos_email_patron" in plan(PREFIJO, "Cliente7@%"))  # => True
print(plan(PREFIJO, "%7@Ejemplo.com").startswith("Seq Scan"))  # => True
```

El prefijo se convierte en un rango (`email ~>=~ 'Cliente7@' AND email ~<~ 'Cliente7A'`). Ese índice no sirve para `ORDER BY email` con la *collation* normal, y una consulta con otra *collation* no aprovecha el índice normal. `LIKE '%texto'` no lo resuelve ningún B-tree, porque no hay prefijo: es trabajo para los trigramas (capítulo 8).

**5. Estadísticas o tamaños engañosos.** Si el planificador cree que vienen medio millón de filas cuando son diez, acierta según sus números (capítulo 11). Y con cuatro páginas, leerlas todas es más barato que bajar por un índice: no juzgues un plan con los cien registros de desarrollo.

## El precio de cada índice

Cada `INSERT` añade una entrada a **cada** índice, y cada una va al WAL (capítulo 4). `EXPLAIN (ANALYZE, WAL)` cuenta lo que escribe una sentencia, sin interferencias de otras sesiones:

```python
def wal(sql):
    salida = "\n".join(f[0] for f in conn.execute("EXPLAIN (ANALYZE, WAL, COSTS OFF, TIMING OFF) " + sql))
    registros, bytes_wal = re.search(r"WAL: records=(\d+).*? bytes=(\d+)", salida).groups()
    return int(registros), int(bytes_wal)

medidas = {}
for n in (0, 3, 6):
    conn.execute("DROP TABLE IF EXISTS eventos")
    conn.execute("CREATE TABLE eventos (id int PRIMARY KEY, a int, b int, c int, d int, e int, f int)")
    for columna in "abcdef"[:n]:
        conn.execute(f"CREATE INDEX ON eventos ({columna})")
    medidas[n] = wal("INSERT INTO eventos SELECT g, g, g, g, g, g, g FROM generate_series(1, 50000) g")
print([round(medidas[n][0] / 50000) for n in (0, 3, 6)])  # => [2, 5, 8]
print(medidas[6][1] > 3 * medidas[0][1])  # => True
```

Dos registros por fila sin índices secundarios (tupla y clave primaria), cinco con tres y ocho con seis: 27 MB de WAL frente a 7,5 MB y, en mis pruebas, unas cuatro veces más tiempo. Ese WAL lo reciben también las réplicas (capítulo 22).

El segundo coste es más sutil. Un `UPDATE` que no cambia ninguna columna indexada puede ser ***HOT*** (*heap-only tuple*): la versión nueva va a la misma página y los índices no se tocan (capítulo 16). Si la columna aparece en **cualquier** índice, aunque nadie lo use, se acabó:

```python
conn.execute("CREATE TABLE articulos (id int PRIMARY KEY, visitas int, estado text) WITH (fillfactor = 90)")
conn.execute("INSERT INTO articulos SELECT g, 0, 'borrador' FROM generate_series(1, 10000) g")
conn.execute("CREATE INDEX ON articulos (estado)")
CONTADORES = """SELECT pg_stat_get_xact_tuples_updated('articulos'::regclass),
                     pg_stat_get_xact_tuples_hot_updated('articulos'::regclass)"""

def hot(sql):
    with conn.transaction():
        antes = filas(CONTADORES)[0]
        conn.execute(sql)
        despues = filas(CONTADORES)[0]
    return despues[0] - antes[0], despues[1] - antes[1]

print(hot("UPDATE articulos SET visitas = visitas + 1 WHERE mod(id, 20) = 0"))  # => (500, 500)
print(hot("UPDATE articulos SET estado = 'publicado' WHERE mod(id, 20) = 0"))  # => (500, 0)
```

`pg_stat_get_xact_*` lee los contadores aún no volcados de tu sesión; la diferencia dentro de la transacción es lo que hizo la sentencia. Las visitas son HOT gracias al hueco de `fillfactor = 90` (capítulo 2); cambiar `estado`, indexado, nunca. Un índice «por si acaso» sobre `actualizado_en` o un contador encarece todos los `UPDATE` que lo tocan. Los que nadie usa se encuentran con `idx_scan` en `pg_stat_user_indexes` (capítulo 14).

## Resumen

- **Index scan**: una visita al *heap* por entrada; compensa con pocas filas o con correlación alta. **Bitmap scan**: lee las páginas candidatas en orden físico, una vez cada una, y combina índices.
- **Index-only scan**: evita el *heap* solo en páginas *all-visible*; las marca VACUUM y, en la 19, también las lecturas normales. Mira `Heap Fetches`.
- `(a, b)` resuelve `WHERE a = ? ORDER BY b LIMIT n` leyendo `n` filas.
- **Parciales**: pequeños y baratos, si la consulta implica su condición (un parámetro genérico no lo hace). **De expresión**: solo para la misma expresión inmutable. **`INCLUDE`**: columnas extra sin tocar la clave ni la unicidad.
- **Skip scan** (18): índice compuesto sin condición sobre una primera columna con pocos valores.
- Un índice no se usa por demasiadas filas, operaciones sobre la columna, tipos distintos (`Decimal`, `float`), `LIKE` sin `text_pattern_ops`, estadísticas malas o tablas pequeñas.
- Cada índice multiplica el WAL de las escrituras y puede romper los *HOT updates*.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un <i>index-only scan</i> muestra <code>Heap Fetches: 0</code> en pruebas y casi tantos como filas en producción, con la misma tabla y el mismo índice. Da dos explicaciones.</summary>

El bit *all-visible* depende de la historia de la tabla, no de su definición:

1. **Producción modifica la tabla sin parar.** Cada escritura quita el bit de su página hasta que autovacuum vuelve a pasar; en pruebas nadie la tocó. Solución: umbrales de autovacuum propios para esa tabla (capítulo 19).
2. **Algo retiene el horizonte.** Una sesión `idle in transaction` que ya escribió, un informe de horas en `REPEATABLE READ` o una réplica con `hot_standby_feedback` impiden a VACUUM marcar páginas. Se ve en `pg_stat_activity` por `backend_xid` y `backend_xmin` (capítulo 19), y la réplica, en `pg_replication_slots` (capítulo 22).

</details>

<details class="ej" markdown="1">
<summary>2. El panel de soporte lista pedidos pendientes por email sin distinguir mayúsculas, del más antiguo al más reciente: <code>WHERE lower(email) = ? AND estado = 'pendiente' ORDER BY creado LIMIT 20</code>. Diseña un único índice que la resuelva sin ordenar y compruébalo.</summary>

La expresión va primero (igualdad), la fecha después (orden) y el estado fijo en el `WHERE` del índice:

```python
conn.execute("CREATE INDEX pedidos_soporte ON pedidos (lower(email), creado) WHERE estado = 'pendiente'")
SOPORTE = """SELECT id, creado FROM pedidos
             WHERE lower(email) = 'cliente4600@ejemplo.com' AND estado = 'pendiente'
             ORDER BY creado LIMIT 20"""
p = plan(SOPORTE)
print("pedidos_soporte" in p, "Sort" in p)  # => True False
print(len(filas(SOPORTE)))  # => 1
conn.execute("DROP INDEX pedidos_soporte")
```

Tiene 500 entradas y no encarece las escrituras del resto de pedidos. `(estado, lower(email), creado)` sin `WHERE` también serviría, pero indexa 200.000 filas para usar 500. Y no pases `'pendiente'` como parámetro.
</details>

<details class="ej" markdown="1">
<summary>3. Un endpoint de Django filtra con <code>email__istartswith=q</code>, que genera <code>WHERE UPPER("email"::text) LIKE UPPER(%s)</code>. El índice sobre <code>lower(email)</code> no se usa. ¿Por qué, y qué índice crearías?</summary>

Por dos motivos: la expresión es otra (`upper` frente a `lower`) y, aunque fuera la misma, un B-tree con `en_US.utf8` no sirve para `LIKE` con prefijo. Hace falta la misma expresión con `text_pattern_ops`:

```python
conn.execute("CREATE INDEX pedidos_email_upper ON pedidos (upper(email) text_pattern_ops)")
DJANGO = 'SELECT id FROM pedidos WHERE UPPER("email"::text) LIKE UPPER(%s)'
print("pedidos_email_upper" in plan(DJANGO, "cliente7@%"))  # => True
print(len(filas(DJANGO, "cliente7@%")))  # => 40
conn.execute("DROP INDEX pedidos_email_upper")
```

El `::text` de Django desaparece porque `email` ya es `text`. El parámetro funciona porque la consulta se planifica con su valor y el planificador calcula el rango del prefijo. Si alguien cambia a `email__icontains`, el patrón empieza por `%` y vuelve el `Seq Scan`: para eso están los trigramas (capítulo 8). En la migración, `AddIndexConcurrently` (capítulo 23).
</details>

```python
conn.close()
admin.execute("DROP DATABASE c07 WITH (FORCE)")
admin.close()
```
