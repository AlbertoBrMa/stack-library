# Copias de seguridad y recuperación

Un martes a las 11:42, una migración mal revisada ejecuta `DELETE FROM pedidos` sin `WHERE`. La réplica (capítulo 22) no te salva: ha aplicado el mismo `DELETE` medio segundo después. La copia de anoche sí existe, pero restaurarla supone perder las once horas de pedidos de hoy. Lo que de verdad quieres es volver a las 11:41:59. Eso se puede hacer, pero solo si lo preparaste antes de necesitarlo.

Vas a ver los dos tipos de copia de PostgreSQL y por qué son tan distintos por dentro: la **lógica** (`pg_dump`, que lee filas con un *snapshot* MVCC) y la **física** (`pg_basebackup`, que copia ficheros y depende del WAL), con el archivado de WAL, la recuperación a un instante (PITR) y la copia incremental de la 17. Lo que necesita un servidor configurado a propósito lo ejecuté en un contenedor `postgres:19-alpine` propio, con las salidas reales; lo demás va en Python, contra el servidor del libro.

```python
import os
import psycopg

DSN = os.environ.get("LIBRO_PG_DSN", "postgresql://postgres:libro@127.0.0.1:55433/libro")
conn = psycopg.connect(DSN, autocommit=True)
ESQUEMA = "c25"
conn.execute(f"DROP SCHEMA IF EXISTS {ESQUEMA} CASCADE")
conn.execute(f"CREATE SCHEMA {ESQUEMA}")
conn.execute(f"SET search_path = {ESQUEMA}")

def filas(sql, *params):
    return conn.execute(sql, params).fetchall()
```

## La copia lógica: una foto MVCC

`pg_dump` es un cliente más: lee el catálogo y las filas y escribe lo necesario para recrearlas. Lo interesante es cómo consigue una copia **consistente** de una base que sigue recibiendo escrituras mientras la lee, durante horas, sin parar a nadie.

La respuesta es MVCC (capítulo 16). `pg_dump` abre una transacción `REPEATABLE READ` de solo lectura: todo lo que lee, tabla tras tabla, se ve como estaba al empezar. Para el volcado en paralelo (`-j`), el proceso principal **exporta** su *snapshot* con `pg_export_snapshot()` y cada *worker* lo adopta con `SET TRANSACTION SNAPSHOT`. Lo puedes reproducir:

```python
conn.execute("CREATE TABLE cuentas (id int PRIMARY KEY, saldo int NOT NULL)")
conn.execute("CREATE TABLE movimientos (cuenta int, importe int)")
conn.execute("INSERT INTO cuentas SELECT n, 100 FROM generate_series(1, 10) AS n")

volcado = psycopg.connect(DSN)
volcado.execute("BEGIN ISOLATION LEVEL REPEATABLE READ, READ ONLY")
foto = volcado.execute("SELECT pg_export_snapshot()").fetchone()[0]
print(volcado.execute("SELECT sum(saldo) FROM c25.cuentas").fetchone())  # => (1000,)

with conn.transaction():  # una transferencia confirmada a mitad del volcado
    conn.execute("UPDATE cuentas SET saldo = saldo - 30 WHERE id = 1")
    conn.execute("INSERT INTO movimientos VALUES (1, -30)")

worker = psycopg.connect(DSN)
worker.execute("BEGIN ISOLATION LEVEL REPEATABLE READ, READ ONLY")
worker.execute(f"SET TRANSACTION SNAPSHOT '{foto}'")
print(worker.execute("SELECT count(*) FROM c25.movimientos").fetchone())  # => (0,)
print(filas("SELECT count(*) FROM movimientos"))  # => [(1,)]
```

El *worker* empezó **después** de la transferencia y no la ve: saldo y movimientos cuadran entre sí aunque el volcado dure horas. El precio está en dos sitios. Una transacción abierta durante horas retiene el horizonte de VACUUM (capítulo 19). Y `pg_dump` toma un `AccessShareLock` en cada tabla que vuelca, que no molesta a lecturas ni escrituras, pero sí a cualquier `ALTER TABLE`:

```python
volcado.execute("LOCK TABLE c25.cuentas IN ACCESS SHARE MODE")  # lo que hace pg_dump
conn.execute("SET lock_timeout = '200ms'")
try:
    conn.execute("ALTER TABLE cuentas ADD COLUMN moneda text")
except psycopg.errors.LockNotAvailable as e:
    print(e.diag.message_primary)  # => canceling statement due to lock timeout
conn.execute("RESET lock_timeout")
worker.close()
volcado.close()
```

Sin `lock_timeout`, la migración esperaría al final del volcado y, con ella, todo lo que llegara detrás (capítulo 18). Es un clásico: «la migración se colgó a las 3», justo cuando se lanza el `pg_dump` diario.

## Formatos de `pg_dump` y `pg_restore`

El formato de texto (`-Fp`) es SQL para `psql`. Los otros (`-Fc` *custom*, `-Fd` directorio, `-Ft` tar) llevan un índice (*TOC*) con el que `pg_restore` elige qué restaurar, en qué orden y en paralelo. En el contenedor, con una base `tienda` de 100.000 pedidos:

```bash
pg_dump -U postgres -Fc -f tienda.dump tienda
pg_restore -l tienda.dump | grep -v '^;'
```

```text
226; 1259 16386 TABLE public pedidos postgres
225; 1259 16385 SEQUENCE public pedidos_id_seq postgres
3501; 0 16386 TABLE DATA public pedidos postgres
3508; 0 0 SEQUENCE SET public pedidos_id_seq postgres
3346; 2606 16397 CONSTRAINT public pedidos pedidos_pkey postgres
3344; 1259 16398 INDEX public pedidos_cliente_idx postgres
```

El orden explica por qué restaurar en lógico es lento: tablas, datos con `COPY` y **después** la clave primaria y los índices, que se construyen de una vez. Una copia lógica no guarda índices, guarda la **receta**, y reconstruirlos en cientos de gigas lleva horas. `pg_restore -j N` reparte el trabajo:

```bash
createdb -U postgres tienda_copia
pg_restore -U postgres -d tienda_copia -j 2 tienda.dump
psql -U postgres -d tienda_copia -Atc "select count(*), sum(total) from pedidos"
```

```text
100000|24950000.00
```

Detalles que suelen pillar:

- **Roles y *tablespaces*** son globales del servidor y no van en el volcado de una base: `pg_dumpall --globals-only`.
- **Las estadísticas del planificador** (capítulo 11) no se incluyen por defecto en la 19 (hace falta `--statistics`). Sin ellas, lanza `ANALYZE` tras restaurar o los primeros planes serán malos.
- **La versión**: `pg_dump` lee servidores más antiguos que él, pero `pg_restore` no promete leer archivos de versiones más nuevas. Para pasar de la 18 a la 19, usa el `pg_dump` de la 19.
- **El formato de texto lleva al principio `\restrict <clave>`** (desde las versiones menores de agosto de 2025), para que un servidor de origen malicioso no pueda colar metacomandos de `psql` en el volcado.

La copia lógica sirve para mover datos entre versiones, copiar una tabla o un esquema y tener una foto independiente del formato físico. No sirve para volver a las 11:41:59: solo tiene el instante en que empezó.

## La copia física: ficheros y WAL

Una copia física copia el directorio de datos tal cual (las páginas de cada relación, `pg_xact`, el control). Se restaura en minutos, sin reconstruir índices, pero solo vale para la misma versión mayor y arquitectura.

Copiar ficheros de un servidor en marcha da una copia **incoherente**: puedes llevarte la página 10 de antes de un cambio y la 11 de después, o media página (*torn page*). La solución es la del capítulo 4: si guardas el WAL generado **desde el principio hasta el final de la copia** y lo reaplicas, cada página acaba bien; las *full-page writes* posteriores al *checkpoint* inicial reparan las páginas a medias. `pg_basebackup` lo hace por el protocolo de replicación (capítulo 22): pide un *checkpoint*, copia los ficheros y recibe en paralelo el WAL (`-X stream`):

```bash
pg_basebackup -U postgres -D base -c fast -X stream -P -v
```

