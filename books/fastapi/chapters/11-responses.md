# Respuestas y serialización

Tu endpoint devuelve un objeto de Python: un modelo de Pydantic, un diccionario, una fila de SQLAlchemy. Lo que viaja por la red son bytes. Entre ambos, FastAPI decide qué campos salen, valida que lo que devuelves cumple lo que prometiste, lo convierte a JSON y elige el código de estado y las cabeceras. Ese camino de vuelta es tan importante como el de ida: un tipo de retorno olvidado puede filtrar el hash de una contraseña, y un `response_class` puesto "por si acaso" puede hacer tus respuestas varias veces más lentas.

Vas a ver de dónde sale el modelo de respuesta, cómo filtra, qué pasa si tu respuesta no valida, los caminos de serialización desde la 0.130 (uno en Rust) y cómo controlar código de estado, cabeceras y respuestas sin cuerpo.

## Tipo de retorno y `response_model`: de dónde sale el `response_field`

Al registrar la ruta (capítulo 7), la función interna `_populate_api_route_state` de `fastapi/routing.py` decide si habrá **modelo de respuesta** con estas reglas:

1. Si pasas `response_model=` en el decorador, se usa ese. `response_model=None` desactiva el modelo.
2. Si no, se mira la anotación de retorno. Si es una subclase de `Response`, no hay modelo (devuelves la respuesta ya hecha). Si es un generador, es streaming (capítulo 20).
3. En otro caso, la anotación de retorno **es** el modelo de respuesta.

Con el modelo se crea un `ModelField` (el mismo envoltorio del capítulo 10) en modo `"serialization"` y se guarda en `route.response_field`. No hace falta que sea un `BaseModel`: `-> dict` o `-> list[int]` también crean uno.

```python
from pydantic import BaseModel
from fastapi import FastAPI, Response
from fastapi.testclient import TestClient

class UsuarioPublico(BaseModel):
    id: int
    email: str

class UsuarioDB(UsuarioPublico):
    password_hash: str

app = FastAPI()

@app.get("/con-tipo")
def con_tipo() -> UsuarioPublico:
    return UsuarioDB(id=1, email="ana@ejemplo.com", password_hash="argon2$...")

@app.get("/sin-tipo")
def sin_tipo():
    return UsuarioDB(id=1, email="ana@ejemplo.com", password_hash="argon2$...")

rutas = {r.path: r for r in app.routes if hasattr(r, "response_field")}
print(rutas["/con-tipo"].response_field.mode)  # => serialization
print(rutas["/sin-tipo"].response_field)  # => None
```

`response_model=` sirve cuando la anotación no expresa lo que quieres: devuelves una fila del ORM pero filtras con un modelo, o la anotación no es un tipo válido para Pydantic. `-> Response | dict`, por ejemplo, falla al registrar la ruta con `FastAPIError: Invalid args for response field!`, y la solución es añadir `response_model=None`.

## Filtrar: el modelo de respuesta como barrera

Mira qué devuelven las dos rutas anteriores:

```python
client = TestClient(app)
print(client.get("/con-tipo").json())  # => {'id': 1, 'email': 'ana@ejemplo.com'}
print(client.get("/sin-tipo").json())  # => {'id': 1, 'email': 'ana@ejemplo.com', 'password_hash': 'argon2$...'}
```

El mismo objeto. Con tipo de retorno, el hash desaparece; sin él, se filtra al cliente. El mecanismo está en `serialize_response`, también en `fastapi/routing.py`:

1. **Valida** lo devuelto con `ModelField.validate`, es decir, `validate_python(valor, from_attributes=True)`. Una instancia de una subclase (`UsuarioDB`) se acepta tal cual.
2. **Serializa** con el `TypeAdapter` del tipo **declarado**. En Pydantic v2, el serializador de `UsuarioPublico` solo conoce `id` y `email`, así que es lo único que sale, aunque el objeto tenga más atributos.

El `from_attributes=True` explica otra cosa que usas a diario: puedes devolver un objeto cualquiera (una fila de SQLAlchemy, una instancia de una clase normal) y Pydantic lee sus atributos.

```python
class FilaORM:
    def __init__(self):
        self.id = 2
        self.email = "luis@ejemplo.com"
        self.password_hash = "argon2$..."

@app.get("/fila", response_model=UsuarioPublico)
def fila():
    return FilaORM()

print(client.get("/fila").json())  # => {'id': 2, 'email': 'luis@ejemplo.com'}
```

