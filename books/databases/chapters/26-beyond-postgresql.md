# Más allá de PostgreSQL

Te vas a encontrar con otros motores: SQLite en los tests o en un servicio pequeño, MySQL en el proyecto que heredas, y la tentación periódica de «meter esto en Mongo» o «en Redis». Resuelven los mismos problemas que has visto (páginas, índices, durabilidad, concurrencia) con decisiones distintas, y esas decisiones explican sus comportamientos raros mejor que cualquier lista de diferencias.

Vas a recorrer un fichero de SQLite byte a byte con Python, comparar su *journal* con el WAL y chocar con su único escritor. Después, tres rasgos de InnoDB, el motor de MySQL, que cambian cómo escribes código: el índice clusterizado, el *undo log* y los *gap locks*. SQLite se ejecuta con el módulo `sqlite3` (en mis pruebas, SQLite 3.54.1). MySQL no está instalado en el entorno del libro: lo probé a mano en un contenedor temporal `mysql:8.4` (8.4.13); sus bloques son la salida real, pero no se ejecutan en la comprobación.

```python
import os
import sqlite3
import struct
import psycopg

DSN = os.environ.get("LIBRO_PG_DSN", "postgresql://postgres:libro@127.0.0.1:55433/libro")
conn = psycopg.connect(DSN, autocommit=True)
ESQUEMA = "c26"
conn.execute(f"DROP SCHEMA IF EXISTS {ESQUEMA} CASCADE")
conn.execute(f"CREATE SCHEMA {ESQUEMA}")
conn.execute(f"SET search_path = {ESQUEMA}")

def filas(sql, *params):
    return conn.execute(sql, params).fetchall()
```

## SQLite: una base de datos que es una biblioteca

PostgreSQL es un servidor: *postmaster*, un proceso por conexión, memoria compartida y protocolo de red (capítulo 1). SQLite es una **biblioteca en C** enlazada en tu programa: con `sqlite3.connect("tienda.db")` no hablas con nadie, tu proceso lee y escribe las páginas del fichero. No hay usuarios, puertos ni `shared_buffers`, y los procesos se coordinan con **bloqueos de fichero del sistema operativo**. Sin red, un test con SQLite puede esconder un N+1 (capítulo 18 de *SQLAlchemy y Pydantic*) que en producción será grave.

## El fichero: páginas y B-trees

Una base SQLite es **un solo fichero** de páginas de tamaño fijo (capítulo 2). Fijamos 4096 bytes, el valor por defecto habitual:

```python
RUTA = "tienda.db"
lite = sqlite3.connect(RUTA, autocommit=True)
lite.execute("PRAGMA page_size = 4096")
lite.execute("CREATE TABLE pedidos (id INTEGER PRIMARY KEY, cliente TEXT NOT NULL, total REAL)")
lite.execute("CREATE INDEX pedidos_cliente ON pedidos (cliente)")
lite.execute("BEGIN")
lite.executemany("INSERT INTO pedidos (cliente, total) VALUES (?, ?)",
                 [(f"cliente_{n % 100}", n % 500) for n in range(1, 20001)])
lite.execute("COMMIT")

paginas = lite.execute("PRAGMA page_count").fetchone()[0]
print(os.path.getsize(RUTA) == paginas * 4096)  # => True
print(lite.execute("SELECT type, name, rootpage FROM sqlite_schema").fetchall())  # => [('table', 'pedidos', 2), ('index', 'pedidos_cliente', 3)]

with open(RUTA, "rb") as f:
    datos = f.read()
print(datos[:16], struct.unpack(">H", datos[16:18])[0])  # => b'SQLite format 3\x00' 4096
```

Los primeros 100 bytes son la cabecera del fichero. `sqlite_schema` es el catálogo, y cada tabla e índice es **un B-tree** que empieza en su `rootpage`. Cada página lleva una cabecera de 8 o 12 bytes cuyo primer byte dice qué es: `0x0D` hoja de tabla, `0x05` interior de tabla, `0x0A` hoja de índice, `0x02` interior de índice. Como cada celda interior empieza por los 4 bytes de la página hija, se puede recorrer el árbol:

```python
def recorrer(datos, raiz, tam=4096):
    """Devuelve (niveles, hojas) del B-tree que empieza en la página raiz."""
    pagina = datos[(raiz - 1) * tam : raiz * tam]
    base = 100 if raiz == 1 else 0           # la página 1 lleva la cabecera del fichero
    tipo = pagina[base]
    if tipo in (0x0D, 0x0A):                  # hoja de tabla o de índice
        return 1, 1
    celdas = struct.unpack(">H", pagina[base + 3 : base + 5])[0]
    hijos = [struct.unpack(">I", pagina[base + 8 : base + 12])[0]]  # hijo más a la derecha
    for i in range(celdas):                   # punteros a celdas, tras la cabecera
        pos = struct.unpack(">H", pagina[base + 12 + 2 * i : base + 14 + 2 * i])[0]
        hijos.append(struct.unpack(">I", pagina[pos : pos + 4])[0])
    resultados = [recorrer(datos, h, tam) for h in hijos]
    return 1 + max(n for n, _ in resultados), sum(h for _, h in resultados)

print(hex(datos[4096]), hex(datos[2 * 4096]))  # => 0x5 0x2
niveles, hojas = recorrer(datos, 2)
print(niveles, hojas > 100)  # => 2 True
```

Dos niveles: una raíz interior y 133 hojas en mis pruebas. La herramienta oficial es la tabla virtual `dbstat`, que solo existe si SQLite se compiló con `SQLITE_ENABLE_DBSTAT_VTAB` (los Python del libro la traen; no es seguro en todas partes):

```python
opciones = {f[0] for f in lite.execute("PRAGMA compile_options")}
if "ENABLE_DBSTAT_VTAB" in opciones:
    hojas_dbstat = lite.execute(
        "SELECT count(*) FROM dbstat WHERE name = 'pedidos' AND pagetype = 'leaf'").fetchone()[0]
    coincide = hojas_dbstat == hojas
else:
    coincide = True  # sin dbstat, nos quedamos con nuestro recorrido
print(coincide)  # => True
```

Ahora fíjate en **qué** guarda cada árbol. En PostgreSQL, la tabla es un *heap* sin orden y los índices apuntan a un `ctid` (capítulo 6). En SQLite, la tabla **es** un B-tree ordenado por `rowid` (`INTEGER PRIMARY KEY` es su alias) con las filas en las hojas: una tabla **clusterizada**. Los índices guardan la clave y el `rowid`:

```python
def plan_lite(sql):
    return [f[3] for f in lite.execute("EXPLAIN QUERY PLAN " + sql)]

print(plan_lite("SELECT total FROM pedidos WHERE id = 500"))  # => ['SEARCH pedidos USING INTEGER PRIMARY KEY (rowid=?)']
print(plan_lite("SELECT total FROM pedidos WHERE cliente = 'cliente_7'"))  # => ['SEARCH pedidos USING INDEX pedidos_cliente (cliente=?)']
print(plan_lite("SELECT id FROM pedidos WHERE cliente = 'cliente_7'"))  # => ['SEARCH pedidos USING COVERING INDEX pedidos_cliente (cliente=?)']
```

La tercera pide `id`, que ya está en cada entrada del índice: índice cubriente gratis, igual que en InnoDB. Las tablas `WITHOUT ROWID` clusterizan por cualquier clave primaria.

## *Journal* de *rollback* frente a WAL

Para que una caída no deje el fichero a medias (capítulo 4), SQLite tiene dos soluciones, y la de por defecto es la contraria a la de PostgreSQL. En modo `DELETE`, antes de modificar una página copia la **original** a `tienda.db-journal` y la sincroniza; al confirmar, borra el *journal*. Si el proceso muere, el siguiente que abra la base encuentra el *hot journal* y restaura las páginas. Es un **log de deshacer**; el WAL de PostgreSQL es un **log de rehacer**.

```python
print(lite.execute("PRAGMA journal_mode").fetchone())  # => ('delete',)
lite.execute("BEGIN")
lite.execute("UPDATE pedidos SET total = total + 1 WHERE id <= 100")
print(os.path.exists(RUTA + "-journal"))  # => True
lite.execute("COMMIT")
print(os.path.exists(RUTA + "-journal"))  # => False
```

El modo `WAL` (desde la 3.7.0) le da la vuelta: las páginas nuevas se **añaden** a `tienda.db-wal`, y un *checkpoint* las copia luego al fichero principal. Un índice en memoria compartida (`-shm`) dice a cada lector qué páginas están en el WAL, y un lector que empezó antes de una escritura sigue leyendo las páginas antiguas: un *snapshot* por páginas, no por tuplas como en MVCC (capítulo 16):

