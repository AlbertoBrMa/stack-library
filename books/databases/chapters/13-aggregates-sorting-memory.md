# Agregados, ordenación y memoria

Un informe de ventas por cliente tarda 80 ms en tu portátil y 3 segundos en producción. Mismos índices, misma consulta. La diferencia está en una línea de `EXPLAIN ANALYZE` en la que casi nadie se fija: `Sort Method: external merge  Disk: 24520kB`. Con más filas, la ordenación ya no cabe en la memoria que PostgreSQL le concede y el motor la parte en trozos que escribe y relee de disco. Nada falla: un nodo del plan ha cambiado de algoritmo.

En este capítulo vas a ver los nodos que trabajan con muchas filas a la vez: los que agrupan (`HashAggregate`, `GroupAggregate`), los que ordenan (en memoria, en disco, de forma incremental o quedándose con las N primeras) y los que reparten el trabajo entre procesos (`Gather`). Todos dependen de `work_mem`, el parámetro peor entendido de PostgreSQL. También verás la paginación con `OFFSET` desde el motor. `EXPLAIN` está en el capítulo 10 y los joins, en el 12.

## La tabla de este capítulo

Medio millón de pedidos deterministas: 20.000 clientes, cinco estados e importes entre 0 y 999,99. `nodos` devuelve los nodos del plan ejecutado, en orden, sacados del `EXPLAIN` en JSON (más fácil de comprobar desde código que el texto; capítulo 25 de *SQLAlchemy y Pydantic*).

```python
import os
import psycopg

DSN = os.environ.get("LIBRO_PG_DSN", "postgresql://postgres:libro@127.0.0.1:55433/libro")
conn = psycopg.connect(DSN, autocommit=True)
ESQUEMA = "c13"
conn.execute(f"DROP SCHEMA IF EXISTS {ESQUEMA} CASCADE")
conn.execute(f"CREATE SCHEMA {ESQUEMA}")
conn.execute(f"SET search_path = {ESQUEMA}")

def filas(sql, *params):
    return conn.execute(sql, params).fetchall()

def plan(sql, *params):
    return "\n".join(f[0] for f in conn.execute("EXPLAIN (COSTS OFF) " + sql, params))

def nodos(sql, *params):
    raiz = conn.execute("EXPLAIN (ANALYZE, FORMAT JSON) " + sql, params).fetchone()[0][0]["Plan"]
    pendientes, vistos = [raiz], []
    while pendientes:
        nodo = pendientes.pop(0)
        vistos.append(nodo)
        pendientes[:0] = nodo.get("Plans", [])
    return vistos

conn.execute("""
    CREATE TABLE pedidos (
        id bigint PRIMARY KEY,
        cliente_id int NOT NULL,
        estado text NOT NULL,
        importe numeric(10, 2) NOT NULL,
        creado timestamptz NOT NULL
    )""")
conn.execute("""
    INSERT INTO pedidos
    SELECT g, (g::bigint * 7919) % 20000 + 1,
           (ARRAY['pendiente', 'pagado', 'enviado', 'entregado', 'cancelado'])[g % 5 + 1],
           ((g::bigint * 37) % 100000) / 100.0,
           timestamptz '2026-01-01' + g * interval '1 minute'
    FROM generate_series(1, 500000) g""")
conn.execute("CREATE INDEX ON pedidos (cliente_id)")
conn.execute("VACUUM ANALYZE pedidos")
print(filas("SELECT count(DISTINCT cliente_id), count(DISTINCT estado) FROM pedidos"))  # => [(20000, 5)]
```

La tabla ocupa unos 33 MB, suficiente para que el motor considere el paralelismo. `work_mem` está en su valor de fábrica, 4 MB.

## Agrupar con una tabla hash: HashAggregate

Para un `GROUP BY estado`, el motor tiene que juntar las filas de cada grupo. La primera forma es la que harías en Python con un diccionario: recorrer las filas una vez y, para cada una, buscar su grupo en una tabla hash y actualizar los acumulados (`count`, `sum`…). Eso es `HashAggregate`.

```python
conn.execute("SET max_parallel_workers_per_gather = 0")  # de momento, sin paralelismo
por_estado = nodos("SELECT estado, count(*), sum(importe) FROM pedidos GROUP BY estado")[0]
print(por_estado["Strategy"], por_estado["HashAgg Batches"])  # => Hashed 1
```

