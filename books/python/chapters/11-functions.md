# Funciones y decoradores

Usas decoradores todos los días aunque quizá no lo pienses: `@app.get("/usuarios")` en FastAPI, `@pytest.fixture`, `@dataclass`, `@property`. En este capítulo vas a entender exactamente qué hacen, hasta el punto de poder escribir los tuyos.

## Qué pasa al ejecutar `def`

`def` no es una declaración que se "lee" antes de ejecutar el programa: es una **instrucción** que se ejecuta cuando le llega el turno. Cuando CPython ejecuta un `def`:

1. Toma el objeto código, que ya se compiló junto con el resto del archivo.
2. Evalúa los valores por defecto (por eso se evalúan una sola vez: capítulo 4).
3. Crea un objeto `function` que une el código, los valores por defecto, las globales del módulo y, si es una closure, sus celdas.
4. Asigna ese objeto al nombre de la función.

Por eso puedes definir funciones dentro de un `if`, dentro de otras funciones, o redefinirlas. Un caso real: elegir la implementación según la configuración, una sola vez al importar, en lugar de preguntar en cada llamada:

```python
MODO_DEBUG = False

if MODO_DEBUG:
    def registra(mensaje):
        return f"[DEBUG] {mensaje}"
else:
    def registra(mensaje):
        return None  # en producción no hace nada

print(registra("arrancando"))  # => None
```

Solo uno de los dos `def` se ejecuta, así que solo existe una función `registra`.

## Parámetros: todas las formas

La firma completa de una función en Python admite cinco tipos de parámetros, en este orden:

```python
def f(a, b, /, c, d=4, *args, e, f=6, **kwargs):
    return a, b, c, d, args, e, f, kwargs

print(f(1, 2, 3, e=5))  # => (1, 2, 3, 4, (), 5, 6, {})
print(f(1, 2, c=3, d=0, e=5, x=9))  # => (1, 2, 3, 0, (), 5, 6, {'x': 9})
```

- Antes de `/`: **solo posicionales** (`a`, `b`). No se pueden pasar como `a=1`.
- Entre `/` y `*`: posicionales **o** con nombre (`c`, `d`). Lo normal.
- `*args`: recoge los posicionales que sobran, en una **tupla**.
- Después de `*args` (o de un `*` suelto): **solo con nombre** (`e`, `f`). Obligan a escribir `e=5`.
- `**kwargs`: recoge los argumentos con nombre que sobran, en un **diccionario**.

Los parámetros solo con nombre son muy útiles para que las llamadas se entiendan solas:

```python
def crea_usuario(nombre, *, admin=False, activo=True):
    return {"nombre": nombre, "admin": admin, "activo": activo}

print(crea_usuario("Ana", admin=True)["admin"])  # => True
```

`crea_usuario("Ana", True)` daría error, y es bueno: un `True` suelto no se sabe qué significa.

Y al llamar, `*` y `**` hacen lo contrario: **desempaquetan** una secuencia o un diccionario en argumentos.

```python
def suma(a, b, c):
    return a + b + c

valores = [1, 2, 3]
opciones = {"a": 1, "b": 2, "c": 3}
print(suma(*valores), suma(**opciones))  # => 6 6
```

## Funciones de orden superior

Como las funciones son objetos, pueden recibir y devolver otras funciones. Se llaman **funciones de orden superior**. `sorted`, `map`, `filter` y `max` lo son:

```python
productos = [
    {"nombre": "teclado", "precio": 45},
    {"nombre": "ratón", "precio": 20},
    {"nombre": "monitor", "precio": 180},
]
baratos = sorted(productos, key=lambda p: p["precio"])
print([p["nombre"] for p in baratos])  # => ['ratón', 'teclado', 'monitor']
```

`functools.partial` crea una función nueva con algunos argumentos ya fijados:

```python
from functools import partial

def precio_final(precio, iva):
    return round(precio * (1 + iva), 2)

precio_es = partial(precio_final, iva=0.21)
print(precio_es(100))  # => 121.0
```

