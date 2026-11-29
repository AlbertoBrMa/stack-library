# Qué es Pydantic v2 y por qué está en Rust

Usas Pydantic todos los días, a veces sin saberlo: cada cuerpo JSON que entra en un endpoint de FastAPI, cada `response_model`, cada `Settings` que lee variables de entorno. Para el uso diario basta con saber que "declaras una clase con tipos y Pydantic valida". Pero en cuanto algo se sale de lo normal (un modelo que tarda en importarse, un `"3"` que se convierte en `3` cuando no debería, un error que dice que la clase "no está completamente definida", un validador que hace lento un endpoint) necesitas saber qué hay debajo.

Debajo hay dos programas que colaboran: una parte en Python que **lee tus clases** y las traduce a un diccionario, y una parte en Rust que **compila ese diccionario** en un validador y un serializador nativos. En este capítulo vas a ver esa separación: los dos paquetes, el recorrido de modelo a *core schema* y a `SchemaValidator`, el motor en Rust usado sin `BaseModel`, dónde está la frontera entre los dos lenguajes, qué cambió de la v1 a la v2 y qué se sabe de la v3.

## El problema: validar en la frontera

Todo dato que entra desde fuera (un cuerpo JSON, una fila de un CSV, una variable de entorno) es texto o una mezcla de diccionarios, listas, cadenas y números. Tu código quiere tipos fiables: un `int` positivo, un `datetime` con zona horaria, un `Decimal` para el dinero. Validar en la frontera es **comprobar** la forma, **convertir** al tipo pedido (`"2026-11-29"` a `date`) e **informar** de todos los errores con su ubicación. Serializar es el camino inverso.

En el capítulo 16 de *Python por dentro* construiste una versión de juguete: `__init_subclass__` leía las anotaciones y, en cada `__init__`, un bucle de Python recorría los campos y decidía cómo convertir cada uno. Ese diseño **interpreta las anotaciones en cada validación**: cada objeto vuelve a preguntar "¿esto es un `list[int]`?" y a desempaquetar el `Annotated`. Con modelos anidados y miles de peticiones por segundo, el trabajo repetido domina.

Pydantic v2 hace justo eso: **compila**. Lee las anotaciones una sola vez, al definir la clase, y genera una estructura que después se ejecuta sin volver a pensar en tipos de Python.

## Dos paquetes: `pydantic` y `pydantic-core`

Cuando instalas `pydantic`, en realidad instalas dos paquetes (más un par de dependencias pequeñas, `annotated-types` y `typing-inspection`):

- **`pydantic`**, en Python puro: `BaseModel`, `Field`, `TypeAdapter`, los decoradores, la generación de JSON Schema y, sobre todo, el traductor de anotaciones a esquemas.
- **`pydantic-core`**, una extensión compilada escrita en Rust con PyO3 (la biblioteca que permite escribir módulos de Python en Rust). Contiene el validador, el serializador, el analizador de JSON y los errores.

Las versiones van atadas con un `==` exacto. Puedes comprobarlo en los metadatos del paquete instalado:

```python
import importlib.metadata as md
import pydantic
import pydantic_core

requisitos = md.requires("pydantic")
print([r for r in requisitos if r.startswith("pydantic-core")])  # => ['pydantic-core==2.50.5']
print(pydantic.VERSION, pydantic_core.__version__)  # => 2.14.4 2.50.5
print(pydantic_core._pydantic_core.__file__.endswith(".so"))  # => True
```

La numeración no coincide porque durante años fueron dos repositorios; desde la 2.13, pydantic-core vive dentro del de pydantic, pero se publica aparte. El `==` existe porque la parte de Python genera esquemas que solo entiende esa versión exacta del núcleo. Si tras una actualización a medias ves errores raros, comprueba que casan: `pydantic.version.version_info()` imprime las dos versiones y los paquetes relacionados (es lo que te piden al abrir una incidencia).

El módulo compilado es un único fichero `.so` (`.pyd` en Windows) de unos 5 MB en mi instalación. Dentro va también **jiter**, el analizador de JSON en Rust que verás en el capítulo 3: no se instala como paquete de Python, va enlazado dentro del núcleo.

## El recorrido: de la clase al validador

Define un modelo y mira lo que Pydantic deja colgado de la clase:

```python
from pydantic import BaseModel, Field

class Usuario(BaseModel):
    id: int
    nombre: str = Field(min_length=1)
    activo: bool = True

print(type(Usuario.__pydantic_validator__).__name__)  # => SchemaValidator
print(type(Usuario.__pydantic_serializer__).__name__)  # => SchemaSerializer
print(type(Usuario.__pydantic_core_schema__).__name__)  # => dict
```

Tres atributos, tres etapas de un mismo recorrido:

1. **La clase.** Escribes anotaciones de Python. `ModelMetaclass` (capítulo 2) las recoge al ejecutarse la sentencia `class` y crea un `FieldInfo` por campo.
2. **El *core schema*.** El generador de esquemas (`GenerateSchema`, en `pydantic/_internal/_generate_schema.py`) traduce cada tipo a un diccionario que describe qué validar: `int` pasa a `{'type': 'int'}`, `Field(min_length=1)` añade `'min_length': 1`, un valor por defecto envuelve el esquema en otro de tipo `'default'`. El resultado se guarda en `__pydantic_core_schema__`.
3. **El validador y el serializador.** El diccionario se pasa a `SchemaValidator(...)` y `SchemaSerializer(...)`, dos clases de Rust que lo recorren **una vez** y crean un árbol de objetos nativos: un validador de modelo que contiene uno de campos, que contiene uno de enteros, otro de cadenas con restricciones…

Mira el esquema de un campo:

```python
esquema = Usuario.__pydantic_core_schema__
campos = esquema["schema"]["fields"]
print(esquema["type"], esquema["schema"]["type"])  # => model model-fields
print(campos["nombre"]["schema"])  # => {'type': 'str', 'min_length': 1}
print(campos["activo"]["schema"])  # => {'type': 'default', 'schema': {'type': 'bool'}, 'default': True}
```

El esquema solo contiene tipos básicos y referencias a funciones y clases: ni anotaciones, ni `Annotated`, ni `FieldInfo`. Si haces `print(Usuario.__pydantic_validator__)` verás el árbol compilado, con estructuras de Rust como `IntValidator { strict: false }` o `StrConstrainedValidator { min_length: Some(1), ... }`. Es una salida de depuración que cambia entre versiones, pero merece la pena mirarla una vez: lo que se ejecuta al validar ya no es tu clase, sino un árbol nativo.

Cuando escribes `Usuario(id="7", nombre="Ana")`, `BaseModel.__init__` (en `pydantic/main.py`) hace una sola cosa importante:

```py
validated_self = self.__pydantic_validator__.validate_python(data, self_instance=self)
```

Rust recorre su árbol, convierte `"7"` en `7`, comprueba la longitud de `"Ana"`, aplica el `True` por defecto y escribe el resultado en el `__dict__` de la instancia, junto con los campos que se pasaron (`__pydantic_fields_set__`, que usa `exclude_unset`). Python no recorre los campos en ningún momento.

```python
u = Usuario(id="7", nombre="Ana")
print(u.__dict__)  # => {'id': 7, 'nombre': 'Ana', 'activo': True}
print(u.model_fields_set == {"id", "nombre"})  # => True
```

Al serializar, igual: `model_dump()` y `model_dump_json()` llaman a `__pydantic_serializer__.to_python(...)` y `.to_json(...)`, y el JSON lo escribe Rust sin pasar por el módulo `json` (capítulo 5).

## Validar sin `BaseModel`: pydantic-core a pelo

La mejor forma de entender la separación es saltarse la parte de Python y hablar directamente con el núcleo. `pydantic_core.core_schema` tiene funciones que construyen esos diccionarios (son solo atajos: devuelven `dict` normales y corrientes):

```python
from pydantic_core import SchemaSerializer, SchemaValidator, ValidationError
from pydantic_core import core_schema as cs

esquema = cs.typed_dict_schema({
    "id": cs.typed_dict_field(cs.int_schema(gt=0)),
    "email": cs.typed_dict_field(cs.str_schema(strip_whitespace=True, to_lower=True)),
})
print(esquema["fields"]["id"])  # => {'type': 'typed-dict-field', 'schema': {'type': 'int', 'gt': 0}}

validador = SchemaValidator(esquema)
print(validador.validate_python({"id": "7", "email": "  Ana@Example.COM "}))  # => {'id': 7, 'email': 'ana@example.com'}
print(validador.validate_json(b'{"id": 7, "email": "X@Y.ES"}'))  # => {'id': 7, 'email': 'x@y.es'}

try:
    validador.validate_python({"id": 0})
except ValidationError as e:
    print(e.error_count(), [err["type"] for err in e.errors()])  # => 2 ['greater_than', 'missing']

serializador = SchemaSerializer(esquema)
print(serializador.to_json({"id": 7, "email": "a@b.es"}))  # => b'{"id":7,"email":"a@b.es"}'
```

