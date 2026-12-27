# El coste real

La notación O se queda con lo que crece y tira todo lo demás: las constantes, los términos pequeños y la máquina. Es justo lo que hace falta para saber si un algoritmo escala, y justo lo que impide saber cuál es más rápido con tus datos. Dos algoritmos Θ(n) pueden diferir en un factor de treinta. Uno Θ(n²) puede ganar a uno Θ(n log n) hasta los cincuenta elementos, y por eso el `list.sort` de CPython ordena los tramos cortos con un algoritmo cuadrático. Una búsqueda lineal le gana a una binaria en arrays pequeños, aunque haga diez veces más comparaciones.

En este capítulo vas a ver de dónde salen esas diferencias (las constantes del intérprete, la caché y la predicción de saltos, que *Cómo funciona un ordenador* explica en sus capítulos 11, 12 y 19) y, sobre todo, cómo **medir** sin engañarte. Aquí se fijan las convenciones de medida que sigue el resto del libro.

## Lo que la O se calla: las constantes

La ordenación por inserción es Θ(n²) y mergesort es Θ(n log n): para listas grandes no hay discusión. Pero ¿y para listas pequeñas? Cuenta primero las comparaciones de las dos, tal como se presentarán en los capítulos 10 y 11:

```python
import random

def insercion(xs):
    a, comparaciones = list(xs), 0
    for i in range(1, len(a)):
        x, j = a[i], i - 1
        while j >= 0:
            comparaciones += 1
            if a[j] <= x:
                break
            a[j + 1] = a[j]
            j -= 1
        a[j + 1] = x
    return a, comparaciones

def mezcla(xs):
    if len(xs) <= 1:
        return list(xs), 0
    medio = len(xs) // 2
    izq, ci = mezcla(xs[:medio])
    der, cd = mezcla(xs[medio:])
    res, i, j, comparaciones = [], 0, 0, ci + cd
    while i < len(izq) and j < len(der):
        comparaciones += 1
        if izq[i] <= der[j]:
            res.append(izq[i])
            i += 1
        else:
            res.append(der[j])
            j += 1
    res += izq[i:] + der[j:]
    return res, comparaciones

azar = random.Random(3)
muestras = {n: [azar.random() for _ in range(n)] for n in (8, 16, 32, 64, 128, 256, 1024)}
print([insercion(d)[1] for d in muestras.values()])  # => [17, 66, 252, 1155, 4207, 16621, 262629]
print([mezcla(d)[1] for d in muestras.values()])  # => [16, 48, 124, 305, 732, 1734, 8951]
```

Mergesort compara menos casi desde el principio: con 16 elementos, 48 frente a 66; con 64, cuatro veces menos. Si el coste fueran las comparaciones, mergesort ganaría siempre. Ahora el reloj, con esas mismas funciones (la mejor de siete repeticiones con `timeit`, en la máquina del autor, CPython 3.14):

```text
     n   inserción     mezcla   inserción / mezcla
     8      0,9 µs     3,0 µs   0,29
    16      2,8 µs     7,1 µs   0,39
    32      9,9 µs    16,0 µs   0,62
    64       46 µs      36 µs   1,29
   128      170 µs      80 µs   2,12
   256      673 µs     174 µs   3,87
  1024    11821 µs     863 µs  13,70
```

Hasta unos 50 elementos gana la inserción, aunque haga más comparaciones. La razón está en lo que la O no cuenta: cada llamada de `mezcla` crea listas nuevas (`xs[:medio]`, `res`, `izq[i:] + der[j:]`), y en Python una llamada a función y una lista nueva cuestan tanto como varias comparaciones. La inserción no crea nada: mueve elementos dentro de una sola lista. Con `n` pequeño, la constante de mergesort pesa más que su ventaja asintótica; a partir del cruce, la ventaja crece sin límite (a 1024 elementos ya es ×14).

![Gráfica con los dos ejes logarítmicos: en horizontal, el número de elementos, de 8 a 1024; en vertical, el tiempo por ordenación, de 0,5 µs a 20 000 µs. Dos curvas medidas: la inserción, en amarillo, empieza por debajo (0,9 µs con 8 elementos) pero con más pendiente, y la mezcla, en azul, empieza por encima (3 µs) con menos pendiente. Se cruzan entre 32 y 64 elementos, marcado como «cruce, unos 50». Con 1024 elementos, la inserción tarda 11 821 µs y la mezcla 863.](figures/03-insertion-vs-merge.svg "La inserción gana hasta unos 50 elementos; después, mergesort se aleja sin límite")

