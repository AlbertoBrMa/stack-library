# Errores y manejadores de excepciones

En una API, la diferencia entre un error bien gestionado y uno mal gestionado no es si ocurre, sino **qué ve el cliente y qué queda en tus logs**. Un `KeyError` que se escapa del endpoint acaba como un `Internal Server Error` en texto plano, sin cabeceras CORS y con el traceback en la consola de Uvicorn. Una `HTTPException(404)` acaba como `{"detail": "Not Found"}`. Un `RequestValidationError` acaba como un 422 con la lista de errores de Pydantic. Las tres cosas las deciden piezas distintas de la pila.

En este capítulo vas a ver cuáles son esas piezas, en qué orden atrapan las excepciones, cómo se elige el manejador, por qué el 500 es especial y cómo separar los errores de tu dominio de los errores HTTP. Ya conoces las excepciones de Python (capítulo 15 de *Python por dentro*) y la pila de middleware de Starlette (capítulo 5); aquí las juntamos.

## Dos `HTTPException`

Hay dos clases con el mismo nombre, y conviene saber cuál es cuál:

```python
from fastapi import HTTPException
from starlette.exceptions import HTTPException as StarletteHTTPException

print(HTTPException.__mro__[1] is StarletteHTTPException)  # => True
print(StarletteHTTPException(418).detail)  # => I'm a Teapot
print(repr(HTTPException(404)))  # => HTTPException(status_code=404, detail='Not Found')
```

- La de **Starlette** (`starlette/exceptions.py`) guarda `status_code`, `detail` y `headers`. Si no das `detail`, usa la frase estándar del código (`http.client.responses`). Su tipo declara `detail` como `str`.
- La de **FastAPI** (`fastapi/exceptions.py`) es una subclase que no añade comportamiento: solo cambia la anotación de `detail` a `Any` (para que puedas pasar un `dict` o una lista) y documenta los parámetros.

Lo que importa es **quién la maneja**. FastAPI registra su manejador `http_exception_handler` para la clase de **Starlette**. Como el manejador se busca recorriendo el MRO de la excepción (lo verás enseguida), cubre las dos. Por eso una `HTTPException` de Starlette lanzada dentro de FastAPI también sale como JSON:

```python
from fastapi import FastAPI
from fastapi.testclient import TestClient

app = FastAPI()

@app.get("/fastapi")
def con_fastapi():
    raise HTTPException(404, detail={"codigo": "PEDIDO_NO_EXISTE"}, headers={"X-Traza": "abc"})

@app.get("/starlette")
def con_starlette():
    raise StarletteHTTPException(409)

cliente = TestClient(app)
r = cliente.get("/fastapi")
print(r.status_code, r.json(), r.headers["x-traza"])  # => 404 {'detail': {'codigo': 'PEDIDO_NO_EXISTE'}} abc
print(cliente.get("/starlette").json())  # => {'detail': 'Conflict'}
```

¿Y los 404 y 405 del router, cuando ninguna ruta coincide? Starlette los produce lanzando su propia `HTTPException`, así que también pasan por el manejador de FastAPI y salen como JSON:

```python
print(cliente.get("/no-existe").json())  # => {'detail': 'Not Found'}
r = cliente.post("/fastapi")
print(r.status_code, r.json(), r.headers["allow"])  # => 405 {'detail': 'Method Not Allowed'} GET
```

Moraleja práctica: **registra tus manejadores para `starlette.exceptions.HTTPException`**, no para la de FastAPI. Si registras la de FastAPI, los 404 del router y las excepciones que lancen librerías basadas en Starlette no pasarán por tu manejador.

## Dónde se captura cada excepción

Recuerda la pila que construye `FastAPI.build_middleware_stack()` (en la 0.165, de fuera hacia dentro):

```text
ServerErrorMiddleware          ← manejador de 500 / Exception
ExceptionTelemetryMiddleware   ← (interno de FastAPI)
AppBodyLimitMiddleware         ← (interno de FastAPI, max_body_size)
  …tus middleware…
ExceptionMiddleware            ← el resto de manejadores
AsyncExitStackMiddleware
router → ruta (con su propio wrap_app_handling_exceptions)
```

Al construir la pila, FastAPI reparte el diccionario `app.exception_handlers` en dos:

- Si la clave es `500` o `Exception`, el manejador va a **`ServerErrorMiddleware`**, en la capa más externa.
- Todo lo demás (clases de excepción y códigos de estado) va a **`ExceptionMiddleware`**, justo por debajo de tu middleware.

