# Tipado y anotaciones

Escribes `def crear(usuario: UsuarioIn) -> UsuarioOut:` y FastAPI valida el cuerpo de la petición, convierte los tipos, genera la documentación OpenAPI y filtra la respuesta. Python es un lenguaje dinámico: ¿cómo puede una "pista de tipo" hacer todo eso? Este capítulo responde a esa pregunta, que es justo la que separa usar FastAPI de entenderlo.

## Anotar no es comprobar

Lo primero que hay que tener claro: **Python no comprueba las anotaciones de tipo.** El intérprete las guarda y sigue adelante:

```python
def duplica(n: int) -> int:
    return n * 2

print(duplica("ja"))  # => jaja
```

Ningún error. La anotación dice `int`, le pasas una cadena y Python la ejecuta igual. Las anotaciones son **metadatos**: información que se adjunta al código y que otras herramientas pueden leer. Hay dos grandes familias de herramientas que lo hacen:

- **Comprobadores estáticos** (mypy, Pyright, el de tu editor): leen el código **sin ejecutarlo** y te avisan de incoherencias antes de que el programa corra.
- **Bibliotecas en tiempo de ejecución** (Pydantic, FastAPI, dataclasses, SQLAlchemy, Typer…): leen las anotaciones **mientras el programa se ejecuta** y hacen algo con ellas: validar, convertir, generar documentación, crear columnas.

## Dónde se guardan

Las anotaciones de funciones, clases y módulos se guardan en un diccionario, `__annotations__`:

```python
def crear(nombre: str, edad: int = 0) -> dict:
    return {"nombre": nombre, "edad": edad}

print(crear.__annotations__)  # => {'nombre': <class 'str'>, 'edad': <class 'int'>, 'return': <class 'dict'>}

class Usuario:
    id: int
    email: str
    activo: bool = True

print(Usuario.__annotations__)  # => {'id': <class 'int'>, 'email': <class 'str'>, 'activo': <class 'bool'>}
print(hasattr(Usuario, "email"))  # => False
```

Fíjate en el último `print`: anotar `email: str` en una clase **no crea el atributo**. Solo apunta "aquí habrá un `email` de tipo `str`". Es la clase decorada con `@dataclass`, o la que hereda de `BaseModel` en Pydantic, la que lee ese diccionario y genera el `__init__` que asigna los atributos.

## Cuándo se evalúan: el gran cambio de la 3.14

Una anotación es una expresión de Python (`int`, `list[str]`, `Usuario | None`…), así que alguien tiene que evaluarla en algún momento. Cuándo se hace ha cambiado, y eso explica cosas que habrás visto en código ajeno.

**Hasta Python 3.13, las anotaciones se evaluaban al definir la función o la clase.** Eso causaba un problema con las **referencias adelantadas**: usar un tipo que todavía no existe.

```py
class Nodo:
    def hijo(self) -> Nodo:  # en 3.13: NameError, Nodo aún no está definido
        ...
```

Cuando Python ejecuta el `def` y evalúa `-> Nodo`, la clase `Nodo` aún no ha terminado de crearse. Había dos apaños, y los verás en mucho código:

1. Escribir el tipo como **cadena**: `-> "Nodo"`. Se guarda el texto y alguien lo resuelve más tarde.
2. Poner `from __future__ import annotations` al principio del módulo (PEP 563), que convierte **todas** las anotaciones del módulo en cadenas automáticamente.

**Desde Python 3.14, la evaluación es diferida (PEP 649 y PEP 749).** El compilador ya no evalúa las anotaciones al definir: las mete en una función oculta, `__annotate__`, que solo se ejecuta la primera vez que alguien pide `__annotations__`. Para entonces, normalmente, todos los nombres ya existen. Las referencias adelantadas funcionan sin comillas ni trucos:

```py
# Python 3.14 o superior
class Nodo:
    def hijo(self) -> Nodo:  # funciona: se evalúa más tarde
        ...

print(Nodo.hijo.__annotations__)  # {'return': <class '__main__.Nodo'>}
```

Y si una anotación nombra algo que **nunca** llega a existir, el nuevo módulo `annotationlib` permite leerla sin que falle, en varios formatos:

```py
# Python 3.14 o superior
import annotationlib

class Pedido:
    cliente: Cliente  # Cliente no existe en ningún sitio
    total: int

F = annotationlib.Format
print(annotationlib.get_annotations(Pedido, format=F.STRING))
# {'cliente': 'Cliente', 'total': 'int'}
print(annotationlib.get_annotations(Pedido, format=F.FORWARDREF))
# {'cliente': ForwardRef('Cliente', ...), 'total': <class 'int'>}
# Pedido.__annotations__ lanzaría NameError
```

Consecuencia práctica: en código nuevo para 3.14 o superior, ya no necesitas ni las comillas ni `from __future__ import annotations`. Y si mantienes código que lo usa, ahora sabes por qué está ahí.

## Cómo lee los tipos una biblioteca

Las bibliotecas que trabajan con anotaciones no suelen leer `__annotations__` a pelo, porque tendrían que lidiar con cadenas, con referencias adelantadas y con las diferencias entre versiones. Usan `typing.get_type_hints()`, que resuelve todo eso y devuelve los tipos ya evaluados:

```python
from typing import get_type_hints

class Producto:
    nombre: "str"  # anotación como cadena, al estilo antiguo
    precio: float

print(get_type_hints(Producto))  # => {'nombre': <class 'str'>, 'precio': <class 'float'>}
```

Y para las funciones, `inspect.signature()` da la firma completa: nombres, valores por defecto, tipo de parámetro (posicional, con nombre…) y anotación de cada uno. **Es exactamente lo que hace FastAPI con tus endpoints.**

```python
import inspect

def listar(categoria: str, pagina: int = 1, limite: int = 20):
    ...

for p in inspect.signature(listar).parameters.values():
    print(p.name, p.annotation.__name__, p.default)
```

Salida:

```text
categoria str <class 'inspect._empty'>
pagina int 1
limite int 20
```

`inspect._empty` significa "sin valor por defecto", es decir, obligatorio.

## Los tipos genéricos por dentro

`list[int]`, `dict[str, float]` o `int | None` también son objetos que se pueden inspeccionar. Dos funciones de `typing` los descomponen:

- `get_origin(t)`: el tipo "contenedor" (`list`, `dict`, `Union`…).
- `get_args(t)`: los parámetros (`(int,)`, `(str, float)`…).

```python
from typing import get_origin, get_args, Optional, Union

print(get_origin(list[int]), get_args(list[int]))  # => <class 'list'> (<class 'int'>,)
print(get_args(dict[str, float]))  # => (<class 'str'>, <class 'float'>)
print(Optional[int] == (int | None) == Union[int, None])  # => True
print(get_args(int | None))  # => (<class 'int'>, <class 'NoneType'>)
```

Fíjate en el tercer `print`: **`Optional[X]` no significa "argumento opcional"**, sino "puede ser `X` o `None`". Es exactamente lo mismo que `X | None` (la sintaxis moderna, desde la 3.10). Que un parámetro sea opcional (que se pueda omitir) depende de que tenga valor por defecto, no de su tipo. En Pydantic, `email: str | None` sin valor por defecto es un campo **obligatorio** que admite `null`.

Con `get_origin` y `get_args` una biblioteca puede recorrer cualquier tipo, por complejo que sea, y decidir cómo validarlo. En el proyecto del capítulo 16 construirás tu propio validador así.

## `Annotated`: metadatos dentro del tipo

`Annotated[T, x, y…]` significa "el tipo es `T`, y además adjunto estos metadatos `x`, `y`…". Para un comprobador estático es simplemente `T`; los metadatos son para las bibliotecas que los quieran leer.

```python
from typing import Annotated, get_type_hints, get_args

class Mayor:
    def __init__(self, minimo):
        self.minimo = minimo

class Pedido:
    unidades: Annotated[int, Mayor(0)]

sugerencias = get_type_hints(Pedido, include_extras=True)
tipo, *extras = get_args(sugerencias["unidades"])
print(tipo, extras[0].minimo)  # => <class 'int'> 0
print(get_type_hints(Pedido))  # => {'unidades': <class 'int'>}
```

