# Proyecto: un sistema de inyección de dependencias de juguete

En este proyecto vas a construir, sin FastAPI, un inyector de dependencias que funciona como el suyo: lee la firma de una función, descubre qué dependencias necesita, construye el árbol una sola vez, lo resuelve en cada "petición" con una caché, ejecuta las dependencias asíncronas con `await` y las síncronas en un hilo, gestiona las dependencias con `yield` con una pila de salidas y permite sustituir dependencias en los tests. Son unas 150 líneas de Python, y al terminarlas `get_dependant` y `solve_dependencies` dejarán de ser cajas negras.

Repasa antes el capítulo 12 (el árbol de `Dependant`, `solve_dependencies` y la caché) y el capítulo 13 (las dependencias con `yield`, la `AsyncExitStack` y `dependency_overrides`). De *Python por dentro* te vendrán bien el capítulo 13 (`Annotated`, `get_type_hints`), el 14 (generadores), el 15 (gestores de contexto) y el 21 (asyncio).

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Las pistas de cada etapa están plegadas; ábrelas solo si te atascas. La solución completa está al final.

## Qué vas a construir

```py
import asyncio
from typing import Annotated

def config():
    return {"dsn": "memoria"}

def conexion(cfg: Annotated[dict, Depende(config)]):
    con = abrir(cfg["dsn"])
    try:
        yield con                # el endpoint recibe la conexión
    finally:
        con.cerrar()             # se ejecuta al terminar, también si hay error

class Repositorio:
    def __init__(self, con: Annotated[Conexion, Depende(conexion)]):
        self.con = con

def endpoint(repo: Annotated[Repositorio, Depende()],   # sin argumento: usa la clase
             cfg: Annotated[dict, Depende(config)],     # config se ejecuta UNA vez
             usuario_id: int):                          # parámetro normal, viene de los datos
    return repo.con.buscar(usuario_id)

iny = Inyector()
print(asyncio.run(iny.ejecutar(endpoint, {"usuario_id": "7"})))   # "7" se convierte a int

iny.sustituciones[config] = lambda: {"dsn": "test"}             # como dependency_overrides
asyncio.run(iny.ejecutar(endpoint, {}))
# ErrorResolucion: no se pudieron resolver: usuario_id
```

Las piezas son tres: `Depende`, la marca que pones en la firma (el equivalente de `Depends`); `Inyector`, que analiza y ejecuta; y `ErrorResolucion`, la excepción que lista todos los parámetros que no se pudieron resolver (el equivalente del 422).

## Las pruebas

