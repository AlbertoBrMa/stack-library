# VACUUM y *bloat*

Una tabla `pedidos` de 2 GB pasa a ocupar 40 GB en seis meses sin que haya más pedidos, y nadie ha cambiado el código. El culpable: un *worker* que abre una transacción, hace un `UPDATE` y se queda esperando una respuesta HTTP. Mientras tanto, cada `UPDATE` de la aplicación deja una versión vieja que nadie puede borrar.

En el capítulo 16 viste por qué: con MVCC, un `UPDATE` escribe una versión nueva y marca la vieja con `xmax`. Este capítulo va de **quién recoge esa basura**: qué hace VACUUM fase a fase, el *visibility map*, la congelación y el *wraparound* de los XID, cómo elige autovacuum las tablas, qué le impide limpiar y cómo medir y quitar el *bloat* con `pgstattuple`, `VACUUM FULL` y `REPACK` (nueva en la 19).

## El banco de pruebas: una base de datos propia

VACUUM solo borra una versión muerta cuando **ninguna** transacción abierta puede necesitarla. Ese límite (el *horizonte*) depende de las transacciones de la misma base de datos, así que el capítulo usa una propia, `c19`, que borra al final. Cada tabla lleva `autovacuum_enabled = off` para que nada limpie por su cuenta.

```python
import os
import psycopg
from psycopg.conninfo import make_conninfo

DSN = os.environ.get("LIBRO_PG_DSN", "postgresql://postgres:libro@127.0.0.1:55433/libro")
admin = psycopg.connect(DSN, autocommit=True)
BASE = "c19"
admin.execute(f"DROP DATABASE IF EXISTS {BASE} WITH (FORCE)")
admin.execute(f"CREATE DATABASE {BASE}")
DSN19 = make_conninfo(DSN, dbname=BASE)
conn = psycopg.connect(DSN19, autocommit=True)
for extension in ("pgstattuple", "pg_visibility", "pageinspect"):
    conn.execute(f"CREATE EXTENSION {extension}")
ES_19 = conn.info.server_version >= 190000

def filas(sql, *params):
    return conn.execute(sql, params).fetchall()

def paginas(tabla):
    return filas("SELECT pg_relation_size(%s) / 8192", tabla)[0][0]

avisos = []
conn.add_notice_handler(lambda aviso: avisos.append(aviso.message_primary))

def vacuum(tabla, opciones="VERBOSE"):
    """Ejecuta VACUUM y devuelve las líneas de su informe (llega como avisos)."""
    avisos.clear()
    conn.execute(f"VACUUM ({opciones}) {tabla}")
    return [linea for aviso in avisos for linea in aviso.splitlines()]
```

El informe de `VACUUM (VERBOSE)` llega como mensajes `INFO`, que psycopg entrega a los *handlers* de avisos.

## El precio de MVCC: versiones que nadie recoge

Diez mil cuentas y un `UPDATE` que las toca todas:

```python
conn.execute("""
    CREATE TABLE cuentas (id int PRIMARY KEY, saldo int NOT NULL, nota text)
    WITH (autovacuum_enabled = off)
""")
conn.execute("INSERT INTO cuentas SELECT g, 100, repeat('x', 50) FROM generate_series(1, 10000) g")
print(paginas("cuentas"))  # => 114
conn.execute("UPDATE cuentas SET saldo = saldo + 1")
print(paginas("cuentas"))  # => 228
print(filas("SELECT tuple_count, dead_tuple_count FROM pgstattuple('cuentas')"))  # => [(10000, 10000)]
```

La tabla ha doblado su tamaño con las mismas filas. `pgstattuple` lee cada página y cuenta: 10.000 tuplas vivas y 10.000 muertas. Ninguna versión nueva fue *HOT* (capítulo 16), porque las páginas estaban llenas. Para vigilar en producción, más baratos, están los contadores de `pg_stat_user_tables` (`pg_stat_force_next_flush()` envía ya los de esta sesión):

