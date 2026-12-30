# El producto de matrices por dentro

Entrenar una red neuronal o mover los vértices de un juego en 3D es, sobre todo, multiplicar matrices. En el capítulo 3 viste de dónde sale esa multiplicación (componer dos transformaciones). Este capítulo la abre por dentro. Primero, para entenderla: el mismo producto se lee de cuatro formas, y cada una explica una parte del libro (la LU, el rango, la SVD). Segundo, por algo práctico que sorprende: con exactamente las mismas operaciones, el producto de dos matrices de 512 × 512 escrito en C tarda de una a cien veces más según el orden de tres bucles `for`.

Por el camino contarás lo que cuesta un producto y una cadena de productos, multiplicarás por bloques y verás el algoritmo de Strassen, que multiplica con menos operaciones de las que parecen imprescindibles, y por qué casi ninguna biblioteca lo usa.

## Cuatro formas de ver el mismo producto

Toma una matriz A de 2 × 3 y una B de 3 × 2. El producto C = AB es de 2 × 2:

```text
     ⎡  1  2  0 ⎤        ⎡ 2   1 ⎤             ⎡ 2  −1 ⎤
 A = ⎣ −1  3  2 ⎦    B = ⎢ 0  −1 ⎥    C = AB = ⎣ 6   2 ⎦
                         ⎣ 4   3 ⎦
```

**1. Filas por columnas.** Cada cᵢⱼ es el producto escalar de la fila i de A por la columna j de B: c₂₁ = (−1)·2 + 3·0 + 2·4 = 6. Es la definición del capítulo 3. Si las filas de A y las columnas de B son *embeddings* (capítulo 2), AB es la tabla de todas sus similitudes de una vez.

**2. Por columnas.** La columna j de C es A por la columna j de B: una **combinación de las columnas de A**. La primera columna de C, (2, 6), es 2·(1, −1) + 0·(2, 3) + 4·(0, 2). Es la lectura del capítulo 3, y dice que las columnas de AB viven en el **espacio columna** de A (capítulo 11).

**3. Por filas.** La fila i de C es la fila i de A por B: una **combinación de las filas de B**. La segunda fila de C, (6, 2), es −1·(2, 1) + 3·(0, −1) + 2·(4, 3). Es la lectura de la eliminación gaussiana (capítulo 5): restar a una fila un múltiplo de otra es multiplicar por la izquierda por una matriz que combina filas.

**4. Suma de productos exteriores.** C es la suma, para k de 1 a 3, de la columna k de A por la fila k de B. Una columna (n × 1) por una fila (1 × p) es una matriz de n × p, el **producto exterior**, en la que cada fila es múltiplo de las demás (**rango 1**, capítulo 11). AB es la suma de tantas capas de rango 1 como columnas tiene A. Es la lectura de la LU (capítulo 6) y de la SVD (capítulo 20), que busca las capas más importantes de una matriz para comprimirla.

![Cuatro viñetas con el mismo producto A·B = C, con A de 2 × 3 y B de 3 × 2. 1, filas por columnas: resaltadas la fila 2 de A, la columna 1 de B y el elemento c₂₁ = 6 de C. 2, por columnas: resaltadas toda la matriz A y la columna 1 de B, y la columna 1 de C, (2, 6), que es la combinación de las columnas de A con los pesos 2, 0 y 4. 3, por filas: resaltadas la fila 2 de A, toda la matriz B y la fila 2 de C, (6, 2), combinación de las filas de B con los pesos −1, 3 y 2. 4, productos exteriores: la columna 1 de A por la fila 1 de B da la matriz de rango 1 con filas (2, 1) y (−2, −1), y C es la suma de tres matrices así.](figures/04-four-views.svg "Cuatro formas de leer el mismo producto: productos escalares, combinaciones de columnas, combinaciones de filas y capas de rango 1")

Las cuatro dan el mismo resultado porque las cuatro suman los mismos productos aᵢₖ·bₖⱼ, solo que agrupados en otro orden. En Python, cada una es una función de pocas líneas:

```python
def mat_vec(A, x):
    return [sum(a * xj for a, xj in zip(fila, x, strict=True)) for fila in A]


def columna(M, j):
    return [fila[j] for fila in M]


def filas_por_columnas(A, B):
    return [[sum(A[i][k] * B[k][j] for k in range(len(B))) for j in range(len(B[0]))]
            for i in range(len(A))]


def por_columnas(A, B):
    columnas_c = [mat_vec(A, columna(B, j)) for j in range(len(B[0]))]
    return [list(fila) for fila in zip(*columnas_c)]


def por_filas(A, B):
    return [mat_vec([list(c) for c in zip(*B)], fila) for fila in A]


def exterior(u, v):
    return [[a * b for b in v] for a in u]


def suma_de_exteriores(A, B):
    C = [[0] * len(B[0]) for _ in A]
    for k in range(len(B)):
        capa = exterior(columna(A, k), B[k])
        C = [[c + e for c, e in zip(fc, fe)] for fc, fe in zip(C, capa)]
    return C


A = [[1, 2, 0], [-1, 3, 2]]
B = [[2, 1], [0, -1], [4, 3]]
C = filas_por_columnas(A, B)
print(C)  # => [[2, -1], [6, 2]]
print(por_columnas(A, B) == C, por_filas(A, B) == C, suma_de_exteriores(A, B) == C)  # => True True True
print([exterior(columna(A, k), B[k]) for k in range(3)])  # => [[[2, 1], [-2, -1]], [[0, -2], [0, -3]], [[0, 0], [8, 6]]]
```

