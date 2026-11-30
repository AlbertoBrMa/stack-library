# Del SQL al plan

SQL es declarativo: dices **qué** filas quieres, no **cómo** encontrarlas. Alguien tiene que decidir si se lee la tabla entera o se baja por un índice, en qué orden se combinan cinco tablas y si conviene ordenar o agrupar con una tabla hash. Ese alguien es el **planificador**, y casi todos los problemas de rendimiento acaban siendo una conversación con él: la consulta que tarda 2 ms en tu portátil tarda 4 segundos en producción porque allí eligió otro plan.

En este capítulo vas a seguir una consulta desde el árbol que sale del *parser* hasta el plan que se ejecuta: la reescritura (donde desaparecen las vistas), el modelo de costes, el modelo de ejecución «en volcán» y cómo leer `EXPLAIN` y `EXPLAIN (ANALYZE, BUFFERS)` línea a línea. Terminarás con las sentencias preparadas, donde tu driver y el planificador se cruzan sin que lo sepas. El capítulo 25 de *SQLAlchemy y Pydantic* enseña a lanzar `EXPLAIN` desde Python; aquí se trata de entender lo que responde.

## Las tablas del capítulo

2.000 clientes y 100.000 pedidos deterministas: el 1 % `pendiente`, el resto `entregado`, y los de cada cliente repartidos por toda la tabla.

```python
import os
import psycopg

DSN = os.environ.get("LIBRO_PG_DSN", "postgresql://postgres:libro@127.0.0.1:55433/libro")
conn = psycopg.connect(DSN, autocommit=True)
ESQUEMA = "c10"
conn.execute(f"DROP SCHEMA IF EXISTS {ESQUEMA} CASCADE")
conn.execute(f"CREATE SCHEMA {ESQUEMA}")
conn.execute(f"SET search_path = {ESQUEMA}")

def filas(sql, *params):
    return conn.execute(sql, params).fetchall()

def plan(sql, *params):
    return "\n".join(f[0] for f in conn.execute("EXPLAIN (COSTS OFF) " + sql, params))

conn.execute("SET jit = off")  # la 19 ya lo trae apagado; la 18, no
conn.execute("""CREATE TABLE clientes (
    id int PRIMARY KEY, nombre text NOT NULL, pais text NOT NULL)""")
conn.execute("""CREATE TABLE pedidos (
    id int PRIMARY KEY, cliente_id int NOT NULL REFERENCES clientes,
    estado text NOT NULL, total numeric(10, 2) NOT NULL, creado date NOT NULL)""")
conn.execute("""INSERT INTO clientes
    SELECT i, 'cliente ' || i, (ARRAY['ES', 'PT', 'FR', 'IT'])[1 + i % 4]
    FROM generate_series(1, 2000) i""")
conn.execute("""INSERT INTO pedidos
    SELECT i, 1 + (i * 7) % 2000,
           CASE WHEN i % 100 = 0 THEN 'pendiente' ELSE 'entregado' END,
           (i % 500) + 0.99, date '2026-01-01' + (i % 300)
    FROM generate_series(1, 100000) i""")
conn.execute("CREATE INDEX ON pedidos (cliente_id)")
conn.execute("CREATE INDEX ON pedidos (estado)")
conn.execute("VACUUM ANALYZE clientes")
conn.execute("VACUUM ANALYZE pedidos")
print(filas("SELECT count(*) FROM pedidos WHERE estado = 'pendiente'"))  # => [(1000,)]
```

El `VACUUM ANALYZE` no es decorativo: sin estadísticas, el planificador trabaja a ciegas (capítulo 11).

## Del texto al árbol: *parser*, análisis y reescritura

En el capítulo 1 viste las etapas. El *parser* (`src/backend/parser/gram.y`, una gramática de Bison) produce un *parse tree*, pura sintaxis. El análisis (`analyze.c`) lo resuelve contra el catálogo y produce un *query tree* (la estructura `Query`): tablas con su OID, columnas con su número de atributo, operadores con su función. Aquí salen los «la columna no existe». Después, el reescritor (`src/backend/rewrite/`) aplica las **reglas** de `pg_rewrite`; la más común es la de cada vista.

