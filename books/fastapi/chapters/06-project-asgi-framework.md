# Proyecto: tu propio micro-framework ASGI

En este proyecto vas a construir un framework web pequeño, de menos de 200 líneas, que habla ASGI directamente: sin Starlette, sin FastAPI, solo la biblioteca estándar. Tendrá un router con parámetros tipados en la ruta, objetos `Peticion` y `Respuesta`, conversión automática de diccionarios a JSON, errores HTTP, 404 y 405, un 500 que no tumba el proceso, middleware ASGI y endpoints síncronos que se ejecutan en un hilo. Es, a escala, lo que hace Starlette.

Antes de empezar, repasa el protocolo ASGI y los mensajes `http.request`, `http.response.start` y `http.response.body` (capítulo 3), la diferencia entre `def` y `async def` en un servidor (capítulo 4) y cómo están hechos `Request`, `Response`, el `Router` y la pila de middleware de Starlette (capítulo 5). No necesitas red ni servidor: las pruebas llaman a tu app a mano con `asyncio.run`, igual que hiciste en el capítulo 3.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Las pistas de cada etapa están plegadas; ábrelas solo si te atascas. La solución completa está al final. Es normal tardar un par de tardes: lo valioso es pelearte con los mensajes ASGI tú mismo.

## Qué vas a construir

```py
app = MiniApp()

@app.get("/usuarios/{id:int}")
async def ver_usuario(peticion):
    return {"id": peticion.path_params["id"]}      # dict -> JSON

@app.post("/usuarios")
async def crear_usuario(peticion):
    datos = await peticion.json()                  # cuerpo leído de receive, en trozos
    return Respuesta.json({"creado": datos["nombre"]}, status=201)

@app.get("/privado")
async def privado(peticion):
    raise ErrorHTTP(403, "prohibido")              # -> 403 {"detalle": "prohibido"}

@app.get("/informe")
def informe(peticion):                             # def: se ejecuta en un hilo
    return "texto plano"

app.add_middleware(Cronometro)                     # middleware ASGI puro

# GET /usuarios/42        -> 200 {"id": 42}
# GET /usuarios/ana       -> 404 {"detalle": "no encontrado"}   ({id:int} no casa)
# DELETE /usuarios/42     -> 405, cabecera Allow: GET
# una excepción cualquiera -> 500 {"detalle": "error interno"}
```

Como es una aplicación ASGI de verdad, al terminar podrás servirla con `uvicorn main:app` y probarla con el navegador o con `curl`.

## Las pruebas

La función `comprobar` recibe tus tres clases. Dentro define `llamar`, un "servidor de mentira": construye el `scope`, entrega el cuerpo **en dos trozos** (para que tengas que juntarlos con `more_body`), recoge los mensajes que envía tu app y devuelve el estado, las cabeceras y el cuerpo. Las pruebas van por etapas: si fallan las de la etapa 3, el resto aún no importa.

