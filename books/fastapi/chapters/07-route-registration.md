# Cómo se registra una ruta

Escribes `@app.get("/items/{item_id}")` encima de una función y, a partir de ese momento, una petición `GET /items/42` acaba llamándola con `item_id=42` ya convertido a entero. Entre esas dos cosas hay bastante maquinaria que se ejecuta **al importar el módulo**, no al recibir la petición: FastAPI lee la firma de tu función, compila la ruta a una expresión regular, decide de dónde sale cada argumento y prepara la función ASGI que atenderá la petición. Cuando llega el tráfico, todo eso ya está hecho.

En este capítulo vas a seguir ese camino en `fastapi/routing.py` (FastAPI 0.165): qué hace el decorador, qué guarda un `APIRoute`, cómo se elige la ruta, por qué importa el orden y cómo funciona el **árbol de routers** de la 0.137. Al terminar entenderás de dónde salen algunos 404, 405 y 307 misteriosos.

## El decorador no envuelve tu función

Lo primero que sorprende al leer el código es que `@app.get` **no envuelve** tu función. Es un decorador con parámetros (capítulo 11 de *Python por dentro*): `app.get(...)` devuelve un decorador, y ese decorador registra la función y la devuelve tal cual. La cadena de llamadas en la 0.165 es:

1. `FastAPI.get(path, ...)` delega en `self.router.get(...)`; `app.router` es un `APIRouter`.
2. `APIRouter.get(...)` llama a `self.api_route(path, methods=["GET"], ...)`.
3. `api_route` define un `decorator(func)` que llama a `self.add_api_route(path, func, ...)` y hace `return func`.
4. `add_api_route` mezcla las opciones del router (prefijo, tags, dependencias, respuestas, límites…) con las de la ruta, crea un `APIRoute` (o la clase indicada en `route_class`) y lo añade a `self.routes`.

```python
from fastapi import FastAPI
from fastapi.routing import APIRoute

app = FastAPI()

def leer_item(item_id: int):
    return {"id": item_id}

decorada = app.get("/items/{item_id}")(leer_item)
print(decorada is leer_item)  # => True
print(type(app.routes[-1]).__name__)  # => APIRoute
print(isinstance(app.routes[-1], APIRoute))  # => True
```

Puedes seguir llamando a tu función directamente en un test unitario, porque es exactamente la que escribiste. Y para registrar rutas sin decoradores, `app.add_api_route(path, func, methods=[...])` hace lo mismo. Mira qué hay en `app.routes`:

```python
print([r.path for r in app.routes])  # => ['/openapi.json', '/docs', '/docs/oauth2-redirect', '/redoc', '/items/{item_id}']
```

Las cuatro primeras son `Route` de Starlette que `FastAPI.setup()` añade para OpenAPI y la documentación (capítulo 16).

## Qué guarda un `APIRoute`

`APIRoute` hereda de `starlette.routing.Route` (capítulo 5). En la 0.165, su constructor llama a una función interna, `_populate_api_route_state`, que calcula todo lo que hará falta en cada petición:

- `path_regex`, `path_format` y `param_convertors`, con `compile_path` de Starlette.
- `methods` (`{"GET"}` si no se indica), `name` y `unique_id`, el `operationId` de OpenAPI.
- `dependant`: los parámetros clasificados (capítulo 8) y las dependencias (capítulo 12).
- `body_field` (capítulo 9) y `response_field` (capítulo 11).

Al final construye `self.app = request_response(self.get_route_handler())`, envuelta en un limitador si hay `max_body_size` (capítulo 9). Esa corrutina es la que, en cada petición, lee el cuerpo, resuelve dependencias, llama a tu función y serializa la respuesta.

```python
ruta = app.routes[-1]
print(ruta.path_regex.pattern)  # => ^/items/(?P<item_id>[^/]+)$
print(ruta.path_format, ruta.methods, ruta.name)  # => /items/{item_id} {'GET'} leer_item
print(ruta.unique_id)  # => leer_item_items__item_id__get
print([p.name for p in ruta.dependant.path_params])  # => ['item_id']
```

El `unique_id` sale de `generate_unique_id` (`fastapi/utils.py`): nombre de la función más `path_format` y método, con lo que no sea carácter de palabra cambiado por `_`. Es el nombre que verás en los clientes generados (capítulo 16).

