# Alembic por dentro

`Base.metadata.create_all()` crea las tablas que faltan y no toca las que ya existen. Sirve el primer día; el segundo, cuando añades una columna al modelo, la base de datos de producción no se entera. Necesitas una historia de cambios del esquema, ordenada, aplicable a cualquier copia de la base de datos (la tuya, la de CI, la de producción) y que sepa en qué punto está cada una. Eso es Alembic: un sistema de versiones del esquema escrito por el autor de SQLAlchemy y construido sobre sus piezas (`MetaData`, el `Inspector` de la reflexión y la compilación por dialecto de los capítulos 12 y 13).

Vas a montar un entorno de Alembic desde Python y a seguir lo que pasa por dentro: el grafo de revisiones, `env.py`, autogenerate y lo que no detecta, la tabla `alembic_version`, migraciones de datos, ramas, cambios sin parada, modo offline y `pyproject.toml`. Todo con Alembic 1.20.1.

## Un entorno de Alembic desde Python

`alembic init` es un envoltorio de `alembic.command.init`, y todos los subcomandos de la consola (`revision`, `upgrade`, `merge`, `check`…) son funciones de `alembic.command` que reciben un objeto `Config`. Puedes usarlos desde Python, que es lo que harás en los tests (capítulo 23) y lo que vas a hacer aquí:

```python
import io
from pathlib import Path

from alembic import command
from alembic.config import Config

command.init(Config("alembic.ini", stdout=io.StringIO()), "migraciones")
print(Path("alembic.ini").exists(), sorted(p.name for p in Path("migraciones").iterdir()))  # => True ['README', 'env.py', 'script.py.mako', 'versions']
```

`init` copia una **plantilla** (`alembic/templates/generic`; hay también `async`, `multidb`, `pyproject` y `pyproject_async`) y rellena `alembic.ini` con `script_location = %(here)s/migraciones`. `alembic.ini` lleva la URL y el logging; `script.py.mako` es la plantilla de cada revisión nueva; `versions/` guarda las revisiones, y `env.py` es **el programa** que se ejecuta en cada comando: Alembic no se conecta a nada por su cuenta.

## `env.py`: el programa que ejecuta tus migraciones

Cuando llamas a `command.upgrade(cfg, "head")`, Alembic no aplica nada directamente. Crea un `EnvironmentContext` (`alembic/runtime/environment.py`) con una función de trabajo (qué revisiones recorrer), lo publica como `alembic.context` y **ejecuta `env.py` como un módulo**. `env.py` llama a `context.configure(...)`, que crea el `MigrationContext` con la conexión y las opciones, y luego a `context.run_migrations()`, que pide a la función de trabajo los pasos y los ejecuta.

La plantilla genérica lee la URL de `alembic.ini` y crea su propio engine con `NullPool`. Para los ejemplos (y para los tests) es mejor pasarle una conexión ya abierta mediante `config.attributes`, un diccionario libre que viaja del `Config` a `env.py`. Este es el `env.py` de este capítulo:

```python
Path("migraciones/env.py").write_text('''
from alembic import context

config = context.config
metadata = config.attributes.get("metadata")

if context.is_offline_mode():
    context.configure(dialect_name=config.attributes.get("dialecto", "sqlite"),
                      target_metadata=metadata, literal_binds=True)
else:
    context.configure(connection=config.attributes["conexion"],
                      target_metadata=metadata, render_as_batch=True)

with context.begin_transaction():
    context.run_migrations()
''')
```

Tres detalles:

- `target_metadata` es lo que autogenerate compara con la base de datos. En un proyecto real es `Base.metadata`, y **importar todos los modelos** antes de esa línea es responsabilidad tuya: un modelo que nadie importa no está en el `MetaData`, y autogenerate propondrá borrar su tabla.
- `render_as_batch=True` hace que autogenerate escriba las operaciones en modo *batch*, imprescindible en SQLite (lo verás en la sección de migraciones de datos).
- `begin_transaction()` decide si abre una transacción real. Si la conexión ya está dentro de una transacción externa, devuelve un `nullcontext()` y la transacción es de quien llama. Si no, depende de si el dialecto tiene **DDL transaccional**: `PostgresqlImpl.transactional_ddl = True` (todo el `upgrade` en una transacción: si falla la tercera revisión, se deshacen las tres); MySQL, Oracle y la implementación de SQLite de Alembic lo tienen a `False`, y se abre una transacción por revisión. En MySQL, además, cada `ALTER TABLE` confirma por su cuenta: una migración que falla a medias deja el esquema a medias.