```python
def comprobar(MiniApp, Respuesta, ErrorHTTP):
    import asyncio
    import json
    import threading

    def llamar(app, metodo, ruta, cuerpo=b"", cabeceras=()):
        ruta, _, query = ruta.partition("?")
        scope = {
            "type": "http", "method": metodo, "path": ruta,
            "query_string": query.encode(),
            "headers": [(k.lower().encode(), v.encode()) for k, v in cabeceras],
        }
        mitad = len(cuerpo) // 2  # el cuerpo llega en dos trozos
        mensajes = [
            {"type": "http.request", "body": cuerpo[:mitad], "more_body": True},
            {"type": "http.request", "body": cuerpo[mitad:], "more_body": False},
        ]
        enviados = []

        async def receive():
            return mensajes.pop(0) if mensajes else {"type": "http.disconnect"}

        async def send(mensaje):
            enviados.append(mensaje)

        asyncio.run(app(scope, receive, send))
        inicio, *cuerpos = enviados
        assert inicio["type"] == "http.response.start", inicio
        cabeceras_resp = {k.decode(): v.decode() for k, v in inicio["headers"]}
        return inicio["status"], cabeceras_resp, b"".join(m.get("body", b"") for m in cuerpos)

    app = MiniApp()

    # Etapa 1: respuestas
    r = Respuesta("hola ñ", status=201, headers={"X-Uno": "1"})
    status, cab, cuerpo = llamar(r, "GET", "/")
    assert status == 201 and cuerpo == "hola ñ".encode()
    assert cab["content-length"] == "7", "content-length cuenta bytes"
    assert cab["content-type"] == "text/plain; charset=utf-8" and cab["x-uno"] == "1"
    status, cab, cuerpo = llamar(Respuesta.json({"año": 1}), "GET", "/")
    assert json.loads(cuerpo) == {"año": 1} and cab["content-type"] == "application/json"

    # Etapa 2: rutas con parámetros
    @app.get("/")
    async def inicio(peticion):
        return Respuesta("inicio")

    @app.get("/usuarios/{id:int}")
    async def ver_usuario(peticion):
        return {"id": peticion.path_params["id"]}

    @app.get("/usuarios/{nombre}/fotos/{foto}")
    async def ver_foto(peticion):
        return peticion.path_params

    assert llamar(app, "GET", "/")[2] == b"inicio"
    status, cab, cuerpo = llamar(app, "GET", "/usuarios/42")
    assert status == 200 and json.loads(cuerpo) == {"id": 42}
    assert json.loads(llamar(app, "GET", "/usuarios/ana/fotos/7")[2]) == {"nombre": "ana", "foto": "7"}
    assert llamar(app, "GET", "/usuarios/ana")[0] == 404, "{id:int} no casa con 'ana'"
    assert llamar(app, "GET", "/usuarios/42/extra")[0] == 404

    # Etapa 3: métodos y 405
    @app.post("/usuarios")
    async def crear_usuario(peticion):
        datos = await peticion.json()
        return Respuesta.json({"creado": datos["nombre"]}, status=201)

    status, cab, _ = llamar(app, "DELETE", "/usuarios/42")
    assert status == 405 and cab["allow"] == "GET"

    # Etapa 4: la petición
    @app.get("/buscar")
    async def buscar(peticion):
        return {
            "q": peticion.query_params.get("q"),
            "tags": peticion.query_params.getlist("tag"),
            "token": peticion.headers.get("authorization"),
        }

    status, _, cuerpo = llamar(app, "POST", "/usuarios", json.dumps({"nombre": "Eva"}).encode())
    assert status == 201 and json.loads(cuerpo) == {"creado": "Eva"}
    _, _, cuerpo = llamar(app, "GET", "/buscar?q=caf%C3%A9&tag=a&tag=b", cabeceras=[("Authorization", "x")])
    assert json.loads(cuerpo) == {"q": "café", "tags": ["a", "b"], "token": "x"}
    assert json.loads(llamar(app, "GET", "/buscar")[2]) == {"q": None, "tags": [], "token": None}

    # Etapa 5: errores
    @app.get("/privado")
    async def privado(peticion):
        raise ErrorHTTP(403, "prohibido")

    @app.get("/roto")
    async def roto(peticion):
        return 1 / 0

    status, cab, cuerpo = llamar(app, "GET", "/privado")
    assert status == 403 and json.loads(cuerpo) == {"detalle": "prohibido"}
    assert json.loads(llamar(app, "GET", "/nada")[2]) == {"detalle": "no encontrado"}
    status, _, cuerpo = llamar(app, "GET", "/roto")
    assert status == 500 and json.loads(cuerpo) == {"detalle": "error interno"}

    # Etapa 6: middleware y endpoints síncronos
    traza = []

    class Registro:
        def __init__(self, app, nombre):
            self.app, self.nombre = app, nombre

        async def __call__(self, scope, receive, send):
            traza.append(f"entra {self.nombre}")

            async def send_espia(mensaje):
                if mensaje["type"] == "http.response.start":
                    traza.append(f"{self.nombre} ve {mensaje['status']}")
                await send(mensaje)

            await self.app(scope, receive, send_espia)
            traza.append(f"sale {self.nombre}")

    app.add_middleware(Registro, nombre="interno")
    app.add_middleware(Registro, nombre="externo")
    llamar(app, "GET", "/privado")
    assert traza == ["entra externo", "entra interno", "interno ve 403", "externo ve 403",
                     "sale interno", "sale externo"], traza
    traza.clear()
    assert llamar(app, "GET", "/roto")[0] == 500
    assert "externo ve 500" in traza, "el 500 también pasa por el middleware"

    @app.get("/sincrono")
    def sincrono(peticion):
        return {"hilo_principal": threading.current_thread() is threading.main_thread()}

    assert json.loads(llamar(app, "GET", "/sincrono")[2]) == {"hilo_principal": False}
    return "todas las pruebas superadas"
```

## Etapa 1: la respuesta