La regex usa `[^/]+`: un parámetro normal no puede contener una barra. Lo decide el **convertidor** de Starlette: `str` (por defecto), `int`, `float`, `uuid` o `path`, que acepta barras:

```python
from fastapi.testclient import TestClient

@app.get("/files/{file_path:path}")
def leer_fichero(file_path: str):
    return file_path

cliente = TestClient(app)
print(cliente.get("/files/docs/2026/informe.pdf").json())  # => docs/2026/informe.pdf
print(app.routes[-1].path_format)  # => /files/{file_path}
```

!!! nota "API pública frente a detalle interno"
    `APIRoute`, `path`, `methods`, `name`, `endpoint` y `add_api_route` son API pública. `dependant`, `body_field`, `_populate_api_route_state` o `_IncludedRouter` son detalles internos que pueden cambiar en cualquier versión.

## La firma se lee una sola vez, al importar

Para construir el `dependant`, `APIRoute` llama a `get_dependant` (`fastapi/dependencies/utils.py`), que a su vez usa `get_typed_signature`. Esta función hace `inspect.signature(call, eval_str=True)`, resuelve las anotaciones escritas como texto (por ejemplo, con `from __future__ import annotations`) usando las globales del módulo de tu función, y recorre los parámetros uno a uno. El capítulo 8 entra en cómo se clasifica cada parámetro; aquí importa **cuándo** ocurre: al ejecutar el decorador, es decir, al importar el módulo.

Por eso muchos errores de declaración saltan al arrancar, antes de recibir ninguna petición:

```python
from typing import Annotated
from fastapi import Query

otra = FastAPI()
try:
    @otra.get("/buscar")
    def buscar(q: Annotated[str, Query(default="x")]):
        return q
except AssertionError as error:
    print(error)  # => `Query` default value cannot be set in `Annotated` for 'q'. Set the default value with `=` instead.
```

Es un `assert` dentro de `analyze_param`. Y hay una ventaja: el coste de analizar firmas, construir modelos de Pydantic y compilar expresiones regulares se paga **una vez**, en el arranque, no en cada petición.

## Cómo se elige la ruta: `Match`

Tras la pila de middleware (capítulo 5), la petición llega a `app.router`. `APIRouter.app` recorre `self.routes` en orden y pregunta a cada una `route.matches(scope)`, que devuelve un `Match` y lo que hay que añadir al `scope`:

- `Match.FULL`: coinciden la ruta y el método. Se usa **la primera** que coincida y se deja de buscar.
- `Match.PARTIAL`: coincide la ruta pero no el método. Se recuerda la primera y se sigue buscando por si alguna más abajo coincide del todo.
- `Match.NONE`: no coincide la ruta.

Puedes llamar a `matches` a mano con un `scope` mínimo (capítulo 3):

```python
ruta_item = app.routes[4]
scope = {"type": "http", "path": "/items/42", "method": "GET", "root_path": ""}
coincidencia, hijo = ruta_item.matches(scope)
print(coincidencia, hijo["path_params"])  # => Match.FULL {'item_id': '42'}
print(ruta_item.matches({**scope, "method": "DELETE"})[0])  # => Match.PARTIAL
print(ruta_item.matches({**scope, "path": "/otra"})[0])  # => Match.NONE
```

`path_params` contiene `'42'`, una cadena: el paso a `int` lo hace después Pydantic (capítulo 10).

Si al terminar el recorrido solo hubo un `PARTIAL`, se ejecuta esa ruta y es ella quien responde **405 Method Not Allowed** con la cabecera `Allow`. Si no hubo nada, el router responde **404**:

```python
r = cliente.delete("/items/1")
print(r.status_code, r.headers["allow"])  # => 405 GET
print(cliente.get("/nada").json())  # => {'detail': 'Not Found'}
print(cliente.head("/items/1").status_code)  # => 405
```

Ojo con el último: una `Route` de Starlette con `GET` añade `HEAD`, pero un `APIRoute` no. Si un balanceador comprueba la salud con `HEAD`, usa `@app.api_route("/health", methods=["GET", "HEAD"])`.

## Por qué el orden importa