```text
pg_basebackup: initiating base backup, waiting for checkpoint to complete
pg_basebackup: checkpoint completed
pg_basebackup: write-ahead log start point: 0/05000028 on timeline 1
pg_basebackup: starting background WAL receiver
pg_basebackup: created temporary replication slot "pg_basebackup_150"
57473/57473 kB (100%), 1/1 tablespace
pg_basebackup: write-ahead log end point: 0/05000128
pg_basebackup: waiting for background process to finish streaming ...
pg_basebackup: syncing data to disk ...
pg_basebackup: renaming backup_manifest.tmp to backup_manifest
pg_basebackup: base backup completed
```

El *slot* temporal evita que se recicle el WAL que la copia necesita. La copia trae dos ficheros especiales. `backup_label` dice desde dónde reaplicar WAL:

```text
START WAL LOCATION: 0/05000028 (file 000000010000000000000005)
CHECKPOINT LOCATION: 0/05000080
BACKUP METHOD: streamed
BACKUP FROM: primary
START TIME: 2026-11-30 00:59:38 UTC
LABEL: pg_basebackup base backup
START TIMELINE: 1
```

Y `backup_manifest` (desde la 13) es un JSON con el tamaño y el CRC32C de cada fichero y el rango de WAL necesario. `pg_verifybackup base` lo comprueba (`backup successfully verified`): no dice que los datos sean correctos, sino que la copia no se ha estropeado después. Para lo primero están los *checksums* de página, activos por defecto desde la 18. El progreso de una copia se ve en `pg_stat_progress_basebackup` (la columna `backup_type`, completa o incremental, es de la 19):

```python
columnas = {f[0] for f in filas("""SELECT attname FROM pg_attribute
    WHERE attrelid = 'pg_stat_progress_basebackup'::regclass AND attnum > 0""")}
print({"phase", "backup_total", "backup_streamed"} <= columnas)  # => True
```

## Archivado de WAL

Una copia base sola te devuelve al momento en que terminó. Para llegar más lejos necesitas **todo el WAL posterior**: el **archivado** ejecuta `archive_command` (o un módulo de `archive_library`, desde la 15) cada vez que se llena un segmento de WAL (16 MB por defecto). Copia base más archivo continuo permiten reconstruir **cualquier instante** posterior. En el contenedor lo activé al arrancar (`archive_mode` necesita reinicio):

```bash
docker run -d --name dbbook-c25-origen -e POSTGRES_PASSWORD=libro \
  -p 127.0.0.1:60251:5432 postgres:19-alpine \
  -c archive_mode=on -c summarize_wal=on \
  -c "archive_command=mkdir -p /var/lib/postgresql/archivo && test ! -f /var/lib/postgresql/archivo/%f && cp %p /var/lib/postgresql/archivo/%f"
```

`%p` es la ruta del segmento y `%f` su nombre. Un segmento solo cuenta como archivado si el comando devuelve 0; si falla, se reintenta y el WAL **no se recicla**: se acumula en `pg_wal` hasta llenar el disco. Por eso el comando no debe sobrescribir nunca (el `test ! -f`) y hay que vigilarlo. En producción se usan pgBackRest, Barman o WAL-G, que comprimen, cifran, suben a almacenamiento de objetos y gestionan la retención. El servidor del libro no archiva, pero puedes mirar sin tocar nada:

```python
ajustes = dict(filas("SELECT name, setting FROM pg_settings WHERE name IN ('archive_mode', 'wal_level')"))
print(ajustes["archive_mode"], ajustes["wal_level"] in ("replica", "logical"))  # => off True
segmento = filas("SELECT pg_walfile_name(pg_current_wal_lsn())")[0][0]
print(len(segmento), segmento[:8])  # => 24 00000001
print(len(filas("SELECT archived_count, failed_count, last_failed_wal FROM pg_stat_archiver")))  # => 1
```

