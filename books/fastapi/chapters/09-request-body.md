# El cuerpo de la petición

Los parámetros de path, query y cabeceras son pequeños y llegan enteros con la petición, en el `scope` (capítulo 3). El cuerpo es otra cosa: puede ocupar desde cero bytes hasta varios gigas, llega troceado en mensajes `http.request` y hay que pedirlo con `receive()`. Además, puede venir en varios formatos (JSON, formulario, multipart con ficheros), y cada uno se interpreta de forma distinta. Por eso FastAPI le dedica su propio camino: un paso de lectura antes de resolver dependencias y una función aparte, `request_body_to_args`, para repartirlo entre los parámetros.

En este capítulo vas a ver cuándo lee FastAPI 0.165 el cuerpo, por qué exige el `Content-Type` correcto, cómo reparte el JSON entre parámetros, cómo procesa formularios y ficheros, qué límites puedes ponerle y la diferencia entre enviar `null` y no enviar nada.

## Cuándo se lee el cuerpo

Al registrar la ruta (capítulo 7), los parámetros clasificados como cuerpo (capítulo 8) se resumen en un único `body_field`. En cada petición, la corrutina que construye `get_request_handler` (`fastapi/routing.py`) lee el cuerpo **antes** de resolver dependencias y solo si hay `body_field`:

- Si el campo es de formulario (`Form` o `File`), llama a `await request.form(...)` con los límites de formulario que correspondan.
- Si no, llama a `await request.body()`, que junta todos los mensajes `http.request` en un `bytes`, y, si el `Content-Type` es JSON, lo convierte con `request.json()`.

El resultado (un `dict`, un `FormData`, unos `bytes`…) se pasa a `solve_dependencies`, que lo reparte con `request_body_to_args`. Starlette guarda el cuerpo leído en el `Request`, así que una dependencia puede volver a leerlo.

```python
from typing import Annotated
from fastapi import FastAPI, Body
from fastapi.testclient import TestClient
from pydantic import BaseModel

class Item(BaseModel):
    name: str
    price: float = 0.0

app = FastAPI()

@app.post("/items")
def crear(item: Item):
    return item.model_dump()

c = TestClient(app)
print(c.post("/items", json={"name": "teclado"}).json())  # => {'name': 'teclado', 'price': 0.0}
roto = c.post("/items", content=b'{"name":', headers={"content-type": "application/json"})
print(roto.status_code, roto.json()["detail"][0]["type"], roto.json()["detail"][0]["loc"])  # => 422 json_invalid ['body', 8]
print(c.post("/items").json()["detail"][0]["type"])  # => missing
```

Un JSON mal formado da 422 `json_invalid` con la posición del error. Un cuerpo vacío deja el parámetro "no enviado": `missing`. Otros fallos de lectura, como un multipart corrupto, dan 400 "There was an error parsing the body".

## JSON y `strict_content_type`

¿Qué pasa si el cliente envía JSON válido con un `Content-Type` que no es JSON, o sin cabecera? Desde la 0.132, con `strict_content_type=True` (el valor por defecto), FastAPI solo interpreta el cuerpo como JSON si la cabecera existe y su tipo es `application/json` o `application/<algo>+json`. En cualquier otro caso, el cuerpo se pasa como `bytes` y la validación del modelo falla:

```python
sin_tipo = c.post("/items", content=b'{"name": "a"}')
print(sin_tipo.status_code, sin_tipo.json()["detail"][0]["type"])  # => 422 model_attributes_type
texto = c.post("/items", content=b'{"name": "a"}', headers={"content-type": "text/plain"})
print(texto.json()["detail"][0]["msg"])  # => Input should be a valid dictionary or object to extract fields from
vnd = c.post("/items", content=b'{"name": "a"}', headers={"content-type": "application/vnd.api+json"})
print(vnd.status_code)  # => 200
```

¿Por qué tan estricto? Por seguridad. Un navegador envía un `POST` a otro origen **sin preflight CORS** si es una "petición simple", y `text/plain` lo es; `application/json`, no. Si tu API aceptara JSON con cualquier `Content-Type`, una página maliciosa podría hacer que el navegador de tu usuario enviara JSON a tu API, con sus cookies: un CSRF clásico. Exigiendo un tipo JSON, hace falta preflight y CORS (capítulo 19) puede bloquearlo.

