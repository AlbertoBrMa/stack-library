# Ordenar sin comparar y seleccionar

El capítulo 10 demostró que ordenar comparando cuesta al menos log₂(n!) ≈ n log₂ n comparaciones en el peor caso. La demostración tenía una condición: el algoritmo solo obtiene información preguntando «¿es a menor que b?». Si las claves son enteros pequeños, o cadenas, o números repartidos de forma conocida, puedes hacer algo que una comparación no hace: **usar la clave como índice** de un array. Cada consulta de ese tipo te dice en qué casilla va el elemento, no un simple sí o no, y la cota deja de aplicarse. Es lo que hacen *counting sort*, *radix sort* y *bucket sort*, que ordenan en tiempo lineal con datos de la forma adecuada.

La segunda mitad del capítulo cambia de pregunta. Muchas veces no necesitas la lista ordenada, sino un solo elemento de ella: la mediana, el percentil 95 de las latencias de tu API, el décimo más caro. Ordenar para eso es pagar n log n por algo que se puede hacer en O(n). Verás **quickselect**, que lo consigue de media, y la **mediana de medianas**, que lo garantiza siempre, con una de las demostraciones más elegantes del libro.

Las funciones de este capítulo cuentan sus operaciones con el mismo contador del capítulo 11:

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

## Counting sort: contar en lugar de comparar

Supón que ordenas las notas de un examen, enteros de 0 a 10, de diez mil alumnos. Solo hay once valores posibles. En lugar de comparar alumnos entre sí, puedes **contar** cuántos tienen cada nota y luego escribir los resultados en orden: tantos ceros como haya, luego tantos unos… Si solo te interesan los valores, ya está. Si ordenas registros completos (el alumno con su nota) y quieres que la ordenación sea **estable** (capítulo 10), hace falta un paso más: saber dónde **empieza** cada valor en la salida. El primer 0 va en la posición 0; el primer 1, justo después del último 0; y en general, el primer elemento con clave v va en la posición que dice cuántos elementos tienen clave menor que v. Eso son **sumas acumuladas** de las cuentas.

```python
def counting_sort(a, k, clave=lambda x: x):
    """Ordena de forma estable elementos cuya clave es un entero de 0 a k - 1."""
    cuenta = [0] * k
    for x in a:                                   # 1. contar: n pasos
        cuenta[clave(x)] += 1
    inicio, total = [0] * k, 0
    for v in range(k):                            # 2. sumas acumuladas: k pasos
        inicio[v], total = total, total + cuenta[v]
    salida = [None] * len(a)
    for x in a:                                   # 3. colocar, en el orden de entrada: n pasos
        salida[inicio[clave(x)]] = x
        inicio[clave(x)] += 1
    return salida

print(counting_sort([2, 5, 3, 0, 2, 3, 0, 3], 6))   # => [0, 0, 2, 2, 3, 3, 3, 5]
```

![Counting sort de la lista 2, 5, 3, 0, 2, 3, 0, 3 con claves de 0 a 5, en cuatro filas. Entrada: los ocho valores. Cuenta, en amarillo, con índices de 0 a 5 que son las claves: 2, 0, 2, 3, 0, 1 (hay dos ceros, ningún uno, dos doses, tres treses, ningún cuatro y un cinco). Inicio, en amarillo, con las sumas acumuladas: 0, 2, 2, 4, 7, 7 (los ceros empiezan en la posición 0, los doses en la 2, los treses en la 4 y el cinco en la 7). Salida, en azul, con índices de 0 a 7: 0, 0, 2, 2, 3, 3, 3, 5; cada elemento x de la entrada va a la posición inicio[x], que luego aumenta en uno.](figures/12-counting-sort.svg "Counting sort cuenta cada clave, calcula dónde empieza cada una y coloca los elementos en orden de llegada")

Ninguna línea compara dos elementos. El coste es n + k + n pasos: **O(n + k)**. Con k pequeño frente a n, es lineal. El tercer bucle recorre la entrada **en orden** y cada elemento ocupa la primera casilla libre de su clave, así que dos elementos con la misma clave salen en el orden en que entraron: es estable. Con registros:

```python
alumnos = [("lucía", 7), ("marcos", 5), ("ana", 7), ("pablo", 9), ("eva", 5)]
por_nota = counting_sort(alumnos, 11, clave=lambda al: al[1])
print([nombre for nombre, _ in por_nota])   # => ['marcos', 'eva', 'lucía', 'ana', 'pablo']
```

Lucía sigue antes que Ana y Marcos antes que Eva, como en la entrada.

El límite está en k. Ordenar mil números entre 0 y mil millones con counting sort exigiría un array de mil millones de contadores: varios GB para mil elementos. Counting sort sirve cuando el **rango** de las claves es comparable a n o menor: notas, edades, códigos de estado HTTP, días del mes, bytes. Para claves grandes hace falta la idea siguiente.

## Radix sort LSD: cifra a cifra, empezando por la menos significativa

Un número de seis cifras tiene un rango enorme, pero cada **cifra** solo tiene diez valores. *Radix sort* ordena por cifras, con una pasada de counting sort (k = 10) por cada una. La versión **LSD** (*least significant digit*) empieza por la cifra menos significativa, las unidades, y termina por la más significativa. Parece al revés, pero funciona por la estabilidad: cuando ordenas por decenas, los números con la misma decena conservan el orden que les dio la pasada de las unidades, así que quedan ordenados por sus dos últimas cifras; la pasada de las centenas los deja ordenados por las tres últimas, y así hasta el final.

```python
def radix_lsd(a, base=10):
    a, pasadas = list(a), 0
    mayor, peso = max(a, default=0), 1
    while mayor // peso > 0:
        a = counting_sort(a, base, clave=lambda x: (x // peso) % base)
        peso *= base
        pasadas += 1
    return a, pasadas

print(radix_lsd([170, 45, 75, 90, 802, 24, 2, 66]))   # => ([2, 24, 45, 66, 75, 90, 170, 802], 3)
```

![Radix sort LSD en base 10 de la lista 170, 45, 75, 90, 802, 24, 2, 66, en cuatro filas. Por unidades: 170, 90, 802, 2, 24, 45, 75, 66, cuyas cifras de las unidades son 0, 0, 2, 2, 4, 5, 5, 6. Por decenas: 802, 2, 24, 45, 66, 170, 75, 90, con decenas 0, 0, 2, 4, 6, 7, 7, 9; el 802 y el 2 tienen decena 0 y conservan el orden de la pasada anterior. Por centenas, en azul porque ya es el resultado: 2, 24, 45, 66, 75, 90, 170, 802, con centenas 0, 0, 0, 0, 0, 0, 1, 8.](figures/12-radix-lsd.svg "Cada pasada es estable: lo que empata en la cifra actual conserva el orden de las cifras anteriores")

La estabilidad no es un detalle: sin ella, radix LSD no ordena. Si cada pasada colocara los elementos de una misma clave en orden **inverso** (por ejemplo, rellenando cada grupo desde el final mientras recorres la entrada desde el principio), la pasada de las decenas desharía el trabajo de las unidades:

```python
def counting_inestable(a, k, clave):
    cuenta = [0] * k
    for x in a:
        cuenta[clave(x)] += 1
    fin, total = [0] * k, 0
    for v in range(k):
        total += cuenta[v]
        fin[v] = total                     # una posición después del último de cada clave
    salida = [None] * len(a)
    for x in a:                            # recorre hacia delante pero rellena hacia atrás
        fin[clave(x)] -= 1
        salida[fin[clave(x)]] = x
    return salida

datos = [21, 12, 22, 11]
por_unidades = counting_inestable(datos, 10, lambda x: x % 10)
print(counting_inestable(por_unidades, 10, lambda x: x // 10))   # => [12, 11, 22, 21]
```

### Cuánto cuesta y qué base elegir

Con d cifras en base b, radix LSD hace d pasadas de O(n + b): **O(d · (n + b))**. Para enteros de 32 bits, lo habitual en la práctica es trabajar con **bytes**: base 256 y 4 pasadas, con un array de cuentas de 256 casillas que cabe sobrado en la caché L1. Si los valores están acotados por una constante (32 o 64 bits), d es constante y el coste es lineal en n. No contradice la cota del capítulo 10: radix no compara, y además se aprovecha de que la clave tiene un **tamaño fijo**; con números de tamaño arbitrario, d crece con log del valor máximo.

