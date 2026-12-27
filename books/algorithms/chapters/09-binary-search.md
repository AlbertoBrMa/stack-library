# Búsqueda binaria

Buscar en una lista desordenada obliga a mirarla entera: no hay otra manera de saber que un valor no está. Si la lista está ordenada, cada comparación te dice mucho más que «este no es»: te dice en qué mitad seguir. Con un millón de elementos, la búsqueda lineal hace hasta un millón de comparaciones y la binaria, veinte. Es el ejemplo más claro de lo que contaba el capítulo 2: un O(log n) frente a un O(n).

La idea se explica en una frase y, sin embargo, es famosa por lo mal que se programa. Jon Bentley contaba en *Programming Pearls* que, cuando se la encargaba a programadores profesionales, la gran mayoría entregaba código con fallos; y la búsqueda binaria de la biblioteca de Java tuvo durante años un desbordamiento que nadie había visto. En este capítulo vas a escribirla con un **invariante** que la hace correcta por construcción, vas a ver los errores por uno típicos y cómo encontrarlos, vas a entender `bisect` por dentro y vas a usar la misma idea para algo que no parece una búsqueda: encontrar el menor valor que cumple una condición, desde una raíz cuadrada entera hasta el commit que rompió los tests.

## Lineal frente a binaria: cuánto se ahorra

La búsqueda lineal recorre la lista hasta encontrar el valor. Cuenta sus comparaciones:

```python
def busqueda_lineal(a, x):
    comparaciones = 0
    for i, v in enumerate(a):
        comparaciones += 1
        if v == x:
            return i, comparaciones
    return -1, comparaciones

pares = list(range(0, 2_000_000, 2))       # un millón de números pares, ordenados
print(busqueda_lineal(pares, 10))          # => (5, 6)
print(busqueda_lineal(pares, 1_999_998))   # => (999999, 1000000)
print(busqueda_lineal(pares, 7))           # => (-1, 1000000)
```

El peor caso, y también el de «no está», cuesta n comparaciones. Si la lista está ordenada, puedes hacerlo mucho mejor: compara con el elemento del medio; si es menor que lo que buscas, todo lo que hay a su izquierda también lo es y puedes descartarlo de golpe. Cada comparación parte por la mitad lo que queda por mirar. Tras k comparaciones quedan unos n / 2^k candidatos, y se acaba cuando queda uno: 2^k ≈ n, es decir, k ≈ log₂ n (el capítulo 2 explica el logaritmo como «cuántas veces puedo partir por la mitad»).

```python
import math

print(math.ceil(math.log2(1_000_000)))       # => 20
print(math.ceil(math.log2(1_000_000_000)))   # => 30
```

Mil veces más datos cuestan diez comparaciones más. Esa es la propiedad que explota todo lo que viene después: los índices B-tree de una base de datos (capítulo 16), los árboles de búsqueda (capítulo 14) y la mitad de los trucos de este capítulo.

## El invariante: lo que sabes en cada vuelta

La forma fiable de escribir una búsqueda binaria es decidir **antes** qué significan las variables y no tocar esa definición. Usaremos un intervalo **semiabierto** `[lo, hi)`, el mismo convenio que los `range` y los cortes de Python: `lo` está dentro, `hi` no. Y buscaremos algo más útil que «¿está x?»: **la primera posición cuyo valor es mayor o igual que x**. El invariante, lo que es cierto al empezar cada vuelta del bucle (capítulo 4), es:

- todo lo que hay antes de `lo` es **menor** que x: `a[i] < x` para `i < lo`;
- todo lo que hay desde `hi` es **mayor o igual** que x: `a[i] >= x` para `i >= hi`;
- lo de `[lo, hi)` está sin decidir.

