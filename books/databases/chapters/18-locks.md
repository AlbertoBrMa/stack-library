# Bloqueos

Una migración que añade una columna a `pedidos` tarda milisegundos en pruebas, pero en producción deja la API dos minutos sin responder: todas las peticiones que tocan `pedidos` se cuelgan. No había ninguna consulta pesada; solo un informe lento leyendo y una cola de bloqueos que puso a todos detrás de la migración.

MVCC (capítulo 16) evita que lectores y escritores se bloqueen, pero dos escritores sobre la misma fila tienen que turnarse, y cambiar la estructura de una tabla exige que nadie la use. Vas a ver los bloqueos de tabla y su matriz de conflictos (calculada contra el servidor), qué toma cada orden, los bloqueos de fila guardados en la propia tupla, `NOWAIT` y `SKIP LOCKED`, las colas de espera, los *deadlocks*, los *advisory locks* y cómo observarlo todo con `pg_locks`, `pg_stat_activity`, `log_lock_waits` y `pg_stat_lock` (nueva en la 19). Cómo pide `FOR UPDATE` el ORM está en el capítulo 16 de *SQLAlchemy y Pydantic* y en el 11 de *Django por dentro*; los bloqueos de cada `ALTER TABLE`, a fondo, en el capítulo 23.

## El banco de pruebas

Cada conexión de prueba lleva un `lock_timeout`, para que ninguna espera dure más de lo previsto, y `espera()` sondea `pg_stat_activity` hasta que un proceso está esperando un bloqueo:

```python
import os
import threading
import time
import psycopg

DSN = os.environ.get("LIBRO_PG_DSN", "postgresql://postgres:libro@127.0.0.1:55433/libro")
conn = psycopg.connect(DSN, autocommit=True)
ESQUEMA = "c18"
conn.execute(f"DROP SCHEMA IF EXISTS {ESQUEMA} CASCADE")
conn.execute(f"CREATE SCHEMA {ESQUEMA}")
conn.execute("CREATE EXTENSION IF NOT EXISTS pageinspect SCHEMA public")
conn.execute(f"SET search_path = {ESQUEMA}, public")

def filas(sql, *params):
    return conn.execute(sql, params).fetchall()

def nueva(lock_timeout="5s", **ajustes):
    extra = "".join(f" -c {k}={v}" for k, v in ajustes.items())
    return psycopg.connect(DSN, options=f"-c search_path={ESQUEMA},public "
                                        f"-c lock_timeout={lock_timeout}{extra}")

def espera(pid):
    for _ in range(250):
        if filas("SELECT wait_event_type FROM pg_stat_activity WHERE pid = %s", pid)[0][0] == "Lock":
            return True
        time.sleep(0.02)
    return False

conn.execute("CREATE TABLE pedidos (id int PRIMARY KEY, estado text)")
conn.execute("INSERT INTO pedidos SELECT g, 'nuevo' FROM generate_series(1, 5) g")
```

## Los bloqueos de tabla y su matriz

Toda sentencia pide antes un **bloqueo de tabla** (un *heavyweight lock* del gestor de bloqueos, `src/backend/storage/lmgr/README`). No protege las filas, eso es cosa de MVCC, sino la **existencia y la estructura** de la tabla. Hay ocho modos y una matriz de conflictos, que se puede calcular: A toma un modo y B intenta otro con `NOWAIT`, que falla en el acto en lugar de esperar:

```python
MODOS = ["ACCESS SHARE", "ROW SHARE", "ROW EXCLUSIVE", "SHARE UPDATE EXCLUSIVE",
         "SHARE", "SHARE ROW EXCLUSIVE", "EXCLUSIVE", "ACCESS EXCLUSIVE"]

def matriz(modos, bloquear):
    a, b = nueva(), nueva()
    resultado = []
    for m1 in modos:
        fila = ""
        for m2 in modos:
            bloquear(a, m1, nowait=False)
            try:
                bloquear(b, m2, nowait=True)
                fila += "."
            except psycopg.errors.LockNotAvailable:
                fila += "X"
            b.rollback()
            a.rollback()
        resultado.append(fila)
    a.close(); b.close()
    return resultado

def de_tabla(c, modo, nowait):
    c.execute(f"LOCK TABLE pedidos IN {modo} MODE" + (" NOWAIT" if nowait else ""))

for fila, modo in zip(matriz(MODOS, de_tabla), MODOS):
    print(fila, modo)
```

