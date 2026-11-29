# Validación: Pydantic v2 visto desde FastAPI

En los capítulos 8 y 9 viste cómo decide FastAPI de dónde sale cada argumento. Falta la otra mitad: quién comprueba que `?n=abc` no es un entero, quién construye el JSON con `"detail"`, `"loc"` y `"msg"` de un 422, y por qué a veces `"3"` se convierte en `3` sin protestar y otras no. Es Pydantic, pero FastAPI no lo usa como tú en un script: lo envuelve, recoge los errores en lugar de dejar que lance excepciones y los convierte en una respuesta.

Ya conoces Pydantic (capítulos 13 y 16 de *Python por dentro*). Aquí miramos la costura: el motor en Rust, el envoltorio `ModelField`, el camino de un error hasta el 422, cómo cambiarlo, los validadores y las uniones discriminadas.

## pydantic-core: el motor que hace el trabajo

Validar recorriendo anotaciones en Python en cada llamada, como tu Pydantic de juguete, es lento. Pydantic v2 lo separa en dos fases:

1. **Al definir el tipo**, Python lee las anotaciones y genera un *core schema*: un diccionario que describe qué hay que validar.
2. **pydantic-core**, escrito en Rust, compila ese esquema en un `SchemaValidator`. Validar es recorrer ese árbol de validadores nativos sin volver a Python, salvo para tu propio código (validadores, `default_factory`).

`TypeAdapter` es la puerta de entrada para validar cualquier tipo, no solo modelos:

```python
from pydantic import TypeAdapter, BaseModel, ValidationError

entero = TypeAdapter(int)
print(entero.core_schema)  # => {'type': 'int'}
print(type(entero.validator).__name__)  # => SchemaValidator

class Producto(BaseModel):
    precio: float

print(type(Producto.__pydantic_validator__).__name__)  # => SchemaValidator
```

Ambos acaban en un `SchemaValidator` construido **una vez**: en FastAPI, al registrar la ruta. Cada petición solo paga la validación en Rust.

## `ModelField`: cómo envuelve FastAPI cada parámetro

FastAPI valida cosas que no son modelos: un `int` de la query, un `list[str]` de cabeceras… Para tratarlas igual, las envuelve en una clase propia, `ModelField`, de `fastapi/_compat/v2.py`: un `dataclass` (`field_info`, `name`, `mode`, `config`) cuyo `__post_init__` construye un `TypeAdapter` con la anotación, sus metadatos y un `Field(...)` con el resto de atributos (alias, valor por defecto…).

El `Dependant` del capítulo 8 guarda un `ModelField` por parámetro:

```python
from typing import Annotated
from fastapi import FastAPI, Query
from fastapi.testclient import TestClient

app = FastAPI()

@app.get("/items")
def items(n: int, q: Annotated[str | None, Query(max_length=3)] = None):
    return {"n": n}

ruta = next(r for r in app.routes if getattr(r, "path", "") == "/items")
campo = ruta.dependant.query_params[0]
print(type(campo).__name__, campo.name)  # => ModelField n
print(campo.validate("7", loc=("query", "n")))  # => (7, [])
print(campo.validate("siete", loc=("query", "n")))  # => (None, [{'type': 'int_parsing', 'loc': ('query', 'n'), 'msg': 'Input should be a valid integer, unable to parse string as an integer', 'input': 'siete'}])
```

Dos decisiones de diseño de `ModelField.validate`:

- **No lanza la excepción**: la captura y devuelve `(valor, errores)`. Así quien la llama sigue validando los demás parámetros y acumula todos los errores.
- **Reescribe `loc`**: Pydantic genera el error con `loc=()` (un `int` suelto no tiene ruta) y la función privada `_regenerate_error_with_loc` le antepone el prefijo `("query", "n")`.

La llamada real es `self._type_adapter.validate_python(value, from_attributes=True)`. Ojo con el `validate_python`: FastAPI **no** valida el cuerpo con `validate_json`. Primero lo decodifica con `json.loads` (dentro de `request.json()`) y después valida el diccionario. Lo vas a notar en la siguiente sección.

!!! nota "Interno, no API"
    `ModelField`, `route.dependant` y `fastapi._compat` son detalles de implementación. Míralos para entender FastAPI, pero no los uses en producción: han cambiado varias veces (`_compat` existía para convivir con Pydantic v1, cuyo soporte se eliminó en la 0.128) y pueden volver a cambiar.

