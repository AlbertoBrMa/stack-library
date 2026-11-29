# Dependencias con `yield`

Muchas dependencias no solo *dan* algo: lo *prestan*. Una sesión de base de datos hay que cerrarla, una transacción hay que confirmarla o deshacerla, un lock hay que soltarlo, un fichero temporal hay que borrarlo. Si la limpieza depende de que cada endpoint se acuerde de hacerla, tarde o temprano alguien se la salta y el pool de conexiones se agota un viernes por la tarde.

Las dependencias con `yield` resuelven eso con la misma idea que `with` (capítulo 15 de *Python por dentro*): lo que va antes del `yield` prepara el recurso; lo que va después, lo libera. En este capítulo vas a ver cómo las convierte FastAPI en gestores de contexto, en qué momento exacto se ejecuta la salida (y por qué ha cambiado tres veces entre versiones), qué pasa con las excepciones, cómo limitar la concurrencia con `max_concurrency` y cómo sustituir dependencias en los tests con `dependency_overrides`.

## Del generador al gestor de contexto

Una dependencia con `yield` es una función generadora (capítulo 14 de *Python por dentro*), síncrona o asíncrona:

```python
import asyncio
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from fastapi.testclient import TestClient

def sesion():
    s = {"abierta": True}
    try:
        yield s
    finally:
        s["abierta"] = False
```

Cuando `solve_dependencies` (capítulo 12) encuentra una así, no la llama directamente: delega en `_solve_generator`, en `fastapi/dependencies/utils.py`. Esa función hace tres cosas:

1. La convierte en gestor de contexto con `contextlib.asynccontextmanager` si es `async`, o con `contextlib.contextmanager` si es síncrona.
2. Si es síncrona, la envuelve con `contextmanager_in_threadpool` (en `fastapi/concurrency.py`): tanto la entrada como la salida se ejecutan en el pool de hilos, para no bloquear el bucle.
3. La mete en una `contextlib.AsyncExitStack` con `enter_async_context`. El valor que devuelve la entrada (lo que hiciste `yield`) es lo que recibe el endpoint.

Una `AsyncExitStack` es una pila de gestores de contexto abiertos que se cierran todos juntos, en orden inverso, al salir de ella. Es exactamente lo que se necesita: no se sabe de antemano cuántas dependencias con `yield` habrá, y la última en abrirse debe ser la primera en cerrarse, porque puede depender de las anteriores.

Hay un detalle fino en el punto 2. La salida de una dependencia síncrona se ejecuta en un hilo, pero **sin pasar por el limitador de 40 hilos**: `contextmanager_in_threadpool` crea un `CapacityLimiter(1)` nuevo para cada `__exit__`. El comentario del código explica el motivo: si las 40 plazas están ocupadas por peticiones que esperan una conexión del pool de la base de datos, y la conexión que necesitan solo se libera en el `__exit__` de otra petición, que a su vez espera una plaza de hilo, tienes un interbloqueo. Dejar que la limpieza no compita por plazas lo evita.

## Las dos pilas: `"request"` y `"function"`

¿Cuándo se cierra la pila? FastAPI no tiene una, sino **dos**, que crea la función `request_response` de `fastapi/routing.py` (una copia modificada de la de Starlette). Su núcleo, simplificado, es este:

```py
async with AsyncExitStack() as request_stack:
    scope["fastapi_inner_astack"] = request_stack
    async with AsyncExitStack() as function_stack:
        scope["fastapi_function_astack"] = function_stack
        response = await f(request)        # dependencias + endpoint + serialización
    await response(scope, receive, send)   # envío de la respuesta (y tareas en segundo plano)
```

- La **pila de función** se cierra en cuanto el endpoint devuelve su valor y la respuesta está construida, pero **antes de enviarla**.
- La **pila de petición** se cierra **después de enviar la respuesta**.

Desde la 0.121, cada dependencia con `yield` elige pila con el parámetro `scope` de `Depends`: `"request"` (por defecto) o `"function"`. Puedes verlo poniendo un espía delante de la app, un middleware ASGI puro (capítulo 3) que anota cuándo sale el último trozo del cuerpo:

```python
traza = []

def espia(app):
    async def asgi(scope, receive, send):
        async def send_espiado(mensaje):
            if mensaje["type"] == "http.response.body" and not mensaje.get("more_body"):
                traza.append("respuesta enviada")
            await send(mensaje)
        await app(scope, receive, send_espiado)
    return asgi

def recurso_peticion():
    traza.append("request: entra")
    yield "R"
    traza.append("request: sale")

def recurso_funcion():
    traza.append("function: entra")
    yield "F"
    traza.append("function: sale")

app = FastAPI()

@app.get("/")
def endpoint(
    r: Annotated[str, Depends(recurso_peticion)],
    f: Annotated[str, Depends(recurso_funcion, scope="function")],
):
    traza.append("endpoint")
    return {"r": r, "f": f}

cliente = TestClient(espia(app))
print(cliente.get("/").json())  # => {'r': 'R', 'f': 'F'}
print(traza[:4])  # => ['request: entra', 'function: entra', 'endpoint', 'function: sale']
print(traza[4:])  # => ['respuesta enviada', 'request: sale']
```

La traza es todo el capítulo en seis líneas. Las dos dependencias entran en el orden de la firma; el endpoint se ejecuta; la de `"function"` sale antes de que salga nada por la red; se envía la respuesta; y por último sale la de `"request"` (el orden exacto con las tareas en segundo plano, en el capítulo 22).

El propio endpoint tiene `scope="function"` (te lo encuentras en `_build_dependant_with_parameterless_dependencies`, capítulo 12). Eso explica una restricción: una dependencia de petición **no puede depender** de una de función, porque la de función se cerraría mientras la de petición todavía la usa. FastAPI lo detecta al registrar la ruta:

```python
from fastapi.exceptions import DependencyScopeError

def conexion():
    yield "conexión"

def transaccion(c: Annotated[str, Depends(conexion, scope="function")]):
    yield f"transacción sobre {c}"

app_mala = FastAPI()
try:
    @app_mala.get("/")
    def usa(t: Annotated[str, Depends(transaccion)]):
        return t
except DependencyScopeError as e:
    print(e)  # => The dependency "transaccion" has a scope of "request", it cannot depend on dependencies with scope "function".
```

Al revés sí se puede: una dependencia de función puede usar una de petición, porque esta vive más.

## Por qué ha cambiado tres veces

Si buscas en internet cuándo se ejecuta el código de después del `yield`, vas a encontrar respuestas contradictorias, y todas fueron ciertas en su momento:

- **Hasta la 0.105**, la salida se ejecutaba después de enviar la respuesta. Ventaja: los recursos seguían vivos para las tareas en segundo plano. Inconveniente: una excepción lanzada después del `yield` ya no podía convertirse en respuesta, y la conexión a la base de datos seguía ocupada mientras la respuesta viajaba por la red.
- **De la 0.106 a la 0.117**, la salida se adelantó a *antes* de enviar la respuesta. Ahora sí se podía lanzar `HTTPException` después del `yield`, pero se rompió algo muy común: un `StreamingResponse` que lee de la base de datos mientras envía datos se encontraba la sesión ya cerrada.
- **Desde la 0.118**, la salida vuelve a ejecutarse **después de enviar la respuesta**, que es lo que necesita el streaming (capítulo 20).
- **Desde la 0.121**, existe `scope="function"` para quien quiera el comportamiento anterior en una dependencia concreta.

Si mantienes un proyecto antiguo, mira la versión antes de dar por buena una explicación: un código que en la 0.110 respondía 409 desde la salida de una dependencia, en la 0.165 ya no lo hace, como vas a ver ahora.

## Excepciones: lo que ve tu dependencia

Si el endpoint (o una dependencia posterior) lanza una excepción, esta sube por la pila de salidas y Python la **lanza dentro del generador, en el punto del `yield`** (es `athrow`/`throw`, capítulo 14 de *Python por dentro*). Por eso puedes capturarla con `try`/`except` alrededor del `yield`. Lo que ve la dependencia es la excepción original, incluidas las `HTTPException`, porque el manejador de excepciones de Starlette (`wrap_app_handling_exceptions`) envuelve las dos pilas desde fuera:

```python
eventos = []

def transaccional():
    try:
        yield
    except Exception:
        eventos.append("rollback")
        raise
    else:
        eventos.append("commit")

app = FastAPI()

@app.get("/no-existe", dependencies=[Depends(transaccional)])
def no_existe():
    raise HTTPException(status_code=404, detail="no existe")

@app.get("/bien", dependencies=[Depends(transaccional)])
def bien():
    return {"ok": True}

cliente = TestClient(app)
print(cliente.get("/no-existe").status_code, eventos)  # => 404 ['rollback']
print(cliente.get("/bien").status_code, eventos)  # => 200 ['rollback', 'commit']
```

