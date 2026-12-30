# Álgebra lineal numérica en la práctica

A lo largo del libro has programado la eliminación gaussiana, la LU, la QR, el algoritmo QR y la SVD de Jacobi con listas de Python. En el trabajo real nadie resuelve un sistema así: se escribe `numpy.linalg.solve(A, b)` y la respuesta llega miles de veces más deprisa. ¿Qué pasa al escribir esa línea? ¿Por qué es tan rápida? ¿Y qué se hace cuando la matriz tiene un millón de filas y no cabe en memoria como tabla densa?

Este capítulo responde a las tres preguntas. Primero, las capas que hay debajo de numpy y scipy: **LAPACK**, la biblioteca de algoritmos, y **BLAS**, las operaciones básicas, organizadas en tres niveles según cuánto reutilizan los datos. Después, las **matrices dispersas** y su enemigo, el relleno. Y por último, los **métodos iterativos** (Jacobi, Gauss-Seidel y el gradiente conjugado), que solo multiplican por la matriz, aplicados a la ecuación de Laplace del capítulo 9 de *Electromagnetismo y ondas*. Aquí sí hay bloques con numpy 2.4 y scipy 1.18 (con OpenBLAS 0.3.31), con su salida real en la máquina del autor.

## Lo que hay debajo de numpy.linalg.solve

Resuelve el puente de referencia (capítulos 5 a 8) con numpy y con la rutina de LAPACK que hay debajo, llamada directamente desde scipy:

```py
import numpy as np
from scipy.linalg import lapack, lu_factor

G = np.array([[1/100 + 1/1000 + 1/2200, -1/1000, -1/2200],
              [-1/1000, 1/1000 + 1/2200 + 1/4700, -1/4700],
              [-1/2200, -1/4700, 1/2200 + 1/1000 + 1/4700]])
print(np.linalg.solve(G, [0.09, 0, 0]))   # [8.45217391 5.45217391 3.        ]
lu, piv, info = lapack.dgetrf(G)          # la LU con pivoteo parcial de LAPACK
print(piv, info)                          # [0 1 2] 0
print(np.array_equal(lu, lu_factor(G)[0]))  # True
```

Las tensiones de siempre: 8,4522 V, 5,4522 V y 3 V. `dgetrf` es la LU con pivoteo parcial del capítulo 6, PA = LU, guardada en una sola matriz (L debajo de la diagonal, sin sus unos, y U encima); `piv` dice qué fila se intercambió en cada paso (ninguna: G tiene la diagonal dominante) e `info = 0` que no ha encontrado un pivote nulo. `scipy.linalg.lu_factor` devuelve exactamente lo mismo, porque no es más que un envoltorio de esa rutina.

Los nombres de LAPACK siguen un código. La primera letra es el tipo de número: `s` (float32), `d` (float64), `c` y `z` (complejos de 32 y 64 bits por parte). Las dos siguientes, el tipo de matriz: `ge` general, `po` simétrica definida positiva, `sy` simétrica, `or` ortogonal. Las últimas, la operación: `trf` factorizar, `trs` resolver con la factorización, `sv` las dos cosas. Así, `dgesv` resuelve un sistema general en doble precisión, y `dpotrf` es la Cholesky. Lo que usa cada función de numpy y scipy, según su documentación (y, donde la documentación calla, los símbolos que importa la biblioteca compilada):

| Función | Rutina de LAPACK | Qué hace |
|---|---|---|
| `numpy.linalg.solve` | `gesv` (= `getrf` + `getrs`) | LU con pivoteo parcial y sustitución (capítulos 5 y 6) |
| `numpy.linalg.inv`, `det` | `gesv`, `getrf` | inversa resolviendo con I; determinante por la LU (capítulo 7) |
| `numpy.linalg.cholesky` | `potrf` | Cholesky (capítulos 6 y 17) |
| `numpy.linalg.qr` | `geqrf` + `orgqr` | QR con reflexiones de Householder (capítulo 14) |
| `numpy.linalg.lstsq` | `gelsd` | mínimos cuadrados con la SVD (capítulos 13 y 20) |
| `numpy.linalg.eigh` | `syevd` | autovalores de una simétrica, divide y vencerás (capítulo 17) |
| `numpy.linalg.eig` | `geev` | autovalores de una general: algoritmo QR (capítulo 17) |
| `numpy.linalg.svd` | `gesdd` | SVD, divide y vencerás (capítulo 20) |
| `scipy.linalg.eigh` | `syevr` por defecto | autovalores de una simétrica, otro algoritmo |
| `scipy.linalg.solve` | `getrf`/`getrs`, `sysv`, `potrf`/`potrs`… | según la estructura que detecte |

Dos detalles. `scipy.linalg.solve`, en la 1.18, mira la matriz antes de resolver (triangular, simétrica, definida positiva, en banda…) y llama a la rutina especializada; con `assume_a` se le dice la estructura y se salta la comprobación. Y `scipy.linalg.eigh` usa por defecto `syevr` en vez del `syevd` de numpy: dos funciones con el mismo nombre pueden dar autovectores con signos distintos, y las dos tienen razón.

