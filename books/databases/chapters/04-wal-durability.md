# WAL y durabilidad

Tu endpoint hace `session.commit()`, PostgreSQL contesta `COMMIT` y la API devuelve un 201. Un segundo después se va la luz. ¿Está el pedido? Sí, si no has tocado la configuración. Este capítulo explica qué escribe PostgreSQL antes de contestar, por qué no escribe las páginas de la tabla y qué hace al arrancar tras una caída.

El mecanismo es el **WAL** (*write-ahead log*), sobre el que se apoyan también la atomicidad (capítulo 15), la replicación (capítulo 22) y la recuperación a un instante (capítulo 25). Vas a leer registros WAL con `pg_walinspect`, contar los `fsync` de cada `COMMIT`, entender los *checkpoints* y las *full-page writes*, y matar un servidor con `kill -9` para verlo recuperarse.

## El problema: escribir las páginas en su sitio

Las páginas de 8 KB (capítulo 2) se modifican en el *buffer pool* y se quedan ahí, sucias (capítulo 3). Si cada `COMMIT` escribiera todas las páginas que tocó:

- **Sería lento.** Una transferencia toca páginas de la tabla y de cada índice: escrituras aleatorias en varios ficheros, con un `fsync` por fichero.
- **No sería atómico.** Si la luz se va entre la página de la cuenta de origen y la de destino, el dinero desaparece. Ni siquiera una página es atómica: el disco trabaja en bloques de 4 KB o 512 bytes, así que una página puede quedar a medias (*torn page*).

La solución es escribir primero **un diario de lo que se va a cambiar**, en el que solo se añade al final y cada cambio ocupa pocos bytes («en la página 0 de la tabla 16819, la tupla 1 pasa a valer esto»). Es escritura secuencial, y un `fsync` del diario hace durable toda la transacción. Las páginas se escriben después y, si se pierden, se reconstruyen repitiendo el diario.

Dos reglas bastan: **ninguna página modificada llega al disco antes que el registro WAL que describe su cambio**, y **el `COMMIT` no contesta hasta que su registro está en disco**. Las vas a implementar en Python en el proyecto del capítulo 5.

## Registros WAL y LSN

El WAL vive en `pg_wal/`, en **segmentos** de 16 MB con nombres de 24 cifras hexadecimales: 8 para la línea temporal (*timeline*, que cambia al promocionar una réplica) y 16 para la posición. Cada byte del WAL tiene una dirección de 64 bits, el **LSN** (*log sequence number*). Prepara el esquema y las extensiones: `pg_walinspect` lee el WAL desde SQL (existe desde la 15) y `pageinspect` ya la conoces del capítulo 2.

```python
import os
import time

import psycopg

DSN = os.environ.get("LIBRO_PG_DSN", "postgresql://postgres:libro@127.0.0.1:55433/libro")
conn = psycopg.connect(DSN, autocommit=True)
ESQUEMA = "c04"
conn.execute(f"DROP SCHEMA IF EXISTS {ESQUEMA} CASCADE")
conn.execute(f"CREATE SCHEMA {ESQUEMA}")
conn.execute("CREATE EXTENSION IF NOT EXISTS pg_walinspect SCHEMA public")
conn.execute("CREATE EXTENSION IF NOT EXISTS pageinspect SCHEMA public")
conn.execute(f"SET search_path = {ESQUEMA}, public")

def filas(sql, *params):
    return conn.execute(sql, params).fetchall()

def plan(sql, *params):
    return "\n".join(f[0] for f in conn.execute("EXPLAIN (COSTS OFF) " + sql, params))

fichero = filas("SELECT pg_walfile_name(pg_current_wal_lsn())")[0][0]
print(len(fichero), fichero[:8])  # => 24 00000001
print(filas("SHOW wal_segment_size")[0][0])  # => 16MB
```

Hay tres LSN «actuales», y su diferencia es el capítulo en pequeño: `pg_current_wal_insert_lsn()` dice hasta dónde se ha **insertado** WAL en los *WAL buffers* (memoria compartida); `pg_current_wal_lsn()`, hasta dónde se ha **escrito** al sistema operativo, y `pg_current_wal_flush_lsn()`, hasta dónde se ha **sincronizado** con el disco. Solo lo que queda por detrás de este último sobrevive a un corte de luz.

`wal_de` ejecuta unas sentencias en una transacción y devuelve los registros WAL con su identificador de transacción (capítulo 16):