Escribe `Respuesta(cuerpo, status=200, headers=None, media_type=...)`. Tiene que:

- Aceptar el cuerpo como `str` (lo codifica en UTF-8) o como `bytes`.
- Poner `content-type` (por defecto `text/plain; charset=utf-8`) y `content-length`, sin pisar las cabeceras que te pasen, y guardar todos los nombres en minúsculas.
- Ser una **app ASGI**: un objeto con `async def __call__(self, scope, receive, send)` que envía `http.response.start` y `http.response.body`.
- Ofrecer `Respuesta.json(datos, status=200, headers=None)`, con `content-type: application/json`.

<details class="ej" markdown="1">
<summary>Pista: el <code>content-length</code> de <code>"hola ñ"</code> no es 6</summary>

`content-length` cuenta **bytes**, no caracteres: calcula `len()` sobre el cuerpo ya codificado. Es el mismo detalle que viste en el `init_headers` de Starlette (capítulo 5). Un `content-length` mayor que el cuerpo real deja al cliente esperando bytes que nunca llegan; uno menor corta la respuesta.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué <code>Respuesta.json</code> es un <code>classmethod</code>?</summary>

Porque es un constructor alternativo: serializa con `json.dumps` y llama a `cls(...)` con el `media_type` adecuado. Usa `ensure_ascii=False` para que `"año"` viaje como UTF-8 y no como `"año"` (los dos son JSON válido, pero el primero es más corto y legible). Como es `classmethod`, si alguien hace una subclase de `Respuesta`, `Subclase.json(...)` devuelve una instancia de la subclase.
</details>

## Etapa 2: rutas con parámetros

Escribe `MiniApp` con un decorador `@app.get(patron)` que registre rutas, y su `__call__` ASGI. Los patrones admiten parámetros `{nombre}` (cualquier cosa sin `/`) y `{nombre:int}` (solo dígitos, que llegan convertidos a `int`). El endpoint recibe una petición con `path_params`. Si ninguna ruta casa, 404.

<details class="ej" markdown="1">
<summary>Pista: convierte cada patrón en una expresión regular una sola vez</summary>

Haz lo mismo que `compile_path` de Starlette: recorre el patrón con una regex que encuentre `{nombre}` o `{nombre:tipo}` (`re.finditer`), escapa con `re.escape` los trozos literales que hay entre medias y sustituye cada parámetro por un grupo con nombre: `(?P<id>[0-9]+)`. Termina con `$` para que `/usuarios/42/extra` no case con `/usuarios/{id:int}`. Guarda aparte qué función convierte cada parámetro (`int` o `str`). Compílalo al registrar la ruta, no en cada petición.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿cómo devuelvo un 404 sin escribir dos veces el código de enviar?</summary>

Tu `Respuesta` ya es una app ASGI. El router solo tiene que **decidir** qué respuesta toca y luego hacer `await respuesta(scope, receive, send)`. Separar "elegir la respuesta" de "enviarla" te simplifica las etapas siguientes.
</details>

## Etapa 3: métodos y 405

Añade `@app.post(...)` (y, si quieres, un `@app.ruta(patron, metodos)` general). Si la ruta casa pero el método no, la respuesta es **405** con la cabecera `Allow` listando los métodos que sí acepta esa ruta.

<details class="ej" markdown="1">
<summary>Pista: no respondas 405 a la primera</summary>

Puede haber otra ruta más abajo con el mismo patrón y el método correcto (un `GET /usuarios/{id}` y un `DELETE /usuarios/{id}` registrados por separado). Haz como el `Match.PARTIAL` de Starlette: si el patrón casa pero el método no, apunta sus métodos y **sigue buscando**. Solo cuando termines sin coincidencia completa decides entre 405 (si apuntaste algo) y 404.
</details>

## Etapa 4: la petición

Escribe `Peticion`, construida a partir del `scope` y de `receive`, con:

- `method`, `path` y `path_params`.
- `headers`: un diccionario con los nombres en minúsculas (ASGI ya los entrega así).
- `query_params` con `get(clave)` y `getlist(clave)`, porque `?tag=a&tag=b` es válido.
- `await body()`, que junta los trozos de `http.request` hasta `more_body: False` y los guarda, y `await json()`.

Además, haz que el endpoint pueda devolver un `dict` o una `list` (se convierte en JSON), un `str` (texto plano) o una `Respuesta` (se usa tal cual).

<details class="ej" markdown="1">
<summary>Pista: decodificar la query string</summary>

