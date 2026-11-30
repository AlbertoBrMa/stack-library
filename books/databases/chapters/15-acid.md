# ACID de verdad

«La base de datos es ACID» se dice como si fuera una casilla marcada. En realidad, cada letra es una promesa distinta, con su mecanismo y su letra pequeña: la atomicidad no impide que una transacción deshecha deje basura en la tabla, la consistencia la pones tú con restricciones y la durabilidad depende de un parámetro que se puede bajar por sesión.

En este capítulo vas a ver qué garantiza cada letra en PostgreSQL y con qué pieza del motor (el aislamiento solo se presenta: ocupa los capítulos 16 a 18), qué pasa en el servidor al abrir una transacción, el coste real de los *savepoints* y las restricciones diferidas. El uso desde el ORM está en el capítulo 16 de *SQLAlchemy y Pydantic* y en el 11 de *Django por dentro*.

## Qué promete cada letra

| Letra | Promesa | Mecanismo en PostgreSQL | Dónde |
|---|---|---|---|
| Atomicidad | Todo o nada | Estado de la transacción en `pg_xact` + versiones de fila (MVCC) + WAL | Este capítulo, 4 y 16 |
| Consistencia | Las reglas declaradas se cumplen al confirmar | Restricciones (`NOT NULL`, `CHECK`, `UNIQUE`, claves foráneas, exclusión) | Este capítulo |
| Aislamiento | Las transacciones concurrentes no se pisan (según el nivel) | *Snapshots* de MVCC, bloqueos y SSI | 16, 17 y 18 |
| Durabilidad | Lo confirmado sobrevive a una caída | WAL con `fsync` antes de responder al `COMMIT` | 4 |

El estándar SQL define las garantías, no cómo implementarlas: lo que sigue sobre `pg_xact`, versiones y subtransacciones es **detalle de implementación de PostgreSQL** (otros motores, en el capítulo 26).

## Los datos del capítulo

Una tabla de cuentas con un `CHECK`. `otra_conexion` simula a otro cliente con el mismo `search_path`.

```python
import os
import psycopg
from psycopg import errors

DSN = os.environ.get("LIBRO_PG_DSN", "postgresql://postgres:libro@127.0.0.1:55433/libro")
conn = psycopg.connect(DSN, autocommit=True)
ESQUEMA = "c15"
conn.execute(f"DROP SCHEMA IF EXISTS {ESQUEMA} CASCADE")
conn.execute(f"CREATE SCHEMA {ESQUEMA}")
conn.execute(f"SET search_path = {ESQUEMA}, public")

def filas(sql, *params):
    return conn.execute(sql, params).fetchall()

def plan(sql, *params):
    return "\n".join(f[0] for f in conn.execute("EXPLAIN (COSTS OFF) " + sql, params))

def otra_conexion(autocommit=False):
    return psycopg.connect(DSN, autocommit=autocommit, options=f"-c search_path={ESQUEMA},public")

conn.execute("CREATE EXTENSION IF NOT EXISTS pageinspect SCHEMA public")
conn.execute("""CREATE TABLE cuentas (
                    id int PRIMARY KEY,
                    titular text NOT NULL,
                    saldo int NOT NULL CHECK (saldo >= 0))""")
conn.execute("INSERT INTO cuentas VALUES (1, 'Ana', 100), (2, 'Bea', 50)")
print(filas("SELECT count(*) FROM cuentas"))  # => [(2,)]
```

## Atomicidad sin deshacer nada

¿Cómo deshace un motor una transacción que ha insertado mil filas? InnoDB guarda en un *undo log* cómo deshacer cada cambio y, en un `ROLLBACK`, lo aplica al revés. PostgreSQL **no deshace nada**. Cada fila lleva en su cabecera la transacción que la creó (`xmin`, capítulo 2), y `pg_xact` (el antiguo CLOG) guarda dos bits por transacción: en curso, confirmada o abortada. Un `ROLLBACK` solo cambia esos bits. Las filas siguen en las páginas, pero quien las lea ve que su `xmin` abortó y las ignora.