Este cruce no es una curiosidad: es como trabajan las bibliotecas. El `list.sort` de CPython (Timsort, capítulo 11) ordena cualquier lista de menos de 64 elementos con **inserción binaria**, una variante que busca el hueco con búsqueda binaria, y para listas mayores la usa para formar tramos de entre 32 y 64 elementos antes de fusionarlos. Está documentado en `Objects/listsort.txt` y en la constante `MAX_MINRUN = 64` de `Objects/listobject.c`, en 3.14 y en 3.15. Las ordenaciones de C++ y de Rust hacen algo parecido con sus umbrales. Es un detalle de implementación de CPython, no una garantía del lenguaje, pero la idea es universal: **los algoritmos asintóticamente mejores suelen ser peores para tamaños pequeños, y los buenos programas cambian de algoritmo según el tamaño**.

Una nota sobre el umbral: el texto de CPython explica que en su caso las comparaciones son «extraordinariamente caras» comparadas con mover datos (mover un elemento es copiar un puntero; comparar dos objetos de Python exige averiguar sus tipos y buscar el código que los compara), y por eso usan búsqueda binaria dentro de la inserción. En C, con enteros, la cuenta sería otra. Las constantes dependen del lenguaje y de los datos, y por eso hay que medirlas.

## Cómo se mide el tiempo en este libro

Medir es fácil de hacer mal. Estas son las reglas que siguen todas las medidas del libro, y las que deberías seguir tú.

**1. Repetir y quedarse con el mínimo.** Un programa tarda lo que tarda su trabajo **más** las interrupciones: otros procesos, el sistema operativo, la CPU cambiando de frecuencia. Esas interrupciones solo pueden sumar tiempo, nunca restarlo, así que la ejecución más rápida es la más fiel al coste del código. La propia documentación de `timeit` lo dice: con `repeat`, el mínimo es probablemente el único número que interesa, y el resto de la lista se mira con sentido común, no con estadística.

```python
import timeit

def medir(funcion, *, veces, repeticiones=7):
    """Segundos por llamada: la mejor de `repeticiones` tandas de `veces` llamadas."""
    return min(timeit.repeat(funcion, number=veces, repeat=repeticiones)) / veces

datos = muestras[256]
t_insercion = medir(lambda: insercion(datos), veces=50)
t_mezcla = medir(lambda: mezcla(datos), veces=50)
print(t_insercion > t_mezcla)  # => True
```

`timeit` usa `time.perf_counter`, el reloj de más resolución, y desactiva el recolector de basura mientras mide, para que una recolección no caiga justo en medio. Que una función tarde menos de lo que mide el reloj no es problema: cada tanda ejecuta la función `veces` veces y se divide.

**2. Calentar.** La primera ejecución de algo suele ser más lenta: los datos y el código todavía no están en la caché, la memoria se acaba de reservar, la CPU puede estar a baja frecuencia. Veinte ordenaciones seguidas de 10 000 números con `sorted`, cada una cronometrada con `perf_counter`:

```text
869 689 697 680 683 676 692 679 675 678 678 674 675 676 676 679 677 693 678 679   (µs)
```

La primera tarda un 28 % más que las demás. Con una sola medida, habrías medido el arranque. `timeit.repeat` y el mínimo lo resuelven solos.

**3. Dar cocientes, no cifras absolutas.** Que la inserción de 256 elementos tarde 673 µs en esta máquina no le sirve a nadie; que sea casi cuatro veces más lenta que mergesort, sí, porque eso se mantiene aproximadamente en otras máquinas. Las medidas de este libro se hicieron con otros procesos trabajando a la vez: las cifras se dan con dos o tres dígitos y lo que importa son los cocientes y los órdenes de magnitud.

**4. Medir lo que importa, con datos realistas.** Datos ordenados, al azar o con muchos repetidos pueden dar resultados opuestos (capítulos 10 y 11). Y un tamaño que quepa en la caché no dice nada de uno que no quepa: la sección siguiente lo mide.

**5. Excepción: algoritmos aleatorios.** Si el algoritmo toma decisiones al azar (como la selección rápida de más abajo), el mínimo elegiría la ejecución con más suerte. Ahí se da la **media** de varias ejecuciones con semillas distintas, y se dice.

En C hay tres reglas más, porque el compilador es listo:

- **Compilar con optimización** (`-O2`): sin ella mides un programa que nadie usaría (el capítulo 19 de *Cómo funciona un ordenador* lo enseña: un `if` que con `-O0` costaba cuatro veces más desaparecía con `-O1`).
- **Usar el resultado.** Si el programa no usa lo que calcula, el compilador puede borrar el cálculo entero y medirás cero. Los programas del libro suman el resultado en una variable y la imprimen (o comprueban un valor imposible).
- **Un reloj monótono**: `clock_gettime(CLOCK_MONOTONIC, …)`, que no salta si el sistema ajusta la hora.