No la partas a mano por `&` y `=`: los valores vienen codificados (`caf%C3%A9` es `café`, `+` es un espacio). `urllib.parse.parse_qsl(texto, keep_blank_values=True)` devuelve la lista de pares ya decodificados, respetando repeticiones y orden. Guarda esa lista: `getlist` filtra por clave y `get` devuelve el último valor (como Starlette).
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué guardar el cuerpo?</summary>

`receive` es un canal: cada mensaje se entrega una sola vez. Si `json()` llama a `body()` y luego alguien vuelve a llamar a `body()`, la segunda lectura no tendría nada que leer (o se quedaría esperando un mensaje que no llega). Guárdalo en un atributo la primera vez, como hace Starlette con `request._body` (capítulo 5). Y trata `http.disconnect`: si llega en mitad del cuerpo, el cliente se ha ido.
</details>

## Etapa 5: errores

Crea `ErrorHTTP(status, detalle, headers=None)`. Si un endpoint la lanza, la respuesta es `{"detalle": ...}` con ese código. El 404 y el 405 también deben salir como JSON con `detalle`. Y cualquier otra excepción se convierte en un **500** con `{"detalle": "error interno"}`: una petición rota no puede dejar al cliente sin respuesta.

<details class="ej" markdown="1">
<summary>Pista: un solo sitio para todos los errores</summary>

Haz que el router **lance** `ErrorHTTP(404, ...)` y `ErrorHTTP(405, ..., {"Allow": ...})` en lugar de construir la respuesta. Así hay un único `try/except` alrededor de "enrutar y ejecutar el endpoint" que convierte cualquier `ErrorHTTP` en su respuesta JSON y cualquier otra `Exception` en un 500. Es exactamente por qué el `Router` de Starlette lanza `HTTPException(404)` cuando está dentro de una app: para que el manejo de errores esté en un solo sitio.

Captura `Exception`, no `BaseException`: `asyncio.CancelledError` y `KeyboardInterrupt` heredan de `BaseException` y deben seguir propagándose. En un framework real, además, registrarías el traceback en el log antes de responder.
</details>

## Etapa 6: middleware y endpoints síncronos

Añade `app.add_middleware(clase, **opciones)`. Un middleware es una clase ASGI pura que recibe la app interior como primer argumento, como en Starlette. Cada `add_middleware` coloca el nuevo middleware **por fuera** de los anteriores. Tiene que funcionar aunque la app ya haya atendido peticiones, y los middleware deben ver también las respuestas de error (403, 404, 500).

Por último, si el endpoint es una función normal (`def`), ejecútalo en un hilo para no bloquear el bucle (capítulo 4).

<details class="ej" markdown="1">
<summary>Pista: construir la pila</summary>

Guarda la lista de `(clase, opciones)` y construye la pila envolviendo de dentro hacia fuera, igual que `build_middleware_stack`: empieza por la función que enruta y maneja errores, y recorre la lista al revés haciendo `app = clase(app, **opciones)`. Guarda el resultado y, cuando alguien añada un middleware, invalídalo (ponlo a `None`) para reconstruirlo en la siguiente petición. Starlette, en cambio, prohíbe añadir middleware una vez arrancada la app: es más seguro, pero aquí simplifica las pruebas.

Para que los middleware vean el 500, el `try/except` de la etapa 5 tiene que quedar **por dentro** de ellos. Es una decisión distinta de la de Starlette, donde `ServerErrorMiddleware` está por fuera y tu middleware ve la excepción, no un 500.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿cómo sé si el endpoint es <code>async</code>?</summary>

`inspect.iscoroutinefunction(endpoint)`. Si lo es, `await endpoint(peticion)`. Si no, `await asyncio.to_thread(endpoint, peticion)`, que lo ejecuta en el pool de hilos del bucle. Starlette usa `anyio.to_thread.run_sync` con su limitador de 40 hilos; para este proyecto, `asyncio.to_thread` basta. Ojo con los objetos con `__call__` asíncrono o los `functools.partial`: Starlette los trata en `is_async_callable`; aquí puedes ignorarlos.
</details>

## Para ir más allá

