# Tests con base de datos

El capítulo 24 de *FastAPI por dentro* dejó una receta que funciona: cada test abre una conexión, empieza una transacción, crea una `Session` con `join_transaction_mode="create_savepoint"` y al final hace `rollback()`. El endpoint puede hacer `commit` y aun así el siguiente test empieza con la base de datos vacía. Allí viste el *cómo*. Aquí toca el *porqué* y, sobre todo, los casos en que la receta falla en silencio: código que abre su propia sesión, un `rollback()` dentro del código probado, tests de concurrencia, y la diferencia entre "pasa en SQLite" y "funciona en PostgreSQL".

Después vendrán la receta con pytest de verdad, factorías de datos, estrategias de aislamiento y tests de migraciones de Alembic (capítulo 22). Los fundamentos de pytest están en el capítulo 19 de *Python por dentro*.

## Qué hace `join_transaction_mode`

Cuando creas `Session(conexion)` con una `Connection` que **ya está en una transacción**, la sesión tiene que decidir qué significa su propio `commit()`. Esa decisión está en `SessionTransaction._connection_for_bind`, en `sqlalchemy/orm/session.py`, y tiene cuatro respuestas posibles:

- `"conditional_savepoint"` (**el valor por defecto**): si la conexión ya tiene un *savepoint* abierto, se comporta como `"create_savepoint"`; si no, como `"rollback_only"`.
- `"create_savepoint"`: la sesión abre un `SAVEPOINT` (`conn.begin_nested()`). Su `commit()` lo libera y su `rollback()` vuelve a él. La transacción de fuera no se toca.
- `"rollback_only"`: la sesión usa la transacción de fuera. Su `commit()` no confirma nada (`should_commit = False`), pero su `rollback()` **sí deshace la transacción de fuera**.
- `"control_fully"`: la sesión toma el control de la transacción de fuera, y su `commit()` confirma de verdad.

Para verlo, un modelo con un `email` único y una función que hace lo que haría un test: abre la transacción externa, deja que el código confirme una fila, provoca un `IntegrityError` con un duplicado (el código hace `rollback()`) y mira qué queda:

```python
from sqlalchemy import String, create_engine, event, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker
from sqlalchemy.pool import StaticPool

class Base(DeclarativeBase):
    pass

class Cliente(Base):
    __tablename__ = "clientes"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(100), unique=True)

engine = create_engine("sqlite://", poolclass=StaticPool,
                       connect_args={"autocommit": False})
Base.metadata.create_all(engine)

sql = []
event.listen(engine, "before_cursor_execute",
             lambda conn, cur, stmt, *a: sql.append(" ".join(stmt.split()[:2])))
event.listen(engine, "commit", lambda conn: sql.append("COMMIT"))

def contar(conn):
    return conn.scalar(select(func.count()).select_from(Cliente))

def probar(modo):
    with engine.connect() as conn:
        externa = conn.begin()
        s = Session(conn, join_transaction_mode=modo)
        sql.clear()
        s.add(Cliente(email="ana@example.com"))
        s.commit()                      # el código "confirma"
        al_confirmar = list(sql)
        s.add(Cliente(email="ana@example.com"))
        try:
            s.flush()
        except IntegrityError:
            s.rollback()                # el código se recupera del error
        sigue_viva = externa.is_active
        s.close()
        if externa.is_active:
            externa.rollback()          # el final de la fixture
    with engine.connect() as conn:
        return al_confirmar, sigue_viva, contar(conn)

print(probar("create_savepoint"))  # => (['SAVEPOINT sa_savepoint_1', 'INSERT INTO', 'RELEASE SAVEPOINT'], True, 0)
print(probar("conditional_savepoint"))  # => (['INSERT INTO'], False, 0)
print(probar("rollback_only"))  # => (['INSERT INTO'], False, 0)
print(probar("control_fully"))  # => (['INSERT INTO', 'COMMIT'], False, 1)
```

Lee cada línea como un test distinto:

- Con `create_savepoint`, el `commit()` del código es un `RELEASE SAVEPOINT`, el `rollback()` tras el error vuelve al *savepoint* y la transacción externa **sigue viva** hasta que la fixture la deshace. Es la única que aguanta las dos cosas.
- Con el valor por defecto, como la fixture no abrió un *savepoint*, la sesión actúa en `rollback_only`: el `commit()` no hace nada (bien), pero el `rollback()` tras el `IntegrityError` **se lleva por delante la transacción del test**. El primer cliente desaparece y cualquier escritura posterior va a una transacción nueva que nadie controla.
- Con `control_fully`, el `commit()` confirma de verdad: la fila sobrevive al test (el `1` del final).