## Modo laxo, modo estricto y coerción

Pydantic valida por defecto en **modo laxo**: si el valor no es del tipo pedido pero se puede convertir sin perder información, lo convierte. En una API web es imprescindible, porque todo lo que llega por la URL o las cabeceras es texto.

```python
print(entero.validate_python("5"), entero.validate_python(5.0))  # => 5 5
try:
    entero.validate_python(5.5)
except ValidationError as e:
    print(e.errors(include_url=False)[0]["type"])  # => int_from_float
```

`5.0` pasa a `5`, pero `5.5` falla porque se perdería la parte decimal (la documentación de Pydantic tiene la tabla de conversiones).

El **modo estricto** las desactiva, por campo (`Annotated[int, Strict()]` o `Field(strict=True)`) o por modelo (`ConfigDict(strict=True)`). Matiz importante: el modo estricto es más permisivo al validar JSON que al validar objetos de Python, porque en JSON no hay fechas ni UUID y solo pueden llegar como texto. `model_validate_json` acepta la fecha en modo estricto. Pero FastAPI valida con `validate_python` sobre el diccionario ya decodificado, así que la fecha llega como `str` y el modo estricto la rechaza:

```python
from datetime import datetime
from pydantic import ConfigDict

class Cita(BaseModel):
    model_config = ConfigDict(strict=True)
    sala: int
    inicio: datetime

@app.post("/citas")
def crear_cita(cita: Cita):
    return {"ok": True}

client = TestClient(app)
r = client.post("/citas", json={"sala": 3, "inicio": "2026-12-01T10:00:00"})
print(r.status_code, r.json())  # => 422 {'detail': [{'type': 'datetime_type', 'loc': ['body', 'inicio'], 'msg': 'Input should be a valid datetime', 'input': '2026-12-01T10:00:00'}]}
print(Cita.model_validate_json('{"sala": 3, "inicio": "2026-12-01T10:00:00"}').inicio.year)  # => 2026
```

El mismo modelo y el mismo JSON, dos resultados (comportamiento de FastAPI 0.165 con Pydantic 2.14). Si quieres rigor en el cuerpo, aplica `Strict()` solo a los campos que lo necesitan (que un `int` no acepte `"3"`) y deja en laxo fechas, UUID y `Decimal`. En la query y las cabeceras, un `Strict()` sobre algo que no sea `str` hace que el parámetro falle **siempre** (primer ejercicio).

## Del error al 422

El recorrido de un error es este:

1. `get_request_handler` (`fastapi/routing.py`) lee el cuerpo. Si el JSON está mal formado, lanza ya un `RequestValidationError` con un error `json_invalid`.
2. `solve_dependencies` (`fastapi/dependencies/utils.py`) recorre path, query, cabeceras, cookies y cuerpo. Para cada parámetro, `_validate_value_with_model_field` devuelve un error `missing` si falta y es obligatorio, o llama a `ModelField.validate`. Los errores se **suman** en una lista.
3. Si la lista no está vacía, no se ejecuta tu endpoint: se lanza `RequestValidationError(errores, body=..., endpoint_ctx=...)`.
4. El `ExceptionMiddleware` de Starlette (capítulo 5) la captura y llama al manejador que FastAPI registra por defecto, `request_validation_exception_handler` (`fastapi/exception_handlers.py`):

```py
async def request_validation_exception_handler(request, exc):
    return JSONResponse(
        status_code=422,
        content={"detail": jsonable_encoder(exc.errors())},
    )
```

Con varios errores a la vez, en la query y en el cuerpo:

```python
from pydantic import Field, field_validator

class Pedido(BaseModel):
    producto: str
    cantidad: int = Field(gt=0)

    @field_validator("producto")
    @classmethod
    def sin_espacios(cls, v):
        if v != v.strip():
            raise ValueError("sin espacios al principio ni al final")
        return v

@app.post("/pedidos")
def pedir(pedido: Pedido, urgente: bool = False):
    return pedido

r = client.post("/pedidos?urgente=quiza", json={"producto": " pan", "cantidad": 0})
for error in r.json()["detail"]:
    print(error)
```

