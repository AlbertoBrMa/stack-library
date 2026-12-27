# Ordenar y sus límites

Ordenar es la operación que más veces resuelve otros problemas sin que se note. Quitar duplicados, agrupar por cliente, encontrar el par más cercano, unir dos tablas (el *merge join* del capítulo 12 de *Bases de datos relacionales por dentro*), preparar una lista para la búsqueda binaria del capítulo 9: todo empieza por ordenar. Por eso merece la pena entender bien qué cuesta.

En este capítulo empiezas por los dos algoritmos más sencillos, selección e inserción, contando sus comparaciones con exactitud. Con ellos aparecen dos ideas que vas a usar en todo lo demás: las **inversiones**, que miden lo desordenada que está una lista, y la **estabilidad**, que decide si dos elementos iguales conservan su orden. Y terminas con uno de los resultados más bonitos de la informática: ningún algoritmo que ordene comparando elementos puede hacer, en el peor caso, menos de unas n log₂ n comparaciones. No es que no se haya encontrado; es que no existe. Saber por qué te dirá también cuándo se puede saltar ese límite.

## Qué significa ordenar

La especificación (capítulo 1) tiene dos partes: la salida tiene los **mismos elementos** que la entrada, con las mismas repeticiones, y están **en orden**, cada uno menor o igual que el siguiente. Las dos importan: una función que devuelve `[]` o `[1, 2, 3]` siempre cumple la segunda.

Todos los algoritmos de este capítulo y del siguiente comparten una restricción: lo único que saben hacer con dos elementos es **compararlos**. No miran sus bits ni los usan como índice; solo preguntan «¿es a menor que b?». Se llaman **ordenaciones por comparación**, y es lo que hace `sorted` de Python: según `Objects/listsort.txt`, el algoritmo de CPython solo usa `__lt__`. Puedes comprobarlo con una clase que no define nada más:

```python
class Version:
    def __init__(self, texto):
        self.texto = texto
        self.partes = tuple(int(p) for p in texto.split("."))

    def __lt__(self, otra):              # la única comparación que se define
        return self.partes < otra.partes

    def __repr__(self):
        return self.texto

print(sorted([Version("1.10.0"), Version("1.2.3"), Version("1.9")]))  # => [1.2.3, 1.9, 1.10.0]
```

Ordenar las cadenas `"1.10.0"`, `"1.2.3"` y `"1.9"` directamente daría otro orden, porque `"1"` es menor que `"2"` y `"9"`, carácter a carácter. Que basten las comparaciones es lo que hace general a un algoritmo de este tipo: vale para números, fechas, versiones o cualquier cosa con un orden. El precio es el límite que verás al final del capítulo.

## Selección: buscar el menor, una y otra vez

La ordenación por **selección** es la que harías a mano: buscas el menor de todos y lo pones el primero; luego el menor de los que quedan, en la segunda posición, y así hasta el final.

```python
def seleccion(a):
    a, comparaciones = list(a), 0
    n = len(a)
    for i in range(n - 1):
        menor = i
        for j in range(i + 1, n):
            comparaciones += 1
            if a[j] < a[menor]:
                menor = j
        a[i], a[menor] = a[menor], a[i]     # un intercambio por vuelta
    return a, comparaciones

print(seleccion([5, 2, 4, 6, 1, 3]))        # => ([1, 2, 3, 4, 5, 6], 15)
print(seleccion([1, 2, 3, 4, 5, 6])[1])     # => 15
print(seleccion(range(1000))[1])            # => 499500
```

Las comparaciones no dependen de los datos: ya ordenada o no, la selección hace las mismas. La primera vuelta compara con n − 1 elementos, la segunda con n − 2, y así hasta 1. Esa suma sale en todas partes, así que merece la pena calcularla bien. Escríbela dos veces, una al derecho y otra al revés, y súmalas por columnas:

```text
  S = 1       + 2       + ... + (n − 1)
  S = (n − 1) + (n − 2) + ... + 1
 2S = n       + n       + ... + n          (n − 1 columnas, cada una suma n)
  S = n(n − 1) / 2
```

Con n = 6 salen 15 y con n = 1000, 499 500, como en los ejemplos. Es Θ(n²) (capítulo 2): el doble de datos, cuatro veces más trabajo. A cambio, la selección hace solo n − 1 intercambios, lo que la hacía interesante cuando mover un dato era mucho más caro que compararlo. En Python nunca lo es: mover un elemento de una lista es copiar un puntero.

