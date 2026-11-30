# El B-tree por dentro

Cada `primary_key=True` de SQLAlchemy y cada `ForeignKey` de Django acaban en un índice, y casi siempre es un B-tree: el tipo por defecto de `CREATE INDEX` y el que respalda cada `PRIMARY KEY` y cada `UNIQUE`. Es lo que convierte «buscar el pedido 123456 entre 300.000» en leer cuatro páginas, y lo que explica por qué una clave UUID v4 engorda el índice o por qué importa el orden de las columnas de un índice compuesto.

Vas a abrir un B-tree real con `pageinspect`, seguir en Python el camino de una búsqueda desde la raíz hasta la tupla, ver cómo se divide una página, medir la deduplicación y compararlo con el índice clusterizado de InnoDB. Cuándo usa el planificador el índice es el capítulo 7.

## El problema: buscar sin leerlo todo

Una tabla es un *heap* sin orden (capítulo 2): buscar `id = 123456` sin índice es leer todas las páginas. Un array ordenado permitiría una búsqueda binaria (18 comparaciones para 300.000 filas), pero insertar en medio obligaría a mover la mitad.

El B-tree (Bayer y McCreight, 1970) piensa en **páginas**, porque lo caro es leer una página, no comparar dentro de ella:

- Cada nodo es una página de 8 KB con cientos de claves ordenadas; un nodo interno con 400 claves tiene 400 hijos (el **factor de ramificación**). Tres niveles dan 400³ = 64 millones de entradas: la altura **casi nunca pasa de 4 o 5**.
- Insertar solo reorganiza una página. Si está llena, se **divide** y se añade una entrada al padre; si se divide la raíz, el árbol gana un nivel por arriba, y todas las hojas siguen a la misma profundidad.

PostgreSQL implementa la variante B+tree de Lehman y Yao (1981), en `src/backend/access/nbtree/`: las tuplas que apuntan al *heap* están solo en las **hojas**, los nodos internos solo guían la búsqueda, y cada página tiene un enlace a su hermana derecha y una **clave alta** que permiten buscar y dividir páginas a la vez sin bloquear el árbol entero.

## La estructura: metapágina, raíz, internas y hojas

Empieza el capítulo con su esquema, las extensiones que vas a usar y una tabla de pedidos:

```python
import os

import psycopg

DSN = os.environ.get("LIBRO_PG_DSN", "postgresql://postgres:libro@127.0.0.1:55433/libro")
conn = psycopg.connect(DSN, autocommit=True)
ESQUEMA = "c06"
conn.execute(f"DROP SCHEMA IF EXISTS {ESQUEMA} CASCADE")
conn.execute(f"CREATE SCHEMA {ESQUEMA}")
for extension in ("pageinspect", "pgstattuple", "amcheck"):
    conn.execute(f"CREATE EXTENSION IF NOT EXISTS {extension} SCHEMA public")
conn.execute(f"SET search_path = {ESQUEMA}, public")

def filas(sql, *params):
    return conn.execute(sql, params).fetchall()

def plan(sql, *params):
    return "\n".join(f[0] for f in conn.execute("EXPLAIN (COSTS OFF) " + sql, params))

conn.execute("CREATE TABLE pedidos (id int PRIMARY KEY, cliente_id int NOT NULL, estado text NOT NULL)")
conn.execute("""
    INSERT INTO pedidos
    SELECT g, g % 1000, (ARRAY['pendiente', 'pagado', 'enviado', 'entregado'])[g % 4 + 1]
    FROM generate_series(1, 300000) g
""")
conn.execute("VACUUM ANALYZE pedidos")

raiz, nivel = filas("SELECT root, level FROM bt_metap('pedidos_pkey')")[0]
print(nivel)  # => 2
print(filas("SELECT type, count(*) FROM bt_multi_page_stats('pedidos_pkey', 1, -1) GROUP BY type ORDER BY type"))  # => [('i', 3), ('l', 820), ('r', 1)]
```

Un índice B-tree es un fichero de páginas de 8 KB, como una tabla, con un papel para cada una:

- **La página 0 es la metapágina**: `bt_metap` dice dónde está la raíz y a qué nivel (las hojas son el 0). La raíz cambia de sitio cada vez que el árbol gana un nivel.
- **La raíz** (`r`) en el nivel 2, **tres internas** (`i`) en el 1 y **820 hojas** (`l`) con las 300.000 entradas.

`bt_page_stats` da las estadísticas de una página, y `bt_multi_page_stats` (desde la 16), de un rango. Dentro de la raíz, con `bt_page_items`:

```python
for item in filas("SELECT itemoffset, ctid, data FROM bt_page_items('pedidos_pkey', %s)", raiz):
    print(item)
```

```text
(1, '(3,0)', '')
(2, '(411,1)', '77 97 01 00 00 00 00 00')
(3, '(698,1)', 'ed 2e 03 00 00 00 00 00')
```

Cada entrada de una página interna es una **clave separadora** más un **enlace hacia abajo**: el bloque del hijo va en la parte de bloque del `ctid` (en las páginas internas no apunta al *heap*; el segundo número es un detalle del formato desde la 12). `data` es la clave en bytes tal como está en el índice: un `int4` en *little endian* con 4 bytes de relleno hasta 8. `77 97 01 00` es 0x019777 = 104.311, y `ed 2e 03 00` es 208.621. Así que la raíz dice:

- claves menores que 104.311: bloque 3;
- de 104.311 a 208.620: bloque 411;
- de 208.621 en adelante: bloque 698.

La primera entrada no tiene clave: es «menos infinito», porque todo lo que sea menor que la primera separadora va al primer hijo y no hace falta guardarlo.

## Una búsqueda a mano

Ya puedes buscar como `_bt_search` (en `nbtsearch.c`): en cada página interna, baja por el último enlace con clave menor o igual que la buscada; en la hoja, lee el `htid` de la clave, el `ctid` de la tupla. Un detalle: en toda página que no sea la última de su nivel (`btpo_next != 0`), la primera entrada es la **clave alta**, el límite superior de la página, y hay que saltarla.

```python
def clave(data):
    return int.from_bytes(bytes.fromhex(data)[:4], "little", signed=True) if data else None

def bloque(tid):
    return int(tid.strip("()").split(",")[0])

def buscar(indice, buscada):
    blk = filas("SELECT root FROM bt_metap(%s)", indice)[0][0]
    camino = []
    while True:
        camino.append(blk)
        nivel_pag, siguiente = filas("SELECT btpo_level, btpo_next FROM bt_page_stats(%s, %s)", indice, blk)[0]
        items = filas("SELECT ctid, data, htid FROM bt_page_items(%s, %s)", indice, blk)
        if siguiente != 0:
            items = items[1:]                      # la clave alta no es un enlace
        if nivel_pag == 0:                         # hoja
            return camino, next((h for _, d, h in items if clave(d) == buscada), None)
        hijo = None
        for ctid, data, _ in items:
            if clave(data) is None or clave(data) <= buscada:
                hijo = bloque(ctid)
            else:
                break
        blk = hijo

camino, htid = buscar("pedidos_pkey", 123456)
print(len(camino))  # => 3
print(htid == filas("SELECT ctid FROM pedidos WHERE id = 123456")[0][0])  # => True
```

Tres páginas de índice (raíz, interna, hoja) y el `htid` que lleva a la tupla. `EXPLAIN (ANALYZE, BUFFERS)` cuenta exactamente eso, más la página del *heap*:

```python
texto = "\n".join(f[0] for f in conn.execute(
    "EXPLAIN (ANALYZE, BUFFERS, COSTS OFF, TIMING OFF, SUMMARY OFF) SELECT * FROM pedidos WHERE id = 123456"))
print("Buffers: shared hit=4" in texto)  # => True
```

```text
Index Scan using pedidos_pkey on pedidos (actual rows=1.00 loops=1)
  Index Cond: (id = 123456)
  Index Searches: 1
  Buffers: shared hit=4
```

Cuatro páginas entre 300.000 filas. `Index Searches` (nuevo en la 18) cuenta los descensos desde la raíz; con `IN (...)` o *skip scan* (capítulo 7) pueden ser varios. La raíz y las internas, pocas y muy usadas, casi siempre están en `shared_buffers` (capítulo 3): lo que puede costar disco es la hoja y el *heap*.

