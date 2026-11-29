# De la firma a los parámetros

En Flask o en Django, sacas los datos de la petición a mano: `request.args.get("page")`, `request.headers["X-Token"]`, y luego conviertes y validas tú. En FastAPI escribes `def listar(page: int = 1, x_token: Annotated[str, Header()])` y la función recibe los valores ya extraídos, convertidos y validados. No hay magia: hay una función, `analyze_param`, que mira cada parámetro de tu firma y decide de qué parte de la petición sale, y otra, `request_params_to_args`, que en cada petición va a buscarlo.

En este capítulo vas a ver las reglas exactas con las que FastAPI 0.165 clasifica cada argumento, qué son de verdad `Query`, `Path` y compañía, los alias, las listas, los modelos de parámetros y el `Dependant` interno. Podrás predecir de dónde sale cada argumento y reconocer algunos bugs silenciosos típicos del código generado por IA.

## Las reglas de clasificación

Como viste en el capítulo 7, al registrar una ruta FastAPI llama a `get_dependant`, que lee la firma con `inspect.signature` y llama a `analyze_param` (`fastapi/dependencies/utils.py`) para cada parámetro. Las reglas, en el orden en que se aplican en la 0.165, son:

1. Si la anotación es `Annotated[T, ...]` y entre los metadatos hay un marcador de FastAPI (`Query()`, `Path()`, `Header()`, `Cookie()`, `Body()`, `Form()`, `File()` o `Depends()`), manda ese marcador.
2. Si el **valor por defecto** es un marcador (el estilo antiguo, `q: str = Query(None)`), manda ese.
3. Si el tipo es `Request`, `WebSocket`, `HTTPConnection`, `Response`, `BackgroundTasks` o `SecurityScopes`, no es un parámetro: FastAPI inyecta el objeto (lo hace `add_non_field_param_to_dependency`).
4. Si no hay marcador, se **infiere**:
   - si el nombre aparece en el path de la ruta (`{item_id}`), es **path**;
   - si el tipo es `UploadFile` (o una lista de ellos), es **file**;
   - si el tipo **no es escalar** (un modelo de Pydantic, una lista, un diccionario…), es **body**;
   - en cualquier otro caso, es **query**.

Puedes ver el resultado en el `dependant` de la ruta:

```python
from typing import Annotated
from fastapi import FastAPI, Header, Request
from fastapi.testclient import TestClient
from pydantic import BaseModel

class Item(BaseModel):
    name: str

app = FastAPI()

@app.post("/items/{item_id}")
def crear(
    item_id: int,
    request: Request,
    item: Item,
    user_agent: Annotated[str | None, Header()] = None,
    q: str | None = None,
):
    return {"item_id": item_id, "q": q, "item": item.name}

d = app.routes[-1].dependant
print([p.name for p in d.path_params], [p.name for p in d.query_params])  # => ['item_id'] ['q']
print([p.name for p in d.header_params], [p.name for p in d.body_params])  # => ['user_agent'] ['item']
print(d.request_param_name)  # => request
```

El nombre conecta con el path: `get_path_param_names` saca los nombres entre llaves del `path_format`. Si escribes `{itemid}` en la ruta e `item_id` en la función, `item_id` pasa a ser un parámetro de **query** obligatorio y todo da 422.

## La trampa de las listas

La regla 4 tiene una consecuencia que pilla a todo el mundo: `list[str]` **no es escalar**, así que sin marcador va al cuerpo, no a la query.

```python
trampa = FastAPI()

@trampa.get("/buscar")
def buscar(tags: list[str] = []):
    return {"tags": tags}

ct = TestClient(trampa)
print(ct.get("/buscar?tags=python&tags=api").json())  # => {'tags': []}
print([p.name for p in trampa.routes[-1].dependant.body_params])  # => ['tags']
```

No hay error: `tags` tiene valor por defecto, el `GET` no lleva cuerpo y la query se ignora en silencio. Regla práctica: **cualquier lista en la query lleva `Query()` explícito**. (El `[]` por defecto no causa el problema clásico de los mutables del capítulo 4 de *Python por dentro*: FastAPI lo copia con `deepcopy` antes de usarlo.)

## Qué son `Query`, `Path`, `Header` y `Cookie`