```python
conn.execute("SELECT pg_stat_force_next_flush()")
contadores = filas("""
    SELECT n_live_tup, n_dead_tup, n_tup_hot_upd
    FROM pg_stat_user_tables WHERE relid = 'cuentas'::regclass
""")
print(contadores)  # => [(10000, 10000, 0)]
```

`n_dead_tup` es lo que mira autovacuum. Las tuplas muertas ocupan páginas que los escaneos leen igual, entradas de índice y *buffer pool* (capítulo 3).

## Qué hace VACUUM, fase a fase

```python
informe = vacuum("cuentas")
print(informe[2])  # => pages: 0 removed, 228 remain, 228 scanned (100.00% of total), 0 eagerly scanned
print(informe[3])  # => tuples: 10000 removed, 10000 remain, 0 are dead but not yet removable
print(paginas("cuentas"))  # => 228
print(filas("SELECT dead_tuple_count, round(free_percent) FROM pgstattuple('cuentas')"))  # => [(0, 50.0)]
```

Las primeras líneas del informe, en una ejecución con PostgreSQL 19:

```text
vacuuming "c19.public.cuentas"
finished vacuuming "c19.public.cuentas": index scans: 1
pages: 0 removed, 228 remain, 228 scanned (100.00% of total), 0 eagerly scanned
tuples: 10000 removed, 10000 remain, 0 are dead but not yet removable
removable cutoff: 2888, which was 0 XIDs old when operation ended
visibility map: 228 pages set all-visible, 113 pages set all-frozen (0 were all-visible)
index scan needed: 114 pages from table (50.00% of total) had 10000 dead item identifiers removed
```

Son las fases del VACUUM normal (`src/backend/access/heap/vacuumlazy.c`):

1. **Recorre el *heap***, saltándose las páginas limpias según el *visibility map*, y hace *pruning* (capítulo 16): las tuplas muertas desaparecen y su puntero queda como `LP_DEAD`, con el identificador aún reservado. Apunta esos TID en memoria.
2. **Limpia los índices** (`index scans: 1`): recorre cada índice entero y borra las entradas que apuntan a esos TID. Si la memoria (`maintenance_work_mem`) se llena antes de terminar el *heap*, repite esta fase: `index scans: 3` es señal de que se queda corta.
3. **Vuelve al *heap*** y marca esos punteros como `LP_UNUSED`, ya reutilizables. Antes no podía, porque un índice aún apuntaba a ellos.
4. **Actualiza el *visibility map* y el *free space map*** (FSM, cuánto sitio libre hay en cada página) y, si las últimas páginas quedan vacías, **trunca** el fichero.

`removable cutoff` es el horizonte. Las 113 páginas *all-frozen* son las que quedaron vacías.

Lo que **no** ha pasado: la tabla sigue teniendo 228 páginas. VACUUM no devuelve espacio al sistema operativo (salvo el truncado final); lo deja libre **dentro** del fichero. La mitad de la tabla está vacía y lista para reutilizarse:

```python
conn.execute("UPDATE cuentas SET saldo = saldo + 1")
print(paginas("cuentas"))  # => 228
```

El segundo `UPDATE` ha escrito en los huecos: una tabla con escrituras constantes ocupa algo más que sus datos vivos, pero se estabiliza si VACUUM pasa a tiempo.

## El *visibility map*

El *visibility map* (el fichero `_vm` de la relación) guarda dos bits por página:

- ***all-visible***: todas sus tuplas son visibles para todas las transacciones. VACUUM puede saltarse la página y un *index-only scan* no necesita visitarla (capítulo 7).
- ***all-frozen***: además, todas están congeladas. Ni el VACUUM agresivo necesita leerla.

Cualquier modificación de una página borra sus bits. Hasta la 18, solo VACUUM los volvía a poner. En la 19, **un escaneo normal también puede marcar una página como *all-visible*** cuando, al hacer *pruning* durante la lectura, comprueba que todo es visible:

```python
conn.execute("CREATE TABLE historico (id int, dato text) WITH (autovacuum_enabled = off)")
conn.execute("INSERT INTO historico SELECT g, 'evento' FROM generate_series(1, 10000) g")
print(filas("SELECT all_visible FROM pg_visibility_map_summary('historico')"))  # => [(0,)]
conn.execute("SELECT count(*) FROM historico").fetchone()
visibles = filas("SELECT all_visible FROM pg_visibility_map_summary('historico')")[0][0]
print((visibles > 0) == ES_19)  # => True
```

