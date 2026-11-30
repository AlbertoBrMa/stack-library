# Qué hay dentro de una base de datos

Desde FastAPI, SQLAlchemy o Django, PostgreSQL es una URL de conexión y una caja que devuelve filas. Pero cada conexión de tu *pool* es un proceso del sistema operativo, las páginas de tus tablas viven en una memoria que comparten todos, y media docena de procesos trabajan en segundo plano aunque nadie consulte nada. Cuando algo va mal en producción (memoria disparada con 400 conexiones, una consulta de 30 segundos, un `ALTER TABLE` que cuelga la API), la explicación casi nunca está en tu código Python: está en cómo está construida esa caja.

Este capítulo es el mapa del libro: los procesos y la memoria de un servidor PostgreSQL, el viaje de una consulta (*parser*, reescritor, planificador y ejecutor), el catálogo del sistema y las vistas `pg_stat_*` para mirar dentro mientras funciona. Al final lo compararás con SQLite, que no tiene servidor, y con MySQL, que usa hilos.

## El banco de pruebas

Todos los ejemplos del libro se ejecutan contra un PostgreSQL de verdad (el 19, y comprobados también con el 18) con psycopg 3. Cada capítulo crea su propio esquema, trabaja dentro y lo borra al final. Las extensiones de inspección (`pageinspect`, `pg_buffercache`…) viven en `public`, por eso el `search_path` lo incluye detrás del esquema del capítulo:

```python
import os
import psycopg

DSN = os.environ.get("LIBRO_PG_DSN", "postgresql://postgres:libro@127.0.0.1:55433/libro")
conn = psycopg.connect(DSN, autocommit=True)
ESQUEMA = "c01"
conn.execute(f"DROP SCHEMA IF EXISTS {ESQUEMA} CASCADE")
conn.execute(f"CREATE SCHEMA {ESQUEMA}")
conn.execute(f"SET search_path = {ESQUEMA}, public")

def filas(sql, *params):
    return conn.execute(sql, params).fetchall()

def plan(sql, *params):
    return "\n".join(f[0] for f in conn.execute("EXPLAIN (COSTS OFF) " + sql, params))

print(conn.info.server_version >= 180000)  # => True
```

`autocommit=True` hace que cada sentencia sea su propia transacción, como en `psql`. Para levantar los servidores, `docker compose --profile db up -d` en el repositorio.

## Un proceso por conexión

PostgreSQL usa **procesos**, no hilos. Al arrancar se ejecuta el **postmaster** (`src/backend/postmaster/postmaster.c`), que no ejecuta consultas: escucha en el puerto 5432 y, por cada conexión, hace `fork()` y crea un proceso hijo, el ***backend***, que atiende a ese cliente hasta que se desconecta. Este es el árbol de procesos del contenedor de la 19 con dos conexiones abiertas:

```text
PID   PPID  COMMAND
    1     0 postgres -c shared_preload_libraries=pg_stat_statements -c track_io_timing=on
   62     1 postgres: io worker 0
   63     1 postgres: io worker 1
   64     1 postgres: checkpointer
   65     1 postgres: background writer
   67     1 postgres: walwriter
   68     1 postgres: autovacuum launcher
   69     1 postgres: logical replication launcher
  191     1 postgres: postgres libro 172.17.0.1(44592) idle
  192     1 postgres: postgres libro 172.17.0.1(44604) idle in transaction
```

El PID 1 es el postmaster y todos los demás son hijos suyos. Las dos últimas líneas son los *backends* de tus conexiones, con usuario, base de datos, cliente y estado en el título. Desde SQL, cada conexión puede preguntar cuál es su proceso:

```python
otra = psycopg.connect(DSN)
pid_a = filas("SELECT pg_backend_pid()")[0][0]
pid_b = otra.execute("SELECT pg_backend_pid()").fetchone()[0]
print(pid_a == conn.info.backend_pid, pid_a != pid_b)  # => True True
```

¿Por qué procesos? Por historia (PostgreSQL viene de los noventa, cuando los hilos no eran portables) y por aislamiento: un *backend* que se estrella no corrompe la memoria privada de los demás. Pero si uno muere de forma anómala (un `SIGSEGV`, el OOM *killer* de Linux), el postmaster no se fía de la memoria compartida: termina **todos** los procesos, recupera desde el WAL (capítulo 4) y vuelve a aceptar conexiones. Un solo proceso matado por falta de memoria provoca unos segundos de errores en **todas** las conexiones.

