# Cambios de esquema sin parada

Despliegas una migración que añade una columna a `pedidos`. En local tardó 3 milisegundos; en producción, la API deja de responder 40 segundos y el orquestador reinicia los *pods*. La columna se añadió en un instante, pero el `ALTER TABLE` necesitaba el bloqueo más fuerte de la tabla, esperó a que terminara un informe, y mientras esperaba **todas las consultas que llegaron detrás hicieron cola tras él**.

Los ORM generan las migraciones (capítulo 22 de *SQLAlchemy y Pydantic*, capítulo 13 de *Django por dentro*), pero quien decide si son inofensivas es el servidor: qué bloqueo toma cada orden, si reescribe la tabla y si la recorre. Aquí vas a medirlo y a ver las técnicas para no parar: valores por defecto sin reescritura, `CREATE INDEX CONCURRENTLY`, `NOT VALID` más `VALIDATE`, `lock_timeout` con reintentos y *expand/contract*. La matriz de conflictos de bloqueos está en el capítulo 18.

```python
import os
import threading
import time

import psycopg

DSN = os.environ.get("LIBRO_PG_DSN", "postgresql://postgres:libro@127.0.0.1:55433/libro")
conn = psycopg.connect(DSN, autocommit=True)
ESQUEMA = "c23"
conn.execute(f"DROP SCHEMA IF EXISTS {ESQUEMA} CASCADE")
conn.execute(f"CREATE SCHEMA {ESQUEMA}")
conn.execute(f"SET search_path = {ESQUEMA}")

def filas(sql, *params):
    return conn.execute(sql, params).fetchall()

def plan(sql, *params):
    return "\n".join(f[0] for f in conn.execute("EXPLAIN (COSTS OFF) " + sql, params))

conn.execute("CREATE TABLE clientes (id int PRIMARY KEY, pais text)")
conn.execute("INSERT INTO clientes SELECT g, 'ES' FROM generate_series(1, 1000) g")
conn.execute("""CREATE TABLE pedidos (id int PRIMARY KEY, cliente_id int, importe int,
                                      nota varchar(50))""")
conn.execute("INSERT INTO pedidos SELECT g, g % 1000 + 1, g, 'n' FROM generate_series(1, 100000) g")
conn.execute("ANALYZE")

def otra_conexion(**kw):
    c = psycopg.connect(DSN, **kw)
    c.execute(f"SET search_path = {ESQUEMA}")
    return c

def esperando(pid):
    for _ in range(250):                       # hasta 5 s, sin depender de un sleep fijo
        fila = conn.execute("SELECT wait_event_type FROM pg_stat_activity WHERE pid = %s", (pid,)).fetchone()
        if fila and fila[0] == "Lock":
            return True
        time.sleep(0.02)
    return False
```

`esperando()` sondea hasta que otra conexión está bloqueada, para que los ejemplos con hilos no dependan de cuánto tarde en arrancar cada uno.

## La cola de bloqueos: el `ALTER` que para a todos

El incidente, en pequeño (la cola de bloqueos, con `pg_locks` a la vista, está en el capítulo 18). Un `informe` lee `pedidos` y sigue abierto con su `AccessShareLock`. El `ALTER TABLE` necesita `AccessExclusiveLock`, que choca con él, y espera. Llega una lectura de la API:

```python
informe = otra_conexion()
informe.execute("SELECT count(*) FROM pedidos")  # la transacción sigue abierta

migracion = otra_conexion(autocommit=True)
resultado = []
def migrar():
    migracion.execute("ALTER TABLE pedidos ADD COLUMN prioridad int")
    resultado.append("ALTER terminado")
hilo = threading.Thread(target=migrar)
hilo.start()
print(esperando(migracion.info.backend_pid))  # => True

api = otra_conexion(autocommit=True)
api.execute("SET lock_timeout = '300ms'")  # para que el ejemplo no se cuelgue
try:
    api.execute("SELECT importe FROM pedidos WHERE id = 1")
except psycopg.errors.LockNotAvailable as e:
    print(e.sqlstate, str(e).splitlines()[0])  # => 55P03 canceling statement due to lock timeout
bloqueadores = filas("SELECT pg_blocking_pids(%s)", migracion.info.backend_pid)[0][0]
print(bloqueadores == [informe.info.backend_pid])  # => True
informe.commit()
hilo.join()
print(resultado)  # => ['ALTER terminado']
```

