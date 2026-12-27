# Mergesort, quicksort y heapsort

El capítulo 10 dejó dos hechos sobre la mesa: los algoritmos sencillos hacen del orden de n² comparaciones, y ninguna ordenación por comparación puede bajar de unas n log₂ n en el peor caso. Entre los dos hay un abismo: con un millón de elementos, medio billón de comparaciones frente a veinte millones. Este capítulo cuenta los tres algoritmos clásicos que cruzan ese abismo, cada uno con una idea distinta, y cómo los combinan las bibliotecas de verdad.

**Mergesort** parte la lista por la mitad, ordena cada mitad y las fusiona: siempre n log n, estable, pero necesita memoria extra. **Quicksort** reparte los elementos alrededor de un pivote: es el más rápido en la práctica y no necesita memoria extra, pero tiene un peor caso cuadrático que hay que desactivar. **Heapsort** usa un montículo: n log n garantizado y sin memoria extra, pero lento por cómo usa la caché. Verás cómo C++ los combina en *introsort* y cómo ordena CPython de verdad: **Timsort**, un mergesort que busca el orden que ya traen los datos, con la política de fusión *powersort*. Todo lo que cuento de CPython sale de `Objects/listsort.txt` y `Objects/listobject.c` de las versiones 3.14 y 3.15.

Para comparar los algoritmos contando, todos usan el mismo contador de comparaciones:

```python
import math
import random

class Contador:
    def __init__(self):
        self.n = 0

    def menor(self, a, b):
        self.n += 1
        return a < b
```

## Mergesort: fusionar es fácil

La idea de *divide y vencerás* (capítulo 4; el capítulo 24 la generaliza) es partir un problema en trozos más pequeños del mismo tipo, resolverlos y combinar las soluciones. Para ordenar, la combinación más sencilla es **fusionar** (*merge*) dos listas que ya están ordenadas: miras el primero de cada una, sacas el menor y repites.

```python
def fusionar(izq, der, c):
    salida, i, j = [], 0, 0
    while i < len(izq) and j < len(der):
        if c.menor(der[j], izq[i]):       # solo si el de la derecha es estrictamente menor
            salida.append(der[j])
            j += 1
        else:
            salida.append(izq[i])
            i += 1
    salida.extend(izq[i:])                # lo que sobre de una de las dos ya está en orden
    salida.extend(der[j:])
    return salida

c = Contador()
print(fusionar([1, 4, 9], [2, 3, 10, 11], c), c.n)   # => [1, 2, 3, 4, 9, 10, 11] 5
```

Cada comparación coloca un elemento en la salida, así que fusionar dos listas que suman n elementos cuesta como mucho n − 1 comparaciones. Fíjate en el desempate: con dos iguales, sale primero el de la izquierda. Eso hace que mergesort sea **estable** (capítulo 10).

Mergesort aplica la fusión recursivamente: una lista de 0 o 1 elementos ya está ordenada; si no, la parte por la mitad, ordena cada mitad y las fusiona.

```python
def mergesort(a, c):
    if len(a) <= 1:
        return list(a)
    mitad = len(a) // 2
    return fusionar(mergesort(a[:mitad], c), mergesort(a[mitad:], c), c)

azar = random.Random(7)
datos = list(range(1024))
azar.shuffle(datos)
c = Contador()
print(mergesort(datos, c) == sorted(datos), c.n)   # => True 8958
c = Contador()
mergesort(sorted(datos), c)
print(c.n)                                         # => 5120
```

¿Por qué n log n? Mira el trabajo por niveles. En el nivel de abajo hay n listas de un elemento; cada nivel fusiona parejas en grupos del doble de tamaño, y cada fusión cuesta lo que suman sus dos mitades, así que **cada nivel cuesta como mucho n** comparaciones. Y hay log₂ n niveles, porque es las veces que puedes duplicar desde 1 hasta n. En total, unas n log₂ n. Es la recurrencia T(n) = 2T(n/2) + n del capítulo 4, que el teorema maestro resuelve como Θ(n log n). La cifra exacta del peor caso es n log₂ n − n + 1, que con n = 1024 da 9 217; con datos al azar salen 8 958, muy cerca de la cota teórica de 8 769 = log₂(1024!).

![Mergesort de abajo arriba sobre la lista 38, 27, 43, 3, 9, 82, 10, 1, en cuatro filas. Tamaño 1: ocho grupos de un elemento, alternando azul y amarillo. Tamaño 2: cuatro grupos ordenados, 27 38 | 3 43 | 9 82 | 1 10. Tamaño 4: dos grupos, 3 27 38 43 | 1 9 10 82. Tamaño 8: un solo grupo, 1 3 9 10 27 38 43 82. Cada fila fusiona parejas de grupos de la fila anterior; hay log₂ 8 = 3 fusiones.](figures/11-merge-levels.svg "Cada nivel fusiona grupos del doble de tamaño: log₂ n niveles de como mucho n comparaciones")

