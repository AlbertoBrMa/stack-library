# Proyecto: tu propio servidor HTTP y mini framework

Este es el proyecto final, y el que más conecta con tu trabajo diario. Vas a construir, desde un socket, un servidor web que entiende HTTP, y encima un mini framework al estilo de FastAPI: rutas con decoradores, parámetros sacados de la firma de la función, conversión de tipos, respuestas JSON, errores 404, 405 y 422, y endpoints asíncronos que se atienden a la vez. Cuando termines, sabrás qué hace cada capa que hay entre una petición del navegador y tu función.

Usarás piezas de todo el libro: bytes y texto (capítulo 5), decoradores (capítulo 11), `inspect.signature` y `get_type_hints` (capítulo 13), excepciones (capítulo 15), hilos (capítulo 20) y `asyncio` (capítulo 21).

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Pide ayuda solo para entender conceptos (con el botón de cada sección), no para escribir el código. Las pistas están plegadas y la solución, al final.

## Qué vas a construir

```py
app = App()

@app.get("/productos")
def listar(categoria: str, pagina: int = 1):
    return {"categoria": categoria, "pagina": pagina}

@app.get("/productos/{id}")
async def detalle(id: int):
    await asyncio.sleep(0.1)  # simula una consulta lenta
    return {"id": id, "nombre": f"producto {id}"}

@app.post("/productos")
def crear(cuerpo: dict):
    return {"creado": cuerpo["nombre"]}, 201

asyncio.run(servir_para_siempre(app, "127.0.0.1", 8000))
```

Y con eso, desde otra terminal:

```text
$ curl "http://127.0.0.1:8000/productos?categoria=libros&pagina=2"
{"categoria": "libros", "pagina": 2}

$ curl "http://127.0.0.1:8000/productos?pagina=dos"
{"errores": ["categoria: obligatorio", "pagina: se esperaba int"]}      ← 422

$ curl -X DELETE http://127.0.0.1:8000/productos/1
{"error": "método no permitido"}                                       ← 405
```

## Las pruebas

Tu código tiene que ofrecer dos cosas: una clase `App` con los decoradores `get` y `post`, y una función asíncrona `servir(app, host, puerto)` que arranque el servidor y devuelva el objeto servidor de `asyncio` (sin quedarse esperando para siempre). Las pruebas arrancan tu servidor en un puerto libre y le envían peticiones HTTP escritas a mano:

```python
import asyncio
import json
import time


async def _peticion(puerto, texto):
    lector, escritor = await asyncio.open_connection("127.0.0.1", puerto)
    escritor.write(texto.encode("utf-8"))
    await escritor.drain()
    respuesta = await lector.read()  # el servidor cierra al terminar
    escritor.close()
    cabecera, _, cuerpo = respuesta.partition(b"\r\n\r\n")
    estado = int(cabecera.split(b" ")[1])
    return estado, json.loads(cuerpo) if cuerpo else None


def _get(ruta):
    return f"GET {ruta} HTTP/1.1\r\nHost: test\r\n\r\n"


def _post(ruta, datos):
    cuerpo = json.dumps(datos, ensure_ascii=False).encode("utf-8")
    return (f"POST {ruta} HTTP/1.1\r\nHost: test\r\nContent-Type: application/json\r\n"
            f"Content-Length: {len(cuerpo)}\r\n\r\n") + cuerpo.decode("utf-8")


def comprobar(App, servir):
    app = App()

    @app.get("/productos")
    def listar(categoria: str, pagina: int = 1):
        return {"categoria": categoria, "pagina": pagina}

    @app.get("/productos/{id}")
    def detalle(id: int):
        return {"id": id}

    @app.post("/productos")
    def crear(cuerpo: dict):
        return {"creado": cuerpo["nombre"]}, 201

    @app.get("/lento-async")
    async def lento_async():
        await asyncio.sleep(0.3)
        return {"ok": True}

    @app.get("/lento-sync")
    def lento_sync():
        time.sleep(0.3)  # bloqueante: el framework debe sacarlo del bucle
        return {"ok": True}

    async def pruebas():
        servidor = await servir(app, "127.0.0.1", 0)  # puerto 0: el sistema elige uno libre
        puerto = servidor.sockets[0].getsockname()[1]
        try:
            # Etapas 1 y 2: rutas, parámetros de ruta, 404 y 405
            assert await _peticion(puerto, _get("/productos/7")) == (200, {"id": 7})
            assert (await _peticion(puerto, _get("/nada")))[0] == 404
            assert (await _peticion(puerto, "DELETE /productos/7 HTTP/1.1\r\n\r\n"))[0] == 405

            # Etapa 3: query string, conversión de tipos, 422 y cuerpo JSON
            ok = await _peticion(puerto, _get("/productos?categoria=libros&pagina=2"))
            assert ok == (200, {"categoria": "libros", "pagina": 2}), ok
            estado, error = await _peticion(puerto, _get("/productos?pagina=dos"))
            assert estado == 422 and len(error["errores"]) == 2, error
            assert (await _peticion(puerto, _get("/productos/abc")))[0] == 422
            creado = await _peticion(puerto, _post("/productos", {"nombre": "Cañón"}))
            assert creado == (201, {"creado": "Cañón"}), creado

            # Etapa 4: concurrencia
            for ruta in ("/lento-async", "/lento-sync"):
                inicio = time.perf_counter()
                await asyncio.gather(*(_peticion(puerto, _get(ruta)) for _ in range(3)))
                duracion = time.perf_counter() - inicio
                assert duracion < 0.6, f"{ruta}: 3 peticiones tardaron {duracion:.2f} s"
        finally:
            servidor.close()
            await servidor.wait_closed()
        return "todas las pruebas superadas"

    return asyncio.run(pruebas())
```

## Etapa 1: un servidor con sockets

### HTTP es texto sobre TCP

Antes de abrir un socket, mira lo que viaja de verdad por la red. Una petición HTTP/1.1 es **texto** (codificado como bytes) enviado por una conexión TCP:

```text
GET /productos?categoria=libros&pagina=2 HTTP/1.1\r\n
Host: localhost:8000\r\n
Accept: application/json\r\n
\r\n
```

- Primera línea: **método**, **ruta** (con la query string después de `?`) y versión.
- Después, **cabeceras**: una por línea, `Nombre: valor`.
- Una **línea en blanco** (`\r\n\r\n`) marca el final de las cabeceras.
- Si hay cuerpo (en un POST, por ejemplo), va después, y la cabecera `Content-Length` dice cuántos bytes ocupa.

La respuesta tiene la misma forma:

```text
HTTP/1.1 200 OK\r\n
Content-Type: application/json\r\n
Content-Length: 27\r\n
Connection: close\r\n
\r\n
{"categoria": "libros", ...}
```

Fíjate en que `Content-Length` cuenta **bytes**, no caracteres: si el JSON tiene una `ñ`, ocupa un byte más de lo que dice `len()` sobre el texto (capítulo 5). Es un bug clásico al escribir un servidor a mano.

Puedes ver esto mismo con herramientas reales: `curl -v http://localhost:8000/docs` contra una app de FastAPI te enseña las líneas que envía y recibe.

### El servidor

Antes de usar `asyncio`, escribe la versión más básica posible, con el módulo `socket` y sin ningún framework. No hace falta que pase las pruebas; es para que veas el mecanismo desnudo:

1. Crea un socket TCP, haz `bind(("127.0.0.1", 8000))` y `listen()`.
2. En un bucle infinito: `accept()` (espera a que alguien se conecte), lee los bytes de la petición hasta encontrar `b"\r\n\r\n"`, decodifícalos, separa la primera línea en método, ruta y versión, y responde con un texto fijo que tenga la forma de una respuesta HTTP. Después, cierra la conexión.
3. Abre `http://127.0.0.1:8000/hola` en el navegador. Si ves tu texto, acabas de escribir un servidor web.