LAPACK casi no hace cuentas por sí misma. Organiza los algoritmos para que el trabajo pesado lo hagan unas pocas operaciones básicas, las de **BLAS** (*Basic Linear Algebra Subprograms*), que cada fabricante optimiza para su procesador: OpenBLAS (la que trae numpy), Intel MKL, AMD AOCL, Accelerate de Apple. Esa división del trabajo es la razón de la velocidad.

## BLAS: tres niveles de reutilización

BLAS agrupa sus operaciones en tres niveles, por la forma de los datos:

- **Nivel 1**, vector con vector: el producto escalar, `axpy` (**y** ← a·**x** + **y**), la norma. Unas 2n operaciones sobre unos 2n números.
- **Nivel 2**, matriz con vector: `gemv` (**y** ← A·**x** + **y**), resolver un sistema triangular. Unas 2n² operaciones sobre unos n² números.
- **Nivel 3**, matriz con matriz: `gemm` (C ← A·B + C), resolver con muchos lados derechos a la vez. Unas 2n³ operaciones sobre unos 3n² números.

El número que importa es el cociente entre las dos cosas, la **intensidad aritmética**: operaciones por número leído de memoria.

```python
import math


def intensidad(n):
    return {"nivel 1": 2 * n / (2 * n), "nivel 2": 2 * n * n / (n * n + 2 * n),
            "nivel 3": 2 * n ** 3 / (3 * n * n)}


print({k: round(v, 1) for k, v in intensidad(1000).items()})  # => {'nivel 1': 1.0, 'nivel 2': 2.0, 'nivel 3': 666.7}
```

Los niveles 1 y 2 hacen una o dos operaciones por número que leen: van tan deprisa como la memoria les sirva los datos, y el procesador pasa la mayor parte del tiempo esperando (es el problema de la caché del capítulo 4 y del capítulo 12 de *Cómo funciona un ordenador*). El nivel 3 hace del orden de n operaciones por número: con n = 1000, unas 667. Cada número que llega a la caché se usa cientos de veces. En la máquina del autor (un AMD Ryzen 7 7800X3D), con numpy y un solo hilo, midiendo las operaciones por segundo de cada nivel con matrices de 2000 × 2000 y vectores de 4 millones de elementos:

```py
import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"   # un solo hilo: antes de importar numpy
import time
import numpy as np

rng = np.random.default_rng(2026)
n = 2000
A, B = rng.standard_normal((n, n)), rng.standard_normal((n, n))
x, y = rng.standard_normal(n * n), rng.standard_normal(n * n)
v = rng.standard_normal(n)


def gflops(f, flops, veces=20):
    f()
    t0 = time.perf_counter()
    for _ in range(veces):
        f()
    return flops * veces / (time.perf_counter() - t0) / 1e9


nivel1 = gflops(lambda: x @ y, 2 * n * n)            # producto escalar
nivel2 = gflops(lambda: A @ v, 2 * n * n)            # matriz por vector
nivel3 = gflops(lambda: A @ B, 2 * n ** 3, veces=5)  # matriz por matriz
print(f"nivel 2 / nivel 1: {nivel2 / nivel1:.1f}   nivel 3 / nivel 1: {nivel3 / nivel1:.0f}")
```

```text
nivel 2 / nivel 1: 1.8   nivel 3 / nivel 1: 5
```

El nivel 3 hace unas cinco veces más operaciones por segundo que los otros dos (entre 4 y 7 en distintas ejecuciones; con todos los núcleos el cociente sube, pero varía tanto de una ejecución a otra que no vale como medida). La diferencia sería mayor en un procesador con menos caché: este tiene 96 MiB de caché de nivel 3, en la que caben casi enteros los vectores de la prueba, y eso favorece a los niveles que dependen de la memoria. La regla general se mantiene: **un algoritmo es rápido si pasa la mayor parte de sus operaciones en el nivel 3**.

## LAPACK: factorizar por bloques

La LU del capítulo 6 es, en cada paso, una operación de nivel 2: se elige el pivote y se resta un múltiplo de la fila pivote a todas las de debajo, una actualización de rango 1 de la submatriz que queda (A₂₂ ← A₂₂ − **l**·**u**ᵀ). Toca toda la submatriz para hacer dos operaciones por elemento, y vuelve a tocarla en el paso siguiente.

LAPACK la reorganiza **por bloques**. Divide la matriz en franjas de b columnas (b ≈ 64, según la máquina) y, para cada franja:

1. Factoriza el **panel**, la franja de b columnas de la diagonal para abajo, con la LU de siempre (nivel 2, pero sobre una franja estrecha que cabe en la caché).
2. Resuelve un sistema triangular con muchos lados derechos para la fila de bloques de la derecha, U₁₂ = L₁₁⁻¹·A₁₂ (`trsm`, nivel 3).
3. Actualiza todo lo que queda de una vez, A₂₂ ← A₂₂ − L₂₁·U₁₂: un producto de matrices de rango b (`gemm`, nivel 3).

