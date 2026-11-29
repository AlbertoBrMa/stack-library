# La validación por dentro

Ya sabes cómo se construye el validador (capítulo 2). Este capítulo trata de lo que hace cuando por fin recibe datos. Parece la parte sencilla ("comprueba los tipos"), pero es donde están las decisiones que más afectan a una API: qué conversiones se aceptan sin protestar, por qué el mismo modelo acepta una fecha en JSON y la rechaza en un diccionario, por qué un `Decimal` puede perder cifras sin dar ningún error, o qué ve exactamente el cliente cuando algo falla.

En el capítulo 10 de *FastAPI por dentro* viste la validación desde FastAPI: el envoltorio `ModelField`, el modo estricto en el cuerpo y el camino de un error hasta el 422. Aquí bajas un nivel: las tres puertas de entrada del validador y por qué se comportan distinto, la tabla de conversiones del modo laxo comprobada con la versión instalada, el JSON leído en Rust con jiter, la anatomía de `ValidationError`, `TypeAdapter` para validar cualquier tipo y la validación parcial de datos incompletos, pensada para las respuestas en *streaming* de los modelos de lenguaje.

## Tres puertas, un mismo árbol

Un `SchemaValidator` tiene tres métodos de validación, y `BaseModel` y `TypeAdapter` los exponen con nombres propios:

| `SchemaValidator` | `BaseModel` | Recibe |
|---|---|---|
| `validate_python` | `model_validate` (y `__init__`) | Objetos de Python: `dict`, `list`, `int`, `datetime`, instancias… |
| `validate_json` | `model_validate_json` | Texto JSON (`str`, `bytes` o `bytearray`) |
| `validate_strings` | `model_validate_strings` | Diccionarios y listas cuyas hojas son todas cadenas |

Las tres usan **el mismo árbol de validadores**. Lo que cambia es la *entrada*: en pydantic-core, cada validador no lee el valor directamente, sino a través de una interfaz común con una implementación para objetos de Python, otra para JSON y otra para cadenas (en la carpeta `src/input/` del núcleo). Cuando el validador de enteros pide "dame esto como entero", cada implementación responde según lo que tiene: un objeto `int` de Python, un número JSON o un texto. Por eso las reglas de conversión dependen de la puerta por la que entras, y por eso la tabla de la siguiente sección tiene una columna por modo.

```python
from datetime import date
from pydantic import BaseModel, ValidationError

class Filtro(BaseModel):
    pagina: int
    desde: date
    activos: bool

print(Filtro.model_validate({"pagina": "2", "desde": "2026-11-01", "activos": "true"}))  # => pagina=2 desde=datetime.date(2026, 11, 1) activos=True
print(Filtro.model_validate_json('{"pagina": 2, "desde": "2026-11-01", "activos": true}').pagina)  # => 2
print(Filtro.model_validate_strings({"pagina": "2", "desde": "2026-11-01", "activos": "true"}).activos)  # => True
```

En modo laxo, los tres dan lo mismo. La diferencia aparece al apretar.

## Modo laxo y modo estricto

Por defecto Pydantic valida en **modo laxo**: si el valor no es del tipo pedido pero se puede convertir sin perder información, lo convierte. En **modo estricto** solo acepta el tipo exacto (con una excepción importante que verás enseguida). Se activa de cuatro formas, de más general a más concreta:

- Para todo el modelo: `model_config = ConfigDict(strict=True)`.
- Para un campo: `Field(strict=True)`, `Annotated[int, Strict()]` o los alias `StrictInt`, `StrictStr`, `StrictBool`…
- Para una llamada: `model_validate(datos, strict=True)` (también en `validate_json` y `validate_strings`).

En mis pruebas con la 2.14, el campo manda sobre la configuración del modelo, y el argumento de la llamada manda sobre ambos, en los dos sentidos: `strict=False` en la llamada desactiva incluso un `Strict()` puesto en un campo.

```python
from typing import Annotated
from pydantic import ConfigDict, Field, Strict

def tipos_de_error(funcion):
    try:
        funcion()
        return "ok"
    except ValidationError as e:
        return [err["type"] for err in e.errors()]

class Estricto(BaseModel):
    model_config = ConfigDict(strict=True)
    n: int
    m: Annotated[int, Field(strict=False)]

class Mixto(BaseModel):
    k: Annotated[int, Strict()]

print(tipos_de_error(lambda: Estricto.model_validate({"n": "1", "m": "2"})))  # => ['int_type']
print(tipos_de_error(lambda: Estricto.model_validate({"n": "1", "m": "2"}, strict=False)))  # => ok
print(tipos_de_error(lambda: Mixto.model_validate({"k": "3"}, strict=False)))  # => ok
```

