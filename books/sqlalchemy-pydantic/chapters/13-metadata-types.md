# Metadatos y tipos

Una consulta de Core necesita saber qué columnas tiene una tabla y de qué tipo son: para compilar `usuarios.c.edad >= 18` con un `::INTEGER`, para convertir un `Decimal` antes de enviarlo o una cadena en `datetime` al leer. Esa descripción del esquema vive en Python, en objetos `MetaData`, `Table` y `Column`, y es también la que usan `create_all()`, el ORM (todo modelo declarativo acaba en una `Table`) y Alembic cuando compara tu código con la base de datos para generar migraciones.

En este capítulo vas a ver esos objetos por dentro, el sistema de tipos y sus procesadores, cómo crear tipos propios con `TypeDecorator`, por qué las restricciones necesitan nombres y qué recupera (y qué pierde) la reflexión. Lo que solo existe en PostgreSQL está comprobado a mano con PostgreSQL 18.7.

## `MetaData`, `Table` y `Column`: el esquema como objetos

`MetaData` es un registro de tablas; `Table` describe una tabla y la registra en él al crearse; `Column` describe una columna. Todo está en `sqlalchemy/sql/schema.py`:

```python
import decimal
import enum
import uuid
import warnings

from sqlalchemy import (
    JSON, BigInteger, Boolean, CheckConstraint, Column, DateTime, Enum, ForeignKey,
    Integer, MetaData, Numeric, String, Table, Uuid, create_engine, exc, func,
    inspect, insert, select,
)
from sqlalchemy.dialects import postgresql, sqlite

class Estado(enum.Enum):
    pendiente = "pendiente"
    pagado = "pagado"

md = MetaData()
clientes = Table(
    "clientes", md,
    Column("id", Integer, primary_key=True),
    Column("email", String(120), nullable=False, unique=True),
    Column("alta", DateTime(timezone=True), server_default=func.now()),
)
pedidos = Table(
    "pedidos", md,
    Column("id", Uuid, primary_key=True, default=uuid.uuid4),
    Column("cliente_id", ForeignKey("clientes.id", ondelete="CASCADE"), nullable=False, index=True),
    Column("estado", Enum(Estado), nullable=False),
    Column("total", Numeric(10, 2), nullable=False),
    Column("datos", JSON),
    CheckConstraint("total >= 0", name="total_positivo"),
)

print(list(md.tables))  # => ['clientes', 'pedidos']
print(pedidos.c.cliente_id.type)  # => INTEGER
print([fk.target_fullname for fk in pedidos.foreign_keys])  # => ['clientes.id']
print([c.name for c in pedidos.primary_key])  # => ['id']
```

Algunos detalles que no se ven a simple vista:

- `pedidos.c` es una colección de columnas indexada por nombre; `Table` reúne además `primary_key`, `foreign_keys`, `constraints` e `indexes`.
- `ForeignKey("clientes.id")` se resuelve **tarde**, buscando la tabla en el mismo `MetaData`: puedes declarar las tablas en cualquier orden, y una errata solo falla cuando algo necesita resolverla. `cliente_id` no declara tipo: lo toma de la columna a la que apunta.
- Hay dos tipos de valores por defecto: `default=uuid.uuid4` lo calcula SQLAlchemy en Python al insertar (la base de datos no lo sabe), y `server_default=func.now()` va al DDL y lo aplica el servidor. Alembic solo ve el segundo.
- Un `MetaData` no admite dos tablas con el mismo nombre: `Table("clientes", md, ...)` otra vez lanza `InvalidRequestError: Table 'clientes' is already defined for this MetaData instance` (salvo con `extend_existing=True`).

El ORM no tiene otro sistema: `class Base(DeclarativeBase)` crea un `MetaData` en `Base.metadata`, y cada clase mapeada crea una `Table` en él (`Usuario.__table__`). Todo lo de este capítulo vale igual para tus modelos (capítulo 14).

### Del objeto al DDL

`md.create_all(engine)` recorre las tablas en orden de dependencias (primero `clientes`, luego `pedidos`), comprueba cuáles existen y emite `CREATE TABLE` para las demás. El DDL se compila por dialecto, igual que las consultas (capítulo 12):

