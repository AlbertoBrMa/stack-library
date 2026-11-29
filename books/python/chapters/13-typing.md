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

Un detalle que cambió en la 3.14: aunque `Usuario.__annotations__` sigue devolviendo el diccionario, ese diccionario ya **no está guardado** en `Usuario.__dict__`. Lo que guarda la clase es una función que sabe construirlo, y el diccionario se calcula la primera vez que lo pides. La siguiente sección explica por qué.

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

```python
# Python 3.14 o superior
class Nodo:
    def hijo(self) -> Nodo:  # funciona: se evalúa más tarde
        ...

print(Nodo.hijo.__annotations__)  # => {'return': <class '__main__.Nodo'>}
print(callable(Nodo.hijo.__annotate__))  # => True
```

Y si una anotación nombra algo que **nunca** llega a existir, el nuevo módulo `annotationlib` permite leerla sin que falle, en varios formatos:

```python
# Python 3.14 o superior
import annotationlib

class Pedido:
    cliente: Cliente  # Cliente no existe en ningún sitio
    total: int

F = annotationlib.Format
print(annotationlib.get_annotations(Pedido, format=F.STRING))  # => {'cliente': 'Cliente', 'total': 'int'}
refs = annotationlib.get_annotations(Pedido, format=F.FORWARDREF)
print(type(refs["cliente"]).__name__, refs["total"])  # => ForwardRef <class 'int'>
try:
    Pedido.__annotations__  # formato VALUE: evalúa de verdad
except NameError as e:
    print(e)  # => name 'Cliente' is not defined
```

Los tres formatos responden a tres necesidades distintas:

- `VALUE` (el de `__annotations__`): evalúa las expresiones y devuelve los objetos reales. Falla si algún nombre no existe.
- `FORWARDREF`: evalúa lo que puede y deja un `ForwardRef` en lo que no. Es el que necesita una biblioteca que quiere los tipos ya, pero tolera que alguno se resuelva más tarde.
- `STRING`: devuelve el texto tal como lo escribiste. Útil para documentación y para generar código.

¿Cómo consigue `FORWARDREF` no fallar? `annotationlib` llama a la función `__annotate__` con unos globales "falsos" que, en lugar de lanzar `NameError`, devuelven un objeto marcador por cada nombre desconocido. Es un truco ingenioso, y es un detalle de implementación: lo que tienes garantizado es la API de `get_annotations`.

`inspect.signature` también acepta el formato desde la 3.14, para inspeccionar funciones con anotaciones que aún no se pueden resolver: `inspect.signature(f, annotation_format=annotationlib.Format.STRING)`.

Consecuencias prácticas:

- En código nuevo para 3.14 o superior ya no necesitas ni las comillas ni `from __future__ import annotations`. Si mantienes código que lo usa, ahora sabes por qué está ahí.
- Si un módulo **mantiene** `from __future__ import annotations`, en ese módulo las anotaciones siguen siendo cadenas, también en la 3.14 y la 3.15: el `__future__` manda. PEP 749 prevé retirarlo a largo plazo, cuando ya no haya versiones con soporte que lo necesiten; por ahora sigue funcionando sin avisos.
- La evaluación diferida solo ayuda si nadie pide las anotaciones demasiado pronto. Una biblioteca que las lee **al crear la clase** (en un decorador, en `__init_subclass__` o en una metaclase) las evalúa en ese momento, y una referencia a algo que se define más abajo vuelve a fallar. Lo comprobarás en el proyecto del capítulo 16, y es el motivo de que Pydantic tenga `model_rebuild()`.

## Cómo lee los tipos una biblioteca

Las bibliotecas que trabajan con anotaciones no suelen leer `__annotations__` a pelo, porque tendrían que lidiar con cadenas, con referencias adelantadas y con las diferencias entre versiones. Tienen dos herramientas: `annotationlib.get_annotations()`, que es la forma recomendada desde la 3.14 de leer las anotaciones de un objeto concreto (con el formato que elijas), y `typing.get_type_hints()`, que existe desde hace mucho, evalúa las cadenas, recorre las clases base y devuelve los tipos ya resueltos:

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

- `get_origin(t)`: el tipo "contenedor" (`list`, `dict`, `Union`…). Desde la 3.14, `int | None` y `Optional[int]` son el mismo tipo de objeto (`typing.Union` y `types.UnionType` pasaron a ser la misma clase), y `get_origin` devuelve `typing.Union` para los dos. Hasta la 3.13 eran distintos y había que comprobar ambos, como verás en código que tiene que funcionar en versiones anteriores.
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
- `TypedDict`: la forma de un diccionario (qué claves y de qué tipo). En tiempo de ejecución sigue siendo un `dict` normal. Desde la 3.15 (PEP 728) admite `closed=True`, que le dice al comprobador que no puede haber más claves que las declaradas, y `extra_items=T`, que permite claves extra de un tipo concreto.
- `Protocol`: tipado **estructural**. Cualquier clase con un método `total()` que devuelva un `float` encaja, aunque no herede de nada. Es la versión formal del "duck typing" (si camina como un pato…). Ojo: quien lo comprueba es mypy o Pyright; en ejecución, el ejemplo funcionaría igual sin el `Protocol` (lo ves en la sección siguiente).
- `def primero[T](...)`: una función **genérica** (sintaxis de la 3.12, PEP 695). `T` es una variable de tipo: el comprobador entiende que, si le pasas `list[str]`, devuelve `str`.

## Genéricos y alias: la sintaxis moderna

La sintaxis de PEP 695 no es solo azúcar: crea objetos reales en ejecución. `primero[T]` guarda su variable de tipo en `__type_params__`, y desde la 3.13 (PEP 696) una variable de tipo puede tener **valor por defecto**, que el comprobador usa cuando no puede deducirla:

```python
def primero[T = str](elementos: list[T]) -> T:
    return elementos[0]

t = primero.__type_params__[0]
print(t.__name__, t.__default__)  # => T <class 'str'>
```

La sentencia **`type`** (también de la 3.12) define un **alias de tipo**, un nombre para un tipo largo. Su valor se evalúa de forma perezosa, así que puede referirse a sí mismo, algo que con una asignación normal es imposible:

```python
type Json = dict[str, Json] | list[Json] | str | int | float | bool | None
type Par[T] = tuple[T, T]

print(type(Json).__name__, Json.__name__)  # => TypeAliasType Json
print(Json.__value__ is not None)  # => True
```

`Json` no es el tipo `dict | list | …`, sino un objeto `TypeAliasType` que lo envuelve; el valor se calcula al pedir `__value__`. Pydantic entiende estos alias (los desenvuelve al construir el validador y el esquema), y es la forma moderna de nombrar tipos que repites en varios modelos. Si lees código que usa `Json: TypeAlias = …` o `TypeVar("T")` a mano, es la forma anterior a la 3.12 de lo mismo.

## Tipos como valores: `TypeForm`

Hay funciones que reciben **un tipo** como argumento: `describe(tipo)` en los ejercicios de este capítulo, `TypeAdapter(list[int])` en Pydantic, la función `_validar(tipo, valor)` del capítulo 16. ¿Cómo se anota ese parámetro? `type[T]` solo vale para clases: no admite `int | None` ni `list[str]`, que no son clases. Desde la 3.15 (PEP 747) existe `TypeForm`, que significa "cualquier expresión de tipo válida":

```py
# Python 3.15 o superior
from typing import Any, TypeForm

def valida[T](tipo: TypeForm[T], valor: Any) -> T: ...

edad = valida(int | None, "34")  # el comprobador deduce: int | None
```

En ejecución, `TypeForm(x)` devuelve `x` sin hacer nada; su valor es para el comprobador, que ahora puede seguir el tipo desde el argumento hasta el resultado. Es exactamente la firma que necesitan las bibliotecas de validación.

## `Protocol` frente a clases abstractas

Python tiene dos formas de decir "esto es lo que espero de un objeto", y conviene distinguirlas porque resuelven problemas distintos.

Una **clase base abstracta** (`abc.ABC`) es tipado **nominal**: para encajar, tienes que heredar de ella. A cambio, Python la hace cumplir en ejecución: no puedes crear una instancia de una subclase que no implemente los métodos abstractos, y la base puede aportar métodos ya hechos:

```python
from abc import ABC, abstractmethod

class Repositorio(ABC):
    @abstractmethod
    def obtener(self, id): ...

    def obtener_o_falla(self, id):  # método concreto heredado
        resultado = self.obtener(id)
        if resultado is None:
            raise LookupError(id)
        return resultado

class RepoIncompleto(Repositorio):
    pass

try:
    RepoIncompleto()
except TypeError as e:
    print("abstract" in str(e))  # => True
```

Por dentro, `ABCMeta` (la metaclase de `ABC`, capítulo 12) calcula al crear la clase el conjunto `__abstractmethods__`, y `object.__new__` se niega a crear instancias si no está vacío.

Un **`Protocol`** es tipado **estructural**: encaja cualquier clase con los métodos adecuados, sin heredar. Es ideal para describir lo que necesitas de código que no controlas (una sesión de base de datos, un cliente HTTP de otra biblioteca). Pero en ejecución, por defecto, **no comprueba nada**. Si quieres usar `isinstance`, tienes que marcarlo con `@runtime_checkable`, y aun así solo comprueba que **existen** atributos con esos nombres, no sus firmas ni sus tipos:

```python
from typing import Protocol, runtime_checkable

@runtime_checkable
class ConTotal(Protocol):
    def total(self) -> float: ...

class Factura:
    def total(self):
        return 99.5

class Engañosa:
    total = "no es un método"

print(isinstance(Factura(), ConTotal), isinstance(Engañosa(), ConTotal))  # => True True
```

Sin `@runtime_checkable`, `isinstance` lanza `TypeError`. Y desde la 3.15 está **en desuso** hacer `isinstance` con un protocolo que hereda de uno `runtime_checkable` sin estar marcado él también: márcalos todos explícitamente.

Regla práctica: `Protocol` para describir dependencias en las firmas (y que el comprobador estático haga el trabajo); `ABC` cuando quieres una jerarquía propia, con métodos compartidos y que Python impida instancias incompletas.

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
- Hasta la 3.13 se evaluaban al definir (de ahí las comillas y `from __future__ import annotations`); desde la 3.14 se evalúan de forma diferida con `__annotate__`, y `annotationlib` las lee en formato `VALUE`, `FORWARDREF` o `STRING`.
- `annotationlib.get_annotations`, `get_type_hints`, `inspect.signature`, `get_origin` y `get_args` permiten a las bibliotecas leer y recorrer los tipos.
- `Optional[X]` es `X | None`, no "parámetro opcional". `Annotated` añade metadatos al tipo.
- `def f[T = str]`, `type Alias = …` y `TypeForm` (3.15) son la sintaxis moderna de genéricos, alias y "tipos como valores".
- `ABC` es nominal y se hace cumplir en ejecución; `Protocol` es estructural y lo comprueba el analizador estático (`@runtime_checkable` solo mira que existan los nombres).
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

Es el mismo recorrido recursivo que hacen Pydantic o FastAPI para generar esquemas. La comprobación `origen in (Union, types.UnionType)` cubre también la 3.13 y anteriores; desde la 3.14 los dos nombres son la misma clase y bastaría con `origen is Union`.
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