`por_filas` hace la combinación de filas como un producto matriz por vector con la transpuesta de B: la fila i de A por B es Bᵀ por la fila i de A, escrita como columna. Esa identidad, (**x**ᵀB)ᵀ = Bᵀ**x**, es un caso de una regla general que usarás muchas veces: **(AB)ᵀ = BᵀAᵀ**, la transpuesta de un producto es el producto de las transpuestas en el orden contrario (el ejercicio 2 lo demuestra).

## Cuántas operaciones cuesta

Cada elemento de C, para A de m × n y B de n × p, es un producto escalar de n términos: n multiplicaciones y n − 1 sumas. C tiene m·p elementos, así que el producto cuesta **m·n·p multiplicaciones** y m·(n − 1)·p sumas; con matrices de n × n, unas **2n³ operaciones de coma flotante** (*flops*). Las cuatro formas hacen las mismas operaciones en otro orden. Contarlas es mejor que medir tiempos con Python (capítulo 2 de *Estructuras de datos y algoritmos*):

```python
def producto_contado(A, B):
    """Filas por columnas, contando las multiplicaciones."""
    C = [[0] * len(B[0]) for _ in A]
    multiplicaciones = 0
    for i in range(len(A)):
        for j in range(len(B[0])):
            for k in range(len(B)):
                C[i][j] += A[i][k] * B[k][j]
                multiplicaciones += 1
    return C, multiplicaciones


for n in (10, 20, 40):
    M = [[(i * n + j) % 7 for j in range(n)] for i in range(n)]
    print(n, producto_contado(M, M)[1], n ** 3)
print(producto_contado(A, B)[1])  # => 12
```

```text
10 1000 1000
20 8000 8000
40 64000 64000
```

Al duplicar n, las operaciones se multiplican por 8: el coste es Θ(n³). Con n = 1000, dos mil millones de operaciones, frente a los dos millones (2n²) de un producto matriz por vector. Por eso importa **cómo se agrupa** una cadena de productos: (AB)C = A(BC) (capítulo 3), pero no cuestan lo mismo. Con A de 10 × 100, B de 100 × 5 y C de 5 × 50:

- (AB)C: AB cuesta 10·100·5 = 5000 multiplicaciones y da una matriz de 10 × 5; por C, 10·5·50 = 2500 más. Total, 7500.
- A(BC): BC cuesta 100·5·50 = 25.000 y da una de 100 × 50; A por ella, 10·100·50 = 50.000. Total, 75.000.

El mismo resultado con diez veces más trabajo. La sección «Con el ordenador» programa la búsqueda del mejor orden para una cadena cualquiera.

## La memoria cuesta más que las cuentas

En un ordenador de verdad, las cuatro formas no cuestan lo mismo, por la caché del capítulo 12 de *Cómo funciona un ordenador*. Lo esencial:

- La memoria se trae a la caché por **líneas** de 64 bytes: ocho `double` seguidos. Leer un `double` de una línea que ya está en la caché es casi gratis; leer uno que no está obliga a esperar a la memoria, decenas o cientos de veces más.
- En C, una matriz de n × n se guarda **por filas** (*row-major*): el elemento (i, j) está en la posición `i * n + j` de un bloque de memoria. Recorrer una fila es leer memoria seguida, ocho elementos por línea. Bajar por una columna es saltar n·8 bytes en cada paso: cada elemento, una línea distinta.

El producto filas por columnas, escrito con los bucles en el orden i, j, k (`ijk`), tiene en su bucle interior la suma s += a[i][k]·b[k][j]: **A** se recorre por filas, bien, pero **B** se recorre **por columnas**, una línea de caché por cada multiplicación. Pero los tres bucles se pueden escribir en cualquiera de los seis órdenes, porque en todos se visita cada (i, j, k) una vez y las sumas a cada cᵢⱼ se pueden hacer en cualquier orden (salvo por el redondeo, que con enteros pequeños no existe). Lo que cambia es qué matriz se recorre por columnas en el bucle interior:

| Orden | Bucle interior | A | B | C | Forma del capítulo |
|---|---|---|---|---|---|
| `ijk`, `jik` | k | fila | **columna** | fijo | filas por columnas |
| `ikj`, `kij` | j | fijo | fila | fila | por filas (combina filas de B) |
| `jki`, `kji` | i | **columna** | fijo | **columna** | por columnas (combina columnas de A) |