Fíjate en el `raise` del `except`. Desde la 0.110 es **obligatorio** relanzar: si la dependencia se traga la excepción, `AsyncExitStack` la da por manejada, el bloque `async with` termina sin error y `request_response` se encuentra con que nunca se llegó a enviar ninguna respuesta. Lo detecta con la variable `response_awaited` y lanza un `FastAPIError`:

```python
def traga_todo():
    try:
        yield
    except Exception:
        pass  # ¡mal!: la excepción desaparece

app = FastAPI()

@app.get("/fallo", dependencies=[Depends(traga_todo)])
def fallo():
    raise ValueError("boom")

try:
    TestClient(app).get("/fallo")
except Exception as e:
    print(type(e).__name__, str(e)[:21])  # => FastAPIError Response not awaited.
print(TestClient(app, raise_server_exceptions=False).get("/fallo").status_code)  # => 500
```

El cliente recibe un 500 igualmente, pero el error que llega a tus logs habla de "Response not awaited" en vez de `ValueError: boom`, y despista. La regla es la del Python normal: si capturas para hacer algo (rollback, log), relanza; si solo necesitas limpiar, usa `try`/`finally`, que no captura nada. Antes de la 0.110, FastAPI relanzaba por su cuenta, y eso provocaba una fuga de memoria con los errores 500: el cambio corrigió la fuga a costa de exigir el `raise`.

Lo que sí puedes hacer es **traducir** la excepción: capturar un error de dominio y lanzar en su lugar una `HTTPException`. Como la dependencia es de petición, la excepción del endpoint le llega antes de enviar nada, y la nueva excepción todavía se puede convertir en respuesta:

```python
class SaldoInsuficiente(Exception):
    pass

def traductor():
    try:
        yield
    except SaldoInsuficiente as e:
        raise HTTPException(status_code=400, detail=str(e))

app = FastAPI()

@app.post("/pagos", dependencies=[Depends(traductor)])
def pagar():
    raise SaldoInsuficiente("saldo insuficiente")

print(TestClient(app).post("/pagos").json())  # => {'detail': 'saldo insuficiente'}
```

### `HTTPException` *después* del `yield`

El caso distinto es lanzar una excepción en el código de salida cuando el endpoint ha ido bien, por ejemplo porque el commit falla por un conflicto. Con `scope="request"`, la respuesta ya se ha enviado: no hay forma de cambiar el código de estado.

```python
def commit_tardio():
    yield
    raise HTTPException(status_code=409, detail="conflicto al confirmar")

def commit_a_tiempo():
    yield
    raise HTTPException(status_code=409, detail="conflicto al confirmar")

app = FastAPI()

@app.post("/tarde", dependencies=[Depends(commit_tardio)])
def tarde():
    return {"ok": True}

@app.post("/a-tiempo", dependencies=[Depends(commit_a_tiempo, scope="function")])
def a_tiempo():
    return {"ok": True}

cliente = TestClient(app, raise_server_exceptions=False)
print(cliente.post("/tarde").status_code)  # => 200
print(cliente.post("/a-tiempo").status_code, cliente.post("/a-tiempo").json())  # => 409 {'detail': 'conflicto al confirmar'}
try:
    TestClient(app).post("/tarde")
except RuntimeError as e:
    print(e)  # => Caught handled exception, but response already started.
```

Con `"request"`, el cliente recibe un 200 aunque el commit haya fallado, y en el servidor queda un `RuntimeError` de Starlette. Con `"function"`, la salida ocurre antes de enviar, y el 409 llega al cliente. Esta es la razón principal para usar `scope="function"`: **cuando el resultado de la limpieza tiene que reflejarse en la respuesta** (confirmar una transacción y avisar si falla) o cuando quieres soltar un recurso caro antes de enviar una respuesta grande. Para el resto, incluido cualquier endpoint que devuelva un `StreamingResponse` que use el recurso, deja el valor por defecto.

## Cancelación: la limpieza se ejecuta siempre

