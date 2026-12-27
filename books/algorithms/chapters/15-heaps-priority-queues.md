# Montículos y colas de prioridad

Muchos problemas no necesitan tener los datos ordenados: les basta con saber cuál va primero. Un planificador quiere la tarea más urgente; un bucle de eventos, el temporizador que vence antes; Dijkstra (capítulo 20), el vértice más cercano que queda por visitar; un panel de métricas, los diez endpoints más lentos de entre millones de peticiones. Ordenarlo todo cada vez sería tirar trabajo; un árbol equilibrado (capítulo 14) sirve, pero es demasiado para esto. La estructura justa es la **cola de prioridad**, y su implementación clásica, el **montículo binario**: un árbol guardado en un array sin un solo puntero.

En este capítulo construyes un montículo, ves por qué meter y sacar cuestan O(log n) y por qué construirlo de golpe cuesta solo O(n), con la demostración. Después abres `heapq` por dentro, que tiene un par de sorpresas respecto a los libros de texto, y lo usas para los tres trabajos en que brilla: los *k* mayores, fusionar listas ordenadas y planificar en el tiempo, como hace `asyncio`.

## La cola de prioridad

Una **cola de prioridad** es un tipo abstracto con dos operaciones principales: **meter** un elemento con su prioridad y **sacar** el de prioridad más alta (por convenio, aquí y en Python, el *menor*). A menudo también **mirar** el primero sin sacarlo. Hay muchas formas de implementarla, y la comparación explica por qué se usa la que se usa:

| Implementación | Meter | Sacar el mínimo | Mirar |
|---|---|---|---|
| Lista sin ordenar | O(1) | O(n): hay que buscarlo | O(n) |
| Lista ordenada | O(n): hay que desplazar | O(1) desde el final | O(1) |
| Árbol equilibrado | O(log n) | O(log n) | O(log n), u O(1) guardándolo |
| **Montículo binario** | **O(log n)** | **O(log n)** | **O(1)** |

El árbol equilibrado tiene los mismos costes, pero mantiene un orden total que aquí nadie usa, con punteros, rotaciones y nodos repartidos por la memoria. El montículo mantiene solo el orden imprescindible para encontrar el mínimo, en un array contiguo.

## El montículo binario

Un **montículo binario de mínimos** es un árbol binario con dos propiedades:

1. **De forma**: es completo, todos los niveles llenos salvo quizá el último, que se rellena de izquierda a derecha.
2. **De orden**: cada nodo es menor o igual que sus hijos.

De la segunda sale que el mínimo está siempre en la raíz. Pero no dice nada de los hermanos entre sí, ni de un nodo con sus «sobrinos»: el montículo es un orden **parcial**, mucho más barato de mantener que uno total. Y la primera propiedad permite guardarlo en un array por niveles, con la aritmética del capítulo 13: los hijos de *i* en 2*i* + 1 y 2*i* + 2, el padre en (*i* − 1) // 2.

![Un montículo de mínimos de diez elementos dibujado como árbol y como array. El árbol tiene la raíz 2; sus hijos son 5 y 3; los hijos de 5 son 9 y 6; los de 3, 8 y 4; los de 9, 15 y 11; el hijo de 6 es 7. Cada nodo es menor o igual que sus hijos. Junto a cada nodo, su índice del 0 al 9. Debajo, el array con los valores 2, 5, 3, 9, 6, 8, 4, 15, 11 y 7. La raíz, el mínimo, está destacada en azul en el árbol y en la casilla 0 del array.](figures/15-heap-array.svg "Un montículo de mínimos: cada padre es menor que sus hijos, y el mínimo está en la casilla 0")

La altura de un árbol completo de *n* nodos es ⌊log n⌋, y las dos operaciones que siguen recorren como mucho un camino de la raíz a una hoja. Esa es toda la garantía.

## Meter: subir

Para meter un elemento sin romper la forma, solo hay un sitio: la primera casilla libre, al final del array. Eso puede romper el orden si el nuevo es menor que su padre. Se arregla **subiéndolo**: mientras sea menor que su padre, se intercambian. Cada intercambio arregla el orden en ese nivel y como mucho lo rompe en el de arriba, así que basta con un camino hasta la raíz.