```python
conn.execute("CREATE TABLE cuentas (id int PRIMARY KEY, saldo int NOT NULL)")
conn.execute("INSERT INTO cuentas SELECT g, 100 FROM generate_series(1, 10) g")

def wal_de(*sentencias):
    inicio = filas("SELECT pg_current_wal_insert_lsn()")[0][0]
    with conn.transaction():
        for sentencia in sentencias:
            conn.execute(sentencia)
        xid = filas("SELECT pg_current_xact_id()::xid::text")[0][0]
    return filas(
        """SELECT resource_manager, record_type, start_lsn, end_lsn, record_length
           FROM pg_get_wal_records_info(%s, pg_current_wal_insert_lsn())
           WHERE xid::text = %s""",
        inicio, xid,
    )

regs = wal_de(
    "UPDATE cuentas SET saldo = saldo - 10 WHERE id = 1",
    "UPDATE cuentas SET saldo = saldo + 10 WHERE id = 2",
)
print([(r[0], r[1]) for r in regs])  # => [('Heap', 'HOT_UPDATE'), ('Heap', 'HOT_UPDATE'), ('Transaction', 'COMMIT')]
```

Dos cambios en el *heap* (un `HOT_UPDATE` no toca los índices, capítulo 16) y el `COMMIT`. Cada registro pertenece a un *resource manager*, el módulo que sabe repetirlo en la recuperación (`Heap`, `Btree`, `Transaction`…). En mis pruebas, los tres suman 184 bytes de WAL (71 + 71 + 34, alineados a 8): escribir las páginas habría costado 8 KB por página. La 19 muestra la parte baja del LSN con ocho cifras (`0/747EEC00`) y la 18 sin ceros a la izquierda (`0/4AC2EB40`); compara LSN con el tipo `pg_lsn`, nunca como texto.

El enlace entre WAL y páginas es el campo `pd_lsn` de la cabecera de página (capítulo 2): el final del último registro que la modificó.

```python
pagina = filas("SELECT lsn FROM page_header(get_raw_page('cuentas', 0))")[0][0]
print(filas("SELECT %s::pg_lsn = %s::pg_lsn", pagina, regs[1][3])[0][0])  # => True
```

Antes de escribir una página sucia, el gestor de buffers sincroniza el WAL hasta su `pd_lsn` (`FlushBuffer`, en `src/backend/storage/buffer/bufmgr.c`): la regla del WAL en código. En la recuperación, si la página del disco tiene un `pd_lsn` posterior al registro, el cambio ya está aplicado y se salta.

!!! nota "Garantía y detalle de implementación"
    El estándar SQL solo exige que lo confirmado sea durable. El registro anticipado es casi universal (InnoDB tiene su *redo log*; SQLite, un *journal* o su modo WAL), pero el formato de los registros y `pg_walinspect` son de PostgreSQL y cambian entre versiones mayores.

## Qué espera tu `COMMIT`: el `fsync`

Al ejecutar `COMMIT`, tu *backend* (capítulo 1) inserta el registro en los *WAL buffers* y, por defecto, **espera a que el WAL esté sincronizado hasta ese registro**: si nadie lo ha hecho ya, lo escribe y llama él mismo a `fdatasync` (lo elige `wal_sync_method`). Solo entonces contesta. Desde la 18, `pg_stat_get_backend_io()` da la E/S de un *backend* concreto, WAL incluido, así que puedes contar solo tus `fsync` aunque haya más clientes:

```python
conn.execute("CREATE TABLE eventos (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, tipo text)")

def fsyncs_mios():
    conn.execute("SELECT pg_stat_force_next_flush()")
    return filas(
        "SELECT sum(fsyncs)::int FROM pg_stat_get_backend_io(pg_backend_pid()) WHERE object = 'wal'"
    )[0][0]

def insertar(n, modo="on", una_transaccion=False):
    conn.execute(f"SET synchronous_commit = {modo}")
    antes, t0 = fsyncs_mios(), time.perf_counter()
    if una_transaccion:
        with conn.transaction():
            for _ in range(n):
                conn.execute("INSERT INTO eventos (tipo) VALUES ('clic')")
    else:
        for _ in range(n):
            conn.execute("INSERT INTO eventos (tipo) VALUES ('clic')")  # autocommit
    segundos = time.perf_counter() - t0
    conn.execute("SET synchronous_commit = on")
    return fsyncs_mios() - antes, segundos

f_on, t_on = insertar(200)
f_off, t_off = insertar(200, modo="off")
f_una, t_una = insertar(200, una_transaccion=True)
print(f_on >= 200, f_off <= 2, f_una <= 2)  # => True True True
print(t_off < t_on, t_una < t_on)  # => True True
```

