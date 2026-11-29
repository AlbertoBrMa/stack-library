# Configuración y patrones

Hasta ahora has visto cómo valida y serializa Pydantic un modelo «normal». En una aplicación real casi ningún modelo es normal: el de entrada de la API rechaza campos desconocidos, el de configuración es inmutable, el DTO se construye desde una entidad de SQLAlchemy, la respuesta paginada es genérica y alguien ha metido un `model_construct` «por rendimiento» que deja pasar datos sin validar. Todo eso se controla con `model_config` y con un puñado de patrones que conviene conocer por dentro.

En este capítulo vas a ver las opciones de `ConfigDict` que más cambian el comportamiento (`extra`, `frozen`, `validate_assignment`, `strict`, `from_attributes` y la configuración de alias de la 2.11), los modelos genéricos, `RootModel`, las dataclasses y los `TypedDict` con Pydantic. Al final, `model_copy` y `model_construct`: dos métodos que **no validan** y que están detrás de muchos bugs.

## Dónde vive la configuración

`model_config` es un `dict` (con el tipo `ConfigDict`, un `TypedDict`, para que el editor te ayude). `ModelMetaclass` lo lee **al crear la clase**, lo fusiona con el de las clases base y lo usa para generar el core schema (capítulo 2). Una subclase hereda la configuración y puede sobrescribir claves sueltas:

```python
import warnings
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, ValidationError

class EntradaApi(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

class CrearUsuario(EntradaApi):
    model_config = ConfigDict(frozen=True)
    nombre: str

print(CrearUsuario.model_config)  # => {'extra': 'forbid', 'str_strip_whitespace': True, 'frozen': True}
print(repr(CrearUsuario(nombre="  Ana ").nombre))  # => 'Ana'
```

Como la configuración se «compila» dentro del esquema, **cambiarla después no sirve de nada**:

```python
CrearUsuario.model_config["extra"] = "allow"
try:
    CrearUsuario(nombre="Ana", rol="admin")
except ValidationError as e:
    print(e.errors()[0]["type"])  # => extra_forbidden
```

El validador de Rust ya se construyó con `extra="forbid"`. El patrón de la clase base con la configuración común (`EntradaApi`, `SalidaApi`) es la forma limpia de compartirla.

## `extra`: qué hacer con lo que sobra

Por defecto, `extra="ignore"`: los campos desconocidos se descartan en silencio. Las otras opciones son `"forbid"` (error `extra_forbidden`) y `"allow"` (se guardan en `__pydantic_extra__`, que se lee con `model_extra`).

```python
class Abierto(BaseModel):
    model_config = ConfigDict(extra="allow")
    id: int

a = Abierto(id=1, origen="web")
print(a.model_extra, a.model_dump())  # => {'origen': 'web'} {'id': 1, 'origen': 'web'}
a.nota = "revisar"
print(sorted(a.model_fields_set))  # => ['id', 'nota', 'origen']
```

Desde la 2.13, un extra asignado después de crear la instancia también aparece en `model_fields_set`, así que `exclude_unset` lo incluye.

¿Cuál usar? En la **entrada de una API**, `forbid` detecta errores del cliente: un `"emial"` mal escrito da un 422 en lugar de ignorarse y dejar el email sin cambiar. Pero es un contrato más rígido: si un cliente antiguo envía un campo que retiraste, empieza a fallar. En los modelos que **leen** datos de otros (webhooks, APIs de terceros), `ignore` es lo prudente, porque el proveedor añadirá campos sin avisarte. `allow` es para casos de verdad abiertos, como metadatos libres, y conviene evitarlo en la entrada de una API: es la puerta a la asignación masiva (capítulo 24).

## `frozen` y `validate_assignment`

Un modelo normal es mutable y **no valida al asignar**: `u.edad = "muchos"` se acepta y el error aparece más tarde, al serializar (capítulo 5). Tienes dos opciones:

- **`validate_assignment=True`**: cada asignación pasa por `SchemaValidator.validate_assignment`, que valida el campo con su tipo y sus validadores y vuelve a ejecutar los validadores de modelo. Ojo: en mis pruebas con la 2.14, si lo que falla es un validador de modelo *after*, el `ValidationError` se lanza **después** de que el nuevo valor quede asignado; no confíes en que la instancia siga intacta tras el error.
- **`frozen=True`**: prohíbe asignar. Además, genera un `__hash__` a partir de los campos, así que la instancia se puede usar como clave de un `dict` o en un `set`.

