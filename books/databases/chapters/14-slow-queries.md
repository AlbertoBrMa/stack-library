# Diagnosticar consultas lentas

«La API va lenta» casi nunca viene con la consulta culpable adjunta. A veces es una consulta de 4 segundos, fácil de encontrar en el log. Lo habitual es otra cosa: una de 2 ms que se ejecuta 300 veces por petición, una que va mal solo con ciertos parámetros o una que iba bien hasta que la tabla creció. Antes de `EXPLAIN` hay que saber **qué** mirar, y eso lo dice el servidor, que ve todas las consultas de todos los clientes.

En este capítulo vas a ver tres herramientas: `pg_stat_statements`, que acumula estadísticas por consulta; `auto_explain`, que guarda el plan real de las consultas lentas, y `EXPLAIN (ANALYZE, BUFFERS)` con la opción `IO` de la 19. Después, los patrones de los ORM que más acaban aquí, vistos desde el servidor, y cómo encontrar índices que faltan o sobran. Cómo leer un plan está en el capítulo 10, y `EXPLAIN` lanzado desde Python, en el capítulo 25 de *SQLAlchemy y Pydantic*.

## Los datos del capítulo

20.000 clientes y 300.000 pedidos, 15 por cliente. `id_consulta` saca el identificador que PostgreSQL asigna a una consulta.

```python
import os
import json
import psycopg
from decimal import Decimal

DSN = os.environ.get("LIBRO_PG_DSN", "postgresql://postgres:libro@127.0.0.1:55433/libro")
conn = psycopg.connect(DSN, autocommit=True)
ESQUEMA = "c14"
conn.execute(f"DROP SCHEMA IF EXISTS {ESQUEMA} CASCADE")
conn.execute(f"CREATE SCHEMA {ESQUEMA}")
conn.execute(f"SET search_path = {ESQUEMA}, public")  # public: vistas y funciones de las extensiones

def filas(sql, *params):
    return conn.execute(sql, params).fetchall()

def plan(sql, *params):
    return "\n".join(f[0] for f in conn.execute("EXPLAIN (COSTS OFF) " + sql, params))

def id_consulta(sql, *params):
    for (linea,) in conn.execute("EXPLAIN (VERBOSE, COSTS OFF) " + sql, params):
        if linea.startswith("Query Identifier: "):
            return int(linea.removeprefix("Query Identifier: "))

conn.execute("""CREATE TABLE clientes (
                    id int PRIMARY KEY, email text NOT NULL, nombre text NOT NULL)""")
conn.execute("""INSERT INTO clientes
                SELECT g, 'user' || g || '@ejemplo.com', 'Cliente ' || g
                FROM generate_series(1, 20000) g""")
conn.execute("""CREATE TABLE pedidos (
                    id bigint PRIMARY KEY, cliente_id int NOT NULL REFERENCES clientes,
                    importe numeric(10, 2) NOT NULL, creado timestamptz NOT NULL)""")
conn.execute("""INSERT INTO pedidos
                SELECT g, (g::bigint * 7919) % 20000 + 1, ((g::bigint * 37) % 100000) / 100.0,
                       timestamptz '2026-01-01' + g * interval '1 minute'
                FROM generate_series(1, 300000) g""")
conn.execute("CREATE INDEX ON pedidos (cliente_id)")
conn.execute("CREATE INDEX ON pedidos (creado)")
conn.execute("VACUUM ANALYZE clientes, pedidos")
print(filas("SELECT min(n), max(n) FROM (SELECT count(*) n FROM pedidos GROUP BY cliente_id)"))  # => [(15, 15)]
```

## pg_stat_statements: qué consultas cuestan

Lo que más importa no es una ejecución, sino la suma: ¿qué consulta se lleva más tiempo **en total**? Una de 2 ms ejecutada un millón de veces pesa más que una de 3 segundos que corre una vez. `pg_stat_statements` es una extensión que se carga en `shared_preload_libraries` (en los servidores de este libro ya lo está) y que, al final de cada ejecución, suma sus números en una tabla hash de memoria compartida.