```python
def primera_no_menor(a, x):
    """Primera posición i con a[i] >= x; len(a) si no hay ninguna."""
    lo, hi = 0, len(a)            # al principio no se sabe nada: todo está sin decidir
    while lo < hi:                # queda algo sin decidir
        mid = (lo + hi) // 2      # lo <= mid < hi: mid está dentro del intervalo
        if a[mid] < x:
            lo = mid + 1          # a[mid] y todo lo anterior son menores que x
        else:
            hi = mid              # a[mid] y todo lo posterior son >= x
    return lo                     # lo == hi: el intervalo sin decidir está vacío

valores = [2, 5, 8, 12, 16, 23, 23, 38, 56, 72]
print(primera_no_menor(valores, 23))   # => 5
print(primera_no_menor(valores, 20))   # => 5
print(primera_no_menor(valores, 99))   # => 10
print(primera_no_menor(valores, 1))    # => 0
```

Cada línea se justifica con el invariante:

- **Al empezar** se cumple sin esfuerzo: no hay nada antes de 0 ni desde `len(a)`.
- **Cada vuelta lo conserva**. Si `a[mid] < x`, como la lista está ordenada, todo lo anterior a `mid` también es menor: puedes mover `lo` a `mid + 1`. Si `a[mid] >= x`, todo lo posterior también lo es: `hi = mid`.
- **Termina**: `mid` está siempre en `[lo, hi)` porque la división entera redondea hacia abajo, así que las dos ramas encogen el intervalo al menos en uno.
- **Al salir**, `lo == hi`: antes de esa posición todo es menor que x y desde ella todo es mayor o igual. Es exactamente lo que se pedía.

![Traza de la búsqueda binaria de 23 en la lista 2, 5, 8, 12, 16, 23, 23, 38, 56, 72, con índices de 0 a 9, en cuatro filas. Vuelta 1: lo en 0, hi en 10 (fuera de la lista, a la derecha del último elemento) y mid en 5; como 23 ≥ 23, hi pasa a 5. Vuelta 2: lo en 0, mid en 2 y hi en 5, con las casillas 5 a 9 en amarillo porque ya se sabe que son mayores o iguales que 23; como 8 < 23, lo pasa a 3. Vuelta 3: las casillas 0 a 2 en gris porque se sabe que son menores, lo en 3, mid en 4 y hi en 5; como 16 < 23, lo pasa a 5. Final: lo y hi valen 5, todas las casillas están en gris o en amarillo y la función devuelve 5.](figures/09-binary-trace.svg "La búsqueda binaria encoge el intervalo sin decidir [lo, hi) hasta dejarlo vacío")

«¿Está x?» sale ahora en una línea: está si la posición devuelta es válida y contiene x. Y la misma función te da algo que la búsqueda lineal no da gratis: **dónde insertaría x** para que la lista siga ordenada.

```python
def contiene(a, x):
    i = primera_no_menor(a, x)
    return i < len(a) and a[i] == x

print(contiene(valores, 38), contiene(valores, 39))   # => True False
```

## Los errores por uno

Casi todos los fallos de una búsqueda binaria vienen de mezclar convenios: un intervalo cerrado `[lo, hi]` en una línea y uno semiabierto en otra. Dos ejemplos que parecen inofensivos.

El primero cambia `lo = mid + 1` por `lo = mid`, «por si acaso `mid` era el bueno». Cuando el intervalo tiene dos elementos y el de la izquierda es menor que x, `mid` vale `lo`, el intervalo no encoge y el bucle no termina. Para verlo sin colgar el programa, limita las vueltas:

```python
def binaria_colgada(a, x, max_vueltas=100):
    lo, hi = 0, len(a)
    for vuelta in range(max_vueltas):
        if lo >= hi:
            return lo, vuelta
        mid = (lo + hi) // 2
        if a[mid] < x:
            lo = mid               # fallo: debería ser mid + 1
        else:
            hi = mid
    return "no termina", (lo, hi)

print(binaria_colgada([10, 20], 5))    # => (0, 2)
print(binaria_colgada([10, 20], 15))   # => ('no termina', (0, 1))
```

El segundo empieza con `hi = len(a) - 1` (pensando en un intervalo cerrado) pero deja el resto igual. Nunca mira el último elemento:

```python
def binaria_sin_ultimo(a, x):
    lo, hi = 0, len(a) - 1         # fallo: intervalo cerrado con un bucle semiabierto
    while lo < hi:
        mid = (lo + hi) // 2
        if a[mid] < x:
            lo = mid + 1
        else:
            hi = mid
    return lo

print(binaria_sin_ultimo(valores, 72), binaria_sin_ultimo(valores, 99))   # => 9 9
```

Para 72 acierta por casualidad; para 99 devuelve 9 cuando debería devolver 10. Con unos pocos ejemplos escritos a mano es fácil no verlo. La defensa que funciona es **probar exhaustivamente los casos pequeños** contra una versión lineal que sea obviamente correcta: todas las listas ordenadas de longitud 0 a 6 con valores pequeños (y repetidos) y todos los x posibles. Son poco más de mil casos y cubren las fronteras donde viven los errores por uno: la lista vacía, un elemento, x antes del primero y después del último.

```python
from itertools import combinations_with_replacement

def referencia(a, x):
    return next((i for i, v in enumerate(a) if v >= x), len(a))

def fallos(busqueda):
    casos = malos = 0
    for n in range(7):
        for a in combinations_with_replacement(range(4), n):   # listas ordenadas
            for x in range(-1, 5):
                casos += 1
                malos += busqueda(list(a), x) != referencia(a, x)
    return casos, malos

print(fallos(primera_no_menor))     # => (1260, 0)
print(fallos(binaria_sin_ultimo))   # => (1260, 325)
```

Es una buena costumbre también con código generado por IA: una búsqueda binaria que «parece bien» y pasa los tres ejemplos del enunciado puede seguir fallando en la frontera.

### El desbordamiento de `(lo + hi) / 2`

El tercer error clásico no existe en Python. En C o en Java, con índices de tipo `int`, `lo + hi` puede pasar del máximo representable (2³¹ − 1 con 32 bits, capítulo 2 de *Cómo funciona un ordenador*) aunque `lo` y `hi` quepan. Es lo que tenía la búsqueda binaria de la biblioteca de Java hasta que Joshua Bloch lo contó en 2006: solo fallaba con arrays de más de unos mil millones de elementos, que antes nadie tenía. La forma segura calcula la mitad de la **distancia**, que siempre cabe:

```c
#include <limits.h>
#include <stdio.h>

int main(void) {
    int lo = 1500000000, hi = 2000000000;            // índices válidos de un array enorme
    long long suma = (long long)lo + hi;             // la suma, calculada sin desbordar
    printf("%d\n", suma > INT_MAX);                  // => 1
    int mid = lo + (hi - lo) / 2;                    // la distancia sí cabe en un int
    printf("%d\n", mid);                             // => 1750000000
    return 0;
}
```

En C, desbordar un entero con signo es además comportamiento indefinido, así que `(lo + hi) / 2` no da «un número negativo»: da un programa del que el compilador puede suponer cualquier cosa. El módulo `bisect` de CPython, escrito en C, lo evita convirtiendo a un tipo sin signo más ancho: en `Modules/_bisectmodule.c` se lee `mid = ((size_t)lo + hi) / 2;`. En Python puro no hace falta: los enteros no tienen tamaño fijo.

## `bisect_left` y `bisect_right`: el primero y el último

Con valores repetidos, «la posición de x» no es única. La función que has escrito devuelve la **primera** posición donde podría ir x (antes de todos los iguales). Si cambias `a[mid] < x` por `a[mid] <= x` obtienes la **última** (después de todos los iguales): el invariante pasa a ser «antes de `lo`, todo es `<= x`; desde `hi`, todo es `> x`». La biblioteca estándar trae las dos, con los nombres de toda la vida:

```python
from bisect import bisect_left, bisect_right

notas = [3, 5, 5, 5, 8, 9]
print(bisect_left(notas, 5), bisect_right(notas, 5))   # => 1 4
print(bisect_right(notas, 5) - bisect_left(notas, 5))  # => 3
print(bisect_left(notas, 7), bisect_right(notas, 7))   # => 4 4
```