La lectura **es compatible** con el informe, pero no se cuela: choca con el `ALTER` que ya espera en la cola y espera detrás, por la equidad de la cola que viste en el capítulo 18. Mientras dure el informe, la tabla queda inaccesible. El peligro de una migración no es solo lo que tarda, sino **qué bloqueo pide y cuánto espera para conseguirlo**.

## Qué bloqueo toma cada orden y si reescribe

Para saber qué toma una orden, la ejecuto en una transacción de otra conexión y, sin confirmar, miro `pg_locks` para su `pid`. Para saber si reescribe, comparo el *relfilenode* (el fichero de datos, capítulo 2) antes y después: una reescritura crea un fichero nuevo. Luego, `ROLLBACK`:

```python
FUERZA = ["AccessShareLock", "RowShareLock", "RowExclusiveLock", "ShareUpdateExclusiveLock",
          "ShareLock", "ShareRowExclusiveLock", "ExclusiveLock", "AccessExclusiveLock"]

def que_toma(ddl, tabla="pedidos"):
    with otra_conexion() as a:
        antes = a.execute("SELECT pg_relation_filenode(%s)", (tabla,)).fetchone()[0]
        a.execute(ddl)
        despues = a.execute("SELECT pg_relation_filenode(%s)", (tabla,)).fetchone()[0]
        modos = filas("""SELECT l.mode FROM pg_locks l JOIN pg_class c ON c.oid = l.relation
                         WHERE l.pid = %s AND c.relname = %s""", a.info.backend_pid, tabla)
        a.rollback()
    mas_fuerte = max((m for (m,) in modos), key=FUERZA.index)
    return mas_fuerte, "reescribe" if antes != despues else "no reescribe"

print(que_toma("ALTER TABLE pedidos ADD COLUMN estado text"))  # => ('AccessExclusiveLock', 'no reescribe')
print(que_toma("ALTER TABLE pedidos ALTER COLUMN importe TYPE bigint"))  # => ('AccessExclusiveLock', 'reescribe')
print(que_toma("ALTER TABLE pedidos SET (fillfactor = 90)"))  # => ('ShareUpdateExclusiveLock', 'no reescribe')
print(que_toma("CREATE INDEX ON pedidos (cliente_id)"))  # => ('ShareLock', 'no reescribe')
```

Con las órdenes habituales, PostgreSQL 19 y 18 dieron lo mismo:

| Orden | Bloqueo más fuerte | ¿Reescribe? |
|---|---|---|
| `ADD COLUMN` sin valor por defecto | `AccessExclusiveLock` | no |
| `ADD COLUMN … DEFAULT 'nuevo'` (constante) | `AccessExclusiveLock` | no |
| `ADD COLUMN … DEFAULT clock_timestamp()` (volátil) | `AccessExclusiveLock` | **sí** |
| `ADD COLUMN … GENERATED … STORED` | `AccessExclusiveLock` | **sí** |
| `ADD COLUMN … GENERATED … VIRTUAL` (18+) | `AccessExclusiveLock` | no |
| `ALTER COLUMN TYPE bigint` (desde `int`) | `AccessExclusiveLock` | **sí** |
| `ALTER COLUMN TYPE varchar(100)` (desde `varchar(50)`) o `text` | `AccessExclusiveLock` | no |
| `ALTER COLUMN TYPE varchar(20)` (desde `varchar(50)`) | `AccessExclusiveLock` | **sí** |
| `SET NOT NULL`, `ADD CHECK` | `AccessExclusiveLock` | no, pero recorre la tabla |
| `ADD FOREIGN KEY` | `ShareRowExclusiveLock` en las dos tablas | no, pero recorre la tabla |
| `VALIDATE CONSTRAINT` | `ShareUpdateExclusiveLock` | no |
| `DROP COLUMN`, `RENAME COLUMN`, `SET DEFAULT` | `AccessExclusiveLock` | no |
| `SET (fillfactor …)`, `SET STATISTICS` | `ShareUpdateExclusiveLock` | no |
| `CREATE INDEX` | `ShareLock` | no (crea el índice) |
| `CREATE INDEX CONCURRENTLY` | `ShareUpdateExclusiveLock` | no (crea el índice) |
| `SET UNLOGGED` | `AccessExclusiveLock` | **sí** |

