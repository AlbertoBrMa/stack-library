# Diagonalización

Una población de truchas con dos clases de edad, un filtro digital, la sucesión de Fibonacci, el reparto de probabilidad de una cadena de Markov: todos siguen una regla de la forma **x**ₖ₊₁ = A·**x**ₖ, y la pregunta práctica siempre es qué pasa a largo plazo. ¿La población crece o se extingue? ¿El filtro oscila, se apaga o se desboca? Calcular A¹⁰⁰⁰ multiplicando mil veces responde para un caso concreto, pero no explica nada ni dice qué cambiaría si un coeficiente fuese otro.

El capítulo 15 dio la clave: en la dirección de un autovector, aplicar A es multiplicar por un número. Si hay **bastantes** autovectores para formar una base, cualquier vector se descompone en trozos que evolucionan cada uno por su lado, y la matriz, vista en esa base, es **diagonal**. En este capítulo vas a escribir esa idea como una factorización, A = P·D·P⁻¹; a usarla para calcular potencias, sacar la fórmula cerrada de Fibonacci y decidir si un sistema discreto crece o se apaga; a ver qué pasa cuando no hay bastantes autovectores; y a reconocer en las componentes simétricas de *Sistemas eléctricos de potencia* una diagonalización de la que todas las redes trifásicas se benefician a la vez. Necesitas el cambio de base del capítulo 10 y los autovalores del 15.

## Cambiar a la base de autovectores

Vuelve a A = [[3, 2], [1, 4]], con autovalores 5 y 2 y autovectores **v**₁ = (1, 1) y **v**₂ = (2, −1). Escribe las dos ecuaciones A·**v**₁ = 5·**v**₁ y A·**v**₂ = 2·**v**₂ a la vez, poniendo los autovectores como columnas de una matriz P:

```text
A · | 1   2 |  =  | 5   4 |  =  | 1   2 | · | 5  0 |
    | 1  −1 |     | 5  −2 |     | 1  −1 |   | 0  2 |
        P                           P          D
```

La columna j de A·P es A por la columna j de P (capítulo 4), es decir, A·**v**ⱼ; y la columna j de P·D es la columna j de P multiplicada por el elemento j de la diagonal, λⱼ·**v**ⱼ. Así que **A·P = P·D** dice, columna a columna, que las columnas de P son autovectores. Si P es invertible, se puede despejar:

**A = P·D·P⁻¹**

**Definición.** Una matriz cuadrada A es **diagonalizable** si existen una matriz invertible P y una diagonal D con A = P·D·P⁻¹. Se dice también que A es **semejante** a D.

La factorización se lee de derecha a izquierda, como una cadena de tres transformaciones aplicadas a un vector **x**:

1. P⁻¹·**x** da las **coordenadas de x en la base de autovectores** (capítulo 10): los números c₁ y c₂ con **x** = c₁·**v**₁ + c₂·**v**₂.
2. D multiplica cada coordenada por su autovalor: c₁ por 5 y c₂ por 2, cada una por su lado.
3. P vuelve a la base de siempre: 5c₁·**v**₁ + 2c₂·**v**₂.

En la base de autovectores, A no mezcla nada: es un escalado distinto en cada eje. La figura lo enseña con la rejilla formada por las rectas paralelas a **v**₁ y a **v**₂: A lleva el paralelogramo de lados **v**₁ y **v**₂ al de lados 5·**v**₁ y 2·**v**₂, y la rejilla inclinada, a otra rejilla inclinada con los mismos ejes.

![Plano de −9,5 a 9,5 con una rejilla gris inclinada de rectas paralelas a v1 = (1, 1) y a v2 = (2, −1). Cerca del origen, un paralelogramo pequeño relleno de azul claro con lados v1 y v2, dibujados como flechas negras. Encima, más grande y relleno de amarillo claro, el paralelogramo imagen por A, de lados 5·v1 = (5, 5) y 2·v2 = (4, −2), dibujados como flechas azules, con su cuarta esquina en (9, 3). Los lados de los dos paralelogramos van por las mismas rectas: A estira por 5 a lo largo de v1 y por 2 a lo largo de v2, sin girar ninguna de las dos direcciones.](figures/16-eigen-grid.svg "En la base de autovectores, A solo estira: por 5 a lo largo de v₁ y por 2 a lo largo de v₂")

Con fracciones, la comprobación es exacta. La inversa de una matriz de 2×2 [[a, b], [c, d]] es [[d, −b], [−c, a]] dividida por el determinante (capítulo 7):

```python
from fractions import Fraction


def mat_mat(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(len(b))) for j in range(len(b[0]))]
            for i in range(len(a))]


def inversa_2x2(m):
    (a, b), (c, d) = m
    det = Fraction(a * d - b * c)
    return [[d / det, -b / det], [-c / det, a / det]]


A = [[3, 2], [1, 4]]
P = [[1, 2], [1, -1]]
D = [[5, 0], [0, 2]]
P_inv = inversa_2x2(P)
print([[str(x) for x in fila] for fila in P_inv])  # => [['1/3', '2/3'], ['1/3', '-1/3']]
print(mat_mat(mat_mat(P, D), P_inv) == A)  # => True
```