```python
def tipos(tabla, dialecto):
    return {c.name: c.type.compile(dialect=dialecto) for c in tabla.c}

print(tipos(pedidos, sqlite.dialect()))  # => {'id': 'CHAR(32)', 'cliente_id': 'INTEGER', 'estado': 'VARCHAR(9)', 'total': 'NUMERIC(10, 2)', 'datos': 'JSON'}
print(tipos(pedidos, postgresql.dialect()))  # => {'id': 'UUID', 'cliente_id': 'INTEGER', 'estado': 'estado', 'total': 'NUMERIC(10, 2)', 'datos': 'JSON'}
print(tipos(clientes, postgresql.dialect())["alta"])  # => TIMESTAMP WITH TIME ZONE
```

Con `print(CreateTable(pedidos).compile(dialect=postgresql.dialect()))` (de `sqlalchemy.schema`) ves la sentencia completa:

```text
CREATE TABLE pedidos (
	id UUID NOT NULL,
	cliente_id INTEGER NOT NULL,
	estado estado NOT NULL,
	total NUMERIC(10, 2) NOT NULL,
	datos JSON,
	PRIMARY KEY (id),
	CONSTRAINT total_positivo CHECK (total >= 0),
	FOREIGN KEY(cliente_id) REFERENCES clientes (id) ON DELETE CASCADE
)
```

En PostgreSQL, `estado` es un tipo propio (`CREATE TYPE estado AS ENUM ('pendiente', 'pagado')`, que `create_all` emite antes), `Uuid` es el `UUID` nativo y la clave primaria entera de `clientes` sale como `SERIAL`. En SQLite, el `Enum` es un `VARCHAR` con la longitud del valor más largo y el `Uuid` son 32 caracteres hexadecimales.

En la 2.1, los tipos con nombre de PostgreSQL (`ENUM`, `DOMAIN`) pertenecen al `MetaData`, no a la tabla: `create_all()` y `Table.create()` los crean si hace falta, `MetaData.drop_all()` los borra después de las tablas y `Table.drop()` ya **no** los borra, porque otra tabla podría usarlos. Y `create_all(checkfirst=...)` acepta el nuevo `CheckFirst` (`CheckFirst.TABLES | CheckFirst.TYPES`…) para elegir qué comprueba antes de crear.

## Tipos: del genérico al dialecto

Los tipos de SQLAlchemy (todos heredan de `TypeEngine`, en `sqlalchemy/sql/type_api.py`) tienen tres niveles:

- **Genéricos** (`Integer`, `String`, `DateTime`, `Uuid`, `Enum`, `JSON`, en `sqlalchemy/sql/sqltypes.py`): describen la intención y cada dialecto elige el tipo real. Son los que deberías usar por defecto.
- **SQL estándar en mayúsculas** (`VARCHAR`, `TIMESTAMP`, `BIGINT`): se escriben siempre igual.
- **Del dialecto** (`postgresql.JSONB`, `postgresql.CITEXT`, `postgresql.INET`): solo existen en una base de datos.

Un tipo hace dos trabajos: decir cómo se escribe en el DDL (lo hace el *compilador de tipos* del dialecto, con un `visit_*` por tipo) y **convertir valores** entre Python y el driver. Para lo segundo, cada tipo puede ofrecer un `bind_processor(dialect)` (Python → driver) y un `result_processor(dialect, coltype)` (driver → Python). Antes de usarlos, el tipo genérico se adapta al dialecto con `dialect_impl()`:

```python
print(type(Numeric(10, 2).dialect_impl(postgresql.dialect())).__name__)  # => _PsycopgNumeric
print(type(Numeric(10, 2).dialect_impl(sqlite.dialect())).__name__)  # => Numeric
```

Los procesadores son la razón por la que SQLite, que solo tiene enteros, reales, texto y blobs, te devuelve objetos Python ricos:

```python
motor = create_engine("sqlite://")
md.create_all(motor)

with motor.begin() as conn:
    conn.execute(insert(clientes), {"email": "ana@example.com"})
    conn.execute(insert(pedidos), {
        "cliente_id": 1, "estado": Estado.pagado,
        "total": decimal.Decimal("10.50"), "datos": {"lineas": [1, 2]},
    })
    fila = conn.execute(select(pedidos)).one()
    crudo = conn.exec_driver_sql("SELECT id, estado, total, datos FROM pedidos").one()

print({k: type(v).__name__ for k, v in fila._mapping.items()})  # => {'id': 'UUID', 'cliente_id': 'int', 'estado': 'Estado', 'total': 'Decimal', 'datos': 'dict'}
print([type(v).__name__ for v in crudo])  # => ['str', 'str', 'float', 'str']
print(crudo[1:])  # => ('pagado', 10.5, '{"lineas": [1, 2]}')
```

`exec_driver_sql` salta el sistema de tipos y te enseña lo que hay de verdad: el UUID como texto hexadecimal, el `Enum` como su nombre, el JSON serializado y el `Decimal` como un número de coma flotante. Cada conversión la hace un procesador; las más calientes (cadenas a fechas, a decimales) están en Cython, en `engine/_processors_cy.py`.

### Lo que los procesadores no arreglan

Esa última conversión es una trampa. SQLite no tiene decimales: una columna `NUMERIC` guarda los números como entero o real, y el procesador reconstruye un `Decimal` a partir de un `float`. Con importes grandes se pierden dígitos:

```python
with motor.begin() as conn:
    conn.execute(insert(pedidos), {
        "cliente_id": 1, "estado": Estado.pendiente,
        "total": decimal.Decimal("12345678901234567.89"),
    })
    total = conn.execute(select(pedidos.c.total).where(pedidos.c.estado == Estado.pendiente)).scalar()
print(total)  # => 12345678901234568.00
```

En PostgreSQL, `NUMERIC` es exacto y psycopg devuelve el `Decimal` intacto. Si tus tests usan SQLite y producción PostgreSQL, un test de importes puede pasar por casualidad o fallar sin motivo real (capítulo 23). La sección siguiente tiene una solución.

La segunda trampa es el `Enum` sin tipo nativo. En SQLite es un `VARCHAR` sin restricción (`create_constraint` es `False` por defecto desde la 1.4), y por defecto SQLAlchemy **no valida las cadenas al escribir**, solo los miembros del enum:

```python
with motor.begin() as conn:
    conn.execute(insert(pedidos), {"cliente_id": 1, "estado": "cancelado", "total": 0})
    try:
        conn.execute(select(pedidos.c.estado)).all()
    except LookupError as e:
        print(str(e).split(".")[0])  # => 'cancelado' is not among the defined enum values
    conn.rollback()
```

El valor inválido entra sin error y explota al **leer**, quizá semanas después. `validate_strings=True` lo rechaza al escribir y `create_constraint=True` añade un `CHECK`. En PostgreSQL, el `ENUM` nativo lo rechaza.

Dos notas más. En la 2.1, `Float` ya no hereda de `Numeric` (los dos heredan de `NumericCommon`): un `isinstance(tipo, Numeric)` ya no ve las `Float`. Y para usar otro tipo en un dialecto concreto está `with_variant`: `String(120).with_variant(postgresql.CITEXT(), "postgresql")`.

## `TypeDecorator`: tus propios tipos

Cuando quieres que una columna guarde un tipo Python que SQLAlchemy no conoce, o guardarlo de otra forma, no escribes un tipo desde cero: **decoras** uno existente. `TypeDecorator` delega el DDL y los procesadores del driver en `impl` y te deja intercalar tus conversiones con `process_bind_param` (al enviar) y `process_result_value` (al leer).

La solución al problema del `Decimal` en SQLite es guardar céntimos en un entero:

```python
from sqlalchemy.types import TypeDecorator

class Dinero(TypeDecorator):
    """Decimal con dos decimales, guardado como céntimos en un BIGINT."""

    impl = BigInteger
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        centimos = value * 100
        if centimos != centimos.to_integral_value():
            raise ValueError(f"más de dos decimales: {value}")
        return int(centimos)

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return decimal.Decimal(value).scaleb(-2)
```

Y, ya que este libro va de Pydantic y SQLAlchemy, un tipo que guarda un modelo de Pydantic como JSON y lo devuelve validado:

```python
from pydantic import BaseModel

class Direccion(BaseModel):
    calle: str
    cp: str

class ModeloJSON(TypeDecorator):
    impl = JSON
    cache_ok = True

    def __init__(self, modelo):
        super().__init__()
        self.modelo = modelo

    def process_bind_param(self, value, dialect):
        return None if value is None else value.model_dump(mode="json")

    def process_result_value(self, value, dialect):
        return None if value is None else self.modelo.model_validate(value)

facturas = Table(
    "facturas", md,
    Column("id", Integer, primary_key=True),
    Column("total", Dinero),
    Column("envio", ModeloJSON(Direccion)),
)
facturas.create(motor)
print(facturas.c.total.type.compile(dialect=postgresql.dialect()))  # => BIGINT

with motor.begin() as conn:
    conn.execute(insert(facturas), {
        "total": decimal.Decimal("12345678901234567.89"),
        "envio": Direccion(calle="Mayor 1", cp="28013"),
    })
    print(conn.exec_driver_sql("SELECT total, envio FROM facturas").one())  # => (1234567890123456789, '{"calle": "Mayor 1", "cp": "28013"}')
    factura = conn.execute(select(facturas)).one()
    print(repr(factura.total))  # => Decimal('12345678901234567.89')
    print(repr(factura.envio))  # => Direccion(calle='Mayor 1', cp='28013')
    print(conn.execute(select(facturas.c.id).where(facturas.c.total > decimal.Decimal("100"))).all())  # => [(1,)]
    try:
        conn.execute(insert(facturas), {"total": decimal.Decimal("1.234")})
    except exc.StatementError as e:
        print(type(e.orig).__name__, e.orig)  # => ValueError más de dos decimales: 1.234
```

Por dentro, `TypeDecorator.bind_processor(dialect)` (en `type_api.py`) devuelve una función que aplica primero tu `process_bind_param` y luego el procesador del `impl` (en `ModeloJSON`, el de `JSON` serializa a texto); al leer, el orden es el inverso. En `total > Decimal("100")`, el parámetro hereda el tipo de la columna (capítulo 12) y el `100` también se convierte a céntimos. Si tu conversión lanza una excepción, llega envuelta en un `StatementError` con la original en `.orig`.

Un límite de `ModeloJSON`: el ORM detecta que **asignas** otro objeto, pero no que modificas un campo del que ya hay (`factura.envio.calle = ...`); reasigna el modelo entero o usa `sqlalchemy.ext.mutable`.

### `cache_ok`

¿Por qué `cache_ok = True`? Porque el tipo forma parte de la clave de caché de cualquier sentencia que lo use (capítulo 12). Con `cache_ok = True`, SQLAlchemy construye la parte del tipo con la clase y los atributos cuyo nombre coincide con un argumento de `__init__` (en `ModeloJSON`, `modelo`), que deben ser *hashables*. Si no lo declaras, avisa y no cachea:

```python
class SinCache(TypeDecorator):
    impl = String

with warnings.catch_warnings(record=True) as avisos:
    warnings.simplefilter("always")
    clave = select(facturas.c.id).where(facturas.c.id.cast(SinCache()) == "1")._generate_cache_key()
print(clave)  # => None
print(str(avisos[0].message).split(".")[0])  # => TypeDecorator SinCache() will not produce a cache key because the ``cache_ok`` attribute is not set to True
```

Pon `cache_ok = True` si el SQL que genera el tipo depende solo de los argumentos de `__init__` y estos son *hashables*; `False` si no es seguro (silencia el aviso y desactiva la caché). Un detalle: `_static_cache_key` lo lee con `self.__class__.__dict__.get("cache_ok")`, así que **no se hereda**: una subclase de `Dinero` tiene que volver a declararlo.

## Restricciones

Además de la clave primaria, SQLAlchemy modela las restricciones habituales como objetos de `schema.py`: `ForeignKeyConstraint` (o `ForeignKey` en la columna, con `ondelete`/`onupdate`), `UniqueConstraint` (o `unique=True`), `CheckConstraint` e `Index` (o `index=True`). Todas se emiten en el `CREATE TABLE` (los índices, en un `CREATE INDEX` aparte) y la base de datos las hace cumplir; SQLAlchemy no las comprueba en Python. Cuando una falla, el driver lanza su excepción y SQLAlchemy la envuelve:

```python
with motor.begin() as conn:
    try:
        conn.execute(insert(clientes), {"email": "ana@example.com"})
    except exc.IntegrityError as e:
        print(type(e.orig).__module__, type(e.orig).__name__)  # => sqlite3 IntegrityError
        print(e.orig)  # => UNIQUE constraint failed: clientes.email
```

`exc.IntegrityError` es la misma clase con cualquier driver, y `e.orig` es la original (`sqlite3.IntegrityError`, `psycopg.errors.UniqueViolation`…). Para saber qué restricción falló (por ejemplo, para devolver un 409), no compares el mensaje, que cambia entre bases de datos: en PostgreSQL usa `e.orig.diag.constraint_name`, y para eso las restricciones necesitan nombres conocidos. Recuerda además que SQLite no aplica las claves foráneas salvo que actives `PRAGMA foreign_keys=ON` en cada conexión (capítulo 11).

## Convenciones de nombres

Si no das nombre a una restricción, SQLAlchemy emite el DDL sin `CONSTRAINT nombre` y la base de datos pone el suyo. Cada una a su manera. PostgreSQL 18 (comprobado a mano, reflejando las tablas del principio del capítulo con prefijo `c13_`) genera:

```text
c13_pedidos_pkey               ← clave primaria
c13_clientes_email_key         ← UNIQUE
c13_pedidos_cliente_id_fkey    ← clave foránea
c13_pedidos_total_check        ← CHECK
```

SQLite, en cambio, no les pone nombre (la reflexión devuelve `None`), y MySQL usa otras reglas. ¿Por qué importa? Porque para **borrar o modificar** una restricción hace falta su nombre. Una migración de Alembic que quite el `UNIQUE` del email necesita escribir `DROP CONSTRAINT c13_clientes_email_key`, y Alembic tiene que adivinar ese nombre o fallar; en SQLite, el modo *batch* de Alembic (que recrea la tabla) necesita nombres para saber qué restricción quitar. Lo verás en el capítulo 22.

La solución es que **tu código** decida los nombres, con una convención en el `MetaData`:

```python
convencion = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}
md_c = MetaData(naming_convention=convencion)
Table("clientes", md_c,
      Column("id", Integer, primary_key=True),
      Column("email", String(120), unique=True))
pedidos_c = Table("pedidos", md_c,
                  Column("id", Integer, primary_key=True),
                  Column("cliente_id", ForeignKey("clientes.id"), index=True),
                  Column("total", Numeric(10, 2)),
                  CheckConstraint("total >= 0", name="total_positivo"))

print(sorted(c.name for c in pedidos_c.constraints))  # => ['ck_pedidos_total_positivo', 'fk_pedidos_cliente_id_clientes', 'pk_pedidos']
print([i.name for i in pedidos_c.indexes])  # => ['ix_pedidos_cliente_id']
print([c.name for c in md_c.tables["clientes"].constraints if c.name.startswith("uq")])  # => ['uq_clientes_email']
```

Las claves del diccionario son abreviaturas del tipo de restricción (`ix`, `uq`, `ck`, `fk`, `pk`) y los valores, plantillas con *tokens*: `%(table_name)s`, `%(column_0_name)s` (la primera columna), `%(column_0_N_name)s` (todas, unidas por `_`), `%(referred_table_name)s` y `%(constraint_name)s` (el `name` que diste). Los nombres se calculan cuando la restricción se asocia a la tabla, con un evento de `sqlalchemy/sql/naming.py`. Algunas consecuencias:

- **La convención por defecto solo nombra índices.** `DEFAULT_NAMING_CONVENTION` es `{"ix": "ix_%(column_0_label)s"}`; por eso los índices tienen nombre y lo demás no.
- **Los `CHECK` necesitan nombre** si la plantilla usa `%(constraint_name)s`. Sin él, `create_all` falla con `InvalidRequestError: Naming convention including %(constraint_name)s token requires that constraint is explicitly named`.
- **Los nombres largos se recortan.** PostgreSQL admite 63 caracteres en un identificador; si la plantilla produce uno más largo, SQLAlchemy lo trunca y le añade un sufijo de 4 caracteres de un hash (`..._columna_da4e`), estable entre ejecuciones.
- **Ponla desde el primer día.** Cambiar la convención en un proyecto existente no renombra nada en la base de datos: hay que migrar los nombres viejos a mano.