Las operaciones son exactamente las mismas que en la LU sin bloques, solo que en otro orden: las b actualizaciones de rango 1 se acumulan y se aplican juntas como una de rango b, con el producto por bloques del capítulo 4. Contar qué fracción cae en cada parte dice cuánto se gana:

```python
def reparto_lu(n, b):
    """Operaciones de la LU por bloques de b columnas: panel, trsm y gemm."""
    panel = trsm = gemm = 0
    for k in range(0, n, b):
        fin = min(k + b, n)
        for j in range(k, fin):                      # paso j de la eliminación
            filas = n - j - 1                        # filas por debajo del pivote
            en_panel, fuera = fin - j - 1, n - fin   # columnas a la derecha del pivote
            panel += filas + 2 * filas * en_panel    # multiplicadores y restas dentro del panel
            trsm += 2 * en_panel * fuera             # filas del panel, columnas de fuera
            gemm += 2 * (filas - en_panel) * fuera   # el resto, de una vez al final del panel
    total = panel + trsm + gemm
    return total, round(panel / total, 4), round(trsm / total, 4), round(gemm / total, 4)


print(reparto_lu(1000, 64))  # => (666166500, 0.049, 0.0443, 0.9067)
print(round(2 * 1000 ** 3 / 3))  # => 666666667
```

Con n = 1000 y bloques de 64, el 91 % de las operaciones son productos de matrices (`gemm`) y otro 4 % resoluciones triangulares por bloques: diecinueve de cada veinte operaciones corren a la velocidad del nivel 3, y solo el 5 % del panel se queda en el nivel 2. El total coincide con las 2n³/3 del capítulo 5 salvo los términos en n², que la fórmula no cuenta. La figura muestra las tres zonas de un paso.

![Esquema de una matriz cuadrada durante un paso de la LU por bloques, con una leyenda a la derecha. En gris claro, en forma de L, la parte ya factorizada: las primeras filas y las primeras columnas. Junto a ella, una franja vertical estrecha de b columnas desde la diagonal hacia abajo, en amarillo: el panel, LU de nivel 2. A su derecha, una franja horizontal de b filas, en azul claro: U₁₂ = L₁₁⁻¹·A₁₂, trsm, de nivel 3. Abajo a la derecha, el bloque grande que queda, en azul oscuro: A₂₂ ← A₂₂ − L₂₁·U₁₂, gemm, de nivel 3, con mucho la zona más grande.](figures/24-blocked-lu.svg "Un paso de la LU por bloques: el panel estrecho en nivel 2 y la actualización grande en nivel 3")

Todas las rutinas de LAPACK siguen esta idea. `geqrf` acumula b reflexiones de Householder en una sola transformación por bloques (la representación WY) y la aplica con `gemm`; `potrf` hace lo mismo con la Cholesky. `gesdd` reduce primero la matriz a una bidiagonal con reflexiones de Householder por ambos lados (la bidiagonalización de Golub-Kahan), en buena parte en nivel 3, y calcula después la SVD de la bidiagonal, de coste n², por divide y vencerás. `syevd` reduce la simétrica a tridiagonal y hace lo mismo. Por eso la SVD de numpy es mucho más rápida que el Jacobi del capítulo 20, que es casi todo nivel 1.

## Matrices dispersas y el relleno

Las matrices de los problemas físicos grandes son **dispersas**: casi todos sus elementos son cero. La ecuación de Laplace en una rejilla de m × m nodos interiores (capítulo 9 de *Electromagnetismo y ondas*) da una ecuación por nodo que solo lo relaciona con sus cuatro vecinos: 4·vᵢⱼ − (suma de los vecinos) = (lo que aportan los bordes). Con m = 100 son 10.000 incógnitas y, como mucho, 5 elementos no nulos por fila: unos 50.000 de los 100 millones de la matriz densa. Guardarla como tabla densa ocuparía 800 MB; como dispersa, menos de un megabyte.

Pero la LU de una matriz dispersa no tiene por qué serlo. Al restar un múltiplo de la fila pivote, la fila que se actualiza gana elementos no nulos en todas las columnas donde los tenía la fila pivote: es el **relleno** (*fill-in*) del capítulo 4 de *Sistemas eléctricos de potencia*. Se puede contar sin hacer ninguna cuenta con números, solo con los patrones: la **eliminación simbólica**. Numera los nodos por filas de la rejilla, como lo haría cualquiera:

```python
def patron_laplace(m):
    """Columnas no nulas de cada fila de la matriz de Laplace de una rejilla de m×m nodos."""
    filas = []
    for i in range(m):
        for j in range(m):
            vecinos = [(i, j), (i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)]
            filas.append({a * m + b for a, b in vecinos if 0 <= a < m and 0 <= b < m})
    return filas


def relleno(filas):
    """Elementos no nulos de L + U tras eliminar en orden, sin pivotar (sólo patrones)."""
    filas = [set(f) for f in filas]
    for k in range(len(filas)):
        debajo = [i for i in filas[k] if i > k]          # el patrón es simétrico
        superior = {j for j in filas[k] if j > k}
        for i in debajo:
            filas[i] |= superior
    return sum(len(f) for f in filas)


for m in (10, 20, 40):
    p = patron_laplace(m)
    print(m, m * m, sum(len(f) for f in p), relleno(p))
```

```text
10 100 460 1918
20 400 1920 15638
40 1600 7840 126478
```

Con m = 40 (1600 incógnitas), la matriz tiene 7840 elementos no nulos y su LU, más de 120.000: dieciséis veces más. La razón es la **banda**: con la numeración por filas, cada nodo está conectado con el de encima y el de debajo, a m posiciones de distancia, y la eliminación rellena toda la banda de anchura m entre ellos. El relleno crece como 2m·m² = 2m³ = 2N^(3/2), y el coste de la factorización como m⁴ = N². Para N = 10⁶, eso son 10¹² operaciones: muchas, pero lejos de los 10¹⁸ de la LU densa.

![Dos patrones de matrices de 16 por 16, uno al lado del otro, para la ecuación de Laplace en una rejilla de 4 por 4 nodos numerados por filas. A la izquierda, la matriz: la diagonal en cuadrados azules macizos y, en cuadrados huecos grises, los elementos no nulos de los vecinos, en las diagonales inmediatamente encima y debajo de la principal (con huecos cada 4 filas, donde una fila de la rejilla termina) y en las diagonales a 4 posiciones. A la derecha, el patrón de L más U: los mismos elementos más el relleno, en cuadrados amarillos macizos, que ocupa todos los huecos de la banda entre las diagonales a 4 posiciones de la principal.](figures/24-laplace-fill.svg "La matriz de Laplace de una rejilla de 4 × 4 y su LU: el relleno, en amarillo, llena la banda")

El orden de las incógnitas no cambia la solución, pero sí el relleno, y mucho. Los resolvedores dispersos reordenan antes de factorizar: el mínimo grado (eliminar primero los nodos con menos vecinos), la disección anidada (partir la rejilla por la mitad con un separador y numerarlo el último) o COLAMD para matrices no simétricas. SuperLU, el resolvedor que hay detrás de `scipy.sparse.linalg.splu` y `spsolve`, admite varios. Con una rejilla de 99 × 99:

```py
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

m = 99                                    # 100 intervalos: 99 × 99 = 9801 incógnitas
T = sp.diags([-1.0, 2.0, -1.0], [-1, 0, 1], shape=(m, m))
A = (sp.kron(sp.eye(m), T) + sp.kron(T, sp.eye(m))).tocsc()
print(A.shape, A.nnz)                     # (9801, 9801) 48609
for orden in ("NATURAL", "MMD_AT_PLUS_A", "COLAMD"):
    lu = spla.splu(A, permc_spec=orden)
    print(orden, lu.L.nnz + lu.U.nnz)
# NATURAL 1940794
# MMD_AT_PLUS_A 364676
# COLAMD 666448
```

(La matriz se construye con productos de Kronecker de la segunda diferencia en una dimensión, la forma habitual de montar el laplaciano en scipy.) Sin reordenar, la LU tiene casi 2 millones de no nulos; con el mínimo grado sobre el patrón de A + Aᵀ, 365.000, cinco veces menos. COLAMD, la opción por defecto de `splu`, queda en medio: está pensada para matrices no simétricas, y en una simétrica el mínimo grado suele ganar.

## Métodos iterativos: Jacobi y Gauss-Seidel

Hay otra forma de resolver A·**x** = **b** que no factoriza nada: empezar por una aproximación y mejorarla repitiendo una operación barata. El capítulo 9 de *Electromagnetismo y ondas* ya lo hizo con la caja cuadrada (la tapa a 1 V y los otros tres lados a 0 V), sustituyendo cada nodo por la media de sus vecinos: el **método de Jacobi**, y su variante que usa los valores nuevos en cuanto los tiene, **Gauss-Seidel**. Allí se veía en la rejilla; aquí, en la matriz.

Escribe A = D − E − F, con D la diagonal, −E la parte de debajo y −F la de encima. Jacobi despeja con la diagonal: D·**x**ₖ₊₁ = (E + F)·**x**ₖ + **b**, es decir,

**x**ₖ₊₁ = D⁻¹·(E + F)·**x**ₖ + D⁻¹·**b**