La lección: **todo endpoint que toque modelos de base de datos debe declarar un tipo de respuesta**. Al revisar código generado por IA, busca endpoints sin tipo de retorno que devuelvan objetos del ORM: es la fuga de campos internos más habitual.

## Cuando tu propia respuesta no valida: el 500

La validación de la respuesta no es solo un filtro: si lo que devuelves no cumple el modelo, FastAPI lanza `ResponseValidationError` (de `fastapi.exceptions`). No hay manejador por defecto para ella, así que acaba en el `ServerErrorMiddleware` de Starlette (capítulo 5) y el cliente recibe un 500.

```python
from fastapi.exceptions import ResponseValidationError

class Item(BaseModel):
    nombre: str
    precio: float

@app.get("/roto")
def roto() -> Item:
    return {"nombre": "pan"}

client_500 = TestClient(app, raise_server_exceptions=False)
r = client_500.get("/roto")
print(r.status_code, r.text)  # => 500 Internal Server Error

try:
    client.get("/roto")
except ResponseValidationError as e:
    print(e.errors())  # => [{'type': 'missing', 'loc': ('response', 'precio'), 'msg': 'Field required', 'input': {'nombre': 'pan'}}]
```

Es un 500 y no un 422 porque el fallo es del servidor, no del cliente. Los detalles no viajan en la respuesta: van al log, con el contexto de función, fichero y línea del capítulo 10. El `loc` empieza por `"response"`, el prefijo que `serialize_response` pasa a `validate`.

## `exclude_unset` y compañía

El decorador acepta parámetros que se pasan tal cual al serializador de Pydantic: `response_model_exclude_unset`, `response_model_exclude_defaults`, `response_model_exclude_none`, `response_model_include`, `response_model_exclude` y `response_model_by_alias` (activado por defecto, así que se usan los `serialization_alias`).

```python
from pydantic import Field

class Perfil(BaseModel):
    nombre: str
    bio: str | None = None
    idioma: str = "es"
    apodo: str | None = Field(default=None, serialization_alias="alias")

guardado = Perfil(nombre="Ana", bio=None, idioma="es")

@app.get("/unset", response_model_exclude_unset=True)
def unset() -> Perfil:
    return guardado

@app.get("/defaults", response_model_exclude_defaults=True)
def defaults() -> Perfil:
    return guardado

@app.get("/none", response_model_exclude_none=True)
def none() -> Perfil:
    return guardado

@app.get("/alias")
def con_alias() -> Perfil:
    return Perfil(nombre="Ana", apodo="anita")

print(client.get("/unset").json())  # => {'nombre': 'Ana', 'bio': None, 'idioma': 'es'}
print(client.get("/defaults").json())  # => {'nombre': 'Ana'}
print(client.get("/none").json())  # => {'nombre': 'Ana', 'idioma': 'es'}
print(client.get("/alias").json())  # => {'nombre': 'Ana', 'bio': None, 'idioma': 'es', 'alias': 'anita'}
```

*unset* quita lo que nadie asignó (aquí `apodo`; `bio` e `idioma` se pasaron aunque coincidan con el defecto), *defaults* quita lo que vale lo mismo que el defecto y *none* quita los `None`. Ojo: el esquema OpenAPI no sabe qué campos faltarán, y un cliente generado esperará todos.

`response_model_include`/`exclude` filtran por nombres, lo que es frágil: un campo nuevo sale por defecto. Mejor un modelo de salida explícito.

## Tres caminos para serializar (0.130)

Hasta la 0.129, la respuesta JSON se construía siempre con dos pasadas en Python: `jsonable_encoder` convertía el resultado en tipos básicos y `JSONResponse.render` hacía `json.dumps`. La 0.130 añadió un atajo: con modelo de respuesta, Pydantic genera los bytes de JSON en Rust. Las notas de versión hablan de duplicar (o más) el rendimiento de las respuestas JSON.

El código decisivo está al final de `get_request_handler`:

```py
use_dump_json = response_field is not None and isinstance(
    response_class, DefaultPlaceholder
)
content = await serialize_response(..., dump_json=use_dump_json)
if use_dump_json:
    response = Response(content=content, media_type="application/json", ...)
else:
    response = actual_response_class(content, ...)
```

