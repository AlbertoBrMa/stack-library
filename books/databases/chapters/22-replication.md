# Replicación

Un servidor de base de datos es un punto único de fallo: si cae, tu API espera a que lo restaures de una copia (capítulo 25) y pierde lo escrito desde entonces. La replicación mantiene copias **vivas** en otras máquinas, con milisegundos de retraso, para tomar el relevo y repartir lecturas. Y trae sus preguntas: ¿por qué el usuario que guarda su perfil ve el antiguo al recargar? ¿Por qué un informe en la réplica muere con `conflict with recovery`? ¿Por qué una suscripción olvidada llena el disco del primario?

PostgreSQL tiene dos replicaciones. La **física** reenvía el WAL (capítulo 4) y produce una copia idéntica byte a byte; la **lógica** lo decodifica en cambios de filas y los aplica en otra base de datos. Las demostraciones usan contenedores propios de PostgreSQL 19 (primario, réplica y suscriptor) con su salida real; lo que no necesita otro servidor se ejecuta contra el tuyo.

```python
import os

import psycopg

DSN = os.environ.get("LIBRO_PG_DSN", "postgresql://postgres:libro@127.0.0.1:55433/libro")
conn = psycopg.connect(DSN, autocommit=True)
ESQUEMA = "c22"
conn.execute(f"DROP SCHEMA IF EXISTS {ESQUEMA} CASCADE")
conn.execute(f"CREATE SCHEMA {ESQUEMA}")
conn.execute(f"SET search_path = {ESQUEMA}")

def filas(sql, *params):
    return conn.execute(sql, params).fetchall()

def plan(sql, *params):
    return "\n".join(f[0] for f in conn.execute("EXPLAIN (COSTS OFF) " + sql, params))

conn.execute("CREATE TABLE pedidos (id int PRIMARY KEY, cliente text NOT NULL, total numeric(10, 2))")
```

## El WAL como flujo: LSN y posiciones

Si el WAL basta para reconstruir los datos tras una caída (capítulo 4), también basta para construir **otra copia**: una réplica es un servidor en recuperación permanente que recibe el WAL por la red. Cada posición del WAL es un **LSN**, un desplazamiento en bytes de 64 bits escrito como dos mitades hexadecimales; comparar primario y réplica es restar LSN:

```python
antes = conn.execute("SELECT pg_current_wal_lsn()").fetchone()[0]
conn.execute("INSERT INTO pedidos SELECT g, 'c' || g, g FROM generate_series(1, 10000) g")
despues = conn.execute("SELECT pg_current_wal_lsn()").fetchone()[0]
distancia = filas("SELECT pg_wal_lsn_diff(%s, %s)", despues, antes)[0][0]

def a_bytes(lsn):
    alto, bajo = lsn.split("/")
    return (int(alto, 16) << 32) + int(bajo, 16)

print(type(despues).__name__, a_bytes(despues) - a_bytes(antes) == distancia)  # => str True
print(distancia > 100_000)  # => True
print(len(filas("SELECT pg_walfile_name(%s)", despues)[0][0]))  # => 24
```

Diez mil filas son cientos de KB de WAL. `pg_walfile_name` da el segmento de 16 MB de un LSN: línea temporal (*timeline*, que cambia en un *failover*) y número de segmento. Tu servidor, por cierto, no es una réplica:

```python
print(filas("SELECT pg_is_in_recovery()"))  # => [(False,)]
```

## Replicación física en *streaming*

En el primario bastan `wal_level = replica` (por defecto), un rol con `REPLICATION` y una línea de `pg_hba.conf` para la pseudo-base `replication` (`all` **no** la incluye). En la réplica:

```bash
pg_basebackup -h dbbook-c22-primario -U repl -D "$PGDATA" -R -X stream -C -S replica1 -P
```

`pg_basebackup` copia el directorio de datos en caliente (capítulo 25), `-X stream` trae el WAL generado mientras tanto, `-C -S replica1` crea un **slot de replicación** y `-R` deja un `standby.signal` y la conexión al primario en `postgresql.auto.conf`:

```text
primary_conninfo = 'user=repl password=repl channel_binding=prefer host=''dbbook-c22-primario'' port=5432 sslmode=prefer …'
primary_slot_name = 'replica1'
```

Al arrancar, la réplica reproduce el WAL de la copia y pide el resto al primario:

```text
LOG:  starting backup recovery with redo LSN 0/02000028, checkpoint LSN 0/02000080, on timeline ID 1
LOG:  entering standby mode
LOG:  consistent recovery state reached at 0/02000128
LOG:  database system is ready to accept read-only connections
LOG:  started streaming WAL from primary at 0/03000000 on timeline 1
```

En el primario, un **walsender** por réplica lee el WAL y lo envía; en la réplica, el **walreceiver** lo escribe en `pg_wal` y el proceso *startup*, el de la recuperación tras una caída, lo aplica. El primario lo ve en `pg_stat_replication`:

```text
{'application_name': 'replica1', 'state': 'streaming',
 'sent_lsn': '0/03000060', 'write_lsn': '0/03000060', 'flush_lsn': '0/03000060', 'replay_lsn': '0/03000060',
 'write_lag': timedelta(microseconds=18412), 'flush_lag': timedelta(microseconds=23377),
 'replay_lag': timedelta(microseconds=23382), 'sync_state': 'async'}
```

Las cuatro posiciones son las etapas: **enviado**, **escrito** por la réplica (en la caché del sistema operativo), **volcado** con `fsync` y **aplicado**, ya visible para sus consultas. Los `*_lag` son tiempos que mide el primario. Desde la réplica, `pg_stat_wal_receiver`, `pg_last_wal_replay_lsn()` y, en la 19, `pg_stat_recovery`:

```text
{'promote_triggered': False, 'last_replayed_end_lsn': '0/03000060', 'last_replayed_tli': 1,
 'replay_end_lsn': '0/03000060', 'recovery_last_xact_time': None, 'pause_state': 'not paused', …}
```

La réplica es de solo lectura (`cannot execute CREATE TABLE in a read-only transaction`, 25006) y anuncia `in_hot_standby = on`, que libpq usa con `target_session_attrs=read-write` para encontrar el primario en una lista de servidores.

### El retraso

Tras insertar dos millones de filas, midiendo cada 0,3 s lo que le falta a la réplica:

```text
('12 MB', '16 MB', '16 MB', timedelta(microseconds=167575))   ← sin enviar, sin volcar, sin aplicar, replay_lag
('0 bytes', '0 bytes', '0 bytes', timedelta(microseconds=94063))
```

Doce megas sin enviar al terminar; un tercio de segundo después, al día. El retraso crece con la red, con un disco más lento en la réplica (que aplica con un solo proceso lo que el primario genera con muchos) y con los conflictos de consultas. Alerta sobre él en bytes, con `pg_wal_lsn_diff(pg_current_wal_lsn(), replay_lsn)`.

### El *slot* físico

Sin *slot*, el primario recicla el WAL viejo tras cada *checkpoint*, y una réplica que se queda atrás puede pedir un segmento que ya no existe y tener que reconstruirse. El *slot* hace que el primario **guarde el WAL hasta que la réplica lo confirme**:

```text
{'slot_name': 'replica1', 'slot_type': 'physical', 'active': True, 'restart_lsn': '0/03000060', 'wal_status': 'reserved'}
```

El precio: una réplica muerta hace crecer `pg_wal` del primario hasta llenar el disco, y entonces cae el primario. Para eso están `max_slot_wal_keep_size` (por defecto `-1`, sin límite) e `idle_replication_slot_timeout` (18+), que invalidan el *slot*. Vigila `pg_replication_slots` como vigilas el disco.

## Síncrona frente a asíncrona

Por defecto es **asíncrona**: el `COMMIT` vuelve cuando el WAL está en el disco del primario, y lo confirmado en los últimos milisegundos puede perderse en un *failover*. Con `synchronous_standby_names`, el primario espera a las réplicas indicadas, y `synchronous_commit` (capítulo 4) dice a qué:

| `synchronous_commit` | El `COMMIT` espera a que la réplica… |
|---|---|
| `remote_write` | lo haya escrito (aún sin `fsync`) |
| `on` | lo haya volcado a su disco |
| `remote_apply` | lo haya aplicado: ya es visible en ella |

Con los contenedores en el mismo equipo (sin red de por medio), 200 *commits* seguidos dieron:

```text
asíncrona: 10.75 ms por commit
síncrona, synchronous_commit=on: 13.15 ms por commit
síncrona, synchronous_commit=remote_write: 12.28 ms por commit
síncrona, synchronous_commit=remote_apply: 19.07 ms por commit
```

Con la réplica en otra zona, súmale la red a cada `COMMIT`. Y si la única réplica síncrona deja de responder, **los *commits* esperan para siempre**. Congelé la réplica (`docker pause`) y cancelé el `INSERT` a los dos segundos:

```text
WARNING  canceling wait for synchronous replication due to user request
         | The transaction has already committed locally, but might not have been replicated to the standby.
volvió a los 2.0 s
('Dani',)
```

La transacción **ya estaba confirmada** en el primario; solo se canceló la espera. La replicación síncrona no es una transacción distribuida: garantiza que, si el `COMMIT` vuelve sin aviso, la réplica lo tiene, no que no exista si falla. Para no depender de una réplica, usa `ANY 1 (r1, r2)`, y elige por transacción con `SET LOCAL synchronous_commit`.

## Leer tus propias escrituras: `WAIT`

El usuario guarda su perfil en el primario y la siguiente petición, servida por una réplica, le enseña el antiguo. Antes se leía del primario unos segundos tras escribir, o se usaba `remote_apply`. La 19 añade **`WAIT FOR LSN`**, que en la réplica espera a que se aplique una posición del WAL. Para ver el efecto, puse `recovery_min_apply_delay = '2s'` en la réplica:

```py
# P: conexión al primario; R: conexión a la réplica
P.execute("INSERT INTO perfiles VALUES (1, 'Ana')")
lsn = P.execute("SELECT pg_current_wal_insert_lsn()").fetchone()[0]
print("réplica, al instante:", R.execute("SELECT nombre FROM perfiles WHERE id = 1").fetchone())
print(R.execute(f"WAIT FOR LSN '{lsn}' WITH (TIMEOUT '10s')").fetchone())
print("réplica, tras WAIT:", R.execute("SELECT nombre FROM perfiles WHERE id = 1").fetchone())
```

```text
lsn del commit: 0/1F069CC0
réplica, al instante: None
('success',)
esperó 2.0 s
réplica, tras WAIT: ('Ana',)
```

En una API: tras escribir, guardas el LSN del primario para ese usuario, y su siguiente lectura en la réplica empieza con `WAIT FOR LSN` y un límite corto; si vence, lees del primario. Vencer el `TIMEOUT` es un error, salvo con `NO_THROW`:

```text
QueryCanceled 57014 timed out while waiting for target LSN 0/1F069D68 to be replayed; current standby_replay LSN 0/1F069D40
('timeout',)
```

`WAIT` no vale dentro de una transacción que ya tiene *snapshot*, que no vería los cambios aunque llegaran:

```text
ObjectNotInPrerequisiteState 55000 WAIT cannot be executed while the current transaction holds a snapshot
DETAIL:  This transaction runs at an isolation level higher than READ COMMITTED, so it holds a snapshot from its first query until it ends.
```

`MODE` elige la etapa (`standby_replay` por defecto, `standby_write`, `standby_flush` o `primary_flush`, para el primario).

## *Hot standby* y conflictos de consulta

La réplica aplica el WAL mientras ejecuta consultas, y a veces chocan. VACUUM en el primario elimina tuplas que ninguna transacción **del primario** necesita (capítulo 19), pero un informe en la réplica con un *snapshot* antiguo aún las ve. Al llegar ese WAL, la réplica espera hasta `max_standby_streaming_delay` (30 s por defecto) y luego cancela. Con `1s`, un informe `REPEATABLE READ` en la réplica mientras el primario borra media tabla y pasa VACUUM:

```text
informe empieza: (2000000,)
SerializationFailure 40001 terminating connection due to conflict with recovery
DETAIL:  User query might have needed to see row versions that must be removed.
HINT:  In a moment you should be able to reconnect to the database and repeat your command.
(1, 0)     ← confl_snapshot y confl_lock en pg_stat_database_conflicts
```

Como la transacción estaba ociosa, cortó la conexión entera. También hay conflictos por bloqueos (un `ALTER TABLE` en el primario frente a una lectura en la réplica). Tres salidas, cada una con su precio:

- **Subir `max_standby_streaming_delay`**: más retraso; vale para una réplica de analítica, no para la de *failover*.
- **`hot_standby_feedback = on`**: la réplica comunica su `xmin` (con *slot*, es el `xmin` del *slot*) y el primario no limpia lo que ella ve. El precio es *bloat* en el primario:

```text
informe empieza: (500000,)
slot: ('replica1', '684')
VACUUM: tuples: 36 removed, 720210 remain, 250000 are dead but not yet removable
informe sigue: (500000,)
```

- **Reintentar**: es un 40001, como un fallo de serialización (capítulo 17).

## Replicación lógica

