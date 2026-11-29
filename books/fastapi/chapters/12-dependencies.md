# El sistema de dependencias por dentro

Casi todos los endpoints de una API real empiezan igual: sacar el usuario del token, abrir una sesión de base de datos, leer los parámetros de paginación, comprobar un permiso. Si copias esas líneas en cada función, el día que cambie la forma de autenticar tendrás que tocar cuarenta sitios. FastAPI resuelve esto con `Depends`: declaras en la firma *qué* necesitas y el framework se encarga de *cómo* conseguirlo en cada petición.

Desde fuera parece magia; por dentro es un grafo que se construye una vez al registrar la ruta y se recorre en cada petición. En este capítulo vas a ver ese grafo (el `Dependant` que ya conociste en el capítulo 8), la función que lo resuelve (`solve_dependencies`), la caché por petición, qué tipos de objetos pueden ser dependencias, en qué hilo se ejecuta cada una y cómo se combinan las dependencias de ruta, de router y de aplicación. Las dependencias con `yield` y el ciclo de vida de los recursos quedan para el capítulo 13.

## `Depends` es solo una etiqueta

Lo primero que conviene desmitificar es `Depends`. No ejecuta nada: es una función que crea un objeto `fastapi.params.Depends`, un *dataclass* congelado que guarda la configuración de la dependencia.

```python
import dataclasses
from typing import Annotated

from fastapi import Depends, FastAPI, Header
from fastapi.testclient import TestClient

def paginacion(limit: int = 10, offset: int = 0):
    return {"limit": limit, "offset": offset}

marca = Depends(paginacion)
print(type(marca).__module__, type(marca).__name__)  # => fastapi.params Depends
print([f.name for f in dataclasses.fields(marca)])  # => ['dependency', 'use_cache', 'scope', 'max_concurrency', '_concurrency']
print(marca.use_cache, marca.scope, marca.max_concurrency)  # => True None None
```

Los cuatro campos públicos son toda la configuración posible: qué llamar (`dependency`), si se reutiliza el resultado dentro de la misma petición (`use_cache`, en este capítulo), cuándo se cierra una dependencia con `yield` (`scope`) y cuántas ejecuciones simultáneas se permiten (`max_concurrency`); estos dos últimos, en el capítulo 13. El campo privado `_concurrency` es la contabilidad interna del límite de concurrencia.

Que esté congelado (`frozen=True`) no es un capricho: el mismo objeto se suele reutilizar en muchas rutas a través de un alias con `Annotated`, y si alguien pudiera modificarlo cambiaría el comportamiento de todas a la vez.

```python
try:
    marca.use_cache = False
except dataclasses.FrozenInstanceError as e:
    print(e)  # => cannot assign to field 'use_cache'
```

Lo que da significado a esa etiqueta es el lugar donde la pones: en `Annotated[tipo, Depends(...)]` o como valor por defecto de un parámetro. FastAPI la encuentra al analizar la firma, exactamente igual que encuentra un `Query` o un `Header` (capítulo 8).

## Del decorador al grafo: `get_dependant`

Cuando escribes `@app.get(...)`, la ruta llama a `get_dependant` (en `fastapi/dependencies/utils.py`) con tu endpoint. Esa función recorre la firma con `inspect.signature` y, para cada parámetro, llama a `analyze_param`, que decide qué es. Si el parámetro lleva un `Depends`, `get_dependant` **se llama a sí misma** con la función de la dependencia y guarda el resultado en la lista `dependencies` del `Dependant` padre. El resultado es un árbol de objetos `Dependant`, uno por cada función que habrá que llamar.