## Inserción: meter cada elemento en su sitio

La ordenación por **inserción** es la de quien ordena las cartas de una mano: mantiene un prefijo ordenado y, en cada vuelta, toma el siguiente elemento y lo desplaza hacia la izquierda hasta su sitio. El invariante (capítulo 4) es que, al empezar la vuelta `i`, `a[0:i]` está ordenado.

```python
def insercion(a):
    a, comparaciones, movimientos = list(a), 0, 0
    for i in range(1, len(a)):
        x, j = a[i], i
        while j > 0:
            comparaciones += 1
            if not x < a[j - 1]:
                break                    # a[j-1] <= x: x ya está en su sitio
            a[j] = a[j - 1]              # desplaza el mayor una casilla a la derecha
            movimientos += 1
            j -= 1
        a[j] = x
    return a, comparaciones, movimientos

print(insercion([5, 2, 4, 6, 1, 3]))         # => ([1, 2, 3, 4, 5, 6], 12, 9)
print(insercion([1, 2, 3, 4, 5, 6])[1:])     # => (5, 0)
print(insercion([6, 5, 4, 3, 2, 1])[1:])     # => (15, 15)
```

![Traza de la ordenación por inserción de la lista 5, 2, 4, 6, 1, 3, con índices de 0 a 5, en seis filas. Inicio: solo la casilla 0 (el 5) forma el prefijo ordenado, en azul. i = 1: queda 2, 5, 4, 6, 1, 3; el 2, en amarillo en la casilla 0, ha subido 1 puesto. i = 2: queda 2, 4, 5, 6, 1, 3; el 4 sube 1 puesto a la casilla 1. i = 3: el 6 se queda en la casilla 3, sube 0 puestos. i = 4: queda 1, 2, 4, 5, 6, 3; el 1 sube 4 puestos hasta la casilla 0. i = 5: queda 1, 2, 3, 4, 5, 6; el 3 sube 3 puestos hasta la casilla 2. En cada fila, el prefijo ordenado está en azul y crece una casilla.](figures/10-insertion-steps.svg "La inserción mantiene un prefijo ordenado y le añade un elemento por vuelta")

A diferencia de la selección, la inserción es **adaptativa**: su coste depende de cómo vengan los datos. Ya ordenada, cada elemento se compara una vez con su vecino y se queda: n − 1 comparaciones, O(n). Al revés, cada uno recorre todo el prefijo: n(n − 1)/2, como la selección. Para saber qué pasa entre esos extremos hace falta medir el desorden.

## Inversiones: cuánto desorden hay

Una **inversión** es un par de posiciones `i < j` cuyos elementos están al revés: `a[i] > a[j]`. Una lista ordenada no tiene ninguna; una lista al revés las tiene todas, n(n − 1)/2, una por cada par.

```python
def inversiones(a):
    return sum(1 for i in range(len(a)) for j in range(i + 1, len(a)) if a[i] > a[j])

print(inversiones([5, 2, 4, 6, 1, 3]))   # => 9
print(inversiones([6, 5, 4, 3, 2, 1]))   # => 15
```

Las 9 inversiones de `[5, 2, 4, 6, 1, 3]` son los 9 movimientos que hizo la inserción. No es casualidad: cada movimiento intercambia dos elementos vecinos que estaban al revés, lo que deshace **exactamente una** inversión y no crea ninguna. Así que la inserción hace tantos movimientos como inversiones hay, y sus comparaciones son los movimientos más, como mucho, una comparación «de parada» por vuelta. Compruébalo con listas al azar:

```python
import random

azar = random.Random(10)
bien = True
for _ in range(200):
    a = [azar.randrange(50) for _ in range(azar.randrange(1, 40))]
    _, comp, mov = insercion(a)
    inv = inversiones(a)
    bien = bien and mov == inv and inv <= comp <= inv + len(a) - 1
print(bien)   # => True
```

El coste de la inserción es Θ(n + I), con I el número de inversiones. Una lista casi ordenada, con pocas inversiones, se ordena casi en tiempo lineal. Es justo lo que pasa cuando añades unos pocos elementos al final de una lista ordenada, y es la razón por la que la inserción aparece dentro de los algoritmos rápidos del capítulo 11.