## La primera revisión, con autogenerate

Ahora, un `MetaData` (como el de tus modelos) y una base SQLite en un fichero del directorio actual. La función `alembic` abre una transacción y ejecuta un comando con la conexión dentro de `config.attributes`; es el patrón que recomienda la documentación para compartir conexión con `env.py`:

```python
from sqlalchemy import (Boolean, Column, Integer, MetaData, String, Table,
                        create_engine, inspect, text, true)

metadata = MetaData()
usuarios = Table(
    "usuarios", metadata,
    Column("id", Integer, primary_key=True),
    Column("nombre", String(50), nullable=False),
    Column("email", String(100), nullable=False),
)

engine = create_engine("sqlite:///app.db")

def alembic(funcion, *args, metadata=metadata, **kwargs):
    cfg = Config("alembic.ini", stdout=io.StringIO())
    with engine.begin() as conexion:
        cfg.attributes.update(conexion=conexion, metadata=metadata)
        return funcion(cfg, *args, **kwargs)

script = alembic(command.revision, "crear usuarios", autogenerate=True, rev_id="0001")
print(Path(script.path).name)  # => 0001_crear_usuarios.py
codigo = Path(script.path).read_text()
print(codigo[codigo.index("def upgrade"):codigo.index("def downgrade")].strip())
```

```text
def upgrade() -> None:
    """Upgrade schema."""
    # ### commands auto generated by Alembic - please adjust! ###
    op.create_table('usuarios',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('nombre', sa.String(length=50), nullable=False),
    sa.Column('email', sa.String(length=100), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    # ### end Alembic commands ###
```

`rev_id` fija el identificador para que el ejemplo sea reproducible; sin él, `alembic.util.rev_id()` genera 12 caracteres hexadecimales aleatorios, para que dos personas en ramas de git distintas no choquen. El orden no lo da el identificador, sino el grafo.

Aplicar la revisión crea la tabla y otra más:

```python
alembic(command.upgrade, "head")
with engine.connect() as c:
    print(sorted(inspect(c).get_table_names()))  # => ['alembic_version', 'usuarios']
    print(c.execute(text("SELECT version_num FROM alembic_version")).all())  # => [('0001',)]
```

`alembic_version` es la memoria de la base de datos: una columna (`version_num`) con **una fila por cabeza** aplicada; no guarda historia, solo dónde está esta copia. `MigrationContext.run_migrations` la crea si no existe (`_ensure_version_table`) y, tras cada paso, la actualiza la clase `HeadMaintainer` del mismo módulo con `INSERT`, `UPDATE` o `DELETE`, según el paso cree una rama, avance o fusione. Si el `UPDATE` no afecta a exactamente una fila, lanza `CommandError("Online migration expected to match one row...")`: alguien ha tocado la tabla a mano.

## Las revisiones forman un grafo

Cada fichero de `versions/` declara `revision` y `down_revision`. `ScriptDirectory` los carga como objetos `Script`, subclase de `Revision`, y `RevisionMap` construye con ellos un grafo dirigido:

```python
from alembic.script import ScriptDirectory

directorio = ScriptDirectory.from_config(Config("alembic.ini"))
rev = directorio.get_revision("0001")
print([k.__name__ for k in type(rev).__mro__])  # => ['Script', 'Revision', 'object']
print(rev.down_revision, rev.is_base, rev.is_head)  # => None True True
```

`RevisionMap._revision_map` (una propiedad memorizada) recorre todas las revisiones con una regla simple: todas empiezan siendo candidatas a **cabeza** (`head`); por cada `down_revision`, la revisión de abajo recibe un enlace hacia delante (`add_nextrev`) y deja de ser cabeza; las que tienen `down_revision = None` son **bases**. Al final busca ciclos (`_detect_cycles`).