```python
class Monticulo:
    def __init__(self):
        self.a, self.comparaciones = [], 0

    def _menor(self, i, j):
        self.comparaciones += 1
        return self.a[i] < self.a[j]

    def _subir(self, i):
        while i > 0:
            padre = (i - 1) // 2
            if not self._menor(i, padre):
                break
            self.a[i], self.a[padre] = self.a[padre], self.a[i]
            i = padre

    def meter(self, x):
        self.a.append(x)
        self._subir(len(self.a) - 1)

m = Monticulo()
for x in [9, 5, 8, 2, 6, 3, 4, 15, 11, 7]:
    m.meter(x)
print(m.a)  # => [2, 5, 3, 9, 6, 8, 4, 15, 11, 7]
```

En el peor caso, cada `meter` hace ⌊log n⌋ comparaciones: cuando llega un elemento menor que todos y sube hasta la raíz. Pero en el caso típico es mucho mejor. La mitad de los nodos de un montículo son hojas, y un elemento aleatorio casi siempre se queda cerca del fondo:

```python
import random

aleatorio = Monticulo()
for x in random.Random(1).sample(range(1_000_000), 10_000):
    aleatorio.meter(x)
print(round(aleatorio.comparaciones / 10_000, 2))  # => 2.28

decreciente = Monticulo()
for x in range(10_000, 0, -1):          # cada uno es el nuevo mínimo
    decreciente.meter(x)
print(round(decreciente.comparaciones / 10_000, 2))  # => 11.36
```

Con datos aleatorios, poco más de 2 comparaciones por inserción de media, y la cifra no crece con *n*: en mis pruebas, con cien mil o con un millón de elementos sale lo mismo, unas 2,3. Con datos decrecientes, cada uno sube hasta arriba, unas log n. Es un buen ejemplo de por qué el capítulo 2 distingue peor caso y caso medio.

## Sacar: bajar

El mínimo está en la casilla 0, pero quitarlo deja un agujero en la raíz. Para no romper la forma, se lleva allí el **último** elemento del array (la última hoja) y luego se **baja**: mientras sea mayor que alguno de sus hijos, se intercambia con el **menor** de los dos. Tiene que ser el menor: si subieras el mayor, quedaría por encima de su hermano, que es más pequeño, y se rompería el orden.

![Tres pasos de sacar el mínimo de un montículo, dibujados como árboles uno debajo de otro. Paso 1: se quita la raíz 2 y su lugar lo ocupa el último elemento, 7, destacado en amarillo; sus hijos son 5 y 3. Paso 2: 7 es mayor que el menor de sus hijos, 3, así que se intercambian; ahora 7 está en el segundo nivel, a la derecha, con hijos 8 y 4. Paso 3: 7 es mayor que el menor de sus hijos, 4, y se intercambian; 7 queda como hoja y el orden se ha restablecido, con 3 en la raíz.](figures/15-sift-down.svg "Sacar el mínimo: el último elemento ocupa la raíz y baja por el hijo menor")

```python
def _bajar(self, i):
    n = len(self.a)
    while True:
        hijo = 2 * i + 1
        if hijo >= n:
            break
        if hijo + 1 < n and self._menor(hijo + 1, hijo):
            hijo += 1                           # el menor de los dos hijos
        if not self._menor(hijo, i):
            break
        self.a[i], self.a[hijo] = self.a[hijo], self.a[i]
        i = hijo

def sacar(self):
    ultimo = self.a.pop()
    if not self.a:
        return ultimo
    minimo, self.a[0] = self.a[0], ultimo
    self._bajar(0)
    return minimo

Monticulo._bajar, Monticulo.sacar = _bajar, sacar

print([m.sacar() for _ in range(10)])  # => [2, 3, 4, 5, 6, 7, 8, 9, 11, 15]
```

Sacar todos los elementos uno detrás de otro los da ordenados: es **heapsort** (capítulo 11), que hace exactamente esto, pero con un montículo de máximos dentro del propio array que ordena, sin memoria extra. Cada `sacar` cuesta hasta 2 comparaciones por nivel (elegir el hijo menor y compararlo con el que baja), unas 2 log n. Y aquí no hay caso medio amable: el que baja viene del fondo del montículo, suele ser grande y casi siempre llega otra vez hasta abajo.

## Construir en O(n)