Una vista no guarda filas: es una regla `_RETURN` que dice «donde pongan esta vista, pon esta consulta».

```python
conn.execute("""CREATE VIEW pendientes AS
    SELECT id, cliente_id, total FROM pedidos WHERE estado = 'pendiente'""")
reglas = filas("""SELECT rulename, ev_type, is_instead FROM pg_rewrite
                  WHERE ev_class = 'pendientes'::regclass""")
print(reglas)  # => [('_RETURN', '1', True)]
```

`ev_type = '1'` es «en un `SELECT`» e `is_instead`, que sustituye a la original. El planificador recibe una subconsulta y la **aplana** (*subquery pull-up*): los filtros de fuera y de dentro acaban juntos y la vista desaparece del plan.

```python
p = plan("SELECT * FROM pendientes WHERE total > 100")
print("pendientes" in p, "Index Scan using pedidos_estado_idx" in p)  # => False True
```

```text
Index Scan using pedidos_estado_idx on pedidos
  Index Cond: (estado = 'pendiente'::text)
  Filter: (total > '100'::numeric)
```

Una vista no es ni más lenta ni más rápida que la consulta a mano. La excepción son las `security_barrier`: no se empujan dentro filtros con funciones no `LEAKPROOF`, que podrían revelar filas ocultas.

Con los CTE (`WITH`) pasa algo parecido: desde la 12, uno que se usa una vez y no tiene efectos secundarios se aplana. Con `MATERIALIZED` se calcula aparte, y el filtro de fuera ya no llega al índice:

```python
consulta = "WITH caros AS {} (SELECT * FROM pedidos WHERE total > 450) SELECT * FROM caros WHERE cliente_id = 42"
print("CTE Scan" in plan(consulta.format("")), "CTE Scan" in plan(consulta.format("MATERIALIZED")))  # => False True
```

Al revisar SQL generado por una IA, un `WITH ... MATERIALIZED` es una decisión que alguien debería poder justificar.

## El planificador: caminos con precio

El planificador (`src/backend/optimizer/`) no puede ejecutar cada alternativa, así que las **estima**. Para cada tabla genera los **caminos de acceso** (*paths*): escaneo secuencial y cada índice útil como *index scan*, *index-only scan* o *bitmap scan* (capítulo 7). Después, los métodos y órdenes de join (capítulo 12) y, encima, agregación, ordenación y `LIMIT` (capítulo 13). Se queda con el camino más barato y lo convierte en un **plan** (`createplan.c`), el árbol de nodos que ejecuta el ejecutor.

El precio va en unidades arbitrarias, calibradas para que **leer una página en orden cueste 1**:

| Parámetro | Por defecto | Qué cuesta |
|---|---|---|
| `seq_page_cost` | 1 | leer una página en orden |
| `random_page_cost` | 4 | leer una página suelta |
| `cpu_tuple_cost` | 0,01 | procesar una fila |
| `cpu_index_tuple_cost` | 0,005 | procesar una entrada de índice |
| `cpu_operator_cost` | 0,0025 | evaluar un operador o función |

El escaneo secuencial es el fácil: páginas por `seq_page_cost`, filas por `cpu_tuple_cost` y cada condición por fila por `cpu_operator_cost`. Páginas y filas salen de `pg_class.relpages` y `reltuples`, que actualizan `VACUUM` y `ANALYZE`:

```python
def plan_json(sql, *params, opciones=""):
    prefijo = f"EXPLAIN ({opciones + ', ' if opciones else ''}FORMAT JSON) "
    return conn.execute(prefijo + sql, params).fetchone()[0][0]["Plan"]

paginas, tuplas = filas("SELECT relpages, reltuples FROM pg_class WHERE oid = 'pedidos'::regclass")[0]
a_mano = paginas * 1 + tuplas * 0.01 + tuplas * 0.0025
estimado = plan_json("SELECT * FROM pedidos WHERE total > 400")["Total Cost"]
print(paginas, tuplas)  # => 736 100000.0
print(round(a_mano, 2) == estimado)  # => True
```

736 páginas + 1.000 por filas + 250 por evaluar `total > 400` = 1.986, lo mismo que el plan. Un índice es más complicado (páginas del índice y de la tabla, caché según `effective_cache_size`, correlación de orden; capítulo 11), pero usa las mismas piezas.

`random_page_cost = 4` viene de los discos giratorios; en SSD se suele bajar a 1,1–1,5, y los índices salen más baratos:

```python
consulta = "SELECT * FROM pedidos WHERE cliente_id < 1000"
antes = plan(consulta)
conn.execute("SET random_page_cost = 1.1")
despues = plan(consulta)
conn.execute("RESET random_page_cost")
print(antes.startswith("Bitmap Heap Scan"), despues.startswith("Index Scan"))  # => True True
```

No toques costes globales para arreglar una consulta concreta: casi siempre la culpable es una estimación de filas equivocada (capítulo 11), no el precio de una página.

## El ejecutor: el modelo en volcán

El ejecutor (`src/backend/executor/`) recorre el plan con el **modelo de iteradores** o **en volcán** (por el sistema Volcano de Goetz Graefe): cada nodo ofrece una sola operación, «dame la siguiente fila» (`ExecProcNode`), y para cumplirla pide filas a sus hijos. Las filas suben de las hojas a la raíz de una en una, bajo demanda.

Es una cadena de generadores (capítulo 14 de *Python por dentro*), con un contador de filas leídas:

```python
leidas = 0

def seq_scan(tabla):
    global leidas
    for fila in tabla:
        leidas += 1
        yield fila

def filtro(hijo, condicion):
    return (fila for fila in hijo if condicion(fila))

def limite(hijo, n):
    for i, fila in enumerate(hijo, start=1):
        yield fila
        if i == n:
            return  # no pide una fila más al hijo

tabla = [(i, (i % 500) + 0.99) for i in range(1, 100_001)]
resultado = list(limite(filtro(seq_scan(tabla), lambda f: f[1] > 400), 5))
print(len(resultado), leidas)  # => 5 404
```

El escaneo nunca llega al resto de la tabla. PostgreSQL, con los mismos datos en `pedidos`, hace lo mismo:

```python
def nodos(nodo):
    yield nodo
    for hijo in nodo.get("Plans", []):
        yield from nodos(hijo)

raiz = plan_json("SELECT * FROM pedidos WHERE total > 400 LIMIT 5", opciones="ANALYZE")
escaneo = next(n for n in nodos(raiz) if n["Node Type"] == "Seq Scan")
print(escaneo["Actual Rows"], escaneo["Rows Removed by Filter"])  # => 5.0 399
```

5 devueltas y 399 descartadas: 404 leídas, como en Python.

No todos los nodos pueden pasar filas de una en una. `Sort` necesita **todas** las filas de su hijo antes de devolver la primera; `Hash` construye la tabla entera antes de que el join sondee. Son **bloqueantes**, y se reconocen en el **coste de arranque**, el primer número de `cost=arranque..total`: lo que hay que pagar antes de la primera fila.

```python
raiz = plan_json("SELECT * FROM pedidos ORDER BY total LIMIT 5")
orden = raiz["Plans"][0]
print(orden["Node Type"], orden["Startup Cost"] > 1736)  # => Sort True
```

El arranque del `Sort` ya incluye leer la tabla entera (1.736). Con `LIMIT`, cursores o `EXISTS` puede ganar un plan de arranque barato aunque su total sea mayor.

## Leer `EXPLAIN`