### Cuántas inversiones tiene una lista al azar

¿Y una lista sin ninguna estructura? Para responder hace falta la **esperanza** (o valor esperado): el promedio de una cantidad sobre todos los casos posibles, pesando cada caso por su probabilidad. Si todas las ordenaciones de la lista son igual de probables, la esperanza de las inversiones es su media sobre todas las permutaciones.

El truco para calcularla sin enumerar nada es la **linealidad de la esperanza**: la esperanza de una suma es la suma de las esperanzas, aunque los sumandos dependan entre sí. El número de inversiones es una suma con un sumando por cada par de posiciones: vale 1 si ese par está invertido y 0 si no. En una permutación al azar, cada par está invertido con probabilidad 1/2 (por cada orden con el par invertido hay otro igual de probable, con esos dos elementos intercambiados, en el que no lo está). Hay n(n − 1)/2 pares, así que la esperanza es n(n − 1)/4: **la mitad del máximo**. Con 4 elementos, 3; compruébalo enumerando las 24 permutaciones:

```python
from itertools import permutations
from statistics import mean

print(mean(inversiones(p) for p in permutations(range(4))))   # => 3
print(mean(inversiones(p) for p in permutations(range(6))))   # => 7.5
print(6 * 5 / 4)                                              # => 7.5
```

Conclusión: con datos al azar, la inserción hace del orden de n²/4 movimientos. Sigue siendo Θ(n²) en el caso medio, y lo mismo vale para cualquier algoritmo que solo intercambie vecinos, como la burbuja: si cada paso deshace una sola inversión, hacen falta al menos n(n − 1)/4 pasos de media. Para bajar de n² hay que mover elementos **lejos** en cada paso, y deshacer muchas inversiones a la vez. Es lo que hacen mergesort y quicksort.

## Estabilidad: qué pasa con los empates

Cuando ordenas registros por un campo, muchos comparten valor: pedidos con la misma prioridad, usuarios del mismo país. Un algoritmo es **estable** si los elementos que comparan igual salen en el mismo orden relativo en que entraron. La inserción lo es: solo adelanta a `x` mientras el de la izquierda es **estrictamente** mayor (`x < a[j - 1]`), así que nunca salta por encima de un igual. La selección no lo es, por culpa del intercambio a distancia:

```python
def seleccion_por(a, clave):
    a = list(a)
    for i in range(len(a) - 1):
        menor = min(range(i, len(a)), key=lambda j: clave(a[j]))
        a[i], a[menor] = a[menor], a[i]
    return a

tareas = [("backup", 2), ("informe", 2), ("alerta", 1)]
prioridad = lambda t: t[1]
print(seleccion_por(tareas, prioridad))   # => [('alerta', 1), ('informe', 2), ('backup', 2)]
print(sorted(tareas, key=prioridad))      # => [('alerta', 1), ('backup', 2), ('informe', 2)]
```

Al llevar `alerta` a la primera posición, la selección manda `backup` al final, por detrás de `informe`, aunque tenían la misma prioridad y `backup` iba antes. `sorted` es estable; es una **garantía del lenguaje**, documentada, no un detalle de CPython. Y se mantiene con `reverse=True`: el código de `list.sort` en `Objects/listobject.c` invierte la lista antes de ordenar y otra vez al terminar, precisamente para que los iguales no cambien de orden.

La estabilidad importa por dos motivos prácticos:

- **Ordenar por varios criterios en pasadas.** Si ordenas por fecha y luego, de forma estable, por cliente, cada cliente queda con sus pedidos por fecha. El capítulo 8 de *Python por dentro* lo cuenta con un ejemplo; aquí lo importante es que funciona solo si cada pasada es estable. Una clave compuesta, `key=lambda p: (p.cliente, p.fecha)`, lo hace en una sola pasada y suele ser más clara.
- **Interfaces que reordenan.** En una tabla de un frontend en React, el usuario pulsa «ordenar por estado» y espera que, dentro de cada estado, las filas sigan como estaban. `Array.prototype.sort` de JavaScript es estable desde ECMAScript 2019; antes, cada navegador hacía lo que quería y ese comportamiento variaba.

Si un algoritmo no es estable, se puede hacer estable añadiendo la posición original como desempate (`key=lambda par: (clave(par[1]), par[0])` sobre `enumerate(a)`), a costa de memoria y de una comparación más larga.