```text
.......X ACCESS SHARE
......XX ROW SHARE
....XXXX ROW EXCLUSIVE
...XXXXX SHARE UPDATE EXCLUSIVE
..XX.XXX SHARE
..XXXXXX SHARE ROW EXCLUSIVE
.XXXXXXX EXCLUSIVE
XXXXXXXX ACCESS EXCLUSIVE
```

```python
print(matriz(MODOS, de_tabla)[4])  # => ..XX.XXX
```

Es la matriz de la documentación, sacada del servidor. Tres lecturas:

- **`ACCESS SHARE`** (`SELECT`) solo choca con **`ACCESS EXCLUSIVE`**, el de los cambios de estructura.
- **`ROW EXCLUSIVE`** (`INSERT`, `UPDATE`, `DELETE`) no choca consigo mismo, porque las filas se coordinan aparte; sí con `SHARE`, el de `CREATE INDEX`, que por eso bloquea las escrituras (de ahí `CONCURRENTLY`, capítulo 23).
- **`SHARE UPDATE EXCLUSIVE`** (VACUUM, ANALYZE, `CREATE INDEX CONCURRENTLY`) choca consigo mismo, pero deja leer y escribir.

## Qué toma cada orden

Ejecuta cada sentencia en una transacción abierta y mira en `pg_locks` qué modos tiene esa conexión sobre `pedidos`:

```python
conn.execute("CREATE TABLE lineas (id int PRIMARY KEY, pedido int)")

def toma(sql):
    c = nueva()
    c.execute(sql)
    modos = [m for (m,) in filas("SELECT mode FROM pg_locks WHERE pid = %s AND "
                                 "relation = 'pedidos'::regclass ORDER BY mode", c.info.backend_pid)]
    c.rollback(); c.close()
    return modos

print(toma("SELECT * FROM pedidos"))  # => ['AccessShareLock']
print(toma("SELECT * FROM pedidos FOR UPDATE"))  # => ['RowShareLock']
print(toma("UPDATE pedidos SET estado = 'x'"))  # => ['RowExclusiveLock']
print(toma("CREATE INDEX ON pedidos (estado)"))  # => ['ShareLock']
print(toma("ALTER TABLE pedidos ALTER COLUMN estado SET STATISTICS 500"))  # => ['ShareUpdateExclusiveLock']
print(toma("ALTER TABLE lineas ADD FOREIGN KEY (pedido) REFERENCES pedidos"))  # => ['AccessShareLock', 'RowShareLock', 'ShareRowExclusiveLock']
print(toma("ALTER TABLE pedidos ADD COLUMN nota text"))  # => ['AccessExclusiveLock']
```

La clave foránea toma `SHARE ROW EXCLUSIVE` sobre la tabla referenciada (impide escrituras mientras valida, pero no lecturas) y, al validar, lee las filas. `ADD COLUMN` toma `ACCESS EXCLUSIVE`, el modo que choca con todo, **aunque sea instantáneo** (sin reescritura desde la 11, capítulo 23). Ese es el problema de la migración del martes, y no es su duración: es la espera.

Los bloqueos débiles se guardan, si caben, en una caché de cada proceso, el ***fast path*** (`fastpath = true` en `pg_locks`); el resto, en una tabla compartida de tamaño fijo, proporcional a `max_locks_per_transaction` (128 en la 19, con una asignación distinta de la de versiones anteriores). Una consulta sobre miles de particiones toma un bloqueo por partición y puede agotarla (`out of shared memory`).

## Los bloqueos de fila viven en la tupla

`SELECT … FOR UPDATE` sale arriba como `RowShareLock`, pero ese es el bloqueo de **tabla**. Uno por fila en memoria compartida agotaría la memoria con un `UPDATE` de diez millones de filas, así que el de fila se guarda **en la propia tupla**, en `t_xmax` (capítulo 16), con flags que dicen «solo es un bloqueo»:

```python
def flags_fila(lp):
    return filas("SELECT (heap_tuple_infomask_flags(t_infomask, t_infomask2)).raw_flags "
                 "FROM heap_page_items(get_raw_page('pedidos', 0)) WHERE lp = %s", lp)[0][0]

c = nueva()
c.execute("SELECT * FROM pedidos WHERE id = 1 FOR NO KEY UPDATE")
xid = int(c.execute("SELECT pg_current_xact_id()::text").fetchone()[0])
print(int(filas("SELECT t_xmax::text FROM heap_page_items(get_raw_page('pedidos', 0)) WHERE lp = 1")[0][0]) == xid)  # => True
print(filas("SELECT count(*) FROM pg_locks WHERE pid = %s AND locktype = 'tuple'", c.info.backend_pid))  # => [(0,)]
print(sorted(set(flags_fila(1)) & {"HEAP_XMAX_LOCK_ONLY", "HEAP_XMAX_EXCL_LOCK", "HEAP_XMAX_KEYSHR_LOCK"}))  # => ['HEAP_XMAX_EXCL_LOCK', 'HEAP_XMAX_LOCK_ONLY']
c.rollback(); c.close()
```

`t_xmax` es el XID del bloqueador, `pg_locks` no tiene entrada de fila y `HEAP_XMAX_LOCK_ONLY` hace que la regla de visibilidad ignore ese `xmax`. El precio: **bloquear una fila escribe en la página** (y genera WAL), como un `UPDATE` pequeño. Si dos transacciones bloquean la misma fila en modo compartido, como en `t_xmax` solo cabe un XID, PostgreSQL crea un ***multixact***, un identificador de grupo con sus miembros en `pg_multixact`:

```python
c1, c2 = nueva(), nueva()
c1.execute("SELECT * FROM pedidos WHERE id = 1 FOR SHARE")
c2.execute("SELECT * FROM pedidos WHERE id = 1 FOR SHARE")
print("HEAP_XMAX_IS_MULTI" in flags_fila(1))  # => True
mxid = filas("SELECT t_xmax FROM heap_page_items(get_raw_page('pedidos', 0)) WHERE lp = 1")[0][0]
print(filas("SELECT mode FROM pg_get_multixact_members(%s)", mxid))  # => [('sh',), ('sh',)]
c1.rollback(); c2.rollback()
```

Los *multixacts* tienen su propio contador de 32 bits y su *wraparound*, que vigila VACUUM (capítulo 19); en la 19, sus miembros pasan a 64 bits y `pg_get_multixact_stats()` dice cuántos hay. Las claves foráneas generan muchos.

## Los cuatro modos de fila y las claves foráneas

La matriz de los bloqueos de fila, con la misma función:

```python
def de_fila(c, modo, nowait):
    c.execute(f"SELECT 1 FROM pedidos WHERE id = 2 {modo}" + (" NOWAIT" if nowait else ""))

MODOS_FILA = ["FOR KEY SHARE", "FOR SHARE", "FOR NO KEY UPDATE", "FOR UPDATE"]
print(matriz(MODOS_FILA, de_fila))  # => ['...X', '..XX', '.XXX', 'XXXX']
```

Hay dos pares, y cada par existe por las claves foráneas:

- `FOR UPDATE` lo toman `DELETE` y los `UPDATE` que cambian una columna de una clave única o primaria. `FOR NO KEY UPDATE`, el resto de `UPDATE`.
- `FOR KEY SHARE` lo toma la comprobación de una clave foránea sobre la fila padre: «que no desaparezca ni cambie su clave mientras inserto un hijo que la apunta».

La matriz dice que `FOR KEY SHARE` y `FOR NO KEY UPDATE` **no chocan**. Así, insertar líneas de un pedido no impide cambiar el estado de ese pedido a la vez:

```python
conn.execute("ALTER TABLE lineas ADD FOREIGN KEY (pedido) REFERENCES pedidos")
a, b = nueva(), nueva(lock_timeout="200ms")
a.execute("INSERT INTO lineas VALUES (1, 1)")                    # FOR KEY SHARE sobre el pedido 1
print(b.execute("UPDATE pedidos SET estado = 'pagado' WHERE id = 1").rowcount)  # => 1
b.rollback()
try:
    b.execute("UPDATE pedidos SET id = 100 WHERE id = 1")      # cambia la clave
except psycopg.errors.LockNotAvailable as e:
    print(e.sqlstate, e.diag.message_primary)  # => 55P03 canceling statement due to lock timeout
b.rollback(); a.rollback()
a.close(); b.close()
```

