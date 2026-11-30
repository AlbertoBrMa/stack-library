# Otros índices

El B-tree responde a una pregunta: dónde está esta clave en un orden total. Sirve para `=`, `<`, `ORDER BY` y prefijos. Pero muchas consultas de una API no tienen esa forma: ¿qué productos tienen `"color": "rojo"` en su `jsonb`?, ¿qué nombres contienen «rodri»?, ¿qué reservas se solapan con esta franja?, ¿qué medidas caen en esta hora, en una tabla de mil millones de filas? Ninguna tiene un orden en el que «buscar y recorrer».

PostgreSQL resuelve cada una con un **método de acceso** distinto: hash, GIN, GiST, SP-GiST y BRIN. Vas a ver cómo está organizado cada uno, qué operadores entiende, cuánto ocupa y cuesta mantener, y cuándo elegirlo. Los planes son de PostgreSQL 19; la 18 se comporta igual salvo donde se indica.

## Métodos de acceso y clases de operadores

Un índice es un **método de acceso** (`pg_am`), que sabe organizar claves, más una **clase de operadores** (`pg_opclass`), que le dice para un tipo concreto qué operadores puede acelerar y cómo comparar o descomponer los valores. Un índice solo sirve para una condición si su operador está en la clase del índice: lo viste en el capítulo 7 con `text_pattern_ops`, y es la clave de este capítulo.

```python
import os
import re

import psycopg

DSN = os.environ.get("LIBRO_PG_DSN", "postgresql://postgres:libro@127.0.0.1:55433/libro")
conn = psycopg.connect(DSN, autocommit=True)
ESQUEMA = "c08"
conn.execute(f"DROP SCHEMA IF EXISTS {ESQUEMA} CASCADE")
conn.execute(f"CREATE SCHEMA {ESQUEMA}")
conn.execute(f"SET search_path = {ESQUEMA}, public")  # las extensiones viven en public
conn.execute("SET max_parallel_workers_per_gather = 0")

def filas(sql, *params):
    return conn.execute(sql, params).fetchall()

def plan(sql, *params):
    return "\n".join(f[0] for f in conn.execute("EXPLAIN (COSTS OFF) " + sql, params))

def analizar(sql, *params):
    opciones = "ANALYZE, COSTS OFF, TIMING OFF, BUFFERS OFF, SUMMARY OFF"
    return "\n".join(f[0] for f in conn.execute(f"EXPLAIN ({opciones}) " + sql, params))

def tam(indice):
    return filas("SELECT pg_relation_size(%s::regclass)", indice)[0][0]

print([f[0] for f in filas("SELECT amname FROM pg_am WHERE amtype = 'i' ORDER BY amname")])  # => ['brin', 'btree', 'gin', 'gist', 'hash', 'spgist']
```

Las clases por defecto cambian a veces entre versiones. En la 19, la clase GiST por defecto para `inet` y `cidr` pasa a ser `inet_ops`, la del núcleo, porque la de `btree_gist` podía perder filas:

```python
gist_inet = filas("""SELECT opcdefault FROM pg_opclass c JOIN pg_am a ON a.oid = c.opcmethod
                     WHERE a.amname = 'gist' AND c.opcname = 'inet_ops'""")[0][0]
print(gist_inet == (conn.info.server_version >= 190000))  # => True
```

## Hash: solo igualdad

Un índice hash guarda en cubos (*buckets*) el **código hash de 32 bits** de cada clave y el TID de la fila, no la clave. Para buscar, calcula el hash, va al cubo y comprueba las filas. De ahí salen sus límites: solo sirve para `=` (no conserva orden), no puede ser único ni multicolumna ni hacer *index-only scans*, y ocupa lo mismo sea cual sea el tamaño de la clave.

