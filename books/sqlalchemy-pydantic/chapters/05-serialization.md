# La serialización

Validar es la mitad del trabajo. La otra mitad es el camino de vuelta: convertir tus modelos en diccionarios para el código, en JSON para la respuesta de una API, en filas para la base de datos. Es donde aparecen los bugs más silenciosos: una fecha que sale como objeto en vez de como texto, un campo de la subclase que desaparece de la respuesta, un `null` que el cliente interpreta como «bórralo» cuando querías decir «no lo toques», un esquema OpenAPI que promete un campo que nunca llega.

En este capítulo vas a ver el serializador que pydantic-core construye a partir del mismo *core schema* que el validador (capítulo 1), la diferencia real entre los modos `python` y `json`, cómo enganchar tu código con `field_serializer` y `model_serializer`, los alias de salida, los campos calculados, `exclude_if` y el centinela `MISSING`, el problema de las subclases (`SerializeAsAny` frente a `polymorphic_serialization`, de la 2.13) y por qué un mismo modelo tiene dos JSON Schema. El capítulo 11 de *FastAPI por dentro* ya cubrió `exclude_unset` y compañía y el atajo de `model_dump_json` en las respuestas; aquí vamos a la capa de debajo.

## El camino de vuelta: `SchemaSerializer`

Al crear la clase, `ModelMetaclass` construye dos objetos de Rust a partir del core schema: `__pydantic_validator__` (un `SchemaValidator`) y `__pydantic_serializer__` (un `SchemaSerializer`). `model_dump()` es poco más que una llamada a `__pydantic_serializer__.to_python(self, ...)`, y `model_dump_json()` llama a `to_json(...)`, que devuelve `bytes`, y los decodifica a `str`.

```python
import json
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from enum import Enum
from typing import Annotated, Any
from uuid import UUID

from pydantic import BaseModel, Field, TypeAdapter

class Estado(Enum):
    ACTIVO = "activo"

class Pedido(BaseModel):
    id: UUID
    creado: datetime
    total: Decimal
    etiquetas: set[str]
    estado: Estado
    duracion: timedelta

pedido = Pedido(id=UUID(int=1), creado=datetime(2026, 11, 29, 10, tzinfo=timezone.utc),
                total="10.50", etiquetas={"urgente"}, estado="activo", duracion=timedelta(minutes=90))
print(type(Pedido.__pydantic_serializer__).__name__)  # => SchemaSerializer
print(pedido.model_dump()["total"], type(pedido.model_dump()["creado"]).__name__)  # => 10.50 datetime
print(pedido.model_dump_json())
```

```text
{"id":"00000000-0000-0000-0000-000000000001","creado":"2026-11-29T10:00:00Z","total":"10.50","etiquetas":["urgente"],"estado":"activo","duracion":"PT1H30M"}
```

El serializador **no inspecciona los valores para adivinar** cómo escribirlos: sigue el esquema. Sabe que `total` es un `Decimal` y lo escribe como texto (para no perder precisión), que `duracion` es un `timedelta` y lo escribe en formato ISO 8601, que `etiquetas` es un `set` y lo convierte en lista. Por eso es rápido: el trabajo de decidir se hizo al construir la clase.

Una trampa clásica: `dict(modelo)` **no** es `model_dump()`. Itera los campos de primer nivel (`__iter__` del modelo) y deja los modelos anidados como objetos:

```python
class Linea(BaseModel):
    producto: str

class Carrito(BaseModel):
    linea: Linea

print(dict(Carrito(linea=Linea(producto="pan"))))  # => {'linea': Linea(producto='pan')}
print(Carrito(linea=Linea(producto="pan")).model_dump())  # => {'linea': {'producto': 'pan'}}
```

## Modo python frente a modo json

`model_dump()` tiene dos modos:

- **`mode="python"`** (por defecto) devuelve objetos de Python: `UUID`, `datetime`, `Decimal`, `set`, enums. Está pensado para seguir trabajando en Python, por ejemplo para pasar los datos a un constructor de SQLAlchemy (capítulo 24).
- **`mode="json"`** devuelve solo tipos que caben en JSON: `str`, `int`, `float`, `bool`, `None`, `list`, `dict`.

