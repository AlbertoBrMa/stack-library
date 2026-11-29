# Pydantic y SQLAlchemy juntos

En una API con FastAPI, cada petición cruza dos fronteras: el JSON entra y se convierte en un modelo de Pydantic, y ese modelo acaba como una fila a través de un objeto de SQLAlchemy. A la vuelta, lo mismo al revés. Las dos bibliotecas se parecen lo bastante (clases con anotaciones, campos, tipos) como para que la tentación sea usar una sola clase para todo, y a la vez son lo bastante distintas como para que mezclarlas mal produzca bugs que no se ven en los tests: consultas N+1 al serializar, `DetachedInstanceError` en producción, un usuario que se hace administrador enviando un campo de más.

Este capítulo junta las partes I y III: entidades frente a DTOs, qué cargas dispara `from_attributes`, la asignación masiva, dónde validar cada cosa, SQLModel por dentro y el mapeo dataclass de SQLAlchemy con Pydantic.

## Entidades y DTOs: por qué dos clases

Una **entidad** del ORM (capítulo 14) es un objeto con identidad y estado: vive en una `Session`, está en el mapa de identidad, sus atributos son descriptores instrumentados que registran cambios y pueden disparar consultas (capítulos 15 y 18). Un **DTO** (*data transfer object*) es la forma de los datos en una frontera: lo que acepta `POST /usuarios`, lo que devuelve `GET /usuarios/{id}`. No tiene identidad ni sesión; es un valor.

Las dos cosas cambian por motivos distintos:

- La tabla `usuarios` tiene `hash_password`, `es_admin`, `creado` y `borrado`. La respuesta pública no debe llevar ninguno de los dos primeros.
- La entrada de `POST` no tiene `id` (lo pone la base de datos); la de `PATCH` tiene todos los campos opcionales; la respuesta tiene `id` obligatorio.
- Puedes renombrar una columna sin romper la API (cambias el DTO o un alias), y versionar la API sin migrar la base de datos.

Por eso el patrón habitual es una entidad y varios DTOs: `UsuarioCrear`, `UsuarioActualizar`, `UsuarioLeer`. Parece repetición, pero cada clase describe un contrato distinto. Esta es la base del capítulo:

```python
from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, EmailStr, ValidationError
from sqlalchemy import ForeignKey, String, create_engine, event, select
from sqlalchemy.orm import (DeclarativeBase, Mapped, Session, mapped_column,
                            raiseload, relationship, selectinload)

class Base(DeclarativeBase):
    pass

class Autor(Base):
    __tablename__ = "autores"
    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(50))
    libros: Mapped[list["Libro"]] = relationship(back_populates="autor")

class Libro(Base):
    __tablename__ = "libros"
    id: Mapped[int] = mapped_column(primary_key=True)
    titulo: Mapped[str] = mapped_column(String(100))
    autor_id: Mapped[int] = mapped_column(ForeignKey("autores.id"))
    autor: Mapped[Autor] = relationship(back_populates="libros")

engine = create_engine("sqlite://")
Base.metadata.create_all(engine)
consultas = []
event.listen(engine, "before_cursor_execute",
             lambda conn, cur, sql, *a: consultas.append(sql.split()[0]))

with Session(engine) as s:
    for i in range(3):
        s.add(Autor(nombre=f"Autor {i}",
                    libros=[Libro(titulo=f"Libro {i}.{j}") for j in range(2)]))
    s.commit()

class LibroLeer(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    titulo: str

class AutorResumen(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nombre: str

class AutorDetalle(AutorResumen):
    libros: list[LibroLeer]
```

## `from_attributes` por dentro

Un modelo de Pydantic valida diccionarios: busca cada campo por su clave. Con `from_attributes=True` (capítulo 6), el validador de campos del modelo, en pydantic-core, hace otra cosa: para cada campo declarado llama a `getattr(objeto, nombre)` (o con su alias), en Rust, y valida el valor obtenido. Dos consecuencias que importan con el ORM:

1. **Solo lee los campos que declara el DTO.** Un objeto `Autor` con veinte atributos validado contra `AutorResumen` solo sufre dos `getattr`.
2. **Cada `getattr` es el de SQLAlchemy.** Si el campo es una relación sin cargar, ese `getattr` pasa por el `InstrumentedAttribute` (capítulo 14) y lanza una consulta. Pydantic no sabe nada de esto: para él es un atributo más.

Contando sentencias se ve claro:

```python
with Session(engine) as s:
    consultas.clear()
    autores = s.scalars(select(Autor)).all()
    print(len(consultas))  # => 1
    resumenes = [AutorResumen.model_validate(a) for a in autores]
    print(len(consultas))  # => 1
    detalles = [AutorDetalle.model_validate(a) for a in autores]
    print(len(consultas))  # => 4
    print(detalles[0].model_dump())  # => {'id': 1, 'nombre': 'Autor 0', 'libros': [{'id': 1, 'titulo': 'Libro 0.0'}, {'id': 2, 'titulo': 'Libro 0.1'}]}
```

Validar `AutorResumen` no cuesta nada. Validar `AutorDetalle` dispara una carga perezosa de `libros` **por cada autor**: el N+1 del capítulo 18, escondido dentro de `model_validate`. En FastAPI es aún más invisible: devuelves los objetos del ORM y `response_model` (capítulo 11 de *FastAPI por dentro*) los valida al construir la respuesta, mientras la dependencia con `yield` que tiene la sesión sigue abierta (capítulo 13 de *FastAPI por dentro*), así que todo "funciona" con una consulta por elemento del listado.

La solución está en la consulta, no en el DTO: quien sabe qué DTO va a construir sabe qué relaciones necesita.

```python
with Session(engine) as s:
    consultas.clear()
    autores = s.scalars(select(Autor).options(selectinload(Autor.libros))).all()
    detalles = [AutorDetalle.model_validate(a) for a in autores]
    print(len(consultas), len(detalles[2].libros))  # => 2 2
```

Hay un detalle más sobre los errores. Si `getattr` lanza `AttributeError`, Pydantic lo trata como "el campo no está" (y usa el valor por defecto si lo hay, o da `missing`). Cualquier otra excepción la envuelve en un error de tipo `get_attribute_error`. Y las del ORM no son `AttributeError`.

## Validar fuera de la sesión

La otra cara del problema: validar cuando la sesión ya no puede cargar nada. Si cierras la sesión y luego construyes el DTO, la carga perezosa no tiene a quién pedirle la conexión:

```python
with Session(engine) as s:
    autores = s.scalars(select(Autor)).all()

try:
    AutorDetalle.model_validate(autores[0])
except ValidationError as e:
    error = e.errors()[0]
    print(error["type"], error["loc"])  # => get_attribute_error ('libros',)
    print(error["msg"].split(":")[1].strip())  # => DetachedInstanceError
```

Con `expire_on_commit=True` (el valor por defecto, capítulo 15) es peor: tras un `commit()` **todos** los atributos están expirados, incluidas las columnas normales. Si validas después del `commit()` con la sesión abierta, cada objeto lanza un `SELECT` para refrescarse; si la sesión ya está cerrada, fallan hasta `id` y `nombre`:

```python
s = Session(engine)
autor = s.get(Autor, 1)
autor.nombre = "Autora 0"
s.commit()
consultas.clear()
AutorResumen.model_validate(autor)
print(consultas)  # => ['SELECT']
s.commit()
s.close()
try:
    AutorResumen.model_validate(autor)
except ValidationError as e:
    print(e.error_count(), {err["type"] for err in e.errors()})  # => 2 {'get_attribute_error'}
```

Tres reglas que se deducen:

- **Construye el DTO dentro de la sesión**, después de la consulta y antes de cerrarla. En una capa de servicio (capítulo 25 de *FastAPI por dentro*), que el servicio devuelva DTOs y no entidades: así lo que sale de él ya no depende de ninguna sesión.
- **`expire_on_commit=False`** en las sesiones de una API: tras confirmar, normalmente solo quieres devolver lo que acabas de escribir, y no necesitas recargarlo. Es lo que suele hacerse con `AsyncSession`, donde una recarga implícita es directamente un error (`MissingGreenlet`, capítulo 20).
- **`raiseload("*")` como red de seguridad.** Con esa opción, cualquier relación no cargada explícitamente lanza en vez de consultar. Validar el DTO falla con un error claro en el test, en vez de un N+1 silencioso en producción:

```python
with Session(engine) as s:
    autor = s.scalars(select(Autor).options(raiseload("*"))).first()
    try:
        AutorDetalle.model_validate(autor)
    except ValidationError as e:
        print(e.errors()[0]["msg"].split(":")[1].strip())  # => InvalidRequestError
        print("lazy='raise'" in e.errors()[0]["msg"])  # => True
```

## Asignación masiva