Como gana la primera coincidencia completa, dos rutas que encajan con la misma URL compiten, y gana la que se registró antes. El caso clásico:

```python
orden = FastAPI()

@orden.get("/users/{user_id}")
def usuario_por_id(user_id: int):
    return {"id": user_id}

@orden.get("/users/me")
def usuario_actual():
    return {"me": True}

r = TestClient(orden).get("/users/me")
print(r.status_code, r.json()["detail"][0]["type"])  # => 422 int_parsing
```

`/users/me` encaja con `^/users/(?P<user_id>[^/]+)$`, gana la primera ruta y la validación falla. El router **no** prueba la siguiente: elegir ruta y validar son fases separadas. La solución es declarar las rutas fijas antes que las parametrizadas o restringir el parámetro con un convertidor:

```python
orden2 = FastAPI()

@orden2.get("/users/{user_id:int}")
def usuario_por_id2(user_id: int):
    return {"id": user_id}

@orden2.get("/users/me")
def usuario_actual2():
    return {"me": True}

c2 = TestClient(orden2)
print(c2.get("/users/me").json(), c2.get("/users/7").json())  # => {'me': True} {'id': 7}
```

La segunda es más robusta cuando las rutas vienen de módulos distintos y el orden depende de cómo se incluyen los routers.

## El árbol de routers (0.137)

Hasta la 0.136, `app.include_router(router)` **copiaba** cada ruta: recreaba cada `APIRoute` con el prefijo, los tags y las dependencias combinados y la añadía a una única lista plana. Las rutas que añadías al router después de incluirlo no aparecían.

Desde la 0.137, `include_router` ya no copia nada. Guarda en `self.routes` un nodo interno, `_IncludedRouter`, con una referencia al router original y un `_RouterIncludeContext` con lo que aporta esa inclusión (prefijo, tags, dependencias, respuestas, límites…). Si ese router incluye otros, el resultado es un **árbol**:

```python
from fastapi import APIRouter

usuarios = APIRouter(prefix="/users", tags=["users"])
arbol = FastAPI()
arbol.include_router(usuarios, prefix="/v1")

@usuarios.get("/{uid}")
def un_usuario(uid: int):
    return {"uid": uid}

print([type(r).__name__ for r in arbol.routes][-1])  # => _IncludedRouter
print(usuarios.routes[0].path)  # => /users/{uid}
print(TestClient(arbol).get("/v1/users/3").json())  # => {'uid': 3}
```

La ruta se declaró **después** del `include_router` y funciona. El `APIRoute` original conserva `/users/{uid}`: el prefijo `/v1` se aplica a una vista calculada, un `_EffectiveRouteContext` interno con el path completo, su regex, los tags y dependencias combinados y su propia app ASGI, construido con la misma `_populate_api_route_state`.

Los contextos efectivos se construyen **la primera vez que hacen falta** y se cachean. Cada `APIRouter` lleva un contador `_routes_version` que sube al añadir rutas o incluir routers; si la suma del subárbol cambia, la caché se reconstruye bajo un `threading.Lock` (la 0.139.2 la hizo segura entre hilos).

Al despachar, `APIRouter.app` pregunta `matches(scope)` al `_IncludedRouter`, que deja una marca en `scope["fastapi"]` y delega en el router original. Este recorre sus candidatos efectivos con la regla de siempre: primer `FULL`, o primer `PARTIAL`. La ruta ganadora atiende la petición con su contexto efectivo, que lleva las dependencias y el límite de cuerpo de esa inclusión concreta.

Como el router no se copia, puedes incluir **el mismo** router varias veces con prefijos distintos, y cada inclusión tendrá su contexto:

```python
version = APIRouter()

@version.get("/ping")
def ping():
    return "pong"

multi = FastAPI()
multi.include_router(version, prefix="/v1")
multi.include_router(version, prefix="/latest")
cm = TestClient(multi)
print(cm.get("/v1/ping").json(), cm.get("/latest/ping").json(), len(version.routes))  # => pong pong 1
```

Lo que no puedes hacer es crear ciclos: incluir un router en sí mismo o en uno que ya lo incluye lanza un `AssertionError` ("Cannot include the same APIRouter instance into itself…").

## Recorrer las rutas: `iter_route_contexts`