La clave es el **identificador de consulta** (`queryid`), que el motor calcula a partir del árbol ya analizado, ignorando los valores de constantes y parámetros (pero no sus tipos, como verás). `WHERE cliente_id = 5` y `WHERE cliente_id = 7` caen en la misma fila, con el texto normalizado como `$1`. `EXPLAIN (VERBOSE)` lo muestra en la línea `Query Identifier`, y es la forma más precisa de buscar una consulta en la vista:

```python
id_5 = id_consulta("SELECT importe FROM pedidos WHERE cliente_id = %s", 5)
print(id_5 == id_consulta("SELECT importe FROM pedidos WHERE cliente_id = %s", 7))  # => True
```

Así se ve un N+1 (capítulo 18 de *SQLAlchemy y Pydantic*, capítulo 10 de *Django por dentro*) desde el servidor. Pongo a cero solo la entrada de esta consulta (por su `queryid`, nunca la vista entera) y simulo un endpoint que devuelve 50 clientes con sus pedidos:

```python
conn.execute("CREATE EXTENSION IF NOT EXISTS pg_stat_statements SCHEMA public")
por_cliente = "SELECT importe FROM pedidos WHERE cliente_id = %s"
qid = id_consulta(por_cliente, 1)
conn.execute("SELECT pg_stat_statements_reset(0, 0, %s)", (qid,))

for (cliente,) in filas("SELECT id FROM clientes ORDER BY id LIMIT 50"):
    conn.execute(por_cliente, (cliente,)).fetchall()

estadistica = filas("""SELECT query, calls, rows, shared_blks_hit + shared_blks_read
                       FROM pg_stat_statements WHERE queryid = %s""", qid)[0]
print(estadistica[:3])  # => ('SELECT importe FROM pedidos WHERE cliente_id = $1', 50, 750)
print(estadistica[3] > 50)  # => True
```

Cincuenta llamadas, 750 filas: la firma del N+1 es un `calls` muy alto con pocas filas por llamada y una media baja que engaña. Ninguna llamada es lenta, así que nunca aparece en el log de consultas lentas. Pesa la suma, más un viaje de red por llamada que la vista no ve, porque solo mide dentro del servidor.

!!! nota "Mismo nombre, misma fila (18+)"
    Desde la 18, el `queryid` usa el **nombre** de las tablas y no su OID: la misma consulta sobre `pedidos` en dos esquemas (un esquema por cliente en una aplicación *multi-tenant*) cae en la misma fila. Para separarlas, filtra por `userid` o `dbid`.

La consulta que lanzarás mil veces en producción:

```sql
SELECT queryid, calls,
       round(total_exec_time) AS total_ms,
       round(mean_exec_time, 2) AS media_ms,
       rows / calls AS filas_por_llamada,
       shared_blks_hit + shared_blks_read AS bloques,
       temp_blks_written,
       left(query, 80) AS consulta
FROM pg_stat_statements
WHERE dbid = (SELECT oid FROM pg_database WHERE datname = current_database())
ORDER BY total_exec_time DESC
LIMIT 20;
```

`total_exec_time` dice dónde se va el tiempo del servidor. `calls` y `rows / calls` delatan N+1 y consultas que traen demasiado. Los bloques frente a `rows` miden la eficiencia: 20 filas leyendo 4.000 bloques es recorrer algo que no debería. `temp_blks_written` señala volcados a disco (capítulo 13) y `shared_blk_read_time` separa la E/S de la CPU. La 19 añade `generic_plan_calls` y `custom_plan_calls` (planes genéricos y personalizados, capítulo 10).

Las cifras son acumuladas desde `stats_since`, así que compara instantáneas (guarda la vista cada hora y resta). Caben como mucho `pg_stat_statements.max` consultas (5.000 por defecto).

