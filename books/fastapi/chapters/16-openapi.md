# OpenAPI generado

Abres `/docs`, ves todos tus endpoints con sus parámetros y modelos, pulsas *Try it out* y funciona. Nadie ha escrito esa documentación: sale de las mismas anotaciones que FastAPI usa para validar. También es fuente de sorpresas: un `operationId` horrible en el cliente de React, un modelo duplicado como `Item-Input` e `Item-Output` o un `/docs` en blanco sin internet.

En este capítulo vas a ver cómo se construye ese documento: qué función recorre las rutas, de dónde sale cada trozo del JSON, qué parte pone Pydantic y qué parte pone FastAPI, cómo se sirven `/docs` y `/redoc`, y cómo tocar el resultado sin pelearte con él. Al terminar sabrás leer un `openapi.json` como lo que es: el contrato de tu API, generado a partir de tu código.

## Qué es OpenAPI y por qué FastAPI lo genera

OpenAPI es un formato estándar (JSON o YAML) para describir una API HTTP: rutas, métodos, parámetros, cuerpos, respuestas y autenticación. Lo importante es que **es legible por máquinas**: con él se generan Swagger UI, clientes, mocks y tests de contrato.

FastAPI ya tiene toda esa información. Para validar una petición necesita saber que `item_id` es un entero de la ruta, que el cuerpo es un `Item` y que la respuesta es otro modelo (capítulos 7 a 11). OpenAPI es simplemente **otra forma de volcar esa misma información**. Por eso la documentación no se desincroniza del código: si cambias la firma, cambia el esquema.

FastAPI genera OpenAPI **3.1.0** desde la 0.99. La diferencia con la 3.0 no es cosmética: la 3.1 usa JSON Schema 2020-12 tal cual, que es justo lo que produce Pydantic v2. Con la 3.0 había que traducir (por ejemplo, `nullable: true` frente a `anyOf` con `null`).

```python
from fastapi import FastAPI

app = FastAPI(title="Tienda", version="1.0.0")

@app.get("/salud")
def salud():
    return {"ok": True}

esquema = app.openapi()
print(esquema["openapi"])  # => 3.1.0
print(esquema["info"])  # => {'title': 'Tienda', 'version': '1.0.0'}
print(list(esquema["paths"]))  # => ['/salud']
```

`app.openapi()` devuelve un `dict` normal de Python. Lo que sirve `/openapi.json` es ese mismo diccionario pasado a JSON.

## De las rutas al documento: `app.openapi()` y `get_openapi`

El método `FastAPI.openapi()` (en `fastapi/applications.py`) hace dos cosas:

1. Si ya hay un esquema en `app.openapi_schema` y las rutas no han cambiado, lo devuelve tal cual. Generarlo cuesta, así que se calcula una vez.
2. Si no, llama a `fastapi.openapi.utils.get_openapi(...)` con el título, la versión, las rutas, los webhooks, los tags, los servidores, etc., y guarda el resultado.

En la 0.165 la caché se invalida sola si añades rutas después de haber generado el esquema (compara una "versión" interna de las rutas, `_get_routes_version`). Es un detalle de implementación; lo garantizado es que `app.openapi_schema` guarda el resultado y que puedes sobrescribirlo.

```python
@app.get("/nueva")
def nueva():
    return 1

print(app.openapi() is esquema)  # => False
print(list(app.openapi()["paths"]))  # => ['/salud', '/nueva']
print(app.openapi() is app.openapi())  # => True
```

`get_openapi` es la función que de verdad trabaja. Puedes llamarla tú, sin aplicación, pasándole las rutas:

```python
from fastapi.openapi.utils import get_openapi

doc = get_openapi(title="Solo salud", version="0.1", routes=app.routes[-2:-1])
print(list(doc["paths"]))  # => ['/salud']
```

Si abres `get_openapi` verás que funciona en tres pasadas:

1. **Recoger campos**: `get_fields_from_routes` recorre todas las rutas (con `iter_route_contexts`, porque desde la 0.137 los routers forman un árbol, capítulo 7) y junta los `ModelField` de cuerpos, respuestas y parámetros. Las rutas con `include_in_schema=False` se saltan aquí.
2. **Generar los esquemas de los modelos**: `get_definitions` le pide a Pydantic el JSON Schema de todos esos campos de una vez, para que cada modelo aparezca **una sola vez** en `components/schemas` y las operaciones lo referencien con `$ref`.
3. **Construir cada operación**: `get_openapi_path` produce, para cada ruta y cada método, el objeto de la operación: parámetros, cuerpo, respuestas y seguridad.

