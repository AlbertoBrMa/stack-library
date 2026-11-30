# Niveles de aislamiento

Dos peticiones reservan la sala Azul para el mismo día. Las dos comprueban que está libre, lo está, y las dos insertan su reserva. Ningún error, ningún bloqueo: dos reuniones en la misma sala. El código es correcto si se ejecuta solo; falla la suposición de que nadie más lo ejecuta a la vez. La «I» de ACID (capítulo 15) promete que eso no importa, pero cuánto lo promete depende del **nivel de aislamiento**, y el de por defecto promete menos de lo que parece.

Vas a provocar cada anomalía con conexiones intercaladas, comparar cada nivel de PostgreSQL con el estándar y ver por dentro el *snapshot isolation*, SSI y los fallos de serialización. Todo se apoya en los *snapshots* del capítulo 16. Cómo fijar el nivel y reintentar desde SQLAlchemy está en el capítulo 16 de *SQLAlchemy y Pydantic*.

## El banco de pruebas

`nueva()` abre una conexión con su propia transacción (psycopg la empieza en la primera sentencia), el nivel pedido y un `lock_timeout` de seguridad para que ningún ejemplo se quede colgado:

```python
import os
import threading
import time
import psycopg
from psycopg import IsolationLevel as Nivel

DSN = os.environ.get("LIBRO_PG_DSN", "postgresql://postgres:libro@127.0.0.1:55433/libro")
conn = psycopg.connect(DSN, autocommit=True)
ESQUEMA = "c17"
conn.execute(f"DROP SCHEMA IF EXISTS {ESQUEMA} CASCADE")
conn.execute(f"CREATE SCHEMA {ESQUEMA}")
conn.execute(f"SET search_path = {ESQUEMA}")

def filas(sql, *params):
    return conn.execute(sql, params).fetchall()

def nueva(nivel=Nivel.READ_COMMITTED):
    c = psycopg.connect(DSN, options=f"-c search_path={ESQUEMA} -c lock_timeout=5s "
                                     "-c statement_timeout=10s")
    c.isolation_level = nivel
    return c

def uno(c, sql, *params):
    return c.execute(sql, params).fetchone()[0]

def espera(pid, evento):
    """Espera (como mucho 5 s) a que el proceso pid esté en ese tipo o evento de espera."""
    for _ in range(250):
        if evento in conn.execute("SELECT wait_event_type, wait_event FROM pg_stat_activity "
                                  "WHERE pid = %s", (pid,)).fetchone():
            return True
        time.sleep(0.02)
    return False

conn.execute("CREATE TABLE cuentas (id int PRIMARY KEY, saldo int)")
conn.execute("INSERT INTO cuentas VALUES (1, 100), (2, 50)")
```

## Las anomalías y el estándar

El estándar SQL define los niveles por las anomalías que **prohíben**:

- **Lectura sucia**: ves datos que otra transacción aún no ha confirmado.
- **Lectura no repetible**: lees una fila dos veces y ha cambiado, porque otra transacción la modificó y confirmó entre medias.
- **Fantasma**: repites una consulta con condición y aparecen o desaparecen filas.

| Nivel del estándar | Lectura sucia | No repetible | Fantasma |
|---|---|---|---|
| `READ UNCOMMITTED` | permitida | permitida | permitida |
| `READ COMMITTED` | no | permitida | permitida |
| `REPEATABLE READ` | no | no | permitida |
| `SERIALIZABLE` | no | no | no |

La tabla está pensada para motores con bloqueos y deja fuera anomalías reales (lo señaló en 1995 «A Critique of ANSI SQL Isolation Levels», de Berenson y otros): la **actualización perdida**, el ***write skew*** (dos transacciones leen lo mismo y escriben cosas distintas, válidas por separado pero no juntas) y la **anomalía de solo lectura**. La definición buena es la de `SERIALIZABLE`: el resultado debe ser el de ejecutar las transacciones **una detrás de otra**, en algún orden. Y lo que cada nivel prohíbe es un **mínimo**: un motor puede prohibir más.