## auto_explain: el plan de la ejecución que fue lenta

`pg_stat_statements` dice qué consulta es lenta, pero no por qué, y si lanzas tú `EXPLAIN ANALYZE` después puede salir rápida: otros parámetros, otra caché, otro plan. `auto_explain` registra en el log **el plan de la ejecución real** cuando supera un umbral. Se puede cargar para todo el servidor (`shared_preload_libraries` o `session_preload_libraries`) o, para probar, en una sola sesión con `LOAD` (como superusuario, o cualquier usuario si el módulo está en `$libdir/plugins`). Para leer su salida desde Python sin acceso al log, basta con subir `client_min_messages`: los mensajes de nivel `LOG` llegan como avisos a psycopg.

```python
avisos = []
conn.add_notice_handler(lambda aviso: avisos.append(aviso.message_primary))
conn.execute("LOAD 'auto_explain'")
conn.execute("SET auto_explain.log_min_duration = 0")  # en producción, p. ej. '250ms'
conn.execute("SET auto_explain.log_analyze = on")
conn.execute("SET auto_explain.log_buffers = on")
conn.execute("SET auto_explain.log_timing = off")
conn.execute("SET client_min_messages = log")
conn.execute("SELECT count(*) FROM pedidos WHERE cliente_id = %s", (7,)).fetchone()
conn.execute("RESET client_min_messages")
conn.execute("SET auto_explain.log_min_duration = -1")
print(avisos[0].splitlines()[1])  # => Query Text: SELECT count(*) FROM pedidos WHERE cliente_id = $1
print("Query Parameters: $1 = '7'" in avisos[0], "actual rows=15.00" in avisos[0])  # => True True
```

```text
duration: 0.038 ms  plan:
Query Text: SELECT count(*) FROM pedidos WHERE cliente_id = $1
Query Parameters: $1 = '7'
Aggregate  (cost=4.72..4.73 rows=1 width=8) (actual rows=1.00 loops=1)
  Buffers: shared hit=4 read=3
  I/O Timings: shared read=0.012
  ->  Index Only Scan using pedidos_cliente_id_idx on pedidos  (cost=0.42..4.69 rows=15 width=0) (actual rows=15.00 loops=1)
        Index Cond: (cliente_id = '7'::smallint)
        Heap Fetches: 0
        Index Searches: 1
        Buffers: shared hit=4 read=3
        I/O Timings: shared read=0.012
```

El mensaje trae la duración, el texto, los **valores de los parámetros** y el plan con filas reales: justo lo que falta cuando una consulta solo es lenta para ciertos clientes.

Fíjate en `'7'::smallint`: psycopg envía cada `int` de Python con el tipo entero más pequeño en el que cabe. Para el índice da igual (PostgreSQL compara `int` con `smallint` usándolo), pero el tipo del parámetro importa, como verás enseguida.

El coste: `log_analyze` instrumenta **todas** las consultas, superen o no el umbral, porque el motor no sabe de antemano cuáles lo harán. Con `log_timing = off` es mucho menor. En producción: umbral alto, `log_timing` desactivado y, si hace falta, `auto_explain.sample_rate`. La 19 añade `auto_explain.log_io`.

## EXPLAIN (ANALYZE, BUFFERS, IO)

Con la consulta y sus parámetros, toca `EXPLAIN ANALYZE`, que desde la 18 incluye `BUFFERS` por defecto. Es la parte más útil: el tiempo varía con la carga, pero las páginas que toca una consulta no. `shared hit` son páginas que ya estaban en `shared_buffers` y `read`, las pedidas al sistema operativo, que puede tenerlas en su caché o no (capítulo 3). Con `track_io_timing`, `I/O Timings` dice cuánto se esperó por ellas.

La 19 añade `IO`, que describe la E/S asíncrona de los nodos que leen con *read streams* (escaneos secuenciales, *bitmap heap scans*…). Para verla hay que sacar la tabla de `shared_buffers` con `pg_buffercache_evict_relation()` (18+):