Con la lista ya ordenada hace 5 120 comparaciones, la mitad exacta de n log₂ n: cada fusión se detiene en cuanto agota la mitad izquierda. Pero sigue haciendo los log₂ n niveles completos y copiando cada elemento en cada nivel. Mergesort no es adaptativo de verdad; Timsort, al final del capítulo, sí.

Las otras dos propiedades de mergesort son su precio:

- **Memoria extra O(n)**: la fusión necesita un sitio donde escribir. Existen fusiones *in situ*, pero, como dice el propio `listsort.txt`, son demasiado complicadas y lentas para usarlas en la práctica.
- **Acceso secuencial**: la fusión lee las dos entradas y escribe la salida de principio a fin, justo el patrón que mejor sirve la caché (capítulo 3) y el disco. Por eso es la base de la **ordenación externa**: cuando los datos no caben en memoria, se ordenan tandas que sí caben, se escriben en ficheros y se fusionan. Es el *external merge* que muestra el `EXPLAIN` de PostgreSQL cuando un `ORDER BY` no cabe en `work_mem` (capítulo 13 de *Bases de datos relacionales por dentro*).

## Quicksort: partir alrededor de un pivote

Quicksort, de Tony Hoare (1961), hace el trabajo al revés que mergesort: mergesort parte sin pensar y trabaja al combinar; quicksort trabaja al partir y no necesita combinar. Elige un elemento, el **pivote**, y reorganiza la lista para que los menores que él queden a su izquierda y los demás a su derecha. El pivote queda ya en su posición definitiva; ordenando cada lado por separado, la lista entera queda ordenada.

### La partición de Lomuto

La forma más fácil de partir es la de Lomuto: el pivote es el último elemento, y un índice `i` marca el final de la zona de los menores. El invariante: `a[lo:i]` son menores que el pivote, `a[i:j]` son mayores o iguales y `a[j:hi]` está por mirar.

```python
def particion_lomuto(a, lo, hi, c):
    """Parte a[lo..hi] (los dos incluidos) con a[hi] como pivote; devuelve su posición final."""
    pivote, i = a[hi], lo
    for j in range(lo, hi):
        if c.menor(a[j], pivote):
            a[i], a[j] = a[j], a[i]     # el menor pasa a la zona de los menores
            i += 1
    a[i], a[hi] = a[hi], a[i]           # el pivote, entre las dos zonas
    return i

ejemplo = [7, 2, 9, 4, 1, 8, 5]
print(particion_lomuto(ejemplo, 0, 6, Contador()), ejemplo)   # => 3 [2, 4, 1, 5, 9, 8, 7]
```

![Traza de la partición de Lomuto de la lista 7, 2, 9, 4, 1, 8, 5, con índices de 0 a 6 y el 5 como pivote, relleno en azul oscuro en la casilla 6. Inicio: i y j en la casilla 0, nada decidido. En j = 4: la lista es 2, 4, 9, 7, 1, 8, 5; las casillas 0 y 1 (2 y 4) en azul claro como menores que el pivote, las casillas 2 y 3 (9 y 7) en amarillo como mayores o iguales, i en 2 y j en 4; como 1 < 5, se intercambian a[2] y a[4]. Fin del bucle: la lista es 2, 4, 1, 7, 9, 8, 5, con 2, 4 y 1 en azul claro, 7, 9 y 8 en amarillo e i en 3. Final: el pivote se intercambia con a[3] y queda 2, 4, 1, 5, 9, 8, 7, con el 5 ya en su sitio en la casilla 3, los menores a su izquierda y los mayores a su derecha.](figures/11-lomuto.svg "La partición de Lomuto deja el pivote en su sitio definitivo, con los menores a un lado y el resto al otro")

```python
def quicksort(a, lo, hi, c, elegir=None):
    if lo >= hi:
        return
    if elegir:                          # elegir devuelve el índice del pivote
        k = elegir(lo, hi)
        a[k], a[hi] = a[hi], a[k]
    p = particion_lomuto(a, lo, hi, c)
    quicksort(a, lo, p - 1, c, elegir)
    quicksort(a, p + 1, hi, c, elegir)
```

Cada partición de m elementos cuesta m − 1 comparaciones. Si el pivote cae cerca de la mitad, los dos lados tienen la mitad de tamaño y sale otra vez la recurrencia de mergesort: n log₂ n.

### El peor caso: datos ya ordenados

¿Y si el pivote cae siempre en un extremo? Con el último elemento como pivote, eso pasa exactamente con una lista **ya ordenada**: el pivote es el mayor, el lado izquierdo tiene todos los demás y el derecho, ninguno. Cada partición quita un solo elemento: (n − 1) + (n − 2) + … + 1 = n(n − 1)/2 comparaciones, como la selección.