Y una regla para no medir de más: **antes de cronometrar, cuenta**. El recuento dice cómo escala; el cronómetro, cuánto pesan las constantes. Si el recuento ya dice que un algoritmo es cuadrático y el otro lineal, para tamaños grandes no hace falta medir nada.

## La memoria: el mismo Θ(n), cuarenta veces más lento

El modelo RAM del capítulo 2 supone que leer cualquier posición de memoria cuesta lo mismo. No es así: el procesador tiene una jerarquía de cachés (capítulos 11 y 12 de *Cómo funciona un ordenador*) y un dato cercano a otro que acabas de leer llega mucho antes que uno lejano. Para un algoritmo, eso significa que **el orden en que visita los datos** cambia el tiempo aunque no cambie el número de operaciones.

Este programa en C suma todos los elementos de un array de `n` enteros de tres formas, todas Θ(n) con exactamente el mismo número de lecturas:

- **en orden**: `a[0]`, `a[1]`, `a[2]`…;
- **al azar**: siguiendo una permutación aleatoria de los índices, guardada en otro array;
- **encadenados**: también al azar, pero cada elemento guarda el índice del siguiente, de modo que no se sabe qué leer hasta haber leído lo anterior. Es lo que pasa al recorrer una lista enlazada o al bajar por un árbol.

```c
// cc: -O2
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

static double ahora(void) {                 // segundos, con un reloj que no salta
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + t.tv_nsec / 1e9;
}

static unsigned long long estado = 42;
static unsigned long long aleatorio(void) { // xorshift64: rápido y reproducible
    estado ^= estado << 13;
    estado ^= estado >> 7;
    estado ^= estado << 17;
    return estado;
}

static void barajar(int *v, long n) {       // Fisher-Yates
    for (long i = n - 1; i > 0; i--) {
        long j = (long)(aleatorio() % (unsigned long long)(i + 1));
        int t = v[i]; v[i] = v[j]; v[j] = t;
    }
}

static long long sumar(const int *a, const int *orden, long n) {
    long long s = 0;
    for (long i = 0; i < n; i++) s += a[orden[i]];   // accesos independientes
    return s;
}

static long long perseguir(const int *a, long pasos) {
    int x = 0;
    for (long p = 0; p < pasos; p++) x = a[x];        // cada acceso espera al anterior
    return x;
}

#define PASOS (1L << 24)
#define REPETICIONES 3

static double ns_sumando(const int *a, const int *orden, long n, long long *total) {
    double mejor = 1e30;
    for (int r = 0; r < REPETICIONES; r++) {
        double t0 = ahora();
        for (long hecho = 0; hecho < PASOS; hecho += n) *total += sumar(a, orden, n);
        double t = (ahora() - t0) / PASOS * 1e9;
        if (t < mejor) mejor = t;
    }
    return mejor;
}

int main(void) {
    long long total = 0;
    printf("     tamaño    en orden    al azar  encadenados  (ns por acceso)\n");
    for (int k = 12; k <= 24; k += 2) {
        long n = 1L << k;
        int *a = malloc(n * sizeof(int));
        int *orden = malloc(n * sizeof(int));
        for (long i = 0; i < n; i++) { a[i] = 1; orden[i] = (int)i; }
        double seguido = ns_sumando(a, orden, n, &total);
        barajar(orden, n);
        double azar = ns_sumando(a, orden, n, &total);
        for (long i = 0; i < n; i++) a[orden[i]] = orden[(i + 1) % n];   // un solo ciclo
        double cadena = 1e30;
        for (int r = 0; r < REPETICIONES; r++) {
            double t0 = ahora();
            total += perseguir(a, PASOS);
            double t = (ahora() - t0) / PASOS * 1e9;
            if (t < cadena) cadena = t;
        }
        printf("%8ld KiB  %8.2f  %9.2f  %11.2f\n", n * 4 / 1024, seguido, azar, cadena);
        free(a);
        free(orden);
    }
    if (total == 42) printf("imposible\n");   // usar el resultado: que no se borre el cálculo
    return 0;
}
```

Lo nuevo de C, por si vienes de Python: `malloc` reserva memoria y `free` la devuelve (capítulo 10 de *Sistemas operativos*); `1L << k` es 2ᵏ como entero largo; `static` delante de una función la hace privada del fichero. El barajado de **Fisher-Yates** recorre el array de atrás adelante intercambiando cada posición con una anterior elegida al azar: produce todas las permutaciones con la misma probabilidad y es lo que hace `random.shuffle` en Python. La última línea antes de medir los encadenados convierte la permutación en un ciclo: el elemento `orden[i]` guarda el índice `orden[i + 1]`, así que seguir los índices visita todo el array en orden aleatorio antes de volver al principio.

En la máquina del autor (Ryzen 7 7800X3D, GCC 16 con `-O2`, el mejor de tres):