El atajo más peligroso de esta frontera es copiar a ciegas los datos de la petición sobre la entidad. Ocurre de dos formas:

```python
class Usuario(Base):
    __tablename__ = "usuarios"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(100), unique=True)
    nombre: Mapped[str] = mapped_column(String(50))
    es_admin: Mapped[bool] = mapped_column(default=False)

Base.metadata.create_all(engine)

def actualizar_mal(usuario, datos: dict):
    for campo, valor in datos.items():          # lo que mande el cliente
        setattr(usuario, campo, valor)

peticion = {"nombre": "Eva", "es_admin": True}  # JSON de PATCH /yo
eva = Usuario(email="eva@example.com", nombre="eva")
actualizar_mal(eva, peticion)
print(eva.nombre, eva.es_admin)  # => Eva True
```

La primera es esa: un `dict` del cuerpo de la petición aplicado con `setattr` (o `Usuario(**datos)`). Cualquier columna del modelo es escribible desde fuera, incluidas `es_admin`, `id` o `hash_password`. Es la vulnerabilidad que OWASP llama *mass assignment*, y un patrón muy frecuente en código generado por IA, porque es corto y "genérico".

La segunda es más sutil: usar un DTO, pero el mismo para todo. Si `UsuarioActualizar` tiene `es_admin` porque "el panel de administración lo necesita", el endpoint público también lo acepta. La defensa es que el DTO de entrada **sea** la lista de campos permitidos, y que solo se apliquen los que el cliente envió de verdad:

```python
class UsuarioActualizar(BaseModel):
    nombre: str | None = None
    email: EmailStr | None = None

def actualizar(usuario, cambios: UsuarioActualizar):
    for campo, valor in cambios.model_dump(exclude_unset=True).items():
        setattr(usuario, campo, valor)

cambios = UsuarioActualizar.model_validate(peticion)
print(cambios.model_dump(exclude_unset=True))  # => {'nombre': 'Eva'}
luis = Usuario(email="luis@example.com", nombre="luis", es_admin=False)
actualizar(luis, cambios)
print(luis.nombre, luis.email, luis.es_admin)  # => Eva luis@example.com False
```

Tres piezas hacen el trabajo:

- `extra="ignore"`, el valor por defecto de `ConfigDict`, descarta `es_admin`. Si prefieres que el cliente se entere, `extra="forbid"` devuelve un 422 (capítulo 10 de *FastAPI por dentro*), útil para detectar clientes que envían basura.
- `exclude_unset=True` distingue "no lo enviaste" de "lo enviaste como `null`". Sin él, un PATCH con solo `nombre` pondría `email = None`. Se apoya en `model_fields_set` (capítulo 5).
- El `setattr` sobre la entidad sigue pasando por la instrumentación, así que la sesión registra los cambios y el `flush` emite solo un `UPDATE` de las columnas tocadas (capítulo 15).

## Validar en la frontera, y la base de datos como última línea

¿Dónde va cada validación? Hay tres sitios, y cada uno sirve para algo distinto:

1. **Pydantic, en la entrada**: forma y tipos (es un email, es un entero positivo, no tiene campos de más). Es barato, da errores estructurados al cliente y no toca la base de datos.
2. **La entidad o el servicio**: invariantes del dominio que deben cumplirse entren los datos por donde entren (la API, un script, una tarea). SQLAlchemy tiene `@validates`, que se ejecuta en cada asignación al atributo.
3. **La base de datos**: lo que solo ella puede garantizar con concurrencia. "El email no está repetido" no se puede validar en Pydantic ni con un `SELECT` previo: entre tu comprobación y tu `INSERT`, otra petición puede insertar el mismo. Solo una restricción `UNIQUE` lo garantiza, y tú conviertes su `IntegrityError` en un 409.

```python
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import validates

class Cuenta(Base):
    __tablename__ = "cuentas"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(100), unique=True)
    saldo: Mapped[int] = mapped_column(default=0)

    @validates("email")
    def _normalizar_email(self, clave, valor):
        return valor.strip().lower()

    @validates("saldo")
    def _saldo_no_negativo(self, clave, valor):
        if valor < 0:
            raise ValueError("el saldo no puede ser negativo")
        return valor

Base.metadata.create_all(engine)
with Session(engine) as s:
    s.add(Cuenta(email="  Ana@Example.COM "))
    s.commit()
    print(s.scalar(select(Cuenta.email)))  # => ana@example.com
    try:
        s.get(Cuenta, 1).saldo = -5
    except ValueError as e:
        print(e)  # => el saldo no puede ser negativo
    s.add(Cuenta(email="ana@example.com"))
    try:
        s.commit()
    except IntegrityError:
        s.rollback()
        print("409: ese email ya existe")  # => 409: ese email ya existe
```

