# Lifespan y estado de la aplicación

Las dependencias del capítulo 13 viven lo que dura una petición. Pero hay recursos que deben vivir lo que dura **el proceso**: el pool de conexiones a la base de datos, un cliente HTTP con sus conexiones *keep-alive*, un modelo de machine learning que tarda diez segundos en cargarse, la configuración leída del entorno. Crearlos en cada petición sería carísimo; crearlos "porque sí" al importar el módulo trae otros problemas, como vas a ver.

El *lifespan* es el sitio previsto para eso: un bloque de código que se ejecuta una vez al arrancar, antes de aceptar ninguna petición, y otra vez al apagar, después de terminar las que estaban en curso. En este capítulo vas a ver el protocolo ASGI que hay debajo, cómo lo implementan Starlette y FastAPI, cómo pasar recursos del lifespan a las peticiones con el *estado* (y cómo tiparlo), el patrón del pool de conexiones, los lifespans anidados de los routers y por qué `on_event` está obsoleto.

## El problema: recursos que viven más que una petición

La forma ingenua es crear el recurso a nivel de módulo:

```py
# main.py
import httpx
from fastapi import FastAPI

cliente_http = httpx.AsyncClient(timeout=5)   # se crea al importar
app = FastAPI()

@app.get("/tiempo")
async def tiempo():
    r = await cliente_http.get("https://api.ejemplo.com/tiempo")
    return r.json()
```

Funciona, pero tiene varios defectos que se notan con el tiempo:

- **Nadie lo cierra.** `AsyncClient` necesita un `await cliente.aclose()` para cerrar sus conexiones, y a nivel de módulo no hay ningún momento en el que ejecutarlo. Con una base de datos, las conexiones quedan abiertas hasta que el servidor de la base de datos las corta.
- **Se crea en cuanto alguien importa el módulo**: los tests, un script de migraciones o la CLI que genera el esquema de OpenAPI. Si el recurso se conecta a algo en su constructor, todos ellos necesitan esa conexión.
- **No se puede hacer `await`** a nivel de módulo, así que cualquier inicialización asíncrona (comprobar la conexión, precargar una caché) se queda fuera.
- **Los errores de arranque llegan tarde.** Si la base de datos no está disponible, lo descubres con la primera petición, no al arrancar.

Lo que hace falta es un sitio con un "antes" y un "después", con un bucle de eventos en marcha, que el servidor ejecute justo una vez. Es un gestor de contexto asíncrono, y el protocolo ASGI tiene un mensaje para él.

## El protocolo lifespan de ASGI

Ya viste en el capítulo 3 que ASGI no solo transporta peticiones HTTP: también hay una conexión de tipo `"lifespan"`. El servidor (Uvicorn) la abre una sola vez por proceso, antes de escuchar en el puerto, y la conversación es esta:

1. El servidor llama a la app con `scope = {"type": "lifespan", "state": {}, ...}`.
2. La app hace `receive()` y obtiene `{"type": "lifespan.startup"}`. Ejecuta su código de arranque y responde con `send({"type": "lifespan.startup.complete"})`, o con `lifespan.startup.failed` si algo ha ido mal. Mientras no llega el `complete`, el servidor no acepta peticiones.
3. La app vuelve a hacer `receive()` y se queda esperando. Esa llamada no vuelve hasta que el servidor quiere apagarse, entonces recibe `{"type": "lifespan.shutdown"}`.
4. La app ejecuta su limpieza y responde `lifespan.shutdown.complete` (o `failed`).

Lo puedes comprobar hablando con una app de FastAPI a mano, sin servidor:

```python
import asyncio
from contextlib import asynccontextmanager
from typing import Annotated, AsyncIterator, TypedDict, cast

from fastapi import APIRouter, Depends, FastAPI, Request
from fastapi.testclient import TestClient

traza = []

@asynccontextmanager
async def ciclo_de_vida(app: FastAPI):
    traza.append("arranque")
    yield {"version": "1.4"}
    traza.append("apagado")

app = FastAPI(lifespan=ciclo_de_vida)

async def hablar_lifespan(app):
    entradas = iter([{"type": "lifespan.startup"}, {"type": "lifespan.shutdown"}])
    enviados = []
    async def receive():
        return next(entradas)
    async def send(mensaje):
        enviados.append(mensaje["type"])
    scope = {"type": "lifespan", "asgi": {"version": "3.0"}, "state": {}}
    await app(scope, receive, send)
    return enviados, scope["state"]

print(asyncio.run(hablar_lifespan(app)))  # => (['lifespan.startup.complete', 'lifespan.shutdown.complete'], {'version': '1.4'})
print(traza)  # => ['arranque', 'apagado']
```