![Dos filas con la lista 3, 5, 5, 5, 8, 9 y sus índices de 0 a 5. En la fila de x = 5, las casillas 1, 2 y 3 están destacadas y marcadas debajo como «tres copias de 5»; una flecha left = 1 apunta a la casilla 1 (el primer 5) y otra flecha right = 4 apunta a la casilla 4 (el 8, justo después del último 5). En la fila de x = 7, que no está en la lista, una sola flecha left = right = 4 apunta a la casilla 4: las dos funciones devuelven el mismo sitio.](figures/09-bisect-left-right.svg "bisect_left señala el primer igual; bisect_right, la posición siguiente al último")

La pareja resuelve de golpe varias preguntas habituales:

- **Cuántas veces está x**: `bisect_right(a, x) - bisect_left(a, x)`, en O(log n), sin recorrer las copias.
- **Los elementos de un rango** `[desde, hasta)`: van de `bisect_left(a, desde)` a `bisect_left(a, hasta)`. Es la consulta de «los pedidos entre dos fechas» sobre una lista de marcas de tiempo ordenadas, como haría un índice.
- **Clasificar en tramos**: con los límites de los tramos en una lista, `bisect_right(limites, valor)` dice en qué tramo cae (el ejemplo de las categorías de edad del capítulo 8 de *Python por dentro*).

```python
# marcas de tiempo (segundos) de las peticiones de un log, ya ordenadas
peticiones = [100, 104, 104, 110, 125, 130, 131, 150, 162, 175]
desde, hasta = 104, 131                 # la ventana [104, 131)
i, j = bisect_left(peticiones, desde), bisect_left(peticiones, hasta)
print(j - i, peticiones[i:j])           # => 5 [104, 104, 110, 125, 130]
```

## `bisect` por dentro

`Lib/bisect.py` contiene el algoritmo de este capítulo casi letra por letra: `lo, hi` semiabiertos, `mid = (lo + hi) // 2` y una sola comparación por vuelta con `<`. Al final del fichero hace `from _bisect import *`, que sustituye esas funciones por las de C cuando están disponibles (en CPython, siempre); el código Python queda como documentación y como respaldo para otras implementaciones. Dos detalles del fuente que importan:

- **Solo usa `<`**, nunca `==` ni `>`. Así se comporta igual que `list.sort` y `heapq`, y basta con que tus objetos definan `__lt__` (el capítulo 10 vuelve sobre esto).
- **Es búsqueda, no inserción**. `insort` busca en O(log n), pero luego llama a `list.insert`, que desplaza todos los elementos posteriores: O(n). Mantener una lista ordenada a base de `insort` cuesta O(n²) en total si insertas n elementos; el capítulo 5 explica por qué mover elementos de un array es caro, y el 14, qué estructura usar si necesitas insertar mucho y seguir ordenado.

Desde Python 3.10, las funciones de `bisect` aceptan `key=`. Tiene una trampa: la clave se aplica a los **elementos de la lista**, no a x. En `bisect_left`, x tiene que ser ya un valor de clave; en `insort`, en cambio, x es un elemento completo y la función le aplica la clave ella misma.

```python
from bisect import insort

pedidos = [(101, "ana"), (205, "luis"), (340, "eva")]   # ordenados por id
por_id = lambda p: p[0]
i = bisect_left(pedidos, 205, key=por_id)                # x es un id, no un pedido
print(pedidos[i])                                        # => (205, 'luis')
insort(pedidos, (250, "bea"), key=por_id)                # aquí x es un pedido entero
print([p[0] for p in pedidos])                           # => [101, 205, 250, 340]
try:
    bisect_left(pedidos, (205, "luis"), key=por_id)
except TypeError as e:
    print(e)  # => '<' not supported between instances of 'int' and 'tuple'
```

Puedes comprobar cuántas comparaciones hace con un `key` que cuente sus llamadas: se llama una vez por vuelta.

```python
llamadas = 0

def contar(v):
    global llamadas
    llamadas += 1
    return v

bisect_left(pares, 1_999_998, key=contar)
print(llamadas)   # => 20
```

Veinte, frente al millón de la búsqueda lineal. Con n = 1 000 000, la búsqueda binaria hace siempre 19 o 20 vueltas: ⌊log₂ n⌋ o ⌊log₂ n⌋ + 1, según por qué rama vaya encogiendo el intervalo.

