# Qué es FastAPI y qué no es

Escribes `@app.get("/usuarios/{id}")`, declaras `id: int`, devuelves un modelo de Pydantic, y todo funciona: el número llega convertido, los errores salen como un 422 bien formado y en `/docs` aparece la documentación. Esa comodidad tiene un precio: cuando algo falla (un 422 que no entiendes, una dependencia que se ejecuta cuando no debería, una API que se congela con diez usuarios), no sabes en qué capa mirar, porque no ves las capas.

Este capítulo es el mapa del libro. Vas a ver que "FastAPI" son cuatro piezas apiladas, cada una con su trabajo, y vas a seguir una petición real desde los bytes que recibe el servidor hasta tu función, y de vuelta. Cada paso apunta al capítulo donde se explica a fondo.

## Cuatro capas, cuatro trabajos

Cuando ejecutas `fastapi dev`, en tu proceso trabajan cuatro proyectos distintos, cada uno encima del anterior:

1. **El servidor ASGI (Uvicorn).** Acepta conexiones TCP, entiende HTTP/1.1 y convierte los bytes en un diccionario de Python. No sabe de rutas ni de JSON (capítulo 2).
2. **Starlette.** Un framework ASGI pequeño: `Request`, `Response`, enrutado, middleware, WebSockets, `TestClient`. No sabe de tipos ni de validación (capítulo 5).
3. **FastAPI.** Una **subclase de Starlette** que añade lo suyo: leer la firma de tu función, las dependencias, la validación, la serialización y OpenAPI.
4. **Pydantic.** Valida y serializa; su núcleo, `pydantic-core`, está escrito en Rust. FastAPI le delega toda conversión de datos (capítulo 10).

Compruébalo:

```python
from fastapi import FastAPI

app = FastAPI()
print([c.__name__ for c in FastAPI.__mro__])  # => ['FastAPI', 'Starlette', 'object']
print(type(app.router).__name__)  # => APIRouter
```

`FastAPI` hereda de `Starlette`, y su `APIRouter` hereda del `Router` de Starlette. Casi todo lo que hace FastAPI consiste en **sobrescribir unos pocos puntos** de Starlette (la pila de middleware, cómo se crea una ruta, cómo se atiende una petición) y dejar el resto igual.

La separación entre servidor y framework la impone **ASGI**, el contrato entre servidor y aplicación (capítulo 3). Gracias a él puedes cambiar Uvicorn por Hypercorn, Daphne o Granian sin tocar tu código, y probar tu API con `TestClient`, que hace de servidor falso y habla ASGI directamente con tu app, sin red.

## Qué no es FastAPI

Muchas confusiones vienen de atribuirle a FastAPI cosas que no hace:

- **No es un servidor.** `FastAPI()` es un objeto que se puede llamar (`await app(scope, receive, send)`). No abre puertos.
- **No es Pydantic.** Los mensajes de los 422, la coerción de `"2"` a `2`, el modo estricto: todo eso es Pydantic.
- **No hace rápido tu código.** El coste del framework es bajo, pero si tu endpoint hace una consulta lenta o bloquea el bucle de eventos, FastAPI no lo arregla.
- **No es asíncrono por arte de magia.** Un `async def` que llama a una librería síncrona congela el proceso; un `def` se ejecuta en un pool de hilos (capítulo 4).
- **No trae ORM, ni colas de tareas, ni usuarios.** Bases de datos (capítulo 23), tareas largas (capítulo 22) y autenticación (capítulo 19) se montan con otras piezas, conectadas mediante dependencias.

## Instalación y arranque: `fastapi[standard]`

Desde la 0.112, `pip install fastapi` instala **lo mínimo** (Starlette, Pydantic, AnyIO y poco más), sin servidor. Lo habitual es el extra `standard`:

```bash
pip install "fastapi[standard]"
```

Añade, entre otros, `uvicorn[standard]` (con `httptools`, `uvloop`, `websockets` y `watchfiles`, capítulo 2), `fastapi-cli` (el comando `fastapi`), `httpx2` y `httpx` (`TestClient`, en Starlette 1.10, importa `httpx2` y solo recurre a `httpx` con un aviso de obsolescencia; capítulo 24), `python-multipart`, `pydantic-settings` y el SDK de OpenTelemetry.

La CLI (desde la 0.111) tiene dos comandos principales:

```bash
fastapi dev    # desarrollo: recarga automática, escucha en 127.0.0.1:8000
fastapi run    # producción: sin recarga, escucha en 0.0.0.0:8000
```