![Dos esquemas de la matriz B de 8 × 8 guardada por filas, con cada fila partida en líneas de caché de 4 elementos (en el dibujo; en la máquina real son 8 double), recuadradas y sombreadas a turnos en blanco y azul. A la izquierda, el orden ijk: el bucle interior baja por la columna 3, con las casillas visitadas en amarillo y flechas que saltan de una fila a la siguiente; cada paso toca una línea de caché distinta, ocho líneas para ocho elementos. A la derecha, el orden ikj: el bucle interior recorre la fila 3 de izquierda a derecha, en amarillo; ocho elementos seguidos ocupan solo dos líneas.](figures/04-loop-order.svg "En el orden ijk, el bucle interior baja por una columna de B y toca una línea de caché en cada paso; en ikj recorre una fila y aprovecha cada línea entera")

La predicción es que `ikj` debería ser el más rápido (todo por filas), `ijk` intermedio (una matriz por columnas) y `jki` el peor (dos por columnas). Para comprobarlo hace falta un lenguaje en el que el bucle sea el coste, no el intérprete: C.

## Medido: cuatro órdenes en C

Las cuatro versiones van en una cabecera que usan dos programas (`bloques` la explica la sección siguiente); son `static inline` para que el compilador no avise de las que un programa no usa.

```c
// archivo: producto.h
#include <stddef.h>
#include <string.h>

enum { BLOQUE = 64 };

static inline void pon_a_cero(int n, double *c) {
    memset(c, 0, sizeof(double) * (size_t)n * (size_t)n);
}

static inline void ijk(int n, const double *a, const double *b, double *c) {
    for (int i = 0; i < n; i++)
        for (int j = 0; j < n; j++) {
            double s = 0.0;
            for (int k = 0; k < n; k++)
                s += a[i * n + k] * b[k * n + j];      // b baja por una columna
            c[i * n + j] = s;
        }
}

static inline void ikj(int n, const double *a, const double *b, double *c) {
    pon_a_cero(n, c);
    for (int i = 0; i < n; i++)
        for (int k = 0; k < n; k++) {
            double aik = a[i * n + k];
            for (int j = 0; j < n; j++)
                c[i * n + j] += aik * b[k * n + j];    // c y b recorren una fila
        }
}

static inline void jki(int n, const double *a, const double *b, double *c) {
    pon_a_cero(n, c);
    for (int j = 0; j < n; j++)
        for (int k = 0; k < n; k++) {
            double bkj = b[k * n + j];
            for (int i = 0; i < n; i++)
                c[i * n + j] += a[i * n + k] * bkj;    // a y c bajan por una columna
        }
}

static inline int menor(int x, int y) { return x < y ? x : y; }

static inline void bloques(int n, const double *a, const double *b, double *c) {
    pon_a_cero(n, c);
    for (int i0 = 0; i0 < n; i0 += BLOQUE)
        for (int k0 = 0; k0 < n; k0 += BLOQUE)
            for (int j0 = 0; j0 < n; j0 += BLOQUE)
                for (int i = i0; i < menor(i0 + BLOQUE, n); i++)
                    for (int k = k0; k < menor(k0 + BLOQUE, n); k++) {
                        double aik = a[i * n + k];
                        for (int j = j0; j < menor(j0 + BLOQUE, n); j++)
                            c[i * n + j] += aik * b[k * n + j];
                    }
}
```

Primero, la comprobación de que las cuatro calculan lo mismo, con enteros pequeños (con enteros, sumar en otro orden da exactamente el mismo `double`):

```c
#include <stdio.h>
#include "producto.h"

enum { N = 5, TOTAL = N * N };

int main(void) {
    double a[TOTAL], b[TOTAL], c[4][TOTAL];
    for (int p = 0; p < TOTAL; p++) {
        a[p] = (double)(p % 7) - 3.0;
        b[p] = (double)(p % 4) - 1.0;
    }
    ijk(N, a, b, c[0]);
    ikj(N, a, b, c[1]);
    jki(N, a, b, c[2]);
    bloques(N, a, b, c[3]);
    int iguales = 1;
    for (int v = 1; v < 4; v++)
        iguales = iguales && memcmp(c[0], c[v], sizeof c[0]) == 0;
    printf("las cuatro coinciden: %s\n", iguales ? "sí" : "no");  // => las cuatro coinciden: sí
    printf("C(1,1) = %g, C(5,5) = %g\n", c[0][0], c[0][TOTAL - 1]);  // => C(1,1) = 1, C(5,5) = -7
    return 0;
}
```

Y ahora la medida. El programa multiplica dos matrices de n × n con cada versión, se queda con el mejor de tres intentos e imprime el tiempo de cada versión **dividido por el de `ikj`**, con n = 500 y con n = 512, por un motivo que enseguida verás. Se compila con `-O2`, el nivel de optimización habitual.

