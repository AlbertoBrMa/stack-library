# El mapeo declarativo

Escribes `class Usuario(Base)` con cuatro líneas de `Mapped[...]` y, sin hacer nada más, tienes una tabla con sus columnas, `NOT NULL` donde toca, un constructor que acepta argumentos con nombre, atributos que en la clase sirven para escribir `WHERE` y en la instancia guardan datos, y un objeto que «sabe» qué ha cambiado desde que lo cargaste. Nada de eso es magia: es una cadena concreta de piezas de Python (`__init_subclass__`, una metaclase, descriptores, un `__init__` generado con `exec`) que SQLAlchemy monta en el momento en que Python termina de crear tu clase.

En este capítulo vas a seguir esa cadena con el código de SQLAlchemy 2.1 delante: de la anotación a la columna, el *mapper*, los atributos instrumentados, el estado de cada instancia, el mapeo como dataclass y la herencia. La `Session` (capítulo 15) no hace otra cosa que leer lo que esta instrumentación va anotando.

## Qué pasa al heredar de `DeclarativeBase`

En el capítulo 13 creaste `Table` y `Column` a mano dentro de un `MetaData`. El ORM añade una capa encima: una clase Python que se corresponde con una tabla. El primer paso es la clase base:

```python
from typing import Optional

from sqlalchemy import String, create_engine, inspect, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

class Base(DeclarativeBase):
    pass

print(type(Base).__name__)  # => DeclarativeAttributeIntercept
print(Base.metadata)  # => MetaData()
print(type(Base.registry).__name__)  # => registry
```

`DeclarativeBase` (en `sqlalchemy/orm/decl_api.py`) define un `__init_subclass__` (capítulo 12 de *Python por dentro*) que distingue dos casos:

- Si `DeclarativeBase` está **directamente** en las bases de la clase nueva, esa clase es *tu base*. Se llama a `_setup_declarative_base`, que crea un `registry` (o usa el que le pases como atributo `registry`), le asocia un `MetaData` (el de tu atributo `metadata`, si lo defines, que es como se aplican las convenciones de nombres del capítulo 13) y, si la clase no tiene `__init__` propio, le pone como constructor `registry.constructor`.
- Si no, la clase es un **modelo**, y se delega en `_ORMClassConfigurator._as_declarative` (en `decl_base.py`), que la escanea y la mapea. Si la clase tiene `__abstract__ = True`, se salta el mapeo: así se hacen las bases intermedias con columnas comunes.

El `registry` es el objeto central: guarda el `MetaData`, el mapa de anotaciones a tipos (`type_annotation_map`), el registro de nombres de clase que permite escribir `relationship("Pedido")` con un string (capítulo 17) y la lista de *mappers* pendientes de configurar.

¿Y la metaclase? `DeclarativeAttributeIntercept` no crea la clase (eso lo hace `__init_subclass__`): solo intercepta `__setattr__` **sobre la clase** ya mapeada, para que `Usuario.extra = mapped_column(...)` pase por `_add_attribute` y se añada al mapper y a la tabla. Pydantic, en cambio, hace todo en `ModelMetaclass.__new__` (capítulo 2).

## De la anotación a la columna

Ahora un modelo:

```python
class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(200), unique=True)
    nombre: Mapped[Optional[str]]
    edad: Mapped[int | None]
    activo: Mapped[bool] = mapped_column(default=True)

for col in Usuario.__table__.c:
    print(col.name, col.type, col.nullable)
```

```text
id INTEGER False
email VARCHAR(200) False
nombre VARCHAR True
edad INTEGER True
activo BOOLEAN False
```

Para llegar ahí, `_DeclarativeMapperConfig` (en `decl_base.py`) recorre el MRO en `_scan_attributes` y junta, para cada nombre, el valor asignado y la anotación. En Python 3.14 las lee con `annotationlib.get_annotations(..., format=Format.FORWARDREF)` (capítulo 13 de *Python por dentro*): una clase que se define más abajo llega como `ForwardRef` y se resuelve después. Luego cada `MappedColumn` se completa con su anotación (`_init_column_for_annotation`, en `orm/properties.py`):