```python
ordenada = list(range(500))
c = Contador()
quicksort(ordenada, 0, 499, c)
print(c.n, 500 * 499 // 2)   # => 124750 124750
```

Además, la recursión baja 499 niveles: con unos miles de elementos ya ordenados pasaría del límite de recursión de Python, y en C podría agotar la pila (capítulo 4). Y una lista ya ordenada, o casi, es de los casos más habituales en la vida real. Hay dos remedios complementarios:

1. **Elegir mejor el pivote**. La **mediana de tres** (el valor intermedio entre el primero, el del medio y el último) acierta con listas ordenadas y al revés. El **pivote aleatorio** va más lejos: ningún orden concreto de la entrada es malo; solo puede tocar mala suerte, y es extremadamente improbable.
2. **Recursión por el lado pequeño**: llamar recursivamente solo para el lado más pequeño y seguir con el grande en un bucle. Como el lado pequeño tiene como mucho la mitad de los elementos, la profundidad no pasa de log₂ n aunque el reparto sea malo.

### El caso medio con pivote aleatorio

Con pivote aleatorio, lo que se puede calcular es la **esperanza** de las comparaciones (capítulo 10). Con la linealidad de la esperanza, sumando para cada par de elementos la probabilidad de que lleguen a compararse (solo pasa si uno de los dos es el primer pivote elegido entre los valores que hay entre ellos), sale exactamente 2(n + 1)Hₙ − 4n comparaciones, donde Hₙ = 1 + 1/2 + 1/3 + … + 1/n es la suma armónica, que crece como el logaritmo natural de n. Para n grande, eso es unas 2n ln n ≈ 1,39 n log₂ n: un 39 % más que la cota del capítulo 10, la misma cifra que da `listsort.txt` para el quicksort de Hoare con pivote aleatorio. Compruébalo promediando doscientas ejecuciones:

```python
def pivote_aleatorio(semilla):
    generador = random.Random(semilla)
    return lambda lo, hi: generador.randint(lo, hi)

n, total = 1000, 0
for semilla in range(200):
    lista = list(range(n))
    random.Random(semilla).shuffle(lista)
    c = Contador()
    quicksort(lista, 0, n - 1, c, pivote_aleatorio(1000 + semilla))
    total += c.n
media = total / 200
armonico = sum(1 / k for k in range(1, n + 1))
esperada = 2 * (n + 1) * armonico - 4 * n
print(round(esperada), abs(media - esperada) / esperada < 0.02)   # => 10986 True
```

Hace más comparaciones que mergesort y aun así suele ganarle en tiempo: su bucle interno es mínimo, no copia nada a otro array y trabaja *in situ*, con menos memoria y menos caché.

### Claves repetidas y la partición de Hoare

Lomuto tiene otro peor caso menos conocido: **muchas claves iguales**. Si todos los elementos son iguales, ninguno es menor que el pivote, el lado izquierdo se queda vacío y vuelve el coste cuadrático, aunque el pivote sea aleatorio.

```python
iguales = [7] * 500
c = Contador()
quicksort(iguales, 0, 499, c, pivote_aleatorio(1))
print(c.n)   # => 124750
```

Una columna con pocos valores distintos (estados de un pedido, códigos de país) es exactamente esto. La partición original de Hoare lo evita: dos índices avanzan desde los extremos hacia el centro, el izquierdo se para en un elemento que no es menor que el pivote, el derecho en uno que no es mayor, y se intercambian. Con claves iguales, los dos se paran en cada elemento y se cruzan **en el medio**: reparto equilibrado. Además hace menos intercambios que Lomuto, aunque su código es más delicado.

La otra solución clásica es la partición **en tres** de Dijkstra (menores, iguales y mayores), que deja los iguales fuera de las dos llamadas recursivas; el ejercicio 2 la pide.

!!! nota "Entradas hechas a propósito"
    Cualquier regla **determinista** para elegir el pivote, mediana de tres incluida, tiene entradas que la llevan al caso cuadrático. Douglas McIlroy publicó en 1999 «A Killer Adversary for Quicksort», un programa que construye esa entrada sobre la marcha para casi cualquier quicksort. Si tu servicio ordena datos que controla un usuario, es el mismo problema que los ataques por colisiones a las tablas hash (capítulo 7): un atacante puede convertir tu O(n log n) en O(n²). Las defensas son las mismas que en ese capítulo: aleatorizar, o tener un plan B con peor caso garantizado, que es lo que hace introsort.

## Heapsort: ordenar con un montículo