### Cuándo se puede

Para escribir A = P·D·P⁻¹ hacen falta n autovectores **independientes**, para que P sea invertible (capítulo 11). La condición es también necesaria: si A = P·D·P⁻¹, entonces A·P = P·D y las columnas de P, independientes porque P es invertible, son autovectores. Así que:

**Teorema.** Una matriz de n×n es diagonalizable si y solo si tiene n autovectores linealmente independientes.

Hay un caso en que eso está garantizado:

**Teorema.** Autovectores de autovalores distintos son linealmente independientes. En consecuencia, una matriz de n×n con n autovalores distintos es diagonalizable.

*Demostración para dos.* Sean A·**v**₁ = λ₁·**v**₁ y A·**v**₂ = λ₂·**v**₂ con λ₁ ≠ λ₂, y supón que c₁·**v**₁ + c₂·**v**₂ = **0**. Multiplica por A − λ₂I: el término de **v**₂ desaparece, porque (A − λ₂I)·**v**₂ = **0**, y queda c₁·(λ₁ − λ₂)·**v**₁ = **0**. Como λ₁ ≠ λ₂ y **v**₁ ≠ **0**, c₁ = 0; y entonces c₂·**v**₂ = **0** obliga a c₂ = 0. Con k autovectores se repite el truco, multiplicando por (A − λ₂I)···(A − λₖI) para aislar c₁, y así con cada coeficiente. ∎

Con autovalores repetidos puede haber bastantes autovectores (la identidad tiene el autovalor 1 repetido n veces y todos los vectores son autovectores) o no haberlos: lo verás en la sección «Cuando no hay bastantes autovectores». Y con autovalores complejos, la diagonalización existe, pero con P y D complejas; es lo que pasa con el filtro de la última sección.

## Potencias de una matriz

La recompensa de diagonalizar está en las potencias. Como P⁻¹·P = I, en A² = (P·D·P⁻¹)·(P·D·P⁻¹) los factores del centro se anulan:

A² = P·D²·P⁻¹, y en general **Aᵏ = P·Dᵏ·P⁻¹**

y la potencia de una diagonal es la diagonal de las potencias: Dᵏ = diag(5ᵏ, 2ᵏ). Haciendo los dos productos con la P y la P⁻¹ de antes sale una fórmula cerrada para cualquier k:

```text
Aᵏ = (1/3) · | 5ᵏ + 2·2ᵏ    2·5ᵏ − 2·2ᵏ |
             | 5ᵏ − 2ᵏ      2·5ᵏ + 2ᵏ   |
```

```python
def potencia_diagonal(k):
    dk = [[Fraction(5) ** k, 0], [0, Fraction(2) ** k]]
    return mat_mat(mat_mat(P, dk), P_inv)


def identidad(n):
    return [[1 if i == j else 0 for j in range(n)] for i in range(n)]


def potencia_repetida(a, k):
    resultado = identidad(len(a))
    for _ in range(k):
        resultado = mat_mat(resultado, a)
    return resultado


print(potencia_repetida(A, 10))  # => [[3255891, 6509734], [3254867, 6510758]]
print(potencia_diagonal(10) == potencia_repetida(A, 10))  # => True
```

¿Cuánto cuesta cada camino? Multiplicar k veces cuesta k productos de matriz por matriz, unos 2n³ operaciones cada uno (capítulo 4). Elevar al cuadrado repetidamente (A², A⁴, A⁸…, y combinar los que hagan falta según los bits de k) baja a unos 2·log₂ k productos. Con la diagonalización, el trabajo caro (encontrar P y D, unas cuantas veces n³) se hace una vez, y después cualquier potencia cuesta n potencias de números y dos productos. Pero la verdadera ventaja no es la velocidad, sino la **fórmula**: dice qué pasa para cualquier k sin calcular nada.

Mira la fórmula cuando k crece. El término 2ᵏ se queda atrás enseguida, y

Aᵏ ≈ 5ᵏ·(1/3)·[[1, 2], [1, 2]]

Una matriz cuyas dos columnas son múltiplos de (1, 1): sea cual sea **x**, Aᵏ·**x** acaba apuntando en la dirección de **v**₁, que es justo lo que hacía el método de la potencia del capítulo 15. La matriz (1/3)·[[1, 2], [1, 2]] es el producto de **v**₁ = (1, 1) (columna) por la primera fila de P⁻¹, (1/3, 2/3): esa fila es la que extrae la coordenada c₁ de cualquier vector. En general, si λ₁ es el autovalor dominante, Aᵏ ≈ λ₁ᵏ·**v**₁·**w**₁ᵀ, donde **w**₁ᵀ es la fila de P⁻¹ que corresponde a **v**₁ (un **autovector por la izquierda**: **w**₁ᵀ·A = λ₁·**w**₁ᵀ).

