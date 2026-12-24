# El mapa de SQLAlchemy

SQLAlchemy tiene fama de librería enorme, y lo es: el paquete instalado pasa de las doscientas mil líneas de Python (con su documentación interna), repartidas entre motores, pools, compiladores, dialectos, tipos, un ORM completo y extensiones. Cuando algo falla (una conexión que no vuelve al pool, un `SELECT` que se lanza cien veces, un tipo que se guarda raro en SQLite), el error rara vez dice en qué capa está el problema. Sin un mapa, depurar SQLAlchemy es ir pegando `echo=True` y rezar.

Este capítulo es ese mapa. Vas a empezar por debajo de SQLAlchemy, con el módulo `sqlite3` a pelo, para ver qué problema resuelve exactamente. Luego verás las capas (Core y ORM), qué es un dialecto y qué es un driver, qué cambió con el estilo 2.x, qué trae la 2.1 y cómo leer su código fuente, incluidas las partes que se compilan con Cython. El resto de la parte II baja a cada pieza de Core: conexiones y pool (capítulo 11), compilación de SQL (capítulo 12) y metadatos y tipos (capítulo 13).

## Debajo de todo: la DBAPI (PEP 249)

Python no habla con las bases de datos: lo hacen los **drivers**, librerías como `sqlite3` (en la biblioteca estándar), `psycopg` para PostgreSQL o `pymysql` para MySQL. Para que no tuvieras que aprender una API por driver, a finales de los noventa se acordó una interfaz común, la **DBAPI**, cuya versión actual (2.0) es el PEP 249. Define muy poco:

- Una función `connect(...)` que devuelve una **conexión**, con `cursor()`, `commit()`, `rollback()` y `close()`.
- Un **cursor**, con `execute(sql, parámetros)`, `executemany(...)`, `fetchone()`, `fetchall()` y el atributo `description` (nombres y tipos de las columnas).
- Unas cuantas excepciones con jerarquía fija (`IntegrityError`, `OperationalError`…) y tres atributos de módulo: `apilevel`, `threadsafety` y `paramstyle`.

Así se ve con `sqlite3`, sin nada encima:

```python
import sqlite3

con = sqlite3.connect(":memory:")
cur = con.cursor()
cur.execute("CREATE TABLE usuarios (id INTEGER PRIMARY KEY, nombre TEXT)")
cur.executemany("INSERT INTO usuarios (nombre) VALUES (?)", [("Ana",), ("Luis",)])
con.commit()

cur.execute("SELECT id, nombre FROM usuarios WHERE nombre = ?", ("Ana",))
print(cur.fetchall())  # => [(1, 'Ana')]
print([d[0] for d in cur.description])  # => ['id', 'nombre']
print(sqlite3.apilevel, sqlite3.paramstyle)  # => 2.0 qmark
con.close()
```

Funciona, pero fíjate en lo que el PEP 249 **no** unifica:

- **El estilo de los parámetros.** `paramstyle` puede ser `qmark` (`?`), `numeric` (`:1`), `named` (`:nombre`), `format` (`%s`) o `pyformat` (`%(nombre)s`). Cada driver elige el suyo:

  ```python
  import psycopg

  print(psycopg.paramstyle)  # => pyformat
  ```

  El mismo `WHERE nombre = ?` de SQLite es `WHERE nombre = %(nombre)s` en psycopg. Si escribes SQL a mano, lo escribes para un driver concreto.
- **El SQL.** La DBAPI pasa el texto tal cual. `LIMIT 10 OFFSET 20`, `RETURNING`, las comillas de los identificadores, `TRUE`/`1`, los tipos de las columnas o cómo se escribe un *upsert* dependen de la base de datos.
- **Las transacciones.** El PEP dice que la conexión empieza en una transacción implícita y que `commit()` la confirma, pero los drivers se lo toman con libertad. `sqlite3`, en su modo heredado (el de por defecto todavía en Python 3.14 y 3.15), **no** abre transacción antes de un `SELECT` ni de un `CREATE TABLE`, solo antes de `INSERT`/`UPDATE`/`DELETE`. Lo verás en el capítulo 11.
- **Las conexiones.** Abrir una conexión a PostgreSQL cuesta un viaje TCP, quizá un *handshake* TLS y una autenticación. La DBAPI no trae pool: cada `connect()` es una conexión nueva.
- **Los tipos.** `sqlite3` no tiene fechas ni decimales de verdad; psycopg sí. Qué objeto Python te devuelve una columna depende del driver.