`partial` no crea una función con `def`: es un objeto que guarda la función original (`.func`), los argumentos fijados (`.args`, `.keywords`) y, al llamarlo, los junta con los nuevos. Hasta la 3.13 solo podías fijar argumentos posicionales **por la izquierda**. Desde la 3.14, `functools.Placeholder` reserva un hueco para rellenarlo después:

```python
# Python 3.14 o superior
from functools import partial, Placeholder

guiones_a_barras = partial(str.replace, Placeholder, "-", "_")
print(guiones_a_barras("a-b-c"))  # => a_b_c
```

## Un decorador es una función que envuelve otra

Un decorador es simplemente **una función que recibe una función y devuelve otra** (normalmente, una versión envuelta de la original). La sintaxis `@` es solo azúcar:

```py
@decorador
def f():
    ...

# es exactamente lo mismo que:
def f():
    ...
f = decorador(f)
```

Vamos a escribir uno que mida cuánto tarda una función:

```python
import time

def cronometra(func):
    def envoltorio(*args, **kwargs):
        inicio = time.perf_counter()
        resultado = func(*args, **kwargs)
        duracion = time.perf_counter() - inicio
        envoltorio.ultima_duracion = duracion
        return resultado
    return envoltorio

@cronometra
def calcula(n):
    return sum(range(n))

print(calcula(1000))  # => 499500
print(calcula.ultima_duracion >= 0)  # => True
```

Fíjate en todo lo que usa de capítulos anteriores:

- `envoltorio` es una **closure**: recuerda `func` aunque `cronometra` ya terminó.
- `*args, **kwargs` le permite aceptar cualquier firma y pasársela tal cual a la función original.
- Las funciones son objetos, así que podemos colgarles un atributo (`ultima_duracion`).

## `functools.wraps`: no pierdas la identidad

El decorador anterior tiene un problema: la función decorada ya no se llama `calcula`, se llama `envoltorio`, y ha perdido su docstring. Esto rompe la depuración, la documentación y herramientas como FastAPI, que leen la firma de tu función para saber qué parámetros espera.

```python
from functools import wraps

def sin_wraps(func):
    def envoltorio(*args, **kwargs):
        return func(*args, **kwargs)
    return envoltorio

def con_wraps(func):
    @wraps(func)
    def envoltorio(*args, **kwargs):
        return func(*args, **kwargs)
    return envoltorio

@sin_wraps
def a():
    """Documentación de a."""

@con_wraps
def b():
    """Documentación de b."""

print(a.__name__, a.__doc__)  # => envoltorio None
print(b.__name__, b.__doc__)  # => b Documentación de b.
print(b.__wrapped__.__name__)  # => b
```

`@wraps(func)` copia los atributos de `functools.WRAPPER_ASSIGNMENTS` (en la 3.14 y la 3.15: `__module__`, `__name__`, `__qualname__`, `__doc__`, `__annotate__` y `__type_params__`), mezcla el `__dict__` de la original con el del envoltorio y guarda la original en `__wrapped__`. `inspect.signature` sigue ese `__wrapped__` para mostrar la firma real, y así es como FastAPI ve `(uid: int)` en lugar de `(*args, **kwargs)`. **Úsalo siempre.**

## Decoradores con parámetros

¿Y `@app.get("/usuarios")` o `@reintenta(veces=3)`? Ahí el decorador recibe argumentos, así que hay **un nivel más**: una función que recibe los parámetros y **devuelve un decorador**.

```python
from functools import wraps

def reintenta(veces):
    def decorador(func):
        @wraps(func)
        def envoltorio(*args, **kwargs):
            for intento in range(1, veces + 1):
                try:
                    return func(*args, **kwargs)
                except ConnectionError:
                    if intento == veces:
                        raise
        return envoltorio
    return decorador

llamadas = 0

@reintenta(veces=3)
def llama_api():
    global llamadas
    llamadas += 1
    if llamadas < 3:
        raise ConnectionError("timeout")
    return "ok"

print(llama_api(), llamadas)  # => ok 3
```