El nombre del segmento lleva la *timeline* (verás enseguida qué es) y la posición del LSN. Alerta si `failed_count` crece o `last_archived_time` se queda atrás: un archivado roto no da error a la aplicación. `wal_level` debe ser al menos `replica` (el valor por defecto). Y el archivado fija tu **RPO** (cuántos datos puedes perder): como mucho, el segmento a medio llenar; `archive_timeout` fuerza cambios de segmento, y `pg_receivewal` o una réplica bajan la pérdida casi a cero.

## Recuperación a un instante (PITR)

Vamos con el martes de las 11:42. En el contenedor, después de la copia base, inserté 500 pedidos más, apunté la hora y, dos segundos después, provoqué el accidente:

```bash
psql -d tienda -c "INSERT INTO pedidos (cliente, total) SELECT 'tarde_' || n, 10 FROM generate_series(1, 500) n"
psql -d tienda -Atc "select now()"          # 2026-11-30 00:59:56.665284+00
psql -d tienda -c "DELETE FROM pedidos WHERE cliente LIKE 'cliente_%'"   # DELETE 100000
psql -Atc "select pg_switch_wal()"          # cierra el segmento para que se archive
```

Para recuperar, se restaura la copia base en un directorio nuevo, se indica de dónde sacar el WAL (`restore_command`) y hasta dónde llegar, y se crea `recovery.signal`, que pone el servidor en modo recuperación. Lo arranqué como segundo servidor en el mismo contenedor, puerto 5433:

```bash
cp -a base restaurado
cat >> restaurado/postgresql.auto.conf <<CONF
port = 5433
archive_mode = off
restore_command = 'cp /var/lib/postgresql/archivo/%f %p'
recovery_target_time = '2026-11-30 00:59:56.665284+00'
recovery_target_action = 'promote'
CONF
touch restaurado/recovery.signal
pg_ctl -D restaurado -l restaurado.log -w start
```

El log cuenta la recuperación paso a paso:

```text
LOG:  starting backup recovery with redo LSN 0/05000028, checkpoint LSN 0/05000080, on timeline ID 1
LOG:  restored log file "000000010000000000000005" from archive
LOG:  starting point-in-time recovery to 2026-11-30 00:59:56.665284+00
LOG:  redo starts at 0/05000028
LOG:  restored log file "000000010000000000000006" from archive
LOG:  completed backup recovery with redo LSN 0/05000028 and end LSN 0/05000128
LOG:  consistent recovery state reached at 0/05000128
LOG:  database system is ready to accept read-only connections
LOG:  recovery stopping before commit of transaction 678, time 2026-11-30 00:59:58.700268+00
LOG:  redo done at 0/06B5F280 system usage: CPU: user: 0.02 s, system: 0.00 s, elapsed: 0.05 s
LOG:  selected new timeline ID: 2
LOG:  archive recovery complete
LOG:  database system is ready to accept connections
```

```bash
psql -p 5433 -d tienda -Atc "select count(*), count(*) filter (where cliente like 'tarde_%') from pedidos"
```

```text
100500|500
```

Están los 100.000 pedidos originales y los 500 posteriores a la copia. Por dentro:

- **Empieza en el `redo LSN` del `backup_label`**, reaplica el WAL hasta el final de la copia (`consistent recovery state reached`) y sigue con el WAL archivado.
- **El objetivo se comprueba en los registros de *commit***, que llevan la hora: al llegar al primero posterior al instante (la transacción 678, el `DELETE`), para *antes* de aplicarlo. Sus filas ya estaban en el WAL, pero sin *commit* no son visibles: la atomicidad del capítulo 15 a tu favor.
- **Hay una *timeline* nueva**, la 2: su WAL se llama `000000020000…` para no mezclarse con el de la 1, y `00000002.history` anota dónde se bifurcó. Así puedes restaurar varias veces sin pisar nada.

También hay `recovery_target_xid`, `recovery_target_lsn` y `recovery_target_name` (un punto creado con `pg_create_restore_point()`, útil antes de una migración arriesgada). `recovery_target_action = 'pause'` (por defecto) deja el servidor en solo lectura para comprobar antes de promover. Y en el caso real no restauras encima de producción: restauras al lado y copias las filas perdidas con `pg_dump -t` o `COPY`, sin perder lo escrito después del accidente.