Hay un detalle más: `ExceptionMiddleware` no captura nada por sí mismo. Guarda sus manejadores en el `scope` (`scope["starlette.exception_handlers"]`) y luego envuelve la app con `wrap_app_handling_exceptions`. La **ruta** hace lo mismo (`request_response` en `fastapi/routing.py`), leyendo esos manejadores del `scope`. Así, una excepción del endpoint se maneja dentro de la propia ruta, todavía con acceso a las dependencias con `yield` abiertas, y una que salga del router (el 404) la maneja `ExceptionMiddleware`.

La búsqueda del manejador, en `starlette/_exception_handler.py`, sigue este orden:

1. Si la excepción es una `HTTPException`, busca primero un manejador registrado para su **código de estado** (`404`, `409`…).
2. Si no hay, recorre el **MRO** de la excepción (`type(exc).__mro__`) y usa el primer manejador cuya clase coincida. Por eso un manejador para `LookupError` atrapa también `KeyError`.
3. Si no encuentra ninguno, **relanza** la excepción hacia fuera.

Consecuencia importante: **las excepciones que se lanzan dentro de tu middleware no pasan por `ExceptionMiddleware`**, porque tu middleware está por encima. Una `HTTPException(401)` lanzada en un middleware no se convierte en 401: sube hasta `ServerErrorMiddleware` y se convierte en 500. Lo verás en el capítulo 18.

## Los manejadores por defecto de FastAPI

FastAPI añade tres manejadores con `setdefault` al crear la app, así que puedes sustituirlos. Están en `fastapi/exception_handlers.py` y son cortos:

- `http_exception_handler`: devuelve `JSONResponse({"detail": exc.detail}, status_code=exc.status_code, headers=exc.headers)`. Si el código no admite cuerpo (1xx, 204, 205 y 304), devuelve una `Response` vacía.
- `request_validation_exception_handler`: devuelve un 422 con `{"detail": jsonable_encoder(exc.errors())}` (capítulo 10).
- `websocket_request_validation_exception_handler`: cierra el WebSocket con el código 1008 (capítulo 21).

Que estén en un módulo importable es útil: puedes **envolverlos** en lugar de reescribirlos. Por ejemplo, para contar los errores de validación y responder exactamente igual que siempre:

```python
from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import request_validation_exception_handler

errores_de_validacion = []

async def validacion_con_metricas(request: Request, exc: RequestValidationError):
    errores_de_validacion.append(request.url.path)
    return await request_validation_exception_handler(request, exc)

app = FastAPI(exception_handlers={RequestValidationError: validacion_con_metricas})

@app.get("/usuarios/{uid}")
def leer_usuario(uid: int):
    return {"uid": uid}

r = TestClient(app).get("/usuarios/abc")
print(r.status_code, r.json()["detail"][0]["type"], errores_de_validacion)  # => 422 int_parsing ['/usuarios/abc']
```

## Registrar tus manejadores

Hay tres formas equivalentes:

1. El parámetro `exception_handlers={Clase_o_codigo: funcion}` de `FastAPI(...)`.
2. `app.add_exception_handler(Clase_o_codigo, funcion)`.
3. El decorador `@app.exception_handler(Clase_o_codigo)`.

Starlette 1.0 eliminó el decorador de su `Starlette`, pero **FastAPI lo mantiene** en la 0.165 (lo reimplementa en `fastapi/applications.py` llamando a `add_exception_handler`). Si escribes una app de Starlette pura, tienes que usar el parámetro.

Un manejador recibe `(request, exc)` y devuelve una `Response`. Puede ser `async def` o `def`; si es síncrono, Starlette lo ejecuta en el pool de hilos (capítulo 4). Un manejador registrado por **código de estado** atrapa las `HTTPException` con ese código, incluidas las tuyas:

```python
from fastapi.responses import JSONResponse

async def ruta_desconocida(request: Request, exc: StarletteHTTPException):
    return JSONResponse({"error": "no_encontrado", "ruta": request.url.path}, status_code=404)

app = FastAPI(exception_handlers={404: ruta_desconocida})

@app.get("/pedidos/{pid}")
def leer_pedido(pid: int):
    raise HTTPException(404, "El pedido no existe")

cliente = TestClient(app)
print(cliente.get("/nada").json())  # => {'error': 'no_encontrado', 'ruta': '/nada'}
print(cliente.get("/pedidos/1").json())  # => {'error': 'no_encontrado', 'ruta': '/pedidos/1'}
```