```python
class Ajustes(BaseModel):
    model_config = ConfigDict(frozen=True)
    zona: str
    reintentos: int = 3
    hosts: list[str] = []

aj = Ajustes(zona="eu")
try:
    aj.zona = "us"
except ValidationError as e:
    print(e.errors()[0]["type"])  # => frozen_instance
aj.hosts.append("db1")  # la lista sigue siendo mutable
print(aj.hosts)  # => ['db1']
try:
    hash(aj)
except TypeError as e:
    print(e)  # => unhashable type: 'list'
```

`frozen` es **superficial**: impide reasignar los atributos, no modificar los objetos que contienen. Y el `__hash__` generado falla en cuanto un campo no es *hashable*. Si quieres inmutabilidad de verdad, usa tipos inmutables: `tuple[str, ...]` en lugar de `list[str]`, `frozenset` en lugar de `set` y, desde la 2.14, `frozendict` (de Python 3.15) para diccionarios. También puedes congelar campos sueltos con `Field(frozen=True)`, que da el error `frozen_field`: útil para el `id` de una entidad.

## `strict`: sin conversiones

`strict=True` en la configuración aplica el modo estricto del capítulo 3 a todos los campos: `"1"` ya no es un `int`. Se puede activar por campo (`Field(strict=True)` o `Strict()` en `Annotated`) o por llamada (`model_validate(..., strict=True)`), y la llamada manda sobre la configuración:

```python
class Pago(BaseModel):
    model_config = ConfigDict(strict=True)
    centimos: int

try:
    Pago(centimos="100")
except ValidationError as e:
    print(e.errors()[0]["type"])  # => int_type
print(Pago.model_validate({"centimos": "100"}, strict=False).centimos)  # => 100
print(Pago.model_validate_json('{"centimos": 100}').centimos)  # => 100
```

Recuerda que en JSON el modo estricto es más permisivo con lo que JSON no puede representar: una fecha en texto es válida en estricto desde JSON, pero no desde un `str` de Python (capítulo 3). Es lo que hace que un mismo modelo estricto funcione en la API y falle en un test que pasa diccionarios con fechas como texto.

## `from_attributes`: validar objetos, no diccionarios

Por defecto, un modelo solo acepta un `dict` o una instancia de sí mismo. Con `from_attributes=True` acepta **cualquier objeto** y lee los campos con `getattr`. Es lo que permite construir un DTO desde una entidad de SQLAlchemy (el antiguo `orm_mode` de v1):

```python
class FilaUsuario:  # imagina una entidad de SQLAlchemy
    def __init__(self):
        self.id, self.nombre = 1, "ana"

    @property
    def email(self):
        print("  (calculando email)")
        return "ana@ejemplo.es"

class UsuarioDto(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nombre: str
    email: str

print(UsuarioDto.model_validate(FilaUsuario()))
```

```text
  (calculando email)
id=1 nombre='ana' email='ana@ejemplo.es'
```

El `getattr` dispara cualquier lógica que haya detrás del atributo: una `property`, un descriptor o, en SQLAlchemy, **una carga perezosa** que lanza una consulta por cada objeto. Un DTO con un campo `pedidos: list[PedidoDto]` validado desde una lista de cien usuarios son cien consultas (el N+1 del capítulo 23 de *FastAPI por dentro*), y en asyncio, un `MissingGreenlet` (capítulo 20). Lo verás a fondo en el capítulo 24.

Una trampa más: la opción de configuración **solo vale para el modelo que la declara**. Si un campo anidado es de otro modelo sin `from_attributes`, falla. El argumento de la llamada, en cambio, se propaga a todo el árbol:

```python
class Direccion:
    calle = "Mayor"

class Persona:
    nombre, direccion = "ana", Direccion()

class DireccionDto(BaseModel):
    calle: str

class PersonaDto(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    nombre: str
    direccion: DireccionDto

try:
    PersonaDto.model_validate(Persona())
except ValidationError as e:
    print(e.errors()[0]["type"], e.errors()[0]["loc"])  # => model_type ('direccion',)
print(PersonaDto.model_validate(Persona(), from_attributes=True))  # => nombre='ana' direccion=DireccionDto(calle='Mayor')
```

Lo práctico es ponerlo en una clase base común para todos los DTO que se construyen desde entidades.

## Alias en la entrada: la configuración de la 2.11

Hasta la 2.10, la regla era confusa: con un `alias`, la validación solo aceptaba el alias, salvo con `populate_by_name=True`, que aceptaba los dos. La 2.11 lo reemplazó por tres opciones independientes:

- `validate_by_alias` (por defecto `True`): acepta el alias en la entrada.
- `validate_by_name` (por defecto `False`): acepta el nombre del campo.
- `serialize_by_alias` (por defecto `False`): usa el alias al serializar (capítulo 5).

`populate_by_name` equivale a `validate_by_name=True`. La documentación lo desaconseja y anuncia que se retirará en v3, aunque en la 2.14 todavía no emite aviso.

```python
from pydantic.alias_generators import to_camel

class Solo(BaseModel):
    nombre_completo: str = Field(alias="nombreCompleto")

class Ambos(BaseModel):
    model_config = ConfigDict(validate_by_name=True)
    nombre_completo: str = Field(alias="nombreCompleto")

try:
    Solo(nombre_completo="Ana")
except ValidationError as e:
    print(e.errors()[0]["type"], e.errors()[0]["loc"])  # => missing ('nombreCompleto',)
print(Ambos(nombre_completo="Ana"), Ambos(nombreCompleto="Ana"))  # => nombre_completo='Ana' nombre_completo='Ana'
print(Solo.model_validate({"nombre_completo": "Ana"}, by_name=True))  # => nombre_completo='Ana'
```

El error de `Solo` es instructivo: el campo se llama `nombre_completo`, pero el `loc` dice `nombreCompleto`, porque solo se acepta el alias. Pasar el nombre «no cuenta», y el valor desaparece en silencio si no fuera obligatorio. Es un error típico en tests escritos a mano o por una IA.

Desactivar las dos cosas (`validate_by_alias=False` y `validate_by_name=False`) no tiene sentido y falla al crear la clase (`PydanticUserError` con el código `validate-by-alias-and-name-false`). Con `validate_by_alias=False` y nombres activados, los alias solo sirven para la salida.

El caso típico de una API en camelCase con código Python en snake_case queda así:

```python
class ApiModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, validate_by_name=True, serialize_by_alias=True)

class Cliente(ApiModel):
    nombre_fiscal: str
    codigo_postal: str

cli = Cliente.model_validate({"nombreFiscal": "ACME", "codigoPostal": "28001"})
print(cli.model_dump())  # => {'nombreFiscal': 'ACME', 'codigoPostal': '28001'}
print(Cliente(nombre_fiscal="ACME", codigo_postal="28001") == cli)  # => True
```

El código construye con nombres de Python, el JSON viaja en camelCase y no hay que acordarse de `by_alias=True` en cada volcado. Para nombres alternativos en la entrada (migrar `user` a `usuario` sin romper clientes), `validation_alias=AliasChoices("usuario", "user")` acepta varios, y `AliasPath("meta", "u")` lee de una ruta anidada.

Otro cambio de la 2.11: leer `model_fields` desde una **instancia** (`cli.model_fields`) está obsoleto (`PydanticDeprecatedSince211`). Léelo de la clase: `type(cli).model_fields`.

## Modelos genéricos

Una respuesta paginada tiene la misma forma para usuarios, pedidos o productos. Un modelo genérico la escribe una vez. Desde Python 3.12 puedes usar la sintaxis del PEP 695, que Pydantic admite desde la 2.11:

```python
class Pagina[T](BaseModel):
    items: list[T]
    total: int

class ProductoDto(BaseModel):
    nombre: str

pag = Pagina[ProductoDto](items=[{"nombre": "pan"}], total=1)
print(pag)  # => items=[ProductoDto(nombre='pan')] total=1
print(Pagina[int].__name__, Pagina[int] is Pagina[int])  # => Pagina[int] True
```

`Pagina[int]` no es un alias de tipo: es una **clase nueva**, una subclase de `Pagina` creada al parametrizar, con su propio core schema y su propio validador. Pydantic la guarda en una caché (por eso `Pagina[int] is Pagina[int]`), así que el coste de construirla se paga una vez. Para FastAPI es una clase normal, con nombre propio en OpenAPI (`Pagina_ProductoDto_`).

Si usas la clase **sin parametrizar**, `T` se trata como `Any` (o como su límite, si lo tiene) y no se valida nada:

```python
print(Pagina(items=["x", 1], total=2))  # => items=['x', 1] total=2
```

Ojo con crear parametrizaciones dentro de una función que se llama en cada petición, como `Pagina[modelo]` con un modelo distinto cada vez: la caché crece sin límite.

## `RootModel`: cuando el dato no es un objeto