## Copia incremental (17 y posteriores)

Una copia completa de 2 TB cada noche es mucho disco. Desde la 17, `pg_basebackup --incremental` copia solo los bloques cambiados desde una copia anterior. Para saber cuáles sin leerlo todo, el proceso **WAL summarizer** (`summarize_wal = on`) resume en `pg_wal/summaries` qué bloques modificó cada tramo de WAL. La copia recibe el manifiesto de la anterior:

```bash
pg_basebackup -U postgres -D incr1 -c fast --incremental=base/backup_manifest
du -sh base incr1
find incr1 -name 'INCREMENTAL.*' | wc -l
```

```text
71.6M	base
31.4M	incr1
1092
```

Cada `INCREMENTAL.<relfilenode>` lleva solo los bloques cambiados (aquí el ahorro es modesto: el `DELETE` había tocado casi todo `pedidos` y el WAL de la copia también cuenta). Una incremental no arranca sola: `pg_combinebackup` reconstruye la copia completa:

```bash
pg_combinebackup base incr1 -o combinado
pg_verifybackup combinado
```

```text
backup successfully verified
```

Si pierdes la copia completa, las incrementales no sirven. Y no sustituyen al archivado: para PITR sigues necesitando el WAL desde la última copia.

## Probar las restauraciones

Una copia que nunca se ha restaurado es una esperanza. Los fallos solo aparecen al restaurar: el archivado que falla en silencio, el segmento que falta, el volcado sin roles, la clave de cifrado que tenía una sola persona o una restauración de nueve horas cuando el negocio admite dos (tu **RTO**). Un ensayo automatizado y periódico:

1. Restaura la última copia en una máquina aparte, con PITR a un instante reciente.
2. Comprueba que arranca y que alcanza el instante pedido (el log lo dice).
3. Comprueba los datos: recuentos de tablas críticas frente a producción, y la integridad física con `amcheck` y `pg_checksums` (este último, con el servidor parado).
4. Mide cuánto ha tardado y compáralo con tu RTO.

`amcheck` verifica que los índices son coherentes con sus invariantes y con la tabla. Es lo mismo que harías sobre la copia restaurada:

```python
conn.execute("CREATE EXTENSION IF NOT EXISTS amcheck SCHEMA public")
conn.execute("SELECT public.bt_index_check('cuentas_pkey', heapallindexed => true)")
print(filas("SELECT count(*) FROM cuentas"))  # => [(10,)]
```

Si `bt_index_check` no lanza error, el índice es coherente y contiene todas las filas. En una restauración real, recorre todos los índices de `pg_index`, y usa `verify_heapam()` para las tablas.

```python
conn.execute(f"DROP SCHEMA {ESQUEMA} CASCADE")
conn.close()
```

## Resumen

- `pg_dump` hace una copia lógica consistente gracias a un *snapshot* `REPEATABLE READ`; con `-j`, los *workers* comparten el *snapshot* exportado.
- Mientras vuelca, retiene el horizonte de VACUUM y tiene un `AccessShareLock` en cada tabla, que bloquea los `ALTER TABLE`.
- `pg_restore` recrea tablas, carga datos y reconstruye índices al final: restaurar en lógico es lento. Roles y *tablespaces* van con `pg_dumpall --globals-only`; las estadísticas, con `--statistics`.
- `pg_basebackup` copia ficheros incoherentes y el WAL necesario para hacerlos coherentes. `backup_label` marca el inicio de la recuperación; `backup_manifest` y `pg_verifybackup` comprueban la copia.
- El archivado de WAL (`archive_command` o `archive_library`) con una copia base permite PITR a cualquier instante. Un archivado roto no avisa a la aplicación: vigila `pg_stat_archiver`.
- PITR reaplica WAL y para antes del primer *commit* posterior al objetivo; al promover, abre una *timeline* nueva.
- Desde la 17, `summarize_wal`, `pg_basebackup --incremental` y `pg_combinebackup` hacen copias incrementales.
- Una copia que no se ha restaurado no cuenta: ensaya la restauración, comprueba con `amcheck` y mide el RTO.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero dice que <code>pg_dump</code> «bloquea la base de datos mientras hace la copia». ¿Tiene razón?</summary>