```text
     tamaño    en orden    al azar  encadenados  (ns por acceso)
      16 KiB      0.35       0.35         1.20
      64 KiB      0.35       0.36         2.60
     256 KiB      0.34       0.41         3.57
    1024 KiB      0.35       0.65         6.77
    4096 KiB      0.35       0.66        10.47
   16384 KiB      0.35       0.70        11.98
   65536 KiB      0.55       1.37        13.03
```

![Gráfica con los dos ejes logarítmicos: en horizontal, el tamaño del array, de 16 KiB a 64 MiB; en vertical, los nanosegundos por acceso, de 0,2 a 20. Tres series medidas. «En orden», en tinta, casi plana en 0,35 ns, que sube a 0,55 en 64 MiB. «Al azar», en azul, en 0,35 ns hasta 64 KiB, unos 0,65 desde 1 MiB y 1,37 en 64 MiB. «Encadenados», en amarillo, sube por escalones: 1,2 ns en 16 KiB, 2,6 en 64 KiB, 3,6 en 256 KiB, 6,8 en 1 MiB, 10,5 en 4 MiB y unos 13 ns en 16 y 64 MiB. Unas líneas verticales discontinuas marcan los tamaños de la L1 (32 KiB) y la L2 (1 MiB) de esta máquina, y un rótulo en la esquina indica que la L3, de 96 MiB, queda más allá del borde derecho.](figures/03-memory-access.svg "El mismo número de lecturas: en orden, al azar y encadenadas")

Tres lecciones:

1. **En orden, el tamaño apenas importa.** Leer seguido es lo que mejor hacen las cachés (traen líneas de 64 bytes, 16 enteros de golpe) y el *prefetcher*, que ve el patrón y pide las líneas siguientes antes de que hagan falta.
2. **Al azar pero independientes, la CPU solapa los fallos.** Como cada dirección se conoce sin esperar a la lectura anterior (está en `orden`), el procesador lanza muchas lecturas a la vez y su latencia se solapa. Solo se pierde un factor de dos a cuatro.
3. **Encadenados, cada fallo se paga entero.** Hasta no tener `a[x]` no se sabe cuál es el siguiente `x`: no hay nada que solapar. El tiempo por acceso sube por escalones, uno por nivel de caché, y con 64 MiB es **cuarenta veces** el de la lectura en orden, con el mismo Θ(n).

Con 64 MiB, los datos todavía caben en la L3 de este procesador, que es inusualmente grande (96 MiB). En una máquina con una L3 de 32 MiB, el último escalón llegaría a la memoria principal, y en *Cómo funciona un ordenador* (capítulo 11) un acceso encadenado a la DRAM costaba 73 ns en esta misma máquina, con un array que no cabía en la caché.

¿Qué tiene que ver con los algoritmos? Mucho. Las listas enlazadas, los árboles binarios y los grafos con nodos sueltos en memoria hacen accesos **encadenados**; los arrays y las tablas hash de direccionamiento abierto, accesos **en orden** o **independientes**. Por eso, en el resto del libro, verás que la lista enlazada pierde casi siempre contra el array dinámico (capítulo 6), que los árboles para disco agrupan muchas claves por nodo (capítulo 16) y que dos algoritmos con el mismo coste asintótico pueden diferir en un orden de magnitud.

## Los saltos: cuando comparar menos cuesta más

La otra gran fuente de constantes es la **predicción de saltos** (capítulo 19 de *Cómo funciona un ordenador*): el procesador adivina hacia dónde irá cada `if` y sigue trabajando por ese camino; si falla, tira el trabajo hecho y pierde más de veinte ciclos. Un `if` predecible es casi gratis; uno que sale al azar, caro.

Eso afecta de lleno a la búsqueda binaria (capítulo 9), el ejemplo de manual de algoritmo Θ(log n). En cada paso compara con el elemento del medio y decide si sigue por la izquierda o por la derecha: con datos al azar, esa decisión es una moneda al aire y el predictor falla la mitad de las veces. La búsqueda lineal hace muchas más comparaciones, pero su `if` («¿he llegado ya?») dice «no» siempre menos una vez.

Primero, el recuento. Buscar la posición del primer elemento mayor o igual que `x` en una lista ordenada de `n` elementos:

```python
def lineal_contando(a, x):
    comparaciones = 0
    for i, valor in enumerate(a):
        comparaciones += 1
        if valor >= x:
            return i, comparaciones
    return len(a), comparaciones

def binaria_contando(a, x):
    lo, hi, comparaciones = 0, len(a), 0
    while lo < hi:
        medio = (lo + hi) // 2
        comparaciones += 1
        if a[medio] < x:
            lo = medio + 1
        else:
            hi = medio
    return lo, comparaciones

def medias(n):
    a = list(range(0, 2 * n, 2))                       # n pares ordenados
    consultas = range(2 * n)
    assert all(lineal_contando(a, x)[0] == binaria_contando(a, x)[0] for x in consultas)
    lin = sum(lineal_contando(a, x)[1] for x in consultas) / len(consultas)
    bina = sum(binaria_contando(a, x)[1] for x in consultas) / len(consultas)
    return round(lin, 1), round(bina, 1)

print(medias(16), medias(256), medias(4096))  # => (9.0, 4.1) (129.0, 8.0) (2049.0, 12.0)
```

(El `assert` comprueba que las dos devuelven la misma posición; las medias son sobre todas las consultas de 0 a `2n - 1`.) La lineal hace de media unas `n/2` comparaciones; la binaria, unas `log₂ n`. Con 256 elementos, 129 frente a 8: dieciséis veces más trabajo para la lineal. Ahora en C, con tres versiones: la lineal, la binaria con su `if`, y una binaria **sin saltos** que elige la mitad con una operación aritmética (el compilador la convierte en la instrucción `cmov`, que elige entre dos valores sin saltar):

```c
// cc: -O2
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

static double ahora(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + t.tv_nsec / 1e9;
}

// Las tres devuelven la posición del primer elemento >= x (n si no hay ninguno).
static int lineal(const int *a, int n, int x) {
    int i = 0;
    while (i < n && a[i] < x) i++;
    return i;
}

static int binaria(const int *a, int n, int x) {
    int lo = 0, hi = n;
    while (lo < hi) {
        int medio = lo + (hi - lo) / 2;
        if (a[medio] < x) lo = medio + 1;
        else hi = medio;
    }
    return lo;
}

static int binaria_sin_saltos(const int *a, int n, int x) {
    const int *base = a;
    while (n > 1) {
        int mitad = n / 2;
        base = (base[mitad - 1] < x) ? base + mitad : base;   // se compila a cmov
        n -= mitad;
    }
    return (int)(base - a) + (n == 1 && *base < x);
}

typedef int (*busqueda)(const int *, int, int);
#define Q (1 << 20)

static double ns(busqueda f, const int *a, int n, const int *consultas, int distintas) {
    double mejor = 1e30;
    long total = 0;
    for (int r = 0; r < 5; r++) {
        double t0 = ahora();
        for (int q = 0; q < Q; q++) total += f(a, n, consultas[q % distintas]);
        double t = (ahora() - t0) / Q * 1e9;
        if (t < mejor) mejor = t;
    }
    if (total == -1) printf("imposible\n");
    return mejor;
}

int main(void) {
    static int a[4096];
    int *consultas = malloc(Q * sizeof(int));
    srand(42);
    printf("     n   lineal  binaria  sin saltos  (ns por búsqueda)\n");
    for (int n = 8; n <= 4096; n *= 2) {
        for (int i = 0; i < n; i++) a[i] = 2 * i;               // ordenado
        for (int q = 0; q < Q; q++) consultas[q] = rand() % (2 * n);
        printf("%6d %8.1f %8.1f %11.1f\n", n, ns(lineal, a, n, consultas, Q),
               ns(binaria, a, n, consultas, Q), ns(binaria_sin_saltos, a, n, consultas, Q));
    }
    printf("binaria, n = 1024, las mismas 4096 consultas una y otra vez: %.1f ns\n",
           ns(binaria, a, 1024, consultas, 4096));
    free(consultas);
    return 0;
}
```

`typedef int (*busqueda)(…)` define un tipo «puntero a función» para pasar las tres búsquedas a la misma función de medida. La binaria sin saltos mantiene un puntero `base` al principio del tramo que queda y un tamaño `n`; en cada vuelta, si el último elemento de la primera mitad es menor que `x`, avanza `base` a la segunda mitad. No hay `if` que predecir: siempre hace las mismas `⌈log₂ n⌉` vueltas. Resultados (GCC 16, `-O2`; un millón de consultas al azar, distintas, la mejor de cinco):

```text
     n   lineal  binaria  sin saltos  (ns por búsqueda)
     8      7.4     11.0         2.1
    16      8.6     14.2         2.6
    32     10.4     17.5         3.2
    64     13.6     20.9         3.8
   128     20.0     24.2         4.4
   256     33.1     27.3         5.0
   512     58.8     30.8         5.6
  1024    110.4     34.4         6.3
  2048    213.2     38.0         7.0
  4096    418.4     41.1         7.7
binaria, n = 1024, las mismas 4096 consultas una y otra vez: 7.4 ns
```