La misma idea sirve para cualquier función que se pueda escribir con potencias. Un polinomio p(A) = P·p(D)·P⁻¹, y la exponencial de una matriz, e^A = I + A + A²/2! + …, es P·diag(e^λ₁, …, e^λₙ)·P⁻¹. Es la herramienta con que el capítulo 23 resolverá los sistemas en tiempo continuo, **x**′ = A·**x**.

## Fibonacci y la razón áurea

La sucesión de Fibonacci, F₀ = 0, F₁ = 1 y Fₖ₊₁ = Fₖ + Fₖ₋₁, es una recurrencia de dos términos, pero se convierte en una de un paso si el estado guarda los dos últimos valores:

```text
| Fₖ₊₁ |   | 1  1 |   | Fₖ   |
| Fₖ   | = | 1  0 | · | Fₖ₋₁ |
```

La matriz M = [[1, 1], [1, 0]] tiene traza 1 y determinante −1, así que su polinomio característico es λ² − λ − 1, con raíces

φ = (1 + √5)/2 ≈ 1,618 y ψ = (1 − √5)/2 ≈ −0,618

φ es la **razón áurea**. Los autovectores salen de M − λI = [[1 − λ, 1], [1, −λ]]: la segunda fila pide x = λ·y, así que son (φ, 1) y (ψ, 1). El estado inicial (F₁, F₀) = (1, 0) se escribe en esa base como (1, 0) = [(φ, 1) − (ψ, 1)]/(φ − ψ), con φ − ψ = √5. Aplicar M k veces multiplica cada parte por su autovalor elevado a k, y la segunda componente del resultado es Fₖ:

**Fₖ = (φᵏ − ψᵏ)/√5**

la **fórmula de Binet**, una expresión con √5 que da siempre un número entero. Como |ψ| < 1, el término ψᵏ/√5 es menor que ½ en valor absoluto para todo k ≥ 0, así que **Fₖ es el entero más cercano a φᵏ/√5**. Y el cociente Fₖ₊₁/Fₖ tiende a φ con un error que se multiplica por |ψ/φ| = 0,382 en cada paso: es el método de la potencia aplicado a M.

En coma flotante, la fórmula de Binet tiene un límite. Calcula φᵏ multiplicando (para no depender de la función `pow`) y compara con los enteros exactos:

```python
import math

raiz5 = math.sqrt(5)
phi = (1 + raiz5) / 2
fib = [0, 1]
while len(fib) < 100:
    fib.append(fib[-1] + fib[-2])

phi_k = 1.0
for k in range(100):
    if round(phi_k / raiz5) != fib[k]:
        print(k, round(phi_k / raiz5), fib[k])  # => 71 308061521170130 308061521170129
        break
    phi_k *= phi
```

Falla por primera vez en F₇₁, un número de 15 cifras. El valor de φ guardado en un `float` tiene un error relativo de hasta 2⁻⁵³ ≈ 1,1·10⁻¹⁶ (capítulo 3 de *Cómo funciona un ordenador*), y al elevarlo a k ese error relativo se multiplica por k (más los redondeos de cada producto). Con F₇₁ ≈ 3·10¹⁴, un error relativo de unos 70·10⁻¹⁶ es un error absoluto de unas 2 unidades: ya no se puede redondear al entero correcto. Para valores exactos, lo que funciona es la matriz con enteros de Python (que no tienen límite) y la potencia por cuadrados, que necesita unos 2·log₂ k productos de 2×2:

```python
def potencia_rapida(a, k):
    resultado = identidad(len(a))
    while k:
        if k & 1:
            resultado = mat_mat(resultado, a)
        a = mat_mat(a, a)
        k >>= 1
    return resultado


M = [[1, 1], [1, 0]]
print(potencia_rapida(M, 71)[0][1] == fib[71])  # => True
f1000 = potencia_rapida(M, 1000)[0][1]
print(len(str(f1000)), round(len(str(f1000)) / 1000, 3), round(math.log10(phi), 3))  # => 209 0.209 0.209
```

F₁₀₀₀ tiene 209 cifras, porque crece como φᵏ y cada paso añade log₁₀ φ ≈ 0,209 cifras: la fórmula de Binet sigue siendo la que explica el crecimiento, aunque no sirva para calcular los dígitos.

## Sistemas que crecen o se apagan

En un sistema **x**ₖ₊₁ = A·**x**ₖ con A diagonalizable, escribe el estado inicial en la base de autovectores, **x**₀ = c₁·**v**₁ + … + cₙ·**v**ₙ. Entonces

**x**ₖ = Aᵏ·**x**₀ = c₁·λ₁ᵏ·**v**₁ + c₂·λ₂ᵏ·**v**₂ + … + cₙ·λₙᵏ·**v**ₙ

Cada **modo** evoluciona por su lado, multiplicándose por su autovalor en cada paso. De ahí sale la clasificación completa:

- Si **todos los |λᵢ| < 1**, todos los modos se apagan y **x**ₖ → **0** desde cualquier estado inicial: el sistema es **estable**.
- Si **algún |λᵢ| > 1**, ese modo crece sin límite (salvo que el estado inicial no tenga nada de él, cᵢ = 0, algo que el ruido se encarga de estropear).
- Los modos con |λᵢ| = 1 ni crecen ni se apagan: un autovalor 1 es un estado que se mantiene (el estado estacionario de una cadena de Markov, capítulo 18), un −1 alterna de signo y un par complejo e^(±iθ) gira para siempre.
- Un autovalor **negativo** hace alternar el signo de su modo en cada paso; un par **complejo** r·e^(±iθ) produce una oscilación que gira un ángulo θ por paso y cuyo tamaño se multiplica por r.

A largo plazo manda el autovalor de mayor módulo, el **radio espectral** ρ(A) = maxᵢ |λᵢ|, y el estado acaba alineado con su autovector.

Un ejemplo con números. Una población de truchas en un embalse se cuenta cada año en dos clases: alevines (menos de un año) y adultos. Cada adulto produce, de media, 2 alevines que llegan a contarse al año siguiente; el 30 % de los alevines sobrevive y pasa a adulto; y el 80 % de los adultos sobrevive de un año al otro. Con **x** = (alevines, adultos):

```text
| alevinesₖ₊₁ |   | 0    2   |   | alevinesₖ |
| adultosₖ₊₁  | = | 0,3  0,8 | · | adultosₖ  |
```

Es una **matriz de Leslie**, el modelo clásico de poblaciones por edades. Traza 0,8, determinante −0,6, polinomio λ² − 0,8λ − 0,6, autovalores (0,8 ± √(0,64 + 2,4))/2 = 1,2718 y −0,4718. El dominante es mayor que 1: la población crece un 27 % al año a largo plazo. El otro, negativo y menor que 1 en módulo, produce una oscilación de un año a otro que se apaga. El autovector de 1,2718 sale de la primera fila de A − λI, −1,2718·x + 2·y = 0, es decir, (2; 1,2718): a largo plazo, el 2/(2 + 1,2718) = 61,1 % de la población son alevines, sea cual sea el reparto inicial.

```python
def mat_vec(a, v):
    return [sum(aij * vj for aij, vj in zip(fila, v)) for fila in a]


leslie = [[0, 2], [0.3, 0.8]]
x = [0, 100]
for año in range(1, 16):
    x = mat_vec(leslie, x)
    if año in (1, 2, 3, 10, 15):
        print(año, [round(v, 1) for v in x], round(x[0] / sum(x), 4))
lam = (0.8 + math.sqrt(0.8 ** 2 + 4 * 0.6)) / 2
print(round(lam, 4), round(2 / (2 + lam), 4))  # => 1.2718 0.6113
```

```text
1 [200, 80.0] 0.7143
2 [160.0, 124.0] 0.5634
3 [248.0, 147.2] 0.6275
10 [1269.7, 807.4] 0.6113
15 [4224.5, 2686.3] 0.6113
```

Empezando con 100 adultos y ningún alevín, la proporción de alevines salta de 71 % a 56 % y a 63 % (el modo de −0,47 alterna de signo) y en diez años se ha asentado en el 61,13 % que dice el autovector. ¿Qué supervivencia de los alevines dejaría la población estable? La que haga que 1 sea autovalor: si s es la supervivencia, el polinomio es λ² − 0,8λ − 2s, y λ = 1 da 1 − 0,8 − 2s = 0, s = 10 %. Con menos, el radio espectral baja de 1 y la población se extingue poco a poco. Esa es la clase de pregunta que la diagonalización contesta sin simular nada.

## Cuando no hay bastantes autovectores

La cizalla del capítulo 3, J = [[1, 1], [0, 1]], es triangular: su único autovalor es 1, **doble** (raíz doble de (λ − 1)²). Pero J − I = [[0, 1], [0, 0]] tiene rango 1, así que su espacio nulo es solo la recta de (1, 0): **un único autovector** independiente. No hay base de autovectores y J **no es diagonalizable**. Se distinguen dos multiplicidades: la **algebraica** (cuántas veces es raíz del polinomio, aquí 2) y la **geométrica** (la dimensión del subespacio propio, aquí 1). La matriz es diagonalizable si y solo si las dos coinciden para todos los autovalores.

Lo que esto significa para un sistema **x**ₖ₊₁ = J·**x**ₖ se ve en las potencias: Jᵏ = [[1, k], [0, 1]]. Aunque el único autovalor tiene módulo 1, la segunda componente se suma a la primera en cada paso y **crece linealmente**. En general, un **bloque de Jordan** [[λ, 1], [0, λ]] elevado a k da [[λᵏ, k·λᵏ⁻¹], [0, λᵏ]]: aparecen términos k·λᵏ, que con |λ| < 1 acaban yendo a cero (más despacio que λᵏ) y con |λ| = 1 crecen. Es lo que pasa en un circuito con **amortiguamiento crítico**, cuya respuesta lleva un t·e^(−αt) (capítulo 16 de *Circuitos*): el capítulo 23 lo verá desde las matrices.

**Teorema (forma de Jordan, sin demostración).** Toda matriz cuadrada es semejante a una matriz diagonal por bloques, con bloques de Jordan (λ en la diagonal y unos justo encima) en la diagonal. Es diagonalizable si y solo si todos los bloques son de 1×1.

