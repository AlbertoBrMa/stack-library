# El buffer pool y la E/S

La misma consulta tarda 800 ms la primera vez y 3 ms la segunda. Un informe nocturno que recorre una tabla de 50 GB no deja la caché inservible para la API. Y la recomendación de siempre, «`shared_buffers` al 25 % de la RAM», deja el resto aparentemente sin usar. La explicación es la misma: PostgreSQL nunca lee ni escribe una fila directamente en el disco, sino a través de su caché de páginas, el ***buffer pool***, apoyada a su vez en la del sistema operativo.

Vas a ver cómo convive esa caché con la del sistema, cómo elige qué página expulsar (*clock sweep*, *pins* y contadores de uso), quién escribe las páginas sucias, por qué el planificador distingue lectura secuencial y aleatoria, los anillos de los escaneos grandes y la E/S asíncrona de la 18 y la 19. Todo con `pg_buffercache` y `pg_stat_io`.

## El banco de pruebas

Una tabla de 100.000 pedidos (unas 1.300 páginas, 10 MB) y una función que cuenta cuántas de sus páginas están en el *buffer pool*, cuántas sucias y su mayor contador de uso. Sin paralelismo en la sesión, para que las cuentas sean exactas.

```python
import os
import psycopg

DSN = os.environ.get("LIBRO_PG_DSN", "postgresql://postgres:libro@127.0.0.1:55433/libro")
conn = psycopg.connect(DSN, autocommit=True)
ESQUEMA = "c03"
conn.execute(f"DROP SCHEMA IF EXISTS {ESQUEMA} CASCADE")
conn.execute(f"CREATE SCHEMA {ESQUEMA}")
conn.execute("CREATE EXTENSION IF NOT EXISTS pg_buffercache SCHEMA public")
conn.execute(f"SET search_path = {ESQUEMA}, public")

def filas(sql, *params):
    return conn.execute(sql, params).fetchall()

def plan(sql, *params):
    return "\n".join(f[0] for f in conn.execute("EXPLAIN (COSTS OFF) " + sql, params))

def analizar(sql):
    return "\n".join(f[0] for f in conn.execute(
        "EXPLAIN (ANALYZE, BUFFERS, COSTS OFF, TIMING OFF, SUMMARY OFF) " + sql))

def en_cache(tabla):
    return filas("""SELECT count(*), count(*) FILTER (WHERE isdirty), max(usagecount)
                    FROM pg_buffercache
                    WHERE relfilenode = pg_relation_filenode(%s) AND relforknumber = 0
                      AND reldatabase = (SELECT oid FROM pg_database WHERE datname = current_database())""",
                 tabla)[0]

conn.execute("SET max_parallel_workers_per_gather = 0")
conn.execute("CREATE TABLE pedidos (id int PRIMARY KEY, cliente int, importe numeric, nota text)")
conn.execute("INSERT INTO pedidos SELECT g, g % 1000, g % 97, repeat('n', 60) FROM generate_series(1, 100000) g")
conn.execute("VACUUM ANALYZE pedidos")
paginas = filas("SELECT pg_relation_size('pedidos') / 8192")[0][0]
print(paginas > 1000)  # => True
```

## Todo pasa por el *buffer pool*

Leer de un SSD cuesta decenas de microsegundos; de memoria, nanosegundos. Por eso PostgreSQL guarda copias de las páginas en el *buffer pool*, el *array* de `shared_buffers` páginas de 8 KB en memoria compartida (capítulo 1). Ningún *backend* toca el fichero directamente: pide el bloque al gestor de *buffers* (`ReadBuffer` en `src/backend/storage/buffer/bufmgr.c`), que lo busca en una tabla hash (fichero, *fork*, bloque → *buffer*). Si está, es un acierto (*hit*); si no, elige un *buffer*, lee el bloque en él y lo apunta.

`pg_buffercache_evict_relation` (desde la 18) expulsa las páginas de una tabla, y con ella se ve la diferencia entre un escaneo en frío y otro en caliente:

```python
expulsadas = filas("SELECT buffers_evicted FROM pg_buffercache_evict_relation('pedidos')")[0][0]
print(expulsadas >= paginas, en_cache("pedidos"))  # => True (0, 0, None)
frio = analizar("SELECT count(*) FROM pedidos")
print(f"shared read={paginas}" in frio, en_cache("pedidos")[0] == paginas)  # => True True
caliente = analizar("SELECT count(*) FROM pedidos")
print(f"shared hit={paginas}" in caliente)  # => True
```

En frío, el plan dice `shared read=1334`: todas las páginas vinieron de fuera. En caliente, `shared hit=1334`. Desde la 18, `EXPLAIN ANALYZE` incluye esas cifras (`BUFFERS`) sin pedirlas, y son lo primero que hay que mirar en una consulta lenta.

!!! nota "pg_buffercache en producción"
    La vista `pg_buffercache` recorre todos los *buffers* y es pesada con decenas de GB de `shared_buffers`; `pg_buffercache_summary()` y `pg_buffercache_usage_counts()` (desde la 16) dan totales más baratos. Las funciones de expulsión son para pruebas.

## La doble caché

Ese «de fuera» no tuvo por qué ser el disco. PostgreSQL hace E/S con buffer (*buffered I/O*): pide los bloques al sistema operativo, y Linux guarda en su ***page cache*** todo lo que se lee y se escribe. La página expulsada seguía en la caché de Linux, y la «lectura» fue una copia de memoria a memoria:

```text
Aggregate (actual rows=1.00 loops=1)
  Buffers: shared read=1334
  I/O Timings: shared read=0.242
  ->  Seq Scan on pedidos (actual rows=100000.00 loops=1)
```

Con `track_io_timing=on` (activado en los servidores del libro; apagado por defecto), `EXPLAIN` mide el tiempo de E/S: 0,24 ms para 10 MB. Ningún disco hace eso. Es la **doble caché**: una página puede estar a la vez en `shared_buffers` y en la *page cache*, y la memoria se reparte entre las dos. De ahí la regla del 25 %: un `shared_buffers` enorme deja poca memoria al sistema y duplica páginas; uno pequeño convierte muchos aciertos en copias desde la caché del sistema, más caras pero baratísimas frente al disco. Es un punto de partida, no una ley. MySQL/InnoDB, en cambio, suele saltarse la caché del sistema con E/S directa, y allí se da al *buffer pool* la mayor parte de la memoria.

No confundas `effective_cache_size` (4 GB por defecto): **no reserva nada**, solo le dice al planificador cuánta caché total suponer, y hace que los índices le parezcan más o menos baratos.

## *Pins* y contadores de uso

Cada *buffer* tiene un **descriptor** con dos contadores que deciden su vida. Los ***pins***: cuántos procesos lo usan ahora mismo; un *buffer* fijado no se puede expulsar. Y el **contador de uso**: sube cada vez que alguien lo fija, hasta 5 (`BM_MAX_USAGE_COUNT`), y baja cuando pasa el algoritmo de reemplazo. Un cursor a medio leer deja *pins* puestos, visibles en `pinning_backends`:

```python
otra = psycopg.connect(DSN)
otra.execute(f"SET search_path = {ESQUEMA}")
otra.execute("DECLARE cur CURSOR FOR SELECT * FROM pedidos")
otra.execute("FETCH 1 FROM cur")
fijados = filas("""SELECT bufferid FROM pg_buffercache
                   WHERE relfilenode = pg_relation_filenode('pedidos') AND pinning_backends > 0""")
print(len(fijados) >= 1, filas("SELECT * FROM pg_buffercache_evict(%s)", fijados[0][0]))  # => True [(False, False)]
otra.rollback()
```

El cursor tiene fijada su página (en la 18 y la 19, también algunas siguientes, que la lectura anticipada ya ha pedido), y no se puede expulsar. VACUUM necesita que nadie tenga fijada una página para compactarla: si la encuentra así, la salta o espera, y en la 19 esa espera sale en `pg_stat_activity` como `BufferCleanup`, de tipo `BUFFER` (en la 18, `BufferPin` y `BUFFERPIN`). El contador de uso, en cambio, sube con cada lectura:

```python
filas("SELECT pg_buffercache_evict_relation('pedidos')")
filas("SELECT count(*) FROM pedidos")
print(en_cache("pedidos")[2])  # => 1
filas("SELECT count(*) FROM pedidos")
print(en_cache("pedidos")[2])  # => 2
for _ in range(6):
    filas("SELECT count(*) FROM pedidos")
print(en_cache("pedidos")[2])  # => 5
```

## El reemplazo: *clock sweep*

Para traer un bloque nuevo hay que elegir una víctima. Lo ideal sería la página que más tiempo lleve sin usarse (LRU), pero una lista LRU exacta exige moverla en cada acceso, con un cerrojo que se pelearían todos los procesos. PostgreSQL usa una aproximación, el ***clock sweep*** (`StrategyGetBuffer` en `src/backend/storage/buffer/freelist.c`):

1. Una «manecilla» recorre los *buffers* en círculo.
2. Si el *buffer* está fijado, lo salta.
3. Si tiene contador de uso mayor que 0, lo **decrementa** y sigue.
4. Si está a 0 y sin *pins*, es la víctima: si está sucio, se escribe antes; luego se reutiliza.

Una página muy usada sobrevive a cinco vueltas sin usos nuevos; una leída una vez cae en la siguiente. Es barato y se acerca bastante a LRU. Hasta la 18 había además una lista de *buffers* libres que se miraba antes; **la 19 la elimina** (commit «bufmgr: Remove freelist, always use clock-sweep») y usa siempre la manecilla. `pg_buffercache_usage_counts()` resume el reparto por contador:

```python
reparto = filas("SELECT usage_count, buffers FROM pg_buffercache_usage_counts() ORDER BY usage_count")
print([u for u, _ in reparto])  # => [0, 1, 2, 3, 4, 5]
```

Muchos *buffers* con contador 0 sugieren que sobra `shared_buffers`; casi todos en 5 con lecturas constantes, que falta.

## Páginas sucias y quién las escribe

Un `UPDATE` modifica la página en el *buffer pool* y la deja **sucia** (*dirty*) hasta que alguien la escriba; la durabilidad la garantiza el WAL, no esa escritura (capítulo 4):

```python
filas("SELECT count(*) FROM pedidos")
conn.execute("UPDATE pedidos SET importe = importe + 1 WHERE id <= 100")
print(en_cache("pedidos")[1] > 0)  # => True
escritas = filas("SELECT buffers_flushed FROM pg_buffercache_evict_relation('pedidos')")[0][0]
print(escritas > 0)  # => True
```

Expulsar una página sucia obliga a escribirla antes (`buffers_flushed`). En un servidor real escriben tres procesos:

- El **checkpointer**: en cada *checkpoint* (cada `checkpoint_timeout`, 5 minutos, o antes si hay mucho WAL) escribe **todas** las sucias, repartidas en el tiempo (capítulo 4).
- El **background writer**: cada `bgwriter_delay` (200 ms) escribe, por delante de la manecilla, las sucias que pronto serán víctimas.
- El propio **backend**, si la víctima que le toca sigue sucia: la escribe él, y tu consulta espera. Es el caso malo, y `pg_stat_io` lo delata.

## Lectura secuencial frente a aleatoria

Leer 1.000 páginas seguidas es más barato que 1.000 sueltas, y el planificador lo modela con dos costes:

```python
print(filas("SELECT current_setting('seq_page_cost'), current_setting('random_page_cost')"))  # => [('1', '4')]
```

Un escaneo secuencial lee en orden; un *index scan* salta por la tabla según el orden de la clave. El 4 viene de los discos mecánicos (con una diferencia real mucho mayor, compensada por suponer que muchas lecturas aleatorias dan en caché). En un SSD la diferencia es pequeña, y muchos equipos bajan `random_page_cost` a 1,1. Se ve con una columna cuyo orden no tiene nada que ver con el físico:

```python
conn.execute("CREATE TABLE azar (id int, k int, nota text)")
conn.execute("INSERT INTO azar SELECT g, (g * 7919) % 100000, repeat('z', 60) FROM generate_series(1, 100000) g")
conn.execute("CREATE INDEX ON azar (k)")
conn.execute("ANALYZE azar")
consulta = "SELECT * FROM azar WHERE k < 3000 ORDER BY k"
print(plan(consulta).startswith("Index Scan"))  # => False
conn.execute("SET random_page_cost = 1.1")
print(plan(consulta).startswith("Index Scan"))  # => True
conn.execute("RESET random_page_cost")
```

Con 4, sale más barato un *bitmap scan* (que lee las páginas en orden físico) y ordenar después; con 1,1, recorrer el índice en orden de `k` saltando por la tabla. Los dos planes son el mejor según el coste que le diste. Si en SSD el planificador desprecia índices que irían bien, `random_page_cost` es el primer sospechoso; se cambia por sesión, base de datos o *tablespace* (capítulo 10).

## Anillos de buffers en los escaneos grandes

Con el reemplazo normal, el escaneo nocturno de 50 GB iría expulsando todo lo demás, y por la mañana la caché estaría llena de páginas que nadie volverá a leer. Para evitarlo, los accesos masivos usan un **anillo** pequeño de *buffers* que reutilizan una y otra vez (una *buffer access strategy*). Un escaneo secuencial usa el de lectura masiva (`BAS_BULKREAD`) si la tabla ocupa más de un cuarto de `shared_buffers`; con 128 MB, más de 32 MB:

```python
conn.execute("CREATE TABLE grande (id int, nota text)")
conn.execute("INSERT INTO grande SELECT g, repeat('n', 60) FROM generate_series(1, 600000) g")
conn.execute("VACUUM grande")
paginas_grande = filas("SELECT pg_relation_size('grande') / 8192")[0][0]
filas("SELECT pg_buffercache_evict_relation('grande')")
filas("SELECT count(*) FROM grande")
en_anillo = en_cache("grande")[0]
print(paginas_grande > 7000, 0 < en_anillo < 300)  # => True True
```

Tras leer más de 7.000 páginas solo quedan unas decenas en caché (94 en mis pruebas, en las dos versiones). El anillo mide 256 KB más sitio para la E/S en vuelo (`io_combine_limit` × `effective_io_concurrency` bloques, desde la 18), con un tope de *buffers* fijados por proceso (`shared_buffers` entre el número máximo de procesos: 94 aquí). VACUUM tiene el suyo de 2 MB (`vacuum_buffer_usage_limit`), y `COPY FROM` o `CREATE TABLE AS`, uno de escritura de 16 MB. La otra cara: un segundo escaneo tampoco aprovecha `shared_buffers`, solo la caché del sistema. Tus contadores lo confirman:

```python
conn.execute("SELECT pg_stat_force_next_flush()")
io = filas("""SELECT reads, read_bytes, reuses FROM pg_stat_get_backend_io(pg_backend_pid())
              WHERE object = 'relation' AND context = 'bulkread'""")[0]
print(io[2] > 0, io[1] / io[0] > 8192)  # => True True
```

`pg_stat_get_backend_io` (desde la 18) da la E/S de un solo proceso: `reuses` cuenta los *buffers* reutilizados del anillo, y cada lectura trajo de media más de 8 KB, varias páginas de una vez.

## E/S asíncrona: `io_method` y `pg_aios`

La 17 introdujo los *read streams*: los escaneos piden por adelantado los bloques que van a necesitar y juntan los contiguos en una sola lectura de hasta `io_combine_limit` bloques (16, 128 KB), pero cada lectura seguía siendo síncrona. La 18 añade la **E/S asíncrona**: los escaneos secuenciales, los *bitmap heap scans* y VACUUM lanzan varias lecturas y siguen trabajando mientras se completan. Cómo se hacen depende de `io_method`, que solo cambia reiniciando:

```python
print(filas("SELECT setting, context FROM pg_settings WHERE name = 'io_method'"))  # => [('worker', 'postmaster')]
```

- `worker` (por defecto): los *backends* encargan las lecturas a los `io worker` (capítulo 1). Funciona en cualquier sistema.
- `io_uring`: el *backend* envía las peticiones al núcleo con `io_uring`. Solo en Linux y con `liburing` (la imagen de la 19 lo trae).
- `sync`: el comportamiento de la 17.