```python
conn.execute("CREATE TABLE enlaces (id int PRIMARY KEY, url text NOT NULL)")
conn.execute("""INSERT INTO enlaces
                SELECT g, 'https://ejemplo.com/articulos/' || md5(g::text) || '/' || md5((g * 7)::text)
                FROM generate_series(1, 100000) g""")
conn.execute("CREATE INDEX enlaces_hash ON enlaces USING hash (url)")
conn.execute("CREATE INDEX enlaces_btree ON enlaces (url)")
conn.execute("ANALYZE enlaces")
print(tam("enlaces_btree") > 1.8 * tam("enlaces_hash"))  # => True
conn.execute("DROP INDEX enlaces_btree")
url = filas("SELECT url FROM enlaces WHERE id = 42")[0][0]
print("Index Scan using enlaces_hash" in plan("SELECT * FROM enlaces WHERE url = %s", url))  # => True
print("Seq Scan" in plan("SELECT * FROM enlaces WHERE url > %s ORDER BY url LIMIT 1", url))  # => True
try:
    conn.execute("CREATE UNIQUE INDEX ON enlaces USING hash (url)")
except psycopg.errors.FeatureNotSupported as e:
    print(e)  # => access method "hash" does not support unique indexes
```

6 MB frente a 12 MB, con URL de unos cien caracteres. Desde la 10, los índices hash van al WAL y son seguros ante caídas y en réplicas; el viejo consejo de «no uses hash» viene de antes. Son razonables para buscar por igualdad sobre claves largas que no necesitas únicas.

## GIN: un índice invertido

¿Qué productos tienen la etiqueta `t42`? Un B-tree sobre `etiquetas` indexa el array entero como un valor: encuentra `{t42, t0}` exacto, pero no los arrays que **contienen** `t42`. GIN (*Generalized Inverted Index*) le da la vuelta, como el índice de un libro: descompone cada valor en **claves** (elementos de un array, claves y valores de un `jsonb`, palabras) y guarda, para cada clave, la lista de TID de las filas que la contienen. Por dentro es un B-tree de claves; la lista de cada una va en la hoja (*posting list*) o, si es larga, en un árbol aparte (*posting tree*), con los TID ordenados y comprimidos.

```python
conn.execute("""CREATE TABLE productos (
    id int PRIMARY KEY, datos jsonb NOT NULL, etiquetas text[] NOT NULL, descripcion text NOT NULL)""")
conn.execute("""
    INSERT INTO productos
    SELECT g,
           jsonb_build_object('color', (ARRAY['rojo', 'verde', 'azul', 'negro', 'blanco'])[1 + g % 5],
                              'talla', (ARRAY['S', 'M', 'L', 'XL'])[1 + g % 4],
                              'marca', 'marca' || (g % 301), 'stock', g % 50),
           ARRAY['t' || (g % 100), 't' || (g % 7)],
           (ARRAY['Camiseta de algodón', 'Pantalón vaquero', 'Zapatillas deportivas',
                  'Chaqueta impermeable', 'Gorra bordada'])[1 + g % 5] || ' para correr y pasear'
    FROM generate_series(1, 100000) g""")
conn.execute("CREATE INDEX productos_etiquetas ON productos USING gin (etiquetas)")
conn.execute("ANALYZE productos")
print("productos_etiquetas" in plan("SELECT * FROM productos WHERE etiquetas @> ARRAY['t42']"))  # => True
print(filas("SELECT count(*) FROM productos WHERE etiquetas @> ARRAY['t42']")[0][0])  # => 1000
```

Para `@> ARRAY['t42', 't3']`, GIN busca la lista de cada clave y las cruza. El resultado es un conjunto de TID sin orden, así que los planes con GIN son siempre `Bitmap Heap Scan`.

### jsonb: dos clases de operadores

La clase por defecto, `jsonb_ops`, guarda por separado cada clave y cada valor del documento, y entiende `@>` (contiene), `?` (existe la clave), `?|`, `?&` y *jsonpath* (`@?`, `@@`). `jsonb_path_ops` guarda un hash de cada **camino completo** hasta un valor (`marca → marca7`): más pequeño y selectivo, pero solo entiende `@>` y *jsonpath*.