De ahí salen las propiedades de `Revision`: `is_head` es "nadie me apunta" (`not self.nextrev`), `is_branch_point` es "me apuntan dos o más" y `is_merge_point` es "tengo dos o más `down_revision`". `upgrade head` no es "la última por fecha", sino "la única revisión sin sucesoras"; si hay dos, `head` es ambiguo y Alembic se niega, como verás en la sección de ramas. `depends_on` añade una dependencia que no forma parte del linaje, útil cuando conviven varias raíces.

## Autogenerate: tus modelos frente a la base reflejada

Autogenerate no lee tus revisiones anteriores ni sabe qué cambiaste en el código. Hace una comparación entre dos fotos: el `MetaData` de `target_metadata` y lo que el `Inspector` de SQLAlchemy **refleja** de la base de datos conectada (capítulo 13). Por eso necesita una base de datos al día: si la tuya está dos revisiones por detrás, autogenerate repetirá los cambios de esas dos revisiones.

Puedes ver la comparación sin generar ficheros con `compare_metadata`. Supón que cambias el modelo: renombras `nombre` a `nombre_completo`, amplías `email` a 200 caracteres y añades `activo`:

```python
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext

metadata2 = MetaData()
Table(
    "usuarios", metadata2,
    Column("id", Integer, primary_key=True),
    Column("nombre_completo", String(50), nullable=False),
    Column("email", String(200), nullable=False),
    Column("activo", Boolean, nullable=False, server_default=true()),
)

with engine.connect() as c:
    diferencias = compare_metadata(MigrationContext.configure(c), metadata2)
print([d[0] if isinstance(d, tuple) else d[0][0] for d in diferencias])  # => ['add_column', 'add_column', 'modify_type', 'remove_column']
```

Por dentro, `_produce_net_changes` (en `alembic/autogenerate/compare/__init__.py`) despacha a una serie de **comparadores** registrados en un `PriorityDispatcher`. `_compare_tables` (en `compare/tables.py`) cruza los nombres de tabla de ambos lados: las que solo están en el metadata generan `CreateTableOp`; las que solo están en la base de datos, `DropTableOp`; las comunes se reflejan y pasan por los comparadores de columnas, tipos, *server defaults*, restricciones, índices y comentarios. El resultado es un árbol de operaciones (`UpgradeOps`) que `render.py` convierte en código Python y `reverse_into` invierte para escribir `downgrade()`.

Desde la 1.18, cada familia de comparadores es un **plugin** (`alembic/runtime/plugins.py`). La opción `autogenerate_plugins` de `context.configure` vale por defecto `["alembic.autogenerate.*"]`; puedes desactivar uno con el prefijo `~` o activar los opcionales. Uno de ellos es la detección de CHECK por nombre: llegó en la 1.19.0 y, en la 1.19.2, pasó a `alembic.ext.checkconstraint_byname`, fuera del comodín, porque sin convención de nombres daba falsos positivos.

## Lo que autogenerate no ve (o ve mal)

Mira la lista de arriba: el renombrado salió como `add_column` más `remove_column`. Autogenerate compara nombres y no sabe que son la misma columna; si aplicas esa migración tal cual, **pierdes los datos**. Es el fallo más caro de Alembic, y frecuente en migraciones generadas por IA, porque el código "se ve bien". Según la documentación:

- **No detecta**:
  - renombrados de tablas y columnas (salen como borrar y crear);
  - restricciones **sin nombre** (por eso las convenciones de nombres del capítulo 13 son casi obligatorias con Alembic: sin ellas, PostgreSQL inventa nombres y el `downgrade` no sabe qué borrar);
  - cambios de clave primaria, `EXCLUDE` o secuencias sueltas;
  - CHECK, salvo con el plugin opcional.
- **Detecta con matices**:
  - tipos: `compare_type=True` por defecto desde la 1.12, y bastante fiable, pero un `Enum` en un motor sin ENUM nativo es un `VARCHAR` más un CHECK;
  - *server defaults*: `compare_server_default=False` por defecto, porque la base de datos devuelve la expresión reescrita (`'0'::integer`) y es difícil compararla.
- **Nunca toca**: datos, vistas, funciones, *triggers* ni permisos. Para eso, `op.execute`.

La regla práctica: autogenerate escribe un **borrador**. Revisa siempre el fichero antes de hacer commit, sobre todo los `drop_column` y `drop_table`.

## Escribir una revisión: esquema y datos

