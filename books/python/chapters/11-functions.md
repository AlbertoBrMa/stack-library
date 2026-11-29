# Funciones y decoradores

Usas decoradores todos los días aunque quizá no lo pienses: `@app.get("/usuarios")` en FastAPI, `@pytest.fixture`, `@dataclass`, `@property`. En este capítulo vas a entender exactamente qué hacen, hasta el punto de poder escribir los tuyos.

## Qué pasa al ejecutar `def`

`def` no es una declaración que se "lee" antes de ejecutar el programa: es una **instrucción** que se ejecuta cuando le llega el turno. Cuando CPython ejecuta un `def`:

1. Toma el objeto código, que ya se compiló junto con el resto del archivo.
2. Evalúa los valores por defecto (por eso se evalúan una sola vez: capítulo 4).
3. Crea un objeto `function` que une el código, los valores por defecto, las globales del módulo y, si es una closure, sus celdas.
4. Asigna ese objeto al nombre de la función.

Por eso puedes definir funciones dentro de un `if`, dentro de otras funciones, o redefinirlas:

```python
import sys

if sys.version_info >= (3, 0):
    def version():
        return "moderna"
else:
    def version():
        return "antigua"

print(version())  # => moderna
```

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

`@wraps(func)` copia el nombre, el docstring y otros metadatos, y guarda la original en `__wrapped__`. `inspect.signature` sigue ese `__wrapped__` para mostrar la firma real. **Úsalo siempre.**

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
def etiqueta(texto):
    def decorador(func):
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

Equivale a `saludo = etiqueta("b")(etiqueta("i")(saludo))`.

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

## Resumen

- `def` es una instrucción que crea un objeto función al ejecutarse.
- `/` marca parámetros solo posicionales; `*` marca solo con nombre; `*args` y `**kwargs` recogen el resto.
- Un decorador es una función que recibe una función y devuelve otra; `@d` equivale a `f = d(f)`.
- Usa siempre `functools.wraps` al envolver.
- Un decorador con parámetros es una función que devuelve un decorador.
- Los decoradores se ejecutan al importar el módulo.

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
<summary>2. ¿Por qué <code>@lru_cache</code> falla si la función recibe una lista?</summary>

Porque guarda los resultados en un diccionario cuya clave se construye con los argumentos, y una lista no es hashable (capítulo 8). Solución: pasar una tupla, o convertir el argumento antes de llamar.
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
