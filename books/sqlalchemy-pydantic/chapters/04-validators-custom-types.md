# Validadores y tipos propios

Los tipos estándar cubren la mayoría de los campos, pero toda aplicación real tiene reglas que no caben en `int` o `str`: un NIF con letra de control, un importe con moneda, un intervalo de fechas en el que `desde` no puede ser posterior a `hasta`. Pydantic te deja meter tu propio código en la validación de dos maneras: con **validadores** (funciones que se enganchan antes, después o alrededor de la validación de un tipo) y con **tipos propios** que le explican a Pydantic cómo validarse, serializarse y describirse en JSON Schema.

Por dentro, las dos cosas son lo mismo: nodos del *core schema* (capítulo 1) que pydantic-core ejecuta desde Rust llamando a tu función. Entenderlo explica el orden en que corren los validadores, por qué un `PlainValidator` deja pasar cualquier cosa y qué excepciones tumban la petición. Al final verás cómo elige Pydantic el miembro de una unión, por qué `date | str` no se comporta igual que `str | date` con JSON y cuánto ganas con una unión discriminada.

## Un validador es un nodo del esquema

En el capítulo 10 de *FastAPI por dentro* usaste `AfterValidator` dentro de `Annotated`. Veamos qué hace con el esquema. Pon tres validadores que anotan cuándo se ejecutan:

```python
from typing import Annotated

from pydantic import (AfterValidator, BaseModel, BeforeValidator, PlainValidator,
                      TypeAdapter, ValidationError, WrapValidator)

traza = []

def antes(v):
    traza.append(("before", v))
    return v

def despues(v):
    traza.append(("after", v))
    return v

def envuelve(v, handler):
    traza.append(("wrap entra", v))
    resultado = handler(v)
    traza.append(("wrap sale", resultado))
    return resultado

Entero = Annotated[int, BeforeValidator(antes), AfterValidator(despues), WrapValidator(envuelve)]
ta = TypeAdapter(Entero)
print(ta.validate_python("5"))  # => 5
print(traza)  # => [('wrap entra', '5'), ('before', '5'), ('after', 5), ('wrap sale', 5)]
```

El *before* ve el texto `"5"`; el *after*, el entero ya convertido. Y el *wrap* lo rodea todo. La razón está en el esquema que se ha generado:

```python
def anidado(esquema):
    tipos = []
    while esquema:
        tipos.append(esquema["type"])
        esquema = esquema.get("schema")
    return tipos

print(anidado(ta.core_schema))  # => ['function-wrap', 'function-after', 'function-before', 'int']
```

Cada validador es una **capa** que envuelve a la anterior. Pydantic recorre los metadatos de `Annotated` de izquierda a derecha y, para cada uno, llama a su método `__get_pydantic_core_schema__`. El de `AfterValidator`, en `pydantic/functional_validators.py`, es casi literalmente esto:

```py
def __get_pydantic_core_schema__(self, source_type, handler):
    schema = handler(source_type)          # el esquema de lo que hay "dentro"
    info_arg = _inspect_validator(self.func, mode='after', type='field')
    if info_arg:
        return core_schema.with_info_after_validator_function(self.func, schema=schema)
    return core_schema.no_info_after_validator_function(self.func, schema=schema)
```

`handler(source_type)` devuelve el esquema construido hasta ese momento (el `int` con los metadatos anteriores ya aplicados), y el validador lo envuelve en un nodo nuevo. Por eso **el último metadato queda por fuera**. De ahí sale la regla de orden, que a menudo sorprende:

- Los *after* se ejecutan en el orden en que los escribes (el más interno primero).
- Los *before* se ejecutan **al revés**: el último que escribes es el más externo y recibe el dato antes que nadie. Con `BeforeValidator(b1), BeforeValidator(b2)`, corre primero `b2` (lo comprobarás en el ejercicio 1).

`_inspect_validator` mira la firma de tu función: si acepta un segundo argumento, recibe un `ValidationInfo`. Se decide **una vez**, al construir el esquema; al validar, pydantic-core solo recorre el árbol.

## Los cuatro modos: before, after, plain y wrap

Cada modo responde a una pregunta distinta:

- **after**: «el dato ya es del tipo correcto; ¿cumple mi regla?». Es el más seguro, porque recibes un `int` de verdad. Úsalo por defecto.
- **before**: «el dato llega en un formato raro; ¿lo normalizo antes?». Recibe la entrada **cruda**, que puede ser cualquier cosa (un `str`, un `dict`, `None`), así que tienes que comprobar el tipo tú.
- **plain**: «yo me encargo de todo». **Sustituye** la validación del tipo, no la complementa.
- **wrap**: «quiero decidir si se valida y qué pasa si falla». Recibe un `handler` que ejecuta la validación interna.

El modo *plain* es el que más bugs produce en código generado por IA, porque parece un *before*:

```python
SinComprobar = Annotated[int, PlainValidator(lambda v: v)]
print(repr(TypeAdapter(SinComprobar).validate_python("no soy un número")))  # => 'no soy un número'
```

El esquema ya no tiene el nodo `int`: el validador lo reemplaza. Lo que devuelvas es el valor final, sin más comprobaciones. Sí puedes poner validadores después: un `AfterValidator` detrás de un `PlainValidator` envuelve al *plain* y recibe lo que este devolvió.

El *wrap* sirve para tolerar errores o cronometrar. Este tipo convierte en `0` lo que no se puede leer:

```python
from pydantic import ValidatorFunctionWrapHandler

def o_cero(v, handler: ValidatorFunctionWrapHandler):
    try:
        return handler(v)
    except ValidationError:
        return 0

Tolerante = Annotated[int, WrapValidator(o_cero)]
print(TypeAdapter(list[Tolerante]).validate_python(["1", "x", 3]))  # => [1, 0, 3]
```

`handler(v)` ejecuta la validación del `int` de dentro, y su `ValidationError` llega a tu función. Ojo: estás tragándote errores en silencio; en una API casi siempre es mejor que el cliente reciba el 422.

## Validadores de campo en un modelo

En un modelo, la forma habitual es el decorador `@field_validator`. Por dentro termina igual: `ModelMetaclass` (capítulo 2) recoge los métodos decorados en `__pydantic_decorators__`, un objeto `DecoratorInfos` de `pydantic._internal._decorators`, y `GenerateSchema` los aplica a cada campo como capas `function-*`, igual que los de `Annotated`.

```python
from pydantic import ConfigDict, Field, ValidationInfo, field_validator, model_validator

class Reserva(BaseModel):
    model_config = ConfigDict(validate_assignment=True)

    sala: str
    desde: int
    hasta: int

    @field_validator("sala", mode="before")
    @classmethod
    def limpia(cls, v):
        return v.strip().lower() if isinstance(v, str) else v

    @field_validator("hasta")
    @classmethod
    def despues_de_desde(cls, v: int, info: ValidationInfo) -> int:
        if "desde" in info.data and v <= info.data["desde"]:
            raise ValueError("hasta debe ser mayor que desde")
        return v

print(Reserva(sala="  Azul ", desde=9, hasta=11))  # => sala='azul' desde=9 hasta=11
print(list(Reserva.__pydantic_decorators__.field_validators))  # => ['limpia', 'despues_de_desde']
```

Tres detalles que conviene saber:

1. **`info.data` solo contiene los campos anteriores que ya han validado bien.** Los campos se validan en el orden en que están declarados. Si `desde` falla, no estará en `info.data`, y por eso el `if "desde" in info.data`: sin él, tendrías un `KeyError` que no es un error de validación.
2. **Un nombre mal escrito falla al definir la clase**, con el código `decorator-missing-field`. Puedes desactivarlo con `check_fields=False`, útil en clases base cuyos campos están en las hijas.
3. **Los valores por defecto no se validan.** Ni el tipo ni tus validadores se aplican al defecto, salvo con `Field(validate_default=True)` o `validate_default=True` en la configuración.

```python
class Defecto(BaseModel):
    n: int = "abc"
    m: Annotated[int, Field(validate_default=True)] = "3"

d = Defecto()
print(repr(d.n), repr(d.m))  # => 'abc' 3
```

Con `validate_assignment=True`, los validadores de campo también corren al asignar (`reserva.hasta = 8`), a través de `SchemaValidator.validate_assignment`. Para reglas entre campos suele ser más claro un validador de modelo; usa `info.data` cuando el error deba salir en la `loc` de un campo concreto.

