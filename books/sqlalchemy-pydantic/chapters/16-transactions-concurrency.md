# Transacciones y concurrencia desde el ORM

Un endpoint que resta dinero de una cuenta funciona perfectamente en tus tests y en local. En producción, con dos réplicas y unos cuantos usuarios a la vez, el saldo final no cuadra: dos peticiones leyeron 100, una restó 10 y otra 20, y la cuenta acabó en 80 en lugar de 70. No hay ninguna excepción ni ningún log: solo un número equivocado. Es la **actualización perdida**, y el ORM la favorece, porque su forma natural de trabajar (cargar un objeto, cambiarlo en Python, hacer `commit`) es justo «leer, modificar, escribir».

En este capítulo vas a ver las transacciones de la `Session` (*autobegin*, `rollback`, *savepoints*), el aislamiento desde el ORM, tres defensas contra la actualización perdida (sentencia atómica, `version_id_col` y `with_for_update`) y cómo reintentar los errores de serialización. Lo que solo existe en PostgreSQL lo he ejecutado a mano contra un PostgreSQL 18.7 con psycopg 3, y la salida es la real. Cómo implementa el motor el aislamiento (MVCC, bloqueos) es tema de *Bases de datos relacionales por dentro*.

## La transacción de la sesión

En el capítulo 11 viste que una `Connection` de Core empieza una transacción en cuanto la usas (*autobegin*). La `Session` hace lo mismo un nivel más arriba: la primera operación que necesita la base de datos crea un `SessionTransaction` (en `orm/session.py`), que pide una conexión al *engine* y empieza su transacción. `commit()` hace *flush*, confirma y deja la sesión sin transacción hasta la siguiente operación.

```python
from sqlalchemy import CheckConstraint, create_engine, event, inspect, select
from sqlalchemy.exc import IntegrityError, InvalidRequestError, PendingRollbackError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

class Base(DeclarativeBase):
    pass

class Cuenta(Base):
    __tablename__ = "cuentas"
    id: Mapped[int] = mapped_column(primary_key=True)
    titular: Mapped[str] = mapped_column(unique=True)
    saldo: Mapped[int] = mapped_column(CheckConstraint("saldo >= 0"))

engine = create_engine("sqlite:///capitulo16.db")  # fichero: varias conexiones de verdad
Base.metadata.create_all(engine)

log = []

@event.listens_for(engine, "before_cursor_execute")
def sentencia(conn, cursor, statement, params, context, executemany):
    log.append(statement.split()[0])

for nombre in ("begin", "commit", "rollback"):
    event.listen(engine, nombre, lambda conn, _n=nombre: log.append(_n.upper()))

Sesion = sessionmaker(engine)
with Sesion.begin() as s:
    s.add_all([Cuenta(titular="Ana", saldo=100), Cuenta(titular="Bea", saldo=50)])
print(log)  # => ['BEGIN', 'INSERT', 'INSERT', 'COMMIT']
```

`sessionmaker.begin()` es la forma corta de `with Sesion() as s, s.begin():`: `commit` si el bloque termina bien, `rollback` si sale una excepción, y cierre. La transacción tiene un principio y un final visibles en el código. Dos reglas del *autobegin*:

```python
with Sesion() as s:
    s.get(Cuenta, 1)          # autobegin: ya hay transacción
    try:
        s.begin()
    except InvalidRequestError as e:
        print(e)  # => A transaction is already begun on this Session.

with Session(engine, autobegin=False) as s:
    try:
        s.get(Cuenta, 1)
    except InvalidRequestError as e:
        print(str(e)[:37])  # => Autobegin is disabled on this Session
```

`s.begin()` solo vale antes de tocar la base de datos; `autobegin=False` exige transacciones explícitas y delata consultas fuera de sitio. Y `rollback` también **devuelve los objetos a su estado de antes**:

```python
with Sesion() as s:
    ana = s.get(Cuenta, 1)
    ana.saldo = 5
    nueva = Cuenta(titular="Carla", saldo=1)
    s.add(nueva)
    s.flush()
    s.rollback()
    print(inspect(ana).expired, ana.saldo)  # => True 100
    print(inspect(nueva).transient, inspect(nueva).key)  # => True None
```

