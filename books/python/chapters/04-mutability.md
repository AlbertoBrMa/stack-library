# Mutabilidad y copias

En el capítulo anterior viste que los nombres son etiquetas. Ahora toca la otra mitad: qué objetos se pueden modificar, qué significa copiar de verdad y por qué ciertos bugs aparecen solo "a veces".

## Mutables e inmutables

| Inmutables | Mutables |
|---|---|
| `int`, `float`, `complex`, `bool` | `list` |
| `str`, `bytes` | `dict` |
| `tuple`, `frozenset` | `set` |
| `None`, `range` | `bytearray` |
| `frozendict` (3.15+) | la mayoría de instancias de tus clases |

"Inmutable" significa que el objeto no ofrece ninguna forma de cambiar su valor después de crearlo. Todas las operaciones que parecen modificarlo, en realidad, devuelven un objeto nuevo:

```python
s = "hola"
t = s.upper()
print(s)  # => hola
print(t)  # => HOLA
```

`upper()` no cambia `s`; devuelve otra cadena. Esto confunde al principio porque `s.upper()` "parece" que actúa sobre `s`.

## Por qué existen los inmutables

No es una manía. La inmutabilidad da tres ventajas:

1. **Seguridad al compartir.** Si nadie puede cambiar un objeto, da igual cuántos nombres apunten a él. Por eso con enteros y cadenas el aliasing no te muerde nunca.
2. **Se pueden usar como claves de diccionario y en conjuntos.** Un diccionario coloca cada clave según su *hash* (capítulo 8). Si la clave cambiara después de meterla, quedaría en el sitio equivocado y no la encontrarías.
3. **Optimizaciones.** El intérprete puede reutilizarlos (la caché de enteros pequeños, la tupla vacía única, la reutilización de constantes).

```python
cache = {}
cache[(40.41, -3.70)] = "Madrid"  # una tupla sirve como clave
print(cache[(40.41, -3.70)])  # => Madrid
```

```py
cache[[40.41, -3.70]] = "Madrid"  # TypeError: unhashable type: 'list'
```

## La tupla inmutable que cambia

Una tupla es inmutable, pero solo en un sentido concreto: **no puedes cambiar qué objetos contiene**. Si alguno de esos objetos es mutable, ese objeto sí puede cambiar:

```python
t = (1, [2, 3])
t[1].append(4)
print(t)  # => (1, [2, 3, 4])
```

La tupla sigue apuntando a los mismos dos objetos; lo que cambió fue la lista. Por eso una tupla que contiene una lista **no es hashable** y no sirve como clave.

Y un clásico de las entrevistas, que mezcla todo lo anterior:

```python
t = (1, [2, 3])
try:
    t[1] += [4]
except TypeError as e:
    print("error:", e)
print(t)  # => (1, [2, 3, 4])
```

¡Lanza un error **y** modifica la lista! `t[1] += [4]` hace dos cosas: primero llama a `lista.__iadd__([4])`, que extiende la lista en su sitio (esto funciona), y después intenta `t[1] = resultado`, que falla porque la tupla es inmutable. El error llega tarde: la lista ya cambió.

## `+=` no es siempre `= +`

Con inmutables, `a += b` equivale a `a = a + b`. Con mutables, no:

```python
a = [1, 2]
alias = a
a += [3]  # list.__iadd__: modifica en su sitio
print(alias)  # => [1, 2, 3]

a = [1, 2]
alias = a
a = a + [3]  # list.__add__: crea una lista nueva
print(alias)  # => [1, 2]
```

`+=` intenta primero el método `__iadd__` ("in-place add"). Las listas lo implementan modificándose a sí mismas. Si el tipo no lo tiene (enteros, cadenas, tuplas), Python recurre a `__add__` y reasigna.

## El argumento por defecto mutable

Es probablemente el bug más famoso de Python:

```python
def añade_tarea(tarea, lista=[]):
    lista.append(tarea)
    return lista

print(añade_tarea("comprar"))  # => ['comprar']
print(añade_tarea("estudiar"))  # => ['comprar', 'estudiar']
```

La segunda llamada "recuerda" la primera. ¿Por qué? Porque **los valores por defecto se evalúan una sola vez, al definir la función**, no en cada llamada. El `[]` se crea cuando Python ejecuta la línea `def`, se guarda en la función, y todas las llamadas comparten esa misma lista. Puedes verla:

```python
def f(x, acumulado=[]):
    acumulado.append(x)

f(1)
f(2)
print(f.__defaults__)  # => ([1, 2],)
```

La solución idiomática es usar `None` como centinela y crear el objeto dentro:

```python
def añade_tarea(tarea, lista=None):
    if lista is None:
        lista = []
    lista.append(tarea)
    return lista

print(añade_tarea("comprar"))  # => ['comprar']
print(añade_tarea("estudiar"))  # => ['estudiar']
```

En Pydantic y en las dataclasses verás `Field(default_factory=list)` o `field(default_factory=list)`. Es la misma idea: en lugar de un objeto creado una vez, una **fábrica** que crea uno nuevo cada vez.

