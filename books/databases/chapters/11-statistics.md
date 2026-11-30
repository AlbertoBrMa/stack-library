# Estadísticas y estimaciones

El coste de un plan (capítulo 10) es «páginas × precio + filas × precio», y el planificador casi nunca sabe cuántas filas va a encontrar: lo **estima**. Si cree que una condición deja pasar 1 fila y deja pasar 50.000, elegirá un *nested loop* donde hacía falta un *hash join*, o un índice donde convenía leer la tabla entera. La mayoría de los planes malos no vienen del modelo de costes, sino de una **estimación de filas equivocada**.

En este capítulo vas a ver qué guarda `ANALYZE` (valores más comunes, histogramas, número de distintos, correlación), cómo lo combina el planificador, por qué falla con columnas que dependen unas de otras y cómo se arregla con estadísticas extendidas. Con números que puedes recalcular a mano y comparar con `EXPLAIN`.

## La tabla del capítulo

30.000 envíos deterministas. `ciudad` toma 50 valores y `provincia` 10, pero cada ciudad está en una sola provincia; `cp` toma dos valores por ciudad. `estado` es 90 % `entregado`, 7 % `en_ruta`, 2 % `devuelto` y 1 % `perdido`. `peso` toma 1.000 valores con la misma frecuencia, `importe` es único y desordenado, y `nota` es NULL en una de cada cuatro filas.

```python
import os
import psycopg

DSN = os.environ.get("LIBRO_PG_DSN", "postgresql://postgres:libro@127.0.0.1:55433/libro")
conn = psycopg.connect(DSN, autocommit=True)
ESQUEMA = "c11"
conn.execute(f"DROP SCHEMA IF EXISTS {ESQUEMA} CASCADE")
conn.execute(f"CREATE SCHEMA {ESQUEMA}")
conn.execute(f"SET search_path = {ESQUEMA}")

def filas(sql, *params):
    return conn.execute(sql, params).fetchall()

def plan(sql, *params):
    return "\n".join(f[0] for f in conn.execute("EXPLAIN (COSTS OFF) " + sql, params))

def estimadas(sql):
    """Filas que el planificador estima para el nodo raíz."""
    return conn.execute("EXPLAIN (FORMAT JSON) " + sql).fetchone()[0][0]["Plan"]["Plan Rows"]

conn.execute("SET jit = off")
conn.execute("SET max_parallel_workers_per_gather = 0")  # planes más fáciles de leer
conn.execute("""CREATE TABLE envios (
    id int PRIMARY KEY, ciudad int NOT NULL, provincia int NOT NULL, cp int NOT NULL,
    estado text NOT NULL, peso int NOT NULL, importe int NOT NULL, nota text)""")
conn.execute("""INSERT INTO envios
    SELECT i, i % 50, (i % 50) / 5, (i % 50) * 2 + (i / 7) % 2,
           CASE WHEN i % 100 < 90 THEN 'entregado' WHEN i % 100 < 97 THEN 'en_ruta'
                WHEN i % 100 < 99 THEN 'devuelto' ELSE 'perdido' END,
           (i * 7919) % 1000, (i * 7919) % 30000,
           CASE WHEN i % 4 = 0 THEN NULL ELSE 'frágil' END
    FROM generate_series(1, 30000) i""")
conn.execute("CREATE INDEX ON envios (importe)")
conn.execute("SELECT pg_stat_force_next_flush()")  # publica ya los contadores de esta sesión
conn.execute("ANALYZE envios")
print(filas("SELECT count(*), count(DISTINCT importe) FROM envios"))  # => [(30000, 30000)]
```

Las 30.000 no son casualidad: por defecto, `ANALYZE` toma una muestra de 30.000 filas. Aquí la muestra es la tabla entera y las estimaciones son reproducibles. Con tablas más grandes, no.

## Qué guarda `ANALYZE`: `pg_statistic` y `pg_stats`