```python
conn.execute("CREATE INDEX productos_datos ON productos USING gin (datos)")
conn.execute("CREATE INDEX productos_datos_path ON productos USING gin (datos jsonb_path_ops)")
conn.execute("ANALYZE productos")
print(tam("productos_datos") > tam("productos_datos_path"))  # => True
CONTIENE = """SELECT count(*) FROM productos WHERE datos @> '{"marca": "marca7", "talla": "L"}'"""
print("Bitmap Index Scan on productos_datos" in plan(CONTIENE), filas(CONTIENE)[0][0])  # => True 83
print(re.search(r"on productos_datos$", plan("SELECT * FROM productos WHERE datos ? 'descuento'"), re.M) is not None)  # => True
print(plan("SELECT * FROM productos WHERE datos ->> 'marca' = 'marca7'").startswith("Seq Scan"))  # => True
```

La última línea es el error más común con `jsonb`, también en código generado: `datos ->> 'marca' = 'marca7'` es una comparación de texto con `=`, y `=` no está en ninguna clase GIN. Escríbela como contención (`datos @> '{"marca": "marca7"}'`) o, si siempre filtras por la misma clave, crea un B-tree de expresión sobre `(datos ->> 'marca')` (capítulo 7), que además ordena. En SQLAlchemy, `Producto.datos.contains({...})` genera `@>`, y `Producto.datos["marca"].astext == "marca7"`, `->>`.

### Texto completo

La búsqueda de texto completo convierte un documento en un `tsvector`: lexemas normalizados por un diccionario, con sus posiciones. Un `tsquery` es la consulta y `@@` comprueba si casan. Con GIN, un lexema es una clave más:

```python
print(filas("SELECT to_tsvector('spanish', 'Zapatillas deportivas para correr')")[0][0])  # => 'corr':4 'deport':2 'zapatill':1
try:
    conn.execute("""ALTER TABLE productos ADD COLUMN busqueda tsvector
                    GENERATED ALWAYS AS (to_tsvector('spanish', descripcion))""")
    conn.execute("CREATE INDEX ON productos USING gin (busqueda)")
except psycopg.errors.FeatureNotSupported as e:
    print(e)  # => indexes on virtual generated columns are not supported
```

Desde la 18, las columnas generadas son **virtuales por defecto** (se calculan al leer) y no se pueden indexar. Para el `tsvector` necesitas `STORED`, o un índice de expresión y repetir la expresión en las consultas:

```python
conn.execute("ALTER TABLE productos DROP COLUMN busqueda")
conn.execute("""ALTER TABLE productos ADD COLUMN busqueda tsvector
                GENERATED ALWAYS AS (to_tsvector('spanish', descripcion)) STORED""")
conn.execute("CREATE INDEX productos_busqueda ON productos USING gin (busqueda)")
conn.execute("ANALYZE productos")
BUSCA = "SELECT count(*) FROM productos WHERE busqueda @@ websearch_to_tsquery('spanish', %s)"
print("productos_busqueda" in plan(BUSCA, "chaquetas impermeables"), filas(BUSCA, "chaquetas impermeables")[0][0])  # => True 20000
```

`websearch_to_tsquery` entiende la sintaxis de un buscador (comillas, `or`, `-palabra`) y no falla con lo que escriba el usuario: es la que debe recibir el texto de un formulario.

### El precio de GIN

Una fila con 20 etiquetas añade 20 entradas: insertar en GIN es caro. Para amortiguarlo, GIN tiene por defecto `fastupdate`: las entradas nuevas van a una **lista pendiente** sin ordenar que se vuelca al árbol cuando supera `gin_pending_list_limit` (4 MB por defecto) o en el siguiente VACUUM, y que las búsquedas recorren también. En producción se nota así: casi todas las inserciones son rápidas y, de vez en cuando, una tarda mucho porque le toca vaciar la lista. Si importa la latencia de cada escritura, `WITH (fastupdate = off)`. La 18 añadió la construcción de GIN en paralelo.