## La cota inferior: por qué no se puede bajar de n log n

La inserción y la selección hacen del orden de n² comparaciones en el peor caso. Los algoritmos del capítulo 11 hacen del orden de n log₂ n. ¿Se puede bajar más? La respuesta es que no, y la demostración cabe en un dibujo.

### El árbol de decisión

Fija un algoritmo de ordenación por comparación y un tamaño n. Sus decisiones forman un árbol: la raíz es la primera comparación que hace; según salga «sí» o «no», el algoritmo sigue por una rama y hace otra comparación, y así hasta que ya sabe el orden y termina. Cada hoja es un resultado: una de las formas de reordenar la entrada. Este es el árbol de la inserción con tres elementos `a`, `b`, `c`:

![Árbol de decisión de la ordenación por inserción con tres elementos a, b y c. La raíz pregunta b<a. Por el «no» se llega a la pregunta c<b: su «no» es la hoja abc y su «sí» lleva a la pregunta c<a, con hojas acb (no) y cab (sí). Por el «sí» de la raíz se llega a la pregunta c<a: su «no» es la hoja bac y su «sí» lleva a la pregunta c<b, con hojas bca (no) y cba (sí). Hay seis hojas, una por cada orden posible; dos están a profundidad 2 y cuatro a profundidad 3.](figures/10-decision-tree.svg "Cada camino de la raíz a una hoja es una ejecución; la altura del árbol es el peor caso")

El argumento tiene tres pasos:

1. **El árbol necesita al menos n! hojas.** Las n! («n factorial»: n · (n − 1) · … · 2 · 1) formas de ordenar n elementos distintos exigen salidas distintas, y cada hoja da una sola salida. Con 3 elementos, 3! = 6 hojas, como en la figura.
2. **Un árbol binario de altura h tiene como mucho 2^h hojas.** Cada nivel puede, como mucho, duplicar el número de nodos del anterior: 1, 2, 4, …, 2^h.
3. Entonces 2^h ≥ n!, es decir, **h ≥ log₂(n!)**. Y la altura del árbol es el número de comparaciones del peor caso: el camino más largo de la raíz a una hoja.

Con n = 3, log₂ 6 ≈ 2,58: ningún algoritmo puede ordenar tres elementos con dos comparaciones en todos los casos. La inserción usa tres en su peor caso, el mínimo posible.

El argumento no supone nada sobre el algoritmo, salvo que solo compara: vale para todos los que existen y para los que se inventen. La misma idea da la cota del **caso medio**: la profundidad media de las hojas de un árbol binario con n! hojas también es al menos log₂(n!), así que ni siquiera de media se puede bajar de ahí.

### Cuánto vale log₂(n!)

El logaritmo de un producto es la suma de los logaritmos (capítulo 2), así que log₂(n!) = log₂ 1 + log₂ 2 + … + log₂ n. Ninguno de los n sumandos pasa de log₂ n, así que la suma es como mucho n log₂ n; y la mitad de ellos, los de n/2 a n, valen al menos log₂(n/2), así que es al menos (n/2) log₂(n/2). Las dos cotas son del orden de n log n: log₂(n!) es Θ(n log n). La aproximación de Stirling afina más: log₂(n!) ≈ n log₂ n − 1,44 n.

```python
import math

def log2_factorial(n):
    return sum(math.log2(k) for k in range(1, n + 1))

for n in (3, 10, 1000, 1_000_000):
    cota = math.ceil(log2_factorial(n))
    print(n, cota, round(n * math.log2(n) - n * math.log2(math.e)))
```

```text
3 3 0
10 22 19
1000 8530 8523
1000000 18488885 18488874
```

Con mil elementos, cualquier ordenación por comparación necesita al menos 8 530 comparaciones en algún caso. La selección hace 499 500: casi sesenta veces más.

![Gráfica en escala logarítmica en los dos ejes: en horizontal, n de 2 a 10⁵ elementos; en vertical, comparaciones de 1 a 10¹⁰. La curva amarilla de la selección, n(n − 1)/2, sube con la pendiente más fuerte y llega a unos 5·10⁹ en n = 10⁵. La curva discontinua n log₂ n y la curva azul de la cota inferior log₂(n!) van casi juntas, la cota algo por debajo, hasta unos 1,5·10⁶ en n = 10⁵. La curva negra n − 1, el mínimo de un algoritmo adaptativo con datos ya ordenados, es la más baja y llega a 10⁵.](figures/10-cost-curves.svg "Entre n − 1 y n(n − 1)/2: la cota log₂(n!) es casi n log₂ n")