Puedes contar los accesos que hace frente a las comparaciones de ordenar comparando:

```python
def pasos_radix(n, bits=32, base=256):
    pasadas = math.ceil(bits / math.log2(base))
    return pasadas * (2 * n + base)        # contar y colocar, más las sumas de cada pasada

n = 1_000_000
print(pasos_radix(n), round(math.lgamma(n + 1) / math.log(2)))   # => 8001024 18488885
```

Unos 8 millones de pasos sencillos frente a los más de 18 millones de comparaciones que necesita, como mínimo, cualquier ordenación por comparación. En C, la diferencia se nota. Este radix sort de enteros sin signo de 32 bits, con bytes como cifras y desplazamientos para sacarlos (capítulo 5 de *Cómo funciona un ordenador*), comprueba su resultado contra `qsort` de la biblioteca de C:

```c
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void radix_sort(uint32_t *a, uint32_t *tmp, size_t n) {
    for (int desplazamiento = 0; desplazamiento < 32; desplazamiento += 8) {
        size_t cuenta[256] = {0};
        for (size_t i = 0; i < n; i++)
            cuenta[(a[i] >> desplazamiento) & 0xFF]++;
        size_t total = 0;
        for (int v = 0; v < 256; v++) {          // cuenta[v] pasa a ser donde empieza v
            size_t c = cuenta[v];
            cuenta[v] = total;
            total += c;
        }
        for (size_t i = 0; i < n; i++)
            tmp[cuenta[(a[i] >> desplazamiento) & 0xFF]++] = a[i];
        uint32_t *t = a;                         // la salida es la entrada de la pasada siguiente
        a = tmp;
        tmp = t;
    }                                            // 4 pasadas: el resultado acaba en el array original
}

static int comparar(const void *x, const void *y) {
    uint32_t a = *(const uint32_t *)x, b = *(const uint32_t *)y;
    return (a > b) - (a < b);
}

int main(void) {
    enum { N = 100000 };
    static uint32_t a[N], b[N], tmp[N];
    uint64_t x = 88172645463325252u;             // xorshift: números pseudoaleatorios fijos
    for (size_t i = 0; i < N; i++) {
        x ^= x << 13; x ^= x >> 7; x ^= x << 17;
        a[i] = b[i] = (uint32_t)x;
    }
    radix_sort(a, tmp, N);
    qsort(b, N, sizeof b[0], comparar);
    printf("%s\n", memcmp(a, b, sizeof a) == 0 ? "igual que qsort" : "distinto");  // => igual que qsort
    printf("%u <= %u\n", a[0] <= a[1], a[N - 2] <= a[N - 1]);                      // => 1 <= 1
    return 0;
}
```

En la máquina del autor, con 10 millones de enteros al azar y `-O2` (GCC 16, la mejor de cinco repeticiones, con la máquina cargada), el radix sort tarda unos 40 ms y `qsort`, unos 930 ms: más de veinte veces más. Parte de la diferencia es injusta con `qsort`, que llama a la función de comparación a través de un puntero en cada una de sus comparaciones, del orden de 230 millones; un `std::sort` de C++, que la inyecta en el código, quedaría bastante más cerca. Pero el radix sort ni siquiera necesita comparar.

### Negativos, decimales y lo que no es un entero

Radix sort ordena **bits**: el orden de los bits tiene que coincidir con el de los valores. En complemento a dos (capítulo 2 de *Cómo funciona un ordenador*), los negativos tienen el bit alto a 1 y saldrían después de los positivos; se arregla invirtiendo ese bit. Con `float` IEEE 754 hay un truco parecido (invertir el bit de signo de los positivos y todos los bits de los negativos). Las cadenas de longitud fija ya son cifras de base 256; las de longitud variable piden la otra versión.

## Radix sort MSD: de la cifra más significativa, como un diccionario

La versión **MSD** (*most significant digit*) empieza por la izquierda: reparte los elementos en cubos según su primera cifra (o su primer carácter), y ordena cada cubo **por separado y recursivamente** según la siguiente. Es lo que haces al buscar en un diccionario de papel: primero la letra inicial, luego la segunda. Tiene dos ventajas sobre LSD con cadenas: maneja longitudes distintas sin rellenar, y solo mira los caracteres necesarios para distinguir. Si las cadenas difieren pronto, no lee el resto.