```python
conn.execute("BEGIN")
xid = filas("SELECT pg_current_xact_id()")[0][0]
conn.execute("INSERT INTO cuentas SELECT g, 'cliente ' || g, 1 FROM generate_series(3, 1002) g")
conn.execute("ROLLBACK")
print(filas("SELECT pg_xact_status(%s)", xid))  # => [('aborted',)]
en_paginas = """SELECT count(*) FROM generate_series(0, pg_relation_size('cuentas') / 8192 - 1) b,
                     heap_page_items(get_raw_page('cuentas', b::int)) WHERE t_xmin::text = %s"""
print(filas(en_paginas, xid))  # => [(1000,)]
print(filas("SELECT count(*) FROM cuentas"))  # => [(2,)]
```

Las filas no se ven, pero están: `heap_page_items` (`pageinspect`, capítulo 2) encuentra las mil tuplas con el `xmin` abortado, y la tabla ha crecido varias páginas. Las limpiará la poda (*pruning*, capítulo 16) de lecturas posteriores o VACUUM (capítulo 19). Es el precio del diseño: el `ROLLBACK` es instantáneo, tenga la transacción mil filas o mil millones, pero deja basura. Con InnoDB es al revés: deshacer una transacción enorme puede tardar tanto como hacerla.

¿Y si el servidor se cae a mitad? Tampoco hay que deshacer nada: en la recuperación (capítulo 4), una transacción sin registro de `COMMIT` en el WAL queda como abortada, y sus filas, si llegaron a disco, son invisibles por la misma regla. El WAL decide si el `COMMIT` ocurrió y `pg_xact` guarda la respuesta para quien lea las filas.

## Cada sentencia es atómica, y un error aborta la transacción

La atomicidad también funciona dentro de una sentencia. Si un `UPDATE` que toca dos filas falla en la segunda, la primera tampoco cambia:

```python
try:
    conn.execute("UPDATE cuentas SET saldo = saldo - 60")  # Bea se quedaría en -10
except errors.CheckViolation as e:
    print(e.diag.constraint_name)  # => cuentas_saldo_check
print(filas("SELECT id, saldo FROM cuentas ORDER BY id"))  # => [(1, 100), (2, 50)]
```

La fila de Ana llegó a modificarse (100 → 40) antes de que fallara la de Bea, pero la sentencia era una transacción, se marcó como abortada y esa nueva versión es invisible.

Dentro de una transacción explícita, PostgreSQL es más estricto que otros motores: **un error deja abortada toda la transacción**, y cualquier sentencia posterior falla hasta el `ROLLBACK`:

```python
cliente = otra_conexion()
try:
    cliente.execute("INSERT INTO cuentas VALUES (1, 'Duplicada', 0)")
except errors.UniqueViolation:
    pass
try:
    cliente.execute("SELECT 1")
except errors.InFailedSqlTransaction as e:
    print(str(e))  # => current transaction is aborted, commands ignored until end of transaction block
cliente.rollback()
print(cliente.execute("SELECT count(*) FROM cuentas").fetchone())  # => (2,)
```

MySQL deshace solo la sentencia que falló y deja la transacción viva. PostgreSQL te obliga a elegir: deshacerlo todo o volver a un *savepoint*. Es lo que hay debajo del `PendingRollbackError` de SQLAlchemy y de la `TransactionManagementError` de Django cuando capturas un `IntegrityError` dentro de un `atomic` y sigues usando la conexión.

## Consistencia: lo que el motor puede garantizar

La C es la letra más malinterpretada. El motor no sabe qué datos son «correctos» para tu negocio: solo garantiza que, al confirmar, **se cumplen las restricciones que has declarado**. Lo que no esté declarado lo protege tu código, que tiene condiciones de carrera. El ejemplo de siempre es el email único comprobado en la aplicación:

```py
if not session.scalar(select(Usuario).where(Usuario.email == email)):
    session.add(Usuario(email=email))   # dos peticiones a la vez pasan las dos el if
```

Con dos peticiones simultáneas, las dos ven que no existe y las dos insertan; ningún nivel de aislamiento por defecto lo impide. Con `UNIQUE`, el motor sí, y lo interesante es **cómo**: la segunda inserción encuentra en el índice la entrada de la primera, sin confirmar, y **espera** a saber si confirma o aborta. Con dos conexiones y un `lock_timeout` corto:

```python
primera = otra_conexion()
segunda = otra_conexion(autocommit=True)
segunda.execute("SET lock_timeout = '200ms'")
primera.execute("INSERT INTO cuentas VALUES (10, 'Carla', 0)")  # sin confirmar
try:
    segunda.execute("INSERT INTO cuentas VALUES (10, 'Carla', 0)")
except errors.LockNotAvailable as e:
    print(e.diag.message_primary)  # => canceling statement due to lock timeout
primera.commit()
try:
    segunda.execute("INSERT INTO cuentas VALUES (10, 'Carla', 0)")
except errors.UniqueViolation as e:
    print(e.diag.message_primary)  # => duplicate key value violates unique constraint "cuentas_pkey"
```

La segunda espera un bloqueo sobre el **identificador de transacción** de la primera (capítulo 18): si esta aborta, inserta; si confirma, recibe la violación. Nadie puede decidir si hay duplicado antes de saber cómo acaba la otra transacción. Por eso, cuando dos peticiones compiten por una clave, deja decidir al motor (`INSERT … ON CONFLICT` o capturar `UniqueViolation`) en lugar de consultar antes.

Cada restricción tiene su alcance. `NOT NULL` y `CHECK` miran una sola fila: un `CHECK` que consulte otras filas mediante una función no se vuelve a comprobar cuando estas cambian, así que no es una garantía. `UNIQUE` y `PRIMARY KEY` se apoyan en un índice único y por eso ven las inserciones en curso. Las claves foráneas usan *triggers* internos que bloquean la fila padre (`FOR KEY SHARE`, capítulo 18). Y las de exclusión (`EXCLUDE USING gist`, capítulo 8) generalizan `UNIQUE` a «no puede haber dos filas que se solapen».

!!! nota "Restricciones que no se comprueban"
    Desde la 18, un `CHECK` o una clave foránea pueden ser `NOT ENFORCED`: existen en el catálogo, pero no se comprueban, así que no cuentan como consistencia. `NOT VALID` es otra cosa: comprueba las filas nuevas, no las antiguas, hasta un `VALIDATE CONSTRAINT` (capítulo 23).

## Aislamiento y durabilidad, en dos párrafos

El **aislamiento** decide qué ve cada transacción de las demás. El estándar define cuatro niveles por las anomalías que permiten, y PostgreSQL implementa tres (`READ UNCOMMITTED` se comporta como `READ COMMITTED`). En el nivel por defecto, `READ COMMITTED`, cada sentencia ve lo confirmado cuando empieza, así que dos sentencias de la misma transacción pueden ver datos distintos. Versiones y *snapshots* en el capítulo 16, niveles y anomalías en el 17, bloqueos en el 18.

La **durabilidad** significa que, cuando el `COMMIT` responde, el cambio sobrevive a una caída: el registro de `COMMIT` está en el WAL y se ha hecho `fsync` (capítulo 4). La letra pequeña es `synchronous_commit`, que se puede bajar a `off` por sesión o con `SET LOCAL`: el `COMMIT` responde antes del `fsync`, y una caída puede perder las últimas transacciones confirmadas (como mucho, tres veces `wal_writer_delay`: unos 600 ms con el valor por defecto, capítulo 4), pero nunca deja la base de datos a medias. Vale para métricas que puedes regenerar, no para pagos.

## Autocommit y transacciones en el servidor

En el servidor, **toda sentencia se ejecuta dentro de una transacción**: sin `BEGIN`, el motor abre una para esa sentencia y la confirma al terminar. Eso es el *autocommit*. Cuando psycopg, SQLAlchemy o Django dicen que «no están en autocommit», lo que hacen es enviar un `BEGIN` antes de tu primera sentencia. Y abrir una transacción **no consume un identificador de transacción** (XID): primero recibe un identificador virtual, local al proceso, y solo obtiene un XID de 32 bits cuando escribe:

```python
lector = otra_conexion()
lector.execute("SELECT count(*) FROM cuentas").fetchone()
print(lector.execute("SELECT pg_current_xact_id_if_assigned()").fetchone())  # => (None,)
lector.execute("UPDATE cuentas SET saldo = saldo WHERE id = 1")
print(lector.execute("SELECT pg_current_xact_id_if_assigned() IS NOT NULL").fetchone())  # => (True,)
lector.rollback()

automatico = otra_conexion(autocommit=True)
xids = [int(automatico.execute("SELECT pg_current_xact_id()").fetchone()[0]) for _ in range(3)]
print(xids[1] - xids[0], xids[2] - xids[1])  # => 1 1
```