Fíjate en el tipo de error: en estricto, `int_type` ("no es un entero"); en laxo, si la cadena no se puede convertir, `int_parsing` ("no he podido leerlo como entero"). El sufijo te dice en qué fase falló: `_type` es "tipo inaceptable", `_parsing` es "tipo aceptable pero contenido ilegible".

### La tabla de conversiones

La documentación oficial tiene la tabla completa ("Conversion Table"). Estas son las conversiones que más importan en una API, comprobadas con la 2.14.4 (en estricto, todas las de la columna "laxo" que cambian el tipo fallan, salvo donde se indica):

| Tipo | Entrada (Python) | Laxo | Entrada (JSON) | Laxo | Estricto en JSON |
|---|---|---|---|---|---|
| `int` | `"3"`, `" 3 "`, `"1_000"` | 3, 3, 1000 | `"3"` | 3 | error |
| `int` | `3.0` / `3.5` | 3 / error `int_from_float` | `3.0` | 3 | error |
| `int` | `True` | 1 | `true` | 1 | error |
| `float` | `"3.5"`, `3` | 3.5, 3.0 | `NaN` | nan | nan |
| `str` | `3` | **error** `string_type` | `3` | **error** | error |
| `str` | `b"hola"` | `'hola'` | — | — | — |
| `bool` | `"yes"`, `"off"`, `1` | True, False, True | `"true"`, `1` | True, True | error |
| `bool` | `"si"`, `2` | error `bool_parsing` | — | — | — |
| `date` | `"2026-11-29"` | date | `"2026-11-29"` | date | **date** |
| `date` | `datetime` a las 00:00 / a las 10:00 | date / error | — | — | — |
| `UUID`, `Decimal` | cadena | UUID, Decimal | cadena | sí | **sí** |
| `list` | `tuple`, `set` | lista | — | — | — |
| `tuple`, `set` | `list` | tupla, conjunto | array | sí | sí |

Algunas filas merecen comentario:

- **`str` no acepta números, ni siquiera en modo laxo.** Es una de las diferencias con la v1 (capítulo 1). Si necesitas aceptar `"código": 123`, usa `ConfigDict(coerce_numbers_to_str=True)` o un validador `before` (capítulo 4).
- **`int` acepta cadenas con espacios y guiones bajos**, igual que `int()` de Python. Y `3.0` se acepta porque no se pierde nada; `3.5` no.
- **`bool` en laxo** acepta un conjunto fijo de cadenas (`"true"`, `"false"`, `"yes"`, `"no"`, `"on"`, `"off"`, `"1"`, `"0"`, `"t"`, `"f"`, `"y"`, `"n"`, sin distinguir mayúsculas) y los números 0 y 1. Ni `"si"`, ni `"1.0"`, ni `2`.
- **En JSON, estricto no es tan estricto.** JSON no tiene fechas, UUID ni decimales: solo pueden llegar como cadenas. Por eso el modo estricto, *validando JSON*, acepta una cadena ISO para `date`, `datetime`, `UUID` o `Decimal`. Validando un diccionario de Python, en cambio, exige el objeto `date`. Es el origen de la sorpresa con FastAPI que viste en el capítulo 10 de *FastAPI por dentro*: FastAPI decodifica el JSON con `json.loads` y luego valida un diccionario con `validate_python`, de modo que la fecha llega como `str` y el modo estricto la rechaza.

Lo compruebas con una sola línea por puerta:

```python
datos = {"pagina": 2, "desde": "2026-11-01", "activos": True}
print(tipos_de_error(lambda: Filtro.model_validate(datos, strict=True)))  # => ['date_type']
print(tipos_de_error(lambda: Filtro.model_validate_json('{"pagina": 2, "desde": "2026-11-01", "activos": true}', strict=True)))  # => ok
print(tipos_de_error(lambda: Filtro.model_validate_strings({"pagina": "2", "desde": "2026-11-01", "activos": "true"}, strict=True)))  # => ok
```

La tercera línea es la otra cara: `validate_strings` está pensado para datos que **siempre** son texto (parámetros de una URL, variables de entorno, un formulario), así que en estricto acepta `"2"` como entero y `"true"` como booleano. Lo que no acepta son cadenas mal formadas.