## Validadores de modelo

`@model_validator` trabaja con el modelo entero:

- `mode="before"` recibe los datos crudos: un `dict`, un objeto (con `from_attributes`) o lo que te pasen. Es un `classmethod`.
- `mode="after"` recibe la instancia ya construida y **debe devolverla**. Desde la 2.12 es un **método de instancia** (`self`). Escribirlo como `classmethod` emite `PydanticDeprecatedSince212` y dejará de funcionar en v3.
- `mode="wrap"` recibe los datos crudos y un `handler`.

El orden completo de un modelo con todo a la vez es este:

```python
traza = []

class Todo(BaseModel):
    x: int

    @field_validator("x", mode="before")
    @classmethod
    def campo_before(cls, v):
        traza.append("campo before")
        return v

    @field_validator("x")
    @classmethod
    def campo_after(cls, v):
        traza.append("campo after")
        return v

    @model_validator(mode="before")
    @classmethod
    def modelo_before(cls, data):
        traza.append("modelo before")
        return data

    @model_validator(mode="after")
    def modelo_after(self):
        traza.append("modelo after")
        return self

    @model_validator(mode="wrap")
    @classmethod
    def modelo_wrap(cls, data, handler):
        traza.append("wrap entra")
        resultado = handler(data)
        traza.append("wrap sale")
        return resultado

Todo(x="1")
print(traza)  # => ['wrap entra', 'modelo before', 'campo before', 'campo after', 'modelo after', 'wrap sale']
```

Los validadores de modelo son capas alrededor del nodo `model` del esquema, con la misma regla de antes: los declarados después quedan por fuera. Por eso el *wrap*, declarado el último, envuelve al *before*.

Si en un *after* se te olvida el `return self`, Pydantic avisa con un `UserWarning` («A custom validator is returning a value other than `self`») y descarta lo que hayas devuelto: la instancia sigue siendo la original. No es un error, así que en los tests pasa desapercibido. Activa los avisos como errores en pytest (`-W error`) y lo verás.

## Qué excepción lanzar

Desde tu validador puedes señalar un error de tres maneras, y pydantic-core las convierte en errores de validación con un `type` distinto:

```python
from pydantic_core import PydanticCustomError

def falla_value(v):
    raise ValueError("no vale")

def falla_assert(v):
    assert v > 5, "demasiado pequeño"
    return v

def falla_custom(v):
    raise PydanticCustomError("nif_invalido", "El NIF {nif} no es válido", {"nif": v})

for f in (falla_value, falla_assert, falla_custom):
    try:
        TypeAdapter(Annotated[str | int, AfterValidator(f)]).validate_python(1)
    except ValidationError as e:
        err = e.errors()[0]
        print(err["type"], "|", err["msg"])
```

```text
value_error | Value error, no vale
assertion_error | Assertion failed, demasiado pequeño
nif_invalido | El NIF 1 no es válido
```

- `ValueError` da `value_error`, con el prefijo «Value error, » en el mensaje.
- `assert` da `assertion_error`, pero **no lo uses en producción**: con `python -O` los `assert` desaparecen del bytecode (capítulo 19 de *Python por dentro*) y tu validación con ellos.
- `PydanticCustomError` te deja elegir el `type`, que es lo que un cliente o un traductor de mensajes debería usar como clave (capítulo 10 de *FastAPI por dentro*). El mensaje es una plantilla que se rellena con el `ctx`.

**Cualquier otra excepción se escapa** sin convertir: un `TypeError`, un `KeyError` o un error de la base de datos atraviesan la validación tal cual y en FastAPI acaban en un 500. Y recuerda que los validadores corren en el hilo del bucle de eventos (capítulo 10 de *FastAPI por dentro*): nada de consultas a la base de datos dentro de ellos.

## Tipos propios: `__get_pydantic_core_schema__`