```python
def usuario_actual(x_user: Annotated[str, Header()] = "anónimo"):
    return x_user

def permisos(usuario: Annotated[str, Depends(usuario_actual)]):
    return f"permisos de {usuario}"

app = FastAPI()

@app.get("/panel")
def panel(
    pagina: Annotated[dict, Depends(paginacion)],
    permiso: Annotated[str, Depends(permisos)],
):
    return {"pagina": pagina, "permiso": permiso}

def arbol(dependant, nivel=0):
    nombre = getattr(dependant.call, "__name__", repr(dependant.call))
    campos = [f.alias for f in dependant.query_params + dependant.header_params]
    lineas = ["  " * nivel + f"{nombre}({', '.join(campos)})"]
    for sub in dependant.dependencies:
        lineas += arbol(sub, nivel + 1)
    return lineas

ruta = app.routes[-1]
print(arbol(ruta.dependant))  # => ['panel()', '  paginacion(limit, offset)', '  permisos()', '    usuario_actual(x-user)']
```

Fíjate en tres cosas:

- **El árbol se construye una sola vez**, al registrar la ruta. En cada petición no se vuelve a inspeccionar ninguna firma; solo se recorre el árbol ya hecho. Por eso el coste de reflexión de FastAPI se paga al arrancar, no por petición.
- **Cada nodo guarda sus propios parámetros.** `limit` y `offset` no pertenecen a `panel`, sino al nodo de `paginacion`. Para la documentación, FastAPI aplana el árbol con `get_flat_params`, y por eso `/docs` muestra `limit`, `offset` y la cabecera `x-user` como si fueran del endpoint.
- **Las dependencias pueden pedir lo mismo que un endpoint:** query, cabeceras, cuerpo, `Request`, `Response`, `BackgroundTasks`. Es el mismo `analyze_param` para todos.

```python
esquema = app.openapi()["paths"]["/panel"]["get"]["parameters"]
print([(p["name"], p["in"]) for p in esquema])  # => [('limit', 'query'), ('offset', 'query'), ('x-user', 'header')]
```

!!! nota "API pública frente a detalle interno"
    `Depends`, `Annotated`, `use_cache` y `dependencies=[...]` son API documentada. `route.dependant`, la clase `Dependant`, `get_dependant` y `solve_dependencies` son detalles de implementación: en la 0.165 están donde los cito, pero pueden cambiar de nombre o de forma en cualquier versión. Úsalos para entender y depurar, no en código de producción.

## Resolver el grafo en cada petición: `solve_dependencies`

Al llegar una petición, el manejador de la ruta (`get_request_handler`, en `fastapi/routing.py`) lee el cuerpo si hace falta y llama a `solve_dependencies` con el `Dependant` raíz. Simplificando mucho, lo que hace es esto:

```py
async def solve_dependencies(request, dependant, cache):
    valores, errores = {}, []
    for sub in dependant.dependencies:            # en el orden de la firma
        resultado = await solve_dependencies(request, sub, cache)  # recursión
        if resultado.errores:
            errores += resultado.errores
            continue                              # no se llama a 'sub'
        clave = (sub.call, scopes_oauth, scope)
        if sub.use_cache and clave in cache:
            valor = cache[clave]
        elif es_generador(sub.call):
            valor = await entrar_en_la_pila(sub.call, resultado.valores)  # capítulo 13
        elif es_corrutina(sub.call):
            valor = await sub.call(**resultado.valores)
        else:
            valor = await run_in_threadpool(sub.call, **resultado.valores)
        valores[sub.name] = valor
        cache.setdefault(clave, valor)
    # después, los parámetros propios del nodo: path, query, header, cookie, body
    valores |= validar_parametros(dependant, request)
    return valores, errores
```

De este esquema salen varias consecuencias que se notan en el trabajo diario:

1. **Es un recorrido en profundidad y secuencial.** Primero se resuelven las hojas, después sus padres y al final el endpoint. Las dependencias hermanas se ejecutan **una detrás de otra**, en el orden en que aparecen en la firma, nunca en paralelo. Si tienes dos dependencias `async` que hacen cada una una consulta de 50 ms, la petición tarda 100 ms. Si necesitas paralelismo, lánzalo tú dentro de una sola dependencia con `asyncio.gather` o un grupo de tareas (capítulo 21 de *Python por dentro*).
2. **Los errores de validación se acumulan.** Si una dependencia tiene parámetros inválidos, no se la llama, pero el recorrido sigue con las demás para recoger todos los errores. Al final, el endpoint recibe un único 422 con la lista completa.
3. **Una excepción corta el recorrido.** Si una dependencia lanza `HTTPException` (por ejemplo, un 401), las siguientes no se ejecutan, ni tampoco el endpoint.