Léelo de fuera hacia dentro: `reintenta(veces=3)` se ejecuta primero y devuelve `decorador`; después se aplica `decorador(llama_api)`, que devuelve `envoltorio`. Tres funciones anidadas, cada una con su closure.

## Decoradores que registran (así funciona FastAPI)

No todos los decoradores envuelven. Algunos solo **apuntan la función en algún sitio** y la devuelven sin tocar. Es lo que hace un router web:

```python
class MiniApp:
    def __init__(self):
        self.rutas = {}

    def get(self, ruta):
        def decorador(func):
            self.rutas[("GET", ruta)] = func
            return func  # devuelve la original, sin envolver
        return decorador

    def atender(self, metodo, ruta):
        return self.rutas[(metodo, ruta)]()

app = MiniApp()

@app.get("/salud")
def salud():
    return {"estado": "ok"}

print(app.atender("GET", "/salud"))  # => {'estado': 'ok'}
```

FastAPI hace esto mismo, solo que además inspecciona la firma de tu función (con `inspect.signature` y las anotaciones de tipo) para saber qué parámetros sacar de la ruta, de la query o del cuerpo, y cómo validarlos con Pydantic.

Un detalle importante: **los decoradores se ejecutan al importar el módulo**, cuando se ejecuta el `def`. Por eso, si un módulo con rutas no se importa nunca, sus rutas no existen.

## Apilar decoradores

Cuando pones varios, se aplican **de abajo arriba** (el más cercano a la función primero):

```python
from functools import wraps

def etiqueta(texto):
    def decorador(func):
        @wraps(func)
        def envoltorio():
            return f"<{texto}>{func()}</{texto}>"
        return envoltorio
    return decorador

@etiqueta("b")
@etiqueta("i")
def saludo():
    return "hola"

print(saludo())  # => <b><i>hola</i></b>
```

Equivale a `saludo = etiqueta("b")(etiqueta("i")(saludo))`. Gracias a `@wraps` en cada capa, `saludo.__name__` sigue siendo `"saludo"` aunque haya dos envoltorios encima.

El orden importa en la práctica. En FastAPI, `@app.get(...)` tiene que ir **arriba del todo**: registra lo que recibe, y si pusieras otro decorador encima, ese otro envolvería una función que ya estaba registrada, y la ruta usaría la versión sin envolver.

## Decoradores sobre funciones `async`

Aquí hay una trampa que aparece mucho en código generado por IA. Si aplicas un decorador con un envoltorio normal (`def`) a una función `async def`, el envoltorio funciona "a medias":

```python
import inspect
from functools import wraps

def registra_llamada(func):
    @wraps(func)
    def envoltorio(*args, **kwargs):
        return func(*args, **kwargs)
    return envoltorio

@registra_llamada
async def obtener_usuario(uid):
    return {"id": uid}

print(inspect.iscoroutinefunction(obtener_usuario))  # => False
corrutina = obtener_usuario(1)
print(inspect.iscoroutine(corrutina))  # => True
corrutina.close()  # para que no avise de "never awaited"
```

Llamarla devuelve una corrutina (lo que devuelve la función original), pero la función decorada **ya no parece** asíncrona: `iscoroutinefunction` mira el código del envoltorio, que es un `def` normal. Y eso es justo lo que pregunta FastAPI para decidir cómo ejecutar tu endpoint: si es `async def`, lo espera en el bucle de eventos; si no, lo ejecuta en un hilo del threadpool. Con este decorador, FastAPI llama al endpoint en un hilo, recibe un objeto corrutina en lugar de un diccionario, nunca lo espera, y la petición falla al serializar la respuesta. Además, el código de "antes" y "después" del envoltorio se ejecuta al **crear** la corrutina, no mientras se ejecuta: un cronómetro así mediría cero.

La solución es que el envoltorio sea también `async def` y haga `await`:

```python
import asyncio
import inspect
from functools import wraps

def registra_llamada(func):
    if inspect.iscoroutinefunction(func):
        @wraps(func)
        async def envoltorio_async(*args, **kwargs):
            return await func(*args, **kwargs)
        return envoltorio_async

    @wraps(func)
    def envoltorio(*args, **kwargs):
        return func(*args, **kwargs)
    return envoltorio

@registra_llamada
async def obtener_usuario(uid):
    return {"id": uid}

print(inspect.iscoroutinefunction(obtener_usuario))  # => True
print(asyncio.run(obtener_usuario(7)))  # => {'id': 7}
```

Es el patrón habitual: un decorador que sirve para los dos tipos de función mira cuál recibe y devuelve el envoltorio adecuado. Si de verdad necesitas un envoltorio `def` que devuelva una corrutina (un caso raro, por ejemplo en una biblioteca que hace su propia magia), desde la 3.12 existe `inspect.markcoroutinefunction(envoltorio)`, que lo marca para que `iscoroutinefunction` diga `True`.

## Tipar un decorador: `ParamSpec`

Un decorador escrito con `*args, **kwargs` borra la firma a ojos del comprobador de tipos: mypy o Pyright creen que la función decorada acepta cualquier cosa. `ParamSpec` (desde la 3.10) captura "todos los parámetros de esta función" para reutilizarlos en el tipo del envoltorio. Con la sintaxis genérica de la 3.12 (capítulo 13):

```python
from collections.abc import Callable
from functools import wraps

def cuenta[**P, R](func: Callable[P, R]) -> Callable[P, R]:
    @wraps(func)
    def envoltorio(*args: P.args, **kwargs: P.kwargs) -> R:
        return func(*args, **kwargs)
    return envoltorio

@cuenta
def suma(a: int, b: int) -> int:
    return a + b

print(suma(2, 3))  # => 5
```

`**P` es una especificación de parámetros y `R` el tipo de retorno. El comprobador entiende ahora que `suma` sigue siendo `(a: int, b: int) -> int`, y te avisará si llamas `suma("2", 3)`. En ejecución no cambia nada: los tipos son metadatos (capítulo 13).

## Decoradores hechos con clases

Un decorador no tiene por qué ser una función: basta con algo que se pueda llamar. Una clase con `__call__` es cómoda cuando el decorador guarda estado:

```python
import functools

class Contar:
    def __init__(self, func):
        functools.update_wrapper(self, func)  # lo mismo que @wraps
        self.func = func
        self.llamadas = 0

    def __call__(self, *args, **kwargs):
        self.llamadas += 1
        return self.func(*args, **kwargs)

@Contar
def ping():
    return "pong"

ping()
print(ping(), ping.llamadas)  # => pong 2
```

Pero tiene una trampa que no tienen los decoradores-función: **no funciona sobre métodos**.

```python
class Repo:
    @Contar
    def obtener(self, uid):
        return uid

try:
    Repo().obtener(5)
except TypeError as e:
    print(e)  # => Repo.obtener() missing 1 required positional argument: 'uid'
```

`Repo().obtener` ya no es una función guardada en la clase, sino una instancia de `Contar`. Las funciones se convierten en métodos enlazados (meten `self`) gracias a que son **descriptores** (capítulo 12); `Contar` no lo es, así que `self` nunca llega y `5` ocupa su sitio. Se arregla añadiendo a `Contar` un `__get__` que devuelva `functools.partial(self, instancia)`, o, más sencillo, escribiendo el decorador como función.

## Decoradores de la biblioteca estándar

Algunos que conviene conocer:

- `@functools.cache` y `@functools.lru_cache(maxsize=…)`: memorizan resultados según los argumentos (que deben ser hashables).
- `@property`, `@staticmethod`, `@classmethod`: los veremos en el capítulo 12, porque funcionan con descriptores.
- `@dataclass`: es un decorador **de clase**: recibe la clase, le añade métodos (`__init__`, `__repr__`, `__eq__`…) y la devuelve.
- `@contextlib.contextmanager`: convierte un generador en un gestor de contexto (capítulo 15).