En mis pruebas, la 19 marca 54 de las 55 páginas y la 18 ninguna: en tablas de solo inserción, los *index-only scans* funcionan antes. Todo esto es detalle de implementación, no del estándar SQL.

## Congelar: el *wraparound* de los XID de 32 bits

Los XID (capítulo 16) son de **32 bits**, también en la 19 (solo los miembros de *multixact* pasan a 64). PostgreSQL los compara en círculo: para cada XID, los 2.000 millones anteriores son pasado y los siguientes, futuro. Una tupla con `xmin = 100` que siguiera así cuando el contador ha dado media vuelta pasaría al futuro y **desaparecería** de las consultas. Un servidor con mucho tráfico da esa media vuelta en meses.

La solución es **congelar**: cuando una tupla es visible para todos y lo bastante vieja, VACUUM la marca como "más vieja que cualquier transacción". Desde la 9.4 no se cambia el `xmin`: se activan a la vez los bits `HEAP_XMIN_COMMITTED` y `HEAP_XMIN_INVALID` de `t_infomask` (0x0300, 768 en decimal). Antes, la tupla solo lleva el primero, el *hint bit* de «xmin confirmado» (256, capítulo 16):

```python
bloque = filas("SELECT (ctid::text::point)[0]::int FROM cuentas WHERE id = 1")[0][0]
pagina = f"get_raw_page('cuentas', {bloque})"
print(filas(f"SELECT t_infomask & 768 FROM heap_page_items({pagina}) WHERE t_xmin IS NOT NULL LIMIT 1"))  # => [(256,)]
vacuum("cuentas", "FREEZE")
print(filas(f"SELECT t_infomask & 768 FROM heap_page_items({pagina}) WHERE t_xmin IS NOT NULL LIMIT 1"))  # => [(768,)]
print(filas("SELECT all_visible = all_frozen FROM pg_visibility_map_summary('cuentas')"))  # => [(True,)]
print(filas("SELECT age(relfrozenxid) < 100 FROM pg_class WHERE oid = 'cuentas'::regclass"))  # => [(True,)]
```

`relfrozenxid` (en `pg_class`) garantiza que ninguna tupla sin congelar de la tabla es anterior a ese XID, y `datfrozenxid` (en `pg_database`) es el mínimo de la base de datos. `age(datfrozenxid)` es la cifra que hay que vigilar. Los umbrales por defecto, iguales en los dos servidores:

| Ajuste | Valor | Qué hace |
|---|---|---|
| `vacuum_freeze_min_age` | 50 millones | Edad a partir de la que un VACUUM congela una tupla |
| `vacuum_freeze_table_age` | 150 millones | VACUUM **agresivo**: lee también las páginas *all-visible* no congeladas |
| `autovacuum_freeze_max_age` | 200 millones | Autovacuum fuerza un VACUUM, aunque la tabla lo tenga desactivado |
| `vacuum_failsafe_age` | 1.600 millones | Emergencia: deja de limpiar índices y de frenarse, solo congela |

Si todo falla, el servidor avisa cuando faltan **100 millones** de XID (40 millones en la 18) y, con menos de **3 millones**, deja de asignarlos: solo admite lecturas hasta que un `VACUUM` normal de la base de datos adelante `datfrozenxid`, después de quitar lo que lo bloquea (sección "Lo que impide limpiar").

Desde la 18, la **congelación ansiosa** adelanta trabajo: los VACUUM normales congelan de paso algunas páginas *all-visible* (las `eagerly scanned` del informe).

## Autovacuum: cuándo y en qué orden

El lanzador de autovacuum elige una base de datos cada `autovacuum_naptime` (60 s) y arranca *workers* (`autovacuum_max_workers`, 3) que recorren sus tablas. Una tabla necesita VACUUM cuando sus tuplas muertas superan:

```text
umbral = mín(autovacuum_vacuum_max_threshold, autovacuum_vacuum_threshold
             + autovacuum_vacuum_scale_factor × reltuples) = mín(100.000.000, 50 + 0,2 × reltuples)
```

Con 1.000 millones de filas, el 20 % serían 200 millones de muertas: por eso la 18 añadió el techo. Aun así, lo habitual en tablas grandes o con mucho movimiento es ajustar esa tabla:

```python
conn.execute("ALTER TABLE cuentas SET (autovacuum_vacuum_scale_factor = 0.01, autovacuum_vacuum_threshold = 1000)")
print(filas("SELECT reloptions FROM pg_class WHERE oid = 'cuentas'::regclass"))  # => [(['autovacuum_enabled=off', 'autovacuum_vacuum_scale_factor=0.01', 'autovacuum_vacuum_threshold=1000'],)]
```

Hay más disparadores: **inserciones** (1.000 + 20 % de las filas no congeladas), para que las tablas de solo inserción congelen; **ANALYZE** (50 + 10 %, capítulo 11), y la edad por encima de `autovacuum_freeze_max_age`.

**Hasta la 18**, cada *worker* seguía el orden de `pg_class`, y una tabla al borde del *wraparound* podía esperar detrás de cien pequeñas. **La 19 ordena por puntuación**: un componente por motivo (edad de XID y de *multixact*, muertas, inserciones, ANALYZE), cada uno como cociente frente a su umbral y por un peso (`autovacuum_vacuum_score_weight` y compañía, 1 por defecto); gana el máximo. Lo enseña `pg_stat_autovacuum_scores`:

```python
if ES_19:
    conn.execute("SELECT pg_stat_force_next_flush()")  # vuelca antes los contadores pendientes
    conn.execute("ANALYZE cuentas")                    # y ANALYZE recalcula n_dead_tup
    conn.execute("UPDATE cuentas SET saldo = saldo + 1 WHERE id <= 2200")
    conn.execute("SELECT pg_stat_force_next_flush()")
    puntuacion = filas("""
        SELECT round(vacuum_score::numeric, 2), do_vacuum
        FROM pg_stat_autovacuum_scores WHERE relid = 'cuentas'::regclass
    """)
    print(puntuacion)  # => [(Decimal('2.00'), False)]
```

Con el umbral de la tabla (1.000 + 0,01 × 10.000 = 1.100), 2.200 muertas dan un 2: el doble del umbral. (El primer `pg_stat_force_next_flush()` no es decorativo: los contadores de cada sesión llegan a la memoria compartida con retraso, y si las 10.000 muertas del principio llegaran después del `ANALYZE`, se sumarían a la cuenta.) `do_vacuum` es `False` porque la tabla tiene autovacuum desactivado.

Además, cada *worker* se frena a propósito (duerme `autovacuum_vacuum_cost_delay`, 2 ms, cada `vacuum_cost_limit` puntos de coste), y en tablas grandes puede limpiar más despacio de lo que la aplicación ensucia.

## Lo que impide limpiar

El horizonte lo fija lo más viejo que siga vivo. Una segunda conexión deja una transacción a medias:

```python
otra = psycopg.connect(DSN19)  # sin autocommit: psycopg abre la transacción él solo
otra.execute("SELECT count(*) FROM cuentas").fetchone()
estado = "SELECT state, backend_xid IS NOT NULL, backend_xmin IS NOT NULL FROM pg_stat_activity WHERE pid = %s"
print(filas(estado, otra.info.backend_pid))  # => [('idle in transaction', False, False)]
conn.execute("UPDATE cuentas SET saldo = saldo + 1")
print(vacuum("cuentas")[3])  # => tuples: 10000 removed, 10000 remain, 0 are dead but not yet removable
```

Sorpresa: en *read committed*, una transacción que solo ha leído **no** bloquea VACUUM: cada sentencia suelta su *snapshot* al terminar (capítulo 17). Ahora haz que escriba:

```python
otra.execute("CREATE TABLE IF NOT EXISTS auditoria (id int)")
otra.execute("INSERT INTO auditoria VALUES (1)")
print(filas(estado, otra.info.backend_pid))  # => [('idle in transaction', True, False)]
conn.execute("UPDATE cuentas SET saldo = saldo + 1")
print(vacuum("cuentas")[3])  # => tuples: 0 removed, 20000 remain, 10000 are dead but not yet removable
otra.rollback()
print(vacuum("cuentas")[3])  # => tuples: 10000 removed, 10000 remain, 0 are dead but not yet removable
```

Al escribir, la transacción recibe un XID (`backend_xid`) y, mientras siga abierta, no se puede descartar nada borrado desde que lo recibió, en **ninguna** tabla de la base de datos, no solo en las que tocó. El `rollback` libera el horizonte. Con *repeatable read* o *serializable* basta con leer: el *snapshot* dura toda la transacción y la sesión muestra `backend_xmin` (lo comprobarás en el ejercicio 2).

```python
otra.close()
```

Los sospechosos habituales:

- **Transacciones largas o abandonadas** (`idle in transaction`, un `pg_dump`, capítulo 25): búscalas por `backend_xid` y `backend_xmin` en `pg_stat_activity` y ponles límite con `idle_in_transaction_session_timeout` (capítulo 21), desactivado por defecto.
- ***Slots* de replicación** inactivos (`pg_replication_slots`, columnas `xmin` y `catalog_xmin`; capítulo 22).
- **Transacciones preparadas** olvidadas (`pg_prepared_xacts`).
- **Consultas largas en una réplica con `hot_standby_feedback = on`**.

La línea `removable cutoff: …, which was N XIDs old` del informe lo dice desde el otro lado: si N es enorme, algo retiene el horizonte.

## *Bloat*: medirlo y quitárselo de encima

*Bloat* es el espacio que sobra respecto a los datos vivos. Un poco es sano (el hueco que reutilizan los `UPDATE`); mucho son páginas de más en cada escaneo. El caso típico, borrar casi todo:

```python
conn.execute("""
    CREATE TABLE pedidos (id int PRIMARY KEY, estado text, datos text)
    WITH (autovacuum_enabled = off)
""")
conn.execute("INSERT INTO pedidos SELECT g, 'nuevo', repeat('p', 100) FROM generate_series(1, 20000) g")
conn.execute("DELETE FROM pedidos WHERE id % 10 <> 0")
vacuum("pedidos")
print(paginas("pedidos"))  # => 345
print(filas("SELECT tuple_count, round(free_percent) FROM pgstattuple('pedidos')"))  # => [(2000, 87.0)]
print(filas("SELECT leaf_pages, round(avg_leaf_density) FROM pgstatindex('pedidos_pkey')"))  # => [(55, 9.0)]
```

2.000 filas en 345 páginas, casi un 90 % libre: cada página conserva una fila de cada diez y no hay nada que truncar. El índice, igual: 55 hojas al 9 %, porque VACUUM recicla las hojas vacías pero no junta las medio llenas. El truncado sí funciona si lo borrado está al final:

```python
conn.execute("CREATE TABLE eventos (id int, dato text) WITH (autovacuum_enabled = off)")
conn.execute("INSERT INTO eventos SELECT g, repeat('e', 100) FROM generate_series(1, 20000) g")
conn.execute("DELETE FROM eventos WHERE id > 10000")
informe = vacuum("eventos")
print(informe[1])  # => table "eventos": truncated 345 to 173 pages
print(informe[3])  # => pages: 172 removed, 173 remain, 345 scanned (100.00% of total), 0 eagerly scanned
```

Para truncar, VACUUM toma un `ACCESS EXCLUSIVE` breve (se desactiva con `vacuum_truncate = off`). En tablas enormes, `pgstattuple_approx` es más barato: se salta las páginas *all-visible* y estima su hueco con el FSM.

## `VACUUM FULL` y `REPACK`

Para devolver espacio al sistema operativo hay que **reescribir** la tabla en un fichero nuevo. Es `VACUUM FULL`:

```python
antes = filas("SELECT pg_relation_filenode('pedidos')")[0][0]
conn.execute("VACUUM FULL pedidos")
print(paginas("pedidos"))  # => 35
print(filas("SELECT pg_relation_filenode('pedidos')")[0][0] != antes)  # => True
print(filas("SELECT leaf_pages, round(avg_leaf_density) FROM pgstatindex('pedidos_pkey')"))  # => [(6, 82.0)]
```

De 345 páginas a 35, con otro *relfilenode* (capítulo 2) y el índice reconstruido. El precio, un **`ACCESS EXCLUSIVE`** durante toda la reescritura: basta una transacción que lea para que tenga que esperar:

```python
lector = psycopg.connect(DSN19)
lector.execute("SELECT count(*) FROM pedidos").fetchone()  # ACCESS SHARE hasta el final
conn.execute("SET lock_timeout = '200ms'")
try:
    conn.execute("VACUUM FULL pedidos")
except psycopg.errors.LockNotAvailable as error:
    print(type(error).__name__)  # => LockNotAvailable
conn.execute("RESET lock_timeout")
lector.rollback()
lector.close()
```

Y lo que llega detrás espera tras él (capítulo 18): en producción, `lock_timeout` siempre.

La 19 trae **`REPACK`**, que sustituye a `VACUUM FULL` y a `CLUSTER` (`REPACK tabla USING INDEX indice` ordena por el índice). Las órdenes antiguas siguen funcionando, ya como `REPACK` por dentro. La novedad es `REPACK (CONCURRENTLY)`: copia con `SHARE UPDATE EXCLUSIVE`, que deja leer y escribir, recoge con decodificación lógica los cambios que llegan mientras tanto y solo toma `ACCESS EXCLUSIVE` un momento al final. La 18 no la entiende (`syntax error at or near "REPACK"`), así que va como fragmento, con la salida real de la 19 sobre `pedidos` antes del `VACUUM FULL`:

```py
avisos.clear()
conn.execute("REPACK (VERBOSE) pedidos")
print("\n".join(avisos))
print(paginas("pedidos"))
avisos.clear()
conn.execute("REPACK (CONCURRENTLY, VERBOSE) pedidos")
print("\n".join(avisos))
```

```text
repacking "public.pedidos" in physical order
"public.pedidos": found 0 removable, 2000 nonremovable row versions in 345 pages
35
repacking "public.pedidos" in physical order
"public.pedidos": found 0 removable, 2000 nonremovable row versions in 35 pages
```

Según la documentación, `CONCURRENTLY` exige clave primaria (o *replica identity* con índice), no vale para tablas `UNLOGGED` ni particionadas, no va dentro de una transacción y gasta un *slot* de `max_repack_replication_slots` (5 por defecto en los servidores del libro). Y **no es segura con MVCC**: una transacción con un *snapshot* anterior verá la tabla vacía. Antes de la 19 hacía falta la extensión externa `pg_repack`.

Con todo, **compactar es un parche**: si una tabla se hincha una y otra vez, el problema es lo que impide limpiar o un autovacuum que no llega.

## VACUUM en tu día a día

- **Tablas cola** (`FOR UPDATE SKIP LOCKED`, capítulo 18): insertan, actualizan y borran sin parar, y cada `SELECT … LIMIT 1` recorre entradas muertas del índice antes de encontrar una viva. Necesitan un autovacuum agresivo propio.
- **Cambios masivos**: un `UPDATE` de 50 millones de filas duplica la tabla. Por lotes, también en las migraciones de datos (capítulo 22 de *SQLAlchemy y Pydantic*, capítulo 13 de *Django por dentro*). Para purgas por fecha, particiones (capítulo 24).
- **Sesiones abiertas**: una sesión de FastAPI que escribe y luego espera a otra API (capítulo 23 de *FastAPI por dentro*) retiene el horizonte de toda la base de datos.

```python
conn.close()
admin.execute(f"DROP DATABASE {BASE} WITH (FORCE)")
admin.close()
```

## Resumen