Cuando una regla se repite en muchos modelos, lo natural es convertirla en un tipo. Un `Annotated[str, AfterValidator(...)]` con nombre ya es un tipo reutilizable y suele bastar. Pero si quieres una **clase propia**, con sus métodos, Pydantic necesita saber cómo construir su esquema. El protocolo es un `classmethod` llamado `__get_pydantic_core_schema__(cls, source, handler)` que devuelve un *core schema*. Lo construyes con las funciones de `pydantic_core.core_schema`, la API pública para escribir esquemas a mano.

El caso más sencillo es una subclase de `str` que reutiliza la validación de `str` y añade una regla:

```python
import re

from pydantic_core import core_schema

class Slug(str):
    @classmethod
    def __get_pydantic_core_schema__(cls, source, handler):
        return core_schema.no_info_after_validator_function(cls._validar, handler(str))

    @classmethod
    def _validar(cls, v: str) -> "Slug":
        if not re.fullmatch(r"[a-z0-9-]+", v):
            raise ValueError("slug no válido")
        return cls(v)

ta_slug = TypeAdapter(Slug)
valor = ta_slug.validate_python("hola-mundo")
print(type(valor).__name__, valor)  # => Slug hola-mundo
print(ta_slug.json_schema())  # => {'type': 'string'}
```

`handler(str)` le pide a Pydantic el esquema normal de `str`: no tienes que reescribir cómo se valida un texto ni en modo estricto ni en JSON. Tu esquema es «un `str`, y después mi función». Y como el nodo interno es un `str`, el JSON Schema sale solo.

Un tipo más completo necesita controlar también la serialización y aceptar entradas distintas en Python y en JSON. Este `Dinero` guarda céntimos enteros (nada de `float` para importes) y se escribe como `"12.50 EUR"`:

```python
from decimal import Decimal

class Dinero:
    __slots__ = ("centimos", "moneda")

    def __init__(self, centimos: int, moneda: str = "EUR"):
        self.centimos, self.moneda = centimos, moneda

    def __repr__(self):
        return f"Dinero({self.centimos}, {self.moneda!r})"

    def __str__(self):
        return f"{self.centimos // 100}.{self.centimos % 100:02d} {self.moneda}"

    @classmethod
    def desde_texto(cls, texto: str) -> "Dinero":
        cantidad, _, moneda = texto.partition(" ")
        if not re.fullmatch(r"\d+(\.\d{1,2})?", cantidad) or not re.fullmatch(r"[A-Z]{3}", moneda):
            raise PydanticCustomError("dinero", "Formato esperado: '12.50 EUR'")
        return cls(int(Decimal(cantidad) * 100), moneda)

    @classmethod
    def __get_pydantic_core_schema__(cls, source, handler):
        desde_str = core_schema.no_info_after_validator_function(cls.desde_texto, core_schema.str_schema())
        return core_schema.json_or_python_schema(
            json_schema=desde_str,
            python_schema=core_schema.union_schema(
                [core_schema.is_instance_schema(cls), desde_str],
                custom_error_type="dinero",
                custom_error_message="Se esperaba Dinero o un texto como '12.50 EUR'",
            ),
            serialization=core_schema.to_string_ser_schema(),
        )

    @classmethod
    def __get_pydantic_json_schema__(cls, cs, handler):
        esquema = handler(cs)
        esquema.update(pattern=r"^\d+(\.\d{1,2})? [A-Z]{3}$", examples=["12.50 EUR"])
        return esquema
```

Las piezas:

- **`json_or_python_schema`** separa los dos caminos (capítulo 3): desde JSON solo aceptamos texto; desde Python, también una instancia ya construida.
- **`is_instance_schema(cls)`** acepta instancias tal cual, sin copiarlas.
- **`custom_error_type`** en la unión sustituye los errores de cada rama por uno solo. Sin él, un dato malo devolvería dos errores (uno por miembro) y el que se ve primero sería «Input should be an instance of Dinero», que despista.
- **`serialization`** le dice al serializador (capítulo 5) que use `str(valor)`.
- **`__get_pydantic_json_schema__`** retoca el JSON Schema; lo ves en la sección siguiente.