`@validates` registra un oyente del evento `set` del atributo (y de `append` en colecciones), así que corre al asignar, no al hacer `flush`. Es la versión ORM de un `field_validator` de Pydantic (capítulo 4), pero vive en la entidad. Úsalo para normalizar y para invariantes baratas; no dupliques en él todo lo de Pydantic, y no hagas consultas desde ahí.

El orden importa en las APIs: si validas primero en Pydantic, el 99 % de los errores llegan al cliente como un 422 con detalle por campo. Los `ValueError` de `@validates` y los `IntegrityError` son la última línea, y tu código debe traducirlos (los manejadores de excepciones del capítulo 17 de *FastAPI por dentro*).

## SQLModel por dentro

SQLModel, del autor de FastAPI, propone justo lo contrario de este capítulo: **una sola clase** que es a la vez modelo de Pydantic y modelo de SQLAlchemy. No está instalado en este entorno, así que lo que sigue sale de leer el código de la versión 0.0.50 (13 de noviembre de 2026; requiere SQLAlchemy ≥2.0.14 y <2.2 y Pydantic ≥2.11) en su repositorio, y los bloques **no se han ejecutado**.

```py
from sqlmodel import Field, Relationship, Session, SQLModel, create_engine, select

class Heroe(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    nombre: str = Field(index=True)
    edad: int | None = None

class HeroeCrear(SQLModel):          # sin table=True: un modelo de Pydantic normal
    nombre: str
    edad: int | None = None
```

El truco está en `sqlmodel/main.py`:

- **Una metaclase con dos padres.** `class SQLModelMetaclass(ModelMetaclass, DeclarativeMeta)`: hereda la metaclase de Pydantic (capítulo 2) y la metaclase declarativa clásica de SQLAlchemy. En `__new__` separa las relaciones (`Relationship(...)`) del resto de anotaciones, deja que Pydantic construya el modelo con los campos normales y, si la clase tiene `table=True`, convierte cada campo en una `Column` con `get_column_from_field` (que deduce el tipo de SQLAlchemy de la anotación, o usa `sa_type`/`sa_column` si se lo das). En `__init__`, solo para las clases tabla, crea los `relationship()` y llama a `DeclarativeMeta.__init__` para mapear la clase.
- **`table=True` cambia el constructor.** `SQLModel.__init__` llama a `sqlmodel_init`, en `sqlmodel/_compat.py`. Si la clase **no** es tabla, valida con `__pydantic_validator__`, como cualquier `BaseModel`. Si **es** tabla, llama a `sqlmodel_table_construct`, una copia adaptada de `model_construct`: asigna valores y valores por defecto, pero **no valida**. `Heroe(nombre=123)` crea el objeto sin error. Para validar hay que usar `Heroe.model_validate(...)`, que SQLModel reimplementa (`sqlmodel_validate`) para que el objeto pase por la instrumentación de SQLAlchemy. Una variable de contexto, `finish_init`, decide en cada caso si `__init__` hace todo el trabajo o solo prepara el estado del ORM.
- **`__setattr__` doble.** En una clase tabla, asignar un atributo llama primero a `set_attribute` de SQLAlchemy (para que la sesión registre el cambio) y luego al `__setattr__` de Pydantic, salvo para las relaciones.
- **Compatibilidad con FastAPI.** El modelo base tiene `from_attributes=True`, y las clases tabla marcan `read_from_attributes` en su configuración para que FastAPI las lea como objetos. `sqlmodel_update(datos)` copia un dict o un modelo sobre la entidad, el equivalente al `actualizar` de la sección anterior.

El patrón que recomienda su documentación es, de hecho, el de este capítulo con menos líneas: una clase base sin tabla con los campos comunes, una clase tabla que hereda de ella y clases sin tabla para crear, actualizar y leer.

```py
class HeroeBase(SQLModel):
    nombre: str = Field(index=True)
    edad: int | None = None

class Heroe(HeroeBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    hash_password: str

class HeroePublico(HeroeBase):
    id: int
```