```python
def limite(limit: int):
    return limit

def filtro(estado: str):
    return estado

app = FastAPI()

@app.get("/pedidos")
def pedidos(l: Annotated[int, Depends(limite)], e: Annotated[str, Depends(filtro)]):
    return [l, e]

cliente = TestClient(app)
r = cliente.get("/pedidos", params={"limit": "diez"})
print(r.status_code)  # => 422
print([(err["loc"], err["type"]) for err in r.json()["detail"]])  # => [(['query', 'limit'], 'int_parsing'), (['query', 'estado'], 'missing')]
```

Los dos errores vienen de dependencias distintas y aun así llegan juntos. Es la misma idea de "acumular en vez de parar en el primero" que viste en Pydantic (capítulo 10).

## La caché por petición y `use_cache`

Mira de nuevo el esquema: antes de llamar a una dependencia, `solve_dependencies` busca su clave en un diccionario `dependency_cache`. Ese diccionario se crea al empezar la petición y se tira al terminarla. Si dos ramas del árbol piden la misma dependencia, solo se ejecuta una vez y ambas reciben el **mismo objeto**.

```python
llamadas = []

def usuario(x_user: Annotated[str, Header()] = "ana"):
    llamadas.append("usuario")
    return x_user

def rol(u: Annotated[str, Depends(usuario)]):
    llamadas.append("rol")
    return f"rol de {u}"

app = FastAPI()

@app.get("/")
def inicio(
    u: Annotated[str, Depends(usuario)],
    r: Annotated[str, Depends(rol)],
    otra_vez: Annotated[str, Depends(usuario, use_cache=False)],
):
    return [u, r, otra_vez]

cliente = TestClient(app)
print(cliente.get("/").json())  # => ['ana', 'rol de ana', 'ana']
print(llamadas)  # => ['usuario', 'rol', 'usuario']
```

`usuario` aparece tres veces en el árbol (directamente, dentro de `rol` y con `use_cache=False`), pero se ejecuta dos: la de `rol` reutiliza el resultado de la primera, y `use_cache=False` obliga a llamarla de nuevo. Y en la siguiente petición todo empieza de cero:

```python
llamadas.clear()
cliente.get("/")
print(llamadas)  # => ['usuario', 'rol', 'usuario']
```

¿Por qué es importante? Porque la caché es la que garantiza que, si tu endpoint pide la sesión de base de datos y también la pide el repositorio que usas, ambos trabajen con **la misma sesión** y, por tanto, en la misma transacción. Sin caché tendrías dos conexiones y dos transacciones independientes, un bug difícil de ver (capítulo 23).

La clave de la caché, que calcula `_get_cache_key` en `fastapi/dependencies/models.py`, no es solo la función. En la 0.165 es una tupla con tres cosas:

- el objeto llamable (`dependant.call`), comparado por identidad: dos funciones distintas con el mismo código son dependencias distintas;
- los *scopes* de OAuth2, solo si la dependencia o alguna de sus sub-dependencias los usa (capítulo 19), para que `Security(usuario, scopes=["admin"])` no reutilice el resultado de `Security(usuario, scopes=["leer"])`;
- el `scope` efectivo de la dependencia (`"function"`, `"request"` o vacío), del capítulo 13.

Dos aclaraciones que evitan malentendidos:

- `use_cache=False` no desactiva la caché para todos: solo evita *leerla* en ese punto concreto. Por eso los usos con caché siguen compartiendo resultado entre ellos.
- Esta caché **no** dura más que una petición. Si quieres que algo se calcule una sola vez en toda la vida del proceso (leer la configuración, por ejemplo), usa `functools.lru_cache` en la función o créalo en el lifespan (capítulo 14).

## Qué puede ser una dependencia

