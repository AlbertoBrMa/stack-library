# Conexiones

Tu API va bien con dos *workers*. Escalas a ocho réplicas de cuatro *workers*, con un pool de 20 conexiones cada uno, y los despliegues empiezan a fallar con `FATAL: sorry, too many clients already`. Subes `max_connections` a 1000 y el servidor va más lento con la misma carga. Pones PgBouncer delante y, al día siguiente, aparece un `prepared statement "_pg3_0" does not exist`. Las tres cosas tienen la misma raíz: en PostgreSQL, **una conexión es un proceso del sistema operativo**, con su memoria, su estado de sesión y su coste de arranque.

El lado del cliente ya lo conoces: el pool de SQLAlchemy (capítulo 11 de *SQLAlchemy y Pydantic*), el de psycopg en Django (capítulo 12 de *Django por dentro*) y los *workers* (capítulo 26 de *FastAPI por dentro*). Aquí verás el del servidor: qué cuesta una conexión, cómo se autentica, qué estado guarda una sesión, qué rompe PgBouncer en cada modo y qué tiempos de espera te protegen de las conexiones olvidadas.

## Un proceso por conexión

El *postmaster* (capítulo 1) escucha en el puerto 5432. Cuando llega una conexión, hace `fork()` y el proceso hijo (un *backend*) atiende a ese cliente hasta que se desconecta. Cada conexión nueva es un `fork`, una autenticación y una caché de catálogo vacía que hay que llenar.

```python
import os
import threading
import time

import psycopg
from psycopg.conninfo import make_conninfo

DSN = os.environ.get("LIBRO_PG_DSN", "postgresql://postgres:libro@127.0.0.1:55433/libro")
conn = psycopg.connect(DSN, autocommit=True)
ESQUEMA = "c21"
conn.execute(f"DROP SCHEMA IF EXISTS {ESQUEMA} CASCADE")
conn.execute(f"CREATE SCHEMA {ESQUEMA}")
conn.execute(f"SET search_path = {ESQUEMA}")

def filas(sql, *params):
    return conn.execute(sql, params).fetchall()

def plan(sql, *params):
    return "\n".join(f[0] for f in conn.execute("EXPLAIN (COSTS OFF) " + sql, params))

conn.execute("CREATE TABLE clientes (id int PRIMARY KEY, nombre text NOT NULL)")
conn.execute("INSERT INTO clientes SELECT g, 'cliente ' || g FROM generate_series(1, 1000) g")
conn.execute("ANALYZE clientes")
```

```python
otras = [psycopg.connect(DSN, autocommit=True) for _ in range(3)]
pids = [c.info.backend_pid for c in otras]
print(len(set(pids)), conn.info.backend_pid in pids)  # => 3 False
tipos = filas("SELECT DISTINCT backend_type FROM pg_stat_activity WHERE pid = ANY(%s)", pids)
print(tipos)  # => [('client backend',)]
```

Tres conexiones, tres procesos; el resto de filas de `pg_stat_activity` son los procesos auxiliares (capítulo 1). En un contenedor propio con tres clientes, `ps` lo enseña así:

```text
  PID COMMAND
    1 postgres
   62 postgres: io worker 0
   63 postgres: io worker 1
   64 postgres: checkpointer
   65 postgres: background writer
   67 postgres: walwriter
   68 postgres: autovacuum launcher
   69 postgres: logical replication launcher
   81 postgres: postgres libro 172.22.0.3(50136) idle
   84 postgres: postgres libro 172.22.0.3(40502) idle
   85 postgres: postgres libro 172.22.0.3(40516) idle
```

### Cuánta memoria cuesta

Menos de lo que dice `top`. El `RSS` incluye las páginas de `shared_buffers` que el proceso ha tocado, que son compartidas. En ese contenedor, leyendo `/proc/<pid>/smaps_rollup` de una conexión:

```text
recién conectado:                 Rss: 14848 kB  Pss_Anon: 1609 kB
tras mirar el catálogo:           Rss: 16672 kB  Pss_Anon: 1829 kB
tras ordenar 3M filas en memoria: Rss: 16936 kB  Pss_Anon: 1861 kB
```