Casi todo `ALTER TABLE` toma `AccessExclusiveLock`, que bloquea hasta las lecturas. Lo que separa una migración inofensiva de una parada es **cuánto lo mantiene**: milisegundos si solo cambia el catálogo, o lo que tarde en reescribir o recorrer la tabla. La documentación da el bloqueo de cada subcomando, pero la reescritura depende de detalles (tipos de origen y destino, volatilidad), así que compruébalo antes de migrar una tabla grande. `DROP COLUMN` no reescribe: marca la columna como borrada en `pg_attribute`.

## `ADD COLUMN` con valor por defecto

Hasta la 10, `ADD COLUMN … DEFAULT x` reescribía la tabla. Desde la 11, si el valor no es volátil, se evalúa **una vez** y se guarda en el catálogo:

```python
conn.execute("ALTER TABLE pedidos ADD COLUMN canal text NOT NULL DEFAULT 'web'")
falta = filas("""SELECT atthasmissing, attmissingval FROM pg_attribute
                 WHERE attrelid = 'pedidos'::regclass AND attname = 'canal'""")
print(falta)  # => [(True, '{web}')]
print(filas("SELECT canal FROM pedidos WHERE id = 1"))  # => [('web',)]
```

Cada tupla guarda en su cabecera cuántos atributos tiene (capítulo 2); al leer una fila antigua, con menos atributos que la tabla, el servidor completa los que faltan con `attmissingval`. Por eso añadir `NOT NULL DEFAULT` es instantáneo con mil millones de filas. Un valor **volátil** (`clock_timestamp()`, `gen_random_uuid()`) es distinto en cada fila, así que reescribe; para un UUID por fila en una tabla grande, añade la columna sin valor, pon el `DEFAULT` para las nuevas y rellena las viejas por lotes.

## Cambiar el tipo de una columna

`ALTER COLUMN TYPE` reescribe la tabla y sus índices salvo que la representación en disco no cambie: `varchar(50)` → `varchar(100)` o `text` no reescriben; `varchar(50)` → `varchar(20)` sí, porque comprueba cada valor; `int` → `bigint` siempre (de 4 a 8 bytes). Ese último es un clásico: la secuencia de la clave primaria se acerca a 2.147.483.647 en una tabla de cientos de millones de filas, y el `ALTER` la cerraría horas. La salida es *expand/contract*; la prevención, `bigint` en los identificadores nuevos.

## Índices: `CREATE INDEX CONCURRENTLY`

`CREATE INDEX` toma `ShareLock`: deja leer, pero **bloquea las escrituras** mientras construye. `CONCURRENTLY` solo toma `ShareUpdateExclusiveLock`, compatible con las escrituras, a cambio de más trabajo: registra el índice como no válido, espera a las transacciones que podrían escribir sin conocerlo, lo construye, vuelve a esperar, hace una segunda pasada con lo que cambió y lo marca como válido. Con una transacción de escritura abierta:

```python
escritor = otra_conexion()
escritor.execute("UPDATE pedidos SET nota = 'b' WHERE id = 2")  # transacción abierta

cic = otra_conexion(autocommit=True)
hilo = threading.Thread(target=cic.execute,
                        args=("CREATE INDEX CONCURRENTLY pedidos_cliente_idx ON pedidos (cliente_id)",))
hilo.start()
print(esperando(cic.info.backend_pid))  # => True
pid_cic = cic.info.backend_pid
print(filas("SELECT wait_event_type, wait_event FROM pg_stat_activity WHERE pid = %s", pid_cic))  # => [('Lock', 'virtualxid')]
print(filas("SELECT phase FROM pg_stat_progress_create_index WHERE pid = %s", pid_cic))  # => [('waiting for writers before build',)]
api.execute("UPDATE pedidos SET nota = 'y' WHERE id = 1")  # escribir sigue funcionando
print(filas("SELECT indisvalid FROM pg_index WHERE indexrelid = 'pedidos_cliente_idx'::regclass"))  # => [(False,)]
escritor.commit()
hilo.join()
print(filas("SELECT indisvalid FROM pg_index WHERE indexrelid = 'pedidos_cliente_idx'::regclass"))  # => [(True,)]
```

Espera al `virtualxid` del escritor, un bloqueo que cada transacción tiene sobre sí misma, mientras la API sigue escribiendo. Si un índice «no acaba nunca», `pg_stat_progress_create_index` suele decir que espera a una transacción olvidada. `CONCURRENTLY` no puede ir en un bloque de transacción (en Alembic, `autocommit_block()`; en Django, `AddIndexConcurrently` con `atomic = False`), y si falla deja un índice **inválido**, que no se usa pero se mantiene en cada escritura:

```python
conn.execute("INSERT INTO pedidos VALUES (100001, 5, 1, 'x')")  # importe 1 repetido
try:
    conn.execute("CREATE UNIQUE INDEX CONCURRENTLY pedidos_importe_uq ON pedidos (importe)")
except psycopg.errors.UniqueViolation as e:
    print(str(e).splitlines()[0])  # => could not create unique index "pedidos_importe_uq"
print(filas("SELECT indisvalid FROM pg_index WHERE indexrelid = 'pedidos_importe_uq'::regclass"))  # => [(False,)]
conn.execute("DROP INDEX CONCURRENTLY pedidos_importe_uq")
```

Hay que borrarlo y reintentar. Para una restricción `UNIQUE` sin parada: `CREATE UNIQUE INDEX CONCURRENTLY` y luego `ADD CONSTRAINT … UNIQUE USING INDEX`, que solo toca el catálogo.

## Restricciones: `NOT VALID` y `VALIDATE`

Un `CHECK` o una clave foránea tienen dos partes: aplicarse a las filas nuevas y comprobar las existentes, que es lo caro y se hace con un bloqueo fuerte. `NOT VALID` las separa:

```python
print(que_toma("ALTER TABLE pedidos ADD CONSTRAINT importe_pos CHECK (importe > 0) NOT VALID"))  # => ('AccessExclusiveLock', 'no reescribe')
conn.execute("ALTER TABLE pedidos ADD CONSTRAINT importe_pos CHECK (importe > 0) NOT VALID")
try:
    conn.execute("INSERT INTO pedidos VALUES (200000, 1, -5, 'x')")
except psycopg.errors.CheckViolation:
    print("las filas nuevas ya se comprueban")  # => las filas nuevas ya se comprueban
print(que_toma("ALTER TABLE pedidos VALIDATE CONSTRAINT importe_pos"))  # => ('ShareUpdateExclusiveLock', 'no reescribe')
conn.execute("ALTER TABLE pedidos VALIDATE CONSTRAINT importe_pos")
print(filas("SELECT convalidated FROM pg_constraint WHERE conname = 'importe_pos'"))  # => [(True,)]
```

`ADD … NOT VALID` mantiene su bloqueo solo un instante; `VALIDATE` recorre la tabla con `ShareUpdateExclusiveLock`, compatible con lecturas y escrituras. Igual con las claves foráneas (ejercicio 2). `SET NOT NULL` toma `AccessExclusiveLock` **y** recorre la tabla. Para evitarlo, un `CHECK (col IS NOT NULL)` validado basta (12+), como dice el servidor con `client_min_messages = debug1`:

```python
mensajes = []
conn.add_notice_handler(lambda d: mensajes.append(d.message_primary))
conn.execute("ALTER TABLE pedidos ADD CONSTRAINT cliente_ck CHECK (cliente_id IS NOT NULL) NOT VALID")
conn.execute("ALTER TABLE pedidos VALIDATE CONSTRAINT cliente_ck")
conn.execute("SET client_min_messages = debug1")
conn.execute("ALTER TABLE pedidos ALTER COLUMN cliente_id SET NOT NULL")
conn.execute("SET client_min_messages = notice")
print(mensajes[-1])  # => existing constraints on column "pedidos.cliente_id" are sufficient to prove that it does not contain nulls
conn.execute("ALTER TABLE pedidos DROP CONSTRAINT cliente_ck")
```

Sin el `CHECK`, el mensaje es `verifying table "pedidos"`. En la 18+, los `NOT NULL` viven en `pg_constraint` y admiten `NOT VALID` directamente:

```python
conn.execute("ALTER TABLE pedidos ADD CONSTRAINT nota_nn NOT NULL nota NOT VALID")
print(filas("SELECT contype, convalidated FROM pg_constraint WHERE conname = 'nota_nn'"))  # => [('n', False)]
print(que_toma("ALTER TABLE pedidos VALIDATE CONSTRAINT nota_nn"))  # => ('ShareUpdateExclusiveLock', 'no reescribe')
conn.execute("ALTER TABLE pedidos VALIDATE CONSTRAINT nota_nn")
print(filas("SELECT convalidated FROM pg_constraint WHERE conname = 'nota_nn'"))  # => [(True,)]
```

