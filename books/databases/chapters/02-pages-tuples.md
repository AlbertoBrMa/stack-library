# Páginas y tuplas

Un compañero propone reordenar las columnas de una tabla de 12 GB «para ahorrar espacio». Otro pregunta por qué un `UPDATE` de una columna hace crecer la tabla, o por qué el listado con `SELECT *` va lento desde que alguien añadió un `jsonb` con el historial. Las tres preguntas se responden en el mismo sitio: en cómo guarda PostgreSQL los bytes de cada fila.

En este capítulo vas a abrir esos ficheros: páginas de 8 KB, su cabecera y sus punteros de línea, la cabecera de cada tupla (`t_xmin`, `t_xmax`, `t_ctid`), el `ctid`, la alineación que hace que el orden de las columnas importe, TOAST (que en la 19 comprime con lz4 por defecto) y `fillfactor`. Todo con `pageinspect`, la extensión que lee las páginas tal como están en memoria.

## El banco de pruebas

El esquema del capítulo y `pageinspect`, que vive en `public` (por eso va en el `search_path`). Sus funciones exigen ser superusuario: es una herramienta para mirar, no para producción.

```python
import os
import psycopg

DSN = os.environ.get("LIBRO_PG_DSN", "postgresql://postgres:libro@127.0.0.1:55433/libro")
conn = psycopg.connect(DSN, autocommit=True)
ESQUEMA = "c02"
conn.execute(f"DROP SCHEMA IF EXISTS {ESQUEMA} CASCADE")
conn.execute(f"CREATE SCHEMA {ESQUEMA}")
conn.execute("CREATE EXTENSION IF NOT EXISTS pageinspect SCHEMA public")
conn.execute(f"SET search_path = {ESQUEMA}, public")

def filas(sql, *params):
    return conn.execute(sql, params).fetchall()

conn.execute("CREATE TABLE productos (id int, nombre text, precio numeric)")
```

## Un fichero por relación

Cada tabla, índice o secuencia (cada **relación**) es un fichero en el directorio de datos, cuyo nombre es el ***relfilenode*** de `pg_class`:

```python
ruta, relfilenode, oid = filas("""SELECT pg_relation_filepath('productos'), relfilenode, oid
                                  FROM pg_class WHERE oid = 'productos'::regclass""")[0]
print(ruta == f"base/{filas('SELECT oid FROM pg_database WHERE datname = current_database()')[0][0]}/{relfilenode}")  # => True
print(relfilenode == oid, filas("SELECT pg_relation_size('productos')"))  # => True [(0,)]
```

La ruta es `base/<oid de la base de datos>/<relfilenode>`, y recién creada la tabla es un fichero vacío. Al principio el *relfilenode* coincide con el OID, pero no son lo mismo: el OID es la identidad de la tabla y no cambia; el *relfilenode* es el fichero donde están sus datos **ahora**.

```python
conn.execute("INSERT INTO productos VALUES (1, 'teclado', 25.5), (2, 'ratón', 12), (3, 'monitor', 180)")
print(filas("SELECT pg_relation_size('productos'), current_setting('block_size')"))  # => [(8192, '8192')]
conn.execute("CREATE TABLE copia AS SELECT * FROM productos")
oid_antes, fichero_antes = filas("SELECT oid, relfilenode FROM pg_class WHERE oid = 'copia'::regclass")[0]
conn.execute("TRUNCATE copia")
oid_despues, fichero_despues = filas("SELECT oid, relfilenode FROM pg_class WHERE oid = 'copia'::regclass")[0]
print(oid_antes == oid_despues, fichero_antes == fichero_despues)  # => True False
```

Tres filas ocupan 8.192 bytes: el fichero crece de **página** en página (`block_size`, fijado al compilar). `TRUNCATE` no borra filas: apunta `pg_class` a un fichero vacío nuevo y borra el viejo al confirmar; por eso es instantáneo en una tabla de 100 GB. `VACUUM FULL`, `CLUSTER`, `REPACK` (19) y algunos `ALTER TABLE` también cambian el *relfilenode*, pero tras copiar la tabla entera.