Fíjate en el segundo elemento: el diccionario que la función hizo con `yield` ha acabado dentro de `scope["state"]`, el diccionario que puso **el servidor**. Ahí está la clave del estado, que verás en la siguiente sección.

Por dentro, quien habla este protocolo es `Router.lifespan`, en `starlette/routing.py`. Simplificado:

```py
async def lifespan(self, scope, receive, send):
    await receive()                                   # lifespan.startup
    try:
        async with self.lifespan_context(app) as maybe_state:
            if maybe_state is not None:
                scope["state"].update(maybe_state)
            await send({"type": "lifespan.startup.complete"})
            started = True
            await receive()                           # bloquea hasta lifespan.shutdown
    except BaseException:
        await send({"type": "lifespan.startup.failed" if not started else "lifespan.shutdown.failed", ...})
        raise
    else:
        await send({"type": "lifespan.shutdown.complete"})
```

Todo el código de tu lifespan se ejecuta dentro de ese `async with`: lo de antes del `yield`, en el `__aenter__`; lo de después, en el `__aexit__`, que llega cuando `receive()` devuelve el mensaje de apagado.

FastAPI añade una comodidad al construir el router (`APIRouter.__init__` en `fastapi/routing.py`): si le pasas una función generadora asíncrona **sin** decorar, la envuelve él mismo con `asynccontextmanager`, y si es un generador síncrono, con un adaptador. Aun así, decorarla tú deja más claro qué es.

## Si el arranque falla, no se sirve nada

Si el código anterior al `yield` lanza una excepción, el `async with` ni siquiera llega a entrar: el router envía `lifespan.startup.failed` y relanza. Uvicorn, al recibir ese mensaje, termina el proceso con error. Es justo lo que quieres: un orquestador como Kubernetes verá que el contenedor no arranca, en lugar de un servidor "sano" que falla en cada petición.

```python
@asynccontextmanager
async def arranque_roto(app: FastAPI):
    raise ConnectionError("la base de datos no responde")
    yield

app_rota = FastAPI(lifespan=arranque_roto)
try:
    with TestClient(app_rota):
        pass
except ConnectionError as e:
    print(e)  # => la base de datos no responde
```

`TestClient` solo ejecuta el lifespan cuando lo usas como gestor de contexto (`with TestClient(app) as cliente:`). Si lo creas sin `with`, las peticiones funcionan, pero el arranque no se ha ejecutado y el estado está vacío. Es una fuente habitual de tests que fallan con `AttributeError` sin motivo aparente.

## El estado: del lifespan a `request.state`

¿Cómo llega el pool del lifespan a un endpoint? Con el **estado del lifespan**, que es un acuerdo entre el servidor y la app:

1. El servidor crea un diccionario vacío y lo pasa en `scope["state"]` de la conexión lifespan.
2. Starlette lo rellena con lo que tu lifespan hace `yield`.
3. Para cada petición HTTP o WebSocket, el servidor pone en su `scope["state"]` una **copia superficial** de ese diccionario. Uvicorn lo hace con `self.app_state.copy()` en su protocolo HTTP; `TestClient` hace lo mismo.
4. `request.state` es un objeto `State` de Starlette que envuelve ese diccionario de la petición. Se puede leer como atributo (`request.state.pool`) o como diccionario (`request.state["pool"]`).

"Copia superficial" significa que cada petición tiene su propio diccionario, pero los **objetos** de dentro son los mismos. Reasignar una clave afecta solo a la petición actual; modificar un objeto mutable afecta a todas:

```python
@asynccontextmanager
async def con_estado(app: FastAPI):
    yield {"visitas": 0, "registro": []}

app = FastAPI(lifespan=con_estado)

@app.get("/")
def contar(request: Request):
    request.state.visitas += 1               # reasigna la clave en la copia
    request.state.registro.append("visita")  # modifica la lista compartida
    return {"visitas": request.state.visitas, "registro": len(request.state.registro)}

with TestClient(app) as cliente:
    print(cliente.get("/").json())  # => {'visitas': 1, 'registro': 1}
    print(cliente.get("/").json())  # => {'visitas': 1, 'registro': 2}
```

Este comportamiento es deliberado. El estado del lifespan es para **recursos compartidos** (pools, clientes, modelos), que ya están pensados para usarse desde muchas peticiones a la vez. No es un sitio para contadores ni cachés mutables sin protección: con varias peticiones concurrentes, y sobre todo con varios workers, cada uno con su propio lifespan y su propia lista, obtendrías resultados incoherentes. Al mismo tiempo, `request.state` es el sitio natural para datos **de una petición** (el usuario autenticado, un identificador de traza), porque lo que asignas ahí no se filtra a las demás.

### `app.state` no es lo mismo

Además existe `app.state`, otro objeto `State` que cuelga de la aplicación. Es un atributo normal: lo que guardes ahí es global, no pasa por el protocolo ASGI y no llega a `request.state`:

```python
app = FastAPI()
app.state.entorno = "producción"

@app.get("/")
def ver(request: Request):
    return {"app": request.app.state.entorno, "en_request": hasattr(request.state, "entorno")}

print(TestClient(app).get("/").json())  # => {'app': 'producción', 'en_request': False}
```

Antes de que existiera el estado del lifespan (Starlette 0.26, FastAPI 0.94), lo habitual era hacer `app.state.pool = ...` en el arranque. Sigue funcionando, pero el estado devuelto con `yield` tiene dos ventajas: se puede tipar, como vas a ver ahora, y no depende de un objeto global mutable al que cualquiera puede añadir atributos.

## Estado tipado

`request.state.pool` es `Any` para tu editor: no sabe qué hay dentro. Starlette lo resolvió así: `Request` es genérico sobre el tipo de su estado (`Request[StateT]`), describes el estado con un `TypedDict` y lo lees con la sintaxis de diccionario, que se añadió en Starlette 0.52 precisamente para esto:

```py
class Estado(TypedDict):
    cliente_http: httpx.AsyncClient

@asynccontextmanager
async def lifespan(app) -> AsyncIterator[Estado]:
    async with httpx.AsyncClient() as cliente:
        yield {"cliente_http": cliente}

async def endpoint(request: Request[Estado]):   # válido en Starlette puro
    cliente = request.state["cliente_http"]      # el editor sabe que es httpx.AsyncClient
```

En una app de **FastAPI 0.165**, sin embargo, no puedes anotar un parámetro del endpoint como `Request[Estado]`: `analyze_param` no reconoce el genérico como `Request` y falla al registrar la ruta. Lo he comprobado con Python 3.14 y 3.15:

```python
from fastapi.exceptions import FastAPIError

class Estado(TypedDict):
    version: str

app = FastAPI()
try:
    @app.get("/")
    def con_generico(request: Request[Estado]):
        return request.state["version"]
except FastAPIError as e:
    print(str(e)[:34])  # => Invalid args for response field! H
```

La solución idiomática en FastAPI es la que conecta este capítulo con el 12: **una dependencia por recurso** que lo saca del estado con su tipo. El `cast` no hace nada en tiempo de ejecución (`request.state` sigue siendo un objeto `State`, que admite `[]`); solo le dice al comprobador de tipos qué forma tiene.

```python
@asynccontextmanager
async def lifespan_tipado(app: FastAPI) -> AsyncIterator[Estado]:
    yield {"version": "2.0"}

def estado(request: Request) -> Estado:
    return cast(Estado, request.state)

def version(st: Annotated[Estado, Depends(estado)]) -> str:
    return st["version"]

Version = Annotated[str, Depends(version)]

app = FastAPI(lifespan=lifespan_tipado)

@app.get("/version")
def ver_version(v: Version):
    return {"version": v}

with TestClient(app) as cliente:
    print(cliente.get("/version").json())  # => {'version': '2.0'}
```