La forma de Jordan es una herramienta teórica. En coma flotante no se usa, porque es **discontinua**: J = [[1, 1], [ε, 1]] tiene, para cualquier ε > 0, dos autovalores distintos, 1 ± √ε, y por tanto es diagonalizable, con autovectores (1, ±√ε), que se juntan cuando ε → 0. Un cambio minúsculo en un dato hace pasar de un bloque de 2×2 a dos de 1×1. Y aunque la matriz sea diagonalizable, la P que la diagonaliza está casi a punto de ser singular: las entradas de P⁻¹ son del orden de 1/√ε, y el número de condición de P crece igual (capítulo 8). Mira cómo se pierde precisión al calcular J²⁰ con la diagonalización, comparada con multiplicar veinte veces:

```python
for eps in (1e-4, 1e-8, 1e-12):
    s = math.sqrt(eps)
    J = [[1, 1], [eps, 1]]
    P_j = [[1.0, 1.0], [s, -s]]
    P_j_inv = [[0.5, 0.5 / s], [0.5, -0.5 / s]]
    d20 = [1.0, 1.0]
    for _ in range(20):
        d20 = [d20[0] * (1 + s), d20[1] * (1 - s)]
    diag = mat_mat(mat_mat(P_j, [[d20[0], 0], [0, d20[1]]]), P_j_inv)
    directa = potencia_repetida(J, 20)
    error = max(abs(diag[i][j] - directa[i][j]) / abs(directa[i][j])
                for i in range(2) for j in range(2))
    print(eps, f"{0.5 / s:.0e}", error < 1e-15 / s)
```

```text
0.0001 5e+01 True
1e-08 5e+03 True
1e-12 5e+05 True
```

El error relativo crece como 1/√ε (la última columna comprueba que se queda por debajo de 10⁻¹⁵/√ε): con ε = 10⁻¹², la diagonalización ha perdido unas seis cifras de las dieciséis. Por eso, cuando una biblioteca necesita una factorización que valga para cualquier matriz, usa la **descomposición de Schur**, A = Q·T·Qᵀ con Q ortogonal y T triangular (con bloques de 2×2 para los pares complejos), que se calcula de forma estable porque las matrices ortogonales no amplifican errores (capítulo 12). Las matrices simétricas se libran de todo esto: siempre son diagonalizables y con una P ortogonal, que es el tema del capítulo 17.

## Matrices circulantes y componentes simétricas

En el capítulo 14 de *Sistemas eléctricos de potencia* viste que la matriz de Fortescue, A = [[1, 1, 1], [1, a², a], [1, a, a²]] con a = 1∠120°, convierte la matriz de impedancias de una línea simétrica en una diagonal: Z₀₁₂ = A⁻¹·Z_abc·A. Esa es una diagonalización, y la frase con que el capítulo lo explicaba («las columnas de A son los vectores propios de cualquier matriz de 3×3 que no cambie al girar las fases») se puede comprobar ahora.

Una matriz **circulante** es aquella en que cada columna es la anterior desplazada una posición hacia abajo, con el último elemento volviendo arriba. Queda definida por su primera columna (c₀, c₁, c₂):

```text
C = | c₀  c₂  c₁ |
    | c₁  c₀  c₂ |
    | c₂  c₁  c₀ |
```

Son exactamente las matrices que no cambian al girar los índices a → b → c → a: la impedancia de a sobre b es la de b sobre c y la de c sobre a. Prueba con el vector **f** = (1, w, w²), donde w es cualquier raíz cúbica de la unidad (w³ = 1). La primera componente de C·**f** es c₀ + c₂·w + c₁·w², y la segunda, c₁ + c₀·w + c₂·w², que es w·(c₀ + c₂·w + c₁·w²) porque w³ = 1. La tercera sale igual, multiplicada por w². Así que

C·**f** = (c₀ + c₁·w² + c₂·w)·**f**

**f** es autovector, **sea cual sea la circulante**. Con w = 1, a y a² (las tres raíces cúbicas) salen los vectores (1, 1, 1), (1, a, a²) y (1, a², a), que son, en otro orden, las columnas de la matriz de Fortescue. Por eso esa A diagonaliza a la vez todas las matrices circulantes, simétricas o no: las de las líneas transpuestas, las de los generadores y las de los transformadores. Y los autovalores son la homopolar, la directa y la inversa:

```python
import cmath

a = cmath.exp(2j * math.pi / 3)


def circulante(c0, c1, c2):
    return [[c0, c2, c1], [c1, c0, c2], [c2, c1, c0]]


def autovalor_circulante(c, f):
    cf = mat_vec(c, f)
    return cf[0] / f[0]


z1_km, z0_km = complex(0.06, 0.40), complex(0.18, 1.20)
zs, zm = (z0_km + 2 * z1_km) / 3, (z0_km - z1_km) / 3
Z_abc = circulante(zs, zm, zm)
for f in ([1, 1, 1], [1, a * a, a], [1, a, a * a]):
    lam = autovalor_circulante(Z_abc, f)
    residuo = max(abs(x - lam * y) for x, y in zip(mat_vec(Z_abc, f), f))
    print(f"{lam.real:.2f}{lam.imag:+.2f}j", residuo < 1e-15)
```