```python
conn.execute("CREATE EXTENSION IF NOT EXISTS pg_buffercache SCHEMA public")
conn.execute("SET max_parallel_workers_per_gather = 0")
desalojados = filas("SELECT buffers_evicted FROM pg_buffercache_evict_relation('pedidos')")[0][0]
opciones = "ANALYZE, FORMAT JSON" + (", IO" if conn.info.server_version >= 190000 else "")
raiz = filas(f"EXPLAIN ({opciones}) SELECT sum(importe) FROM pedidos")[0][0][0]["Plan"]
escaneo = raiz["Plans"][0]
print(desalojados > 0, escaneo["Node Type"], escaneo["Shared Read Blocks"] > 0)  # => True Seq Scan True
print(("I/O Count" in escaneo) == (conn.info.server_version >= 190000))  # => True
conn.execute("RESET max_parallel_workers_per_gather")
```

```text
Aggregate (actual rows=1.00 loops=1)
  Buffers: shared read=2206
  I/O Timings: shared read=0.270
  ->  Seq Scan on pedidos (actual rows=300000.00 loops=1)
        Prefetch: avg=54.02 max=64 capacity=94
        I/O: count=141 waits=6 size=15.65 in-progress=3.77
        Buffers: shared read=2206
        I/O Timings: shared read=0.270
```

`Prefetch` dice cuántos bloques por delante iba pidiendo el *read stream* (de media 54, como mucho 64). `I/O: count=141 … size=15.65` significa que las 2.206 páginas se leyeron en 141 operaciones de unos 16 bloques: `io_combine_limit` (128 kB por defecto) junta bloques contiguos en una sola lectura. `waits=6` es cuántas veces el proceso tuvo que pararse a esperar una lectura sin terminar. Y fíjate en `I/O Timings`: 0,27 ms para 17 MB. Con E/S asíncrona, ese número mide sobre todo la **espera**, porque las lecturas las hacen los *I/O workers* (capítulo 3) mientras tu proceso sigue.

Si la repites, todo es `hit` y desaparece la línea `I/O` (en una tabla mayor que la cuarta parte de `shared_buffers`, el anillo de buffers del capítulo 3 haría que volviera a leer).

## Los patrones de los ORM, vistos desde el servidor

El N+1 ya lo has visto. Los demás sospechosos tienen casi todos la misma firma: muchos bloques para pocas filas.

**`OFFSET` grande.** `LIMIT 20 OFFSET n` produce y descarta `n` filas (capítulo 13). Las páginas altas y bajas comparten fila en `pg_stat_statements`, y el síntoma es una media de bloques por llamada que crece con el tiempo. Casi: el `queryid` incluye el **tipo** de cada parámetro, y psycopg manda `0` como `smallint` y `100000` como `integer`, así que son dos entradas distintas:

```python
pagina = "SELECT id FROM pedidos ORDER BY creado LIMIT 20 OFFSET %s"
print(id_consulta(pagina, 0) == id_consulta(pagina, 100_000))  # => False
qid = id_consulta(pagina, 100_000)
conn.execute("SELECT pg_stat_statements_reset(0, 0, %s)", (qid,))
for offset in (100_000, 200_000, 280_000):
    conn.execute(pagina, (offset,)).fetchall()
llamadas, devueltas, bloques = filas("""SELECT calls, rows, shared_blks_hit + shared_blks_read
                                        FROM pg_stat_statements WHERE queryid = %s""", qid)[0]
print(llamadas, devueltas, bloques > 50 * devueltas)  # => 3 60 True
```

En mi ejecución, unos 5.900 bloques para 60 filas: casi cien por fila. Y si una consulta aparece repetida en la vista con el mismo texto, sospecha de los tipos de los parámetros.

