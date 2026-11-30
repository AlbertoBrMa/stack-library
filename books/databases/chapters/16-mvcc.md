# MVCC por dentro

Un informe que tarda dos minutos en sumar los pedidos no bloquea a los usuarios que siguen creando pedidos, y ellos tampoco le cambian los números a mitad de la suma. Con un candado de lectura por fila, uno de los dos tendría que esperar. PostgreSQL lo resuelve de otra forma: **no sobrescribe las filas**. Cada cambio deja una versión nueva junto a la antigua, y cada transacción decide qué versión le toca ver según una foto del sistema (un *snapshot*). Es el control de concurrencia multiversión, MVCC: los lectores no bloquean a los escritores ni los escritores a los lectores.

Vas a abrir páginas con `pageinspect` para ver `xmin`, `xmax`, `ctid`, `pg_xact` y los *hint bits*, programar en Python las reglas de visibilidad y ver por qué un `UPDATE` es un `DELETE` más un `INSERT` y cómo lo abaratan HOT y el *pruning*. Lo que se ve desde el ORM está en el capítulo 16 de *SQLAlchemy y Pydantic*; la cabecera de tupla, en el capítulo 2; los niveles de aislamiento, en el 17, y la limpieza de versiones viejas, en el 19.

## El banco de pruebas

Un esquema propio, como en todo el libro. La extensión `pageinspect` va a `public` (puede que otro capítulo ya la haya creado ahí), y el `search_path` incluye los dos:

```python
import os
import psycopg

DSN = os.environ.get("LIBRO_PG_DSN", "postgresql://postgres:libro@127.0.0.1:55433/libro")
conn = psycopg.connect(DSN, autocommit=True)
ESQUEMA = "c16"
conn.execute(f"DROP SCHEMA IF EXISTS {ESQUEMA} CASCADE")
conn.execute(f"CREATE SCHEMA {ESQUEMA}")
conn.execute("CREATE EXTENSION IF NOT EXISTS pageinspect SCHEMA public")
conn.execute(f"SET search_path = {ESQUEMA}, public")

def filas(sql, *params):
    return conn.execute(sql, params).fetchall()

def pagina(tabla, bloque=0):
    """Una fila por puntero de línea: (lp, xmin, xmax, t_ctid, flags)."""
    return filas(
        """SELECT lp, t_xmin::text::bigint, t_xmax::text::bigint, t_ctid::text,
                  (heap_tuple_infomask_flags(t_infomask, t_infomask2)).raw_flags
           FROM heap_page_items(get_raw_page(%s, %s)) ORDER BY lp""",
        tabla, bloque,
    )
```

## Identificadores de transacción

Cada transacción que escribe recibe un **identificador de transacción** (XID), un contador de 32 bits común a todo el servidor. No se reparte en el `BEGIN`, sino **la primera vez que la transacción escribe**. Hasta entonces solo tiene un identificador virtual (`virtualxid`), que no gasta XID ni deja rastro en disco:

```python
with conn.transaction():
    conn.execute("SELECT 1")
    print(filas("SELECT pg_current_xact_id_if_assigned()"))  # => [(None,)]
    vxid = filas("SELECT virtualtransaction FROM pg_locks "
                 "WHERE pid = pg_backend_pid() AND locktype = 'virtualxid'")[0][0]
    print("/" in vxid)  # => True
    xid = filas("SELECT pg_current_xact_id()")[0][0]     # pedirlo lo asigna
    print(filas("SELECT pg_current_xact_id_if_assigned()")[0][0] == xid)  # => True
```

Los XID son finitos y su comparación es circular: si el contador avanza más de 2.000 millones sin que VACUUM «congele» las filas viejas, una fila antigua parecería del futuro (el *wraparound*, capítulo 19). Los endpoints que solo leen no gastan XID.

Las funciones de SQL usan `xid8` (64 bits: una «época» que cuenta las vueltas más el XID), pero en la cabecera de la tupla solo caben 32 bits, también en la 19 (lo que pasa a 64 bits en la 19 son los miembros de los *multixacts*, capítulo 18). Mientras el contador no haya dado una vuelta, como en los servidores de este libro, los dos valores coinciden, y el código del capítulo lo aprovecha para compararlos.