## `lock_timeout` y reintentos

Aunque la orden solo toque el catálogo, **esperar** su bloqueo para a la cola. Con `lock_timeout`, la migración se rinde pronto, deja pasar a los demás y reintenta hasta pillar un hueco:

```python
def migrar_con_reintentos(ddl, espera="200ms", intentos=5, pausa=0.2):
    with otra_conexion(autocommit=True) as m:
        m.execute(f"SET lock_timeout = '{espera}'")
        for intento in range(1, intentos + 1):
            try:
                m.execute(ddl)
                return intento
            except psycopg.errors.LockNotAvailable:
                time.sleep(pausa * intento)
    raise RuntimeError(f"no conseguí el bloqueo en {intentos} intentos")

lento = otra_conexion()
lento.execute("SELECT count(*) FROM pedidos")  # otro informe que no termina
threading.Timer(0.5, lento.commit).start()     # termina al medio segundo
print(migrar_con_reintentos("ALTER TABLE pedidos ADD COLUMN origen text") > 1)  # => True
print(filas("SELECT count(*) FROM pg_attribute WHERE attrelid = 'pedidos'::regclass AND attname = 'origen'"))  # => [(1,)]
```

Cada intento fallido para la cola 200 ms como mucho, que la API absorbe. Pon `lock_timeout` y `statement_timeout` en la sesión de las migraciones. Y recuerda que en una transacción cada bloqueo se mantiene hasta el `COMMIT`: un `ADD COLUMN` seguido de un `UPDATE` de toda la tabla mantiene el `AccessExclusiveLock` todo el rato.

## El patrón *expand/contract*

Renombrar una columna en uso o pasar de `int` a `bigint` no tienen versión rápida, y en un despliegue conviven dos versiones de la aplicación que el esquema debe servir. *Expand/contract* divide el cambio en pasos rápidos y compatibles:

1. **Expandir**: añadir lo nuevo sin quitar lo viejo (una columna nueva, sin valor por defecto volátil).
2. **Escribir en los dos sitios**: la aplicación, o un *trigger*, escribe en la columna vieja y en la nueva.
3. **Rellenar** las filas antiguas por lotes, cada uno en su transacción, sin picos de WAL que retrasen las réplicas (capítulo 22).
4. **Cambiar las lecturas** a la columna nueva y desplegar.
5. **Contraer**: dejar de escribir en la vieja y borrarla (`DROP COLUMN` solo toca el catálogo).

Para el `int` → `bigint` de una clave primaria, en SQL:

```sql
ALTER TABLE pedidos ADD COLUMN id_nuevo bigint;                     -- instantáneo
CREATE FUNCTION copia_id() RETURNS trigger LANGUAGE plpgsql AS
  $$ BEGIN NEW.id_nuevo := NEW.id; RETURN NEW; END $$;
CREATE TRIGGER copia_id BEFORE INSERT OR UPDATE ON pedidos
  FOR EACH ROW EXECUTE FUNCTION copia_id();
-- por lotes, cada uno en su transacción:
UPDATE pedidos SET id_nuevo = id WHERE id BETWEEN 1 AND 10000 AND id_nuevo IS NULL;
-- …
CREATE UNIQUE INDEX CONCURRENTLY pedidos_id_nuevo_uq ON pedidos (id_nuevo);
ALTER TABLE pedidos ADD CONSTRAINT id_nuevo_nn NOT NULL id_nuevo NOT VALID;   -- 18+
ALTER TABLE pedidos VALIDATE CONSTRAINT id_nuevo_nn;
-- el cambio final, en una transacción corta con lock_timeout:
BEGIN;
ALTER TABLE pedidos DROP CONSTRAINT pedidos_pkey;
ALTER TABLE pedidos ADD CONSTRAINT pedidos_pkey PRIMARY KEY USING INDEX pedidos_id_nuevo_uq;
ALTER TABLE pedidos RENAME COLUMN id TO id_viejo;
ALTER TABLE pedidos RENAME COLUMN id_nuevo TO id;
-- más la secuencia (ALTER SEQUENCE … OWNED BY / AS bigint) y el DEFAULT de la nueva columna
COMMIT;
```

Si otras tablas la referencian, hay que repetirlo en ellas. Ningún paso mantiene un bloqueo fuerte más de milisegundos, y entre pasos puedes desplegar, observar y volver atrás. En Alembic y Django, son varias migraciones.