```text
0.18+1.20j True
0.06+0.40j True
0.06+0.40j True
```

Los autovalores de la matriz de la línea son z₀ = Zs + 2Zm y, dos veces, z₁ = Zs − Zm, los números del capítulo 14 de *Sistemas eléctricos de potencia*. Que la directa y la inversa coincidan es consecuencia de que Z_abc es además simétrica (c₁ = c₂). En una máquina rotativa, c₁ ≠ c₂ y las dos salen distintas, pero los autovectores son los mismos.

Con n fases, o con n muestras, la historia es la misma: las circulantes de n×n se diagonalizan todas con la matriz de vectores (1, w, w², …, wⁿ⁻¹) para las n raíces n-ésimas de la unidad, que es la matriz de la **transformada discreta de Fourier**, y sus autovalores son la DFT de la primera columna. Multiplicar por una circulante es una **convolución circular**, así que el resultado dice que la DFT convierte las convoluciones en productos, elemento a elemento: es la razón por la que la FFT (capítulo 6 de *Señales y control*) acelera los filtros largos.

## Con el ordenador: el resonador digital

Un filtro IIR de segundo orden calcula cada muestra de salida con las dos anteriores (capítulos 13 y 15 de *Señales y control*). Toma

y[k] = 1,6·y[k − 1] − 0,89·y[k − 2] + x[k]

y estudia su respuesta al impulso: x[0] = 1 y el resto, cero. Con el estado **s**ₖ = (y[k], y[k − 1]), la recurrencia es **s**ₖ₊₁ = C·**s**ₖ (más la entrada), con

```text
C = | 1,6  −0,89 |
    | 1     0    |
```

la **matriz compañera** del polinomio λ² − 1,6λ + 0,89: la primera fila lleva los coeficientes del filtro y la segunda solo desplaza y[k] a la posición de y[k − 1]. Su polinomio característico es justamente ese, porque det(C − λI) = (1,6 − λ)(−λ) + 0,89. Es la matriz que construyen las bibliotecas para hallar las raíces de un polinomio, como se vio en el capítulo 15. Sus raíces son

λ = 0,8 ± √(0,64 − 0,89) = 0,8 ± 0,5i

los **polos** del filtro, que en el capítulo 13 de *Señales y control* se sacaban del denominador de H(z): son la misma cosa. El módulo es r = √0,89 = 0,9434 < 1, así que el filtro es estable; el ángulo, θ = atan2(0,5; 0,8) = 32,0°, dice que la respuesta oscila con un periodo de 360°/32,0° = 11,25 muestras: a 8 kHz de muestreo, resuena a unos 711 Hz.

Los autovectores de una compañera son fáciles: (λ, 1) cumple C·(λ, 1) = (1,6λ − 0,89; λ) = (λ²; λ) = λ·(λ, 1), porque λ² = 1,6λ − 0,89. El estado tras el impulso es **s**₀ = (1, 0) = [(λ₁, 1) − (λ₂, 1)]/(λ₁ − λ₂), y aplicando la diagonalización, como con Fibonacci:

y[k] = (λ₁ᵏ⁺¹ − λ₂ᵏ⁺¹)/(λ₁ − λ₂) = rᵏ · sin((k + 1)·θ)/sin θ

Una senoide que gira θ por muestra dentro de una envolvente que se multiplica por r en cada paso. Compruébalo con números complejos y con la recurrencia:

```python
def impulso(a1, a2, muestras):
    y, anterior, antes = [], 0.0, 0.0
    for k in range(muestras):
        actual = a1 * anterior + a2 * antes + (1.0 if k == 0 else 0.0)
        y.append(actual)
        anterior, antes = actual, anterior
    return y


a1, a2 = 1.6, -0.89
l1 = (a1 + cmath.sqrt(a1 * a1 + 4 * a2)) / 2
l2 = l1.conjugate()
print(round(l1.real, 6), round(l1.imag, 6), round(abs(l1), 4))  # => 0.8 0.5 0.9434
print(round(math.degrees(cmath.phase(l1)), 2), round(360 / math.degrees(cmath.phase(l1)), 2))  # => 32.01 11.25
y = impulso(a1, a2, 200)
cerrada = [((l1 ** (k + 1) - l2 ** (k + 1)) / (l1 - l2)).real for k in range(200)]
print(max(abs(p - q) for p, q in zip(y, cerrada)) < 1e-12)  # => True
print([round(v, 3) for v in y[:8]])  # => [1.0, 1.6, 1.67, 1.248, 0.511, -0.294, -0.925, -1.218]
```