`include_extras=True` es necesario para que `get_type_hints` no quite el `Annotated`. Así funcionan `Annotated[int, Field(gt=0)]` en Pydantic y `Annotated[str, Query(max_length=50)]` en FastAPI: el tipo dice qué es, y el objeto `Field` o `Query` lleva las reglas extra.

## Más piezas de `typing` que verás a menudo

```python
from typing import Literal, TypedDict, Protocol

Estado = Literal["pendiente", "pagado", "enviado"]

class PedidoDict(TypedDict):
    id: int
    estado: Estado

class TieneTotal(Protocol):
    def total(self) -> float: ...

class Factura:  # no hereda de TieneTotal
    def total(self) -> float:
        return 99.5

def cobrar(x: TieneTotal) -> float:
    return x.total()

print(cobrar(Factura()))  # => 99.5

def primero[T](elementos: list[T]) -> T:
    return elementos[0]

print(primero(["a", "b"]))  # => a
```

- `Literal[...]`: solo esos valores concretos. Pydantic y FastAPI lo convierten en un `enum` en la documentación.
- `TypedDict`: la forma de un diccionario (qué claves y de qué tipo). En tiempo de ejecución sigue siendo un `dict` normal.
- `Protocol`: tipado **estructural**. Cualquier clase con un método `total()` que devuelva un `float` encaja, aunque no herede de nada. Es la versión formal del "duck typing" (si camina como un pato…).
- `def primero[T](...)`: una función **genérica** (sintaxis de la 3.12). `T` es una variable de tipo: el comprobador entiende que, si le pasas `list[str]`, devuelve `str`.

## mypy frente a Pydantic

Ahora puedes ver por qué las dos herramientas son complementarias y no hacen lo mismo:

| | mypy / Pyright | Pydantic |
|---|---|---|
| Cuándo actúa | Antes de ejecutar, leyendo el código | Mientras se ejecuta, con datos reales |
| Qué comprueba | Que **tu código** es coherente consigo mismo | Que **los datos que llegan** cumplen el esquema |
| Si algo no encaja | Te avisa en el editor o en CI | Lanza `ValidationError` (FastAPI responde 422) |
| Convierte datos | No | Sí: `"42"` puede convertirse en `42` |
| Coste en ejecución | Ninguno | Sí: la validación cuesta tiempo |

mypy no puede saber qué JSON te enviará un cliente; Pydantic no puede saber si en otra parte de tu código pasas un `str` donde va un `int`. En un backend, los datos externos entran por Pydantic y, a partir de ahí, mypy vigila que tu código los use bien.

Pydantic en acción (necesitas tenerlo instalado: `pip install pydantic`):

```python
from typing import Annotated
from pydantic import BaseModel, Field, ValidationError

class LineaPedido(BaseModel):
    producto: str
    unidades: Annotated[int, Field(gt=0)]
    nota: str | None = None

l = LineaPedido(producto="teclado", unidades="3")  # "3" se convierte en 3
print(l.unidades, type(l.unidades).__name__)  # => 3 int

try:
    LineaPedido(producto="ratón", unidades=0)
except ValidationError as e:
    print(e.errors()[0]["type"])  # => greater_than
```

Por defecto, Pydantic trabaja en modo **flexible** (*lax*): acepta `"3"` para un campo `int` porque es lo habitual en datos que vienen de formularios o de una query string. Si quieres que solo acepte enteros de verdad, existe el modo estricto (`model_config = ConfigDict(strict=True)` o `Field(strict=True)`).

## Cómo lo usa FastAPI: una versión de juguete

Con lo que has visto, puedes escribir el núcleo de lo que hace FastAPI con los parámetros de una ruta: leer la firma, decidir de dónde sale cada valor y convertirlo al tipo anotado.

```python
import inspect
from typing import get_type_hints

def llamar_endpoint(funcion, query):
    """Llama a funcion sacando sus argumentos de un dict de query string."""
    tipos = get_type_hints(funcion)
    argumentos = {}
    for nombre, param in inspect.signature(funcion).parameters.items():
        if nombre in query:
            argumentos[nombre] = tipos[nombre](query[nombre])  # convierte "2" -> 2
        elif param.default is inspect.Parameter.empty:
            return {"error": f"falta el parámetro {nombre}"}, 422
    return funcion(**argumentos), 200

def listar_productos(categoria: str, pagina: int = 1):
    return {"categoria": categoria, "pagina": pagina, "siguiente": pagina + 1}

print(llamar_endpoint(listar_productos, {"categoria": "libros", "pagina": "2"}))
print(llamar_endpoint(listar_productos, {}))
```