La física copia el clúster entero a la misma versión mayor. Para replicar **unas tablas**, a otra versión (actualizar sin parada), a una base con escrituras propias o a otro sistema, está la lógica: un *walsender* **decodifica** el WAL en cambios de filas con un *plugin* de salida, y un *apply worker* del suscriptor los ejecuta. Hasta la 18 exigía `wal_level = logical` y un reinicio; en la 19, con `replica`, el `effective_wal_level` sube solo a `logical` mientras exista un *slot* lógico. Míralo con el *plugin* de ejemplo `test_decoding`:

```python
try:
    conn.execute("SELECT pg_create_logical_replication_slot('c22_slot', 'test_decoding')")
    creado = True
except psycopg.errors.ObjectNotInPrerequisiteState as e:
    creado = False
    print(e)  # (en la 18) logical decoding requires "wal_level" >= "logical"
print(creado == (conn.info.server_version >= 190000))  # => True
if creado:
    try:
        print(conn.execute("SHOW effective_wal_level").fetchone()[0])  # => logical
        conn.execute("INSERT INTO pedidos VALUES (20001, 'Ana', 9.5)")
        conn.execute("UPDATE pedidos SET total = 10 WHERE id = 20001")
        cambios = filas("SELECT data FROM pg_logical_slot_get_changes('c22_slot', NULL, NULL)")
        for (dato,) in cambios:
            if dato.startswith("table"):
                print(dato)
    finally:
        conn.execute("SELECT pg_drop_replication_slot('c22_slot')")
```

```text
table c22.pedidos: INSERT: id[integer]:20001 cliente[text]:'Ana' total[numeric]:9.50
table c22.pedidos: UPDATE: id[integer]:20001 cliente[text]:'Ana' total[numeric]:10.00
```

Eso es la replicación lógica: el WAL leído como cambios de filas, agrupados por transacción y solo de las confirmadas. El *slot* recuerda hasta dónde leyó el consumidor (`confirmed_flush_lsn`). Debezium y otras herramientas de *change data capture* usan lo mismo con `pgoutput`.

### Publicaciones y suscripciones

Entre servidores, el primario define **publicaciones** y el suscriptor, una **suscripción**. Las tablas hay que crearlas en los dos lados:

```sql
-- en el primario
CREATE TABLE pedidos (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, cliente text NOT NULL, total numeric(10,2));
CREATE PUBLICATION pub_pedidos FOR TABLE pedidos;
CREATE PUBLICATION pub_secuencias FOR ALL SEQUENCES;   -- novedad de la 19

-- en el suscriptor, la misma tabla y:
CREATE SUBSCRIPTION sus_pedidos
    CONNECTION 'host=dbbook-c22-primario dbname=libro user=postgres password=…'
    PUBLICATION pub_pedidos, pub_secuencias;
```

`CREATE SUBSCRIPTION` crea un *slot* lógico en el primario, copia los datos existentes con `COPY` y aplica los cambios desde ese punto:

```text
{'count': 1000, 'max': 1000}                       ← en el suscriptor, tras la copia inicial
{'slot_name': 'replica1', 'plugin': None, 'slot_type': 'physical', 'active': True, 'wal_status': 'reserved'}
{'slot_name': 'sus_pedidos', 'plugin': 'pgoutput', 'slot_type': 'logical', 'active': True, 'wal_status': 'reserved'}
{'srsubstate': 'r', 'count': 2}                    ← tabla y secuencia, en estado «ready»
```

Las secuencias no pasan por el decodificador, y tras migrar había que ajustarlas a mano. En la 19, `FOR ALL SEQUENCES` las publica, aunque no en continuo: se copian al principio y cuando lo pides:

```text
{'id': 1001, 'cliente': 'nuevo', 'total': Decimal('42.00')}   ← la fila llega sola
{'last_value': 1000}                                          ← la secuencia, no
{'last_value': 1001}                                          ← tras ALTER SUBSCRIPTION sus_pedidos REFRESH SEQUENCES
```

### Conflictos y DDL

El suscriptor admite escrituras propias, y si una choca con un cambio que llega, el *apply worker* falla y reintenta en bucle. Inserté en el suscriptor el `id` 1002 antes que el primario:

```text
ERROR:  conflict detected on relation "public.pedidos": conflict=insert_exists
DETAIL:  Could not apply remote change: remote row (1002, del primario, 7.00).
	Key already exists in unique index "pedidos_pkey", modified in transaction 676: key (id)=(1002), local row (1002, local, 1.00).
{'subname': 'sus_pedidos', 'apply_error_count': 2, 'confl_insert_exists': 2}
{'slot_name': 'sus_pedidos', 'active': False, 'retenido': '7161 kB'}
```