### La trampa de `Decimal` en JSON

Hay una fila que no sale en ninguna tabla y que deberías conocer si manejas dinero. Un `Decimal` que llega como **número** JSON pierde precisión:

```python
from decimal import Decimal
from pydantic import TypeAdapter

decimal = TypeAdapter(Decimal)
print(repr(decimal.validate_json("1.10")))  # => Decimal('1.1')
print(repr(decimal.validate_json("12345678901234567890.12")))  # => Decimal('12345678901234567000')
print(repr(decimal.validate_json('"12345678901234567890.12"')))  # => Decimal('12345678901234567890.12')
```

En mis pruebas con la 2.14.4, el número se lee primero como `float` de 64 bits y luego se convierte a `Decimal`: se pierden los ceros finales (que en importes pueden tener significado) y, en números con más de unas 16 cifras significativas, cifras de verdad, sin ningún error. Con una cadena JSON no hay pérdida. Y no es solo cosa de `validate_json`: `json.loads` también lee los números como `float`, así que el camino de FastAPI tiene el mismo problema. La regla práctica para APIs de dinero: **envía importes como cadenas** (`"precio": "19.90"`) o como enteros en céntimos, nunca como números con decimales.

## `validate_json` y jiter

`model_validate_json(texto)` y `model_validate(json.loads(texto))` dan casi siempre el mismo resultado, pero por dentro son muy distintos.

Con `json.loads`, el módulo estándar construye primero el objeto Python completo (diccionarios, listas, cadenas, números) y después Pydantic lo recorre otra vez para validar. Con `validate_json`, el texto lo lee **jiter**, el analizador de JSON en Rust de los autores de Pydantic (la 0.19 va dentro de pydantic-core 2.50.5). jiter analiza el JSON a una representación en Rust y el validador trabaja sobre ella; los objetos de Python se crean ya con su tipo final. Así se evitan objetos intermedios que se tiran nada más crearlos, y las cadenas cortas que se repiten mucho (las claves de un array de objetos) se reutilizan desde una caché (`cache_strings`, activada por defecto).

Además de ser más rápido (lo medirás en el capítulo 8), cambia el comportamiento en tres puntos:

- **Los errores de sintaxis son errores de validación.** Un JSON mal formado produce un `ValidationError` normal, con tipo `json_invalid` y la posición, no un `json.JSONDecodeError`. Tu código de manejo de errores trata un solo tipo de excepción.
- **El modo estricto conoce el origen**, como viste en la sección anterior.
- **Claves repetidas:** gana la última, igual que en `json.loads`.

```python
print(TypeAdapter(dict[str, int]).validate_json('{"a": 1, "a": 2}'))  # => {'a': 2}
try:
    Filtro.model_validate_json('{"pagina": 2,, }')
except ValidationError as e:
    err = e.errors()[0]
    print(err["type"], err["loc"])  # => json_invalid ()
    print(err["ctx"]["error"])  # => key must be a string at line 1 column 14
```

jiter también está disponible por separado: `pydantic_core.from_json(texto)` devuelve objetos de Python sin validar, como `json.loads`. Es útil cuando quieres su velocidad o su modo parcial (al final del capítulo) sin un esquema.

## `ValidationError` por dentro

Cuando la validación falla, Rust no se detiene en el primer error: sigue recorriendo el árbol, acumula cada error con su ruta y, al final, lanza **una** excepción con todos. Esa excepción es `pydantic_core.ValidationError` (`pydantic.ValidationError` es la misma clase), que hereda de `ValueError`:

```python
class Linea(BaseModel):
    producto: str
    cantidad: int = Field(gt=0)

class Pedido(BaseModel):
    cliente: str = Field(min_length=2)
    lineas: list[Linea]

try:
    Pedido.model_validate({"cliente": "A", "lineas": [{"producto": "x", "cantidad": 2}, {"cantidad": 0}]})
except ValidationError as e:
    error = e
print(error.error_count(), error.title, isinstance(error, ValueError))  # => 3 Pedido True
for err in error.errors(include_url=False, include_input=False):
    print(err)
```

```text
{'type': 'string_too_short', 'loc': ('cliente',), 'msg': 'String should have at least 2 characters', 'ctx': {'min_length': 2}}
{'type': 'missing', 'loc': ('lineas', 1, 'producto'), 'msg': 'Field required'}
{'type': 'greater_than', 'loc': ('lineas', 1, 'cantidad'), 'msg': 'Input should be greater than 0', 'ctx': {'gt': 0}}
```