## Trigramas: LIKE '%texto%' con pg_trgm

El buscador del panel de administración hace `nombre ILIKE '%rodri%'`, que ningún B-tree resuelve (capítulo 7). La extensión `pg_trgm`, incluida con PostgreSQL, descompone el texto en **trigramas** (grupos de tres caracteres, con dos espacios delante y uno detrás de cada palabra) y añade clases de operadores para indexarlos:

```python
conn.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm SCHEMA public")
print(filas("SELECT show_trgm('gato')")[0][0])  # => ['  g', ' ga', 'ato', 'gat', 'to ']
conn.execute("CREATE TABLE clientes (id int PRIMARY KEY, nombre text NOT NULL)")
conn.execute("""INSERT INTO clientes
    SELECT g, (ARRAY['María', 'José', 'Lucía', 'Antonio', 'Carmen', 'Javier', 'Elena', 'Manuel'])[1 + g % 8] || ' ' ||
              (ARRAY['García', 'Fernández', 'González', 'Rodríguez', 'López', 'Martínez', 'Sánchez', 'Pérez'])[1 + (g / 8) % 8]
              || ' ' || md5(g::text)
    FROM generate_series(1, 100000) g""")
conn.execute("CREATE INDEX clientes_trgm ON clientes USING gin (nombre gin_trgm_ops)")
conn.execute("ANALYZE clientes")
salida = analizar("SELECT * FROM clientes WHERE nombre ILIKE %s", "%a1b2%")
print("clientes_trgm" in salida, "Rows Removed by Index Recheck" in salida)  # => True True
print(plan("SELECT * FROM clientes WHERE nombre ILIKE %s", "%ab%").startswith("Seq Scan"))  # => True
```

Para `'%a1b2%'`, el índice cruza las filas que contienen `a1b` y `1b2`. Tenerlos no garantiza que estén seguidos, así que el índice es **con pérdida** y el *recheck* descarta los falsos positivos. Con menos de tres caracteres no hay trigramas que buscar. `pg_trgm` también mide **parecido**, útil para erratas: `similarity()` es la proporción de trigramas compartidos y `%` es cierto si supera `pg_trgm.similarity_threshold` (0,3):

```python
print(filas("SELECT round(similarity('Rodríguez', 'Rodrigez')::numeric, 2), 'Rodríguez' %% 'Rodrigez'")[0])  # => (Decimal('0.36'), True)
```

El `%%` es por psycopg: con parámetros, un `%` literal se escribe doble. Para ordenar por parecido (`<->`) hace falta la variante GiST, `gist_trgm_ops`. Y son índices grandes, varias entradas por palabra: no los pongas en todas las columnas de texto.

## GiST: un árbol de regiones

¿Qué reservas **se solapan** con esta franja? Los rangos no tienen un orden útil para eso: una reserva larga que empezó ayer se solapa con hoy aunque «vaya antes». GiST (*Generalized Search Tree*) es un árbol equilibrado en el que cada entrada interna guarda un **predicado que cubre** a las de debajo: para rangos, el rango que los abarca; para geometría, el rectángulo que los contiene (como un R-tree). Para buscar, baja por todas las ramas cuyo predicado **podría** casar; como pueden solaparse, a veces por varias.

Su caso estrella es la **restricción de exclusión**: «no puede haber dos filas con la misma sala y periodos que se solapen». `UNIQUE` no puede expresarlo; `EXCLUDE` busca con el índice GiST, en cada inserción, si hay una fila en conflicto. Para el `=` sobre un entero dentro de GiST hace falta la extensión `btree_gist`:

```python
conn.execute("CREATE EXTENSION IF NOT EXISTS btree_gist SCHEMA public")
conn.execute("""CREATE TABLE reservas (
    id int GENERATED ALWAYS AS IDENTITY, sala int NOT NULL, periodo tstzrange NOT NULL,
    EXCLUDE USING gist (sala WITH =, periodo WITH &&))""")
conn.execute("""INSERT INTO reservas (sala, periodo) VALUES
    (1, '[2026-12-01 10:00+00, 2026-12-01 11:00+00)'),
    (1, '[2026-12-01 11:00+00, 2026-12-01 12:00+00)'),
    (2, '[2026-12-01 10:30+00, 2026-12-01 11:30+00)')""")
try:
    conn.execute("INSERT INTO reservas (sala, periodo) VALUES (1, '[2026-12-01 10:30+00, 2026-12-01 10:45+00)')")
except psycopg.errors.ExclusionViolation as e:
    print(e.sqlstate, e.diag.constraint_name)  # => 23P01 reservas_sala_periodo_excl
SOLAPA = "SELECT * FROM reservas WHERE periodo && tstzrange('2026-12-01 10:00+00', '2026-12-01 12:00+00')"
print("reservas_sala_periodo_excl" in plan(SOLAPA))  # => True
```

`[10:00, 11:00)` y `[11:00, 12:00)` no se solapan porque el cierre es abierto: así se modelan franjas consecutivas. La cuarta reserva falla **en la base de datos**, sin condición de carrera, a diferencia de comprobarlo antes con un `SELECT` (ejercicio 3). Y el índice de la restricción sirve también para las consultas de solapamiento.

La 18 añadió la forma estándar para claves temporales: `PRIMARY KEY` o `UNIQUE` con `WITHOUT OVERLAPS` en la última columna, que por dentro es una restricción de exclusión con GiST:

```python
conn.execute("""CREATE TABLE tarifas (producto int, vigencia daterange, precio numeric,
                PRIMARY KEY (producto, vigencia WITHOUT OVERLAPS))""")
conn.execute("INSERT INTO tarifas VALUES (1, '[2026-01-01,2026-07-01)', 10), (1, '[2026-07-01,)', 12)")
try:
    conn.execute("INSERT INTO tarifas VALUES (1, '[2026-06-01,2026-08-01)', 11)")
except psycopg.errors.ExclusionViolation as e:
    print(e.diag.constraint_name)  # => tarifas_pkey
```

GiST también devuelve filas **ordenadas por distancia** sin calcularla para todas, bajando primero por las ramas más cercanas: `ORDER BY ubicacion <-> point(500, 500) LIMIT 3` sobre un GiST de puntos sale como un *index scan* con `Order By` y sin `Sort`. PostGIS monta sus índices geográficos sobre GiST. Su primo **SP-GiST** divide el espacio en regiones **sin solape** (árboles cuaternarios, de prefijos) y va bien con puntos muy desiguales o direcciones IP.

## BRIN: resumir en lugar de indexar

Una tabla de medidas recibe filas en orden de llegada, que es el del tiempo, y las consultas piden una hora o un día. Un B-tree sobre `instante` funciona, pero con mil millones de filas ocupa decenas de gigas y se mantiene en cada inserción. BRIN (*Block Range INdex*) es mucho más modesto: por cada **rango de bloques** consecutivos del *heap* (128 páginas por defecto, `pages_per_range`) guarda un **resumen**, con la clase `minmax` el mínimo y el máximo. Para buscar, descarta los rangos cuyo resumen no casa y lee enteros los demás.