Una revisión es un módulo Python con cuatro variables y dos funciones; nada te obliga a generarla. Esta corrige el borrador: renombra en vez de borrar, amplía `email`, añade `activo` y, ya que está, normaliza los correos existentes a minúsculas. Primero, unos datos que proteger:

```python
with engine.begin() as c:
    c.execute(usuarios.insert(), [{"nombre": "Ana", "email": "ANA@Example.com"}])

Path("migraciones/versions/0002_renombrar_nombre.py").write_text('''
"""renombrar nombre, ampliar email y normalizarlo"""
from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

def upgrade():
    with op.batch_alter_table("usuarios") as batch:
        batch.alter_column("nombre", new_column_name="nombre_completo")
        batch.alter_column("email", type_=sa.String(200), existing_nullable=False)
        batch.add_column(sa.Column("activo", sa.Boolean(), nullable=False,
                                   server_default=sa.true()))
    usuarios = sa.table("usuarios", sa.column("email", sa.String))
    op.execute(usuarios.update().values(email=sa.func.lower(usuarios.c.email)))

def downgrade():
    with op.batch_alter_table("usuarios") as batch:
        batch.drop_column("activo")
        batch.alter_column("email", type_=sa.String(100), existing_nullable=False)
        batch.alter_column("nombre_completo", new_column_name="nombre")
''')
```

Para ver qué SQL emite, un evento `before_cursor_execute` (capítulo 25) que anota la primera palabra de cada sentencia que no sea de reflexión:

```python
from sqlalchemy import event

sentencias = []

@event.listens_for(engine, "before_cursor_execute")
def anotar(conn, cursor, sql, params, context, executemany):
    if not sql.startswith(("PRAGMA", "SELECT")):
        sentencias.append(" ".join(sql.split()[:3]))

alembic(command.upgrade, "head", metadata=metadata2)
print(sentencias)  # => ['CREATE TABLE _alembic_tmp_usuarios', 'INSERT INTO _alembic_tmp_usuarios', 'DROP TABLE usuarios', 'ALTER TABLE _alembic_tmp_usuarios', 'UPDATE usuarios SET', 'UPDATE alembic_version SET']
with engine.connect() as c:
    print(c.execute(text("SELECT * FROM usuarios")).all())  # => [(1, 'Ana', 'ana@example.com', 1)]
event.remove(engine, "before_cursor_execute", anotar)
```

Ahí tienes el **modo batch**. SQLite apenas sabe hacer `ALTER TABLE` (no puede cambiar el tipo de una columna), así que `batch_alter_table` acumula las operaciones y, si alguna no es posible en el sitio, aplica la receta de "mover y copiar": crea `_alembic_tmp_usuarios` con el esquema nuevo, copia las filas, borra la original y renombra la copia. En PostgreSQL, el mismo bloque se traduce a `ALTER TABLE` normales (lo verás en el modo offline).

Al recrear la tabla, el modo batch copia también sus restricciones, y para quitar o cambiar una tiene que identificarla **por su nombre**: `batch.drop_constraint("uq_usuarios_email")`. Una restricción sin nombre (lo normal en SQLite sin convención) no se puede señalar, y Alembic no sabe cuál quitar. Por eso los ejemplos de este capítulo, que son pequeños, funcionan con `MetaData()` a secas, pero en un proyecto real el `MetaData` lleva la convención de nombres del capítulo 13 desde el primer día.

Dos reglas para las migraciones de datos:

- **No importes tus modelos ORM** en una revisión. El modelo cambia con el código; la revisión debe funcionar igual dentro de dos años, cuando `Usuario` ya no tenga esa columna. Usa `sa.table()`/`sa.column()` ligeros, como arriba, o SQL con `op.execute(sa.text(...))`. Si necesitas leer, `op.get_bind()` te da la `Connection`.
- **Cuidado con el volumen.** Un `UPDATE` de millones de filas dentro de la migración bloquea filas durante toda la transacción. Para tablas grandes, un *script* por lotes aparte (ver *expand/contract*).

Por último, `command.check` hace un autogenerate en seco y lanza `AutogenerateDiffsDetected` si queda algo pendiente. Es la prueba de que modelos y migraciones están de acuerdo, ideal para CI:

```python
cfg = Config("alembic.ini", stdout=io.StringIO())
with engine.begin() as conexion:
    cfg.attributes.update(conexion=conexion, metadata=metadata2)
    command.check(cfg)
print(cfg.stdout.getvalue().strip())  # => No new upgrade operations detected.
```

## Ramas y *merge*

Ana y Luis parten de `0002` en ramas de git distintas. Ana crea `0003a`; Luis, `0003b`. Las dos tienen `down_revision = "0002"`. Al fusionar las ramas de git, el directorio `versions/` tiene un grafo con **dos cabezas**. Aquí se simula con `splice=True`, que permite crear una revisión sobre algo que ya no es cabeza:

```python
alembic(command.revision, "indice email", rev_id="0003a", metadata=metadata2)
alembic(command.revision, "tabla pedidos", rev_id="0003b", head="0002",
        splice=True, metadata=metadata2)

directorio = ScriptDirectory.from_config(Config("alembic.ini"))
print(sorted(directorio.get_heads()), directorio.get_revision("0002").is_branch_point)  # => ['0003a', '0003b'] True

try:
    alembic(command.upgrade, "head", metadata=metadata2)
except Exception as e:
    print(type(e).__name__, str(e).split(";")[0])  # => CommandError Multiple head revisions are present for given argument 'head'
```

`upgrade heads` (en plural) aplica las dos ramas, y entonces `alembic_version` tiene **dos filas**: `HeadMaintainer` insertó una nueva al ver que el paso creaba una rama.

```python
alembic(command.upgrade, "heads", metadata=metadata2)
with engine.connect() as c:
    print(sorted(c.execute(text("SELECT version_num FROM alembic_version")).scalars()))  # => ['0003a', '0003b']
```

La solución es una **revisión de *merge***: una revisión vacía cuyo `down_revision` es una tupla con las dos cabezas. Al aplicarla, `HeadMaintainer.update_to_step` detecta `should_merge_branches`, borra una fila y actualiza la otra:

```python
union = alembic(command.merge, "heads", message="unir ramas", rev_id="0004", metadata=metadata2)
print(union.down_revision, union.is_merge_point)  # => ('0003a', '0003b') True
alembic(command.upgrade, "head", metadata=metadata2)
with engine.connect() as c:
    print(c.execute(text("SELECT version_num FROM alembic_version")).all())  # => [('0004',)]
```

Un *merge* no ordena `0003a` y `0003b`: si las dos tocan la misma columna, hay un conflicto que Alembic no ve. Un test que falle con más de una cabeza (capítulo 23) lo saca a la luz en la *pull request* de quien llegó segundo, que puede rehacer su revisión encima cambiando `down_revision`.

## *Expand/contract*: cambios sin parada

El renombrado de antes es atómico en la base de datos, pero no en tu despliegue. Durante unos minutos conviven instancias con el código viejo (que escribe en `nombre`) y con el nuevo (que lee `nombre_completo`). Si la migración renombra la columna antes de que mueran las viejas, estas fallan; si después, fallan las nuevas. La técnica para evitarlo es partir el cambio en fases compatibles hacia atrás:

1. **Expand.** Migración que solo añade: la columna `nombre_completo`, nullable. El código viejo la ignora.
2. **Código de transición.** Despliegas una versión que escribe en las dos columnas y lee de la nueva si tiene valor.
3. **Rellenar** (*backfill*) las filas antiguas por lotes, con un script o una tarea, no dentro de la migración.
4. **Cambiar las lecturas** a la columna nueva y dejar de escribir en la vieja.
5. **Contract.** Una migración posterior, con todo el código ya actualizado, pone `NOT NULL` y borra `nombre`.

Entre cada migración hay un despliegue. En PostgreSQL, además, `CREATE INDEX` bloquea las escrituras mientras dura; `CREATE INDEX CONCURRENTLY` no, pero no puede ir dentro de una transacción, y Alembic abre una. `autocommit_block()` confirma la transacción en curso, ejecuta el bloque en modo *autocommit* y abre otra después:

```py
def upgrade():
    op.execute("SET lock_timeout = '5s'")
    op.add_column("usuarios", sa.Column("nombre_completo", sa.String(50)))
    with op.get_context().autocommit_block():
        op.create_index("ix_usuarios_email", "usuarios", ["email"],
                        postgresql_concurrently=True)
```