**`LIKE '%texto'`.** Un B-tree solo sirve para prefijos y, con una *collation* distinta de `C`, solo con `text_pattern_ops` (capítulo 7). El `contains` de Django o el `.contains()` de SQLAlchemy generan `LIKE '%texto%'`, que ningún B-tree puede usar:

```python
conn.execute("CREATE INDEX clientes_email_patron ON clientes (email text_pattern_ops)")
print("Index Cond: ((email ~>=~ 'user5'::text)" in plan("SELECT id FROM clientes WHERE email LIKE %s", "user5%"))  # => True
print("Seq Scan" in plan("SELECT id FROM clientes WHERE email LIKE %s", "%@ejemplo.com"))  # => True
```

El prefijo se convierte en un rango del índice (`~>=~ 'user5'` y `~<~ 'user6'`). Para buscar en medio hace falta GIN con `pg_trgm` o texto completo (capítulo 8).

**Funciones sobre la columna.** El índice guarda los valores de la columna, no los de `lower(email)` ni los de `creado::date`. Cualquier función o conversión aplicada a la columna en el `WHERE` impide usarlo, y es exactamente lo que generan filtros como `iexact` o `__date` en Django, o `func.lower()` y `func.date()` en SQLAlchemy:

```python
print("Seq Scan" in plan("SELECT id FROM clientes WHERE lower(email) = %s", "user5@ejemplo.com"))  # => True
print("Seq Scan" in plan("SELECT id FROM pedidos WHERE creado::date = %s", "2026-02-01"))  # => True
rango = "SELECT id FROM pedidos WHERE creado >= %s AND creado < %s::timestamptz + interval '1 day'"
print("Index Cond" in plan(rango, "2026-02-01", "2026-02-01"))  # => True
```

Dos arreglos: reescribir la condición para que la columna quede sola (el rango de fechas, que usa el índice que ya tienes) o crear un **índice de expresión** sobre la misma expresión que genera el ORM (`CREATE INDEX ON clientes (lower(email))`).

**Conversiones de tipo.** Si el parámetro es de un tipo «más grande» que la columna, PostgreSQL convierte **la columna** y el índice deja de servir. Por ejemplo, un `Decimal` o un `float` frente a una columna entera:

```python
print("Index Cond" in plan("SELECT * FROM pedidos WHERE cliente_id = %s", 5))  # => True
print(plan("SELECT * FROM pedidos WHERE cliente_id = %s", Decimal(5)).splitlines()[-1].strip())  # => Filter: ((cliente_id)::numeric = '5'::numeric)
print("Seq Scan" in plan("SELECT * FROM pedidos WHERE cliente_id = %s", 5.0))  # => True
```

La pista es `(cliente_id)::numeric`: la conversión está del lado de la columna. Suele venir de un campo de Pydantic mal tipado.

**`IN` gigantes.** Cargar relaciones en bloque (`prefetch_related`, `selectinload`) genera `WHERE id IN ($1, $2, …)` con cientos o miles de parámetros. Hasta la 17, cada longitud de lista era una entrada distinta en `pg_stat_statements`. Desde la 18, las listas se agrupan en una sola:

```python
def lista_in(n):
    return "SELECT id FROM pedidos WHERE id IN (" + ", ".join(["%s"] * n) + ")"

ids = {id_consulta(lista_in(n), *range(n)) for n in (3, 10, 500)}
print(len(ids))  # => 1
conn.execute(lista_in(10), list(range(10))).fetchall()
print(filas("SELECT query FROM pg_stat_statements WHERE queryid = %s", ids.pop())[0][0])  # => SELECT id FROM pedidos WHERE id IN ($1 /*, ... */)
```

El plan es el mismo `Index Cond: (id = ANY (...))` que con un array. Lo que cuesta es mandar, analizar y planificar miles de parámetros, y hay un límite duro del protocolo: 65.535 parámetros por sentencia (psycopg falla con `number of parameters must be between 0 and 65535`). `WHERE id = ANY(%s)` con una lista de Python envía **un solo** parámetro de tipo array. Si no controlas el SQL, deja que el ORM trocee (`selectinload` va en lotes de 500) o usa un join.

