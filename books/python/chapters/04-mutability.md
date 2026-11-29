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
- Solo los objetos hashables (en la práctica, inmutables "hasta el fondo") sirven como claves de diccionario.
- `+=` modifica en su sitio si el tipo lo permite.
- Los valores por defecto se evalúan una vez: usa `None` o `default_factory`.
- Copia superficial: contenedor nuevo, contenido compartido. Copia profunda: todo nuevo.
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