`ANALYZE` (a mano o desde autovacuum) guarda, por tabla, `reltuples` y `relpages` en `pg_class`, y por columna, una fila en `pg_statistic`. Ese catálogo usa un formato genérico de «ranuras» (`stakind1..5`, `stavalues1..5`…) y puede contener valores que no deberías ver, así que se consulta con la vista **`pg_stats`**, que solo enseña las tablas que puedes leer.

```python
def stats(columna):
    return filas("""SELECT null_frac, n_distinct, most_common_vals::text, most_common_freqs,
                           correlation
                    FROM pg_stats WHERE schemaname = %s AND tablename = 'envios' AND attname = %s""",
                 ESQUEMA, columna)[0]

nulos, distintos, mcv, frecuencias, correlacion = stats("estado")
print(distintos, mcv, frecuencias)  # => 4.0 {entregado,en_ruta,devuelto,perdido} [0.9, 0.07, 0.02, 0.01]
print(stats("nota")[0], stats("ciudad")[1], stats("id")[1])  # => 0.25 50.0 -1.0
```

| Columna | Qué guarda |
|---|---|
| `null_frac` | fracción de NULL (0,25 en `nota`) |
| `avg_width` | tamaño medio en bytes (el `width` de `EXPLAIN`) |
| `n_distinct` | número de valores distintos; si es **negativo**, es una fracción del total de filas: −1 es «todos distintos», y escala si la tabla crece |
| `most_common_vals` / `most_common_freqs` | la lista **MCV**: los valores más frecuentes y su frecuencia |
| `histogram_bounds` | límites de un histograma de **igual frecuencia** con el resto de valores (los que no están en la MCV) |
| `correlation` | entre −1 y 1, cuánto se parece el orden físico de las filas al orden de los valores |

Para arrays y `tsvector` hay además `most_common_elems`, y para rangos, histogramas propios.

## De la estadística a la selectividad

Cada condición se convierte en una **selectividad**, la fracción de filas que la cumplen; las filas estimadas son `reltuples × selectividad`. La calcula la función de estimación del operador (`oprrest` en `pg_operator`: `eqsel` para `=`, `scalarltsel` para `<`…), y se puede reproducir a mano.

**Igualdad con un valor de la MCV**: la selectividad es su frecuencia. `devuelto` aparece con frecuencia 0,02:

```python
print(estimadas("SELECT * FROM envios WHERE estado = 'devuelto'"))  # => 600
```

**Igualdad con un valor fuera de la MCV**: lo que queda (ni NULL ni MCV) se reparte a partes iguales entre los demás valores distintos. En `peso`, la MCV guarda 100 de los 1.000 valores:

```python
nulos, distintos, mcv, frecuencias, _ = stats("peso")
en_mcv = "500" in mcv.strip("{}").split(",")
a_mano = (1 - sum(frecuencias) - nulos) / (distintos - len(frecuencias)) * 30000
print(en_mcv, round(a_mano), estimadas("SELECT * FROM envios WHERE peso = 500"))  # => False 30 30
```

Un valor que no existe recibe la misma estimación que uno poco común.

**Rangos**: el histograma divide los valores en cubos con las mismas filas cada uno (100 por defecto); el planificador busca el cubo del valor e **interpola linealmente** dentro de él:

```python
import bisect

limites = filas("""SELECT histogram_bounds::text::int[] FROM pg_stats
                   WHERE schemaname = %s AND tablename = 'envios' AND attname = 'importe'""",
                ESQUEMA)[0][0]
valor = 7777
cubo = bisect.bisect_right(limites, valor) - 1
fraccion = (cubo + (valor - limites[cubo]) / (limites[cubo + 1] - limites[cubo])) / (len(limites) - 1)
print(len(limites), limites[:4])  # => 101 [0, 299, 599, 899]
print(abs(fraccion * 30000 - estimadas(f"SELECT * FROM envios WHERE importe < {valor}")) <= 2)  # => True
```