Con el ORM se pasa igual: `class Base(DeclarativeBase): metadata = MetaData(naming_convention=convencion)`.

## Reflexión: leer el esquema de la base de datos

La reflexión es el camino inverso: preguntar a la base de datos qué tablas tiene y construir los objetos. La puerta es el `Inspector`, que devuelve `inspect(engine)` (en `sqlalchemy/engine/reflection.py`) y que consulta el catálogo de cada base de datos (`sqlite_master` y `PRAGMA` en SQLite, `pg_catalog` en PostgreSQL) a través de los métodos `get_*` del dialecto:

```python
insp = inspect(motor)
print(insp.get_table_names())  # => ['clientes', 'facturas', 'pedidos']
print([(c["name"], str(c["type"])) for c in insp.get_columns("pedidos")])  # => [('id', 'CHAR(32)'), ('cliente_id', 'INTEGER'), ('estado', 'VARCHAR(9)'), ('total', 'NUMERIC(10, 2)'), ('datos', 'JSON')]
print(insp.get_unique_constraints("clientes"))  # => [{'name': None, 'column_names': ['email']}]
print(insp.get_check_constraints("pedidos"))  # => [{'sqltext': 'total >= 0', 'name': 'total_positivo'}]

reflejado = MetaData()
reflejado.reflect(motor)
print(reflejado.tables["facturas"].c.total.type)  # => BIGINT
```

`MetaData.reflect(engine)` refleja todas las tablas y `Table("pedidos", MetaData(), autoload_with=engine)` solo una. El resultado son objetos `Table` normales con los que puedes consultar. Pero fíjate en lo que se ha perdido:

- **Los tipos son los de la base de datos**, no los tuyos: el `Uuid` vuelve como `CHAR(32)`, el `Enum` de SQLite como `VARCHAR(9)` y `Dinero` como `BIGINT`. Un `TypeDecorator` no deja rastro en el esquema.
- **Los valores por defecto de Python** (`default=uuid.uuid4`) no existen para la base de datos. Solo se reflejan los `server_default`.
- **Los nombres de las restricciones** son los que haya: `None` en SQLite si no usaste convención.
- **El texto de los `CHECK`** vuelve normalizado por el servidor. En PostgreSQL, `total >= 0` se refleja como `total >= 0::numeric` (comprobado con PostgreSQL 18.7), así que comparar el texto de tu código con el reflejado no es fiable.

Esa lista es casi la de lo que el *autogenerate* de Alembic no detecta o detecta mal, porque funciona así: refleja la base de datos y la compara con tu `MetaData` (capítulo 22). Los métodos `get_multi_*` del `Inspector` (desde la 2.0) reflejan muchas tablas con pocas consultas, y Alembic los usa desde la 1.18. El `Inspector` cachea lo que consulta: si cambias el esquema, crea uno nuevo.

## Resumen

- `MetaData` registra tablas; `Table` y `Column` describen el esquema en Python. El ORM crea sus `Table` en `Base.metadata`. `ForeignKey("tabla.col")` se resuelve tarde.
- `default` lo calcula SQLAlchemy en Python; `server_default` va al DDL y lo aplica el servidor.
- `create_all()` compila el DDL por dialecto. En la 2.1, `ENUM` y `DOMAIN` de PostgreSQL pertenecen al `MetaData`: `drop_all()` los borra y `Table.drop()` no.
- Los tipos genéricos se adaptan al dialecto (`dialect_impl`) y convierten valores con `bind_processor`/`result_processor`. `exec_driver_sql` muestra lo que hay de verdad.
- En SQLite, `Numeric` pierde precisión al pasar por `float`, y `Enum` no valida cadenas al escribir (`validate_strings=True`). En la 2.1, `Float` ya no es `Numeric`.
- `TypeDecorator` intercala `process_bind_param` y `process_result_value` con los procesadores de `impl`. Necesita `cache_ok = True`, que no se hereda.
- Las restricciones las aplica la base de datos; los errores llegan como `IntegrityError` con el original en `.orig`.
- Sin nombres explícitos, cada base de datos inventa los suyos. Una `naming_convention` en el `MetaData` los fija, y Alembic los necesita para borrar o modificar restricciones.
- La reflexión (`inspect(engine)`, `reflect`, `autoload_with`) recupera el esquema de la base de datos, pero pierde tipos propios, valores por defecto de Python y el texto original de los `CHECK`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Explica por qué, al reflejar la tabla <code>facturas</code>, la columna <code>total</code> es <code>BIGINT</code> y no <code>Dinero</code>, y qué consecuencias tiene para quien la consulte con la tabla reflejada.</summary>