Para clientes antiguos sin cabecera, se desactiva en la app o en un `APIRouter`: `FastAPI(strict_content_type=False)`. Entonces un cuerpo **sin** `Content-Type` se interpreta como JSON; uno con `text/plain`, no.

```python
laxa = FastAPI(strict_content_type=False)

@laxa.post("/items")
def crear_laxo(item: Item):
    return item.model_dump()

print(TestClient(laxa).post("/items", content=b'{"name": "a"}').json())  # => {'name': 'a', 'price': 0.0}
```

## Un cuerpo, varios cuerpos y `embed`

Con un solo parámetro de cuerpo que es un modelo, el JSON **es** el modelo: `{"name": "teclado"}`. Con varios parámetros de cuerpo, FastAPI espera un objeto con una clave por parámetro. La decisión la toma `_should_embed_body_fields` (`fastapi/dependencies/utils.py`) al registrar la ruta: se "incrusta" si hay más de un parámetro de cuerpo, si el único tiene `Body(embed=True)` o si es un campo de formulario suelto.

```python
class Usuario(BaseModel):
    username: str

varios = FastAPI()

@varios.post("/compra")
def compra(item: Item, usuario: Usuario, prioridad: Annotated[int, Body()]):
    return {"item": item.name, "usuario": usuario.username, "prioridad": prioridad}

@varios.post("/solo")
def solo(item: Annotated[Item, Body(embed=True)]):
    return item.name

cv = TestClient(varios)
datos = {"item": {"name": "ratón"}, "usuario": {"username": "ana"}, "prioridad": 2}
print(cv.post("/compra", json=datos).json())  # => {'item': 'ratón', 'usuario': 'ana', 'prioridad': 2}
print(cv.post("/solo", json={"item": {"name": "ratón"}}).json())  # => ratón
print(cv.post("/solo", json={"name": "ratón"}).json()["detail"][0]["loc"])  # => ['body', 'item']
```

Fíjate en `prioridad`: un `int` sin marcador sería query (capítulo 8). Con `Body()` pasa al cuerpo como una clave más.

Para OpenAPI, `_get_body_field` crea un modelo de Pydantic al vuelo que reúne todos los parámetros de cuerpo, llamado `Body_<unique_id>`:

```python
esquema = cv.get("/openapi.json").json()
print(esquema["paths"]["/compra"]["post"]["requestBody"]["content"]["application/json"]["schema"])  # => {'$ref': '#/components/schemas/Body_compra_compra_post'}
```

Ese modelo es **solo** para la documentación: la validación la hace `request_body_to_args` parámetro a parámetro, sacando cada clave y validándola con su `ModelField`. Por eso los errores señalan `['body', 'item']`, `['body', 'usuario']`… todos a la vez.

Consecuencia práctica: añadir un segundo parámetro de cuerpo **cambia la forma del JSON** que espera el primero, un cambio incompatible para los clientes. Si prevés crecer, usa un único modelo que agrupe todo.

## `null` frente a omitido

En un `PATCH`, no es lo mismo "no toques la nota" (no enviar el campo) que "borra la nota" (enviar `"nota": null`). Desde la 0.151, FastAPI distingue los dos casos en los parámetros de cuerpo:

- **Omitido**: se usa el valor por defecto (o la `default_factory`), sin validarlo salvo `validate_default=True`.
- **`null` explícito**: se valida como `None`. Si el tipo admite `None`, lo recibes; si no, es un error, **aunque** el parámetro tenga valor por defecto.

```python
parche = FastAPI()

@parche.patch("/tareas/1")
def editar(
    nota: Annotated[str | None, Body()] = "sin cambios",
    prioridad: Annotated[int, Body()] = 3,
):
    return {"nota": nota, "prioridad": prioridad}

cp = TestClient(parche)
print(cp.patch("/tareas/1", json={}).json())  # => {'nota': 'sin cambios', 'prioridad': 3}
print(cp.patch("/tareas/1", json={"nota": None}).json())  # => {'nota': None, 'prioridad': 3}
print(cp.patch("/tareas/1", json={"prioridad": None}).json()["detail"][0]["type"])  # => int_type
```

Antes, algunos clientes mandaban `null` para pedir el valor por defecto; ahora tienen que omitir el campo. Y si esperas un objeto (por `embed=True` o varios parámetros) y el cuerpo entero es `null`, es un error de validación.