```python
class Linea(BaseModel):
    concepto: str
    precio: Dinero

linea = Linea(concepto="pan", precio="1.5 EUR")
print(linea.precio, repr(Linea(concepto="sal", precio=Dinero(80)).precio))  # => 1.50 EUR Dinero(80, 'EUR')
print(linea.model_dump_json())  # => {"concepto":"pan","precio":"1.50 EUR"}
try:
    Linea(concepto="pan", precio=1.5)
except ValidationError as e:
    print([(err["type"], err["msg"]) for err in e.errors()])  # => [('dinero', "Se esperaba Dinero o un texto como '12.50 EUR'")]
```

Fíjate en que `model_dump()` en modo Python devolvería el objeto `Dinero` intacto: `to_string_ser_schema` solo actúa en modo JSON por defecto (`when_used="json-unless-none"`). Lo verás a fondo en el capítulo 5.

## Describirse en JSON Schema: `__get_pydantic_json_schema__`

El JSON Schema no sale del tipo, sino del **core schema**: Pydantic recorre el árbol y traduce cada nodo. Un nodo `str` da `{"type": "string"}`; un `function-after` es transparente y deja pasar el de dentro. Pero una función *plain* no tiene nada dentro que traducir. Si construyes el esquema de un tipo propio con `no_info_plain_validator_function`, `json_schema()` lanza `PydanticInvalidForJsonSchema`, y FastAPI no podrá generar `/openapi.json`.

El segundo gancho, `__get_pydantic_json_schema__(cls, core_schema, handler)`, te deja retocar o sustituir lo que se genera. En `Dinero`, `handler(cs)` produce el JSON Schema por defecto y le añadimos un patrón y un ejemplo:

```python
print(Linea.model_json_schema()["properties"]["precio"])
```

```text
{'examples': ['12.50 EUR'], 'pattern': '^\\d+(\\.\\d{1,2})? [A-Z]{3}$', 'title': 'Precio', 'type': 'string'}
```

El `json_or_python_schema` produce el JSON Schema de la rama JSON, el texto: OpenAPI documenta lo que de verdad viaja por la red.

Los `PlainValidator` de `Annotated` tienen otra salida: el parámetro `json_schema_input_type` (por defecto `Any`), que indica qué tipo describir. Si no lo pasas, el esquema es `{}`: «cualquier cosa». Un cliente generado no sabrá qué enviar.

```python
print(TypeAdapter(Annotated[int, PlainValidator(int)]).json_schema())  # => {}
print(TypeAdapter(Annotated[int, PlainValidator(int, json_schema_input_type=str | int)]).json_schema())  # => {'anyOf': [{'type': 'string'}, {'type': 'integer'}]}
```

## Tipos de terceros que no puedes tocar

¿Y si el tipo es de una librería y no puedes añadirle métodos? Si Pydantic no lo conoce, falla al crear el esquema con el código `schema-for-unknown-type`. Tienes tres salidas, de más a menos recomendable:

1. **Metadatos en `Annotated`**: `PlainValidator` para construirlo, `PlainSerializer` para escribirlo y `WithJsonSchema` para documentarlo, reutilizables con un alias de tipo.
2. **`GetPydanticSchema`**: una función con la firma de `__get_pydantic_core_schema__`, metida en `Annotated`.
3. **`arbitrary_types_allowed=True`**: acepta solo instancias (`isinstance`), sin conversión ni JSON Schema. Vale para objetos internos que nunca salen por una API, como un cliente HTTP.

```python
from pydantic import PlainSerializer, WithJsonSchema

class Coordenada:  # imagina que viene de una librería
    def __init__(self, texto):
        self.lat, self.lon = (float(x) for x in texto.split(","))

CoordenadaPy = Annotated[
    Coordenada,
    PlainValidator(lambda v: v if isinstance(v, Coordenada) else Coordenada(v)),
    PlainSerializer(lambda c: f"{c.lat},{c.lon}", return_type=str),
    WithJsonSchema({"type": "string", "examples": ["40.4,-3.7"]}),
]
ta_coord = TypeAdapter(CoordenadaPy)
c = ta_coord.validate_python("40.4,-3.7")
print(c.lon, ta_coord.dump_json(c))  # => -3.7 b'"40.4,-3.7"'
```

`Coordenada("hola")` lanza `ValueError` (al convertir con `float`) y acaba en un `value_error` limpio. Si la librería lanzara otra excepción, tendrías que convertirla tú.

## Uniones: el modo *smart*