```text
{'type': 'bool_parsing', 'loc': ['query', 'urgente'], 'msg': 'Input should be a valid boolean, unable to interpret input', 'input': 'quiza'}
{'type': 'value_error', 'loc': ['body', 'producto'], 'msg': 'Value error, sin espacios al principio ni al final', 'input': ' pan', 'ctx': {'error': {}}}
{'type': 'greater_than', 'loc': ['body', 'cantidad'], 'msg': 'Input should be greater than 0', 'input': 0, 'ctx': {'gt': 0}}
```

Detalles que salen del código:

- **Tres errores, no uno**, gracias a la acumulación.
- **`loc` es una lista**: Pydantic genera tuplas, pero JSON no las tiene. El primer elemento es el origen del dato.
- **`'ctx': {'error': {}}`**: Pydantic guarda la `ValueError` en `ctx`; `jsonable_encoder` no sabe convertirla, prueba `dict(obj)` y `vars(obj)` y acaba en un diccionario vacío.
- **`input` repite lo que mandó el cliente**. Si el campo es una contraseña, la respuesta (y cualquier log que la guarde) la contendrá. Lo arreglas en el tercer ejercicio.

Un JSON roto da un error generado por FastAPI, con la posición donde falló `json.loads`:

```python
r = client.post("/citas", content='{"sala": 3,', headers={"content-type": "application/json"})
print(r.json()["detail"][0]["type"], r.json()["detail"][0]["loc"])  # => json_invalid ['body', 11]
```

`RequestValidationError` es una clase de `fastapi.exceptions`, no de Pydantic. Guarda los errores, el cuerpo recibido (`exc.body`) y el contexto del endpoint (función, ruta, fichero y línea), que aparece en su `str()` para que el log te lleve a la función.

## Personalizar los errores

Si tu frontend espera otro formato o quieres quitar campos: como el 422 es solo un manejador registrado para `RequestValidationError`, basta con registrar el tuyo, con `exception_handlers=` en el constructor o con `@app.exception_handler(...)`, que FastAPI mantiene aunque Starlette 1.0 eliminó el suyo (más en el capítulo 17).

Los mensajes también se controlan en origen: si un validador lanza `PydanticCustomError`, eliges el `type` y el texto, sin el prefijo `Value error,`:

```python
from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import AfterValidator
from pydantic_core import PydanticCustomError

def ordenable(v: str) -> str:
    campo = v.lstrip("-")
    if campo not in {"fecha", "precio"}:
        raise PydanticCustomError("orden_invalido", "No se puede ordenar por {campo}", {"campo": campo})
    return v

async def errores_en_espanol(request: Request, exc: RequestValidationError):
    errores = [{"campo": ".".join(str(p) for p in e["loc"]), "mensaje": e["msg"]} for e in exc.errors()]
    return JSONResponse(status_code=422, content={"errores": errores})

app_es = FastAPI(exception_handlers={RequestValidationError: errores_en_espanol})

@app_es.get("/productos")
def listar(orden: Annotated[str, AfterValidator(ordenable)] = "fecha",
           limite: Annotated[int, Query(le=100)] = 20):
    return {"orden": orden}

client_es = TestClient(app_es)
print(client_es.get("/productos?orden=-precio").json())  # => {'orden': '-precio'}
print(client_es.get("/productos?orden=nombre&limite=500").json())  # => {'errores': [{'campo': 'query.orden', 'mensaje': 'No se puede ordenar por nombre'}, {'campo': 'query.limite', 'mensaje': 'Input should be less than or equal to 100'}]}
```

Ojo: OpenAPI (capítulo 16) sigue anunciando un `422` con el esquema `HTTPValidationError`; si cambias el formato o el código, documéntalo. Si solo quieres añadir un log, termina tu manejador llamando al original, `request_validation_exception_handler` de `fastapi.exception_handlers`. Y para traducir mensajes, usa `e["type"]` como clave, nunca `e["msg"]`, que cambia entre versiones de Pydantic.

## Validadores: tu código dentro de la validación

Hay reglas que solo puedes expresar con código. Pydantic tiene dos niveles:

- **De campo**: `@field_validator("campo")` en un modelo, o `AfterValidator`/`BeforeValidator` dentro de `Annotated`. Esta forma sirve también para parámetros sueltos de query o path, como el `orden` de antes, porque FastAPI mete la anotación entera, con metadatos, en el `TypeAdapter`.
- **De modelo**: `@model_validator(mode="after")`, para reglas entre campos (que `desde` no sea mayor que `hasta`).