El tercer algoritmo usa una estructura que el capítulo 15 explica a fondo: el **montículo binario** (*heap*). Aquí basta con lo justo. Un montículo de máximos es un árbol binario guardado en un array, sin punteros: los hijos de la posición `i` están en `2i + 1` y `2i + 2`, y cada padre es mayor o igual que sus hijos. Por eso **el máximo está siempre en la posición 0**. La operación clave, **hundir**, recoloca un elemento que puede ser menor que sus hijos intercambiándolo con el mayor de ellos hasta que deja de serlo, y cuesta como mucho la altura del árbol, unos log₂ n pasos.

Heapsort tiene dos fases. Primero convierte la lista en un montículo hundiendo cada nodo interno, de abajo arriba (el capítulo 15 demuestra que esta fase cuesta solo O(n)). Después, n − 1 veces: intercambia el máximo, en la posición 0, con el último elemento de la zona de montículo, encoge esa zona en uno y hunde la nueva raíz. El máximo queda al final y la zona ordenada crece por la derecha, en la misma lista.

```python
def hundir(a, lo, i, n, c):
    """Hunde la posición i del montículo que ocupa a[lo:lo+n] (posiciones relativas a lo)."""
    while True:
        hijo = 2 * i + 1
        if hijo >= n:
            return
        if hijo + 1 < n and c.menor(a[lo + hijo], a[lo + hijo + 1]):
            hijo += 1                                    # el mayor de los dos hijos
        if not c.menor(a[lo + i], a[lo + hijo]):
            return                                       # el padre ya es mayor o igual
        a[lo + i], a[lo + hijo] = a[lo + hijo], a[lo + i]
        i = hijo

def heapsort(a, c, lo=0, hi=None):
    """Ordena a[lo:hi] en su sitio."""
    hi = len(a) if hi is None else hi
    n = hi - lo
    for i in range(n // 2 - 1, -1, -1):                  # fase 1: construir el montículo
        hundir(a, lo, i, n, c)
    for fin in range(n - 1, 0, -1):                      # fase 2: sacar el máximo n - 1 veces
        a[lo], a[lo + fin] = a[lo + fin], a[lo]
        hundir(a, lo, 0, fin, c)

lista = datos[:]
c = Contador()
heapsort(lista, c)
print(lista == sorted(datos), round(c.n / (1024 * 10), 2))   # => True 1.69
```

Heapsort garantiza O(n log n) en el peor caso y trabaja *in situ*, con memoria extra O(1): nada de lo que pedía mergesort ni del peor caso de quicksort. ¿Por qué no se usa siempre? Por tres razones:

- **Más comparaciones**: unas 2 por nivel al hundir (con qué hijo seguir y si seguir), del orden de 2n log₂ n en total; aquí, 1,69 veces n log₂ n.
- **Mala localidad**: hundir salta de `i` a `2i + 1`, cada vez más lejos en el array. Con un array grande, cada salto es un fallo de caché (capítulo 3), justo lo contrario que la fusión secuencial de mergesort o los barridos de quicksort.
- **No es estable** y **no es adaptativo**: con datos ya ordenados hace el mismo trabajo, porque la primera fase destruye ese orden.

Su papel en la práctica es ser el plan B garantizado, y la base de las colas de prioridad y del «dame los k mayores» (capítulo 15), que es lo que hace el *top-N heapsort* de PostgreSQL con un `ORDER BY … LIMIT`.

## Introsort: lo mejor de cada uno

Ninguno de los tres gana en todo, así que las bibliotecas los combinan. **Introsort** (David Musser, 1997) empieza como quicksort, vigila la profundidad de la recursión y, si pasa de un límite proporcional a log n (señal de que los pivotes están saliendo mal), cambia a heapsort en ese tramo. Los tramos pequeños los termina con inserción, que con pocos elementos gana a todos por su bucle mínimo (capítulo 10). Resultado: la velocidad de quicksort en el caso normal y O(n log n) garantizado.

Es lo que hace `std::sort` en la biblioteca de C++ de GCC (libstdc++). En las cabeceras de GCC 16 (`bits/stl_algo.h`) se ve tal cual: `__introsort_loop` con un límite de profundidad de `2 * __lg(n)`, el cambio a `__partial_sort` (un heapsort) al agotarlo, el pivote por mediana de tres (`__move_median_to_first`, entre el segundo, el del medio y el último), una partición al estilo de Hoare, y una pasada final de inserción para los tramos de hasta `_S_threshold = 16` elementos. PostgreSQL, según su `EXPLAIN` (capítulo 13 de *Bases de datos relacionales por dentro*), usa quicksort para lo que cabe en `work_mem`.

El ejercicio 1 te pide comprobar qué pasa con el pivote del medio, y el 2, construir la partición en tres; con esas piezas y el `heapsort` de arriba tienes todo lo necesario para escribir un introsort de juguete.

## Cómo ordena CPython: Timsort