<details class="ej" markdown="1">
<summary>Pista: el navegador se queda cargando o muestra un error</summary>

Revisa tres cosas: que las líneas terminen en `\r\n` (no solo `\n`), que haya una línea en blanco entre las cabeceras y el cuerpo, y que `Content-Length` sea la longitud del cuerpo **en bytes** (`len(cuerpo.encode("utf-8"))`). Si el navegador cree que faltan bytes, se queda esperando.
</details>

<details class="ej" markdown="1">
<summary>Pista: "Address already in use" al reiniciar el servidor</summary>

El sistema operativo mantiene el puerto reservado un rato después de cerrar el socket. Antes del `bind`, añade `sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)`.
</details>

Haz una prueba reveladora: añade un `time.sleep(5)` antes de responder y lanza dos peticiones a la vez desde dos terminales, con `curl http://127.0.0.1:8000/hola`. La segunda tarda 10 segundos: tu servidor atiende **una conexión cada vez**. Lo arreglarás en la etapa 4. (No lo pruebes con dos pestañas del navegador: muchos navegadores no envían a la vez dos peticiones idénticas a la misma URL, sino que esperan a que termine la primera, y verías la espera incluso con un servidor concurrente. Si usas el navegador, pide URL distintas, como `/hola?a=1` y `/hola?a=2`.)

## Etapa 2: rutas con decoradores

Ahora pasa a `asyncio` (`asyncio.start_server` te da un `StreamReader` y un `StreamWriter` por conexión, en lugar de un socket) y crea la clase `App`:

- `app.get(ruta)` y `app.post(ruta)` son decoradores con parámetros (capítulo 11) que **registran** la función y la devuelven sin envolver, como en el capítulo 11 ("Decoradores que registran").
- Las rutas pueden tener parámetros: `/productos/{id}`. Conviértelas en una expresión regular al registrarlas: `/productos/(?P<id>[^/]+)`.
- Al llegar una petición, busca la ruta que encaje. Si ninguna encaja, **404**. Si encaja la ruta pero no el método, **405**.
- Si la función devuelve un `dict` o una `list`, responde con JSON y estado 200. Si devuelve una tupla `(datos, estado)`, usa ese estado.

<details class="ej" markdown="1">
<summary>Pista: de <code>/productos/{id}</code> a una expresión regular</summary>

```py
import re
patron = "^" + re.sub(r"\{(\w+)\}", r"(?P<\1>[^/]+)", "/productos/{id}") + "$"
m = re.match(patron, "/productos/42")
m.groupdict()  # {'id': '42'}
```

Los valores salen siempre como **texto**: la conversión a `int` llega en la etapa 3.
</details>

## Etapa 3: parámetros desde la firma

Este es el corazón de FastAPI. Para cada parámetro de la función del endpoint (`inspect.signature`, capítulo 13):

- Si su nombre está en los parámetros de la ruta, el valor sale de ahí.
- Si se llama `cuerpo`, sale del cuerpo de la petición, parseado como JSON (lee `Content-Length` bytes después de las cabeceras).
- Si no, sale de la query string (`urllib.parse.urlsplit` y `parse_qs`).
- Convierte cada valor al tipo anotado (`get_type_hints`). Si falta uno obligatorio o la conversión falla, apunta el error y, al final, responde **422** con **todos** los errores.

Es una ampliación directa del ejercicio 3 del capítulo 13.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo leo el cuerpo con asyncio?</summary>

Lee primero las cabeceras con `await lector.readuntil(b"\r\n\r\n")`. Busca entre ellas `Content-Length` (sin distinguir mayúsculas: las cabeceras HTTP no las distinguen) y lee exactamente esos bytes con `await lector.readexactly(n)`. Después, `json.loads(cuerpo.decode("utf-8"))`.
</details>

## Etapa 4: atender a varios a la vez

Con `asyncio.start_server`, cada conexión se atiende en su propia tarea, así que los endpoints `async def` que hacen `await` ya se atienden a la vez. Pero un endpoint normal (`def`) que haga algo bloqueante (`time.sleep`, una consulta con un driver síncrono) **congela todo el bucle de eventos**, como viste en el capítulo 21.