## Búsqueda sobre la respuesta

La búsqueda binaria no necesita una lista. Lo único que usa es esto: una pregunta de sí o no sobre una posición, cuya respuesta es «no, no, no…, sí, sí, sí» a lo largo del rango. Una pregunta así se llama **monótona**. Si la tienes, la frontera entre los «no» y los «sí» se encuentra en O(log n) preguntas, aunque el «array» sea un rango de números enorme que nunca construyes.

```python
def primero_verdadero(lo, hi, pred):
    """Menor k de [lo, hi) con pred(k) verdadero; hi si no hay ninguno.
    pred tiene que ser monótono: falso, ..., falso, verdadero, ..., verdadero."""
    while lo < hi:
        mid = (lo + hi) // 2
        if pred(mid):
            hi = mid
        else:
            lo = mid + 1
    return lo
```

Es la misma función de antes con `a[mid] >= x` sustituido por `pred(mid)`. Se llama **búsqueda sobre la respuesta**: en lugar de buscar un valor en unos datos, buscas el valor de la respuesta en el rango de respuestas posibles.

### La raíz cuadrada entera

La raíz cuadrada entera de n es el mayor r con r² ≤ n. Equivale a buscar el **primer** k con k² > n y restarle uno, y la pregunta «¿k² > n?» es monótona: falsa hasta cierto punto y verdadera a partir de ahí.

![Una fila de once casillas para k de 0 a 10 con el resultado de la pregunta k·k > 40: las casillas 0 a 6 contienen F (falso) y las 7 a 10 contienen V (verdadero), en amarillo. Una flecha marca la casilla 7 como el primer verdadero. Debajo, una llave sobre las casillas 0 a 6 dice «falso: k·k ≤ 40 (el último es isqrt(40) = 6)» y otra sobre las casillas 7 a 10 dice «verdadero».](figures/09-answer-predicate.svg "Una pregunta monótona convierte un rango de números en un array ordenado de falsos y verdaderos")

```python
def isqrt(n):
    return primero_verdadero(0, n + 1, lambda k: k * k > n) - 1

print(isqrt(40), isqrt(49), isqrt(0))   # => 6 7 0
grande = 10**30 + 12345
print(isqrt(grande) == math.isqrt(grande))                       # => True
print(all(isqrt(n) == math.isqrt(n) for n in range(10_000)))      # => True
```

Con n = 10³⁰, el rango tiene unos 2¹⁰⁰ candidatos y la búsqueda hace unas cien preguntas. `math.isqrt` da lo mismo con otro método, más rápido: el comentario de `Modules/mathmodule.c` explica que usa una versión del método de Newton con enteros y precisión adaptativa. La búsqueda binaria vale para cualquier pregunta monótona; Newton aprovecha que esta en concreto es una función derivable.

### El lote mínimo

Un ejemplo más cercano. Tienes una cola de mensajes con tamaños conocidos y tienes que enviarlos **en orden** en como mucho `d` peticiones a una API que limita el tamaño de cada petición. ¿Cuál es el límite más pequeño con el que te basta? Comprobar un límite concreto es fácil y lineal: vas llenando peticiones mientras quepa. Y la pregunta «¿me basta el límite c?» es monótona, porque si te basta c, te basta cualquier límite mayor.

```python
def peticiones_necesarias(tamanos, limite):
    peticiones, actual = 1, 0
    for t in tamanos:
        if actual + t > limite:
            peticiones, actual = peticiones + 1, 0
        actual += t
    return peticiones

def limite_minimo(tamanos, d):
    menor_posible = max(tamanos)       # un mensaje no se puede partir
    mayor_posible = sum(tamanos)       # todo en una sola petición
    return primero_verdadero(menor_posible, mayor_posible + 1,
                             lambda c: peticiones_necesarias(tamanos, c) <= d)

mensajes = [7, 2, 5, 10, 8, 3, 6, 4]
print(limite_minimo(mensajes, 3))                          # => 18
print(peticiones_necesarias(mensajes, 18), peticiones_necesarias(mensajes, 17))  # => 3 4
```