La vista `pg_aios` muestra las operaciones en curso. Capturada desde otra conexión durante un escaneo de `grande` en la 19:

```text
pid  state             operation  off       length  target_desc
340  COMPLETED_SHARED  readv      13230080  131072  blocks 1615..1630 in file "base/16384/17764"
340  COMPLETED_SHARED  readv      13361152  131072  blocks 1631..1646 in file "base/16384/17764"
340  SUBMITTED         readv      13492224  131072  blocks 1647..1662 in file "base/16384/17764"
```

Lecturas de 131.072 bytes, 16 bloques cada una, varias en vuelo a la vez. La 19 añade la opción `IO` a `EXPLAIN ANALYZE`, que resume por nodo la lectura anticipada (`Prefetch`), cuántas operaciones hizo, de qué tamaño, cuántas había en vuelo y cuántas veces tuvo que **esperar** el escaneo; la leerás línea a línea en el capítulo 14. Con disco local y caché caliente la ganancia es pequeña; con discos en red, donde cada operación tarda milisegundos, tener decenas en vuelo es lo que hace a la 18 mucho más rápida en escaneos grandes.

## `pg_stat_io`: quién lee y quién escribe

`pg_stat_io` (desde la 16) agrega la E/S del servidor por tipo de proceso, objeto (`relation`, `temp relation` y, desde la 18, `wal`) y contexto (`normal`, `bulkread`, `bulkwrite`, `vacuum`, `init`). Desde la 18 cuenta también bytes (`read_bytes`…), porque una operación ya no es un bloque.

```python
tipos = {t for (t,) in filas("SELECT DISTINCT backend_type FROM pg_stat_io WHERE object = 'relation'")}
print({"client backend", "checkpointer", "background writer", "io worker"} <= tipos)  # => True
```

En producción responde a tres preguntas. ¿Cabe lo caliente en caché? Mira `hits / (hits + reads)` de los `client backend` en contexto `normal`; por debajo del 99 % en una API, investiga. ¿Quién escribe? Si los `client backend` escriben más que el *background writer* y el *checkpointer*, están limpiando víctimas ellos mismos. ¿Hay *fsyncs* de *backends*? Deberían ser cero. Para una consulta concreta, `EXPLAIN (ANALYZE, BUFFERS, IO)` y `pg_stat_statements` (capítulo 14).

## Resumen

- Toda lectura y escritura de páginas pasa por el *buffer pool* (`shared_buffers`). `EXPLAIN (ANALYZE, BUFFERS)` distingue `hit` (en caché) de `read` (traída de fuera).
- PostgreSQL usa E/S con buffer: una página puede estar en `shared_buffers` y en la caché del sistema a la vez (doble caché). De ahí el 25 % de la RAM como punto de partida.
- Los *pins* impiden expulsar un *buffer* en uso; el contador de uso (máximo 5) mide lo popular que es.
- El *clock sweep* decrementa contadores en círculo y expulsa el primero a 0 sin *pins*. La 19 elimina la lista de libres.
- Las páginas sucias las escriben el *checkpointer*, el *background writer* y, si no dan abasto, los propios *backends*.
- `random_page_cost` (4) frente a `seq_page_cost` (1) modela la lectura aleatoria; en SSD suele bajarse a 1,1.
- Los escaneos de tablas mayores que un cuarto de `shared_buffers` usan un anillo pequeño y no barren la caché.
- La 17 combina lecturas de hasta 128 KB y la 18 las hace asíncronas (`io_method`, `pg_aios`); la 19 añade `EXPLAIN (ANALYZE, IO)`. `pg_stat_io` cuenta la E/S por proceso y contexto.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Ejecutas dos veces la misma consulta en un servidor recién arrancado: la primera tarda 900 ms y la segunda 40 ms. Al día siguiente, tras reiniciar solo PostgreSQL (no la máquina), la primera ejecución tarda 120 ms. ¿Por qué no vuelven los 900?</summary>