Una petición puede cancelarse a mitad: el cliente cierra la conexión, salta un timeout, el servidor se apaga. En asyncio eso significa una `CancelledError` lanzada en el `await` donde esté el código en ese momento (capítulo 21 de *Python por dentro*). Si la salida de tu dependencia hace a su vez un `await` (devolver la conexión al pool, por ejemplo), una cancelación mal gestionada podría cortarla a medias y perder la conexión.

FastAPI protege esa salida. En `_solve_generator`, las dependencias asíncronas se envuelven con `_asynccontextmanager_with_shielded_exit`, que activa un `CancelScope` de AnyIO con `shield=True` mientras se ejecuta el código de después del `yield`. Las síncronas lo tienen en `contextmanager_in_threadpool`. Las correcciones para que esto funcione con la cancelación llegaron en la 0.162.5 (síncronas) y la 0.162.7 (asíncronas).

```python
async def conexion_pool():
    eventos.append("abre")
    try:
        yield "con"
    finally:
        await asyncio.sleep(0.01)  # devolverla al pool también es E/S
        eventos.append("devuelta")

app = FastAPI()

@app.get("/lento")
async def lento(c: Annotated[str, Depends(conexion_pool)]):
    await asyncio.sleep(1)
    return c

async def peticion_con_timeout():
    import httpx2
    transporte = httpx2.ASGITransport(app=app)
    async with httpx2.AsyncClient(transport=transporte, base_url="http://test") as cl:
        try:
            await asyncio.wait_for(cl.get("/lento"), timeout=0.05)
        except TimeoutError:
            eventos.append("timeout")

eventos.clear()
asyncio.run(peticion_con_timeout())
print(eventos)  # => ['abre', 'devuelta', 'timeout']
```

El endpoint no termina nunca (se cancela a los 50 ms), pero la conexión se devuelve antes de que el cliente vea el timeout. Que la limpieza sea robusta no te exime de escribirla con `finally`: si la pones después del `yield` sin `try`, una excepción en el endpoint la saltaría.

## `max_concurrency`: limitar cuántas a la vez

Hay recursos que aguantan pocos usuarios simultáneos: un servicio externo con límite de peticiones, un modelo de IA en una GPU, una base de datos pequeña. Hasta la 0.163 había que montar un semáforo a mano. Ahora basta con `Depends(..., max_concurrency=N)`.

Por dentro, cada objeto `Depends` con `max_concurrency` crea un `_DependencyConcurrency` (en `fastapi/concurrency.py`) que guarda un `anyio.Semaphore`. `solve_dependencies` hace `async with semaforo:` alrededor de la llamada. De ahí salen las reglas:

- **El límite pertenece al objeto `Depends`, no a la función.** Para compartirlo entre rutas, reutiliza el mismo objeto, normalmente con un alias `Annotated`. Dos `Depends(f, max_concurrency=2)` escritos por separado son dos límites distintos.
- **Es por bucle de eventos y por proceso.** El semáforo se guarda en una `RunVar` de AnyIO; con cuatro *workers* de Uvicorn tienes cuatro límites independientes (capítulo 26). Si necesitas un límite global, hace falta algo externo (Redis, la propia base de datos).
- **Esperar no ocupa un hilo.** Aunque la dependencia sea `def`, primero se espera el semáforo en el bucle y después se manda al pool.
- **Una reutilización por la caché no cuenta.** Si la dependencia ya se resolvió en esta petición, no vuelve a pasar por el semáforo.

```python
import httpx2

activos = {"ahora": 0, "maximo": 0}

async def modelo_ia():
    activos["ahora"] += 1
    activos["maximo"] = max(activos["maximo"], activos["ahora"])
    await asyncio.sleep(0.05)
    activos["ahora"] -= 1
    return "respuesta"

ModeloLimitado = Annotated[str, Depends(modelo_ia, max_concurrency=2)]

app = FastAPI()

@app.get("/a")
async def ruta_a(r: ModeloLimitado):
    return r

@app.get("/b")
async def ruta_b(r: ModeloLimitado):
    return r

@app.get("/c")
async def ruta_c(r: Annotated[str, Depends(modelo_ia, max_concurrency=2)]):
    return r

async def lanzar(rutas):
    activos["maximo"] = 0
    transporte = httpx2.ASGITransport(app=app)
    async with httpx2.AsyncClient(transport=transporte, base_url="http://test") as cl:
        await asyncio.gather(*(cl.get(r) for r in rutas))
    return activos["maximo"]

print(asyncio.run(lanzar(["/a"] * 6)))  # => 2
print(asyncio.run(lanzar(["/a", "/b"] * 3)))  # => 2
print(asyncio.run(lanzar(["/a", "/c"] * 3)))  # => 4
```