## Una fila por dentro: `xmin` y `xmax`

Dos filas insertadas en una transacción:

```python
conn.execute("CREATE TABLE cuentas (id int PRIMARY KEY, saldo int)")
with conn.transaction():
    conn.execute("INSERT INTO cuentas VALUES (1, 100), (2, 50)")
    xid_ins = filas("SELECT pg_current_xact_id()::text::bigint")[0][0]

for lp, xmin, xmax, ctid, flags in pagina("cuentas"):
    print(lp, xmin == xid_ins, xmax, ctid, flags)
```

```text
1 True 0 (0,1) ['HEAP_XMAX_INVALID']
2 True 0 (0,2) ['HEAP_XMAX_INVALID']
```

`t_xmin` es el XID del `INSERT`, `t_xmax` vale cero y `t_ctid` apunta a sí misma (bloque 0, puntero 1): es la versión más reciente. Lo que **no** dice es si `xid_ins` terminó bien: confirmar no vuelve a la página, porque tiene que ser barato, toque una fila o un millón.

## `pg_xact` y los *hint bits*

La confirmación se anota en `pg_xact` (antes CLOG, *commit log*): un fichero donde cada XID ocupa **2 bits** con su estado (en curso, confirmada, abortada o subconfirmada, para las subtransacciones del capítulo 15). Una página de 8 KB guarda 32.768 transacciones y se cachea en un pequeño búfer de memoria compartida (`transaction_buffers`, 256 kB en mis servidores). Para la visibilidad, confirmar es cambiar esos 2 bits, después de escribir el registro WAL de *commit* (capítulo 4):

```python
print(filas("SELECT pg_xact_status(%s::text::xid8)", xid_ins))  # => [('committed',)]
```

Consultar `pg_xact` por cada tupla de cada escaneo sería caro, así que el primero que lo averigua lo **apunta en la tupla**: son los ***hint bits*** de `t_infomask` (`HEAP_XMIN_COMMITTED`, `HEAP_XMIN_INVALID`, `HEAP_XMAX_COMMITTED`, `HEAP_XMAX_INVALID`). Mira la página antes y después de una lectura que, de paso, pide `xmin`, `xmax` y `ctid` como **columnas de sistema** (existen en toda tabla, aunque `SELECT *` no las muestre):

```python
print([f for *_, f in pagina("cuentas")])  # => [['HEAP_XMAX_INVALID'], ['HEAP_XMAX_INVALID']]
print(filas("SELECT xmin::text::bigint = %s, xmax, ctid::text, id FROM cuentas", xid_ins))  # => [(True, '0', '(0,1)', 1), (True, '0', '(0,2)', 2)]
print([f for *_, f in pagina("cuentas")])  # => [['HEAP_XMIN_COMMITTED', 'HEAP_XMAX_INVALID'], ['HEAP_XMIN_COMMITTED', 'HEAP_XMAX_INVALID']]
```

El `INSERT` dejó `HEAP_XMAX_INVALID` («no hay borrador»), pero no conocía su propio destino. El `SELECT` consultó `pg_xact` y marcó `HEAP_XMIN_COMMITTED`; la próxima lectura no consultará nada. La lógica está en `src/backend/access/heap/heapam_visibility.c` (`SetHintBits` y las funciones `HeapTupleSatisfies*`). Dos consecuencias que sorprenden:

- **Un `SELECT` ensucia páginas.** Poner un *hint bit* modifica la página en el buffer pool (capítulo 3), que acabará en disco. La primera lectura tras una carga masiva escribe; las siguientes, no.
- **Y puede generar WAL.** Los *hint bits* no van al WAL (si se pierden, se recalculan), pero con `data_checksums` (por defecto desde la 18) o `wal_log_hints`, la primera modificación de una página tras un *checkpoint* escribe la página entera en el WAL (*full-page image*, capítulo 4), aunque solo cambie un *hint bit*.

Los *hint bits* son un detalle de implementación: cambian el coste, nunca el resultado.

## Lo que hace un `UPDATE`

Resta 30 a la cuenta 1:

```python
with conn.transaction():
    conn.execute("UPDATE cuentas SET saldo = saldo - 30 WHERE id = 1")
    xid_upd = filas("SELECT pg_current_xact_id()::text::bigint")[0][0]

for lp, xmin, xmax, ctid, flags in pagina("cuentas"):
    print(lp, xmin == xid_upd, xmax == xid_upd, ctid, flags)
```

```text
1 False True (0,3) ['HEAP_XMIN_COMMITTED', 'HEAP_HOT_UPDATED']
2 False False (0,2) ['HEAP_XMIN_COMMITTED', 'HEAP_XMAX_INVALID']
3 True False (0,3) ['HEAP_XMAX_INVALID', 'HEAP_UPDATED', 'HEAP_ONLY_TUPLE']
```

La tupla 1 conserva su saldo de 100; solo cambian su `t_xmax` y su `t_ctid`, que apunta a la tupla 3, una fila completa con saldo 70. Un `UPDATE` es **marcar la versión vieja como borrada e insertar una nueva** (las flags HOT, más abajo). La fila ha cambiado de dirección física:

```python
print(filas("SELECT id, saldo, ctid::text FROM cuentas ORDER BY id"))  # => [(1, 70, '(0,3)'), (2, 50, '(0,2)')]
```

Por eso el `ctid` no identifica una fila de forma estable: cambia con cada `UPDATE` (y con `REPACK`, capítulo 19). Un `WHERE ctid = …` para deduplicar vale dentro de una sentencia, nunca entre dos.

Un `DELETE` es la mitad: pone `t_xmax` y no inserta nada. Y si hace `ROLLBACK`, **la página no se toca**:

```python
try:
    with conn.transaction():
        conn.execute("DELETE FROM cuentas WHERE id = 2")
        xid_del = filas("SELECT pg_current_xact_id()::text::bigint")[0][0]
        raise RuntimeError("me arrepiento")
except RuntimeError:
    pass

print(filas("SELECT pg_xact_status(%s::text::xid8)", xid_del))  # => [('aborted',)]
print(filas("SELECT id, xmax::text::bigint = %s FROM cuentas WHERE id = 2", xid_del))  # => [(2, True)]
```

La fila 2 sigue visible con el `xmax` de una transacción abortada. Un `xmax` distinto de cero **no significa** «borrada»: significa que alguien lo intentó (o que la bloqueó, capítulo 18), y hay que mirar cómo terminó. Así, `ROLLBACK` es tan instantáneo como `COMMIT`: 2 bits en `pg_xact`, y la basura se queda para VACUUM. InnoDB hace lo contrario (capítulo 26): modifica en el sitio y guarda la versión vieja en un *undo log*, así que su `ROLLBACK` deshace recorriendo ese log.

## *Snapshots*

Si A confirma mientras B está a mitad de un informe, B no debe ver de repente los cambios de A. Necesita una foto, un ***snapshot***, con tres datos:

- `xmin`: el XID más antiguo aún en curso. Todo lo anterior había terminado.
- `xmax`: uno más que el último XID terminado. Lo igual o posterior cuenta como en curso. (Así lo define la documentación, *one past the highest completed transaction ID*, y así lo calcula `GetSnapshotData`, en `src/backend/storage/ipc/procarray.c`. No es «el siguiente XID que se asignará»: con dos transacciones abiertas, los XID 25547 y 25548, y ninguna terminada después, la foto es `25547:25547:`. Para la visibilidad da igual, porque lo que no ha terminado es invisible en los dos casos. La documentación antigua de `txid_current_snapshot()` sí decía «primer XID aún no asignado».)
- `xip`: los XID menores que `xmax` que **seguían en curso**: invisibles, aunque confirmen después.

`pg_current_snapshot()` lo muestra como `xmin:xmax:xip1,xip2,…`. A deja una escritura a medias y B, en `REPEATABLE READ`, toma su foto:

```python
conn.execute("CREATE TABLE stock (id int PRIMARY KEY, uds int)")
conn.execute("INSERT INTO stock SELECT g, 10 FROM generate_series(1, 3) g")

a = psycopg.connect(DSN, options=f"-c search_path={ESQUEMA}")
b = psycopg.connect(DSN, options=f"-c search_path={ESQUEMA},public")
b.isolation_level = psycopg.IsolationLevel.REPEATABLE_READ

a.execute("UPDATE stock SET uds = uds - 1 WHERE id = 1")     # sin COMMIT
xid_a = a.execute("SELECT pg_current_xact_id()::text::bigint").fetchone()[0]

foto = b.execute("SELECT pg_current_snapshot()::text").fetchone()[0]
s_xmin, s_xmax, xip = foto.split(":")
xip = {int(x) for x in xip.split(",") if x}
print(xid_a in xip or xid_a >= int(s_xmax))  # => True
print(b.execute("SELECT pg_visible_in_snapshot(%s::text::xid8, pg_current_snapshot())", (xid_a,)).fetchone())  # => (False,)
print(b.execute("SELECT uds FROM stock WHERE id = 1").fetchone())  # => (10,)

a.commit()
print(b.execute("SELECT uds FROM stock WHERE id = 1").fetchone())  # => (10,)
print(conn.execute("SELECT uds FROM stock WHERE id = 1").fetchone())  # => (9,)
```

El XID de A está en `xip` o, si era el más reciente, es mayor o igual que `xmax`: para B no existe. (La foto lleva también los XID de otras transacciones del servidor; por eso no la imprimo.) Cuando A confirma, la conexión en *autocommit* ve el 9, porque cada sentencia toma foto nueva. B sigue viendo 10: en `REPEATABLE READ` la foto se toma en la primera sentencia y dura toda la transacción; en `READ COMMITTED`, cada sentencia toma la suya. Es casi toda la diferencia entre los dos niveles (capítulo 17).

## Las reglas de visibilidad, en Python

Un XID cuenta como «confirmado para mí» si mi foto lo da por terminado **y** `pg_xact` dice que confirmó. Una versión es visible si su creador está confirmado para mí y su borrador no:

```python
def estado(x):
    return conn.execute("SELECT pg_xact_status(%s::text::xid8)", (x,)).fetchone()[0]

def confirmada_para_mi(x, foto):
    s_xmin, s_xmax, xip = foto
    terminada_en_la_foto = x < s_xmin or (x < s_xmax and x not in xip)
    return terminada_en_la_foto and estado(x) == "committed"

def visible(xmin, xmax, foto):
    if not confirmada_para_mi(xmin, foto):
        return False                       # creada por alguien que no veo
    return xmax == 0 or not confirmada_para_mi(xmax, foto)

foto_b = (int(s_xmin), int(s_xmax), xip)
mias = [f"(0,{lp})" for lp, xmin, xmax, _, _ in pagina("stock") if visible(xmin, xmax, foto_b)]
de_b = [r[0] for r in b.execute("SELECT ctid::text FROM stock ORDER BY ctid")]
print(mias == de_b, de_b)  # => True ['(0,1)', '(0,2)', '(0,3)']
```

La regla elige las mismas versiones que el servidor: la vieja de la fila 1, `(0,1)`, porque su borrador no había terminado en la foto de B. Una foto nueva elegiría la `(0,4)`. La función real, `HeapTupleSatisfiesMVCC` en `heapam_visibility.c`, añade tres cosas:

1. **Las escrituras propias.** Una transacción ve sus cambios sin confirmar, y un número de comando por tupla (`cmin`/`cmax`, en `t_field3`) evita que una sentencia vea lo que ella misma está escribiendo (un `INSERT … SELECT` sobre la misma tabla no se lee a sí mismo).
2. **Los *hint bits*:** los mira antes de consultar `pg_xact` y los pone después.
3. **Un `xmax` que solo bloquea:** `SELECT … FOR UPDATE` también escribe en `t_xmax`, con una flag que lo dice (capítulo 18).

Y el *snapshot* decide qué versión ves, pero también **impide borrar las que podría necesitar**: mientras B viva, `(0,1)` no se puede limpiar. Un `BEGIN` olvidado en `REPEATABLE READ`, o una sesión `idle in transaction` que ya escribió (y tiene XID), frenan la limpieza de toda la base de datos (capítulo 19). En `READ COMMITTED`, una que solo leyó no: su foto murió con la sentencia.