No hay ni una clase de Pydantic en este bloque: solo un diccionario y dos objetos de Rust. Todo lo que conoces de Pydantic (modelos, `Field`, `Annotated`, validadores con decorador) es una capa que **genera diccionarios como este**. De ahí salen tres cosas que verás más adelante: `TypeAdapter(list[int])` da un validador a cualquier tipo, no solo a modelos (capítulo 3); un tipo propio se integra devolviendo su trozo de esquema desde `__get_pydantic_core_schema__` (capítulo 4); y en el proyecto del capítulo 9 harás en Python lo mismo que hace Rust aquí: compilar un esquema en funciones que validan.

## Qué parte es Python y qué parte es Rust

Con el recorrido claro, el reparto es este:

| Trabajo | Dónde | Cuándo |
|---|---|---|
| Recoger anotaciones y crear los `FieldInfo` | Python (`_model_construction.py`, `_fields.py`) | Al definir la clase |
| Traducir tipos a core schema | Python (`_generate_schema.py`) | Al definir la clase |
| Recorrer el esquema para resolver referencias | Rust (desde la 2.14) | Al definir la clase |
| Compilar el esquema en validador y serializador | Rust | Al definir la clase |
| Validar, convertir y acumular errores | Rust | En cada validación |
| Analizar JSON (jiter) y escribir JSON | Rust | En cada validación o volcado |
| Tus validadores, `default_factory`, `field_serializer` | Python, llamado desde Rust | En cada validación o volcado |
| Generar JSON Schema (OpenAPI) | Python (`pydantic/json_schema.py`) | Cuando se pide |

Las dos primeras filas son el **coste de construcción**, que se paga al importar (capítulos 2 y 8). La quinta es la razón de que validar sea rápido. Y la séptima es la que más te afecta a diario: **cada vez que el árbol de Rust llega a una función tuya, cruza de vuelta a Python**. Lo ves con un esquema que incluye una función:

```python
llamadas = []

def capitalizar(valor: str) -> str:
    llamadas.append(valor)
    return valor.title()

nombres = SchemaValidator(
    cs.list_schema(cs.no_info_after_validator_function(capitalizar, cs.str_schema()))
)
print(nombres.validate_python(["ana", "luis", "eva"]))  # => ['Ana', 'Luis', 'Eva']
print(len(llamadas))  # => 3
```

Un `@field_validator(mode="after")` se traduce exactamente en un nodo `function-after` como este (es lo que construye `no_info_after_validator_function`). Rust valida la cadena, llama a tu función con el resultado (una llamada de Python, con su coste de crear marcos, convertir argumentos y comprobar excepciones) y sigue con lo que devuelvas. Para una lista de 10.000 elementos son 10.000 idas y vueltas. Casi siempre da igual, pero conviene saberlo: una restricción declarativa (`Field(gt=0)`, `max_length`, `pattern`) se comprueba dentro de Rust, y un validador escrito a mano que hace lo mismo cruza la frontera en cada valor. Lo medirás en el capítulo 8.

!!! nota "API pública frente a detalle interno"
    `BaseModel`, `TypeAdapter`, `Field` y `pydantic_core.core_schema` son API pública. Los atributos `__pydantic_core_schema__`, `__pydantic_validator__` y `__pydantic_serializer__` están documentados para inspección, pero el contenido exacto del esquema que genera Pydantic puede cambiar entre versiones menores. Todo lo que está bajo `pydantic._internal` (que vas a leer mucho en los capítulos siguientes) es detalle de implementación: ha cambiado en casi todas las versiones de la 2.x y seguirá cambiando. Úsalo para entender, no para importarlo en tu código.

## Por qué Rust

Pydantic v1 era Python. Las versiones publicadas en PyPI se compilaban con Cython para ganar velocidad, pero la lógica seguía siendo la de un programa en Python que recorre los campos y llama a funciones de conversión. Los autores llegaron al límite de lo que se podía optimizar así y, para la v2, reescribieron el núcleo en Rust. Las razones son varias, y no todas son de velocidad bruta:

- **Compilar una vez, ejecutar muchas.** Cada nodo del árbol ya sabe qué hacer: un `IntValidator` no pregunta si es un entero; *es* el validador de enteros. Al validar no hay `isinstance` de tipos de `typing` ni desempaquetado de `Annotated`.
- **Errores acumulados baratos.** Recoger todos los errores con su `loc` exige pasar contexto por todo el recorrido; en Rust son estructuras en la pila, no objetos y excepciones de Python.
- **JSON directo a objetos.** Con `validate_json`, jiter lee el texto y el validador lo consume sin un diccionario intermedio completo (capítulo 3).
- **Seguridad de memoria.** Una extensión en C de este tamaño sería una fuente de errores de memoria; Rust los evita al compilar y PyO3 gestiona las referencias a objetos de Python. También facilita el soporte experimental de Python sin GIL que llegó en la 2.11.

¿Cuánto más rápido? Depende muchísimo del modelo, y las cifras de los anuncios son de sus propias pruebas. El paquete actual trae la v1 dentro, en `pydantic.v1` (para migrar poco a poco), así que puedes medir tú mismo. En mis pruebas con un modelo de seis campos (entero, tres cadenas, fecha, lista de cadenas y decimal, todos llegando como texto), crear 20.000 instancias fue unas 7 veces más rápido con la v2 que con `pydantic.v1`, tanto en 3.14 como en 3.15. Ojo con la comparación: el `pydantic.v1` incluido es Python puro (no trae ninguna extensión compilada), mientras que la v1 original se publicaba compilada con Cython; contra aquella, la diferencia habría sido algo menor.

```python
import timeit
import warnings
from datetime import datetime

with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    import pydantic.v1 as v1

class UsuarioV2(BaseModel):
    id: int
    alta: datetime
    etiquetas: list[str]

class UsuarioV1(v1.BaseModel):
    id: int
    alta: datetime
    etiquetas: list[str]

datos = {"id": "1", "alta": "2026-11-29T10:00:00", "etiquetas": ["a", "b"]}
t2 = min(timeit.repeat(lambda: UsuarioV2(**datos), number=2000, repeat=3))
t1 = min(timeit.repeat(lambda: UsuarioV1(**datos), number=2000, repeat=3))
print(t2 < t1)  # => True
```

El precio de la velocidad está en la otra punta: **construir** el validador cuesta más que en la v1, porque hay que generar el esquema completo y compilarlo. Es la razón de que la 2.11 se dedicara casi entera a reducir ese coste (capítulo 2) y de que exista `defer_build`.

## De v1 a v2: lo que cambió de verdad

La v2 salió el 30 de junio de 2023. Si mantienes código antiguo, o revisas código que una IA ha generado con ejemplos de la v1 (pasa mucho), estas son las diferencias que más se notan:

| v1 | v2 |
|---|---|
| `class Config:` dentro del modelo | `model_config = ConfigDict(...)` |
| `.dict()`, `.json()`, `.copy()` | `.model_dump()`, `.model_dump_json()`, `.model_copy()` |
| `parse_obj`, `parse_raw` | `model_validate`, `model_validate_json` |
| `orm_mode = True`, `from_orm` | `from_attributes=True`, `model_validate(obj)` |
| `@validator`, `@root_validator` | `@field_validator`, `@model_validator` |
| `__fields__` | `model_fields` (en la clase) |
| `__get_validators__` en tipos propios | `__get_pydantic_core_schema__` |

Los nombres antiguos siguen existiendo en `BaseModel` como métodos obsoletos que emiten `PydanticDeprecatedSince20` y llaman a los nuevos. Más importantes que los nombres son los **cambios de comportamiento**, porque no dan advertencia:

- **Menos conversiones implícitas.** La v1 convertía casi cualquier cosa en cadena; la v2 no acepta un `int` donde pides `str`, ni en modo laxo. El modo laxo y el estricto y la tabla completa de conversiones están en el capítulo 3.
- **`Optional[X]` ya no significa "opcional".** En la v1, `x: Optional[int]` tenía `None` por defecto. En la v2 es un campo **obligatorio** que admite `None`; si quieres que se pueda omitir, escribe `x: int | None = None`.
- **Los validadores tienen modos** (`before`, `after`, `wrap`, `plain`), que corresponden a nodos distintos del core schema (capítulo 4).
- **La serialización usa el tipo declarado**, no el tipo real del objeto: una subclase con campos extra se serializa como la clase base salvo que lo pidas (capítulo 5).

Un ejemplo de la primera diferencia, con las dos versiones en el mismo proceso:

```python
from pydantic import ValidationError

class NotaV1(v1.BaseModel):
    texto: str

class NotaV2(BaseModel):
    texto: str

print(repr(NotaV1(texto=3).texto))  # => '3'
try:
    NotaV2(texto=3)
except ValidationError as e:
    print(e.errors()[0]["type"])  # => string_type
```

`pydantic.v1` existe para migrar por módulos: puedes tener modelos v1 y v2 conviviendo mientras cambias el código, pero no mezclarlos entre sí (un modelo v2 no puede tener un campo de tipo modelo v1).

## Lo que se sabe de la v3

La v2 sigue sacando versiones menores: la 2.14 (octubre de 2026) admite de Python 3.10 a 3.15, y la 2.14.4 es de noviembre. El 30 de octubre de 2026 el equipo publicó en pydantic.dev un artículo sobre los siguientes pasos. En resumen:

- La v3 **está en desarrollo, sin fecha**.
- **No será una revolución** como el salto de la v1 a la v2.
- Se **elimina `pydantic.v1`**. Si todavía dependes de él, ese es el trabajo pendiente.
- La v2 **seguirá recibiendo correcciones**.

Lo que la 2.x ya marca como obsoleto es buena pista de lo que cambiará: los métodos con nombres de la v1, `class Config`, acceder a `model_fields` desde una instancia (obsoleto desde la 2.11), `populate_by_name` (desaconsejado en la documentación en favor de `validate_by_name`, capítulo 6, aunque en la 2.14 todavía no emite aviso)… Las que sí avisan lo hacen con subclases de `PydanticDeprecationWarning`; si las conviertes en errores en tus tests, sabrás qué te tocará cambiar:

```toml
[tool.pytest.ini_options]
filterwarnings = ["error::pydantic.warnings.PydanticDeprecationWarning"]
```

## Cómo leer el código de Pydantic

En los próximos capítulos vas a abrir el código instalado. En `site-packages/`:

- `pydantic/main.py`: `BaseModel`. Casi todos sus métodos son unas pocas líneas que llaman al validador o al serializador.
- `pydantic/fields.py` (`Field`, `FieldInfo`) y `pydantic/type_adapter.py` (`TypeAdapter`).
- `pydantic/_internal/_model_construction.py` (`ModelMetaclass`), `_fields.py` (recogida de campos) y `_generate_schema.py` (`GenerateSchema`, unas 3.000 líneas: empieza por `generate_schema` y `match_type`). Son el tema del capítulo 2.
- `pydantic_core/core_schema.py`: el formato del esquema, con un `TypedDict` por tipo. Es la mejor documentación de lo que el núcleo sabe hacer.

El código de Rust no viene en el paquete instalado, solo el binario. Está en el repositorio de pydantic en GitHub, en `pydantic-core/src/`: `validators/` (un fichero por tipo: `int.rs`, `model.rs`, `union.rs`…), `serializers/`, `errors/` e `input/` (cómo se lee cada tipo de entrada). Los nombres coinciden con los tipos de esquema, así que se sigue sin saber mucho Rust.

Un truco: si no sabes qué genera Pydantic para un tipo, pregúntaselo con `TypeAdapter(tipo).core_schema` antes de buscar en el código.

```python
from pydantic import TypeAdapter

print(TypeAdapter(list[int]).core_schema)  # => {'type': 'list', 'items_schema': {'type': 'int'}}
print(TypeAdapter(int | None).core_schema)  # => {'type': 'nullable', 'schema': {'type': 'int'}}
```

## Resumen

- Pydantic v2 son dos paquetes atados con un `==` exacto: `pydantic` (Python) traduce tus clases y `pydantic-core` (Rust, con PyO3 y jiter dentro) valida y serializa.
- El recorrido es clase → `FieldInfo` → core schema (un `dict`, en `__pydantic_core_schema__`) → `SchemaValidator` y `SchemaSerializer`, que compilan el diccionario una vez en un árbol nativo.
- `BaseModel.__init__` solo llama a `__pydantic_validator__.validate_python(...)`; Rust escribe el `__dict__` de la instancia.
- Puedes usar pydantic-core directamente con `core_schema`: todo Pydantic es una capa que genera esos diccionarios.
- Construir es caro (Python, al importar); validar es barato (Rust), salvo cuando el árbol llama a tus funciones, que cruzan la frontera en cada valor.
- De la v1 a la v2 cambiaron los nombres (con advertencias) y comportamientos que no avisan: menos conversiones, `Optional` sin valor por defecto, serialización por tipo declarado.
- La v3 está en desarrollo, sin fecha y sin ruptura grande; eliminará `pydantic.v1` y lo que hoy está obsoleto.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero dice: "Pydantic v2 es rápido porque está escrito en Rust, así que da igual cuántos modelos definamos". ¿Qué parte de la frase es cierta y cuál no?</summary>