`list.sort` y `sorted` no usan nada de lo anterior tal cual. Desde Python 2.3 usan **Timsort**, que Tim Peters describe en `Objects/listsort.txt` como «un mergesort natural, adaptativo y estable». La apuesta de fondo, en sus palabras, es que las listas reales casi siempre traen **orden parcial aprovechable**: registros añadidos al final de una lista ordenada, la concatenación de resultados ya ordenados, datos que vienen de una base de datos con `ORDER BY`. Lo que es **garantía del lenguaje** es poco: que la ordenación es estable y que basta con `__lt__`. Todo lo demás es detalle de CPython y ha cambiado entre versiones.

### Runs: el orden que ya traen los datos

El bucle principal recorre la lista **una sola vez**, de izquierda a derecha, buscando **runs**: tramos que ya están en orden. Un run es ascendente (no decreciente) o descendente; los descendentes se invierten en su sitio. Hasta la 3.12 tenían que ser estrictamente descendentes, porque invertir un tramo con iguales rompería la estabilidad; desde la 3.13 también valen los no crecientes, con un truco que invierte antes los grupos de iguales.

Si un run natural es más corto que un mínimo llamado **minrun**, se alarga hasta ese tamaño con **inserción binaria**: una inserción que busca el sitio con búsqueda binaria (capítulo 9). Sigue moviendo O(n²) elementos, pero en CPython mover un elemento es copiar un puntero y comparar es carísimo, así que ahorrar comparaciones compensa en tramos de pocas decenas. Con datos al azar, casi todos los runs acaban midiendo exactamente minrun.

Cada run encontrado se apila y, según una regla, se fusiona con los anteriores. La fusión siempre es entre runs **vecinos**, para no romper la estabilidad.

### Cuánto mide minrun: un cambio de la 3.15

Si la lista tiene menos de 64 elementos (`MAX_MINRUN`), minrun es la lista entera. Si no, interesa que las fusiones salgan **equilibradas**: un número de runs que sea potencia de dos, todos de la misma longitud. Hasta la 3.14, `merge_compute_minrun()` elige un único minrun entre 32 y 64 tal que n / minrun sea una potencia de dos o un poco menos (toma los 6 bits altos de n y suma 1 si queda algún bit a 1 por debajo). En 2025, Stefan Pochmann propuso dejar que el minrun **varíe un poco de un run al siguiente** para repartir el sobrante; es lo que hace `minrun_next()` desde la 3.15. Las dos reglas, copiadas del fuente:

```python
def runs_314(n):
    """Longitudes de los runs con datos al azar, regla de merge_compute_minrun() (3.14)."""
    m, r = n, 0
    while m >= 64:
        r |= m & 1
        m >>= 1
    minrun, salida = m + r, []
    while n > 0:
        salida.append(min(minrun, n))
        n -= salida[-1]
    return salida

def runs_315(n):
    """La misma lista con la regla de minrun_next() (3.15)."""
    e = 0
    while (n >> e) >= 64:
        e += 1
    mascara, actual, salida = (1 << e) - 1, 0, []
    while sum(salida) < n:
        actual += n
        salida.append(actual >> e)    # suma n en cada run y divide entre 2**e
        actual &= mascara             # se queda con el sobrante para el siguiente
    return salida

print(runs_314(315))   # => [40, 40, 40, 40, 40, 40, 40, 35]
print(runs_315(315))   # => [39, 39, 40, 39, 39, 40, 39, 40]
print(len(runs_314(32769)), len(runs_315(32769)), sorted(set(runs_315(32769))))   # => 993 1024 [32, 33]
```

Son los ejemplos de `listsort.txt`: con 315 elementos, la regla antigua deja un run final más corto y la nueva reparte 39 y 40 de forma que, en todos los niveles del árbol, las dos mitades de cada fusión difieren como mucho en uno. Con 32 769 elementos (2¹⁵ + 1), la antigua produce 993 runs, que ni siquiera es potencia de dos; la nueva, 1 024. Es la diferencia que viste en el capítulo 10 al contar comparaciones con 1 000 elementos al azar: 8 674 en la 3.14 y 8 646 en la 3.15.

### Powersort: cuándo fusionar

Con runs naturales de longitudes muy distintas, el orden de las fusiones importa: fusionar primero los pequeños cuesta menos que arrastrar el grande en cada fusión. Pero el algoritmo no puede esperar a conocer todos los runs (gastaría memoria y perdería la ventaja de fusionar mientras los datos siguen en caché), así que decide sobre la marcha. La regla original de Timsort, inspirada en Fibonacci, era difícil de razonar y, según `listsort.txt`, unos investigadores descubrieron al intentar una demostración formal que no conservaba los invariantes que prometía. Desde la **3.11** (el cambio es de septiembre de 2021, bpo-34561), CPython usa la política **powersort** de Ian Munro y Sebastian Wild. A cada frontera entre dos runs vecinos le calcula una **potencia**: la profundidad que tendría esa frontera en un árbol de fusiones ideal, calculada a partir de dónde caen los puntos medios de los dos runs dentro de la lista, como fracciones de su longitud total (la función `powerloop()`). Al llegar un run nuevo, se calcula la potencia de la frontera con el anterior, y se fusionan los runs de la pila mientras la frontera guardada tenga **más** potencia (sea más profunda) que la nueva. Las potencias de la pila quedan estrictamente decrecientes.

