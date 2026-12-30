# La factorización LU

La eliminación del capítulo 5 mezcla dos trabajos: transformar la matriz, que cuesta unas 2n³/3 operaciones, y arrastrar el lado derecho, que cuesta unas n². Si mañana la pila del puente da 8,4 V en lugar de 9, o si quieres ver qué pasa al inyectar una corriente en otro nodo, la eliminación lo rehace todo desde el principio, aunque la matriz G no haya cambiado ni en un número. En un análisis transitorio, donde el simulador resuelve el mismo circuito miles de veces con lados derechos distintos, eso es tirar casi todo el trabajo.

La salida es guardar la eliminación: apuntar los multiplicadores en una matriz triangular inferior L y quedarse con la triangular superior U. Entonces A = L·U, y cada sistema nuevo se resuelve con dos sustituciones de n² operaciones. En este capítulo vas a ver de dónde sale esa igualdad, cómo se combina con el pivoteo (PA = LU), cuánto se ahorra al barrer muchos lados derechos y cómo una matriz simétrica definida positiva, como la del puente, admite una versión que cuesta la mitad: la factorización de Cholesky.

## La eliminación guardada

Vuelve al puente en milisiemens. La eliminación usó tres multiplicadores: m₂₁ = −11/126 y m₃₁ = −5/126 en el paso 1, y m₃₂ = −143/895 en el paso 2. Colócalos debajo de la diagonal de una matriz con unos en la diagonal, cada uno en la posición del cero que ayudó a crear, y pon al lado la matriz triangular a la que llegó la eliminación:

```python
from fractions import Fraction


def ms(ohmios):
    return Fraction(1000, ohmios)


G = [[ms(100) + ms(1000) + ms(2200), -ms(1000), -ms(2200)],
     [-ms(1000), ms(1000) + ms(2200) + ms(4700), -ms(4700)],
     [-ms(2200), -ms(4700), ms(2200) + ms(1000) + ms(4700)]]


def lu_sin_pivoteo(A):
    """L con unos en la diagonal y los multiplicadores debajo; U, la matriz eliminada."""
    n = len(A)
    U = [fila[:] for fila in A]
    L = [[Fraction(int(i == j)) for j in range(n)] for i in range(n)]
    for k in range(n - 1):
        for r in range(k + 1, n):
            L[r][k] = U[r][k] / U[k][k]
            U[r] = [x - L[r][k] * y for x, y in zip(U[r], U[k])]
    return L, U


def producto(A, B):
    return [[sum(a * b for a, b in zip(fila, col)) for col in zip(*B)] for fila in A]


L, U = lu_sin_pivoteo(G)
print(L[1][0], L[2][0], L[2][1])  # => -11/126 -5/126 -143/895
print(producto(L, U) == G)  # => True
```

L·U reproduce G **exactamente**. Con cuatro decimales:

![Igualdad de matrices de tres por tres: G igual a L por U. G tiene en la diagonal 11,4545, 1,6673 y 1,6673; fuera, −1 en las posiciones (1, 2) y (2, 1), −0,4545 en (1, 3) y (3, 1) y −0,2128 en (2, 3) y (3, 2). L tiene unos en la diagonal, ceros encima y, resaltados en amarillo, los multiplicadores debajo: −0,0873 en (2, 1), −0,0397 en (3, 1) y −0,1598 en (3, 2). U tiene ceros debajo de la diagonal; su primera fila es 11,4545, −1, −0,4545; la segunda, 0, 1,58, −0,2524, y la tercera, 0, 0, 1,6089, con los pivotes de la diagonal resaltados en azul.](figures/06-lu-bridge.svg "G = L·U: los multiplicadores de la eliminación en L y la matriz eliminada en U")

Eso es la **factorización LU**: escribir A como el producto de una matriz triangular inferior con unos en la diagonal (L, de *lower*) y una triangular superior (U, de *upper*). La viste usada en el capítulo 4 de *Sistemas eléctricos de potencia* para resolver con la Ybus; aquí vas a ver por qué funciona.

## Por qué L·U da A

Cada paso de la eliminación se puede escribir como una multiplicación por la izquierda. Restar a la fila 2 m₂₁ veces la fila 1 y a la fila 3 m₃₁ veces la fila 1 es multiplicar por

