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

Un generador produce los valores **de uno en uno, cuando se piden**. Lo que ocupa es su marco (la posición y las variables locales), y eso no depende de cuántos valores vaya a producir: no guarda los que ya entregó ni calcula los que vienen. Compara:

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

Desde la 3.15 (PEP 798) puedes desempaquetar con `*` dentro de una comprensión o una expresión generadora, que es una forma legible de aplanar un nivel sin `chain.from_iterable`:

```py
# Python 3.15 o superior
paginas = [["a", "b"], ["c"]]
print([*p for p in paginas])     # ['a', 'b', 'c']
print(sum(*p for p in [[1, 2], [3]]))  # 6, sin crear listas intermedias
```

## El protocolo completo: `send`, `throw` y `close`

Hasta aquí has usado los generadores en un solo sentido: ellos producen, tú consumes con `next`. Pero un generador es un canal en **dos** sentidos, y conocer el resto del protocolo explica cómo funcionan `@contextmanager` (capítulo 15), las dependencias con `yield` de FastAPI y, en el fondo, las corrutinas de `asyncio` (capítulo 21).

**`send(valor)`** reanuda el generador como `next`, pero además hace que la expresión `yield` en la que estaba parado **devuelva** ese valor. `next(g)` es lo mismo que `g.send(None)`. El primer envío tiene que ser `None`, porque el generador aún no ha llegado a ningún `yield` que pueda recibir nada:

```python
def media_movil():
    total, n = 0, 0
    valor = yield None  # aquí recibe lo que le envíes
    while valor is not None:
        total += valor
        n += 1
        valor = yield total / n
    return n  # el valor de retorno viaja en StopIteration

m = media_movil()
next(m)  # lo lleva hasta el primer yield
print(m.send(10), m.send(20))  # => 10.0 15.0
try:
    m.send(None)
except StopIteration as fin:
    print(fin.value)  # => 2
```

Fíjate en el `return n`: en un generador, `return` no entrega un valor a quien itera (un `for` lo ignora), sino que lo mete en la excepción `StopIteration`, en su atributo `value`. Quien sí lo recoge es `yield from`, que hace de "tubería" en los dos sentidos (reenvía `send` y `throw` al subgenerador) y al final **vale** lo que el subgenerador devolvió:

```python
def subtarea():
    yield "paso 1"
    return "resultado"

def tarea():
    r = yield from subtarea()
    yield f"la subtarea devolvió {r}"

print(list(tarea()))  # => ['paso 1', 'la subtarea devolvió resultado']
```

Esta pareja, `send` para meter valores y `yield from` para delegar, es literalmente cómo se implementaban las corrutinas antes de `async`/`await`. Y `await`, por dentro, usa el mismo mecanismo de reenvío que `yield from`.

**`throw(excepcion)`** lanza una excepción **dentro** del generador, en el punto del `yield` en que está parado. Si el generador la captura y vuelve a hacer `yield`, ese valor es lo que devuelve `throw`:

```python
def trabajador():
    while True:
        try:
            yield "trabajando"
        except ValueError as e:
            yield f"recuperado de {e}"

t = trabajador()
next(t)
print(t.throw(ValueError("dato corrupto")))  # => recuperado de dato corrupto
```

Así es como `@contextmanager` hace que una excepción del bloque `with` "aparezca" en el `yield` de tu generador. (Desde la 3.15 está en desuso la forma antigua con tres argumentos, `throw(tipo, valor, traceback)`: pasa solo la excepción.)

## `close`, `GeneratorExit` y la limpieza

**`close()`** lanza `GeneratorExit` en el `yield` en el que está parado el generador. Si el generador tiene un `finally` o un `with` abierto, se ejecutan: es la forma de decirle "ya no quiero más valores, limpia":

```python
registro = []

def lee_filas():
    registro.append("abre conexión")
    try:
        yield "fila 1"
        yield "fila 2"
    finally:
        registro.append("cierra conexión")

g = lee_filas()
next(g)
g.close()
print(registro)  # => ['abre conexión', 'cierra conexión']
```

No tienes que llamar a `close` casi nunca: CPython lo llama cuando el generador se destruye (por conteo de referencias, capítulo 7). Pero eso es un **detalle de implementación**: en otras implementaciones de Python, o si el generador queda atrapado en un ciclo de referencias, la limpieza puede retrasarse. Si el generador tiene recursos abiertos y puede que no lo consumas entero (por ejemplo, con `islice`), ciérralo tú o envuélvelo con `contextlib.closing`.

Dos reglas que el intérprete hace cumplir:

- Si un generador captura `GeneratorExit` y hace otro `yield`, `close()` lanza `RuntimeError("generator ignored GeneratorExit")`. Un generador al que le piden cerrar no puede seguir produciendo.
- **PEP 479** (desde la 3.7): si una excepción `StopIteration` se escapa **dentro** del cuerpo de un generador, se convierte en `RuntimeError`. Antes, un `next()` descuidado dentro de un generador lo terminaba en silencio, como si se hubieran acabado los datos, y escondía el error:

```python
def primero_de_cada(listas):
    for l in listas:
        yield next(iter(l))  # con una lista vacía, next lanza StopIteration

try:
    print(list(primero_de_cada([[1], [], [3]])))
except RuntimeError as e:
    print(e)  # => generator raised StopIteration
```

Para terminar un generador, usa `return`, nunca `raise StopIteration`.

## Generadores asíncronos