```python
conn.execute("CREATE TABLE medidas (instante timestamptz NOT NULL, sensor int NOT NULL, valor float8 NOT NULL)")
conn.execute("""INSERT INTO medidas
    SELECT timestamptz '2026-01-01 00:00+00' + g * interval '10 seconds', g % 200, (g % 1000) / 10.0
    FROM generate_series(1, 1000000) g""")
conn.execute("CREATE INDEX medidas_brin ON medidas USING brin (instante)")
conn.execute("CREATE INDEX medidas_btree ON medidas (instante)")
conn.execute("VACUUM ANALYZE medidas")
print(tam("medidas_btree") > 500 * tam("medidas_brin"))  # => True
conn.execute("DROP INDEX medidas_btree")
UNA_HORA = "SELECT avg(valor) FROM medidas WHERE instante >= '2026-02-01' AND instante < '2026-02-01 01:00'"
salida = analizar(UNA_HORA)
print("medidas_brin" in salida, "Heap Blocks: lossy=128" in salida)  # => True True
conn.execute("CREATE EXTENSION IF NOT EXISTS pageinspect SCHEMA public")
for _, bloque, valor in filas("""SELECT itemoffset, blknum, value
                                 FROM brin_page_items(get_raw_page('medidas_brin', 2), 'medidas_brin')
                                 ORDER BY blknum LIMIT 2"""):
    print(bloque, valor)
```

```text
0 {2026-01-01 00:00:10+00 .. 2026-01-03 07:49:20+00}
128 {2026-01-03 07:49:30+00 .. 2026-01-05 15:38:40+00}
```

24 KB frente a 21 MB del B-tree. Cada rango cubre algo más de dos días; la hora pedida cae en uno, así que el plan lee 128 páginas (`Heap Blocks: lossy=128`: BRIN no sabe de filas, solo de rangos) y el *recheck* descarta casi 20.000 filas para quedarse con 360. Peor que un B-tree para una hora, pero mucho mejor que leer las 6.370 páginas de la tabla, y para un día o un mes la diferencia casi desaparece.

Todo depende de la **correlación** física. Un BRIN sobre `valor`, que cicla de 0 a 99,9 en cada página, tiene en todos los rangos el mismo mínimo y máximo, y no descarta nada:

```python
conn.execute("CREATE INDEX medidas_brin_valor ON medidas USING brin (valor)")
with conn.transaction():
    conn.execute("SET LOCAL enable_seqscan = off")
    salida = analizar("SELECT count(*) FROM medidas WHERE valor = 42.5")
paginas = filas("SELECT relpages FROM pg_class WHERE oid = 'medidas'::regclass")[0][0]
print(f"lossy={paginas}" in salida)  # => True
```

Lo mismo le pasa poco a poco a un BRIN bueno si la tabla se desordena (filas que acaban en huecos de páginas viejas, cargas atrasadas). Dos detalles más: las páginas nuevas al final de la tabla **no están resumidas** hasta el siguiente VACUUM, `brin_summarize_new_values()` o `autosummarize = on`, y mientras se leen siempre (más lectura, nunca resultados incorrectos); y desde la 14, `minmax_multi_ops` guarda varios intervalos por rango para datos casi ordenados con valores fuera de sitio. BRIN es la alternativa barata al particionado para series temporales (capítulo 24).

## Vectores: pgvector

Las aplicaciones con IA guardan *embeddings*, vectores de cientos de dimensiones, y buscan los más parecidos a uno dado. La búsqueda exacta calcula la distancia con todas las filas. La extensión **pgvector**, que no viene con PostgreSQL ni está en las imágenes de este libro, añade el tipo `vector`, operadores de distancia y dos índices **aproximados**:

```py
# Requiere la extensión pgvector instalada en el servidor
conn.execute("CREATE EXTENSION vector")
conn.execute("CREATE TABLE fragmentos (id bigint PRIMARY KEY, texto text, embedding vector(1536))")
conn.execute("CREATE INDEX ON fragmentos USING hnsw (embedding vector_cosine_ops)")
conn.execute("SET hnsw.ef_search = 100")   # más candidatos: mejores resultados, más lento
cercanos = conn.execute(
    "SELECT id, texto FROM fragmentos ORDER BY embedding <=> %s LIMIT 5", (embedding_pregunta,)
).fetchall()
```