Cada error es un diccionario (`ErrorDetails`) con estas claves:

- **`type`**: el identificador del error (`missing`, `int_parsing`, `greater_than`…). Es la parte **estable**: no cambia con el idioma ni con la redacción del mensaje. Si tu código o tu frontend toman decisiones según el error, usa `type`.
- **`loc`**: la ruta hasta el valor, como tupla de claves e índices. `('lineas', 1, 'cantidad')` es "la cantidad de la segunda línea". Si el campo tiene alias, `loc` usa el alias (`loc_by_alias`, activo por defecto), porque es el nombre que conoce quien envió los datos.
- **`msg`**: el texto para humanos, en inglés. Puede cambiar entre versiones: no lo compares en tests.
- **`input`**: el valor que falló. Para `missing`, el objeto padre entero.
- **`ctx`**: los parámetros del error (`{'gt': 0}`), con los que se construye `msg`. Te permiten traducir los mensajes: una plantilla por `type` y los valores de `ctx`.
- **`url`**: un enlace a la documentación de ese tipo de error (`https://errors.pydantic.dev/2.14/v/<type>`).

`errors()` acepta `include_url`, `include_context` e `include_input` para quitar claves; `e.json()` da lo mismo ya serializado (desde Rust); y `str(e)` es el texto con una línea por error que ves en los *tracebacks*. Cuidado con la opción de configuración `hide_input_in_errors=True`: en mis pruebas con la 2.14, quita el valor del texto de `str(e)` (lo que acaba en los logs), pero `e.errors()` **sigue incluyendo `input`**. FastAPI construye la respuesta 422 a partir de `errors()`, así que, si un campo contiene secretos, no basta con esa opción para que no se devuelvan al cliente; usa `include_input=False` en tu propio manejador de errores (capítulo 17 de *FastAPI por dentro*).

```python
class Credenciales(BaseModel):
    model_config = ConfigDict(hide_input_in_errors=True)
    clave: str = Field(min_length=12)

try:
    Credenciales(clave="secreto")
except ValidationError as e:
    print("secreto" in str(e), e.errors()[0]["input"])  # => False secreto
```

También puedes crear errores con el mismo formato. Un validador tuyo puede lanzar `PydanticCustomError(tipo, plantilla, contexto)` (capítulo 4), y `ValidationError.from_exception_data` construye la excepción completa, útil para devolver errores de reglas de negocio con la misma forma que los de validación:

```python
from pydantic_core import InitErrorDetails, PydanticCustomError

sin_plazas = PydanticCustomError("sin_plazas", "No quedan plazas para el {dia}", {"dia": "lunes"})
e = ValidationError.from_exception_data("Reserva", [InitErrorDetails(type=sin_plazas, loc=("dia",), input="lunes")])
print(e.errors()[0]["type"], e.errors()[0]["msg"])  # => sin_plazas No quedan plazas para el lunes
```

## `TypeAdapter`: validar cualquier tipo

`BaseModel` es la forma más común de tener un validador, pero no la única. `TypeAdapter(tipo)` ejecuta el mismo `GenerateSchema` del capítulo 2 sobre cualquier tipo (`list[Pedido]`, `dict[str, int]`, un `TypedDict`, una dataclass, una unión) y guarda el validador y el serializador:

```python
pedidos = TypeAdapter(list[Linea])
print(pedidos.validate_json('[{"producto": "lápiz", "cantidad": "3"}]'))  # => [Linea(producto='lápiz', cantidad=3)]
print(pedidos.dump_json([Linea(producto="goma", cantidad=1)]))  # => b'[{"producto":"goma","cantidad":1}]'
print(pedidos.json_schema()["type"], type(pedidos.validator).__name__)  # => array SchemaValidator
```

Tiene los tres métodos de validación (`validate_python`, `validate_json`, `validate_strings`), los dos de serialización (`dump_python`, `dump_json`) y `json_schema()`. Su uso típico es validar algo que no es un objeto con campos: el cuerpo que es una lista, la respuesta de otra API que es un diccionario, la configuración que llega como `dict[str, Regla]`. Es lo que usa FastAPI para cada parámetro, modelos del cuerpo y de la respuesta incluidos (capítulo 10 de *FastAPI por dentro*).

