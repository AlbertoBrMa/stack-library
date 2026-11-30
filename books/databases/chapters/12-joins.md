# Joins por dentro

Un `JOIN` no dice cómo combinar las filas, y PostgreSQL sabe hacerlo de tres formas: recorrer una tabla y buscar en la otra para cada fila (*nested loop*), meter una en una tabla hash y sondearla con la otra (*hash join*) o recorrer las dos ordenadas a la vez (*merge join*). Cada una gana en un terreno, y elegir mal es la diferencia entre milisegundos y minutos. Con cinco tablas, además, hay que decidir el **orden**; con doce, hay tantos órdenes que el planificador deja de buscar el mejor.

En este capítulo vas a ver los tres algoritmos, forzarlos con `SET enable_*` para compararlos sobre los mismos datos, qué hace Memoize, cómo se elige el orden (`join_collapse_limit`, GEQO), cómo `EXISTS` y `NOT IN` se convierten en *semi-* y *anti-joins* (con la novedad de la 19) y qué joins elimina el planificador. Detrás de todas estas decisiones están las estimaciones del capítulo 11.

## Las tablas del capítulo

10.000 clientes, 200.000 pedidos (20 por cliente, repartidos por la tabla) con índice por `cliente_id`, y una tabla de bajas con uno de cada tres clientes. Sin paralelismo, para leer mejor los planes (capítulo 13).

```python
import os
import psycopg

DSN = os.environ.get("LIBRO_PG_DSN", "postgresql://postgres:libro@127.0.0.1:55433/libro")
conn = psycopg.connect(DSN, autocommit=True)
ESQUEMA = "c12"
conn.execute(f"DROP SCHEMA IF EXISTS {ESQUEMA} CASCADE")
conn.execute(f"CREATE SCHEMA {ESQUEMA}")
conn.execute(f"SET search_path = {ESQUEMA}")

def filas(sql, *params):
    return conn.execute(sql, params).fetchall()

def plan(sql, *params):
    return "\n".join(f[0] for f in conn.execute("EXPLAIN (COSTS OFF) " + sql, params))

def plan_json(sql, opciones=""):
    prefijo = f"EXPLAIN ({opciones + ', ' if opciones else ''}FORMAT JSON) "
    return conn.execute(prefijo + sql).fetchone()[0][0]["Plan"]

def ajustes_de_sesion():
    conn.execute(f"SET search_path = {ESQUEMA}")
    conn.execute("SET jit = off")
    conn.execute("SET max_parallel_workers_per_gather = 0")

ajustes_de_sesion()
conn.execute("CREATE TABLE clientes (id int PRIMARY KEY, pais text NOT NULL, alta date NOT NULL)")
conn.execute("""INSERT INTO clientes SELECT i, (ARRAY['ES', 'PT', 'FR', 'IT'])[1 + i % 4],
                date '2020-01-01' + i % 2000 FROM generate_series(1, 10000) i""")
conn.execute("CREATE TABLE pedidos (id int PRIMARY KEY, cliente_id int NOT NULL, total int NOT NULL)")
conn.execute("""INSERT INTO pedidos SELECT i, 1 + (i * 7) % 10000, i % 1000
                FROM generate_series(1, 200000) i""")
conn.execute("CREATE INDEX ON pedidos (cliente_id)")
conn.execute("CREATE TABLE bajas (cliente_id int)")
conn.execute("INSERT INTO bajas SELECT i FROM generate_series(1, 10000, 3) i")
for tabla in ("clientes", "pedidos", "bajas"):
    conn.execute(f"VACUUM ANALYZE {tabla}")
print(filas("SELECT count(*) FROM pedidos p JOIN clientes c ON c.id = p.cliente_id"))  # => [(200000,)]
```

## *Nested loop*

Por cada fila **externa**, el ejecutor reinicia el lado **interno** (`ExecReScan`) con los valores de esa fila como parámetros. Sin índice son N × M comparaciones; con índice dentro, un descenso por el B-tree (capítulo 6) por fila, y con pocas filas fuera es imbatible.