Comprobado con PostgreSQL 18: Alembic emite `COMMIT`, el `CREATE INDEX CONCURRENTLY` y un nuevo `BEGIN`. El `lock_timeout` hace que un `ALTER TABLE` atascado detrás de una consulta larga falle en 5 segundos en vez de quedarse en cola bloqueando a todas las que llegan detrás. Qué bloquea cada `ALTER` es cosa del motor (*Bases de datos relacionales por dentro*).

## Modo offline: el SQL sin ejecutarlo

A veces un DBA revisa y aplica un fichero `.sql` en vez de ejecutar Alembic contra producción. `alembic upgrade 0001:0002 --sql` (o `sql=True` desde Python) recorre las revisiones sin conexión y escribe el SQL en `output_buffer`. Por eso `env.py` tiene una rama `is_offline_mode()` que configura un dialecto en vez de una conexión; con `dialect_name="postgresql"` obtienes SQL de PostgreSQL sin servidor:

```python
salida = io.StringIO()
cfg = Config("alembic.ini", output_buffer=salida, stdout=io.StringIO())
cfg.attributes.update(metadata=metadata2, dialecto="postgresql")
command.upgrade(cfg, "0001:0002", sql=True)
lineas = [l for l in salida.getvalue().splitlines() if l and not l.startswith("--")]
print(lineas[0], lineas[-1])  # => BEGIN; COMMIT;
for linea in lineas[1:-1]:
    print(linea)
```

```text
ALTER TABLE usuarios RENAME nombre TO nombre_completo;
ALTER TABLE usuarios ALTER COLUMN email TYPE VARCHAR(200);
ALTER TABLE usuarios ADD COLUMN activo BOOLEAN DEFAULT true NOT NULL;
UPDATE usuarios SET email=lower(usuarios.email);
UPDATE alembic_version SET version_num='0002' WHERE alembic_version.version_num = '0001';
```

El mismo `batch_alter_table` que en SQLite recreó la tabla aquí son tres `ALTER TABLE`: el modo batch solo copia cuando el dialecto lo necesita. Hay DDL transaccional, así que todo va entre `BEGIN` y `COMMIT`. El rango `0001:0002` es obligatorio si no empiezas desde la base, porque sin conexión Alembic no puede leer `alembic_version`, y por lo mismo una migración que lea filas con `op.get_bind()` no funciona offline.

## Configuración en `pyproject.toml` (1.16+)

Desde la 1.16, la configuración "de código" puede ir en `pyproject.toml`, en `[tool.alembic]`; `alembic init --template pyproject migraciones` genera ese esqueleto. Lo que queda en `alembic.ini` es solo lo "de despliegue": la URL y el logging. Si `env.py` lee la URL de tus *settings* (capítulo 7), puedes prescindir de `alembic.ini`:

```toml
[tool.alembic]
script_location = "%(here)s/migraciones"
file_template = "%%(year)d_%%(month).2d_%%(day).2d-%%(rev)s_%%(slug)s"
prepend_sys_path = ["."]

[[tool.alembic.post_write_hooks]]
name = "ruff"
type = "module"
module = "ruff"
options = "check --fix REVISION_SCRIPT_FILENAME"
```

Desde Python, `Config(toml_file="pyproject.toml")`. Las listas son listas de TOML de verdad, sin el separador de rutas del INI, y los `post_write_hooks` pasan un linter por cada revisión recién generada.

## Resumen

- Alembic versiona el esquema: cada revisión es un módulo con `revision`, `down_revision`, `upgrade()` y `downgrade()`. Todos los subcomandos son funciones de `alembic.command` y se pueden llamar desde Python.
- `env.py` es un programa que tú controlas: abre la conexión, pasa `target_metadata` y decide entre modo online y offline. `config.attributes` permite inyectarle una conexión.
- `RevisionMap` construye un grafo: cabeza es la revisión sin sucesoras; dos cabezas hacen ambiguo `head` y se resuelven con `alembic merge`.
- `alembic_version` guarda una fila por cabeza aplicada; `HeadMaintainer` la actualiza tras cada paso.
- Autogenerate compara `MetaData` con la base reflejada mediante comparadores (plugins desde la 1.18). No detecta renombrados (salen como borrar y crear), restricciones sin nombre ni datos: revisa siempre el borrador.
- Las migraciones de datos usan `sa.table()` ligeros, nunca los modelos ORM. En SQLite, `batch_alter_table` recrea la tabla cuando hace falta.
- *Expand/contract* parte un cambio incompatible en migraciones compatibles con despliegues entre ellas; en PostgreSQL, `autocommit_block()` y `lock_timeout` para no bloquear.
- `--sql` genera el SQL sin conexión; `alembic check` falla si los modelos tienen cambios sin migración.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Tu compañero dice: "Alembic ordena las migraciones por la fecha del nombre del fichero, por eso uso <code>file_template</code> con fecha". ¿Qué parte es verdad y qué parte no?</summary>