```text
       |  1     0   0 |
  E₁ = | −m₂₁   1   0 |
       | −m₃₁   0   1 |
```

porque la fila 2 de E₁·A es (−m₂₁)·(fila 1 de A) + 1·(fila 2 de A), y lo mismo con la 3 (es la lectura del producto por filas del capítulo 4: cada fila del resultado combina las filas de A con los coeficientes de la fila de E₁). Igual, el paso 2 es E₂, la identidad con −m₃₂ en la posición (3, 2). La eliminación completa dice

E₂·E₁·G = U

Cada Eₖ se deshace sumando lo que se restó: su inversa es la misma matriz con los multiplicadores cambiados de signo. Multiplicando por las inversas, G = E₁⁻¹·E₂⁻¹·U. Lo que falta ver es que E₁⁻¹·E₂⁻¹ es justo la matriz L de los multiplicadores en su sitio, sin mezclar:

```python
def identidad(n):
    return [[Fraction(int(i == j)) for j in range(n)] for i in range(n)]


m21, m31, m32 = L[1][0], L[2][0], L[2][1]
E1, E2 = identidad(3), identidad(3)
E1[1][0], E1[2][0], E2[2][1] = -m21, -m31, -m32
print(producto(producto(E2, E1), G) == U)  # => True

E1_inv, E2_inv = identidad(3), identidad(3)
E1_inv[1][0], E1_inv[2][0], E2_inv[2][1] = m21, m31, m32
print(producto(E1_inv, E2_inv) == L)  # => True
print(producto(E2, E1)[2][0] == -m31 + m32 * m21)  # => True
```

El orden importa. E₁⁻¹·E₂⁻¹ deja cada multiplicador en su casilla y nada más, pero el producto en el otro orden, E₂·E₁ (lo que lleva de G a U), tiene en la casilla (3, 1) una mezcla, −m₃₁ + m₃₂·m₂₁: el paso 2 resta a la fila 3 un múltiplo de una fila 2 que ya llevaba dentro parte de la fila 1. Al multiplicar las inversas en el orden E₁⁻¹·E₂⁻¹, en cambio, cada factor suma a las filas de debajo una fila de la identidad que el siguiente no ha tocado, y no se cruzan. Por eso la «eliminación guardada» es tan barata de guardar: L no hay que calcularla, es la lista de multiplicadores tal cual.

**Teorema**: si la eliminación sin intercambios no encuentra ningún pivote nulo, A = L·U, con L triangular inferior con unos en la diagonal y U triangular superior; y esa factorización es **única**. La existencia es el argumento de arriba con n − 1 pasos. La unicidad: si L₁·U₁ = L₂·U₂ con todas invertibles, entonces L₂⁻¹·L₁ = U₂·U₁⁻¹; el lado izquierdo es triangular inferior con unos en la diagonal y el derecho, triangular superior, así que los dos son diagonales con unos: la identidad, y L₁ = L₂, U₁ = U₂. (Usa dos hechos que se comprueban multiplicando: el producto de triangulares inferiores es triangular inferior, y la inversa también.)

Un detalle de memoria: L tiene unos en la diagonal que no hace falta guardar, así que L y U caben juntas en una sola matriz de n × n, L debajo de la diagonal y U en ella y encima. Es lo que hacía `factorizar_lu` en el capítulo 4 de *Sistemas eléctricos de potencia*, y lo que hacen las bibliotecas de verdad (capítulo 24): la factorización se escribe encima de la matriz original y no ocupa ni un byte más.

## Resolver con L y U

Con A = L·U, el sistema A·**x** = **b** es L·(U·**x**) = **b**. Llamando **y** = U·**x**, se resuelve en dos tiempos:

1. **L·y = b**, de arriba abajo (**sustitución hacia delante**): la primera fila dice y₁ = b₁; la segunda, m₂₁·y₁ + y₂ = b₂, y así. Como la diagonal de L son unos, no hay divisiones.
2. **U·x = y**, de abajo arriba: la sustitución hacia atrás del capítulo 5.