Fíjate en el segundo caso: el `detail` de tu `HTTPException` se ha perdido, porque el manejador por código **gana** al manejador por clase. Si registras un manejador para `404`, lee `exc.detail` dentro de él o romperás los mensajes de tus endpoints.

## El 500 y `ServerErrorMiddleware`

Cualquier excepción que no tenga manejador sube por toda la pila hasta `ServerErrorMiddleware` (`starlette/middleware/errors.py`). Su `__call__` hace, en esencia, esto:

```py
try:
    await self.app(scope, receive, _send)
except Exception as exc:
    if self.debug:
        response = self.debug_response(request, exc)  # traceback en HTML o texto
    elif self.handler is None:
        response = self.error_response(request, exc)  # "Internal Server Error"
    else:
        response = await self.handler(request, exc)  # tu manejador de 500/Exception
    if not response_started:
        await response(scope, receive, send)
    raise exc  # siempre relanza
```

Tres detalles que conviene tener claros:

- **Con `debug=True`**, la respuesta incluye el traceback completo: HTML si el cliente acepta `text/html` y texto plano si no. Nunca en producción.
- **Siempre relanza la excepción**, incluso si tu manejador ha respondido. No es un error: así el servidor (Uvicorn) la registra con su traceback (`Exception in ASGI application`) y `TestClient` puede hacer fallar el test.
- **Solo responde si la respuesta no había empezado.** Si el error ocurre a mitad de un streaming, ya se enviaron el código 200 y las cabeceras; no hay forma de cambiarlos. El cliente verá una respuesta cortada.

```python
def interno(request: Request, exc: Exception):
    return JSONResponse({"error": "interno"}, status_code=500)

app = FastAPI(exception_handlers={Exception: interno})

@app.get("/fallo")
def fallo():
    raise KeyError("precio")

r = TestClient(app, raise_server_exceptions=False).get("/fallo")
print(r.status_code, r.json())  # => 500 {'error': 'interno'}

try:
    TestClient(app).get("/fallo")
except KeyError as e:
    print("el test ve la excepción:", e)  # => el test ve la excepción: 'precio'
```

`TestClient` relanza por defecto las excepciones del servidor (`raise_server_exceptions=True`), que es lo que quieres en un test: ver el `KeyError`, no un 500 opaco.

!!! nota "El 500 llega sin cabeceras CORS"
    `ServerErrorMiddleware` está **por encima** de todos tus middleware, incluido `CORSMiddleware`. Su respuesta no pasa por CORS, así que no lleva `Access-Control-Allow-Origin`. El navegador la bloquea y en la consola de React ves un "error de CORS" cuando el problema real es un 500. Ante un error de CORS que solo sale en algunas peticiones, mira primero los logs del servidor.

## Registrar el traceback

Si no registras un manejador de 500, Uvicorn ya escribe el traceback en su log porque `ServerErrorMiddleware` relanza. Pero suele faltar contexto: qué ruta, qué usuario, qué id de petición. Un manejador de `Exception` es el sitio para añadirlo:

```python
import logging

registro = logging.getLogger("api")
mensajes = []

class Capturador(logging.Handler):
    def emit(self, record):
        mensajes.append((record.getMessage(), record.exc_info[0].__name__))

registro.addHandler(Capturador())
registro.propagate = False

async def error_interno(request: Request, exc: Exception):
    registro.error("Error en %s %s", request.method, request.url.path, exc_info=exc)
    return JSONResponse({"error": "interno"}, status_code=500)

app = FastAPI(exception_handlers={Exception: error_interno})

@app.get("/dividir")
def dividir():
    return 1 / 0

TestClient(app, raise_server_exceptions=False).get("/dividir")
print(mensajes)  # => [('Error en GET /dividir', 'ZeroDivisionError')]
```

Reglas para el manejador de 500:

- **No devuelvas `str(exc)` al cliente.** El mensaje de una excepción puede contener SQL, rutas de ficheros o datos de otro usuario. Devuelve un mensaje genérico y, si acaso, un id de petición para buscarlo en los logs.
- Pasa la excepción con `exc_info=exc` (o usa `registro.exception(...)` dentro de un `except`) para que quede el traceback, no solo el mensaje.
- Ten en cuenta que, como `ServerErrorMiddleware` relanza, Uvicorn **también** lo registrará. Si te molesta el duplicado, ajusta el nivel del logger `uvicorn.error`, pero no lo silencies sin tener tu propio registro.

## Errores de dominio frente a errores HTTP