Doscientas transacciones, doscientos `fsync`. En mi portátil, 500 inserciones en *autocommit* tardaron 2,66 s (unos 5 ms por `fsync`); con `synchronous_commit = off`, 0,027 s, y en una transacción, 0,028 s. Un SSD de servidor con caché protegida baja el `fsync` a microsegundos y un disco de red puede subirlo, pero **el coste de una transacción pequeña lo pone el `fsync`, no el SQL**.

Es lo que hay debajo de un fallo común en código generado por IA: `session.commit()` por cada fila de un CSV, o un `save()` de Django por fila fuera de `atomic` (capítulo 11 de *Django por dentro*). Agrupar en una transacción, en un `INSERT` de muchas filas o en `COPY` es pasar de cientos de transacciones por segundo a decenas de miles.

Con muchos clientes, si otro proceso ya sincronizó más allá de tu registro, te ahorras el `fsync` (*group commit*).

## `synchronous_commit`: lo que arriesgas al bajarlo

`synchronous_commit` decide qué espera el `COMMIT`: nada (`off`), el `fsync` local (`local`) o, además, a la réplica síncrona (`remote_write`, `on` y `remote_apply`, que sin réplicas síncronas equivalen a `local`; capítulo 22). Con `off`, el *WAL writer* sincroniza en segundo plano cada `wal_writer_delay` (200 ms), y la documentación acota el riesgo: como mucho se pierden los *commits* de **tres veces `wal_writer_delay`**. El cliente las creyó confirmadas y no existen.

Lo que **no** pierdes es la coherencia: las transacciones se pierden enteras y en orden, y la base de datos arranca en un estado anterior válido. Muy distinto de `fsync = off`, que no sincroniza nunca: tras un corte de luz puede haber páginas de datos en el disco sin el WAL que las precede, la regla se rompe y la base de datos puede quedar **corrupta sin arreglo**. Por eso `synchronous_commit` se cambia por transacción y `fsync` solo para todo el servidor.

Úsalo de forma selectiva, con `SET LOCAL` para datos que puedes perder (visitas, métricas):

```python
with conn.transaction():
    conn.execute("SET LOCAL synchronous_commit = off")
    conn.execute("INSERT INTO eventos (tipo) VALUES ('visita')")
    print(filas("SHOW synchronous_commit")[0][0])  # => off
print(filas("SHOW synchronous_commit")[0][0])  # => on
```

`SET LOCAL` acaba con la transacción, así que no se queda pegado en una conexión del *pool* (con PgBouncer en modo transacción, un `SET` a secas sí, capítulo 21).

## *Checkpoints*: hasta dónde hay que repetir

Si las páginas sucias pudieran quedarse en memoria para siempre, la recuperación tendría que repetir todo el WAL desde el principio y `pg_wal/` crecería sin límite. El **checkpoint** pone el límite: anota la posición actual como **punto de *redo***, escribe y sincroniza todas las páginas que estaban sucias y guarda su posición en `global/pg_control`. Todo cambio anterior al *redo* está ya en los ficheros, así que la recuperación empieza ahí y los segmentos anteriores se reciclan (salvo que los retengan el archivado o una réplica, capítulos 22 y 25).

```python
redo_antes = filas("SELECT redo_lsn FROM pg_control_checkpoint()")[0][0]
conn.execute("CHECKPOINT")
redo_despues = filas("SELECT redo_lsn FROM pg_control_checkpoint()")[0][0]
print(filas("SELECT %s::pg_lsn < %s::pg_lsn", redo_antes, redo_despues)[0][0])  # => True
print(filas("SHOW checkpoint_timeout")[0][0], filas("SHOW max_wal_size")[0][0])  # => 5min 1GB
```

Lo dispara el tiempo (`checkpoint_timeout`) o el volumen de WAL, al acercarse a `max_wal_size`. El programado reparte sus escrituras en el 90 % del intervalo (`checkpoint_completion_target`); el manual va a toda velocidad. `pg_stat_checkpointer` cuenta los programados (`num_timed`) y los pedidos (`num_requested`), y `log_checkpoints` (activo por defecto desde la 15) deja una línea por *checkpoint*.

*Checkpoints* frecuentes acortan la recuperación, pero escriben más y disparan las *full-page writes*. Si el log dice `checkpoints are occurring too frequently`, `max_wal_size` se queda corto para tu ritmo de escritura (cargas masivas, migraciones que reescriben tablas, capítulo 23).