## Columnas generadas virtuales (18)

Hasta la 17 las columnas generadas eran `STORED`: se calculan al escribir y se guardan, así que añadirlas **reescribe** la tabla. La 18 añadió las `VIRTUAL`, calculadas **al leer**, y las hizo el valor por defecto:

```python
print(que_toma("ALTER TABLE pedidos ADD COLUMN con_iva int GENERATED ALWAYS AS (importe * 121 / 100) STORED"))  # => ('AccessExclusiveLock', 'reescribe')
conn.execute("ALTER TABLE pedidos ADD COLUMN con_iva int GENERATED ALWAYS AS (importe * 121 / 100)")
print(filas("SELECT attgenerated FROM pg_attribute WHERE attrelid = 'pedidos'::regclass AND attname = 'con_iva'"))  # => [('v',)]
print(filas("SELECT importe, con_iva FROM pedidos WHERE id = 100"))  # => [(100, 121)]
```

Se añade al instante y no ocupa sitio; el precio es calcular la expresión en cada lectura. En la 18 y la 19 no se pueden indexar (`indexes on virtual generated columns are not supported`), pero sí la expresión (capítulo 7). Ojo: `GENERATED ALWAYS AS (…)` sin `STORED`, antes un error, ahora crea una virtual.

```python
api.close()
cic.close()
migracion.close()
```

## Resumen

- El peligro de una migración no es solo lo que tarda, sino **qué bloqueo pide y cuánto espera**. Mientras un `ALTER` espera su `AccessExclusiveLock`, todas las consultas que llegan detrás hacen cola tras él, aunque sean compatibles con quien lo bloquea.
- Casi todo `ALTER TABLE` toma `AccessExclusiveLock`. Es inofensivo si solo cambia el catálogo y una parada si reescribe la tabla (tipo de columna, valor por defecto volátil, columna `STORED`) o la recorre (`SET NOT NULL`, `CHECK`, clave foránea).
- Compruébalo antes de migrar: `pg_locks` desde otra conexión con la transacción abierta, y el *relfilenode* antes y después.
- `ADD COLUMN … DEFAULT` constante no reescribe (11+): el valor vive en `attmissingval`.
- `CREATE INDEX CONCURRENTLY` permite escribir durante la construcción; espera a las transacciones abiertas y, si falla, deja un índice inválido que hay que borrar.
- `NOT VALID` + `VALIDATE CONSTRAINT` separan la restricción (instante) de la comprobación (`ShareUpdateExclusiveLock`). En la 18, también para `NOT NULL`.
- `lock_timeout` con reintentos evita la cola de bloqueos; *expand/contract* resuelve los cambios que no tienen versión rápida.
- Las columnas generadas son virtuales por defecto desde la 18: se añaden sin reescribir y se calculan al leer.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una compañera dice: «<code>ADD COLUMN creado timestamptz DEFAULT now()</code> va a reescribir la tabla, porque cada fila necesita su fecha». ¿Tiene razón? ¿Y con <code>clock_timestamp()</code>?</summary>

No la tiene con `now()`. `now()` es una función **estable**: devuelve la hora de inicio de la transacción, igual para todas las filas. El servidor la evalúa una vez al ejecutar el `ALTER`, guarda el resultado en `attmissingval` y no toca las filas: todas las filas antiguas «tendrán» la fecha del momento de la migración. `clock_timestamp()` es **volátil**, vale distinto cada vez que se llama, así que no hay un único valor que guardar y la tabla se reescribe. Se comprueba con `que_toma`:

```python
print(que_toma("ALTER TABLE pedidos ADD COLUMN creado timestamptz DEFAULT now()"))  # => ('AccessExclusiveLock', 'no reescribe')
print(que_toma("ALTER TABLE pedidos ADD COLUMN creado timestamptz DEFAULT clock_timestamp()"))  # => ('AccessExclusiveLock', 'reescribe')
```

La consecuencia práctica: ninguna de las dos da a las filas antiguas su fecha real de creación, que ya no se puede saber. Si lo que quieres es la fecha para las filas nuevas, `DEFAULT now()` es instantáneo. La volatilidad de una función está en `pg_proc.provolatile` (`i`, `s` o `v`).
</details>