Además del tipado, el endpoint ya no sabe que el recurso viene del lifespan: pide `Version` y punto. En los tests puedes sustituir `version` con `dependency_overrides` (capítulo 13) sin montar ningún lifespan.

## El patrón del pool de conexiones

Juntando lifespan, estado y dependencias con `yield` sale el patrón que vas a usar en casi cualquier API con base de datos:

- El **lifespan** crea el pool (en SQLAlchemy, el *engine*) al arrancar y lo cierra al apagar.
- Una **dependencia con `yield`** toma una conexión (o sesión) del pool para cada petición y la devuelve al terminar.
- Los **endpoints** solo piden la dependencia.

Para que el ejemplo se ejecute sin base de datos, el pool es de juguete: una cola con un número fijo de conexiones.

```python
class Pool:
    def __init__(self, tamano: int):
        self.libres: asyncio.Queue[str] = asyncio.Queue()
        for i in range(tamano):
            self.libres.put_nowait(f"conexión-{i}")
        self.abierto = True

    async def adquirir(self) -> str:
        return await self.libres.get()     # espera si no hay libres

    def liberar(self, conexion: str) -> None:
        self.libres.put_nowait(conexion)

    async def cerrar(self) -> None:
        self.abierto = False

class EstadoBD(TypedDict):
    pool: Pool

pools = []

@asynccontextmanager
async def lifespan_bd(app: FastAPI) -> AsyncIterator[EstadoBD]:
    pool = Pool(tamano=2)
    pools.append(pool)
    try:
        yield {"pool": pool}
    finally:
        await pool.cerrar()

async def conexion(request: Request):
    pool = cast(EstadoBD, request.state)["pool"]
    con = await pool.adquirir()
    try:
        yield con
    finally:
        pool.liberar(con)

Conexion = Annotated[str, Depends(conexion)]
app = FastAPI(lifespan=lifespan_bd)

@app.get("/usuarios")
async def usuarios(con: Conexion):
    return {"usando": con}

with TestClient(app) as cliente:
    print(cliente.get("/usuarios").json())  # => {'usando': 'conexión-0'}
    print(cliente.get("/usuarios").json())  # => {'usando': 'conexión-1'}
    print(pools[0].libres.qsize(), pools[0].abierto)  # => 2 True
print(pools[0].abierto)  # => False
```

Las conexiones rotan y vuelven siempre al pool, y el pool se cierra al salir del `with`, que simula el apagado del servidor. El `try`/`finally` del lifespan importa: si algo falla durante la vida de la app, el cierre se ejecuta igualmente.

Con SQLAlchemy real, `Pool` sería `create_async_engine(...)`, `cerrar` sería `await engine.dispose()` y la dependencia abriría una `AsyncSession`; lo verás completo en el capítulo 23. Un detalle de producción: **cada worker ejecuta su propio lifespan**. Con 4 workers de Uvicorn y un pool de 10 conexiones, tu base de datos ve hasta 40 conexiones, y cada réplica del contenedor multiplica otra vez. Haz la cuenta antes de subir el número de workers (capítulo 26).

## Lifespans anidados: routers con su propio lifespan

Un `APIRouter` también acepta `lifespan=`. Es útil cuando un módulo de la aplicación necesita su propio recurso (un cliente para un servicio de pagos, por ejemplo) y quieres que lo gestione el propio módulo. Desde la 0.112.2, `include_router` combina los lifespans: en `fastapi/routing.py`, `include_router` termina con

```py
self.lifespan_context = _merge_lifespan_context(self.lifespan_context, router.lifespan_context)
```

y `_merge_lifespan_context` crea un gestor de contexto que **anida** los dos: entra primero en el del padre, después en el del router, y sale en orden inverso. Los estados se fusionan con `{**estado_router, **estado_padre}`: si hay una clave repetida, **gana el padre**.