¿Cuándo compensa? En un CRUD pequeño o mediano, con FastAPI y entidades que se parecen mucho a lo que expones, ahorra repetir campos y tipos. Deja de compensar cuando el modelo de datos y la API divergen (columnas internas, relaciones complejas, herencia de tablas), cuando necesitas el ORM a fondo (las opciones avanzadas se pasan como `sa_column`, `sa_relationship_kwargs`… y escribes SQLAlchemy de todos modos) o cuando te molesta que una clase tabla no valide en su constructor. Fíjate también en el número de versión: después de años, sigue en `0.0.x`. Todo lo que has visto en este capítulo (N+1 al validar, `DetachedInstanceError`, `expire_on_commit`) sigue pasando igual con SQLModel, porque por debajo es el mismo ORM.

## El mapeo dataclass de SQLAlchemy y Pydantic

SQLAlchemy tiene su propia forma de acercarse a los dataclasses: `MappedAsDataclass` (capítulo 14) genera `__init__`, `__repr__` y `__eq__` a partir de los `Mapped[...]`:

```python
import dataclasses
from sqlalchemy.orm import MappedAsDataclass

class BaseDC(MappedAsDataclass, DeclarativeBase):
    pass

class Producto(BaseDC):
    __tablename__ = "productos"
    id: Mapped[int] = mapped_column(primary_key=True, init=False)
    nombre: Mapped[str] = mapped_column(String(50))
    precio: Mapped[int] = mapped_column(default=0)

print(Producto(nombre="taza", precio="12"))  # => Producto(id=None, nombre='taza', precio='12')
print([f.name for f in dataclasses.fields(Producto)])  # => ['id', 'nombre', 'precio']
```

Es un dataclass de verdad, pero de la biblioteca estándar: **no valida**, y `precio="12"` se queda como cadena (ya fallará la base de datos, o no, si es SQLite). La documentación de SQLAlchemy ofrece un parámetro, `dataclass_callable`, para que en lugar de `dataclasses.dataclass` se use otro generador, y pone como ejemplo `pydantic.dataclasses.dataclass`. La misma página avisa de que la capa de dataclasses de Pydantic "no es totalmente compatible" con la instrumentación de SQLAlchemy y sugiere SQLModel. En mis pruebas con SQLAlchemy 2.1.9 y Pydantic 2.14.4 ni siquiera se llega a usarla: falla al definir la clase, porque Pydantic recibe las anotaciones `Mapped[...]` tal cual y no sabe generar un esquema para ellas.

```python
import pydantic
from pydantic.errors import PydanticSchemaGenerationError

try:
    class BasePyd(MappedAsDataclass, DeclarativeBase,
                  dataclass_callable=pydantic.dataclasses.dataclass):
        pass

    class Taza(BasePyd):
        __tablename__ = "tazas"
        id: Mapped[int] = mapped_column(primary_key=True, init=False)
        nombre: Mapped[str] = mapped_column(String(50))
except PydanticSchemaGenerationError as e:
    print(e.code)  # => schema-for-unknown-type
```

`TypeAdapter(Producto)` falla con el mismo error por la misma razón. La conclusión práctica coincide con la del resto del capítulo: el mapeo dataclass de SQLAlchemy es útil para tener constructores y `repr` cómodos y tipados en las entidades, pero la validación en la frontera la hace un DTO de Pydantic aparte.

## Resumen

- Entidades del ORM y DTOs de Pydantic cambian por motivos distintos: una entidad y varios DTOs (crear, actualizar, leer) por recurso.
- `from_attributes=True` hace un `getattr` por cada campo declarado. Con el ORM, eso puede disparar cargas perezosas: un DTO con una relación sin cargar es un N+1 escondido en `model_validate` (o en el `response_model` de FastAPI). Se arregla en la consulta, con `selectinload`.
- Un `AttributeError` al leer se trata como campo ausente; cualquier otra excepción se convierte en un error `get_attribute_error`. Así se ven `DetachedInstanceError` (sesión cerrada, o atributos expirados por `expire_on_commit`) y `raiseload`.
- Construye los DTOs dentro de la sesión, usa `expire_on_commit=False` en APIs y `raiseload("*")` como red de seguridad.
- Asignación masiva: nunca apliques un `dict` de la petición con `setattr`. El DTO de entrada es la lista de campos permitidos, y `model_dump(exclude_unset=True)` aplica solo lo enviado.
- Validación en tres capas: Pydantic en la entrada, `@validates` o el servicio para invariantes del dominio, y restricciones de la base de datos para lo que depende de la concurrencia.
- SQLModel une ambos mundos con una metaclase que hereda de las dos; sus clases `table=True` no validan en el constructor. Compensa en CRUD sencillos.
- `MappedAsDataclass` da dataclasses estándar sin validación; con `dataclass_callable=pydantic.dataclasses.dataclass` falla al definir la clase en las versiones actuales.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un endpoint devuelve <code>list[AutorDetalle]</code> y en local va bien, pero en producción tarda segundos con 500 autores. El código hace <code>return db.scalars(select(Autor)).all()</code>. Explica qué pasa paso a paso.</summary>