El precio es que cada conexión cuesta un proceso, con su memoria privada y su coste de arranque. Por eso existe el *pool* del cliente (capítulo 11 de *SQLAlchemy y Pydantic* y capítulo 12 de *Django por dentro*) y por eso `max_connections` vale 100 por defecto y no 10.000. Lo que esto implica para PgBouncer y para tus *workers* está en el capítulo 21.

## Los procesos auxiliares

El resto de procesos trabajan para todos los *backends*, y cada uno sale en algún capítulo:

- **checkpointer**: cada cierto tiempo escribe en disco las páginas modificadas y marca un punto de control, desde el que empezaría una recuperación (capítulo 4).
- **background writer**: escribe páginas sucias poco a poco para que los *backends* encuentren sitio sin escribir ellos (capítulo 3).
- **walwriter**: vuelca al disco el *buffer* del WAL, el diario de cambios (capítulo 4).
- **autovacuum launcher**: decide qué tablas necesitan VACUUM o ANALYZE y lanza *workers* (capítulo 19).
- **io worker**: con `io_method=worker` (el valor por defecto en la 18 y la 19), hacen las lecturas asíncronas para los *backends* (capítulo 3). En la 18 son un número fijo (`io_workers`, 3); en la 19 el *pool* crece y decrece solo entre `io_min_workers` (2) e `io_max_workers` (8).
- **logical replication launcher**: arranca las suscripciones de replicación lógica (capítulo 22).

`pg_stat_activity` lista también estos procesos, con su `backend_type`:

```python
tipos = {t for (t,) in filas("SELECT DISTINCT backend_type FROM pg_stat_activity")}
esperados = {"client backend", "checkpointer", "background writer",
             "walwriter", "autovacuum launcher", "io worker"}
print(esperados <= tipos)  # => True
```

`client backend` son las conexiones como la tuya. Con réplicas aparecen `walsender`; durante un VACUUM automático, `autovacuum worker`; en una consulta paralela, `parallel worker`. Si un monitor cuenta más procesos que conexiones, la diferencia está aquí.

## La memoria compartida y la memoria de cada proceso

Si cada *backend* es un proceso con su memoria, ¿cómo ven todos los mismos datos? Con un segmento de **memoria compartida** que el postmaster reserva al arrancar y que los hijos heredan con `fork()`. Lo más grande de ese segmento es el ***buffer pool***: un *array* de páginas de 8 KB donde se copian los bloques de las tablas e índices que se leen del disco (capítulo 3). Su tamaño es `shared_buffers`. La vista `pg_shmem_allocations` enseña cómo se reparte el segmento:

```python
bloques = filas("""SELECT size / 8192 = (SELECT setting::bigint FROM pg_settings WHERE name = 'shared_buffers')
                   FROM pg_shmem_allocations WHERE name = 'Buffer Blocks'""")
print(bloques)  # => [(True,)]
```

`Buffer Blocks` ocupa `shared_buffers` (128 MB por defecto, 16.384 páginas). El resto son estructuras más pequeñas: el *buffer* del WAL (`XLOG Ctl`), la tabla de bloqueos (`LOCK hash`, capítulo 18), los bloqueos de predicado de SERIALIZABLE (`PREDICATELOCK hash`, capítulo 17), la E/S asíncrona (`AioHandle…`) y `pg_stat_statements`. En mis pruebas con la 19, el total ronda los 155 MB.

Como el segmento se reserva al arrancar, los parámetros que cambian su tamaño exigen un **reinicio**. La columna `context` del catálogo de parámetros lo dice:

```python
contextos = dict(filas("""SELECT name, context FROM pg_settings
                          WHERE name IN ('shared_buffers', 'max_connections', 'work_mem')"""))
print(contextos)  # => {'max_connections': 'postmaster', 'shared_buffers': 'postmaster', 'work_mem': 'user'}
```

`postmaster` significa «solo al arrancar»; `user`, que cualquier sesión puede cambiarlo con `SET`; entre medias están `sighup` (se recarga sin reiniciar) y `superuser`. Antes de proponer «subamos `max_connections`», mira esa columna: en producción, un reinicio es una ventana de mantenimiento.

La otra memoria es la **privada** de cada *backend*, organizada en **contextos** jerárquicos (`src/backend/utils/mmgr/`): al terminar una consulta se libera su contexto entero de una vez, sin perseguir cada puntero. Puedes ver los de tu propio proceso:

```python
contextos = {nombre for (nombre,) in filas("SELECT name FROM pg_backend_memory_contexts")}
print({"TopMemoryContext", "CacheMemoryContext", "MessageContext"} <= contextos)  # => True
```

`CacheMemoryContext` guarda la copia del catálogo de ese *backend*: crece con el número de tablas que toca. Las ordenaciones y las tablas hash usan memoria limitada por `work_mem` (4 MB por defecto), y ese límite es **por nodo del plan y por proceso**: una consulta con tres ordenaciones y dos *hash joins*, en paralelo, puede usar muchas veces `work_mem`, y con cien conexiones la cuenta se dispara (capítulo 13).

## El viaje de una consulta

Cuando tu ORM envía `SELECT nombre FROM clientes WHERE id = 3`, el *backend* recibe **texto**, y lo pasa por cuatro etapas (la primera tiene dos pasos):

1. **Parser** (`src/backend/parser/`): una gramática generada con bison (`gram.y`) convierte el texto en un árbol sintáctico, sin saber aún si `clientes` existe. Después, el **análisis** resuelve los nombres contra el catálogo (qué tabla es, qué tipo tiene cada columna, qué operador es `=`) y produce el ***query tree***.
2. **Reescritor** (`src/backend/rewrite/`): aplica las reglas del sistema; la más importante sustituye cada vista por su definición.
3. **Planificador** (`src/backend/optimizer/`): genera planes posibles, estima su coste y elige el más barato.
4. **Ejecutor** (`src/backend/executor/`): recorre el plan y envía las filas al cliente.

El código SQLSTATE de un error (parte del estándar SQL) delata en qué paso se detuvo:

```python
for sql in ("SELEC 1", "SELECT * FROM no_existe", "SELECT nombre FROM pg_class"):
    try:
        conn.execute(sql)
    except psycopg.Error as e:
        print(type(e).__name__, e.sqlstate)
```

```text
SyntaxError 42601
UndefinedTable 42P01
UndefinedColumn 42703
```

El primero lo rechaza la gramática; los otros dos tienen buena forma y falla el análisis. psycopg traduce cada código a una excepción de `psycopg.errors`, así que puedes capturar `UndefinedTable` sin buscar texto en el mensaje.

Una vista no guarda datos: es una regla llamada `_RETURN` en el catálogo `pg_rewrite`, y el reescritor la sustituye por su consulta antes de planificar:

```python
conn.execute("CREATE TABLE clientes (id int PRIMARY KEY, nombre text NOT NULL, ciudad text)")
conn.execute("""INSERT INTO clientes SELECT g, 'cliente ' || g, (ARRAY['Madrid', 'Bilbao', 'Sevilla'])[1 + g % 3]
                FROM generate_series(1, 30000) g""")
conn.execute("ANALYZE clientes")
conn.execute("CREATE VIEW madrid AS SELECT id, nombre FROM clientes WHERE ciudad = 'Madrid'")
print(filas("SELECT rulename FROM pg_rewrite WHERE ev_class = 'madrid'::regclass"))  # => [('_RETURN',)]
print(plan("SELECT nombre FROM madrid WHERE id = 3"))
```

```text
Index Scan using clientes_pkey on clientes
  Index Cond: (id = 3)
  Filter: (ciudad = 'Madrid'::text)
```

En el plan no queda rastro de `madrid`: el planificador recibió una consulta sobre `clientes` con las dos condiciones juntas, y usa el índice de la clave primaria para `id = 3` y filtra la ciudad después. Con otra condición, otro plan:

```python
print("Index Scan" in plan("SELECT nombre FROM madrid WHERE id = 3"))  # => True
print(plan("SELECT count(*) FROM madrid").splitlines()[-2:])  # => ['  ->  Seq Scan on clientes', "        Filter: (ciudad = 'Madrid'::text)"]
```

Para contar un tercio de la tabla no compensa el índice: se lee entera (*Seq Scan*). La decisión sale de las **estadísticas** de `ANALYZE` (capítulo 11) y de un modelo de costes (capítulo 10); por eso la misma consulta puede ir rápida en tu portátil y lenta en producción. El ejecutor sigue un modelo «en volcán»: cada nodo pide filas a sus hijos de una en una. `EXPLAIN ANALYZE` ejecuta la consulta y anota lo que pasó en cada nodo:

```python
analizado = "\n".join(f[0] for f in conn.execute(
    "EXPLAIN (ANALYZE, COSTS OFF, TIMING OFF, SUMMARY OFF) SELECT count(*) FROM madrid"))
print("actual rows=10000" in analizado, "Rows Removed by Filter: 20000" in analizado)  # => True True
```

El *Seq Scan* leyó 30.000 filas y descartó 20.000. Desde la 18, `EXPLAIN ANALYZE` incluye además las páginas leídas (`Buffers:`) sin pedirlo. La parte III entera trata del planificador y del ejecutor.

!!! nota "Ver los árboles intermedios"
    `debug_print_parse`, `debug_print_rewritten` y `debug_print_plan` vuelcan al log el árbol de cada etapa, y la 19 añade `debug_print_raw_parse` para el árbol de la gramática. Son muy verbosos: para curiosear en un servidor de pruebas, nunca en producción.

## El catálogo del sistema

¿Dónde busca el análisis que `clientes` existe y que `ciudad` es `text`? En el **catálogo del sistema**: un conjunto de tablas normales (casi) del esquema `pg_catalog` que describen todo lo demás. `pg_class` tiene una fila por cada relación (tablas, índices, vistas, secuencias, tablas TOAST), y `pg_attribute`, una por cada columna. El catálogo se describe a sí mismo: `pg_class` tiene su fila en `pg_class`.

```python
clases = filas("""SELECT relname, relkind FROM pg_class
                  WHERE oid IN ('clientes'::regclass, 'clientes_pkey'::regclass, 'madrid'::regclass, 'pg_class'::regclass)
                  ORDER BY relname""")
print(clases)  # => [('clientes', 'r'), ('clientes_pkey', 'i'), ('madrid', 'v'), ('pg_class', 'r')]
```

`relkind` distingue tabla (`r`), índice (`i`) y vista (`v`), entre otros. `'clientes'::regclass` traduce un nombre a su identificador interno (OID) según el `search_path`. Y `pg_attribute` guarda más columnas de las que creaste:

```python
for nombre, num, tipo in filas("""SELECT attname, attnum, atttypid::regtype::text FROM pg_attribute
                                 WHERE attrelid = 'clientes'::regclass ORDER BY attnum"""):
    print(f"{num:>3} {nombre:<9} {tipo}")
```

```text
 -6 tableoid  oid
 -5 cmax      cid
 -4 xmax      xid
 -3 cmin      cid
 -2 xmin      xid
 -1 ctid      tid
  1 id        integer
  2 nombre    text
  3 ciudad    text
```

Las de número negativo son **columnas de sistema**: no salen en `SELECT *`, pero existen en cada fila. `ctid` es la dirección física de la fila (capítulo 2); `xmin` y `xmax`, las transacciones que la crearon y la borraron (capítulo 16). El catálogo guarda también tamaños aproximados, que mantienen VACUUM y ANALYZE:

```python
print(filas("SELECT relpages > 0, reltuples FROM pg_class WHERE oid = 'clientes'::regclass"))  # => [(True, 30000.0)]
```

Cuando Alembic hace `--autogenerate` (capítulo 22 de *SQLAlchemy y Pydantic*), lee este catálogo, a menudo a través de `information_schema`: las vistas estándar y portables, definidas sobre `pg_catalog`. Lo garantizado por el estándar es `information_schema`; `pg_class` y compañía son detalle de PostgreSQL, más completo, pero puede cambiar entre versiones mayores. En la 18, por ejemplo, los `NOT NULL` pasaron a tener su fila en `pg_constraint`.

## Mirar dentro: las vistas `pg_stat_*`

El catálogo describe **qué hay**. Para saber **qué está pasando**, PostgreSQL mantiene estadísticas acumuladas que se consultan con las vistas `pg_stat_*`. La más útil cuando algo va mal es `pg_stat_activity`: una fila por proceso, con su estado, la consulta que ejecuta y lo que está esperando.

```python
otra.execute("SELECT 1")  # sin autocommit: deja una transacción abierta
print(filas("SELECT state, wait_event FROM pg_stat_activity WHERE pid = %s", pid_b))  # => [('idle in transaction', 'ClientRead')]
otra.rollback()
print(filas("SELECT state FROM pg_stat_activity WHERE pid = %s", pid_b))  # => [('idle',)]
```