1. **Desenvuelve `Mapped[...]`** y se queda con `Optional[str]`.
2. **Nulabilidad**: si el tipo incluye `None` (`Optional[X]`, `X | None`), la columna es `nullable=True`; si no, `NOT NULL`. Solo lo decide si no pasaste `nullable=` a `mapped_column`: lo explícito gana.
3. **Tipo SQL**: si `mapped_column` no trae tipo, quita el `None` y busca el tipo Python, recorriendo su MRO, en el `type_annotation_map` del registry y luego en el mapa por defecto (`int` → `Integer`, `str` → `String`, `datetime` → `DateTime`, `Decimal` → `Numeric`…). Es `registry._resolve_type`; desde la 2.1, antes se lanza el evento `RegistryEvents.resolve_type_annotation`.
4. **Nombre**: `_undefer_column_name` pone a la `Column` el nombre del atributo si no le diste otro.

Una anotación sin valor (`nombre: Mapped[Optional[str]]`) es equivalente a `mapped_column()` vacío. Y el paso 3 explica por qué tu propio mapa de tipos va en la base:

```python
from decimal import Decimal
from typing import Annotated, NewType

from sqlalchemy import BigInteger, Numeric

Dinero = NewType("Dinero", Decimal)
IdGrande = Annotated[int, mapped_column(BigInteger, primary_key=True)]

class BaseConMapa(DeclarativeBase):
    type_annotation_map = {Dinero: Numeric(12, 2)}

class Factura(BaseConMapa):
    __tablename__ = "facturas"
    id: Mapped[IdGrande]
    total: Mapped[Dinero]
    descuento: Mapped[Dinero | None]

print(Factura.__table__.c.id.type, Factura.__table__.c.id.primary_key)  # => BIGINT True
print(Factura.__table__.c.total.type, Factura.__table__.c.descuento.nullable)  # => NUMERIC(12, 2) True
```

Hay dos trucos distintos. `Dinero` es una clave del mapa: un `NewType` no tiene MRO que recorrer, así que tiene que estar en el mapa tal cual. `IdGrande` lleva un `mapped_column` **dentro** del `Annotated`: `_collect_annotation` lo saca de ahí (`found_in_pep593_annotated`) y lo usa como plantilla, de modo que no repites `BigInteger, primary_key=True` en cada tabla.

¿Y si anotas un atributo sin `Mapped`? Depende de si tiene valor. Con un valor que no es una construcción del ORM (`nota: str = "x"`), es un atributo de clase normal y se ignora. Sin valor, SQLAlchemy no sabe qué querías y falla en el momento de definir la clase:

```python
from sqlalchemy.orm.exc import MappedAnnotationError

try:
    class Mal(Base):
        __tablename__ = "mal"
        id: Mapped[int] = mapped_column(primary_key=True)
        comentario: str
except MappedAnnotationError as e:
    print(str(e)[:60])  # => Type annotation for "Mal.comentario" can't be correctly inte
```

Para un atributo de clase que no es columna se usa `ClassVar[...]`, que el escaneo descarta. Y para lo contrario (una columna que está en la tabla pero que no quieres en la clase), la 2.1.5 añadió `Unmapped[...]` con `unmapped_column()`.

Un aviso al revisar código generado por IA: `Mapped[str]` con `nullable=True` a mano. El tipo dice «nunca `None`», la tabla dice lo contrario, y la primera fila con `NULL` rompe el código que confiaba en el tipo. Si la columna admite nulos, la anotación es `Mapped[str | None]`.

## El *mapper* y la configuración perezosa

Al final del escaneo, `_DeclarativeMapperConfig.map` construye un `Mapper` (en `orm/mapper.py`) y lo guarda en la clase como `__mapper__`. El mapper es el objeto que sabe todo sobre la correspondencia: qué tabla, qué columnas son la clave primaria, qué propiedades hay (columnas, relaciones, *composites*) y cómo se hereda. Es lo que devuelve `inspect()` sobre la clase:

```python
mapper = inspect(Usuario)
print(mapper is Usuario.__mapper__, mapper)  # => True Mapper[Usuario(usuarios)]
print(list(mapper.attrs.keys()))  # => ['id', 'email', 'nombre', 'edad', 'activo']
print([c.name for c in mapper.primary_key])  # => ['id']
```

Pero el mapper nace **a medias**. Fíjate:

```python
class Producto(Base):
    __tablename__ = "productos"
    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str]
    precio: Mapped[int]

print(Producto.__mapper__.configured)  # => False
print(Producto.nombre.impl)  # => None
Producto(nombre="lápiz", precio=3)
print(Producto.__mapper__.configured)  # => True
print(type(Producto.nombre.impl).__name__)  # => _ScalarAttributeImpl
```

El motivo son las relaciones. `relationship("Pedido")` puede citar una clase que todavía no existe, en un módulo que aún no se ha importado. Así que el mapeo tiene dos fases: al definir la clase se hace lo que no depende de nadie (tabla, columnas, descriptores básicos) y se marca el registry como «con mappers nuevos» (`_new_mappers`). La segunda fase, `configure_mappers()` (o `registry.configure()`), resuelve los nombres, crea las implementaciones de cada atributo y comprueba que todo encaja. Se dispara sola la primera vez que **instancias** una clase mapeada (el evento `init` llama a `_check_configure`, en `_event_on_init`), la primera vez que la usas en una consulta, o cuando la llamas tú.

Consecuencia práctica: un error en una relación (un nombre de clase mal escrito, una clave foránea ambigua) no salta al importar, sino en la primera petición que use cualquier modelo. Llama a `configure_mappers()` en el *lifespan* (capítulo 14 de *FastAPI por dentro*) o en un test, y lo sabrás al arrancar.

## La instrumentación: descriptores en la clase

Mira qué hay en el `__dict__` de la clase mapeada:

```python
print(type(Usuario.__dict__["email"]).__name__)  # => InstrumentedAttribute
print(type(Usuario.__dict__["_sa_class_manager"]).__name__)  # => ClassManager
print(Usuario.__init__._sa_original_init.__qualname__)  # => _declarative_constructor
```

El mapper ha cambiado tu clase en tres sitios:

- Ha sustituido cada `mapped_column` por un **`InstrumentedAttribute`**, un descriptor de datos (`__get__`, `__set__` y `__delete__`; capítulo 12 de *Python por dentro*).
- Ha añadido un **`ClassManager`** (en `orm/instrumentation.py`) en el atributo `_sa_class_manager`: el registro de qué atributos están instrumentados y cómo crear el estado de cada instancia.
- Ha sustituido `__init__` por uno **generado con `exec`** (`_generate_init`) con tu misma firma, que crea el estado de la instancia y luego llama al original, guardado en `_sa_original_init` (aquí, el constructor del registry, que solo acepta atributos de la clase).

El descriptor tiene dos caras. Sobre la **clase**, `__get__` recibe `instance=None` y devuelve el propio `InstrumentedAttribute`, que hereda de `QueryableAttribute` y de los operadores de Core (capítulo 12). Por eso `Usuario.email == "a"` no es un booleano:

```python
print(Usuario.email == "a")  # => usuarios.email = :email_1
print(type(Usuario.email == "a").__name__)  # => BinaryExpression
```

Sobre una **instancia**, el `__get__` es así (simplificado de `InstrumentedAttribute.__get__`, en `orm/attributes.py`):

```py
def __get__(self, instance, owner):
    if instance is None:
        return self                      # acceso desde la clase
    dict_ = instance.__dict__
    if self.key in dict_:
        return dict_[self.key]           # camino rápido: el valor ya está
    state = instance._sa_instance_state
    return self.impl.get(state, dict_)   # cargar, expirado, valor por defecto...
```

El valor vive en el `__dict__` de la instancia. Leer un atributo cargado cuesta una búsqueda en un diccionario; solo cuando falta se entra en `impl.get`, que puede lanzar un `SELECT` si estaba expirado o es una carga perezosa (capítulos 15 y 18). Y `__set__` siempre pasa por la implementación:

```py
def __set__(self, instance, value):
    self.impl.set(instance_state(instance), instance_dict(instance), value, None)
```

`_ScalarAttributeImpl.set` lanza los eventos `set` si hay oyentes, llama a `state._modified_event(...)`, que apunta el valor **anterior**, y por último guarda el nuevo en el `__dict__`. Esa es toda la detección de cambios del ORM: no compara objetos al hacer `flush`, sino que cada asignación deja su rastro en el momento.

## El estado de cada instancia

El rastro se guarda en un `InstanceState` (en `orm/state.py`), uno por objeto, en el atributo `_sa_instance_state`. Es lo que devuelve `inspect()` sobre una instancia:

```python
u = Usuario(email="ana@example.com")
estado = inspect(u)
print(type(estado).__name__, estado.dict is u.__dict__)  # => InstanceState True
print(sorted(u.__dict__))  # => ['_sa_instance_state', 'email']
print(estado.transient, estado.key)  # => True None
print(u.activo, u.id)  # => None None
```

Tres detalles que explican muchos bugs:

- **`activo` vale `None`** aunque la columna tenga `default=True`: ese `default` es de la `Column` y se aplica al generar el `INSERT` (capítulo 13), no al crear el objeto.
- **Leer `u.activo` no lo mete en `__dict__`**. Lo que nunca se asignó no va en el `INSERT`, y así actúan los valores por defecto de Python o del servidor.
- **`estado.key` es `None`**: es la *identity key*, `(clase, (clave primaria,), None)`, que el objeto tendrá cuando exista en la base de datos. Con ella trabaja el mapa de identidad (capítulo 15).

Ahora carga un objeto y modifícalo:

```python
engine = create_engine("sqlite://")
Base.metadata.create_all(engine)

with Session(engine) as s:
    s.add(Producto(nombre="lápiz", precio=3))
    s.commit()

with Session(engine) as s:
    p = s.get(Producto, 1)
    est = inspect(p)
    print(est.key)  # => (<class '__main__.Producto'>, (1,), None)
    p.precio = 4
    p.precio = 5
    print(est.committed_state)  # => {'precio': 3}
    print(est.attrs.precio.history)  # => History(added=[5], unchanged=(), deleted=[3])
    p.precio = 3
    print(est.modified, s.is_modified(p))  # => True False
```

`committed_state` guarda el valor **de la base de datos** de cada atributo tocado, solo la primera vez: tras dos asignaciones sigue teniendo el 3. La `History` lo compara con el actual. Si vuelves a dejar el 3, el objeto sigue en `session.dirty`, pero sin cambios netos, y el *flush* no emitirá `UPDATE`.

La otra cara de este diseño: solo se detecta lo que pasa por `__set__`. Con una columna `JSON`, `p.datos["clave"] = 1` modifica el `dict` sin asignar el atributo, y el ORM no se entera. Reasigna (`p.datos = {**p.datos, "clave": 1}`), usa `flag_modified(p, "datos")` o los tipos de `sqlalchemy.ext.mutable`.

Último detalle: un objeto **cargado** de la base de datos no pasa por tu `__init__`. El cargador (`loading.py`) llama a `ClassManager.new_instance`, que hace `cls.__new__(cls)` y le pega un estado nuevo; las columnas se rellenan directamente en `__dict__`. Si inicializas algo en `__init__` (una caché, un atributo no mapeado), no existirá en los objetos cargados. Para eso está el decorador `@reconstructor` o el evento `load`:

```python
from sqlalchemy.orm import reconstructor

class Nota(Base):
    __tablename__ = "notas"
    id: Mapped[int] = mapped_column(primary_key=True)
    texto: Mapped[str]

    def __init__(self, texto: str):
        self.texto = texto
        self.vista = False

    @reconstructor
    def _al_cargar(self):
        self.vista = False

Base.metadata.create_all(engine)
with Session(engine) as s:
    s.add(Nota("hola"))
    s.commit()
with Session(engine) as s:
    print(s.get(Nota, 1).vista)  # => False
```