## *Full-page writes*: el remedio para las páginas rotas

Queda la página rota: 4 KB nuevos y 4 KB viejos tras un corte. Un registro como «cambia la tupla 1» solo se puede aplicar sobre una página íntegra, y los *checksums* (por defecto desde la 18, capítulo 2) detectan la rotura pero no la arreglan. Con `full_page_writes` (activado por defecto), **el primer cambio de una página tras un *checkpoint* lleva en el WAL una copia entera de la página** (*full-page image*, FPI). En la recuperación, esa copia sustituye a lo que haya en el disco, y los registros siguientes se aplican encima. Hasta el siguiente *checkpoint* no hace falta otra.

`pg_get_wal_block_info` da los bloques que toca cada registro, también los que no llevan transacción:

```python
def imagenes(tabla, sentencia):
    inicio = filas("SELECT pg_current_wal_insert_lsn()")[0][0]
    conn.execute(sentencia)
    return filas(
        """SELECT record_type, block_fpi_length, block_fpi_info
           FROM pg_get_wal_block_info(%s, pg_current_wal_insert_lsn())
           WHERE relfilenode = pg_relation_filenode(%s) AND relforknumber = 0
             AND block_fpi_length > 0""",
        inicio, tabla,
    )

conn.execute("CHECKPOINT")
primero = imagenes("cuentas", "UPDATE cuentas SET saldo = saldo + 1 WHERE id = 3")
segundo = imagenes("cuentas", "UPDATE cuentas SET saldo = saldo + 1 WHERE id = 4")
print(len(primero), len(segundo))  # => 1 0
```

Una imagen tras el *checkpoint*, ninguna en el segundo `UPDATE` sobre la misma página. La imagen la lleva el primer registro que modifica la página, que no siempre es el `HOT_UPDATE`: aquí suele ser un `FPI_FOR_HINT`, porque la lectura del `UPDATE` marca antes unos *hint bits* (capítulo 16) y, con *checksums*, ese cambio también exige la imagen. Es la razón por la que **hasta un `SELECT` puede escribir WAL**. La copia omite el hueco libre de la página y, con `wal_compression`, se comprime (`block_fpi_info` lo dice: `COMPRESS_LZ4`…). En la 19, `on` elige el mejor método compilado (zstd en la imagen oficial, según mis pruebas); hasta la 18, `on` era pglz.

Las imágenes son a menudo la mayor parte del WAL. Una escritura dispersa justo después de un *checkpoint* paga una página por fila, y `pg_stat_get_backend_wal()` (desde la 18) lo mide para tu *backend*:

```python
def wal_mio():
    conn.execute("SELECT pg_stat_force_next_flush()")
    return filas("SELECT wal_fpi, wal_bytes FROM pg_stat_get_backend_wal(pg_backend_pid())")[0]

conn.execute("CREATE TABLE lecturas (id int PRIMARY KEY, valor int)")
conn.execute("INSERT INTO lecturas SELECT g, 0 FROM generate_series(1, 20000) g")
conn.execute("VACUUM lecturas")
conn.execute("CHECKPOINT")
una_por_pagina = "UPDATE lecturas SET valor = valor + 1 WHERE id % 200 = 1"
a = wal_mio()
conn.execute(una_por_pagina)
b = wal_mio()
conn.execute(una_por_pagina)
c = wal_mio()
print(b[0] - a[0] > 50, c[0] - b[0] < 20)  # => True True
print(b[1] - a[1] > 5 * (c[1] - b[1]))  # => True
```

Las mismas 100 filas, dos veces: la primera, unas 145 imágenes y 1,15 MB de WAL en mis pruebas; la segunda, 3 imágenes y 48 KB. Por eso tras cada *checkpoint* hay un pico de WAL, y por eso las claves aleatorias (UUID v4) son caras: cada inserción cae en una hoja distinta del índice, y cada hoja pide su imagen (capítulo 6). `EXPLAIN (ANALYZE, WAL)` da lo mismo por sentencia (`WAL: records=182 fpi=18 bytes=143610`), y la 19 añade `fpi bytes` (y `pg_stat_wal.wal_fpi_bytes`).

Las tablas `UNLOGGED` son el extremo opuesto: no generan WAL (34 bytes para insertar 20.000 filas en mis pruebas, frente a 2,6 MB), no se replican y **se vacían tras una caída**. Sirven para datos regenerables; para el servidor de los tests, también vale `fsync=off`. En producción, nunca.