```python
en_python = pedido.model_dump()
en_json = pedido.model_dump(mode="json")
print(en_python["estado"], en_json["estado"])  # => Estado.ACTIVO activo
print(en_python["etiquetas"], en_json["etiquetas"])  # => {'urgente'} ['urgente']
print(json.loads(pedido.model_dump_json()) == en_json)  # => True
```

`model_dump(mode="json")` y `model_dump_json()` producen lo mismo, pero el segundo escribe los bytes directamente en Rust, sin crear el diccionario intermedio. Si lo que necesitas es el texto JSON, `json.dumps(m.model_dump(mode="json"))` es el camino lento:

```python
import timeit

grande = Pedido(**{**en_python, "etiquetas": {f"t{i}" for i in range(50)}})
rapido = min(timeit.repeat(grande.model_dump_json, number=5000, repeat=5))
lento = min(timeit.repeat(lambda: json.dumps(grande.model_dump(mode="json")), number=5000, repeat=5))
print(rapido < lento)  # => True
```

En mis pruebas, la diferencia es de entre dos y tres veces. Es el atajo que FastAPI aprovecha desde la 0.130 (capítulo 11 de *FastAPI por dentro*).

Dos detalles del modo JSON. `model_dump_json` escribe UTF-8 sin escapar (`ensure_ascii=False` por defecto, al revés que `json.dumps`); con `ensure_ascii=True` obtienes `ñ`. Y si hay un objeto que el serializador no conoce (en un `dict[str, Any]`, por ejemplo), falla con `PydanticSerializationError`, salvo que pases `fallback`:

```python
class Evento(BaseModel):
    meta: dict[str, Any]

ev = Evento(meta={"origen": object()})
print(ev.model_dump_json(fallback=lambda o: f"<{type(o).__name__}>"))  # => {"meta":{"origen":"<object>"}}
```

## Cuando el valor no encaja con el tipo

El serializador confía en el esquema, pero el valor real puede no coincidir. Pasa con `model_construct` (capítulo 6) y al asignar sin `validate_assignment`. Pydantic no falla: serializa el valor como puede y emite un aviso.

```python
import warnings

class Contador(BaseModel):
    n: int

c = Contador(n=1)
c.n = "uno"  # sin validate_assignment, nadie lo comprueba
with warnings.catch_warnings(record=True) as avisos:
    warnings.simplefilter("always")
    print(c.model_dump_json())  # => {"n":"uno"}
print(type(avisos[0].message).__name__, "PydanticSerializationUnexpectedValue" in str(avisos[0].message))  # => UserWarning True
```

Un `UserWarning` en los logs de producción es fácil de ignorar. En los tests, `model_dump(warnings="error")` lo convierte en una excepción, `PydanticSerializationError`.

## `field_serializer` y `model_serializer`

Para cambiar cómo sale un campo tienes los mismos modos que en la validación (capítulo 4), salvo *before* y *after*: aquí hay **plain** (tu función produce el valor final) y **wrap** (recibes un `handler` con la serialización normal).

```python
from pydantic import SerializationInfo, field_serializer, model_serializer

class Factura(BaseModel):
    total: Decimal
    emitida: datetime

    @field_serializer("total")
    def total_como_numero(self, v: Decimal, info: SerializationInfo):
        return float(v) if info.mode == "json" else v

    @field_serializer("emitida", when_used="json")
    def como_timestamp(self, v: datetime) -> int:
        return int(v.timestamp())

f = Factura(total="9.99", emitida=datetime(2026, 1, 1, tzinfo=timezone.utc))
print(f.model_dump())  # => {'total': Decimal('9.99'), 'emitida': datetime.datetime(2026, 1, 1, 0, 0, tzinfo=datetime.timezone.utc)}
print(f.model_dump_json())  # => {"total":9.99,"emitida":1767225600}
print(Factura.__pydantic_core_schema__["schema"]["fields"]["total"]["schema"]["serialization"]["type"])  # => function-plain
```