La receta anterior a SQLAlchemy 2.0 (reabrir un *savepoint* a mano en el evento `after_transaction_end`) ya no hace falta: `create_savepoint` es eso, integrado.

!!! nota "SQLite y los savepoints"
    El `connect_args={"autocommit": False}` (Python 3.12+) hace que el driver `sqlite3` se comporte según PEP 249 y emita `BEGIN` al abrir la transacción. Sin él, en su modo heredado, no lo emite antes de un `SAVEPOINT` y el `rollback()` final no deshace nada. Es lo que se explicó en el capítulo 24 de *FastAPI por dentro*; con PostgreSQL no hace falta.

## Los agujeros de la transacción externa

La receta solo aísla lo que pasa **por esa conexión**. Todo lo que el código abra por su cuenta queda fuera. El caso más común es una función de la aplicación que usa directamente la factoría global de sesiones en lugar de recibir la sesión:

```python
from pathlib import Path

class Evento(Base):
    __tablename__ = "eventos"
    id: Mapped[int] = mapped_column(primary_key=True)
    texto: Mapped[str] = mapped_column(String(200))

engine_fichero = create_engine("sqlite:///agujeros.db", connect_args={"autocommit": False})
Base.metadata.create_all(engine_fichero)
SessionLocal = sessionmaker(engine_fichero)      # la de la aplicación

def auditar(texto):                              # código de la app
    with SessionLocal.begin() as s:
        s.add(Evento(texto=texto))

def contar_eventos():
    with engine_fichero.connect() as c:
        return c.scalar(select(func.count()).select_from(Evento))

with engine_fichero.connect() as conn:            # la fixture de siempre
    externa = conn.begin()
    auditar("alta de cliente")
    externa.rollback()
print(contar_eventos())  # => 1
```

`SessionLocal` pidió **otra** conexión al pool, con su propia transacción, y la confirmó; el `rollback()` del test no la alcanza. Lo mismo pasa con tareas en segundo plano, hilos y cualquier `engine.begin()` escondido en una utilidad.

Hay dos arreglos. El bueno es de diseño: que el código reciba la sesión (por `Depends`, capítulo 12 de *FastAPI por dentro*, o por parámetro). El rápido es reconfigurar la factoría durante el test para que todas sus sesiones usen la conexión de la fixture:

```python
with engine_fichero.connect() as conn:
    externa = conn.begin()
    SessionLocal.configure(bind=conn, join_transaction_mode="create_savepoint")
    try:
        auditar("alta de cliente")
        auditar("baja de cliente")
    finally:
        SessionLocal.configure(bind=engine_fichero, join_transaction_mode="conditional_savepoint")
        externa.rollback()
print(contar_eventos())  # => 1
```

`sessionmaker.configure` cambia los argumentos con los que la factoría crea sesiones nuevas; el `finally` los restaura. El `1` es el evento del ejemplo anterior: los dos nuevos se deshicieron.

Hay un segundo agujero que no tiene arreglo dentro de la receta: **los tests de concurrencia**. Si quieres probar que dos peticiones simultáneas no venden el mismo asiento (el `with_for_update` del capítulo 16), necesitas dos conexiones que vean lo que la otra confirma. Dentro de una transacción externa que nunca confirma, la segunda conexión no ve nada, o se queda bloqueada esperando. Esos tests necesitan *commits* reales y otra estrategia de limpieza, que verás más abajo.

## La receta con pytest de verdad

Con las piezas claras, así queda un `conftest.py`. El ejemplo lo escribe en el directorio actual y ejecuta pytest en un subproceso, igual que lo harías tú:

```python
import subprocess
import sys

Path("modelos.py").write_text('''
from sqlalchemy import String
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

class Base(DeclarativeBase):
    pass

class Cliente(Base):
    __tablename__ = "clientes"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(100), unique=True)

def alta_cliente(sesion, email):
    sesion.add(cliente := Cliente(email=email))
    try:
        sesion.commit()
    except IntegrityError:
        sesion.rollback()
        return None
    return cliente
''')

Path("conftest.py").write_text('''
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from modelos import Base

@pytest.fixture(scope="session")
def engine():
    engine = create_engine("sqlite:///tests.db", connect_args={"autocommit": False})
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()

@pytest.fixture
def sesion(engine):
    with engine.connect() as conn:
        externa = conn.begin()
        with Session(conn, join_transaction_mode="create_savepoint") as s:
            yield s
        externa.rollback()

@pytest.fixture
def consultas(engine):
    sentencias = []
    def anotar(conn, cursor, statement, *args):
        if statement.startswith(("SELECT", "INSERT", "UPDATE", "DELETE")):
            sentencias.append(statement)
    event.listen(engine, "before_cursor_execute", anotar)
    yield sentencias
    event.remove(engine, "before_cursor_execute", anotar)
''')

Path("test_clientes.py").write_text('''
from sqlalchemy import func, select
from modelos import Cliente, alta_cliente

def test_alta(sesion):
    assert alta_cliente(sesion, "ana@example.com") is not None

def test_empieza_vacia(sesion):
    assert sesion.scalar(select(func.count()).select_from(Cliente)) == 0

def test_duplicado_no_rompe_la_transaccion(sesion):
    alta_cliente(sesion, "eva@example.com")
    assert alta_cliente(sesion, "eva@example.com") is None
    assert sesion.scalar(select(func.count()).select_from(Cliente)) == 1

def test_numero_de_consultas(sesion, consultas):
    alta_cliente(sesion, "luis@example.com")
    assert len(consultas) == 1
''')

r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"],
                   capture_output=True, text=True)
print(r.returncode, "4 passed" in r.stdout)  # => 0 True
```

Los detalles que importan:

- **Ámbitos.** El engine es de sesión de pytest (crear las tablas cuesta); la conexión y la transacción, por test. Con pytest-xdist, cada *worker* es un proceso con su propia fixture de sesión.
- `test_duplicado_no_rompe_la_transaccion` es el test que fallaría con el modo por defecto: el `rollback()` de `alta_cliente` se llevaría por delante la primera alta.
- La fixture `consultas` convierte el número de sentencias en algo que se puede afirmar. Es la red contra los N+1 del capítulo 18: un `assert len(consultas) <= 2` en el test de un listado falla el día que alguien quita un `selectinload`.
- `test_numero_de_consultas` cuenta **una** sentencia: el `INSERT`. Tras el `commit()` (un `RELEASE SAVEPOINT`), el objeto está expirado, pero nadie lo lee, así que no hay `SELECT`. Si el test hiciera `cliente.email`, verías el segundo: el `expire_on_commit` del capítulo 15 sigue activo aunque el *commit* sea de mentira.

## SQLite frente a PostgreSQL

SQLite en memoria es rapidísimo y no necesita nada, por eso es tentador para los tests. El problema es que es **más permisivo** que PostgreSQL, y un test que pasa en SQLite puede estar probando un comportamiento que en producción no existe:

```python
from datetime import datetime, timedelta, timezone
from sqlalchemy import DateTime, ForeignKey

class Autor(Base):
    __tablename__ = "autores"
    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(5))
    creado: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

class Libro(Base):
    __tablename__ = "libros"
    id: Mapped[int] = mapped_column(primary_key=True)
    autor_id: Mapped[int] = mapped_column(ForeignKey("autores.id"))

lite = create_engine("sqlite://")
Base.metadata.create_all(lite)
madrid = timezone(timedelta(hours=2))
with Session(lite) as s:
    a = Autor(nombre="Ana"); s.add(a); s.flush(); primero = a.id; s.rollback()
    a = Autor(nombre="Ana"); s.add(a); s.flush()
    print(primero, a.id)  # => 1 1
    s.add(Autor(nombre="Bartolomé")); s.flush()                 # 9 caracteres en String(5)
    s.add(Libro(autor_id=999)); s.flush()                       # autor inexistente
    print(s.scalar(select(func.count()).where(Autor.nombre.like("ana"))))  # => 1
    s.add(Autor(nombre="Eva", creado=datetime(2026, 1, 1, 12, tzinfo=madrid))); s.commit()
    print(s.scalar(select(Autor.creado).where(Autor.nombre == "Eva")))  # => 2026-01-01 12:00:00
```

Cinco diferencias en ocho líneas:

1. **Los ids se reutilizan.** Sin `AUTOINCREMENT`, SQLite asigna `max(id) + 1`, así que tras un `rollback` vuelve a dar el `1`. En PostgreSQL, una secuencia **no se deshace** con el `rollback`: el segundo `id` es `2`. Un test con `assert cliente.id == 1` pasa en SQLite y falla en PostgreSQL en cuanto otro test toca esa tabla.
2. **La longitud no se comprueba.** `VARCHAR(5)` es decorativo en SQLite; PostgreSQL lanza `StringDataRightTruncation`.
3. **Las claves ajenas no se comprueban** salvo con `PRAGMA foreign_keys=ON` en cada conexión (con un evento `connect`, capítulo 11). PostgreSQL lanza `ForeignKeyViolation`.
4. **`LIKE` no distingue mayúsculas** en SQLite (para ASCII); en PostgreSQL sí, y para no distinguirlas se usa `ILIKE`.
5. **La zona horaria se pierde**: SQLite guarda texto y devuelve un `datetime` ingenuo. PostgreSQL devuelve `2026-01-01 10:00:00+00:00`, el mismo instante en UTC.

Lo mismo en PostgreSQL 18, comprobado a mano:

```py
with Session(pg) as s:
    ...
    print(primero, a.id)        # 1 2
    # String(5) con 'Bartolomé' -> DataError (psycopg.errors.StringDataRightTruncation)
    # autor_id=999              -> IntegrityError (psycopg.errors.ForeignKeyViolation)
    # like("ana")               -> 0
    # creado                    -> 2026-01-01 10:00:00+00:00
```

Hay más: `NUMERIC` en SQLite pasa por `float` y pierde cifras en importes grandes, mientras que PostgreSQL devuelve el `Decimal` exacto (capítulo 13), así que un test de importes puede pasar en un motor y fallar en el otro. `now()` en PostgreSQL es la hora de **inicio de la transacción**, así que todas las filas creadas en un test con `server_default=func.now()` tienen la misma marca de tiempo y un `ORDER BY creado` sale en orden arbitrario (`clock_timestamp()` sí avanza). Y nada de lo que solo existe en PostgreSQL (`JSONB`, `ON CONFLICT` con sus matices, `FOR UPDATE`, niveles de aislamiento, ENUM) se puede probar en SQLite.

La regla práctica: SQLite para tests unitarios de lógica que no depende del motor, si quieres velocidad local; **el mismo motor que producción** en CI, como mínimo para los tests de la capa de datos y de integración. En CI basta un servicio de PostgreSQL en el *workflow*; en local, un contenedor (la biblioteca testcontainers lo arranca desde una fixture, aunque aquí no está instalada).

## Factorías de datos

Un test que necesita "un pedido pagado" no debería repetir veinte líneas de constructores ni depender de un fichero de datos compartido que todos tocan. Una factoría crea un objeto válido con valores por defecto razonables, únicos cuando hace falta, y te deja sobrescribir solo lo que el test necesita:

```python
from itertools import count

class Pedido(Base):
    __tablename__ = "pedidos"
    id: Mapped[int] = mapped_column(primary_key=True)
    cliente_id: Mapped[int] = mapped_column(ForeignKey("clientes.id"))
    estado: Mapped[str] = mapped_column(String(20), default="pendiente")
    total: Mapped[int] = mapped_column(default=0)

_secuencia = count(1)

def un_cliente(sesion, **campos):
    n = next(_secuencia)
    cliente = Cliente(**{"email": f"cliente{n}@example.com", **campos})
    sesion.add(cliente)
    sesion.flush()                      # para tener id
    return cliente

def un_pedido(sesion, cliente=None, **campos):
    cliente = cliente or un_cliente(sesion)
    pedido = Pedido(**{"cliente_id": cliente.id, "total": 1000, **campos})
    sesion.add(pedido)
    sesion.flush()
    return pedido

Base.metadata.create_all(engine)
with engine.connect() as conn, conn.begin() as externa:
    s = Session(conn, join_transaction_mode="create_savepoint")
    pagado = un_pedido(s, estado="pagado")
    otro = un_pedido(s, cliente=s.get(Cliente, pagado.cliente_id))
    print(pagado.estado, pagado.total, otro.cliente_id == pagado.cliente_id)  # => pagado 1000 True
    print(s.scalar(select(func.count()).where(Cliente.email.like("cliente%"))))  # => 1
    externa.rollback()
```

Tres decisiones de diseño:

- **Valores únicos por secuencia**: dos llamadas a `un_cliente` no chocan con el `unique`. Nada de aleatorios sin semilla.
- **`flush()`, no `commit()`**: la factoría da ids y respeta la transacción del test.
- **Crear dependencias solo si no te las pasan**: `un_pedido()` crea su cliente; `un_pedido(cliente=c)` reutiliza el tuyo. El test dice solo lo que le importa (`estado="pagado"`).

Es lo que hace la biblioteca factory_boy con `SQLAlchemyModelFactory` (no está instalada aquí; esto es de su documentación): `Sequence` para valores únicos, `SubFactory` para dependencias y la opción `sqlalchemy_session_persistence` (`"flush"` o `"commit"`) para decidir qué hace tras crear. Si usas la transacción externa, elige `"flush"`.

```py
class ClienteFactory(factory.alchemy.SQLAlchemyModelFactory):
    class Meta:
        model = Cliente
        sqlalchemy_session_persistence = "flush"
    email = factory.Sequence(lambda n: f"cliente{n}@example.com")
```

## Estrategias de aislamiento

La transacción externa no es la única forma de aislar tests. Cada estrategia tiene su caso:

| Estrategia | Coste por test | Cuándo |
|---|---|---|
| Transacción externa + *savepoints* | Casi cero | Por defecto: lógica, endpoints, repositorios |
| `TRUNCATE`/`DELETE` de todas las tablas al terminar | Milisegundos por tabla | Tests de concurrencia, código con varias conexiones, tareas en hilos |
| Recrear el esquema (`drop_all`/`create_all`) | Alto | Pocos tests, o tests que cambian el esquema |
| Una base de datos por *worker* clonada de una plantilla | Una vez por *worker* | Ejecución paralela con pytest-xdist |

Para la segunda, en PostgreSQL, `TRUNCATE t1, t2, ... RESTART IDENTITY CASCADE` en una sola sentencia es mucho más rápido que borrar tabla a tabla, y reinicia las secuencias. En SQLite, `DELETE FROM` en orden inverso de `Base.metadata.sorted_tables` (las hijas antes que las madres).

Para la cuarta, PostgreSQL puede copiar una base de datos entera: creas una vez la plantilla con las migraciones aplicadas y cada *worker* (la fixture `worker_id` de pytest-xdist vale `gw0`, `gw1`…) clona la suya:

```py
admin = engine_admin.execution_options(isolation_level="AUTOCOMMIT")
with admin.connect() as c:
    c.execute(text(f'CREATE DATABASE "test_{worker_id}" TEMPLATE plantilla'))
```

En mi prueba con PostgreSQL 18, clonar una plantilla pequeña tardó unos 70 ms. Dos trampas comprobadas: `CREATE DATABASE` no puede ir dentro de una transacción (de ahí `AUTOCOMMIT`), y falla con `source database "plantilla" is being accessed by other users` si queda **cualquier** conexión abierta a la plantilla, incluida la que tu propio pool guarda tras crear las tablas: haz `engine.dispose()` antes de clonar.

## Tests de migraciones

Las migraciones son código que se ejecuta una sola vez en producción, sin vuelta atrás fácil, y casi nunca se prueban. Cuatro tests baratos cubren la mayoría de los fallos. Primero, un entorno de Alembic mínimo como el del capítulo 22, con dos revisiones: una crea `socios` y otra añade `nombre` y normaliza los emails.

```python
import io
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import MetaData, Table, Column, Integer, text

command.init(Config("alembic.ini", stdout=io.StringIO()), "migraciones")
Path("migraciones/env.py").write_text('''
from alembic import context
config = context.config
context.configure(connection=config.attributes["conexion"],
                  target_metadata=config.attributes["metadata"], render_as_batch=True)
with context.begin_transaction():
    context.run_migrations()
''')
CABECERA = "from alembic import op\nimport sqlalchemy as sa\nbranch_labels = depends_on = None\n"
Path("migraciones/versions/0001_socios.py").write_text(CABECERA + '''
revision, down_revision = "0001", None
def upgrade():
    op.create_table("socios", sa.Column("id", sa.Integer(), primary_key=True),
                    sa.Column("email", sa.String(100), nullable=False))
def downgrade():
    op.drop_table("socios")
''')
Path("migraciones/versions/0002_nombre.py").write_text(CABECERA + '''
revision, down_revision = "0002", "0001"
def upgrade():
    op.add_column("socios", sa.Column("nombre", sa.String(50)))
    socios = sa.table("socios", sa.column("email", sa.String))
    op.execute(socios.update().values(email=sa.func.lower(socios.c.email)))
def downgrade():
    with op.batch_alter_table("socios") as batch:
        batch.drop_column("nombre")
''')

modelos = MetaData()                     # lo que dicen los modelos de la app
Table("socios", modelos, Column("id", Integer, primary_key=True),
      Column("email", String(100), nullable=False), Column("nombre", String(50)))

def migrar(motor, funcion, *args):
    cfg = Config("alembic.ini", stdout=io.StringIO())
    with motor.begin() as conexion:
        cfg.attributes.update(conexion=conexion, metadata=modelos)
        funcion(cfg, *args)
```