`fastapi.Query` es una función (`fastapi/param_functions.py`) que devuelve una instancia de la clase `fastapi.params.Query`. Esa clase hereda de `fastapi.params.Param`, que hereda de `pydantic.fields.FieldInfo`: el mismo objeto que crea `Field()` en un modelo de Pydantic, más un atributo de clase `in_` que dice de dónde sale el valor.

```python
from fastapi import Query, Path

marcador = Query(max_length=50)
print([c.__name__ for c in type(marcador).__mro__[:3]])  # => ['Query', 'Param', 'FieldInfo']
print(type(marcador).in_)  # => ParamTypes.query
print(type(Path()).in_.value)  # => path
```

Por eso aceptan los mismos argumentos de validación que `Field`: `gt`, `ge`, `lt`, `le`, `min_length`, `max_length`, `pattern`, `strict`, `validate_default`, `examples`, `deprecated`, `include_in_schema`… En la 0.154 se añadieron opciones de validación de Pydantic como `union_mode` y `fail_fast`, y en la 0.155 desapareció el `**extra` que aceptaba argumentos desconocidos: ahora un argumento que no existe lanza `TypeError`, y para añadir claves al JSON Schema se usa `json_schema_extra={...}`.

Con esa información, `analyze_param` crea un `ModelField`: un envoltorio interno de FastAPI sobre un `TypeAdapter` de Pydantic (capítulo 10) que sabe validar un valor suelto con el tipo y las restricciones del parámetro.

### `Annotated` frente al valor por defecto

Las dos formas funcionan, pero se recomienda `Annotated`: la firma sigue siendo Python normal (el valor por defecto de `page: Annotated[int, Query(ge=1)] = 1` es `1`, así que puedes llamar a la función en un test), y el tipo se puede definir una vez y reutilizar. El valor por defecto va en `=`; `Query(default=...)` dentro de `Annotated` es un `AssertionError` al arrancar (capítulo 7).

```python
Pagina = Annotated[int, Query(ge=1, description="Página, empezando en 1")]

reutil = FastAPI()

@reutil.get("/pedidos")
def pedidos(page: Pagina = 1):
    return {"page": page}

cr = TestClient(reutil)
print(cr.get("/pedidos?page=3").json())  # => {'page': 3}
print(cr.get("/pedidos?page=0").json()["detail"][0]["msg"])  # => Input should be greater than or equal to 1
```

Si pones dos marcadores en el mismo `Annotated`, gana el último (`fastapi_specific_annotations[-1]` en el código). No lo hagas: es una fuente de confusión, no una funcionalidad.

## Alias y `convert_underscores`

El nombre de un parámetro de Python no siempre puede coincidir con el de HTTP. Una query `item-query` no es un identificador válido, y las cabeceras usan guiones. Para eso están los alias:

```python
alias = FastAPI()

@alias.get("/a")
def con_alias(item_query: Annotated[str, Query(alias="item-query")]):
    return item_query

ca = TestClient(alias)
print(ca.get("/a?item-query=x").json())  # => x
print(ca.get("/a?item_query=x").json()["detail"][0]["loc"])  # => ['query', 'item-query']
```

Con alias, **solo** vale el alias: el nombre de Python deja de aceptarse.

Las cabeceras tienen una regla automática. `Header` tiene un argumento propio, `convert_underscores=True` por defecto: si no hay alias, `analyze_param` construye uno cambiando `_` por `-`. Así, `x_request_id` busca la cabecera `x-request-id`. Como Starlette guarda las cabeceras en minúsculas y las busca sin distinguir mayúsculas, `X-Request-ID` también encaja:

```python
cabeceras = FastAPI()

@cabeceras.get("/h")
def leer_cabeceras(
    x_request_id: Annotated[str | None, Header()] = None,
    x_token: Annotated[str | None, Header(convert_underscores=False)] = None,
):
    return {"rid": x_request_id, "tok": x_token}

ch = TestClient(cabeceras)
print(ch.get("/h", headers={"X-Request-ID": "abc", "x_token": "t"}).json())  # => {'rid': 'abc', 'tok': 't'}
```

`convert_underscores=False` existe, pero casi nunca es buena idea: muchos proxies descartan las cabeceras con guion bajo (nginx lo hace por defecto, con `underscores_in_headers off`), así que funcionará en local y fallará en producción. Las cookies (`Cookie()`) usan el nombre tal cual, sin conversión.