Cada comprobación cuesta O(n) y hacen falta O(log S) comprobaciones, con S la suma de los tamaños: O(n log S) en total, en lugar de probar todos los límites uno por uno. El mismo esquema responde a «¿cuántos *workers* necesito para vaciar la cola en una hora?», «¿qué tamaño de caché me da un 95 % de aciertos?» (si sabes medirlo y es monótono) o «¿cuál es la mayor carga que aguanta el servicio con una latencia aceptable?».

### El primer commit malo: `git bisect`

Una historia de commits también es un rango, y «¿falla el test en este commit?» suele ser monótona: falso hasta que alguien introduce el fallo, verdadero desde entonces. `git bisect` es una búsqueda binaria sobre esa pregunta. Le dices un commit bueno y uno malo, y va saltando al punto medio; con `git bisect run` le das un programa que responde por ti (código de salida 0 si el commit es bueno). En un repositorio de prueba con 100 commits, donde el commit 73 rompe un cálculo de descuentos:

```text
$ git bisect start HEAD HEAD~99
$ git bisect run ./prueba.sh
Bisecting: 49 revisions left to test after this (roughly 6 steps)
[b0123c992dd3dd87fa3765591d02dfe49491850a] cambio 50
Bisecting: 24 revisions left to test after this (roughly 5 steps)
[d79c02bfec9374a60a8657ae0782ca5bc59cc194] cambio 75
Bisecting: 12 revisions left to test after this (roughly 4 steps)
[ad09b4099b4c13d7a0bd7670fbc1e90300506e40] cambio 62
Bisecting: 6 revisions left to test after this (roughly 3 steps)
[0d77278e36bc1c5307121e9e3ecd69febc4d8aaf] cambio 68
Bisecting: 3 revisions left to test after this (roughly 2 steps)
[4e1a0e1e5775262ae653a8aeb740af2b1308541a] cambio 71
Bisecting: 1 revision left to test after this (roughly 1 step)
[47e1ff9a2220b533b54dbe55f16812a31d952e6a] cambio 73
Bisecting: 0 revisions left to test after this (roughly 0 steps)
[9014eb0883b10507a57636ddf3cc1c973ff83790] cambio 72
47e1ff9a2220b533b54dbe55f16812a31d952e6a is the first 'bad' commit
```

Es la salida real de git 2.56 (sin las trazas de error de la prueba, que fallaba en los commits malos). Siete pruebas para 100 commits: ⌈log₂ 100⌉ = 7. Con 10 000 commits serían catorce.

!!! nota "La pregunta tiene que ser de verdad monótona"
    Si el fallo aparece, desaparece y vuelve a aparecer, o si la prueba depende de algo que no está en el commit, la búsqueda binaria devuelve una respuesta segura de sí misma y equivocada. Me pasó preparando este ejemplo: la primera versión de `prueba.sh` importaba el módulo con `python3` y git cambiaba el fichero tan deprisa que su fecha de modificación y su tamaño no variaban, así que Python reutilizaba el bytecode cacheado en `__pycache__` (capítulo 1 de *Python por dentro*) y la prueba respondía por un commit anterior. `git bisect` señaló el commit 100. Con `python3 -B`, que no lee ni escribe esa caché, señaló el 73.

## Cuándo no compensa

La búsqueda binaria no es gratis. Tres situaciones en las que pierde:

**Listas pequeñas.** Con pocos elementos, recorrerlos en orden es más rápido que saltar: el recorrido lineal es predecible para la caché y para el predictor de saltos (capítulo 3), y en CPython `x in lista` es un bucle en C sin llamadas a función. En la máquina del autor (CPython 3.14, la mejor de siete repeticiones con `timeit`, con otros procesos en marcha, así que vale el orden de magnitud y no la cifra exacta), buscando valores repartidos por una lista de enteros:

```text
n          x in lista     bisect_left + comprobar     x in set
8          23 ns          68 ns                       17 ns
64         77 ns          71 ns                       11 ns
1 000      1,2 µs         107 ns                      12 ns
100 000    133 µs         155 ns                      13 ns
```