```python
def potencia(s1, n1, n2, n):
    """powerloop() de listobject.c: profundidad de la frontera entre dos runs vecinos
    que empiezan en s1 y miden n1 y n2, en una lista de n elementos."""
    resultado, a = 0, 2 * s1 + n1         # el doble de los dos puntos medios
    b = a + n1 + n2
    while True:
        resultado += 1
        if a >= n:                         # el siguiente bit de a/n y de b/n vale 1 en los dos
            a, b = a - n, b - n
        elif b >= n:                       # primer bit distinto: esa es la profundidad
            return resultado
        a, b = a << 1, b << 1

runs = runs_315(315)
inicios = [sum(runs[:k]) for k in range(len(runs))]
print([potencia(inicios[k], runs[k], runs[k + 1], 315) for k in range(len(runs) - 1)])   # => [3, 2, 3, 1, 3, 2, 3]
```

![Árbol de fusiones de 315 elementos al azar en CPython 3.15, como cajas apiladas con anchura proporcional a su longitud. Arriba, los ocho runs, en azul: 39, 39, 40, 39, 39, 40, 39 y 40, con la potencia de cada frontera escrita encima: 3, 2, 3, 1, 3, 2, 3. Fusión 1: cuatro cajas de 78, 79, 79 y 79, cada una bajo dos runs. Fusión 2: dos cajas de 157 y 158. Fusión 3: una caja de 315. Las fronteras de potencia 3 se fusionan primero, luego las de potencia 2 y al final la de potencia 1, que es la raíz del árbol.](figures/11-timsort-runs.svg "Powersort fusiona primero las fronteras más profundas: con la regla de la 3.15 el árbol queda perfectamente equilibrado")

Con runs iguales, las potencias reproducen el árbol equilibrado perfecto; con runs desiguales, el árbol se deforma para fusionar antes los pequeños. Según `listsort.txt`, no es siempre óptima (eso exigiría conocer todos los runs), pero se acerca muchísimo.

### Fusionar con poca memoria y al galope

Fusionar dos runs A y B necesita memoria temporal, pero solo `min(len(A), len(B))`: se copia el más corto aparte y se fusiona sobre el hueco que deja (`merge_lo` si A es el corto, `merge_hi`, de derecha a izquierda, si lo es B). Antes, dos búsquedas recortan el trabajo: dónde iría `B[0]` dentro de A (lo que hay antes ya está en su sitio) y dónde iría `A[-1]` dentro de B (lo que hay después, también).

Y la fusión vigila de qué run sale cada elemento. Si uno de los dos gana `MIN_GALLOP` = 7 veces seguidas, cambia al **modo galope**: en lugar de comparar de uno en uno, busca dónde va el siguiente elemento del otro run con la búsqueda exponencial del capítulo 9 (posiciones 1, 3, 7, 15…, y luego binaria) y copia el bloque entero de una vez. Si el galope no compensa, `min_gallop` sube y cuesta más volver a entrar; si compensa, baja. Con datos al azar casi nunca galopa; con datos «a bloques», encuentra cada bloque en O(log n) comparaciones en lugar de O(n).

Contando comparaciones se ve todo esto en acción:

```python
class Contado:
    comparaciones = 0
    __slots__ = ("v",)

    def __init__(self, v):
        self.v = v

    def __lt__(self, otro):
        Contado.comparaciones += 1
        return self.v < otro.v

def comparaciones_sorted(valores):
    Contado.comparaciones = 0
    sorted(map(Contado, valores))
    return Contado.comparaciones

g = random.Random(4)
al_azar = list(range(10_000))
g.shuffle(al_azar)
dos_runs = sorted(g.sample(range(10**6), 5000)) + sorted(g.sample(range(10**6), 5000))
bloques = list(range(5000, 10_000)) + list(range(5000))
casi = list(range(10_000)) + [g.randrange(10_000) for _ in range(10)]
print(comparaciones_sorted(al_azar) > 115_000)    # => True
print(comparaciones_sorted(dos_runs) < 21_000)    # => True
print(comparaciones_sorted(bloques) < 10_100)     # => True
print(comparaciones_sorted(casi) < 10_300)        # => True
```

Con 10 000 elementos al azar, unas 120 000 comparaciones (la cota del capítulo 10 es 118 459). La concatenación de dos listas ordenadas, unas 2n: encontrar los dos runs y una fusión. Los dos bloques intercambiados, unas 10 030: recorrer los dos runs y, al fusionar, las búsquedas previas descubren que B entero va antes que A. Y una lista ordenada con diez elementos sueltos al final, unas 10 220: poco más de n. Es el caso de la API que concatena los resultados ya ordenados de varias fuentes y los vuelve a ordenar: con Timsort, ese `sorted` final cuesta casi lo mismo que recorrer la lista.