En texto, el plan es un `HashAggregate` con `Batches: 1  Memory Usage: 32kB` sobre un `Seq Scan` (en JSON, `Aggregate` con `"Strategy": "Hashed"`). La entrada no necesita orden y la memoria depende del **número de grupos**, no del de filas: cinco grupos caben en 32 kB. `Batches: 1` significa que todo cupo en memoria.

¿Y si no cabe? Hasta la versión 12, un `HashAggregate` que se quedaba corto seguía pidiendo memoria, y por eso el planificador lo evitaba si estimaba demasiados grupos. Desde la 13 puede **volcar a disco**: al llegar al límite, deja de crear grupos, escribe en ficheros temporales las filas de los grupos que no caben (repartidas en particiones por su hash) y después procesa cada partición por separado. Con 200.000 grupos:

```python
hash_agg = nodos("SELECT mod(id, 200000) AS k, sum(importe) FROM pedidos GROUP BY 1")[0]
print(hash_agg["HashAgg Batches"] > 1, hash_agg["Disk Usage"] > 0)  # => True True
```

```text
HashAggregate (actual rows=200000.00 loops=1)
  Group Key: mod(id, '200000'::bigint)
  Batches: 33  Memory Usage: 8209kB  Disk Usage: 30224kB
  ->  Seq Scan on pedidos (actual rows=500000.00 loops=1)
```

Usa 8 MB y no 4 porque el límite de las tablas hash es `work_mem × hash_mem_multiplier`, y el multiplicador vale 2 desde la 15: las operaciones con hash sufren más que las ordenaciones cuando les falta memoria.

## Agrupar sobre datos ordenados: GroupAggregate

La segunda forma parte de filas que **ya vienen ordenadas** por la clave. No hace falta tabla hash: las filas de un grupo llegan seguidas, el nodo acumula mientras la clave no cambie y, cuando cambia, emite el grupo. Usa memoria constante y **emite resultados según avanza**. Con un índice y `LIMIT`, la diferencia es enorme:

```python
primeros = "SELECT cliente_id, count(*) FROM pedidos GROUP BY cliente_id ORDER BY cliente_id LIMIT 5"
print([n["Node Type"] for n in nodos(primeros)])  # => ['Limit', 'Aggregate', 'Index Only Scan']
print(nodos(primeros)[1]["Strategy"], nodos(primeros)[2]["Actual Rows"])  # => Sorted 126.0
```

```text
Limit (actual rows=5.00 loops=1)
  ->  GroupAggregate (actual rows=5.00 loops=1)
        Group Key: cliente_id
        ->  Index Only Scan using pedidos_cliente_id_idx on pedidos (actual rows=126.00 loops=1)
              Heap Fetches: 0
              Index Searches: 1
```

El *index-only scan* (capítulo 7) entrega los `cliente_id` en orden y, al quinto grupo, el `Limit` deja de pedir filas: 126 entradas de 500.000. Un `HashAggregate` habría leído todas, porque hasta el final no sabe si un grupo está completo. Sin índice, el orden lo pone un `Sort`, y el planificador compara ordenar y agrupar con construir la tabla hash. Con pocos grupos suele ganar el hash (con `SET enable_hashagg = off` puedes ver la alternativa: `Sort` y `GroupAggregate`).

Una novedad de la 19 es la **agregación antes del join** (*eager aggregation*, `enable_eager_aggregate`). Para sumar importes por país del cliente, el plan clásico une 500.000 pedidos con sus clientes y luego agrupa. La 19 puede agrupar primero los pedidos por `cliente_id` (20.000 grupos), unir esas 20.000 filas y terminar arriba:

```python
conn.execute("CREATE TABLE clientes (id int PRIMARY KEY, pais text NOT NULL)")
conn.execute("""INSERT INTO clientes
                SELECT g, (ARRAY['ES', 'PT', 'FR', 'IT'])[g % 4 + 1] FROM generate_series(1, 20000) g""")
conn.execute("ANALYZE clientes")
por_pais = """SELECT c.pais, sum(p.importe) FROM pedidos p
              JOIN clientes c ON c.id = p.cliente_id GROUP BY c.pais"""
tipos = [n["Node Type"] + n.get("Partial Mode", "") for n in nodos(por_pais)]
debajo_del_join = tipos[tipos.index("Hash Join"):]
agrega_antes = "AggregatePartial" in debajo_del_join
print(agrega_antes == (conn.info.server_version >= 190000))  # => True
```


