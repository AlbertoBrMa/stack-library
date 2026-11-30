# Particionado y tablas grandes

Tu tabla `eventos` crece un millón de filas al día y solo se guardan seis meses. Cada noche, un trabajo lanza `DELETE FROM eventos WHERE creado < now() - interval '6 months'`: borra treinta millones de filas, genera gigas de WAL (capítulo 4) y deja treinta millones de tuplas muertas para VACUUM (capítulo 19).

El **particionado** parte una tabla lógica en varias tablas físicas según el valor de una columna (la **clave de partición**). Bien elegido, convierte el `DELETE` masivo en un `DROP TABLE` instantáneo y deja que el planificador ignore las particiones que no pueden tener filas de la consulta. Mal elegido, multiplica bloqueos y tiempo de planificación. Vas a ver cómo lo implementa PostgreSQL, de las particiones en el catálogo a la poda, los índices, el borrado de datos antiguos y cuándo no compensa.

## Una tabla que no guarda nada

El esquema del capítulo, con la zona horaria fijada para que las fechas se lean igual en cualquier servidor:

```python
import os
import psycopg

DSN = os.environ.get("LIBRO_PG_DSN", "postgresql://postgres:libro@127.0.0.1:55433/libro")
conn = psycopg.connect(DSN, autocommit=True)
ESQUEMA = "c24"
conn.execute(f"DROP SCHEMA IF EXISTS {ESQUEMA} CASCADE")
conn.execute(f"CREATE SCHEMA {ESQUEMA}")
conn.execute(f"SET search_path = {ESQUEMA}")
conn.execute("SET TimeZone = 'UTC'")

def filas(sql, *params):
    return conn.execute(sql, params).fetchall()

def plan(sql, *params):
    return "\n".join(f[0] for f in conn.execute("EXPLAIN (COSTS OFF) " + sql, params))
```

Desde la versión 10, PostgreSQL tiene **particionado declarativo**: declaras la tabla con `PARTITION BY` y creas sus particiones con `PARTITION OF`. La tabla padre es solo una definición:

```python
conn.execute("""
    CREATE TABLE eventos (
        id     bigint GENERATED ALWAYS AS IDENTITY,
        creado timestamptz NOT NULL,
        tipo   text NOT NULL,
        datos  jsonb
    ) PARTITION BY RANGE (creado)
""")
for mes in range(1, 7):
    conn.execute(
        f"CREATE TABLE eventos_2026_{mes:02d} PARTITION OF eventos "
        f"FOR VALUES FROM ('2026-{mes:02d}-01') TO ('2026-{mes + 1:02d}-01')"
    )

print(filas("SELECT relkind, relfilenode FROM pg_class WHERE relname = 'eventos'"))  # => [('p', 0)]
print(filas("SELECT relkind, relfilenode > 0 FROM pg_class WHERE relname = 'eventos_2026_01'"))  # => [('r', True)]
print(filas("SELECT pg_get_expr(relpartbound, oid) FROM pg_class WHERE relname = 'eventos_2026_03'"))  # => [("FOR VALUES FROM ('2026-03-01 00:00:00+00') TO ('2026-04-01 00:00:00+00')",)]
```

`eventos` tiene `relkind = 'p'` y `relfilenode = 0`: no tiene fichero ni páginas (capítulo 2). Cada partición es una tabla ordinaria (`'r'`) con su fichero, su *visibility map* y su autovacuum. El límite está en `pg_class.relpartbound`, la relación padre-hija en `pg_inherits`, y `pg_partition_tree()` recorre el árbol, que puede tener varios niveles.

Los rangos son **cerrados por abajo y abiertos por arriba**, así que meses consecutivos no dejan huecos ni se solapan (PostgreSQL rechaza los solapes).

## Cómo se enruta un `INSERT`

Al insertar en el padre, el ejecutor calcula la clave de cada fila y busca su partición (búsqueda binaria sobre los límites ordenados, o hash y resto):