`/a` y `/b` comparten el alias y, con él, el semáforo: nunca hay más de dos ejecuciones a la vez. `/c` tiene su propio `Depends` y su propio límite, así que, mezclada con `/a`, llegan a cuatro.

Con una dependencia con `yield`, la plaza se ocupa desde la entrada **hasta que termina la salida**: `_solve_generator` envuelve el gestor de contexto con `_contextmanager_with_concurrency_limit`. Si es de petición, eso incluye el tiempo del endpoint y el envío de la respuesta. Es lo que quieres para algo como "como mucho cinco conexiones a este servicio", pero ojo con las peticiones largas: retienen la plaza todo ese tiempo. El valor tiene que ser un entero positivo; `Depends(f, max_concurrency=0)` lanza `ValueError` al crearse.

## `dependency_overrides`: sustituir dependencias

En los tests no quieres conectarte a la base de datos real ni llamar al servicio de pagos. `app.dependency_overrides` es un diccionario normal que asocia una dependencia original con la que debe usarse en su lugar:

```python
def bd_real():
    raise RuntimeError("no hay base de datos en los tests")

def repositorio(bd: Annotated[str, Depends(bd_real)]):
    return f"repositorio sobre {bd}"

app = FastAPI()

@app.get("/")
def raiz(repo: Annotated[str, Depends(repositorio)]):
    return repo

def bd_falsa():
    yield "bd en memoria"

app.dependency_overrides[bd_real] = bd_falsa
cliente = TestClient(app)
print(cliente.get("/").json())  # => repositorio sobre bd en memoria
app.dependency_overrides.clear()
```

El mecanismo está en `solve_dependencies`: antes de resolver cada sub-dependencia, mira si su `call` está en `dependency_overrides` y, si está, **construye un `Dependant` nuevo** con `get_dependant` para la función sustituta. Consecuencias:

- La clave es el **objeto función original**, por identidad. Si en el test importas `bd_real` desde otro módulo que la redefine, no coincidirá.
- La sustituta se analiza en el momento, así que puede tener **parámetros distintos** y ser de otro tipo (aquí, un generador en lugar de una función). Esos parámetros funcionan, pero no aparecen en `/docs`, que se generó con el árbol original.
- La sustitución se aplica en cualquier nivel del árbol, también en las `dependencies=[...]` de router y app. Lo que no puedes sustituir es el endpoint.
- Construir el `Dependant` en cada petición tiene un coste. Es irrelevante en los tests, pero no uses `dependency_overrides` como mecanismo de configuración en producción.
- El diccionario es de la app y persiste entre tests. Límpialo siempre, por ejemplo en una fixture de pytest:

```py
import pytest

@pytest.fixture
def cliente():
    app.dependency_overrides[bd_real] = bd_falsa
    yield TestClient(app)
    app.dependency_overrides.clear()
```

Lo verás a fondo, con una base de datos de prueba, en el capítulo 24.

## Resumen

- `_solve_generator` convierte las dependencias con `yield` en gestores de contexto y las mete en una `AsyncExitStack`. Las síncronas entran y salen en el pool de hilos, pero su salida no compite por las 40 plazas.
- Hay dos pilas: la de `"function"` se cierra al volver el endpoint, antes de enviar; la de `"request"` (por defecto) se cierra después de enviar la respuesta y de ejecutar las tareas en segundo plano.
- Historia: después del envío hasta la 0.105, antes de la 0.106 a la 0.117, después otra vez desde la 0.118, y `scope` desde la 0.121. Una dependencia de petición no puede depender de una de función.
- La excepción del endpoint se lanza dentro del generador, en el `yield`. Si la capturas, relánzala (obligatorio desde la 0.110) o tradúcela a `HTTPException`; si no, `FastAPIError: Response not awaited`.
- Una `HTTPException` lanzada después del `yield` solo llega al cliente con `scope="function"`.
- La salida está protegida frente a la cancelación (0.162.x), pero escríbela en un `finally`.
- `max_concurrency` (0.163) pone un semáforo por objeto `Depends`, por bucle y por proceso. Con `yield`, la plaza dura hasta la salida.
- `dependency_overrides` sustituye por identidad de función y reconstruye el `Dependant` en cada petición. Límpialo después de cada test.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un endpoint devuelve un <code>StreamingResponse</code> que va leyendo filas de una sesión de base de datos obtenida con una dependencia con <code>yield</code>. ¿Qué pasaría con <code>scope="function"</code>? ¿Y en la versión 0.110 de FastAPI?</summary>