y Gauss-Seidel, con la parte triangular de debajo: (D − E)·**x**ₖ₊₁ = F·**x**ₖ + **b**. Los dos son de la forma **x**ₖ₊₁ = M·**x**ₖ + **c**, y el error **e**ₖ = **x**ₖ − **x** cumple **e**ₖ₊₁ = M·**e**ₖ: es el sistema discreto del capítulo 16, que se apaga si y solo si todos los autovalores de M tienen módulo menor que 1. El error cae, a la larga, como ρ(M)ᵏ, donde el **radio espectral** ρ(M) es el mayor módulo de sus autovalores.

Para la rejilla de Laplace con n intervalos por lado, los autovalores de la matriz de Jacobi se conocen exactamente (los autovectores son senos en x por senos en y, como en la separación de variables), y el mayor es ρ_J = cos(π/n). Para Gauss-Seidel, ρ_GS = ρ_J². Con n = 16:

```python
n = 16
rho_j = math.cos(math.pi / n)
rho_gs = rho_j ** 2
for nombre, rho in (("Jacobi", rho_j), ("Gauss-Seidel", rho_gs)):
    print(nombre, round(rho, 4), math.ceil(math.log(1e-6) / math.log(rho)))
```

```text
Jacobi 0.9808 713
Gauss-Seidel 0.9619 357
```

Para reducir el error en un factor 10⁶ hacen falta unas 700 iteraciones de Jacobi y la mitad de Gauss-Seidel. Midiendo de verdad salen algo menos, porque la estimación supone que todo el error está en el modo más lento: 571 y 290 parando cuando el residuo relativo baja de 10⁻⁶ (la figura de la sección siguiente), y 462 con Jacobi en el capítulo 9 de *Electromagnetismo y ondas*, que paraba por el cambio entre pasadas. Tres criterios distintos, el mismo orden de magnitud y la misma ley. Y como 1 − cos(π/n) ≈ π²/(2n²), al doblar la resolución se cuadruplican las iteraciones. Ese número no es casualidad: ρ_J se acerca a 1 al mismo ritmo al que crece el número de condición de A, κ ≈ 4n²/π². Los métodos estacionarios son lentos exactamente en los problemas mal condicionados. La sobrerrelajación (SOR) de aquel capítulo lo mejora a n iteraciones, pero necesita conocer el ω óptimo.

## El gradiente conjugado

Para matrices **simétricas definidas positivas**, como la de Laplace, hay un método mucho mejor. Resolver A·**x** = **b** es lo mismo que minimizar la forma cuadrática del capítulo 17

f(**x**) = ½·**x**ᵀ·A·**x** − **b**ᵀ·**x**

porque su gradiente es A·**x** − **b** (capítulo 22 de *Cálculo*), que se anula justo en la solución, y la hessiana A, definida positiva, garantiza que es un mínimo. El descenso de gradiente del capítulo 22 de *Cálculo* lo resolvería, pero con κ alto zigzaguea por un valle alargado y necesita del orden de κ pasos.

El **gradiente conjugado** (Hestenes y Stiefel, 1952) elige mejor las direcciones. En cada paso baja en una dirección **p**ₖ hasta el mínimo de f en esa recta, y elige la siguiente dirección **conjugada** de todas las anteriores: **p**ᵢᵀ·A·**p**ⱼ = 0, ortogonales en el producto escalar que define A. Con esa elección, bajar en una dirección nueva no estropea lo ganado en las anteriores, y tras n pasos (con aritmética exacta) se ha minimizado en todo el espacio: el método termina. La magia es que la nueva dirección se construye con una sola recurrencia corta a partir del residuo, sin guardar las anteriores:

```python
def gradiente_conjugado(aplicar_a, b, tol=1e-6, max_iter=10_000):
    """Resuelve A·x = b (A simétrica definida positiva) multiplicando solo por A."""
    x = [0.0] * len(b)
    r = b[:]                                  # residuo b − A·x, con x = 0
    p = r[:]
    rr = sum(t * t for t in r)
    norma_b = math.sqrt(rr)
    historia = [1.0]
    for k in range(1, max_iter + 1):
        ap = aplicar_a(p)
        alfa = rr / sum(s * t for s, t in zip(p, ap))       # mínimo de f en la recta x + alfa·p
        x = [s + alfa * t for s, t in zip(x, p)]
        r = [s - alfa * t for s, t in zip(r, ap)]
        rr_nuevo = sum(t * t for t in r)
        historia.append(math.sqrt(rr_nuevo) / norma_b)
        if historia[-1] < tol:
            return x, k, historia
        p = [s + rr_nuevo / rr * t for s, t in zip(r, p)]   # nueva dirección, conjugada
        rr = rr_nuevo
    raise ArithmeticError("el gradiente conjugado no ha convergido")
```

Cada iteración cuesta un producto por A y unas pocas operaciones de nivel 1. Y no hace falta guardar A: basta una función que la aplique a un vector, que en la rejilla es «cuatro veces el nodo menos sus vecinos». Para la caja del capítulo 9 de *Electromagnetismo y ondas* con n = 16:

```python
def caja_laplace(n):
    m = n - 1                                     # nodos interiores por lado
    def aplicar(x):
        y = [0.0] * (m * m)
        for i in range(m):
            for j in range(m):
                s = 4 * x[i * m + j]
                if i > 0: s -= x[(i - 1) * m + j]
                if i < m - 1: s -= x[(i + 1) * m + j]
                if j > 0: s -= x[i * m + j - 1]
                if j < m - 1: s -= x[i * m + j + 1]
                y[i * m + j] = s
        return y
    b = [1.0 if j == m - 1 else 0.0 for i in range(m) for j in range(m)]   # la tapa a 1 V
    return aplicar, b, m


aplicar, b, m = caja_laplace(16)
x, iteraciones, historia = gradiente_conjugado(aplicar, b)
centro = x[(m // 2) * m + m // 2]
print(iteraciones, round(centro, 5), m * m)  # => 37 0.25 225
```

Treinta y siete iteraciones para 225 incógnitas, frente a las 571 de Jacobi con el mismo criterio, y el centro a 0,25, el valor exacto que se razonaba por simetría en el capítulo 9 de *Electromagnetismo y ondas*. La teoría dice que el error del gradiente conjugado cae en cada paso al menos un factor (√κ − 1)/(√κ + 1): el número de iteraciones crece como √κ ≈ n, no como κ ≈ n². Al doblar la resolución, las iteraciones se doblan en lugar de cuadruplicarse.

![Gráfica en escala logarítmica del residuo relativo frente al número de iteraciones, de 0 a 700, para la caja de 16 intervalos por lado. Las tres curvas empiezan en 1. La de Jacobi, en gris, baja como una recta muy tendida y cruza 10 elevado a menos 6 hacia la iteración 570. La de Gauss-Seidel, en negro, baja con el doble de pendiente y cruza 10 elevado a menos 6 hacia la 290. La del gradiente conjugado, en azul, cae casi en vertical y llega a 10 elevado a menos 6 hacia la iteración 37.](figures/24-iterative-convergence.svg "Residuo relativo en la caja de 16 intervalos: Jacobi y Gauss-Seidel bajan en línea recta; el gradiente conjugado, en picado")

## Precondicionar

El gradiente conjugado tarda √κ, y κ crece con la resolución. La idea del **precondicionado** es resolver en su lugar un sistema equivalente mejor condicionado: con una matriz M parecida a A pero fácil de invertir, M⁻¹·A tiene κ pequeño (si M = A, κ = 1 y basta una iteración; si M = I, no se gana nada). El gradiente conjugado precondicionado solo necesita, en cada iteración, resolver un sistema con M, y M tiene que ser simétrica definida positiva para no romper el método.

Las elecciones típicas, de menos a más eficaz: la diagonal de A (inútil en la rejilla de Laplace, cuya diagonal es constante); SSOR, Gauss-Seidel simetrizado; la Cholesky incompleta, que tira el relleno; y el **multimalla**, que corrige el error suave en rejillas más bastas y consigue un número de iteraciones que no crece con la resolución. Con scipy, una rejilla de 99 × 99, y SSOR como precondicionador:

```py
b = np.zeros(m * m); b[m - 1::m] = 1.0          # la tapa, con la rejilla de 99 × 99 de antes
w = 2 / (1 + np.sin(np.pi / (m + 1)))           # el ω óptimo de SOR
D = sp.diags(A.diagonal())
inferior = (sp.tril(A, -1) + D / w).tocsr()
superior = (sp.triu(A, 1) + D / w).tocsr()
d = A.diagonal() * (2 - w) / w


def ssor(r):
    y = spla.spsolve_triangular(inferior, r, lower=True)
    return spla.spsolve_triangular(superior, d * y, lower=False)


M = spla.LinearOperator(A.shape, ssor)
for nombre, prec in (("sin precondicionar", None), ("SSOR", M)):
    it = []
    x, info = spla.cg(A, b, rtol=1e-6, M=prec, callback=lambda xk: it.append(1))
    print(nombre, info, len(it), round(x[(m // 2) * m + m // 2], 6))
# sin precondicionar 0 225 0.250001
# SSOR 0 30 0.25
```

De 225 a 30 iteraciones, cada una algo más cara (dos sistemas triangulares por iteración). Un aviso que se aprende por las malas: la factorización incompleta LU de scipy (`spilu`) no es simétrica, y usada como precondicionador del gradiente conjugado en este mismo problema no converge; con ella hay que usar un método para matrices generales, como GMRES.

## Qué usar en la práctica

Con todo lo anterior, la decisión se resume en unas pocas preguntas:

- **¿Cabe densa en memoria?** (Hasta unas decenas de miles de filas.) Usa numpy o `scipy.linalg`: `solve`, `cholesky` si es simétrica definida positiva, `lstsq` o la QR para mínimos cuadrados, `eigh` para simétricas y `svd` cuando haga falta la verdad sobre el rango o el condicionamiento. Si resuelves muchas veces con la misma matriz, factoriza una vez (`lu_factor`, `cho_factor`) y reutiliza (capítulo 6). No calcules inversas (capítulo 7).
- **¿Es dispersa y de tamaño medio?** (Hasta unos millones de incógnitas en dos dimensiones.) Un resolvedor directo disperso (`spsolve` o `splu`, o CHOLMOD y PARDISO fuera de scipy): robusto, sin ajustes, y la factorización se reutiliza.
- **¿Es muy grande, o en tres dimensiones?** Ahí el relleno crece demasiado (en una rejilla de m × m × m, el separador tiene m² nodos). Métodos iterativos: gradiente conjugado si es simétrica definida positiva, GMRES o BiCGSTAB si no, siempre con un precondicionador (incompleto o multimalla).
- **¿Solo necesitas unos pocos autovalores o valores singulares?** `scipy.sparse.linalg.eigsh` y `svds` (métodos de Lanczos y Arnoldi, parientes del gradiente conjugado y de la potencia del capítulo 15), que solo multiplican por la matriz.
- **En cualquier caso**, mide el residuo y estima el número de condición (capítulo 8): un resolvedor rápido que devuelve basura en silencio es peor que uno lento.

## Con el ordenador: la caja más fina

Para ver cómo escalan los métodos, resuelve la caja con 16, 32 y 64 intervalos por lado con el gradiente conjugado y cuenta las iteraciones y las operaciones, comparando con lo que harían Jacobi (según su radio espectral) y la LU dispersa con numeración por filas (según el relleno):

```python
def ops_iteracion_cg(m):
    return 9 * m * m + 10 * m * m        # producto por A (unas 9 por nodo) y 5 de nivel 1 (2 cada una)


for n in (16, 32, 64):
    aplicar, b, m = caja_laplace(n)
    x, it_cg, _ = gradiente_conjugado(aplicar, b)
    it_jacobi = math.ceil(math.log(1e-6) / math.log(math.cos(math.pi / n)))
    ops_cg = it_cg * ops_iteracion_cg(m)
    ops_jacobi = it_jacobi * 6 * m * m                        # 4 sumas y una división por nodo
    ops_lu = sum(2 * min(m, m * m - k - 1) ** 2 for k in range(m * m))   # banda de anchura m
    print(n, m * m, it_cg, round(x[(m // 2) * m + m // 2], 5), f"{ops_cg:.1e} {ops_jacobi:.1e} {ops_lu:.1e}")
```

```text
16 225 37 0.25 1.6e+05 9.6e+05 9.7e+04
32 961 75 0.25 1.4e+06 1.7e+07 1.8e+06
64 3969 146 0.25 1.1e+07 2.7e+08 3.1e+07
```

Las iteraciones del gradiente conjugado se doblan al doblar n (las de Jacobi se cuadruplican), y el centro sale a 0,25 en las tres rejillas. En operaciones, el gradiente conjugado crece como n³, Jacobi como n⁴ (y siempre muy por encima) y la LU en banda también como n⁴. Con n = 16 factorizar sale más barato; con n = 32 empatan, y con n = 64 el gradiente conjugado ya cuesta un tercio. La diferencia se agranda con la resolución, sin contar la memoria: la LU guarda unos 2m³ números y el gradiente conjugado, cuatro vectores de m². Pero la LU, una vez hecha, resuelve otro lado derecho (otra tensión en la tapa, otro reparto de cargas) por solo 4m³ operaciones, y el gradiente conjugado tiene que empezar de nuevo. Como casi siempre en este capítulo, la respuesta correcta depende de cuántas veces vayas a resolver y de cuánto quepa en memoria.

## Resumen

- `numpy.linalg` y `scipy.linalg` llaman a **LAPACK**: `gesv` (LU y resolver), `potrf` (Cholesky), `geqrf` (QR), `gelsd` (mínimos cuadrados), `syevd`/`syevr` (autovalores de simétricas), `geev` (generales) y `gesdd` (SVD). El nombre dice el tipo de número, el tipo de matriz y la operación.
- LAPACK delega las cuentas en **BLAS**. Los niveles 1 (vector-vector) y 2 (matriz-vector) hacen una o dos operaciones por dato y dependen de la memoria; el nivel 3 (matriz-matriz) hace del orden de n y aprovecha la caché. Las factorizaciones por bloques pasan casi todas sus operaciones en `gemm`.
- La LU de una matriz **dispersa** sufre **relleno**: con la numeración por filas, la rejilla de Laplace rellena toda la banda. Reordenar (mínimo grado, disección anidada) lo reduce varias veces; los resolvedores dispersos lo hacen solos.
- **Jacobi** y **Gauss-Seidel** son iteraciones **x**ₖ₊₁ = M·**x**ₖ + **c** que convergen si el radio espectral de M es menor que 1, con un número de iteraciones proporcional a κ.
- El **gradiente conjugado**, para matrices simétricas definidas positivas, minimiza ½**x**ᵀA**x** − **b**ᵀ**x** con direcciones conjugadas; solo multiplica por A y necesita del orden de √κ iteraciones. Un **precondicionador** simétrico definido positivo reduce κ.
- Densa: numpy y scipy. Dispersa mediana: resolvedor directo disperso. Muy grande o 3D: iterativo con precondicionador. Siempre: medir el residuo.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué `numpy.linalg.inv(A) @ b` es peor que `numpy.linalg.solve(A, b)` aunque las dos llamen a LAPACK? Da el coste de las dos con una matriz de n × n.</summary>