Cualquier llamable cuya firma FastAPI sepa analizar. En la práctica, cinco variantes:

1. **Una función** normal o `async`.
2. **Una clase.** Llamarla crea una instancia, y la firma que se analiza es la de `__init__`. Con `Annotated[Filtro, Depends()]`, sin argumento, FastAPI usa el propio tipo como dependencia: `analyze_param` ve que `depends.dependency` es `None` y lo sustituye por la anotación con `dataclasses.replace`.
3. **Una instancia con `__call__`.** Sirve para dependencias *parametrizadas*: configuras el objeto al crearlo y FastAPI analiza la firma de `__call__`.
4. **Un `functools.partial`.** Fija algunos argumentos; el resto siguen siendo parámetros de la petición.
5. **Una función envuelta con `functools.wraps`** (un decorador tuyo). FastAPI la desenvuelve con `inspect.unwrap` para saber si es `async`.

```python
import functools

def pagina(tam_max: int, limit: int = 10):
    return min(limit, tam_max)

class Prefijo:
    def __init__(self, prefijo: str):
        self.prefijo = prefijo
    def __call__(self, q: str = ""):
        return self.prefijo + q

class Filtro:
    def __init__(self, activo: bool = True, orden: str = "id"):
        self.activo, self.orden = activo, orden

app = FastAPI()

@app.get("/items")
def items(
    n: Annotated[int, Depends(functools.partial(pagina, 50))],
    texto: Annotated[str, Depends(Prefijo("buscar:"))],
    f: Annotated[Filtro, Depends()],
):
    return {"n": n, "texto": texto, "activo": f.activo, "orden": f.orden}

cliente = TestClient(app)
r = cliente.get("/items", params={"limit": 100, "q": "sillas", "activo": "false"})
print(r.json())  # => {'n': 50, 'texto': 'buscar:sillas', 'activo': False, 'orden': 'id'}
```

`tam_max` no aparece como parámetro de la query: el `partial` ya lo rellenó y `inspect.signature` lo excluye. `limit`, `q`, `activo` y `orden` sí aparecen, porque son los parámetros que quedan libres.

Para saber cómo ejecutar cada llamable, FastAPI no basta con mirar `inspect.iscoroutinefunction(call)`: un `partial` o una instancia con `__call__ async` darían `False`. Por eso `fastapi/dependencies/models.py` tiene funciones como `_is_coroutine_callable` y `_is_gen_callable` que quitan capas de `partial` (`_impartial`), desenvuelven `wraps` (`inspect.unwrap`) y, si el objeto no es una clase, miran también su `__call__`. El resultado se guarda en una `lru_cache` para no repetir el análisis en cada petición. El soporte completo de `partial`, `wraps` y `__call__` combinados llegó en la serie 0.123: si mantienes un proyecto con una versión anterior, alguna combinación puede tratarse como síncrona por error.

## Síncrona o asíncrona: quién la ejecuta

Las reglas son las mismas que para los endpoints (capítulo 4):

- Una dependencia `async def` se ejecuta con `await` directamente en el bucle de eventos.
- Una dependencia `def` se manda al pool de hilos con `run_in_threadpool`, que usa el limitador por defecto de AnyIO: 40 hilos por proceso.

```python
import threading

hilos = {}

def dep_sincrona():
    hilos["sincrona"] = threading.current_thread().name

async def dep_asincrona():
    hilos["asincrona"] = threading.current_thread().name

app = FastAPI()

@app.get("/", dependencies=[Depends(dep_sincrona), Depends(dep_asincrona)])
async def raiz():
    hilos["endpoint"] = threading.current_thread().name

TestClient(app).get("/")
print(hilos["asincrona"] == hilos["endpoint"])  # => True
print(hilos["sincrona"] != hilos["endpoint"])  # => True
```

La dependencia asíncrona corre en el mismo hilo que el endpoint (el del bucle de eventos); la síncrona, en otro.

Esto tiene dos consecuencias prácticas que se ven mucho en código revisado:

- **Una dependencia `def` trivial no es gratis.** Algo como `def get_settings(): return settings` ocupa un hilo del pool, con su cambio de contexto, en cada petición. Si la función no bloquea (no hace E/S síncrona), escríbela como `async def`.
- **Una dependencia `async def` que bloquea es peor todavía.** Si dentro llamas a un driver síncrono de base de datos o a `requests`, bloqueas el bucle entero y todas las peticiones en curso se paran (capítulo 4). Ante la duda, si la dependencia hace E/S síncrona, déjala como `def`.

Las dos cosas se pueden mezclar sin problema en el mismo árbol: un endpoint `async def` puede depender de una función `def` y al revés. Cada nodo se ejecuta según su propia naturaleza.

## Dependencias de ruta, de router y de aplicación

A veces quieres ejecutar una dependencia pero no te interesa su valor: comprobar que hay una API key, registrar un acceso, aplicar un límite. Para eso están las listas `dependencies=[...]`, que existen en cuatro niveles: en `FastAPI(...)`, en `APIRouter(...)`, en `include_router(...)` y en el decorador de la ruta.

Por dentro no hay ningún mecanismo especial. Al crear cada ruta, `_build_dependant_with_parameterless_dependencies` (en `fastapi/routing.py`) junta todas esas listas y las **inserta al principio** de las dependencias del `Dependant` raíz, como si fueran parámetros sin nombre. Al no tener nombre, `solve_dependencies` las ejecuta pero no pasa su valor a nadie.

```python
from fastapi import APIRouter

orden = []

def de_app(): orden.append("app")
def de_include(): orden.append("include_router")
def de_router(): orden.append("router")
def de_ruta(): orden.append("ruta")
def de_parametro(): orden.append("parámetro")

router = APIRouter(dependencies=[Depends(de_router)])

@router.get("/x", dependencies=[Depends(de_ruta)])
def x(_: Annotated[None, Depends(de_parametro)]):
    return orden

app = FastAPI(dependencies=[Depends(de_app)])
app.include_router(router, prefix="/api", dependencies=[Depends(de_include)])

print(TestClient(app).get("/api/x").json())  # => ['app', 'include_router', 'router', 'ruta', 'parámetro']
```

El orden va de lo más general a lo más concreto, y los parámetros del endpoint siempre al final. Eso es justo lo que quieres para la seguridad: si `de_app` comprueba la autenticación y lanza un 401, nada de lo demás llega a ejecutarse.

Dos detalles más:

- Como son dependencias normales, comparten la caché por petición. Si la app exige `usuario_actual` en `dependencies=[...]` y el endpoint también lo pide como parámetro para usar su valor, se ejecuta **una sola vez**.
- Desde la 0.137, `include_router` guarda un árbol de routers en vez de copiar las rutas (capítulo 7). Las dependencias del `include_router` y del router se combinan al construir el contexto de cada ruta incluida, así que también se aplican a las rutas que añadas al router **después** de incluirlo.

## Resumen

- `Depends(...)` solo crea un *dataclass* congelado (`fastapi.params.Depends`) con `dependency`, `use_cache`, `scope` y `max_concurrency`. No ejecuta nada.
- Al registrar la ruta, `get_dependant` analiza las firmas recursivamente y construye un árbol de `Dependant`. Se hace una vez; en cada petición solo se recorre.
- `solve_dependencies` recorre el árbol en profundidad y en orden, de forma **secuencial**. Acumula los errores de validación en un único 422 y se detiene ante una excepción.
- La caché vive lo que dura una petición. Su clave es (llamable, scopes de OAuth2 si se usan, scope). `use_cache=False` fuerza una llamada nueva en ese punto.
- Pueden ser dependencias las funciones, las clases (`Depends()` sin argumento usa la anotación), las instancias con `__call__`, `functools.partial` y las funciones envueltas con `wraps`.
- Las dependencias `def` van al pool de hilos (40 por defecto) y las `async def` corren en el bucle. Las mismas reglas que los endpoints.
- `dependencies=[...]` en app, `include_router`, router y ruta se insertan al principio del árbol, en ese orden, y su valor se descarta.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un endpoint pide <code>sesion</code> y también <code>repositorio</code>, que a su vez pide <code>sesion</code>. ¿Cuántas sesiones se crean por petición? ¿Y si el repositorio usa <code>Depends(sesion, use_cache=False)</code>?</summary>