## Recuperación tras una caída

Para ver la recuperación hay que matar un servidor, así que usé un contenedor propio de la 19, con `wal_writer_delay` en 10 s (el máximo) para ensanchar la ventana del *commit* asíncrono:

```bash
docker run -d --name pg-caida -e POSTGRES_PASSWORD=libro -p 127.0.0.1:60406:5432 \
    postgres:19-alpine -c wal_writer_delay=10s
```

Mil pedidos confirmados, mil filas `UNLOGGED`, un pedido con *commit* asíncrono y otro sin confirmar:

```py
import psycopg

DSN = "postgresql://postgres:libro@127.0.0.1:60406/postgres"
conn = psycopg.connect(DSN, autocommit=True)
conn.execute("CREATE TABLE pedidos (id int PRIMARY KEY, estado text)")
conn.execute("CREATE UNLOGGED TABLE sesiones (id int PRIMARY KEY)")
conn.execute("INSERT INTO pedidos SELECT g, 'confirmado' FROM generate_series(1, 1000) g")
conn.execute("INSERT INTO sesiones SELECT generate_series(1, 1000)")

conn.execute("SET synchronous_commit = off")
conn.execute("INSERT INTO pedidos VALUES (1001, 'asíncrono')")   # el COMMIT ya ha vuelto
print(conn.execute("SELECT pg_current_wal_insert_lsn(), pg_current_wal_flush_lsn()").fetchone())

otra = psycopg.connect(DSN)                                      # transacción abierta
otra.execute("INSERT INTO pedidos VALUES (2000, 'sin confirmar')")
```

```text
('0/017C4640', '0/017C4568')
```

El LSN insertado va por delante del sincronizado: el *commit* asíncrono está en memoria. Ahora, `pg_controldata` (lee `global/pg_control`) y la caída: `docker kill --signal=KILL` manda un `kill -9` al *postmaster* (el proceso 1 del contenedor), y con él desaparecen los procesos y la memoria compartida:

```bash
docker exec -u postgres pg-caida pg_controldata | grep -E 'state|REDO location'
docker kill --signal=KILL pg-caida
docker start pg-caida
docker logs pg-caida
```

```text
Database cluster state:               in production
Latest checkpoint's REDO location:    0/01763B38

LOG:  database system was interrupted; last known up at 2026-11-30 00:57:25 UTC
LOG:  database system was not properly shut down; automatic recovery in progress
LOG:  redo starts at 0/01763BB8
LOG:  invalid record length at 0/017C4568: expected at least 24, got 0
LOG:  redo done at 0/017C4540 system usage: CPU: user: 0.00 s, system: 0.00 s, elapsed: 0.00 s
LOG:  checkpoint starting: end-of-recovery fast wait
LOG:  database system is ready to accept connections
```

Léelo despacio:

1. `in production`: no hubo apagado limpio (que deja `shut down`), así que arranca la recuperación.
2. `redo starts at`: empieza en el punto de *redo* del último *checkpoint*.
3. Repite registros hasta uno inválido, en `0/017C4568`: **exactamente** el LSN sincronizado antes de la caída. El final del WAL no está marcado; se descubre cuando un registro no es válido (longitud imposible o CRC-32C incorrecto). Es la técnica del capítulo 5.
4. Un *checkpoint* de fin de recuperación, y a aceptar conexiones.

¿Y los datos?

```text
SELECT estado, count(*) FROM pedidos GROUP BY estado;   -> ('confirmado', 1000)
SELECT count(*) FROM sesiones;                          -> (0,)
```

Los mil confirmados están. El 2000 no: su transacción nunca hizo *commit* y MVCC la hace invisible (capítulo 16). El 1001, **confirmado con `synchronous_commit = off`, se ha perdido**: el cliente recibió `COMMIT` y la fila no existe. La tabla `UNLOGGED`, vacía. Al terminar borré el contenedor.

Un `kill -9` no vacía la caché del sistema operativo: el WAL escrito con `write()` sin `fsync` habría sobrevivido. Un corte de luz real se lo lleva, y entonces importa que el disco no mienta al confirmar un `fsync` (cachés volátiles, controladoras RAID mal configuradas). `pg_test_fsync` lo mide.

## Resumen