El cambio de la 0.137 fue un *breaking change*: el código que recorría `app.routes` esperando una lista plana de `APIRoute` ya no ve las rutas incluidas. Las notas de versión lo dicen claro: `router.routes` es un detalle interno. Para esos casos, la 0.137.2 añadió `fastapi.routing.iter_route_contexts(routes)`, que recorre el árbol y devuelve un `RouteContext` por ruta, con los datos **efectivos** (path con prefijos, tags combinados…) y acceso al objeto original:

```python
from fastapi.routing import iter_route_contexts

for ctx in iter_route_contexts(arbol.routes):
    if isinstance(ctx.original_route, APIRoute):
        print(ctx.path, sorted(ctx.methods), ctx.tags)  # => /v1/users/{uid} ['GET'] ['users']
```

`RouteContext` expone `path`, `path_format`, `name`, `methods` y `endpoint`, y reenvía cualquier otro atributo al contexto efectivo. El generador de OpenAPI (`fastapi/openapi/utils.py`) la usa. Es una herramienta para casos avanzados: si dependes de ella, fija la versión de FastAPI.

## Prefijos, tags y lo que se hereda

Las opciones de un `APIRouter` y de `include_router` se combinan siguiendo reglas concretas, que puedes leer en `_RouterIncludeContext.for_include` y `combine`:

- **Prefijo**: se concatenan, del padre al hijo. Un prefijo tiene que empezar por `/` y no acabar en `/`; si no, `assert` al arrancar.
- **Tags, dependencias y callbacks**: se concatenan, primero los del padre.
- **`responses`**: se mezclan como diccionarios; gana el más específico.
- **`deprecated`**: basta con que uno lo diga.
- **`include_in_schema`**: tienen que decirlo todos; un `False` en cualquier nivel oculta la ruta.
- **`max_body_size`**: gana el límite configurado más específico (ruta, luego router, luego app).

```python
interno = APIRouter(prefix="/admin", tags=["admin"], deprecated=True)

@interno.get("/stats", tags=["stats"])
def stats():
    return {}

app_tags = FastAPI()
app_tags.include_router(interno, prefix="/api", tags=["interno"])
op = TestClient(app_tags).get("/openapi.json").json()["paths"]["/api/admin/stats"]["get"]
print(op["tags"], op["deprecated"])  # => ['interno', 'admin', 'stats'] True
```

Hay una comprobación más: si incluyes un router **sin** prefijo y alguna de sus rutas tiene path vacío (`@router.get("")`), `include_router` lanza `FastAPIError: Prefix and path cannot be both empty`. Una ruta vacía solo tiene sentido si alguien le pone delante un prefijo.

## `redirect_slashes`: el 307 que no pediste

Cuando el router no encuentra nada, antes de responder 404 prueba otra cosa. Si `redirect_slashes` está activo (lo está por defecto) y el path no es `/`, construye un `scope` alternativo quitando la barra final o añadiéndola, y vuelve a recorrer las rutas. Si alguna coincide, responde con una redirección **307** a esa URL:

```python
r = cliente.get("/items/5/", follow_redirects=False)
print(r.status_code, r.headers["location"])  # => 307 http://testserver/items/5

sin_redir = FastAPI(redirect_slashes=False)

@sin_redir.get("/a")
def ruta_a():
    return 1

print(TestClient(sin_redir).get("/a/").status_code)  # => 404
```

Es un 307 y no un 301 porque 307 obliga a repetir **el mismo método con el mismo cuerpo**. Aun así, cuesta una ida y vuelta extra, y la URL de `Location` se construye con el esquema y el host que ve la app: detrás de un proxy que termina TLS mal configurado, apunta a `http://` (capítulo 26). Lo práctico es ser coherente con las barras y que los clientes llamen a la URL exacta; `redirect_slashes=False` convierte esos casos en 404 claros.

## Resumen