```python
def radix_msd(cadenas, d=0, leidos=None):
    """Ordena cadenas ASCII; leidos[0] cuenta los caracteres examinados."""
    leidos = [0] if leidos is None else leidos
    if len(cadenas) <= 1:
        return cadenas, leidos[0]
    terminadas = [s for s in cadenas if len(s) == d]        # las cortas van primero
    cubos = [[] for _ in range(128)]
    for s in cadenas:
        if len(s) > d:
            leidos[0] += 1
            cubos[ord(s[d])].append(s)
    salida = terminadas
    for cubo in cubos:
        salida += radix_msd(cubo, d + 1, leidos)[0]
    return salida, leidos[0]

palabras = ["casa", "cosa", "caso", "cama", "col", "ca", "zapato", "abeto"]
resultado, leidos = radix_msd(palabras)
print(resultado)   # => ['abeto', 'ca', 'cama', 'casa', 'caso', 'col', 'cosa', 'zapato']
print(leidos, sum(len(p) for p in palabras))   # => 21 32
```

Ha leído 21 de los 32 caracteres: «zapato» y «abeto» se quedan solos en su cubo tras su primera letra y ya no se mira nada más de ellas. Cuando hay muchas cadenas con prefijos largos en común (URLs del mismo dominio, rutas de ficheros), MSD sigue leyendo esos prefijos una y otra vez; es exactamente la estructura de un **trie** (capítulo 17), un árbol que guarda cada prefijo común una sola vez. El punto débil de MSD es la recursión sobre cubos pequeños y casi vacíos: 128 cubos (o 256) para ordenar tres cadenas es un despilfarro, y las implementaciones serias cambian a inserción por debajo de un tamaño, como hacía introsort en el capítulo 11.

Según las notas de PostgreSQL 19 que cita el capítulo 13 de *Bases de datos relacionales por dentro*, el ejecutor usa ahora *radix sort* en algunas ordenaciones en memoria, aunque `EXPLAIN` siga diciendo `quicksort`.

## Bucket sort: repartir y confiar en la distribución

*Bucket sort* (ordenación por cubos) sirve para valores repartidos de forma **uniforme** en un intervalo conocido, por ejemplo decimales en `[0, 1)`. Crea n cubos, uno por cada tramo de anchura 1/n, echa cada valor en su cubo, ordena cada cubo (con inserción, porque serán pequeños) y los concatena. Si los valores están bien repartidos, cada cubo tiene uno o dos elementos y el trabajo total es lineal.

```python
def bucket_sort(valores):
    n = len(valores)
    cubos = [[] for _ in range(n)]
    for v in valores:
        cubos[int(v * n)].append(v)         # el tramo [i/n, (i+1)/n) va al cubo i
    trabajo = sum(len(c) ** 2 for c in cubos)   # lo que cuesta ordenar cada cubo por inserción
    return [v for c in cubos for v in sorted(c)], trabajo

gen = random.Random(5)
uniformes = [gen.random() for _ in range(10_000)]
ordenados, trabajo = bucket_sort(uniformes)
print(ordenados == sorted(uniformes), round(trabajo / len(uniformes), 2))   # => True 2.0
```

¿Por qué sale casi exactamente 2? Ordenar un cubo de m elementos por inserción cuesta del orden de m², así que el trabajo es la suma de los cuadrados de los tamaños. Su esperanza (capítulo 10) se calcula sin enumerar nada. El tamaño de un cubo es la suma de n indicadores, uno por valor, que valen 1 con probabilidad 1/n (si el valor cae en ese cubo). Al elevar al cuadrado esa suma salen dos tipos de términos: los n cuadrados de cada indicador, que valen lo mismo que el indicador (1² = 1, 0² = 0), con esperanza n · 1/n = 1; y los n(n − 1) productos de dos indicadores distintos, que son 1 solo si los dos valores caen en el cubo, con probabilidad 1/n² cada uno, y suman n(n − 1)/n² = 1 − 1/n. En total, cada cubo cuesta de media 2 − 1/n, y los n cubos, 2n − 1: **lineal**.