```python
from functools import cache

@cache
def fib(n):
    return n if n < 2 else fib(n - 1) + fib(n - 2)

print(fib(80))  # => 23416728348467685
```

Sin `@cache`, `fib(80)` tardaría años: hace un número exponencial de llamadas repetidas.

## `lru_cache` por dentro

`lru_cache` envuelve tu función con un diccionario y una lista doblemente enlazada (en CPython está escrita en C). En cada llamada:

1. **Construye una clave** con los argumentos: los posicionales en orden y, detrás, los pares nombre-valor de los que vienen con nombre. Por eso todos tienen que ser hashables (capítulo 8).
2. Si la clave está en el diccionario, devuelve el resultado guardado y mueve esa entrada al principio de la lista ("usada recientemente").
3. Si no, llama a la función, guarda el resultado y, si se pasa de `maxsize`, expulsa la entrada del final (la usada hace más tiempo: *least recently used*). `@cache` es `lru_cache(maxsize=None)`: sin límite y sin lista.

La clave se construye a partir de **cómo** llamas, no del significado de la llamada. Estas cuatro llamadas son iguales para ti, pero cuatro entradas distintas para la caché:

```python
from functools import lru_cache

@lru_cache
def descuento(precio, iva=0.21):
    return precio * iva

descuento(100)
descuento(100, 0.21)
descuento(precio=100)
descuento(100, iva=0.21)
print(descuento.cache_info().currsize)  # => 4
```

`cache_info()` te da aciertos, fallos y tamaño, y `cache_clear()` la vacía (útil entre tests). Otra consecuencia: como `1 == 1.0` y tienen el mismo hash, `f(1, 0)` y `f(1.0, 0)` comparten entrada; si el tipo importa, usa `lru_cache(typed=True)`, que añade los tipos a la clave:

```python
from functools import lru_cache

@lru_cache
def tipo(x, y):
    return type(x).__name__

print(tipo(1, 0), tipo(1.0, 0))  # => int int
```

La segunda llamada devuelve `"int"` para un `float`: es el resultado guardado de la primera.

### La caché en métodos que no libera `self`

El error más caro con `lru_cache` es ponerlo sobre un método:

```python
import gc
import weakref
from functools import lru_cache

class Servicio:
    @lru_cache(maxsize=None)
    def precio(self, sku):
        return 10

s = Servicio()
vigilante = weakref.ref(s)
s.precio("A1")
del s
gc.collect()
print(vigilante() is None)  # => False
```

`self` forma parte de la clave, y la caché vive en la **clase** (es una sola para todas las instancias), así que guarda una referencia a cada instancia que ha llamado al método: ninguna se libera mientras la clase exista. En un servicio que crea un objeto por petición, es una fuga de memoria de libro (capítulo 7). Linters como Ruff lo marcan con la regla B019. Alternativas: cachear una función de módulo que no reciba `self`, usar `functools.cached_property` si el valor depende solo de la instancia, o guardar la caché en un atributo de la propia instancia.

Y un detalle para servidores: `lru_cache` es seguro con hilos en el sentido de que su estructura interna no se corrompe, pero si dos hilos piden la misma clave a la vez, la función puede ejecutarse dos veces.

## `singledispatch`: un `if isinstance` que se puede ampliar

Una última herramienta de `functools`, que aparece en serializadores. `@singledispatch` crea una función que elige la implementación según el **tipo del primer argumento**, buscándolo en el MRO de su clase (capítulo 12):

```python
import datetime
from decimal import Decimal
from functools import singledispatch

@singledispatch
def a_json(valor):
    return valor  # caso general

@a_json.register
def _(valor: datetime.date):
    return valor.isoformat()

@a_json.register
def _(valor: Decimal):
    return str(valor)

print(a_json(datetime.date(2026, 11, 29)), a_json(Decimal("9.90")), a_json(3))  # => 2026-11-29 9.90 3
```