Hasta unas decenas de elementos, la lineal empata o gana; a partir de ahí, la binaria gana por órdenes de magnitud, y su tiempo apenas crece.

**Datos sin ordenar.** Ordenar cuesta unas n log₂ n comparaciones (el capítulo 10 demuestra que no se puede bajar de ahí comparando). Si vas a hacer k búsquedas sobre n elementos, la lineal cuesta unas k·n comparaciones y «ordenar y luego buscar», n log₂ n + k log₂ n. Ordenar compensa cuando k pasa de unas log₂ n búsquedas:

```python
n = 100_000

def compensa_ordenar(k):
    return n * math.log2(n) + k * math.log2(n) < k * n

print([k for k in (1, 10, 16, 17, 100) if compensa_ordenar(k)])   # => [17, 100]
```

Con 100 000 elementos, log₂ n ≈ 16,6: a partir de la búsqueda 17, ordenar primero sale más barato en comparaciones.

**Solo quieres saber si está.** Para pertenencia pura, un `set` o un `dict` contestan en O(1) de media (capítulo 7), como muestra la tabla. La búsqueda binaria gana cuando necesitas **orden**: rangos, el anterior y el siguiente de un valor, el más cercano, contar los menores que x. Una tabla hash no sabe responder ninguna de esas preguntas sin recorrerlo todo.

### Si no sabes dónde acaba: búsqueda exponencial

A veces el rango no tiene un final conocido (un flujo de datos ordenado, una función que crece sin límite) o sospechas que la respuesta está cerca del principio. La **búsqueda exponencial** pregunta en las posiciones 1, 2, 4, 8, 16…, hasta pasarse, y luego hace una búsqueda binaria en el último tramo. Si la respuesta está en la posición p, cuesta unas 2 log₂ p preguntas: depende de dónde está la respuesta, no del tamaño total.

```python
def primero_verdadero_sin_limite(pred):
    hi = 1
    while not pred(hi):        # 1, 2, 4, 8...: se pasa en unas log2(p) preguntas
        hi *= 2
    return primero_verdadero(hi // 2, hi + 1, pred)

print(primero_verdadero_sin_limite(lambda k: k * k > 10**12))   # => 1000001
```

El algoritmo de ordenación de CPython usa exactamente esta idea, con el nombre de **galope**, para fusionar tramos ordenados cuando uno de ellos «gana» muchas veces seguidas (capítulo 11).

## Resumen

- La búsqueda binaria descarta la mitad de los candidatos en cada comparación: unas log₂ n comparaciones frente a las n de la lineal; mil veces más datos cuestan diez comparaciones más.
- Escríbela con un invariante fijo: intervalo semiabierto `[lo, hi)`, «antes de `lo`, todo es menor; desde `hi`, todo es mayor o igual». Cada rama conserva el invariante y encoge el intervalo, así que termina y devuelve la frontera.
- Los errores por uno vienen de mezclar convenios (`lo = mid`, `hi = len(a) - 1` con `while lo < hi`). Se cazan probando exhaustivamente los casos pequeños contra una versión lineal.
- En C, `(lo + hi) / 2` puede desbordar: usa `lo + (hi - lo) / 2`. CPython lo evita en `_bisect` con `size_t`.
- `bisect_left` da el primer igual y `bisect_right`, la posición tras el último: su diferencia cuenta las copias y su pareja da rangos. Solo usan `<`. `insort` busca en O(log n) pero inserta en O(n). Con `key=`, x ya es una clave (salvo en `insort`).
- Búsqueda sobre la respuesta: si una pregunta de sí o no es monótona sobre un rango, su frontera se encuentra en O(log n) preguntas, sin construir el rango (raíz entera, lote mínimo, `git bisect`).
- No compensa con listas de pocas decenas de elementos, con datos sin ordenar y pocas búsquedas, ni para pertenencia pura (usa un `set`). Gana cuando necesitas orden: rangos, vecinos, el más cercano.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En <code>primera_no_menor</code>, ¿qué pasaría si calcularas <code>mid = (lo + hi + 1) // 2</code> (redondeando hacia arriba)? ¿Y si además cambiaras las ramas a <code>lo = mid</code> y <code>hi = mid - 1</code>?</summary>