Los cuatro tests, como funciones normales (en tu proyecto irían en `tests/test_migraciones.py`):

```python
def test_una_sola_cabeza():
    assert len(ScriptDirectory.from_config(Config("alembic.ini")).get_heads()) == 1

def test_modelos_y_migraciones_coinciden():
    motor = create_engine("sqlite:///m1.db")
    migrar(motor, command.upgrade, "head")
    with motor.connect() as c:
        assert compare_metadata(MigrationContext.configure(c), modelos) == []

def test_escalera():
    motor = create_engine("sqlite:///m2.db")
    revisiones = [r.revision for r in ScriptDirectory.from_config(Config("alembic.ini")).walk_revisions()]
    for rev in reversed(revisiones):     # de la base a la cabeza
        migrar(motor, command.upgrade, rev)
        migrar(motor, command.downgrade, "-1")
        migrar(motor, command.upgrade, rev)

def test_migracion_de_datos():
    motor = create_engine("sqlite:///m3.db")
    migrar(motor, command.upgrade, "0001")
    with motor.begin() as c:
        c.execute(text("INSERT INTO socios (email) VALUES ('ANA@Example.COM')"))
    migrar(motor, command.upgrade, "0002")
    with motor.connect() as c:
        assert c.scalar(text("SELECT email FROM socios")) == "ana@example.com"

for test in (test_una_sola_cabeza, test_modelos_y_migraciones_coinciden,
             test_escalera, test_migracion_de_datos):
    test()
print("migraciones OK")  # => migraciones OK
```

Qué atrapa cada uno:

- **Una sola cabeza**: dos revisiones con el mismo padre tras fusionar dos ramas de git (capítulo 22). Falla en la *pull request*, no en el despliegue.
- **Modelos y migraciones coinciden**: un campo del modelo sin migración, o una migración que no deja el esquema como el modelo espera. Es `alembic check`, pero sobre una base de datos migrada desde cero.
- **Escalera** (*stairway test*): cada revisión sube, baja y vuelve a subir. Atrapa `downgrade()` rotos o vacíos y `upgrade()` que no se pueden repetir (un ENUM que no se borró, un índice duplicado).
- **Migración de datos**: base de datos en la revisión anterior, datos con la forma antigua, subir y comprobar. Sin datos, una migración de datos rota pasa todos los demás tests.

Ejecútalos contra el mismo motor que producción: una migración que en SQLite funciona gracias al modo batch puede no hacerlo en PostgreSQL, y al revés.

## Resumen

- `join_transaction_mode` decide qué significan `commit()` y `rollback()` de una sesión unida a una transacción externa. Solo `"create_savepoint"` aguanta que el código confirme **y** que haga `rollback()` tras un error; el valor por defecto, sin un *savepoint* previo, se comporta como `"rollback_only"` y un `rollback()` del código rompe el aislamiento.
- La transacción externa solo aísla lo que pasa por su conexión. El código que abre su propia sesión (`SessionLocal()`, tareas, hilos) confirma de verdad; arréglalo inyectando la sesión o con `sessionmaker.configure(bind=conn, ...)` durante el test.
- Los tests de concurrencia necesitan *commits* reales y limpieza con `TRUNCATE`.
- SQLite es más permisivo que PostgreSQL: reutiliza ids, no comprueba longitudes ni claves ajenas por defecto, su `LIKE` no distingue mayúsculas y pierde la zona horaria. En CI, el mismo motor que en producción.
- Las factorías crean objetos válidos con valores únicos por secuencia, usan `flush()` y solo crean dependencias si no se las pasas.
- Para paralelizar, una base de datos por *worker* clonada con `CREATE DATABASE ... TEMPLATE`, sin conexiones abiertas a la plantilla.
- Cuatro tests de migraciones: una sola cabeza, modelos que coinciden tras migrar desde cero, escalera arriba-abajo-arriba y migraciones de datos con datos de verdad.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un test comprueba que <code>POST /clientes</code> con un email repetido devuelve 409. Pasa solo, pero cuando se ejecuta después de otros, el test siguiente encuentra datos que no debería ver. La fixture usa <code>Session(conn)</code> sin más argumentos. ¿Qué pasa?</summary>