Sin `@reconstructor`, la última línea lanzaría `AttributeError`.

## Mapeo como dataclass (y qué cambia en la 2.1)

Si añades `MappedAsDataclass` a la base, cada modelo se convierte además en una dataclass de verdad (capítulo 12 de *Python por dentro*): `__init__` con argumentos posicionales y valores por defecto, `__repr__` y `__eq__`. Su metaclase, `DCTransformDeclarative`, lleva el decorador `dataclass_transform` (PEP 681), así que los comprobadores de tipos entienden la firma del constructor.

```python
import dataclasses
import inspect as pyinspect

from sqlalchemy.orm import MappedAsDataclass

class BaseDC(MappedAsDataclass, DeclarativeBase):
    pass

class Tarea(BaseDC):
    __tablename__ = "tareas"
    id: Mapped[int] = mapped_column(primary_key=True, init=False)
    titulo: Mapped[str]
    hecha: Mapped[bool] = mapped_column(default=False)
    prioridad: Mapped[int] = mapped_column(insert_default=3, init=False)

print(dataclasses.is_dataclass(Tarea))  # => True
print(pyinspect.signature(Tarea))  # => (titulo, hecha=<LoaderCallableStatus.DONT_SET: 5>)
t = Tarea("comprar pan")
print(t)  # => Tarea(id=None, titulo='comprar pan', hecha=False, prioridad=None)
print(sorted(t.__dict__))  # => ['_sa_instance_state', 'titulo']
```

La sorpresa es el valor por defecto de `hecha`: `DONT_SET`, no `False`. Es un cambio de la 2.1. En la 2.0, `Tarea("x")` metía `hecha=False` en el `__dict__`, como cualquier dataclass, y eso causaba bugs: un `relationship(default=None)` metido en `__dict__` le ganaba a la clave foránea que sí habías pasado, y el `INSERT` guardaba `NULL`. Ahora `_AttributeImpl.set` ignora `DONT_SET` y el valor por defecto lo entrega el descriptor al leer, sin escribirlo en el objeto. Para el `INSERT`, `default=False` es también el `default` de la `Column`.

Por eso `default` e `insert_default` son excluyentes: `default` es valor de la dataclass **y** del `INSERT`; `insert_default` solo del `INSERT`, y el objeto dice `None` hasta el *flush* (lo normal para valores que decide la base de datos, como `func.now()`).

```python
BaseDC.metadata.create_all(engine)
with Session(engine) as s:
    s.add(t)
    s.flush()
    print(t)  # => Tarea(id=1, titulo='comprar pan', hecha=False, prioridad=3)
```

Lo mismo pasa con las colecciones: `relationship(default_factory=list)` usa `DONT_SET` por dentro, y `relationship(default=...)` solo admite `None` y solo en relaciones de un único objeto. En el capítulo 24 verás cuándo compensa una dataclass mapeada frente a un modelo Pydantic aparte.

## Herencia: una tabla, varias tablas

Cuando tus clases forman una jerarquía (`Pago` → `PagoTarjeta`, `Transferencia`), el mapper ofrece tres formas de guardarla. Las dos habituales:

**Una sola tabla** (*single table inheritance*): todas las subclases comparten tabla y una columna discriminadora dice de qué clase es cada fila.

```python
class BaseHerencia(DeclarativeBase):
    pass

class Pago(BaseHerencia):
    __tablename__ = "pagos"
    id: Mapped[int] = mapped_column(primary_key=True)
    importe: Mapped[int]
    tipo: Mapped[str] = mapped_column(String(20))
    __mapper_args__ = {"polymorphic_on": "tipo", "polymorphic_identity": "pago"}

class PagoTarjeta(Pago):
    ultimos4: Mapped[str | None]
    __mapper_args__ = {"polymorphic_identity": "tarjeta"}

class Transferencia(Pago):
    iban: Mapped[str | None]
    __mapper_args__ = {"polymorphic_identity": "transferencia"}

print(PagoTarjeta.__table__ is Pago.__table__)  # => True
print(list(Pago.__table__.c.keys()))  # => ['id', 'importe', 'tipo', 'ultimos4', 'iban']
print(str(select(PagoTarjeta)).splitlines()[-1])  # => WHERE pagos.tipo IN (__[POSTCOMPILE_tipo_1])
```