```python
def comprobar(Inyector, Depende, ErrorResolucion):
    import asyncio
    import threading
    from typing import Annotated

    registro = []

    def config():
        registro.append("config")
        return {"dsn": "memoria"}

    def conexion(cfg: Annotated[dict, Depende(config)]):
        registro.append("abre")
        try:
            yield f"con:{cfg['dsn']}"
        except Exception:
            registro.append("rollback")
            raise
        finally:
            registro.append("cierra")

    class Repositorio:
        def __init__(self, con: Annotated[str, Depende(conexion)]):
            self.con = con

    def endpoint(repo: Annotated[Repositorio, Depende()], cfg: Annotated[dict, Depende(config)], usuario_id: int):
        registro.append("endpoint")
        return f"usuario {usuario_id} con {repo.con}"

    iny = Inyector()

    # Etapa 1: analizar la firma y construir el árbol (una sola vez)
    nodo = iny.analizar(endpoint)
    assert [d.nombre for d in nodo.dependencias] == ["repo", "cfg"]
    assert nodo.dependencias[0].llamable is Repositorio, "Depende() sin argumento usa la anotación"
    assert nodo.parametros == {"usuario_id": int}
    assert nodo.dependencias[0].dependencias[0].llamable is conexion
    assert iny.analizar(endpoint) is nodo, "el análisis se cachea por función"

    # Etapa 2: resolver, convertir tipos y acumular errores
    def suma(a: int, b: int = 1):
        return a + b

    def doble(s: Annotated[int, Depende(suma)]):
        return s * 2

    assert asyncio.run(iny.ejecutar(doble, {"a": "20"})) == 42
    assert asyncio.run(iny.ejecutar(doble, {"a": "20", "b": "2"})) == 44

    def otra(x: str):
        return x

    def dos_fallos(s: Annotated[int, Depende(suma)], o: Annotated[str, Depende(otra)]):
        raise AssertionError("no se debe llamar si faltan parámetros")

    try:
        asyncio.run(iny.ejecutar(dos_fallos, {}))
        raise AssertionError("debería fallar")
    except ErrorResolucion as e:
        assert sorted(e.errores) == ["a", "x"], e.errores
    try:
        asyncio.run(iny.ejecutar(doble, {"a": "veinte"}))
        raise AssertionError("debería fallar")
    except ErrorResolucion as e:
        assert e.errores == ["a"], e.errores

    # Etapa 3: caché por petición y usar_cache=False
    registro.clear()
    resultado = asyncio.run(iny.ejecutar(endpoint, {"usuario_id": "7"}))
    assert resultado == "usuario 7 con con:memoria"
    assert registro.count("config") == 1, "config se pide dos veces pero se ejecuta una"
    registro.clear()
    asyncio.run(iny.ejecutar(endpoint, {"usuario_id": "8"}))
    assert registro.count("config") == 1, "la caché no debe sobrevivir a la petición"

    contador = []

    def ticket():
        contador.append(1)
        return len(contador)

    def dos_tickets(a: Annotated[int, Depende(ticket)], b: Annotated[int, Depende(ticket, usar_cache=False)]):
        return (a, b)

    assert asyncio.run(iny.ejecutar(dos_tickets, {})) == (1, 2)

    # Etapa 4: dependencias asíncronas y síncronas en otro hilo
    hilos = {}

    def sincrona():
        hilos["sincrona"] = threading.current_thread() is threading.main_thread()
        return "s"

    async def asincrona(s: Annotated[str, Depende(sincrona)]):
        hilos["asincrona"] = threading.current_thread() is threading.main_thread()
        await asyncio.sleep(0)
        return s + "a"

    async def endpoint_async(v: Annotated[str, Depende(asincrona)]):
        return v + "e"

    assert asyncio.run(iny.ejecutar(endpoint_async, {})) == "sae"
    assert hilos == {"sincrona": False, "asincrona": True}, hilos

    # Etapa 5: dependencias con yield (síncronas y asíncronas)
    registro.clear()
    asyncio.run(iny.ejecutar(endpoint, {"usuario_id": "1"}))
    assert registro == ["config", "abre", "endpoint", "cierra"], registro

    async def cliente_http():
        registro.append("cliente abre")
        yield "cliente"
        registro.append("cliente cierra")

    def falla(con: Annotated[str, Depende(conexion)], c: Annotated[str, Depende(cliente_http)]):
        raise ValueError("bug en el endpoint")

    registro.clear()
    try:
        asyncio.run(iny.ejecutar(falla, {}))
        raise AssertionError("debería propagar el ValueError")
    except ValueError:
        pass
    assert registro == ["config", "abre", "cliente abre", "rollback", "cierra"], registro

    # Etapa 6: sustituciones
    def config_de_test():
        return {"dsn": "test"}

    iny.sustituciones[config] = config_de_test
    assert asyncio.run(iny.ejecutar(endpoint, {"usuario_id": "2"})) == "usuario 2 con con:test"

    def config_con_parametro(entorno: str):
        return {"dsn": entorno}

    iny.sustituciones[config] = config_con_parametro
    assert asyncio.run(iny.ejecutar(endpoint, {"usuario_id": "3", "entorno": "ci"})) == "usuario 3 con con:ci"
    iny.sustituciones.clear()
    assert asyncio.run(iny.ejecutar(endpoint, {"usuario_id": "4"})) == "usuario 4 con con:memoria"
    return "todas las pruebas superadas"
```

Para simplificar, aquí los "datos de la petición" son un diccionario plano: no hay query, cabeceras ni cuerpo, y la conversión de tipos es llamar al tipo (`int("7")`). Lo importante del proyecto es el grafo, no la validación, que ya hiciste en el proyecto del Pydantic de juguete (capítulo 16 de *Python por dentro*).

## Etapa 1: la marca y el análisis de la firma

Crea `Depende` como un *dataclass* congelado con dos campos: `dependencia` (un llamable, o `None`) y `usar_cache` (por defecto `True`). Crea también `ErrorResolucion`, con un atributo `errores` que sea una lista de nombres de parámetros.