En la 19, el plan muestra un `Partial HashAggregate` con 20.000 filas *debajo* del `Hash Join` y un `Finalize HashAggregate` encima; en la 18, la misma consulta une primero y agrupa después. Es una decisión por costes: solo compensa si la agregación parcial reduce mucho las filas (`min_eager_agg_group_size`).

## Ordenar en memoria y en disco

`ORDER BY`, `DISTINCT`, `GroupAggregate`, *merge join* y `CREATE INDEX` ordenan. El nodo `Sort` lee filas en memoria y, si caben en `work_mem`, las ordena con *quicksort*. Si no, pasa a una **ordenación externa**: ordena tandas que caben, las escribe en ficheros temporales (*runs*) y al final las mezcla leyendo de todas a la vez.

```python
ordenar = "SELECT id, importe FROM pedidos ORDER BY importe"
sort = nodos(ordenar)[0]
print(sort["Sort Method"], sort["Sort Space Type"])  # => external merge Disk
conn.execute("SET work_mem = '64MB'")
sort = nodos(ordenar)[0]
print(sort["Sort Method"], sort["Sort Space Type"])  # => quicksort Memory
conn.execute("RESET work_mem")
```

```text
Sort (actual rows=500000.00 loops=1)
  Sort Key: importe
  Sort Method: external merge  Disk: 12264kB
  ->  Seq Scan on pedidos (actual rows=500000.00 loops=1)
```

Con 64 MB, la línea pasa a ser `Sort Method: quicksort  Memory: 27914kB`. En disco ocupa 12 MB y en memoria, 28 MB: en memoria cada fila lleva su cabecera y los punteros del algoritmo, y en disco se guarda más compacta. El tamaño depende de las **columnas que pides**: con `SELECT *`, la misma ordenación escribe 24 MB en mis pruebas, porque cada fila arrastra todas sus columnas. Pedir solo lo que usas es menos memoria en cada `Sort` y en cada `Hash`.

En este ejemplo el disco cuesta poco (los ficheros temporales se quedan en la caché del sistema operativo; en mis pruebas, de unos 120 ms a unos 170 ms), pero con un disco ocupado la diferencia crece. Para vigilarlo en producción, `log_temp_files = 0` registra cada fichero temporal con su tamaño y `temp_file_limit` corta las consultas que se pasan. Según las notas de la 19, la ordenación es además más rápida gracias a *radix sort*, un cambio interno: en mis pruebas, `EXPLAIN` sigue diciendo `quicksort`.

## Top-N heapsort: cuando solo quieres los primeros

`ORDER BY importe DESC LIMIT 10` es de las consultas más habituales de una API. Ordenar 500.000 filas para quedarte con diez sería un desperdicio, y el `Sort` lo sabe porque el `Limit` le pasa el límite. Mantiene un **montículo** (*heap*) con las diez mejores filas vistas: cada fila nueva se compara con la peor del montículo y, si no la mejora, se descarta.

```python
top = nodos("SELECT * FROM pedidos ORDER BY importe DESC LIMIT 10")
print(top[1]["Sort Method"], top[1]["Sort Space Used"] < 100)  # => top-N heapsort True
```


Pero sigue leyendo las 500.000 filas: el montículo ahorra memoria, no lectura. Para no leerlas hace falta un índice sobre `importe` (un `Index Scan Backward` que para en la décima fila).

## Ordenación incremental

Entre «ya está ordenado» y «hay que ordenarlo todo» hay un caso intermedio: los datos llegan ordenados por **una parte** de la clave. Con `ORDER BY cliente_id, importe DESC` y un índice sobre `cliente_id`, las filas salen agrupadas por cliente y basta con ordenar por `importe` cada grupo, uno detrás de otro. Es el nodo `Incremental Sort` (desde la 13):

```python
incremental = "SELECT * FROM pedidos ORDER BY cliente_id, importe DESC LIMIT 10"
print([n["Node Type"] for n in nodos(incremental)])  # => ['Limit', 'Incremental Sort', 'Index Scan']
print(nodos(incremental)[1]["Presorted Key"])  # => ['cliente_id']
```