Con la configuración por defecto, **una**. `solve_dependencies` resuelve primero la `sesion` del endpoint (o la del repositorio, según el orden de la firma), guarda el resultado en `dependency_cache` con la clave `(sesion, (), scope)` y, cuando la otra rama pide la misma clave, recibe el mismo objeto. Endpoint y repositorio comparten sesión y, por tanto, transacción.

Con `use_cache=False` en el repositorio se crean **dos**: esa declaración concreta no lee la caché y vuelve a llamar a `sesion`. El endpoint y el repositorio trabajarían en transacciones distintas: lo que escriba uno no lo vería el otro hasta el commit, y un rollback en una no deshace la otra. `use_cache=False` tiene sentido para cosas que *deben* ser distintas (un identificador aleatorio, un contador), no para recursos compartidos.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una dependencia parametrizada <code>RequiereRol("admin")</code> que lea la cabecera <code>X-Rol</code> y lance un 403 si no coincide. Úsala en dos rutas con roles distintos y pruébala.</summary>

Una instancia con `__call__` es la forma natural: el rol se fija al crear el objeto y FastAPI analiza la firma de `__call__` para saber que necesita la cabecera.

```python
from fastapi import HTTPException

class RequiereRol:
    def __init__(self, rol: str):
        self.rol = rol

    async def __call__(self, x_rol: Annotated[str | None, Header()] = None):
        if x_rol != self.rol:
            raise HTTPException(status_code=403, detail=f"hace falta el rol {self.rol}")

app = FastAPI()

@app.delete("/usuarios/{id}", dependencies=[Depends(RequiereRol("admin"))])
def borrar(id: int):
    return {"borrado": id}

@app.get("/informes", dependencies=[Depends(RequiereRol("analista"))])
def informes():
    return {"ok": True}

cliente = TestClient(app)
print(cliente.delete("/usuarios/3", headers={"X-Rol": "admin"}).json())  # => {'borrado': 3}
print(cliente.get("/informes", headers={"X-Rol": "admin"}).status_code)  # => 403
print(cliente.get("/informes", headers={"X-Rol": "analista"}).json())  # => {'ok': True}
```

`__call__` es `async def` porque no hace nada bloqueante: así no ocupa un hilo del pool. Y como son dos instancias distintas, la caché las trata como dependencias distintas (la clave usa el objeto llamable por identidad), así que no hay riesgo de que una reutilice el resultado de la otra.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas un PR generado por IA. El endpoint depende de <code>obtener_usuario</code> y <code>obtener_pedidos</code>, dos dependencias <code>async</code> que hacen cada una una consulta HTTP de unos 200 ms a otro servicio. El autor dice que "FastAPI las ejecuta en paralelo". ¿Es cierto? ¿Qué propondrías?</summary>

No es cierto. `solve_dependencies` recorre `dependant.dependencies` con un `for` y hace `await` de cada una antes de pasar a la siguiente: las dependencias hermanas se ejecutan **en secuencia**, así que la petición tardará unos 400 ms solo en resolverlas.

Si de verdad son independientes, hay dos opciones:

- Una sola dependencia que lance las dos consultas a la vez, con `asyncio.gather` o un `asyncio.TaskGroup` (capítulo 21 de *Python por dentro*), y devuelva ambos resultados. El tiempo baja a unos 200 ms.
- Hacer las dos llamadas a la vez dentro del propio endpoint, si no se reutilizan en otras rutas.

Antes de paralelizar, comprueba que `obtener_pedidos` no depende del usuario (por ejemplo, de su id): si depende, la secuencia es obligatoria y la dependencia debería declararlo pidiendo `obtener_usuario` como sub-dependencia, para que la caché evite consultarlo dos veces.
</details>