Además del fichero principal (el *fork* `main`), una tabla tiene otros dos, que crea VACUUM la primera vez:

- `_fsm`, el ***free space map***: cuánto sitio queda en cada página, para que un `INSERT` sepa dónde ir.
- `_vm`, el ***visibility map***: dos bits por página, «todo visible para todos» y «todo congelado». Lo usan VACUUM (capítulo 19) y los *index-only scans* (capítulo 7).

```python
conn.execute("VACUUM productos")
print(filas("SELECT pg_relation_size('productos', 'fsm') > 0, pg_relation_size('productos', 'vm') > 0"))  # => [(True, True)]
```

Y ningún fichero pasa de 1 GB: una tabla de 12 GB son doce «segmentos», `16384`, `16384.1`, `16384.2`…

## Dentro de una página

Una página tiene una estructura fija (`src/include/storage/bufpage.h`). Empieza con una **cabecera** de 24 bytes, seguida de un *array* de **punteros de línea** (`ItemId`, 4 bytes cada uno) que crece hacia el final. Las **tuplas** se colocan desde el final hacia el principio, y el hueco libre queda en medio:

![Diagrama de una página de 8.192 bytes, de izquierda a derecha: la cabecera (bytes 0 a 24), los punteros de línea lp1, lp2 y lp3 (desde el byte 24 hasta pd_lower, que vale 36), el espacio libre en medio y las tuplas desde pd_upper, que vale 8.056, hasta el final: tupla 3 en 8.056, tupla 2 en 8.104 y tupla 1 en 8.144, hasta el byte 8.192. Dos flechas dentro del espacio libre indican que los punteros crecen hacia la derecha y las tuplas hacia la izquierda. Debajo, cada puntero de línea apunta a su tupla: lp1 a la tupla 1, lp2 a la tupla 2 y lp3 a la tupla 3.](figures/02-heap-page.svg "Una página de la tabla productos, con sus tres tuplas")

`get_raw_page` lee la página (del *buffer pool* o del disco) y `page_header` descodifica su cabecera:

```python
cab = filas("SELECT lower, upper, special, pagesize, version FROM page_header(get_raw_page('productos', 0))")
print(cab)  # => [(36, 8056, 8192, 8192, 4)]
puntero = filas("SELECT lp, lp_off, lp_len FROM heap_page_items(get_raw_page('productos', 0))")
print(puntero)  # => [(1, 8144, 43), (2, 8104, 40), (3, 8056, 41)]
```

`lower` es 36: la cabecera más tres punteros de 4 bytes. `upper` es 8.056, donde empieza la última tupla escrita. `special` vale 8.192 porque las tablas no usan zona especial al final (los índices B-tree sí, capítulo 6). Cada puntero dice dónde empieza su tupla (`lp_off`) y cuánto mide (`lp_len`). La cabecera guarda también el **LSN** de la última modificación, para no escribir la página antes que su registro del WAL (capítulo 4), y el *checksum*, que con `data_checksums=on` (el valor de `initdb` desde la 18) se calcula al escribir y se comprueba al leer.

¿Por qué punteros y no tuplas en posiciones fijas? Para poder moverlas: al compactar una página, VACUUM recoloca las tuplas y solo cambia los `lp_off`, mientras los índices siguen apuntando al puntero.

## La cabecera de cada tupla

Cada tupla (la versión física de una fila; ya verás por qué no son lo mismo) empieza con 23 bytes de cabecera, `HeapTupleHeaderData` en `src/include/access/htup_details.h`:

- `t_xmin`: la transacción que **creó** esta versión.
- `t_xmax`: la que la **borró** o la reemplazó (0 si ninguna).
- `t_ctid`: la dirección de la versión más nueva de la fila, o la suya si es la última.
- `t_infomask2` y `t_infomask`: número de columnas y bits de estado.
- `t_hoff`: dónde empiezan los datos.