### Más detalles del fuente

- **Comparaciones especializadas** (desde la 3.7). Antes de ordenar, `list_sort_impl` recorre la lista comprobando si todas las claves son del mismo tipo. Si son `int` «compactos» (de un solo dígito interno de 30 bits), `float`, `str` de un byte por carácter (latin-1) o tuplas cuyo primer elemento cumple lo mismo, usa una comparación específica (`unsafe_long_compare`, `unsafe_float_compare`, `unsafe_latin_compare`, `unsafe_tuple_compare`) en lugar de la genérica `PyObject_RichCompareBool`, que resuelve los tipos en cada llamada. Un solo elemento distinto lo desactiva: en la máquina del autor, ordenar un millón de `float` al azar cuesta unos 117 ms y la misma lista con un `int` al final, unos 170 ms; un millón de `str` ASCII, 164 ms, y con una sola cadena con «€», 249 ms. Si ordenas millones de valores numéricos que vienen de un JSON con enteros y decimales mezclados, convertirlos todos a `float` antes acelera la ordenación.
- **La clave se calcula una vez por elemento**, no por comparación (capítulo 8 de *Python por dentro*): se guarda en un array aparte que se reordena junto a la lista.
- **Durante la ordenación, la lista está vacía.** `list_sort_impl` la vacía al empezar, para que una función clave o un `__lt__` que la modifiquen no corrompan la memoria que se está ordenando; si al terminar alguien la ha tocado, lanza `ValueError`:

```python
vigilada = [3, 1, 2]
vistas = []
vigilada.sort(key=lambda x: vistas.append(len(vigilada)) or x)
print(vistas, vigilada)   # => [0, 0, 0] [1, 2, 3]
try:
    vigilada.sort(key=lambda x: vigilada.append(x) or x)
except ValueError as e:
    print(e)   # => list modified during sort
```

## Medir: los tres frente a `sorted`

En la máquina del autor (CPython 3.14; la mejor de cinco repeticiones con `timeit`, con la máquina cargada por otros procesos, así que valen los cocientes), ordenando 100 000 enteros al azar con las versiones de este capítulo sin contador (quicksort con pivote aleatorio y recursión por el lado pequeño):

```text
mergesort (Python)     113 ms
quicksort (Python)      85 ms
heapsort (Python)      147 ms
sorted                  10 ms
```

El orden entre los tres es el esperado: quicksort el más rápido, heapsort el más lento. Pero `sorted` les gana por un factor de 10, porque es C: el intérprete no ejecuta un bytecode por cada comparación ni por cada movimiento (capítulo 1 de *Python por dentro*). Nunca escribas tu propia ordenación en Python para ir más rápido. Escríbela para entenderla, o cuando necesites algo que `sorted` no hace (ordenar fuera de memoria, parar a la mitad, contar inversiones).

Y la adaptatividad de Timsort, con un millón de enteros:

```text
al azar                    130 ms
ya ordenada                3,4 ms
al revés                   3,8 ms
ordenada + 10 al final     3,4 ms
```

Casi cuarenta veces menos con datos que ya traen orden. Ningún algoritmo de los anteriores lo consigue.

## Resumen

- Mergesort parte por la mitad y fusiona: log₂ n niveles de como mucho n comparaciones, n log₂ n en el peor caso, estable, con memoria extra O(n) y acceso secuencial (la base de la ordenación externa).
- Quicksort parte alrededor de un pivote y no combina. De media, unas 1,39 n log₂ n comparaciones (2(n + 1)Hₙ − 4n exactas con pivote aleatorio), *in situ* y rápido en C. Su peor caso es n(n − 1)/2: con el último como pivote, aparece con datos ya ordenados; con Lomuto, también con claves iguales. Se evita con pivote aleatorio o mediana de tres, partición de Hoare o en tres, y recursión por el lado pequeño.
- Heapsort usa un montículo de máximos: O(n log n) garantizado y memoria O(1), pero unas 2n log₂ n comparaciones, mala localidad, ni estable ni adaptativo. Es el plan B (capítulo 15).
- Introsort (el `std::sort` de libstdc++) empieza con quicksort, cambia a heapsort si la recursión pasa de 2 log₂ n y termina los tramos de hasta 16 elementos con inserción.
- CPython usa Timsort: busca runs (los descendentes los invierte), alarga los cortos con inserción binaria hasta minrun, fusiona vecinos con memoria `min(A, B)` y galopa cuando un run gana 7 veces seguidas. Desde la 3.11 decide las fusiones con powersort; en la 3.15, minrun varía entre runs para que todas las fusiones queden equilibradas.
- Con datos al azar, `sorted` se queda cerca de la cota log₂(n!); con datos parcialmente ordenados, baja hasta n − 1. Las comparaciones especializadas por tipo se pierden con un solo elemento de otro tipo.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Con el último elemento como pivote, quicksort es cuadrático con una lista ya ordenada. ¿Y con una lista al revés? ¿Y si eliges como pivote el elemento del medio?</summary>