```python
traza = []

@asynccontextmanager
async def lifespan_app(app):
    traza.append("app arranca")
    yield {"pool": "pool de la app"}
    traza.append("app para")

@asynccontextmanager
async def lifespan_pagos(app):
    traza.append("pagos arranca")
    yield {"cliente_pagos": "cliente", "pool": "pool de pagos"}
    traza.append("pagos para")

pagos = APIRouter(prefix="/pagos", lifespan=lifespan_pagos)

@pagos.get("/")
def ver_pagos(request: Request):
    return {"cliente": request.state.cliente_pagos, "pool": request.state.pool}

app = FastAPI(lifespan=lifespan_app)
app.include_router(pagos)

with TestClient(app) as cliente:
    print(cliente.get("/pagos/").json())  # => {'cliente': 'cliente', 'pool': 'pool de la app'}
print(traza)  # => ['app arranca', 'pagos arranca', 'pagos para', 'app para']
```

El estado es uno solo para toda la app: el router no tiene un "espacio" propio, así que usa nombres de clave que no choquen. Y el lifespan del router solo se ejecuta si el router se incluye en una app que lo ejecute: un router suelto no arranca nada.

## `on_event`: obsoleto, y con una trampa

Antes del lifespan, la forma de ejecutar código al arrancar era `@app.on_event("startup")` y `@app.on_event("shutdown")`, o las listas `on_startup=[...]` y `on_shutdown=[...]`. Starlette 1.0 (marzo de 2026) eliminó todo eso. FastAPI lo mantiene por compatibilidad con su propia implementación (la clase `_DefaultLifespan` y los métodos `_startup` y `_shutdown` en `fastapi/routing.py`), pero `on_event` está marcado como obsoleto y emite un `DeprecationWarning`.

Los motivos para no usarlo son de fondo: el arranque y el apagado quedan en dos funciones separadas que se comunican por variables globales, no hay forma natural de usar `async with` para un recurso y no pueden pasar nada al estado. Y hay una trampa que conviene conocer si migras código: en el constructor, FastAPI solo usa `_DefaultLifespan`, que es lo que ejecuta los manejadores de `on_event`, **cuando no le pasas `lifespan=`**. Si pasas un lifespan, los `on_event` se ignoran en silencio:

```python
import warnings

traza = []

@asynccontextmanager
async def nuevo(app):
    traza.append("lifespan")
    yield

app = FastAPI(lifespan=nuevo)
with warnings.catch_warnings():
    warnings.simplefilter("ignore", DeprecationWarning)
    @app.on_event("startup")
    def viejo():
        traza.append("on_event")

with TestClient(app):
    pass
print(traza)  # => ['lifespan']
```

Si estás migrando, mueve el contenido de cada manejador `startup` antes del `yield` y el de cada `shutdown` después, en orden inverso, y borra los `on_event` en el mismo cambio.

## Resumen

- El lifespan es el sitio para los recursos que viven lo que el proceso: pools, clientes HTTP, modelos. Crearlos al importar el módulo impide cerrarlos, hacer `await` y detectar fallos al arrancar.
- Por debajo es la conexión ASGI `"lifespan"`: `startup` → `startup.complete`/`failed` y `shutdown` → `shutdown.complete`/`failed`. `Router.lifespan` de Starlette ejecuta tu gestor de contexto alrededor de esa conversación.
- Si el arranque falla, el servidor no llega a aceptar peticiones. En los tests, el lifespan solo se ejecuta con `with TestClient(app)`.
- Lo que haces `yield` se copia en `scope["state"]`, y cada petición recibe una copia **superficial**: las claves son por petición y los objetos, compartidos. `app.state` es otra cosa, un atributo global.
- Para tiparlo, usa un `TypedDict`. En FastAPI 0.165, `Request[Estado]` no vale como parámetro: usa una dependencia que haga `cast` y devuelva cada recurso.
- Patrón: pool en el lifespan, conexión por petición con una dependencia con `yield`. Cada worker tiene su propio pool.
- `include_router` anida los lifespans de los routers (0.112.2): primero entra el padre, y en las claves repetidas gana el padre.
- `on_event` está obsoleto y se ignora si pasas `lifespan=`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un test hace <code>cliente = TestClient(app)</code> y después <code>cliente.get("/usuarios")</code>. Falla con <code>AttributeError: 'State' object has no attribute 'pool'</code>, aunque en producción funciona. ¿Qué pasa?</summary>