`DefaultPlaceholder` es como FastAPI distingue "no has elegido clase de respuesta" de "has elegido `JSONResponse`". Así quedan cuatro casos:

| Endpoint | Validación | Serialización |
|---|---|---|
| Devuelve un `Response` | ninguna | ninguna: se envía tal cual |
| Con modelo y sin `response_class` | `validate_python` | `TypeAdapter.dump_json` (Rust), bytes a un `Response` genérico |
| Con modelo y `response_class` explícito (incluso `JSONResponse`) | `validate_python` | `dump_python(mode="json")`, luego `render` de la clase |
| Sin modelo | ninguna | `jsonable_encoder`, luego `render` de la clase |

Compruébalo espiando `jsonable_encoder` en el módulo de rutas (truco de exploración sobre un nombre interno):

```python
import fastapi.routing

llamadas = []
original = fastapi.routing.jsonable_encoder

def espia(obj, *args, **kwargs):
    llamadas.append(type(obj).__name__)
    return original(obj, *args, **kwargs)

fastapi.routing.jsonable_encoder = espia
client.get("/con-tipo")
client.get("/sin-tipo")
fastapi.routing.jsonable_encoder = original
print(llamadas)  # => ['UsuarioDB']
```

Solo la ruta sin tipo pasa por `jsonable_encoder`. La diferencia de velocidad en la serialización pura es grande:

```python
import json
import timeit
from pydantic import TypeAdapter
from fastapi.encoders import jsonable_encoder

usuarios = [UsuarioPublico(id=i, email=f"u{i}@ejemplo.com") for i in range(1000)]
lista = TypeAdapter(list[UsuarioPublico])
lento = lambda: json.dumps(jsonable_encoder(usuarios), separators=(",", ":")).encode()
rapido = lambda: lista.dump_json(lista.validate_python(usuarios, from_attributes=True))

print(lento() == rapido())  # => True
t_lento = min(timeit.repeat(lento, number=5, repeat=3))
t_rapido = min(timeit.repeat(rapido, number=5, repeat=3))
print(t_rapido < t_lento)  # => True
```

En mis pruebas con la 3.14, el camino en Rust es unas veinte veces más rápido en este fragmento. En una petición real la mejora es menor (hay red, dependencias, base de datos), pero con listas grandes se nota.

### No son equivalentes: `Decimal`, `timedelta` y `NaN`

Los dos serializadores no producen siempre el mismo JSON. `jsonable_encoder` convierte `Decimal` en `float` y `timedelta` en segundos; Pydantic, en una cadena exacta y en una duración ISO 8601:

```python
from decimal import Decimal
from datetime import timedelta

datos = {"precio": Decimal("1.10"), "duracion": timedelta(hours=1)}

@app.get("/tipado")
def tipado() -> dict[str, Decimal | timedelta]:
    return datos

@app.get("/sin-tipar")
def sin_tipar():
    return datos

print(client.get("/tipado").content)  # => b'{"precio":"1.10","duracion":"PT1H"}'
print(client.get("/sin-tipar").content)  # => b'{"precio":1.1,"duracion":3600.0}'
```

Añadir un tipo de retorno a un endpoint existente **cambia el contrato**: un frontend que hacía `precio * 2` con un número recibirá ahora una cadena. Para importes, la cadena es lo correcto (un `float` pierde precisión), pero avisa a quien consuma la API.

Con `NaN` pasa algo parecido. `dump_json` lo escribe como `null`; en los otros caminos, `JSONResponse.render` usa `json.dumps(..., allow_nan=False)` y lanza `ValueError`, así que el cliente recibe un 500. Basta con poner `response_class=JSONResponse` para cambiar de camino:

```python
from fastapi.responses import JSONResponse

@app.get("/nan")
def nan() -> dict[str, float]:
    return {"x": float("nan")}

@app.get("/nan-explicito", response_class=JSONResponse)
def nan_explicito() -> dict[str, float]:
    return {"x": float("nan")}

print(client.get("/nan").content)  # => b'{"x":null}'
print(client_500.get("/nan-explicito").status_code)  # => 500
```

### Dónde sigue `jsonable_encoder`

`jsonable_encoder` (`fastapi/encoders.py`) es una función recursiva en Python que convierte cualquier cosa en tipos compatibles con JSON: modelos con `model_dump(mode="json")`, dataclasses con `asdict` y el resto con la tabla `ENCODERS_BY_TYPE` (`UUID → str`, `Decimal → int o float`…). Sigue usándose en endpoints sin modelo, en el manejador del 422 (capítulo 10), en el streaming sin tipo (capítulo 20) y en tu código, cuando necesitas un diccionario apto para JSON.