```text
Limit (actual rows=10.00 loops=1)
  ->  Incremental Sort (actual rows=10.00 loops=1)
        Sort Key: cliente_id, importe DESC
        Presorted Key: cliente_id
        Full-sort Groups: 1  Sort Method: top-N heapsort  Average Memory: 26kB  Peak Memory: 26kB
        ->  Index Scan using pedidos_cliente_id_idx on pedidos (actual rows=26.00 loops=1)
              Index Searches: 1
```

Del índice salen solo 26 filas: ordena los primeros grupos, llena el `LIMIT` y para. Sin `LIMIT`, recorrería el índice entero saltando por todo el *heap*, y puede salir peor que un `Seq Scan` más un `Sort`. Una estimación mala del número de grupos (capítulo 11) puede llevar al planificador a elegirlo cuando no toca.

## Paginación: OFFSET frente a keyset

`LIMIT n OFFSET m` es la paginación por defecto del `Paginator` de Django y de casi todos los `?page=…&size=…` en FastAPI. Desde el motor, `OFFSET` no es un salto: **el ejecutor produce las `m` filas y las tira**. Un B-tree no sabe en qué posición está cada entrada (capítulo 6).

```python
pagina_offset = nodos("SELECT * FROM pedidos ORDER BY id LIMIT 20 OFFSET 400000")
print(pagina_offset[1]["Node Type"], pagina_offset[1]["Actual Rows"])  # => Index Scan 400020.0
pagina_keyset = nodos("SELECT * FROM pedidos WHERE id > %s ORDER BY id LIMIT 20", 400000)
print(pagina_keyset[1]["Node Type"], pagina_keyset[1]["Actual Rows"])  # => Index Scan 20.0
print(pagina_offset[0]["Shared Hit Blocks"] > 100 * pagina_keyset[0]["Shared Hit Blocks"])  # => True
```

En mi ejecución con la 19, la página 20.001 con `OFFSET` leyó 4.429 páginas de 8 KB (`Buffers: shared hit=4429`). Con *keyset*, que arranca en la última clave vista, leyó siete. El coste del `OFFSET` crece con el número de página, y el del *keyset*, no. Y `OFFSET` tiene además un problema de corrección: si entre dos peticiones se insertan o borran filas anteriores, la página siguiente repite o se salta elementos.

El orden casi nunca es por una columna única. Para «los más antiguos primero», `creado` puede repetirse, así que hay que desempatar con `id`. Lo que el motor entiende bien es la **comparación de filas** con un índice compuesto en el mismo orden:

```python
conn.execute("CREATE INDEX ON pedidos (creado, id)")
keyset = "SELECT id FROM pedidos WHERE (creado, id) > (%s, %s) ORDER BY creado, id LIMIT 3"
print("Index Cond: (ROW(creado, id) > ROW(" in plan(keyset, "2026-03-01", 0))  # => True
print(filas(keyset, "2026-01-01 00:02+00", 2))  # => [(3,), (4,), (5,)]
```

`(creado, id) > (a, b)` significa «`creado > a`, o `creado = a` e `id > b`», y PostgreSQL lo convierte en una sola condición de índice que arranca en el punto exacto. A cambio, no puedes saltar a la página 37 y, si mezclas direcciones (`creado DESC, id ASC`), la comparación de filas no sirve. En DRF, `CursorPagination` implementa esta idea.

## Paralelismo: Gather y workers

Sin el `SET` que desactivaba el paralelismo:

```python
conn.execute("RESET max_parallel_workers_per_gather")
cancelados = "SELECT count(*), avg(importe) FROM pedidos WHERE estado = 'cancelado'"
print([n["Node Type"] for n in nodos(cancelados)])  # => ['Aggregate', 'Gather', 'Aggregate', 'Seq Scan']
print([n.get("Partial Mode") for n in nodos(cancelados)])  # => ['Finalize', None, 'Partial', None]
```

```text
Finalize Aggregate (actual rows=1.00 loops=1)
  ->  Gather (actual rows=3.00 loops=1)
        Workers Planned: 2
        Workers Launched: 2
        ->  Partial Aggregate (actual rows=1.00 loops=3)
              ->  Parallel Seq Scan on pedidos (actual rows=33333.33 loops=3)
                    Filter: (estado = 'cancelado'::text)
                    Rows Removed by Filter: 133333
```