Es muy tentador lanzar `HTTPException` desde cualquier sitio, también desde el servicio o el repositorio. Es un error de diseño: tu lógica de negocio pasa a depender de HTTP. El mismo servicio no se podrá usar desde una tarea de Celery, un comando de consola o un WebSocket sin arrastrar códigos de estado que no significan nada allí.

La alternativa es definir **excepciones de dominio** y traducirlas a HTTP en un único sitio, un manejador:

```python
class ErrorDeDominio(Exception):
    estado = 400

class NoEncontrado(ErrorDeDominio):
    estado = 404
    def __init__(self, recurso: str, ident: int):
        super().__init__(f"{recurso} {ident} no existe")

class SaldoInsuficiente(ErrorDeDominio):
    estado = 409

def cobrar(saldo: int, importe: int) -> int:  # capa de servicio: no sabe nada de HTTP
    if importe > saldo:
        raise SaldoInsuficiente("saldo insuficiente")
    return saldo - importe

async def dominio_a_http(request: Request, exc: ErrorDeDominio):
    return JSONResponse({"error": type(exc).__name__, "mensaje": str(exc)}, status_code=exc.estado)

app = FastAPI(exception_handlers={ErrorDeDominio: dominio_a_http})

@app.post("/cuentas/{cid}/cobros")
def crear_cobro(cid: int, importe: int):
    if cid != 1:
        raise NoEncontrado("cuenta", cid)
    return {"saldo": cobrar(100, importe)}

cliente = TestClient(app)
print(cliente.post("/cuentas/1/cobros?importe=30").json())  # => {'saldo': 70}
r = cliente.post("/cuentas/1/cobros?importe=500")
print(r.status_code, r.json())  # => 409 {'error': 'SaldoInsuficiente', 'mensaje': 'saldo insuficiente'}
print(cliente.post("/cuentas/9/cobros?importe=1").status_code)  # => 404
```

Un único manejador para la clase base cubre toda la jerarquía gracias a la búsqueda por MRO. Y como el mensaje de estas excepciones lo escribes tú pensando en el cliente, aquí sí es seguro devolverlo (a diferencia del 500).

¿Y `HTTPException`? Sigue teniendo su sitio **en la capa HTTP**: dependencias de autenticación, validaciones que solo tienen sentido en la API, endpoints. La regla práctica: si el código que lanza el error podría ejecutarse fuera de una petición, no debería saber qué es un 404.

## Errores después de empezar la respuesta

El mecanismo de manejadores tiene un límite físico: **una respuesta HTTP no se puede "deshacer"**. `wrap_app_handling_exceptions` vigila si ya se envió `http.response.start`; si la excepción llega después y tiene manejador, no puede usarlo y lanza `RuntimeError("Caught handled exception, but response already started.")`. Si no tiene manejador, sube hasta `ServerErrorMiddleware`, que la registra pero no envía nada.

```python
from fastapi.responses import StreamingResponse

app = FastAPI()

@app.get("/informe")
def informe():
    def lineas():
        yield b"cabecera\n"
        raise RuntimeError("fallo a mitad")
    return StreamingResponse(lineas())

r = TestClient(app, raise_server_exceptions=False).get("/informe")
print(r.status_code, r.text)  # => 200 cabecera
```

El cliente recibe un 200 con medio informe. En producción la conexión se corta y el cliente, con suerte, detecta que el cuerpo está incompleto. Por eso en streaming (capítulo 20) conviene validar todo lo posible **antes** de empezar a enviar y, si el formato lo permite, enviar el error como un último evento.

Las dependencias con `yield` tienen sus propias reglas para las excepciones (relanzar tras capturar, `HTTPException` después del `yield`), que viste en el capítulo 13.

## Resumen

- `fastapi.HTTPException` es una subclase de la de Starlette que solo admite un `detail` de cualquier tipo. FastAPI registra su manejador JSON para la de Starlette, así que cubre las dos y también los 404/405 del router.
- Los manejadores de `500`/`Exception` van a `ServerErrorMiddleware` (capa externa). El resto, a `ExceptionMiddleware` (bajo tu middleware) y a la propia ruta, que leen los manejadores del `scope`.
- El manejador se elige primero por código de estado (solo para `HTTPException`) y después por el MRO de la excepción. Sin manejador, la excepción sube.
- Lo que se lanza dentro de tu middleware no pasa por `ExceptionMiddleware`: acaba en 500.
- `ServerErrorMiddleware` responde (traceback con `debug=True`, texto plano o tu manejador) y **siempre relanza**, para que el servidor lo registre y los tests lo vean. Su respuesta no lleva cabeceras CORS.
- En el manejador de 500, registra con `exc_info` y no devuelvas `str(exc)`.
- Define errores de dominio sin HTTP y tradúcelos en un único manejador.
- Una respuesta que ya ha empezado no se puede cambiar: los errores a mitad de streaming producen respuestas cortadas.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Registras un manejador para `fastapi.HTTPException` que devuelve `{"error": ...}`. Tus endpoints responden con tu formato, pero una URL inexistente sigue devolviendo `{"detail": "Not Found"}`. ¿Por qué?</summary>