Dentro de un modelo, Pydantic ya distinguía los dos casos con `model_fields_set`. El patrón para un `PATCH` es un modelo con campos opcionales y `model_dump(exclude_unset=True)`, que solo incluye lo que el cliente envió, `null` incluido:

```python
class TareaPatch(BaseModel):
    nota: str | None = None
    prioridad: int | None = None

parche2 = FastAPI()

@parche2.patch("/tareas/2")
def editar2(cambios: TareaPatch):
    return cambios.model_dump(exclude_unset=True)

cp2 = TestClient(parche2)
print(cp2.patch("/tareas/2", json={"nota": None}).json())  # => {'nota': None}
print(cp2.patch("/tareas/2", json={}).json())  # => {}
```

## Formularios: urlencoded y multipart

Un formulario HTML se envía como `application/x-www-form-urlencoded` (como una query string) o, con ficheros, como `multipart/form-data` (partes separadas por un delimitador). Con `Form()`, FastAPI llama a `request.form()` de Starlette, que usa `python-multipart` (incluido en `fastapi[standard]`; sin él, la ruta falla al registrarse).

```python
from fastapi import Form

formularios = FastAPI()

@formularios.post("/login")
def login(
    username: Annotated[str, Form()],
    password: Annotated[str, Form()],
    recordar: Annotated[bool, Form()] = False,
):
    return {"usuario": username, "recordar": recordar}

cf = TestClient(formularios)
print(cf.post("/login", data={"username": "ana", "password": "x"}).json())  # => {'usuario': 'ana', 'recordar': False}
print(cf.post("/login", data={"username": "", "password": "x"}).json()["detail"][0]["type"])  # => missing
print(cf.post("/login", json={"username": "ana", "password": "x"}).status_code)  # => 422
```

Tres comportamientos que conviene conocer, porque cambiaron entre la 0.147 y la 0.162:

- Un campo de texto **vacío** (`""`) cuenta como no enviado (0.149): si es obligatorio, error; si tiene valor por defecto, se usa. Es lo que hace un navegador con un `<input>` vacío.
- Una casilla de verificación desmarcada no se envía. La 0.147 empezó a convertir los `bool` omitidos en `False`, pero la 0.162 lo revirtió: ahora se usa el valor por defecto, como en cualquier otro campo. Para una casilla HTML, declara el `bool` con `= False`, como en el ejemplo.
- Un `Form` no acepta JSON: el cuerpo no es un `FormData` y todos los campos salen como `missing`.

Como con la query, puedes agrupar los campos en un modelo con `Annotated[MiModelo, Form()]` (0.113). Es lo que usa por dentro `OAuth2PasswordRequestForm` (capítulo 19).

## Ficheros: `bytes`, `UploadFile` y ficheros temporales

Para recibir ficheros hay dos opciones, con costes muy distintos:

- `Annotated[bytes, File()]`: FastAPI lee el fichero entero y te da los bytes. Cómodo para ficheros pequeños; con ficheros grandes, todo el contenido acaba en memoria.
- `UploadFile`: recibes un objeto con `filename`, `content_type`, `size` y métodos asíncronos `read`, `seek` y `close`. El contenido está en `file`, un `SpooledTemporaryFile` de la biblioteca estándar.

`SpooledTemporaryFile` guarda los datos en memoria hasta cierto tamaño y, si lo supera, los vuelca a un fichero temporal en disco. En Starlette, ese umbral es `MultiPartParser.spool_max_size`, 1 MiB en la versión 1.10:

```python
from fastapi import File, UploadFile

ficheros = FastAPI()

@ficheros.post("/subir")
async def subir(fichero: UploadFile, firma: Annotated[bytes, File()]):
    contenido = await fichero.read()
    return {
        "nombre": fichero.filename,
        "tipo": fichero.content_type,
        "tamano": len(contenido),
        "firma": len(firma),
        "en_disco": fichero.file._rolled,
    }

cs = TestClient(ficheros)
pequeno = cs.post("/subir", files={"fichero": ("a.txt", b"hola", "text/plain"), "firma": ("f.sig", b"123")})
print(pequeno.json())  # => {'nombre': 'a.txt', 'tipo': 'text/plain', 'tamano': 4, 'firma': 3, 'en_disco': False}
grande = cs.post("/subir", files={"fichero": ("b.bin", b"x" * (1024 * 1024 + 1)), "firma": ("f.sig", b"1")})
print(grande.json()["en_disco"])  # => True
```