- El **WAL** describe cada cambio antes de aplicarlo a las páginas. Regla: ninguna página llega al disco antes que el WAL hasta su `pd_lsn`.
- Cada byte del WAL tiene un **LSN**; `insert_lsn`, `lsn` y `flush_lsn` marcan memoria, sistema operativo y disco. `pg_walinspect` lee los registros.
- Por defecto, cada **`COMMIT` espera un `fsync`**, que domina el coste de una transacción pequeña: agrupa escrituras.
- **`synchronous_commit = off`** puede perder los últimos *commits* (hasta 3 × `wal_writer_delay`) pero no corrompe; **`fsync = off`** sí puede corromper.
- Los ***checkpoints*** escriben las páginas sucias y fijan el punto de *redo* donde empieza la recuperación.
- Las ***full-page writes*** copian la página en su primer cambio tras un *checkpoint*; suelen ser la mayor parte del WAL, y `wal_compression` las reduce.
- La **recuperación** repite el WAL desde el *redo* hasta el primer registro inválido. Las tablas `UNLOGGED` no escriben WAL y se vacían tras una caída.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero propone <code>fsync = off</code> en producción «porque ya tenemos <code>synchronous_commit = on</code> y réplicas». ¿Qué pasaría tras un corte de luz? ¿En qué se diferencia de <code>synchronous_commit = off</code>?</summary>

Con `fsync = off`, PostgreSQL nunca sincroniza, y el sistema operativo escribe cuando y en el orden que quiere: tras el corte puede haber páginas cuyo WAL nunca llegó, o un *checkpoint* en `pg_control` cuyas páginas no están. La recuperación supone lo contrario, y el resultado pueden ser índices que no casan con sus tablas sin forma fiable de saberlo. `synchronous_commit = on` no ayuda: espera a un `fsync` que no se hace. Las réplicas dan una copia sana que promocionar, pero el primario hay que reconstruirlo.

Con `synchronous_commit = off`, los `fsync` se siguen haciendo, solo que el `COMMIT` no los espera, y la regla del WAL se cumple siempre. Tras la caída, la base de datos es coherente, a falta de las últimas transacciones.
</details>

<details class="ej" markdown="1">
<summary>2. Averigua con <code>wal_de</code> qué registros genera un <code>INSERT</code> de una fila en una tabla con clave primaria y un índice secundario. ¿Qué añade cada índice?</summary>

```python
conn.execute("CREATE TABLE clientes (id int PRIMARY KEY, email text)")
conn.execute("CREATE INDEX ON clientes (email)")
conn.execute("INSERT INTO clientes VALUES (1, 'ana@example.com')")
regs = wal_de("INSERT INTO clientes VALUES (2, 'bea@example.com')")
print([(r[0], r[1]) for r in regs])  # => [('Heap', 'INSERT'), ('Btree', 'INSERT_LEAF'), ('Btree', 'INSERT_LEAF'), ('Transaction', 'COMMIT')]
```

Un registro para la tupla, uno por índice (inserción en una hoja del B-tree, capítulo 6) y el *commit*. Si la hoja está llena, la división añade registros (`SPLIT_L` o `SPLIT_R`), y tras un *checkpoint* cada índice paga su imagen de página. Cada índice encarece todas las escrituras, también en WAL y en réplicas (capítulo 7). La primera inserción evita ver los registros de inicialización de página (`INSERT+INIT`).
</details>

<details class="ej" markdown="1">
<summary>3. Tu API guarda cada petición en una tabla <code>auditoria</code> con una transacción aparte, y de los 8 ms de un <code>POST</code>, 5 son ese <code>COMMIT</code>. Propón dos soluciones y di qué arriesga cada una.</summary>

Confirma primero el diagnóstico: `pg_stat_get_backend_io()` o `pg_stat_io` mostrarán un `fsync` de WAL por transacción, y el `INSERT` en sí tarda microsegundos.

**Meter la auditoría en la transacción de la petición.** Se confirma con el mismo `fsync` y gana atomicidad: o se guardan las dos cosas o ninguna. No sirve para peticiones que solo leen, ni para auditar intentos fallidos, porque su transacción se deshace.

**`SET LOCAL synchronous_commit = off` en la transacción de auditoría.** El `COMMIT` vuelve sin esperar al disco. Arriesgas perder, si cae el servidor, las auditorías de los últimos cientos de milisegundos; si la auditoría es un requisito legal, no vale. Los pedidos no se ven afectados.

Y no uses `UNLOGGED`: una auditoría que se vacía en cada caída no audita nada.
</details>

```python
conn.execute(f"DROP SCHEMA {ESQUEMA} CASCADE")
conn.close()
```