```python
lite.execute("PRAGMA journal_mode = WAL")
lector = sqlite3.connect(RUTA, autocommit=True, timeout=0)
lector.execute("BEGIN")
antes = lector.execute("SELECT total FROM pedidos WHERE id = 2").fetchone()
lite.execute("UPDATE pedidos SET total = 999 WHERE id = 2")  # otra conexión escribe y confirma
print(lector.execute("SELECT total FROM pedidos WHERE id = 2").fetchone() == antes)  # => True
print(os.path.getsize(RUTA + "-wal") > 0, os.path.exists(RUTA + "-shm"))  # => True True
```

En modo `DELETE`, ese lector habría impedido confirmar al escritor, porque nadie puede sobrescribir páginas mientras alguien las lee. Con varias conexiones, **WAL es casi siempre lo correcto**. Sus límites: todos los procesos en la misma máquina (el `-shm` no funciona en un sistema de ficheros en red), y el WAL crece hasta un *checkpoint* (cada 1000 páginas por defecto) que no puede pasar del lector más antiguo: el problema de las transacciones largas con VACUUM (capítulo 19).

## Un solo escritor

El límite real de SQLite: **una sola transacción de escritura a la vez en toda la base**, en cualquier modo. No hay bloqueos de fila (capítulo 18):

```python
a = sqlite3.connect(RUTA, autocommit=True, timeout=0)
b = sqlite3.connect(RUTA, autocommit=True, timeout=0)
a.execute("BEGIN IMMEDIATE")
try:
    b.execute("BEGIN IMMEDIATE")
except sqlite3.OperationalError as e:
    print(e, e.sqlite_errorname)  # => database is locked SQLITE_BUSY
a.execute("ROLLBACK")
```

Con `timeout=0` falla en el acto; con el valor por defecto del módulo (5 segundos de `busy_timeout`), `b` habría esperado. El caso difícil es la transacción que **empieza leyendo y luego escribe**:

```python
try:
    lector.execute("UPDATE pedidos SET total = 1 WHERE id = 3")
except sqlite3.OperationalError as e:
    print(e.sqlite_errorname)  # => SQLITE_BUSY_SNAPSHOT
lector.execute("ROLLBACK")
```

`lector` abrió con un `BEGIN` normal (`DEFERRED`: sin bloqueos hasta que los necesita), leyó, y otra conexión escribió. Su *snapshot* es antiguo y escribiría sobre datos que no ha visto; esperar no lo arregla, así que falla **en el acto, sin respetar el `busy_timeout`**. Es el equivalente al error de serialización de `REPEATABLE READ` (capítulo 17). La solución en una aplicación web: `BEGIN IMMEDIATE` en toda transacción que vaya a escribir, que toma el bloqueo al principio y espera con el *timeout*. Django 5.1 añadió `"transaction_mode": "IMMEDIATE"` en `OPTIONS` justo por esto.

Y el **tipado flexible**: una columna `INTEGER` acepta texto, salvo en tablas `STRICT` (desde la 3.37), otro sitio por donde se escapan bugs si tus tests usan SQLite:

```python
lite.execute("CREATE TABLE flexible (n INTEGER)")
lite.execute("INSERT INTO flexible VALUES ('hola')")
print(lite.execute("SELECT n, typeof(n) FROM flexible").fetchall())  # => [('hola', 'text')]
lite.execute("CREATE TABLE estricta (n INTEGER) STRICT")
try:
    lite.execute("INSERT INTO estricta VALUES ('hola')")
except sqlite3.IntegrityError as e:
    print(e)  # => cannot store TEXT value in INTEGER column estricta.n
for c in (lector, a, b, lite):
    c.close()
for sufijo in ("", "-wal", "-shm"):
    if os.path.exists(RUTA + sufijo):
        os.remove(RUTA + sufijo)
```

## InnoDB: la tabla es el índice

MySQL tiene motores intercambiables, pero en la práctica todo es **InnoDB**, que en lo esencial se parece más a SQLite: la tabla **es** un B+tree ordenado por la clave primaria, con las filas en las hojas (el **índice clusterizado** del capítulo 6). Las páginas son de 16 KB. Los índices secundarios guardan **la clave primaria**, no un `ctid`, y eso implica:

- Buscar por un índice secundario baja **dos** árboles: el secundario y el clusterizado.
- Todo índice secundario cubre la clave primaria.
- Una clave ancha (un UUID en texto) se copia en **cada** entrada de **cada** índice, y una aleatoria (UUID v4) inserta en páginas al azar de la tabla entera: divisiones de página y caché llena de páginas medio vacías. De ahí la insistencia en claves crecientes (autoincremento o UUID v7).

En el contenedor, con `KEY idx_email (email)`, `EXPLAIN SELECT id FROM clientes WHERE email = ?` mostraba `Using index` (no hizo falta ir a la tabla) y la misma consulta pidiendo `pais`, no. A cambio, los rangos por clave primaria leen filas contiguas, sin saltar al *heap*.

## *Undo log* frente a versiones en el *heap*

Los dos motores tienen MVCC, con las versiones antiguas en sitios opuestos. PostgreSQL deja la antigua **donde estaba** y escribe la nueva con otro `ctid` (capítulo 16):

```python
conn.execute("CREATE TABLE saldo (id int PRIMARY KEY, valor int NOT NULL)")
conn.execute("INSERT INTO saldo VALUES (1, 100)")
antes = filas("SELECT ctid FROM saldo")[0][0]
conn.execute("UPDATE saldo SET valor = 90")
print(antes, filas("SELECT ctid FROM saldo")[0][0])  # => (0,1) (0,2)
```

InnoDB **modifica la fila en su sitio** y guarda la versión anterior en el ***undo log***, enlazada con un *roll pointer*; quien necesita una versión antigua sigue la cadena hacia atrás. Cuando nadie la necesita, el hilo de *purge* la elimina. En PostgreSQL la tabla se llena de tuplas muertas y necesitas VACUUM (capítulo 19); en InnoDB la tabla queda compacta, pero una transacción larga hace crecer el *undo* y alarga las cadenas que recorren las lecturas. Con una transacción abierta durante 20 `UPDATE` sobre 1.000 filas:

```text
History list length 4        <- antes
History list length 26       <- con la transacción larga abierta, tras 20 UPDATE confirmados
suma actual: 120360
suma vista por la transacción larga: 100300
```

La *history list* cuenta el *undo* de transacciones confirmadas que el *purge* aún no puede borrar, y la transacción larga reconstruye su suma original veinte versiones hacia atrás. Una *history list* de millones es el *bloat* de MySQL, con la misma causa: la transacción olvidada abierta.

## `REPEATABLE READ` y *gap locks* en InnoDB

InnoDB usa `REPEATABLE READ` por defecto (PostgreSQL, `READ COMMITTED`), y el mismo nombre significa cosas distintas en cada motor. La primera diferencia son los ***gap locks***: para evitar fantasmas en las lecturas con bloqueo, InnoDB bloquea también los **huecos** entre filas del índice (un *next-key lock* es una fila más el hueco anterior). Con `cuentas` de 10 en 10:

```text
-- sesión A
BEGIN;
SELECT id FROM cuentas WHERE id BETWEEN 100 AND 120 FOR UPDATE;

-- performance_schema.data_locks
| INDEX_NAME | LOCK_TYPE | LOCK_MODE     | LOCK_DATA |
| NULL       | TABLE     | IX            | NULL      |
| PRIMARY    | RECORD    | X,REC_NOT_GAP | 100       |
| PRIMARY    | RECORD    | X             | 110       |
| PRIMARY    | RECORD    | X             | 120       |

-- sesión B, con innodb_lock_wait_timeout = 1
INSERT INTO cuentas VALUES (95, 100);    -- ok
INSERT INTO cuentas VALUES (105, 100);   -- ERROR 1205 (HY000): Lock wait timeout exceeded
INSERT INTO cuentas VALUES (125, 100);   -- ok
```

`X` es un *next-key lock*: la fila 110 y el hueco 100–110, y lo mismo con 120; nadie inserta un 105 hasta que A termine. En colas o tablas con muchas inserciones, los *gap locks* son una fuente clásica de esperas y *deadlocks*; la salida habitual en MySQL es `READ COMMITTED`, que desactiva casi todos. En PostgreSQL, `FOR UPDATE` solo bloquea filas que existen:

```python
conn.execute("CREATE TABLE cuentas (id int PRIMARY KEY, saldo int NOT NULL)")
conn.execute("INSERT INTO cuentas SELECT n * 10, 100 FROM generate_series(1, 1000) AS n")
sesion_a = psycopg.connect(DSN)
bloqueadas = sesion_a.execute("SELECT id FROM c26.cuentas WHERE id BETWEEN 100 AND 120 FOR UPDATE").fetchall()
conn.execute("SET lock_timeout = '1s'")
conn.execute("INSERT INTO cuentas VALUES (105, 100)")  # no espera: no hay bloqueo de huecos
conn.execute("RESET lock_timeout")
print(len(bloqueadas), filas("SELECT count(*) FROM cuentas WHERE id BETWEEN 100 AND 120"))  # => 3 [(4,)]
sesion_a.rollback()
```

PostgreSQL evita los fantasmas con *snapshots* y, en `SERIALIZABLE`, con bloqueos de predicado SIRead que no bloquean a nadie (capítulo 17). La segunda diferencia es más peligrosa: una transacción `REPEATABLE READ` que actualiza una fila cambiada después de su *snapshot*. A lee el saldo, B lo cambia a 50 y confirma, A resta 10:

```text
-- A: START TRANSACTION WITH CONSISTENT SNAPSHOT; SELECT valor ...   -> 100
-- B: UPDATE saldo SET valor = 50 WHERE id = 1;  (autocommit)
-- A: UPDATE saldo SET valor = valor - 10 WHERE id = 1;
-- A: SELECT valor ...                                                -> 40
-- A: COMMIT;
```

InnoDB lee con el *snapshot* (100) pero **escribe sobre la última versión confirmada** (50), y A pasa a ver 40. Si A hubiera calculado en Python a partir de los 100 leídos, habría escrito 90 y perdido el cambio de B. PostgreSQL no lo permite:

```python
sesion_a.execute("BEGIN ISOLATION LEVEL REPEATABLE READ")
print(sesion_a.execute("SELECT valor FROM c26.saldo WHERE id = 1").fetchone())  # => (90,)
conn.execute("UPDATE saldo SET valor = 50 WHERE id = 1")
try:
    sesion_a.execute("UPDATE c26.saldo SET valor = valor - 10 WHERE id = 1")
except psycopg.errors.SerializationFailure as e:
    print(e.diag.message_primary)  # => could not serialize access due to concurrent update
sesion_a.rollback()
sesion_a.close()
```

En PostgreSQL, si la fila cambió después de tu *snapshot*, el `UPDATE` falla y hay que reintentar (capítulo 17, y el 16 de *SQLAlchemy y Pydantic*). En InnoDB, el mismo nivel no protege de la actualización perdida: necesitas `SELECT … FOR UPDATE` o una sentencia atómica.

```python
conn.execute(f"DROP SCHEMA {ESQUEMA} CASCADE")
conn.close()
```

## ¿Y NoSQL?

«NoSQL» agrupa cosas muy distintas: clave-valor en memoria (Redis), documentos (MongoDB), columnas anchas (Cassandra), grafos. Suelen renunciar a parte de este libro (joins, transacciones entre entidades, un planificador, restricciones declarativas) a cambio de latencia de microsegundos, escritura repartida entre máquinas o un modelo que encaja con un acceso concreto. Tiene sentido cuando eso es tu problema real: una caché o un contador con caducidad, escrituras que no caben en un servidor y se reparten por una clave, datos que siempre lees enteros por su identificador. No lo tiene para «no diseñar el esquema»: el esquema existe igual, en el código y sin validar. Y PostgreSQL ya tiene `jsonb` con GIN (capítulo 8), particionado (capítulo 24) y colas con `SKIP LOCKED` (capítulo 18); cada sistema nuevo es otro sitio que replicar, copiar y restaurar (capítulo 25). Lo verás a fondo en el libro previsto *Redis y NoSQL*.

## Cómo elegir

- **¿Uno o pocos procesos en una máquina, con escrituras moderadas?** SQLite en WAL: cero administración y latencia mínima (copias con la API de *backup* o `VACUUM INTO`, nunca `cp` en caliente).
- **¿Varias máquinas o muchas escrituras concurrentes?** Un servidor: PostgreSQL o MySQL.
- **¿PostgreSQL o MySQL?** Ambos son sólidos. PostgreSQL da más tipos e índices, DDL transaccional, un `REPEATABLE READ` más estricto y extensiones; InnoDB brilla por clave primaria y no necesita VACUUM, a cambio de *gap locks* y *purge*. A menudo decide lo que tu equipo ya sabe operar.
- **¿Un acceso muy concreto que un relacional no cubre?** Entonces un sistema especializado, **junto** a la base relacional.