`idle in transaction` es el estado que más vas a perseguir: un cliente con una transacción sin terminar, que mantiene sus bloqueos (capítulo 18) y, si ya escribió o usa `REPEATABLE READ`, impide a VACUUM limpiar (capítulo 19). Suele ser un endpoint que consulta, llama a una API externa lenta y luego hace `commit`, o una sesión del ORM que nadie cerró. `wait_event` dice qué espera el proceso: `ClientRead` es «al cliente»; un `Lock` sería un bloqueo, y un `IO`, el disco.

Las vistas de tablas cuentan los escaneos y las filas insertadas, actualizadas o borradas:

```python
conn.execute("CREATE TABLE visitas (id int)")
conn.execute("INSERT INTO visitas SELECT generate_series(1, 100)")
for _ in range(3):
    conn.execute("SELECT count(*) FROM visitas")
conn.execute("SELECT pg_stat_force_next_flush()")
contadores = filas("""SELECT seq_scan, n_tup_ins, n_live_tup FROM pg_stat_user_tables
                      WHERE relid = 'visitas'::regclass""")
print(contadores)  # => [(3, 100, 100)]
```

Dos detalles de implementación que confunden. Desde la 15, cada *backend* acumula sus estadísticas y las publica en memoria compartida al terminar una transacción, como mucho una vez por segundo: sin `pg_stat_force_next_flush()`, tu contador puede ir con retraso. Y dentro de una transacción (con `stats_fetch_consistency = cache`, el valor por defecto) la primera lectura se queda fija hasta el final: si dentro de un `BEGIN` un contador no se mueve, es eso.

Las que más usarás en el libro:

| Vista | Qué cuenta | Capítulo |
|---|---|---|
| `pg_stat_activity` | procesos, estado, consulta, esperas | 18, 21 |
| `pg_stat_user_tables` | escaneos, filas, tuplas muertas, VACUUM | 7, 19 |
| `pg_stat_user_indexes` | uso de cada índice | 14 |
| `pg_stat_io` | lecturas, escrituras y aciertos de caché | 3 |
| `pg_stat_wal` | WAL generado | 4 |
| `pg_stat_statements` | tiempo y E/S por consulta (extensión) | 14 |
| `pg_locks` | bloqueos concedidos y en espera | 18 |

## Otra forma de organizarlo: SQLite y MySQL

Comparar ayuda a ver qué es esencial y qué es una decisión de diseño. **SQLite** no tiene servidor: es una biblioteca que se ejecuta dentro de tu proceso, y la base de datos es un fichero.

```python
import sqlite3

lite = sqlite3.connect("tienda.db")
lite.execute("CREATE TABLE clientes (id INTEGER PRIMARY KEY, nombre TEXT)")
lite.execute("INSERT INTO clientes (nombre) VALUES ('Ana')")
lite.commit()
print(os.path.exists("tienda.db"), lite.execute("PRAGMA page_size").fetchone())  # => True (4096,)
lite.close()
```

No hay `fork()`, ni puerto, ni autenticación: varias conexiones al mismo fichero se coordinan con bloqueos del sistema de ficheros, y la página por defecto es de 4 KB (frente a los 8 KB de PostgreSQL). El precio es un solo escritor a la vez y nada de acceso por red. Perfecto para una app de escritorio, un móvil o los tests; lo verás por dentro en el capítulo 26.

**MySQL** sí es un servidor, pero usa **un hilo por conexión** dentro de un único proceso `mysqld`: crear un hilo es más barato que un proceso y la memoria se comparte de forma natural, pero un fallo en un hilo puede tumbar el servidor entero. Su motor habitual, InnoDB, tiene un *buffer pool* equivalente a `shared_buffers` (`innodb_buffer_pool_size`), pero guarda las tablas ordenadas por la clave primaria (capítulo 6) y las versiones antiguas de las filas en un *undo log* (capítulo 26).

## Resumen