La última línea muestra dónde vive: en la clave `serialization` del nodo del campo. El validador la ignora y el serializador la usa. `when_used` evita escribir el `if info.mode` a mano: `"always"`, `"json"`, `"unless-none"` o `"json-unless-none"`. Y `info.context` recibe lo que pases en `model_dump(context=...)`, útil para variar la salida según el usuario (ocultar campos a quien no es administrador, por ejemplo).

`@model_serializer` controla el modelo entero. En modo *wrap*, `handler(self)` te da el diccionario normal y lo retocas:

```python
class Rango(BaseModel):
    desde: int
    hasta: int

    @model_serializer(mode="wrap")
    def con_longitud(self, handler):
        datos = handler(self)
        datos["longitud"] = self.hasta - self.desde
        return datos

print(Rango(desde=3, hasta=10).model_dump())  # => {'desde': 3, 'hasta': 10, 'longitud': 7}
print(list(Rango.model_json_schema(mode="serialization")["properties"]))  # => ['desde', 'hasta']
```

Ojo a la segunda línea: el JSON Schema **no sabe** que existe `longitud`. Pydantic no puede leer tu función; documenta los campos declarados. En una API, OpenAPI anunciará una respuesta sin `longitud` y un cliente generado no la tendrá. Para añadir un dato derivado, `computed_field` (dos secciones más abajo) es mejor: sí sale en el esquema.

El modo *plain* de `model_serializer` puede devolver cualquier cosa, incluso un texto en lugar de un objeto. Es útil para tipos que se escriben como un escalar (un identificador, una cantidad), pero rompe la expectativa de que un modelo sea un objeto JSON.

Para tipos sueltos, los equivalentes en `Annotated` son `PlainSerializer` y `WrapSerializer`, como en el capítulo 4.

## Alias de salida

En el capítulo 6 verás la configuración de alias para la entrada. Para la salida, la regla es:

- `alias="nombreCompleto"` vale para entrada y salida.
- `serialization_alias="years"` vale solo para la salida; `validation_alias`, solo para la entrada.
- `model_dump()` usa el **nombre del campo** por defecto. Para usar los alias hay que pedirlo con `by_alias=True`.

```python
from pydantic import ConfigDict
from pydantic.alias_generators import to_camel

class Usuario(BaseModel):
    nombre_completo: str = Field(alias="nombreCompleto")
    edad: int = Field(serialization_alias="years")

u = Usuario(nombreCompleto="Ana", edad=30)
print(u.model_dump())  # => {'nombre_completo': 'Ana', 'edad': 30}
print(u.model_dump(by_alias=True))  # => {'nombreCompleto': 'Ana', 'years': 30}
```

Que `by_alias` sea `False` por defecto fue durante años una fuente de bugs: tu endpoint de FastAPI devolvía camelCase (FastAPI pasa `by_alias=True`), pero el mismo modelo en una tarea de Celery o en un log salía en snake_case. La 2.11 añadió `serialize_by_alias` a la configuración (por defecto `False`, para no romper nada) para fijarlo en el modelo:

```python
class UsuarioApi(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, serialize_by_alias=True, validate_by_name=True)
    nombre_completo: str

ua = UsuarioApi(nombre_completo="Ana")
print(ua.model_dump(), ua.model_dump(by_alias=False))  # => {'nombreCompleto': 'Ana'} {'nombre_completo': 'Ana'}
```

El argumento de la llamada siempre gana a la configuración. `validate_by_name` y sus compañeros de la entrada se ven en el capítulo 6.

## Campos calculados: `computed_field`

Un `@computed_field` sobre una `property` hace que el valor derivado salga en la serialización y en el JSON Schema de salida:

```python
from pydantic import computed_field

class Producto(BaseModel):
    nombre: str
    precio: Decimal
    stock: int = 0

    @computed_field
    @property
    def disponible(self) -> bool:
        return self.stock > 0

p = Producto(nombre="pan", precio="1.20")
print(p.model_dump())  # => {'nombre': 'pan', 'precio': Decimal('1.20'), 'stock': 0, 'disponible': False}
print(Producto.model_validate({"nombre": "pan", "precio": 1, "disponible": True}).disponible)  # => False
```

Tres cosas que conviene saber:

- **No se valida**: si la entrada trae `disponible`, se ignora (con la configuración por defecto, `extra="ignore"`). Es un dato de solo lectura.
- **Se calcula en cada serialización.** Una `property` cara (o, peor, una que toca una relación perezosa de SQLAlchemy) se paga en cada `model_dump`. Si es costosa, usa `functools.cached_property` bajo el `@computed_field`.
- **La anotación de retorno es obligatoria**: de ella sale el esquema de serialización. Sin ella (ni `@computed_field(return_type=...)`), la clase ni siquiera se crea: `PydanticUserError` con el código `model-field-missing-annotation`.

## Quitar campos según su valor: `exclude_if`

`exclude_unset`, `exclude_defaults` y `exclude_none` se aplican a **todo** el volcado. A menudo quieres algo más fino: «omite `descuento` si es 0, pero deja los demás ceros». Desde la 2.12, `Field(exclude_if=...)` recibe una función del valor:

```python
class Oferta(BaseModel):
    nombre: str
    descuento: int = Field(default=0, ge=0, exclude_if=lambda v: v == 0)
    notas: list[str] = Field(default_factory=list, exclude_if=lambda v: not v)

print(Oferta(nombre="pan").model_dump())  # => {'nombre': 'pan'}
print(Oferta(nombre="pan", descuento=5).model_dump_json())  # => {"nombre":"pan","descuento":5}
print(Oferta(nombre="pan").model_dump(include={"nombre", "descuento"}))  # => {'nombre': 'pan'}
```

La decisión va en el modelo, no en cada llamada, y tiene prioridad sobre `include`. La función se ejecuta en cada serialización, así que debe ser barata. En el JSON Schema de salida, un campo con `exclude_if` no aparece como obligatorio, que es la verdad: puede faltar.

## `MISSING`: ausente no es `None`

El problema clásico es un `PATCH`. El cliente envía `{"email": null}` y quiere decir «borra el email». Si no envía `email`, quiere decir «no lo toques». Con `email: str | None = None`, los dos casos acaban en `None`. La solución tradicional, `exclude_unset=True`, funciona, pero depende de `model_fields_set`: cualquier asignación posterior marca el campo como «asignado», y el filtro se aplica al volcado entero.

`MISSING`, estable desde la 2.14 (`from pydantic import MISSING`), es un **centinela**: un valor único, como `None`, que significa «no hay valor». Se usa como tipo y como defecto, y **los campos que valen `MISSING` no se serializan**:

```python
from pydantic import MISSING, ValidationError

class ParcheUsuario(BaseModel):
    nombre: str | MISSING = MISSING
    email: str | None | MISSING = MISSING

parche = ParcheUsuario.model_validate({"email": None})
print(parche)  # => nombre=MISSING email=None
print(parche.model_dump(), parche.nombre is MISSING)  # => {'email': None} True
print(parche.model_dump_json())  # => {"email":null}
```

El tipo distingue los tres casos: `nombre` no admite `null` (si el cliente envía `"nombre": null`, es un error de validación), `email` sí, y ninguno de los dos es obligatorio. En el JSON Schema, `MISSING` no aparece: los campos simplemente no están en `required`.

```python
try:
    ParcheUsuario.model_validate({"nombre": None})
except ValidationError as e:
    print(e.errors()[0]["type"])  # => string_type
print(ParcheUsuario.model_json_schema().get("required"))  # => None
```

Aplicar el parche a una entidad de SQLAlchemy es entonces un bucle sobre `model_dump()`: solo trae lo que el cliente envió de verdad (capítulo 24). Comparado con `exclude_unset`, la ausencia está en el **valor**, no en un registro aparte, y sobrevive a copias y asignaciones.