Los dos acaban llamando a `uvicorn.run(...)`: la CLI no es otro servidor, solo elige valores por defecto. `fastapi dev` además pone `FASTAPI_ENV=development` si no existe, y `fastapi run` acepta `--workers` (capítulo 26).

¿Qué aplicación arranca? Por prioridad: lo que pases en la línea de comandos, el *entrypoint* de `pyproject.toml` y, si no hay nada, una búsqueda automática (`main.py`, `app.py`, `api.py`, también dentro de `app/`, con una variable `app` o `api`). Mejor declararlo:

```toml
[tool.fastapi]
entrypoint = "mi_api.main:app"
```

## El viaje de una petición

Este es el mapa. Cuando llega `POST /pedidos/madrid` con un JSON, pasa esto, en este orden:

1. **Uvicorn** recibe bytes, los pasa a un parser HTTP, construye el `scope` (un diccionario con método, ruta, cabeceras…) y lanza una tarea que llama a `await app(scope, receive, send)` (capítulos 2 y 3).
2. **`FastAPI.__call__`**, heredado en lo esencial de Starlette, construye la pila de middleware la primera vez y le pasa la llamada (capítulo 5).
3. **La pila de middleware**: `ServerErrorMiddleware` (excepción no capturada → 500), tus middlewares y `ExceptionMiddleware` (`HTTPException` → respuesta), más unas pocas capas propias de FastAPI que son detalle de implementación. Es una cebolla de objetos ASGI: cada capa envuelve a la siguiente (capítulos 5 y 18; los errores, en el 17).
4. **El router** elige la primera ruta cuya expresión regular y método encajan: si no hay ninguna, 404; si el método no encaja, 405 (capítulo 7).
5. **El manejador de la ruta** (`get_request_handler`, en `fastapi/routing.py`) lee el cuerpo y, si el `Content-Type` es JSON, lo decodifica (capítulo 9).
6. **`solve_dependencies`** ejecuta las dependencias, con su caché por petición, y extrae los parámetros de path, query, cabeceras y cookies (capítulos 8, 12 y 13).
7. **Validación**: Pydantic convierte y valida parámetros y cuerpo. Los errores se acumulan y, si hay alguno, `RequestValidationError` acaba en un 422 (capítulo 10).
8. **Tu función**: con `await` si es `async def`, en el pool de hilos si es `def` (capítulo 4).
9. **Serialización**: lo que devuelves se valida contra el tipo de retorno o `response_model`, se filtra y se convierte a JSON (capítulo 11).
10. **La respuesta** vuelve por los middlewares como mensajes ASGI y Uvicorn la convierte en bytes. Alrededor de ese envío se ejecuta la limpieza, en este orden: la salida de las dependencias con `yield` de `scope="function"` (al volver tu función, antes de enviar), el envío de la respuesta, las tareas en segundo plano y, al final, la salida de las dependencias con `yield` de `scope="request"`, que es el valor por defecto (capítulos 13 y 22).

El siguiente ejemplo deja una marca en cada paso: un middleware ASGI, una dependencia, un validador de Pydantic sobre el cuerpo, la función y un serializador sobre la respuesta.

```python
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, field_serializer, field_validator
from starlette.middleware import Middleware

traza = []

class Traza:
    """Middleware ASGI puro: apunta la petición y pasa la llamada."""
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            traza.append(f"middleware: {scope['method']} {scope['path']}")
        await self.app(scope, receive, send)

class Pedido(BaseModel):
    producto: str
    unidades: int

    @field_validator("unidades")
    @classmethod
    def anota_validacion(cls, v):
        traza.append("validación del cuerpo")
        return v

    @field_serializer("producto")
    def anota_serializacion(self, v):
        traza.append("serialización de la respuesta")
        return v

def cliente_actual():
    traza.append("dependencia")
    return "ana"

app = FastAPI(middleware=[Middleware(Traza)])

@app.post("/pedidos/{tienda}")
async def crear(tienda: str, pedido: Pedido, cliente: str = Depends(cliente_actual)) -> Pedido:
    traza.append("tu función")
    return pedido

client = TestClient(app)
r = client.post("/pedidos/madrid", json={"producto": "libro", "unidades": "2"})
print(r.status_code, r.json())  # => 200 {'producto': 'libro', 'unidades': 2}
print(traza[0])  # => middleware: POST /pedidos/madrid
print(traza[1:])  # => ['dependencia', 'validación del cuerpo', 'tu función', 'serialización de la respuesta']
```

Fíjate en tres cosas: `"2"` ha llegado como `2` (Pydantic en modo laxo, capítulo 10); **la dependencia se ejecuta antes de validar el cuerpo**, porque `solve_dependencies` resuelve primero las sub-dependencias y después los parámetros y el cuerpo; y la serialización es un paso aparte, después de tu función.