### Comprobarlo con `sorted`

Puedes contar las comparaciones que hace `sorted` envolviendo cada valor en una clase que cuente sus `__lt__`:

```python
class Contado:
    comparaciones = 0
    __slots__ = ("v",)

    def __init__(self, v):
        self.v = v

    def __lt__(self, otro):
        Contado.comparaciones += 1
        return self.v < otro.v

def comparaciones_de_sorted(valores):
    Contado.comparaciones = 0
    sorted(map(Contado, valores))
    return Contado.comparaciones

mil = list(range(1000))
random.Random(1).shuffle(mil)
cota = math.ceil(log2_factorial(1000))
c = comparaciones_de_sorted(mil)
print(cota, cota <= c <= 1.02 * cota)          # => 8530 True
print(comparaciones_de_sorted(sorted(mil)))     # => 999
print(comparaciones_de_sorted(sorted(mil, reverse=True)))   # => 999
```

Con datos al azar, `sorted` se queda a menos de un 2 % de la cota teórica: en mis pruebas, 8 674 comparaciones con CPython 3.14 y 8 646 con la 3.15 (la diferencia viene de un cambio interno de la 3.15 que verás en el capítulo 11; por eso el ejemplo comprueba un margen y no la cifra). Y con datos ya ordenados, o al revés, hace **999**: menos que la cota. No es una contradicción. La cota dice que **algún** caso necesita 8 530; no que los necesiten todos. Un algoritmo adaptativo es rápido en los casos fáciles, que en la vida real son muy frecuentes.

## Qué no dice la cota

La cota n log n es un resultado sobre un **modelo**: algoritmos que solo obtienen información comparando. Conviene saber qué queda fuera:

- **No habla del tiempo, sino de comparaciones.** Dos algoritmos con las mismas comparaciones pueden tardar muy distinto por la caché o la predicción de saltos (capítulo 3). En CPython, en cambio, cada comparación es cara (resolver el tipo de los operandos, buscar su `__lt__`), así que contar comparaciones predice bastante bien el tiempo.
- **No impide ser rápido con datos fáciles.** Lo acabas de ver con `sorted`: un algoritmo adaptativo puede hacer n − 1 comparaciones en una lista ya ordenada. El capítulo 11 explica cómo lo consigue CPython.
- **No vale si miras dentro de las claves.** Si los elementos son enteros pequeños, puedes usarlos como índice de un array y no comparar nunca. *Counting sort* y *radix sort* ordenan en tiempo lineal sin violar ningún teorema (capítulo 12): simplemente no están en el modelo.
- **Es una cota, no siempre se alcanza.** Para 5 elementos, log₂ 120 ≈ 6,9 y existe un método con 7 comparaciones; para 12 elementos, la cota da 29 y se ha demostrado, con búsqueda por ordenador, que hacen falta 30.

El mismo razonamiento del árbol de decisión da otras cotas útiles. Buscar en una lista ordenada de n elementos tiene n + 1 resultados posibles (cada hueco donde podría ir el valor), así que necesita al menos log₂(n + 1) comparaciones: la búsqueda binaria del capítulo 9 es óptima.

## Resumen

- Ordenar por comparación es usar solo `a < b`; es lo que hace `sorted`, que solo llama a `__lt__`. Es general, y por eso tiene un límite.
- La selección hace siempre n(n − 1)/2 comparaciones y n − 1 intercambios. La inserción es adaptativa: n − 1 comparaciones con datos ordenados y n(n − 1)/2 al revés.
- Una inversión es un par fuera de orden. La inserción hace exactamente un movimiento por inversión, así que cuesta Θ(n + I). Una permutación al azar tiene de media n(n − 1)/4 inversiones (linealidad de la esperanza): cualquier algoritmo que solo intercambie vecinos es Θ(n²) de media.
- Estable significa que los empates conservan su orden. La inserción lo es; la selección, no. `sorted` lo garantiza, también con `reverse=True`, y eso permite ordenar en varias pasadas.
- El árbol de decisión de un algoritmo de comparación tiene al menos n! hojas, así que su altura, el peor caso, es al menos log₂(n!) ≈ n log₂ n − 1,44 n. También de media.
- La cota habla de comparaciones en el peor caso: no impide ser casi lineal con datos casi ordenados (Timsort) ni ordenar en tiempo lineal mirando dentro de las claves (capítulo 12).

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Cuál es el número mínimo de comparaciones con el que se puede encontrar el menor de n elementos? ¿Sirve el árbol de decisión para demostrarlo?</summary>