`Dinero` es un `TypeDecorator`: solo existe en tu código Python. En el DDL se convierte en su `impl` (`BIGINT`), y es lo único que la base de datos guarda. La reflexión lee el catálogo, así que no puede saber que esos enteros eran céntimos.

Quien consulte con la tabla reflejada recibirá enteros en lugar de `Decimal`, y `total > Decimal("100")` comparará con 100, no con 10.000 céntimos: resultados erróneos sin ningún error. Por eso la aplicación debe usar las tablas (o modelos) declarados, no los reflejados. Si necesitas reflejar, puedes sustituir el tipo con el evento `column_reflect` o declarando esa columna en `Table(..., autoload_with=motor)`.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un <code>TypeDecorator</code> llamado <code>EmailNormalizado</code> sobre <code>String(254)</code> que guarde los emails en minúsculas y sin espacios alrededor, y comprueba que una búsqueda por <code>"  ANA@Example.com "</code> encuentra a <code>ana@example.com</code>.</summary>

La conversión va en `process_bind_param`. Como los parámetros de una comparación heredan el tipo de la columna, la búsqueda también se normaliza sin hacer nada más:

```python
class EmailNormalizado(TypeDecorator):
    impl = String(254)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        return None if value is None else value.strip().lower()

usuarios_email = Table("usuarios_email", md,
                       Column("id", Integer, primary_key=True),
                       Column("email", EmailNormalizado, unique=True))
usuarios_email.create(motor)
with motor.begin() as conn:
    conn.execute(insert(usuarios_email), {"email": " Ana@Example.COM"})
    print(conn.exec_driver_sql("SELECT email FROM usuarios_email").scalar())  # => ana@example.com
    encontrado = conn.execute(select(usuarios_email.c.id).where(usuarios_email.c.email == "  ANA@Example.com ")).scalar()
print(encontrado)  # => 1
```

Dos matices. El `UNIQUE` funciona sobre el valor normalizado, así que impide duplicados que solo difieren en mayúsculas, que es lo que quieres. Pero la normalización solo ocurre cuando el valor pasa por un parámetro de esta columna: un `text("... WHERE email = :e")` sin tipo, o un `UPDATE` hecho desde otra herramienta, la saltan. Si necesitas la garantía en la base de datos, en PostgreSQL usa `CITEXT` (con `with_variant`) o un índice único sobre `lower(email)`.
</details>

<details class="ej" markdown="1">
<summary>3. Un proyecto lleva un año en producción sin <code>naming_convention</code>. Un compañero la añade ahora al <code>MetaData</code> y genera una migración con Alembic para borrar un <code>UNIQUE</code>. En su máquina, con SQLite, la migración falla; en PostgreSQL de pruebas falla con «constraint "uq_clientes_email" does not exist». ¿Qué está pasando y cómo se arregla?</summary>

Las restricciones ya existentes en PostgreSQL se crearon sin nombre explícito, así que el servidor les puso los suyos (`clientes_email_key`). Al añadir la convención, el `MetaData` **calcula** nombres nuevos (`uq_clientes_email`) que no existen en la base de datos, y la migración intenta borrar uno que no está. En SQLite, el `UNIQUE` ni siquiera tiene nombre, y el modo *batch* de Alembic no puede identificarlo.

El arreglo tiene dos partes:

1. Una migración que **renombre** las restricciones existentes a los nombres de la convención (en PostgreSQL, `ALTER TABLE clientes RENAME CONSTRAINT clientes_email_key TO uq_clientes_email`; en SQLite, con el modo *batch* indicando a mano el nombre de la restricción reflejada o recreando la tabla con el `MetaData` nuevo).
2. A partir de ahí, la migración que borra el `UNIQUE` puede usar el nombre de la convención.

La convención hay que ponerla **el primer día**; si llegas tarde, toca un paso de transición (capítulo 22).
</details>