```python
def adelante(L, b):
    """Resuelve L·y = b con L triangular inferior con unos en la diagonal."""
    y = []
    for k in range(len(L)):
        y.append(b[k] - sum(L[k][j] * y[j] for j in range(k)))
    return y


def atras(U, y):
    n = len(U)
    x = [0] * n
    for k in reversed(range(n)):
        x[k] = (y[k] - sum(U[k][j] * x[j] for j in range(k + 1, n))) / U[k][k]
    return x


y = adelante(L, [Fraction(90), 0, 0])
print(y)  # => [Fraction(90, 1), Fraction(55, 7), Fraction(864, 179)]
print(atras(U, y))  # => [Fraction(972, 115), Fraction(627, 115), Fraction(3, 1)]
```

**y** es exactamente la última columna de la matriz ampliada del capítulo 5 (90; 7,8571; 4,8268): la sustitución hacia delante repite, sobre **b** solo, las restas que la eliminación hacía sobre la columna de la derecha. La solución vuelve a ser Vt = 972/115 V, Va = 627/115 V y Vb = 3 V.

El coste: la fila k de la sustitución hacia delante hace k − 1 multiplicaciones y k − 1 restas, n² − n en total; la de atrás, n². Unas **2n² operaciones por lado derecho**, frente a las 2n³/3 de factorizar. Con n = 1000, 2·10⁶ frente a 6,7·10⁸: una solución nueva cuesta 300 veces menos que factorizar.

### Barrer la pila

¿Qué tensiones da el puente con la pila a 6, 7,5, 9 o 12 V? Con la LU hecha, cada tensión es un lado derecho nuevo, (V/100 S, 0, 0), y dos sustituciones:

```python
for pila in (6, 7.5, 9, 12):
    b = [Fraction(pila) * ms(100), 0, 0]
    vt, va, vb = atras(U, adelante(L, b))
    print(pila, round(float(vt), 4), round(float(va), 4), round(float(vb), 4))
print([float(v) for v in atras(U, adelante(L, [ms(100) * 12, 0, 0]))][2])  # => 4.0
```

```text
6 5.6348 3.6348 2.0
7.5 7.0435 4.5435 2.5
9 8.4522 5.4522 3.0
12 11.2696 7.2696 4.0
```

En un circuito lineal, por superposición, todo escala con la pila (con 12 V, Vb = 3·12/9 = 4 V) y bastaría una solución multiplicada por un número. El ejemplo sirve para ver el mecanismo, que funciona igual cuando lo que cambia no es una escala, como en el transitorio de la sección «Con el ordenador», donde cada lado derecho depende de la solución anterior.

## Cuando hay que cambiar filas: PA = LU

La eliminación del capítulo 5 con pivoteo parcial intercambia filas. ¿Sigue habiendo una LU? Sí, de la matriz con las filas reordenadas. Si apuntas los intercambios en una lista `perm` (perm[k] dice qué fila de la A original acabó en la posición k), lo que se factoriza es la matriz A con sus filas en ese orden:

**P·A = L·U**

donde P es una **matriz de permutación**: la identidad con las filas reordenadas, que al multiplicar por la izquierda reordena las filas de A. En el código nunca se construye P; basta con la lista. Para resolver A·**x** = **b**, se reordena **b** igual (P·**b**) y se hacen las dos sustituciones: L·U·**x** = P·**b**.

```python
def lu_pivoteo(A):
    """Factorización P·A = L·U en el sitio. Devuelve la matriz combinada y la permutación."""
    n = len(A)
    F = [list(map(float, fila)) for fila in A]
    perm = list(range(n))
    for k in range(n - 1):
        p = max(range(k, n), key=lambda r: abs(F[r][k]))
        if F[p][k] == 0:
            raise ValueError("matriz singular")
        F[k], F[p] = F[p], F[k]
        perm[k], perm[p] = perm[p], perm[k]
        for r in range(k + 1, n):
            F[r][k] /= F[k][k]
            for j in range(k + 1, n):
                F[r][j] -= F[r][k] * F[k][j]
    if F[n - 1][n - 1] == 0:
        raise ValueError("matriz singular")
    return F, perm


def resolver_lu(F, perm, b):
    n = len(F)
    y = [float(b[perm[k]]) for k in range(n)]
    for k in range(n):
        for j in range(k):
            y[k] -= F[k][j] * y[j]
    for k in reversed(range(n)):
        for j in range(k + 1, n):
            y[k] -= F[k][j] * y[j]
        y[k] /= F[k][k]
    return y


F, perm = lu_pivoteo([[1e-20, 1.0], [1.0, 1.0]])
print(perm, F)  # => [1, 0] [[1.0, 1.0], [1e-20, 1.0]]
print(resolver_lu(F, perm, [1.0, 2.0]))  # => [1.0, 1.0]
```