```c
// cc: -O2
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include "producto.h"

enum { REPETICIONES = 3, VERSIONES = 4 };

typedef void (*Producto)(int, const double *, const double *, double *);

static double segundos(void) {
    struct timespec t;
    timespec_get(&t, TIME_UTC);
    return (double)t.tv_sec + (double)t.tv_nsec / 1e9;
}

static double mejor_tiempo(Producto f, int n, const double *a, const double *b, double *c) {
    double mejor = 1e30;
    for (int r = 0; r < REPETICIONES; r++) {
        double t0 = segundos();
        f(n, a, b, c);
        double t = segundos() - t0;
        if (t < mejor) mejor = t;
    }
    return mejor;
}

int main(void) {
    const char *nombres[VERSIONES] = {"ijk", "ikj", "jki", "bloques"};
    Producto versiones[VERSIONES] = {ijk, ikj, jki, bloques};
    int tamanos[] = {500, 512};
    for (int t = 0; t < 2; t++) {
        int n = tamanos[t];
        size_t total = (size_t)n * (size_t)n;
        double *a = malloc(total * sizeof *a), *b = malloc(total * sizeof *b);
        double *c = malloc(total * sizeof *c);
        if (!a || !b || !c) return 1;
        for (size_t p = 0; p < total; p++) {
            a[p] = (double)(p % 7) - 3.0;
            b[p] = (double)(p % 4) - 1.0;
        }
        double tiempos[VERSIONES];
        for (int v = 0; v < VERSIONES; v++)
            tiempos[v] = mejor_tiempo(versiones[v], n, a, b, c);
        printf("n = %d:", n);
        for (int v = 0; v < VERSIONES; v++)
            printf("  %s %5.1f", nombres[v], tiempos[v] / tiempos[1]);
        printf("\n");
        free(a); free(b); free(c);
    }
    return 0;
}
```

En mi máquina (AMD Ryzen 7 7800X3D, Linux), compilado con GCC 16:

```text
n = 500:  ijk   2.2  ikj   1.0  jki   3.2  bloques   1.0
n = 512:  ijk   8.1  ikj   1.0  jki  36.8  bloques   1.0
```

Y con Clang 23:

```text
n = 500:  ijk   3.6  ikj   1.0  jki   5.2  bloques   0.9
n = 512:  ijk  13.9  ikj   1.0  jki 110.2  bloques   1.1
```

Las cifras cambian un poco de una ejecución a otra (con GCC y n = 512, `ijk` ha salido entre 7,3 y 10,8 veces más lento que `ikj` en seis ejecuciones, y `jki` con Clang, entre 99 y 115), pero el orden y el tamaño de las diferencias no. Tres lecturas:

1. **La predicción se cumple.** Con n = 500, el orden que recorre todo por filas es el más rápido, el que baja por una columna es de 2 a 4 veces más lento, y el que baja por dos, de 3 a 5 veces. Las mismas 125 millones de multiplicaciones en los tres.
2. **Con n = 512 todo empeora muchísimo, menos `ikj`.** `jki` pasa a ser 37 veces más lento con GCC y 110 con Clang. Es el efecto de las potencias de dos del capítulo 12 de *Cómo funciona un ordenador*: una fila de 512 `double` mide 4096 bytes, así que bajar por una columna salta exactamente 4 KiB cada vez, y todas esas direcciones tienen los mismos bits de índice de la caché. En la L1 (32 KiB, 8 vías, 64 conjuntos) caen todas en el mismo conjunto, de 8 líneas, y en la L2, en 32 de sus 2048 conjuntos. Las 512 líneas de una columna no caben, y al pasar a la columna siguiente, que comparte línea con la anterior, ya no queda ninguna: **fallos de conflicto**. Con n = 500, el salto de 4000 bytes reparte las líneas por toda la caché, y las 500 de una columna (32 KB) siguen en la L2 cuando se usan las columnas vecinas.
3. **Los compiladores no hacen lo mismo.** El bucle interior de `ikj` (una fila por un número, sumada a otra) es ideal para las instrucciones vectoriales, que hacen varias multiplicaciones a la vez, y Clang le saca más partido: imprimiendo 2n³ entre el tiempo, su `ikj` hace unos 13.000 millones de operaciones por segundo y el de GCC unos 7.000. Los otros órdenes, limitados por la memoria, no ganan nada, y por eso los cocientes de Clang son mayores.

La regla práctica es la del capítulo 12 de *Cómo funciona un ordenador*: **recorre los datos en el orden en que están guardados**. En C, que el índice del bucle más interior sea el de la columna. En Fortran, en MATLAB y en numpy con `order="F"`, las matrices se guardan **por columnas** y el mejor orden es el contrario (ejercicio 3).

## Por bloques

Una matriz se puede partir en **bloques**, submatrices, y multiplicar como si los bloques fueran números. Si A y B, de 4 × 4, se parten cada una en cuatro bloques de 2 × 2, el producto es