Después, `Inyector.analizar(llamable)` debe devolver un `Nodo` con:

- `llamable`: la función o clase analizada;
- `nombre`: el nombre del parámetro por el que la pidieron (`None` en la raíz);
- `usar_cache`;
- `dependencias`: la lista de `Nodo` hijos, en el orden de la firma;
- `parametros`: un diccionario `{nombre: tipo}` con los parámetros que no son dependencias;
- los valores por defecto de esos parámetros, donde prefieras guardarlos.

Una dependencia se puede declarar de dos formas, igual que en FastAPI: `Annotated[tipo, Depende(f)]` o `param=Depende(f)`. Si la marca no lleva función (`Depende()`), la dependencia es el propio tipo anotado. El análisis de cada función se hace **una vez**: la segunda llamada a `analizar` con lo mismo devuelve el mismo objeto.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo saco los tipos, incluidos los <code>Annotated</code>?</summary>

`inspect.signature(llamable)` te da los parámetros con sus valores por defecto. Para los tipos, `typing.get_type_hints(funcion, include_extras=True)`: sin `include_extras`, Python quita los `Annotated` y perderías la marca. Si el tipo es `Annotated[...]` (`get_origin(tipo) is Annotated`), `get_args(tipo)` devuelve `(tipo_base, marca1, marca2, ...)`: busca entre las marcas una que sea instancia de `Depende`. Es lo que hace `analyze_param` en FastAPI.
</details>

<details class="ej" markdown="1">
<summary>Pista: con una clase, ¿de dónde saco los tipos?</summary>

`inspect.signature(Clase)` ya te devuelve la firma de `__init__` sin `self`, pero `get_type_hints(Clase)` te daría las anotaciones **de la clase** (sus atributos), no las del constructor. Para clases, pide los tipos a `Clase.__init__`. Y para cambiar `dependencia=None` por el tipo sin modificar la marca congelada, `dataclasses.replace(marca, dependencia=tipo)`, igual que FastAPI.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿cómo cacheo el análisis?</summary>

Un diccionario en el inyector. La clave no puede ser solo la función: el mismo `config` puede pedirse como `cfg` con caché y como `otra` sin caché, y son nodos distintos. Usa `(llamable, nombre, usar_cache)` como clave. Así, `analizar` es recursiva y barata: cada subárbol se construye la primera vez y después se reutiliza.
</details>

## Etapa 2: resolver el árbol

`async def ejecutar(funcion, datos)` analiza la función, resuelve su árbol y la llama con los valores. La resolución es recursiva, en profundidad y en orden:

1. Para cada dependencia hija, resuelve primero sus propias dependencias y parámetros, y después llámala con ellos.
2. Para cada parámetro normal: si está en `datos`, conviértelo llamando a su tipo; si no está y tiene valor por defecto, usa el valor por defecto; si no, es un error.
3. Los errores se **acumulan**: una dependencia con errores no se llama, pero se sigue con las demás para recogerlos todos. Si al final hay alguno, se lanza un único `ErrorResolucion`, y la función principal no se llama.

En esta etapa basta con dependencias síncronas normales, llamadas directamente.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo distingo "esta rama falló" de "esta dependencia devolvió <code>None</code>"?</summary>

Una dependencia puede devolver `None` legítimamente, así que no uses su valor como señal de error. Separa los dos canales: una lista `errores` que se va rellenando a lo largo de toda la recursión (pásala como argumento) y un valor de retorno que indique si el nodo se pudo resolver, por ejemplo devolviendo el diccionario de argumentos o `None` si algo falló. `solve_dependencies` hace algo parecido: devuelve un objeto con `values` y `errors` por separado.
</details>

<details class="ej" markdown="1">
<summary>Pista: <code>int("veinte")</code> lanza <code>ValueError</code></summary>

Captura `TypeError` y `ValueError` al convertir y conviértelos en un error más de la lista, con el nombre del parámetro. Si no, un dato mal escrito tumbaría el inyector con un traceback en vez de un error claro, que es justo lo que el 422 de FastAPI evita.
</details>

## Etapa 3: la caché por petición

Si la misma dependencia aparece en varias ramas del árbol, debe ejecutarse **una sola vez por llamada a `ejecutar`** y todas las ramas reciben el mismo valor. Una declaración con `usar_cache=False` no lee la caché: vuelve a ejecutar la dependencia. Y cada llamada a `ejecutar` empieza con la caché vacía.