Haz lo mismo que FastAPI: si la función del endpoint es una corrutina (`inspect.iscoroutinefunction`), haz `await`; si es una función normal, ejecútala en un hilo con `await asyncio.to_thread(funcion, **argumentos)`.

<details class="ej" markdown="1">
<summary>Pista: la prueba de "/lento-sync" falla por tiempo</summary>

Estás llamando a la función síncrona directamente dentro de la corrutina que atiende la conexión. Mientras duerme, el bucle no puede atender las otras dos conexiones, así que las tres peticiones se atienden una detrás de otra (0,9 s). Con `asyncio.to_thread`, el `time.sleep` ocurre en otro hilo (que suelta el GIL mientras duerme, capítulo 20) y el bucle queda libre.
</details>

## Etapa 5: compara con lo de verdad

Cuando pase todo, piensa en lo que **no** has hecho, porque eso es lo que te dan Uvicorn, Starlette y FastAPI:

- **HTTP de verdad**: conexiones persistentes (*keep-alive*), cuerpos troceados (*chunked*), HTTP/2, límites de tamaño para que nadie te envíe una cabecera de 1 GB, tiempos de espera, cabeceras repetidas…
- **ASGI**: la separación entre el servidor (Uvicorn), que habla HTTP con la red, y la aplicación (Starlette/FastAPI), que recibe la petición ya parseada. Es una interfaz estándar: Uvicorn llama a `await app(scope, receive, send)`, donde `scope` es un diccionario con el método, la ruta y las cabeceras. Tu `servir` y tu `App` están mezclados; separarlos así es lo que permite combinar cualquier servidor con cualquier framework.
- **Validación completa** con Pydantic (tu proyecto del capítulo 16 encaja aquí), dependencias con `Depends`, middlewares, documentación OpenAPI generada a partir de las mismas firmas.

## Para ir más allá

- Separa tu código en un servidor y una aplicación ASGI: escribe `async def app(scope, receive, send)` y pruébala con Uvicorn de verdad (`uvicorn mi_modulo:app`).
- Usa tu mini Pydantic del capítulo 16 para validar el cuerpo cuando el parámetro esté anotado con un `Modelo`.
- Añade middlewares: funciones que envuelven a la aplicación (como un decorador) para medir tiempos o añadir cabeceras.
- Mide cuántas peticiones por segundo aguanta tu servidor con una herramienta como `wrk` u `oha`, y compáralo con Uvicorn + FastAPI.

## Solución

<details class="ej" markdown="1">
<summary>Ver la solución de la etapa 1 (servidor con sockets)</summary>

```py
import socket

servidor = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
servidor.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
servidor.bind(("127.0.0.1", 8000))
servidor.listen()
print("Escuchando en http://127.0.0.1:8000")

while True:
    conexion, direccion = servidor.accept()  # bloquea hasta que llega alguien
    with conexion:
        datos = b""
        while b"\r\n\r\n" not in datos:
            trozo = conexion.recv(4096)
            if not trozo:
                break
            datos += trozo
        primera_linea = datos.split(b"\r\n")[0].decode("latin-1")
        metodo, ruta, version = primera_linea.split(" ")
        cuerpo = f"Hola desde un socket. Pediste {metodo} {ruta}".encode("utf-8")
        cabecera = (
            "HTTP/1.1 200 OK\r\n"
            "Content-Type: text/plain; charset=utf-8\r\n"
            f"Content-Length: {len(cuerpo)}\r\n"
            "Connection: close\r\n\r\n"
        ).encode("latin-1")
        conexion.sendall(cabecera + cuerpo)
```

Las cabeceras HTTP se decodifican tradicionalmente como Latin-1 (en la práctica, casi siempre son ASCII); el cuerpo, con la codificación que diga `Content-Type`.
</details>