## Listas en la query

Una query string puede repetir claves: `?tag=a&tag=b`. Starlette la guarda en un `QueryParams`, que es un `ImmutableMultiDict`: `get("tag")` devuelve el último valor y `getlist("tag")` todos. FastAPI decide cuál usar en `_get_multidict_value`: si la anotación del parámetro es una secuencia, llama a `getlist`; si no, a `get`. Luego valida la lista entera con Pydantic, así que los errores señalan el índice:

```python
listas = FastAPI()

@listas.get("/l")
def leer_listas(
    tags: Annotated[list[str], Query()] = [],
    ids: Annotated[list[int] | None, Query(alias="id")] = None,
):
    return {"tags": tags, "ids": ids}

cl = TestClient(listas)
print(cl.get("/l?tags=a&tags=b&id=1&id=2").json())  # => {'tags': ['a', 'b'], 'ids': [1, 2]}
print(cl.get("/l?tags=a,b").json())  # => {'tags': ['a,b'], 'ids': None}
print(cl.get("/l?id=x").json()["detail"][0]["loc"])  # => ['query', 'id', 0]
```

`?tags=a,b` es **una** cadena con una coma: FastAPI no parte por comas, así que si tu frontend envía listas así, cambia el cliente o separa tú con un validador. Y el alias en singular (`id`) con nombre en plural (`ids`) deja la URL natural y el código legible.

## Modelos de parámetros

Cuando una ruta tiene muchos parámetros de query (paginación, filtros, orden), la firma se vuelve ilegible y repites lo mismo en varias rutas. Desde la 0.115 puedes agruparlos en un modelo de Pydantic marcado con `Query()` (con `Form()` desde la 0.113, y también con `Header()` y `Cookie()`):

```python
from typing import Literal
from pydantic import Field

class Filtros(BaseModel):
    model_config = {"extra": "forbid"}
    limit: int = Field(10, gt=0, le=100)
    offset: int = Field(0, ge=0)
    order_by: Literal["created_at", "updated_at"] = "created_at"
    tags: list[str] = []

modelos = FastAPI()

@modelos.get("/items")
def listar(filtros: Annotated[Filtros, Query()]):
    return filtros.model_dump()

cm = TestClient(modelos)
print(cm.get("/items?limit=5&tags=a&tags=b").json())  # => {'limit': 5, 'offset': 0, 'order_by': 'created_at', 'tags': ['a', 'b']}
errores = cm.get("/items?limit=500&tokn=1").json()["detail"]
print([(e["loc"], e["type"]) for e in errores])  # => [(['query', 'limit'], 'less_than_equal'), (['query', 'tokn'], 'extra_forbidden')]
```

Por dentro, el modelo es **un** parámetro de query en el `dependant`, pero `request_params_to_args` lo detecta (`_get_param_model`) y llama a `_request_param_model_to_args`: extrae cada campo con las reglas de siempre (listas incluidas), añade el resto de claves como "extras" y valida el diccionario con el modelo. Con `extra="forbid"`, el `tokn` mal escrito da error en lugar de ignorarse. En OpenAPI, cada campo aparece como un parámetro separado.

Con `Header()`, cada campo aplica `convert_underscores`, y desde la 0.152 los errores señalan el nombre HTTP de la cabecera:

```python
class Cabeceras(BaseModel):
    x_request_id: str

hmod = FastAPI()

@hmod.get("/c")
def con_modelo(h: Annotated[Cabeceras, Header()]):
    return h.x_request_id

chm = TestClient(hmod)
print(chm.get("/c", headers={"X-Request-Id": "r1"}).json())  # => r1
print(chm.get("/c").json()["detail"][0]["loc"])  # => ['header', 'x-request-id']
```

## Valores por defecto y `validate_default`

¿Se valida el valor por defecto? En Pydantic, no, salvo que pidas `validate_default=True`. Hasta la 0.147, FastAPI no seguía esa regla de forma coherente para los parámetros. Desde la 0.148, sí: si el parámetro no llega en la petición, `_validate_value_with_model_field` devuelve una copia del valor por defecto **sin validarlo**, salvo que el marcador lleve `validate_default=True`.