## Clases de respuesta, `status_code` y cabeceras

`response_class` elige la clase con la que se construye la respuesta y su `Content-Type`; `status_code` fija el código por defecto. Para todo lo que no sea JSON, `HTMLResponse`, `PlainTextResponse`, `RedirectResponse`, `FileResponse` y `StreamingResponse` están en `fastapi.responses` (son las de Starlette).

Cuando necesitas cabeceras, cookies o un código que dependa de la lógica **sin renunciar** al modelo de respuesta, declara un parámetro de tipo `Response`. FastAPI crea una respuesta temporal, te la pasa, y al final copia su código de estado y sus cabeceras a la respuesta real (lo hace `_build_response_args`, y el código que pongas ahí gana al del decorador):

```python
from fastapi import status

@app.post("/items", status_code=201)
def crear(response: Response) -> dict:
    response.headers["Location"] = "/items/7"
    response.set_cookie("visto", "1")
    return {"id": 7}

@app.put("/items/{item_id}")
def upsert(item_id: int, response: Response) -> dict:
    if item_id > 100:
        response.status_code = status.HTTP_201_CREATED
    return {"id": item_id}

r = client.post("/items")
print(r.status_code, r.headers["location"], r.headers["set-cookie"])  # => 201 /items/7 visto=1; Path=/; SameSite=lax
print(client.put("/items/5").status_code, client.put("/items/500").status_code)  # => 200 201
```

La alternativa es devolver tú mismo un `Response` (`return JSONResponse(..., status_code=202)`). Tienes control total, pero recuerda la primera fila de la tabla: FastAPI no valida ni filtra nada. Si devuelves un `JSONResponse` con un diccionario construido a mano, el modelo de respuesta no te protege.

## Respuestas sin cuerpo: `-> None` y 204

Desde la 0.117, `None` es un tipo de retorno válido para respuestas sin cuerpo: no genera modelo de respuesta. Pero `None` por sí solo no quita el cuerpo; lo que lo quita es el código de estado. Tras construir la respuesta, `get_request_handler` comprueba `is_body_allowed_for_status_code` y, para 204, 304 o 1xx, vacía el cuerpo:

```python
@app.delete("/items/{item_id}", status_code=204)
def borrar(item_id: int) -> None:
    return None

@app.get("/nada")
def nada() -> None:
    return None

r = client.delete("/items/3")
print(r.status_code, r.content)  # => 204 b''
print(client.get("/nada").content)  # => b'null'
```

Con un 200, `None` sale como el JSON `null`. Si no devuelves nada, usa `status_code=204`.

## `ORJSONResponse`, obsoleto

Durante años, el consejo para acelerar FastAPI era `default_response_class=ORJSONResponse` (orjson está escrito en Rust). Desde la 0.131, `ORJSONResponse` y `UJSONResponse` están obsoletas: al instanciarlas emiten un `FastAPIDeprecationWarning` que explica que FastAPI ya serializa con Pydantic cuando hay tipo de retorno.

```py
from fastapi.responses import ORJSONResponse  # necesita: pip install orjson

app = FastAPI(default_response_class=ORJSONResponse)  # obsoleto desde la 0.131
```

Hay otro motivo para quitarla: una clase por defecto en la app o en un router también es una elección explícita y **desactiva el camino rápido** en todas sus rutas. Con `FastAPI(default_response_class=JSONResponse)`, el `/nan` de antes da 500: ya no usa `dump_json`. Al migrar un proyecto antiguo, quita la clase por defecto y pon tipos de retorno.

## Resumen