`_rolled` es un atributo privado de `SpooledTemporaryFile` en CPython; aquí solo sirve para ver el volcado a disco, no lo uses en tu código.

Consecuencias prácticas:

- Cuando tu función empieza, el fichero ya se ha recibido entero: `UploadFile` ahorra memoria, no tiempo de subida.
- `fichero.read()` sin argumentos carga todo en memoria; con ficheros grandes, lee por bloques.
- FastAPI cierra los ficheros al terminar la petición: no guardes el `UploadFile` para más tarde.
- `filename` y `content_type` los pone el cliente: no te fíes de ellos. Comprueba el contenido y nunca uses `filename` como ruta en disco sin limpiarlo.
- Si el usuario no selecciona fichero, el navegador envía una parte vacía con nombre vacío. Desde la 0.150, FastAPI la trata como no enviada.

## Límites: `max_body_size` y `form_limits`

Hasta la 0.163, FastAPI no limitaba el cuerpo: un JSON de 2 GB se intentaba cargar entero en memoria, y había que limitarlo en el proxy. Desde la 0.164 puedes poner `max_body_size` (en bytes) en la app, en un `APIRouter`, en `include_router` o en cada ruta. Por defecto es `None`, **sin límite**. Gana el límite configurado más específico, así que una ruta de subida puede permitir más que el resto de la API:

```python
from fastapi import APIRouter

limitada = FastAPI(max_body_size=100)

@limitada.post("/json")
def recibir(datos: dict):
    return len(datos)

subidas = APIRouter(max_body_size=1000)

@subidas.post("/grande")
def recibir_grande(datos: dict):
    return len(datos)

limitada.include_router(subidas, prefix="/subidas")
cl = TestClient(limitada)
carga = {"k": "v" * 200}
print(cl.post("/json", json=carga).status_code)  # => 413
print(cl.post("/subidas/grande", json=carga).status_code)  # => 200
```

Por dentro, FastAPI usa el `RequestBodyLimitMiddleware` de Starlette (1.6), que envuelve `receive`: falla si `Content-Length` declara de más y, si no, suma los bytes de cada mensaje `http.request` y corta al pasarse, así que también frena a quien miente en `Content-Length`. Responde **413 Content Too Large**.

Los formularios tienen además sus propios límites, que la 0.165 deja configurar con `form_limits` en los mismos niveles:

- `max_fields`: número máximo de campos que no son ficheros.
- `max_files`: número máximo de ficheros.
- `max_part_size`: tamaño máximo en bytes de un campo que **no** es fichero.

Si no los configuras, se aplican los de Starlette 1.10: 1000 campos, 1000 ficheros y 1 MiB por campo. Al superarlos, la respuesta es un 400:

```python
pocos = FastAPI(form_limits={"max_fields": 2})

@pocos.post("/f")
def campos(a: Annotated[str, Form()], b: Annotated[str, Form()] = "", c: Annotated[str, Form()] = ""):
    return a

@pocos.post("/g", form_limits={"max_fields": 5})
def mas_campos(a: Annotated[str, Form()], b: Annotated[str, Form()] = "", c: Annotated[str, Form()] = ""):
    return a

cpo = TestClient(pocos)
r = cpo.post("/f", data={"a": "1", "b": "2", "c": "3"})
print(r.status_code, r.json())  # => 400 {'detail': 'Too many fields. Maximum number of fields is 2.'}
print(cpo.post("/g", data={"a": "1", "b": "2", "c": "3"}).status_code)  # => 200
```

`max_part_size` no limita los ficheros, que pueden llenar el disco: para eso está `max_body_size`. En producción, lo razonable es un límite en el proxy, un `max_body_size` moderado en la app y uno mayor solo en las rutas de subida.

## Resumen