```python
defectos = FastAPI()

@defectos.get("/v")
def con_defecto(
    n: Annotated[int, Query(ge=10)] = 1,
    m: Annotated[int, Query(ge=10, validate_default=True)] = 50,
):
    return {"n": n, "m": m}

@defectos.get("/v2")
def defecto_invalido(m: Annotated[int, Query(ge=10, validate_default=True)] = 1):
    return m

cd = TestClient(defectos)
print(cd.get("/v").json())  # => {'n': 1, 'm': 50}
print(cd.get("/v2").json()["detail"][0]["type"])  # => greater_than_equal
```

`n` vale `1` aunque incumple `ge=10`: tu valor por defecto es responsabilidad tuya. Esto importa si tienes validadores con efectos (normalizar, convertir): no se ejecutarán sobre el valor por defecto a menos que lo pidas. En modelos de parámetros, además, un campo que toma su valor por defecto ya no cuenta como "enviado", así que `model_dump(exclude_unset=True)` lo excluye, como en Pydantic normal.

## El `Dependant` por dentro

Todo lo anterior acaba en un objeto: `fastapi.dependencies.models.Dependant`, un dataclass con una lista por origen (`path_params`, `query_params`, `header_params`, `cookie_params`, `body_params`), la lista de sub-dependencias (`dependencies`, cada una otro `Dependant`), la función a llamar (`call`) y los nombres de los parámetros especiales (`request_param_name`, `response_param_name`, `background_tasks_param_name`…). Es un detalle interno, pero es el mapa que usa FastAPI en cada petición.

En cada petición, `solve_dependencies` primero resuelve las sub-dependencias (capítulo 12) y luego hace, en este orden:

```py
path_values, path_errors = request_params_to_args(dependant.path_params, request.path_params)
query_values, query_errors = request_params_to_args(dependant.query_params, request.query_params)
header_values, header_errors = request_params_to_args(dependant.header_params, request.headers)
cookie_values, cookie_errors = request_params_to_args(dependant.cookie_params, request.cookies)
# ... y después el cuerpo con request_body_to_args (capítulo 9)
```

Cada llamada devuelve un diccionario de valores validados y una lista de errores. Los valores se juntan en un único diccionario y, si no hay ningún error, tu función se llama con `call(**values)`. Si hay errores, **no** se llama: se acumulan todos y se lanza un `RequestValidationError`, que acaba en un 422 (capítulo 10). Por eso un 422 te enseña a la vez los errores del path, de la query y de las cabeceras:

```python
varios = FastAPI()

@varios.get("/p/{pid}")
def varios_errores(
    pid: Annotated[int, Path(ge=1)],
    x_tenant: Annotated[str, Header()],
    limit: Annotated[int, Query(le=100)] = 10,
):
    return pid

cv = TestClient(varios)
detalle = cv.get("/p/0?limit=500").json()["detail"]
print([e["loc"] for e in detalle])  # => [['path', 'pid'], ['query', 'limit'], ['header', 'x-tenant']]
```

La garantía es útil: dentro del endpoint, todos los argumentos tienen el tipo anotado y cumplen sus restricciones.

## Resumen

- `analyze_param` decide el origen de cada parámetro al registrar la ruta: marcador en `Annotated`, marcador como valor por defecto, tipos especiales (`Request`, `Response`…) y, si no, inferencia.
- La inferencia: nombre en el path → path; `UploadFile` → file; tipo no escalar (modelo, lista, dict) → body; el resto → query.
- `list[str]` sin `Query()` va al cuerpo, y en un `GET` se queda en su valor por defecto en silencio. Las listas de query siempre con `Query()`.
- `Query`, `Path`, `Header` y `Cookie` son `FieldInfo` de Pydantic con un `in_`. Admiten las mismas restricciones que `Field`; desde la 0.155, nada de `**extra`: usa `json_schema_extra`.
- Con `Annotated`, el valor por defecto va en `=`. Con alias, solo vale el alias. `Header` convierte `_` en `-`; no desactives la conversión.
- Las listas de query se leen con `getlist` a partir de claves repetidas; `a,b` es una sola cadena.
- Los modelos de parámetros agrupan query, cabeceras, cookies o formularios; con `extra="forbid"` detectan claves desconocidas.
- Desde la 0.148, los valores por defecto no se validan salvo con `validate_default=True`.
- El `Dependant` guarda los parámetros por origen; `solve_dependencies` los extrae con `request_params_to_args`, acumula todos los errores y solo llama a tu función si no hay ninguno.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Sin ejecutarlo, di de dónde sale cada parámetro: <code>@app.put("/users/{user_id}")</code> con <code>def f(user_id: str, user: User, notify: bool = False, roles: list[str] = [], x_api_key: Annotated[str, Header()] = "", response: Response = None)</code>.</summary>