```python
conn.execute("""
    INSERT INTO eventos (creado, tipo)
    SELECT timestamptz '2026-01-01 00:00+00' + n * interval '10 minutes',
           (array['login', 'compra', 'error'])[n % 3 + 1]
    FROM generate_series(0, 26000) AS n
""")
conn.execute("ANALYZE eventos")
reparto = filas("SELECT tableoid::regclass::text, count(*) FROM eventos GROUP BY 1 ORDER BY 1")
print(reparto[:3])  # => [('eventos_2026_01', 4464), ('eventos_2026_02', 4032), ('eventos_2026_03', 4464)]

try:
    conn.execute("INSERT INTO eventos (creado, tipo) VALUES ('2027-01-05', 'login')")
except psycopg.errors.CheckViolation as e:
    print(e.diag.message_primary)  # => no partition of relation "eventos" found for row
```

`tableoid` dice de qué tabla física viene cada fila. Si no hay partición, el `INSERT` falla: el límite es un `CHECK` implícito (la **restricción de partición**). Si el trabajo que crea las particiones del mes siguiente falla, el día 1 a medianoche **todas las escrituras empiezan a fallar**. En producción se crean con semanas de antelación y se vigila que existan (pg_partman lo automatiza; no está en las imágenes del libro).

Un `UPDATE` que cambia la clave mueve la fila: es un `DELETE` en una partición y un `INSERT` en otra. Funciona, pero nunca es *HOT* (capítulo 16), así que una clave que cambia a menudo es mala señal.

## Rango, lista y hash

- **Rango**: fechas o identificadores crecientes. La elección natural cuando los datos envejecen y se retiran por antigüedad.
- **Lista**: valores discretos, como el país o el *tenant*. Suele llevar una partición **por defecto** para lo que no encaja.
- **Hash**: reparte de forma uniforme cuando no hay orden natural y solo quieres trozos más pequeños.

```python
conn.execute("CREATE TABLE pedidos (id bigint, pais text NOT NULL, total numeric) PARTITION BY LIST (pais)")
conn.execute("CREATE TABLE pedidos_es PARTITION OF pedidos FOR VALUES IN ('ES')")
conn.execute("CREATE TABLE pedidos_latam PARTITION OF pedidos FOR VALUES IN ('MX', 'AR', 'CO')")
conn.execute("CREATE TABLE pedidos_resto PARTITION OF pedidos DEFAULT")
conn.execute("INSERT INTO pedidos VALUES (1, 'ES', 10), (2, 'MX', 5), (3, 'FR', 7), (4, 'AR', 1)")
print(filas("SELECT tableoid::regclass::text, count(*) FROM pedidos GROUP BY 1 ORDER BY 1"))  # => [('pedidos_es', 1), ('pedidos_latam', 2), ('pedidos_resto', 1)]

conn.execute("CREATE TABLE sesiones (usuario_id bigint, datos text) PARTITION BY HASH (usuario_id)")
for resto in range(4):
    conn.execute(f"CREATE TABLE sesiones_{resto} PARTITION OF sesiones "
                 f"FOR VALUES WITH (MODULUS 4, REMAINDER {resto})")
conn.execute("INSERT INTO sesiones SELECT n, 'x' FROM generate_series(1, 10000) AS n")
cuantas = [n for _, n in filas("SELECT tableoid::regclass, count(*) FROM sesiones GROUP BY 1")]
print(len(cuantas), sum(cuantas), min(cuantas) > 2300)  # => 4 10000 True
igual, menor = plan("SELECT * FROM sesiones WHERE usuario_id = 42"), plan("SELECT * FROM sesiones WHERE usuario_id < 42")
print(igual.count("Seq Scan"), menor.count("Seq Scan"))  # => 1 4
```

El hash reparte casi por igual, pero solo poda con igualdades (`usuario_id < 42` mira las cuatro: el hash no conserva el orden), y cambiar el número de particiones obliga a mover casi todas las filas.

## Poda de particiones en planificación

La gran ventaja al leer es la **poda** (*partition pruning*): el planificador compara las condiciones sobre la clave con los límites del catálogo y descarta las particiones que no pueden tener filas, sin abrir ni una página:

```python
marzo = plan("SELECT count(*) FROM eventos WHERE creado >= '2026-03-10' AND creado < '2026-03-20'")
print(marzo.count("Seq Scan"), "eventos_2026_03" in marzo)  # => 1 True
```

```text
Aggregate
  ->  Seq Scan on eventos_2026_03 eventos
        Filter: ((creado >= '2026-03-10 00:00:00+00'::timestamp with time zone) AND (creado < '2026-03-20 00:00:00+00'::timestamp with time zone))
```

Solo aparece marzo, sin `Append`. Pero la poda solo funciona si la condición está **escrita sobre la clave tal cual**. Envuélvela en una función o conviértela de tipo y el planificador ya no puede razonar sobre los rangos:

```python
por_mes = plan("SELECT count(*) FROM eventos WHERE date_trunc('month', creado) = '2026-03-01'")
por_dia = plan("SELECT count(*) FROM eventos WHERE creado::date = '2026-03-10'")
print(por_mes.count("Seq Scan"), por_dia.count("Seq Scan"))  # => 6 6
```

Es el mismo problema que con los índices (capítulo 7). Al revisar consultas de un ORM o de una IA, mira esto primero: `func.date(Evento.creado) == hoy` en SQLAlchemy o `creado__date=hoy` en Django generan justo esto. Reescríbelo como rango semiabierto: `creado >= hoy AND creado < mañana`.

## Poda en ejecución

A veces el valor no se conoce al planificar: funciones `STABLE` como `now()`, parámetros de un **plan genérico** (capítulo 10) o el lado interior de un *nested loop* (capítulo 12). Para eso existe la **poda en ejecución** (desde la 11): el plan incluye todas las particiones, y el ejecutor descarta las que sobran al **inicializar** el plan (cuando ya conoce `now()` y los parámetros) o **durante la ejecución**, cada vez que cambia el parámetro de un *nested loop*:

```python
reciente = plan("SELECT count(*) FROM eventos WHERE creado > now() - interval '30 days'")
print("Subplans Removed: 6" in reciente)  # => True

conn.execute("SET plan_cache_mode = force_generic_plan")
conn.execute("""PREPARE por_dia(timestamptz) AS
    SELECT count(*) FROM eventos WHERE creado >= $1 AND creado < $1 + interval '1 day'""")
generico = "\n".join(f[0] for f in conn.execute(
    "EXPLAIN (ANALYZE, COSTS OFF, TIMING OFF, SUMMARY OFF, BUFFERS OFF) EXECUTE por_dia('2026-04-10')"))
print("Subplans Removed: 5" in generico, generico.count("Seq Scan"))  # => True 1
conn.execute("DEALLOCATE por_dia")
conn.execute("RESET plan_cache_mode")
```

```text
Aggregate (actual rows=1.00 loops=1)
  ->  Append (actual rows=144.00 loops=1)
        Subplans Removed: 5
        ->  Seq Scan on eventos_2026_04 eventos_1 (actual rows=144.00 loops=1)
              Filter: ((creado >= $1) AND (creado < ($1 + '1 day'::interval)))
              Rows Removed by Filter: 4176
```

Sin datos de los últimos treinta días, la primera descarta las seis al inicializar; en la segunda, el plan genérico tiene seis y el ejecutor quita cinco. La poda durante la ejecución sale como nodos `(never executed)`.

Pero la poda en ejecución no ahorra planificar ni bloquear las particiones: según la documentación, planificar cuesta más cuantas más particiones **quedan tras la poda en planificación**.

## Bloqueos: cada partición cuenta

Una consulta toma un `AccessShareLock` sobre cada partición no podada al planificar **y sobre sus índices**. Añadimos la clave primaria (verás por qué es compuesta en la sección siguiente) y contamos:

```python
conn.execute("ALTER TABLE eventos ADD PRIMARY KEY (id, creado)")

def bloqueos(sql):
    conn.execute("BEGIN")
    conn.execute(sql)
    n = filas("SELECT count(*) FROM pg_locks WHERE pid = pg_backend_pid() "
              "AND locktype = 'relation' AND relation <> 'pg_locks'::regclass")[0][0]
    conn.execute("ROLLBACK")
    return n

print(bloqueos("SELECT count(*) FROM eventos WHERE tipo = 'error'"))  # => 14
print(bloqueos("SELECT count(*) FROM eventos WHERE creado >= '2026-03-10' AND creado < '2026-03-11'"))  # => 4
```

Sin filtrar por la clave: padre, su índice, seis particiones y seis índices. Con poda, cuatro. Con mil particiones de cinco índices, una consulta sin fecha toma seis mil bloqueos, que no caben en la vía rápida (*fast-path*) y pueden agotar la tabla compartida (`max_locks_per_transaction`, capítulo 18). **Todas** las consultas frecuentes deberían filtrar por la clave.

## Índices y restricciones

Un índice sobre el padre es un **índice particionado** (`relkind = 'I'`): una plantilla que PostgreSQL replica en cada partición, también en las futuras. Cada partición tiene su propio B-tree (capítulo 6), pequeño y con pocos niveles. De ahí la limitación más famosa: **no hay índices globales**. Un índice único solo garantiza unicidad dentro de su partición, así que las claves primarias y `UNIQUE` deben **incluir todas las columnas de la clave de partición**; así, dos filas con la misma clave caen por fuerza en la misma partición:

```python
conn.execute("CREATE TABLE prueba_pk (LIKE eventos) PARTITION BY RANGE (creado)")
try:
    conn.execute("ALTER TABLE prueba_pk ADD PRIMARY KEY (id)")
except psycopg.errors.FeatureNotSupported as e:
    print("must include all partitioning columns" in e.diag.message_primary)  # => True
conn.execute("DROP TABLE prueba_pk")

indices = filas("""SELECT c.relname, c.relkind::text FROM pg_index i
                   JOIN pg_class c ON c.oid = i.indexrelid
                   WHERE i.indrelid IN ('eventos'::regclass, 'eventos_2026_01'::regclass)
                   ORDER BY 1""")
print(indices)  # => [('eventos_2026_01_pkey', 'i'), ('eventos_pkey', 'I')]
```

En la 19, el mensaje empieza por `PRIMARY KEY constraint on partitioned table`; en la 18, por `unique constraint`. Por eso la clave de `eventos` es `(id, creado)`. El `id` sigue siendo único porque viene de una secuencia, pero ya no lo garantiza la base de datos, y el modelo del ORM tiene que declarar la clave compuesta. Las claves foráneas funcionan en los dos sentidos: desde la 12, otras tablas pueden referenciar una tabla particionada.

La segunda limitación: `CREATE INDEX CONCURRENTLY` (capítulo 23) no funciona sobre el padre, y un `CREATE INDEX` normal bloquearía las escrituras en todas las particiones. La receta sin parada: crear el índice **solo** en el padre (`ON ONLY`), que nace inválido; crear el de cada partición con `CONCURRENTLY`; y engancharlo con `ATTACH PARTITION`. Con el último, el del padre pasa a válido solo:

```python
conn.execute("""CREATE TABLE lineas (evento_id bigint, creado timestamptz,
                FOREIGN KEY (evento_id, creado) REFERENCES eventos)""")
try:
    conn.execute("CREATE INDEX CONCURRENTLY ON eventos (tipo)")
except psycopg.errors.FeatureNotSupported as e:
    print(e.diag.message_primary)  # => cannot create index on partitioned table "eventos" concurrently

conn.execute("CREATE INDEX eventos_tipo ON ONLY eventos (tipo)")
validez = "SELECT indisvalid FROM pg_index WHERE indexrelid = 'eventos_tipo'::regclass"
pasos = []
for (particion,) in filas("SELECT relid::text FROM pg_partition_tree('eventos') WHERE isleaf"):
    pasos.append(filas(validez)[0][0])
    conn.execute(f"CREATE INDEX CONCURRENTLY {particion}_tipo ON {particion} (tipo)")
    conn.execute(f"ALTER INDEX eventos_tipo ATTACH PARTITION {particion}_tipo")
pasos.append(filas(validez)[0][0])
print(pasos)  # => [False, False, False, False, False, False, True]
```