```python
consulta = """SELECT c.id, p.total FROM clientes c JOIN pedidos p ON p.cliente_id = c.id
              WHERE c.id < 50"""
raiz = plan_json(consulta, "ANALYZE")
print(raiz["Node Type"], raiz["Plans"][1]["Actual Loops"], "cliente_id = c.id" in plan(consulta))  # => Nested Loop 49 True
```

El lado interno tiene la condición `cliente_id = c.id`: un **índice parametrizado**, que usa un valor de la fila externa, y que se ejecuta 49 veces (`loops=49`). Es el plan típico de «los pedidos de estos 50 clientes» en una API, y tarda menos de un milisegundo. El peligro: el coste crece con las filas externas, y si se estimaron 50 y llegan 50.000 (capítulo 11), son 50.000 descensos.

Es también el único método para condiciones que **no son igualdades** (`<`, rangos, `LIKE`). Si desactivas los tres, sigue ahí:

```python
for metodo in ("nestloop", "hashjoin", "mergejoin"):
    conn.execute(f"SET enable_{metodo} = off")
print(plan("SELECT * FROM pedidos p JOIN clientes c ON p.cliente_id < c.id").splitlines()[:2])  # => ['Nested Loop', '  Disabled: true']
conn.execute("RESET ALL")
ajustes_de_sesion()
```

## Qué hace de verdad `SET enable_*`

`Disabled: true` lo explica: los `enable_*` **no prohíben** un método, lo desaconsejan. Hasta la 17, un camino desactivado recibía un coste extra de 10¹⁰ (`disable_cost`). Desde la 18, cada camino cuenta sus nodos desactivados y el planificador compara **primero ese número** y después el coste, y `EXPLAIN` marca esos nodos. Si no hay alternativa, se usa el desactivado.

Son herramientas de **diagnóstico**: «¿cuánto cree el planificador que costaría la alternativa, y cuánto cuesta de verdad?». La misma consulta (200.000 filas) con cada método:

```python
CONSULTA = "SELECT c.pais, p.total FROM pedidos p JOIN clientes c ON p.cliente_id = c.id"

def con_desactivados(*metodos):
    for m in metodos:
        conn.execute(f"SET enable_{m} = off")
    raiz = plan_json(CONSULTA)
    for m in metodos:
        conn.execute(f"RESET enable_{m}")
    return raiz["Node Type"], raiz["Total Cost"]

elegido, sin_hash, solo_nested = con_desactivados(), con_desactivados("hashjoin"), con_desactivados("hashjoin", "mergejoin")
print(elegido[0], sin_hash[0], solo_nested[0])  # => Hash Join Merge Join Nested Loop
print(elegido[1] < sin_hash[1] < solo_nested[1])  # => True
```

Con PostgreSQL 19 en mi máquina, todo en memoria (mediana de cinco `EXPLAIN ANALYZE`):

| Plan | Coste estimado | Tiempo real |
|---|---|---|
| *Hash join* (el elegido) | 3.887 | 22,7 ms |
| *Merge join* sobre los dos índices | 10.935 | 55,7 ms |
| *Nested loop* con Memoize | 11.127 | 46,9 ms |
| *Nested loop* sin Memoize | 13.697 | 54,1 ms |

Para combinar tablas enteras, el *hash join* gana con claridad, en coste y en tiempo. Que *merge* y *nested loop* salgan invertidos dice algo del modelo: el *merge join* lee `pedidos` por el índice, saltando por toda la tabla, y con todo en caché eso no cuesta lo que el modelo supone (capítulo 10).

## *Hash join*

Dos fases. En la de **construcción**, el nodo `Hash` lee entero el lado interno (el que se estima más pequeño) y lo mete en una tabla hash por la clave. En la de **sondeo**, el `Hash Join` lee el externo fila a fila y busca cada clave. Solo sirve para **igualdades** cuyo operador tenga función hash (`oprcanhash` en `pg_operator`). En el plan elegido de antes:

```text
Hash Join  (cost=280.00..3887.22 rows=200000 width=7) (actual time=1.166..23.019 rows=200000.00 loops=1)
  Hash Cond: (p.cliente_id = c.id)
  ->  Seq Scan on pedidos p  (cost=0.00..3082.00 rows=200000 width=8) (actual time=0.003..4.281 rows=200000.00 loops=1)
  ->  Hash  (cost=155.00..155.00 rows=10000 width=7) (actual time=1.109..1.110 rows=10000.00 loops=1)
        Buckets: 16384  Batches: 1  Memory Usage: 519kB
        ->  Seq Scan on clientes c  (cost=0.00..155.00 rows=10000 width=7) (actual time=0.004..0.404 rows=10000.00 loops=1)
```

`Batches: 1` significa que todo cupo en memoria. El límite es `work_mem × hash_mem_multiplier` (4 MB × 2 por defecto) **por nodo hash**: tres *hash joins* pueden usar el triple, y cada conexión del pool puede estar haciendo lo mismo.

Si no cabe, se parte en **lotes** (el *hybrid hash join* de `nodeHash.c`): las filas se reparten según bits de su hash; las del primer lote se quedan en memoria y las demás van a ficheros temporales, de los dos lados. Al acabar un lote, se carga el siguiente. Funciona con cualquier tamaño, pero las filas de los demás lotes se escriben y se leen una vez más:

```python
conn.execute("SET work_mem = '64kB'")
raiz = plan_json("SELECT count(*) FROM pedidos p JOIN pedidos q ON q.id = p.id + 1", "ANALYZE")
conn.execute("RESET work_mem")
union = raiz["Plans"][0]
print(union["Node Type"], union["Plans"][1]["Hash Batches"] > 1, union["Temp Written Blocks"] > 0)  # => Hash Join True True
```

En el texto del plan (PostgreSQL 19), el nodo `Hash Join` muestra `Buffers: shared hit=1082 read=1082, temp read=1170 written=1170`, y su `Hash`, `Buckets: 16384  Batches: 32  Memory Usage: 350kB`. `Batches` mayor que 1 y `temp` son la firma de un *hash join* que no cupo. En una consulta frecuente, sube `work_mem` **para esa transacción** (`SET LOCAL work_mem = '64MB'`), no para todo el servidor. Si sale `Batches: 32 (originally 8)`, el lado interno resultó mayor de lo estimado. Y con una clave muy sesgada (un valor con millones de filas), un lote puede no caber por mucho que se divida: todas esas filas tienen el mismo hash.

## *Merge join*

Recorre los dos lados **ordenados por la clave**, avanzando siempre el que va por detrás. No necesita tabla hash ni búsquedas aleatorias, pero exige el orden: lo dan índices o un `Sort`. También solo vale para igualdades (operadores *mergejoinable*, de una clase B-tree).

```python
conn.execute("SET enable_hashjoin = off")
conn.execute("SET enable_nestloop = off")
raiz = plan_json("""SELECT c.pais, p.total FROM pedidos p JOIN clientes c ON p.cliente_id = c.id
                    WHERE p.total < 10""", "ANALYZE")
conn.execute("RESET enable_hashjoin")
conn.execute("RESET enable_nestloop")
print(raiz["Node Type"], raiz["Plans"][1]["Node Type"], raiz["Plans"][0]["Actual Rows"] < 10000)  # => Merge Join Sort True
```

```text
Merge Join  (cost=3690.58..4069.23 rows=1976 width=7) (actual time=4.499..5.303 rows=2000.00 loops=1)
  Merge Cond: (c.id = p.cliente_id)
  ->  Index Scan using clientes_pkey on clientes c  (cost=0.29..324.29 rows=10000 width=7) (actual time=0.009..0.517 rows=9065.00 loops=1)
        Index Searches: 1
  ->  Sort  (cost=3690.29..3695.24 rows=1978 width=8) (actual time=4.488..4.509 rows=2000.00 loops=1)
        Sort Key: p.cliente_id
        Sort Method: quicksort  Memory: 95kB
        ->  Seq Scan on pedidos p  (cost=0.00..3582.00 rows=1978 width=8) (actual time=0.005..4.350 rows=2000.00 loops=1)
              Filter: (total < 10)
              Rows Removed by Filter: 198000
```