Un modelo siempre valida un objeto con campos. Si el JSON es una lista o un escalar, `RootModel` envuelve un único valor en el atributo `root`:

```python
from pydantic import RootModel, TypeAdapter

class Ids(RootModel[list[int]]):
    pass

ids = Ids.model_validate_json("[1, 2, 3]")
print(ids.root, ids.model_dump_json())  # => [1, 2, 3] [1,2,3]
print(TypeAdapter(list[int]).validate_json("[1, 2, 3]"))  # => [1, 2, 3]
```

`RootModel` tiene sentido cuando quieres métodos (`__iter__`, `__getitem__`) o validadores sobre la colección, o cuando una API de terceros exige un modelo. Si solo quieres validar, `TypeAdapter` (capítulo 3) es más directo y no te obliga a escribir `.root` en todas partes.

## Dataclasses y TypedDict

Pydantic valida tres «formas» además de `BaseModel`:

- **`pydantic.dataclasses.dataclass`**: una dataclass normal (capítulo 12 de *Python por dentro*) con validación en el `__init__`. No hereda de `BaseModel`: no tiene `model_dump` (usa `dataclasses.asdict` o un `TypeAdapter`) y no valida al asignar salvo con `validate_assignment`.
- **Una dataclass estándar** como campo de un modelo: Pydantic genera su esquema a partir de los campos y la valida al construir el modelo, aunque fuera de él siga siendo una dataclass sin validación.
- **`TypedDict`**: el resultado es un `dict` de verdad, no un objeto. Es la opción más ligera para datos que solo pasan por tu código.

```python
import dataclasses
from typing import NotRequired, TypedDict

from pydantic.dataclasses import dataclass

@dataclass
class Punto:
    x: int
    y: int = 0

p = Punto(x="3")
print(p, dataclasses.asdict(p))  # => Punto(x=3, y=0) {'x': 3, 'y': 0}
p.x = "no valida"  # nadie lo comprueba
print(repr(p.x))  # => 'no valida'

class Evento(TypedDict):
    id: int
    tipo: NotRequired[str]

ev = TypeAdapter(Evento).validate_python({"id": "7", "basura": 1})
print(ev, type(ev).__name__)  # => {'id': 7} dict
```

¿Cuándo usar cada una? `BaseModel` para lo que cruza fronteras: entrada y salida de APIs, configuración, mensajes. Las dataclasses de Pydantic cuando ya tienes dataclasses y quieres validarlas sin cambiar su API. `TypedDict` con `TypeAdapter` para validar `dict` sin pagar la creación de objetos. Y una dataclass mapeada de SQLAlchemy (capítulo 14) no es una dataclass de Pydantic: el capítulo 24 cuenta cómo combinarlas.

## `model_copy`: copiar sin validar

`model_copy(update=...)` crea una copia con algunos campos cambiados. Parece la forma natural de «modificar» un modelo inmutable, pero **no valida nada** de lo que pasas en `update`:

```python
from pydantic import field_validator

class Linea(BaseModel):
    cantidad: int

class Pedido(BaseModel):
    estado: str = "nuevo"
    total: int
    lineas: list[Linea] = []

    @field_validator("estado")
    @classmethod
    def estado_valido(cls, v):
        if v not in {"nuevo", "pagado", "enviado"}:
            raise ValueError("estado desconocido")
        return v

pedido = Pedido(total=10, lineas=[Linea(cantidad=1)])
copia = pedido.model_copy(update={"total": "veinte", "estado": "inventado"})
print(repr(copia.total), copia.estado)  # => 'veinte' inventado
```

Ni el tipo ni el validador. La copia tiene un `str` en un campo `int` y un estado imposible, y el problema aparecerá lejos de aquí, al serializar o al guardar. `update` tampoco entiende de alias: la clave se mete tal cual en `__dict__`.

```python
class ConAlias(BaseModel):
    nombre_completo: str = Field(alias="nombreCompleto")

ca = ConAlias(nombreCompleto="Ana").model_copy(update={"nombreCompleto": "Eva"})
print(ca, sorted(ca.__dict__))  # => nombre_completo='Ana' ['nombreCompleto', 'nombre_completo']
```

El campo real sigue valiendo `"Ana"` y hay un atributo basura al lado. Tampoco le importa `frozen`: `model_copy(update=...)` funciona en un modelo congelado.

La segunda trampa es que la copia es **superficial** por defecto. Las listas y los modelos anidados se comparten:

```python
superficial = pedido.model_copy()
superficial.lineas.append(Linea(cantidad=2))
print(len(pedido.lineas))  # => 2
profunda = pedido.model_copy(deep=True)
profunda.lineas.append(Linea(cantidad=3))
print(len(pedido.lineas))  # => 2
```

Con `deep=True` se usa `copy.deepcopy`. Desde la 2.14, solo se copian en profundidad los campos que **no** vienen en `update`; lo que pasas en `update` se guarda tal cual, sin copiar:

```python
nuevas = [Linea(cantidad=9)]
print(pedido.model_copy(update={"lineas": nuevas}, deep=True).lineas is nuevas)  # => True
```

Si necesitas una copia **validada**, pasa por el validador de forma explícita:

```python
datos = {**pedido.model_dump(), "estado": "inventado"}
try:
    Pedido.model_validate(datos)
except ValidationError as e:
    print(e.errors()[0]["type"])  # => value_error
```

Con `validate_assignment=True` también puedes copiar y luego asignar, y cada asignación se valida.

## `model_construct`: construir sin validar

`model_construct(**valores)` crea una instancia sin pasar por el validador: asigna `__dict__`, rellena los valores por defecto, calcula `model_fields_set` y ejecuta `model_post_init` si existe. Está pensado para datos que **ya sabes** que son válidos, como filas que acabas de leer de tu propia base de datos. Lo que no hace es igual de importante:

```python
c = Pedido.model_construct(total="mil", lineas=[{"cantidad": 1}])
print(repr(c.total), c.estado, type(c.lineas[0]).__name__)  # => 'mil' nuevo dict
print(sorted(c.model_fields_set))  # => ['lineas', 'total']

vacio = Pedido.model_construct()
try:
    vacio.total
except AttributeError as e:
    print(e)  # => 'Pedido' object has no attribute 'total'
```

- **No convierte tipos**: `"mil"` se queda como texto.
- **No construye los modelos anidados**: `lineas` contiene diccionarios, no objetos `Linea`. Cualquier `c.lineas[0].cantidad` falla con `AttributeError`, y `model_dump` avisa con `PydanticSerializationUnexpectedValue`.
- **No comprueba obligatorios**: un campo sin valor ni defecto simplemente no existe en `__dict__`.
- **No ejecuta validadores**, tampoco los de modelo: las invariantes que proteges con `@model_validator` no se cumplen.

Y la razón habitual para usarlo, el rendimiento, es más débil de lo que parece en v2. La validación ocurre en Rust, mientras que `model_construct` es código Python (en `pydantic/main.py`) que recorre `model_fields` campo a campo:

```python
import timeit

class Simple(BaseModel):
    a: int
    b: str

validar = min(timeit.repeat(lambda: Simple(a=1, b="x"), number=20000, repeat=5))
construir = min(timeit.repeat(lambda: Simple.model_construct(a=1, b="x"), number=20000, repeat=5))
print(construir > validar)  # => True
```

En mis pruebas con la 2.14, para un modelo pequeño `model_construct` es **unas dos veces más lento** que validar. Puede salir a cuenta con modelos grandes, con validadores caros en Python o con datos muy anidados, pero mídelo (capítulo 8) antes de renunciar a la validación. Cuando una IA te proponga `model_construct` «para ir más rápido», pídele el benchmark.

## Resumen

- `model_config` se lee al crear la clase, se hereda y se fusiona con el de las bases, y se compila en el esquema: cambiarlo después no tiene efecto. Compártelo con clases base.
- `extra`: `ignore` (por defecto) para datos de terceros, `forbid` para detectar errores del cliente en tu API, `allow` solo para datos de verdad abiertos. Desde la 2.13, los extra asignados después aparecen en `model_fields_set`.
- Sin `validate_assignment`, asignar no valida. `frozen` prohíbe asignar y genera `__hash__`, pero es superficial y falla con campos no *hashables*.
- `strict` se configura en el modelo, el campo o la llamada, y la llamada manda. En JSON, el estricto acepta texto para fechas y UUID.
- `from_attributes` lee con `getattr` (y dispara propiedades y cargas perezosas). En la configuración solo afecta al modelo que la declara; como argumento de llamada se propaga a los anidados.
- 2.11: `validate_by_alias` (True), `validate_by_name` (False) y `serialize_by_alias` (False) sustituyen a `populate_by_name`. Con alias y sin `validate_by_name`, pasar el nombre del campo no cuenta.
- `Pagina[T]` crea y cachea una subclase por parametrización. Sin parametrizar, `T` no se valida.
- `RootModel` para valores que no son objetos; `TypeAdapter` si solo quieres validar. Las dataclasses de Pydantic validan en `__init__`; `TypedDict` devuelve `dict`.
- `model_copy(update=...)` no valida, no entiende alias, ignora `frozen` y es superficial. Desde la 2.14, `deep=True` no copia lo que pasas en `update`.
- `model_construct` no convierte, no construye anidados, no comprueba obligatorios ni ejecuta validadores. Y para modelos pequeños es más lento que validar.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un modelo tiene <code>model_config = ConfigDict(from_attributes=True)</code> y un campo <code>autor: AutorDto</code>. Validarlo desde una entidad falla con <code>model_type</code> en <code>('autor',)</code>. ¿Por qué? Da dos arreglos.</summary>