Ni Alembic ni Django lo generan: va a mano en la migración.

## Retirar datos antiguos: `DETACH` y `DROP`

Volvemos al problema del principio. Mira lo que deja un `DELETE` de todo enero:

```python
conn.execute("CREATE EXTENSION IF NOT EXISTS pgstattuple SCHEMA public")
conn.execute("DELETE FROM eventos WHERE creado < '2026-02-01'")
vivas, muertas, bytes_tabla = filas(
    "SELECT tuple_count, dead_tuple_count, table_len FROM public.pgstattuple('eventos_2026_01')")[0]
print(vivas, muertas, bytes_tabla > 200_000)  # => 0 4464 True
```

Cero filas vivas, 4.464 tuplas muertas, cada una con su `xmax` (capítulo 16) y su registro WAL, y el fichero del mismo tamaño esperando a VACUUM. Con particiones, retirar un mes es una operación de catálogo: `DETACH PARTITION` convierte la partición en una tabla independiente (que puedes archivar con `pg_dump`, capítulo 25) y `DROP TABLE` borra su fichero entero:

```python
conn.execute("BEGIN")
conn.execute("ALTER TABLE eventos DETACH PARTITION eventos_2026_01")
modos = filas("SELECT mode FROM pg_locks WHERE pid = pg_backend_pid() AND relation = 'eventos'::regclass")
conn.execute("COMMIT")
print(("AccessExclusiveLock",) in modos)  # => True
print(filas("SELECT relispartition FROM pg_class WHERE relname = 'eventos_2026_01'"))  # => [(False,)]
conn.execute("DROP TABLE eventos_2026_01")
```

`DETACH` toma un `AccessExclusiveLock` sobre el **padre**. Si una consulta larga tiene la tabla abierta, el `DETACH` espera y todo lo que llega detrás espera con él (capítulo 18): ponle `lock_timeout`. O usa `DETACH PARTITION … CONCURRENTLY` (desde la 14), que solo toma `ShareUpdateExclusiveLock` sobre el padre y espera a que terminen las transacciones que usan la partición. Usa varias transacciones internas, y eso trae dos restricciones:

```python
otra = psycopg.connect(DSN)  # sin autocommit: hay transacción abierta
try:
    otra.execute("ALTER TABLE c24.eventos DETACH PARTITION c24.eventos_2026_02 CONCURRENTLY")
except psycopg.errors.ActiveSqlTransaction as e:
    print(e.diag.message_primary)  # => ALTER TABLE ... DETACH CONCURRENTLY cannot run inside a transaction block
otra.close()

try:
    conn.execute("ALTER TABLE pedidos DETACH PARTITION pedidos_es CONCURRENTLY")
except psycopg.errors.ObjectNotInPrerequisiteState as e:
    print(e.diag.message_primary)  # => cannot detach partitions concurrently when a default partition exists

conn.execute("ALTER TABLE eventos DETACH PARTITION eventos_2026_02 CONCURRENTLY")
conn.execute("DROP TABLE eventos_2026_02")
print(filas("SELECT count(*) FROM pg_inherits WHERE inhparent = 'eventos'::regclass"))  # => [(4,)]
```

No admite transacción (en Alembic y Django tendrás que desactivarla para esa migración, como con `CREATE INDEX CONCURRENTLY`) ni partición por defecto. Si se interrumpe, la partición queda pendiente y se termina con `DETACH PARTITION … FINALIZE`.

## Añadir particiones sin bloquear a todos

`CREATE TABLE … PARTITION OF` toma un `AccessExclusiveLock` sobre el padre y, si hay partición por defecto, también sobre ella, porque tiene que recorrerla para comprobar que no contiene filas de la nueva:

```python
conn.execute("BEGIN")
conn.execute("CREATE TABLE pedidos_it PARTITION OF pedidos FOR VALUES IN ('IT')")
modos = filas("""SELECT relation::regclass::text, mode FROM pg_locks
                 WHERE pid = pg_backend_pid() AND locktype = 'relation'
                 AND relation::regclass::text IN ('pedidos', 'pedidos_resto') ORDER BY 1""")
conn.execute("ROLLBACK")
print(modos)  # => [('pedidos', 'AccessExclusiveLock'), ('pedidos_resto', 'AccessExclusiveLock')]

try:
    conn.execute("CREATE TABLE pedidos_fr PARTITION OF pedidos FOR VALUES IN ('FR')")
except psycopg.errors.CheckViolation as e:
    print(e.diag.message_primary)  # => updated partition constraint for default partition "pedidos_resto" would be violated by some row
```

El pedido francés vive en `pedidos_resto`, y la partición de Francia no se puede crear sin sacarlo. Con millones de filas en la partición por defecto, cada partición nueva es un recorrido completo con la tabla bloqueada: con rangos por fecha, mejor **no tenerla**.

La alternativa con menos bloqueo es preparar la tabla aparte y engancharla con `ATTACH PARTITION`, que (desde la 12) solo toma `ShareUpdateExclusiveLock` sobre el padre. Pero `ATTACH` tiene que verificar que todas las filas cumplen el rango, con otro recorrido completo. El truco es añadir antes un `CHECK` equivalente: PostgreSQL deduce que la verificación sobra, y lo dice con `DEBUG1`:

```python
mensajes = []
conn.add_notice_handler(lambda d: mensajes.append(d.message_primary))
conn.execute("CREATE TABLE eventos_2026_07 (LIKE eventos INCLUDING DEFAULTS INCLUDING CONSTRAINTS)")
conn.execute("""ALTER TABLE eventos_2026_07 ADD CONSTRAINT rango_julio
                CHECK (creado >= '2026-07-01' AND creado < '2026-08-01')""")
conn.execute("SET client_min_messages = debug1")
conn.execute("ALTER TABLE eventos ATTACH PARTITION eventos_2026_07 FOR VALUES FROM ('2026-07-01') TO ('2026-08-01')")
conn.execute("RESET client_min_messages")
print('partition constraint for table "eventos_2026_07" is implied by existing constraints' in mensajes)  # => True
conn.execute("ALTER TABLE eventos_2026_07 DROP CONSTRAINT rango_julio")
```

Después, el `CHECK` sobra. No usamos `INCLUDING ALL` porque copiaría la identidad, y PostgreSQL rechaza enganchar una tabla con identidad propia. Si la tabla no tiene los índices del padre, `ATTACH` los construye; si ya existen equivalentes (creados antes con `CONCURRENTLY`), los engancha y la operación es casi instantánea.

## Cuándo no compensa

El particionado no es un acelerador general: buscar por clave en cien millones de filas baja tres o cuatro niveles de B-tree (capítulo 6), y partir en cien tablas ahorra como mucho uno. Pregúntate antes:

- **¿Todas las consultas frecuentes filtran por la clave?** Si no, pagas sin podar.
- **¿Retiras datos por bloques?** Es el caso que más gana: `DROP TABLE` en lugar de `DELETE` y VACUUM.
- **¿El mantenimiento de una sola tabla se ha vuelto inmanejable?** VACUUM o `REPACK` (capítulo 19) por partición es más corto y se reparte en el tiempo.
- **¿Cuántas particiones saldrían?** Decenas o pocos cientos van bien; con miles, la documentación avisa de que crecen el tiempo de planificación y la memoria de cada proceso.

Si los datos llegan en orden de tiempo y se consultan por rangos de fecha, prueba antes un **BRIN** (capítulo 8): unos kilobytes y una «poda» por rangos de páginas sin tocar el esquema. No resuelve el borrado, así que en tablas de eventos lo habitual es combinar los dos: particiones mensuales con BRIN dentro.