`EXPLAIN` a secas muestra el plan y sus estimaciones **sin ejecutar nada**. Un informe típico, pedidos pendientes por país:

```python
INFORME = """SELECT c.pais, count(*) FROM pedidos p JOIN clientes c ON c.id = p.cliente_id
             WHERE p.estado = 'pendiente' GROUP BY c.pais"""
p = plan(INFORME)
print(p.splitlines()[0], "Hash Join" in p)  # => HashAggregate True
```

Con los costes, en PostgreSQL 19:

```text
HashAggregate  (cost=189.91..189.95 rows=4 width=11)
  Group Key: c.pais
  ->  Hash Join  (cost=58.29..184.99 rows=983 width=3)
        Hash Cond: (p.cliente_id = c.id)
        ->  Index Scan using pedidos_estado_idx on pedidos p  (cost=0.29..124.41 rows=983 width=4)
              Index Cond: (estado = 'pendiente'::text)
        ->  Hash  (cost=33.00..33.00 rows=2000 width=7)
              ->  Seq Scan on clientes c  (cost=0.00..33.00 rows=2000 width=7)
```

- **Cada `->` es un nodo** y la sangría dice quién es hijo de quién. Se lee de dentro afuera.
- En un join, el primer hijo es el **externo** y el segundo, el **interno**. En el *hash join*, el interno es el que va a la tabla hash: los 2.000 clientes.
- `cost` es arranque y total, **acumulados** con los hijos. `rows` son las filas **estimadas** y `width`, los bytes medios por fila.
- Las líneas sin flecha son detalles: `Index Cond` limita lo que se **lee** del índice; `Filter` descarta **después** de leer. Una condición que esperabas en `Index Cond` y sale en `Filter` suele indicar que el índice no le sirve (capítulo 7).

Otras opciones: `VERBOSE` (columnas de salida), `SETTINGS` (ajustes que no tienen su valor por defecto; ponlo al pegar un plan en una incidencia), `GENERIC_PLAN` (16) y `FORMAT JSON`, lo que debe parsear un programa, como `plan_json`.

## `EXPLAIN ANALYZE`: lo estimado frente a lo real

Con `ANALYZE`, PostgreSQL **ejecuta** la consulta (sin enviar las filas) y añade lo que pasó de verdad, con `BUFFERS` por defecto desde la 18:

```text
HashAggregate  (cost=189.91..189.95 rows=4 width=11) (actual time=0.673..0.674 rows=1.00 loops=1)
  Group Key: c.pais
  Batches: 1  Memory Usage: 32kB
  Buffers: shared hit=749 read=3
  I/O Timings: shared read=0.013
  ->  Hash Join  (cost=58.29..184.99 rows=983 width=3) (actual time=0.207..0.611 rows=1000.00 loops=1)
        Hash Cond: (p.cliente_id = c.id)
        Buffers: shared hit=749 read=3
        I/O Timings: shared read=0.013
        ->  Index Scan using pedidos_estado_idx on pedidos p  (cost=0.29..124.41 rows=983 width=4) (actual time=0.018..0.361 rows=1000.00 loops=1)
              Index Cond: (estado = 'pendiente'::text)
              Index Searches: 1
              Buffers: shared hit=736 read=3
              I/O Timings: shared read=0.013
        ->  Hash  (cost=33.00..33.00 rows=2000 width=7) (actual time=0.180..0.180 rows=2000.00 loops=1)
              Buckets: 2048  Batches: 1  Memory Usage: 95kB
              Buffers: shared hit=13
              ->  Seq Scan on clientes c  (cost=0.00..33.00 rows=2000 width=7) (actual time=0.007..0.064 rows=2000.00 loops=1)
                    Buffers: shared hit=13
Planning:
  Buffers: shared hit=91 read=3
  I/O Timings: shared read=0.017
Planning Time: 0.394 ms
Execution Time: 0.723 ms
```