100 cubos de 300 filas. `7777` cae en el cubo 25 (de 7.499 a 7.799), al 93 % de su anchura: unas 7.778 filas. El plan dice 7.777 porque, con `<`, descuenta la parte del propio valor. Si hay MCV **y** histograma, se suman las frecuencias de la MCV que cumplen la condición y la parte del histograma, escalada por las filas que no están en la MCV (`selfuncs.c`, en `src/backend/utils/adt/`). **`IS NULL`** usa `null_frac`, y **`AND`** multiplica selectividades (enseguida verás el problema).

### Cuando no hay estadística: los valores por defecto

Si la condición está sobre una **expresión** (`lower(estado)`, `peso + 0`, `fecha::date`), `pg_stats` no tiene nada que decir y el planificador usa constantes fijas: `DEFAULT_EQ_SEL` (0,005) para la igualdad y `DEFAULT_INEQ_SEL` (1/3) para las desigualdades.

```python
print(estimadas("SELECT * FROM envios WHERE lower(estado) = 'entregado'"))  # => 150
print(estimadas("SELECT * FROM envios WHERE peso + 0 < 100"))  # => 10000
```

La realidad es 90 % y 10 %. Es lo que pasa con `WHERE lower(email) = ...` o `WHERE date(creado) = ...` en código de un ORM o de una IA: además de impedir el índice (capítulo 7), la estimación es una constante. Un **índice de expresión** hace que `ANALYZE` recoja estadísticas de la expresión; sin índice, desde la 14 hay **estadísticas de expresión**:

```python
conn.execute("CREATE STATISTICS envios_lower ON (lower(estado)) FROM envios")
conn.execute("ANALYZE envios")
print(estimadas("SELECT * FROM envios WHERE lower(estado) = 'entregado'"))  # => 27000
```

Se ven en `pg_stats_ext_exprs`.

## La correlación y el coste de un índice

`correlation` no cuenta filas: les pone precio. Un índice devuelve filas en el orden de la clave; si coincide con el físico (correlación cercana a ±1), las filas consecutivas comparten página. Si no (cercana a 0), cada fila puede ser un `random_page_cost`.

```python
print(round(stats("id")[4], 2), abs(stats("importe")[4]) < 0.05)  # => 1.0 True
print(plan("SELECT * FROM envios WHERE id < 6000").splitlines()[0])  # => Index Scan using envios_pkey on envios
print(plan("SELECT * FROM envios WHERE importe < 6000").splitlines()[0])  # => Bitmap Heap Scan on envios
```

Las dos devuelven 6.000 filas (el 20 %). Por `id`, el *index scan* es barato; por `importe`, el planificador prefiere un *bitmap scan* (capítulo 7), que lee cada página una vez. `cost_index` (en `costsize.c`) interpola entre el mejor y el peor caso según el cuadrado de la correlación. La correlación baja con los `UPDATE`, que mueven filas; `CLUSTER` (o `REPACK` en la 19, capítulo 19) reordena la tabla una vez.

## `ANALYZE` y el muestreo

`ANALYZE` **muestrea**: **300 × el objetivo de estadísticas** filas (con `default_statistics_target = 100`, 30.000), en dos etapas, primero páginas al azar y luego filas de esas páginas (`acquire_sample_rows`, en `src/backend/commands/analyze.c`). El mismo objetivo limita la MCV y el histograma a 100 entradas.

Una muestra estima bien los valores comunes, pero mal el **número de distintos** cuando hay muchos raros: la mayoría no salen en la muestra. Un millón de sesiones, la mitad de 50 usuarios muy activos y la otra mitad de unos 100.000 usuarios con pocas sesiones:

```python
conn.execute("CREATE TABLE sesiones (usuario int NOT NULL)")
conn.execute("""INSERT INTO sesiones
    SELECT CASE WHEN i % 2 = 0 THEN i % 100 ELSE 1000 + (i * 7) % 200000 END
    FROM generate_series(1, 1000000) i""")
reales = filas("SELECT count(DISTINCT usuario) FROM sesiones")[0][0]

def distintos_estimados(objetivo):
    conn.execute(f"ALTER TABLE sesiones ALTER COLUMN usuario SET STATISTICS {objetivo}")
    conn.execute("ANALYZE sesiones")
    return estimadas("SELECT usuario FROM sesiones GROUP BY usuario")

con_100, con_1000 = distintos_estimados(100), distintos_estimados(1000)
print(reales, con_100 < reales * 0.4, con_1000 > reales * 0.8)  # => 100050 True True
```

