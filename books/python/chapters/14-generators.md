# Iteradores y generadores

Un `for` en Python parece lo más simple del mundo. Pero detrás hay un protocolo que permite recorrer una lista, un fichero de 50 GB, los resultados paginados de una API o una secuencia infinita con la misma sintaxis, y sin cargar nada entero en memoria. Ese protocolo, y los generadores que lo hacen fácil, son la herramienta más potente para controlar la memoria de tus programas.

## Iterables e iteradores

Son dos cosas distintas:

- Un **iterable** es algo que se puede recorrer: listas, cadenas, diccionarios, ficheros, `range`… Tiene un método `__iter__` que devuelve un iterador.
- Un **iterador** es el objeto que hace el recorrido: sabe por dónde va. Tiene un método `__next__` que devuelve el siguiente elemento, o lanza `StopIteration` cuando no quedan.

```python
numeros = [10, 20]  # iterable
it = iter(numeros)  # llama a numeros.__iter__()
print(next(it))  # => 10
print(next(it))  # => 20
try:
    next(it)
except StopIteration:
    print("se acabó")  # => se acabó
```

Un iterador también es iterable (su `__iter__` se devuelve a sí mismo), lo que permite usarlo en un `for`.

## Qué hace un `for` en realidad

Este bucle:

```py
for x in coleccion:
    hacer_algo(x)
```

es, en esencia, esto:

```py
it = iter(coleccion)
while True:
    try:
        x = next(it)
    except StopIteration:
        break
    hacer_algo(x)
```

Por eso cualquier objeto que implemente el protocolo funciona en un `for`, en una comprensión, en `list()`, en `sum()`, en `sorted()`, en el desempaquetado `a, b = …` y en muchos otros sitios.

## Un iterador a mano

Así se ve un iterador escrito como clase. Recorre una cuenta atrás:

```python
class CuentaAtras:
    def __init__(self, desde):
        self.actual = desde
    def __iter__(self):
        return self
    def __next__(self):
        if self.actual <= 0:
            raise StopIteration
        valor = self.actual
        self.actual -= 1
        return valor

print(list(CuentaAtras(3)))  # => [3, 2, 1]
```

Funciona, pero es mucho código para algo tan sencillo: hay que guardar el estado en atributos a mano. Los generadores resuelven eso.

## Generadores: funciones que se pausan

Una función que contiene `yield` es una **función generadora**. Llamarla **no ejecuta su código**: devuelve un objeto **generador**, que es un iterador. Cada vez que le pides el siguiente valor, la función se ejecuta hasta el siguiente `yield`, entrega el valor y **se queda congelada** ahí, con todas sus variables locales intactas, hasta que le pidas otro.

```python
def cuenta_atras(desde):
    print("empieza")
    while desde > 0:
        yield desde
        desde -= 1
    print("termina")

gen = cuenta_atras(2)
print(type(gen).__name__)  # => generator
print(next(gen))
print(next(gen))
```

Salida:

```text
generator
empieza
2
1
```

Fíjate en que `"empieza"` no se imprimió al llamar a `cuenta_atras(2)`, sino al primer `next`. Y `"termina"` solo se imprimirá cuando pidas un tercer valor: la función llegará al final y el generador lanzará `StopIteration`.

## Cómo se congela una función

Recuerda los marcos de ejecución del capítulo 6. Normalmente, al volver de una función su marco se descarta. Un generador **guarda su marco**: la instrucción por la que iba, sus variables locales y su pila. `yield` no destruye el marco; lo aparca. `next()` lo reanuda justo donde estaba.

Puedes ver el estado del generador:

```python
import inspect

def pasos():
    x = 1
    yield x
    x = 2
    yield x

g = pasos()
print(inspect.getgeneratorstate(g))  # => GEN_CREATED
next(g)
print(inspect.getgeneratorstate(g))  # => GEN_SUSPENDED
print(g.gi_frame.f_locals)  # => {'x': 1}
list(g)
print(inspect.getgeneratorstate(g))  # => GEN_CLOSED
```

Esta idea, **una función que se puede pausar y reanudar**, es la base sobre la que se construyó `async`/`await` (capítulo 21).

## La gran ventaja: memoria constante

Un generador produce los valores **de uno en uno, cuando se piden**. Nunca tiene más de uno en memoria. Compara:

```python
import sys

lista = [x * 2 for x in range(1_000_000)]
generador = (x * 2 for x in range(1_000_000))

print(sys.getsizeof(lista) > 8_000_000)  # => True
print(sys.getsizeof(generador) < 300)  # => True
print(sum(generador) == sum(lista))  # => True
```

La lista tiene un millón de elementos en memoria. La **expresión generadora** (con paréntesis en lugar de corchetes) ocupa lo mismo produzca diez valores o diez mil millones.

Esto es lo que resuelve el problema del capítulo 6 (el CSV de 2 GB). Los ficheros ya son iteradores que leen línea a línea:

```py
def lineas_con_error(ruta):
    with open(ruta) as f:
        for linea in f:  # lee una línea cada vez
            if "ERROR" in linea:
                yield linea.rstrip()

for linea in lineas_con_error("app.log"):
    print(linea)
```

Da igual que el log ocupe 50 GB: en memoria solo hay una línea cada vez.

## Tuberías de generadores