Y en los tests, usa el mismo motor que en producción: SQLite esconde las diferencias de este capítulo justo donde más duelen (el capítulo 23 de *SQLAlchemy y Pydantic* enumera las que rompen tests). Un PostgreSQL en contenedor arranca en segundos.

## Resumen

- SQLite es una biblioteca: tu proceso lee y escribe el fichero, sin servidor, con bloqueos de fichero.
- Su fichero son páginas; cada tabla e índice es un B-tree desde su `rootpage`, con tablas clusterizadas por `rowid`.
- El *journal* de *rollback* deshace; el WAL de SQLite rehace y deja leer mientras se escribe. Con varias conexiones, usa WAL.
- Un solo escritor en toda la base: `BEGIN IMMEDIATE` en las transacciones que escriben, o llegará `SQLITE_BUSY_SNAPSHOT`.
- InnoDB guarda la tabla en el índice clusterizado; los secundarios guardan la clave primaria, así que claves anchas o aleatorias penalizan todo.
- PostgreSQL deja versiones viejas en el *heap* (VACUUM); InnoDB las guarda en el *undo* (*purge*). Las transacciones largas dañan a los dos.
- El `REPEATABLE READ` de InnoDB bloquea huecos y escribe sobre versiones posteriores al *snapshot*; el de PostgreSQL ni bloquea huecos ni lo permite.
- NoSQL, junto a la base relacional y solo cuando el problema lo pida.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué un <code>SELECT id FROM t WHERE email = ?</code> es un índice cubriente en InnoDB y en SQLite, pero no en PostgreSQL con un índice sobre <code>email</code>?</summary>

En InnoDB y SQLite, la tabla es un B-tree clusterizado por la clave primaria (o el `rowid`), y los índices secundarios llegan a la fila guardando esa clave: cada entrada del índice sobre `email` contiene el `id`.

En PostgreSQL, los índices apuntan a un `ctid`, no a la clave primaria, así que hay que ir al *heap*. Para un *index-only scan* (capítulo 7) necesitas `INCLUDE (id)` en el índice y, además, páginas marcadas como visibles en el *visibility map*, porque el índice no sabe qué versiones son visibles.
</details>

<details class="ej" markdown="1">
<summary>2. Tienes una API pequeña con SQLite y, de vez en cuando, una petición falla con <code>database is locked</code> aunque has puesto un <code>timeout</code> de 30 segundos. ¿Qué puede estar pasando y cómo lo arreglas?</summary>

Si fuera el *timeout*, fallarían tras 30 segundos; que fallen al instante apunta a `SQLITE_BUSY_SNAPSHOT`: transacciones con `BEGIN` normal (`DEFERRED`) que leen y luego escriben después de que otra conexión escribiera. Esperar no lo arregla, así que SQLite no espera.

El arreglo: modo WAL (`PRAGMA journal_mode = WAL`, persistente en el fichero); `BEGIN IMMEDIATE` en toda transacción que escriba (en Django 5.1+, `"transaction_mode": "IMMEDIATE"`; en SQLAlchemy, un evento `begin` que lo emita), y transacciones de escritura cortas, sin llamadas HTTP dentro. Si aun así no cabe en un solo escritor, toca pasar a un servidor.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: portas de MySQL a PostgreSQL una función que lee el saldo, calcula en Python y hace <code>UPDATE … SET saldo = ?</code> en <code>REPEATABLE READ</code>. En MySQL «nunca falló»; en PostgreSQL salen errores <code>could not serialize access due to concurrent update</code>. ¿Qué pasaba antes y qué haces?</summary>

En MySQL fallaba en silencio: el `UPDATE … SET saldo = ?` escribía el valor calculado sobre la última versión confirmada, y si otra transacción había cambiado el saldo entre medias, su cambio se perdía. PostgreSQL detecta que la fila cambió tras tu *snapshot* y aborta: es el bug antiguo, por fin visible. Opciones:

- **Sentencia atómica**: `UPDATE cuentas SET saldo = saldo - %s WHERE id = %s AND saldo >= %s`, sin leer antes ni reintentar.
- **Bloqueo pesimista**: `SELECT … FOR UPDATE` en `READ COMMITTED` (capítulo 18).
- **Reintentar** la transacción entera ante `SerializationFailure` (capítulo 17).

Y busca el mismo patrón de leer, calcular y escribir en el resto del código portado.
</details>