## `READ UNCOMMITTED` no existe

PostgreSQL acepta el nombre y da `READ COMMITTED`:

```python
a = nueva()
b = nueva(Nivel.READ_UNCOMMITTED)
a.execute("UPDATE cuentas SET saldo = 0 WHERE id = 1")            # sin confirmar
print(uno(b, "SHOW transaction_isolation"))  # => read uncommitted
print(uno(b, "SELECT saldo FROM cuentas WHERE id = 1"))  # => 100
a.rollback()
b.rollback()
```

La regla de visibilidad del capítulo 16 se aplica igual, y el estándar lo permite porque solo dice qué está prohibido.

## `READ COMMITTED`: una foto por sentencia

Es el nivel por defecto de PostgreSQL y de casi todos los ORM: cada **sentencia** toma un *snapshot* nuevo. Dentro de una sentencia todo es coherente; entre dos, no:

```python
def dos_lecturas(nivel):
    a, b = nueva(nivel), nueva()
    antes = (uno(a, "SELECT saldo FROM cuentas WHERE id = 1"),
             uno(a, "SELECT count(*) FROM cuentas WHERE saldo > 0"))
    b.execute("UPDATE cuentas SET saldo = saldo + 1 WHERE id = 1")
    b.execute("INSERT INTO cuentas VALUES (3, 7)")
    b.commit()
    despues = (uno(a, "SELECT saldo FROM cuentas WHERE id = 1"),
               uno(a, "SELECT count(*) FROM cuentas WHERE saldo > 0"))
    a.rollback(); a.close(); b.close()
    conn.execute("DELETE FROM cuentas WHERE id = 3")
    conn.execute("UPDATE cuentas SET saldo = 100 WHERE id = 1")
    return antes, despues

print(dos_lecturas(Nivel.READ_COMMITTED))  # => ((100, 2), (101, 3))
```

A ve el saldo pasar de 100 a 101 (no repetible) y una cuenta nueva (fantasma).

Lo interesante es qué pasa al **escribir** una fila que otra transacción está cambiando. Se espera a que termine; si confirma, la sentencia no empieza de nuevo ni falla: toma la versión nueva de esa fila, **reevalúa el `WHERE`** sobre ella y, si aún cumple, la escribe. Es el mecanismo *EvalPlanQual* (`src/backend/executor/README`), y por eso `SET saldo = saldo - 20` no pierde actualizaciones. Pero solo reevalúa las filas que la sentencia **ya había encontrado con su foto**. El ejemplo de la documentación: A suma una visita a todas las páginas web y B borra las que tienen 10. B espera a A, así que va en un hilo:

```python
conn.execute("CREATE TABLE web (id int PRIMARY KEY, visitas int)")
conn.execute("INSERT INTO web VALUES (1, 9), (2, 10)")

a, b = nueva(), nueva()
a.execute("UPDATE web SET visitas = visitas + 1")           # 9→10 y 10→11, sin confirmar
resultado = {}
hilo = threading.Thread(target=lambda: resultado.update(
    borradas=b.execute("DELETE FROM web WHERE visitas = 10").rowcount))
hilo.start()
print(espera(b.info.backend_pid, "Lock"))  # => True
a.commit()
hilo.join()
b.commit()
print(resultado, filas("SELECT * FROM web ORDER BY id"))  # => {'borradas': 0} [(1, 10), (2, 11)]
```

Antes y después del `UPDATE` hay una página con 10 visitas, pero el `DELETE` no borra ninguna: su foto encontró la 2 y no la 1, y al reevaluar, la 2 ya tenía 11. Ningún orden en serie da ese resultado.

## `REPEATABLE READ`: *snapshot isolation*

La foto se toma en la **primera sentencia** y dura toda la transacción. Es el ***snapshot isolation*** de la literatura:

```python
print(dos_lecturas(Nivel.REPEATABLE_READ))  # => ((100, 2), (100, 2))
```