## Índices que faltan y que sobran

`pg_stat_user_tables` cuenta `seq_scan` y `seq_tup_read` (escaneos secuenciales y filas leídas) frente a `idx_scan`, y `pg_stat_user_indexes`, `idx_scan` por índice y, desde la 16, `last_idx_scan`. Muchos escaneos secuenciales con muchas filas cada uno en una tabla grande apuntan a un índice que falta; `idx_scan = 0` durante semanas, a uno que sobra.

Cada proceso vuelca sus contadores a memoria compartida como mucho una vez por segundo; `pg_stat_force_next_flush()` fuerza el volcado:

```python
conn.execute("CREATE INDEX pedidos_importe ON pedidos (importe)")       # nadie lo usa
conn.execute("CREATE INDEX pedidos_cliente_dup ON pedidos (cliente_id)")  # duplicado
conn.execute("SELECT count(*) FROM pedidos WHERE cliente_id = 9").fetchone()
conn.execute("SELECT pg_stat_force_next_flush()")
sin_uso = filas("""SELECT indexrelname FROM pg_stat_user_indexes
                   WHERE schemaname = %s AND relname = 'pedidos' AND idx_scan = 0
                   ORDER BY 1""", ESQUEMA)
print("pedidos_importe" in [n for (n,) in sin_uso])  # => True
```

Uno de los dos índices sobre `cliente_id` tampoco tendrá uso: el planificador elige uno y el otro solo cuesta, en cada `INSERT`, en cada `UPDATE` no HOT (capítulos 7 y 16), en espacio, en VACUUM y en `shared_buffers`. Un índice sobre `(cliente_id)` también sobra si existe otro sobre `(cliente_id, creado)`. Los idénticos se encuentran agrupando `pg_index` por `indrelid`, `indkey`, `indclass`, `indexprs` e `indpred`.

Antes de borrar un índice «sin uso», comprueba **desde cuándo cuentan** los contadores (`stats_reset`, que en la 19 también está por tabla e índice), **las réplicas**, que tienen sus propios contadores y quizá lo usen para informes (capítulo 22), y **si garantiza algo**: un `UNIQUE` con `idx_scan = 0` trabaja en cada inserción. Y bórralo con `DROP INDEX CONCURRENTLY` (capítulo 23).

El índice que falta no lo dice ninguna vista: lo confirman juntas tres pistas, `seq_tup_read / seq_scan` alto en una tabla grande, una consulta con muchos bloques por fila en `pg_stat_statements` y un `Seq Scan` con un `Rows Removed by Filter` enorme en su plan.

```python
conn.execute(f"DROP SCHEMA {ESQUEMA} CASCADE")
conn.close()
```

## Resumen

- Empieza por `pg_stat_statements` ordenado por `total_exec_time`: el problema suele ser la suma, no la ejecución más lenta. `calls`, `rows / calls`, bloques por fila y `temp_blks_written` cuentan el resto.
- El `queryid` ignora los valores pero no los tipos de los parámetros, y `EXPLAIN (VERBOSE)` lo muestra. Desde la 18 usa nombres de tablas y agrupa las listas de `IN`. Filtra por él para poner a cero una sola consulta.
- `auto_explain` registra el plan real y los parámetros de las ejecuciones lentas; se prueba con `LOAD` en una sesión. En producción, umbral alto y `log_timing = off`.
- `EXPLAIN ANALYZE` trae `BUFFERS` por defecto (18+); en la 19, `IO` muestra la E/S asíncrona por nodo, y `I/O Timings` mide sobre todo la espera.
- Patrones de ORM: N+1 (muchas llamadas baratas), `OFFSET` grande y `LIKE '%x'` (muchos bloques por fila), funciones y conversiones sobre la columna (`(columna)::numeric` en el plan) e `IN` enormes (mejor `= ANY(array)`).
- `idx_scan = 0` señala índices candidatos a sobrar; revisa *resets*, réplicas y restricciones antes de borrarlos con `DROP INDEX CONCURRENTLY`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En <code>pg_stat_statements</code>, la consulta A tiene <code>calls = 2.000.000</code> y <code>mean_exec_time = 0,4 ms</code>, y la B, <code>calls = 30</code> y <code>mean_exec_time = 9.000 ms</code>. ¿Cuál atacas primero?</summary>