**HNSW** une cada vector con sus vecinos en un grafo de varios niveles y busca saltando hacia el más cercano: buenos resultados, construcción lenta y mucha memoria. **IVFFlat** agrupa los vectores alrededor de centroides calculados con los datos existentes y solo mira los grupos más cercanos: construcción rápida, peor si los datos cambian mucho. «Aproximado» significa que puede no devolver el verdadero top 5, y que un `WHERE` adicional se aplica **después** del índice: con un filtro selectivo puedes recibir menos filas de las pedidas. Las versiones recientes añadieron escaneos iterativos para mitigarlo; compruébalo en la documentación de la tuya.

## Cuándo usar cada uno

| Método | Pregunta que responde | Ejemplos | Coste y límites |
|---|---|---|---|
| B-tree | Igualdad, rangos, orden, prefijo | ids, fechas, `ORDER BY … LIMIT` | El de siempre; el único `UNIQUE` |
| Hash | Solo igualdad | URL, tokens largos | Pequeño con claves largas; sin orden |
| GIN | ¿Qué filas **contienen** esta clave? | `jsonb @>`, arrays, texto, trigramas | Búsqueda rápida, escritura cara |
| GiST | Solapamiento, inclusión, cercanía | rangos, `EXCLUDE`, geometría | Con pérdida; varias ramas |
| SP-GiST | Lo mismo, con regiones sin solape | puntos, IP, prefijos | Datos que se reparten en regiones |
| BRIN | ¿En qué zona de la tabla está? | series temporales, logs | Diminuto; exige correlación física |

Antes de crear uno, comprueba que el **operador** que escribe tu código (o tu ORM) está en la clase de operadores del índice. Es la causa de casi todos los «he creado un GIN y no se usa».

## Resumen

- Un índice es un método de acceso más una clase de operadores; solo acelera los operadores de su clase.
- **Hash**: códigos de 32 bits, solo `=`, sin unicidad; pequeño con claves largas y seguro ante caídas desde la 10.
- **GIN**: índice invertido (clave → TID) para arrays, `jsonb`, texto completo y trigramas. `->> … =` no lo usa. Escribir es caro; `fastupdate` lo amortigua.
- Las columnas generadas virtuales (por defecto desde la 18) no se indexan: usa `STORED` o un índice de expresión.
- **pg_trgm** resuelve `LIKE '%…%'` y erratas, con al menos tres caracteres.
- **GiST**: predicados que cubren a sus hijos; solapamiento, `EXCLUDE` con `btree_gist`, `WITHOUT OVERLAPS` (18) y vecino más cercano.
- **BRIN**: mínimo y máximo por rango de bloques; diminuto si el orden físico sigue a la columna, inútil si no.
- **pgvector** (externo) añade índices aproximados HNSW e IVFFlat.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué un índice GIN sobre un <code>tsvector</code> produce siempre un <code>Bitmap Heap Scan</code> y nunca un <i>index scan</i> normal ni un <i>index-only scan</i>?</summary>

GIN guarda, para cada lexema, la lista de TID que lo contienen. `'gato' & 'negro'` busca dos listas y las **cruza**: el resultado es un conjunto de TID sin un orden útil, justo lo que representa un mapa de bits. No hay, como en un B-tree, un orden de filas que recorrer.

Tampoco hay *index-only scan* porque el índice no guarda el valor original, solo sus claves: del índice de un libro no reconstruyes el libro. Y algunas búsquedas son con pérdida (trigramas, frases con posiciones), así que el *recheck* necesita la fila real.
</details>

<details class="ej" markdown="1">
<summary>2. Una tabla de <code>logs</code> recibe 50 millones de filas al día con <code>creado_en</code> creciente, y se consulta por intervalos de horas. Compara un B-tree y un BRIN en tamaño y páginas leídas con una tabla más pequeña.</summary>