<details class="ej" markdown="1">
<summary>Pista: ¿dónde vive la caché y cuál es su clave?</summary>

Crea el diccionario dentro de `ejecutar` y pásalo hacia abajo en la recursión: así nace y muere con la petición. La clave puede ser el llamable (FastAPI añade los *scopes* de OAuth2 y el `scope` de la dependencia, que aquí no tienes). Guarda el valor solo si la clave no estaba (`cache.setdefault`): así, la llamada extra de `usar_cache=False` no pisa el valor que ya compartían los demás.
</details>

## Etapa 4: dependencias asíncronas y el pool de hilos

Ahora mezcla los dos mundos, como hace FastAPI:

- Las dependencias `async def` (y la función principal, si es `async`) se ejecutan con `await` en el bucle de eventos.
- Las síncronas se ejecutan en otro hilo, para no bloquear el bucle.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo mando una función síncrona a un hilo desde código async?</summary>

`await asyncio.to_thread(funcion, **kwargs)`. Usa el pool de hilos por defecto del bucle; FastAPI usa el de AnyIO, con su limitador de 40 hilos (capítulo 4), pero la idea es la misma. Para saber si algo es asíncrono, `inspect.iscoroutinefunction(f)`. Si quieres admitir instancias con `async def __call__`, mira también `f.__call__`, como hace `_is_coroutine_callable`. Ojo con las clases: llamar a una clase nunca devuelve una corrutina, aunque tenga métodos `async`.
</details>

## Etapa 5: dependencias con `yield`

Las dependencias que son funciones generadoras, síncronas o asíncronas, deben comportarse como en el capítulo 13:

- El valor del `yield` es lo que reciben las demás.
- El código de después del `yield` se ejecuta cuando termina la función principal, en orden inverso al de entrada.
- Si la función principal lanza una excepción, esta se lanza dentro de cada generador, en el punto del `yield`, para que pueda hacer rollback. Después, la excepción sale de `ejecutar`.
- Las síncronas entran y salen en un hilo.

<details class="ej" markdown="1">
<summary>Pista: ¿quién se encarga del orden y de las excepciones?</summary>

`contextlib.AsyncExitStack`, como en FastAPI. Abre una en `ejecutar` con `async with`, resuelve y llama a la función principal **dentro** del bloque y pásala hacia abajo. Para un generador asíncrono, `await pila.enter_async_context(asynccontextmanager(f)(**kwargs))` devuelve el valor del `yield` y registra la salida. Al salir del `async with`, la pila cierra todo en orden inverso y, si hubo una excepción, la entrega a cada gestor. No tienes que hacer el `throw` a mano.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿y los generadores síncronos en un hilo?</summary>

`contextmanager(f)(**kwargs)` te da un gestor síncrono con `__enter__` y `__exit__`. Escribe un pequeño gestor asíncrono (con `@asynccontextmanager`) que haga `await asyncio.to_thread(cm.__enter__)`, haga `yield` del valor y, al salir, llame a `cm.__exit__` también en un hilo, pasándole la excepción si la hubo. Si `__exit__` devuelve `False`, relanza. Es una versión reducida de `contextmanager_in_threadpool` de `fastapi/concurrency.py`.
</details>

## Etapa 6: sustituciones

Añade al inyector un diccionario `sustituciones` que funcione como `app.dependency_overrides`: si una dependencia está como clave, en su lugar se ejecuta el valor. La sustituta puede tener **otros parámetros** distintos de la original, y la caché debe seguir funcionando.

<details class="ej" markdown="1">
<summary>Pista: ¿cuándo consulto las sustituciones?</summary>

Al **resolver**, no al analizar: el árbol se construye una vez, pero las sustituciones se pueden cambiar entre peticiones (en un test las pones y en el siguiente las quitas). Antes de resolver cada hija, mira si su llamable está en `sustituciones`; si está, analiza la sustituta (gracias a la caché del análisis, es barato) y resuelve ese nodo en lugar del original. FastAPI hace lo mismo, aunque llama a `get_dependant` en cada petición. Para la clave de la caché por petición, sigue usando la dependencia original: así, todas las ramas que piden `config` comparten la sustituta.
</details>

## Para ir más allá