![Gráfica de la respuesta al impulso del resonador, con el índice de la muestra k de 0 a 60 en horizontal y la salida y[k] de −2 a 2 en vertical. Cada muestra es una línea vertical azul desde el cero hasta un punto. Las muestras oscilan como una senoide de unas 11 muestras de periodo: suben de 1 a 1,67 en k = 2, bajan a −1,22 hacia k = 7, vuelven a subir, y su amplitud se va reduciendo. Dos curvas grises discontinuas, simétricas respecto al eje, marcan la envolvente más y menos 1,89 por 0,9434 elevado a k, que encierra todas las muestras y que en k = 60 ha bajado a 0,06.](figures/16-resonator-impulse.svg "La respuesta al impulso del resonador: una senoide de 11,25 muestras de periodo dentro de la envolvente 1,89·0,9434ᵏ")

¿Cuánto tarda la respuesta en apagarse por debajo del 1 % del primer valor? La envolvente es rᵏ/sin θ, con 1/sin θ = r/0,5 = 1,887, así que hace falta 1,887·rᵏ < 0,01, k > ln(0,01/1,887)/ln r = 89,9 muestras. La simulación da un número algo menor, porque la senoide no siempre está en su pico:

```python
ultima = max(k for k, v in enumerate(y) if abs(v) >= 0.01)
amplitud = abs(l1) / l1.imag
print(ultima, round(math.log(0.01 / amplitud) / math.log(abs(l1)), 1))  # => 87 89.9
```

La última muestra con |y| ≥ 0,01 es la 87, y la cota de la envolvente, 89,9: la diagonalización da la duración del transitorio sin simular. Y dice qué tocar para cambiarla: el módulo de los polos es √(−a₂), así que a₂ fija cuánto dura el «timbre» del filtro y a₁ (con a₂) fija la frecuencia. Con a₂ = −1, los polos quedan sobre el círculo unidad (r = 1) y el filtro oscila para siempre; es un **oscilador digital**, la forma clásica de generar una senoide con dos multiplicaciones por muestra. Con a₂ = −1,05, r = 1,025 y la respuesta crece un 2,5 % por muestra: un filtro inestable, que en coma fija acaba saturando (capítulo 15 de *Señales y control*).

## Resumen

- A es **diagonalizable** si A = P·D·P⁻¹ con D diagonal; las columnas de P son autovectores y la diagonal de D, los autovalores. Hace falta (y basta) que haya n autovectores independientes, lo que está garantizado si los n autovalores son distintos.
- En la base de autovectores, A es un escalado distinto en cada eje: P⁻¹ da las coordenadas, D las multiplica por los autovalores y P vuelve.
- **Aᵏ = P·Dᵏ·P⁻¹** da una fórmula cerrada para cualquier potencia, y cualquier función con potencias (polinomios, la exponencial) se calcula igual. A largo plazo, Aᵏ ≈ λ₁ᵏ·**v**₁·**w**₁ᵀ con el autovalor dominante.
- Fibonacci es **x**ₖ₊₁ = [[1, 1], [1, 0]]·**x**ₖ; sus autovalores φ y ψ dan la fórmula de Binet, Fₖ = (φᵏ − ψᵏ)/√5, exacta en teoría y válida en `float` solo hasta F₇₀.
- En **x**ₖ₊₁ = A·**x**ₖ, cada modo se multiplica por su autovalor: el sistema se apaga si el **radio espectral** es menor que 1 y crece si es mayor; los autovalores negativos alternan y los complejos oscilan. Una matriz de Leslie lo aplica a poblaciones.
- Si un autovalor tiene menos autovectores que su multiplicidad, la matriz no es diagonalizable (bloques de **Jordan**) y aparecen términos k·λᵏ. Cerca de ese caso, la P está mal condicionada y se pierde precisión; en la práctica se usa la descomposición de Schur.
- Las matrices **circulantes** se diagonalizan todas con los vectores (1, w, w², …) de las raíces de la unidad: en 3×3, la matriz de Fortescue de las componentes simétricas; en n×n, la DFT.
- La **matriz compañera** de un filtro IIR tiene por autovalores los polos del filtro: su módulo decide la estabilidad y la duración del transitorio, y su ángulo, la frecuencia de oscilación.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Cuáles de estas matrices son diagonalizables con números reales, cuáles con complejos y cuáles de ninguna manera? [[2, 1], [0, 3]]; [[2, 1], [0, 2]]; el giro de 90°, [[0, −1], [1, 0]]; [[4, 0], [0, 4]].</summary>

- [[2, 1], [0, 3]]: triangular, autovalores 2 y 3, **distintos**, así que es diagonalizable (con reales). Sus autovectores son (1, 0) y, de A − 3I = [[−1, 1], [0, 0]], (1, 1).
- [[2, 1], [0, 2]]: autovalor 2 doble, pero A − 2I = [[0, 1], [0, 0]] tiene rango 1 y un solo autovector, (1, 0). Multiplicidad algebraica 2 y geométrica 1: **no es diagonalizable**, ni con complejos. Es un bloque de Jordan.
- El giro de 90°: traza 0, determinante 1, polinomio λ² + 1, autovalores ±i, distintos. No es diagonalizable con reales (no tiene autovectores reales: gira todas las direcciones), pero sí con complejos, con autovectores (1, ∓i).
- [[4, 0], [0, 4]] = 4I: autovalor 4 doble, y **todos** los vectores son autovectores. Ya es diagonal. El autovalor repetido no impide nada cuando hay autovectores de sobra.