## Hojas enlazadas y clave alta

Cada página guarda en su *special space* (capítulo 2) el bloque de su hermana izquierda (`btpo_prev`) y derecha (`btpo_next`). Las hojas forman así una **lista doblemente enlazada en orden de clave**:

```python
hojas = filas("SELECT blkno, btpo_prev, btpo_next FROM bt_multi_page_stats('pedidos_pkey', 1, -1) WHERE type = 'l'")
derecha = {blk: sig for blk, _, sig in hojas}
recorrido = [next(blk for blk, ant, _ in hojas if ant == 0)]
while derecha[recorrido[-1]] != 0:
    recorrido.append(derecha[recorrido[-1]])
print(len(recorrido) == len(hojas))  # => True
```

Es lo que hace barato un rango: `WHERE id BETWEEN 1000 AND 5000` baja una vez hasta la hoja del 1000 y camina a la derecha hasta pasar el 5000 (en el ejercicio 2 lo harás a mano). Y como la lista va en los dos sentidos, `ORDER BY id DESC` recorre el índice hacia atrás (*Index Scan Backward*) sin necesidad de un índice descendente.

La **clave alta** resuelve la concurrencia. Si buscas el 500 y, entre leer la página interna y llegar a la hoja, otro proceso divide la hoja y mueve el 500 a una página nueva a su derecha, buscarías en el sitio equivocado. Con Lehman y Yao, la búsqueda compara con la clave alta: si lo buscado es mayor, **se mueve a la derecha** por `btpo_next` (`_bt_moveright`). Así un lector bloquea una sola página cada vez, y una división, solo las que toca.

## Inserción y divisiones

¿Cuántas entradas caben en una hoja? Cada entrada de `int4` ocupa 16 bytes (8 de cabecera de tupla de índice, 4 de clave y 4 de relleno) más 4 de su puntero de línea, y de los 8.192 bytes hay que quitar la cabecera de página (24) y el *special space* (16). Unas 407. Compruébalo insertando de una en una hasta que la raíz, que empieza siendo una hoja, se divida:

```python
conn.execute("CREATE TABLE crece (id int PRIMARY KEY)")
n = 0
while filas("SELECT level FROM bt_metap('crece_pkey')")[0][0] == 0:
    n += 1
    conn.execute("INSERT INTO crece VALUES (%s)", (n,))
print(n)  # => 408
print(filas("SELECT blkno, type, live_items FROM bt_multi_page_stats('crece_pkey', 1, -1)"))  # => [(1, 'l', 367), (2, 'l', 42), (3, 'r', 2)]
```

La inserción 408 no cabe y la hoja se divide, pero no por la mitad: 366 claves (más la clave alta, 367 entradas) a la izquierda y 42 a la derecha. Es el **fillfactor** de los B-tree (90 en las hojas): al dividir la página de más a la derecha, PostgreSQL supone inserciones crecientes y deja la izquierda al 90 %, porque nadie va a insertar ya ahí; partiendo por la mitad, todas las hojas quedarían a medias para siempre. Arriba nace una raíz nueva (el bloque 3) y la metapágina pasa a `level = 1`.

En medio del índice, la división busca un punto equilibrado y, entre los candidatos, el de separadora más corta (`nbtsplitloc.c`). Desde la 12, la separadora se recorta a las columnas imprescindibles (*suffix truncation*): en `(apellido, nombre)`, si el apellido basta para separar, el padre solo guarda el apellido.

El orden de inserción se nota en el tamaño del índice. `pgstatindex` (de `pgstattuple`) da el número de hojas y su ocupación media:

```python
def hojas_y_densidad(tabla, tipo, select):
    conn.execute(f"CREATE TABLE {tabla} (id {tipo} PRIMARY KEY)")
    conn.execute(f"INSERT INTO {tabla} {select}")
    return filas(f"SELECT leaf_pages, avg_leaf_density FROM pgstatindex('{tabla}_pkey')")[0]

secuencial = hojas_y_densidad("secuencial", "int", "SELECT g FROM generate_series(1, 100000) g")
aleatorio = hojas_y_densidad("aleatorio", "int", "SELECT g FROM generate_series(1, 100000) g ORDER BY md5(g::text)")
v4 = hojas_y_densidad("con_uuid_v4", "uuid", "SELECT uuidv4() FROM generate_series(1, 100000)")
v7 = hojas_y_densidad("con_uuid_v7", "uuid", "SELECT uuidv7() FROM generate_series(1, 100000)")
print(secuencial[1] > 85, aleatorio[1] < 85, v4[1] < 75, v7[1] > 85)  # => True True True True
print(v4[0] > 1.3 * v7[0])  # => True
```