Salida:

```text
({'categoria': 'libros', 'pagina': 2, 'siguiente': 3}, 200)
({'error': 'falta el parámetro categoria'}, 422)
```

FastAPI hace esto mismo con muchísimo más cuidado: distingue parámetros de ruta, de query, cabeceras y cuerpo; usa Pydantic para validar y convertir; y además construye con esa misma información el esquema OpenAPI que ves en `/docs`. Pero la idea central es esta: **la firma de tu función es la especificación de la API.** Por eso una anotación equivocada en un endpoint no es un detalle estético: cambia el comportamiento.

## Resumen

- Python no comprueba las anotaciones: son metadatos que leen otras herramientas.
- Se guardan en `__annotations__`. Anotar un atributo de clase no lo crea.
- Hasta la 3.13 se evaluaban al definir (de ahí las comillas y `from __future__ import annotations`); desde la 3.14 se evalúan de forma diferida y existe `annotationlib`.
- `get_type_hints`, `inspect.signature`, `get_origin` y `get_args` permiten a las bibliotecas leer y recorrer los tipos.
- `Optional[X]` es `X | None`, no "parámetro opcional". `Annotated` añade metadatos al tipo.
- mypy comprueba tu código antes de ejecutarlo; Pydantic valida los datos mientras se ejecuta. Se complementan.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En un modelo de Pydantic tienes <code>telefono: Optional[str]</code>. Un cliente envía un JSON sin el campo <code>telefono</code> y recibe un 422. ¿Por qué?</summary>

Porque `Optional[str]` solo significa "`str` o `None`", no "se puede omitir". El campo no tiene valor por defecto, así que es obligatorio (aunque admita `null`). Para que se pueda omitir, dale un valor por defecto: `telefono: str | None = None`.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una función <code>describe(tipo)</code> que devuelva un texto legible para tipos como <code>list[int]</code>, <code>dict[str, float]</code> o <code>int | None</code>.</summary>

```python
from typing import get_origin, get_args, Union
import types

def describe(tipo):
    origen = get_origin(tipo)
    args = get_args(tipo)
    if origen in (Union, types.UnionType):
        return " o ".join(describe(a) for a in args)
    if origen is list:
        return f"lista de {describe(args[0])}"
    if origen is dict:
        return f"diccionario de {describe(args[0])} a {describe(args[1])}"
    if tipo is type(None):
        return "nada"
    return tipo.__name__

print(describe(list[int]))  # => lista de int
print(describe(dict[str, list[float]]))  # => diccionario de str a lista de float
print(describe(int | None))  # => int o nada
```

Es el mismo recorrido recursivo que hacen Pydantic o FastAPI para generar esquemas.
</details>

<details class="ej" markdown="1">
<summary>3. Amplía <code>llamar_endpoint</code> para que, si la conversión falla (por ejemplo, <code>pagina="dos"</code>), devuelva un 422 con un mensaje claro en lugar de lanzar una excepción.</summary>

```python
import inspect
from typing import get_type_hints

def llamar_endpoint(funcion, query):
    tipos = get_type_hints(funcion)
    argumentos, errores = {}, []
    for nombre, param in inspect.signature(funcion).parameters.items():
        if nombre in query:
            try:
                argumentos[nombre] = tipos[nombre](query[nombre])
            except (TypeError, ValueError):
                errores.append(f"{nombre}: se esperaba {tipos[nombre].__name__}")
        elif param.default is inspect.Parameter.empty:
            errores.append(f"{nombre}: obligatorio")
    if errores:
        return {"errores": errores}, 422
    return funcion(**argumentos), 200

def listar(categoria: str, pagina: int = 1):
    return pagina

print(llamar_endpoint(listar, {"pagina": "dos"}))  # => ({'errores': ['categoria: obligatorio', 'pagina: se esperaba int']}, 422)
```

Fíjate en que acumula todos los errores en lugar de parar en el primero: es lo que hace Pydantic, y es mucho más útil para quien consume tu API.
</details>