En mis ejecuciones, con el objetivo por defecto salen unos 25.000 distintos, la cuarta parte; con 1.000 (300.000 filas de muestra), unos 91.000. Ese error se nota en las agregaciones (capítulo 13) y en los joins por esa columna. Palancas: `SET STATISTICS n` (hasta 10.000) en las columnas que lo necesiten, no en `default_statistics_target` para todo, porque `ANALYZE` y la planificación se encarecen; o fijar `n_distinct` a mano (en negativo si debe escalar con la tabla), que usará el siguiente `ANALYZE`:

```python
conn.execute("ALTER TABLE sesiones ALTER COLUMN usuario SET (n_distinct = -0.1)")
conn.execute("ANALYZE sesiones")
print(estimadas("SELECT usuario FROM sesiones GROUP BY usuario"))  # => 100000
```

### Cuándo se ejecuta `ANALYZE`

Autovacuum analiza una tabla cuando las filas modificadas desde el último `ANALYZE` (`pg_stat_user_tables.n_mod_since_analyze`) superan `autovacuum_analyze_threshold + autovacuum_analyze_scale_factor × reltuples`: 50 + 10 %. Entre medias, el planificador escala `reltuples` con el tamaño actual del fichero, pero las distribuciones son las viejas. Una carga masiva, con autovacuum apagado para que no se adelante:

```python
conn.execute("CREATE TABLE envios_copia (LIKE envios) WITH (autovacuum_enabled = off)")
conn.execute("INSERT INTO envios_copia SELECT * FROM envios")
conn.execute("SELECT pg_stat_force_next_flush()")
conn.execute("ANALYZE envios_copia")
conn.execute("""INSERT INTO envios_copia
    SELECT id + 30000, ciudad, provincia, cp, 'perdido', peso, importe, nota FROM envios""")
conn.execute("SELECT pg_stat_force_next_flush()")  # los contadores se publican con retraso
pendientes = filas("SELECT n_mod_since_analyze FROM pg_stat_user_tables WHERE relid = 'envios_copia'::regclass")
antes = estimadas("SELECT * FROM envios_copia WHERE estado = 'perdido'")
conn.execute("ANALYZE envios_copia")
despues = estimadas("SELECT * FROM envios_copia WHERE estado = 'perdido'")
print(pendientes, antes < 1000, 29000 < despues < 31000)  # => [(30000,)] True True
```

El planificador sabe que hay el doble de filas (estima 600, el 1 % de 60.000), pero no que la mitad son `perdido` (30.300). En la práctica:

- **Tras una carga masiva, `ANALYZE`** en el mismo script. Autovacuum llegará, pero no sabes cuándo.
- Autovacuum no analiza **tablas temporales** ni la tabla padre de una **particionada** (capítulo 24): `ANALYZE` a mano.
- Desde la 18, `pg_upgrade` conserva las estadísticas (no las extendidas), y `pg_restore_relation_stats()` y `pg_restore_attribute_stats()` las cargan a mano; la 19 añade `pg_restore_extended_stats()`. Sirven también para reproducir el plan de producción en pruebas sin copiar datos.

## Columnas correlacionadas: el fallo de la independencia

Vuelve a `envios`. ¿Cuántos envíos hay de la ciudad 7 en la provincia 1? Como la ciudad 7 está en la provincia 1, la condición sobre la provincia no filtra nada: 600.

```python
print(filas("SELECT count(*) FROM envios WHERE ciudad = 7 AND provincia = 1"))  # => [(600,)]
print(estimadas("SELECT * FROM envios WHERE ciudad = 7 AND provincia = 1"))  # => 60
```