`int | str` parece obvio hasta que te preguntas qué pasa con `"1"`. ¿Lo convierte a `1` o lo deja como texto? En Pydantic v1, la respuesta era «el primer miembro que valide», y `"1"` acababa como entero. v2 usa por defecto el modo **smart**, implementado en Rust en el validador de uniones de pydantic-core. Su algoritmo, según la documentación de la 2.x:

1. Prueba cada miembro, de izquierda a derecha, primero en **modo estricto** (capítulo 3). Si alguno coincide de forma **exacta** (el dato ya es de ese tipo), gana en el acto.
2. Si no, entre los que validan en estricto, se queda con el «mejor». Para modelos, dataclasses y TypedDict, gana el que tenga **más campos asignados** (`model_fields_set`). Si hay empate, gana el primero.
3. Si nada valida en estricto, repite en **modo laxo**, con el mismo criterio.

```python
print(repr(TypeAdapter(int | str).validate_python("1")))  # => '1'
print(repr(TypeAdapter(float | int).validate_python(1)))  # => 1
print(repr(TypeAdapter(int | bool).validate_python(True)))  # => True
```

En los tres casos, el dato ya es exactamente de uno de los tipos, y ese gana aunque esté a la derecha.

El criterio de los campos asignados importa con modelos parecidos:

```python
class Basico(BaseModel):
    x: int

class Extendido(BaseModel):
    x: int
    y: int = 0

print(repr(TypeAdapter(Basico | Extendido).validate_python({"x": 1, "y": 2})))  # => Extendido(x=1, y=2)
print(repr(TypeAdapter(Basico | Extendido).validate_python({"x": 1})))  # => Basico(x=1)
```

Con `{"x": 1, "y": 2}`, los dos validan (`Basico` ignora la `y` sobrante), pero `Extendido` asigna dos campos y gana. Con `{"x": 1}` hay empate a un campo, y gana el primero.

Ahora la trampa. En Python, `date | str` con el texto `"2026-11-29"` devuelve el texto, porque es un `str` exacto. Pero **en JSON** no hay `str` de Python, solo cadenas JSON. Para pydantic-core, tanto `date` como `str` validan una cadena JSON en modo estricto (las fechas en JSON siempre son texto), ninguno es «exacto», y decide el orden:

```python
from datetime import date

hoy = '"2026-11-29"'
print(repr(TypeAdapter(date | str).validate_python("2026-11-29")))  # => '2026-11-29'
print(repr(TypeAdapter(date | str).validate_json(hoy)))  # => datetime.date(2026, 11, 29)
print(repr(TypeAdapter(str | date).validate_json(hoy)))  # => '2026-11-29'
```

El mismo modelo da tipos distintos según entre por `model_validate_json` o por `model_validate`. Ojo con FastAPI: aunque el cuerpo llegue como JSON, lo decodifica con `json.loads` y valida el diccionario con `validate_python` (capítulo 10 de *FastAPI por dentro*), así que un endpoint se comporta como `model_validate` y un consumidor que lea los mismos mensajes con `model_validate_json` obtiene otro tipo. Si una unión mezcla tipos que comparten representación en JSON (fechas, UUID, `Decimal` y texto), no dejes la decisión al algoritmo: usa un discriminador o separa los campos.

El otro modo, `left_to_right`, es el de v1: el primero que valide (en laxo) gana. Se activa por campo con `Field(union_mode="left_to_right")`. Úsalo cuando el orden expresa una preferencia de verdad.

```python
from pydantic import Field

PrimeroGana = Annotated[Basico | Extendido, Field(union_mode="left_to_right")]
print(repr(TypeAdapter(PrimeroGana).validate_python({"x": 1, "y": 2})))  # => Basico(x=1)
```

## Uniones discriminadas y su rendimiento

El capítulo 10 de *FastAPI por dentro* mostró la ventaja en los errores: con `Field(discriminator="tipo")`, pydantic-core genera un nodo `tagged-union` que lee el campo, busca el validador en un diccionario y valida **solo** ese miembro. El modo smart, en cambio, tiene que probar los miembros uno a uno y, si fallan, puede repetirlos en modo laxo. La diferencia se mide:

```python
import timeit
from typing import Literal

def miembro(nombre):
    return type(nombre, (BaseModel,), {"__annotations__": {"tipo": Literal[nombre], "valor": int}})

miembros = [miembro(f"evento_{i}") for i in range(8)]
Union8 = miembros[0] | miembros[1] | miembros[2] | miembros[3] | miembros[4] | miembros[5] | miembros[6] | miembros[7]
ta_smart = TypeAdapter(Union8)
ta_disc = TypeAdapter(Annotated[Union8, Field(discriminator="tipo")])
dato = {"tipo": "evento_7", "valor": "1"}

t_smart = min(timeit.repeat(lambda: ta_smart.validate_python(dato), number=5000, repeat=5))
t_disc = min(timeit.repeat(lambda: ta_disc.validate_python(dato), number=5000, repeat=5))
print(ta_disc.validate_python(dato).tipo)  # => evento_7
print(t_disc * 2 < t_smart)  # => True
```

Con ocho miembros y el dato en el último, en mis pruebas la versión discriminada es unas cuatro veces más rápida (el `valor` en texto obliga además al modo smart a una pasada en laxo). El coste de la smart crece con el número de miembros; el de la discriminada, no.

Cuando no hay un campo común que haga de etiqueta, un `Discriminator` con una **función** decide el miembro. Cada miembro lleva su `Tag`:

```python
from pydantic import Discriminator, Tag

class PagoTarjeta(BaseModel):
    numero: str

class PagoBizum(BaseModel):
    telefono: str

def tipo_de_pago(v):
    if isinstance(v, dict):
        return "tarjeta" if "numero" in v else "bizum" if "telefono" in v else None
    return "tarjeta" if isinstance(v, PagoTarjeta) else "bizum" if isinstance(v, PagoBizum) else None

Pago = Annotated[
    Annotated[PagoTarjeta, Tag("tarjeta")] | Annotated[PagoBizum, Tag("bizum")],
    Discriminator(tipo_de_pago),
]
ta_pago = TypeAdapter(Pago)
print(repr(ta_pago.validate_python({"telefono": "600000000"})))  # => PagoBizum(telefono='600000000')
try:
    ta_pago.validate_python({"iban": "ES00"})
except ValidationError as e:
    print(e.errors()[0]["type"])  # => union_tag_not_found
```

La función debe manejar el `dict` que llega al validar y la instancia que llega al serializar (el serializador también usa el discriminador). Si devuelve `None`, el error es `union_tag_not_found`.

## Resumen

- Cada validador es una capa (`function-before`, `-after`, `-wrap`, `-plain`) alrededor del esquema del tipo. Los metadatos de `Annotated` se aplican de izquierda a derecha, y el último queda por fuera: los *after* corren en orden y los *before*, al revés.
- *after* recibe el valor ya convertido; *before*, la entrada cruda; *plain* **sustituye** la validación del tipo; *wrap* recibe un `handler` y puede capturar el error.
- `@field_validator` y `@model_validator` se recogen en `__pydantic_decorators__` y acaban como las mismas capas. `info.data` solo contiene los campos anteriores válidos. Los defectos no se validan salvo con `validate_default`. El *after* de modelo es un método de instancia desde la 2.12.
- `ValueError`, `AssertionError` y `PydanticCustomError` se convierten en errores de validación. Cualquier otra excepción se escapa (un 500 en FastAPI). No valides con `assert`: `-O` lo elimina.
- `__get_pydantic_core_schema__` construye el esquema de un tipo propio con `pydantic_core.core_schema`. `handler(tipo)` reutiliza el esquema de otro tipo. `json_or_python_schema` separa entradas y `serialization` controla la salida.
- El JSON Schema sale del core schema. Las funciones *plain* no lo tienen: complétalo con `__get_pydantic_json_schema__`, `json_schema_input_type` o `WithJsonSchema`.
- El modo smart de las uniones prefiere la coincidencia exacta, luego el estricto, luego el laxo, y entre modelos, el que asigna más campos. En JSON, tipos que comparten representación (`date | str`) dependen del orden.
- Una unión discriminada valida un solo miembro, da errores precisos y es mucho más rápida con muchos miembros. Sin campo común, usa `Discriminator(función)` y `Tag`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Predice la salida: <code>Annotated[str, AfterValidator(str.upper), BeforeValidator(str.strip), AfterValidator(lambda v: v + "!")]</code> validando <code>"  hola "</code>.</summary>