```text
     ⎡ A₁₁  A₁₂ ⎤        ⎡ B₁₁  B₁₂ ⎤
 A = ⎣ A₂₁  A₂₂ ⎦    B = ⎣ B₂₁  B₂₂ ⎦

      ⎡ A₁₁B₁₁ + A₁₂B₂₁    A₁₁B₁₂ + A₁₂B₂₂ ⎤
 AB = ⎣ A₂₁B₁₁ + A₂₂B₂₁    A₂₁B₁₂ + A₂₂B₂₂ ⎦
```

con productos y sumas de matrices de 2 × 2 en lugar de números. Funciona porque es la misma suma de productos aᵢₖ·bₖⱼ, agrupada por trozos de k. Los cortes tienen que casar (las columnas de A partidas igual que las filas de B), y los bloques no conmutan: A₁₁B₁₁, no B₁₁A₁₁.

```python
def suma_m(X, Y):
    return [[x + y for x, y in zip(fx, fy)] for fx, fy in zip(X, Y)]


def partir(M):
    h = len(M) // 2
    return ([f[:h] for f in M[:h]], [f[h:] for f in M[:h]],
            [f[:h] for f in M[h:]], [f[h:] for f in M[h:]])


def juntar(C11, C12, C21, C22):
    return [a + b for a, b in zip(C11, C12)] + [a + b for a, b in zip(C21, C22)]


P = [[(3 * i + j) % 5 - 2 for j in range(4)] for i in range(4)]
Q = [[(i * j + 1) % 4 - 1 for j in range(4)] for i in range(4)]
P11, P12, P21, P22 = partir(P)
Q11, Q12, Q21, Q22 = partir(Q)
por_bloques = juntar(suma_m(filas_por_columnas(P11, Q11), filas_por_columnas(P12, Q21)),
                     suma_m(filas_por_columnas(P11, Q12), filas_por_columnas(P12, Q22)),
                     suma_m(filas_por_columnas(P21, Q11), filas_por_columnas(P22, Q21)),
                     suma_m(filas_por_columnas(P21, Q12), filas_por_columnas(P22, Q22)))
print(por_bloques == filas_por_columnas(P, Q))  # => True
```

Los bloques sirven para razonar con matrices grandes como si tuvieran cuatro piezas (el capítulo 24 cuenta así la LU por bloques de LAPACK), para aprovechar la estructura (una matriz diagonal por bloques se multiplica bloque a bloque) y para la caché: la función `bloques` del programa en C hace el producto de `ikj` por trozos de 64 × 64 (32 KiB), y reutiliza cada trozo de B 64 veces seguidas desde la caché en lugar de recorrer B entera para cada fila de A.

En la medida, `bloques` empata con `ikj`, que no es lo que dice el libro de texto. Las tres matrices de 512 × 512 ocupan 6 MiB y el 7800X3D tiene 96 MiB de caché L3: caben enteras, y `ikj`, que recorre B fila a fila, es justo el patrón que el *prefetcher* adivina (capítulo 12 de *Cómo funciona un ordenador*). Con matrices que no quepan en la L3, o con menos caché, los bloques sí ganan. Y así está hecha toda biblioteca seria: BLAS (capítulo 24) parte en bloques para cada nivel (registros, L1, L2, L3), con núcleos escritos para cada procesador. En esta misma máquina, numpy con OpenBLAS 0.3.31 y **un solo núcleo** multiplica las matrices de 512 × 512 a entre 57.000 y 72.000 millones de operaciones por segundo (varía entre ejecuciones), de cinco a diez veces más que el mejor bucle de este capítulo. Medido como en el programa de C, el mejor de varios intentos:

```py
import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"     # antes de importar numpy
import time
import numpy as np

for n in (500, 512, 1000, 1024):
    a = np.random.default_rng(1).standard_normal((n, n))
    mejor = float("inf")
    for _ in range(5):
        t0 = time.perf_counter()
        a @ a
        mejor = min(mejor, time.perf_counter() - t0)
    print(n, round(2 * n ** 3 / mejor / 1e9, 1), "GFLOP/s")
```

```text
500 64.5 GFLOP/s
512 63.8 GFLOP/s
1000 70.0 GFLOP/s
1024 58.7 GFLOP/s
```

A numpy le da igual que n sea potencia de dos: sus bloques evitan los fallos de conflicto (las diferencias entre filas son ruido de la medida).

## Strassen: menos multiplicaciones de las que parecen necesarias

Durante siglos se dio por hecho que multiplicar dos matrices de n × n exigía del orden de n³ multiplicaciones. En 1969, Volker Strassen publicó que no: dos matrices de 2 × 2 se pueden multiplicar con **7** multiplicaciones en lugar de 8, a cambio de más sumas. Con los bloques de la sección anterior,