Al final lo valida contra un modelo Pydantic del estándar (`fastapi.openapi.models.OpenAPI`). Los nombres internos pueden cambiar entre versiones; `get_openapi` y `app.openapi()` son la API pública.

## Qué hay en una operación

Mira una ruta un poco más completa y lo que sale de ella:

```python
from pydantic import BaseModel

class Item(BaseModel):
    nombre: str
    precio: float = 0.0

app = FastAPI()

@app.post("/items/{item_id}", tags=["items"])
def crear_item(item_id: int, item: Item, q: str | None = None) -> Item:
    """Crea un artículo en el catálogo."""
    return item

op = app.openapi()["paths"]["/items/{item_id}"]["post"]
print(op["operationId"])  # => crear_item_items__item_id__post
print(op["summary"])  # => Crear Item
print(op["description"])  # => Crea un artículo en el catálogo.
print([(p["name"], p["in"], p["required"]) for p in op["parameters"]])  # => [('item_id', 'path', True), ('q', 'query', False)]
print(list(op["responses"]))  # => ['200', '422']
```

Cada campo tiene un origen concreto en `fastapi/openapi/utils.py`:

- **`operationId`**: si no pasas `operation_id=`, se usa `route.unique_id`, que calcula `generate_unique_id` (en `fastapi/utils.py`): nombre de la función + ruta + método, cambiando por `_` todo lo que no sea letra, número o `_`. De ahí el `crear_item_items__item_id__post`. Si dos rutas acaban con el mismo id, FastAPI emite un aviso `Duplicate Operation ID`.
- **`summary`**: el parámetro `summary=` o, si no hay, el nombre de la función con `_` cambiados por espacios y en formato título (`generate_operation_summary`).
- **`description`**: el parámetro `description=` o el *docstring* del endpoint.
- **`parameters`**: los de path, query, header y cookie del `Dependant` (capítulo 8), **incluidos los de las dependencias**. Si una dependencia pide una cabecera `X-Tenant`, aparece en todas las rutas que la usan.
- **`requestBody`**: solo para métodos que admiten cuerpo, a partir del `body_field` de la ruta.
- **`responses`**: la respuesta principal con el `status_code` de la ruta (o el de la clase de respuesta, 200 para `JSONResponse`) y el esquema del modelo de respuesta. Después se mezclan las del parámetro `responses=`.
- **El 422**: si la ruta tiene parámetros o cuerpo y no has declarado ya un `422`, un `4XX` o un `default`, FastAPI añade la respuesta `Validation Error` apuntando a `HTTPValidationError`, y mete en `components` los esquemas `ValidationError` y `HTTPValidationError`.
- **`security`**: sale de las dependencias que son esquemas de seguridad (capítulo 19).

Fíjate en lo que **no** aparece: las `HTTPException` que lanzas dentro del endpoint. FastAPI no ejecuta tu código para generar el esquema; si el 404 debe estar en el contrato, decláralo.

## El JSON Schema lo pone Pydantic: modos validation y serialization

FastAPI no escribe los esquemas de los modelos: se los pide a Pydantic. Y Pydantic distingue dos modos, porque **un mismo modelo no describe lo mismo al entrar que al salir**:

- **validation**: lo que el modelo acepta como entrada.
- **serialization**: lo que el modelo produce al convertirse en JSON.

Un `computed_field` lo deja muy claro: no se puede enviar, pero siempre sale.

```python
from pydantic import computed_field

class Producto(BaseModel):
    nombre: str
    precio: float = 0.0

    @computed_field
    @property
    def con_iva(self) -> float:
        return round(self.precio * 1.21, 2)

entrada = Producto.model_json_schema(mode="validation")
salida = Producto.model_json_schema(mode="serialization")
print(list(entrada["properties"]))  # => ['nombre', 'precio']
print(list(salida["properties"]))  # => ['nombre', 'precio', 'con_iva']
print(entrada["required"], salida["required"])  # => ['nombre'] ['nombre', 'con_iva']
```

Cuando un modelo se usa como cuerpo **y** como respuesta y sus dos esquemas difieren, FastAPI publica los dos con sufijo:

```python
app = FastAPI()

@app.post("/productos")
def crear_producto(p: Producto) -> Producto:
    return p

esquemas = app.openapi()["components"]["schemas"]
print(sorted(esquemas))  # => ['HTTPValidationError', 'Producto-Input', 'Producto-Output', 'ValidationError']
```

Es lo correcto: un cliente generado sabrá que en la respuesta `con_iva` siempre viene, y que en la petición no hace falta mandarlo. Si un modelo es idéntico en los dos modos, aparece una sola vez y sin sufijo.

Si los sufijos te molestan (por ejemplo, rompen un cliente ya generado), `FastAPI(separate_input_output_schemas=False)` usa un único esquema, el de validación. El precio es que el contrato miente un poco: no dirá que `con_iva` existe en la respuesta, o lo dirá como opcional.

!!! nota "Lo que pone Pydantic y lo que pone FastAPI"
    Títulos, `anyOf` con `null`, `default`, restricciones y ejemplos son de Pydantic; rutas, operaciones, códigos de estado, `operationId` y seguridad, de FastAPI. Si el esquema de un modelo no te gusta, arréglalo en el modelo (`Field(description=...)`, `model_config`).

## `/docs`, `/redoc` y `/openapi.json`

Las tres URLs no son magia: son rutas normales que `FastAPI.setup()` añade al crear la aplicación, con `include_in_schema=False` para que no aparezcan en el propio esquema.

- `openapi_url` (`/openapi.json`): devuelve `JSONResponse(self.openapi())`. Si hay `root_path` (detrás de un proxy, capítulo 26), lo añade a `servers`.
- `docs_url` (`/docs`): una página HTML pequeña de `get_swagger_ui_html` que carga Swagger UI y le dice que lea `openapi_url`.
- `redoc_url` (`/redoc`): lo mismo con ReDoc.
- `swagger_ui_oauth2_redirect_url` (`/docs/oauth2-redirect`): adonde vuelve el flujo OAuth2 del botón *Authorize*.

```python
from fastapi.testclient import TestClient

cliente = TestClient(app)
r = cliente.get("/docs")
print(r.status_code, r.headers["content-type"])  # => 200 text/html; charset=utf-8
print("swagger-ui-bundle.js" in r.text)  # => True
print(cliente.get("/openapi.json").json()["paths"].keys() == app.openapi()["paths"].keys())  # => True
```

El HTML de `/docs` **no lleva Swagger UI dentro**: lo carga desde un CDN (en la 0.165, `cdn.jsdelivr.net/npm/swagger-ui-dist@5`, y ReDoc desde `redoc@2`). Sin salida a internet, `/docs` sale en blanco aunque `/openapi.json` funcione. La solución es servir esos ficheros tú y pasar `swagger_js_url`/`swagger_css_url` a `get_swagger_ui_html` en una ruta propia.

Todo se desactiva con `None`. Si pones `openapi_url=None`, desaparecen también `/docs` y `/redoc`, porque no tendrían qué leer:

```python
privada = FastAPI(openapi_url=None)
print(TestClient(privada).get("/docs").status_code)  # => 404
```

¿Desactivarlo en producción? Publicar el esquema no abre agujeros en una API bien protegida, pero regala el mapa completo. Lo habitual es activarlo solo en entornos internos, con una variable de configuración (capítulo 25).

## Afinar el contrato desde la ruta

La mayor parte de la personalización se hace en el decorador, sin tocar el esquema a mano:

```python
class Error(BaseModel):
    detail: str

app = FastAPI()

@app.get(
    "/pedidos/{pid}",
    tags=["pedidos"],
    summary="Leer un pedido",
    response_description="El pedido encontrado",
    responses={404: {"model": Error, "description": "No existe"}},
    operation_id="leerPedido",
    openapi_extra={"x-coste": 3},
)
def leer_pedido(pid: int) -> dict:
    return {"id": pid}

@app.get("/viejo", deprecated=True)
def viejo():
    return {}

@app.get("/interno", include_in_schema=False)
def interno():
    return {}

doc = app.openapi()
op = doc["paths"]["/pedidos/{pid}"]["get"]
print(op["operationId"], op["x-coste"])  # => leerPedido 3
print(op["responses"]["404"]["content"]["application/json"]["schema"])  # => {'$ref': '#/components/schemas/Error'}
print(doc["paths"]["/viejo"]["get"]["deprecated"])  # => True
print("/interno" in doc["paths"])  # => False
```