Si revisas código o SQL generado, usa `FOR NO KEY UPDATE` cuando no vayas a cambiar la clave: `FOR UPDATE` bloquea también a quien inserta hijos de esa fila. (En SQLAlchemy, `with_for_update(key_share=True)`; en Django, `select_for_update(no_key=True)`.)

## `NOWAIT` y `SKIP LOCKED`

Quien pide una fila bloqueada **espera**, pero no sobre la fila: lee el XID de `t_xmax` y espera el bloqueo de **esa transacción** (`transactionid`, modo `ShareLock`), que su dueña retiene en exclusiva hasta terminar. Dos alternativas:

- **`NOWAIT`**: falla en el acto con `55P03` (`could not obtain lock on row in relation …`). Sirve para responder «ocupado» en lugar de colgar la petición.
- **`SKIP LOCKED`**: salta las filas bloqueadas como si no existieran. Es la base de las colas de trabajos en PostgreSQL:

```python
conn.execute("CREATE TABLE trabajos (id int PRIMARY KEY, estado text)")
conn.execute("INSERT INTO trabajos SELECT g, 'pendiente' FROM generate_series(1, 3) g")
TOMAR = ("SELECT id FROM trabajos WHERE estado = 'pendiente' "
         "ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED")
w1, w2 = nueva(), nueva()
print(w1.execute(TOMAR).fetchone(), w2.execute(TOMAR).fetchone())  # => (1,) (2,)
w1.rollback(); w2.rollback()
w1.close(); w2.close()
```

Cada *worker* toma un trabajo distinto sin esperar. La vista de `SKIP LOCKED` es incoherente a propósito (faltan filas), así que solo sirve para repartir trabajo. Si el *worker* muere, su transacción aborta y el trabajo queda libre.

## Colas de espera: el `ALTER TABLE` que bloquea a todos

Ahora la migración del martes. A es el informe lento, con un `ACCESS SHARE` en `pedidos`. B es la migración, que pide `ACCESS EXCLUSIVE` y espera a A. C es una petición normal de la API, que solo quiere `ACCESS SHARE`, compatible con lo que tiene A:

```python
a = nueva()
b = nueva(lock_timeout="5s")
c = nueva(lock_timeout="5s")
a.execute("SELECT count(*) FROM pedidos").fetchone()            # el informe, sin terminar
res = {}
migracion = threading.Thread(target=lambda: res.update(
    b=b.execute("ALTER TABLE pedidos ADD COLUMN nota text").statusmessage))
migracion.start()
print(espera(b.info.backend_pid))  # => True
peticion = threading.Thread(target=lambda: res.update(c=c.execute("SELECT count(*) FROM pedidos").fetchone()))
peticion.start()
print(espera(c.info.backend_pid))  # => True

pids = {a.info.backend_pid: "A", b.info.backend_pid: "B", c.info.backend_pid: "C"}
for pid, modo, concedido in filas("SELECT pid, mode, granted FROM pg_locks WHERE relation = 'pedidos'::regclass "
                                  "ORDER BY granted DESC, mode"):
    print(pids[pid], modo, concedido)
print([pids[p] for p in filas("SELECT pg_blocking_pids(%s)", c.info.backend_pid)[0][0]])  # => ['B']

a.commit()
migracion.join(); b.commit()
peticion.join(); c.commit()
print(res)  # => {'b': 'ALTER TABLE', 'c': (5,)}
for x in (a, b, c):
    x.close()
```

```text
A AccessShareLock True
C AccessShareLock False
B AccessExclusiveLock False
```

C espera **aunque su bloqueo es compatible con el de A**, y `pg_blocking_pids` culpa a B, que no tiene nada concedido. Es por **equidad**: si C pudiera colarse porque es compatible con A, un flujo continuo de lecturas dejaría a la migración esperando para siempre. La cola es estricta: quien espera bloquea a todos los que llegan detrás y chocan con él. Un informe de dos minutos más un `ALTER TABLE` instantáneo son dos minutos de API parada, con el pool lleno de peticiones en espera.

La defensa: **que la migración no espere**. Con un `lock_timeout` corto antes del `ALTER TABLE` (`SET lock_timeout = '2s'`, o menos si tu API no aguanta dos segundos de cola), si no consigue el bloqueo falla, la cola se deshace y se reintenta luego (capítulo 23).