Ha multiplicado suponiendo **independencia**: 30.000 × 1/50 × 1/10 = 60. Con tres columnas (257 filas reales), se hunde a 1:

```python
print(estimadas("SELECT * FROM envios WHERE ciudad = 7 AND provincia = 1 AND cp = 14"))  # => 1
```

Los datos reales están llenos de dependencias: ciudad y país, modelo y marca, `tenant_id` y casi todo en una aplicación multiinquilino. Con estadísticas de una columna no se puede hacer otra cosa. (El estándar SQL no habla de estadísticas: son un detalle de cada motor.)

### Estadísticas extendidas

`CREATE STATISTICS` (10) recoge estadísticas sobre **varias columnas**: **`dependencies`** (dependencias funcionales con un grado de 0 a 1; corrige `AND` de igualdades), **`ndistinct`** (combinaciones distintas; corrige `GROUP BY a, b`) y **`mcv`** (12; combinaciones más frecuentes, incluidas las que no aparecen).

```python
conn.execute("CREATE STATISTICS envios_geo (dependencies, ndistinct, mcv) ON ciudad, provincia, cp FROM envios")
grupos_antes = estimadas("SELECT ciudad, provincia FROM envios GROUP BY ciudad, provincia")
conn.execute("ANALYZE envios")
print(estimadas("SELECT * FROM envios WHERE ciudad = 7 AND provincia = 1"))  # => 600
print(estimadas("SELECT * FROM envios WHERE ciudad = 7 AND provincia = 1 AND cp = 14"))  # => 257
print(grupos_antes, estimadas("SELECT ciudad, provincia FROM envios GROUP BY ciudad, provincia"))  # => 500 50
```

Los grupos pasan de 50 × 10 = 500 a 50. Y la combinación imposible:

```python
print(filas("SELECT count(*) FROM envios WHERE ciudad = 7 AND provincia = 2"))  # => [(0,)]
print(estimadas("SELECT * FROM envios WHERE ciudad = 7 AND provincia = 2"))  # => 1
```

Con solo `dependencies` saldrían 600: dice que la ciudad determina la provincia, pero no **cuál**. La `mcv` sabe que (7, 2) no aparece y estima el mínimo (1; nunca estima 0). Todo se ve en `pg_stats_ext`; en mis pruebas, la 19 muestra `n_distinct` como lista JSON (`[{"attributes": [2, 3], "ndistinct": 50}, ...]`) y la 18 como `{"2, 3": 50, ...}`.

Límites: solo valen para columnas de **la misma tabla** (no corrigen joins), `dependencies` solo ayuda con igualdades e `IN`, y encarecen `ANALYZE` y la planificación. Créalas para columnas que van juntas en tus `WHERE` y cuya estimación has visto fallar.

## Las consecuencias en el plan

Una estimación equivocada importa cuando cambia el plan. 100.000 tiendas cuyo país, moneda, idioma y zona van juntos (20 combinaciones) y un millón de ventas con índice por tienda:

```python
conn.execute("CREATE TABLE tiendas (id int PRIMARY KEY, pais text, moneda text, idioma text, zona int)")
conn.execute("""INSERT INTO tiendas SELECT i, 'p' || i % 20, 'm' || i % 20, 'i' || i % 20, i % 20
                FROM generate_series(1, 100000) i""")
conn.execute("CREATE TABLE ventas (tienda_id int NOT NULL, importe int NOT NULL)")
conn.execute("INSERT INTO ventas SELECT 1 + i % 100000, i % 97 FROM generate_series(1, 1000000) i")
conn.execute("CREATE INDEX ON ventas (tienda_id)")
conn.execute("VACUUM ANALYZE tiendas")
conn.execute("VACUUM ANALYZE ventas")

INFORME = """SELECT sum(v.importe) FROM tiendas t JOIN ventas v ON v.tienda_id = t.id
             WHERE t.pais = 'p3' AND t.moneda = 'm3' AND t.idioma = 'i3' AND t.zona = 3"""
sin_extendidas = plan(INFORME)
conn.execute("CREATE STATISTICS tiendas_geo ON pais, moneda, idioma, zona FROM tiendas")
conn.execute("ANALYZE tiendas")
con_extendidas = plan(INFORME)
print("Nested Loop" in sin_extendidas, "Hash Join" in con_extendidas)  # => True True
```