- `responses=` documenta respuestas adicionales. Con `"model"`, FastAPI genera el esquema y lo mete en `components`. **Solo documenta**: no cambia lo que devuelve el endpoint.
- `openapi_extra` se fusiona al final sobre la operación con `deep_dict_update`. Sirve para extensiones `x-...` o para describir un cuerpo que lees a mano con `await request.body()`.
- `include_in_schema=False` quita la ruta del esquema, pero **la ruta sigue existiendo**. No es un mecanismo de seguridad.

Los tags se describen con `FastAPI(openapi_tags=[...])` y los ejemplos de un modelo, con `json_schema_extra` en su `model_config`.

## Personalizar el esquema entero

Cuando necesitas algo que el decorador no ofrece (un logo para ReDoc, quitar el 422 de todas las rutas, añadir una cabecera global), el patrón documentado es **sustituir `app.openapi`** por tu propia función, que reutiliza `get_openapi` y guarda el resultado en `app.openapi_schema`:

```python
def openapi_personalizado():
    if app.openapi_schema:
        return app.openapi_schema
    esquema = get_openapi(title="Pedidos", version="2.0.0", routes=app.routes)
    esquema["info"]["x-logo"] = {"url": "/static/logo.png"}
    for ruta in esquema["paths"].values():
        for operacion in ruta.values():
            operacion["responses"].pop("422", None)
    app.openapi_schema = esquema
    return app.openapi_schema

app.openapi = openapi_personalizado
app.openapi_schema = None  # descarta el esquema que ya se generó arriba
doc = app.openapi()
print(doc["info"]["version"], "x-logo" in doc["info"])  # => 2.0.0 True
print("422" in doc["paths"]["/pedidos/{pid}"]["get"]["responses"])  # => False
```

Funciona porque la ruta `/openapi.json` llama a `self.openapi()` en cada petición y Python busca primero el atributo de la instancia. Fíjate en la línea que vacía `app.openapi_schema`: si el esquema ya se había generado, tu función devolvería el antiguo. Por lo mismo, tu versión **se salta la invalidación automática** de la caché: las rutas añadidas después de la primera llamada no aparecerán. Y recuerda que quitar el 422 del contrato no impide que la API lo devuelva.

## Generar clientes

El uso más rentable del esquema es **generar el cliente del frontend**. En lugar de escribir a mano `fetch("/items/" + id)` y un tipo `Item` en TypeScript que se desincroniza al primer cambio, una herramienta lee `openapi.json` y genera funciones y tipos. Por ejemplo, con openapi-ts de Hey API (una herramienta de Node, no de Python):

```bash
npx @hey-api/openapi-ts -i http://localhost:8000/openapi.json -o src/client
```

La calidad del cliente depende de dos cosas que controlas tú:

1. **Los `operationId`**. Se convierten en nombres de función. `crear_item_items__item_id__post` da un `crearItemItemsItemIdPost()` difícil de usar. La solución es `generate_unique_id_function`, que se puede poner en la app, en un router o en una ruta:

    ```python
    from fastapi.routing import APIRoute

    def id_por_tag(route: APIRoute) -> str:
        return f"{route.tags[0]}-{route.name}"

    app = FastAPI(generate_unique_id_function=id_por_tag)

    @app.get("/usuarios", tags=["usuarios"])
    def listar():
        return []

    print(app.openapi()["paths"]["/usuarios"]["get"]["operationId"])  # => usuarios-listar
    ```

    Con esto, el generador agrupa por tag y produce algo como `UsuariosService.listar()`. Ojo: la función falla si una ruta no tiene tags, así que impón la convención en todos los routers.

2. **Los modelos de respuesta**. Un endpoint sin tipo de retorno ni `response_model` aparece con `"schema": {}`, y el cliente lo tipa como `unknown`. Cada endpoint sin modelo es un agujero en el contrato.

Un truco útil: guarda `openapi.json` en el repositorio y añade un test que lo compare con `app.openapi()`. Cualquier cambio en el contrato aparece como diff en la revisión, incluido el campo que una IA renombró "sin querer".

## Resumen