- PostgreSQL es un servidor de **procesos**: el postmaster crea con `fork()` un *backend* por conexión. Si uno muere de forma anómala, reinicia todos y recupera desde el WAL.
- Los procesos auxiliares (checkpointer, background writer, walwriter, autovacuum, io workers) salen en `pg_stat_activity`.
- La **memoria compartida** guarda el *buffer pool* (`shared_buffers`), el WAL en memoria y los bloqueos. Se reserva al arrancar: sus parámetros (`context = postmaster`) exigen reiniciar.
- La memoria **privada** se organiza en contextos; `work_mem` es por nodo del plan y por proceso.
- Una consulta pasa por *parser* y análisis, reescritor (las vistas desaparecen), planificador y ejecutor.
- El **catálogo** (`pg_class`, `pg_attribute`) son tablas que lo describen todo; `information_schema` es la versión estándar.
- Las vistas `pg_stat_*` muestran la actividad, con contadores que se publican con retraso.
- SQLite es una biblioteca dentro de tu proceso; MySQL usa hilos en un solo proceso.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Tu API corre con 8 <em>workers</em> de Uvicorn, cada uno con un <em>pool</em> de SQLAlchemy de <code>pool_size=10</code> y <code>max_overflow=20</code>. ¿Cuántos procesos de PostgreSQL puede llegar a crear, y qué pasa si el servidor tiene el <code>max_connections</code> por defecto?</summary>

Cada conexión del *pool* es un *backend*, y cada *worker* tiene su propio *engine* y su propio *pool* (capítulo 26 de *FastAPI por dentro*). En el peor caso son 8 × (10 + 20) = 240 procesos en el servidor, más los auxiliares.

Con `max_connections = 100` y 3 reservadas para superusuarios (`superuser_reserved_connections`), la conexión 98 recibe `FATAL: sorry, too many clients already` y tu API devuelve errores 500 justo en el pico. Subir `max_connections` exige reiniciar y multiplica la memoria privada: mejor dimensionar los *pools* o poner PgBouncer delante (capítulo 21).

```python
print(filas("SELECT context FROM pg_settings WHERE name = 'max_connections'"))  # => [('postmaster',)]
```
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una consulta que liste, para la tabla <code>clientes</code>, solo las columnas que ha creado el usuario, con su tipo y si admiten nulos, sin usar <code>information_schema</code>.</summary>

Las columnas de usuario tienen `attnum > 0`, y hay que excluir las borradas: `DROP COLUMN` no reescribe la tabla, solo marca la columna con `attisdropped` (los datos viejos siguen en las filas del disco, capítulo 2):

```python
conn.execute("ALTER TABLE clientes ADD COLUMN temporal int")
conn.execute("ALTER TABLE clientes DROP COLUMN temporal")
columnas = filas("""SELECT attname, format_type(atttypid, atttypmod), NOT attnotnull
                    FROM pg_attribute
                    WHERE attrelid = 'clientes'::regclass AND attnum > 0 AND NOT attisdropped
                    ORDER BY attnum""")
print(columnas)  # => [('id', 'integer', False), ('nombre', 'text', False), ('ciudad', 'text', True)]
print(filas("SELECT count(*) FROM pg_attribute WHERE attrelid = 'clientes'::regclass AND attisdropped"))  # => [(1,)]
```

`format_type` muestra el tipo con sus modificadores (`varchar(50)`, `numeric(10,2)`), que `regtype` no incluye.
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero dice que la base de datos «está lenta» desde que desplegasteis un endpoint nuevo. ¿Qué mirarías primero en <code>pg_stat_activity</code> y qué consulta lanzarías?</summary>

Qué hacen los *backends* de clientes y desde cuándo: los que llevan mucho en `active` (consultas lentas), los que esperan (`wait_event_type` = `Lock` o `IO`) y los `idle in transaction` antiguos:

```python
lentos = filas("""SELECT pid, state, wait_event_type, wait_event,
                         now() - xact_start AS en_transaccion, left(query, 60)
                  FROM pg_stat_activity
                  WHERE backend_type = 'client backend' AND pid <> pg_backend_pid()
                  ORDER BY xact_start NULLS LAST""")
print(isinstance(lentos, list))  # => True
```

`query` es la **última** sentencia de la conexión; en un `idle in transaction`, la que terminó antes de quedarse esperando. Si el endpoint nuevo abre la transacción y llama a un servicio externo, verás muchas filas así con `en_transaccion` creciendo. El arreglo está en el código (sacar la llamada de la transacción) y, como red de seguridad, en `idle_in_transaction_session_timeout` (capítulo 21). Para ver qué consultas consumen más en total, `pg_stat_statements` (capítulo 14).

Para terminar, cierra la segunda conexión y borra el esquema:

```python
otra.close()
conn.execute(f"DROP SCHEMA {ESQUEMA} CASCADE")
conn.close()
```
</details>