El sistema del pivote diminuto del capítulo 5 vuelve a salir bien: la permutación [1, 0] dice que la fila 2 original va primero, el multiplicador guardado es 10⁻²⁰ y U = [[1, 1], [0, 1]]. Que el intercambio se aplique a toda la fila de F, incluidos los multiplicadores ya guardados a su izquierda, no es un descuido: esos multiplicadores pertenecen a la fila, y al moverla se mueven con ella. Una comprobación con una matriz cualquiera:

```python
import random

rng = random.Random(2026)
n = 6
A = [[rng.uniform(-1, 1) for _ in range(n)] for _ in range(n)]
F, perm = lu_pivoteo(A)
L6 = [[F[i][j] if j < i else float(i == j) for j in range(n)] for i in range(n)]
U6 = [[F[i][j] if j >= i else 0.0 for j in range(n)] for i in range(n)]
PA = [A[perm[k]] for k in range(n)]
LU = [[sum(L6[i][k] * U6[k][j] for k in range(n)) for j in range(n)] for i in range(n)]
print(max(abs(PA[i][j] - LU[i][j]) for i in range(n) for j in range(n)) < 1e-15)  # => True
print(perm != list(range(n)), all(abs(F[i][j]) <= 1 for i in range(n) for j in range(i)))  # => True True
```

P·A y L·U coinciden hasta el redondeo, la permutación no es la trivial (ha habido intercambios) y todos los multiplicadores cumplen |m| ≤ 1, que es lo que garantiza el pivoteo parcial.

**Teorema**: toda matriz cuadrada invertible tiene una factorización P·A = L·U con pivoteo parcial. (La eliminación con intercambios nunca se queda sin pivote si la matriz es invertible: si en la columna k todos los candidatos fueran cero, las k primeras columnas de la matriz eliminada serían dependientes, y la matriz no sería invertible; el capítulo 11 lo formaliza con el rango.) Sin intercambios, en cambio, una matriz invertible puede no tener LU: [[0, 1], [1, 0]] no la tiene, porque su primer pivote es cero, y su P·A con P = [[0, 1], [1, 0]] es la identidad.

## Muchos lados derechos, una factorización

Las cuentas de la LU y de las sustituciones se comprueban contando, como en el capítulo 5. Factorizar cuesta lo mismo que eliminar sin lado derecho, 2n³/3 − n²/2 − n/6; cada resolución, n² − n hacia delante y n² hacia atrás:

```python
def contar_lu(n):
    """Operaciones de lu_pivoteo y de una resolución, contadas recorriendo los mismos bucles."""
    fact = sum(1 + 2 * (n - k - 1) for k in range(n - 1) for _ in range(k + 1, n))
    solucion = sum(2 * k for k in range(n)) + sum(2 * (n - k - 1) + 1 for k in range(n))
    return fact, solucion


for n in (3, 100, 1000):
    fact, sol = contar_lu(n)
    print(n, fact, sol, fact == (4 * n**3 - 3 * n**2 - n) // 6, sol == 2 * n**2 - n)
```

```text
3 13 15 True True
100 661650 19900 True True
1000 666166500 1999000 True True
```

Si hay que resolver k sistemas con la misma matriz, la LU cuesta 2n³/3 + k·2n², frente a k·(2n³/3 + 2n²) si se elimina cada vez. Con n = 1000 y k = 1000 pasos de un transitorio, 2,7·10⁹ operaciones frente a 6,7·10¹¹: 250 veces menos. Es lo que hace SPICE en un análisis transitorio de un circuito lineal con paso fijo: factoriza una vez y en cada paso solo sustituye. (Con componentes no lineales, como diodos y transistores, la matriz cambia en cada iteración de Newton, capítulo 8 de *Cálculo*, y hay que refactorizar; los simuladores reutilizan entonces el **orden** de eliminación y la estructura de ceros, que no cambian, como verás en el capítulo 9.)