![Gráfica con los dos ejes logarítmicos: en horizontal, el número de elementos, de 8 a 4096; en vertical, los nanosegundos por búsqueda, de 1 a 500. La búsqueda lineal, en amarillo, empieza en 7,4 ns y sube como una recta de pendiente 1 hasta 418 ns. La binaria con saltos, en tinta, empieza en 11 ns y sube despacio hasta 41. Las dos se cruzan entre 128 y 256 elementos. La binaria sin saltos, en azul, va siempre por debajo: de 2,1 a 7,7 ns.](figures/03-search-crossover.svg "Búsqueda lineal, binaria y binaria sin saltos: el cruce está en unos doscientos elementos")

Lo que se ve:

- **La lineal gana a la binaria con saltos hasta unos 200 elementos**, aunque con 128 elementos haga 64 comparaciones de media frente a 7. Cada paso de la binaria cuesta unos 3,5 ns, casi todo por los fallos de predicción (la mitad de sus `if` fallan, y cada fallo tira el trabajo adelantado); cada paso de la lineal, una fracción de nanosegundo, porque su salto acierta siempre hasta el último. Con Clang 23, que optimiza mejor el bucle lineal, el cruce se va a unos 400 elementos.
- **La binaria sin saltos gana a las dos en todos los tamaños**: hace las mismas comparaciones que la binaria, pero sin apostar. Es Θ(log n) con una constante cinco veces menor.
- **La última línea es una trampa de medida.** Con las mismas 4096 consultas repetidas, la binaria con saltos baja de 34 a 7 ns: el predictor de esta CPU, que mira la historia de los saltos anteriores, ha **memorizado** la secuencia. Un *benchmark* que repite unas pocas entradas mide una situación que en producción no existe. Por eso las consultas del programa son un millón, todas generadas al azar.

Por eso, en código que busca muchísimas veces en arrays pequeños, recorrerlos linealmente es una elección razonable y no un descuido, y la búsqueda binaria sin saltos es una técnica conocida para los grandes. El capítulo 9 vuelve sobre la búsqueda binaria y sus errores típicos.

## Por qué un Θ(n) puede perder ante un Θ(n log n)

Juntando todo: si un algoritmo cuesta `c₁ · n` y otro `c₂ · n log₂ n`, el primero gana cuando `c₁ · n < c₂ · n · log₂ n`, es decir, cuando `log₂ n > c₁/c₂`, o sea, cuando `n > 2^(c₁/c₂)`. Si la constante del lineal es diez veces la del otro, el cruce está en `n = 2¹⁰ ≈ 1000`; si es veinte veces, en `2²⁰ ≈ un millón`; si es cuarenta, en `2⁴⁰`, un tamaño que no verás nunca. **Como el logaritmo crece tan despacio, una diferencia de constantes moderada basta para que el algoritmo asintóticamente peor gane en todos los tamaños reales.**

En Python ese factor está siempre a mano: el que separa el código en C de la biblioteca del código en Python puro. Un ejemplo con un problema real, la **mediana** (el valor que queda en medio al ordenar). La forma evidente es ordenar y mirar el centro, Θ(n log n); es lo que hace `statistics.median` en CPython (lo puedes leer en `Lib/statistics.py`: empieza con `data = sorted(data)`). Hay algoritmos Θ(n) de media, como la **selección rápida** (capítulo 12): elige un pivote al azar, separa los menores, los iguales y los mayores, y sigue solo por el grupo donde cae la posición buscada.

```python
class Num:
    """Un número que cuenta cuántas veces se le compara."""
    comparaciones = 0
    __slots__ = ("v",)

    def __init__(self, v):
        self.v = v

    def __lt__(self, otro):
        Num.comparaciones += 1
        return self.v < otro.v

    def __gt__(self, otro):
        Num.comparaciones += 1
        return self.v > otro.v

    def __eq__(self, otro):
        Num.comparaciones += 1
        return self.v == otro.v

def seleccion_rapida(datos, k, azar):
    """El elemento que ocuparía la posición k si se ordenaran los datos."""
    while True:
        pivote = azar.choice(datos)
        menores = [x for x in datos if x < pivote]
        iguales = [x for x in datos if x == pivote]
        if k < len(menores):
            datos = menores
        elif k < len(menores) + len(iguales):
            return pivote
        else:
            k -= len(menores) + len(iguales)
            datos = [x for x in datos if x > pivote]

def comparaciones(f, datos):
    Num.comparaciones = 0
    f([Num(x) for x in datos])
    return Num.comparaciones

azar = random.Random(4)
datos = [azar.random() for _ in range(10_000)]
mitad = len(datos) // 2
print(sorted(datos)[mitad] == seleccion_rapida(datos, mitad, random.Random(1)))  # => True
con_sorted = comparaciones(lambda d: sorted(d)[mitad], datos)
con_seleccion = comparaciones(lambda d: seleccion_rapida(d, mitad, random.Random(1)), datos)
print(con_seleccion)  # => 56001
print(119_000 < con_sorted < 121_000, con_sorted > 2 * con_seleccion)  # => True True
```