Al revés, el último elemento es el **menor**: el lado izquierdo queda vacío y el derecho tiene n − 1 elementos. Pero Lomuto deja esos n − 1 elementos en un orden concreto: el primer intercambio coloca el pivote (el menor) en la posición 0 y manda el que estaba allí (el mayor) al final, así que el siguiente pivote es otra vez un extremo. Sale también n(n − 1)/2:

```python
c = Contador()
quicksort(list(range(499, -1, -1)), 0, 499, c)
print(c.n)   # => 124750
```

Con el pivote del medio, una lista ordenada o al revés se parte justo por la mitad y sale n log₂ n. Pero el problema solo se mueve: hay entradas (las que suben y luego bajan, o las del adversario de McIlroy) que llevan también ese pivote a un extremo. Cualquier regla fija tiene su entrada mala; el pivote aleatorio hace que ninguna entrada concreta lo sea, y solo un plan B como el de introsort lo garantiza.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un quicksort con partición en tres (menores, iguales y mayores que el pivote) y comprueba que ordena 500 claves iguales con un número lineal de comparaciones.</summary>

La partición de Dijkstra (la «bandera holandesa») mantiene cuatro zonas: `a[lo:lt]` menores, `a[lt:i]` iguales, `a[i:gt+1]` por mirar y `a[gt+1:hi+1]` mayores. Cada elemento por mirar se compara con el pivote y va a su zona:

```python
def quicksort3(a, lo, hi, c, azar):
    if lo >= hi:
        return
    pivote = a[azar.randint(lo, hi)]
    lt, i, gt = lo, lo, hi
    while i <= gt:
        if c.menor(a[i], pivote):
            a[lt], a[i] = a[i], a[lt]
            lt += 1
            i += 1
        elif c.menor(pivote, a[i]):
            a[i], a[gt] = a[gt], a[i]
            gt -= 1                  # no avanza i: el que llega de gt está sin mirar
        else:
            i += 1
    quicksort3(a, lo, lt - 1, c, azar)
    quicksort3(a, gt + 1, hi, c, azar)

c = Contador()
quicksort3(iguales := [7] * 500, 0, 499, c, random.Random(1))
print(c.n)   # => 1000
pocos = [random.Random(2).randrange(5) for _ in range(2000)]
c = Contador()
quicksort3(pocos, 0, len(pocos) - 1, c, random.Random(3))
print(pocos == sorted(pocos), c.n < 2 * 2000 * 5)   # => True True
```

Con todas las claves iguales, cada elemento se compara dos veces con el pivote (no es menor, no es mayor) y la zona de iguales se queda fuera de las llamadas recursivas: 1 000 comparaciones y una sola partición. Con 2 000 claves de solo 5 valores distintos, hace como mucho 5 particiones útiles de profundidad: el coste es O(n · k) con k valores distintos, en lugar de O(n log n). Es la versión que conviene cuando se ordena por una columna con pocos valores.
</details>

<details class="ej" markdown="1">
<summary>3. Una API recibe de tres microservicios listas de eventos ya ordenadas por fecha y tiene que devolverlas mezcladas en orden. ¿Es mala idea concatenarlas y llamar a <code>sorted</code>? ¿Cuándo usarías <code>heapq.merge</code>?</summary>

No es mala idea: Timsort encuentra los tres runs (unas n comparaciones) y los fusiona en dos niveles, así que el coste es de unas pocas comparaciones por elemento, no n log₂ n. Contándolo:

```python
gen = random.Random(9)
fuentes = [sorted(gen.sample(range(10**6), 3000)) for _ in range(3)]
n_total = 9000
print(comparaciones_sorted(fuentes[0] + fuentes[1] + fuentes[2]) < 3 * n_total)   # => True
print(round(n_total * math.log2(n_total)))                                        # => 118221
```

Menos de 27 000 comparaciones frente a las unas 118 000 de ordenar desde cero. `heapq.merge` (un montículo con la cabeza de cada lista, capítulo 15) hace un número de comparaciones parecido, pero es **perezoso**: devuelve un iterador y no necesita tener las tres listas enteras en memoria, así que puede leer de tres cursores de base de datos o tres ficheros y empezar a responder antes de terminar. Para unas miles de filas, `sorted` es más sencillo y, al estar en C, más rápido; para resultados grandes o en *streaming* (capítulo 14 de *Python por dentro*), `heapq.merge`.
</details>