Tampoco hay fantasmas: más de lo que exige el estándar. (El `REPEATABLE READ` de MySQL/InnoDB se comporta distinto al escribir, con *gap locks*; capítulo 26. Mismo nombre, otra garantía.)

Al escribir una fila cambiada después de la foto, saltar a la versión nueva rompería la foto, así que **falla**. La actualización perdida con «leer, modificar, escribir» en el cliente, en los dos niveles:

```python
def retirada_doble(nivel):
    a, b = nueva(nivel), nueva(nivel)
    saldo_a = uno(a, "SELECT saldo FROM cuentas WHERE id = 1")      # A lee 100
    saldo_b = uno(b, "SELECT saldo FROM cuentas WHERE id = 1")      # B lee 100
    b.execute("UPDATE cuentas SET saldo = %s WHERE id = 1", (saldo_b - 10,))
    b.commit()
    try:
        a.execute("UPDATE cuentas SET saldo = %s WHERE id = 1", (saldo_a - 20,))
        a.commit()
        error = None
    except psycopg.errors.SerializationFailure as e:
        a.rollback()
        error = (e.sqlstate, e.diag.message_primary)
    a.close(); b.close()
    saldo = uno(conn, "SELECT saldo FROM cuentas WHERE id = 1")
    conn.execute("UPDATE cuentas SET saldo = 100 WHERE id = 1")
    return saldo, error

print(retirada_doble(Nivel.READ_COMMITTED))  # => (80, None)
print(retirada_doble(Nivel.REPEATABLE_READ))  # => (90, ('40001', 'could not serialize access due to concurrent update'))
```

En `READ COMMITTED` se pierde la retirada de 10. En `REPEATABLE READ`, la versión que A quiere modificar tiene un `xmax` **confirmado pero invisible para su foto** (B), y `heap_update` (`src/backend/access/heap/heapam.c`) devuelve `TM_Updated`, que acaba en `40001`. Es ***first-updater-wins***. Si B no hubiera confirmado aún, A esperaría: si B confirma, A falla; si B deshace, A sigue.

## El agujero: *write skew*

El conflicto solo salta si **dos transacciones escriben la misma fila**. Si leen lo mismo y escriben filas distintas, `REPEATABLE READ` no ve nada. Las reservas del principio:

```python
conn.execute("CREATE TABLE reservas (id serial PRIMARY KEY, sala text, dia date)")
conn.execute("CREATE INDEX ON reservas (sala, dia)")
conn.execute("INSERT INTO reservas (sala, dia) SELECT 'S' || g, date '2026-12-01' + g "
             "FROM generate_series(1, 2000) g")
conn.execute("ANALYZE reservas")

def reservar(c, sala, dia="2027-01-10"):
    ocupada = uno(c, "SELECT count(*) FROM reservas WHERE sala = %s AND dia = %s", sala, dia)
    if ocupada == 0:
        c.execute("INSERT INTO reservas (sala, dia) VALUES (%s, %s)", (sala, dia))

def commit(c):
    try:
        c.commit()
        return "ok"
    except psycopg.errors.SerializationFailure as e:
        c.rollback()
        return e.sqlstate

a, b = nueva(Nivel.REPEATABLE_READ), nueva(Nivel.REPEATABLE_READ)
reservar(a, "Azul")
reservar(b, "Azul")
print(commit(a), commit(b))  # => ok ok
print(filas("SELECT count(*) FROM reservas WHERE sala = 'Azul'"))  # => [(2,)]
conn.execute("DELETE FROM reservas WHERE sala = 'Azul'")
a.close(); b.close()
```

Cada una vio la sala libre en su foto e insertó **una fila nueva**: no hay fila común donde chocar. Los médicos de guardia del capítulo 16 de *SQLAlchemy y Pydantic* son la misma forma con `UPDATE`. Ninguna foto, por coherente que sea, lo evita.

## `SERIALIZABLE`: SSI y los bloqueos de predicado

Desde la 9.1, `SERIALIZABLE` es ***Serializable Snapshot Isolation*** (SSI, de Cahill, Röhm y Fekete, 2008): *snapshot isolation*, sin esperas nuevas, con un vigilante encima.