Las transacciones de solo lectura no gastan XIDs, que son finitos: el contador de 32 bits da la vuelta y hay que congelar las filas antiguas (*wraparound*, capítulo 19). `pg_current_xact_id()` fuerza la asignación, por eso en *autocommit* cada llamada da un XID nuevo. Millones de escrituras sueltas en *autocommit* gastan millones de XIDs; agrupadas, muchos menos.

La otra consecuencia es la transacción olvidada: un cliente que envía `BEGIN`, consulta y se queda esperando a una API externa aparece como `idle in transaction` en `pg_stat_activity`. Si escribió (tiene XID) o es `REPEATABLE READ` (conserva su *snapshot*), impide a VACUUM limpiar (capítulo 19), y sus bloqueos siguen tomados. En `READ COMMITTED`, si solo leyó, no retiene el horizonte: cada sentencia suelta su foto al terminar. `idle_in_transaction_session_timeout` las corta (capítulo 21).

## Savepoints: subtransacciones y su coste

Un *savepoint* marca un punto de la transacción al que puedes volver con `ROLLBACK TO SAVEPOINT`. Lo usan `begin_nested()` en SQLAlchemy, un `atomic` anidado en Django, un `conn.transaction()` anidado en psycopg y, sin que lo veas, cada bloque `BEGIN … EXCEPTION` de PL/pgSQL.

Por dentro es una **subtransacción**: si escribe, recibe su propio XID, que va en el `xmin` de sus filas, y `ROLLBACK TO SAVEPOINT` lo marca como abortado en `pg_xact`:

```python
tx = otra_conexion()
tx.execute("INSERT INTO cuentas VALUES (20, 'Dani', 0)")
tx.execute("SAVEPOINT antes_de_eva")
tx.execute("INSERT INTO cuentas VALUES (21, 'Eva', 0)")
principal, xmins = tx.execute("""SELECT pg_current_xact_id()::text,
                                        array_agg(xmin::text ORDER BY id)
                                 FROM cuentas WHERE id IN (20, 21)""").fetchone()
print(xmins[0] == principal, xmins[1] == principal)  # => True False
tx.execute("ROLLBACK TO SAVEPOINT antes_de_eva")
tx.commit()
print(filas("SELECT id FROM cuentas WHERE id >= 20"))  # => [(20,)]
```

Al confirmar, la principal y sus subtransacciones confirmadas pasan a confirmadas a la vez, y para que otros procesos sepan a qué transacción pertenece el XID de la fila de Eva, el motor guarda la relación hijo → padre en `pg_subtrans`.

Aquí está el coste. Para tomar un *snapshot*, cada proceso necesita saber qué transacciones están en curso, subtransacciones incluidas. Cada proceso publica en memoria compartida los XID de sus subtransacciones, pero solo caben **64**. A partir de la 65.ª, la caché se desborda (*overflow*) y, mientras esa transacción siga abierta, los demás procesos tienen que consultar `pg_subtrans` para cada XID dudoso. `pg_subtrans` vive en una caché SLRU (`subtransaction_buffers` desde la 17; 256 kB en estos servidores) que, con mucha concurrencia, se convierte en un cuello de botella para **todo el servidor**, réplicas incluidas. `pg_stat_get_backend_subxact()` (16+) lo muestra:

```python
def subtransacciones(pid):
    return filas("""SELECT s.subxact_count, s.subxact_overflowed
                    FROM pg_stat_get_backend_idset() b,
                         pg_stat_get_backend_pid(b) p,
                         pg_stat_get_backend_subxact(b) s
                    WHERE p = %s""", pid)[0]

tx.execute("SELECT 1")
for i in range(10):
    tx.execute(f"SAVEPOINT solo_lectura_{i}")  # sin escribir: sin XID
print(subtransacciones(tx.info.backend_pid))  # => (0, False)
for i in range(70):
    tx.execute(f"SAVEPOINT p{i}")
    tx.execute("UPDATE cuentas SET saldo = saldo WHERE id = 1")
print(subtransacciones(tx.info.backend_pid))  # => (64, True)
tx.rollback()
print(subtransacciones(tx.info.backend_pid))  # => (0, False)
```