- `actual time`: milisegundos hasta la primera fila y hasta la última, **con los hijos**. Para el tiempo propio de un nodo, resta el de sus hijos.
- `rows=1000.00`: filas reales. Aquí se estimaron 983, un acierto. Un error de 10× en un nodo que alimenta un join es la causa más común de un mal plan. Los decimales son de la 18 (antes se redondeaba, y una media de 0,4 salía como 0).
- `Buffers: shared hit=749 read=3`: páginas encontradas en `shared_buffers` y pedidas fuera (que pueden venir de la caché del sistema operativo; capítulo 3). También salen `dirtied`, `written` y `temp` (ficheros temporales, capítulo 13) si los hay. Las 736 páginas del escaneo de `estado` son casi toda la tabla: hay un pendiente de cada cien filas, repartidos por todas las páginas.
- `I/O Timings` aparece con `track_io_timing = on`; `Index Searches` (18) cuenta los descensos por el índice; `Batches` y `Memory Usage` dicen si `Hash` y `HashAggregate` cupieron en memoria (capítulos 12 y 13).
- `Execution Time` no incluye enviar las filas; `SERIALIZE` (17) mide convertirlas a texto o binario.

Falta **`loops`**. Cuando un nodo se ejecuta varias veces, como el interno de un *nested loop*, `actual time` y `rows` son **por iteración**:

```python
raiz = plan_json("""SELECT c.nombre, p.total FROM clientes c JOIN pedidos p ON p.cliente_id = c.id
                    WHERE c.id < 4""", opciones="ANALYZE")
interno = raiz["Plans"][1]
print(raiz["Node Type"], interno["Actual Loops"], interno["Actual Rows"], raiz["Actual Rows"])  # => Nested Loop 3 50.0 150.0
```

`rows=50.00 loops=3` son 150 filas. Es el error de lectura más común: ver «0,2 ms» en un nodo con `loops=10000` y no darse cuenta de que son dos segundos.

Dos advertencias. Medir cada nodo obliga a leer el reloj por cada fila, lo que con un reloj lento infla la medida (`TIMING OFF` lo quita). Y `ANALYZE` **ejecuta de verdad**: con DML, dentro de una transacción que acabe en `ROLLBACK`.

```python
with conn.transaction():
    raiz = plan_json("DELETE FROM pedidos WHERE estado = 'pendiente'", opciones="ANALYZE")
    borradas = raiz["Plans"][0]["Actual Rows"]
    raise psycopg.Rollback()  # psycopg la captura al salir del bloque y hace ROLLBACK
print(borradas, filas("SELECT count(*) FROM pedidos")[0][0])  # => 1000.0 100000
```

Las 1.000 filas son las del escaneo hijo; el nodo `Delete` devuelve 0 porque no hay `RETURNING`.

La 19 añade la opción **`IO`** (solo con `ANALYZE`) para los escaneos que usan la E/S asíncrona (capítulo 3): la cola de lectura anticipada y las peticiones de E/S emitidas. En estas tablas, todas en memoria, solo sale una línea como `Prefetch: avg=1.00 max=1 capacity=94`; con tablas que no caben en caché, dice si la lectura anticipada funciona (capítulo 14).

## Sentencias preparadas: plan genérico frente a personalizado

En consultas cortas, `Planning Time` puede ser tan grande como `Execution Time`. Una **sentencia preparada** se analiza una vez y se ejecuta muchas con parámetros distintos (`PREPARE nombre(tipos) AS ...` y `EXECUTE nombre(valores)`; viven en la sesión). Su plan puede ser:

- **Personalizado**: se planifica en cada ejecución con los valores concretos, así que aprovecha que `'pendiente'` es raro.
- **Genérico**: uno solo para cualquier `$1`. No replanifica, pero estima sin conocer el valor.

Con `plan_cache_mode = auto` (por defecto), las cinco primeras ejecuciones usan planes personalizados y se calcula su coste medio; después se construye el genérico y se usa si no es mucho más caro que esa media. Con datos uniformes va bien:

```python
conn.prepare_threshold = None  # que psycopg no prepare nada por su cuenta (lo verás abajo)
conn.execute("PREPARE por_cliente(int) AS SELECT * FROM pedidos WHERE cliente_id = $1")
for cliente in range(1, 9):
    conn.execute(f"EXECUTE por_cliente({cliente})")
print(filas("SELECT generic_plans, custom_plans FROM pg_prepared_statements WHERE name = 'por_cliente'"))  # => [(3, 5)]
```

Todos los clientes tienen 50 pedidos: el genérico es igual de bueno y se usa desde la sexta. Con `estado`, el genérico supone un valor «típico»: media tabla.

```python
generico_texto = "\n".join(f[0] for f in conn.execute(
    "EXPLAIN (GENERIC_PLAN) SELECT * FROM pedidos WHERE estado = $1"))
print("rows=50000" in generico_texto)  # => True
conn.execute("PREPARE por_estado(text) AS SELECT count(*) FROM pedidos WHERE estado = $1")
for _ in range(8):
    conn.execute("EXECUTE por_estado('pendiente')")
print(filas("SELECT generic_plans, custom_plans FROM pg_prepared_statements WHERE name = 'por_estado'"))  # => [(0, 8)]
```

Tras cinco `'pendiente'` (coste ~24), el genérico (~1.176) sale mucho más caro y se sigue planificando cada vez. El peligro es el caso contrario: si las primeras ejecuciones hacen que el genérico parezca competitivo y luego llega el valor raro, te quedas con un plan para la media («va bien un rato y de repente se vuelve lenta en esa conexión»). Si `EXPLAIN EXECUTE` muestra `$1`, es el genérico:

```python
conn.execute("SET plan_cache_mode = force_generic_plan")
generico = "\n".join(f[0] for f in conn.execute("EXPLAIN EXECUTE por_estado('pendiente')"))
conn.execute("RESET plan_cache_mode")
print("$1" in generico)  # => True
```

`force_custom_plan` (por sesión, por rol con `ALTER ROLE` o en una función con `SET`) es la salida para consultas con datos muy desiguales.

No hace falta escribir `PREPARE` para acabar aquí. psycopg 3 prepara en el servidor una consulta que se ejecuta `prepare_threshold` veces (5 por defecto) en la misma conexión, con el protocolo extendido (capítulo 21):

```python
otra = psycopg.connect(DSN, autocommit=True)
otra.execute(f"SET search_path = {ESQUEMA}")
for cliente in range(7):
    otra.execute("SELECT * FROM pedidos WHERE cliente_id = %s", (cliente,)).fetchall()
preparadas = otra.execute("SELECT name, statement FROM pg_prepared_statements").fetchall()
print(otra.prepare_threshold, preparadas)  # => 5 [('_pg3_0', 'SELECT * FROM pedidos WHERE cliente_id = $1')]
otra.close()
```

Encima, el servidor aplica su regla de los cinco planes. Consecuencia: `EXPLAIN` en `psql` con el valor pegado usa un plan **personalizado**, que puede no ser el que ejecuta tu aplicación. (Con PgBouncer en modo transacción hay más problemas; capítulo 21.)

```python
conn.execute("DEALLOCATE ALL")
conn.execute(f"DROP SCHEMA {ESQUEMA} CASCADE")
conn.close()
```

## Resumen