Lo importante es su coste. Un `TypeAdapter` es un validador recién compilado: construirlo es tan caro como construir un modelo de ese tamaño (capítulo 2). Créalo **una vez**, a nivel de módulo, y reutilízalo. Igual que un modelo, admite `ConfigDict(defer_build=True)` en su argumento `config` y, desde la 2.10, tiene `rebuild()` para completar referencias adelantadas.

## Validación parcial

Hay un caso en el que el JSON llega incompleto **a propósito**: las respuestas en *streaming*. Un modelo de lenguaje que devuelve una lista de pasos en JSON va emitiendo `[{"accion": "buscar", "detalle": "vuelos a Rom` y, unos milisegundos después, el resto. Si quieres mostrar al usuario lo que ya ha llegado, validado, no puedes esperar al final ni usar `validate_json`, que daría `json_invalid`.

Desde la 2.10, `TypeAdapter` (y `SchemaValidator`) aceptan `experimental_allow_partial`. Como indica el nombre, es experimental: la API puede cambiar.

```python
from typing import NotRequired, TypedDict

class Paso(TypedDict):
    accion: str
    detalle: NotRequired[str]

pasos = TypeAdapter(list[Paso])
trozo = '[{"accion": "buscar"}, {"accion": "reservar", "detalle": "vuelo a Rom'
print(pasos.validate_json(trozo, experimental_allow_partial=True))  # => [{'accion': 'buscar'}, {'accion': 'reservar'}]
print(pasos.validate_json(trozo, experimental_allow_partial="trailing-strings"))  # => [{'accion': 'buscar'}, {'accion': 'reservar', 'detalle': 'vuelo a Rom'}]
print(pasos.validate_json('[{"accion": "buscar"}, {"acc', experimental_allow_partial=True))  # => [{'accion': 'buscar'}]
```

Las reglas, según la documentación y mis pruebas:

- jiter lee el JSON en modo parcial: lo que se ha cortado a la mitad se descarta (o, con `"trailing-strings"`, la cadena final se conserva tal como va).
- El validador ignora los errores **del último elemento** de una lista, un diccionario o un `TypedDict` cuando ese elemento está incompleto: lo quita en lugar de fallar. En el tercer ejemplo, el segundo paso no tiene aún su `accion` obligatoria y simplemente no aparece. Un campo opcional cortado (`detalle`) desaparece del resultado.
- Los errores en elementos **anteriores** siguen fallando. Solo se perdona el final, que es lo único que puede estar a medias.
- Funciona en colecciones (`list`, `dict`, `TypedDict`…), también de modelos, pero no en `model_validate_json`, que no tiene el parámetro: valida una lista de modelos con un `TypeAdapter`.
- Un número cortado al final se toma tal cual: `[1, 2, 3` da `[1, 2, 3]`, aunque el `3` pudiera ser el principio de `30`. Si eso importa, ignora el último elemento hasta que llegue el siguiente separador.

El patrón de uso es acumular el texto que va llegando y revalidar el acumulado en cada trozo. Es trabajo repetido, pero jiter y el validador son lo bastante rápidos como para que, en respuestas de unos pocos kilobytes, no se note.

## Resumen

- `validate_python`, `validate_json` y `validate_strings` usan el mismo árbol de validadores con tres formas de leer la entrada; por eso las conversiones dependen del modo.
- El modo laxo convierte lo que no pierde información (`"3"` a `3`, `3.0` a `3`), pero `str` no acepta números. El estricto exige el tipo exacto; la llamada manda sobre el campo y el campo sobre el modelo.
- En JSON, el modo estricto acepta cadenas para fechas, UUID y `Decimal`; validando diccionarios, no. FastAPI valida diccionarios.
- Un `Decimal` que llega como número JSON pasa por `float` y puede perder cifras sin error: envía el dinero como cadena o en céntimos.
- `validate_json` lee con jiter (Rust) sin objetos intermedios, y los errores de sintaxis son `json_invalid` dentro de `ValidationError`.
- `ValidationError` acumula todos los errores; `type` y `loc` son la parte estable, `msg` es para humanos y `ctx` sirve para traducir. `hide_input_in_errors` no quita `input` de `errors()`.
- `TypeAdapter` valida y serializa cualquier tipo; se construye una vez.
- `experimental_allow_partial` valida JSON cortado ignorando el último elemento incompleto; pensado para *streaming*.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué <code>Filtro.model_validate({"pagina": 2, "desde": "2026-11-01", "activos": True}, strict=True)</code> falla y el mismo contenido pasado a <code>model_validate_json</code> con <code>strict=True</code> funciona? ¿Es una incoherencia?</summary>