Con `scope="function"`, la sesión se cerraría cuando el endpoint devuelve el `StreamingResponse`, es decir, **antes** de que empiece el envío. El generador del streaming intentaría leer de una sesión ya cerrada y fallaría a mitad de la respuesta, con los encabezados (y probablemente un 200) ya enviados.

En la 0.110 pasaba exactamente lo mismo, aunque no existía `scope`: de la 0.106 a la 0.117, todas las dependencias con `yield` salían antes de enviar la respuesta. Ese fallo es precisamente el que motivó el cambio de la 0.118. Con la 0.165 y el valor por defecto (`"request"`), la sesión sigue abierta hasta que se envía el último trozo.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una dependencia <code>transaccion</code> que haga commit si todo va bien y rollback si hay cualquier excepción, y que, si el commit falla, responda 409. Pruébala con un endpoint que va bien, uno que lanza <code>ValueError</code> y uno cuyo commit falla.</summary>

Para que el 409 llegue al cliente, la salida tiene que ejecutarse antes de enviar: `scope="function"`. Y el `except` tiene que relanzar.

```python
class ConflictoBD(Exception):
    pass

registro = []

def transaccion():
    tx = {"fallara_commit": False}
    try:
        yield tx
    except Exception:
        registro.append("rollback")
        raise
    try:
        if tx["fallara_commit"]:
            raise ConflictoBD()
        registro.append("commit")
    except ConflictoBD:
        registro.append("rollback")
        raise HTTPException(status_code=409, detail="conflicto")

Tx = Annotated[dict, Depends(transaccion, scope="function")]
app = FastAPI()

@app.post("/bien")
def bien(tx: Tx):
    return {"ok": True}

@app.post("/error")
def error(tx: Tx):
    raise ValueError("bug")

@app.post("/conflicto")
def conflicto(tx: Tx):
    tx["fallara_commit"] = True
    return {"ok": True}

cliente = TestClient(app, raise_server_exceptions=False)
print(cliente.post("/bien").status_code)  # => 200
print(cliente.post("/error").status_code)  # => 500
print(cliente.post("/conflicto").status_code)  # => 409
print(registro)  # => ['commit', 'rollback', 'rollback']
```

El primer `try` cubre la ejecución del endpoint: cualquier excepción provoca rollback y se relanza, como exige la 0.110. El segundo `try` cubre el commit, que solo se intenta si el endpoint fue bien. Como la dependencia es de función, la `HTTPException` del commit fallido todavía puede convertirse en la respuesta.
</details>

<details class="ej" markdown="1">
<summary>3. Tu API llama a un servicio de terceros que admite como mucho 10 peticiones simultáneas. Tienes la dependencia <code>cliente_externo</code> y la usas en tres routers distintos, escribiendo <code>Depends(cliente_externo, max_concurrency=10)</code> en cada endpoint. En producción, con 4 workers, el servicio te devuelve errores 429. ¿Por qué? ¿Cómo lo arreglas?</summary>

Hay dos problemas que se multiplican:

- Cada `Depends(...)` escrito por separado crea su propio semáforo. Si hay, por ejemplo, 12 endpoints, el límite real por proceso es 12 × 10 = 120.
- El semáforo vive en el bucle de eventos de cada proceso. Con 4 workers, otra multiplicación por 4.

Para el primero: define el límite una sola vez y reutilízalo, por ejemplo `ClienteExterno = Annotated[Cliente, Depends(cliente_externo, max_concurrency=...)]` en un módulo común, y usa `ClienteExterno` en todos los endpoints. Para el segundo: reparte el límite entre los procesos (con 4 workers, `max_concurrency=2`, que da 8 en total, dejando margen) o, si el límite es estricto o el número de workers cambia, usa un limitador compartido fuera del proceso, como un contador en Redis. Y añade reintentos con espera ante un 429, porque los límites del proveedor suelen ser también por segundo, no solo por simultaneidad.
</details>