```python
b.rollback()
a.close()
b.close()
```

## El coste de que un `UPDATE` sea un `INSERT`

Cada `UPDATE` copia la fila entera (salvo los valores TOAST que no cambian, capítulo 2), y como la versión nueva tiene otra dirección, **cada índice de la tabla necesita una entrada nueva**, aunque su columna no haya cambiado. Con ocho índices, un contador cuesta nueve escrituras: es la **amplificación de escritura** de PostgreSQL (capítulo 7). Y el `UPDATE` que no cambia nada **también** crea versión:

```python
antes = filas("SELECT ctid::text FROM cuentas WHERE id = 2")[0][0]
conn.execute("UPDATE cuentas SET saldo = saldo WHERE id = 2")
print(antes, filas("SELECT ctid::text FROM cuentas WHERE id = 2")[0][0])  # => (0,2) (0,4)
```

PostgreSQL no compara la fila vieja con la nueva para ahorrarse la escritura. SQLAlchemy solo emite el `UPDATE` si algo cambió (capítulo 15 de *SQLAlchemy y Pydantic*); un `save()` de Django «por si acaso» en un bucle deja una tupla muerta por vuelta.

## *HOT updates*

El atajo se llama ***Heap-Only Tuple*** (HOT). Si **ninguna columna indexada cambia de valor** (desde la 16, los índices que solo resumen, como BRIN, no cuentan) y **la versión nueva cabe en la misma página**, la nueva no recibe entradas de índice. Los índices siguen apuntando a la cabeza de la cadena (`HEAP_HOT_UPDATED`), y quien llega por ellos sigue los `t_ctid` dentro de la página hasta su versión (`HEAP_ONLY_TUPLE`). Es lo que viste en `cuentas`, porque `saldo` no está indexada. La condición compara **valores**, no la lista del `SET`: el `UPDATE` completo de un `save()` de Django puede ser HOT.

Para medirlo, una base de datos propia (verás por qué) con una fila, un índice sobre `etiqueta` y 401 `UPDATE` que no cambian columnas indexadas:

```python
from psycopg.conninfo import make_conninfo

conn.execute("DROP DATABASE IF EXISTS c16_hot WITH (FORCE)")
conn.execute("CREATE DATABASE c16_hot")
hot = psycopg.connect(make_conninfo(DSN, dbname="c16_hot"), autocommit=True)
hot.execute("CREATE EXTENSION pageinspect")
hot.execute("CREATE TABLE t (id int PRIMARY KEY, n int, etiqueta text)")
hot.execute("CREATE INDEX ON t (etiqueta)")
hot.execute("INSERT INTO t VALUES (1, 0, 'a')")

def contadores():
    hot.execute("SELECT pg_stat_force_next_flush()")
    return hot.execute("SELECT n_tup_upd, n_tup_hot_upd FROM pg_stat_user_tables "
                       "WHERE relname = 't'").fetchone()

for _ in range(400):
    hot.execute("UPDATE t SET n = n + 1 WHERE id = 1")
hot.execute("UPDATE t SET etiqueta = etiqueta WHERE id = 1")   # mismo valor: HOT

upd, hot_upd = contadores()
print(upd, hot_upd >= 395)  # => 401 True
print(hot.execute("SELECT count(*) < 5 FROM bt_page_items('t_pkey', 1)").fetchone())  # => (True,)
```

En mis ejecuciones salen casi siempre 401 HOT de 401, una sola página y **una sola entrada** en la clave primaria; alguna vez, 399 (enseguida verás por qué). Pero 401 versiones de unos 40 bytes no caben en 8 KB.

## *Pruning*: limpiar sin VACUUM

Las versiones viejas de una cadena HOT que ya nadie puede ver se quitan **sin tocar los índices**, porque ninguno apunta a ellas. Es el ***pruning***: cuando una consulta lee una página con poco espacio libre (menos del 10 % o de lo que reserva el `fillfactor`, lo que sea mayor; `heap_page_prune_opt` en `src/backend/access/heap/pruneheap.c`), la limpia en el acto. Los punteros de línea:

```python
tipos = {0: "unused", 1: "normal", 2: "redirect", 3: "dead"}
cuenta = hot.execute("SELECT lp_flags, count(*) FROM heap_page_items(get_raw_page('t', 0)) "
                     "GROUP BY 1 ORDER BY 1").fetchall()
print({tipos[f]: n for f, n in cuenta}["redirect"])  # => 1
print(sum(n for f, n in cuenta if f == 1) < 401)  # => True
```

```text
{'unused': 97, 'normal': 70, 'redirect': 1}
```

(La cuenta habitual, igual en la 19 y la 18.) El *pruning* ha borrado las versiones muertas y compactado la página, ha dejado sus punteros como `unused` para reutilizarlos y ha convertido el `lp` 1, al que apunta el índice, en una **redirección** a la primera versión viva. Lo `normal` son las versiones recientes, que se limpiarán cuando la página vuelva a llenarse.

El *pruning* es oportunista. Solo quita lo que **ninguna** transacción puede ver, y el horizonte lo marca la transacción más antigua de la base de datos (y cosas de todo el servidor, como los *slots* de replicación, capítulo 22): por eso uso una base propia, donde no estorban las transacciones de otros capítulos. Y necesita la página para él solo; si otro proceso la tiene fijada en ese instante (el *background writer* escribiéndola, capítulo 3), se la salta, la versión nueva no cabe y se va a otra página, sin HOT. De ahí los 399 ocasionales. Ahora, 400 `UPDATE` que sí cambian la columna indexada. Para que el resultado no dependa de cuándo pase el *pruning*, otra conexión mantiene abierta una transacción `REPEATABLE READ` con su *snapshot* ya tomado: mientras exista, ninguna versión vieja es invisible para todos y nada se puede limpiar (es justo el efecto de una transacción larga, capítulo 19):

```python
lector = psycopg.connect(make_conninfo(DSN, dbname="c16_hot"))
lector.execute("BEGIN ISOLATION LEVEL REPEATABLE READ")
lector.execute("SELECT count(*) FROM t")   # toma el snapshot

for i in range(400):
    hot.execute("UPDATE t SET etiqueta = %s WHERE id = 1", (f"e{i}",))

upd2, hot_upd2 = contadores()
print(upd2 - upd, hot_upd2 - hot_upd)  # => 400 0
print(hot.execute("SELECT pg_relation_size('t') > 8192").fetchone())  # => (True,)
print(hot.execute("SELECT count(*) > 1 FROM bt_page_items('t_pkey', 1)").fetchone())  # => (True,)

lector.rollback()
lector.close()
hot.close()
conn.execute("DROP DATABASE c16_hot WITH (FORCE)")
```

Ninguno es HOT: cada versión pide entradas en **los dos** índices (también en la clave primaria, aunque `id` no cambie) y la tabla crece. (El número de entradas varía entre versiones por la *bottom-up deletion* del B-tree, capítulo 6.) Para producción:

- **Compara `n_tup_hot_upd` con `n_tup_upd`** en `pg_stat_user_tables`. Una proporción baja delata columnas indexadas que cambian o páginas llenas.
- **Cada índice puede impedir HOT.** Un índice sobre `updated_at` «por si acaso» hace no HOT todos los `UPDATE` de la tabla.
- **El *pruning* no sustituye a VACUUM:** no sale de la página ni limpia los índices. En la 19, eso sí, un escaneo normal ya puede marcar una página como *all-visible* en el *visibility map* (capítulo 7), algo que antes hacían VACUUM y `COPY … FREEZE`.

```python
conn.execute(f"DROP SCHEMA {ESQUEMA} CASCADE")
conn.close()
```

## Resumen