Un lado viene ordenado por la clave primaria y el otro pasa por un `Sort`. Fíjate en `rows=9065.00`: el *merge join* dejó de leer `clientes` al agotarse el otro lado, porque ningún cliente posterior podía casar. Es el método natural cuando las entradas ya vienen ordenadas (dos índices por la clave, o un `ORDER BY` por esa clave que hay que hacer de todos modos) o son demasiado grandes para una tabla hash.

## Memoize

En el *nested loop* forzado, 200.000 pedidos buscan solo 10.000 clientes distintos: cada cliente se busca veinte veces. **Memoize** (14) es una caché entre el *nested loop* y su lado interno, indexada por el valor del parámetro:

```python
conn.execute("SET enable_hashjoin = off")
conn.execute("SET enable_mergejoin = off")
cache = plan_json(CONSULTA, "ANALYZE")["Plans"][1]
conn.execute("RESET enable_hashjoin")
conn.execute("RESET enable_mergejoin")
print(cache["Node Type"], cache["Cache Hits"], cache["Cache Misses"])  # => Memoize 190000 10000
```

```text
  ->  Memoize  (cost=0.30..0.31 rows=1 width=7) (actual time=0.000..0.000 rows=1.00 loops=200000)
        Cache Key: p.cliente_id
        Cache Mode: logical
        Estimates: capacity=10011 distinct keys=10011 lookups=200000 hit percent=94.99%
        Hits: 190000  Misses: 10000  Evictions: 0  Overflows: 0  Memory Usage: 1055kB
        ->  Index Scan using clientes_pkey on clientes c  (cost=0.29..0.30 rows=1 width=7) (actual time=0.000..0.000 rows=1.00 loops=10000)
              Index Cond: (id = p.cliente_id)
              Index Searches: 10000
```

El índice se ejecutó 10.000 veces, no 200.000. La línea `Estimates` (nueva en la 19; la 18 no la muestra) enseña lo que esperaba el planificador, y ahí está la clave de Memoize: depende de estimar los valores distintos del parámetro (`n_distinct`, capítulo 11) y de que quepan en `work_mem × hash_mem_multiplier`. Si estima mal, verás `Evictions` sin parar y ningún ahorro. La 19 lo permite también en el lado interno de los *anti-joins*.

## El orden de los joins

Con *n* tablas, el número de árboles de join posibles crece más deprisa que *n*!. Hasta cierto tamaño, el planificador usa **programación dinámica** al estilo de System R (`src/backend/optimizer/path/joinrels.c`): el mejor plan de cada pareja, luego de cada trío a partir de las parejas, y así hasta el conjunto completo. Lo limitan `join_collapse_limit` (8; cuántas tablas unidas con `JOIN` explícito puede reordenar) y `from_collapse_limit` (8; lo mismo con subconsultas aplanables del `FROM`). Con `join_collapse_limit = 1`, sigue **el orden escrito**:

```python
conn.execute("CREATE TABLE paises (codigo text PRIMARY KEY, nombre text NOT NULL)")
conn.execute("INSERT INTO paises VALUES ('ES', 'España'), ('PT', 'Portugal'), ('FR', 'Francia'), ('IT', 'Italia')")
conn.execute("ANALYZE paises")
TRES = """SELECT count(*) FROM pedidos p JOIN clientes c ON c.id = p.cliente_id
          JOIN paises pa ON pa.codigo = c.pais WHERE pa.nombre = 'Portugal' AND p.total = 7"""
libre = plan_json(TRES)
conn.execute("SET join_collapse_limit = 1")
escrito = plan_json(TRES)
conn.execute("RESET join_collapse_limit")
print(libre["Total Cost"] < escrito["Total Cost"])  # => True
```