(`sorted` solo usa `<`; la selección rápida usa los tres operadores.) Con 10 000 números, la selección rápida hace 56 001 comparaciones y `sorted`, unas 120 000: más del doble. El número exacto de `sorted` es 120 137 con CPython 3.14 y 120 054 con 3.15, porque algún detalle interno de `list.sort` cambió entre versiones; por eso el ejemplo comprueba un intervalo. Es un buen recordatorio de la diferencia entre lo que garantiza el lenguaje (que `sorted` ordena, y de forma estable) y lo que es un detalle de CPython (cuántas comparaciones hace para conseguirlo). Y sin embargo, cronometrando las dos con números normales (la mejor de siete para `sorted`, y la **media** de siete para la selección rápida, porque es aleatoria):

```text
        n     sorted    selección rápida   cociente
      100    0,002 ms     0,012 ms           6,4
    1.000    0,026 ms     0,106 ms           4,0
   10.000    0,69 ms      0,99 ms            1,4
  100.000    9,3 ms       10,5 ms            1,1
1.000.000    116 ms       107 ms             0,9
```

`sorted` gana hasta cerca del millón de elementos. Cada comparación de `sorted` ocurre dentro de un bucle en C, y además CPython detecta que todos los elementos son `float` y los compara con una función especializada que se salta la maquinaria general (`unsafe_float_compare` en `Objects/listobject.c`; hay otras para `int` pequeños y cadenas latinas). Cada comparación de la selección rápida es una vuelta de una lista por comprensión en Python. El factor entre los dos tipos de comparación es tan grande que el `log n` de más tarda un millón de elementos en compensarlo. (También se ve que `sorted` se frena algo más de lo que dice su `log n` al crecer: con un millón de números, los objetos ya no caben en las cachés más cercanas.)

La conclusión práctica para Python: **usa los algoritmos de la biblioteca**, que están en C, antes que uno asintóticamente mejor escrito a mano, salvo que los datos sean enormes o el recuento diga que la diferencia asintótica es grande (Θ(n) frente a Θ(n²), no frente a Θ(n log n)). Y si la diferencia importa, mide.

## Qué hacer con todo esto

Ninguna de estas constantes invalida el capítulo 2: para tamaños grandes, el orden de crecimiento manda siempre, y un algoritmo cuadrático no se arregla con trucos de caché. Pero el orden en que conviene pensar es este:

1. **Primero el algoritmo**: cuenta operaciones y elige el orden de crecimiento adecuado para los tamaños que vas a tener (capítulos 1 y 2).
2. **Después los datos en memoria**: entre dos opciones con el mismo coste asintótico, la que recorre memoria contigua y en orden suele ganar, a veces por un orden de magnitud.
3. **Después las ramas y las constantes**: en código caliente, un `if` impredecible o una llamada de más se notan; en Python, pasar trabajo a funciones de la biblioteca escritas en C es lo que más rinde.
4. **Siempre, medir**: con las reglas de este capítulo, con datos realistas y sospechando de cualquier resultado demasiado bueno.

Y antes de optimizar nada, averigua **dónde** se va el tiempo con un perfilador (capítulo 22 de *Python por dentro*): lo normal es que un solo sitio concentre casi todo.

## Resumen

- La O esconde **constantes** que pueden ser enormes: la inserción, Θ(n²), gana a mergesort, Θ(n log n), hasta unos 50 elementos en Python. CPython ordena con inserción binaria los tramos de menos de 64 elementos (`MAX_MINRUN` en `listobject.c`).
- **Convenciones de medida del libro**: en Python, `timeit.repeat` y la mejor de varias tandas (la media, si el algoritmo es aleatorio); en C, `-O2`, `CLOCK_MONOTONIC`, el resultado usado y la mejor de varias repeticiones. Se dan cocientes y órdenes de magnitud, con la máquina dicha, porque se mide con otros procesos trabajando.
- La primera ejecución es más lenta (**calentamiento**); un *benchmark* que repite pocas entradas mide lo que el predictor y la caché han memorizado.
- **La memoria**: sumar un array en orden, al azar o encadenado es siempre Θ(n), pero los accesos encadenados fueron hasta **cuarenta veces** más lentos. Listas enlazadas y árboles pagan ese precio.
- **Los saltos**: la búsqueda lineal gana a la binaria con `if` hasta unos 200 elementos porque la binaria falla la mitad de sus predicciones; una binaria sin saltos gana a las dos.
- Un Θ(n) con constante `c₁` pierde ante un Θ(n log n) con constante `c₂` mientras `n < 2^(c₁/c₂)`. En Python, el factor entre C y Python puro basta: `sorted` gana a la selección rápida en Python hasta cerca del millón de elementos.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero mide así si una función es más rápida que otra: <code>t0 = time.time(); f(datos); print(time.time() - t0)</code>, una vez para cada una, con una lista de 100 elementos. Enumera todo lo que puede salir mal.</summary>