```python
tupla = filas("""SELECT t_xmin, t_xmax, t_ctid, t_infomask2 & 2047, t_hoff
                 FROM heap_page_items(get_raw_page('productos', 0)) WHERE lp = 1""")[0]
xmin_insert = filas("SELECT xmin FROM productos WHERE id = 1")[0][0]
print(tupla[0] == xmin_insert, tupla[1:])  # => True ('0', '(0,1)', 3, 24)
```

`t_xmin` es la transacción del `INSERT` (la columna de sistema `xmin` da lo mismo), `t_xmax` vale 0, `t_ctid` apunta a sí misma (página 0, puntero 1), hay 3 columnas y los datos empiezan en el byte 24: los 23 de la cabecera, alineados. Los bits de `t_infomask` se descodifican con `heap_tuple_infomask_flags`. Mira qué pasa la primera vez que alguien **lee** una fila nueva:

```python
conn.execute("INSERT INTO productos VALUES (4, 'alfombrilla', 8)")
def flags(lp):
    return filas("""SELECT (heap_tuple_infomask_flags(t_infomask, t_infomask2)).raw_flags
                    FROM heap_page_items(get_raw_page('productos', 0)) WHERE lp = %s""", lp)[0][0]
print(flags(4))  # => ['HEAP_HASVARWIDTH', 'HEAP_XMAX_INVALID']
filas("SELECT * FROM productos")
print(flags(4))  # => ['HEAP_HASVARWIDTH', 'HEAP_XMIN_COMMITTED', 'HEAP_XMAX_INVALID']
```

Un `SELECT` ha **modificado** la página. Para saber si la fila era visible tuvo que averiguar si `t_xmin` se confirmó, consultando el registro de transacciones (`pg_xact`), y apuntó la respuesta en la tupla con un ***hint bit***, `HEAP_XMIN_COMMITTED`, para que el siguiente lector no repita la consulta. Por eso, tras una carga masiva, el primer `SELECT` puede escribir mucho en disco. La visibilidad completa está en el capítulo 16.

Los nulos no ocupan sitio en los datos: se marcan en un **mapa de bits** detrás de la cabecera, un bit por columna, que solo existe si la fila tiene algún nulo:

```python
conn.execute("CREATE TABLE nueve (a int, b int, c int, d int, e int, f int, g int, h int, i int)")
conn.execute("INSERT INTO nueve VALUES (1, 2, 3, 4, 5, 6, 7, 8, 9), (1, NULL, 3, 4, 5, 6, 7, 8, 9)")
print(filas("SELECT lp_len, t_hoff, t_bits FROM heap_page_items(get_raw_page('nueve', 0))"))  # => [(60, 24, None), (64, 32, '1011111110000000')]
```

La segunda fila tiene un 0 en el bit de `b`. Con nueve columnas el mapa ocupa 2 bytes, no cabe en el byte que sobra de la cabecera de 23 y `t_hoff` salta a 32; con ocho o menos, cabe en ese byte y los nulos salen gratis.

## `ctid`: la dirección física de una fila

La pareja (página, puntero) es el TID (*tuple identifier*), y la columna de sistema `ctid` lo muestra. Es lo que guardan los índices: una entrada de B-tree es «clave → TID» (capítulo 6). Y es la forma más rápida de llegar a una fila:

```python
print(filas("SELECT ctid, nombre FROM productos WHERE id = 2"))  # => [('(0,2)', 'ratón')]
print(filas("SELECT nombre FROM productos WHERE ctid = '(0,3)'"))  # => [('monitor',)]
```

En tablas de varias páginas, esa condición da un *Tid Scan*, que va directo a la página. La 19 añade `tid_block()` y `tid_offset()` para separar sus dos partes. Pero **no uses `ctid` como identificador**. Mira qué le pasa con un `UPDATE`:

```python
conn.execute("UPDATE productos SET precio = 26 WHERE id = 1")
print(filas("SELECT ctid FROM productos WHERE id = 1"))  # => [('(0,5)',)]
vieja = filas("""SELECT t_xmax <> '0', t_ctid FROM heap_page_items(get_raw_page('productos', 0))
                 WHERE lp = 1""")[0]
print(vieja)  # => (True, '(0,5)')
```

Un `UPDATE` no modifica la fila en su sitio: escribe una **versión nueva** (puntero 5) y marca la vieja con su `t_xmax` y un `t_ctid` que apunta a la nueva. La vieja ocupa sitio hasta que VACUUM la limpia: por eso un `UPDATE` hace crecer la tabla, y por eso se distingue **fila** de **tupla** (cada versión física). Es el MVCC (capítulos 16 y 19). El `ctid` cambia con cada `UPDATE`, con `VACUUM FULL` y con un volcado y restauración: es una dirección, no una identidad.

## Alineación y *padding*: el orden de las columnas importa

Cada tipo tiene una **alineación**: la CPU lee un `int8` más rápido (en algunas arquitecturas, solo) si empieza en una dirección múltiplo de 8. PostgreSQL guarda las columnas en el orden de la tabla y mete bytes de relleno (*padding*) para que cada valor empiece donde le toca. `pg_type.typalign` dice la de cada tipo: 1 byte para `bool` y `uuid`, 2 para `int2`, 4 para `int4`, `date`, `text`, `numeric` y `jsonb`, 8 para `int8`, `float8` y `timestamptz`. Compara dos tablas con las mismas columnas en distinto orden:

```python
conn.execute("CREATE TABLE mal (a bool, b int8, c bool, d int8, e bool, f int8)")
conn.execute("CREATE TABLE bien (b int8, d int8, f int8, a bool, c bool, e bool)")
conn.execute("INSERT INTO mal SELECT true, g, true, g, true, g FROM generate_series(1, 100000) g")
conn.execute("INSERT INTO bien SELECT g, g, g, true, true, true FROM generate_series(1, 100000) g")
def longitud(tabla):
    return filas(f"SELECT lp_len FROM heap_page_items(get_raw_page('{tabla}', 0)) LIMIT 1")[0][0]
print(longitud("mal"), longitud("bien"))  # => 72 51
print(filas("SELECT pg_relation_size('mal') / 8192, pg_relation_size('bien') / 8192"))  # => [(935, 736)]
```

En `mal`, cada `bool` va seguido de 7 bytes de relleno para que el `int8` siguiente empiece en múltiplo de 8: 24 + (1 + 7 + 8) × 3 = 72. En `bien`: 24 + 24 + 3 = 51. Como cada tupla se redondea además a múltiplo de 8 dentro de la página, son 72 frente a 56 bytes (más 4 del puntero), y la misma información ocupa un 21 % menos. En 50 millones de filas son gigas de disco, de *buffer pool* y de E/S.

La regla: primero las columnas de 8 bytes, luego las de 4, las de 2 y 1, y las de longitud variable al final. No es nada del estándar SQL, es un detalle de PostgreSQL, que además **no permite reordenar columnas** (las nuevas van siempre al final): el orden se decide en la migración que crea la tabla (capítulo 22 de *SQLAlchemy y Pydantic*, capítulo 13 de *Django por dentro*). Revísalo cuando un ORM o una IA te genere la migración de una tabla que va a ser grande.

## TOAST: cuando una fila no cabe

¿Cómo cabe en una página un `text` de 1 MB? Con **TOAST** (*The Oversized-Attribute Storage Technique*). Cuando una tupla supera los 2.032 bytes (`TOAST_TUPLE_THRESHOLD`, para que quepan al menos cuatro por página), PostgreSQL primero **comprime** los valores largos y, si no basta, los **saca de la fila** a una tabla TOAST aparte, troceados en *chunks*. En la fila queda un puntero de 18 bytes. Cada tabla con columnas de longitud variable tiene la suya, en el esquema `pg_toast`:

```python
conn.execute("CREATE TABLE docs (id int, cuerpo text COMPRESSION lz4)")
toast = filas("SELECT reltoastrelid::regclass::text FROM pg_class WHERE oid = 'docs'::regclass")[0][0]
print(toast.startswith("pg_toast.pg_toast_"))  # => True
conn.execute("INSERT INTO docs VALUES (1, repeat('hola ', 20))")
conn.execute("INSERT INTO docs VALUES (2, repeat('hola ', 1000))")
conn.execute("INSERT INTO docs VALUES (3, (SELECT string_agg(md5(g::text), '') FROM generate_series(1, 200) g))")
conn.execute("INSERT INTO docs VALUES (4, repeat('hola ', 200000))")
for fila in filas("""SELECT id, octet_length(cuerpo), pg_column_size(cuerpo), pg_column_compression(cuerpo),
                            pg_column_toast_chunk_id(cuerpo) IS NOT NULL FROM docs ORDER BY id"""):
    print(fila)
```

```text
(1, 100, 101, None, False)
(2, 5000, 42, 'lz4', False)
(3, 6400, 6400, None, True)
(4, 1000000, 3940, 'lz4', True)
```

`octet_length` es el tamaño del valor y `pg_column_size`, lo que ocupa guardado. Son los cuatro casos: 100 bytes se guardan tal cual; 5.000 bytes repetitivos se quedan **comprimidos en la fila** (42 bytes); 6.400 caracteres hexadecimales que lz4 no logra reducir se van **fuera sin comprimir**, y 1 MB repetitivo queda **comprimido y fuera**.

```python
print(filas("SELECT lp, lp_len FROM heap_page_items(get_raw_page('docs', 0)) ORDER BY lp"))  # => [(1, 129), (2, 70), (3, 46), (4, 46)]
print(filas(f"SELECT count(*), max(length(chunk_data)) FROM {toast} GROUP BY chunk_id ORDER BY 1"))  # => [(2, 1996), (4, 1996)]
```

En la página principal, las filas 3 y 4 miden 46 bytes: 24 de cabecera, 4 del `int` y 18 del puntero TOAST. En la tabla TOAST, cada valor externo tiene su `chunk_id` y está troceado en *chunks* de hasta 1.996 bytes.

### lz4 frente a pglz

TOAST tiene dos métodos de compresión: **pglz**, el de siempre, y **lz4** (desde la 14, si el servidor se compiló con él). Se elige por columna (`COMPRESSION lz4`) o con `default_toast_compression`, y **la 19 cambia ese valor por defecto de `pglz` a `lz4`**. La diferencia, con las dos columnas en la misma tabla:

```python
conn.execute("CREATE TABLE metodos (p text COMPRESSION pglz, l text COMPRESSION lz4)")
conn.execute("INSERT INTO metodos SELECT x, x FROM (SELECT repeat('hola ', 200000) AS x) s")
conn.execute("INSERT INTO metodos SELECT x, x FROM (SELECT string_agg(md5(g::text), '') AS x FROM generate_series(1, 2000) g) s")
print(filas("SELECT pg_column_size(p), pg_column_size(l) FROM metodos ORDER BY octet_length(p) DESC"))  # => [(11457, 3940), (64000, 59738)]
```

lz4 deja el texto repetitivo en un tercio que pglz y es mucho más rápido; con el hexadecimal, pglz se rinde y lz4 rasca un 7 %. El cambio de la 19 solo afecta a los valores **nuevos**: los guardados conservan su método (`pg_column_compression` lo dice), así que tras un `pg_upgrade` convivirán los dos.

### Lo que TOAST significa para tu API