## *Deadlocks*

A bloquea la fila 1 y luego quiere la 2; B tiene la 2 y quiere la 1. Ninguno puede avanzar. PostgreSQL no comprueba esto en cada espera, que sería caro: cuando un proceso lleva `deadlock_timeout` esperando (1 s por defecto), ejecuta el detector (`src/backend/storage/lmgr/deadlock.c`), que recorre el grafo «quién espera a quién» buscando un ciclo. Si lo encuentra, aborta **la transacción que hizo la comprobación**. Para que el ejemplo sea determinista, A tiene un `deadlock_timeout` largo y B uno corto, así que el detector lo ejecuta B:

```python
a = nueva(lock_timeout="8s", deadlock_timeout="10s")
b = nueva(lock_timeout="8s", deadlock_timeout="100ms")
a.execute("UPDATE pedidos SET estado = 'a' WHERE id = 1")
b.execute("UPDATE pedidos SET estado = 'b' WHERE id = 2")
res = {}
hilo = threading.Thread(target=lambda: res.update(
    a=a.execute("UPDATE pedidos SET estado = 'a' WHERE id = 2").rowcount))
hilo.start()
print(espera(a.info.backend_pid))  # => True
print(filas("SELECT locktype, mode FROM pg_locks WHERE pid = %s AND NOT granted", a.info.backend_pid))  # => [('transactionid', 'ShareLock')]
try:
    b.execute("UPDATE pedidos SET estado = 'b' WHERE id = 1")
except psycopg.errors.DeadlockDetected as e:
    print(e.sqlstate, e.diag.message_primary)  # => 40P01 deadlock detected
    print(e.diag.message_detail.splitlines()[0].split(" waits for ")[1].split(" on ")[0])  # => ShareLock
    b.rollback()
hilo.join()
a.commit()
print(res, filas("SELECT estado FROM pedidos WHERE id IN (1, 2) ORDER BY id"))  # => {'a': 1} [('a',), ('a',)]
a.close(); b.close()
```

El detalle dice algo como `Process 1010 waits for ShareLock on transaction 12396; blocked by process 1009.`, más la línea simétrica. B aborta, suelta la fila 2 y A termina. Un `deadlock_timeout` menor no lo arregla, solo lo detecta antes: se arregla bloqueando **siempre en el mismo orden** (`ORDER BY id` en el `FOR UPDATE`), y `40P01` se reintenta como `40001` (capítulo 17).

## *Advisory locks*

Para proteger algo que no es una fila («una sola facturación a la vez»), los ***advisory locks*** son bloqueos sobre un número elegido por ti, en el mismo gestor de bloqueos; el significado lo pone la aplicación.

```python
a, b = nueva(), nueva()
print(a.execute("SELECT pg_try_advisory_lock(42)").fetchone(), b.execute("SELECT pg_try_advisory_lock(42)").fetchone())  # => (True,) (False,)
a.commit(); b.commit()
mios = [a.info.backend_pid, b.info.backend_pid]  # el servidor es compartido: solo mis dos sesiones
ADVISORY = "SELECT locktype, objid, mode, pid = %s FROM pg_locks WHERE locktype = 'advisory' AND pid = ANY(%s)"
print(filas(ADVISORY, a.info.backend_pid, mios))  # => [('advisory', 42, 'ExclusiveLock', True)]
print(b.execute("SELECT pg_try_advisory_xact_lock(42)").fetchone())  # => (False,)
b.rollback()
a.execute("SELECT pg_advisory_unlock(42)"); a.commit()
print(b.execute("SELECT pg_try_advisory_xact_lock(42)").fetchone())  # => (True,)
b.commit()
print(filas("SELECT count(*) FROM pg_locks WHERE locktype = 'advisory' AND pid = ANY(%s)", mios))  # => [(0,)]
a.close(); b.close()
```

Hay dos sabores, y la diferencia importa:

- **De sesión** (`pg_advisory_lock`, `pg_try_advisory_lock`): sobreviven al `COMMIT` (A lo sigue teniendo) y duran hasta `pg_advisory_unlock` o hasta que se cierra la conexión.
- **De transacción** (`pg_advisory_xact_lock`, `pg_try_advisory_xact_lock`): se sueltan solos al terminar la transacción. El de B desapareció en su `COMMIT`.