`ana` queda expirada y relee el 100. `nueva`, insertada en el *flush*, vuelve a ser *transient* y pierde su *identity key*, aunque el atributo `id` conserve el valor que le dio el `INSERT` (de las dos cosas se encarga `SessionTransaction._restore_snapshot`).

## Cuando falla el *flush*: `PendingRollbackError`

Si un *flush* falla a mitad (una restricción `UNIQUE`, un `CHECK`), la sesión hace `rollback` de la transacción de la base de datos, pero **no** vuelve a empezar sola:

```python
with Sesion() as s:
    s.add(Cuenta(titular="Ana", saldo=1))
    try:
        s.flush()
    except IntegrityError as e:
        print(e.orig)  # => UNIQUE constraint failed: cuentas.titular
    try:
        s.scalar(select(Cuenta.saldo).where(Cuenta.id == 1))
    except PendingRollbackError as e:
        print(str(e)[:51])  # => This Session's transaction has been rolled back due
    s.rollback()
    print(s.scalar(select(Cuenta.saldo).where(Cuenta.id == 1)))  # => 100
```

¿Por qué a mano? Porque lo hecho antes del error ya no existe. Si el código siguiera, mezclaría «la mitad de antes, perdida» con «lo de después, guardado». La sesión se niega hasta que reconozcas que la transacción terminó. (En PostgreSQL, además, una transacción con error queda abortada en el servidor: `current transaction is aborted, commands ignored until end of transaction block`.) En FastAPI, ese `rollback` va en la dependencia con `yield` (capítulo 13 de *FastAPI por dentro*).

## *Savepoints* con `begin_nested`

A veces quieres que un fallo deshaga **un trozo** de la transacción, no toda. Para eso existen los *savepoints*: puntos dentro de una transacción a los que se puede volver. `Session.begin_nested()` emite `SAVEPOINT` y devuelve un `SessionTransaction` anidado; usado como gestor de contexto, hace `RELEASE SAVEPOINT` si el bloque va bien y `ROLLBACK TO SAVEPOINT` si sale una excepción, que luego se propaga.

El caso típico es importar datos fila a fila y apartar las que fallan:

```python
filas = [("Dani", 10), ("Ana", 3), ("Eva", -5), ("Fran", 7)]
rechazadas = []
log.clear()
with Sesion.begin() as s:
    for titular, saldo in filas:
        try:
            with s.begin_nested():
                s.add(Cuenta(titular=titular, saldo=saldo))
        except IntegrityError as e:
            rechazadas.append((titular, str(e.orig)))
print(rechazadas)  # => [('Ana', 'UNIQUE constraint failed: cuentas.titular'), ('Eva', 'CHECK constraint failed: saldo >= 0')]
print(log.count("SAVEPOINT"), log.count("ROLLBACK"), log.count("RELEASE"))  # => 4 2 2
```

Al salir de cada bloque, el *flush* inserta la cuenta: si la base de datos la rechaza, solo se deshace ese *savepoint* (y se expiran los objetos cambiados dentro) y la transacción sigue sana. No abuses: en PostgreSQL cada *savepoint* es una subtransacción, y para millones de filas es mejor validar antes e insertar en bloque (capítulo 19). Los *savepoints* son también la base de los tests con transacción externa (capítulo 24 de *FastAPI por dentro* y capítulo 23).

## Niveles de aislamiento desde el ORM

El nivel de aislamiento decide qué ves de las transacciones ajenas. PostgreSQL usa `READ COMMITTED` por defecto: cada **sentencia** ve lo confirmado hasta que empieza. Con `REPEATABLE READ`, la **transacción** entera ve una foto tomada en su primera consulta. `SERIALIZABLE` garantiza además que el resultado equivale a ejecutarlas una detrás de otra. SQLite serializa las escrituras con un bloqueo de toda la base de datos. El nivel es una propiedad de la **conexión** (capítulo 11); desde el ORM hay cuatro formas de fijarlo:

```py
# 1. Para todo el engine
engine = create_engine(URL, isolation_level="REPEATABLE READ")

# 2. Una copia del engine con otra opción (comparte el pool)
SesionRR = sessionmaker(pg.execution_options(isolation_level="REPEATABLE READ"))

# 3. Para una sesión (opciones de ejecución de Session, nuevas en la 2.1)
with Session(pg, execution_options={"isolation_level": "SERIALIZABLE"}) as s:
    print(s.scalar(text("SHOW transaction_isolation")))

# 4. Para una transacción concreta, antes de la primera consulta
with Session(pg) as s:
    s.connection(execution_options={"isolation_level": "REPEATABLE READ"})
    print(s.scalar(text("SHOW transaction_isolation")))
```

```text
serializable
repeatable read
```

La forma 3 funciona porque `SessionTransaction._connection_for_bind` aplica a la conexión las `execution_options` de la sesión. La 4 tiene trampa: si la sesión ya tiene conexión, solo sale un aviso (`SAWarning: Connection is already established for the given bind; execution_options ignored`) y tu código sigue en el nivel anterior. Al volver al pool, la conexión recupera el nivel por defecto.

## La actualización perdida y la sentencia atómica

Con dos sesiones sobre SQLite se reproduce el problema del principio, sin hilos: basta con intercalar los pasos.

```python
with Sesion() as a, Sesion() as b:
    cuenta_a = a.get(Cuenta, 1)   # A lee 100
    cuenta_b = b.get(Cuenta, 1)   # B lee 100
    cuenta_b.saldo -= 10
    b.commit()                    # B escribe 90
    cuenta_a.saldo -= 20
    a.commit()                    # A escribe 80, calculado con su 100
with Sesion() as s:
    print(s.get(Cuenta, 1).saldo)  # => 80
```

El `UPDATE` que emite el ORM es `UPDATE cuentas SET saldo=? WHERE cuentas.id = ?` con el valor **calculado en Python**. Ninguna base de datos puede saber que ese 80 se calculó a partir de un dato viejo. En PostgreSQL, con `READ COMMITTED`, pasa igual; y con hilos de verdad es peor. Cuatro hilos, cincuenta ingresos de 1 € cada uno:

```py
def leer_modificar_escribir():
    for _ in range(50):
        with SesionPG.begin() as s:
            c = s.get(CuentaPG, 1)
            c.saldo += 1

def ingresar_atomico():
    for _ in range(50):
        with SesionPG.begin() as s:
            s.execute(update(CuentaPG).where(CuentaPG.id == 1).values(saldo=CuentaPG.saldo + 1))

for trabajo in (leer_modificar_escribir, ingresar_atomico):
    reiniciar(0)
    hilos = [threading.Thread(target=trabajo) for _ in range(4)]
    for h in hilos: h.start()
    for h in hilos: h.join()
    with SesionPG() as s:
        print(trabajo.__name__, s.get(CuentaPG, 1).saldo)
```

```text
leer_modificar_escribir 50
ingresar_atomico 200
```

De 200 ingresos se perdieron 150 (en tres ejecuciones, siempre 50): mientras un hilo tiene la fila bloqueada por su `UPDATE`, los demás ya han leído el valor viejo y esperan para escribir encima.

La segunda función es la **primera defensa**: que calcule la base de datos. `saldo = saldo + 1` se evalúa con el valor actual de la fila, bajo su bloqueo. Desde el ORM también puedes asignar una expresión, `cuenta.saldo = Cuenta.saldo - 20`: el *flush* emite `SET saldo=(cuentas.saldo - ?)` y deja el atributo expirado. Una regla como «no bajar de cero» cabe en el `WHERE` o en un `CHECK`. Cuando la decisión necesita más lógica, hay que bloquear.

## Bloqueo optimista: `version_id_col`

El bloqueo optimista no bloquea nada: supone que los conflictos son raros y los **detecta** al escribir. Cada fila lleva un número de versión; cada `UPDATE` exige que la versión sea la que leíste y la incrementa. Si otro llegó antes, el `UPDATE` no encuentra la fila y falla. En SQLAlchemy se activa con `version_id_col` en `__mapper_args__`:

```python
from sqlalchemy.orm.exc import StaleDataError

class CuentaV(Base):
    __tablename__ = "cuentas_v"
    id: Mapped[int] = mapped_column(primary_key=True)
    saldo: Mapped[int]
    version: Mapped[int] = mapped_column(default=1)
    __mapper_args__ = {"version_id_col": version}

Base.metadata.create_all(engine)
with Sesion.begin() as s:
    s.add(CuentaV(id=1, saldo=100))

sql = []
event.listen(engine, "before_cursor_execute", lambda c, cur, st, p, *a: sql.append((st, p)))

with Sesion() as a, Sesion() as b:
    va = a.get(CuentaV, 1)
    vb = b.get(CuentaV, 1)
    vb.saldo -= 10
    b.commit()
    print(sql[-1][0])  # => UPDATE cuentas_v SET saldo=?, version=? WHERE cuentas_v.id = ? AND cuentas_v.version = ?
    print(sql[-1][1])  # => (90, 2, 1, 1)
    va.saldo -= 20
    try:
        a.commit()
    except StaleDataError as e:
        print(e)  # => UPDATE statement on table 'cuentas_v' expected to update 1 row(s); 0 were matched.
        a.rollback()
    print(va.saldo, va.version)  # => 90 2
```

El mecanismo está en `persistence.py`. Al construir el `UPDATE`, el mapper añade `AND version = <versión leída>` y pone `version = versión + 1` (con `version_id_generator`, que por defecto suma uno). Después compara el número de filas afectadas (`rowcount`) con las esperadas y, si no coinciden, lanza `StaleDataError`. Lo mismo vale para los `DELETE`. Tras el `rollback`, el objeto se relee y ya trae la versión 2 y el saldo 90: puedes volver a aplicar la operación sobre datos frescos.

No hay esperas, funciona en cualquier base de datos y protege también entre peticiones HTTP: si envías `version` al cliente y la exiges en el `PUT`, la segunda persona que edita el mismo formulario recibe un 409 en lugar de pisar a la primera. Con mucha contención sobre la misma fila, en cambio, los conflictos son constantes. (Con `version_id_generator=False` la versión la genera el servidor; la documentación muestra cómo usar `xmin` en PostgreSQL.)

## Bloqueo pesimista: `with_for_update`

El bloqueo pesimista impide el conflicto: bloqueas la fila al leerla y nadie más puede bloquearla ni modificarla hasta que termines. Es `SELECT ... FOR UPDATE`: `with_for_update()` en el `select`, o `with_for_update=True` en `Session.get` y `Session.refresh`. Compilado para PostgreSQL sin servidor:

```python
from sqlalchemy.dialects import postgresql, sqlite

pgd = postgresql.dialect()
def pg_sql(stmt):
    return " ".join(str(stmt.compile(dialect=pgd)).split())

q = select(Cuenta.id).where(Cuenta.id == 1)
print(pg_sql(q.with_for_update()))  # => SELECT cuentas.id FROM cuentas WHERE cuentas.id = %(id_1)s::INTEGER FOR UPDATE
print(pg_sql(q.with_for_update(nowait=True)).split("INTEGER ")[1])  # => FOR UPDATE NOWAIT
print(pg_sql(q.with_for_update(skip_locked=True)).split("INTEGER ")[1])  # => FOR UPDATE SKIP LOCKED
print(pg_sql(q.with_for_update(read=True)).split("INTEGER ")[1])  # => FOR SHARE
print(pg_sql(q.with_for_update(key_share=True)).split("INTEGER ")[1])  # => FOR NO KEY UPDATE
print("FOR UPDATE" in str(q.with_for_update().compile(dialect=sqlite.dialect())))  # => False
```

La última línea es importante para los tests: SQLite **no tiene** `FOR UPDATE` y el compilador lo omite sin avisar. Un test sobre SQLite pasa aunque tu bloqueo no sirva de nada; la concurrencia hay que probarla contra el motor real (capítulo 23).

Con PostgreSQL y dos hilos, A bloquea, se toma medio segundo y resta 20; B intenta bloquear 0,1 s después:

```py
def retirar(quien, cantidad, pausa):
    with SesionPG.begin() as s:
        c = s.scalars(select(CuentaPG).where(CuentaPG.id == 1).with_for_update()).one()
        traza.append(f"{time.perf_counter() - t0:.1f}s {quien} lee {c.saldo}")
        time.sleep(pausa)
        c.saldo -= cantidad
    traza.append(f"{time.perf_counter() - t0:.1f}s {quien} confirma")
```

```text
0.0s A lee 100
0.5s A confirma
0.5s B lee 80
0.5s B confirma
```

B se queda esperando en su `SELECT` hasta que A confirma, y entonces lee el 80: no hay actualización perdida (saldo final, 70). Las variantes cambian qué pasa cuando la fila está ocupada:

- `nowait=True`: falla en el acto en lugar de esperar.
- `skip_locked=True`: salta las filas bloqueadas; es la base de una cola de trabajos (ejercicio 3).
- `read=True` (`FOR SHARE`): bloqueo compartido; nadie puede modificar.
- `key_share=True` (`FOR NO KEY UPDATE`): no bloquea a quien inserta filas que apuntan a esta por clave foránea; basta si no cambias la clave.

El error de `NOWAIT` con psycopg 3:

```py
with SesionPG() as s1, SesionPG() as s2:
    s1.scalars(select(CuentaPG).where(CuentaPG.id == 1).with_for_update()).one()
    try:
        s2.scalars(select(CuentaPG).where(CuentaPG.id == 1).with_for_update(nowait=True)).one()
    except OperationalError as e:
        print(type(e.orig).__name__, e.orig.sqlstate, e.orig)
```

```text
LockNotAvailable 55P03 could not obtain lock on row in relation "c16_cuentas"
```

Y ahora la trampa que adelantó el capítulo 15. Si el objeto **ya estaba en el mapa de identidad**, `with_for_update` bloquea la fila, pero el cargador no sobrescribe los atributos del objeto existente:

```py
with SesionPG() as s1, SesionPG() as s2:
    c = s1.get(CuentaPG, 1)                        # saldo 100, sin bloqueo
    with s2.begin():
        s2.get(CuentaPG, 1).saldo = 90             # otro cambia la fila
    q = select(CuentaPG).where(CuentaPG.id == 1).with_for_update()
    print(s1.scalars(q).one().saldo)
    print(s1.scalars(q.execution_options(populate_existing=True)).one().saldo)
```

```text
100
90
```

Tienes el bloqueo y un saldo viejo: la actualización perdida vuelve por la puerta de atrás. En mis pruebas, `s1.get(CuentaPG, 1, with_for_update=True)` se comporta igual: emite el `SELECT ... FOR UPDATE` (no se fía del mapa), pero no refresca el objeto. La regla es **bloquear siempre con `populate_existing=True`** (o con `refresh(obj, with_for_update=True)`), o bloquear en la primera lectura de la transacción.

Interbloqueos: si A bloquea la cuenta 1 y luego la 2, y B al revés, PostgreSQL aborta una con `deadlock_detected` (`40P01`). Bloquea siempre en el mismo orden (`ORDER BY id`), como hace el *flush* (capítulo 15).

## Errores de serialización y reintentos

Con `REPEATABLE READ`, PostgreSQL no deja que escribas sobre una fila que otra transacción cambió después de tu foto. En lugar de una actualización perdida, obtienes un error:

```py
RR = sessionmaker(pg.execution_options(isolation_level="REPEATABLE READ"))
with RR() as s1, RR() as s2:
    c1 = s1.get(CuentaPG, 1)
    c2 = s2.get(CuentaPG, 1)
    c2.saldo -= 10
    s2.commit()
    c1.saldo -= 20
    try:
        s1.commit()
    except OperationalError as e:
        print(type(e.orig).__name__, e.orig.sqlstate, e.orig)
```

```text
SerializationFailure 40001 could not serialize access due to concurrent update
```

`REPEATABLE READ` no lo detecta todo. El ejemplo clásico es el *write skew*: dos médicos de guardia; cada uno comprueba que queda al menos otro y se da de baja. Cada transacción lee las dos filas, pero **escribe una distinta**, así que no hay conflicto de escritura:

```py
for s, yo in ((s1, 1), (s2, 2)):
    quedan = s.scalar(select(func.count()).where(Guardia.de_guardia))
    if quedan >= 2:
        s.get(Guardia, yo).de_guardia = False
s1.commit()
s2.commit()
```

```text
REPEATABLE READ de guardia: 0
SERIALIZABLE -> SerializationFailure 40001
SERIALIZABLE de guardia: 1
```

Con `REPEATABLE READ` se quedan sin nadie de guardia. Con `SERIALIZABLE`, PostgreSQL detecta la dependencia y aborta una: `could not serialize access due to read/write dependencies among transactions`, con la pista `The transaction might succeed if retried`. Esa es la clave: en estos niveles, **los errores de serialización son parte del funcionamiento normal**, y se responden repitiendo la transacción entera con datos frescos:

```py
import random

REINTENTABLES = {"40001", "40P01"}  # serialization_failure, deadlock_detected

def en_transaccion(fabrica, trabajo, intentos=5, base=0.01):
    for intento in range(1, intentos + 1):
        try:
            with fabrica.begin() as s:
                return trabajo(s)
        except DBAPIError as e:
            codigo = getattr(e.orig, "sqlstate", None)
            if codigo not in REINTENTABLES or intento == intentos:
                raise
            time.sleep(random.uniform(0, base * 2**intento))
```

Con cuatro hilos haciendo 50 ingresos cada uno en `REPEATABLE READ` mediante `en_transaccion(RR, ingresar, intentos=10)`:

```text
saldo: 200 intentos: 223
```

Llegan los 200 ingresos, con 23 repeticiones (cambia en cada ejecución). Lo que importa:

- Se repite **la transacción completa** con una sesión nueva, lecturas incluidas: por eso `trabajo` recibe la sesión.
- Se distingue por `sqlstate`, no por el texto. Con psycopg 3, `e.orig` es `psycopg.errors.SerializationFailure`, envuelta en `OperationalError`; con drivers asíncronos, en la 2.1 está también en `e.driver_exception` (capítulo 20).
- Espera exponencial con azar (*jitter*) y un límite: mejor un 503 que reintentar sin fin.
- Nada de efectos externos dentro (correos, APIs): se repetirían. Van después del `commit`.

¿Qué defensa elegir? La sentencia atómica, si el cálculo cabe en SQL. El bloqueo optimista, para ediciones de usuarios y cuando los conflictos son raros. `FOR UPDATE`, para secciones cortas con mucha contención sobre pocas filas, siempre con `populate_existing` y en orden. `SERIALIZABLE` con reintentos, cuando las reglas abarcan varias filas (como las guardias) y no quieres razonar sobre cada bloqueo.

## Resumen

- *Autobegin*; `sessionmaker.begin()` para bloques con `commit`/`rollback` automáticos. `rollback` expira los objetos y devuelve los nuevos a *transient*. Tras un fallo en el *flush*, `rollback()` explícito (`PendingRollbackError`).
- `begin_nested()` usa *savepoints* para deshacer solo un trozo.
- El aislamiento se fija en la conexión: engine, `execution_options`, `Session(execution_options=...)` (2.1) o `session.connection(...)` antes de la primera consulta (después, solo avisa).
- El patrón del ORM «leer, modificar, escribir» provoca actualizaciones perdidas en `READ COMMITTED`. Primera defensa: `UPDATE ... SET x = x + 1`.
- `version_id_col` añade `AND version = ?` y lanza `StaleDataError` si no actualiza ninguna fila; sirve también entre peticiones HTTP.
- `with_for_update()` bloquea (`NOWAIT`, `SKIP LOCKED`, `FOR SHARE`, `FOR NO KEY UPDATE`), no existe en SQLite y, sobre objetos ya cargados, necesita `populate_existing=True`.
- Con `REPEATABLE READ` o `SERIALIZABLE`, los errores `40001` (y los `40P01`) se resuelven repitiendo la transacción entera, con espera exponencial, límite y sin efectos externos dentro.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero propone evitar la actualización perdida pasando la sesión a `REPEATABLE READ` «y listo», sin tocar más código. ¿Qué gana, qué nuevo problema introduce y qué falta?</summary>