Los *savepoints* que no escriben no cuentan, porque no reciben XID. Los que escriben llenan la caché hasta 64 y, al siguiente, se desborda. El patrón peligroso es el del capítulo 16 de *SQLAlchemy y Pydantic*: importar miles de filas con un *savepoint* por fila en una sola transacción. En un servidor tranquilo ni se nota; con cientos de conexiones tomando *snapshots*, frena a todas.

## Restricciones diferidas

Con `UNIQUE` y `PRIMARY KEY`, PostgreSQL es más estricto que el estándar: el estándar pide comprobar la unicidad al final de cada sentencia y PostgreSQL, si la restricción no es diferible, la comprueba **fila a fila**. Se ve al reordenar posiciones:

```python
conn.execute("CREATE TABLE tareas (id int PRIMARY KEY, pos int NOT NULL UNIQUE)")
conn.execute("INSERT INTO tareas SELECT g, g FROM generate_series(1, 5) g")
try:
    conn.execute("UPDATE tareas SET pos = pos + 1")
except errors.UniqueViolation as e:
    print(e.diag.constraint_name)  # => tareas_pos_key
```

Al final no habría duplicados (posiciones 2 a 6), pero la primera fila (1 → 2) choca con la segunda, que aún vale 2. Declarada `DEFERRABLE`, aunque sea con el modo por defecto `INITIALLY IMMEDIATE`, se comprueba al final de la sentencia, como dice el estándar:

```python
conn.execute("CREATE TABLE tareas_std (id int PRIMARY KEY, pos int NOT NULL UNIQUE DEFERRABLE)")
conn.execute("INSERT INTO tareas_std SELECT g, g FROM generate_series(1, 5) g")
conn.execute("UPDATE tareas_std SET pos = pos + 1")
print(filas("SELECT array_agg(pos ORDER BY id) FROM tareas_std"))  # => [([2, 3, 4, 5, 6],)]
```

Con `INITIALLY DEFERRED` (o `SET CONSTRAINTS … DEFERRED`), la comprobación se aplaza al `COMMIT`. Sirve para cambios con estados intermedios inválidos, como claves foráneas circulares. Y **el error llega en el `COMMIT`**:

```python
conn.execute("""CREATE TABLE turnos (id int PRIMARY KEY, pos int NOT NULL,
                    CONSTRAINT turnos_pos_unica UNIQUE (pos) DEFERRABLE INITIALLY DEFERRED)""")
diferida = otra_conexion()
diferida.execute("INSERT INTO turnos VALUES (1, 1), (2, 1)")  # aquí no falla nada
try:
    diferida.commit()
except errors.UniqueViolation as e:
    print(e.diag.constraint_name)  # => turnos_pos_unica
```

En un ORM, el `IntegrityError` sale de `session.commit()` o al cerrar el `atomic`, no del `flush()`: si capturas el error en el `flush` para responder un 409, aquí no lo verás.

Tienen además límites que salen del mecanismo: el motor apunta en una cola las filas que debe comprobar al final (memoria en transacciones grandes), `ON CONFLICT` no las acepta como árbitro (`ON CONFLICT does not support deferrable unique constraints/exclusion constraints as arbiters`) porque necesita saber el conflicto en el momento, y una clave foránea no puede apuntar a una única diferible. No las declares diferibles «por si acaso».

```python
for c in (cliente, primera, segunda, lector, automatico, tx, diferida):
    c.close()
conn.execute(f"DROP SCHEMA {ESQUEMA} CASCADE")
conn.close()
```

## Resumen

- Cada letra tiene su mecanismo: atomicidad con `pg_xact`, versiones y WAL; consistencia con restricciones; aislamiento con *snapshots* y bloqueos (16 a 18); durabilidad con WAL y `fsync` (4).
- Un `ROLLBACK` no deshace nada: marca la transacción como abortada y sus filas quedan muertas hasta la poda o VACUUM.
- Cada sentencia es atómica, y un error deja la transacción abortada hasta el `ROLLBACK`.
- La consistencia es la que declaras. `UNIQUE` resuelve el «comprobar e insertar» porque la segunda inserción espera a la primera. `NOT ENFORCED` (18) no comprueba nada.
- Toda sentencia va en una transacción; el *autocommit* del cliente es enviar o no `BEGIN`. Solo las transacciones que escriben consumen XID.
- Un *savepoint* que escribe es una subtransacción con XID propio. Más de 64 a la vez desbordan la caché y obligan a todos a consultar `pg_subtrans`.
- Sin `DEFERRABLE`, `UNIQUE` se comprueba fila a fila; con él, al final de la sentencia, y con `INITIALLY DEFERRED`, en el `COMMIT`, que es donde llega el error.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un proceso nocturno inserta 50 millones de filas en una transacción y falla en la última. El <code>ROLLBACK</code> es instantáneo, pero al día siguiente la tabla y sus índices ocupan mucho más y las consultas van más lentas. ¿Por qué?</summary>