- **Una sola ejecución**: incluye el calentamiento (caché fría, memoria recién reservada) y cualquier interrupción del sistema. Hay que repetir y quedarse con el mínimo.
- **`time.time()`** es el reloj de pared: tiene menos resolución que `perf_counter` en algunos sistemas y puede saltar si se ajusta la hora. Para medir intervalos, `time.perf_counter()` (es lo que usa `timeit`).
- **Una función de 100 elementos tarda microsegundos**, del orden de la resolución del reloj y del coste de llamar al propio reloj. Hay que ejecutarla muchas veces seguidas y dividir.
- **100 elementos no dice nada de 100 000**: con tamaños pequeños mandan las constantes y puede ganar justo el algoritmo que pierde con datos reales (la inserción frente a mergesort de este capítulo).
- **Datos poco realistas**: si la lista está ordenada o tiene muchos repetidos, el resultado puede invertirse.
- **El recolector de basura** puede activarse durante una de las dos medidas y no en la otra; `timeit` lo desactiva mientras mide.

La versión correcta, en una línea por función:

```python
t_f = medir(lambda: insercion(muestras[64]), veces=200)
print(t_f > 0)  # => True
```

Y antes de medir: contar operaciones con los tamaños que de verdad va a haber.
</details>

<details class="ej" markdown="1">
<summary>2. Dos algoritmos para un mismo problema cuestan, medidos, <code>2·n</code> microsegundos y <code>0,05·n·log₂ n</code> microsegundos. ¿A partir de qué <code>n</code> gana el lineal? Compruébalo y explica qué pasa si el lineal se hace dos veces más rápido.</summary>

El lineal gana cuando `2n < 0,05 · n · log₂ n`, es decir, cuando `log₂ n > 2 / 0,05 = 40`: `n > 2⁴⁰`, más de un billón de elementos.

```python
import math

def cruce(c_lineal, c_nlogn):
    return 2 ** (c_lineal / c_nlogn)

print(f"{cruce(2, 0.05):.3g}")  # => 1.1e+12
print(f"{cruce(1, 0.05):.3g}")  # => 1.05e+06
print(2 * 10**6 < 0.05 * 10**6 * math.log2(10**6))  # => False
```

Si el lineal se hace dos veces más rápido (`c₁ = 1`), el cruce baja de `2⁴⁰` a `2²⁰`, un millón: **dividir la constante entre dos divide el exponente entre dos**, y el tamaño del cruce pasa de su valor a su raíz cuadrada. Por eso las constantes importan tanto cuando la diferencia asintótica es solo un logaritmo, y tan poco cuando es un factor `n` (de Θ(n²) a Θ(n), donde el cruce está en `n = c₁/c₂`, un número pequeño).
</details>

<details class="ej" markdown="1">
<summary>3. Tu API guarda en memoria 2 millones de productos como objetos en un diccionario por id, y un endpoint recorre una lista de 50 000 ids (en el orden en que llegan, al azar) para sumar sus precios. Otro equipo propone guardar los precios en un array de <code>float</code> indexado por posición y mantener un diccionario id → posición. ¿Qué cambia según este capítulo?</summary>

Con el diccionario de objetos, cada id cuesta varios accesos **encadenados**: la casilla de la tabla hash, el objeto producto, su diccionario de atributos (o su *slot*) y el objeto `float` del precio. Cada uno depende del anterior y, con 2 millones de productos dispersos por el *heap*, la mayoría son fallos de caché que no se solapan: el caso «encadenados» de la tabla, a la escala de la memoria principal.

Con el array de precios (por ejemplo, un `array.array("d")` o un array de NumPy), el precio está a un único acceso de su posición, en memoria contigua y sin objetos intermedios. El diccionario id → posición sigue costando un acceso a la tabla hash por id, pero los accesos a los precios pasan a ser **independientes** (se conoce la posición antes de leer) y cada uno trae 8 bytes útiles en lugar de un objeto entero.

Las dos opciones son Θ(m) para `m = 50.000` ids: el orden de crecimiento no cambia. Lo que cambia es la constante, y por lo visto en este capítulo puede ser un factor grande. ¿Cuánto? Hay que **medirlo** con datos de ese tamaño, con ids al azar y repitiendo, no con los 100 productos del entorno de desarrollo. Y si la suma se pide a menudo, la mejor opción puede ser otra: que la calcule la base de datos o mantenerla precalculada.
</details>