Con un pool, los de sesión son peligrosos: olvidar soltarlo devuelve la conexión al pool con el bloqueo puesto. Con PgBouncer en modo transacción, tus transacciones pueden ir por conexiones distintas del servidor (capítulo 21). Regla práctica: **de transacción**, y la variante `try` si no quieres esperar.

## Observar los bloqueos

Las herramientas, resumidas:

- **`pg_locks`**: una fila por bloqueo concedido o en espera (`granted = false`), con su `locktype` (`relation`, `transactionid`, `tuple`, `advisory`…), modo y `pid`. Los bloqueos de fila no aparecen, salvo los de quien espera.
- **`pg_stat_activity`**: `wait_event_type = 'Lock'` y `wait_event` (`relation`, `transactionid`, `tuple`…) dicen qué está esperando cada sesión; `xact_start` y `state = 'idle in transaction'`, quién retiene.
- **`pg_blocking_pids(pid)`**: quién bloquea a quién, incluida la cola (como C bloqueada por B). Su consulta habitual: `SELECT pid, pg_blocking_pids(pid), wait_event, query FROM pg_stat_activity WHERE wait_event_type = 'Lock'`.
- **`log_lock_waits`**: escribe en el log cuando una espera supera `deadlock_timeout`. En la 19 está **activado por defecto** (antes no). En el log del servidor de la 19, la espera de un ejemplo como el de abajo deja:

```text
LOG:  process 1079 still waiting for ShareLock on transaction 12688 after 100.041 ms
DETAIL:  Process holding the lock: 1078. Wait queue: 1079.
CONTEXT:  waiting for ShareLock on transaction 12688
	while updating tuple (0,3) in relation "pedidos"
LOG:  process 1079 acquired ShareLock on transaction 12688 after 327.170 ms
```

- **`log_lock_failures`** (18): registra los fallos de `NOWAIT`; desactivado por defecto.
- **`pg_stat_lock`** (19): estadísticas acumuladas de todo el servidor por tipo de bloqueo: `waits` y `wait_time` (solo cuentan las esperas que superaron `deadlock_timeout` y acabaron consiguiendo el bloqueo) y `fastpath_exceeded` (veces que se llenó el *fast path*). Como es global y el servidor es compartido, compruebo diferencias, y solo en la 19:

```python
if conn.info.server_version >= 190000:
    antes = dict(filas("SELECT locktype, waits FROM pg_stat_lock"))
    a, b = nueva(), nueva(deadlock_timeout="100ms")
    a.execute("UPDATE pedidos SET estado = 'x' WHERE id = 3")
    hilo = threading.Thread(target=lambda: b.execute("UPDATE pedidos SET estado = 'y' WHERE id = 3"))
    hilo.start()
    espera(b.info.backend_pid)
    time.sleep(0.3)                                    # más que su deadlock_timeout
    a.commit(); hilo.join(); b.commit()
    b.execute("SELECT pg_stat_force_next_flush()"); b.commit()
    b.execute("SELECT 1"); b.commit()                  # vuelca sus estadísticas
    despues = dict(filas("SELECT locktype, waits FROM pg_stat_lock"))
    print("transactionid", despues["transactionid"] - antes["transactionid"] >= 1)
    a.close(); b.close()
```

```text
transactionid True
```

`pg_stat_lock` responde sin procesar el log a «¿esperamos más que la semana pasada, y qué?»: `transactionid`, filas calientes; `relation`, DDL; `fastpath_exceeded` alto, consultas sobre muchas particiones.

```python
conn.execute(f"DROP SCHEMA {ESQUEMA} CASCADE")
conn.close()
```

## Resumen