Mira `total_exec_time`: A suma 800 segundos de servidor y B, 270. A consume tres veces más aunque ninguna ejecución sea lenta. Suele ser un N+1 o una consulta en un bucle, y arreglarla (cargar en bloque, cachear) ahorra además dos millones de viajes de red que la vista ni cuenta.

B no se ignora: nueve segundos son un problema para quien los sufre y, si toma bloqueos o *workers* paralelos, afecta a los demás. Depende de qué buscas, capacidad del servidor (A) o latencia de un endpoint (B). Para B, el siguiente paso es `auto_explain` con un umbral de unos segundos, para capturar el plan con los parámetros reales.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>bloques_por_fila(conn, sql, *params)</code>, que ejecute una consulta y devuelva cuántos bloques leyó por fila devuelta, usando <code>pg_stat_statements</code>.</summary>

Con la `id_consulta` del capítulo: se pone a cero solo esa entrada, se ejecuta y se leen las columnas.

```py
def bloques_por_fila(conn, sql, *params):
    qid = id_consulta(sql, *params)
    conn.execute("SELECT pg_stat_statements_reset(0, 0, %s)", (qid,))
    conn.execute(sql, params).fetchall()
    rows, bloques = conn.execute(
        "SELECT rows, shared_blks_hit + shared_blks_read FROM pg_stat_statements WHERE queryid = %s",
        (qid,),
    ).fetchone()
    return bloques / max(rows, 1)
```

Con la tabla del capítulo, la página con `OFFSET 0` da un valor cercano a 0,2 (cuatro bloques para 20 filas) y con `OFFSET 280000`, más de cien. El `max(rows, 1)` evita dividir por cero en las consultas que no devuelven nada, que pueden ser las peores. Y como el `queryid` usa nombres de tablas desde la 18, otra sesión con la misma consulta sobre una tabla del mismo nombre se sumaría: en un servidor compartido, mejor una base de datos propia.
</details>

<details class="ej" markdown="1">
<summary>3. Un endpoint busca usuarios con <code>WHERE lower(email) = lower(:email)</code>. En local va bien y en producción tarda 800 ms. <code>EXPLAIN</code> muestra un <code>Seq Scan</code>, aunque <code>email</code> tiene un índice <code>UNIQUE</code>. Explica por qué y arréglalo sin perder la unicidad.</summary>

El índice guarda `email` tal cual. `lower(email)` es otra expresión cuyos valores el índice no conoce, así que el planificador recorre la tabla. Con mil usuarios en local, eso tarda 1 ms y nadie lo nota.

Dos arreglos:

1. Un índice de expresión: `CREATE UNIQUE INDEX CONCURRENTLY ON usuarios (lower(email))`. Al ser único, impide además tener `Ana@x.com` y `ana@x.com`, que seguramente es lo que se quería. La consulta tiene que usar exactamente `lower(email)`.
2. Normalizar al escribir: guardar el email en minúsculas (un validador de Pydantic o `CHECK (email = lower(email))`) y buscar con `WHERE email = :email`, que usa el índice existente.

La segunda evita un índice más; la primera no obliga a migrar datos. En ambos casos, busca antes duplicados que solo difieran en mayúsculas: el índice único fallaría y, con `CONCURRENTLY`, quedaría un índice inválido que hay que borrar (capítulo 23).
</details>