Un `ValueError` o `AssertionError` dentro de un validador se convierte en error de validación (el `value_error` de `sin_espacios`) y acaba en el 422. Cualquier **otra** excepción se escapa y el cliente recibe un 500.

Importa también **dónde** se ejecuta. `solve_dependencies` es una corrutina y llama a `ModelField.validate` directamente, sin pasar por el pool de hilos. Los validadores corren en el hilo del bucle de eventos, aunque tu endpoint sea un `def` que luego irá al pool:

```python
import threading

hilos = {}

def anota_hilo(v: int) -> int:
    hilos["validador"] = threading.get_ident()
    return v

@app.get("/asincrono")
async def asincrono(n: Annotated[int, AfterValidator(anota_hilo)]):
    hilos["endpoint"] = threading.get_ident()

@app.get("/sincrono")
def sincrono(n: Annotated[int, AfterValidator(anota_hilo)]):
    hilos["endpoint"] = threading.get_ident()

client.get("/asincrono?n=1")
print(hilos["validador"] == hilos["endpoint"])  # => True
client.get("/sincrono?n=1")
print(hilos["validador"] == hilos["endpoint"])  # => False
```

En el segundo caso, el endpoint va a un hilo del pool (capítulo 4), pero el validador sigue en el bucle. Así que **un validador que consulta la base de datos bloquea todo el servidor**. Los validadores deben ser puros y rápidos; comprobar que un email no está registrado es lógica de negocio y va en una dependencia (capítulo 12).

## Uniones discriminadas

Muchas APIs reciben objetos polimórficos: un pago con tarjeta, Bizum o transferencia, cada uno con sus campos. Con una unión simple, `Tarjeta | Bizum | Transferencia`, Pydantic prueba los miembros (modo *smart*) y se queda con el que encaja mejor. Funciona, pero cuando nada encaja devuelve los errores de **todos** los miembros:

```python
from typing import Literal

class Tarjeta(BaseModel):
    tipo: Literal["tarjeta"]
    numero: str = Field(min_length=16, max_length=16)

class Bizum(BaseModel):
    tipo: Literal["bizum"]
    telefono: str

class Transferencia(BaseModel):
    tipo: Literal["transferencia"]
    iban: str

sin_discriminador = TypeAdapter(Tarjeta | Bizum | Transferencia)
try:
    sin_discriminador.validate_python({"tipo": "bizum"})
except ValidationError as e:
    print(len(e.errors()))  # => 5
```

Cinco errores para un único problema real: falta `telefono`. Con un **discriminador** le dices qué campo decide el tipo, y pydantic-core genera un esquema `tagged-union`: lee `tipo`, busca el validador en un diccionario y valida solo ese.

```python
Pago = Annotated[Tarjeta | Bizum | Transferencia, Field(discriminator="tipo")]
con_discriminador = TypeAdapter(Pago)
print(con_discriminador.core_schema["type"], sin_discriminador.core_schema["type"])  # => tagged-union union

for dato in ({"tipo": "bizum"}, {"tipo": "efectivo"}):
    try:
        con_discriminador.validate_python(dato)
    except ValidationError as e:
        print([(err["type"], err["loc"]) for err in e.errors()])
```

```text
[('missing', ('bizum', 'telefono'))]
[('union_tag_invalid', ())]
```

Un error, y preciso. Ganas errores claros, validación más rápida (una búsqueda en lugar de probar miembros) y un esquema OpenAPI con `discriminator` que los generadores de clientes TypeScript convierten en uniones tipadas. En un endpoint se usa como cualquier tipo: `def pagar(pago: Pago)`.

## Resumen

- pydantic-core (Rust) compila un *core schema* en un `SchemaValidator` una vez, al registrar la ruta.
- Cada parámetro va en un `ModelField` (`fastapi/_compat/v2.py`, interno) con su `TypeAdapter`. Su `validate` devuelve `(valor, errores)` y antepone a `loc` el origen del dato.
- El cuerpo se valida con `validate_python` sobre el JSON ya decodificado: el modo estricto rechaza fechas y UUID en texto, y en la query un `Strict()` sobre algo que no sea `str` falla siempre.
- `solve_dependencies` acumula los errores; si hay alguno, se lanza `RequestValidationError` y el manejador por defecto responde 422 con `{"detail": jsonable_encoder(exc.errors())}`.
- Sustituye ese manejador o controla los mensajes con `PydanticCustomError`.
- Los validadores corren en el hilo del bucle de eventos: nada de E/S dentro.
- Las uniones discriminadas dan errores precisos, validan más rápido y documentan mejor.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero pone <code>activo: Annotated[bool, Strict()] = False</code> como parámetro de query "para que nadie mande cosas raras". ¿Qué pasa con <code>?activo=true</code>? ¿Y si el campo estuviera en un cuerpo JSON?</summary>