Los generadores se pueden encadenar: cada uno consume el anterior. Así construyes un procesamiento por etapas donde los datos fluyen de uno en uno, sin listas intermedias:

```python
def lee(registros):
    for r in registros:
        yield r

def solo_pagados(pedidos):
    for p in pedidos:
        if p["estado"] == "pagado":
            yield p

def importes(pedidos):
    for p in pedidos:
        yield p["importe"]

pedidos = [
    {"estado": "pagado", "importe": 30},
    {"estado": "pendiente", "importe": 99},
    {"estado": "pagado", "importe": 12},
]
print(sum(importes(solo_pagados(lee(pedidos)))))  # => 42
```

Cuando `sum` pide un valor, `importes` se lo pide a `solo_pagados`, que se lo pide a `lee`. Es una cadena "tirada" desde el final.

## Un generador solo se recorre una vez

Un iterador se gasta. Esto causa bugs muy difíciles de ver:

```python
pagados = (p for p in [1, 2, 3])
print(sum(pagados))  # => 6
print(sum(pagados))  # => 0
```

La segunda vez el generador ya está agotado, así que `sum` recibe cero elementos y devuelve 0, **sin dar ningún error**. Si necesitas recorrer los datos varias veces, conviértelos en lista (si caben en memoria) o crea un generador nuevo cada vez.

## `yield from`

`yield from otro` entrega uno a uno todos los valores de otro iterable. Es útil para delegar en otro generador, por ejemplo en estructuras recursivas:

```python
def aplana(datos):
    for x in datos:
        if isinstance(x, list):
            yield from aplana(x)
        else:
            yield x

print(list(aplana([1, [2, [3, 4]], 5])))  # => [1, 2, 3, 4, 5]
```

## Paginar una API con un generador

Un caso muy real: una API devuelve los resultados en páginas. Un generador oculta la paginación a quien lo usa:

```python
def pide_pagina(n):
    """Simula una API con 3 páginas de 2 elementos."""
    datos = {1: ["a", "b"], 2: ["c", "d"], 3: ["e"]}
    return {"items": datos.get(n, []), "hay_mas": n < 3}

def todos_los_items():
    pagina = 1
    while True:
        respuesta = pide_pagina(pagina)
        yield from respuesta["items"]
        if not respuesta["hay_mas"]:
            return
        pagina += 1

print(list(todos_los_items()))  # => ['a', 'b', 'c', 'd', 'e']
```

Y como es perezoso, si solo necesitas los tres primeros, solo se piden las páginas necesarias:

```python
from itertools import islice

print(list(islice(todos_los_items(), 3)))  # => ['a', 'b', 'c']
```

## `itertools`

El módulo `itertools` tiene herramientas para combinar iteradores sin crear listas. Algunas muy útiles:

```python
from itertools import islice, chain, groupby, batched, count

print(list(islice(count(10), 3)))  # => [10, 11, 12]
print(list(chain([1, 2], [3])))  # => [1, 2, 3]
print(list(batched(range(7), 3)))  # => [(0, 1, 2), (3, 4, 5), (6,)]

ventas = [("lunes", 10), ("lunes", 5), ("martes", 8)]
por_dia = {dia: sum(v for _, v in grupo) for dia, grupo in groupby(ventas, key=lambda x: x[0])}
print(por_dia)  # => {'lunes': 15, 'martes': 8}
```

`batched` (desde la 3.12) es ideal para insertar en base de datos por lotes. `groupby` agrupa elementos **consecutivos** con la misma clave, así que normalmente hay que ordenar antes.

## Resumen

- Iterable: se puede recorrer (`__iter__`). Iterador: hace el recorrido (`__next__`, `StopIteration`).
- Un `for` llama a `iter()` y luego a `next()` hasta `StopIteration`.
- Una función con `yield` devuelve un generador; su código se ejecuta a trozos, pausando en cada `yield` y conservando su marco.
- Los generadores usan memoria constante: perfectos para ficheros grandes, streams y paginación.
- Un generador solo se puede recorrer una vez.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Escribe un generador que lea un CSV enorme y devuelva solo las filas cuyo campo <code>pais</code> sea "ES", sin cargarlo entero.</summary>

```python
import csv
import io

def filas_de_pais(fichero, pais):
    for fila in csv.DictReader(fichero):
        if fila["pais"] == pais:
            yield fila

datos = io.StringIO("id,pais\n1,ES\n2,FR\n3,ES\n")
print([f["id"] for f in filas_de_pais(datos, "ES")])  # => ['1', '3']
```

Con un fichero real harías `with open(ruta, newline="") as f:` y le pasarías `f`.
</details>

<details class="ej" markdown="1">
<summary>2. ¿Qué imprime esto y por qué?</summary>

```python
def gen():
    yield 1
    yield 2

g = gen()
print(list(g), list(g))  # => [1, 2] []
```

El primer `list(g)` agota el generador; el segundo recibe un iterador vacío.
</details>

<details class="ej" markdown="1">
<summary>3. Inserta 10 000 usuarios en una base de datos en lotes de 500 sin crear la lista completa de lotes.</summary>

```python
from itertools import batched

def usuarios():
    for i in range(10_000):
        yield {"id": i}

lotes = 0
for lote in batched(usuarios(), 500):
    # aquí iría db.insert_many(lote)
    lotes += 1
print(lotes)  # => 20
```
</details>