Si una función es `async def` y contiene `yield`, es un **generador asíncrono**: produce valores igual que un generador, pero entre valor y valor puede hacer `await` (esperar una consulta, una respuesta de red) sin bloquear el bucle de eventos (capítulo 21). Se consume con `async for`, y el protocolo es el mismo con nombres asíncronos: `__anext__`, `asend`, `athrow` y `aclose`.

```python
import asyncio

async def eventos():
    try:
        for i in range(3):
            await asyncio.sleep(0)  # aquí iría una consulta o una lectura de red
            yield f"evento {i}"
    finally:
        print("cierra el cursor")

async def main():
    print([e async for e in eventos()])
    flujo = eventos()
    print(await anext(flujo))
    await flujo.aclose()  # ejecuta el finally ahora

asyncio.run(main())
```

Salida:

```text
cierra el cursor
['evento 0', 'evento 1', 'evento 2']
evento 0
cierra el cursor
```

Aquí está la diferencia importante con los generadores normales: el `finally` de un generador asíncrono puede contener `await`, así que **no se puede ejecutar** desde el recolector de basura, que es síncrono. Si abandonas uno a medias sin `aclose()`, `asyncio` intenta cerrarlo más tarde por su cuenta (con un *hook* que registra al empezar), pero en otra tarea y sin orden garantizado. Por eso, en código con recursos (conexiones, ficheros, cursores), cierra los generadores asíncronos explícitamente o usa `contextlib.aclosing`:

```py
from contextlib import aclosing

async with aclosing(eventos()) as flujo:
    async for e in flujo:
        if e == "evento 1":
            break  # aclose se llama igualmente al salir del with
```

Los verás en tres sitios del trabajo diario con FastAPI:

- **`StreamingResponse`** y las respuestas SSE aceptan un generador asíncrono y envían cada valor según se produce. Si el cliente se desconecta, el servidor deja de iterar: la cancelación llega al `await` en el que esté parado tu generador (o se cierra con `aclose`), y tu `finally` es donde se libera lo que tenías abierto.
- **`@asynccontextmanager`** convierte un generador asíncrono con un solo `yield` en un gestor de contexto asíncrono (capítulo 15). Es exactamente lo que usas para el **`lifespan`** de FastAPI: lo de antes del `yield` se ejecuta al arrancar, lo de después al apagar.
- Las **dependencias con `yield`** de FastAPI declaradas con `async def` son generadores asíncronos: FastAPI los envuelve en un gestor de contexto asíncrono, obtiene el valor del `yield` (la sesión de base de datos) y, al terminar, los reanuda o les lanza dentro la excepción del endpoint.

## Resumen

- Iterable: se puede recorrer (`__iter__`). Iterador: hace el recorrido (`__next__`, `StopIteration`).
- Un `for` llama a `iter()` y luego a `next()` hasta `StopIteration`.
- Una función con `yield` devuelve un generador; su código se ejecuta a trozos, pausando en cada `yield` y conservando su marco.
- Los generadores usan memoria constante: perfectos para ficheros grandes, streams y paginación.
- Un generador solo se puede recorrer una vez.
- `send` mete valores en el `yield`, `throw` lanza una excepción en él y `close` lanza `GeneratorExit` para que se ejecute la limpieza. `return` en un generador viaja en `StopIteration.value` y lo recoge `yield from`.
- Una `StopIteration` que se escapa dentro de un generador se convierte en `RuntimeError` (PEP 479).
- Los generadores asíncronos (`async def` con `yield`) se recorren con `async for` y se cierran con `aclose()`; son la base de `StreamingResponse`, `lifespan` y las dependencias asíncronas con `yield`.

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
<summary>2. Un endpoint devuelve bien los productos en la primera petición y una lista vacía en todas las siguientes, sin ningún error. ¿Qué pasa?</summary>

```python
CATALOGO = [{"id": 1, "activo": True}, {"id": 2, "activo": False}]
ACTIVOS = (p for p in CATALOGO if p["activo"])  # calculado una vez, al importar

def listar_activos():  # el cuerpo del endpoint
    return list(ACTIVOS)

print(listar_activos())  # => [{'id': 1, 'activo': True}]
print(listar_activos())  # => []
```

`ACTIVOS` es una expresión generadora creada **una sola vez**, al importar el módulo. La primera petición la agota; las siguientes reciben un iterador vacío, y `list()` devuelve `[]` sin quejarse. Es un bug típico al "optimizar" código moviendo un cálculo al nivel del módulo, y la IA lo comete con frecuencia porque los paréntesis parecen una tupla. Soluciones: crear el generador dentro de la función, en cada llamada, o guardar una lista (`ACTIVOS = [p for p in …]`) si los datos no cambian.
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

<details class="ej" markdown="1">
<summary>4. Escribe un generador que lea filas de una "conexión" y garantice que se cierra aunque quien lo consuma se pare a mitad con <code>islice</code>. Comprueba cuándo se cierra.</summary>

```python
from contextlib import closing
from itertools import islice

estado = []

def filas():
    estado.append("abierta")
    try:
        for i in range(1_000):
            yield i
    finally:
        estado.append("cerrada")

with closing(filas()) as g:
    primeras = list(islice(g, 3))
    print(primeras, estado)  # => [0, 1, 2] ['abierta']
print(estado)  # => ['abierta', 'cerrada']
```

`islice` deja de pedir valores tras el tercero, pero el generador sigue vivo y parado en su `yield`: la conexión sigue abierta. `closing` llama a `g.close()` al salir del `with`, lo que lanza `GeneratorExit` en el `yield` y ejecuta el `finally`. Sin `closing`, en CPython se cerraría cuando `g` dejara de tener referencias; con `closing`, el momento queda claro en el código, que es lo que quieres con recursos de verdad.
</details>