En la query todo valor es una cadena, y en modo estricto `bool` solo acepta `True` o `False` de verdad, así que **cualquier** valor falla:

```python
from pydantic import Strict

app_ej1 = FastAPI()

@app_ej1.get("/filtro")
def filtro(activo: Annotated[bool, Strict()] = False):
    return {"activo": activo}

print(TestClient(app_ej1).get("/filtro?activo=true").json())  # => {'detail': [{'type': 'bool_type', 'loc': ['query', 'activo'], 'msg': 'Input should be a valid boolean', 'input': 'true'}]}
```

Solo "funciona" si no se envía, porque el valor por defecto no se valida. En un cuerpo JSON sí tendría sentido: `json.loads` convierte `true` en `True`, y el modo estricto rechazaría `"true"` o `1`. El modo estricto sirve donde el transporte conserva los tipos, no en la URL.
</details>

<details class="ej" markdown="1">
<summary>2. Crea un endpoint <code>POST /notificaciones</code> que acepte una notificación por email (<code>tipo="email"</code>, <code>destino</code>, <code>asunto</code>) o por SMS (<code>tipo="sms"</code>, <code>telefono</code>). Un SMS sin teléfono debe dar un único error.</summary>

La clave es el discriminador; con una unión simple saldrían también los errores del modelo de email.

```python
class Email(BaseModel):
    tipo: Literal["email"]
    destino: str
    asunto: str

class Sms(BaseModel):
    tipo: Literal["sms"]
    telefono: str

Notificacion = Annotated[Email | Sms, Field(discriminator="tipo")]
app_ej2 = FastAPI()

@app_ej2.post("/notificaciones")
def notificar(notificacion: Notificacion):
    return {"tipo": notificacion.tipo}

client_ej2 = TestClient(app_ej2)
print(client_ej2.post("/notificaciones", json={"tipo": "sms", "telefono": "600000000"}).json())  # => {'tipo': 'sms'}
r = client_ej2.post("/notificaciones", json={"tipo": "sms"})
print(len(r.json()["detail"]), r.json()["detail"][0]["loc"])  # => 1 ['body', 'sms', 'telefono']
```

Fíjate en el `loc`: incluye la etiqueta (`sms`) entre `body` y el campo. Si tu frontend asocia errores a inputs por `loc`, tendrá que saltarse ese elemento.
</details>

<details class="ej" markdown="1">
<summary>3. En producción guardáis en los logs el cuerpo de cada respuesta 4xx. Un login con una contraseña demasiado corta devuelve un 422. ¿Qué problema hay y cómo lo arreglas sin perder información útil?</summary>

El error incluye `input`, el valor recibido: la contraseña va en claro en la respuesta y en el log. Un manejador que quite `input` y `ctx` lo evita:

```python
class Login(BaseModel):
    usuario: str
    password: str = Field(min_length=12)

async def sin_input(request: Request, exc: RequestValidationError):
    limpios = [{k: v for k, v in e.items() if k not in ("input", "ctx")} for e in exc.errors()]
    return JSONResponse(status_code=422, content={"detail": limpios})

app_ej3 = FastAPI(exception_handlers={RequestValidationError: sin_input})

@app_ej3.post("/login")
def login(datos: Login):
    return {}

r = TestClient(app_ej3).post("/login", json={"usuario": "ana", "password": "secreto1"})
print(r.json())  # => {'detail': [{'type': 'string_too_short', 'loc': ['body', 'password'], 'msg': 'String should have at least 12 characters'}]}
```

Mantienes `type`, `loc` y `msg`, lo que el cliente necesita, y sigues cumpliendo `HTTPValidationError`, donde `input` y `ctx` son opcionales. Si registras la excepción, no vuelques `exc.body`.
</details>