En mis pruebas con la 19:

```text
secuencial   274 hojas   89,8 % de ocupación
aleatorio    318 hojas   77,4 %
uuid v4      537 hojas   64,3 %
uuid v7      384 hojas   89,8 %
```

Con claves aleatorias, cada inserción cae en una hoja cualquiera y las divisiones por la mitad dejan páginas a medio llenar. Un UUID ocupa 16 bytes en lugar de 4, y el v4 necesita un 40 % más de hojas que el v7, que empieza por una marca de tiempo y se inserta casi en orden. Además, cada inserción aleatoria toca una hoja distinta, que tiene que estar en memoria y que, tras cada *checkpoint*, escribe su imagen completa en el WAL (capítulo 4). `uuidv7()` existe desde la 18 (en Python, `uuid.uuid7()` desde la 3.14).

## Deduplicación

Un índice sobre `estado` repetiría cada clave 75.000 veces. Desde la 13, un B-tree guarda **una clave con una lista de `ctid`** (*posting list*):

```python
conn.execute("CREATE INDEX pedidos_estado ON pedidos (estado)")
conn.execute("CREATE INDEX pedidos_estado_sin ON pedidos (estado) WITH (deduplicate_items = off)")
con = filas("SELECT pg_relation_size('pedidos_estado')")[0][0]
sin = filas("SELECT pg_relation_size('pedidos_estado_sin')")[0][0]
print(sin > 3 * con)  # => True
print(filas("SELECT itemlen, cardinality(tids) FROM bt_page_items('pedidos_estado', 1) WHERE tids IS NOT NULL LIMIT 1"))  # => [(808, 130)]
```

2,1 MB frente a 8,1 MB en mis pruebas. La entrada de 808 bytes guarda la clave una vez y 130 `ctid` de 6 bytes (la columna `tids`). Al insertar, la deduplicación es perezosa: solo cuando la hoja está a punto de dividirse intenta juntar duplicados, así que no cuesta nada en un índice de claves únicas.

No se aplica a `numeric`, flotantes, `jsonb`, tipos compuestos, arrays, rangos, índices con `INCLUDE` ni *collations* no deterministas: dos valores iguales para `=` pueden diferir en bytes (`1.0` y `1.00` como `numeric`), y la *posting list* guarda una sola copia. `bt_metap` lo indica en `allequalimage`.

## Índices compuestos y el orden de las columnas

Un índice sobre `(cliente_id, id)` ordena como un diccionario: por `cliente_id` y, a igualdad, por `id`. En `bt_page_items`, la clave lleva los dos valores seguidos:

```python
conn.execute("CREATE INDEX pedidos_cliente ON pedidos (cliente_id, id)")
conn.execute("ANALYZE pedidos")
hoja = filas("SELECT data FROM bt_page_items('pedidos_cliente', 1) WHERE htid IS NOT NULL LIMIT 2")
print([(clave(d), int.from_bytes(bytes.fromhex(d)[4:8], "little")) for (d,) in hoja])  # => [(0, 1000), (0, 2000)]
print("Sort" in plan("SELECT * FROM pedidos WHERE cliente_id = 7 ORDER BY id LIMIT 10"))  # => False
```

Las consecuencias salen de ese orden:

- **Igualdad en la primera y rango u orden en la segunda** es el caso ideal: las entradas del cliente 7 están juntas y ordenadas por `id`, y `ORDER BY id LIMIT 10` lee diez y para. Es el índice de «los últimos pedidos de un cliente» en una API paginada.
- **Ordenar por otra columna** necesita un `Sort` u otro índice: este no sabe nada de `estado`.
- **Condición solo sobre la segunda columna**: los `id` están repartidos en mil grupos, uno por cliente. Hasta la 17 había que recorrer el índice entero; desde la 18, el *skip scan* salta de grupo en grupo, pero solo compensa si la primera columna tiene pocos valores: con mil clientes, mil descensos, y el planificador suele preferir otro camino (capítulo 7).
- **Rango en la primera columna** (`cliente_id BETWEEN 5 AND 9 AND id < 100`): el tramo se delimita por `cliente_id` y la condición sobre `id` solo filtra. Regla práctica: primero las columnas de igualdad, después la del rango o el `ORDER BY`.

## Comprobar el árbol con `amcheck`

Todo lo anterior son **invariantes**: claves ordenadas en cada página y por debajo de su clave alta, separadoras del padre que casan con los hijos, hermanas enlazadas en los dos sentidos. Un índice que los incumple devuelve resultados erróneos sin dar error. `amcheck` los comprueba:

```python
for indice in ("pedidos_pkey", "pedidos_estado", "pedidos_cliente"):
    conn.execute("SELECT bt_index_parent_check(%s, true)", (indice,))
print("índices correctos")  # => índices correctos
```

`bt_index_check` verifica cada página con un bloqueo ligero; `bt_index_parent_check` comprueba también padres e hijos, pero impide escribir en la tabla mientras dura. `heapallindexed` (el segundo argumento) comprueba que cada tupla viva tiene su entrada. Es lo primero que se ejecuta cuando, tras actualizar el sistema operativo, sospechas que un cambio en la ordenación de glibc ha desordenado índices de texto (el aviso *collation version mismatch*); `pg_amcheck` lo hace para toda una base de datos.

## InnoDB: la tabla es el índice

En InnoDB (MySQL), la tabla **es** un B-tree sobre la clave primaria cuyas hojas contienen las filas (índice clusterizado), y los secundarios guardan **la clave primaria**, no una dirección física:

- **Por clave primaria**, InnoDB encuentra la fila al llegar a la hoja; PostgreSQL lee además la página del *heap*. **Por un secundario**, InnoDB baja dos árboles (el secundario y luego el primario); PostgreSQL, uno más el *heap*.
- **Un rango de clave primaria** en InnoDB tiene las filas juntas; en PostgreSQL puede tocar una página del *heap* por fila, salvo que la reordenes con `CLUSTER` (`REPACK` en la 19, capítulo 19).
- **Una clave primaria aleatoria** en InnoDB divide las páginas **de la propia tabla**, y una larga se copia en cada secundario.
- **Un `UPDATE`** en PostgreSQL crea una versión con otro `ctid` que todos los índices tienen que apuntar (salvo HOT, capítulo 16); en InnoDB, los secundarios no cambian si no cambian sus columnas.

InnoDB optimiza el acceso por clave primaria; PostgreSQL trata a todos los índices por igual y mantiene el *heap* simple, lo que encaja con MVCC (capítulo 16). Más en el capítulo 26.

## Resumen

- Un **B-tree** es un fichero de páginas: metapágina, raíz, internas y hojas; solo las hojas apuntan al *heap* (`htid`).
- Con cientos de claves por página, la altura casi nunca pasa de 4 o 5: una búsqueda lee una página por nivel más la del *heap*.
- Las hojas forman una **lista doblemente enlazada** que recorren los rangos y `ORDER BY` en los dos sentidos.
- La **clave alta** y el enlace a la derecha (Lehman y Yao) permiten buscar y dividir páginas a la vez sin bloquear el árbol.
- Una página llena se **divide**; con claves crecientes, la izquierda queda al 90 % (fillfactor). Las claves aleatorias (UUID v4) dejan hojas al 60–75 % y tocan hojas dispersas; UUID v7 se comporta como una secuencia.
- La **deduplicación** (13+) guarda una clave con una lista de `ctid`; no se aplica a `numeric`, `jsonb`, flotantes ni a índices con `INCLUDE`.
- En un **índice compuesto**, primero las columnas de igualdad y después la del rango o el orden.
- **`amcheck`** verifica los invariantes del árbol. En **InnoDB**, la tabla es el B-tree de la clave primaria, y los secundarios apuntan a ella.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una tabla de eventos llega a mil millones de filas con clave <code>int</code> creciente. ¿Cuántas páginas lee una búsqueda por clave? ¿Y si la clave fuera <code>bigint</code>?</summary>