La ventaja frente a una cadena de `if isinstance(...)` es que otro módulo puede registrar tipos nuevos sin tocar el tuyo. Es la misma idea que usa `jsonable_encoder` de FastAPI: una tabla de "tipo → cómo convertirlo" (`datetime` → texto ISO, `Decimal` → número…) que se consulta según el tipo del valor.

## Resumen

- `def` es una instrucción que crea un objeto función al ejecutarse.
- `/` marca parámetros solo posicionales; `*` marca solo con nombre; `*args` y `**kwargs` recogen el resto.
- Un decorador es una función que recibe una función y devuelve otra; `@d` equivale a `f = d(f)`.
- Usa siempre `functools.wraps` al envolver.
- Un decorador con parámetros es una función que devuelve un decorador.
- Los decoradores se ejecutan al importar el módulo.
- Para decorar funciones `async`, el envoltorio tiene que ser `async def`; si no, `iscoroutinefunction` da `False` y FastAPI la trata como síncrona.
- `ParamSpec` (`def deco[**P, R]`) conserva la firma de la función decorada para el comprobador de tipos.
- Un decorador hecho con una clase no se enlaza como método salvo que implemente `__get__`.
- `lru_cache` usa los argumentos, tal como los pasas, como clave; sobre un método retiene `self` para siempre (B019).

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Escribe un decorador <code>@requiere_rol("admin")</code> que lance <code>PermissionError</code> si el usuario recibido no tiene ese rol.</summary>

```python
from functools import wraps

def requiere_rol(rol):
    def decorador(func):
        @wraps(func)
        def envoltorio(usuario, *args, **kwargs):
            if rol not in usuario.get("roles", []):
                raise PermissionError(f"se necesita el rol {rol}")
            return func(usuario, *args, **kwargs)
        return envoltorio
    return decorador

@requiere_rol("admin")
def borra_todo(usuario):
    return "borrado"

print(borra_todo({"roles": ["admin"]}))  # => borrado
try:
    borra_todo({"roles": []})
except PermissionError as e:
    print(e)  # => se necesita el rol admin
```
</details>

<details class="ej" markdown="1">
<summary>2. En un servicio, cada petición crea un <code>CatalogoService()</code> cuyo método <code>precio(sku)</code> lleva <code>@lru_cache</code>. La memoria del proceso no para de crecer. ¿Por qué, y cómo lo arreglas?</summary>

La caché es un atributo de la función, que vive en la clase: una sola caché para todas las instancias. Su clave incluye `self`, así que cada `CatalogoService` creado queda referenciado por la caché y nunca se libera; con `maxsize=None` (o `@cache`), la caché crece sin límite. Es la regla B019 de los linters.

Arreglos posibles, de mejor a peor según el caso:

- Si el precio depende solo del `sku`, cachea una función de módulo `precio_de(sku)` y que el método la llame.
- Si depende de la instancia pero no de argumentos, usa `functools.cached_property`, que guarda el valor en la propia instancia y muere con ella.
- Si necesitas una caché por instancia, créala en `__init__`: `self._precio = lru_cache(maxsize=256)(self._precio_sin_cache)`.

```python
from functools import lru_cache

@lru_cache(maxsize=1024)
def precio_de(sku):
    return {"A1": 10, "B2": 20}.get(sku, 0)

class CatalogoService:
    def precio(self, sku):
        return precio_de(sku)

for _ in range(3):
    CatalogoService().precio("A1")
print(precio_de.cache_info().hits, precio_de.cache_info().currsize)  # => 2 1
```
</details>

<details class="ej" markdown="1">
<summary>3. Escribe un decorador que cuente cuántas veces se ha llamado a una función, accesible como <code>func.llamadas</code>.</summary>

```python
from functools import wraps

def cuenta_llamadas(func):
    @wraps(func)
    def envoltorio(*args, **kwargs):
        envoltorio.llamadas += 1
        return func(*args, **kwargs)
    envoltorio.llamadas = 0
    return envoltorio

@cuenta_llamadas
def ping():
    return "pong"

ping()
ping()
print(ping.llamadas)  # => 2
```
</details>