La memoria privada (`Pss_Anon`) son un par de megas en reposo y crece con lo que la sesión cachea: catálogo, planes preparados, funciones PL/pgSQL compiladas. La ordenación, hecha con `work_mem = 256MB`, se devolvió al terminar. El riesgo está ahí: `work_mem` es un límite **por nodo de plan y por proceso**, así que 500 conexiones con tres ordenaciones cada una pueden pedir 1.500 veces `work_mem` a la vez (capítulo 13). Desde SQL, `pg_backend_memory_contexts` enseña los contextos de memoria de tu propio *backend* (`CacheMemoryContext` es la caché del catálogo), y `pg_log_backend_memory_contexts(pid)` vuelca los de otro en el log.

### `max_connections` y por qué no se sube a 5000

Cada proceso tiene su hueco reservado en memoria compartida (tabla de procesos, de bloqueos…), por eso cambiar `max_connections` exige reiniciar. Y más procesos no hacen más trabajo: con 8 núcleos, 500 consultas activas compiten por CPU, por los *lightweight locks* internos y por la caché del procesador, y tomar un *snapshot* (capítulo 16) cuesta más cuantas más transacciones hay abiertas.

```python
limite = {p: int(conn.execute(f"SHOW {p}").fetchone()[0])
          for p in ("max_connections", "superuser_reserved_connections", "reserved_connections")}
print(limite["superuser_reserved_connections"], limite["reserved_connections"])  # => 3 0
disponibles = limite["max_connections"] - limite["superuser_reserved_connections"] - limite["reserved_connections"]
print(disponibles > 0)  # => True
```

De las 100 por defecto, tres quedan para superusuarios, para que puedas entrar cuando la aplicación lo ha llenado todo; `reserved_connections` (16+) guarda otras para los roles con `pg_use_reserved_connections`, como la monitorización. También hay límites por rol y por base de datos:

```python
conn.execute("DROP ROLE IF EXISTS c21_app")
conn.execute("CREATE ROLE c21_app LOGIN PASSWORD 'clave-c21' CONNECTION LIMIT 2")
conn.execute("GRANT USAGE ON SCHEMA c21 TO c21_app")
conn.execute("GRANT SELECT ON clientes TO c21_app")
DSN_APP = make_conninfo(DSN, user="c21_app", password="clave-c21")
de_la_app = [psycopg.connect(DSN_APP, autocommit=True) for _ in range(2)]
try:
    psycopg.connect(DSN_APP)
except psycopg.OperationalError as e:
    print("too many connections for role" in str(e))  # => True
```

Si necesitas más clientes que unas pocas conexiones activas por núcleo, no subas `max_connections`: pon un *pooler* delante.

## Ciclo de vida y autenticación

Una conexión abre el socket TCP (y negocia TLS si `sslmode` lo pide), manda un **mensaje de arranque** con la versión del protocolo, el usuario, la base de datos y parámetros como `application_name`, y espera. El *postmaster* hace `fork` y el hijo busca en `pg_hba.conf` **la primera** línea que encaje por tipo de conexión, base, usuario y dirección, y aplica su método. Si una regla `trust` amplia va antes que la tuya, la tuya no se aplica nunca. La vista `pg_hba_file_rules` enseña lo cargado (con los errores en la columna `error`). En la imagen oficial de Docker, lo local es `trust` y el resto, `scram-sha-256`; desde tu máquina llegas por la red de Docker, no por `127.0.0.1`, así que te toca SCRAM. `system_user` (16+) dice cómo te autenticaste:

```python
print(de_la_app[0].execute("SELECT system_user").fetchone()[0])  # => scram-sha-256:c21_app
clave = filas("SELECT rolpassword FROM pg_authid WHERE rolname = 'c21_app'")[0][0]
print(clave.split(":")[0])  # => SCRAM-SHA-256$4096
```

### SCRAM, MD5 y OAuth

Con SCRAM (por defecto desde la 14), el servidor **no guarda la contraseña**, sino una sal, las iteraciones (`scram_iterations`, 4096) y dos claves derivadas; la contraseña no viaja y el cliente también verifica al servidor. Con MD5, el *hash* guardado bastaba para autenticarse. La 18 lo declaró obsoleto y avisa al definir una contraseña MD5; la 19 avisa además al iniciar sesión. Lo comprobé en un contenedor propio con una línea `md5` en `pg_hba.conf`:

```text
libro=# SET password_encryption = 'md5';
libro=# CREATE ROLE viejo LOGIN PASSWORD 'secreto';
WARNING:  setting an MD5-encrypted password
DETAIL:  MD5 password support is deprecated and will be removed in a future release of PostgreSQL.

$ psql -h 127.0.0.1 -U viejo -d libro -c 'SELECT system_user'
WARNING:  authenticated with an MD5-encrypted password
DETAIL:  MD5 password support is deprecated and will be removed in a future release of PostgreSQL.
 system_user
-------------
 md5:viejo
```

En una base heredada, busca las `rolpassword` que empiezan por `md5` y vuelve a fijar esas contraseñas con SCRAM. La 18 añadió también el método `oauth`: el servidor valida un *token* de tu proveedor de identidad con una biblioteca validadora (`oauth_validator_libraries`).

### `ParameterStatus` y la cancelación

Tras autenticar, el servidor manda la clave de cancelación y algunos parámetros (`ParameterStatus`), que repite cuando cambian; *drivers* y *poolers* los usan para seguir la sesión:

```python
with psycopg.connect(DSN, options="-c search_path=c21") as s:
    print(s.info.parameter_status("search_path"), s.info.parameter_status("in_hot_standby"))  # => c21 off
    s.execute("SET search_path = otro")
    print(s.info.parameter_status("search_path"))  # => otro
```

`options` mete ajustes en el mensaje de arranque. `in_hot_standby` dice si estás en una réplica (capítulo 22). Cancelar es curioso: como la conexión está ocupada esperando, el cliente **abre otra** y manda la clave. Es lo que hace `cancel_safe()`:

```python
lenta = psycopg.connect(DSN, autocommit=True)
threading.Timer(0.3, lenta.cancel_safe).start()
try:
    lenta.execute("SELECT pg_sleep(10)")
except psycopg.errors.QueryCanceled as e:
    print(e.sqlstate, e)  # => 57014 canceling statement due to user request
print(lenta.execute("SELECT 1").fetchone()[0])  # => 1
lenta.close()
```

Solo se cancela la sentencia; la conexión sigue. En el protocolo 3.0 la clave tiene 32 bits; la 18 trajo el protocolo 3.2, con claves de hasta 256 bits. libpq 18 sigue pidiendo la 3.0 salvo que pongas `max_protocol_version=latest` (en mis pruebas, `pgconn.full_protocol_version` pasa de 30000 a 30002).

## El estado de una sesión

El *backend* guarda **estado de sesión** que sobrevive entre transacciones: ajustes con `SET` sin `LOCAL`, sentencias preparadas, *advisory locks* de sesión (capítulo 18), tablas temporales, cursores `WITH HOLD` y `LISTEN`.

```python
a, b = otras[0], otras[1]
a.execute("SET statement_timeout = '1s'")
print(a.execute("SHOW statement_timeout").fetchone()[0], b.execute("SHOW statement_timeout").fetchone()[0])  # => 1s 0
print(a.execute("SELECT pg_try_advisory_lock(21)").fetchone()[0])  # => True
print(b.execute("SELECT pg_try_advisory_lock(21)").fetchone()[0])  # => False
bloqueo = filas("SELECT pid FROM pg_locks WHERE locktype = 'advisory' AND objid = 21")
print(bloqueo[0][0] == a.info.backend_pid)  # => True
a.execute("SELECT pg_advisory_unlock_all()")
```

El bloqueo es del **proceso** de `a`, no de tu código. Mientras cada cliente tenga su *backend*, todo cuadra; el problema llega cuando varios clientes comparten *backends*.

## Sentencias preparadas en el protocolo extendido

El protocolo tiene dos formas de mandar una consulta. La **simple** (`Query`) manda el texto. La **extendida** separa `Parse` (analiza y, opcionalmente, da nombre a la sentencia), `Bind` (asocia parámetros), `Execute` y `Sync`. Una sentencia con nombre queda guardada en el *backend*, y las siguientes ejecuciones se ahorran el análisis y a veces la planificación (planes genéricos y personalizados, capítulo 10).