<details class="ej" markdown="1">
<summary>Ver la solución completa del mini framework (intenta antes hacerlo tú)</summary>

```python
import asyncio
import inspect
import json
import re
from typing import get_type_hints
from urllib.parse import parse_qs, urlsplit

MOTIVOS = {200: "OK", 201: "Created", 400: "Bad Request", 404: "Not Found",
           405: "Method Not Allowed", 422: "Unprocessable Content", 500: "Internal Server Error"}


class App:
    def __init__(self):
        self.rutas = []  # (método, patrón compilado, función)

    def ruta(self, metodo, plantilla):
        patron = re.compile("^" + re.sub(r"\{(\w+)\}", r"(?P<\1>[^/]+)", plantilla) + "$")
        def decorador(funcion):
            self.rutas.append((metodo, patron, funcion))
            return funcion
        return decorador

    def get(self, plantilla):
        return self.ruta("GET", plantilla)

    def post(self, plantilla):
        return self.ruta("POST", plantilla)

    def encontrar(self, metodo, ruta):
        ruta_existe = False
        for m, patron, funcion in self.rutas:
            encaje = patron.match(ruta)
            if encaje:
                ruta_existe = True
                if m == metodo:
                    return funcion, encaje.groupdict(), None
        return None, None, (405, {"error": "método no permitido"}) if ruta_existe else (404, {"error": "no encontrado"})

    async def atender(self, metodo, objetivo, cuerpo):
        partes = urlsplit(objetivo)
        funcion, de_ruta, error = self.encontrar(metodo, partes.path)
        if error:
            return error
        query = {k: v[-1] for k, v in parse_qs(partes.query).items()}
        tipos = get_type_hints(funcion)
        argumentos, errores = {}, []
        for nombre, param in inspect.signature(funcion).parameters.items():
            if nombre in de_ruta:
                crudo = de_ruta[nombre]
            elif nombre == "cuerpo":
                try:
                    crudo = json.loads(cuerpo.decode("utf-8")) if cuerpo else None
                except (UnicodeDecodeError, json.JSONDecodeError):
                    errores.append("cuerpo: JSON no válido")
                    continue
                if crudo is None:
                    errores.append("cuerpo: obligatorio")
                    continue
            elif nombre in query:
                crudo = query[nombre]
            elif param.default is not inspect.Parameter.empty:
                continue  # se usará el valor por defecto
            else:
                errores.append(f"{nombre}: obligatorio")
                continue
            tipo = tipos.get(nombre, str)
            try:
                argumentos[nombre] = crudo if isinstance(crudo, tipo) else tipo(crudo)
            except (TypeError, ValueError):
                errores.append(f"{nombre}: se esperaba {tipo.__name__}")
        if errores:
            return 422, {"errores": errores}
        try:
            if inspect.iscoroutinefunction(funcion):
                resultado = await funcion(**argumentos)
            else:
                resultado = await asyncio.to_thread(funcion, **argumentos)
        except Exception as e:  # nivel más alto: convertir en 500
            return 500, {"error": type(e).__name__}
        if isinstance(resultado, tuple):
            datos, estado = resultado
            return estado, datos
        return 200, resultado


async def _leer_peticion(lector):
    cabecera = await lector.readuntil(b"\r\n\r\n")
    lineas = cabecera.decode("latin-1").split("\r\n")
    metodo, objetivo, _version = lineas[0].split(" ", 2)
    cabeceras = {}
    for linea in lineas[1:]:
        if ":" in linea:
            nombre, valor = linea.split(":", 1)
            cabeceras[nombre.strip().lower()] = valor.strip()
    longitud = int(cabeceras.get("content-length", 0))
    cuerpo = await lector.readexactly(longitud) if longitud else b""
    return metodo, objetivo, cuerpo


def _respuesta(estado, datos):
    cuerpo = json.dumps(datos, ensure_ascii=False).encode("utf-8")
    cabecera = (
        f"HTTP/1.1 {estado} {MOTIVOS.get(estado, '')}\r\n"
        "Content-Type: application/json; charset=utf-8\r\n"
        f"Content-Length: {len(cuerpo)}\r\n"  # bytes, no caracteres
        "Connection: close\r\n\r\n"
    ).encode("latin-1")
    return cabecera + cuerpo


async def servir(app, host, puerto):
    async def conexion(lector, escritor):
        try:
            try:
                metodo, objetivo, cuerpo = await _leer_peticion(lector)
            except (asyncio.IncompleteReadError, ValueError):
                escritor.write(_respuesta(400, {"error": "petición mal formada"}))
            else:
                estado, datos = await app.atender(metodo, objetivo, cuerpo)
                escritor.write(_respuesta(estado, datos))
            await escritor.drain()
        finally:
            escritor.close()
    return await asyncio.start_server(conexion, host, puerto)


async def servir_para_siempre(app, host, puerto):
    servidor = await servir(app, host, puerto)
    print(f"Escuchando en http://{host}:{puerto}")
    async with servidor:
        await servidor.serve_forever()


print(comprobar(App, servir))  # => todas las pruebas superadas
```