Con el redondeo hacia arriba y las ramas originales, el fallo aparece cuando queda un solo elemento sin decidir: con `hi = lo + 1`, `mid` vale `lo + 1 = hi`, que está **fuera** del intervalo `[lo, hi)`. Si `hi == len(a)`, `a[mid]` lanza `IndexError`; si no, la rama `hi = mid` deja el intervalo igual y el bucle no termina. El invariante pedía `lo <= mid < hi`, y el redondeo hacia arriba lo rompe.

La segunda combinación es otro convenio coherente, el de un intervalo **cerrado** `[lo, hi]` que busca el **último** elemento que cumple algo: `lo = mid` conserva `mid` como candidato y `hi = mid - 1` lo descarta. Ahí sí hace falta redondear hacia arriba, porque con `lo = mid` y redondeo hacia abajo se repite el cuelgue del ejemplo `binaria_colgada`. La lección no es memorizar combinaciones, sino elegir un invariante y comprobar en cada línea que `mid` está dentro y que las dos ramas encogen el intervalo.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>ultimo_verdadero(lo, hi, pred)</code> para predicados «verdadero, …, verdadero, falso, …, falso» y úsalo para calcular la raíz cúbica entera de un número.</summary>

No hace falta otro bucle: si `pred` es «verdadero y luego falso», su negación es «falso y luego verdadero». El primer verdadero de la negación es la posición siguiente al último verdadero de `pred`.

```python
def ultimo_verdadero(lo, hi, pred):
    """Mayor k de [lo, hi) con pred(k) verdadero; lo - 1 si no hay ninguno."""
    return primero_verdadero(lo, hi, lambda k: not pred(k)) - 1

def icbrt(n):
    return ultimo_verdadero(0, n + 1, lambda k: k**3 <= n)

print(icbrt(26), icbrt(27), icbrt(10**18 + 5))   # => 2 3 1000000
print(all(icbrt(n) ** 3 <= n < (icbrt(n) + 1) ** 3 for n in range(5000)))   # => True
```

La comprobación final usa la definición directamente: r es la raíz cúbica entera de n si r³ ≤ n < (r + 1)³. Es preferible a comparar con `round(n ** (1/3))`, que con números grandes falla por el redondeo de la coma flotante (capítulo 3 de *Cómo funciona un ordenador*).
</details>

<details class="ej" markdown="1">
<summary>3. Una API devuelve el historial de precios de un producto como una lista de pares <code>(marca_de_tiempo, precio)</code> ordenada por tiempo. Escribe <code>precio_en(historial, t)</code>, que devuelva el precio vigente en el instante t (el del último cambio anterior o igual a t), o <code>None</code> si t es anterior al primer cambio.</summary>

«El último cambio con marca de tiempo ≤ t» es la posición anterior a la primera con marca **> t**: eso es `bisect_right` sobre las marcas, menos uno. Con `key=` no hace falta construir una lista aparte de marcas de tiempo:

```python
def precio_en(historial, t):
    i = bisect_right(historial, t, key=lambda cambio: cambio[0])
    return historial[i - 1][1] if i > 0 else None

historial = [(100, 9.99), (250, 12.50), (400, 11.00)]
print(precio_en(historial, 50), precio_en(historial, 100))    # => None 9.99
print(precio_en(historial, 399), precio_en(historial, 1000))  # => 12.5 11.0
```

Por qué `bisect_right` y no `bisect_left`: en t = 100 hay un cambio exactamente en ese instante y tiene que contar como vigente. `bisect_right` deja ese cambio a la izquierda de la posición devuelta; `bisect_left` lo dejaría a la derecha y devolvería `None`. Es el tipo de error por uno que se cuela en una revisión rápida, así que merece un test con un t que coincida exactamente con un cambio. Cuesta O(log n) por consulta; si consultas muchos instantes en orden, también podrías recorrer el historial una sola vez con dos punteros.
</details>