SQLAlchemy existe para tapar esos huecos sin esconder el SQL. Esa es su filosofía desde el principio: no pretende que la base de datos sea una colección de objetos, sino darte herramientas para generar SQL correcto para cada base de datos y gestionar conexiones y transacciones de forma uniforme.

## Las dos mitades: Core y ORM

SQLAlchemy son dos librerías, una encima de otra:

![Diagrama de capas. Arriba, el ORM: Session (unidad de trabajo, mapa de identidad) y el mapper; DeclarativeBase, Mapped, relationship y la carga de relaciones. Una flecha baja del ORM a Core: el ORM genera sentencias Core y las ejecuta. Core contiene el lenguaje de expresiones SQL (select(), insert(), text(), tstring()), los metadatos y tipos (MetaData, Table, Column, TypeEngine), Engine, Connection, Pool y Result, y el dialecto (compilador SQL, tipos, aislamiento y errores). Otra flecha baja de Core al driver DBAPI (sqlite3, psycopg…), con la llamada cursor.execute(sql, parámetros).](figures/10-sqlalchemy-layers.svg "Las dos mitades de SQLAlchemy y el driver debajo")

**Core** es todo lo que no sabe nada de tus clases: describe tablas (`Table`), construye sentencias como objetos Python (`select(usuarios).where(...)`), las compila al SQL del dialecto, gestiona conexiones y devuelve filas. **El ORM** se apoya en Core: traduce tus clases a tablas, guarda los cambios de tus objetos y, cuando hace falta, genera sentencias Core y las ejecuta por una `Connection`.

Esa última frase es la clave para depurar. Todo lo que hace el ORM acaba pasando por el mismo embudo que tu SQL de Core. Puedes comprobarlo con un evento que se dispara justo antes de llamar al driver y que anota qué funciones de SQLAlchemy hay en la pila:

```python
import traceback

from sqlalchemy import String, create_engine, event, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

class Base(DeclarativeBase):
    pass

class Usuario(Base):
    __tablename__ = "usuarios"
    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(50))

motor = create_engine("sqlite://")
Base.metadata.create_all(motor)

pila = []

@event.listens_for(motor, "do_execute")
def espia(cursor, statement, parameters, context):
    marcos = traceback.extract_stack()
    pila[:] = [m.name for m in marcos if "sqlalchemy" in m.filename and "event" not in m.filename]

with motor.connect() as conn:
    conn.execute(select(Usuario.__table__))
print(pila)  # => ['execute', '_execute_on_connection', '_execute_clauseelement', '_execute_context', '_exec_single_context']

with Session(motor) as sesion:
    sesion.scalars(select(Usuario))
print(pila[:3])  # => ['scalars', '_execute_internal', 'orm_execute_statement']
print(pila[3:])  # => ['execute', '_execute_on_connection', '_execute_clauseelement', '_execute_context', '_exec_single_context']
```

La consulta del ORM empieza en `Session.scalars`, pasa por `orm_execute_statement` (en `sqlalchemy/orm/context.py`) y desemboca en el mismo `Connection.execute` de `sqlalchemy/engine/base.py` que la de Core. El evento `do_execute` se dispara dentro de `_exec_single_context`, justo donde SQLAlchemy llamaría a `cursor.execute()` del driver. Los nombres que empiezan por `_` son internos y pueden cambiar entre versiones, pero el recorrido (sesión → conexión → compilación → contexto de ejecución → driver) es estable desde la 1.4.

Consecuencias prácticas:

- Los **eventos de Core** (`before_cursor_execute`, `handle_error`…) ven también el SQL del ORM. Es la forma de medir o registrar todo el SQL de una aplicación (capítulo 25).
- El **pool**, el **aislamiento** y la **caché de compilación** son de Core: la `Session` no tiene los suyos, usa los del engine.
- Puedes mezclar los dos estilos en la misma transacción: `sesion.execute(update(...))` o `sesion.connection()` te dan Core dentro de la unidad de trabajo del ORM.

Una regla de lectura: si un problema aparece igual con `conn.execute(select(tabla))` que con `sesion.scalars(select(Clase))`, está en Core o más abajo. Si solo aparece con el ORM (cargas perezosas, `flush` inesperados, objetos expirados), está en la parte III de este libro.

## Dialecto y driver: lo que dice la URL

La URL de conexión decide dos cosas distintas:

![La URL postgresql+psycopg://ana:secreto@db.example.com:5432/tienda partida en sus piezas: postgresql es el dialecto; psycopg, después del signo más, el driver; ana:secreto, después de ://, el usuario y la contraseña; db.example.com:5432, después de la arroba, el host y el puerto; y tienda, después de la barra, la base de datos.](figures/10-database-url.svg "Las partes de una URL de conexión")

- El **dialecto** sabe qué SQL entiende la base de datos: cómo se escribe un `LIMIT`, qué tipos existen, cómo se consultan las tablas del catálogo, qué niveles de aislamiento hay.
- El **driver** es el módulo DBAPI que habla el protocolo: `psycopg`, `psycopg2`, `asyncpg`, `pg8000`… Cada combinación dialecto + driver es una clase de SQLAlchemy.

Si omites el driver, se usa el de por defecto. En la 2.1 cambió el de PostgreSQL: ahora es **psycopg 3**, no psycopg2.

```python
from sqlalchemy import create_engine, make_url

url = make_url("postgresql://ana:secreto@db.example.com:5432/tienda")
print(url)  # => postgresql://ana:***@db.example.com:5432/tienda
print(url.get_backend_name(), url.get_driver_name())  # => postgresql psycopg

pg = create_engine(url)
print(type(pg.dialect).__name__, pg.dialect.paramstyle)  # => PGDialect_psycopg pyformat

lite = create_engine("sqlite://")
print(type(lite.dialect).__name__, lite.dialect.paramstyle)  # => SQLiteDialect_pysqlite qmark
```

Dos detalles que conviene notar. El primero: `str(url)` oculta la contraseña con `***`; si necesitas la URL completa (por ejemplo, para Alembic), es `url.render_as_string(hide_password=False)`, y nunca debería acabar en un log. El segundo: `create_engine` con una URL de PostgreSQL **no se ha conectado a nada**, aunque el servidor `db.example.com` no exista. Importa el driver (`psycopg` tiene que estar instalado) y prepara el dialecto y el pool, pero la primera conexión se abre al primer `connect()`. Lo verás con detalle en el capítulo 11.

¿Qué hay dentro de un dialecto? Una clase con piezas intercambiables, todas en `sqlalchemy/dialects/<base>/`:

```python
d = pg.dialect
print(d.statement_compiler.__name__)  # => PGCompiler_psycopg
print(d.type_compiler_cls.__name__)  # => PGTypeCompiler
print(d.preparer.__name__)  # => PGIdentifierPreparer_psycopg
print(d.execution_ctx_cls.__name__)  # => PGExecutionContext_psycopg
```

- El **compilador de sentencias** convierte el árbol de `select(...)` en texto SQL (capítulo 12).
- El **compilador de tipos** decide que un `String(50)` es `VARCHAR(50)` y un `Uuid` es `UUID` en PostgreSQL pero `CHAR(32)` en SQLite (capítulo 13).
- El **preparador de identificadores** pone comillas a los nombres que lo necesitan (`"user"` en PostgreSQL, porque `user` es palabra reservada).
- El **contexto de ejecución** acompaña a cada sentencia mientras se ejecuta: procesa parámetros, recoge claves primarias generadas y prepara el `Result`.

La clase base de todos es `DefaultDialect`, en `sqlalchemy/engine/default.py`, y la interfaz que deben cumplir está documentada en `sqlalchemy/engine/interfaces.py` (`Dialect`). Métodos como `do_execute`, `do_commit`, `do_ping` o `is_disconnect` son los puntos donde SQLAlchemy toca el driver; si un día tienes que entender por qué una desconexión no se detecta, `is_disconnect` del dialecto es el sitio.

## El estilo 2.x: explícito o nada

Si has leído código de SQLAlchemy de antes de 2023, habrás visto cosas que ya no existen. La serie 1.x permitía:

- `engine.execute("SELECT ...")` sin conexión explícita, con un *autocommit* implícito que hacía `COMMIT` si el texto "parecía" una escritura.
- Ejecutar cadenas sin envolverlas, `session.query(Usuario).filter(...)` como única forma de consultar con el ORM, y sentencias "ligadas" a un engine (`metadata.bind`).

La 1.4 (2021) introdujo el estilo nuevo como opción (`future=True`) y la 2.0 (2023) quitó el viejo. Las reglas del estilo 2.x son pocas:

1. **Se ejecuta en una conexión o una sesión**, que obtienes y cierras tú, normalmente con `with`.
2. **Las transacciones son explícitas**: la conexión empieza una sola (el *autobegin*) y nada se confirma sin `commit()`. Lo que no confirmes se deshace al cerrar.
3. **El SQL en texto va envuelto en `text()`** (o en `tstring()` desde la 2.1). Una cadena suelta no es ejecutable:

```python
from sqlalchemy import text
from sqlalchemy.exc import ObjectNotExecutableError

with lite.connect() as conn:
    try:
        conn.execute("SELECT 1")
    except ObjectNotExecutableError as e:
        print(e)  # => Not an executable object: 'SELECT 1'
    print(conn.execute(text("SELECT 1 + 1")).scalar())  # => 2
```

4. **Una sola forma de consultar**: `select()` sirve para Core y para el ORM. `session.query()` sigue existiendo como API heredada, pero la documentación de la 2.x ya no la usa en ejemplos nuevos.

En el código también queda rastro: `create_engine(..., future=False)` lanza `ArgumentError` (lo ves en `create_engine`, en `sqlalchemy/engine/create.py`: "The 'future' parameter passed to create_engine() may only be set to True").

Este punto es importante si revisas código generado por IA. Los modelos de lenguaje se han entrenado con muchos años de SQLAlchemy 1.x, y es habitual que propongan `engine.execute(...)`, `session.query(...).get(id)`, `declarative_base()` del módulo `ext.declarative` o `conn.execute("SELECT ...")`. Lo primero falla en 2.x, lo segundo y lo tercero funcionan con avisos de obsolescencia o como API heredada, y lo cuarto falla con el error de arriba. Si ves cualquiera de ellos, el resto del código probablemente también sigue patrones de 1.x (por ejemplo, contar con un autocommit que ya no existe).

## Qué trae la 2.1

La 2.1.0 salió el 24 de septiembre de 2026 y este libro está escrito con la 2.1.9 (16 de noviembre de 2026). No es una ruptura como la 2.0: casi todo el código 2.0 funciona sin cambios. Lo que más te va a afectar, con el capítulo donde se trata:

- **Requisitos.** Python 3.11 o posterior, con *wheels* también para Python *free-threaded*. `greenlet` ya no se instala por defecto: para `sqlalchemy.ext.asyncio` necesitas `pip install "sqlalchemy[asyncio]"` (capítulo 20).
- **Drivers por defecto.** `postgresql://` usa psycopg 3 y `oracle://` usa python-oracledb.
- **Core.** `tstring()` para las *template strings* de Python 3.14 (capítulo 12); la clave de la caché de compilación se genera en Cython, entre 1,5 y 2,2 veces más rápido según el *changelog* (capítulo 12); `Select.params()` ya no clona el árbol; `filter_by()` busca en todas las tablas del `FROM` y avisa si un nombre es ambiguo; nuevos `CreateView`, `CreateTableAs` y `Delete.using()`.
- **Tipos y esquema.** `Float` ya no hereda de `Numeric`; los tipos con nombre de PostgreSQL (`ENUM`, `DOMAIN`) pertenecen al `MetaData`, no a una tabla; `Computed` ya no es `STORED` por defecto, porque PostgreSQL 18 admite columnas `VIRTUAL` (capítulo 13).
- **Tipado.** `Row` y `Result` son genéricos por columna (`Row[int, str]`), y `Table` puede tiparse con `TypedColumns`.
- **ORM.** El *autoflush* es incondicional, también antes de sentencias Core y `text()` ejecutadas en la sesión (capítulo 15); la `Session` acepta `execution_options`; el mapeo como *dataclass* entrega los valores por defecto con un descriptor (capítulo 14); `back_populates` admite un *callable* y `selectinload` gana `chunksize` (capítulos 17 y 18).
- **Pool.** Las conexiones que nadie cierra se recogen con `weakref.finalize()` y se arreglaron varios casos de cancelación en asyncio (capítulo 11).

Para el detalle, la fuente es la guía *What's New in SQLAlchemy 2.1?* y el *changelog* de la 2.1 en docs.sqlalchemy.org.

## Cómo leer el código de SQLAlchemy

Este libro te va a mandar a menudo al código fuente, así que conviene saber orientarse. Todo está en el paquete `sqlalchemy` de tu entorno virtual:

```python
import pathlib

import sqlalchemy

raiz = pathlib.Path(sqlalchemy.__file__).parent
print(sqlalchemy.__version__)  # => 2.1.9
print(sorted(p.name for p in raiz.iterdir() if p.is_dir() and not p.name.startswith("_")))  # => ['connectors', 'dialects', 'engine', 'event', 'ext', 'future', 'orm', 'pool', 'sql', 'testing', 'util']
```

Los directorios que más vas a visitar:

| Directorio | Qué contiene | Ficheros clave |
|---|---|---|
| `engine/` | `Engine`, `Connection`, `Result`, el dialecto por defecto | `base.py`, `create.py`, `default.py`, `result.py` |
| `pool/` | Los pools y sus eventos | `base.py`, `impl.py` |
| `sql/` | Expresiones, compilador, esquema y tipos | `elements.py`, `selectable.py`, `compiler.py`, `schema.py`, `type_api.py`, `sqltypes.py`, `cache_key.py` |
| `orm/` | Mapper, sesión, unidad de trabajo, carga | `mapper.py`, `session.py`, `unitofwork.py`, `context.py`, `strategies.py` |
| `dialects/` | Un subdirectorio por base de datos | `postgresql/base.py`, `sqlite/base.py`… |
| `util/` | Utilidades internas (colecciones, caché LRU, concurrencia) | `_collections.py`, `langhelpers.py` |

### Las piezas en Cython

Algunas partes calientes (las que se ejecutan por cada fila o por cada sentencia) están compiladas con **Cython**. En SQLAlchemy 2.x se usa el "modo Python puro" de Cython: el fuente es un `.py` normal que se puede importar sin compilar, con anotaciones que Cython entiende. Al lado está el módulo compilado (`.so` en Linux y macOS, `.pyd` en Windows), y Python carga ese en preferencia al `.py`, porque el importador busca primero extensiones compiladas.

Los ficheros terminan en `_cy.py`: `engine/_row_cy.py` (las filas), `engine/_result_cy.py`, `engine/_processors_cy.py` (conversiones de tipos), `sql/_cache_key_cy.py` (la clave de caché), `util/_collections_cy.py`… Si Cython no está disponible, cada uno se apoya en `sqlalchemy/util/cython.py`, un módulo que imita la API de Cython con funciones que no hacen nada (`cclass = _no_op`, `compiled = False`). Puedes preguntar qué se cargó:

```python
from sqlalchemy.sql import _cache_key_cy
from sqlalchemy.util._has_cython import HAS_CYEXTENSION

print(HAS_CYEXTENSION, _cache_key_cy._is_compiled())
```

Con los *wheels* oficiales, ambos valen `True`. Si instalas desde el código fuente sin compilador, valen `False` y todo funciona igual, solo que más despacio. Para leer el código, esto significa que el `.py` es siempre la referencia: lo que ejecuta el `.so` sale de ese mismo fuente. Si pones un `breakpoint()` en un `_cy.py` y no se detiene, es porque se está usando el compilado.

### Trucos para no perderse

- **Empieza por la API pública y baja.** `Connection.execute` → `_execute_clauseelement` → `_compile_w_cache` (en `sql/elements.py`) → `_execute_context`. Cada paso está en pocos cientos de líneas.
- **Los guiones bajos importan.** Lo documentado (`select`, `Connection`, `TypeDecorator`, los eventos) es estable. Lo que empieza por `_` (`_generate_cache_key`, `_ConnectionFairy`) es interno: este libro lo usa para enseñarte el mecanismo, pero no construyas encima, porque puede cambiar en una versión menor.
- **Mira el SQL y los parámetros.** `create_engine(url, echo=True)` registra cada sentencia en el *logger* `sqlalchemy.engine.Engine`; `echo_pool=True` hace lo mismo con el pool en `sqlalchemy.pool`. Para un objeto suelto, `str(stmt)` o `stmt.compile(dialect=...)` (capítulo 12).
- **Usa `inspect`.** `sqlalchemy.inspect()` es una puerta de entrada uniforme: sobre un engine te da un `Inspector` para leer el esquema (capítulo 13); sobre un objeto del ORM, su estado (capítulo 14).

## Resumen

- La DBAPI (PEP 249) unifica la forma de conectar, ejecutar y leer filas, pero no el SQL, el estilo de parámetros (`qmark`, `pyformat`…), las transacciones, el pool ni los tipos.
- SQLAlchemy son dos capas: **Core** (expresiones SQL, metadatos y tipos, engine, conexiones, pool, dialectos) y **el ORM**, que genera sentencias Core y las ejecuta por el mismo `Connection.execute`.
- La URL elige **dialecto** (qué SQL) y **driver** (qué módulo DBAPI). En la 2.1, `postgresql://` usa psycopg 3.
- Un dialecto agrupa compilador de sentencias, compilador de tipos, preparador de identificadores y contexto de ejecución; `DefaultDialect` está en `engine/default.py`.
- Estilo 2.x: conexión o sesión explícitas, transacciones explícitas con *autobegin*, SQL en texto dentro de `text()` y `select()` para todo.
- La 2.1 pide Python 3.11+, saca `greenlet` de la instalación por defecto, añade `tstring()`, acelera la clave de caché con Cython y simplifica el *autoflush*.
- Las partes calientes están en ficheros `_cy.py` compilados con Cython en modo Python puro; el `.py` es la referencia para leerlas.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero dice: «Si uso el ORM, el pool y el nivel de aislamiento los configuro en la Session». ¿Es cierto? Explica por qué con lo que has visto del recorrido de una consulta.</summary>

No. La `Session` no tiene pool ni aislamiento propios: cuando necesita ejecutar algo, pide una `Connection` al engine al que está ligada (la primera vez dentro de cada transacción) y ejecuta las sentencias por `Connection.execute`, igual que harías tú con Core. Lo has visto en la pila del evento `do_execute`: tras `Session.scalars` y `orm_execute_statement` vienen `execute`, `_execute_clauseelement` y `_execute_context` de `engine/base.py`.

Por eso el pool (`pool_size`, `pool_pre_ping`…) se configura en `create_engine`, y el aislamiento se configura en el engine (`isolation_level=`) o por conexión con `execution_options` (capítulo 11). La sesión puede pasar opciones de ejecución a esas conexiones (en la 2.1, también con `Session(execution_options=...)`), pero quien las aplica es Core.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una función <code>sql_para(url)</code> que, sin conectarse a nada, devuelva el nombre del dialecto, el del driver y su <code>paramstyle</code> para una URL. Pruébala con <code>sqlite://</code> y <code>postgresql+psycopg://u:p@localhost/db</code>.</summary>

`create_engine` no se conecta, así que basta con crearlo y mirar el dialecto. Hay que tener instalado el driver, porque `create_engine` lo importa (`import_dbapi()` del dialecto):

```python
def sql_para(url):
    d = create_engine(url).dialect
    return d.name, d.driver, d.paramstyle

print(sql_para("sqlite://"))  # => ('sqlite', 'pysqlite', 'qmark')
print(sql_para("postgresql+psycopg://u:p@localhost/db"))  # => ('postgresql', 'psycopg', 'pyformat')
```

Si solo quieres la información de la URL sin importar el driver, `make_url(url).get_backend_name()` sirve para el dialecto, pero el `paramstyle` lo da el módulo DBAPI, así que hay que cargarlo. Otra opción es `make_url(url).get_dialect()`, que devuelve la clase del dialecto sin instanciarla.
</details>

<details class="ej" markdown="1">
<summary>3. Un asistente de IA te propone este código para un script de mantenimiento: <code>engine = create_engine(URL); engine.execute("DELETE FROM sesiones WHERE caducada")</code>. ¿Qué pasa con SQLAlchemy 2.1? Reescríbelo en estilo 2.x y explica qué cambia en las transacciones.</summary>

`Engine.execute` ya no existe en 2.x, así que falla con `AttributeError`. Aunque existiera, la cadena suelta no se puede ejecutar (`ObjectNotExecutableError`): hay que envolverla en `text()`. Y lo más peligroso: en 1.x ese `DELETE` se confirmaba solo, porque el *autocommit* implícito detectaba la palabra `DELETE`. En 2.x nada se confirma sin `commit()`.

```python
with lite.begin() as conn:
    conn.execute(text("CREATE TABLE sesiones (id INTEGER PRIMARY KEY, caducada BOOLEAN)"))
    conn.execute(text("INSERT INTO sesiones (caducada) VALUES (1), (0), (1)"))

with lite.begin() as conn:
    borradas = conn.execute(text("DELETE FROM sesiones WHERE caducada")).rowcount
print(borradas)  # => 2
```

`engine.begin()` abre una conexión, empieza una transacción y, al salir del `with`, hace `COMMIT` si no hubo excepción o `ROLLBACK` si la hubo. Si la IA hubiera "arreglado" solo el `execute` con `with engine.connect() as conn: conn.execute(text(...))` sin `conn.commit()`, el script terminaría sin error y sin borrar nada: la conexión vuelve al pool con un `ROLLBACK`. Es el error más común al migrar de 1.x, y el capítulo 11 explica de dónde sale ese `ROLLBACK`.
</details>