La garantía depende de la distribución, y se rompe en cuanto deja de ser uniforme:

```python
sesgados = [gen.random() / 100 for _ in range(10_000)]   # todos en [0, 0,01)
print(round(bucket_sort(sesgados)[1] / len(sesgados), 2))   # => 100.96
```

Todos caen en el primer 1 % de los cubos, cada cubo ocupado recibe unos cien valores y el trabajo se multiplica por cincuenta. Con un solo cubo sería n² puro. Los datos reales rara vez son uniformes: las latencias de una API se concentran en pocos milisegundos y tienen una cola larga, los importes de los pedidos se amontonan en precios redondos. Si quieres usar cubos con datos así, los tramos tienen que seguir la distribución: escala logarítmica para las latencias, o los límites de un histograma, que es lo que hace el planificador de PostgreSQL con sus estadísticas (capítulo 11 de *Bases de datos relacionales por dentro*).

## Cuándo compensa en Python

Que un algoritmo sea lineal no lo hace más rápido que `sorted`, que es C y está muy afinado (capítulo 11). En la máquina del autor (CPython 3.14, la mejor de cinco repeticiones con `timeit`, con la máquina cargada: valen los cocientes), con un millón de enteros al azar entre 0 y 255:

```text
sorted                                    64 ms
counting sort estable (el de arriba)      47 ms
contar y escribir con extend              20 ms
```

Contar gana incluso en Python puro, porque solo hay un bucle sencillo por elemento frente a unas veinte comparaciones. La versión con `extend` (contar y luego escribir `[v] * cuenta[v]` para cada valor) es aún más rápida, pero solo sirve para ordenar **valores**, no registros por una clave. Con claves de 32 bits, en cambio, radix sort en Python necesitaría cuatro pasadas de bucles interpretados y perdería contra los 165 ms de `sorted`. La regla práctica: en Python, aprovecha un rango pequeño con un conteo (`collections.Counter` hace el primer paso por ti); para lo demás, `sorted`.

## Selección: el k-ésimo sin ordenarlo todo