```text
Aggregate  (cost=3245.75..3245.76 rows=1 width=8)
  ->  Nested Loop  (cost=1.36..3245.62 rows=50 width=0)
        ->  Hash Join  (cost=1.06..210.12 rows=2500 width=4)
              Hash Cond: (c.pais = pa.codigo)
              ->  Seq Scan on clientes c  (cost=0.00..155.00 rows=10000 width=7)
              ->  Hash  (cost=1.05..1.05 rows=1 width=3)
                    ->  Seq Scan on paises pa  (cost=0.00..1.05 rows=1 width=3)
                          Filter: (nombre = 'Portugal'::text)
        ->  Index Scan using pedidos_cliente_id_idx on pedidos p  (cost=0.29..1.20 rows=1 width=4)
              Index Cond: (cliente_id = c.id)
              Filter: (total = 7)
```

Libre, empieza por lo más selectivo (`paises`, 1 fila) y busca los pedidos por índice; con el orden escrito, empieza por `pedidos ⋈ clientes` y sale más caro. En general, **el orden en que escribes los `JOIN` no importa**, salvo con `LEFT JOIN` (no siempre reordenables) y por encima del límite.

Con **12 o más** elementos en el `FROM` (`geqo_threshold`), entra **GEQO** (*Genetic Query Optimizer*, `src/backend/optimizer/geqo/`): genera órdenes como individuos, los cruza durante unas generaciones y se queda con el mejor. Encuentra un plan razonable, no el óptimo. Las vistas que llaman a vistas, típicas de algunos ORM e informes, cruzan ese umbral sin que nadie lo note.

## *Semi-joins* y *anti-joins*

`EXISTS` e `IN (subconsulta)` no deben **duplicar** filas: un cliente con veinte pedidos aparece una vez. El planificador los convierte en un ***semi-join***, que para cada fila externa se conforma con **una** coincidencia:

```python
p = plan("SELECT count(*) FROM clientes c WHERE EXISTS (SELECT 1 FROM pedidos p WHERE p.cliente_id = c.id)")
print(p.splitlines()[1].strip())  # => ->  Nested Loop Semi Join
```

Puede ser *nested loop*, *hash* o *merge*, o bien quitar duplicados del lado interno (`HashAggregate`, `Unique`) y hacer un join normal, algo frecuente con `IN (SELECT ...)`. La 18 añadió el *right semi join*, que construye la tabla hash con el lado externo cuando la subconsulta es la grande. `NOT EXISTS` es el contrario, un ***anti-join***: la fila pasa si **no** hay coincidencias.

```python
p = plan("SELECT count(*) FROM clientes c WHERE NOT EXISTS (SELECT 1 FROM bajas b WHERE b.cliente_id = c.id)")
print("Anti Join" in p)  # => True
```

### La trampa de `NOT IN`

`NOT IN` parece lo mismo, pero el **estándar SQL** dice que `x NOT IN (1, 2, NULL)` es `x <> 1 AND x <> 2 AND x <> NULL`, y lo último es desconocido: nunca es verdadero. Un solo NULL en la subconsulta vacía el resultado:

```python
NOT_IN = "SELECT count(*) FROM clientes c WHERE c.id NOT IN (SELECT cliente_id FROM bajas)"
NOT_EXISTS = "SELECT count(*) FROM clientes c WHERE NOT EXISTS (SELECT 1 FROM bajas b WHERE b.cliente_id = c.id)"
print(filas(NOT_IN), filas(NOT_EXISTS))  # => [(6666,)] [(6666,)]
conn.execute("INSERT INTO bajas VALUES (NULL)")
print(filas(NOT_IN), filas(NOT_EXISTS))  # => [(0,)] [(6666,)]
conn.execute("DELETE FROM bajas WHERE cliente_id IS NULL")
```

Es el informe que «de repente sale a 0»: prefiere `NOT EXISTS` al revisar SQL. También cambia el plan: hasta la 18 (y en la 19 si la columna admite NULL, como aquí), `NOT IN` es un filtro con una subconsulta *hashed*:

```text
Aggregate
  ->  Seq Scan on clientes c
        Filter: (NOT (ANY (id = (hashed SubPlan any_1).col1)))
        SubPlan any_1
          ->  Seq Scan on bajas
```

Si la subconsulta no cabe en `work_mem`, el *SubPlan* pierde el hash y recorre la subconsulta por cada fila externa: el `NOT IN` que tarda horas cuando crece una tabla. La **19** convierte `NOT IN` en anti-join cuando puede demostrar que no hay NULL a ninguno de los dos lados:

```python
version = conn.info.server_version // 10000
conn.execute("ALTER TABLE bajas ALTER COLUMN cliente_id SET NOT NULL")
p = plan(NOT_IN)
conn.execute("ALTER TABLE bajas ALTER COLUMN cliente_id DROP NOT NULL")
print(("Anti Join" in p) == (version >= 19), ("SubPlan" in p) == (version < 19))  # => True True
```

Con la 19 sale `Hash Anti Join`; con la 18, el mismo *SubPlan*. Con la columna nullable, las dos usan el *SubPlan*. Otra razón para declarar `NOT NULL` lo que no pueda ser nulo.

## Joins que desaparecen

El planificador también **elimina** joins. Desde la 9.0, un `LEFT JOIN` por una clave única del que no se usa ninguna columna: no puede añadir ni quitar filas. Es habitual en consultas de un ORM que unen tablas «por si acaso»:

```python
print(plan("SELECT p.id FROM pedidos p LEFT JOIN clientes c ON c.id = p.cliente_id"))  # => Seq Scan on pedidos p
```

La 18 añadió la **eliminación de *self-joins***: si una tabla se une consigo misma por una clave única, las dos referencias son la misma fila y basta un escaneo con las condiciones de ambas. Aparece al combinar vistas sobre la misma tabla:

```python
AUTO = "SELECT a.id, b.pais FROM clientes a JOIN clientes b ON a.id = b.id WHERE a.alta > '2025-01-01'"
eliminado = plan(AUTO)
conn.execute("SET enable_self_join_elimination = off")
sin_eliminar = plan(AUTO)
conn.execute("RESET enable_self_join_elimination")
print(eliminado.splitlines()[0], "Hash Join" in sin_eliminar)  # => Seq Scan on clientes b True
```

Las dos eliminaciones necesitan una restricción `PRIMARY KEY` o `UNIQUE` (o un índice único) que lo demuestre. La 19 añade además la agregación anticipada (`enable_eager_aggregate`): un `GROUP BY` parcial antes del join para que este combine menos filas (capítulo 13).

```python
conn.execute(f"DROP SCHEMA {ESQUEMA} CASCADE")
conn.close()
```

## Resumen

- *Nested loop*: el lado interno se ejecuta una vez por fila externa (`loops`). Ideal con pocas filas fuera e índice dentro; el único para condiciones que no son igualdades.
- *Hash join*: construye con el interno, sondea con el externo. Solo igualdades. `work_mem × hash_mem_multiplier` por nodo; si no cabe, lotes en ficheros temporales (`Batches`, `temp`).
- *Merge join*: dos entradas ordenadas (índices o `Sort`); puede parar antes de leerlo todo.
- `enable_*` desaconseja, no prohíbe; desde la 18 cuenta nodos `Disabled: true`. Es para diagnosticar.
- Memoize (14) cachea el interno de un *nested loop* por valor del parámetro; la 19 muestra sus `Estimates`.
- Orden: programación dinámica hasta `join_collapse_limit`/`from_collapse_limit` (8); GEQO desde `geqo_threshold` (12).
- `EXISTS` → *semi-join*, `NOT EXISTS` → *anti-join*. `NOT IN` con un NULL da 0 filas; la 19 lo convierte en anti-join si no puede haber NULL.
- Se eliminan `LEFT JOIN` innecesarios a claves únicas y, desde la 18, *self-joins* por clave única.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un <code>Hash</code> dice <code>Batches: 64 (originally 4)</code> y <code>Memory Usage: 8193kB</code>. ¿Qué pasó durante la ejecución y qué miras a continuación?</summary>