`MISSING` es una instancia de `typing_extensions.sentinel`, la implementación del PEP 661 (centinelas en la librería estándar). Comprueba siempre con `is MISSING`, nunca por su valor de verdad: `bool(MISSING)` es `True`.

## Subclases: `SerializeAsAny` y `polymorphic_serialization`

Un campo anotado como `Usuario` puede contener un `Admin`, porque la validación deja pasar las instancias de subclases tal cual (no las copia, con la configuración por defecto). Pero el serializador sigue el **esquema del campo**, que es el de `Usuario`:

```python
class Persona(BaseModel):
    nombre: str

class Admin(Persona):
    permisos: list[str]

class Sesion(BaseModel):
    persona: Persona

s = Sesion(persona=Admin(nombre="ana", permisos=["*"]))
print(type(s.persona).__name__, s.model_dump())  # => Admin {'persona': {'nombre': 'ana'}}
```

Es deliberado, y distinto de v1: una subclase puede tener campos que no quieres exponer (un `hash_password` en `UsuarioDB`), y que el tipo declarado actúe de barrera es más seguro. Si quieres que salgan los campos de la subclase, hay dos mecanismos:

```python
from pydantic import SerializeAsAny

print(s.model_dump(serialize_as_any=True))  # => {'persona': {'nombre': 'ana', 'permisos': ['*']}}
print(s.model_dump(polymorphic_serialization=True))  # => {'persona': {'nombre': 'ana', 'permisos': ['*']}}

class SesionAny(BaseModel):
    persona: SerializeAsAny[Persona]

print(SesionAny(persona=Admin(nombre="ana", permisos=[])).model_dump())  # => {'persona': {'nombre': 'ana', 'permisos': []}}
```

Parecen iguales, pero no lo son:

- **`SerializeAsAny`** (y el argumento `serialize_as_any`) cambia el serializador del campo por el de `Any`: **ignora la anotación** y deduce cómo escribir cada valor a partir de su tipo real. Lo ves en su `__get_pydantic_core_schema__`, en `pydantic/functional_serializers.py`: pone `simple_ser_schema('any')` en la clave `serialization`. El argumento de llamada se aplica a **todos** los valores, sean modelos o no.
- **`polymorphic_serialization`** (2.13) usa el esquema **de la clase real** de la instancia, y solo para modelos y dataclasses de Pydantic. Se activa en la configuración de la clase base, o en la llamada.

La diferencia aparece en cuanto el campo tiene algo más que un modelo:

```python
from datetime import date

from pydantic import PlainSerializer

class Informe(BaseModel):
    anio: Annotated[date, PlainSerializer(lambda d: d.year)]
    n: int

inf = Informe.model_construct(anio=date(2026, 1, 1), n=True)
print(inf.model_dump_json(polymorphic_serialization=True))  # => {"anio":2026,"n":1}
print(inf.model_dump_json(serialize_as_any=True))  # => {"anio":"2026-01-01","n":true}
```

Con `serialize_as_any=True`, el `PlainSerializer` de la anotación se ignora (el valor se serializa como «cualquier cosa», según su tipo real) y el `True` guardado en un `int` sale como booleano. Los cambios de la 2.12 en `serialize_as_any` produjeron varias regresiones (por ejemplo, con las direcciones IP en JSON). La respuesta de la 2.13 fue `polymorphic_serialization`, que la documentación recomienda en la mayoría de los casos.

La forma recomendada es marcar la **clase base** que debe ser polimórfica:

```python
class Animal(BaseModel):
    model_config = ConfigDict(polymorphic_serialization=True)
    nombre: str

class Perro(Animal):
    raza: str

class Refugio(BaseModel):
    animales: list[Animal]

r = Refugio(animales=[Animal(nombre="Misi"), Perro(nombre="Toby", raza="beagle")])
print(r.model_dump())  # => {'animales': [{'nombre': 'Misi'}, {'nombre': 'Toby', 'raza': 'beagle'}]}
```