Sin `__tablename__`, las columnas de la subclase van a la tabla del padre. Al consultar una subclase se filtra por el discriminador; al consultar la base, el discriminador de cada fila decide la clase del objeto. Las columnas de subclase deben admitir `NULL`: con `ultimos4: Mapped[str]`, el primer `INSERT` de una `Transferencia` fallaría.

**Tabla por subclase** (*joined table inheritance*): cada subclase tiene su tabla, con una clave primaria que es a la vez clave foránea a la del padre.

```python
from sqlalchemy import ForeignKey, event

class Empleado(BaseHerencia):
    __tablename__ = "empleados"
    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str]
    tipo: Mapped[str]
    __mapper_args__ = {"polymorphic_on": "tipo", "polymorphic_identity": "empleado"}

class Ingeniero(Empleado):
    __tablename__ = "ingenieros"
    id: Mapped[int] = mapped_column(ForeignKey("empleados.id"), primary_key=True)
    lenguaje: Mapped[str]
    __mapper_args__ = {"polymorphic_identity": "ingeniero"}

motor = create_engine("sqlite://")
BaseHerencia.metadata.create_all(motor)
sql = []
event.listen(motor, "before_cursor_execute", lambda c, cur, st, *a: sql.append(" ".join(st.split())))

with Session(motor) as s:
    s.add(Ingeniero(nombre="Ana", lenguaje="Python"))
    s.commit()
    print(sql)  # => ['INSERT INTO empleados (nombre, tipo) VALUES (?, ?)', 'INSERT INTO ingenieros (id, lenguaje) VALUES (?, ?)']
    s.expunge_all()
    sql.clear()
    e = s.scalars(select(Empleado)).one()
    print(type(e).__name__, len(sql))  # => Ingeniero 1
    print(e.lenguaje, len(sql))  # => Python 2
```

Un objeto, dos `INSERT`: primero el padre, para tener el `id`, y luego la subclase con ese mismo `id`. Y la última línea muestra el coste escondido de esta estrategia: `select(Empleado)` solo lee la tabla `empleados`, así que crea un `Ingeniero` con `lenguaje` sin cargar, y leerlo cuesta otro `SELECT`. En un listado de cien empleados son cien consultas más, el N+1 de siempre (capítulo 18). La solución es pedir las subclases de antemano con `with_polymorphic` o con la opción `selectin_polymorphic`.

(Hay una tercera, **tabla concreta**, que rara vez compensa.) Una sola tabla es más rápida y simple cuando las subclases añaden pocas columnas; tabla por subclase da `NOT NULL` reales a cambio de JOIN e `INSERT` dobles. Cambiar de estrategia después es una migración de datos (capítulo 22).

## Resumen

- `DeclarativeBase` usa `__init_subclass__`: en tu base crea `registry` y `MetaData`; en cada modelo, escanea y mapea.
- `Mapped[X]` decide la nulabilidad y, si `mapped_column` no trae tipo, el tipo SQL (`type_annotation_map` y mapa por defecto). Lo explícito gana.
- El `Mapper` se **configura** tarde (`configure_mappers`), para resolver relaciones entre clases. Llámalo al arrancar.
- Cada atributo mapeado es un `InstrumentedAttribute`: en la clase es una expresión SQL; en la instancia lee de `__dict__` y, al asignar, apunta el valor anterior en `committed_state`.
- `InstanceState` (`inspect(obj)`) guarda la identity key, los valores originales, los atributos expirados y la historia. Solo se detectan cambios que pasan por `__set__`; las mutaciones internas de un `dict` o una `list` necesitan `flag_modified` o `ext.mutable`.
- Los objetos cargados no pasan por `__init__`: usa `@reconstructor` o el evento `load`.
- En la 2.1, los valores por defecto de las dataclasses mapeadas los entrega el descriptor (`DONT_SET` en el `__init__`) y `default`/`insert_default` son excluyentes.
- Herencia de una tabla: rápida, columnas de subclase con `NULL`. Tabla por subclase: esquema limpio, JOIN y riesgo de N+1 sin `with_polymorphic`/`selectin_polymorphic`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero dice que, como `activo` tiene `default=True`, este código está bien: `u = Usuario(email="x"); if not u.activo: enviar_aviso(u)`. ¿Qué pasa y por qué?</summary>