El proceso de tu conexión (el *leader*, capítulo 1) arranca dos *workers*, procesos de fondo que viven lo que dura la consulta. Los tres ejecutan la parte del plan que hay debajo del `Gather`: en el `Parallel Seq Scan`, cada proceso pide el siguiente trozo libre de la tabla a un contador en memoria compartida (de ahí `loops=3` y la media de 33.333 filas); en el `Partial Aggregate`, cada uno calcula sus parciales (para `avg`, la pareja suma y cuenta, porque las medias no se promedian). El `Gather` recoge los parciales por colas en memoria compartida y el `Finalize Aggregate` los combina. Para conservar un orden existe `Gather Merge`, y en los joins, `Parallel Hash` (capítulo 12).

El planificador decide con costes (`parallel_setup_cost`, `parallel_tuple_cost`) y límites: `max_parallel_workers_per_gather` (2 por defecto), `max_parallel_workers` (8, para todo el servidor) y `min_parallel_table_scan_size` (8 MB; las tablas más pequeñas no se reparten). Los *workers* crecen con el tamaño de la tabla, uno más cada vez que se triplica, hasta el máximo por `Gather`. Y algo que en desarrollo no se ve: **`Workers Planned` es lo que decidió el planificador, y `Workers Launched`, lo que consiguió**. Si no quedan *workers* libres, la consulta se ejecuta con menos, o con ninguno:

```python
conn.execute("SET max_parallel_workers = 0")  # simula un servidor sin workers libres
gather = nodos(cancelados)[1]
print(gather["Workers Planned"], gather["Workers Launched"])  # => 2 0
conn.execute("RESET max_parallel_workers")
```

Eso explica muchos «en local tarda 10 ms y en producción, 30»: con muchas consultas pidiendo *workers*, algunas se ejecutan solas con un plan pensado para tres procesos.

Tampoco hay paralelismo si la consulta escribe (salvo el `SELECT` de un `CREATE TABLE … AS` y similares) o bloquea filas, si usa una función `PARALLEL UNSAFE` (las tuyas lo son si no declaras otra cosa) o si se lee a trozos con un cursor (`DECLARE CURSOR`, el cursor con nombre de psycopg):

```python
print("Gather" in plan("SELECT * FROM pedidos WHERE importe > 999 FOR UPDATE"))  # => False
```

El paralelismo es para consultas analíticas. En una API, donde cada consulta debería tocar pocas filas por índice, un `Gather` en una consulta frecuente suele delatar un índice que falta.

## work_mem en producción

`work_mem` no limita la memoria de una consulta ni la de una conexión: limita la de **cada nodo que ordena o usa hash, en cada proceso**. Una consulta con dos `Sort` y un `Hash Join` y dos *workers* puede usar hasta nueve veces `work_mem` (y el doble en los nodos de hash). Multiplica por las conexiones activas (capítulo 21) y verás por qué subir `work_mem` a 256 MB en `postgresql.conf` porque «un informe iba lento» es una forma conocida de que el sistema operativo mate al servidor por falta de memoria.

Lo razonable es un valor global modesto y subirlo donde hace falta: en una transacción con `SET LOCAL`, que se deshace al terminar y no deja cambiada la conexión del pool, o para un rol (`ALTER ROLE informes SET work_mem = '256MB'`).

```python
with conn.transaction():
    conn.execute("SET LOCAL work_mem = '64MB'")
    dentro = nodos(ordenar)[0]["Sort Method"]
print(dentro, nodos(ordenar)[0]["Sort Method"])  # => quicksort external merge
```

Desde SQLAlchemy o Django, igual: `SET LOCAL` al principio de la transacción del informe, nunca un `SET` suelto. Qué consultas vuelcan a disco te lo dice `temp_blks_written` en `pg_stat_statements` (capítulo 14).

```python
conn.execute(f"DROP SCHEMA {ESQUEMA} CASCADE")
conn.close()
```

## Resumen