```python
G = [[0, -1], [1, 0]]
v = [1, -1j]
print(mat_vec(G, v), mat_vec(G, v) == [1j * x for x in v])  # => [1j, (1-0j)] True
```

Con el autovector (1, −i), G·**v** = (i, 1) = i·(1, −i): el autovalor es i, un giro de 90° visto como un número complejo.
</details>

<details class="ej" markdown="1">
<summary>2. La matriz estocástica M = [[0,6; 0,2], [0,4; 0,8]] del ejercicio 2 del capítulo 15 tiene autovalores 1 y 0,4. Diagonalízala, escribe Mᵏ con una fórmula cerrada y calcula su límite cuando k → ∞. ¿Qué significa que las dos columnas del límite sean iguales?</summary>

Los autovectores son (1, 2) para λ = 1 (de M − I = [[−0,4; 0,2], [0,4; −0,2]]) y (1, −1) para λ = 0,4 (de M − 0,4I = [[0,2; 0,2], [0,4; 0,4]]). Con P = [[1, 1], [2, −1]], det P = −3 y P⁻¹ = (1/3)·[[1, 1], [2, −1]]. Entonces

Mᵏ = P·diag(1, 0,4ᵏ)·P⁻¹ = (1/3)·[[1 + 2·0,4ᵏ, 1 − 0,4ᵏ], [2 − 2·0,4ᵏ, 2 + 0,4ᵏ]]

y como 0,4ᵏ → 0, el límite es (1/3)·[[1, 1], [2, 2]].

```python
M = [[Fraction(3, 5), Fraction(1, 5)], [Fraction(2, 5), Fraction(4, 5)]]
k = 12
q = Fraction(2, 5) ** k
cerrada = [[(1 + 2 * q) / 3, (1 - q) / 3], [(2 - 2 * q) / 3, (2 + q) / 3]]
print(potencia_repetida(M, k) == cerrada)  # => True
print([[round(float(x), 6) for x in fila] for fila in potencia_repetida(M, 40)])  # => [[0.333333, 0.333333], [0.666667, 0.666667]]
```

Que las dos columnas del límite sean iguales significa que **el estado final no depende del inicial**: Mᵏ·**p**₀ → (1/3, 2/3) para cualquier distribución **p**₀ (con componentes que sumen 1). Esa es la distribución estacionaria de la cadena de Markov de dos estados, el autovector de λ = 1 normalizado, y la velocidad con que se llega a ella la marca el otro autovalor, 0,4ᵏ. El capítulo 18 hace esto con cadenas más grandes.
</details>

<details class="ej" markdown="1">
<summary>3. La función recursiva ingenua `fib(n)`, que devuelve 1 si n < 2 y si no `fib(n - 1) + fib(n - 2)`, hace C(n) llamadas, con C(0) = C(1) = 1 y C(n) = C(n − 1) + C(n − 2) + 1. Escribe esa recurrencia como un sistema de un paso con una matriz de 3×3, di sus autovalores y explica por qué el coste crece como φⁿ. Comprueba la fórmula C(n) = 2·F(n + 1) − 1.</summary>

El «+1» impide escribirla con una matriz de 2×2, pero si el estado incluye una componente constante igual a 1, la recurrencia es lineal:

```text
| C(n)   |   | 1  1  1 |   | C(n−1) |
| C(n−1) | = | 1  0  0 | · | C(n−2) |
| 1      |   | 0  0  1 |   | 1      |
```

La matriz es triangular por bloques: el bloque de arriba es la de Fibonacci y el de abajo, un 1. Sus autovalores son φ, ψ y 1. El dominante es φ, así que C(n) crece como φⁿ: cada unidad de n multiplica el coste por 1,618, y es el coste exponencial que el capítulo 4 de *Estructuras de datos y algoritmos* saca de la recurrencia. El autovalor 1 aporta la parte constante, el −1 de la fórmula.

```python
def llamadas(n):
    contador = [0]

    def fib_ingenuo(m):
        contador[0] += 1
        return m if m < 2 else fib_ingenuo(m - 1) + fib_ingenuo(m - 2)

    fib_ingenuo(n)
    return contador[0]


T = [[1, 1, 1], [1, 0, 0], [0, 0, 1]]
estado = mat_vec(potencia_rapida(T, 19), [1, 1, 1])
print(llamadas(20), estado[0], 2 * fib[21] - 1)  # => 21891 21891 21891
```

El estado inicial es (C(1), C(0), 1) = (1, 1, 1), y 19 pasos llevan a C(20). Las tres cuentas dan 21.891 llamadas para calcular F₂₀ = 6765. Con n = 40 serían más de 330 millones, frente a las 40 sumas del bucle o los 2·log₂ 40 ≈ 11 productos de 2×2 de la potencia por cuadrados.
</details>