Reiniciar PostgreSQL vacía `shared_buffers`, porque la memoria compartida se reserva de nuevo al arrancar, pero no la *page cache* de Linux, que pertenece al núcleo. Tras el reinicio, todas las páginas son `read` para PostgreSQL, pero esas lecturas son copias desde la caché del sistema: 120 ms. Los 900 ms del primer día eran lecturas reales del disco. Es la doble caché en acción, y la razón de que medir rendimiento «en frío» sea difícil: hay que vaciar las dos (en Linux, `echo 3 > /proc/sys/vm/drop_caches` como `root`, solo en una máquina de pruebas). Para calentar `shared_buffers` tras un reinicio existe la extensión `pg_prewarm`.
</details>

<details class="ej" markdown="1">
<summary>2. Comprueba que un escaneo de <code>pedidos</code>, que es pequeña, no usa anillo: tras expulsarla y leerla, todas sus páginas deben quedar en el <em>buffer pool</em>. Comprueba también que <code>VACUUM</code> sí usa el suyo.</summary>

`pedidos` ocupa unos 10 MB, menos de un cuarto de `shared_buffers`, así que su escaneo usa el reemplazo normal y todas las páginas se quedan. VACUUM, en cambio, usa su anillo de 2 MB siempre, y lo apunta en el contexto `vacuum` de `pg_stat_io`:

```python
paginas = filas("SELECT pg_relation_size('pedidos') / 8192")[0][0]  # los UPDATE la han hecho crecer
filas("SELECT pg_buffercache_evict_relation('pedidos')")
filas("SELECT count(*) FROM pedidos")
print(en_cache("pedidos")[0] == paginas)  # => True
conn.execute("UPDATE pedidos SET nota = 'x' WHERE id % 10 = 0")
filas("SELECT pg_buffercache_evict_relation('pedidos')")
conn.execute("VACUUM pedidos")
conn.execute("SELECT pg_stat_force_next_flush()")
vacuum_io = filas("""SELECT reads FROM pg_stat_get_backend_io(pg_backend_pid())
                     WHERE object = 'relation' AND context = 'vacuum'""")[0][0]
print(vacuum_io > 0, en_cache("pedidos")[0] < paginas)  # => True True
```

El VACUUM leyó la tabla entera a través de su anillo, así que al terminar solo quedan en caché una parte de las páginas. Por eso un VACUUM de una tabla enorme no destroza la caché de la aplicación (aunque sí compite por la E/S, capítulo 19).
</details>

<details class="ej" markdown="1">
<summary>3. Tu equipo migra la base de datos de un servidor con NVMe local a una instancia gestionada en la nube con discos en red. Las consultas de la API van igual, pero los informes que recorren tablas grandes tardan el triple. ¿Qué mirarías y qué podrías ajustar?</summary>

Las consultas de la API apenas leen de disco: viven en `shared_buffers` y en la caché del sistema, así que no notan el cambio de almacenamiento. Los informes, en cambio, recorren tablas mayores que la caché y dependen de la latencia de cada lectura, que en un disco en red es de milisegundos en lugar de microsegundos.

Lo primero, confirmar que es E/S: `EXPLAIN (ANALYZE, BUFFERS)` del informe con `track_io_timing` activado, y comparar `I/O Timings` con el tiempo total. En la 19, `EXPLAIN (ANALYZE, IO)` dice además cuántas veces tuvo que esperar el escaneo (`waits`) y cuántas lecturas había en vuelo. Lo segundo, la versión y la configuración de la E/S asíncrona: en la 17 o antes no la hay; en la 18 y la 19, con muchas esperas y pocas lecturas en vuelo, subir `effective_io_concurrency` (16 por defecto) permite más lecturas simultáneas, que es justo lo que compensa la latencia de la red, y en la 18 puede hacer falta subir `io_workers`. Lo tercero, el planificador: con discos en red, una lectura aleatoria vuelve a ser cara, y un `random_page_cost` de 1,1 heredado de la máquina con NVMe puede elegir *index scans* que saltan por toda la tabla. Todo eso se prueba con `SET` en una sesión antes de tocar la configuración del servidor.

Para terminar, cierra la segunda conexión y borra el esquema:

```python
otra.close()
conn.execute(f"DROP SCHEMA {ESQUEMA} CASCADE")
conn.close()
```
</details>