Si ya tienes los *n* elementos, puedes construir el montículo con *n* inserciones: O(n log n). Hay una forma mejor, de Floyd (1964), que parece que no debería serlo: dejar los datos en el array tal como vienen y **bajar** cada nodo interno, empezando por el último (el de la posición *n* // 2 − 1) y yendo hacia la raíz. Cuando bajas el nodo *i*, sus dos subárboles ya son montículos, porque los has arreglado antes; bajar *i* los une en uno.

```python
def desde_lista(datos):
    h = Monticulo()
    h.a = list(datos)
    for i in range(len(h.a) // 2 - 1, -1, -1):
        h._bajar(i)
    return h

datos = random.Random(2).sample(range(1_000_000), 10_000)
uno_a_uno = Monticulo()
for x in datos:
    uno_a_uno.meter(x)
de_golpe = desde_lista(datos)
print(uno_a_uno.comparaciones, de_golpe.comparaciones)  # => 22882 18789
```

Con datos aleatorios, la diferencia es pequeña, porque, como has visto, meter cuesta poco de media. Pero en el peor caso la construcción de golpe sigue siendo lineal y la otra no:

```python
creciente = list(range(10_000, 0, -1))
uno_a_uno = Monticulo()
for x in creciente:
    uno_a_uno.meter(x)
print(uno_a_uno.comparaciones, desde_lista(creciente).comparaciones)  # => 113631 19982
```

¿Por qué es lineal, si bajar un nodo cuesta O(log n) y bajas *n*/2 nodos? Porque casi ningún nodo está arriba. Un nodo a **altura** *k* (a *k* niveles de las hojas) baja como mucho *k* niveles. Y en un árbol completo, la mitad de los nodos son hojas (altura 0, no bajan nada), una cuarta parte está a altura 1 (bajan como mucho un nivel), una octava parte a altura 2, y así:

![Gráfica de barras para un montículo de 1023 nodos, por altura del nodo sobre las hojas, de 0 a 9. Las barras azules son el número de nodos a cada altura: 512, 256, 128, 64, 32, 16, 8, 4, 2 y 1. Las barras amarillas son el trabajo máximo al bajarlos, nodos por altura: 0, 256, 256, 192, 128, 80, 48, 28, 16 y 9. Hay muchos nodos abajo, que bajan poco, y pocos arriba, que bajan mucho; el trabajo total es 1013 pasos, menos que el número de nodos.](figures/15-heapify-work.svg "Construir de golpe: muchos nodos que bajan poco y pocos que bajan mucho")

El trabajo total es como mucho la suma, sobre todas las alturas *k*, de (número de nodos a altura *k*) × *k*. Hay como mucho *n*/2ᵏ⁺¹ nodos a altura *k*, así que:

trabajo ≤ Σₖ (*n* / 2ᵏ⁺¹) · *k* = (*n*/2) · Σₖ *k* / 2ᵏ

El símbolo Σ (sumatorio) se lee «suma de, para cada *k* desde 0 en adelante». La suma Σ *k*/2ᵏ = 0 + 1/2 + 2/4 + 3/8 + 4/16 + … parece que podría crecer sin límite, pero no: los términos se hacen pequeños muy deprisa porque el denominador se dobla en cada paso y el numerador solo crece de uno en uno. Converge a 2:

```python
from fractions import Fraction

suma = Fraction(0)
for k in range(60):
    suma += Fraction(k, 2 ** k)
print(float(suma), suma < 2)  # => 2.0 True
```

(Cada término es exacto gracias a `Fraction`: la suma se queda a menos de una milmillonésima de 2 sin llegar nunca.) Por tanto, el trabajo es como mucho (*n*/2) · 2 = *n* niveles bajados, y con 2 comparaciones por nivel, como mucho 2*n* comparaciones: Θ(n). La intuición: las inserciones una a una son caras porque cada nodo nuevo puede subir hasta la raíz, y casi todos los nodos están abajo; la construcción de golpe es barata porque cada nodo solo baja hasta las hojas, y casi todos los nodos están ya cerca de ellas.

## `heapq` por dentro

El módulo `heapq` de Python no define ninguna clase: son funciones que tratan una `list` normal como montículo de mínimos. Las tienes en `Lib/heapq.py` y, más rápidas, en C, en `Modules/_heapqmodule.c` (el módulo de Python importa las de C al final con `from _heapq import *` si existen, y en CPython existen). Las básicas son `heappush`, `heappop`, `heapify`, `heapreplace` (saca y mete de una vez) y `heappushpop` (mete y saca). Desde la 3.14 hay también versiones para montículos de máximos (`heappush_max`, `heappop_max`, `heapify_max`…).

Leer su código da tres sorpresas.

**Los nombres están al revés.** En `heapq`, `_siftdown` es la función que mueve un elemento hacia la raíz (lo que en este capítulo es «subir») y `_siftup`, la que lo aleja de ella. La razón es la orientación: piensa en la raíz como el fondo del árbol. Si lees el código con el libro de texto al lado, no te dejes confundir.

**`heappop` no baja como en los libros.** El comentario largo que precede a `_siftup` lo explica: en vez de comparar el elemento que baja con el menor de los hijos en cada nivel, sube el hijo menor **sin mirar al elemento**, hasta llegar a una hoja, y luego coloca el elemento en esa hoja y lo sube lo poco que haga falta. Como el que baja viene del final del array, suele ser grande y casi siempre acabaría en el fondo: así se ahorra la comparación con él en cada nivel, una de cada dos. La versión en C hace lo mismo (su `siftup` también baja hasta una hoja y termina llamando a `siftdown`). Puedes comprobarlo contando comparaciones con una clase que cuente las llamadas a `__lt__`, que es la única comparación que usan los dos (`PyObject_RichCompareBool` con `Py_LT`, en C):

```python
import heapq

class Contado:
    comparaciones = 0
    __slots__ = ("v",)

    def __init__(self, v):
        self.v = v

    def __lt__(self, otro):
        Contado.comparaciones += 1
        return self.v < otro.v

valores = random.Random(3).sample(range(1_000_000), 1000)

nuestro = desde_lista(valores)
nuestro.comparaciones = 0
for _ in range(1000):
    nuestro.sacar()

monton = [Contado(v) for v in valores]
heapq.heapify(monton)
Contado.comparaciones = 0
for _ in range(1000):
    heapq.heappop(monton)
print(nuestro.comparaciones, Contado.comparaciones)  # => 14986 8664
```

Sacar 1000 elementos con el método del libro de texto cuesta unas 15 000 comparaciones; con el de `heapq`, unas 8 700, casi la mitad. Son prácticamente las cifras que da el propio comentario de CPython para listas aleatorias de 1000 elementos: de 14 996 a 8 680. Importa porque las comparaciones en Python pueden ser caras: un `__lt__` escrito en Python, o tuplas `(prioridad, tarea)` que se comparan campo a campo.

**`heapify` es distinto para montículos grandes.** En C, `heapify` usa el algoritmo de Floyd tal cual si la lista tiene 2 500 elementos o menos; por encima, cambia a una variante «amigable con la caché» (`cache_friendly_heapify`) que arregla los subárboles por grupos para no tener que volver a leer los hijos cuando ya han salido de la caché, según el comentario del código. Es el capítulo 3 otra vez: el mismo algoritmo, otro orden de las mismas operaciones, para que la memoria lo agradezca.

## Prioridades de verdad: tuplas, empates y cancelaciones

En la práctica no metes números sueltos, sino tareas con su prioridad. Lo habitual son tuplas, que Python compara campo a campo: `(prioridad, tarea)`. Tiene dos problemas, y la documentación de `heapq` propone la solución a los dos:

- Si dos tareas tienen la misma prioridad, la tupla compara las tareas, que pueden no ser comparables (un `dict` da `TypeError`).
- Las tareas con la misma prioridad no salen en el orden en que entraron: un montículo **no es estable**.

La solución es un contador creciente como segundo campo: desempata siempre (nunca hay dos iguales, así que la tarea no se llega a comparar) y, como crece, las tareas con la misma prioridad salen por orden de llegada.

```python
import itertools

class ColaTareas:
    def __init__(self):
        self.heap, self.contador = [], itertools.count()
        self.vivas = {}                       # tarea -> entrada, para cancelar

    def meter(self, tarea, prioridad):
        if tarea in self.vivas:
            self.cancelar(tarea)              # cambiar la prioridad = cancelar y volver a meter
        entrada = [prioridad, next(self.contador), tarea]
        self.vivas[tarea] = entrada
        heapq.heappush(self.heap, entrada)

    def cancelar(self, tarea):
        self.vivas.pop(tarea)[-1] = None      # se queda en el montículo, marcada como muerta

    def sacar(self):
        while self.heap:
            prioridad, _, tarea = heapq.heappop(self.heap)
            if tarea is not None:
                del self.vivas[tarea]
                return tarea
        raise KeyError("cola vacía")

cola = ColaTareas()
for tarea, prioridad in [("informe", 3), ("correo", 1), ("backup", 3), ("deploy", 2)]:
    cola.meter(tarea, prioridad)
cola.meter("informe", 0)                      # ahora es urgente
cola.cancelar("deploy")
print([cola.sacar() for _ in range(3)])  # => ['informe', 'correo', 'backup']
```

Buscar una tarea dentro del montículo para cambiarle la prioridad costaría O(n). Por eso no se busca: la entrada vieja se marca como muerta y se deja dentro (es una **lápida**, como en las tablas hash del capítulo 7), y `sacar` se salta las muertas. El precio es que el montículo puede llenarse de lápidas. `asyncio` vive exactamente con este problema y lo resuelve así: en cada vuelta del bucle de eventos (`_run_once`, en `Lib/asyncio/base_events.py`), si hay más de 100 temporizadores programados y más de la mitad están cancelados, reconstruye el montículo solo con los vivos usando `heapify`, en O(n); si no, se limita a quitar los cancelados que estén en la cima.

Hay estructuras con una operación de **reducir la clave** en O(1) amortizado (los montículos de Fibonacci, o los *pairing heaps*), que en teoría mejoran algoritmos como Dijkstra (capítulo 20). En la práctica, por constantes y por memoria, el montículo binario con entradas obsoletas suele ganar, y es lo que usarás allí.

## Los k mayores

«Los diez endpoints más lentos del último día», «los cien clientes que más facturan»: son las consultas *top-k*. Ordenar todo cuesta O(n log n) y necesita todos los datos en memoria. Con un montículo hay algo mejor: un montículo de **mínimos** con los *k* mejores vistos hasta ahora. Su cima es el peor de los buenos, el listón. Cada elemento nuevo se compara con la cima: si no la supera, se descarta con una sola comparación; si la supera, la sustituye (`heapreplace`, O(log k)).

```python
def k_mayores(iterable, k):
    it = iter(iterable)
    mejores = [x for _, x in zip(range(k), it)]
    heapq.heapify(mejores)
    for x in it:
        if x > mejores[0]:                     # supera el listón
            heapq.heapreplace(mejores, x)
    return sorted(mejores, reverse=True)

latencias = random.Random(4).choices(range(1, 2000), k=1_000_000)
print(k_mayores(latencias, 5) == sorted(latencias, reverse=True)[:5])  # => True
```

Cuesta O(n log k) en el peor caso y O(k) de memoria, y los datos pueden venir de un generador que lee un fichero de logs de varios GB sin cargarlo. Con datos en orden aleatorio, además, casi ningún elemento supera el listón a partir de cierto punto: el elemento *i* entra en los *k* mejores con probabilidad *k*/*i*, y sumando para todo *i* sale que solo hay unos *k* ln(*n*/*k*) reemplazos. Con un millón de valores y *k* = 5, unos 60 de media:

```python
class Cuenta:
    def __init__(self):
        self.reemplazos = 0

def k_mayores_contando(iterable, k, cuenta):
    it = iter(iterable)
    mejores = [x for _, x in zip(range(k), it)]
    heapq.heapify(mejores)
    for x in it:
        if x > mejores[0]:
            heapq.heapreplace(mejores, x)
            cuenta.reemplazos += 1
    return mejores

distintas = random.Random(5).sample(range(10_000_000), 1_000_000)
cuenta = Cuenta()
k_mayores_contando(distintas, 5, cuenta)
print(cuenta.reemplazos)  # => 47
```

47 reemplazos para un millón de elementos (la fórmula da el valor medio, 5 · ln(200 000) ≈ 61; una ejecución concreta se aleja algo de él). Casi todo el trabajo es una comparación por elemento.

`heapq.nlargest(k, iterable)` y `heapq.nsmallest` hacen exactamente esto, con dos atajos que se leen en su código: si *k* es 1, llaman a `max` o `min`; si *k* es mayor o igual que el tamaño de la entrada (y la entrada tiene `len`), llaman a `sorted`. Además, guardan cada elemento junto a un contador, como la `ColaTareas`, para que los empates salgan en el orden en que llegaron y el resultado sea igual que el de `sorted(...)[:k]`. La regla práctica de la documentación: para *k* pequeño, `nlargest`; para *k* parecido a *n*, `sorted`; para *k* = 1, `max`.