La fecha en el nombre solo ordena los ficheros **en el explorador**. Alembic ignora el nombre: `ScriptDirectory` carga todos los módulos de `versions/` y `RevisionMap` construye el grafo con `revision` y `down_revision`. El orden de aplicación es el de ese grafo, de las bases a las cabezas.

Si Ana crea su revisión el lunes y Luis el martes, ambas desde `0002`, la fecha sugiere "primero la de Ana", pero para Alembic son hermanas: dos cabezas, `upgrade head` falla y hace falta un *merge*. La fecha en el nombre es comodidad, no corrección.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una función <code>operaciones_peligrosas(engine, metadata)</code> que devuelva las tablas y columnas que autogenerate propondría <em>borrar</em>, para usarla en CI como aviso.</summary>

`compare_metadata` devuelve tuplas cuyo primer elemento es el tipo de operación; las de borrado son `remove_table` y `remove_column`. Basta con filtrarlas:

```python
def operaciones_peligrosas(motor, md):
    with motor.connect() as c:
        diffs = compare_metadata(MigrationContext.configure(c), md)
    peligrosas = []
    for d in diffs:
        if isinstance(d, tuple) and d[0] == "remove_table":
            peligrosas.append(f"tabla {d[1].name}")
        elif isinstance(d, tuple) and d[0] == "remove_column":
            peligrosas.append(f"columna {d[2]}.{d[3].name}")
    return peligrosas

md_olvidadizo = MetaData()
Table("usuarios", md_olvidadizo, Column("id", Integer, primary_key=True),
      Column("nombre_completo", String(50)), Column("email", String(200)),
      Column("activo", Boolean))
print(operaciones_peligrosas(engine, md_olvidadizo))  # => []
print(operaciones_peligrosas(engine, MetaData()))  # => ['tabla usuarios']
```

El segundo caso simula el error más común: un `env.py` que no importa los modelos. El `MetaData` está vacío y autogenerate propone borrar todas las tablas. `modify_type` y similares vienen como listas de tuplas, por eso el `isinstance`. En CI lo pondrías como un aviso que exige confirmar en la revisión, no como un error, porque a veces borrar es justo lo que quieres.
</details>

<details class="ej" markdown="1">
<summary>3. Hay que pasar <code>pedidos.estado</code> de <code>VARCHAR</code> a un ENUM de PostgreSQL en una tabla con 40 millones de filas y la API no puede parar. ¿Cómo lo planteas con Alembic?</summary>

Un `op.alter_column("pedidos", "estado", type_=sa.Enum(...))` directo hace un `ALTER COLUMN ... TYPE ... USING`, que **reescribe la tabla** con un bloqueo exclusivo: la API se queda sin `pedidos` durante minutos. Con *expand/contract*:

1. **Expand**: `CREATE TYPE` y una columna `estado_v2` nullable de ese tipo, con `SET lock_timeout` al principio. Son operaciones rápidas.
2. Desplegar código que escribe en las dos columnas.
3. *Backfill* por lotes fuera de la migración (`UPDATE ... WHERE id BETWEEN ...`, confirmando cada lote).
4. Desplegar código que lee `estado_v2`.
5. **Contract**: `NOT NULL` en `estado_v2` (un `CHECK ... NOT VALID` seguido de `VALIDATE CONSTRAINT` evita el escaneo con bloqueo exclusivo), borrar `estado` y renombrar.

Autogenerate no ve los valores de un ENUM: añadir uno después es otra migración escrita a mano (`ALTER TYPE ... ADD VALUE`).
</details>