La sesión usa el modo por defecto, `"conditional_savepoint"`. Como la fixture no abrió un *savepoint*, actúa como `"rollback_only"`. El endpoint captura el `IntegrityError` y hace `sesion.rollback()`, y en ese modo el `rollback()` de la sesión **deshace la transacción externa**, que ya no existe cuando termina el test.

Lo que el endpoint haga después se ejecuta en una transacción nueva que abre el *autobegin* de la conexión y que ya no depende de la fixture. Es la línea `conditional_savepoint` del primer ejemplo, con `False` en "sigue viva".

El arreglo es una palabra: `Session(conn, join_transaction_mode="create_savepoint")`. Y conviene un test como `test_duplicado_no_rompe_la_transaccion` que lo vigile.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un gestor de contexto <code>maximo_de_consultas(engine, n)</code> que falle si dentro del bloque se ejecutan más de <code>n</code> sentencias SQL, con un mensaje que las liste.</summary>

Un evento `before_cursor_execute` que anota y un `finally` que lo quita, para que no se acumulen oyentes entre tests:

```python
from contextlib import contextmanager

@contextmanager
def maximo_de_consultas(motor, n):
    sentencias = []
    def anotar(conn, cursor, statement, *args):
        sentencias.append(" ".join(statement.split()))
    event.listen(motor, "before_cursor_execute", anotar)
    try:
        yield sentencias
    finally:
        event.remove(motor, "before_cursor_execute", anotar)
    if len(sentencias) > n:
        detalle = "\n".join(sentencias)
        raise AssertionError(f"{len(sentencias)} consultas (máximo {n}):\n{detalle}")

with engine.connect() as conn, conn.begin() as externa:
    s = Session(conn, join_transaction_mode="create_savepoint")
    for i in range(3):
        un_pedido(s)
    s.expire_all()
    try:
        with maximo_de_consultas(engine, 1):
            pedidos = s.scalars(select(Pedido)).all()
            emails = [s.get(Cliente, p.cliente_id).email for p in pedidos]
    except AssertionError as e:
        print(str(e).splitlines()[0])  # => 4 consultas (máximo 1):
    externa.rollback()
```

El listado hace una consulta para los pedidos y otra por cada cliente: un N+1 de manual (capítulo 18). La comprobación va **después** del `finally`, fuera del `try`: así el oyente se retira siempre, y el `AssertionError` no tapa una excepción del propio bloque.
</details>

<details class="ej" markdown="1">
<summary>3. Tu suite tarda 6 minutos contra PostgreSQL en CI y el equipo propone pasarla a SQLite en memoria. ¿Qué respondes y qué propones en su lugar?</summary>

Pasar a SQLite cambia velocidad por falsos positivos: los ids reutilizados, las longitudes y claves ajenas sin comprobar, el `LIKE` sin mayúsculas, la zona horaria y todo lo específico de PostgreSQL harían que tests en verde escondieran fallos de producción. Antes hay que medir dónde se va el tiempo (`pytest --durations=20`):

- Si cada test recrea el esquema o hace `TRUNCATE`, pasar a transacción externa con `create_savepoint` suele ser el mayor salto: el coste por test baja a casi cero.
- Si el engine o las migraciones se crean por test, llévalos a una fixture de ámbito de sesión.
- Paraleliza con pytest-xdist y una base de datos por *worker* clonada de una plantilla con `CREATE DATABASE ... TEMPLATE` (decenas de milisegundos por clon en mi prueba).
- Separa capas: la lógica que no toca la base de datos no necesita fixture de base de datos ninguna, y ahí está la mayoría de los tests rápidos.

Como mucho, SQLite como opción local para iterar rápido, y PostgreSQL como la verdad en CI.
</details>