En parte. `pg_dump` no bloquea lecturas ni escrituras: lee con un *snapshot* MVCC `REPEATABLE READ`, y los `INSERT`, `UPDATE` y `DELETE` siguen funcionando, solo que el volcado no ve sus efectos. Lo que sí hace:

- toma un `AccessShareLock` en cada tabla que vuelca, que entra en conflicto con `AccessExclusiveLock`: un `ALTER TABLE`, `DROP` o `TRUNCATE` sobre esas tablas espera hasta el final del volcado, y todo lo que llegue detrás espera al `ALTER` (capítulo 18);
- mantiene abierta una transacción larga, que impide a VACUUM limpiar las tuplas muertas que se generen mientras dura (capítulo 19).

Así que no bloquea la base de datos, pero sí las migraciones, y engorda las tablas con mucho tráfico si dura horas. Por eso los volcados grandes se hacen sobre una réplica o se sustituyen por copias físicas.
</details>

<details class="ej" markdown="1">
<summary>2. Tienes una copia base del domingo y el archivo de WAL completo. El miércoles a las 10:15:30 alguien hace <code>DROP TABLE facturas</code>. Escribe la configuración de recuperación y explica qué harías después.</summary>

Restaura la copia del domingo en un directorio (o máquina) nuevo, nunca encima de producción, y añade:

```text
restore_command = 'cp /ruta/archivo/%f %p'
recovery_target_time = '2026-12-02 10:15:29+01'
recovery_target_action = 'pause'
```

más un `recovery.signal` vacío. El servidor reaplica el WAL desde el `redo LSN` del `backup_label` y para antes del primer *commit* posterior a las 10:15:29. Pon la zona horaria explícita en la hora, o se interpretará con la del servidor.

Con `pause`, el servidor queda en solo lectura en ese punto. Comprueba que `facturas` existe y tiene los datos esperados. Si te has quedado corto, adelanta el objetivo y reinicia: la recuperación sigue desde donde paró. Si te has pasado, no hay marcha atrás: vuelve a restaurar la copia base con un objetivo anterior. Cuando estés seguro, en lugar de promover y cambiar producción por esta copia, exporta la tabla (`pg_dump -t facturas`) y restáurala en producción: así conservas todo lo escrito en el resto de tablas desde las 10:15. Si sabes el XID o el LSN exacto del `DROP` (por ejemplo, con `pg_walinspect`), `recovery_target_xid` con `recovery_target_inclusive = off` es más preciso que una hora.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: el disco del servidor de producción se llena y PostgreSQL se para. <code>pg_wal</code> ocupa 400 GB. ¿Qué puede estar pasando y qué no debes hacer?</summary>

El servidor solo borra o recicla un segmento de WAL cuando ya no lo necesita nadie. Las causas típicas de acumulación son:

1. **El archivado falla**: `archive_command` devuelve error (credenciales caducadas del almacenamiento, destino lleno, un fichero ya existente con otro contenido). El servidor reintenta y guarda todos los segmentos pendientes. Míralo en `pg_stat_archiver` (`failed_count`, `last_failed_wal`) y en el log.
2. **Un *slot* de replicación abandonado** (capítulo 22): una réplica o un consumidor lógico que ya no existe mantiene el WAL desde su posición. Míralo en `pg_replication_slots` (`active`, `restart_lsn`) y limítalo con `max_slot_wal_keep_size`.
3. **`wal_keep_size` muy grande** o *checkpoints* muy espaciados.

Lo que **no** debes hacer nunca es borrar a mano ficheros de `pg_wal`: pueden ser necesarios para recuperar tras una caída, y sin ellos el servidor puede no arrancar o arrancar con datos corruptos. Arregla la causa (el destino del archivado o el *slot*), libera espacio en otro sitio o amplía el disco, y deja que el servidor recicle él solo los segmentos tras el siguiente *checkpoint*. Después, añade alertas sobre el tamaño de `pg_wal` y los fallos de archivado.
</details>