Basta con n − 1: recorres la lista guardando el menor visto, como hace cada vuelta de la selección. Que no se puede hacer con menos se demuestra con otro argumento, no con el árbol de decisión. El árbol da una cota floja: hay n resultados posibles (cualquiera de los n puede ser el menor), así que solo exige log₂ n comparaciones.

El argumento bueno es de «torneo»: cada elemento que no es el mínimo tiene que haber **perdido** al menos una comparación, porque si no la hubiera perdido nunca, nada descartaría que fuera el menor. Cada comparación tiene un solo perdedor, así que para descartar n − 1 elementos hacen falta n − 1 comparaciones. La lección es que el árbol de decisión da cotas válidas, pero no siempre ajustadas: cuenta resultados posibles, y aquí hay pocos resultados aunque el problema necesite muchas preguntas.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe la ordenación por burbuja (recorrer la lista intercambiando cada par de vecinos desordenados, hasta una pasada sin intercambios) contando intercambios, y comprueba que hace exactamente tantos como inversiones tiene la lista.</summary>

```python
def burbuja(a):
    a, intercambios = list(a), 0
    cambiado = True
    while cambiado:
        cambiado = False
        for i in range(len(a) - 1):
            if a[i + 1] < a[i]:
                a[i], a[i + 1] = a[i + 1], a[i]
                intercambios += 1
                cambiado = True
    return a, intercambios

azar_b = random.Random(3)
listas = [[azar_b.randrange(20) for _ in range(15)] for _ in range(100)]
print(all(burbuja(a) == (sorted(a), inversiones(a)) for a in listas))   # => True
```

El porqué es el mismo que en la inserción: intercambiar dos vecinos que están al revés deshace exactamente una inversión (la de ese par) y no toca las demás, porque la posición relativa de cada uno de los dos respecto a cualquier otro elemento no cambia. Como al final no queda ninguna, el número de intercambios es el número de inversiones del principio. Por eso la burbuja también es Θ(n²) de media, y además hace más comparaciones que la inserción: repasa la lista entera en cada pasada.
</details>

<details class="ej" markdown="1">
<summary>3. Un endpoint devuelve los pedidos de una tienda y el frontend permite ordenarlos por estado. Producto pide que, dentro de cada estado, salgan los más recientes primero. ¿Cómo lo harías en una sola llamada a <code>sorted</code>, y cómo en dos pasadas? Ojo: los estados se ordenan de forma ascendente y las fechas de forma descendente.</summary>

Con una clave compuesta no puedes poner `reverse=True`, porque invertiría los dos criterios. Si la fecha es numérica (una marca de tiempo), niega ese componente:

```python
pedidos = [("enviado", 1700), ("pendiente", 1500), ("enviado", 1900), ("pendiente", 1800)]
una = sorted(pedidos, key=lambda p: (p[0], -p[1]))
print(una)  # => [('enviado', 1900), ('enviado', 1700), ('pendiente', 1800), ('pendiente', 1500)]
```

En dos pasadas, ordena **primero por el criterio secundario** y después por el principal, aprovechando la estabilidad. Cada pasada puede llevar su propio `reverse`, y eso sirve también cuando el campo no se puede negar (una cadena, una fecha que no es un número):

```python
por_fecha = sorted(pedidos, key=lambda p: p[1], reverse=True)
dos = sorted(por_fecha, key=lambda p: p[0])
print(dos == una)   # => True
```

La segunda pasada agrupa por estado sin desordenar lo que dejó la primera, porque es estable. Al revés (primero por estado y luego por fecha) saldría ordenado solo por fecha. El coste son dos ordenaciones, pero la segunda recibe datos con mucha estructura y Timsort la aprovecha (capítulo 11). En el frontend vale lo mismo con `Array.prototype.sort`, que es estable en cualquier navegador actual.
</details>