Detalles que merece la pena mirar:

- `asyncio.start_server` crea una tarea por conexión: por eso los endpoints `async` se atienden a la vez sin que hagas nada más.
- Las funciones normales van a `asyncio.to_thread`, exactamente como hace FastAPI con los endpoints `def` (capítulo 21).
- `Content-Length` se calcula sobre los bytes ya codificados. Con `ensure_ascii=False`, la `ñ` de "Cañón" viaja como dos bytes UTF-8.
- Las cabeceras se guardan en minúsculas porque HTTP no distingue mayúsculas en sus nombres.
- El `except Exception` de `atender` es uno de los pocos sitios donde capturar cualquier excepción está justificado (capítulo 15): es el nivel más alto, y lo correcto es devolver un 500 en lugar de dejar al cliente sin respuesta. En un servidor real, además, se registraría el error en el log.
- `MOTIVOS[422]` es "Unprocessable Content", el nombre actual del estándar (RFC 9110); en documentación antigua verás "Unprocessable Entity".
- La conversión `tipo(crudo)` es deliberadamente ingenua. Funciona con `int`, `float` y `str`, pero con `bool` enseña lo contrario de lo que quieres: `bool("false")` es `True`, porque cualquier cadena no vacía es verdadera. Y con `int | None` ni siquiera es llamable. Pydantic tiene una tabla de conversiones por tipo (`"false"`, `"0"`, `"no"` → `False`) y recorre las uniones con `get_origin` y `get_args` (capítulo 13); es una buena ampliación para tu versión.
</details>

## Cómo seguir aprendiendo

Has recorrido cómo ejecuta Python tu código, cómo representa y libera la memoria, cómo funcionan las estructuras de datos, los ámbitos, las funciones, las clases, los generadores, las excepciones, los imports, los entornos, los tests y la concurrencia, y lo acabas de juntar en un servidor. Algunas formas de consolidarlo:

- **Usa `dis`, `sys.getsizeof`, `tracemalloc` y un perfilador en tu propio código del trabajo.** Coge un endpoint real y perfílalo (capítulo 22).
- **Lee el código de las bibliotecas que usas.** Con lo que sabes ahora, el código fuente de Uvicorn, Starlette, FastAPI o Pydantic se entiende bastante mejor. Empieza por cómo FastAPI lee la firma de tus funciones: es tu etapa 3 con muchos más casos.
- **Cuando la IA te genere código, explícate cada línea en voz alta** usando el vocabulario de este libro: ¿esto modifica un objeto o mueve un nombre? ¿Esto es O(n) dentro de un bucle? ¿Esto bloquea el bucle de eventos? ¿Esta tarea se puede perder?
- **Fuentes de referencia:** la documentación oficial de Python (sobre todo el *Language Reference* y el *Data Model*), los "What's New" de cada versión, y la guía interna de CPython (*CPython Developer Guide* y el directorio `InternalDocs` del repositorio) si quieres bajar aún más.