Se planificaron 4 lotes con la memoria disponible (8 MB, `work_mem × hash_mem_multiplier`, lo que marca `Memory Usage`), pero llegaron muchas más filas de las previstas y el ejecutor duplicó los lotes varias veces (4 → 8 → … → 64), reescribiendo en cada paso las filas que pasaban a otro lote. Con una estimación correcta, el planificador habría previsto los lotes o habría elegido otro plan. Mira `rows` estimado y real en el hijo del `Hash` (capítulo 11). Si la estimación es buena y la tabla simplemente es grande, `SET LOCAL work_mem` para esa consulta. Si una clave muy repetida no cabe en un lote, ninguna cantidad razonable de memoria lo arregla del todo: filtra antes o cambia la consulta.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe «clientes sin ningún pedido de más de 990» con <code>NOT IN</code>, <code>NOT EXISTS</code> y <code>LEFT JOIN ... IS NULL</code>, compara los planes en tu versión y elige una.</summary>

```py
FORMAS = {
    "not in": """SELECT count(*) FROM clientes c WHERE c.id NOT IN
                 (SELECT cliente_id FROM pedidos WHERE total > 990)""",
    "not exists": """SELECT count(*) FROM clientes c WHERE NOT EXISTS
                     (SELECT 1 FROM pedidos p WHERE p.cliente_id = c.id AND p.total > 990)""",
    "left join": """SELECT count(*) FROM clientes c LEFT JOIN pedidos p
                    ON p.cliente_id = c.id AND p.total > 990 WHERE p.id IS NULL""",
}
for nombre, sql in FORMAS.items():
    print(nombre, filas(sql)[0][0], plan(sql).splitlines()[1].strip())
```

Con PostgreSQL 19:

```text
not in 9910 ->  Hash Right Anti Join
not exists 9910 ->  Hash Right Anti Join
left join 9910 ->  Hash Right Anti Join
```

Con la 18:

```text
not in 9910 ->  Seq Scan on clientes c
not exists 9910 ->  Hash Right Anti Join
left join 9910 ->  Hash Right Join
```

En la 19, como `cliente_id` y `p.id` son `NOT NULL`, las tres acaban en el mismo anti-join (*right*: la tabla hash se construye con `clientes`). En la 18, `NOT IN` es el *SubPlan* y el `LEFT JOIN` es un join completo con un filtro `p.id IS NULL` encima. `NOT EXISTS` da el mismo plan en las dos, dice exactamente lo que se quiere y no cambia de significado si mañana la columna admite NULL: es la que dejaría.
</details>

<details class="ej" markdown="1">
<summary>3. Una lista de Django usa <code>select_related</code> sobre seis relaciones y filtra por una vista que une otras siete tablas. Algunas veces tarda 2 ms y otras 800 ms con los mismos parámetros, con planes distintos. ¿Qué sospechas y cómo lo investigas?</summary>

La vista se aplana en la consulta (capítulo 10), así que hay 14 tablas en el `FROM`: más que `geqo_threshold` (12). El orden lo decide GEQO, que busca un plan razonable, no el óptimo, y por encima de `join_collapse_limit` (8) parte del orden lo fija cómo escribió el ORM los `JOIN`. Con un espacio de planes tan grande y una búsqueda heurística, un cambio pequeño en las estadísticas (un `ANALYZE` de autovacuum) basta para saltar de un plan a otro muy distinto.

Compara `EXPLAIN (ANALYZE, SETTINGS)` de los dos casos: orden de los joins y primer nodo donde se separan estimado y real. Prueba en una sesión con `SET geqo = off` y con `join_collapse_limit` y `from_collapse_limit` más altos (más tiempo de planificación, plan óptimo según el modelo). La solución de fondo suele estar en la consulta: `select_related` solo de lo que se muestra, `prefetch_related` para el resto (capítulo 10 de *Django por dentro*) y una vista más pequeña.
</details>