Úsalo con cuidado en APIs. Si el `response_model` es la clase base y alguien devuelve una subclase con campos internos, saldrán. Una unión discriminada (`Perro | Gato`, capítulo 4) es más explícita: documenta en OpenAPI cada forma posible, cosa que la serialización polimórfica no hace.

## Dos JSON Schema para un mismo modelo

Lo que un modelo **acepta** y lo que **produce** no es lo mismo, así que Pydantic genera el JSON Schema en dos modos:

```python
for modo in ("validation", "serialization"):
    esquema = Producto.model_json_schema(mode=modo)
    print(modo, esquema["properties"]["precio"], esquema["required"])
```

```text
validation {'anyOf': [{'type': 'number'}, {'type': 'string'}], 'title': 'Precio'} ['nombre', 'precio']
serialization {'title': 'Precio', 'type': 'string'} ['nombre', 'precio', 'disponible']
```

Las diferencias salen del core schema:

- `Decimal` acepta número o texto, pero se escribe siempre como texto.
- `disponible` (el `computed_field`) solo existe en la salida, marcado `readOnly`.
- Un `PlainSerializer` con `return_type` (o con anotación de retorno) cambia el tipo de salida. Sin ninguno de los dos, en mis pruebas el esquema sigue documentando el tipo del campo (`integer`), aunque tu función devuelva texto.
- `stock` tiene defecto, así que no es obligatorio en la entrada. En la salida siempre está, pero por defecto Pydantic tampoco lo marca obligatorio. Con `json_schema_serialization_defaults_required=True` en la configuración, sí.

FastAPI usa los dos: cuando un modelo aparece como entrada y como salida y los esquemas difieren, OpenAPI tiene `Producto-Input` y `Producto-Output` (con `separate_input_output_schemas=True`, el defecto). Un generador de clientes TypeScript producirá dos tipos, y es correcto que lo haga: el `precio` que envías puede ser `number`, el que recibes es `string`.

```python
from fastapi import FastAPI

app = FastAPI()

@app.post("/productos")
def crear(p: Producto) -> Producto:
    return p

print([n for n in app.openapi()["components"]["schemas"] if n.startswith("Producto")])  # => ['Producto-Input', 'Producto-Output']
```

## Resumen

- `model_dump` y `model_dump_json` delegan en `__pydantic_serializer__`, un `SchemaSerializer` de Rust construido desde el core schema. Sigue el esquema, no inspecciona los valores. `dict(modelo)` no recurre en los anidados.
- `mode="python"` conserva los objetos (`Decimal`, `UUID`, enums). `mode="json"` da tipos JSON. `model_dump_json` escribe los bytes en Rust y es varias veces más rápido que `json.dumps(model_dump(mode="json"))`.
- Si un valor no encaja con su tipo, se serializa igual con un `UserWarning`. `warnings="error"` lo convierte en excepción, y `fallback` resuelve tipos desconocidos.
- `field_serializer`/`model_serializer` (plain o wrap) viven en la clave `serialization` del esquema. `when_used` elige cuándo actúan e `info.context` pasa datos desde la llamada. Lo que añade un `model_serializer` no aparece en el JSON Schema.
- `by_alias` es `False` por defecto. Desde la 2.11, `serialize_by_alias=True` lo fija en el modelo.
- `computed_field` sale en la serialización y en el esquema de salida, no se valida y se recalcula en cada volcado.
- `exclude_if` (2.12) excluye un campo según su valor. `MISSING` (estable en la 2.14) representa «ausente», distinto de `None`, y se omite al serializar: ideal para `PATCH`.
- Un campo con tipo base serializa una subclase como la base. `SerializeAsAny`/`serialize_as_any` serializa «como `Any`» (ignora anotaciones); `polymorphic_serialization` (2.13) usa el esquema de la clase real y es la opción recomendada.
- El JSON Schema tiene modo `validation` y `serialization`. FastAPI genera `-Input` y `-Output` cuando difieren.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué <code>model_dump()</code> devuelve un <code>Decimal</code> pero <code>model_dump(mode="json")</code> devuelve un <code>str</code>, si el esquema es el mismo?</summary>