Sin `with`, `TestClient` no abre la conexión `"lifespan"`: no envía `lifespan.startup`, así que tu código de arranque no se ejecuta y el estado se queda vacío. Cada petición recibe una copia de ese diccionario vacío, y `request.state.pool` busca una clave que no existe. `State.__getattr__` traduce el `KeyError` a `AttributeError`, de ahí el mensaje.

En producción funciona porque Uvicorn siempre ejecuta el lifespan antes de aceptar conexiones. La solución es `with TestClient(app) as cliente:` (o una fixture de pytest que haga `yield` dentro del `with`), o sustituir la dependencia que lee el pool con `dependency_overrides` si el test no necesita el recurso real.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un lifespan que cargue una "configuración" (un diccionario) y un "modelo" (una función que puntúa un texto), y una dependencia tipada para cada uno. El endpoint <code>/puntuar?texto=...</code> debe devolver la puntuación multiplicada por el factor de la configuración.</summary>

```python
from collections.abc import Callable

class EstadoModelo(TypedDict):
    config: dict
    modelo: Callable[[str], int]

@asynccontextmanager
async def lifespan_modelo(app: FastAPI) -> AsyncIterator[EstadoModelo]:
    config = {"factor": 3}
    modelo = len              # "cargar el modelo": aquí, contar caracteres
    yield {"config": config, "modelo": modelo}

def estado_modelo(request: Request) -> EstadoModelo:
    return cast(EstadoModelo, request.state)

def obtener_config(st: Annotated[EstadoModelo, Depends(estado_modelo)]) -> dict:
    return st["config"]

def obtener_modelo(st: Annotated[EstadoModelo, Depends(estado_modelo)]) -> Callable[[str], int]:
    return st["modelo"]

app = FastAPI(lifespan=lifespan_modelo)

@app.get("/puntuar")
def puntuar(
    texto: str,
    config: Annotated[dict, Depends(obtener_config)],
    modelo: Annotated[Callable[[str], int], Depends(obtener_modelo)],
):
    return {"puntuacion": modelo(texto) * config["factor"]}

with TestClient(app) as cliente:
    print(cliente.get("/puntuar", params={"texto": "hola"}).json())  # => {'puntuacion': 12}
```

`estado_modelo` se ejecuta una sola vez por petición aunque la pidan dos dependencias: es la caché por petición del capítulo 12. El modelo se "carga" una vez al arrancar, no en cada petición, que es el objetivo de todo el capítulo. En un caso real, si cargar el modelo bloquea (leer un fichero grande), hazlo con `await asyncio.to_thread(...)` dentro del lifespan para no bloquear el bucle mientras arranca.
</details>

<details class="ej" markdown="1">
<summary>3. Tu API usa un pool de 20 conexiones a PostgreSQL, que admite un máximo de 100. Despliegas con <code>fastapi run --workers 4</code> y 2 réplicas del contenedor. Al escalar a 3 réplicas, empiezan los errores "too many connections". Explica por qué y propón soluciones.</summary>

Cada worker es un proceso independiente que ejecuta su propio lifespan, y con él crea su propio pool. Con 2 réplicas × 4 workers × 20 conexiones son hasta 160 conexiones posibles; en la práctica, mientras la carga era baja, cada pool solo tenía abiertas unas pocas y no se notaba. Con 3 réplicas son hasta 240, y en un pico de carga los pools crecen hasta superar el límite de 100 del servidor.

Soluciones, de la más directa a la más estructural:

- Dimensiona el pool por worker: `max_conexiones_bd / (réplicas × workers)` con margen para migraciones y conexiones de administración. Con 3 × 4 = 12 procesos, unas 6–7 por pool.
- Reduce workers y aprovecha mejor la asincronía: con un driver asíncrono, un solo proceso atiende muchas peticiones concurrentes con pocas conexiones (capítulos 4 y 26).
- Pon un *pooler* externo como PgBouncer entre la API y PostgreSQL, para que muchas conexiones de cliente compartan pocas conexiones reales.

La lección general es que "el lifespan se ejecuta una vez" significa una vez **por proceso**, no una vez por despliegue.
</details>