```python
from dataclasses import dataclass, field

@dataclass
class Carrito:
    productos: list = field(default_factory=list)

a = Carrito()
b = Carrito()
a.productos.append("pan")
print(b.productos)  # => []
```

## Copias superficiales y profundas

Si quieres un objeto independiente, tienes que copiarlo explícitamente. Hay dos niveles:

- **Copia superficial** (*shallow*): crea un contenedor nuevo, pero con **las mismas referencias** dentro. `lista.copy()`, `lista[:]`, `list(lista)`, `dict(d)`, `{**d}` y `copy.copy(x)` hacen esto.
- **Copia profunda** (*deep*): copia el contenedor y, recursivamente, todo lo que contiene. `copy.deepcopy(x)`.

```python
import copy

pedido = {"cliente": "Ana", "lineas": [{"producto": "pan", "uds": 1}]}

superficial = copy.copy(pedido)
profunda = copy.deepcopy(pedido)

pedido["lineas"][0]["uds"] = 5

print(superficial["lineas"][0]["uds"])  # => 5
print(profunda["lineas"][0]["uds"])  # => 1
```

La copia superficial tiene su propio diccionario exterior, pero comparte la lista `lineas` con el original. Cambias algo dentro de la lista y lo ves en las dos.

¿Por qué no usar siempre `deepcopy`? Porque es lento (recorre todo el árbol de objetos) y a veces no es lo que quieres: puede haber objetos que deberían compartirse, como una conexión a base de datos. `deepcopy` gestiona bien los ciclos (un objeto que se contiene a sí mismo) gracias a un diccionario `memo` que recuerda lo ya copiado.

## Cómo copia `copy` por dentro

¿Cómo sabe `copy.copy` copiar un objeto de una clase que acabas de escribir? Por orden, mira:

1. Si el tipo es uno de los inmutables conocidos (`int`, `str`, `tuple`…), no copia nada: devuelve el mismo objeto. Copiar algo que no puede cambiar no aporta nada.
2. Si la clase define `__copy__` (o `__deepcopy__(self, memo)` para la copia profunda), lo usa.
3. Si no, usa el mismo mecanismo que `pickle`: `__reduce_ex__`, que describe cómo reconstruir el objeto (su clase y su estado, normalmente el `__dict__`). Crea un objeto nuevo de la misma clase sin llamar a `__init__` y le pone ese estado.

El paso 3 explica un error que verás alguna vez: `deepcopy` de algo que contiene un *lock*, un socket o una conexión falla con el mismo mensaje que `pickle`, porque esos objetos no saben describirse:

```python
import copy
import threading

try:
    copy.deepcopy({"lock": threading.Lock()})
except TypeError as e:
    print(e)  # => cannot pickle '_thread.lock' object
```

Cuando una clase tiene partes que deben **compartirse** (una conexión, un cliente HTTP) y partes que deben **copiarse** (una caché, una lista de pendientes), define tú `__deepcopy__`. Pasa siempre el `memo` a las copias internas, para no romper la detección de ciclos:

```python
import copy

class Servicio:
    def __init__(self, conexion, pendientes):
        self.conexion = conexion
        self.pendientes = pendientes

    def __deepcopy__(self, memo):
        # la conexión se comparte; los pendientes se copian de verdad
        return Servicio(self.conexion, copy.deepcopy(self.pendientes, memo))

s = Servicio(conexion=object(), pendientes=[["a"]])
s2 = copy.deepcopy(s)
print(s2.conexion is s.conexion)  # => True
print(s2.pendientes[0] is s.pendientes[0])  # => False
```

## `copy.replace`: "igual, pero con esto cambiado"

Con datos inmutables, lo que haces casi siempre no es copiar, sino crear una **variante**: "esta configuración, pero con `debug=True`". Desde la 3.13, `copy.replace(obj, **cambios)` lo hace de forma uniforme para las *dataclasses*, las *namedtuples*, los objetos de `datetime` y cualquier clase que defina `__replace__`:

```python
import copy
from dataclasses import dataclass

@dataclass(frozen=True)
class Config:
    debug: bool
    puerto: int

base = Config(debug=False, puerto=8000)
nueva = copy.replace(base, debug=True)
print(nueva)  # => Config(debug=True, puerto=8000)
print(base.debug)  # => False
```

En una *dataclass*, `copy.replace` vuelve a llamar a `__init__` (y a `__post_init__`), así que tus validaciones se ejecutan también en la variante. Es una copia **superficial**: los campos que no cambias se comparten.

En Pydantic, el equivalente es `modelo.model_copy(update={...})`, y tiene dos trampas que conviene conocer:

- Es **superficial** por defecto: una lista del modelo original y la de la copia son el mismo objeto. Para una copia independiente, `model_copy(deep=True)`.
- **No valida** lo que pasas en `update`. Si pones `{"edad": "treinta"}` en un campo `int`, la copia lo acepta tal cual. Si los datos vienen de fuera, valida con `Modelo.model_validate({**modelo.model_dump(), **cambios})`.