- Los **bloqueos de tabla** protegen la existencia y la estructura de la tabla. Ocho modos con una matriz de conflictos: `SELECT` toma `ACCESS SHARE`, las escrituras `ROW EXCLUSIVE`, `CREATE INDEX` `SHARE` y la mayoría de `ALTER TABLE`, `ACCESS EXCLUSIVE`, que choca con todo.
- Los **bloqueos de fila** se guardan en `t_xmax` con flags (`HEAP_XMAX_LOCK_ONLY`…), no en memoria compartida: no aparecen en `pg_locks` y bloquear escribe en la página. Varios bloqueadores comparten un ***multixact***.
- Cuatro modos de fila. `FOR KEY SHARE` (claves foráneas) y `FOR NO KEY UPDATE` (`UPDATE` sin tocar claves) no chocan. Usa `FOR NO KEY UPDATE` si no cambias la clave.
- Esperar una fila es esperar el bloqueo `transactionid` de su dueña. `NOWAIT` falla con `55P03`; `SKIP LOCKED` salta filas y sirve para colas.
- Las **colas de espera son estrictas**: un `ALTER TABLE` que espera bloquea a todos los que llegan detrás. Las migraciones, con `lock_timeout`.
- Los ***deadlocks*** los detecta el proceso que lleva `deadlock_timeout` esperando y se aborta él mismo (`40P01`). Se evitan bloqueando en orden y se reintentan.
- Los ***advisory locks*** son números con significado de aplicación. Mejor los de transacción, sobre todo con pools y PgBouncer.
- Para mirar: `pg_locks`, `pg_stat_activity`, `pg_blocking_pids()`, `log_lock_waits` (activado por defecto en la 19) y `pg_stat_lock` (19).

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Según la matriz, <code>ROW EXCLUSIVE</code> no choca consigo mismo. ¿Cómo es posible que dos <code>UPDATE</code> sobre la misma fila no se pisen, si su bloqueo de tabla es compatible?</summary>

Porque el bloqueo de tabla solo protege la tabla como objeto. La coordinación de cada fila es otra capa: el primer `UPDATE` pone su XID en `t_xmax` de la versión que modifica; el segundo, al encontrarla, ve un `xmax` de una transacción en curso que no es solo un bloqueo compatible y espera su bloqueo `transactionid`. Cuando el primero termina, el segundo sigue según su nivel de aislamiento: en `READ COMMITTED` reevalúa sobre la versión nueva; en `REPEATABLE READ`, si el primero confirmó, falla con `40001` (capítulo 17).

</details>

<details class="ej" markdown="1">
<summary>2. Escribe una función <code>bloqueados()</code> que devuelva, para cada sesión que espera un bloqueo, su pid, quién la bloquea, desde cuándo espera y su consulta, y pruébala con la cola del <code>ALTER TABLE</code>.</summary>

```py
def bloqueados():
    return filas("""
        SELECT pid, pg_blocking_pids(pid) AS bloqueada_por,
               now() - state_change AS esperando, wait_event, left(query, 60)
        FROM pg_stat_activity
        WHERE wait_event_type = 'Lock'
        ORDER BY state_change""")
```

Con la cola del capítulo devuelve a B, bloqueada por A, y a C, bloqueada por B. La raíz es el pid de `bloqueada_por` que **no aparece** como bloqueado (A, el informe); su `state` dice si trabaja o es una transacción olvidada (`idle in transaction`, lo más frecuente). `now() - state_change` es aproximado (mide desde el inicio de la sentencia); `log_lock_waits` da la espera exacta.
</details>

<details class="ej" markdown="1">
<summary>3. Un endpoint que transfiere dinero entre dos cuentas da, de vez en cuando, <code>deadlock detected</code> en producción. El código hace <code>SELECT … FOR UPDATE</code> de la cuenta de origen y luego de la de destino. ¿Por qué, y cómo lo arreglas?</summary>

Una transferencia de 1 a 2 bloquea 1 y luego espera 2; una de 2 a 1 a la vez bloquea 2 y espera 1. Es el ciclo del capítulo, y ocurre cuando dos usuarios se transfieren dinero mutuamente casi a la vez (o hay una cuenta común muy usada). Pasado `deadlock_timeout`, una de las dos aborta con `40P01`.

El arreglo es bloquear **en un orden global**, independiente del sentido de la transferencia:

```py
c.execute("SELECT id FROM cuentas WHERE id = ANY(%s) ORDER BY id FOR NO KEY UPDATE",
          ([origen, destino],))
```

Las dos bloquean primero la cuenta de menor `id`: la segunda espera en el primer paso y nunca hay ciclo. `FOR NO KEY UPDATE` basta (no cambias la clave) y no bloquea a quien inserta movimientos con clave foránea a la cuenta. Aun así, reintenta `40P01`, porque otros caminos del código pueden bloquear en otro orden.
</details>