El problema de **selección** es encontrar el elemento que ocuparía la posición k si la lista estuviera ordenada: el mínimo (k = 0), la mediana (k = n // 2), el percentil 95 (k ≈ 0,95 n). El mínimo cuesta n − 1 comparaciones (capítulo 10, ejercicio 1). ¿Y la mediana? Ordenar y elegir cuesta O(n log n), y es lo que hace la biblioteca estándar: `statistics.median` y `statistics.quantiles` empiezan con `data = sorted(data)` (está en `Lib/statistics.py`). Para k pequeño, un montículo de tamaño k da los k menores en O(n log k): es lo que hace `heapq.nsmallest` (capítulo 15), que según `Lib/heapq.py` usa `min` cuando k = 1 y `sorted` cuando k no es menor que el tamaño de la entrada. Pero la mediana tiene k = n/2 y ahí no ayuda.

### Quickselect: quicksort por un solo lado

Hoare la propuso junto a quicksort: parte la lista alrededor de un pivote (Lomuto, capítulo 11), que queda en su posición definitiva p. Si p es justo k, ya está; si k < p, el elemento buscado está a la izquierda, y si no, a la derecha. A diferencia de quicksort, **solo hay que seguir por un lado**.

```python
def quickselect(a, k, c, azar=None):
    a, lo, hi = list(a), 0, len(a) - 1
    while lo < hi:
        if azar:                                     # pivote aleatorio
            r = azar.randint(lo, hi)
            a[r], a[hi] = a[hi], a[r]
        pivote, i = a[hi], lo
        for j in range(lo, hi):                      # partición de Lomuto
            if c.menor(a[j], pivote):
                a[i], a[j] = a[j], a[i]
                i += 1
        a[i], a[hi] = a[hi], a[i]
        if k == i:
            return a[i]
        if k < i:
            hi = i - 1                               # solo el lado que contiene k
        else:
            lo = i + 1
    return a[lo]

n, total = 1001, 0
for semilla in range(100):
    lista = list(range(n))
    random.Random(semilla).shuffle(lista)
    c = Contador()
    assert quickselect(lista, n // 2, c, random.Random(500 + semilla)) == n // 2
    total += c.n
print(3.0 < total / 100 / n < 3.7)   # => True
```

Si el pivote cae cerca del medio, la primera partición cuesta n, la segunda n/2, la tercera n/4…: una **serie geométrica**, una suma en la que cada término es una fracción fija del anterior. n + n/2 + n/4 + … nunca llega a 2n: cada término cubre la mitad de lo que falta hasta 2n. Con pivotes al azar el reparto no es tan bueno, pero la esperanza sigue siendo lineal; para la mediana, el análisis clásico da unas 2(1 + ln 2) n ≈ 3,39 n comparaciones, que es lo que sale contando (entre 3 y 3,7 veces n en estas pruebas, según la suerte de los pivotes).

El peor caso es el de quicksort: con el último elemento como pivote y la lista ya ordenada, buscar el mínimo quita un solo elemento por partición.

```python
c = Contador()
quickselect(list(range(1000)), 0, c)
print(c.n)   # => 499500
```

¿Compensa en Python? Para el percentil 95 de un millón de latencias, en la máquina del autor, `sorted(latencias)[k]` tarda unos 116 ms; el `quickselect` de arriba sin contador, unos 68 ms; y `heapq.nlargest(50_000, latencias)[-1]`, unos 87 ms. Quickselect gana incluso siendo Python puro, porque hace unas pocas comparaciones por elemento y `sorted`, unas veinte. Con muchas menos latencias, `sorted` vuelve a ganar por estar en C.

## La mediana de medianas: lineal garantizado

¿Se puede encontrar la mediana en O(n) **en el peor caso**, sin depender de la suerte? Durante años no se supo. En 1973, Blum, Floyd, Pratt, Rivest y Tarjan publicaron que sí, con un pivote construido para que nunca sea malo:

1. Parte la lista en grupos de 5 y saca la mediana de cada grupo (ordenar 5 elementos cuesta una cantidad fija de comparaciones).
2. Calcula, **recursivamente**, la mediana de esas n/5 medianas. Ese es el pivote.
3. Parte la lista alrededor del pivote y sigue, recursivamente, por el lado que contiene k.

¿Por qué es un buen pivote? Coloca los grupos en columnas, cada una ordenada de arriba abajo, y ordena las columnas por su mediana:

![Cuadrícula de 35 valores en 7 grupos de 5, uno por columna, de g1 a g7. Cada columna está ordenada de arriba (el menor) abajo (el mayor) y las columnas están ordenadas por su mediana, que está en la fila central: 35, 54, 62, 68, 73, 77 y 81. La mediana de las medianas, 68, está en la columna g4 y es el pivote, en azul oscuro. En azul claro, las 12 casillas de las filas 1 a 3 de las columnas g1 a g4: todas son menores o iguales que el pivote, porque cada una es menor o igual que la mediana de su columna, que es menor o igual que 68. En amarillo, las 12 casillas de las filas 3 a 5 de las columnas g4 a g7: todas son mayores o iguales que el pivote. El resto de casillas, en blanco, pueden estar a cualquier lado.](figures/12-median-of-medians.svg "La mitad de las columnas tiene al menos tres elementos menores o iguales que el pivote")

Las columnas de la izquierda tienen la mediana menor o igual que el pivote, y en cada una de ellas hay tres elementos (la mediana y los dos de encima) menores o iguales que su mediana: por tanto, menores o iguales que el pivote. Eso es la mitad de las columnas, unas n/10, por 3: **al menos unos 3n/10 elementos** quedan seguro a la izquierda del pivote, y por simetría otros tantos a la derecha. Así que el lado por el que se sigue tiene como mucho unos **7n/10** elementos, haya los datos que haya.

Queda la cuenta. El coste cumple T(n) ≤ T(n/5) + T(7n/10) + c·n: la recursión para el pivote, la recursión por un lado y el trabajo lineal de agrupar y partir. Dibuja el árbol de recursión del capítulo 4: el primer nivel cuesta c·n; el segundo, c·(n/5 + 7n/10) = 0,9 · c·n; el tercero, 0,81 · c·n; cada nivel, un 90 % del anterior. Es otra serie geométrica: 1 + 0,9 + 0,81 + … no pasa de 10, así que T(n) ≤ 10 c·n. **Lineal**, en el peor caso. La clave es que 1/5 + 7/10 = 9/10 es menor que 1: los dos subproblemas juntos son más pequeños que el original.

```python
def insercion(a, c):
    a = list(a)
    for i in range(1, len(a)):
        x, j = a[i], i
        while j > 0 and c.menor(x, a[j - 1]):
            a[j] = a[j - 1]
            j -= 1
        a[j] = x
    return a

def mediana_de_medianas(a, k, c):
    if len(a) <= 5:
        return insercion(a, c)[k]
    grupos = [a[i:i + 5] for i in range(0, len(a), 5)]
    medianas = [insercion(g, c)[len(g) // 2] for g in grupos]
    pivote = mediana_de_medianas(medianas, len(medianas) // 2, c)
    menores = [x for x in a if c.menor(x, pivote)]
    mayores = [x for x in a if c.menor(pivote, x)]
    iguales = len(a) - len(menores) - len(mayores)
    if k < len(menores):
        return mediana_de_medianas(menores, k, c)
    if k < len(menores) + iguales:
        return pivote
    return mediana_de_medianas(mayores, k - len(menores) - iguales, c)

proporciones = []
for n in (1000, 10_000, 100_000):
    lista = list(range(n))
    random.Random(1).shuffle(lista)
    c = Contador()
    assert mediana_de_medianas(lista, n // 2, c) == n // 2
    proporciones.append(round(c.n / n, 1))
print(proporciones)   # => [10.5, 11.3, 11.5]
c = Contador()
print(mediana_de_medianas(list(range(1000)), 0, c), round(c.n / 1000, 1))   # => 0 8.4
```

Las comparaciones por elemento se mantienen acotadas, unas 11, cuando n se multiplica por cien, y la lista ya ordenada, que hundía a quickselect, ya no es un problema. Pero son tres veces más que las de quickselect con pivote aleatorio (y esta versión es generosa: compara cada elemento dos veces con el pivote). Por eso casi nadie la usa tal cual. Se usa como **plan B**, igual que heapsort en introsort: `std::nth_element` de la biblioteca de C++ de GCC (`__introselect` en `bits/stl_algo.h`) hace quickselect con mediana de tres y, si la profundidad pasa de 2 log₂ n, cambia, no a la mediana de medianas, sino a una selección con montículo (`__heap_select`), que garantiza O(n log n). La mediana de medianas es sobre todo la prueba de que lineal en el peor caso es posible, y una idea (garantizar una fracción fija de descarte en cada paso) que reaparece en otros algoritmos.

## Resumen

- La cota n log n solo afecta a quien compara. Usar la clave como índice da más información por paso y permite ordenar en tiempo lineal con claves de la forma adecuada.
- Counting sort cuenta cada clave, calcula con sumas acumuladas dónde empieza cada una y coloca los elementos en orden de entrada: O(n + k) y estable. Sirve si el rango k es comparable a n o menor.
- Radix sort LSD hace una pasada estable de counting sort por cifra, de la menos significativa a la más: O(d · (n + b)). Sin estabilidad no funciona. Con bytes y enteros de 32 bits, 4 pasadas; en C, unas veinte veces más rápido que `qsort` con 10 millones de enteros.
- Radix MSD reparte por la primera cifra o carácter y recursa en cada cubo: maneja cadenas de longitud variable y solo lee los prefijos necesarios (la idea del trie, capítulo 17).
- Bucket sort es lineal de media con datos uniformes (cada cubo cuesta de media 2 − 1/n), y degenera hasta n² con datos sesgados.
- Seleccionar el k-ésimo no exige ordenar. `statistics.median` ordena; `heapq.nsmallest` usa un montículo; quickselect parte y sigue por un solo lado: unas 3,4 n comparaciones de media para la mediana y n(n − 1)/2 en el peor caso.
- La mediana de medianas (grupos de 5) descarta siempre al menos 3n/10 elementos: T(n) ≤ T(n/5) + T(7n/10) + cn es lineal porque 1/5 + 7/10 < 1. Es lenta en la práctica; las bibliotecas usan quickselect con un plan B.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué la mediana de medianas usa grupos de 5 y no de 3? Haz la cuenta de cuántos elementos descarta con grupos de 3 y qué recurrencia sale.</summary>

Con grupos de 3, la mitad de los grupos tiene la mediana menor o igual que el pivote, y en cada uno de ellos hay **dos** elementos (la mediana y el de encima) menores o iguales que el pivote: 2 · (n/3)/2 = n/3. El lado por el que se sigue puede tener hasta 2n/3 elementos, y la recursión para el pivote trabaja sobre n/3 medianas:

T(n) ≤ T(n/3) + T(2n/3) + c·n

Ahora 1/3 + 2/3 = 1: en el árbol de recursión, cada nivel cuesta lo mismo que el anterior, c·n, y hay del orden de log n niveles. Sale O(n log n), no lineal. Con grupos de 5, 1/5 + 7/10 = 0,9 y cada nivel cuesta un 10 % menos que el anterior; con grupos de 7, 1/7 + 5/7 = 6/7, también funciona pero cada grupo cuesta más de ordenar. El 5 es el grupo más pequeño con el que la suma baja de 1.
</details>

<details class="ej" markdown="1">
<summary>2. Tienes una lista de eventos con un campo <code>dia_semana</code> (0 a 6) y una marca de tiempo. Ordénalos por día de la semana y, dentro de cada día, por marca de tiempo, en O(n) si ya vienen ordenados por marca de tiempo.</summary>

Si ya vienen ordenados por marca de tiempo, basta una sola pasada **estable** de counting sort por día (k = 7): dentro de cada día se conserva el orden de llegada, que es el de la marca de tiempo. Es el mismo principio que las dos pasadas del ejercicio 3 del capítulo 10, y el que hace funcionar radix LSD.

```python
eventos = [(100, 3), (105, 1), (110, 3), (120, 0), (130, 1), (140, 6)]   # (marca, día), por marca
por_dia = counting_sort(eventos, 7, clave=lambda e: e[1])
print(por_dia)   # => [(120, 0), (105, 1), (130, 1), (100, 3), (110, 3), (140, 6)]
print(por_dia == sorted(eventos, key=lambda e: (e[1], e[0])))   # => True
```

El coste es n + 7 + n pasos. Si no vinieran ordenados por marca de tiempo, harías antes esa ordenación (con `sorted`, O(n log n), o con un radix sort sobre la marca de tiempo) y la estabilidad de la segunda pasada haría el resto.
</details>

<details class="ej" markdown="1">
<summary>3. Un panel de monitorización calcula cada minuto el percentil 99 de las latencias de los últimos cinco minutos (unas 300 000 mediciones, en milisegundos enteros entre 0 y 30 000). ¿Qué método usarías y por qué?</summary>

Las latencias son enteros en un rango pequeño comparado con n: 30 001 valores posibles para 300 000 mediciones. Eso pide un conteo, no una ordenación. Con un array de 30 001 contadores, el percentil sale recorriendo las cuentas acumuladas hasta pasar del 99 %:

```python
def percentil_por_conteo(latencias, p, maximo):
    cuenta = [0] * (maximo + 1)
    for ms in latencias:
        cuenta[ms] += 1
    objetivo, acumulado = math.ceil(p / 100 * len(latencias)), 0
    for ms, veces in enumerate(cuenta):
        acumulado += veces
        if acumulado >= objetivo:
            return ms

lat = [int(random.Random(8).lognormvariate(4, 0.8)) for _ in range(1000)]
k = math.ceil(0.99 * len(lat)) - 1
print(percentil_por_conteo(lat, 99, max(lat)) == sorted(lat)[k])   # => True
```

Es O(n + k) y, sobre todo, **incremental**: si mantienes un array de cuentas por cada minuto, la ventana de cinco minutos es la suma de cinco arrays, y al avanzar un minuto restas el más antiguo y sumas el nuevo, sin volver a mirar las 300 000 mediciones. Es la idea de los histogramas de las herramientas de métricas (los histogramas clásicos de Prometheus cuentan en cubos de límites fijos y estiman el percentil a partir de ellos con `histogram_quantile`), y la razón por la que no guardan cada medición. Quickselect también sería lineal, pero tendría que tener todas las mediciones en memoria y empezar de cero cada minuto. Si el rango no estuviera acotado o la precisión importara menos, entrarían las estructuras aproximadas del capítulo 27.
</details>