`Buffers` cuenta las páginas que toca cada plan. Un `DROP INDEX` dentro de una transacción que se deshace con `psycopg.Rollback` deja disponible solo el otro índice:

```python
conn.execute("CREATE TABLE logs (creado_en timestamptz NOT NULL, nivel int NOT NULL, mensaje text NOT NULL)")
conn.execute("""INSERT INTO logs SELECT timestamptz '2026-11-01 00:00+00' + g * interval '1 second', g % 5, 'evento ' || g
                FROM generate_series(1, 300000) g""")
conn.execute("CREATE INDEX logs_brin ON logs USING brin (creado_en)")
conn.execute("CREATE INDEX logs_btree ON logs (creado_en)")
conn.execute("VACUUM ANALYZE logs")
DOS_HORAS = "SELECT count(*) FROM logs WHERE creado_en >= '2026-11-02 08:00+00' AND creado_en < '2026-11-02 10:00+00'"

def paginas_leidas(indice_a_quitar):
    with conn.transaction():
        conn.execute(f"DROP INDEX {indice_a_quitar}")
        texto = "\n".join(f[0] for f in conn.execute("EXPLAIN (ANALYZE, BUFFERS, COSTS OFF, TIMING OFF) " + DOS_HORAS))
        raise psycopg.Rollback()  # deshace el DROP INDEX
    primera = next(linea for linea in texto.splitlines() if "Buffers:" in linea)
    return sum(int(n) for n in re.findall(r"(?:hit|read)=(\d+)", primera))

con_brin, con_btree = paginas_leidas("logs_btree"), paginas_leidas("logs_brin")
print(tam("logs_btree") > 100 * tam("logs_brin"))  # => True
print(con_btree < con_brin < 10 * con_btree)  # => True
```

En mis pruebas, el B-tree (con un *index-only scan*) tocó 24 páginas para las 7.200 filas; el BRIN, 133: un rango de 128 páginas y el propio índice. El BRIN lee unas cinco veces más con un índice casi 300 veces más pequeño, que apenas cuesta mantener en 50 millones de `INSERT` diarios. Para minutos y pocas filas gana el B-tree; para horas y días, BRIN. Si alguien carga logs atrasados, los rangos se ensanchan: vigila la correlación en `pg_stats`.
</details>

<details class="ej" markdown="1">
<summary>3. Un endpoint de FastAPI comprueba con un <code>SELECT</code> que la sala está libre y luego inserta la reserva. En producción aparecen reservas solapadas. ¿Por qué, cómo lo arreglas en la base de datos y qué devuelves al cliente?</summary>

Es una carrera de «comprobar y actuar»: dos peticiones simultáneas ven la sala libre (ninguna ve la fila sin confirmar de la otra, capítulo 16) y las dos insertan. Ni `REPEATABLE READ` lo evita, porque cada una inserta una fila distinta (capítulo 17). Una restricción de exclusión comprueba el solape con GiST **al insertar**, y la segunda inserción espera a que la primera confirme o aborte:

```sql
CREATE EXTENSION IF NOT EXISTS btree_gist;
ALTER TABLE reservas ADD CONSTRAINT reservas_sin_solape
    EXCLUDE USING gist (sala_id WITH =, periodo WITH &&);
```

La perdedora recibe SQLSTATE `23P01`: `psycopg.errors.ExclusionViolation`, o en SQLAlchemy un `IntegrityError` con esa excepción en `.orig`. Tradúcela a `409 Conflict` comprobando `e.diag.constraint_name`, para no confundirla con otras violaciones. El `SELECT` previo puede quedarse para dar un buen mensaje en el caso normal, pero la garantía es la restricción. En una tabla con datos, la restricción no se crea si ya hay solapes: búscalos antes con un *self-join* con `&&`.
</details>

```python
conn.execute(f"DROP SCHEMA {ESQUEMA} CASCADE")
conn.close()
```