El `ROLLBACK` solo marcó la transacción como abortada en `pg_xact`. Las 50 millones de filas se escribieron de verdad en la tabla y en sus índices, y siguen ahí: cada consulta que las recorre tiene que comprobar su `xmin` y descartarlas, y los índices tienen entradas que apuntan a ellas.

Las limpiarán la poda y el autovacuum (capítulo 19). Como las filas se añadieron al final de la tabla, VACUUM podrá recortar las páginas vacías del final, pero los índices no encogen: sus páginas libres solo se reutilizan para entradas nuevas, y recuperar el espacio exige `REINDEX` o `REPACK` (19). La lección: cargar en lotes que se confirman por separado y se pueden reanudar, o en una tabla auxiliar que se mueve al final.
</details>

<details class="ej" markdown="1">
<summary>2. Comprueba con dos conexiones que una inserción en una tabla hija espera si otra transacción está borrando la fila padre sin confirmar. ¿Qué pasa al confirmar o abortar el borrado?</summary>

La clave foránea bloquea la fila padre con `FOR KEY SHARE` al insertar la hija, y el `DELETE` la tiene bloqueada en exclusiva, así que la inserción espera:

```py
conn.execute("CREATE TABLE padres (id int PRIMARY KEY)")
conn.execute("CREATE TABLE hijos (id int PRIMARY KEY, padre_id int REFERENCES padres)")
conn.execute("INSERT INTO padres VALUES (1)")
borra = otra_conexion()
borra.execute("DELETE FROM padres WHERE id = 1")        # sin confirmar
inserta = otra_conexion(autocommit=True)
inserta.execute("SET lock_timeout = '200ms'")
try:
    inserta.execute("INSERT INTO hijos VALUES (1, 1)")
except errors.LockNotAvailable:
    print("espera al DELETE")
borra.rollback()                                        # o borra.commit()
inserta.execute("INSERT INTO hijos VALUES (1, 1)")
```

Si el borrado aborta, el padre sigue existiendo y la inserción funciona; si confirma, falla con `ForeignKeyViolation` (lo he comprobado en la 18 y la 19). Es el razonamiento de `UNIQUE`: no se puede decidir hasta saber cómo acaba la otra transacción. Sin `lock_timeout`, la petición se quedaría colgada detrás de una transacción lenta (capítulo 18).
</details>

<details class="ej" markdown="1">
<summary>3. Un endpoint de importación recibe un CSV de 20.000 filas y hace un <code>begin_nested()</code> por fila dentro de una sola transacción. En pruebas va bien; en producción, mientras se ejecuta, todo el servidor va más lento. ¿Qué pasa y cómo lo rediseñas?</summary>

Cada `begin_nested()` que inserta es una subtransacción con su XID. `RELEASE SAVEPOINT` no la saca de la lista de XID en curso: lo integra en la transacción principal, que sigue abierta. A partir de la 65.ª, la caché de subtransacciones se desborda y todos los procesos que toman *snapshots* tienen que consultar `pg_subtrans`, una caché SLRU que con muchas conexiones se convierte en un punto de contención (y en las réplicas puede ser peor).

Rediseños, de más a menos preferible: validar antes con Pydantic e insertar las filas buenas en bloque; usar `INSERT … ON CONFLICT DO NOTHING RETURNING id` y comparar los ids devueltos para saber qué se descartó, sin subtransacciones, o confirmar en lotes pequeños (por ejemplo, 50 filas), de modo que nunca haya más de 64 subtransacciones abiertas. `pg_stat_get_backend_subxact()` dice qué procesos están desbordados.
</details>