```text
 M₁ = (A₁₁ + A₂₂)(B₁₁ + B₂₂)      M₅ = (A₁₁ + A₁₂) B₂₂
 M₂ = (A₂₁ + A₂₂) B₁₁             M₆ = (A₂₁ − A₁₁)(B₁₁ + B₁₂)
 M₃ = A₁₁ (B₁₂ − B₂₂)             M₇ = (A₁₂ − A₂₂)(B₂₁ + B₂₂)
 M₄ = A₂₂ (B₂₁ − B₁₁)

 C₁₁ = M₁ + M₄ − M₅ + M₇          C₁₂ = M₃ + M₅
 C₂₁ = M₂ + M₄                    C₂₂ = M₁ − M₂ + M₃ + M₆
```

Comprobar que C₁₂ = M₃ + M₅ = A₁₁B₁₂ − A₁₁B₂₂ + A₁₁B₂₂ + A₁₂B₂₂ = A₁₁B₁₂ + A₁₂B₂₂ es una línea; las otras tres, igual de mecánicas. Como los bloques pueden ser a su vez matrices grandes, la idea se aplica **recursivamente**: cada producto de dos matrices de n × n se convierte en 7 productos de n/2 × n/2, y cada uno de esos, en 7 de n/4… Si n es potencia de dos, hay log₂ n niveles y 7^(log₂ n) = n^(log₂ 7) ≈ n^2,807 multiplicaciones de números, en lugar de n³. El exponente baja, y con él la curva de crecimiento (una recurrencia de divide y vencerás, como las del capítulo 4 de *Estructuras de datos y algoritmos*).

Una implementación con contadores enseña la otra cara. `corte` dice a partir de qué tamaño se deja de partir y se usa el producto clásico:

```python
cuenta = {"mul": 0, "suma": 0}


def suma_contada(X, Y, signo=1):
    cuenta["suma"] += len(X) ** 2
    return [[x + signo * y for x, y in zip(fx, fy)] for fx, fy in zip(X, Y)]


def clasica(A, B):
    n = len(A)
    cuenta["mul"] += n ** 3
    cuenta["suma"] += n * n * (n - 1)
    return filas_por_columnas(A, B)


def strassen(A, B, corte=1):
    if len(A) <= corte:
        return clasica(A, B)
    A11, A12, A21, A22 = partir(A)
    B11, B12, B21, B22 = partir(B)
    s = suma_contada
    M1 = strassen(s(A11, A22), s(B11, B22), corte)
    M2 = strassen(s(A21, A22), B11, corte)
    M3 = strassen(A11, s(B12, B22, -1), corte)
    M4 = strassen(A22, s(B21, B11, -1), corte)
    M5 = strassen(s(A11, A12), B22, corte)
    M6 = strassen(s(A21, A11, -1), s(B11, B12), corte)
    M7 = strassen(s(A12, A22, -1), s(B21, B22), corte)
    return juntar(s(s(M1, M4), s(M7, M5, -1)), s(M3, M5),
                  s(M2, M4), s(s(M1, M2, -1), s(M3, M6)))


def contar(f, *args):
    cuenta.update(mul=0, suma=0)
    resultado = f(*args)
    return resultado, cuenta["mul"], cuenta["suma"]


import random

rng = random.Random(2026)
n = 64
X = [[rng.randint(-9, 9) for _ in range(n)] for _ in range(n)]
Y = [[rng.randint(-9, 9) for _ in range(n)] for _ in range(n)]
for nombre, f, args in (("clásica", clasica, (X, Y)), ("Strassen", strassen, (X, Y)),
                        ("Strassen, corte 16", strassen, (X, Y, 16))):
    C_, mul, sm = contar(f, *args)
    print(f"{nombre:20} {mul:7} mult. {sm:7} sumas {mul + sm:7} en total  {C_ == clasica(X, Y)}")
print(contar(strassen, X, Y)[1] == 7 ** 6)  # => True
```

```text
clásica               262144 mult.  258048 sumas  520192 en total  True
Strassen              117649 mult.  681318 sumas  798967 en total  True
Strassen, corte 16    200704 mult.  238848 sumas  439552 en total  True
```

Llevado hasta el final, Strassen hace menos de la mitad de multiplicaciones, 7⁶ = 117.649, pero casi el triple de sumas (cada nivel añade 18 sumas de bloques): en total, **más** operaciones que el producto clásico. Con un corte en 16 × 16 el total baja un 15 %. Por eso las implementaciones reales siempre tienen un corte, y la ventaja solo aparece con matrices grandes.

Y aun así, casi ninguna biblioteca de álgebra lineal lo usa para el producto general. Las razones:

- **La ganancia es pequeña donde importa.** Cada nivel de recursión ahorra como mucho un octavo de las operaciones; con matrices de unos miles hay uno o dos niveles útiles.
- **La memoria.** Las sumas de bloques necesitan matrices temporales y recorren la memoria peor que el producto por bloques de BLAS.
- **La precisión.** Las restas de bloques mezclan números de tamaños muy distintos: el error del producto clásico se acota elemento a elemento, el de Strassen solo en norma (capítulo 8).
- **No sirve para todo.** Solo ahorra con matrices cuadradas y densas; las dispersas del capítulo 9 y los productos matriz por vector no ganan nada.