## Cholesky: la mitad para las simétricas definidas positivas

La matriz del puente es simétrica, y la LU no lo aprovecha: guarda L y U por separado aunque, como se ve en la figura, tienen una relación estrecha. Divide cada fila de U por su pivote:

```python
D = [U[k][k] for k in range(3)]
print([[U[i][j] / D[i] for j in range(3)] == [L[j][i] for j in range(3)] for i in range(3)])  # => [True, True, True]
```

Cada fila de U dividida por su pivote es la columna correspondiente de L: U = D·Lᵀ, con D la diagonal de los pivotes, y G = L·D·Lᵀ. Si además todos los pivotes son positivos, se puede repartir D a partes iguales entre los dos lados, con √D: G = (L·√D)·(L·√D)ᵀ. Esa es la **factorización de Cholesky**:

**A = C·Cᵀ**, con C triangular inferior y diagonal positiva.

¿Cuándo son positivos todos los pivotes? Cuando la matriz es **simétrica definida positiva**: simétrica y con **x**ᵀ·A·**x** > 0 para todo **x** ≠ **0**. El capítulo 17 estudia esta propiedad a fondo (formas cuadráticas, autovalores, criterios); aquí basta con ver por qué la cumple la matriz de un circuito de resistencias. Para el puente, desarrollando el producto:

**v**ᵀ·G·**v** = Gs·Vt² + G1·(Vt − Va)² + G2·Va² + G3·(Vt − Vb)² + G4·Vb² + G5·(Va − Vb)²

que es la **potencia** que disiparían las resistencias si los nodos estuvieran a las tensiones **v** (cada término es G·ΔV²). Es una suma de términos no negativos, y solo vale cero si todas las diferencias son cero y los nodos unidos a masa están a 0 V, es decir, si **v** = **0**: con que haya un camino a masa desde cada nodo, la matriz es definida positiva. Sin ese camino (el nodo flotante del capítulo 5) hay un **v** ≠ **0** con potencia nula y la matriz es singular.

```python
def cholesky(A):
    """C triangular inferior con A = C·Cᵀ; falla si A no es simétrica definida positiva."""
    n = len(A)
    C = [[0.0] * n for _ in range(n)]
    for j in range(n):
        d = A[j][j] - sum(C[j][k] ** 2 for k in range(j))
        if d <= 0:
            raise ValueError(f"no es definida positiva (pivote {d:.3g} en la columna {j})")
        C[j][j] = d ** 0.5
        for i in range(j + 1, n):
            C[i][j] = (A[i][j] - sum(C[i][k] * C[j][k] for k in range(j))) / C[j][j]
    return C


Gf = [[float(g) for g in fila] for fila in G]
C = cholesky(Gf)
print([round(C[k][k] ** 2, 4) for k in range(3)])  # => [11.4545, 1.58, 1.6089]
```

Los cuadrados de la diagonal de C son los pivotes de la eliminación (11,4545; 1,58; 1,6089), como predecía G = L·D·Lᵀ. Para resolver, las dos sustituciones de la LU no sirven tal cual (la de delante supone unos en la diagonal), así que se escriben dos propias, una con C y otra con Cᵀ:

```python
def resolver_cholesky(C, b):
    n = len(C)
    y = [0.0] * n
    for i in range(n):
        y[i] = (b[i] - sum(C[i][k] * y[k] for k in range(i))) / C[i][i]
    x = [0.0] * n
    for i in reversed(range(n)):
        x[i] = (y[i] - sum(C[k][i] * x[k] for k in range(i + 1, n))) / C[i][i]
    return x


v = resolver_cholesky(C, [90.0, 0.0, 0.0])
print([round(t, 10) for t in v])  # => [8.452173913, 5.452173913, 3.0]
```

Lo que se gana:

- **La mitad de trabajo y de memoria.** Solo se calcula y se guarda C, un triángulo. El bucle hace unas n³/6 multiplicaciones y otras tantas restas: **n³/3** operaciones, frente a 2n³/3 de la LU (más n raíces cuadradas, que no cambian el orden).
- **Sin pivoteo.** En una matriz definida positiva, los pivotes de Cholesky son siempre positivos y la factorización es estable sin intercambiar nada: los elementos de C cumplen cᵢⱼ² ≤ aᵢᵢ (porque la fila i de C·Cᵀ en la diagonal es la suma de los cuadrados de la fila i de C), así que no pueden crecer.
- **Un test gratis.** Si la raíz encuentra un número negativo o cero, la matriz **no** es definida positiva. Es, de hecho, la forma más barata de comprobarlo.

Ese test tiene un uso inmediato. En el análisis nodal modificado (capítulo 9), una fuente de tensión añade una fila y una columna con un cero en la diagonal. La matriz sigue siendo simétrica, pero ya no es definida positiva, y Cholesky lo detecta en cuanto llega a esa fila:

```python
# Nodo 1 con 1 mS a masa, y una fuente de tensión entre el nodo 1 y masa (MNA, en mS).
mna = [[1.0, 1.0],
       [1.0, 0.0]]
try:
    cholesky(mna)
except ValueError as e:
    print(e)  # => no es definida positiva (pivote -1 en la columna 1)
```

Los programas reales usan Cholesky (con orden de eliminación disperso) para las matrices nodales de circuitos de resistencias, las de rigidez de elementos finitos y las ecuaciones normales del capítulo 13; para el MNA con fuentes, una LU con pivoteo, o una variante simétrica indefinida (L·D·Lᵀ con pivotes de 2 × 2) que no veremos.

## Con el ordenador

Añade al puente dos condensadores de 1 µF, de a a masa y de b a masa, con los dos descargados. En t = 0 se conecta la pila. ¿Cómo llegan Va y Vb a sus valores de continua?

El método es el del capítulo 17 de *Circuitos*: con **Euler implícito** y un paso h, la corriente de un condensador entre un instante y el siguiente se aproxima por i = C·(vₖ₊₁ − vₖ)/h, que es una conductancia C/h en paralelo con una fuente de corriente C·vₖ/h (el **modelo compañero**). En cada paso, el circuito es de continua:

(G + C/h)·**v**ₖ₊₁ = **i** + (C/h)·**v**ₖ

donde C/h solo suma en la diagonal de a y de b. La matriz G + C/h **no cambia** de un paso a otro; solo cambia el lado derecho. Con milisiemens, microfaradios y milisegundos, C/h sale directamente en mS:

```python
h = 0.05                     # ms
c_h = 1.0 / h                # 1 µF / 0,05 ms = 20 mS
A = [fila[:] for fila in Gf]
A[1][1] += c_h
A[2][2] += c_h
F, perm = lu_pivoteo(A)      # una sola vez

v = [0.0, 0.0, 0.0]
traza = {}
for paso in range(1, 201):
    b = [90.0, c_h * v[1], c_h * v[2]]
    v = resolver_lu(F, perm, b)
    if paso in (1, 10, 20, 60, 100, 200):
        traza[round(paso * h, 2)] = [round(t, 4) for t in v]
for t, valores in traza.items():
    print(t, valores)
print(traza[10.0])  # => [8.4522, 5.4522, 3.0]
print(perm)  # => [0, 1, 2]
```

```text
0.05 [7.8958, 0.3661, 0.1692]
0.5 [8.1479, 2.7226, 1.3376]
1.0 [8.2962, 4.077, 2.0945]
3.0 [8.4412, 5.3596, 2.9275]
5.0 [8.4514, 5.4457, 2.9946]
10.0 [8.4522, 5.4522, 3.0]
```

![Gráfica de las tres tensiones del puente con dos condensadores de 1 µF (de a a masa y de b a masa) desde que se conecta la pila, entre 0 y 6 ms, con un paso de 0,05 ms. Vt arranca en 7,9 V, porque el nodo t no tiene condensador y sube al instante, y llega a 8,45 V. Va sube desde 0 y se acerca a 5,45 V, y Vb sube más despacio y se acerca a 3 V; a los 5 ms las tres están a menos de un 0,2 % de sus valores de continua, que rotulan las curvas: 972/115 V, 627/115 V y 3 V.](figures/06-bridge-transient.svg "El transitorio del puente con dos condensadores: doscientas resoluciones con una sola LU")