<details class="ej" markdown="1">
<summary>2. Añade una clave foránea de <code>pedidos.cliente_id</code> a <code>clientes</code> sin bloquear las escrituras más que un instante, y comprueba que las filas nuevas se validan antes de terminar la validación de las viejas.</summary>

```python
conn.execute("UPDATE pedidos SET cliente_id = 1 WHERE cliente_id NOT IN (SELECT id FROM clientes)")
paso1 = que_toma("ALTER TABLE pedidos ADD CONSTRAINT pedidos_cliente_fk FOREIGN KEY (cliente_id) REFERENCES clientes NOT VALID")
print(paso1)  # => ('ShareRowExclusiveLock', 'no reescribe')
conn.execute("SET lock_timeout = '2s'")
conn.execute("ALTER TABLE pedidos ADD CONSTRAINT pedidos_cliente_fk FOREIGN KEY (cliente_id) REFERENCES clientes NOT VALID")
try:
    conn.execute("INSERT INTO pedidos (id, cliente_id, importe, nota) VALUES (300000, 99999, 1, 'x')")
except psycopg.errors.ForeignKeyViolation:
    print("rechazada")  # => rechazada
print(que_toma("ALTER TABLE pedidos VALIDATE CONSTRAINT pedidos_cliente_fk"))  # => ('ShareUpdateExclusiveLock', 'no reescribe')
conn.execute("ALTER TABLE pedidos VALIDATE CONSTRAINT pedidos_cliente_fk")
conn.execute("RESET lock_timeout")
print(filas("SELECT convalidated FROM pg_constraint WHERE conname = 'pedidos_cliente_fk'"))  # => [(True,)]
```

El primer paso solo cambia el catálogo y crea los *triggers* internos que comprueban cada `INSERT` y `UPDATE` desde ese momento; `ShareRowExclusiveLock` bloquea las escrituras, pero durante milisegundos, y con `lock_timeout` no hace cola. El segundo recorre la tabla con `ShareUpdateExclusiveLock`, compatible con las escrituras. Antes de todo conviene limpiar los datos huérfanos (aquí, el `UPDATE` inicial), o la validación fallará después de recorrer la tabla entera. Y no olvides un índice en `pedidos.cliente_id` (con `CONCURRENTLY`): la clave foránea no lo crea, y sin él cada `DELETE` en `clientes` recorre `pedidos`.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas una migración generada por el ORM para una tabla de 300 millones de filas: añade <code>estado varchar(20) NOT NULL DEFAULT 'activo'</code>, crea un índice sobre <code>estado</code> y cambia <code>importe</code> de <code>integer</code> a <code>numeric(12,2)</code>, todo en una transacción. ¿Qué parte es peligrosa y cómo la reescribirías?</summary>

Por partes:

- `ADD COLUMN estado … NOT NULL DEFAULT 'activo'`: constante, así que **no reescribe** (11+). Inofensiva, siempre que no espere en cola: necesita `lock_timeout`.
- `CREATE INDEX` dentro de la transacción: `ShareLock` durante toda la construcción, es decir, **sin escrituras** durante minutos. Hay que sacarlo a una migración sin transacción con `CREATE INDEX CONCURRENTLY`. Además, un índice sobre una columna con pocos valores distintos rara vez sirve; quizá lo que hace falta es un índice parcial (`WHERE estado <> 'activo'`, capítulo 7).
- `ALTER COLUMN importe TYPE numeric(12,2)`: **reescribe** la tabla y todos sus índices con `AccessExclusiveLock`, horas con la tabla cerrada. Y por estar todo en una transacción, el bloqueo del primer `ALTER` se mantiene hasta el final: la tabla entera queda cerrada durante todo el proceso.

La reescritura: tres migraciones independientes. La primera, el `ADD COLUMN`, con `lock_timeout` y reintentos. La segunda, el índice con `CONCURRENTLY` (en Django, `AddIndexConcurrently` con `atomic = False`; en Alembic, `postgresql_concurrently=True` dentro de `autocommit_block()`). La tercera, el cambio de tipo con *expand/contract*: columna `importe_nuevo numeric(12,2)`, escritura doble con un *trigger*, relleno por lotes, cambio de lecturas y borrado de la vieja. Antes de aprobarla, ejecuta cada paso con `que_toma` (o equivalente) contra una copia con datos reales.
</details>

```python
conn.execute(f"DROP SCHEMA {ESQUEMA} CASCADE")
conn.close()
```