- Cada lectura deja un **bloqueo de predicado** (`SIReadLock`), que no bloquea: apunta «esta transacción leyó esto».
- Si alguien escribe lo que otra transacción concurrente leyó (y no verá), hay una **dependencia lectura-escritura**: el lector va antes que el escritor en cualquier orden en serie.
- Toda ejecución no serializable bajo *snapshot isolation* contiene dos de esas dependencias seguidas, T1 → T2 → T3, con un ***pivot*** en medio. Cuando SSI ve una, aborta una transacción.

Las reservas, en `SERIALIZABLE`:

```python
a, b = nueva(Nivel.SERIALIZABLE), nueva(Nivel.SERIALIZABLE)
reservar(a, "Azul")
reservar(b, "Azul")
pids = (a.info.backend_pid, b.info.backend_pid)
for fila in filas("SELECT locktype, relation::regclass::text, page, pid = %s FROM pg_locks "
                  "WHERE mode = 'SIReadLock' AND pid IN (%s, %s) ORDER BY 4", pids[0], *pids):
    print(fila)
print(commit(a), commit(b))  # => ok 40001
print(filas("SELECT count(*) FROM reservas WHERE sala = 'Azul'"))  # => [(1,)]
conn.execute("DELETE FROM reservas WHERE sala = 'Azul'")
a.close(); b.close()
```

```text
('page', 'reservas_sala_dia_idx', 1, False)
('page', 'reservas_sala_dia_idx', 1, True)
```

El `count(*)` usó el índice, y SSI marcó la **página del índice** que recorrió. Así cubre las filas que aún no existen: cualquier reserva de la Azul ese día tendría que escribirse en esa página. Es como bloquear el predicado sin evaluarlo. Cada `INSERT` escribe donde leyó la otra; A confirma y B falla al confirmar (`could not serialize access due to read/write dependencies among transactions`, con `Reason code: Canceled on identification as a pivot, during commit attempt.`). El código está en `src/backend/storage/lmgr/predicate.c`; la explicación, en `README-SSI`, en el mismo directorio.

Tres propiedades de los `SIReadLock`. **No bloquean**: salen con `granted = true` y nunca hacen esperar; SSI no añade esperas, añade abortos. **Sobreviven al `COMMIT`**, hasta que terminan todas las transacciones que se solapaban, porque la confirmada aún puede formar parte de una estructura peligrosa:

```python
conn.execute("CREATE TABLE t (id int PRIMARY KEY, v int)")
conn.execute("INSERT INTO t VALUES (1, 1), (2, 2)")
a, b = nueva(Nivel.SERIALIZABLE), nueva(Nivel.SERIALIZABLE)
uno(a, "SELECT v FROM t WHERE id = 1")
uno(b, "SELECT v FROM t WHERE id = 2")
a.commit()
SIREAD_A = "SELECT locktype, tuple FROM pg_locks WHERE mode = 'SIReadLock' AND relation = 't'::regclass AND pid = %s"
print(filas(SIREAD_A, a.info.backend_pid))  # => [('tuple', 1)]
b.commit()
print(filas("SELECT count(*) FROM pg_locks WHERE mode = 'SIReadLock' AND relation = 't'::regclass"))  # => [(0,)]
a.close(); b.close()
```

Y **su granularidad depende del plan**. Empiezan siendo de tupla o de página y se **promueven** a página o relación cuando hay muchas (`max_pred_locks_per_page`, `max_pred_locks_per_relation`), para caber en la memoria fija de `max_pred_locks_per_transaction`. Un escaneo secuencial marca la **tabla entera**. Con dos salas que no tienen nada que ver:

```python
def dos_salas(sin_indices):
    a, b = nueva(Nivel.SERIALIZABLE), nueva(Nivel.SERIALIZABLE)
    for c in (a, b):
        if sin_indices:
            c.execute("SET LOCAL enable_indexscan = off")
            c.execute("SET LOCAL enable_bitmapscan = off")
    reservar(a, "Azul")
    reservar(b, "Verde")
    marcas = filas("SELECT locktype FROM pg_locks WHERE mode = 'SIReadLock' AND pid = %s",
                   a.info.backend_pid)
    resultado = (marcas[0][0], commit(a), commit(b))
    conn.execute("DELETE FROM reservas WHERE sala IN ('Azul', 'Verde')")
    a.close(); b.close()
    return resultado

print(dos_salas(sin_indices=False))  # => ('page', 'ok', 'ok')
print(dos_salas(sin_indices=True))  # => ('relation', 'ok', '40001')
```

Con índice, cada una marca su hoja del B-tree («Azul» y «Verde» caen al principio y al final) y no hay conflicto. Sin índice, las dos marcan la tabla, y B aborta: un **falso positivo**. SSI nunca deja pasar una anomalía, pero puede abortar transacciones que eran serializables (también si las dos salas compartieran hoja). En `SERIALIZABLE`, los índices reducen los abortos.

## La anomalía de solo lectura

Fekete, O'Neil y O'Neil (2004) mostraron que, con *snapshot isolation*, una transacción **que solo lee** puede ver un estado imposible. T1 registra un recibo en el lote que lee como abierto; T2 cierra ese lote; T3, un informe, suma el lote ya cerrado:

```python
conn.execute("CREATE TABLE control (lote int)")
conn.execute("INSERT INTO control VALUES (1)")
conn.execute("CREATE TABLE recibos (lote int, importe int)")

def lotes(nivel):
    conn.execute("UPDATE control SET lote = 1")
    conn.execute("TRUNCATE recibos")
    conn.execute("INSERT INTO recibos VALUES (1, 10)")
    t1, t2, t3 = nueva(nivel), nueva(nivel), nueva(nivel)
    lote = uno(t1, "SELECT lote FROM control")                 # T1: abierto el 1
    t2.execute("UPDATE control SET lote = lote + 1")           # T2 cierra el 1
    t2.commit()
    abierto = uno(t3, "SELECT lote FROM control")               # T3: abierto el 2
    informe = uno(t3, "SELECT sum(importe) FROM recibos WHERE lote = %s", abierto - 1)
    t3.commit()
    try:
        t1.execute("INSERT INTO recibos VALUES (%s, 5)", (lote,))  # recibo en el lote 1
        t1.commit()
        error = None
    except psycopg.errors.SerializationFailure as e:
        t1.rollback()
        error = e.sqlstate
    for c in (t1, t2, t3):
        c.close()
    return informe, uno(conn, "SELECT sum(importe) FROM recibos WHERE lote = 1"), error

print(lotes(Nivel.REPEATABLE_READ))  # => (10, 15, None)
print(lotes(Nivel.SERIALIZABLE))  # => (10, 10, '40001')
```

En `REPEATABLE READ`, el informe del lote cerrado dio 10 y luego el lote sumó 15. Sin T3 no habría anomalía (T1 antes que T2 es un orden válido). Con T3, no hay orden posible: T3 vio a T2 y no a T1, así que T2 < T3 < T1, pero T1 < T2, porque leyó el lote 1 abierto. En `SERIALIZABLE`, T1 es el *pivot* y falla al escribir (`… as a pivot, during write.`).

Para informes hay algo mejor: `SERIALIZABLE READ ONLY DEFERRABLE`. Espera hasta que su foto sea **segura**, es decir, hasta que las transacciones de escritura concurrentes terminen sin crear un peligro para ella, y desde ahí corre **sin bloqueos de predicado y sin poder fallar**:

```python
t1 = nueva(Nivel.SERIALIZABLE)
t1.execute("INSERT INTO recibos VALUES (2, 1)")                # escritora en curso
t3 = nueva(Nivel.SERIALIZABLE)
t3.read_only = True
t3.deferrable = True
informe = {}
hilo = threading.Thread(target=lambda: informe.update(total=uno(t3, "SELECT sum(importe) FROM recibos")))
hilo.start()
print(espera(t3.info.backend_pid, "SafeSnapshot"))  # => True
print(filas("SELECT %s = ANY(pg_safe_snapshot_blocking_pids(%s))", t1.info.backend_pid, t3.info.backend_pid))  # => [(True,)]
t1.commit()
hilo.join()
t3.commit()
print(informe)  # => {'total': 10}
t1.close(); t3.close()
```