Las tres tensiones acaban en las de continua: a los 10 ms el puente ya no se distingue del de los capítulos anteriores, porque los condensadores cargados no llevan corriente. Vt salta en el primer paso a 7,9 V (el nodo t no tiene condensador y responde al instante) y Va y Vb suben con constantes de tiempo del orden de un milisegundo. El pivoteo no ha cambiado ninguna fila (perm = [0, 1, 2]): añadir C/h a la diagonal la hace aún más dominante.

El balance de trabajo, con las cuentas de la sección anterior: una factorización de 13 operaciones y 200 resoluciones de 15, 3013 en total, frente a 200·(13 + 15) = 5600 si se eliminara en cada paso. Con 3 incógnitas el ahorro es modesto; con un circuito de 1000 nodos y 10.000 pasos, son 6,7·10⁸ + 2·10¹⁰ frente a 6,7·10¹²: unas 320 veces menos. Y si el paso h cambia, la matriz cambia y hay que refactorizar: por eso los simuladores con paso variable intentan no cambiarlo en cada instante.

## Resumen

- La **factorización LU** guarda la eliminación: L, triangular inferior con unos en la diagonal, lleva los multiplicadores en las casillas de los ceros que crearon; U es la matriz eliminada. A = L·U, y es única si existe.
- Cada paso de la eliminación es multiplicar por una matriz elemental Eₖ; las inversas, multiplicadas en orden, dejan cada multiplicador en su sitio sin mezclarse, y por eso L sale gratis.
- Resolver con la LU son dos sustituciones, **L·y = b** hacia delante y **U·x = y** hacia atrás: unas **2n²** operaciones por lado derecho, frente a 2n³/3 de factorizar. **y** es la columna derecha de la eliminación del capítulo 5.
- Con pivoteo parcial, **P·A = L·U**: se guarda la permutación como una lista y se reordena **b** antes de sustituir. Toda matriz invertible la tiene; sin intercambios, no siempre ([[0, 1], [1, 0]]).
- Para k lados derechos con la misma matriz: 2n³/3 + k·2n² en lugar de k·2n³/3. Es lo que hace un simulador en un transitorio lineal de paso fijo.
- Una matriz **simétrica definida positiva** (**x**ᵀ·A·**x** > 0 si **x** ≠ **0**) admite la **factorización de Cholesky** A = C·Cᵀ: n³/3 operaciones, la mitad de memoria, sin pivoteo, y falla si la matriz no es definida positiva. La matriz nodal de un circuito de resistencias con camino a masa lo es (**v**ᵀ·G·**v** es la potencia disipada); la del MNA con fuentes de tensión, no.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Calcula a mano la LU de A = [[2, 1], [6, 8]] y resuelve A·x = (3, 22) con las dos sustituciones. ¿Qué pasa si intentas la LU sin intercambios de [[0, 1], [1, 1]]?</summary>

El único multiplicador es m₂₁ = 6/2 = 3. Restar 3 veces la fila 1 a la fila 2 deja (0, 8 − 3) = (0, 5), así que

```text
  L = | 1  0 |     U = | 2  1 |
      | 3  1 |         | 0  5 |
```

Comprobación: L·U = [[2, 1], [3·2, 3·1 + 5]] = [[2, 1], [6, 8]]. Hacia delante, y₁ = 3 e y₂ = 22 − 3·3 = 13. Hacia atrás, x₂ = 13/5 = 2,6 y x₁ = (3 − 2,6)/2 = 0,2. Sustituyendo: 2·0,2 + 2,6 = 3 y 6·0,2 + 8·2,6 = 22.

Con [[0, 1], [1, 1]], el primer pivote es 0 y el multiplicador sería 1/0: no hay LU sin intercambios. La matriz es invertible (su determinante es −1), y al intercambiar las filas queda [[1, 1], [0, 1]], que ya es triangular: L = I y U = [[1, 1], [0, 1]] con P el intercambio. Que la LU sin pivotar exista depende del orden de las ecuaciones, no del sistema.
</details>