Se envía el aviso siempre. `mapped_column(default=True)` es un valor por defecto de la `Column`: SQLAlchemy lo añade a los parámetros del `INSERT` durante el *flush*. Hasta entonces, `activo` no está en `u.__dict__` y el descriptor devuelve `None` (`_AttributeImpl.get` llega a `_default_value`, que para una columna sin valor es `None`), así que `not u.activo` es `True`.

Soluciones: comprobar después del `flush`, cuando el objeto ya tiene el valor de la fila; poner el valor en un `__init__` propio (`self.activo = activo`, con `activo=True` como argumento); o usar el mapeo como dataclass con `mapped_column(default=True)`, donde en la 2.1 el descriptor devuelve `True` aunque no esté en `__dict__`.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una función `columnas_cambiadas(obj)` que devuelva un diccionario `{atributo: (antes, después)}` solo con los atributos que de verdad han cambiado, usando `inspect`.</summary>

La historia de cada atributo ya tiene lo necesario: `deleted` es el valor de la base de datos y `added`, el nuevo. Un atributo sin cambios netos tiene `added` vacío.

```python
def columnas_cambiadas(obj):
    est = inspect(obj)
    cambios = {}
    for attr in est.mapper.column_attrs:
        hist = est.attrs[attr.key].history
        if hist.added:
            antes = hist.deleted[0] if hist.deleted else None
            cambios[attr.key] = (antes, hist.added[0])
    return cambios

with Session(engine) as s:
    p = s.get(Producto, 1)
    p.precio = 7
    p.nombre = "lápiz"  # mismo valor: no es un cambio neto
    print(columnas_cambiadas(p))  # => {'precio': (3, 7)}
```

Se recorre `mapper.column_attrs` para no tocar relaciones, y `history` no lanza SQL para atributos cargados. Llamada desde un evento `before_flush` sobre `session.dirty`, es la base de un registro de auditoría.
</details>

<details class="ej" markdown="1">
<summary>3. En una API, `GET /empleados` tarda cada vez más a medida que crece la plantilla. El modelo usa herencia de tabla por subclase y la respuesta incluye campos de las subclases. ¿Qué buscas y cómo lo arreglas?</summary>

Es el patrón de la última sección: `select(Empleado)` solo lee `empleados`, cada objeto se crea con la clase correcta gracias al discriminador, pero sus columnas propias (`lenguaje`, por ejemplo) no se cargan. Al serializar la respuesta (con Pydantic y `from_attributes`, capítulo 24), cada acceso a un campo de subclase lanza un `SELECT` por objeto: N+1.

Cómo verlo: activa `echo=True` o cuenta sentencias con un evento `before_cursor_execute`, como en el ejemplo, y comprueba que el número crece con las filas.

Cómo arreglarlo:

```py
from sqlalchemy.orm import selectin_polymorphic, with_polymorphic

# una consulta con LEFT OUTER JOIN a todas las tablas de subclase
emp = with_polymorphic(Empleado, "*")
empleados = s.scalars(select(emp)).all()

# o: la consulta base y luego un SELECT ... WHERE id IN (...) por subclase
empleados = s.scalars(
    select(Empleado).options(selectin_polymorphic(Empleado, [Ingeniero]))
).all()
```

`with_polymorphic` hace un único SELECT más ancho; `selectin_polymorphic`, uno por subclase, sin importar el número de filas. Para no depender de cada consulta, fíjalo en cada subclase con `__mapper_args__ = {"polymorphic_load": "selectin"}`.
</details>