El plan sin estadísticas extendidas (PostgreSQL 19):

```text
Aggregate  (cost=2680.33..2680.34 rows=1 width=8) (actual time=35.592..35.594 rows=1.00 loops=1)
  ->  Nested Loop  (cost=4.50..2680.30 rows=10 width=4) (actual time=0.013..34.642 rows=50000.00 loops=1)
        ->  Seq Scan on tiendas t  (cost=0.00..2637.00 rows=1 width=4) (actual time=0.005..4.198 rows=5000.00 loops=1)
              Filter: ((pais = 'p3'::text) AND (moneda = 'm3'::text) AND (idioma = 'i3'::text) AND (zona = 3))
              Rows Removed by Filter: 95000
        ->  Bitmap Heap Scan on ventas v  (cost=4.50..43.20 rows=10 width=8) (actual time=0.002..0.005 rows=10.00 loops=5000)
              Recheck Cond: (t.id = tienda_id)
              Heap Blocks: exact=50000
              ->  Bitmap Index Scan on ventas_tienda_id_idx  (cost=0.00..4.50 rows=10 width=0) (actual time=0.001..0.001 rows=10.00 loops=5000)
                    Index Cond: (tienda_id = t.id)
```

Cree que hay 1 tienda (0,05⁴ × 100.000 ≈ 0,6) y hace 5.000 búsquedas por índice con 50.000 páginas sueltas de `ventas`. Con las estadísticas extendidas estima 4.937 y elige un *hash join* que lee `ventas` una vez en secuencia. Pero en mis pruebas **gana el plan equivocado** (35 ms frente a 54): todo está en `shared_buffers`, donde una página suelta cuesta lo mismo que una en orden. Con `ventas` en disco dolerían esas 50.000 lecturas aleatorias. Lección doble: los costes suponen un disco que quizá no tienes (capítulo 10), y una buena estimación no garantiza el plan más rápido, solo que se decide con datos ciertos.

Lo que de verdad hace daño es la **cadena**: un nodo estimado en 1 fila es el externo de un *nested loop*, cuyo resultado es el externo de otro, y cada error multiplica al siguiente. Ante una consulta lenta, busca el **primer nodo, desde las hojas, donde `rows` estimado y real se separan**: ahí está la causa (capítulo 14).

```python
conn.execute(f"DROP SCHEMA {ESQUEMA} CASCADE")
conn.close()
```

## Resumen

- Las estimaciones salen de `pg_class` (`reltuples`, `relpages`) y de `pg_stats`: `null_frac`, `n_distinct` (negativo = fracción), MCV, histograma y `correlation`.
- Igualdad: frecuencia de la MCV o el resto repartido entre los demás distintos. Rangos: interpolación en el histograma. `AND`: producto, suponiendo independencia.
- Sobre expresiones: 0,005 para `=` y 1/3 para desigualdades, salvo índice de expresión o `CREATE STATISTICS ON (expr)` (14).
- `correlation` decide entre *index scan* y *bitmap scan*.
- `ANALYZE` muestrea 300 × `default_statistics_target` filas y subestima `n_distinct` con muchos valores raros (`SET STATISTICS`, `SET (n_distinct = ...)`).
- Autovacuum analiza tras 50 + 10 % de cambios; tras cargas masivas, en tablas temporales y en padres particionados, `ANALYZE` a mano.
- `CREATE STATISTICS` (`dependencies`, `ndistinct`, `mcv`) corrige columnas dependientes de una misma tabla.
- La causa de un mal plan es el primer nodo, desde las hojas, donde estimado y real se separan.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En una tabla de 1.000.000 de usuarios, <code>pais</code> tiene en la MCV <code>ES</code> con 0,6 y <code>PT</code> con 0,1, la suma de la MCV es 0,95, <code>null_frac</code> es 0 y <code>n_distinct</code> es 40 (con 20 valores en la MCV). ¿Cuántas filas estimará para <code>pais = 'ES'</code>, para <code>pais = 'AD'</code> (que no está en la MCV) y para <code>pais = 'ES' AND activo</code> si <code>activo</code> es verdadero en el 50 % de las filas?</summary>