```python
from pydantic import BaseModel

class Usuario(BaseModel):
    nombre: str
    edad: int
    roles: list[str] = []

u = Usuario(nombre="Ana", edad=30, roles=["admin"])
print(u.model_copy().roles is u.roles)  # => True
print(u.model_copy(deep=True).roles is u.roles)  # => False
print(repr(u.model_copy(update={"edad": "treinta"}).edad))  # => 'treinta'
```

## Modificar una colección mientras la recorres

Otro error típico: borrar elementos de una lista mientras la recorres.

```python
numeros = [1, 2, 2, 3, 4]
for n in numeros:
    if n % 2 == 0:
        numeros.remove(n)
print(numeros)  # => [1, 2, 3]
```

Queda un 2. El bucle `for` avanza por índice: al borrar el primer 2 (índice 1), todo se desplaza, el segundo 2 pasa al índice 1 y el bucle salta al índice 2. Soluciones: construir una lista nueva, o recorrer una copia.

```python
numeros = [1, 2, 2, 3, 4]
numeros = [n for n in numeros if n % 2 != 0]
print(numeros)  # => [1, 3]
```

Con diccionarios, Python te protege con un error:

```py
d = {"a": 1, "b": 2}
for k in d:
    del d[k]  # RuntimeError: dictionary changed size during iteration
```

La solución es recorrer una copia de las claves: `for k in list(d):`.

## Resumen

- Inmutables: números, cadenas, tuplas, `frozenset`, `frozendict`. Mutables: listas, diccionarios, conjuntos y casi todos tus objetos.
- Solo los objetos hashables sirven como claves de diccionario. Los contenedores integrados son hashables solo si son inmutables hasta el fondo (una tupla con una lista dentro no lo es). Las instancias de tus clases son hashables por identidad aunque sean mutables, salvo que definas `__eq__` (capítulo 8).
- `+=` modifica en su sitio si el tipo lo permite.
- Los valores por defecto se evalúan una vez: usa `None` o `default_factory`.
- Copia superficial: contenedor nuevo, contenido compartido. Copia profunda: todo nuevo.
- `copy` usa `__copy__`/`__deepcopy__` si existen y, si no, el mecanismo de `pickle`; por eso falla con locks y conexiones. Define `__deepcopy__` cuando parte del objeto deba compartirse.
- `copy.replace` (3.13+) crea variantes de objetos inmutables; en Pydantic, `model_copy` es superficial y no valida el `update`.
- No modifiques una colección mientras la recorres.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Tienes una función de FastAPI que recibe un modelo con una lista y la guarda en una caché global. Después, otro endpoint modifica esa lista. ¿Qué pasa con la caché?</summary>

La caché guarda una referencia al mismo objeto lista, no una copia. Si otro código modifica la lista, la caché "cambia" también. Si quieres que la caché sea una foto fija, guarda una copia (`list(datos)` o `copy.deepcopy` si contiene objetos mutables) o convierte los datos a estructuras inmutables (`tuple`).
</details>

<details class="ej" markdown="1">
<summary>2. ¿Es hashable <code>(1, (2, 3))</code>? ¿Y <code>(1, [2, 3])</code>? Compruébalo con <code>hash()</code>.</summary>

```python
print(isinstance(hash((1, (2, 3))), int))  # => True
try:
    hash((1, [2, 3]))
except TypeError:
    print("no es hashable")  # => no es hashable
```

Una tupla es hashable solo si todos sus elementos lo son, porque su hash se calcula combinando los de sus elementos.
</details>

<details class="ej" markdown="1">
<summary>3. Escribe <code>actualiza(config, **cambios)</code> que devuelva una configuración nueva con los cambios aplicados sin tocar la original.</summary>

```python
def actualiza(config, **cambios):
    return {**config, **cambios}

base = {"debug": False, "puerto": 8000}
nueva = actualiza(base, debug=True)
print(base["debug"], nueva["debug"])  # => False True
```

Ojo: es una copia superficial. Si `config` contiene listas o diccionarios anidados, siguen compartidos.
</details>

<details class="ej" markdown="1">
<summary>4. Un endpoint de FastAPI recibe un <code>Pedido</code> de Pydantic, hace <code>borrador = pedido.model_copy()</code>, añade una línea con <code>borrador.lineas.append(...)</code> para calcular un total provisional y descarta el borrador. Después, el pedido original guardado en base de datos tiene una línea de más. ¿Por qué? ¿Cómo lo arreglas?</summary>

`model_copy()` es una copia superficial: `borrador.lineas` es **la misma lista** que `pedido.lineas`, así que el `append` modifica el original. Tres arreglos posibles, de más a menos recomendable:

- No mutar: calcula con una lista nueva, `lineas = [*pedido.lineas, nueva]`, o con `pedido.model_copy(update={"lineas": [*pedido.lineas, nueva]})`.
- `pedido.model_copy(deep=True)`, si de verdad necesitas un objeto independiente que vas a modificar.
- Si el borrador viene de datos externos, reconstrúyelo con `model_validate` para que se valide.

```python
from pydantic import BaseModel

class Pedido(BaseModel):
    lineas: list[str]

pedido = Pedido(lineas=["pan"])
borrador = pedido.model_copy()
borrador.lineas.append("leche")
print(pedido.lineas)  # => ['pan', 'leche']
```
</details>