Strassen abrió una línea de investigación que sigue viva: los mejores algoritmos conocidos dejan el exponente por debajo de 2,372 (2,371339 en el trabajo de Alman, Duan, Vassilevska Williams y otros de 2024, y algo menos en revisiones posteriores: cada mejora rebaja la cuarta cifra decimal), con constantes tan grandes que no compensarían con ninguna matriz que quepa en un ordenador. Lo que enseñan es que n³ no era un límite, y que contar operaciones no es contar el tiempo.

## Con el ordenador: componer primero, aplicar después

Un programa de gráficos tiene que escalar, girar y trasladar un dibujo de N = 10.000 puntos con las matrices homogéneas de 3 × 3 del capítulo 3. Con los puntos como columnas de una matriz P de 3 × N, puede aplicar las transformaciones una a una, T·(R·(S·P)), o componerlas primero, ((T·R)·S)·P. La mejor agrupación de una cadena cualquiera se encuentra con **programación dinámica** (capítulo 25 de *Estructuras de datos y algoritmos*): el coste mínimo de multiplicar las matrices de la i a la j es el mínimo, para cada corte k, del coste de las dos mitades más el del producto final.

```python
from functools import cache


def mejor_orden(dims):
    """dims[i], dims[i + 1] son las filas y columnas de la matriz i. Devuelve (coste, agrupación)."""
    @cache
    def mejor(i, j):
        if i == j:
            return 0, f"M{i + 1}"
        opciones = []
        for k in range(i, j):
            coste_izq, izq = mejor(i, k)
            coste_der, der = mejor(k + 1, j)
            opciones.append((coste_izq + coste_der + dims[i] * dims[k + 1] * dims[j + 1],
                             f"({izq}·{der})"))
        return min(opciones)
    return mejor(0, len(dims) - 2)


print(mejor_orden([10, 100, 5, 50]))  # => (7500, '((M1·M2)·M3)')
N = 10_000
print(mejor_orden([3, 3, 3, 3, N]))  # => (90054, '(((M1·M2)·M3)·M4)')
print(3 * 3 * 3 * N)  # => 270000
```

El primer ejemplo es el de la sección de costes. En el segundo, el mejor orden compone primero las tres matrices de 3 × 3 (dos productos de 27 multiplicaciones) y aplica el resultado una vez: 9 multiplicaciones por punto, frente a 27 si se aplican una a una. Es lo que hacen las tarjetas gráficas y los navegadores: la pila de transformaciones de una escena se multiplica una vez por fotograma, y cada vértice solo por la matriz final. El resultado es el mismo:

```python
S = [[2, 0, 0], [0, 2, 0], [0, 0, 1]]
R = [[0, -1, 0], [1, 0, 0], [0, 0, 1]]
T = [[1, 0, 5], [0, 1, -3], [0, 0, 1]]
puntos = [[rng.randint(-50, 50) for _ in range(N)], [rng.randint(-50, 50) for _ in range(N)], [1] * N]
una_a_una = filas_por_columnas(T, filas_por_columnas(R, filas_por_columnas(S, puntos)))
compuesta = filas_por_columnas(filas_por_columnas(filas_por_columnas(T, R), S), puntos)
print(una_a_una == compuesta, filas_por_columnas(filas_por_columnas(T, R), S))  # => True [[0, -2, 5], [2, 0, -3], [0, 0, 1]]
```

La matriz compuesta, de columnas (0, 2), (−2, 0) y (5, −3), es «girar 90°, escalar por 2 y trasladar (5, −3)» en una sola pieza. Con giros de ángulos cualesquiera, los dos resultados coincidirían salvo en el último bit (capítulo 8), porque las sumas se hacen en otro orden.

## Resumen

- El producto C = AB se lee de cuatro formas: **filas por columnas** (cada cᵢⱼ es un producto escalar), **por columnas** (cada columna de C combina las columnas de A), **por filas** (cada fila de C combina las filas de B) y como **suma de productos exteriores** (C es la suma de las capas de rango 1 columna k de A por fila k de B).
- (AB)ᵀ = BᵀAᵀ.
- Coste: **m·n·p multiplicaciones**; para matrices cuadradas, unas 2n³ operaciones, frente a 2n² de un producto matriz por vector. La asociatividad deja elegir cómo agrupar una cadena, y el coste puede cambiar en un factor de diez o más; el mejor orden se encuentra con programación dinámica.
- Con las mismas operaciones, el tiempo depende de cómo se recorre la memoria. En C (matrices por filas), el orden `ikj` lo recorre todo por filas y es el más rápido; `ijk` baja por las columnas de B y `jki` por las de A y C. Medido con n = 500: de 2 a 5 veces más lentos que `ikj`.
- Con n = 512 (filas de 4 KiB), los saltos por columnas caen en los mismos conjuntos de la caché: `jki` llega a ser de 37 a 110 veces más lento que `ikj`. Evita las dimensiones que son potencias de dos exactas si recorres por columnas.
- Las matrices se multiplican **por bloques** como si los bloques fueran números (sin conmutarlos). BLAS parte en bloques para cada nivel de la memoria y, con un solo núcleo, multiplica de 5 a 10 veces más deprisa que el mejor bucle sencillo.
- **Strassen** multiplica bloques de 2 × 2 con 7 productos en lugar de 8: n^2,807 multiplicaciones, pero más sumas, más memoria y peor precisión. Solo gana con un corte y matrices grandes, y casi ninguna biblioteca lo usa para el producto general.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Qué dimensiones tienen u·vᵀ y uᵀ·v si u y v son columnas de 3 componentes? Calcula las dos con u = (1, 2, 3) y v = (4, 0, −1), y explica qué tiene de especial la primera.</summary>