La consulta trae los 500 autores en un solo `SELECT`, sin sus libros. Al volver del endpoint, FastAPI valida la lista contra `response_model` con `from_attributes`. Para cada autor, el validador de `AutorDetalle` hace `getattr(autor, "libros")`, y ese `getattr` es el descriptor instrumentado de SQLAlchemy, que ve la relación sin cargar y lanza un `SELECT ... WHERE libros.autor_id = ?`. Resultado: 501 consultas, cada una con su ida y vuelta a la base de datos.

En local apenas se nota porque hay cinco autores y la base de datos está en la misma máquina. Funciona sin error porque la sesión sigue abierta mientras se serializa la respuesta.

Arreglo: `select(Autor).options(selectinload(Autor.libros))`, que hace dos consultas en total. Y para que no vuelva a pasar, `raiseload("*")` en las consultas del endpoint o un test que cuente consultas (capítulo 23).
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>aplicar(entidad, dto, prohibidos)</code> que copie sobre la entidad solo los campos enviados del DTO, y que lance <code>ValueError</code> si alguno es una columna prohibida (por si alguien añade <code>es_admin</code> al DTO por error).</summary>

```python
def aplicar(entidad, dto, prohibidos=frozenset({"id", "es_admin"})):
    cambios = dto.model_dump(exclude_unset=True)
    peligrosos = prohibidos & cambios.keys()
    if peligrosos:
        raise ValueError(f"campos no asignables: {sorted(peligrosos)}")
    for campo, valor in cambios.items():
        setattr(entidad, campo, valor)
    return entidad

class AdminActualizar(UsuarioActualizar):
    es_admin: bool | None = None          # el error que queremos atrapar

ana = Usuario(email="ana@example.com", nombre="ana", es_admin=False)
print(aplicar(ana, UsuarioActualizar(nombre="Ana")).nombre)  # => Ana
try:
    aplicar(ana, AdminActualizar(es_admin=True))
except ValueError as e:
    print(e)  # => campos no asignables: ['es_admin']
print(aplicar(ana, AdminActualizar(nombre="Ana B.")).nombre)  # => Ana B.
```

El último caso muestra por qué se usa `exclude_unset`: el DTO peligroso tiene `es_admin`, pero si el cliente no lo envía, no está en los cambios y no hay nada que bloquear. La lista de prohibidos es una segunda defensa; la primera sigue siendo que cada endpoint tenga su DTO con solo los campos permitidos.
</details>

<details class="ej" markdown="1">
<summary>3. Tu equipo empieza un servicio nuevo y discute entre SQLModel y "SQLAlchemy + DTOs de Pydantic". El servicio tendrá tablas con columnas internas, una jerarquía de herencia de tablas y consultas con CTE. ¿Qué recomiendas y por qué?</summary>

SQLAlchemy con DTOs separados. Los motivos salen de cómo funciona SQLModel por dentro:

- Con columnas internas, igualmente necesitas varios modelos (`HeroeBase`, `Heroe`, `HeroePublico`), así que el ahorro de "una sola clase" desaparece.
- La herencia de tablas y las relaciones complejas se configuran con opciones del ORM que SQLModel no expone con su propia sintaxis: acabas escribiendo `sa_column=Column(...)` y `sa_relationship_kwargs={...}`, es decir, SQLAlchemy con otra capa encima.
- Las CTE y consultas avanzadas (capítulo 19) se escriben con `select()` de SQLAlchemy en ambos casos.
- Las clases `table=True` no validan en el constructor, lo que sorprende a quien espera el comportamiento de Pydantic.

SQLModel sería razonable para un CRUD con entidades que coinciden casi uno a uno con la API. Aquí, el coste de separar (unos DTOs más) es pequeño frente a la claridad de que cada clase haga una sola cosa. Y los problemas de este capítulo (N+1 al validar, sesión cerrada, asignación masiva) son los mismos con cualquiera de las dos opciones.
</details>