- Añade `alcance="funcion" | "peticion"` a `Depende`, con dos pilas como `request_response` de FastAPI: la de función se cierra al volver la función principal y la de petición, después de una función `enviar()` que le pases a `ejecutar`. Rechaza al analizar que una dependencia de petición dependa de una de función.
- Implementa `max_concurrencia=N` con un `asyncio.Semaphore` por objeto `Depende`. Haz que, en las dependencias con `yield`, la plaza se mantenga hasta la salida.
- Haz que el inyector valide los parámetros con Pydantic: crea un `TypeAdapter` por parámetro durante el análisis (no en cada petición) y convierte sus errores en `ErrorResolucion`.
- Detecta ciclos (`a` depende de `b` y `b` de `a`) en `analizar` y lanza un error claro, en vez de un `RecursionError`.
- Mide cuánto tarda `ejecutar` con y sin la caché del análisis, en un árbol de 20 dependencias, con `timeit` (capítulo 22 de *Python por dentro*).

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```python
import asyncio
import inspect
from contextlib import AsyncExitStack, asynccontextmanager, contextmanager
from dataclasses import dataclass, field, replace
from typing import Annotated, Any, Callable, get_args, get_origin, get_type_hints


@dataclass(frozen=True)
class Depende:
    dependencia: Callable[..., Any] | None = None
    usar_cache: bool = True


class ErrorResolucion(Exception):
    def __init__(self, errores):
        self.errores = errores
        super().__init__(f"no se pudieron resolver: {', '.join(errores)}")


@dataclass
class Nodo:
    llamable: Callable[..., Any]
    nombre: str | None = None
    usar_cache: bool = True
    dependencias: list["Nodo"] = field(default_factory=list)
    parametros: dict[str, Any] = field(default_factory=dict)
    defectos: dict[str, Any] = field(default_factory=dict)


def _tipos(llamable):
    objetivo = llamable.__init__ if inspect.isclass(llamable) else llamable
    return get_type_hints(objetivo, include_extras=True)


def _es_corrutina(f):
    if inspect.isclass(f):
        return False
    return inspect.iscoroutinefunction(f) or inspect.iscoroutinefunction(getattr(f, "__call__", None))


@asynccontextmanager
async def _en_hilos(cm):
    """Entra y sale de un gestor de contexto síncrono en un hilo."""
    valor = await asyncio.to_thread(cm.__enter__)
    try:
        yield valor
    except BaseException as e:
        if not await asyncio.to_thread(cm.__exit__, type(e), e, e.__traceback__):
            raise
    else:
        await asyncio.to_thread(cm.__exit__, None, None, None)


class Inyector:
    def __init__(self):
        self._analizados = {}
        self.sustituciones = {}

    # ---- Etapa 1: análisis (una vez por función) ----
    def analizar(self, llamable, nombre=None, usar_cache=True):
        clave = (llamable, nombre, usar_cache)
        if clave in self._analizados:
            return self._analizados[clave]
        nodo = Nodo(llamable, nombre, usar_cache)
        tipos = _tipos(llamable)
        for param in inspect.signature(llamable).parameters.values():
            tipo = tipos.get(param.name, Any)
            marca = None
            if get_origin(tipo) is Annotated:
                tipo, *extras = get_args(tipo)
                marca = next((m for m in extras if isinstance(m, Depende)), None)
            if isinstance(param.default, Depende):
                marca = param.default
            if marca is None:
                nodo.parametros[param.name] = tipo
                if param.default is not inspect.Parameter.empty:
                    nodo.defectos[param.name] = param.default
                continue
            if marca.dependencia is None:
                marca = replace(marca, dependencia=tipo)
            hijo = self.analizar(marca.dependencia, param.name, marca.usar_cache)
            nodo.dependencias.append(hijo)
        self._analizados[clave] = nodo
        return nodo

    # ---- Etapas 2, 3 y 6: resolución con caché y sustituciones ----
    async def _resolver(self, nodo, datos, cache, pila, errores):
        valores = {}
        ok = True
        for hijo in nodo.dependencias:
            llamable = self.sustituciones.get(hijo.llamable, hijo.llamable)
            usado = hijo
            if llamable is not hijo.llamable:
                usado = self.analizar(llamable, hijo.nombre, hijo.usar_cache)
            argumentos = await self._resolver(usado, datos, cache, pila, errores)
            if argumentos is None:
                ok = False
                continue
            if hijo.usar_cache and hijo.llamable in cache:
                valores[hijo.nombre] = cache[hijo.llamable]
                continue
            valor = await self._llamar(llamable, argumentos, pila)
            cache.setdefault(hijo.llamable, valor)
            valores[hijo.nombre] = valor
        for nombre, tipo in nodo.parametros.items():
            if nombre in datos:
                try:
                    valores[nombre] = datos[nombre] if tipo is Any else tipo(datos[nombre])
                except (TypeError, ValueError):
                    errores.append(nombre)
                    ok = False
            elif nombre in nodo.defectos:
                valores[nombre] = nodo.defectos[nombre]
            else:
                errores.append(nombre)
                ok = False
        return valores if ok else None

    # ---- Etapas 4 y 5: cómo se llama cada tipo de dependencia ----
    async def _llamar(self, llamable, argumentos, pila):
        if inspect.isasyncgenfunction(llamable):
            gestor = asynccontextmanager(llamable)(**argumentos)
            return await pila.enter_async_context(gestor)
        if inspect.isgeneratorfunction(llamable):
            gestor = _en_hilos(contextmanager(llamable)(**argumentos))
            return await pila.enter_async_context(gestor)
        if _es_corrutina(llamable):
            return await llamable(**argumentos)
        return await asyncio.to_thread(llamable, **argumentos)

    async def ejecutar(self, funcion, datos):
        nodo = self.analizar(funcion)
        errores = []
        async with AsyncExitStack() as pila:
            argumentos = await self._resolver(nodo, datos, {}, pila, errores)
            if argumentos is None:
                raise ErrorResolucion(errores)
            return await self._llamar(funcion, argumentos, pila)


print(comprobar(Inyector, Depende, ErrorResolucion))  # => todas las pruebas superadas

def pagina(limite: int = 10, desplazamiento: int = 0):
    return (limite, desplazamiento)

async def listar(p: Annotated[tuple, Depende(pagina)], usuario: str):
    return f"{usuario}: {p}"

iny = Inyector()
print(asyncio.run(iny.ejecutar(listar, {"usuario": "ana", "limite": "5"})))  # => ana: (5, 0)
try:
    asyncio.run(iny.ejecutar(listar, {"limite": "cinco"}))
except ErrorResolucion as e:
    print(e)  # => no se pudieron resolver: limite, usuario
```