Por último, PostgreSQL 19 sigue sin `SPLIT PARTITION` ni `MERGE PARTITIONS`: partir o fundir particiones se hace a mano, con `DETACH`, `INSERT … SELECT` y `ATTACH`.

```python
conn.execute(f"DROP SCHEMA {ESQUEMA} CASCADE")
conn.close()
```

## Resumen

- Una tabla particionada (`relkind = 'p'`) no tiene fichero: los datos viven en particiones, que son tablas normales con su almacenamiento, índices y autovacuum.
- Rango para datos que envejecen, lista para valores discretos, hash para repartir sin orden (y solo poda con igualdades).
- Si no hay partición para una fila, el `INSERT` falla: crea las particiones con antelación y vigílalo.
- La poda en planificación necesita condiciones sobre la clave tal cual; `creado::date` o `date_trunc` la impiden.
- La poda en ejecución (`now()`, planes genéricos, *nested loops*) no ahorra planificar ni bloquear.
- No hay índices globales: las claves únicas incluyen la clave de partición. Los índices sin parada se hacen con `ON ONLY`, `CONCURRENTLY` por partición y `ATTACH PARTITION`.
- Retirar datos es `DETACH` y `DROP`, no `DELETE`. `DETACH CONCURRENTLY` no admite transacción ni partición por defecto.
- `ATTACH` con un `CHECK` previo evita la verificación; la partición por defecto se recorre cada vez que añades una partición.
- Sin borrado por bloques ni filtro por la clave, prueba antes BRIN o mejores índices.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué PostgreSQL no permite <code>PRIMARY KEY (id)</code> en una tabla particionada por <code>creado</code>?</summary>

Porque no hay índices globales. Cada partición tiene su propio B-tree y solo comprueba unicidad dentro de ella. Con `id` a secas, dos filas con el mismo `id` y fechas de meses distintos caerían en particiones diferentes y ningún índice vería las dos.

Si la clave incluye `creado`, dos filas con la misma `(id, creado)` tienen la misma fecha, caen en la misma partición y el índice local basta. Para unicidad global de otra columna (un email), usa una tabla aparte sin particionar.
</details>

<details class="ej" markdown="1">
<summary>2. Esta condición sobre <code>eventos</code> lee todas las particiones. Reescríbela para que pode: <code>WHERE extract(year FROM creado) = 2026 AND extract(month FROM creado) = 3</code></summary>

`extract(...)` es una función sobre la clave y el planificador no puede relacionarla con los límites, como pasaba con `date_trunc`. La versión que poda es un rango semiabierto sobre la columna:

```sql
SELECT count(*) FROM eventos
WHERE creado >= '2026-03-01' AND creado < '2026-04-01';
```

`EXPLAIN` mostraría solo `eventos_2026_03`. Si la fecha viene de la aplicación, calcula en Python el principio del mes y el del siguiente y pásalos como parámetros.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: cada noche, un trabajo crea la partición del mes siguiente con <code>CREATE TABLE … PARTITION OF</code> y a esa hora la API se queda colgada unos segundos. Hay partición por defecto con 40 millones de filas. ¿Qué pasa y cómo lo arreglas?</summary>

`CREATE TABLE … PARTITION OF` toma `AccessExclusiveLock` sobre el padre y sobre la partición por defecto, y **recorre la partición por defecto entera** para comprobar que no tiene filas de la nueva. Con 40 millones de filas son segundos con la tabla bloqueada incluso para lecturas. Y si una consulta larga tenía la tabla abierta, el `CREATE` espera y bloquea a todos los que llegan detrás (capítulo 18).

Arreglos:

1. **Elimina la partición por defecto**: con particiones creadas con antelación no hace falta. Mueve sus filas a particiones propias.
2. **Usa `ATTACH PARTITION`**: tabla suelta, índices con `CONCURRENTLY`, un `CHECK` con el rango y enganche. El padre solo queda con `ShareUpdateExclusiveLock`.
3. **Pon `lock_timeout`** (por ejemplo, `'2s'`) y reintenta, para que nunca bloquee a la API más que eso.
</details>