- PostgreSQL no sobrescribe filas: cada cambio crea una **versión**, con `t_xmin` (creador), `t_xmax` (borrador o bloqueador) y `t_ctid` (siguiente versión).
- Los XID son de 32 bits (también en la 19) y solo se asignan al escribir. `pg_xact` guarda 2 bits por XID: `COMMIT` y `ROLLBACK` no tocan las tuplas.
- Los ***hint bits*** cachean ese estado en la tupla: un `SELECT` puede ensuciar páginas y, con *checksums*, generar WAL.
- Un ***snapshot*** es `xmin:xmax:xip`. Una versión es visible si su creador está confirmado para tu foto y su borrador no. Una foto por sentencia en `READ COMMITTED`, una por transacción en `REPEATABLE READ`.
- Un `UPDATE` es un `DELETE` más un `INSERT`: cambia el `ctid`, copia la fila y toca todos los índices. Uno sin cambios también crea versión.
- Un ***HOT update*** (sin cambios en columnas indexadas y con sitio en la página) no toca los índices, y el ***pruning*** limpia esas cadenas al leer la página. Solo se quita lo que nadie puede ver.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero ve que una fila tiene <code>xmax = 48213</code> y concluye que está borrada, «pero sigue saliendo en los <code>SELECT</code>: un bug de PostgreSQL». ¿Qué tres explicaciones hay?</summary>

Un `xmax` distinto de cero solo dice que una transacción escribió en ese campo:

1. **Abortó.** Su `DELETE` o `UPDATE` hizo `ROLLBACK`, como con la cuenta 2: `pg_xact_status` devuelve `aborted` y la fila sigue viva.
2. **Sigue en curso, o confirmó después de tu *snapshot*.** Para ti no está confirmada; una sesión con una foto posterior ya no verá la fila.
3. **Solo bloqueó.** `SELECT … FOR UPDATE` o la comprobación de una clave foránea apuntan su XID en `t_xmax` con `HEAP_XMAX_LOCK_ONLY` (capítulo 18).

`heap_tuple_infomask_flags` delata el tercer caso; `pg_xact_status`, el primero.
</details>

<details class="ej" markdown="1">
<summary>2. En <code>sesiones(id uuid PRIMARY KEY, usuario_id int, ultimo_acceso timestamptz, datos jsonb)</code>, con un índice sobre <code>ultimo_acceso</code>, cada petición hace <code>UPDATE sesiones SET ultimo_acceso = now() WHERE id = …</code>. ¿Cuántos <code>UPDATE</code> son HOT? Propón cambios.</summary>

Ninguno: `ultimo_acceso` está indexada y cambia en cada `UPDATE`. Repitiendo el experimento del capítulo con 100 filas y un `UPDATE` por fila, `pg_stat_user_tables` da `n_tup_upd = 100` y `n_tup_hot_upd = 0`. Opciones:

- **Quitar el índice** si solo sirve a un trabajo nocturno de limpieza, o particionar por tiempo (capítulo 24).
- **Un BRIN**, que desde la 16 no impide HOT (mide cuánto filtra).
- **Sacar la columna caliente** a una tabla estrecha, para no copiar el `jsonb` en cada versión.
- **Actualizar menos:** `… AND ultimo_acceso < now() - interval '1 minute'` deja casi todas las peticiones sin versión nueva.

</details>

<details class="ej" markdown="1">
<summary>3. Una tabla de colas <code>trabajos</code> con 2.000 filas ocupa 3 GB y cada <code>SELECT … WHERE estado = 'pendiente'</code> es más lento cada día, aunque autovacuum se ejecuta. En <code>pg_stat_activity</code> hay una sesión <code>idle in transaction</code> desde hace nueve días. ¿Qué relación hay?</summary>

Si esa transacción tiene un *snapshot*, su `xmin` es de hace nueve días y marca el **horizonte**: ninguna versión borrada después puede eliminarse, ni por *pruning* ni por VACUUM, porque según las reglas de visibilidad esa transacción podría necesitarla.

En una cola, cada cambio de estado deja una versión muerta: las páginas se llenan, el índice sobre `estado` acumula entradas hacia versiones muertas y cada `SELECT` descarta miles de tuplas para devolver unas pocas. Autovacuum se ejecuta, pero no puede quitar nada.

Lo inmediato es terminar la sesión (`pg_terminate_backend(pid)`); lo preventivo, `idle_in_transaction_session_timeout` (capítulo 21) y alertas sobre `now() - xact_start`. VACUUM recuperará el espacio para reutilizarlo, pero devolver los 3 GB al sistema operativo exige reescribir la tabla: `REPACK (CONCURRENTLY)` en la 19, sin cortar el servicio, o `VACUUM FULL`, que la bloquea mientras dura (capítulo 19).
</details>