Desde la 18 los conflictos se registran por tipo y se cuentan en `pg_stat_subscription_stats`; la 19 añade `retain_dead_tuples` y la detección de `update_deleted`. Mientras tanto, el *slot* está inactivo y el primario retiene WAL. Al borrar la fila local, la replicación siguió sola. El DDL tampoco viaja: aplica las migraciones que añaden columnas **primero en el suscriptor**, y las que quitan, primero en el primario.

### El *slot* que llena el disco

Los consumidores lógicos (un suscriptor desactivado, un Debezium parado) se olvidan con facilidad. Desactivé la suscripción e inserté medio millón de filas:

```text
{'slot_name': 'sus_pedidos', 'active': False, 'wal_status': 'reserved', 'retenido': '71 MB', 'inactivo': True}
```

Ese WAL no se recicla mientras el *slot* exista, y el *slot* lógico retiene además el `catalog_xmin`, que frena a VACUUM en el catálogo. Al reactivarla, se puso al día. Si un consumidor ya no existe, borra su *slot*.

## *Failover*

Promover una réplica es `SELECT pg_promote()`: termina la recuperación, elige una **nueva línea temporal** y acepta escrituras:

```text
{'pg_is_in_recovery': True, 'timeline_id': 1}
{'pg_promote': True}
{'pg_is_in_recovery': False}
{'timeline_id': 2}
```

La línea temporal separa el WAL de la nueva primaria del que aún escriba la vieja. Lo difícil no es promover, sino **asegurarse de que la vieja ya no escribe**. En la demostración seguía viva:

```text
vieja: ('escrito en la vieja',) nueva: ('escrito en la nueva',)
```

Dos primarios con escrituras distintas para la misma clave: un *split brain*. Para reincorporar la vieja hay que rebobinarla con `pg_rewind` o reconstruirla, y lo escrito solo en ella se pierde. Por eso el *failover* lo deciden herramientas como Patroni (con etcd) o el servicio gestionado, que aíslan al viejo y mueven la dirección de la aplicación. Además, los *slots* no viajan con `pg_basebackup`: la nueva primaria no tenía ninguno y el suscriptor lógico seguía en la vieja. Para eso están, desde la 17, los *slots* sincronizados (`failover = true` en la suscripción, `sync_replication_slots` en la réplica), que no probé aquí.

## Resumen

- La replicación física envía el WAL a réplicas que están en recuperación permanente: copia exacta del clúster, solo lectura, misma versión mayor. Se monta con `pg_basebackup -R` y un *slot*.
- `pg_stat_replication` muestra cuatro posiciones (enviado, escrito, volcado, aplicado) y sus retrasos. Mide el retraso en bytes con `pg_wal_lsn_diff`.
- Los *slots* evitan que la réplica se quede sin WAL, pero una réplica o un consumidor muerto llena el disco del primario: `max_slot_wal_keep_size`, `idle_replication_slot_timeout` y vigilancia.
- La replicación síncrona espera a la réplica en cada `COMMIT` (`remote_write`, `on`, `remote_apply`). Si la réplica no responde, los *commits* se cuelgan, y cancelarlos no deshace lo ya confirmado.
- `WAIT FOR LSN` (19) resuelve «leer tus propias escrituras» en una réplica, con tiempo límite.
- En *hot standby*, VACUUM del primario choca con consultas largas de la réplica: más retraso, `hot_standby_feedback` (con *bloat* en el primario) o reintentos del 40001.
- La replicación lógica decodifica el WAL en cambios de filas; en la 19 basta `wal_level = replica` y las secuencias se pueden publicar. No replica DDL y sus conflictos detienen la suscripción.
- El *failover* crea una nueva *timeline*. Lo difícil es aislar al primario viejo: eso es trabajo de Patroni o del servicio gestionado.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una réplica física tiene <code>replay_lag</code> de 40 segundos, pero <code>write_lag</code> y <code>flush_lag</code> de milisegundos. ¿Dónde está el cuello de botella y qué causas probables hay?</summary>

El WAL **llega** a la réplica y se guarda en su disco casi al instante: red y escritura van bien. Lo que se retrasa es **aplicarlo**. Las causas típicas son:

- **Conflictos con consultas**: una consulta larga en la réplica obliga al proceso de recuperación a esperar hasta `max_standby_streaming_delay`. Se ve en `pg_stat_database_conflicts` (si al final cancela) y en los *wait events* del proceso *startup* en `pg_stat_activity`.
- **Un solo proceso aplica todo**: el primario genera WAL con muchos *backends* en paralelo, y la réplica lo aplica con uno. Una carga intensa (un `UPDATE` masivo, la creación de un índice) puede superar su ritmo, sobre todo si su disco es más lento o su `shared_buffers` más pequeño.
- **Una pausa o un retraso configurado**: `pg_wal_replay_pause()` o `recovery_min_apply_delay`, que `pg_stat_recovery.pause_state` y la configuración delatan.

Si esa réplica es la de *failover*, 40 segundos de WAL sin aplicar son 40 segundos que habría que aplicar antes de que pudiera tomar el relevo.
</details>

<details class="ej" markdown="1">
<summary>2. Con <code>test_decoding</code>, comprueba que una transacción que hace <code>ROLLBACK</code> no aparece en el <i>slot</i> lógico y que el <code>DELETE</code> enseña la clave primaria (solo en la 19 o con <code>wal_level = logical</code>).</summary>

```python
conn.execute("CREATE TABLE c22.notas (id int PRIMARY KEY, texto text)")
try:
    conn.execute("SELECT pg_create_logical_replication_slot('c22_ej', 'test_decoding')")
    hay_slot = True
except psycopg.errors.ObjectNotInPrerequisiteState:
    hay_slot = False
if hay_slot:
    try:
        with psycopg.connect(DSN) as otra:
            otra.execute("INSERT INTO c22.notas VALUES (1, 'se deshace')")
            otra.rollback()
            otra.execute("INSERT INTO c22.notas VALUES (2, 'se queda')")
            otra.commit()
        conn.execute("DELETE FROM c22.notas WHERE id = 2")
        cambios = [d for (d,) in filas("SELECT data FROM pg_logical_slot_get_changes('c22_ej', NULL, NULL)") if d.startswith("table")]
        print(cambios[0])  # => table c22.notas: INSERT: id[integer]:2 texto[text]:'se queda'
        print(cambios[1])  # => table c22.notas: DELETE: id[integer]:2
        print(len(cambios))  # => 2
    finally:
        conn.execute("SELECT pg_drop_replication_slot('c22_ej')")
```

El `INSERT` deshecho sí escribió WAL (las tuplas se escriben antes de saber si se confirmarán, capítulo 16), pero el decodificador agrupa los cambios por transacción y solo entrega las que llegan a `COMMIT`. El `DELETE` solo lleva la **identidad de réplica**, que por defecto es la clave primaria: es lo que el suscriptor necesita para encontrar la fila. Sin clave primaria, una tabla publicada no admite `UPDATE` ni `DELETE` salvo que definas `REPLICA IDENTITY FULL`, que manda la fila entera y obliga al suscriptor a buscarla sin índice.
</details>

<details class="ej" markdown="1">
<summary>3. Tu API (FastAPI con SQLAlchemy) quiere mandar las lecturas a una réplica. El equipo de producto se queja de que, tras editar un artículo, a veces se ve la versión anterior. Diseña una solución con lo que has visto.</summary>

Es el problema de leer tus propias escrituras. Con la 19:

1. En cada petición que escribe, tras el `commit`, pide al primario `SELECT pg_current_wal_lsn()` y guárdalo para ese usuario (en la sesión, en una *cookie* firmada o en Redis), con una caducidad de unos segundos.
2. En las peticiones que leen, si el usuario tiene un LSN pendiente, la primera sentencia en la réplica es `WAIT FOR LSN '<lsn>' WITH (TIMEOUT '200ms', NO_THROW)`. Con `success`, lees de la réplica; con `timeout`, lees del primario. Hazlo fuera de una transacción `REPEATABLE READ` o antes de su primera consulta.
3. Los usuarios sin escrituras recientes leen directamente de la réplica.

Sin la 19, la variante clásica es fijar al usuario al primario durante unos segundos tras escribir, o comparar `pg_last_wal_replay_lsn()` de la réplica con el LSN guardado. `remote_apply` en esas escrituras también funciona, pero penaliza cada `COMMIT` y se cuelga si la réplica cae. En SQLAlchemy, todo esto encaja en un `Session` con `get_bind` personalizado o con dos *engines*; lo importante del lado del servidor es que el LSN es la forma exacta de decir «hasta aquí».
</details>

```python
conn.execute(f"DROP SCHEMA {ESQUEMA} CASCADE")
conn.close()
```