El informe esperó a T1 (evento `SafeSnapshot`) y leyó con la foto tomada **antes** de esperar, sin el recibo de T1: al terminar T1 sin conflictos con el informe, esa foto queda demostrada como segura, y el orden en serie es «informe, luego T1». Es lo indicado para informes largos y para `pg_dump --serializable-deferrable`: puede tardar en empezar, pero nunca aborta.

## Los fallos de serialización, vistos desde el servidor

En `REPEATABLE READ` y `SERIALIZABLE`, `40001` (`serialization_failure`) es **funcionamiento normal**:

- **Cuándo salta.** En `REPEATABLE READ`, en la sentencia que escribe la fila en conflicto. En `SERIALIZABLE`, en una lectura, una escritura o el `COMMIT`; el *reason code* lo dice.
- **Qué intenta PostgreSQL.** `README-SSI` explica que elige la víctima para que un reintento inmediato no vuelva a chocar con las mismas transacciones: no cancela a nadie hasta que otra de las implicadas ha confirmado. Tras el error, la transacción solo admite `ROLLBACK`; se repite **entera**, con lecturas nuevas.
- **Qué reintentar:** `40001` y `40P01` (*deadlock*, capítulo 18), por `sqlstate`. El bucle con espera exponencial está en el capítulo 16 de *SQLAlchemy y Pydantic*.
- **Solo protege entre `SERIALIZABLE`.** Las transacciones de otros niveles no dejan marcas: un proceso en `READ COMMITTED` sobre las mismas tablas escapa al vigilante. Usa el nivel en todas o fíjalo en `default_transaction_isolation`.
- **Cuesta** CPU, memoria y abortos; ayudan las transacciones cortas, `READ ONLY` y los índices.

## Qué nivel elegir

| Pides | PostgreSQL da | Anomalías posibles |
|---|---|---|
| `READ UNCOMMITTED` | `READ COMMITTED` | las de `READ COMMITTED` |
| `READ COMMITTED` | foto por sentencia y reevaluación | no repetible, fantasma, actualización perdida, *write skew* |
| `REPEATABLE READ` | *snapshot isolation* | *write skew*, solo lectura |
| `SERIALIZABLE` | SSI | ninguna (a cambio de `40001`) |

- **`READ COMMITTED`**, si cada operación cabe en sentencias atómicas, restricciones (`UNIQUE`, exclusión con GiST, capítulo 8) o bloqueos explícitos (capítulo 18). Un `UNIQUE (sala, dia)` resuelve las reservas sin cambiar de nivel.
- **`REPEATABLE READ`**, para lecturas coherentes entre varias consultas o para que la actualización perdida sea un error y no un dato equivocado.
- **`SERIALIZABLE`**, cuando las reglas abarcan varias filas y no quieres razonar sobre cada combinación, con reintentos.

SQLite es serializable por una vía más simple: un solo escritor a la vez (capítulo 26).

```python
conn.execute(f"DROP SCHEMA {ESQUEMA} CASCADE")
conn.close()
```

## Resumen