- Una vista es una regla `_RETURN` de `pg_rewrite` que el reescritor sustituye y el planificador aplana. Los CTE se aplanan desde la 12 salvo con `MATERIALIZED`.
- El planificador estima el coste de cada camino en unidades donde una página leída en orden vale 1. Un *seq scan* cuesta `relpages + reltuples × (cpu_tuple_cost + condiciones × cpu_operator_cost)`.
- Modelo en volcán: cada nodo pide filas a sus hijos bajo demanda; `LIMIT` corta la lectura; `Sort` y `Hash` bloquean (coste de arranque).
- `EXPLAIN`: la sangría da el árbol, los costes son acumulados, `rows` es una estimación, `Index Cond` limita la lectura y `Filter` descarta después.
- `EXPLAIN ANALYZE` ejecuta (DML con `ROLLBACK`), da tiempos y filas **por iteración** (`loops`) e incluye `BUFFERS` desde la 18; la 19 añade `IO`.
- Sentencias preparadas: cinco planes personalizados y luego el genérico si no es mucho más caro; con datos desiguales puede ser malo (`$1` en `EXPLAIN EXECUTE`, `plan_cache_mode`). psycopg prepara solo desde la sexta ejecución.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un nodo dice <code>(actual time=0.020..0.150 rows=2.00 loops=5000)</code>. ¿Cuántas filas produjo y cuánto tiempo pasó la consulta en él? ¿Por qué puede ser el culpable aunque cada número parezca pequeño?</summary>

Son medias por iteración: 10.000 filas y unos 750 ms (0,150 × 5.000, incluidos sus hijos). Es el interno de un *nested loop*, y la causa suele estar en el externo: el planificador estimó 5 filas en lugar de 5.000 y eligió un método que solo es bueno con pocas iteraciones. Compara `rows` estimado y real ahí; el remedio está en los capítulos 11 y 12.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula a mano el coste del escaneo secuencial de <code>SELECT * FROM pedidos WHERE total > 400 AND estado = 'pendiente'</code> sin índices y compruébalo con <code>EXPLAIN</code>.</summary>

Dos condiciones son dos operadores por fila. Para forzar el escaneo secuencial, desactiva los índices en la sesión (el capítulo 12 explica qué hace en realidad `enable_*`):

```py
conn.execute("SET enable_indexscan = off")
conn.execute("SET enable_bitmapscan = off")
paginas, tuplas = filas("SELECT relpages, reltuples FROM pg_class WHERE oid = 'pedidos'::regclass")[0]
a_mano = paginas + tuplas * 0.01 + tuplas * 2 * 0.0025
print(a_mano, plan_json("SELECT * FROM pedidos WHERE total > 400 AND estado = 'pendiente'")["Total Cost"])
```

```text
2236.0 2236.0
```

736 + 1.000 + 500 = 2.236. Una función cara en el `WHERE` suma su `COST` (`pg_proc.procost`, en múltiplos de `cpu_operator_cost`). Por eso el planificador ordena las condiciones del filtro por coste estimado (`order_qual_clauses`, en `createplan.c`) y evalúa primero las baratas.
</details>

<details class="ej" markdown="1">
<summary>3. Un endpoint de FastAPI lista pedidos por estado con SQLAlchemy y psycopg. En producción va bien hasta que, al cabo de un rato, cada conexión del pool tarda segundos con <code>'pendiente'</code>. En tu portátil, <code>EXPLAIN ANALYZE</code> con el valor pegado da 1 ms. ¿Qué pasa y cómo lo confirmas y lo arreglas?</summary>

Casi seguro, el plan genérico. psycopg prepara la consulta en la sexta ejecución de cada conexión; el servidor usa planes personalizados cinco veces más y luego compara. Si fueron con `'entregado'`, el genérico (estimado para media tabla) no parece peor que la media y se queda; cuando llega `'pendiente'`, se usa ese mismo plan. Tu `EXPLAIN` en `psql` planifica con el valor pegado y ves otro plan.

Para confirmarlo: `PREPARE`, cinco `EXECUTE` con valores comunes y `EXPLAIN EXECUTE` con el raro; si sale `$1`, es el genérico (en producción, `auto_explain`, capítulo 14). Arreglos: `plan_cache_mode = force_custom_plan` para el rol de la aplicación (`ALTER ROLE app SET ...`) o con `SET LOCAL` en esa transacción, o `prepare_threshold=None` en el cliente.
</details>