**u**ᵀ·**v** es una fila (1 × 3) por una columna (3 × 1): una matriz de 1 × 1, un número, el producto escalar del capítulo 2. **u**·**v**ᵀ es una columna (3 × 1) por una fila (1 × 3): una matriz de 3 × 3, el producto exterior.

```python
u, v = [1, 2, 3], [4, 0, -1]
print(sum(a * b for a, b in zip(u, v)))  # => 1
E = exterior(u, v)
print(E)  # => [[4, 0, -1], [8, 0, -2], [12, 0, -3]]
print(mat_vec(E, [1, 1, 1]), mat_vec(E, [0, 1, 0]))  # => [3, 6, 9] [0, 0, 0]
```

Cada fila del producto exterior es un múltiplo de **v** (la fila i es uᵢ·**v**) y cada columna, de **u**. Por eso E·**x** = **u**·(**v**·**x**) es siempre un múltiplo de **u**: la matriz lleva todo el espacio a una recta. Es una matriz de **rango 1** (capítulo 11). Guardarla son 9 números, pero contiene la misma información que **u** y **v**, 6 números: la SVD del capítulo 20 comprime una matriz escribiéndola como suma de unos pocos productos exteriores.
</details>

<details class="ej" markdown="1">
<summary>2. Demuestra que (AB)ᵀ = BᵀAᵀ mirando un elemento cualquiera, y compruébalo con las matrices A y B del capítulo. ¿Por qué no puede ser AᵀBᵀ?</summary>

El elemento (i, j) de (AB)ᵀ es el elemento (j, i) de AB: la fila j de A por la columna i de B, Σₖ aⱼₖ·bₖᵢ. El elemento (i, j) de BᵀAᵀ es la fila i de Bᵀ (que es la columna i de B) por la columna j de Aᵀ (que es la fila j de A): Σₖ bₖᵢ·aⱼₖ. Son la misma suma con los factores en otro orden, y los números sí conmutan. ∎

```python
def transpuesta(M):
    return [list(c) for c in zip(*M)]


print(transpuesta(filas_por_columnas(A, B)) == filas_por_columnas(transpuesta(B), transpuesta(A)))  # => True
print(len(transpuesta(A)), len(transpuesta(A)[0]), len(transpuesta(B)), len(transpuesta(B)[0]))  # => 3 2 2 3
```

AᵀBᵀ ni siquiera tiene por qué existir: aquí Aᵀ es de 3 × 2 y Bᵀ de 2 × 3, así que AᵀBᵀ es de 3 × 3, mientras que (AB)ᵀ es de 2 × 2. Con inversas pasa igual, (AB)⁻¹ = B⁻¹A⁻¹ (capítulo 7).
</details>

<details class="ej" markdown="1">
<summary>3. Fortran, MATLAB y LAPACK guardan las matrices por columnas. Si tradujeras los cuatro bucles de este capítulo a Fortran, ¿cuál sería el más rápido y cuál el más lento? ¿Qué pasa al llamar desde C a una rutina de LAPACK?</summary>

Guardar por columnas es guardar la transpuesta: el elemento (i, j) está en la posición `i + j * n`, y lo que es seguido en memoria es bajar por una columna. Así que los papeles se invierten. El orden `jki`, cuyo bucle interior baja por las columnas de A y de C, pasa a recorrer memoria seguida en las dos y es el más rápido; `ikj`, que recorría filas, pasa a saltar n elementos en cada paso por C y por B y es el más lento; `ijk` sigue siendo intermedio, porque ahora es A la que se recorre «a contrapelo». Es la misma tabla del capítulo con «fila» y «columna» intercambiadas.

Por eso el código numérico en Fortran tiene el bucle de las filas como el más interior, y las rutinas de LAPACK (capítulo 24) esperan las matrices por columnas. Si desde C se les pasa una matriz guardada por filas, ven su transpuesta, y en lugar de A·**x** = **b** resuelven Aᵀ·**x** = **b**. Por eso la interfaz de C de LAPACK pide indicar el orden con un parámetro, y numpy guarda en cada matriz cómo está almacenada y copia cuando hace falta. Olvidarlo da resultados que parecen razonables y son los de la transpuesta; con una matriz simétrica, como la de conductancias del puente, ni siquiera se nota.
</details>