La segunda tiene una consecuencia que sorprende: **un cuerpo inválido no impide que se ejecuten las dependencias**. Los errores se acumulan y el 422 se lanza al final.

```python
traza.clear()
r = client.post("/pedidos/madrid", json={"producto": "libro", "unidades": "muchas"})
print(r.status_code, r.json()["detail"][0]["loc"])  # => 422 ['body', 'unidades']
print(traza)  # => ['middleware: POST /pedidos/madrid', 'dependencia']
```

Si tu dependencia abre una sesión de base de datos o descuenta una cuota, eso ocurre también en las peticiones que acaban en 422.

En cambio, si la ruta no existe o el método no encaja, responde el router y no se ejecuta ninguna dependencia:

```python
traza.clear()
r = client.get("/pedidos/madrid")
print(r.status_code, r.json(), r.headers["allow"])  # => 405 {'detail': 'Method Not Allowed'} POST
r = client.get("/no-existe")
print(r.status_code, r.json())  # => 404 {'detail': 'Not Found'}
print(len(traza))  # => 2
```

Las dos marcas son del middleware: ninguna petición llega a la ruta.

## Dentro de la ruta: de `APIRoute` a tu función

`@app.post(...)` crea un `APIRoute` (capítulo 7), que analiza la firma de tu función **una sola vez** y guarda el resultado en un `Dependant`: qué parámetros vienen del path, de la query o del cuerpo, y qué dependencias hay.

```python
ruta = app.routes[-1]
d = ruta.dependant
print(type(ruta).__name__, ruta.path)  # => APIRoute /pedidos/{tienda}
print([p.name for p in d.path_params], [p.name for p in d.body_params])  # => ['tienda'] ['pedido']
print([sub.call.__name__ for sub in d.dependencies])  # => ['cliente_actual']
print(ruta.path_regex.pattern)  # => ^/pedidos/(?P<tienda>[^/]+)$
```

`route.dependant` es un atributo interno: útil para depurar, no para tu código (capítulo 8). Lo importante es que **el trabajo caro (inspeccionar la firma, construir los validadores) se hace al arrancar, no en cada petición**. En cada petición, el manejador que devuelve `get_request_handler` hace, resumido:

```py
async def app(request):
    body = await request.json()            # si la ruta tiene cuerpo y el Content-Type es JSON
    solved = await solve_dependencies(...) # dependencias, parámetros y validación
    if solved.errors:
        raise RequestValidationError(solved.errors)       # -> 422
    raw = await run_endpoint_function(...) # tu función (await o pool de hilos)
    content = await serialize_response(...)               # valida y convierte la salida
    return Response(content, media_type="application/json")
```

El código real ocupa unas cuatrocientas líneas por el streaming, la telemetría y los formularios, pero los nombres son los de verdad. Ese manejador, que recibe un `Request` y devuelve un `Response`, se convierte en app ASGI con `request_response()`, como en Starlette, pero añadiendo dos `AsyncExitStack` al `scope` para las salidas de las dependencias con `yield` (capítulo 13).

Desde la 0.130, si hay tipo de retorno o `response_model` y no has elegido otra clase de respuesta, `serialize_response` pide a Pydantic directamente los bytes JSON, sin diccionario intermedio ni `json.dumps` (capítulo 11).

## Cómo leer el código fuente de FastAPI

Este libro cita a menudo el código instalado. Lo tienes en tu entorno virtual:

```python
import inspect
from fastapi.routing import get_request_handler

print(inspect.getsourcefile(get_request_handler).endswith("fastapi/routing.py"))  # => True
```

Los ficheros que más vas a visitar:

| Fichero | Qué hay |
|---|---|
| `fastapi/applications.py` | La clase `FastAPI`, `build_middleware_stack`, `openapi()` y los decoradores `get`, `post`… |
| `fastapi/routing.py` | `APIRouter`, `APIRoute`, `get_request_handler`, `serialize_response`, `request_response` |
| `fastapi/dependencies/utils.py` | `get_dependant` (análisis de la firma) y `solve_dependencies` |
| `fastapi/params.py` y `param_functions.py` | `Query`, `Path`, `Body`, `Depends`… |
| `fastapi/openapi/utils.py` | `get_openapi` |
| `starlette/applications.py`, `routing.py`, `middleware/` | Lo que FastAPI hereda |

Consejos para no perderte:

- **Sigue las llamadas desde el punto de entrada**: `@app.get` → `app.router.get` → `api_route` → `add_api_route` → `APIRoute.__init__`. "Ir a la definición" en el editor funciona igual sobre el entorno virtual.
- **Pon un `breakpoint()`** en una dependencia y escribe `where` en `pdb`: verás todas las capas de este capítulo.
- **Lee las notas de versión.** FastAPI no ha llegado a la 1.0 y cambia comportamientos en versiones menores; ahí está el porqué de muchas líneas raras.
- **Distingue API pública de detalle interno.** Lo documentado (`Depends`, `APIRouter`, `dependency_overrides`) es contrato; `route.dependant`, `fastapi.dependencies.utils` o las claves `fastapi_*` del `scope` pueden cambiar sin aviso.

## Resumen

- Cuatro capas: Uvicorn, Starlette, FastAPI (subclase de `Starlette`) y Pydantic, unidas por el contrato ASGI.
- `fastapi[standard]` trae Uvicorn y la CLI; `fastapi dev` y `fastapi run` llaman a `uvicorn.run` con valores distintos.
- Recorrido: servidor → middleware → router → manejador de la ruta → dependencias y validación → tu función → serialización → respuesta.
- Las dependencias se ejecutan antes de validar el cuerpo, también si la petición acaba en 422; un 404 o 405 no llega a ellas.
- La firma se analiza una vez, al registrar la ruta.
- El código fuente está en tu entorno virtual; distingue la API documentada de los detalles internos.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una dependencia `verificar_cuota` resta una unidad de la cuota diaria del usuario. Un cliente envía cien peticiones con el cuerpo mal formado y se queda sin cuota. ¿Por qué, y cómo lo evitarías?</summary>

Porque `solve_dependencies` ejecuta las sub-dependencias **antes** de validar los parámetros y el cuerpo, y los errores se acumulan y se lanzan al final. Las cien peticiones acaban en 422, pero en todas se ha ejecutado `verificar_cuota`.

Soluciones: descontar la cuota dentro del endpoint, cuando todo está validado, o hacer que la dependencia reciba el cuerpo como parámetro (`pedido: Pedido`). Una dependencia cuyos propios parámetros fallan no llega a llamarse. También sirve una dependencia con `yield` que descuente al salir, solo si todo fue bien (capítulo 13).

La lección: las dependencias no son "filtros previos que cortan el paso", sino funciones que FastAPI ejecuta para reunir argumentos, aunque otro argumento haya fallado.
</details>

<details class="ej" markdown="1">
<summary>2. Añade a una app `CORSMiddleware` y después `GZipMiddleware`, con `add_middleware`. Predice en qué orden quedan en la pila y compruébalo.</summary>

`add_middleware` inserta cada middleware **al principio** de `user_middleware`, así que el último que añades queda más afuera:

```python
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

app_orden = FastAPI()
app_orden.add_middleware(CORSMiddleware, allow_origins=["*"])
app_orden.add_middleware(GZipMiddleware)
print([m.cls.__name__ for m in app_orden.user_middleware])  # => ['GZipMiddleware', 'CORSMiddleware']
```

`user_middleware` es la lista de tus middlewares, de fuera hacia dentro, con la que `build_middleware_stack()` construye la pila (capítulos 5 y 18). La petición atraviesa primero `GZipMiddleware` y después `CORSMiddleware`; la respuesta, al revés. Un middleware externo ve las respuestas que generan los internos, pero no al contrario. Con `middleware=[...]` en el constructor, en cambio, el primero de la lista es el más externo (capítulo 18).
</details>

<details class="ej" markdown="1">
<summary>3. ¿En qué capa mirarías primero? (a) Un 422 con `"loc": ["query", "page"]`; (b) Nginx da 502 a veces tras un rato sin tráfico; (c) `/usuarios/me` devuelve el hash de la contraseña; (d) con 20 usuarios la API no responde y la CPU está casi a cero.</summary>

- **(a) Validación.** `page` no pasó la validación (tipo, rango o ausente); `loc` dice de dónde lo sacó FastAPI. Capítulos 8 y 10.
- **(b) Servidor.** Uvicorn cierra las conexiones keep-alive inactivas a los 5 segundos por defecto (`timeout_keep_alive`). Si el proxy reutiliza una que Uvicorn acaba de cerrar, la petición falla. El timeout del servidor debe ser mayor que el del proxy. Capítulos 2 y 26.
- **(c) Serialización.** Se devuelve el objeto completo y ningún `response_model` o tipo de retorno filtra los campos. Capítulos 11 y 19.
- **(d) Concurrencia.** CPU baja y nada avanza: un `async def` que llama a algo bloqueante (`requests`, un driver síncrono, `time.sleep`) tiene el bucle de eventos parado. Capítulo 4.
</details>