Detalles que merece la pena mirar:

- `analizar` es el `get_dependant` de FastAPI y `_resolver`, su `solve_dependencies`. La separación es la misma que en el capítulo 12: la reflexión (firmas, `get_type_hints`) se paga una vez por función; en cada petición solo se recorre un árbol ya hecho.
- Las dos cachés tienen vidas distintas. `_analizados` vive lo que el inyector, como el árbol de `Dependant` vive lo que la ruta. `cache` nace y muere en cada `ejecutar`, como el `dependency_cache` de FastAPI.
- Cuando una rama tiene errores, `_resolver` sigue con las demás para acumularlos y no llama a nada que dependa de ella. Por eso el último ejemplo informa a la vez de `limite` (no es un entero) y de `usuario` (falta).
- Una dependencia en caché se sigue *resolviendo* (se recorren sus hijos) aunque no se vuelva a llamar. FastAPI hace lo mismo: `solve_dependencies` recurre en la sub-dependencia antes de mirar la caché. Como los hijos también están en caché, el coste es pequeño, pero existe.
- Toda la gestión de los `yield` cabe en `AsyncExitStack`: el orden inverso, el `throw` de la excepción dentro de cada generador y la propagación final. Si un generador se traga la excepción, la pila la da por manejada y `ejecutar` devolvería `None` sin avisar: es el mismo problema que en FastAPI obliga a relanzar (capítulo 13), y que FastAPI detecta con `response_awaited`.
- `_en_hilos` es un `contextmanager_in_threadpool` reducido. A la versión de FastAPI le faltan aquí dos cosas importantes: la salida no compite por las plazas del pool de hilos (para evitar interbloqueos) y está protegida frente a la cancelación con un `CancelScope(shield=True)`.
- Las sustituciones se consultan al resolver, y la clave de la caché es siempre la dependencia original. Así, si `config` está sustituida, todas las ramas que la piden comparten la misma ejecución de la sustituta.
</details>