- `pais = 'ES'`: frecuencia de la MCV, 0,6 × 1.000.000 = 600.000.
- `pais = 'AD'`: lo que no está en la MCV (1 − 0,95 − 0 = 0,05) repartido entre los 40 − 20 = 20 valores restantes: 0,0025 × 1.000.000 = 2.500. Aunque Andorra tenga 30 usuarios.
- `pais = 'ES' AND activo`: el producto, 0,6 × 0,5 = 0,3, es decir, 300.000. Es correcto solo si estar activo no depende del país. Si los usuarios de España se dieron de alta hace años y casi ninguno está activo, la estimación puede estar muy lejos, y las estadísticas extendidas `mcv` sobre `(pais, activo)` lo corregirían. `dependencies` no, porque `pais` no determina `activo`.
</details>

<details class="ej" markdown="1">
<summary>2. Con un millón de filas en <code>pedidos(creado timestamptz)</code>, compara la estimación de <code>WHERE date(creado) = '2026-11-01'</code> con la de <code>WHERE creado >= '2026-11-01' AND creado < '2026-11-02'</code>. Explica la diferencia.</summary>

```py
conn.execute("CREATE TABLE pedidos (creado timestamptz NOT NULL)")
conn.execute("""INSERT INTO pedidos SELECT timestamptz '2026-01-01' + i * interval '30 seconds'
                FROM generate_series(0, 999999) i""")
conn.execute("ANALYZE pedidos")
print(estimadas("SELECT * FROM pedidos WHERE date(creado) = '2026-11-01'"))
print(estimadas("SELECT * FROM pedidos WHERE creado >= '2026-11-01' AND creado < '2026-11-02'"))
print(filas("SELECT count(*) FROM pedidos WHERE date(creado) = '2026-11-01'"))
```

```text
5000
2716
[(2880,)]
```

`date(creado)` es una expresión sin estadísticas: el 0,5 % de un millón, sea cual sea el día (también uno de 2030 sin datos). Además depende de la zona horaria de la sesión. El rango usa el histograma y se acerca a las 2.880 reales (la cifra exacta varía con la muestra), y puede usar un índice normal sobre `creado`. Si el ORM genera la primera forma (`__date` en Django, `func.date()` en SQLAlchemy), cámbiala por un rango.
</details>

<details class="ej" markdown="1">
<summary>3. En una aplicación multiinquilino, <code>tickets(tenant_id, estado, ...)</code>: el tenant 42 tiene el 40 % de la tabla y casi todos sus tickets cerrados; en el resto, la mitad están abiertos. <code>WHERE tenant_id = 42 AND estado = 'abierto'</code> elige un mal plan. ¿Qué estima el planificador y qué haces?</summary>

Multiplica: 0,4 (el tenant está en la MCV) × la frecuencia global de `'abierto'` (pongamos 0,3) = 12 % de la tabla, cuando la realidad es casi cero. Sobrestima y elige un escaneo secuencial o un *hash join* para unas pocas filas.

`dependencies` no sirve, porque `tenant_id` no determina `estado`. Sirve `CREATE STATISTICS tickets_tenant_estado (mcv) ON tenant_id, estado FROM tickets` y `ANALYZE`: la MCV de combinaciones incluirá (42, 'cerrado') y (42, 'abierto') con sus frecuencias reales, porque el tenant es enorme. Para inquilinos pequeños quizá haga falta `ALTER STATISTICS ... SET STATISTICS 1000`. Compruébalo con `EXPLAIN ANALYZE` antes y después. Un índice parcial `ON tickets (tenant_id) WHERE estado = 'abierto'` acelera además la ejecución.
</details>