psycopg usa el protocolo extendido para las consultas con parámetros y prepara con nombre (`_pg3_N`) las que se repiten `prepare_threshold` veces (5 por defecto; con 0, desde la primera):

```python
prep = psycopg.connect(DSN, autocommit=True, prepare_threshold=0, options="-c search_path=c21")
for i in range(7):
    prep.execute("SELECT nombre FROM clientes WHERE id = %s", (i,))
prep.execute("PREPARE por_id(int) AS SELECT nombre FROM clientes WHERE id = $1", prepare=False)
vista = "SELECT name, from_sql, generic_plans, custom_plans FROM pg_prepared_statements ORDER BY name"
print(prep.execute(vista, prepare=False).fetchall())  # => [('_pg3_0', False, 2, 5), ('por_id', True, 0, 0)]
```

`_pg3_0` vino del protocolo y `por_id`, de un `PREPARE` en SQL. Las cinco primeras ejecuciones usaron planes personalizados; en la sexta, el planificador se quedó con el genérico. Si otro *backend* intenta usar ese nombre, que es lo que pasa cuando un *pooler* manda tu siguiente consulta a otro proceso:

```python
try:
    conn.execute("EXECUTE _pg3_0(1)")
except psycopg.errors.InvalidSqlStatementName as e:
    print(e.sqlstate, e)  # => 26000 prepared statement "_pg3_0" does not exist
prep.execute("DISCARD ALL")
print(prep.execute("SELECT count(*) FROM pg_prepared_statements", prepare=False).fetchone()[0])  # => 0
prep.close()
```

`DISCARD ALL` borra todo el estado de sesión. PgBouncer lo ejecuta al devolver un *backend* al pool en modo sesión (`server_reset_query`).

## PgBouncer y sus modos

PgBouncer es un único proceso basado en eventos que habla el protocolo de PostgreSQL por los dos lados: acepta miles de clientes (unos pocos KB cada uno) y los reparte entre unas pocas conexiones al servidor. PostgreSQL 19 sigue sin pool integrado, así que es la pieza habitual. La clave es **cuándo devuelve el *backend* al pool**:

| Modo | El cliente suelta el *backend*… | Estado de sesión |
|---|---|---|
| `session` | al desconectarse | funciona todo; se limpia con `DISCARD ALL` |
| `transaction` | al terminar cada transacción | se rompe lo que dura más de una transacción |
| `statement` | al terminar cada sentencia | no admite transacciones de varias sentencias |

Lo probé con contenedores propios, `postgres:19-alpine` y `edoburu/pgbouncer` (PgBouncer 1.26.1), con esta configuración (`BOUNCER` es la URL de PgBouncer con la base de datos por rellenar):

```text
[databases]
libro     = host=dbbook-c21-pg port=5432 dbname=libro
uno       = host=dbbook-c21-pg port=5432 dbname=libro pool_size=1
sesion    = host=dbbook-c21-pg port=5432 dbname=libro pool_mode=session pool_size=2
sentencia = host=dbbook-c21-pg port=5432 dbname=libro pool_mode=statement

[pgbouncer]
pool_mode = transaction
default_pool_size = 2
max_prepared_statements = 0
```

### Modo transacción: muchos clientes, pocos procesos

Seis hilos, cada uno con una transacción de medio segundo, contra un pool de dos *backends*. A los 0,2 s, `SHOW POOLS` en la consola de administración (la base de datos virtual `pgbouncer`):

```py
def trabajo(pids):
    with psycopg.connect(BOUNCER.format("libro")) as c:
        pids.append(c.execute("SELECT pg_backend_pid() FROM pg_sleep(0.5)").fetchone()[0])
```

```text
{'database': 'libro', 'pool_mode': 'transaction', 'cl_active': 2, 'cl_waiting': 4, 'sv_active': 2, 'sv_idle': 0}
6 transacciones, 2 procesos, 1.5 s
```