- OpenAPI es el contrato legible por máquinas de tu API. FastAPI lo genera (versión 3.1.0) con la misma información que usa para validar, así que no se desincroniza.
- `app.openapi()` llama a `get_openapi` y guarda el resultado en `app.openapi_schema`. `get_openapi` recoge los campos de todas las rutas, pide sus esquemas a Pydantic de una vez y construye cada operación.
- `operationId`, `summary` y `description` salen del nombre de la función, del decorador o del docstring. El 422 se añade solo si hay parámetros o cuerpo. Las `HTTPException` que lanzas no se documentan solas: decláralas con `responses=`.
- Pydantic genera el JSON Schema en modo validation (entrada) o serialization (salida). Si difieren, verás `Modelo-Input` y `Modelo-Output`; `separate_input_output_schemas=False` los une a costa de precisión.
- `/docs`, `/redoc` y `/openapi.json` son rutas normales añadidas por `setup()`. Swagger UI y ReDoc se cargan desde un CDN. `openapi_url=None` lo apaga todo.
- Para cambios globales, sustituye `app.openapi` por una función que use `get_openapi` y guarde el resultado. Quitar algo del esquema no cambia el comportamiento.
- Para generar buenos clientes: `generate_unique_id_function` con nombres limpios y modelos de respuesta en todos los endpoints.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un endpoint hace `raise HTTPException(status_code=404)` si no encuentra el recurso, pero el 404 no aparece en `/docs`. ¿Por qué? ¿Y por qué sí aparece el 422 sin que hagas nada?</summary>

FastAPI genera el esquema **sin ejecutar** tus endpoints: solo mira la firma, el decorador y los modelos. Un `raise` dentro del cuerpo de la función es invisible para él. El 422, en cambio, lo produce el propio FastAPI cuando falla la validación de los parámetros o del cuerpo, que sí conoce por la firma; por eso `get_openapi_path` lo añade a cualquier ruta que tenga parámetros o cuerpo (salvo que ya hayas declarado un `422`, un `4XX` o un `default`).

Para documentar el 404, declara la respuesta:

```py
@app.get("/items/{iid}", responses={404: {"model": Error, "description": "No existe"}})
```

Recuerda que eso solo documenta: sigues necesitando el `raise`.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una función para `generate_unique_id_function` que produzca ids en camelCase a partir del nombre del endpoint (`leer_pedido` → `leerPedido`) y compruébala.</summary>

La función recibe la `APIRoute` y tiene que devolver un texto único. El nombre de la función está en `route.name`:

```python
def camel(route: APIRoute) -> str:
    primera, *resto = route.name.split("_")
    return primera + "".join(p.capitalize() for p in resto)

app = FastAPI(generate_unique_id_function=camel)

@app.get("/pedidos/{pid}")
def leer_pedido(pid: int):
    return {"id": pid}

@app.delete("/pedidos/{pid}")
def borrar_pedido(pid: int):
    return None

ids = [op["operationId"] for ruta in app.openapi()["paths"].values() for op in ruta.values()]
print(ids)  # => ['leerPedido', 'borrarPedido']
```

El riesgo es la unicidad: si dos routers tienen una función `listar`, los ids chocan y FastAPI avisa con `Duplicate Operation ID`. Por eso el ejemplo de la documentación oficial combina el tag con el nombre.
</details>

<details class="ej" markdown="1">
<summary>3. Tu equipo de frontend dice que el cliente generado ha cambiado de `Usuario` a `Usuario-Output` tras añadir un `computed_field` al modelo, y les ha roto los imports. ¿Qué ha pasado y qué opciones tienes?</summary>

Antes, el modelo `Usuario` tenía el mismo esquema al entrar y al salir, así que FastAPI lo publicaba una sola vez con su nombre. El `computed_field` hace que el esquema de serialización tenga un campo más (y obligatorio) que el de validación. Como el modelo se usa a la vez como cuerpo y como respuesta, FastAPI publica los dos: `Usuario-Input` y `Usuario-Output`.

Opciones, de mejor a peor:

1. **Separar los modelos** (`UsuarioCrear` para entrar, `Usuario` para salir), como se recomienda en el capítulo 11: nombres estables y más seguridad.
2. Aceptar los sufijos y adaptar el frontend: el esquema es más preciso.
3. `separate_input_output_schemas=False`: vuelve `Usuario`, pero el contrato deja de decir que el campo calculado siempre viene.

Un test que compare el `openapi.json` guardado con `app.openapi()` habría mostrado el cambio en la revisión.
</details>