- El modelo de respuesta sale de `response_model=` o, si no, de la anotación de retorno (salvo subclases de `Response` y generadores). Se guarda como un `ModelField` en modo `"serialization"`.
- Lo devuelto se valida con `from_attributes=True` y se serializa con el tipo **declarado**: los campos que no están en el modelo no salen. Sin tipo de retorno, se filtra todo.
- Si tu respuesta no cumple el modelo, `ResponseValidationError` acaba en un 500 y los detalles van al log.
- `response_model_exclude_unset`, `_defaults`, `_none` e `include`/`exclude` se pasan al serializador de Pydantic.
- Desde la 0.130, con modelo de respuesta y sin `response_class` explícito, Pydantic genera los bytes en Rust (`dump_json`). Con clase explícita se usa `dump_python(mode="json")` y su `render`; sin modelo, `jsonable_encoder` y `json.dumps`.
- Los caminos no son equivalentes: `Decimal`, `timedelta` y `NaN` salen distintos.
- Un parámetro `Response` permite cambiar código de estado, cabeceras y cookies sin renunciar al modelo; devolver un `Response` se salta validación y filtrado.
- Para no enviar cuerpo, `status_code=204`; `-> None` solo evita el modelo. `ORJSONResponse` está obsoleta y una `default_response_class` desactiva el camino rápido.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero añade <code>response_class=JSONResponse</code> a todos los endpoints "para dejar claro que devuelven JSON". ¿Qué cambia?</summary>

Pierde el camino rápido. `use_dump_json` exige que `response_class` siga siendo el `DefaultPlaceholder`; al poner `JSONResponse` a mano, aunque sea la misma clase, FastAPI valida igual pero serializa con `dump_python(mode="json")` y después `json.dumps` en Python. Las respuestas son más lentas y, además, un `NaN` pasa de `null` a un 500, como viste con `/nan-explicito`. El `Content-Type` ya era `application/json` sin tocar nada:

```python
print(client.get("/con-tipo").headers["content-type"])  # => application/json
```
</details>

<details class="ej" markdown="1">
<summary>2. Implementa <code>PATCH /perfil</code>: recibe solo los campos a cambiar de <code>Perfil</code> y devuelve el perfil actualizado. Un campo no enviado no debe borrar el valor guardado, pero enviar <code>"bio": null</code> sí debe borrarlo.</summary>

La clave es distinguir "no enviado" de "enviado como `null`" (capítulo 9). Pydantic lo sabe: `model_dump(exclude_unset=True)` solo incluye lo que llegó en el JSON.

```python
class PerfilCambios(BaseModel):
    nombre: str | None = None
    bio: str | None = None
    idioma: str | None = None

perfil_guardado = {"nombre": "Ana", "bio": "Backend", "idioma": "es"}

@app.patch("/perfil")
def actualizar(cambios: PerfilCambios) -> Perfil:
    perfil_guardado.update(cambios.model_dump(exclude_unset=True))
    return perfil_guardado

print(client.patch("/perfil", json={"idioma": "en"}).json())  # => {'nombre': 'Ana', 'bio': 'Backend', 'idioma': 'en', 'alias': None}
print(client.patch("/perfil", json={"bio": None}).json())  # => {'nombre': 'Ana', 'bio': None, 'idioma': 'en', 'alias': None}
```

El `exclude_unset` está en la **entrada**; la respuesta devuelve el perfil completo, que es lo que el frontend necesita para repintar. Entrada con todo opcional y salida completa: el patrón habitual de `PATCH`.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas este endpoint generado por IA: <code>@app.get("/usuarios/{id}")</code> con <code>def obtener(id: int): return db.get(Usuario, id)</code>, donde <code>Usuario</code> es un modelo del ORM con <code>password_hash</code>. ¿Qué problemas tiene y cómo lo arreglas?</summary>

Sin tipo de retorno no hay `response_field`: la fila pasa por `jsonable_encoder`, que hace `vars(obj)` y saca **todos** los atributos, `password_hash` incluido (con SQLAlchemy, además, salta los atributos internos `_sa_...`). Tampoco aparece ningún esquema en OpenAPI. La corrección es declarar el modelo público; `from_attributes=True` hace que acepte la fila sin convertirla a mano:

```python
class UsuarioORM:  # simula una fila del ORM
    def __init__(self, id):
        self.id = id
        self.email = f"u{id}@ejemplo.com"
        self.password_hash = "argon2$..."

@app.get("/usuarios/{usuario_id}", response_model=UsuarioPublico)
def obtener(usuario_id: int):
    return UsuarioORM(usuario_id)

datos_usuario = client.get("/usuarios/9").json()
print("password_hash" in datos_usuario, datos_usuario)  # => False {'id': 9, 'email': 'u9@ejemplo.com'}
```

Se usa `response_model=` y no `-> UsuarioPublico` porque la función devuelve un objeto del ORM y mypy o Pyright protestarían. Añade un test como este para que una refactorización no reabra la fuga.
</details>