Gana que la actualización perdida ya no es silenciosa: si otra transacción cambió la fila después de tu foto, tu `UPDATE` falla con `SerializationFailure` (`40001`) en lugar de escribir encima, como en el ejemplo de este capítulo.

El problema nuevo: esas peticiones ahora fallan, y sin más código llegan al usuario como 500. Falta **reintentar** la transacción completa ante `40001` (y `40P01`), con sesión nueva, espera exponencial, límite y sin efectos externos dentro. Y `REPEATABLE READ` no evita el *write skew*: si la regla abarca varias filas, hace falta `SERIALIZABLE` (con reintentos) o un bloqueo explícito.
</details>

<details class="ej" markdown="1">
<summary>2. Implementa `transferir(s, origen, destino, importe)` con `version_id_col` sobre `CuentaV`, de forma que, si hay conflicto, lo reintente hasta tres veces leyendo datos frescos. Pruébalo provocando un conflicto en el primer intento.</summary>

La función debe abrir una transacción nueva en cada intento, porque tras un `StaleDataError` la anterior no sirve. Para provocar el conflicto, un parámetro de prueba ejecuta otra sesión entre la lectura y la escritura:

```python
with Sesion.begin() as s:
    s.add(CuentaV(id=2, saldo=0))

def transferir(fabrica, origen, destino, importe, intentos=3, interferir=None):
    for intento in range(1, intentos + 1):
        try:
            with fabrica.begin() as s:
                a = s.get(CuentaV, origen)
                b = s.get(CuentaV, destino)
                if interferir and intento == 1:
                    interferir()
                if a.saldo < importe:
                    raise ValueError("saldo insuficiente")
                a.saldo -= importe
                b.saldo += importe
            return intento
        except StaleDataError:
            if intento == intentos:
                raise

def otro_cliente():
    with Sesion.begin() as s:
        s.get(CuentaV, 1).saldo -= 5

print(transferir(Sesion, 1, 2, 30, interferir=otro_cliente))  # => 2
with Sesion() as s:
    print(s.get(CuentaV, 1).saldo, s.get(CuentaV, 2).saldo)  # => 55 30
```

El primer intento lee la cuenta 1 con saldo 90 y versión 2; el otro cliente la deja en 85 con versión 3; el `UPDATE` del primer intento pide `version = 2`, no encuentra la fila y `fabrica.begin()` hace `rollback` al salir la excepción. El segundo intento lee 85 y deja 55. La comprobación de saldo va **dentro** de cada intento, con los datos frescos: hacerla una vez fuera sería repetir el error que se quería evitar.
</details>

<details class="ej" markdown="1">
<summary>3. Vas a montar una cola de trabajos en PostgreSQL: una tabla `tareas` con `estado` y varios trabajadores que cogen la siguiente tarea pendiente. Escribe la consulta con el ORM y explica por qué `FOR UPDATE` a secas no basta.</summary>

Con `FOR UPDATE` a secas, todos intentan bloquear la **misma** primera tarea: uno la consigue y los demás esperan; al confirmar, PostgreSQL recomprueba la condición, la fila ya no está pendiente y la descarta, así que vuelven con las manos vacías aunque queden tareas. Con `SKIP LOCKED`, cada uno salta las bloqueadas y coge la siguiente libre:

```py
def coger_tarea(fabrica):
    with fabrica.begin() as s:
        q = (
            select(Tarea)
            .where(Tarea.estado == "pendiente")
            .order_by(Tarea.id)
            .limit(1)
            .with_for_update(skip_locked=True)
            .execution_options(populate_existing=True)
        )
        tarea = s.scalars(q).first()
        if tarea is None:
            return None
        tarea.estado = "en_curso"
        return tarea.id
```

La transacción es corta: marca y confirma, y el trabajo largo va fuera. `populate_existing` evita la trampa del mapa de identidad, y un índice sobre `(estado, id)` evita recorrer la tabla. Si un trabajador muere, la tarea queda `en_curso` para siempre: hace falta una marca de tiempo y un proceso que devuelva las caducadas. Y el test, contra PostgreSQL: SQLite ignora `SKIP LOCKED`.
</details>