Un `SELECT id, titulo` no toca la tabla TOAST, así que un `jsonb` enorme no frena las consultas que no lo piden. Un `SELECT *` (lo que hace un ORM al cargar el objeto entero) sí tiene que leer, recomponer y descomprimir sus *chunks* en cada fila: el caso para `load_only`/`defer` (capítulo 18 de *SQLAlchemy y Pydantic*) u `only`/`defer` (capítulo 10 de *Django por dentro*). Cada columna tiene además una estrategia (`attstorage`): `extended` (comprimir y sacar, la de `text` y `jsonb`), `external` (sacar sin comprimir), `main` (sacar solo como último recurso) y `plain` (nunca).

## `fillfactor`: dejar sitio para las actualizaciones

Un `UPDATE` escribe una versión nueva de la fila. Si cabe en la **misma página**, PostgreSQL hace un ***HOT update*** (*heap-only tuple*): los índices no se tocan, porque siguen apuntando al puntero de la versión vieja, que encadena a la nueva. Si no cabe, la versión nueva va a otra página y **todos** los índices necesitan una entrada nueva. `fillfactor` (100 por defecto en las tablas) dice qué porcentaje de cada página llenan los `INSERT`; el resto queda para las actualizaciones:

```python
conn.execute("CREATE TABLE ff100 (id int, v text)")
conn.execute("CREATE TABLE ff70 (id int, v text) WITH (fillfactor = 70)")
for tabla in ("ff100", "ff70"):
    conn.execute(f"INSERT INTO {tabla} SELECT g, repeat('x', 100) FROM generate_series(1, 1000) g")
print(filas("SELECT pg_relation_size('ff100') / 8192, pg_relation_size('ff70') / 8192"))  # => [(18, 25)]
for tabla in ("ff100", "ff70"):
    conn.execute(f"UPDATE {tabla} SET v = repeat('y', 100) WHERE id = 1")
print(filas("SELECT ctid FROM ff100 WHERE id = 1"), filas("SELECT ctid FROM ff70 WHERE id = 1"))  # => [('(17,15)',)] [('(0,41)',)]
hot = filas("""SELECT relname, n_tup_upd, n_tup_hot_upd FROM pg_stat_xact_user_tables
               WHERE schemaname = %s AND relname LIKE 'ff%%' ORDER BY relname""", ESQUEMA)
print(hot)  # => [('ff100', 1, 0), ('ff70', 1, 1)]
```

Con `fillfactor = 100`, la página 0 estaba llena y la versión nueva acabó en la página 17. Con 70, se quedó en la página 0: un HOT update, como confirman los contadores (el `%%` es un `%` literal para psycopg). El precio es un 39 % más de páginas. Compensa en tablas con muchos `UPDATE` sobre columnas **no indexadas** (contadores, estados, `updated_at`), porque el HOT exige no cambiar ninguna columna indexada; en tablas de solo inserción es desperdicio. Las cadenas HOT y su limpieza están en el capítulo 16.

## Resumen

- Cada relación es un fichero (`base/<bd>/<relfilenode>`) con *forks* `_fsm` y `_vm`. `TRUNCATE` y las reescrituras cambian el *relfilenode*, no el OID.
- Una página de 8 KB tiene cabecera, punteros de línea desde el principio y tuplas desde el final.
- Cada tupla lleva 23 bytes de cabecera (`t_xmin`, `t_xmax`, `t_ctid`, máscaras) y, si hace falta, un mapa de nulos. Los *hint bits* hacen que un `SELECT` escriba.
- El `ctid` es la dirección física de una versión de la fila y cambia con cada `UPDATE`.
- La alineación mete *padding*: ordena las columnas de mayor a menor alineación al crear la tabla, porque luego no se pueden reordenar.
- TOAST comprime y saca de la fila los valores de las tuplas de más de unos 2 KB. La 19 comprime con lz4 por defecto.
- `fillfactor` reserva sitio para que los `UPDATE` sean HOT y no toquen los índices.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una tabla con una sola columna <code>int</code> guarda 226 filas por página. Explica el número.</summary>