Con `int`, cada hoja guarda unas 366 claves (al 90 %) y cada interna, unos 285 enlaces: las internas se dividen dejando un 70 % (`BTREE_NONLEAF_FILLFACTOR`; en la tabla del capítulo, 820 hojas bajo 3 internas). Mil millones de claves son unos 2,7 millones de hojas, unas 9.600 internas de nivel 1, unas 34 de nivel 2 y una raíz: **nivel 3**, así que una búsqueda lee 4 páginas de índice y 1 del *heap*.

Con `bigint`, la entrada sigue ocupando 16 bytes (8 de cabecera y 8 de clave, sin relleno): por la alineación a 8 bytes, `int` y `bigint` cuestan lo mismo en el índice. Con `uuid` (24 bytes por entrada) caben unas 270 por hoja: un 50 % más de índice con la misma altura. La altura casi nunca es el problema; lo es cuántas páginas caben en memoria.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>hojas_de_rango(indice, desde, hasta)</code> que baje con <code>buscar</code> hasta la hoja de <code>desde</code> y luego camine por <code>btpo_next</code>, y devuelva cuántas hojas lee para <code>pedidos_pkey</code> entre 1000 y 5000.</summary>

`buscar` ya devuelve el camino; su último elemento es la hoja donde está (o debería estar) `desde`. A partir de ahí, se avanza a la derecha mientras la clave alta de la hoja actual (su primera entrada, si no es la última hoja) no supere `hasta`:

```python
def hojas_de_rango(indice, desde, hasta):
    camino, _ = buscar(indice, desde)
    blk, leidas = camino[-1], 1
    while True:
        siguiente = filas("SELECT btpo_next FROM bt_page_stats(%s, %s)", indice, blk)[0][0]
        if siguiente == 0:
            return leidas
        alta = filas("SELECT data FROM bt_page_items(%s, %s) LIMIT 1", indice, blk)[0][0]
        if clave(alta) > hasta:
            return leidas
        blk, leidas = siguiente, leidas + 1

print(hojas_de_rango("pedidos_pkey", 1000, 5000))  # => 12
```

4001 claves a 366 por hoja son 11 hojas completas más los extremos: 12. Con raíz e interna, 14; `EXPLAIN (ANALYZE, BUFFERS)` del *index-only scan* decía `shared hit=15` en mis pruebas, porque el ejecutor no usa la clave alta para parar y lee una hoja más. Tu versión sí: para eso existe la clave alta, para saber sin leer la hoja de la derecha que ahí ya no hay nada del rango.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas un modelo generado por IA para una tabla de eventos con muchas inserciones: <code>id = Column(UUID, primary_key=True, default=uuid.uuid4)</code>. ¿Qué le pasa al índice con el tiempo y qué propondrías?</summary>

Cada inserción cae en una hoja aleatoria. Tres costes:

1. **Tamaño:** hojas al 60–75 % (537 hojas frente a 384 con UUID v7 en la prueba), más memoria para tener el índice en caché.
2. **Caché:** con claves crecientes solo está «caliente» la hoja de la derecha; con aleatorias, cualquiera. Cuando el índice no cabe en memoria, cada inserción puede costar una lectura de disco.
3. **WAL:** tras cada *checkpoint*, casi cada inserción es la primera en su hoja y lleva la imagen completa (capítulo 4), también hacia las réplicas.

Si el identificador no sale de la base de datos, `bigint GENERATED ALWAYS AS IDENTITY`. Si necesitas un UUID (generado en el cliente o expuesto en la API), **UUID v7**: `server_default=text("uuidv7()")` en PostgreSQL 18+ o `default=uuid.uuid7` en Python 3.14. Un UUID v7 revela cuándo se creó la fila; si eso importa, usa un `bigint` interno y un identificador público aparte. `pgstatindex` te dice cómo está el índice actual.
</details>

```python
conn.execute(f"DROP SCHEMA {ESQUEMA} CASCADE")
conn.close()
```