El 404 del router lo lanza Starlette con **su** `HTTPException`, que es la clase base. La búsqueda por MRO recorre `StarletteHTTPException → Exception → …`, y en esa lista no está la subclase de FastAPI; encuentra el manejador por defecto, registrado para la clase de Starlette, y responde con `detail`.

```python
async def mi_formato(request: Request, exc: StarletteHTTPException):
    return JSONResponse({"error": exc.detail}, status_code=exc.status_code)

app = FastAPI(exception_handlers={HTTPException: mi_formato})
print(TestClient(app).get("/x").json())  # => {'detail': 'Not Found'}

app = FastAPI(exception_handlers={StarletteHTTPException: mi_formato})
print(TestClient(app).get("/x").json())  # => {'error': 'Not Found'}
```

Registrarlo para la clase de Starlette sustituye al manejador por defecto y cubre ambas.
</details>

<details class="ej" markdown="1">
<summary>2. Haz que todos los errores de la API (HTTP, validación y 500) respondan con la misma forma: `{"error": {"codigo": ..., "mensaje": ...}}`.</summary>

Hacen falta tres manejadores, porque cada tipo de error tiene su origen. El de `Exception` irá a `ServerErrorMiddleware`; los otros dos, a `ExceptionMiddleware`.

```python
def cuerpo(codigo: str, mensaje, estado: int):
    return JSONResponse({"error": {"codigo": codigo, "mensaje": mensaje}}, status_code=estado)

async def h_http(request: Request, exc: StarletteHTTPException):
    return cuerpo(f"HTTP_{exc.status_code}", exc.detail, exc.status_code)

async def h_validacion(request: Request, exc: RequestValidationError):
    return cuerpo("VALIDACION", [e["msg"] for e in exc.errors()], 422)

async def h_interno(request: Request, exc: Exception):
    return cuerpo("INTERNO", "Error interno", 500)

app = FastAPI(exception_handlers={
    StarletteHTTPException: h_http,
    RequestValidationError: h_validacion,
    Exception: h_interno,
})

@app.get("/n/{n}")
def n(n: int):
    if n == 0:
        raise ValueError("cero")
    return {"n": n}

c = TestClient(app, raise_server_exceptions=False)
print(c.get("/otra").json())  # => {'error': {'codigo': 'HTTP_404', 'mensaje': 'Not Found'}}
print(c.get("/n/x").json()["error"]["codigo"])  # => VALIDACION
print(c.get("/n/0").json())  # => {'error': {'codigo': 'INTERNO', 'mensaje': 'Error interno'}}
```

Si cambias la forma del 422, recuerda que el esquema OpenAPI seguirá diciendo `HTTPValidationError` (capítulo 16): documenta la nueva forma con `responses=` o ajusta el esquema.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas código generado por IA y ves esto en un repositorio de SQLAlchemy: `except Exception as e: raise HTTPException(500, detail=str(e))`. ¿Qué problemas tiene?</summary>

Varios, y todos reales:

1. **Filtra información**: `str(e)` de un error de SQLAlchemy incluye la sentencia SQL y a veces los parámetros. Se lo estás enviando al cliente.
2. **Mezcla capas**: el repositorio pasa a depender de HTTP y no se puede reutilizar fuera de una petición.
3. **Pierde el traceback**: al convertirlo en `HTTPException`, el manejador por defecto la responde como un error "normal" y `ServerErrorMiddleware` nunca la ve, así que **no se registra**. El fallo desaparece de los logs.
4. **Atrapa demasiado**: `except Exception` convierte en 500 hasta errores que deberían ser otra cosa (un `NoEncontrado` de tu dominio, por ejemplo).

Lo correcto: no capturar nada en el repositorio (o capturar solo lo que sepas tratar, como una violación de unicidad, y convertirla en un error de dominio) y dejar que lo inesperado suba hasta el manejador de 500, que registra el traceback y responde con un mensaje genérico.
</details>