- `@app.get(...)` registra y devuelve tu función sin envolverla: `FastAPI.get` → `APIRouter.get` → `api_route` → `add_api_route` → `APIRoute(...)`.
- `APIRoute` hace el trabajo caro al importar: regex del path, firma con `get_typed_signature`, `dependant`, campos de cuerpo y respuesta y su app ASGI. Los errores de declaración saltan al arrancar.
- El router recorre las rutas en orden. Gana el primer `Match.FULL`; un `PARTIAL` sin `FULL` da 405, y nada da 404. Validar va después de elegir: un 422 no hace que se pruebe otra ruta.
- Declara las rutas fijas antes que las parametrizadas o usa convertidores (`{id:int}`).
- Desde la 0.137, `include_router` guarda un árbol (`_IncludedRouter` con su contexto) en lugar de copiar rutas. Las rutas añadidas después funcionan y un router se puede incluir varias veces.
- `router.routes` ya no es una lista plana: para recorrer todas las rutas con sus datos efectivos, usa `iter_route_contexts()`.
- Prefijos, tags y dependencias se concatenan del padre al hijo; `include_in_schema` exige todos, `deprecated` basta con uno.
- `redirect_slashes` responde 307 hacia la ruta con o sin barra final; cuesta una petición extra.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una API tiene <code>GET /orders/{order_id}</code> y, más abajo en el mismo módulo, <code>GET /orders/pending</code>. ¿Qué responde <code>GET /orders/pending</code> si <code>order_id</code> es <code>int</code>? ¿Y si fuera <code>str</code>?</summary>

Con `int`, **422**: la regex `[^/]+` acepta `pending`, el router elige la primera ruta con `Match.FULL` y deja de buscar, y luego la validación falla. El router no vuelve atrás.

Con `str` es peor: responde desde la ruta equivocada con `order_id="pending"`, y probablemente acabe en un 404 de negocio difícil de entender. Declara `/orders/pending` primero o usa `{order_id:int}`.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una función <code>listar_endpoints(app)</code> que devuelva una lista ordenada de cadenas <code>"MÉTODO path"</code> con todas las rutas de tu API (sin las de documentación), incluidas las que vienen de routers anidados.</summary>

Recorrer `app.routes` no basta desde la 0.137, porque las rutas incluidas están dentro de nodos `_IncludedRouter`. Hay que usar `iter_route_contexts` y quedarse con las que son `APIRoute`:

```python
from fastapi import APIRouter, FastAPI
from fastapi.routing import APIRoute, iter_route_contexts

def listar_endpoints(app):
    resultado = []
    for ctx in iter_route_contexts(app.routes):
        if isinstance(ctx.original_route, APIRoute):
            for metodo in ctx.methods:
                resultado.append(f"{metodo} {ctx.path}")
    return sorted(resultado)

pedidos = APIRouter(prefix="/orders")
lineas = APIRouter(prefix="/{order_id}/lines")
pedidos.include_router(lineas)

@pedidos.post("")
def crear_pedido():
    return {}

@lineas.get("")
def ver_lineas(order_id: int):
    return []

api = FastAPI()
api.include_router(pedidos, prefix="/api")
print(listar_endpoints(api))  # => ['GET /api/orders/{order_id}/lines', 'POST /api/orders']
```

Las rutas de documentación quedan fuera por ser `Route` de Starlette. Y `lineas` se incluyó antes de declarar sus rutas: aparecen igual porque no hay copia.
</details>

<details class="ej" markdown="1">
<summary>3. Tu frontend de React hace <code>fetch("/api/items/", {method: "POST", headers: {Authorization: ...}})</code> y en producción, detrás de un proxy HTTPS, falla con un error de contenido mixto o con un 401. En local funcionaba. ¿Qué pasa y cómo lo arreglas?</summary>

La ruta está declarada como `/api/items` (sin barra). El router no encuentra `/api/items/`, prueba sin la barra, coincide y responde **307** con `Location` construida a partir del `scope`. Detrás del proxy, si Uvicorn no confía en las cabeceras `X-Forwarded-Proto`/`X-Forwarded-For` (capítulo 26), el esquema que ve la app es `http`, y la redirección apunta a `http://…`: el navegador la bloquea por contenido mixto. Si el navegador sí la sigue, puede que no reenvíe la cabecera `Authorization` al cambiar de origen, y el resultado es un 401.

En local no fallaba porque todo era `http` y el mismo origen. Lo mejor es que el cliente llame a la URL exacta (`/api/items`); `redirect_slashes=False` haría el error evidente en desarrollo, y configurar el proxy y `--forwarded-allow-ips` evita al menos el `http://`.
</details>