- **Lifespan.** Atiende `scope["type"] == "lifespan"`: lee `lifespan.startup`, ejecuta un `@asynccontextmanager` hasta su `yield`, responde `lifespan.startup.complete`, y al recibir `lifespan.shutdown` sal del contexto y responde `lifespan.shutdown.complete` (capítulo 3).
- **`url_for`.** Dale nombre a cada ruta y genera la URL a partir de los parámetros: `app.url_for("ver_usuario", id=42)` → `/usuarios/42`.
- **Sub-aplicaciones.** Implementa `app.mount("/api", otra_app)`: si la ruta empieza por el prefijo, pásale a la otra app un `scope` con `root_path` ampliado.
- **Streaming.** Una `RespuestaStreaming` que recibe un generador asíncrono y envía un `http.response.body` por trozo con `more_body: True`.
- **Validación por firma.** El salto a FastAPI: en vez de recibir `peticion`, que el endpoint declare `def ver(id: int, q: str | None = None)` y tu framework lea la firma con `inspect.signature` y saque cada argumento de `path_params` o de la query, convirtiéndolo según la anotación. Es justo lo que verás en los capítulos 7 y 8.
- Sírvelo con `uvicorn main:app` y compara con `curl -i` las cabeceras de tu framework con las de Starlette para el mismo endpoint.

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```python
import asyncio
import inspect
import json
import re
from urllib.parse import parse_qsl


class ErrorHTTP(Exception):
    def __init__(self, status, detalle, headers=None):
        super().__init__(detalle)
        self.status, self.detalle, self.headers = status, detalle, headers


class Respuesta:
    def __init__(self, cuerpo=b"", status=200, headers=None, media_type="text/plain; charset=utf-8"):
        self.cuerpo = cuerpo.encode("utf-8") if isinstance(cuerpo, str) else cuerpo
        self.status = status
        self.headers = {k.lower(): v for k, v in (headers or {}).items()}
        self.headers.setdefault("content-type", media_type)
        self.headers["content-length"] = str(len(self.cuerpo))

    @classmethod
    def json(cls, datos, status=200, headers=None):
        cuerpo = json.dumps(datos, ensure_ascii=False, separators=(",", ":"))
        return cls(cuerpo, status, headers, media_type="application/json")

    async def __call__(self, scope, receive, send):
        cabeceras = [(k.encode("latin-1"), v.encode("latin-1")) for k, v in self.headers.items()]
        await send({"type": "http.response.start", "status": self.status, "headers": cabeceras})
        await send({"type": "http.response.body", "body": self.cuerpo})


class Parametros:
    """Query string: varios valores por clave, como en Starlette."""

    def __init__(self, query_string):
        self._pares = parse_qsl(query_string, keep_blank_values=True)

    def get(self, clave, defecto=None):
        for k, v in reversed(self._pares):
            if k == clave:
                return v
        return defecto

    def getlist(self, clave):
        return [v for k, v in self._pares if k == clave]


class Peticion:
    def __init__(self, scope, receive):
        self.scope, self._receive = scope, receive
        self.method, self.path = scope["method"], scope["path"]
        self.path_params = scope.get("path_params", {})
        self.query_params = Parametros(scope.get("query_string", b"").decode("latin-1"))
        self.headers = {k.decode("latin-1"): v.decode("latin-1") for k, v in scope["headers"]}
        self._cuerpo = None

    async def body(self):
        if self._cuerpo is None:
            trozos = []
            while True:
                mensaje = await self._receive()
                if mensaje["type"] == "http.disconnect":
                    raise ErrorHTTP(400, "cliente desconectado")
                trozos.append(mensaje.get("body", b""))
                if not mensaje.get("more_body", False):
                    break
            self._cuerpo = b"".join(trozos)
        return self._cuerpo

    async def json(self):
        try:
            return json.loads(await self.body())
        except ValueError:
            raise ErrorHTTP(400, "JSON no válido")


CONVERTIDORES = {"str": (r"[^/]+", str), "int": (r"[0-9]+", int)}
PARAMETRO = re.compile(r"{([a-zA-Z_]\w*)(?::(\w+))?}")


class Ruta:
    def __init__(self, patron, metodos, endpoint):
        self.metodos, self.endpoint = set(metodos), endpoint
        self.conversiones = {}
        regex, posicion = "^", 0
        for m in PARAMETRO.finditer(patron):
            nombre, tipo = m.group(1), m.group(2) or "str"
            expresion, conversion = CONVERTIDORES[tipo]
            regex += re.escape(patron[posicion:m.start()]) + f"(?P<{nombre}>{expresion})"
            self.conversiones[nombre] = conversion
            posicion = m.end()
        self.regex = re.compile(regex + re.escape(patron[posicion:]) + "$")

    def casa(self, ruta):
        m = self.regex.match(ruta)
        if m is None:
            return None
        return {k: self.conversiones[k](v) for k, v in m.groupdict().items()}


def a_respuesta(resultado):
    if isinstance(resultado, Respuesta):
        return resultado
    if isinstance(resultado, (dict, list)):
        return Respuesta.json(resultado)
    if isinstance(resultado, str):
        return Respuesta(resultado)
    raise TypeError(f"no sé convertir {type(resultado).__name__} en respuesta")


class MiniApp:
    def __init__(self):
        self.rutas = []
        self._middleware = []  # de fuera hacia dentro
        self._pila = None

    # --- registro de rutas
    def ruta(self, patron, metodos):
        def decorador(endpoint):
            self.rutas.append(Ruta(patron, metodos, endpoint))
            return endpoint
        return decorador

    def get(self, patron):
        return self.ruta(patron, ["GET"])

    def post(self, patron):
        return self.ruta(patron, ["POST"])

    def add_middleware(self, clase, **opciones):
        self._middleware.insert(0, (clase, opciones))
        self._pila = None  # se reconstruye en la próxima petición

    # --- ASGI
    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return  # este micro-framework solo habla HTTP
        if self._pila is None:
            pila = self._con_errores
            for clase, opciones in reversed(self._middleware):
                pila = clase(pila, **opciones)
            self._pila = pila
        await self._pila(scope, receive, send)

    async def _con_errores(self, scope, receive, send):
        try:
            respuesta = await self._enrutar(scope, receive)
        except ErrorHTTP as e:
            respuesta = Respuesta.json({"detalle": e.detalle}, e.status, e.headers)
        except Exception:
            respuesta = Respuesta.json({"detalle": "error interno"}, 500)
        await respuesta(scope, receive, send)

    async def _enrutar(self, scope, receive):
        permitidos = set()
        for ruta in self.rutas:
            parametros = ruta.casa(scope["path"])
            if parametros is None:
                continue
            if scope["method"] not in ruta.metodos:
                permitidos |= ruta.metodos
                continue
            scope["path_params"] = parametros
            peticion = Peticion(scope, receive)
            if inspect.iscoroutinefunction(ruta.endpoint):
                resultado = await ruta.endpoint(peticion)
            else:
                resultado = await asyncio.to_thread(ruta.endpoint, peticion)
            return a_respuesta(resultado)
        if permitidos:
            raise ErrorHTTP(405, "método no permitido", {"Allow": ", ".join(sorted(permitidos))})
        raise ErrorHTTP(404, "no encontrado")


print(comprobar(MiniApp, Respuesta, ErrorHTTP))  # => todas las pruebas superadas
```