Cuatro clientes esperan en PgBouncer, no en PostgreSQL: seis transacciones en tres rondas con dos procesos. Como las conexiones de una web están ociosas casi siempre, darles un *backend* solo mientras lo usan multiplica la capacidad.

### Lo que rompe el modo transacción

Con `pool_size=1`, dos clientes comparten *backend* sin saberlo:

```py
a = psycopg.connect(BOUNCER.format("uno"), autocommit=True)
b = psycopg.connect(BOUNCER.format("uno"), autocommit=True)
a.execute("SET TimeZone = 'Asia/Tokyo'")
a.execute("SET search_path = privado")
a.execute("SET statement_timeout = '1s'")
for p in ("TimeZone", "search_path", "statement_timeout"):
    print(p, "a:", a.execute(f"SHOW {p}").fetchone()[0], "b:", b.execute(f"SHOW {p}").fetchone()[0])
print(a.execute("SELECT pg_try_advisory_lock(42)").fetchone()[0])
print(b.execute("SELECT pg_try_advisory_lock(42)").fetchone()[0])
```

```text
TimeZone a: Asia/Tokyo b: UTC
search_path a: privado b: "$user", public
statement_timeout a: 1s b: 1s
True
True
```

`TimeZone` y `search_path` salen bien porque el servidor los anuncia con `ParameterStatus` y PgBouncer los guarda por cliente (la lista se amplía con `track_extra_parameters`). `statement_timeout`, no: **se le escapa a `b`**. Y `b` «consigue» el *advisory lock* porque es el mismo proceso que ya lo tiene (son reentrantes): si lo usabas para que solo un *worker* ejecute una tarea, ya no protege nada. Las reglas son `SET LOCAL` o ajustes por rol (`ALTER ROLE app SET statement_timeout = '5s'`), `pg_advisory_xact_lock` y nada de tablas temporales, `LISTEN` ni cursores `WITH HOLD` entre transacciones.

Con `max_prepared_statements = 0`, el cliente prepara en un *backend* y la siguiente consulta cae en otro:

```text
(75, 1)                     ← a prepara _pg3_0 en el proceso 75
b: (75,)                    ← b abre una transacción y se queda el 75
InvalidSqlStatementName 26000 prepared statement "_pg3_0" does not exist
```

Peor aún: si en el otro *backend* hay un `_pg3_0` **distinto**, preparado por otro cliente, tu `Bind` lo ejecuta con tus parámetros:

```text
x: (77, 100)   ← x prepara "SELECT pg_backend_pid(), %s::int * 100" en el 77
z: (6,)        ← z prepara "SELECT %s::int + 1" con el mismo nombre en el otro proceso
x: (3,)        ← x pide pid y 2 * 100; recibe 2 + 1, la sentencia de z
```

Un resultado equivocado sin excepción. Por eso la receta clásica era desactivar las sentencias preparadas del *driver* (`prepare_threshold=None` en psycopg) y, en Django, los cursores con nombre de `iterator()` (`DISABLE_SERVER_SIDE_CURSORS`). Desde la 1.21, PgBouncer entiende las sentencias preparadas **del protocolo**: intercepta los `Parse`, les da un nombre propio y las prepara en cada *backend* cuando hace falta. En la 1.26, `max_prepared_statements` vale 200 por defecto, y con ese valor el experimento sale bien:

```text
(80, 1)
b: (80,)
(81, 2)          ← otro proceso, y la sentencia funciona
x: (80, 100)
x: (81, 200)     ← ya no se cruza con la de z
```

El `PREPARE`/`EXECUTE` en SQL **no** se intercepta: sigue siendo estado de sesión.

### Modo sentencia, modo sesión y dos pools en serie

El modo sentencia rechaza cualquier transacción de varias sentencias, sea con `BEGIN` o con el *autocommit* desactivado del *driver*:

```text
(1,)
ProtocolViolation transaction blocks not allowed in statement pooling mode
```

El modo sesión es lo contrario: todo funciona, pero cada cliente ocupa un *backend* mientras está conectado. Con `pool_size=2`, el tercero espera a que otro se vaya:

```text
{'database': 'sesion', 'pool_mode': 'session', 'cl_active': 2, 'cl_waiting': 1, 'sv_active': 2}
[('por fin',)]
```

Con PgBouncer en modo transacción, el pool del cliente solo te ahorra la conexión a PgBouncer; el límite real es el `pool_size` de PgBouncer, y la suma de sus pools no debe pasar de `max_connections` menos las reservadas.

## Tiempos de espera: conexiones olvidadas

Una transacción abierta que nadie cierra impide que VACUUM limpie tuplas muertas en **todas** las tablas de la base de datos si ya escribió (tiene XID) o si es *repeatable read* (conserva su *snapshot*); en *read committed*, una que solo leyó no retiene nada (capítulo 19). Además, conserva sus bloqueos (capítulo 18) y ocupa un *backend*. Por ejemplo, un endpoint que consulta, llama a una API externa lenta y luego confirma. En `pg_stat_activity` sale como `idle in transaction`. Hay cuatro tiempos de espera, que se fijan con `SET`, por rol o en la configuración:

| Ajuste | Corta… | Qué pasa |
|---|---|---|
| `statement_timeout` | una sentencia demasiado larga | se cancela la sentencia (57014) |
| `idle_in_transaction_session_timeout` | una transacción abierta y ociosa | se **cierra la conexión** (25P03) |
| `transaction_timeout` (17+) | una transacción larga, aunque esté activa | se cierra la conexión (25P04) |
| `idle_session_timeout` | una sesión ociosa fuera de transacción | se cierra la conexión (57P05) |

```python
olvidada = psycopg.connect(DSN)
olvidada.execute("SET idle_in_transaction_session_timeout = '300ms'")
olvidada.commit()
olvidada.execute("SELECT 1")  # abre transacción y no la cierra
estado = filas("SELECT state FROM pg_stat_activity WHERE pid = %s", olvidada.info.backend_pid)
print(estado)  # => [('idle in transaction',)]
time.sleep(0.8)
try:
    olvidada.execute("SELECT 2")
except psycopg.errors.IdleInTransactionSessionTimeout as e:
    print(e.sqlstate, e)  # => 25P03 terminating connection due to idle-in-transaction timeout
print(olvidada.broken)  # => True

larga = psycopg.connect(DSN)
larga.execute("SET transaction_timeout = '300ms'")
larga.commit()
try:
    larga.execute("SELECT pg_sleep(1)")
except psycopg.errors.TransactionTimeout as e:
    print(e.sqlstate, e)  # => 25P04 terminating connection due to transaction timeout
```

El cliente no se entera del cierre hasta que reutiliza la conexión (de ahí el *pre-ping* del capítulo 11 de *SQLAlchemy y Pydantic*). Para el rol de una API, valores razonables son `statement_timeout` de segundos, `idle_in_transaction_session_timeout` de decenas de segundos y `transaction_timeout` algo por encima de tu peor transacción legítima, fijados con `ALTER ROLE` para que valgan detrás de cualquier *pooler*. No pongas `idle_session_timeout` a las conexiones de un pool: cortaría conexiones sanas que esperan trabajo.

```python
for c in otras + de_la_app:
    c.close()
larga.close()
olvidada.close()
```

## Resumen

- Cada conexión es un proceso con su caché de catálogo, sus planes y su memoria de trabajo. En reposo cuesta pocos megas privados, pero `work_mem` se reserva por nodo y por proceso.
- `max_connections` dimensiona memoria compartida y exige reinicio. Más procesos activos que núcleos no dan más rendimiento.
- `pg_hba.conf` aplica la **primera** línea que coincide. SCRAM es lo normal; MD5 está obsoleto (aviso al crearlo en la 18 y al iniciar sesión en la 19); OAuth llegó en la 18.
- La sesión guarda estado (`SET`, sentencias preparadas, *advisory locks*, tablas temporales, `LISTEN`), que `DISCARD ALL` limpia.
- PgBouncer en modo transacción multiplica clientes sobre pocos *backends*, pero rompe el estado de sesión: `SET LOCAL` o ajustes por rol, `pg_advisory_xact_lock` y `max_prepared_statements` (1.21+). Sin esto último, una sentencia preparada puede fallar o ejecutar la de otro cliente.
- `idle_in_transaction_session_timeout` y `transaction_timeout` cierran la conexión; el cliente lo descubre al reutilizarla.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Tienes 6 réplicas de una API con 4 <i>workers</i> cada una y un pool de SQLAlchemy con <code>pool_size=10</code> y <code>max_overflow=10</code>, contra un servidor con <code>max_connections = 100</code>. ¿Qué pasa en un pico y qué cambiarías?</summary>