El esquema dice **qué** es cada campo, y el serializador tiene dos salidas para cada tipo: una para Python y otra para JSON. En modo Python, un `Decimal` ya es un valor válido y se devuelve tal cual. En modo JSON no existe el decimal exacto, y la opción por defecto de Pydantic es escribirlo como texto para no perder precisión (un `float` convertiría `0.1` en una aproximación binaria).

```python
class Precio(BaseModel):
    v: Decimal

print(Precio(v="0.10").model_dump(), Precio(v="0.10").model_dump(mode="json"))  # => {'v': Decimal('0.10')} {'v': '0.10'}
```

Si tu cliente necesita un número, cámbialo de forma explícita con un `field_serializer(..., when_used="json")` y documenta el redondeo. Hay opciones de configuración para otros tipos (`ser_json_timedelta`, `ser_json_temporal`, `ser_json_bytes`), pero en la 2.14 no hay ninguna para `Decimal`.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un modelo <code>ParcheProducto</code> para un endpoint <code>PATCH</code> y una función que aplique el parche sobre un diccionario sin tocar los campos que no llegaron.</summary>

```python
class ParcheProducto(BaseModel):
    nombre: str | MISSING = MISSING
    precio: Decimal | MISSING = MISSING
    descripcion: str | None | MISSING = MISSING

def aplicar(actual: dict, parche: ParcheProducto) -> dict:
    return {**actual, **parche.model_dump()}

actual = {"nombre": "pan", "precio": Decimal("1.20"), "descripcion": "de pueblo"}
nuevo = aplicar(actual, ParcheProducto.model_validate_json('{"descripcion": null}'))
print(nuevo)  # => {'nombre': 'pan', 'precio': Decimal('1.20'), 'descripcion': None}
```

`model_dump()` solo incluye los campos que no valen `MISSING`, así que el `**` sobreescribe exactamente lo que el cliente envió. `descripcion` admite `None` (borrar); `nombre` y `precio` no, así que un `{"precio": null}` es un 422 en lugar de un `NULL` colado en una columna `NOT NULL`. Con una entidad de SQLAlchemy, el bucle sería `for k, v in parche.model_dump().items(): setattr(entidad, k, v)`.
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero añade a <code>UsuarioPublico</code> la configuración <code>polymorphic_serialization=True</code> para que una lista mixta muestre los campos de cada subtipo. ¿Qué riesgo ves en un endpoint que devuelve <code>UsuarioPublico</code> a partir de un <code>UsuarioDB</code> que hereda de él?</summary>

Que la barrera desaparece. Sin la opción, aunque el endpoint devuelva una instancia de `UsuarioDB` (subclase con `hash_password`), el serializador usa el esquema de `UsuarioPublico` y solo salen sus campos. Con `polymorphic_serialization=True` en la base, se usa el esquema de la clase real:

```python
class UsuarioPublico(BaseModel):
    model_config = ConfigDict(polymorphic_serialization=True)
    nombre: str

class UsuarioDB(UsuarioPublico):
    hash_password: str

class Respuesta(BaseModel):
    usuario: UsuarioPublico

print(Respuesta(usuario=UsuarioDB(nombre="ana", hash_password="$argon2...")).model_dump())  # => {'usuario': {'nombre': 'ana', 'hash_password': '$argon2...'}}
```

El hash acaba en la respuesta. Y OpenAPI no lo avisa: sigue documentando solo `nombre`. Alternativas: no hacer que el modelo interno herede del público (mejor, que el público se construya **desde** el interno con `model_validate(..., from_attributes=True)`, capítulo 6), marcar los campos sensibles con `Field(exclude=True)` o usar una unión discriminada explícita para las listas mixtas. Un test que compruebe las claves exactas de la respuesta detecta esta clase de fuga.
</details>