Detalles que merece la pena mirar:

- `Respuesta` es a la vez un objeto y una app ASGI. Eso permite que el router solo **elija** la respuesta y luego la invoque, igual que hace Starlette con `await response(scope, receive, send)`.
- El router no responde 404 ni 405: los **lanza**. Así `_con_errores` es el único sitio que convierte excepciones en respuestas, y las rutas, el cuerpo inválido (`ErrorHTTP(400)`) y los endpoints comparten el mismo camino.
- El 405 solo se decide al terminar de recorrer todas las rutas, acumulando los métodos de las coincidencias parciales. Es el papel de `Match.PARTIAL` en Starlette.
- La pila de middleware se construye perezosamente y se invalida con cada `add_middleware`. `insert(0, ...)` más el recorrido con `reversed` hacen que el último middleware añadido quede por fuera, como en Starlette.
- El manejo de errores está **por dentro** de los middleware, así que estos ven siempre una respuesta (también el 500). Starlette tiene dos capas: `ExceptionMiddleware` por dentro (como aquí) para los errores esperados, y `ServerErrorMiddleware` por fuera para lo inesperado, que además relanza la excepción para que el servidor la registre. Aquí la excepción se traga: en un proyecto real tendrías que registrarla.
- `Peticion` guarda el cuerpo tras la primera lectura y trata `http.disconnect`. Con un `receive` que entrega el cuerpo en dos trozos, una versión que solo leyera el primer mensaje fallaría las pruebas: por eso `llamar` lo parte a propósito.
- Los endpoints `def` van a `asyncio.to_thread` y por eso la prueba ve un hilo distinto del principal. Sin eso, un `time.sleep` en un endpoint síncrono bloquearía todas las peticiones (capítulo 4).
</details>