En el peor caso, cada *worker* abre 20 conexiones: `6 × 4 × 20 = 480`. Entran 97 (100 menos las 3 de superusuarios) y el resto recibe `too many clients already`, justo en el pico y en los despliegues, cuando conviven réplicas viejas y nuevas.

Subir `max_connections` a 500 no lo arregla: 480 consultas activas en, digamos, 8 núcleos compiten entre sí, y cada *backend* trae su caché y su `work_mem`. Hay dos arreglos combinables: hacer que la suma cuadre (`pool_size=3, max_overflow=0` dan 72 como máximo) o poner PgBouncer en modo transacción con un pool de unas pocas conexiones por núcleo, revisando entonces los `SET` sin `LOCAL`, los *advisory locks* y `max_prepared_statements`.
</details>

<details class="ej" markdown="1">
<summary>2. Comprueba con dos conexiones que <code>SET LOCAL</code> no deja estado en la sesión y que <code>pg_advisory_xact_lock</code> se suelta al confirmar.</summary>

```python
x = psycopg.connect(DSN)
y = psycopg.connect(DSN, autocommit=True)
with x.transaction():
    x.execute("SET LOCAL statement_timeout = '2s'")
    x.execute("SELECT pg_advisory_xact_lock(2121)")
    print(x.execute("SHOW statement_timeout").fetchone()[0])  # => 2s
    print(y.execute("SELECT pg_try_advisory_lock(2121)").fetchone()[0])  # => False
print(x.execute("SHOW statement_timeout").fetchone()[0])  # => 0
x.rollback()
print(y.execute("SELECT pg_try_advisory_lock(2121)").fetchone()[0])  # => True
y.execute("SELECT pg_advisory_unlock_all()")
x.close()
y.close()
```

Dentro de la transacción, `x` tiene su límite y su bloqueo, e `y` no puede cogerlo. Al confirmar desaparecen los dos: el `SHOW` siguiente (que abre otra transacción, de ahí el `rollback`) dice `0`, e `y` consigue el bloqueo. Todo el estado vive y muere con la transacción, que es justo la unidad que respeta PgBouncer en modo transacción.
</details>

<details class="ej" markdown="1">
<summary>3. VACUUM no consigue limpiar una tabla muy actualizada y <code>pg_stat_activity</code> muestra una conexión de la API en <code>idle in transaction</code> desde hace 40 minutos. ¿Cómo la encuentras, qué haces ahora y qué cambias para que no vuelva a pasar?</summary>

```sql
SELECT pid, application_name, client_addr, now() - xact_start AS edad,
       backend_xid, backend_xmin, left(query, 80) AS ultima
FROM pg_stat_activity
WHERE state LIKE 'idle in transaction%'
ORDER BY xact_start;
```

`query` es la **última** sentencia que ejecutó (ahora no ejecuta nada) y suele delatar el endpoint; `backend_xid` (si escribió) o `backend_xmin` (si conserva un *snapshot*, como en *repeatable read*) es el horizonte que retiene. Ahora, `SELECT pg_terminate_backend(pid)`: la transacción se deshace y VACUUM puede avanzar.

Para que no se repita: `ALTER ROLE api SET idle_in_transaction_session_timeout = '30s'` (y quizá `transaction_timeout`); buscar en el código la llamada lenta entre la primera consulta y el `commit`, o la sesión del ORM que vive toda la petición, y sacarla de la transacción; y activar el *pre-ping* del pool, porque el servidor empezará a cortar conexiones.
</details>

```python
conn.execute(f"DROP SCHEMA {ESQUEMA} CASCADE")
conn.execute("DROP ROLE IF EXISTS c21_app")
conn.close()
```