## Fusionar k listas ordenadas

Tienes *k* ficheros de log, cada uno ordenado por marca de tiempo, y quieres un único listado ordenado. O *k* trozos de un fichero enorme ya ordenados por separado, que es el último paso de una ordenación externa (la que hace una base de datos cuando lo que tiene que ordenar no cabe en memoria). Concatenar y ordenar cuesta O(N log N) para *N* elementos en total y los necesita todos en memoria. Con un montículo de *k* entradas, una por lista, cuesta O(N log k) y solo necesita *k* elementos a la vez: el montículo guarda el siguiente de cada lista, y cada vez que sale el menor, se mete el siguiente de su misma lista.

![Tres listas ordenadas a la izquierda: la lista 0 con 1, 4, 9; la lista 1 con 2, 3, 10; la lista 2 con 5, 6, 7. En el centro, un montículo de tres entradas con la cabeza de cada lista, cada una con su número de lista: (1, lista 0) en la raíz y (2, lista 1) y (5, lista 2) como hijos. A la derecha, la salida, que empieza por 1; una flecha va de la cabeza del montículo a la salida y otra, de la lista 0 al montículo. Un rótulo explica que al sacar el 1 de la lista 0 entra en el montículo su siguiente elemento, el 4.](figures/15-k-way-merge.svg "Fusionar k listas: el montículo guarda la cabeza de cada una")