- El estándar prohíbe lectura sucia, no repetible y fantasma por niveles, pero ignora la actualización perdida, el *write skew* y la anomalía de solo lectura. Lo prohibido es un mínimo.
- En PostgreSQL, `READ UNCOMMITTED` es `READ COMMITTED`, y `REPEATABLE READ` no tiene fantasmas.
- `READ COMMITTED`: foto por sentencia. Ante una fila ocupada espera y **reevalúa** el `WHERE` (EvalPlanQual), solo en las filas que ya había encontrado.
- `REPEATABLE READ` es *snapshot isolation* con *first-updater-wins*: escribir una fila cambiada tras tu foto da `40001`. El *write skew* pasa.
- `SERIALIZABLE` es SSI: `SIReadLock` que no bloquean, dependencias lectura-escritura y aborto del *pivot*. Las marcas sobreviven al `COMMIT` y su granularidad depende del plan.
- `READ ONLY DEFERRABLE` espera a una foto segura y luego no puede fallar.
- `40001` se reintenta repitiendo la transacción entera.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero dice: «En PostgreSQL, <code>REPEATABLE READ</code> ya evita los fantasmas, así que es lo mismo que <code>SERIALIZABLE</code>». ¿Qué le contestas?</summary>

Que evitar las tres anomalías de la tabla del estándar no es ser serializable. En `REPEATABLE READ` cada transacción ve una foto fija, así que dentro de ella no hay fantasmas, pero dos transacciones pueden decidir con fotos que ya no son ciertas al confirmar y escribir **filas distintas**, sin que *first-updater-wins* detecte nada. Las reservas lo muestran: en `REPEATABLE READ` confirman las dos; en `SERIALIZABLE`, SSI ve dos dependencias lectura-escritura y aborta una. Los lotes van más lejos: el que ve el estado imposible ni siquiera escribe. La prueba es la definición: el resultado debe ser el de alguna ejecución en serie, y dos reservas de la misma sala no lo son.
</details>

<details class="ej" markdown="1">
<summary>2. Haz que <code>reservar</code> no permita dos reservas de la misma sala y día en <code>READ COMMITTED</code>, sin <code>SERIALIZABLE</code>. ¿Qué pasa cuando las dos conexiones se intercalan?</summary>

Que lo garantice el esquema y que la inserción sea la comprobación:

```py
conn.execute("CREATE UNIQUE INDEX ON reservas (sala, dia)")

def reservar_seguro(c, sala, dia="2027-01-10"):
    fila = c.execute("INSERT INTO reservas (sala, dia) VALUES (%s, %s) "
                     "ON CONFLICT DO NOTHING RETURNING id", (sala, dia)).fetchone()
    return fila is not None
```

Si A inserta y no confirma, el `INSERT` de B encuentra en el índice único una entrada de una transacción en curso con la misma clave y **espera** a que A termine (hazlo en un hilo, con `lock_timeout`). Si A confirma, `ON CONFLICT DO NOTHING` descarta la fila de B y devuelve `None`; si A deshace, B inserta. No hay ventana entre comprobar y escribir, porque la comprobación es la escritura en el índice. Para intervalos que no deben solaparse, una restricción de exclusión GiST (capítulo 8). Otra opción es serializar con un bloqueo: `FOR UPDATE` sobre la fila de la sala o un *advisory lock* por sala y día (capítulo 18).
</details>

<details class="ej" markdown="1">
<summary>3. Tras pasar un servicio a <code>SERIALIZABLE</code>, se disparan los <code>40001</code> en <code>saldos</code>, aunque cada petición toca cuentas distintas. En <code>pg_locks</code> hay muchos <code>SIReadLock</code> con <code>locktype = 'relation'</code> sobre <code>saldos</code>. ¿Qué pasa y qué revisas?</summary>

Las transacciones marcan **toda la tabla** como leída, así que cualquier escritura concurrente en `saldos` crea una dependencia, y dos bastan para abortar a alguien: falsos positivos como los de las dos salas sin índice. Revisa:

1. **Escaneos secuenciales**: consultas sin índice útil, con funciones sobre columnas o conversiones de tipo (capítulo 14), o tablas pequeñas donde el planificador prefiere leerlo todo. Mira el `EXPLAIN` de cada consulta de la transacción.
2. **Promoción por número**: un listado o agregado dentro de la transacción supera `max_pred_locks_per_relation` y sus marcas suben a la relación. Sácalo a una transacción `READ ONLY` aparte (o `DEFERRABLE`).
3. **Transacciones largas**: sus marcas viven hasta que terminan todas las que se solapan y multiplican las combinaciones.

</details>