<details class="ej" markdown="1">
<summary>2. Comprueba con Cholesky que la matriz [[4, 2, 2], [2, 5, 3], [2, 3, a]] es definida positiva para a = 6 y no lo es para a = 2. ¿A partir de qué valor de a lo es?</summary>

```python
def prueba_cholesky(a):
    try:
        C = cholesky([[4.0, 2.0, 2.0], [2.0, 5.0, 3.0], [2.0, 3.0, float(a)]])
        return [round(C[k][k], 4) for k in range(3)]
    except ValueError as e:
        return str(e)


print(prueba_cholesky(6))  # => [2.0, 2.0, 2.0]
print(prueba_cholesky(2))  # => no es definida positiva (pivote 0 en la columna 2)
print(prueba_cholesky(2.01))  # => [2.0, 2.0, 0.1]
```

Sigue el algoritmo con a cualquiera: c₁₁ = √4 = 2; c₂₁ = 2/2 = 1 y c₃₁ = 2/2 = 1; c₂₂ = √(5 − 1²) = 2; c₃₂ = (3 − c₃₁·c₂₁)/c₂₂ = (3 − 1)/2 = 1; y el último pivote es a − c₃₁² − c₃₂² = a − 2. Así que la matriz es definida positiva si y solo si **a > 2**: los dos primeros pivotes no dependen de a y son positivos, y el tercero lo es solo si a > 2.

Con a = 2 el pivote es exactamente 0: la matriz es **semidefinida** (**x**ᵀ·A·**x** ≥ 0, pero vale 0 para algún **x** ≠ **0**) y singular. Ese **x** sale de resolver A·**x** = **0** con x₃ = 1: las dos primeras ecuaciones, 4x₁ + 2x₂ = −2 y 2x₁ + 5x₂ = −3, dan x₂ = −1/2 y x₁ = −1/4, y la tercera se cumple sola. Multiplicando por −4, **x** = (1, 2, −4):

```python
A2 = [[4, 2, 2], [2, 5, 3], [2, 3, 2]]
x = [1, 2, -4]
print([sum(a * b for a, b in zip(fila, x)) for fila in A2])  # => [0, 0, 0]
```

Lo importante es la regla: en Cholesky, el pivote k es lo que queda de aₖₖ después de restar lo que ya explican las columnas anteriores, y la matriz es definida positiva exactamente cuando todos esos restos son positivos.
</details>

<details class="ej" markdown="1">
<summary>3. Un simulador resuelve el transitorio de una red RC de 2000 nodos con 50.000 pasos fijos. Cuenta las operaciones con una factorización por paso y con una sola factorización. ¿Qué cambia si el simulador usa paso variable y lo cambia cada 100 pasos?</summary>

Con n = 2000, factorizar cuesta 2n³/3 ≈ 5,3·10⁹ operaciones y cada resolución, 2n² = 8·10⁶.

- Factorizando en cada paso: 50.000·(5,3·10⁹ + 8·10⁶) ≈ 2,7·10¹⁴.
- Con una sola LU: 5,3·10⁹ + 50.000·8·10⁶ = 5,3·10⁹ + 4·10¹¹ ≈ 4,05·10¹¹. Unas 660 veces menos, y casi todo el trabajo está ya en las sustituciones.
- Con el paso cambiando cada 100 pasos, hay que refactorizar 500 veces: 500·5,3·10⁹ + 4·10¹¹ ≈ 3,1·10¹². Sigue siendo 90 veces mejor que factorizar siempre, pero 8 veces peor que el paso fijo. Por eso un simulador con control de paso cambia h solo cuando el error estimado lo exige, y en saltos grandes (doblar o dividir entre dos), no en cada paso.

Todo esto supone una matriz llena. Una red RC real es dispersa (cada nodo toca a unos pocos), y con una LU dispersa (capítulo 9) tanto la factorización como las sustituciones cuestan del orden de n con un factor pequeño, no n³ y n²: las proporciones cambian, pero la idea de factorizar una vez y sustituir muchas sigue siendo la que manda.
</details>