```python
def fusionar(*listas):
    its = [iter(l) for l in listas]
    heap = []
    for i, it in enumerate(its):
        for x in it:                      # el primero de cada lista, si tiene
            heap.append((x, i))
            break
    heapq.heapify(heap)
    while heap:
        x, i = heap[0]
        yield x
        siguiente = next(its[i], None)
        if siguiente is None:
            heapq.heappop(heap)           # la lista i se ha acabado
        else:
            heapq.heapreplace(heap, (siguiente, i))

print(list(fusionar([1, 4, 9], [2, 3, 10], [5, 6, 7])))  # => [1, 2, 3, 4, 5, 6, 7, 9, 10]
```

El índice de la lista en la tupla desempata los valores iguales (y hace la fusión estable: con valores iguales, sale antes el de la lista anterior). `heapq.merge(*iterables, key=None, reverse=False)` es la versión de la biblioteca, perezosa como esta, y con el mismo uso de `heapreplace`. Lo verás otra vez en el capítulo 16, en la compactación de los árboles LSM, que es exactamente fusionar *k* ficheros ordenados.

```python
log_a = [("10:00:01", "api", "GET /pedidos"), ("10:00:05", "api", "POST /pagos")]
log_b = [("10:00:02", "worker", "cobro 17"), ("10:00:04", "worker", "cobro 18")]
for linea in heapq.merge(log_a, log_b):
    print(*linea)
```

```text
10:00:01 api GET /pedidos
10:00:02 worker cobro 17
10:00:04 worker cobro 18
10:00:05 api POST /pagos
```

## Planificar en el tiempo

Un montículo ordenado por **cuándo** toca hacer algo es un planificador. Es el `__about__` de `Lib/heapq.py`, escrito por François Pinard: los montículos son ideales para simulaciones y secuenciadores, porque los sucesos nuevos casi siempre se programan para el futuro y entran sin problemas mientras se van sacando los presentes. Es lo que hace el bucle de eventos de `asyncio` con `loop.call_later` y `loop.call_at`: cada temporizador es un `TimerHandle` que se compara por su `_when`, va a un montículo (`self._scheduled`) con `heapq.heappush`, y en cada vuelta el bucle mira la cima para saber cuánto puede dormir esperando E/S (el `timeout` del `select`, como en el capítulo 20 de *Sistemas operativos*) y saca con `heappop` todos los que ya han vencido.