El esquema queda, de fuera a dentro: *after* `+ "!"` → *before* `strip` → *after* `upper` → `str`. Corre el *before* (`strip`), se valida el `str` y luego los *after* de dentro afuera: `upper` y `+ "!"`.

```python
from pydantic import AfterValidator, BeforeValidator, TypeAdapter

Grito = Annotated[str, AfterValidator(str.upper), BeforeValidator(str.strip), AfterValidator(lambda v: v + "!")]
print(TypeAdapter(Grito).validate_python("  hola "))  # => HOLA!
```

Ojo: con `5` como entrada, `str.strip(5)` lanzaría `TypeError`, que **no** se convierte en error de validación. Un *before* real comprueba `isinstance(v, str)` primero.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un tipo <code>Nif</code> (8 dígitos y letra de control) que acepte minúsculas y espacios, guarde el NIF normalizado y dé un error con tipo <code>nif_invalido</code>.</summary>

La letra es `"TRWAGMYFPDXBNJZSQVHLCKE"[numero % 23]`. Un alias con `Annotated` basta: un *before* para normalizar y un *after* para la regla.

```python
from pydantic import BaseModel, BeforeValidator, AfterValidator, ValidationError
from pydantic_core import PydanticCustomError

LETRAS = "TRWAGMYFPDXBNJZSQVHLCKE"

def normaliza(v):
    return v.replace(" ", "").upper() if isinstance(v, str) else v

def comprueba(v: str) -> str:
    if not re.fullmatch(r"\d{8}[A-Z]", v) or LETRAS[int(v[:8]) % 23] != v[8]:
        raise PydanticCustomError("nif_invalido", "El NIF {nif} no es válido", {"nif": v})
    return v

Nif = Annotated[str, BeforeValidator(normaliza), AfterValidator(comprueba)]

class Cliente(BaseModel):
    nif: Nif

print(Cliente(nif="12345678 z").nif)  # => 12345678Z
try:
    Cliente(nif="12345678A")
except ValidationError as e:
    print(e.errors()[0]["type"], e.errors()[0]["loc"])  # => nif_invalido ('nif',)
```

El *before* comprueba el tipo antes de llamar a `replace`: si llega un número, lo deja pasar y el `str` de dentro dará `string_type`, un error limpio. Como el nodo interno es un `str`, el JSON Schema sigue siendo `{"type": "string"}`.
</details>

<details class="ej" markdown="1">
<summary>3. Un modelo con un campo <code>valor: Decimal | str</code> se usa en un endpoint de FastAPI y en un consumidor que lee los mismos mensajes de una cola con <code>model_validate_json</code>. Llega <code>"10.5"</code> y tu código hace aritmética con él: en el consumidor funciona y en el endpoint falla con <code>TypeError</code>. ¿Por qué? ¿Cómo lo arreglas?</summary>

Es la trampa de las uniones con tipos que comparten representación. Desde Python (`model_validate({"valor": "10.5"})`, que es también lo que hace FastAPI con el cuerpo ya decodificado por `json.loads`), el texto es un `str` exacto y gana `str`. Desde JSON (`model_validate_json`, el consumidor de la cola), los dos miembros validan la cadena en estricto y, en mis pruebas, gana el primero, `Decimal`:

```python
from decimal import Decimal

Valor = TypeAdapter(Decimal | str)
print(repr(Valor.validate_python("10.5")))  # => '10.5'
print(repr(Valor.validate_json('"10.5"')))  # => Decimal('10.5')
```

Cada puerta da un tipo distinto. Si siempre es un número, quita el `str`. Si hay dos significados de verdad (una cantidad o un código como `"gratis"`), hazlos explícitos con dos campos o una unión discriminada. Como mínimo, `Field(union_mode="left_to_right")` hace que el orden mande en los dos caminos. Y añade un test por cada puerta por la que entran los datos: `model_validate` (o el `TestClient`, que pasa por FastAPI) y `model_validate_json`.
</details>