- FastAPI lee el cuerpo una vez, antes de resolver dependencias y solo si hay parámetros de cuerpo. JSON mal formado da 422; un fallo de lectura, 400.
- Con `strict_content_type=True` (0.132, por defecto), solo se interpreta como JSON lo que llega con `application/json` o `+json`. Protege contra CSRF con peticiones simples.
- Un único modelo de cuerpo es el JSON entero; con varios parámetros de cuerpo o `embed=True`, cada uno va bajo su clave. El modelo `Body_…` es solo para OpenAPI.
- Desde la 0.151, `null` se valida como `None` y omitir el campo usa el valor por defecto. Para un `PATCH`, `model_dump(exclude_unset=True)`.
- En formularios, `""` cuenta como no enviado y un `bool` omitido toma su valor por defecto (0.162): declara las casillas con `= False`.
- `bytes` carga el fichero en memoria; `UploadFile` usa un `SpooledTemporaryFile` que pasa a disco a partir de 1 MiB. FastAPI los cierra al terminar la petición.
- `max_body_size` (0.164) limita el cuerpo en la app, el router o la ruta, gana el más específico y responde 413. Por defecto no hay límite.
- `form_limits` (0.165) ajusta `max_fields`, `max_files` y `max_part_size`; superarlos da 400.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un script en Python hace <code>requests.post(url, data=json.dumps(payload))</code> contra tu API y recibe un 422 con <code>model_attributes_type</code>. Con <code>curl -d</code> le pasa lo mismo. Con <code>json=payload</code> funciona. ¿Por qué?</summary>

`data=` envía el texto tal cual, sin `Content-Type` JSON (requests no pone ninguno con una cadena; `curl -d` pone `application/x-www-form-urlencoded`). Con `strict_content_type` activo, FastAPI no interpreta el cuerpo como JSON y se lo pasa al modelo como `bytes`, y Pydantic se queja de que no es un diccionario. Con `json=payload`, la librería serializa y añade `Content-Type: application/json`.

La solución correcta es arreglar el cliente (`json=` o la cabecera explícita). Desactivar `strict_content_type` solo arreglaría el caso sin cabecera, no el de `curl -d`, y debilita la protección frente a CSRF.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un endpoint <code>POST /avatar</code> que reciba una imagen con <code>UploadFile</code> y un campo <code>descripcion</code> de formulario opcional, que rechace bodies de más de 2 KiB, que solo acepte ficheros cuyos primeros bytes sean la firma de PNG y que devuelva el tamaño leído por bloques.</summary>

```python
from typing import Annotated
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.testclient import TestClient

FIRMA_PNG = b"\x89PNG\r\n\x1a\n"

avatares = FastAPI()

@avatares.post("/avatar", max_body_size=2048)
async def avatar(imagen: UploadFile, descripcion: Annotated[str, Form()] = ""):
    cabecera = await imagen.read(len(FIRMA_PNG))
    if cabecera != FIRMA_PNG:
        raise HTTPException(status_code=415, detail="solo PNG")
    total = len(cabecera)
    while bloque := await imagen.read(512):
        total += len(bloque)
    return {"bytes": total, "descripcion": descripcion}

ca = TestClient(avatares)
png = FIRMA_PNG + b"\x00" * 100
print(ca.post("/avatar", files={"imagen": ("a.png", png)}).json())  # => {'bytes': 108, 'descripcion': ''}
print(ca.post("/avatar", files={"imagen": ("a.png", b"GIF89a")}).status_code)  # => 415
print(ca.post("/avatar", files={"imagen": ("a.png", FIRMA_PNG + b"\x00" * 4000)}).status_code)  # => 413
```

Se comprueba la firma del contenido, no `content_type` ni la extensión, que elige el cliente. El 413 llega antes de ejecutar tu función, porque el multipart se lee con el límite activo antes de resolver los parámetros, y cuenta el multipart completo (delimitadores y cabeceras incluidos).
</details>

<details class="ej" markdown="1">
<summary>3. Un endpoint <code>PATCH /users/{id}</code> recibe <code>cambios: UserPatch</code> con todos los campos opcionales y hace <code>for k, v in cambios.model_dump().items(): setattr(user, k, v)</code>. Los usuarios se quejan de que, al cambiar el email, se les borra el teléfono. ¿Qué pasa y cómo se arregla?</summary>

`model_dump()` sin argumentos devuelve **todos** los campos, también los que el cliente no envió, con su valor por defecto `None`. El bucle copia esos `None` al usuario y borra el teléfono. El cliente solo mandó `{"email": "..."}`.

La solución es `cambios.model_dump(exclude_unset=True)`, que solo incluye los campos presentes en el JSON. Así se respetan las tres intenciones: campo omitido (no tocar), campo con valor (cambiar) y campo con `null` explícito (borrar, si el tipo lo permite). Si algún campo no debe poder borrarse, añádele un `field_validator` que rechace `None`, para que un `null` explícito dé 422 en lugar de borrar datos.
</details>