Un planificador de juguete con un reloj simulado, para ver la mecánica sin esperar de verdad:

```python
class Bucle:
    def __init__(self):
        self.ahora, self.programados, self.n = 0.0, [], itertools.count()

    def llamar_en(self, retraso, funcion, *args):
        heapq.heappush(self.programados, (self.ahora + retraso, next(self.n), funcion, args))

    def ejecutar(self):
        while self.programados:
            cuando, _, funcion, args = heapq.heappop(self.programados)
            self.ahora = cuando                 # salta el reloj hasta el siguiente suceso
            funcion(*args)

bucle, traza = Bucle(), []

def latido(n):
    traza.append(f"{bucle.ahora:.1f} latido {n}")
    if n < 3:
        bucle.llamar_en(1.0, latido, n + 1)   # se reprograma: entra en el futuro

bucle.llamar_en(0.5, latido, 1)
bucle.llamar_en(1.2, lambda: traza.append(f"{bucle.ahora:.1f} timeout de la petición"))
bucle.ejecutar()
print(traza)  # => ['0.5 latido 1', '1.2 timeout de la petición', '1.5 latido 2', '2.5 latido 3']
```

Saltar el reloj de suceso en suceso, en lugar de avanzarlo de milisegundo en milisegundo, es la **simulación de eventos discretos**: así se simulan redes, colas de un servicio o un planificador de procesos sin esperar el tiempo real. `queue.PriorityQueue` es el mismo montículo con un cerrojo, para repartir trabajo entre hilos; y fuera del proceso se aplica la misma idea con otras estructuras: los trabajos programados para más tarde en colas como RQ o Sidekiq se guardan en un conjunto ordenado de Redis (`ZSET`, que por dentro usa una *skip list*, capítulo 27), con la hora como puntuación.

## Resumen

- Una **cola de prioridad** mete elementos y saca el mínimo. El **montículo binario** la implementa con un árbol completo guardado en un array, donde cada padre es menor o igual que sus hijos: el mínimo está en la casilla 0, y no hay punteros.
- **Meter** añade al final y **sube** (O(log n) en el peor caso, poco más de 2 comparaciones de media con datos aleatorios). **Sacar** lleva el último a la raíz y lo **baja** por el hijo menor (unas 2 log n comparaciones).
- **Construir de golpe** (Floyd) baja los nodos internos de abajo arriba y cuesta Θ(n), porque la mitad de los nodos son hojas y Σ *k*/2ᵏ = 2; *n* inserciones cuestan O(n log n) en el peor caso.
- `heapq` trata una `list` como montículo de mínimos. Sus nombres internos están al revés (`_siftdown` sube), `heappop` baja hasta una hoja sin comparar y luego sube (casi la mitad de comparaciones) y, en C, `heapify` cambia a una versión amigable con la caché por encima de 2 500 elementos. Desde la 3.14 trae funciones para montículos de máximos.
- Con tuplas `(prioridad, contador, tarea)` se evitan los empates que comparan tareas y se consigue orden de llegada; para cambiar prioridades o cancelar se dejan **entradas obsoletas**, como hace `asyncio`, que reconstruye su montículo cuando más de la mitad de más de 100 temporizadores están cancelados.
- **Top-k** con un montículo de *k* elementos cuesta O(n log k) y O(k) de memoria (`nlargest`); **fusionar k listas** cuesta O(N log k) (`heapq.merge`); y un montículo ordenado por tiempo es un **planificador** o una simulación de eventos discretos.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Dónde puede estar el máximo de un montículo de mínimos de n elementos? ¿Cuánto cuesta encontrarlo?</summary>

El máximo no puede tener hijos: si los tuviera, serían mayores o iguales que él. Así que está en una **hoja**, y en un árbol completo las hojas son las posiciones de *n* // 2 a *n* − 1, la segunda mitad del array. Pero dentro de las hojas no hay ningún orden, así que hay que mirarlas todas: unas *n*/2 comparaciones, Θ(n).

```python
hojas_m = [2, 5, 3, 9, 6, 8, 4, 15, 11, 7][10 // 2:]
print(max(hojas_m), hojas_m)  # => 15 [8, 4, 15, 11, 7]
```