`solve` hace una LU (2n³/3 operaciones, casi todas en nivel 3) y dos sustituciones triangulares (2n², nivel 2). `inv` hace la misma LU y luego resuelve con los n lados derechos de la identidad, otras 4n³/3, para un total de 2n³, más el producto por **b**: el triple de trabajo. Y el resultado es menos preciso, porque la inversa acumula sus propios errores de redondeo antes de multiplicarse (capítulo 7). Si necesitas resolver con muchos **b**, guarda la factorización (`scipy.linalg.lu_factor` y `lu_solve`).
</details>

<details class="ej" markdown="1">
<summary>2. Comprueba con números que las direcciones del gradiente conjugado son conjugadas (pᵢᵀ·A·pⱼ ≈ 0 para i ≠ j) en la caja de 8 intervalos, y que con aritmética exacta terminaría como mucho en tantas iteraciones como incógnitas.</summary>

Hay que guardar las direcciones; con una copia del bucle que las vaya añadiendo a una lista:

```python
aplicar, b, m = caja_laplace(8)
x, r, dirs = [0.0] * len(b), b[:], []
p, rr = r[:], sum(t * t for t in r)
for k in range(len(b)):
    if math.sqrt(rr) < 1e-14:
        break
    dirs.append(p)
    ap = aplicar(p)
    alfa = rr / sum(s * t for s, t in zip(p, ap))
    x = [s + alfa * t for s, t in zip(x, p)]
    r = [s - alfa * t for s, t in zip(r, ap)]
    rr_nuevo = sum(t * t for t in r)
    p = [s + rr_nuevo / rr * t for s, t in zip(r, p)]
    rr = rr_nuevo
peor = max(abs(sum(s * t for s, t in zip(dirs[i], aplicar(dirs[j]))))
           / math.sqrt(sum(s * t for s, t in zip(dirs[i], aplicar(dirs[i])))
                       * sum(s * t for s, t in zip(dirs[j], aplicar(dirs[j]))))
           for i in range(len(dirs)) for j in range(i))
print(len(b), len(dirs), peor < 1e-9)  # => 49 21 True
```

La caja de 8 intervalos tiene 49 incógnitas, y el método llega al residuo 10⁻¹⁴ en 21 iteraciones, menos de la mitad. No es casualidad: con aritmética exacta termina en tantos pasos como autovalores **distintos** de A intervienen en **b**. Los autovectores de la caja son senos por senos (como en la separación de variables), **b** solo tiene componente en los simétricos respecto al eje vertical, y entre esos hay autovalores repetidos; contándolos salen justo 21. El coseno entre dos direcciones en el producto escalar de A es del orden de 10⁻¹⁰: son conjugadas hasta el redondeo. En problemas grandes, el redondeo va destruyendo poco a poco la conjugación y la terminación finita no se cumple, por eso el gradiente conjugado se usa como método iterativo y se para por el residuo, no por el número de pasos.
</details>

<details class="ej" markdown="1">
<summary>3. Un simulador de circuitos resuelve en cada paso de tiempo un sistema con la matriz del análisis nodal modificado del capítulo 9, de 50.000 incógnitas y unos 6 no nulos por fila. La matriz no cambia mientras no cambie el paso. ¿Factorizarías o iterarías? ¿Y si el circuito tuviera transistores?</summary>

Factorizar, sin dudarlo. La matriz es dispersa, de tamaño mediano, y no es simétrica definida positiva en general (las fuentes de tensión del análisis nodal modificado añaden filas con ceros en la diagonal), así que el gradiente conjugado no sirve, y GMRES necesitaría un buen precondicionador. Un circuito es un grafo bastante irregular, con relleno moderado tras un buen reordenamiento (los resolvedores de SPICE, como KLU, están pensados para eso). Y sobre todo: la misma matriz se usa en miles de pasos de tiempo, así que la factorización se hace una vez y cada paso cuesta solo dos sustituciones triangulares, del orden de los no nulos del factor (capítulo 6).

Con transistores, el circuito es no lineal y cada paso resuelve un Newton-Raphson (capítulo 9 de *Sistemas eléctricos de potencia*): la matriz es el jacobiano y cambia en cada iteración, pero su **patrón** no, porque las conexiones son las mismas. Los simuladores hacen el análisis simbólico (reordenamiento y patrón del relleno) una sola vez y solo repiten la factorización numérica, que es más barata.
</details>