Es cierto que la **validación** se ejecuta en Rust: cada `model_validate` recorre un árbol de validadores nativos sin interpretar anotaciones, y por eso es rápida.

No es cierto que la **definición** de modelos sea gratis. Al ejecutarse la sentencia `class`, `ModelMetaclass` recoge los campos y `GenerateSchema` traduce cada tipo a core schema, y todo eso es Python. Después Rust compila el esquema, lo que también tiene su coste. Ese trabajo se hace al importar el módulo, así que cientos de modelos grandes se notan en el arranque de la aplicación, en cada worker y en cada ejecución de los tests. Por eso existen `defer_build` (capítulo 2) y las mejoras de la 2.11, y por eso no conviene crear `TypeAdapter` o modelos dentro de una función que se llama en cada petición (capítulo 8).
</details>

<details class="ej" markdown="1">
<summary>2. Usando solo <code>pydantic_core</code> (sin <code>BaseModel</code> ni <code>TypeAdapter</code>), construye un validador para una lista de precios que acepte enteros o decimales mayores o iguales que 0 y devuelva <code>float</code>. Comprueba que <code>["1.5", 2]</code> se valida y que <code>[-1]</code> falla con el tipo de error correcto.</summary>

`float_schema` admite las mismas restricciones numéricas que `int_schema`, y `list_schema` envuelve el esquema de cada elemento:

```python
precios = SchemaValidator(cs.list_schema(cs.float_schema(ge=0)))
print(precios.validate_python(["1.5", 2]))  # => [1.5, 2.0]
try:
    precios.validate_python([-1])
except ValidationError as e:
    print(e.errors()[0]["type"], e.errors()[0]["loc"])  # => greater_than_equal (0,)
```

Fíjate en dos cosas. La cadena `"1.5"` se acepta porque el validador está en modo laxo (capítulo 3). Y el error trae `loc=(0,)`: el índice del elemento que falló, calculado por el validador de listas al recorrerla. Es exactamente lo que verás en `loc` cuando la lista es un campo de un modelo, con el nombre del campo delante.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te propone este modelo para un endpoint de FastAPI que recibe pedidos: <code>class Pedido(BaseModel): notas: Optional[str]</code> con <code>class Config: orm_mode = True</code>, y en el endpoint usa <code>Pedido.from_orm(fila)</code> y <code>pedido.dict()</code>. Los tests de la API fallan con un 422 cuando el cliente no envía <code>notas</code>. Explica el fallo y moderniza el código.</summary>

El código está escrito para Pydantic v1. Hay tres problemas:

- **El 422.** En la v1, `Optional[str]` implicaba `= None`. En la v2 significa "obligatorio, pero puede ser `None`". Si el cliente omite `notas`, falta un campo obligatorio y la validación da `missing`. La corrección es `notas: str | None = None`.
- **`class Config` con `orm_mode`.** La v2 todavía acepta `class Config` (con una advertencia de obsolescencia), pero `orm_mode` ya no hace nada: solo emite un `UserWarning` diciendo que ahora se llama `from_attributes`. Con 2.14, `model_validate(fila)` falla con un error `model_type` porque no está activada la lectura de atributos. La configuración correcta es `model_config = ConfigDict(from_attributes=True)`.
- **`from_orm` y `.dict()`.** Son métodos obsoletos de la v1: `Pedido.model_validate(fila)` (con `from_attributes=True` en la configuración) y `pedido.model_dump()`.

```python
from pydantic import ConfigDict

class Pedido(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    notas: str | None = None

class Fila:
    notas = None

print(Pedido.model_validate(Fila()).model_dump())  # => {'notas': None}
print(Pedido.model_validate({}).model_dump())  # => {'notas': None}
```

Al revisar código generado por IA, `Optional[...]` sin valor por defecto, `class Config`, `orm_mode`, `.dict()` y `@validator` son señales claras de ejemplos de la v1. Lo que cuesta validar desde objetos de SQLAlchemy con `from_attributes` (cargas perezosas incluidas) lo verás en el capítulo 24.
</details>