Es la otra cara del orden parcial: el montículo hace barato el mínimo precisamente porque no se molesta en ordenar el resto. Si necesitas a la vez el mínimo y el máximo baratos, puedes mantener dos montículos (uno de mínimos y otro de máximos, con lápidas para los que se sacan por el otro lado) o usar un árbol equilibrado.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>mediana_movil(flujo)</code>, que tras cada número de un flujo dé la mediana de todos los vistos hasta entonces, en O(log n) por número. Pista: dos montículos.</summary>

Se reparten los números en dos mitades: la de los **menores**, en un montículo de máximos (para tener a mano el mayor de los pequeños), y la de los **mayores**, en uno de mínimos. Se mantiene que todos los de la primera sean ≤ que todos los de la segunda, y que la primera tenga los mismos elementos que la segunda o uno más. La mediana es entonces la cima de los menores (si hay un número impar) o la media de las dos cimas.

```python
def mediana_movil(flujo):
    menores, mayores = [], []      # menores: de máximos; mayores: de mínimos
    for x in flujo:
        if not menores or x <= menores[0]:
            heapq.heappush_max(menores, x)
        else:
            heapq.heappush(mayores, x)
        if len(menores) > len(mayores) + 1:          # reequilibra los tamaños
            heapq.heappush(mayores, heapq.heappop_max(menores))
        elif len(mayores) > len(menores):
            heapq.heappush_max(menores, heapq.heappop(mayores))
        if len(menores) > len(mayores):
            yield menores[0]
        else:
            yield (menores[0] + mayores[0]) / 2

print(list(mediana_movil([5, 15, 1, 3, 8, 7])))  # => [5, 10.0, 5, 4.0, 5, 6.0]
```

Cada número hace como mucho tres operaciones de montículo, O(log n). Las funciones `_max` existen desde la 3.14; antes, el truco era guardar los números con el signo cambiado en un montículo de mínimos. Es útil para monitorizar latencias, aunque en producción suele bastar con una aproximación (un histograma o un *sketch*, capítulo 27) que no guarde todos los valores.
</details>

<details class="ej" markdown="1">
<summary>3. Un servicio tiene una cola de trabajos con prioridades, y los trabajos de prioridad baja no se ejecutan nunca en horas punta. ¿Qué pasa y cómo lo arreglarías sin abandonar el montículo?</summary>

Es **inanición** (*starvation*): si siempre hay trabajos de prioridad alta esperando, la cima del montículo nunca es uno de prioridad baja. El montículo hace exactamente lo que se le pide; el problema es la política.

Dos arreglos habituales:

- **Envejecimiento** (*aging*): la prioridad efectiva mejora con el tiempo de espera. Con un montículo no puedes cambiar las prioridades de todo lo que espera cada segundo, pero no hace falta: guarda como clave un **plazo** en lugar de una prioridad, por ejemplo `llegada + espera_máxima[prioridad]` (5 segundos para los urgentes, 10 minutos para los de lote). El montículo saca el que vence antes; un trabajo de lote que lleva 10 minutos esperando acaba teniendo un plazo anterior al de los urgentes que acaban de llegar. Es la idea de los planificadores por plazos, como el EEVDF de Linux (capítulo 6 de *Sistemas operativos*).
- **Colas separadas con reparto**: un montículo (o una simple cola) por nivel de prioridad, y un reparto por cuotas (de cada 10 trabajos, 7 de alta, 2 de media, 1 de baja). Es lo que hacen muchas colas de mensajes, y garantiza un mínimo a cada nivel.

```python
espera_max = {"urgente": 5, "lote": 600}

def plazo(llegada, tipo):
    return llegada + espera_max[tipo]

trabajos = [(plazo(0, "lote"), "informe mensual"), (plazo(590, "urgente"), "pago 1"),
            (plazo(594, "urgente"), "pago 2")]
heapq.heapify(trabajos)
print([heapq.heappop(trabajos)[1] for _ in range(3)])  # => ['pago 1', 'pago 2', 'informe mensual']
print(plazo(0, "lote") < plazo(596, "urgente"))  # => True
```

Los pagos que llegan en los segundos 590 y 594 pasan delante del informe (vencen en 595 y 599), pero cualquier urgente que llegue después del segundo 595 ya va detrás del informe, que vence en el 600. El montículo es el mismo; lo que cambia es qué significa «menor».
</details>