- `user_id`: **path**, porque su nombre está entre llaves en la ruta.
- `user`: **body**, porque un modelo de Pydantic no es escalar.
- `notify`: **query**, porque `bool` es escalar y no hay marcador.
- `roles`: **body**, porque `list[str]` no es escalar. Probablemente era una query y es un bug: con dos parámetros de cuerpo, FastAPI espera un JSON `{"user": {...}, "roles": [...]}` (capítulo 9), así que también cambia la forma del cuerpo de `user`.
- `x_api_key`: **header** `x-api-key`, por `Header()` y `convert_underscores`.
- `response`: no es un parámetro; FastAPI inyecta el objeto `Response` (capítulo 11).
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un endpoint <code>GET /productos</code> con un modelo de parámetros que acepte <code>min_precio</code> y <code>max_precio</code> (decimales, mayores o iguales que 0) y <code>categoria</code> repetible, que rechace claves desconocidas y que dé error si <code>min_precio</code> es mayor que <code>max_precio</code>.</summary>

La restricción entre campos se hace con un `model_validator` del modelo; FastAPI lo ejecuta porque valida el diccionario de la query con el modelo entero:

```python
from typing import Annotated
from fastapi import FastAPI, Query
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field, model_validator

class FiltroProductos(BaseModel):
    model_config = {"extra": "forbid"}
    min_precio: float = Field(0, ge=0)
    max_precio: float | None = Field(None, ge=0)
    categoria: list[str] = []

    @model_validator(mode="after")
    def rango_valido(self):
        if self.max_precio is not None and self.min_precio > self.max_precio:
            raise ValueError("min_precio no puede ser mayor que max_precio")
        return self

tienda = FastAPI()

@tienda.get("/productos")
def productos(f: Annotated[FiltroProductos, Query()]):
    return f.model_dump()

c = TestClient(tienda)
print(c.get("/productos?categoria=libros&categoria=cine&max_precio=20").json())  # => {'min_precio': 0, 'max_precio': 20.0, 'categoria': ['libros', 'cine']}
print(c.get("/productos?min_precio=30&max_precio=20").json()["detail"][0]["msg"])  # => Value error, min_precio no puede ser mayor que max_precio
print(c.get("/productos?categoira=x").json()["detail"][0]["type"])  # => extra_forbidden
```

Fíjate en el `'min_precio': 0` (entero, no `0.0`): como no llegó en la petición, se usa el valor por defecto **sin validar**, tal cual lo escribiste. Si quieres `0.0`, escribe `Field(0.0, ge=0)` o activa `validate_default=True`.
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero pega este endpoint generado por IA: <code>@app.get("/search") def search(q: str, filters: dict = {}, page: int = 1)</code>. Los tests de integración pasan, pero el frontend se queja de que los filtros "no hacen nada". ¿Qué pasa?</summary>

`dict` no es escalar, así que `filters` se clasifica como **body**. Es un `GET`, el navegador no envía cuerpo, y como `filters` tiene valor por defecto, FastAPI usa `{}` sin quejarse. El frontend manda `?filters=...` o `?color=rojo` y esas claves se ignoran. Los tests pasaban porque probablemente solo comprobaban el código 200.

La solución depende de qué quería el frontend:

- Si son filtros conocidos, un modelo de parámetros con `Annotated[Filtros, Query()]` y `extra="forbid"`, para que una clave mal escrita dé 422 en lugar de ignorarse.
- Si son filtros arbitrarios, recibir `request: Request` y leer `request.query_params` a mano, validando lo que haga falta.

En `/docs` se habría visto: `filters` aparecía como cuerpo de un `GET`.
</details>