- `HashAggregate` no necesita orden, gasta memoria por grupo y, desde la 13, vuelca particiones a disco si no cabe en `work_mem × hash_mem_multiplier`.
- `GroupAggregate` agrupa filas ya ordenadas con memoria constante y emite según avanza; con un índice y `LIMIT` lee muy poco. La 19 puede agregar antes del join.
- `Sort` usa *quicksort* si cabe en `work_mem` y *external merge* en disco si no; su tamaño depende de las columnas pedidas.
- Con `LIMIT`, el `Sort` usa *top-N heapsort* (poca memoria, pero lee todo); `Incremental Sort` aprovecha un orden parcial y para pronto.
- `OFFSET m` produce y descarta `m` filas; el *keyset* con comparación de filas e índice compuesto cuesta lo mismo en cualquier página.
- El paralelismo reparte el plan entre *leader* y *workers* (`Gather`, `Partial`/`Finalize`); `Workers Launched` puede quedarse por debajo de `Planned`, y no hay paralelismo al escribir, con `FOR UPDATE` ni en cursores.
- `work_mem` es por nodo y por proceso: súbelo con `SET LOCAL` o por rol, no globalmente.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. <code>SELECT usuario_id, count(*) FROM eventos GROUP BY usuario_id</code> sobre 50 millones de filas y 10 millones de usuarios muestra <code>HashAggregate</code> con <code>Batches: 129</code>. ¿Qué pasa y qué opciones tienes?</summary>

Diez millones de grupos no caben en `work_mem × hash_mem_multiplier` (8 MB por defecto). El nodo ha volcado a disco las filas de los grupos que no cabían, en particiones, y ha necesitado 129 pasadas (`Batches`). Funciona, pero lee y escribe mucho en ficheros temporales.

Opciones: subir `work_mem` solo para esa consulta con `SET LOCAL`, si hay memoria (por nodo y por proceso); crear un índice sobre `usuario_id` para que el planificador pueda recorrerlo en orden con un `GroupAggregate` de memoria constante (un *index-only scan*, capítulo 7, es barato si el *visibility map* está al día), o no recalcularlo entero cada vez, con una tabla de resumen o una vista materializada. Lo que no conviene es subirlo en `postgresql.conf` por una consulta.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>paginas_keyset(conn, tamano)</code>, que recorra <code>pedidos</code> por <code>(creado, id)</code> con keyset y devuelva el número de páginas, comprobando que ninguna fila se repite ni se pierde.</summary>

Guarda la clave de la última fila de cada página y úsala como punto de partida de la siguiente. Para la primera, `'-infinity'` es menor que cualquier `timestamptz`.

```py
def paginas_keyset(conn, tamano):
    ultimo, vistos, paginas = ("-infinity", 0), set(), 0
    while filas := conn.execute(
        "SELECT id, creado FROM pedidos WHERE (creado, id) > (%s, %s) ORDER BY creado, id LIMIT %s",
        (*ultimo, tamano),
    ).fetchall():
        paginas += 1
        ids = {f[0] for f in filas}
        assert not ids & vistos, "fila repetida"
        vistos |= ids
        ultimo = (filas[-1][1], filas[-1][0])
    assert len(vistos) == conn.execute("SELECT count(*) FROM pedidos").fetchone()[0]
    return paginas
```

Con `tamano=1000` salen 500 páginas, todas igual de baratas. El desempate por `id` hace única la pareja `(creado, id)`. Si ordenaras solo por `creado` con `creado > %s`, perderías las filas que comparten el `creado` de la última fila de cada página.
</details>

<details class="ej" markdown="1">
<summary>3. Un endpoint de FastAPI que exporta un CSV con <code>SELECT * FROM pedidos ORDER BY creado</code> va bien con una petición, pero con diez a la vez el servidor de base de datos se queda sin memoria. Un compañero propone subir <code>work_mem</code> para que no vuelque a disco. ¿Qué le contestas?</summary>

Que es justo al revés. Con `work_mem` pequeño, cada exportación ordena con *external merge*: unos pocos megas de memoria y ficheros temporales. Si lo subes, cada una intentará ordenar toda la tabla en memoria, y con `SELECT *` son cientos de megas por petición (en el capítulo, 500.000 filas de dos columnas ya ocupaban 28 MB). Diez a la vez, más los *workers* paralelos, son la receta para que el sistema operativo mate un proceso del servidor.

Lo que sí ayuda: un índice sobre `creado`, para que un `Index Scan` entregue las filas ya ordenadas sin `Sort`; leer en streaming (cursor con nombre de psycopg o páginas *keyset*) y escribir el CSV según llega; pedir solo las columnas necesarias, y limitar cuántas exportaciones corren a la vez o pasarlas a segundo plano (capítulo 22 de *FastAPI por dentro*).
</details>