- VACUUM borra las versiones muertas que ya no ve nadie (*heap*, índices, punteros) y actualiza el *visibility map* y el FSM, pero no devuelve el espacio al sistema operativo salvo truncando el final.
- El *visibility map* marca páginas *all-visible* y *all-frozen*; en la 19, también los escaneos normales marcan *all-visible*.
- Los XID siguen siendo de 32 bits: hay que congelar. Vigila `age(datfrozenxid)`.
- Autovacuum dispara por muertas (`50 + 20 %`, con techo desde la 18), inserciones, ANALYZE y edad; la 19 ordena por puntuación.
- Impiden limpiar las transacciones con XID o con *snapshot* (en *read committed*, solo leer no retiene), los *slots* y las transacciones preparadas.
- `pgstattuple` mide el *bloat*; `VACUUM FULL` lo quita bloqueándolo todo; `REPACK (CONCURRENTLY)` (19) solo bloquea un instante.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Tras un <code>DELETE</code> del 90 % de una tabla y un VACUUM, la tabla ocupa lo mismo. ¿Ha fallado VACUUM?</summary>

No. Ha borrado las tuplas muertas y sus entradas de índice, ha marcado los punteros como `LP_UNUSED` y ha anotado el hueco en el FSM. Lo que no hace es mover filas entre páginas: si en cada página queda alguna viva, ninguna queda vacía y no hay nada que truncar. El espacio está libre **dentro** del fichero para los `INSERT` y `UPDATE` siguientes, como el segundo `UPDATE` de `cuentas`. Si no se va a reutilizar, hay que reescribir (`VACUUM FULL`, o `REPACK (CONCURRENTLY)` en la 19). Y si el borrado es por fecha, la próxima vez, particiones (capítulo 24).
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una consulta que liste las sesiones que retienen el horizonte de VACUUM, la más antigua primero, y pruébala con una conexión en <em>repeatable read</em>.</summary>

Se retiene de dos formas: con un XID asignado (`backend_xid`) o con un *snapshot* vivo (`backend_xmin`). `greatest` ignora los `NULL`, así que vale para los dos casos, y hay que excluir la propia sesión, que tiene `backend_xmin` mientras ejecuta la consulta:

```sql
SELECT pid, datname, state,
       greatest(age(backend_xid), age(backend_xmin)) AS edad_xid,
       now() - xact_start AS duracion
FROM pg_stat_activity
WHERE (backend_xid IS NOT NULL OR backend_xmin IS NOT NULL)
  AND pid <> pg_backend_pid()
ORDER BY edad_xid DESC;
```

Una conexión con `isolation_level = REPEATABLE_READ` que hace un `SELECT` aparece con `backend_xmin` y sin `backend_xid`; una en *read committed* que solo leyó, no aparece. Completa la alerta con `pg_replication_slots` y `pg_prepared_xacts`, que no salen en `pg_stat_activity`, y fíjate en `datname`: solo las sesiones de tu base de datos retienen tus tablas.
</details>

<details class="ej" markdown="1">
<summary>3. La tabla <code>tareas</code> de una cola (5.000 filas vivas) ocupa 3 GB y su <code>SELECT … FOR UPDATE SKIP LOCKED LIMIT 1</code> tarda 200 ms, aunque autovacuum pasó hace diez minutos. ¿Qué miras y qué cambias?</summary>

Que autovacuum pasara no significa que limpiara. En su informe (`log_autovacuum_min_duration` o `VACUUM (VERBOSE) tareas`), un `are dead but not yet removable` grande con un `removable cutoff` de muchos XID de antigüedad indica que algo retiene el horizonte: búscalo con la consulta del ejercicio 2. Hasta quitarlo, ningún ajuste sirve.

Si nada retiene, la tabla se ensucia más deprisa de lo que se limpia: `ALTER TABLE tareas SET (autovacuum_vacuum_scale_factor = 0, autovacuum_vacuum_threshold = 1000, autovacuum_vacuum_cost_delay = 0)`, y en la 19 comprueba en `pg_stat_autovacuum_scores` que sube en la cola. Para recuperar los 3 GB, `REPACK (CONCURRENTLY) tareas`. Y para que no se repita: un índice parcial sobre las pendientes (capítulo 7), las terminadas fuera de la tabla e `idle_in_transaction_session_timeout` en el rol de la aplicación.
</details>