No es una incoherencia: el modo estricto significa "no conviertas entre tipos que la fuente podía representar bien". Validando objetos de Python, quien llama podía haber pasado un `date` de verdad; si pasa una cadena, es un tipo distinto y el estricto lo rechaza (`date_type`). En JSON no existe el tipo fecha: la única forma de enviar una fecha es una cadena, así que aceptar una cadena ISO no es una conversión laxa, es la representación natural.

Técnicamente, es el mismo árbol de validadores con distinta implementación de la entrada: la de JSON sabe que una cadena es la forma legítima de una fecha; la de Python, no. La consecuencia práctica es la de FastAPI: como valida el diccionario ya decodificado, el modo estricto en un modelo de cuerpo rechaza fechas, UUID y decimales. Aplica `Strict()` solo a los campos que lo necesitan.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una función <code>errores_por_campo(e)</code> que convierta un <code>ValidationError</code> en un diccionario <code>{"lineas.1.cantidad": "greater_than", ...}</code>, con las rutas unidas por puntos. Pruébala con el error del pedido de este capítulo.</summary>

`loc` es una tupla de cadenas e índices; basta con convertir cada parte a texto y unirlas. Usar `type` y no `msg` hace que el resultado no cambie si Pydantic cambia la redacción:

```python
def errores_por_campo(e: ValidationError) -> dict[str, str]:
    return {".".join(str(parte) for parte in err["loc"]): err["type"] for err in e.errors()}

print(errores_por_campo(error))  # => {'cliente': 'string_too_short', 'lineas.1.producto': 'missing', 'lineas.1.cantidad': 'greater_than'}
```

Es el formato que suelen pedir los formularios del frontend para pintar cada error junto a su campo. Si varios errores caen en la misma ruta (por ejemplo, en una unión), con un diccionario te quedas con el último; para conservarlos todos, usa `dict[str, list[str]]`. Y si el JSON era inválido, `loc` es `()` y la clave sale vacía: trátalo como un error general.
</details>

<details class="ej" markdown="1">
<summary>3. Tu API de pagos recibe <code>{"importe": 1234567890123456789.99}</code> en un modelo con <code>importe: Decimal</code>, y en la base de datos aparece un importe distinto del enviado. No hay ningún error en los logs. Explica qué ha pasado y cómo lo evitas en la frontera.</summary>

El importe llega como **número** JSON. Tanto `json.loads` (lo que usa FastAPI) como jiter (lo que usa `validate_json`) leen los números con decimales como `float` de 64 bits, que tiene unas 15–17 cifras significativas. El valor ya se ha redondeado antes de que el validador de `Decimal` lo vea, y convertir ese `float` a `Decimal` es una conversión válida: no hay nada que denunciar.

```python
class Pago(BaseModel):
    importe: Decimal

print(Pago.model_validate_json('{"importe": 1234567890123456789.99}').importe)  # => 1234567890123456800
print(Pago.model_validate_json('{"importe": "1234567890123456789.99"}').importe)  # => 1234567890123456789.99
```

Las soluciones van en la frontera, en el contrato de la API:

- Exige los importes **como cadenas**. Ojo: `Strict()` no sirve, porque en JSON estricto `Decimal` sigue aceptando números (en mis pruebas, `{"importe": 1.10}` pasa y da `Decimal('1.1')`). Hace falta un validador `before` (capítulo 4) que rechace lo que no sea `str`; funciona igual con `validate_json` que con el diccionario que pasa FastAPI:

```python
from pydantic import BeforeValidator

def solo_texto(valor):
    if not isinstance(valor, str):
        raise ValueError("el importe debe enviarse como cadena")
    return valor

class PagoSeguro(BaseModel):
    importe: Annotated[Decimal, BeforeValidator(solo_texto)]

print(PagoSeguro.model_validate_json('{"importe": "19.90"}').importe)  # => 19.90
print(tipos_de_error(lambda: PagoSeguro.model_validate_json('{"importe": 19.90}')))  # => ['value_error']
```

- O usa **enteros en céntimos**: los enteros JSON se leen sin pérdida, incluso enormes.
- Añade límites con `Field(max_digits=..., decimal_places=...)`: no evitan el redondeo previo, pero rechazan valores fuera de rango.

Y documenta el formato en el esquema OpenAPI, para que los clientes no tengan que descubrirlo.
</details>