La configuración pertenece a cada modelo: el esquema de `AutorDto` se generó con `from_attributes=False`, así que solo acepta un `dict` o una instancia de `AutorDto`, y la entidad del autor no es ninguna de las dos. Arreglos:

1. Poner `from_attributes=True` también en `AutorDto`. Lo más limpio es una clase base `DtoDesdeOrm` con esa configuración, de la que hereden todos los DTO.
2. Pasar el argumento en la llamada: `Dto.model_validate(entidad, from_attributes=True)`, que se aplica a todo el árbol.

Con SQLAlchemy, recuerda además que leer `entidad.autor` puede lanzar una consulta (carga perezosa). Asegúrate de cargarlo antes con `selectinload` o `joinedload` (capítulo 18).
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una función <code>actualizar(modelo, **cambios)</code> que devuelva una copia con los cambios <strong>validados</strong> y que acepte tanto nombres de campo como alias.</summary>

En lugar de `model_copy`, vuelca el modelo **por nombre**, mezcla los cambios y vuelve a validar con `by_name=True` y `by_alias=True`, para aceptar las dos formas:

```python
def actualizar(modelo: BaseModel, **cambios):
    datos = {**modelo.model_dump(by_alias=False), **cambios}
    return type(modelo).model_validate(datos, by_name=True, by_alias=True)

class Ficha(BaseModel):
    nombre_completo: str = Field(alias="nombreCompleto")
    edad: int

f = Ficha(nombreCompleto="Ana", edad=30)
print(actualizar(f, edad="31"))  # => nombre_completo='Ana' edad=31
print(actualizar(f, nombreCompleto="Eva").nombre_completo)  # => Eva
try:
    actualizar(f, edad="muchos")
except ValidationError as e:
    print(e.errors()[0]["type"])  # => int_parsing
```

Detalles: `model_dump()` en modo Python devuelve modelos anidados como diccionarios, que se vuelven a validar sin problema. Si un cambio y el volcado usan dos claves distintas para el mismo campo (`nombre_completo` y `nombreCompleto`), Pydantic usa la del alias. Por eso el volcado va por nombre y el cambio, si viene con alias, gana. Y `model_fields_set` de la copia incluye todos los campos: si te importa `exclude_unset`, vuelca con `exclude_unset=True`.
</details>

<details class="ej" markdown="1">
<summary>3. En una revisión encuentras este código en un repositorio: <code>return [PedidoDto.model_construct(**fila._mapping) for fila in resultado]</code>, con el comentario «más rápido que validar». ¿Qué le dirías al autor?</summary>

Tres cosas:

1. **Probablemente no es más rápido.** En v2 la validación ocurre en Rust y `model_construct` es Python. Para modelos pequeños, en mis pruebas, es más lento. Hay que medirlo con los datos reales (capítulo 8), no suponerlo.
2. **Pierde garantías.** Si una columna cambia de tipo, o es `NULL` en una fila antigua, o una migración renombra un campo, el DTO tendrá un `None` o un `Decimal` donde esperas un `int`, o directamente le faltará el atributo. El error saltará lejos, en la serialización (con un aviso que nadie lee) o en el cliente.
3. **No construye los anidados.** Si `PedidoDto` tiene un campo de otro modelo, recibirá un `dict` o una fila, no un DTO.

La alternativa correcta es validar: `PedidoDto.model_validate(fila._mapping)`, o un `TypeAdapter(list[PedidoDto])` reutilizado, que valida toda la lista en una sola llamada a Rust. Si el perfil demuestra que la validación es el cuello de botella (raro: casi siempre lo es la consulta), entonces se discute `model_construct`, con un test que compruebe que los tipos de las columnas coinciden con los del DTO.
</details>