La tupla es 24 bytes de cabecera más 4 del entero: 28, lo que dice `lp_len`. Dentro de la página se redondea a múltiplo de 8 (32) y se suman los 4 del puntero: 36 bytes por fila. Quitando la cabecera de la página quedan 8.168 bytes, y 8.168 / 36 = 226,9.

```python
conn.execute("CREATE TABLE enteros (x int)")
conn.execute("INSERT INTO enteros SELECT generate_series(1, 1000)")
print(longitud("enteros"), filas("SELECT count(*) FROM heap_page_items(get_raw_page('enteros', 0))"))  # => 28 [(226,)]
```

4 bytes de datos cuestan 36 en disco: la cabecera es el precio del MVCC.
</details>

<details class="ej" markdown="1">
<summary>2. Un ORM te genera <code>evento (activo bool, id int8, tipo int2, creado timestamptz, usuario int4, borrado bool, importe int8)</code>. Propón un orden mejor y mide la diferencia.</summary>

En el orden original: `activo` 1 + 7 de relleno, `id` 8, `tipo` 2 + 6, `creado` 8, `usuario` 4, `borrado` 1 + 3, `importe` 8: 48 bytes de datos, 72 con la cabecera. Ordenando por alineación no queda relleno entre columnas: 24 + 8 + 8 + 8 + 4 + 2 + 1 + 1 = 56.

```python
conn.execute("CREATE TABLE evento_orm (activo bool, id int8, tipo int2, creado timestamptz, usuario int4, borrado bool, importe int8)")
conn.execute("CREATE TABLE evento_bien (id int8, creado timestamptz, importe int8, usuario int4, tipo int2, activo bool, borrado bool)")
conn.execute("INSERT INTO evento_orm VALUES (true, 1, 2, now(), 3, false, 4)")
conn.execute("INSERT INTO evento_bien VALUES (1, now(), 4, 3, 2, true, false)")
print(longitud("evento_orm"), longitud("evento_bien"))  # => 72 56
```

Un 22 % menos por fila. SQLAlchemy y Django crean las columnas en el orden de los atributos del modelo, así que basta con reordenar la definición antes de generar la migración.
</details>

<details class="ej" markdown="1">
<summary>3. Un endpoint lista los 50 últimos pedidos con <code>SELECT *</code>. Desde que se añadió <code>auditoria jsonb</code>, con unos 100 KB de historial por pedido, tarda diez veces más. ¿Qué pasa y cómo lo compruebas?</summary>

Los historiales están en la tabla TOAST. El `SELECT *` obliga a leer, para cada pedido, decenas de *chunks* por el índice de la tabla TOAST, recomponerlos, descomprimirlos y enviarlos; las consultas sin `auditoria` no pagan nada. Se comprueba comparando la tabla principal con su tabla TOAST:

```python
conn.execute("CREATE TABLE pedidos (id int PRIMARY KEY, total numeric, auditoria jsonb)")
conn.execute("""INSERT INTO pedidos SELECT g, g * 1.5,
                (SELECT jsonb_agg(jsonb_build_object('paso', i, 'hash', md5((g * i)::text))) FROM generate_series(1, 1500) i)
                FROM generate_series(1, 50) g""")
proporcion = filas("""SELECT pg_relation_size('pedidos') < pg_relation_size(reltoastrelid) / 100
                      FROM pg_class WHERE oid = 'pedidos'::regclass""")
print(proporcion, filas("SELECT bool_and(pg_column_toast_chunk_id(auditoria) IS NOT NULL) FROM pedidos"))  # => [(True,)] [(True,)]
```

El arreglo está en la consulta: pedir solo las columnas del listado (`load_only`, `defer`, `only`) y cargar el historial en el endpoint de detalle. `EXPLAIN (ANALYZE, BUFFERS)` mostraría la diferencia en páginas leídas (capítulo 10).

Para terminar, borra el esquema del capítulo:

```python
conn.execute(f"DROP SCHEMA {ESQUEMA} CASCADE")
conn.close()
```
</details>
