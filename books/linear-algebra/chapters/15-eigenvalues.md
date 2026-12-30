# Autovalores y autovectores

Muchos problemas consisten en aplicar la misma matriz una y otra vez. Una cadena de Markov reparte cada semana la probabilidad de que una fuente esté sana, degradada o averiada (capítulo 18); un filtro digital calcula cada muestra a partir de las anteriores con los mismos coeficientes (capítulo 16); PageRank reparte la importancia de cada página entre las páginas a las que enlaza hasta que deja de cambiar (capítulo 19). Y otros consisten en buscar las formas en que un sistema vibra por sí solo: los modos de una estructura, las frecuencias de resonancia de una cadena de bobinas y condensadores. En todos ellos la pregunta es la misma: **¿hay direcciones que la matriz no gira, solo estira o encoge?** Si las hay, en esas direcciones aplicar la matriz es multiplicar por un número, y aplicarla mil veces es elevar ese número a mil.

Esas direcciones son los **autovectores** (o vectores propios) y los números por los que se estiran, los **autovalores** (o valores propios). En este capítulo vas a encontrarlos primero a ojo, girando un vector y mirando cuándo su imagen no se tuerce; luego con el **polinomio característico**, que en 2×2 da una fórmula cerrada y que con matrices grandes no sirve; y al final con el **método de la potencia** y sus variantes, que es como se calculan de verdad cuando la matriz es grande. Necesitas el producto de matriz por vector (capítulos 3 y 4), el determinante (capítulo 7) y el espacio nulo (capítulo 11).

## Direcciones que la matriz no gira

Toma la matriz

```text
A = | 3  2 |
    | 1  4 |
```

y aplícala a unos cuantos vectores. Como en el capítulo 3, sus columnas son las imágenes de la base: **e**₁ = (1, 0) va a (3, 1) y **e**₂ = (0, 1) va a (2, 4). Las dos imágenes apuntan en otra dirección que el vector de partida: (3, 1) forma 18,4° con el eje x, y (2, 4), 63,4° en lugar de 90°. Pero hay vectores que salen derechos:

```python
def mat_vec(a, v):
    return [sum(aij * vj for aij, vj in zip(fila, v)) for fila in a]


A = [[3, 2], [1, 4]]
print(mat_vec(A, [1, 0]), mat_vec(A, [0, 1]))  # => [3, 1] [2, 4]
print(mat_vec(A, [1, 1]))  # => [5, 5]
print(mat_vec(A, [2, -1]))  # => [4, -2]
```

(1, 1) sale como (5, 5): la misma dirección, cinco veces más largo. (2, −1) sale como (4, −2): la misma dirección, el doble. La figura enseña la rejilla de cuadrados transformada por A y esas dos rectas, que la matriz deja en su sitio aunque deforme todo lo demás.

![Plano de −6 a 6 en los dos ejes con la rejilla transformada por la matriz A de filas (3, 2) y (1, 4), dibujada en gris: un enrejado de paralelogramos inclinados. Dos rectas azules discontinuas pasan por el origen: la de la dirección (1, 1) y la de la dirección (2, −1). Sobre la primera, el vector (1, 1) en negro y su imagen (5, 5) en azul, cinco veces más larga y en la misma recta. Sobre la segunda, el vector (2, −1) en negro y su imagen (4, −2) en azul, el doble de larga. En amarillo, el vector e1 = (1, 0) y su imagen (3, 1), que se sale de la dirección de partida: está girada unos 18 grados.](figures/15-invariant-directions.svg "La matriz deforma la rejilla, pero deja dos rectas en su sitio: en una estira por 5 y en la otra por 2")

¿Cómo se encuentran esas direcciones sin adivinarlas? Con números, como siempre: recorre los vectores unitarios (cos θ, sin θ) de grado en grado, calcula su imagen y mide el ángulo que la separa del vector de partida. Las direcciones buscadas son las que dan un ángulo de 0° (o de 180°, si la matriz le da la vuelta). El ángulo entre **v** y **w** sale de su producto escalar y de su «producto vectorial» en 2D, v₁w₂ − v₂w₁ (capítulo 2), con `atan2`, que da el signo:

```python
import math


def giro(a, theta):
    v = [math.cos(theta), math.sin(theta)]
    w = mat_vec(a, v)
    return math.degrees(math.atan2(v[0] * w[1] - v[1] * w[0], v[0] * w[0] + v[1] * w[1]))


angulos = [(g, giro(A, math.radians(g))) for g in range(180)]
for g, ang in angulos:
    siguiente = giro(A, math.radians(g + 1))
    if ang == 0 or ang * siguiente < 0:
        print(g, round(ang, 2), round(siguiente, 2))
```

```text
45 0.0 -0.6
153 -0.66 0.84
```

El giro cambia de signo en dos sitios: justo en 45°, la dirección de (1, 1), y entre 153° y 154°, la de (−2, 1), que es la misma recta que (2, −1): 153,43°. Entre medias, la matriz gira todos los vectores. Para saber exactamente cuáles son y cuánto estira la matriz en cada una, hace falta álgebra.

## La definición

**Definición.** Un **autovector** de una matriz cuadrada A es un vector **v** ≠ **0** tal que

A·**v** = λ·**v**

para algún número λ, que se llama **autovalor** asociado a **v**. El par (λ, **v**) es un **par propio**.

Tres observaciones que salen directamente de la definición:

- **Solo tiene sentido en matrices cuadradas**: A·**v** tiene que vivir en el mismo espacio que **v**.
- **Se excluye el vector cero** porque A·**0** = λ·**0** para cualquier λ y no diría nada. En cambio, **el autovalor sí puede ser 0**: A·**v** = **0** con **v** ≠ **0** significa que **v** está en el espacio nulo de A, y eso pasa exactamente cuando A es singular (capítulo 11). **Una matriz es invertible si y solo si 0 no es uno de sus autovalores.**
- **Un autovector define una recta, no un vector.** Si A·**v** = λ·**v**, también A·(c·**v**) = λ·(c·**v**) para cualquier c ≠ 0. Por eso (2, −1) y (−2, 1) son el mismo hallazgo. Y si dos autovectores tienen el mismo autovalor, cualquier combinación de los dos también lo es: los autovectores de λ, junto con el **0**, forman un subespacio, el **subespacio propio** de λ, que es el espacio nulo de A − λI.

Las matrices del capítulo 3 se leen ahora de otra manera. Una **proyección** sobre una recta tiene autovalor 1 (los vectores de la recta no cambian) y autovalor 0 (los perpendiculares se aplastan). Una **reflexión** respecto a una recta tiene autovalor 1 en la recta y −1 en la perpendicular. Un **escalado** diag(2, 3) tiene autovalores 2 y 3, con los ejes como autovectores. Y un **giro** de 30° no tiene ningún autovector real: gira todas las direcciones. Volverás a él enseguida, porque sus autovalores existen, pero son complejos.

## El polinomio característico

A·**v** = λ·**v** se puede reescribir como (A − λI)·**v** = **0**. Para un λ fijo es un sistema homogéneo, y tiene una solución distinta de cero solo si A − λI es **singular**. Con el determinante (capítulo 7), esa condición se escribe como una ecuación en λ:

det(A − λI) = 0

En 2×2, con A = [[a, b], [c, d]]:

det(A − λI) = (a − λ)(d − λ) − b·c = λ² − (a + d)·λ + (a·d − b·c)

El coeficiente de λ es la **traza** (la suma de la diagonal, tr A = a + d) con el signo cambiado, y el término independiente es el **determinante**. El polinomio λ² − tr(A)·λ + det(A) es el **polinomio característico** de A, y sus raíces son los autovalores:

λ = (tr A ± √(tr(A)² − 4·det A)) / 2

Para A = [[3, 2], [1, 4]], la traza es 7 y el determinante, 12 − 2 = 10: λ² − 7λ + 10 = (λ − 5)(λ − 2), con raíces 5 y 2, los dos factores de estiramiento que viste. Los autovectores salen del espacio nulo de A − λI. Con λ = 5, A − 5I = [[−2, 2], [1, −1]]: las dos filas dicen lo mismo, −x + y = 0, y la recta solución es la de (1, 1). Con λ = 2, A − 2I = [[1, 2], [1, 2]], x + 2y = 0, la recta de (2, −1). En 2×2, A − λI con λ autovalor siempre tiene una fila múltiplo de la otra (si no, no sería singular), así que basta con mirar una fila no nula (p, q): el vector (q, −p) la anula. Con `Fraction` la cuenta es exacta:

```python
from fractions import Fraction


def autovalores_2x2(a):
    (p, q), (r, s) = a
    traza, det = p + s, p * s - q * r
    disc = traza * traza - 4 * det
    if disc < 0:
        raise ValueError("autovalores complejos")
    raiz = math.isqrt(disc) if isinstance(disc, int) else math.sqrt(disc)
    return (traza + raiz) / 2, (traza - raiz) / 2


def autovector_2x2(a, lam):
    fila = [a[0][0] - lam, a[0][1]]
    if fila == [0, 0]:
        fila = [a[1][0], a[1][1] - lam]
    return [fila[1], -fila[0]]


for lam in autovalores_2x2(A):
    v = autovector_2x2(A, lam)
    print(lam, v, mat_vec(A, v), [lam * x for x in v])
```

```text
5.0 [2, 2.0] [10.0, 10.0] [10.0, 10.0]
2.0 [2, -1.0] [4.0, -2.0] [4.0, -2.0]
```

A·**v** = λ·**v** en los dos casos. (2, 2) es la recta de (1, 1), y (2, −1) es exactamente el de antes.

### La traza y el determinante

De la factorización λ² − tr(A)·λ + det(A) = (λ − λ₁)(λ − λ₂) = λ² − (λ₁ + λ₂)·λ + λ₁·λ₂ salen dos relaciones que valen siempre en 2×2, y que son la forma más rápida de comprobar un resultado:

- λ₁ + λ₂ = tr A (en el ejemplo, 5 + 2 = 7);
- λ₁·λ₂ = det A (5·2 = 10).

**Teorema.** Para una matriz de n×n, el polinomio det(A − λI) tiene grado n, así que tiene n raíces complejas contando multiplicidades; la suma de esas n raíces es la traza y su producto, el determinante. La idea de la demostración: al desarrollar el determinante, los únicos términos con λⁿ y λⁿ⁻¹ salen del producto de la diagonal, (a₁₁ − λ)···(aₙₙ − λ), y el término independiente es det(A − 0·I) = det A; comparar coeficientes con (λ₁ − λ)···(λₙ − λ) da las dos igualdades. La interpretación del producto es geométrica: el determinante es el factor por el que A multiplica las áreas o los volúmenes (capítulo 7), y en una base de autovectores ese factor es el producto de los estiramientos.

Otro caso que sale gratis: en una matriz **triangular**, A − λI también es triangular y su determinante es el producto de la diagonal, así que **los autovalores de una matriz triangular son los elementos de su diagonal**. Lo usará el algoritmo QR del capítulo 17.

### Por qué no se calculan así

En 3×3 y 4×4 el polinomio todavía tiene fórmula (la de Cardano y la de Ferrari), pero para grado 5 o más, el **teorema de Abel-Ruffini** dice que no existe ninguna fórmula general con sumas, productos y raíces. Así que, a partir de 5×5, cualquier método es iterativo, y si hay que iterar, mejor hacerlo sobre la matriz que sobre el polinomio.

La razón más fuerte es numérica. Las raíces de un polinomio pueden ser terriblemente sensibles a sus coeficientes. El ejemplo clásico es de James H. Wilkinson: el polinomio (x − 1)(x − 2)···(x − 20), con raíces 1, 2, …, 20. Su coeficiente de x¹⁹ es −210. Si se cambia por −210 − 2⁻²³ (una variación de una parte en 1.760 millones, mucho menor que el error relativo de la precisión simple, de unas 6·10⁻⁸), las raíces 10 a 19 dejan de ser reales: en un cálculo con 60 cifras, salen cinco parejas complejas, como 16,73 ± 2,81i. Los autovalores de la matriz diag(1, 2, …, 20), en cambio, son perfectamente estables. Pasar de la matriz al polinomio puede convertir un problema bien condicionado (capítulo 8) en uno pésimo. Por eso las bibliotecas hacen lo contrario: para hallar las raíces de un polinomio construyen una matriz cuyos autovalores son esas raíces (la **matriz compañera**, que verás en el capítulo 16) y le aplican un método de autovalores.

## Autovalores complejos: los giros

El giro de ángulo θ, R = [[cos θ, −sin θ], [sin θ, cos θ]] (capítulo 3), tiene traza 2·cos θ y determinante cos²θ + sin²θ = 1. Su polinomio es λ² − 2·cos θ·λ + 1, con discriminante 4·cos²θ − 4 = −4·sin²θ, negativo salvo que θ sea 0 o 180°. Sus raíces son complejas:

λ = cos θ ± i·sin θ = e^(±iθ)

por la fórmula de Euler (capítulo 19 de *Cálculo*). No es casualidad: multiplicar un número complejo por e^(iθ) es girarlo θ en el plano complejo, así que el giro del plano, visto con complejos, *es* una multiplicación por un número. Con `cmath`, la fórmula de antes funciona sin cambios:

```python
import cmath


def autovalores_2x2_c(a):
    (p, q), (r, s) = a
    traza, det = p + s, p * s - q * r
    raiz = cmath.sqrt(traza * traza - 4 * det)
    return (traza + raiz) / 2, (traza - raiz) / 2


theta = math.radians(30)
R = [[math.cos(theta), -math.sin(theta)], [math.sin(theta), math.cos(theta)]]
l1, l2 = autovalores_2x2_c(R)
print(round(l1.real, 6), round(l1.imag, 6), round(l2.imag, 6))  # => 0.866025 0.5 -0.5
print(round(abs(l1), 12), round(math.degrees(cmath.phase(l1)), 6))  # => 1.0 30.0
```

El módulo del autovalor es 1 (el giro no estira) y su argumento es el ángulo del giro. Una matriz de la forma [[a, −b], [b, a]] tiene autovalores a ± b·i: gira el ángulo de a + b·i y estira por su módulo √(a² + b²). Aplicada una y otra vez, lleva cualquier punto por una **espiral**: hacia dentro si el módulo es menor que 1 y hacia fuera si es mayor. Es lo que hacen el filtro resonante del capítulo 16 y el RLC del capítulo 23.

Dos hechos que valen para cualquier matriz **real**: los autovalores complejos van en **parejas conjugadas** (los coeficientes del polinomio son reales, y la conjugada de una raíz también es raíz), y sus autovectores también son complejos y conjugados entre sí. Una matriz real de tamaño impar siempre tiene al menos un autovalor real, porque un polinomio real de grado impar cruza el cero.

## Lo que se hereda de A

Antes de los métodos numéricos, cuatro propiedades que se demuestran en una línea y que son el fundamento de todos ellos. Si A·**v** = λ·**v**:

1. **Potencias**: A²·**v** = A·(λ·**v**) = λ·A·**v** = λ²·**v**, y en general Aᵏ·**v** = λᵏ·**v**. Aplicar la matriz k veces multiplica un autovector por λᵏ.
2. **Inversa**: si A es invertible, de A·**v** = λ·**v** sale **v** = λ·A⁻¹·**v**, es decir, A⁻¹·**v** = (1/λ)·**v**. Los mismos autovectores, con los autovalores invertidos (λ ≠ 0 porque A es invertible).
3. **Desplazamiento**: (A − σI)·**v** = λ·**v** − σ·**v** = (λ − σ)·**v**. Restar σ a la diagonal resta σ a todos los autovalores.
4. **Las dos cosas a la vez**: si σ no es un autovalor, (A − σI)⁻¹·**v** = **v**/(λ − σ).

La cuarta convierte el autovalor más cercano a σ en el más grande de (A − σI)⁻¹, en valor absoluto. Con eso y un método que encuentre el autovalor más grande, se puede encontrar cualquiera.

## El método de la potencia

Empieza con un vector cualquiera **x**₀ y multiplícalo por A muchas veces. Para que los números no crezcan sin límite, normaliza en cada paso:

**x**ₖ₊₁ = A·**x**ₖ / ‖A·**x**ₖ‖

Mira qué pasa con A = [[3, 2], [1, 4]] y **x**₀ = (1, 0). Como estimación del autovalor, usa el **cociente de Rayleigh**, ρ(**x**) = (**x**·A**x**)/(**x**·**x**): si **x** es un autovector, da exactamente λ.

```python
def norma(v):
    return math.sqrt(sum(x * x for x in v))


def escalar(u, v):
    return sum(a * b for a, b in zip(u, v))


def rayleigh(a, x):
    return escalar(x, mat_vec(a, x)) / escalar(x, x)


x = [1.0, 0.0]
for k in range(1, 13):
    y = mat_vec(A, x)
    x = [c / norma(y) for c in y]
    if k in (1, 2, 3, 6, 12):
        print(k, [round(c, 6) for c in x], round(rayleigh(A, x), 8))
```

```text
1 [0.948683, 0.316228] 4.0
2 [0.843661, 0.536875] 4.64705882
3 [0.769562, 0.638572] 4.88203753
6 [0.711429, 0.702758] 4.99375601
12 [0.707125, 0.707089] 4.99997483
```

El vector se acerca a (0,7071; 0,7071), que es (1, 1)/√2, y el cociente de Rayleigh, a 5. ¿Por qué? Escribe **x**₀ en la base de autovectores: (1, 0) = (1/3)·(1, 1) + (1/3)·(2, −1). Al multiplicar por A k veces, cada parte se multiplica por su autovalor elevado a k:

Aᵏ·**x**₀ = (1/3)·5ᵏ·(1, 1) + (1/3)·2ᵏ·(2, −1) = 5ᵏ·[(1/3)·(1, 1) + (1/3)·(2/5)ᵏ·(2, −1)]

El factor 5ᵏ desaparece al normalizar, y lo que queda es la dirección de (1, 1) más una corrección que se multiplica por **2/5 = 0,4 en cada paso**. Esa es la velocidad del método, y vale en general:

**Teorema.** Si A tiene n autovectores independientes (capítulo 16), sus autovalores cumplen |λ₁| > |λ₂| ≥ |λ₃| ≥ … ≥ |λₙ| y **x**₀ tiene componente c₁ ≠ 0 en la dirección de **v**₁, el método de la potencia converge a la dirección de **v**₁, y el error se multiplica en cada paso por |λ₂/λ₁| (más exactamente, es del orden de |λ₂/λ₁|ᵏ).

La demostración es la cuenta de arriba con n términos: Aᵏ·**x**₀ = c₁λ₁ᵏ**v**₁ + c₂λ₂ᵏ**v**₂ + … = λ₁ᵏ·(c₁**v**₁ + c₂(λ₂/λ₁)ᵏ**v**₂ + …), y todos los cocientes (λᵢ/λ₁)ᵏ tienden a cero, el más lento el de λ₂. Cada hipótesis importa:

- **Si |λ₁| = |λ₂|, no converge.** Con el giro de 30°, los dos autovalores tienen módulo 1 y el vector da vueltas para siempre. Con [[1, 0], [0, −1]], los autovalores 1 y −1 tienen el mismo módulo y el vector salta entre dos direcciones. Lo mismo pasará en el capítulo 18 con una cadena de Markov periódica.
- **Si c₁ = 0, converge a otra cosa.** Si **x**₀ no tiene nada de **v**₁, el método encuentra el siguiente autovalor. En la práctica, los errores de redondeo suelen meter un poco de **v**₁ y salvan la situación, pero no siempre: lo verás en la última sección.
- **La velocidad depende del cociente, no del tamaño.** Con |λ₂/λ₁| = 0,4, cada paso gana unas 0,4 cifras decimales (log₁₀ 0,4 = −0,4); con 0,99, harían falta 230 pasos por cada cifra.

![Gráfica con el error del autovector en escala logarítmica, de 1 a 10 elevado a −16, frente al número de iteraciones, de 0 a 40. Hay dos curvas de puntos. La azul, de la matriz A con autovalores 5 y 2, baja en línea recta con pendiente de 0,4 por paso y llega al error de redondeo, unos 10 elevado a −16, hacia la iteración 38. La amarilla, de la cadena LC de diez tramos de la última sección, con cociente 0,94 entre sus dos autovalores mayores, baja muy despacio: empieza por encima de 1 y en la iteración 40 su error sigue en 0,2. Una línea discontinua gris sobre cada curva marca la pendiente que predice el cociente.](figures/15-power-convergence.svg "El método de la potencia gana en cada paso un factor |λ₂/λ₁|: rápido con 0,4, lento con 0,94")

El coste por iteración es un producto de matriz por vector: n² multiplicaciones y n² sumas, unas 2n² operaciones con una matriz llena, o 2 por cada elemento no nulo con una dispersa (capítulo 9). Es todo lo que necesita: ni siquiera hace falta guardar la matriz, basta con saber multiplicarla por un vector. Por eso es el método con el que se calcula PageRank sobre miles de millones de páginas (capítulo 19).

El error del cociente de Rayleigh baja también con 0,4 por paso: del paso 6 al 12, de 6,2·10⁻³ a 2,5·10⁻⁵, que es 0,4⁶ = 1/244. Con una matriz **simétrica** baja el doble de deprisa, como (λ₂/λ₁)²ᵏ: lo verás en la última sección y lo explicará el capítulo 17.

## La potencia inversa y el desplazamiento

El método de la potencia solo encuentra el autovalor de mayor módulo. Para el menor, aplícalo a A⁻¹, cuyos autovalores son 1/λ: el mayor de ellos es el inverso del menor de A. Para cualquier otro, aplícalo a (A − σI)⁻¹ con un σ cerca del autovalor buscado: el autovalor dominante de esa matriz es 1/(λ − σ) con el λ más cercano a σ, y el cociente de convergencia es

|λ_cercano − σ| / |λ_siguiente − σ|

que es tanto más pequeño cuanto mejor se elija σ. Es la **iteración inversa con desplazamiento**.

La palabra «inversa» engaña: **no se calcula ninguna inversa**. Multiplicar por (A − σI)⁻¹ es resolver el sistema (A − σI)·**y** = **x**ₖ, y como la matriz es la misma en todas las iteraciones, se factoriza una sola vez con LU (capítulo 6) y cada iteración cuesta dos sustituciones, unas 2n² operaciones, lo mismo que un producto de matriz por vector. La factorización cuesta unas 2n³/3, una sola vez. Las dos funciones de abajo son la LU con pivoteo parcial del capítulo 6, en una versión compacta que guarda L y U en la misma matriz:

```python
def lu(a):
    n = len(a)
    m = [list(map(float, fila)) for fila in a]
    perm = list(range(n))
    for k in range(n):
        p = max(range(k, n), key=lambda i: abs(m[i][k]))
        m[k], m[p] = m[p], m[k]
        perm[k], perm[p] = perm[p], perm[k]
        for i in range(k + 1, n):
            m[i][k] /= m[k][k]
            for j in range(k + 1, n):
                m[i][j] -= m[i][k] * m[k][j]
    return m, perm


def resolver_lu(factores, b):
    m, perm = factores
    n = len(m)
    y = [b[p] for p in perm]
    for i in range(n):
        y[i] -= sum(m[i][j] * y[j] for j in range(i))
    for i in reversed(range(n)):
        y[i] = (y[i] - sum(m[i][j] * y[j] for j in range(i + 1, n))) / m[i][i]
    return y


def potencia_inversa(a, sigma, x, pasos):
    n = len(a)
    desplazada = [[a[i][j] - (sigma if i == j else 0) for j in range(n)] for i in range(n)]
    factores = lu(desplazada)
    for _ in range(pasos):
        y = resolver_lu(factores, x)
        x = [c / norma(y) for c in y]
    return x, rayleigh(a, x)


for sigma in (0.0, 1.5, 4.0):
    v, lam = potencia_inversa(A, sigma, [1.0, 0.0], 8)
    print(sigma, [round(c, 6) for c in v], round(lam, 9))
```

```text
0.0 [0.894603, -0.446862] 2.000393628
1.5 [0.894427, -0.447214] 2.000000104
4.0 [0.71123, 0.70296] 4.994049655
```

Con σ = 0 (la potencia inversa a secas), el cociente es 2/5 = 0,4, igual que antes, y tras 8 pasos el autovalor 2 tiene un error de 4·10⁻⁴ (0,4⁸ = 6,6·10⁻⁴). Con σ = 1,5, el cociente es |2 − 1,5|/|5 − 1,5| = 0,14 y el error baja a 10⁻⁷ con los mismos pasos (0,14⁸ = 1,7·10⁻⁷). Con σ = 4, el autovalor más cercano es 5, con cociente |5 − 4|/|2 − 4| = 0,5: error de 6·10⁻³. Cuanto más cerca está σ del autovalor buscado, y más lejos de los demás, menos pasos. El signo del vector no significa nada: −**v** es tan autovector como **v**.

!!! nota "¿Y si σ es justo un autovalor?"
    Entonces A − σI es singular y la LU encuentra un pivote nulo. En la práctica, σ casi nunca es exactamente un autovalor en coma flotante, y si está muy cerca, la matriz está muy mal condicionada (capítulo 8)… y no pasa nada. El vector **y** sale enorme y con un error grande, pero ese error está casi todo en la dirección del autovector buscado, que es justo la que queremos. Es uno de los pocos casos en que un sistema mal condicionado no hace daño. Si además se actualiza σ en cada paso con el cociente de Rayleigh del vector actual (la **iteración del cociente de Rayleigh**), la convergencia es cuadrática en general y cúbica con matrices simétricas, a cambio de refactorizar en cada paso.

## Con el ordenador: las resonancias de una cadena LC

Una línea de transmisión se puede modelar con tramos de parámetros concentrados, una bobina en serie y un condensador a masa por tramo (capítulo 23 de *Electromagnetismo y ondas*). Toma diez nodos, cada uno con un condensador C = 100 pF a masa, unidos en cadena por bobinas de L = 1 µH, y con los dos extremos también unidos a masa por una bobina igual (la línea en cortocircuito por los dos lados). ¿A qué frecuencias resuena?

Llama vᵢ a la tensión del nodo i. La corriente de la bobina entre los nodos i e i + 1 cumple L·di/dt = vᵢ − vᵢ₊₁, y la ley de corrientes en el nodo i dice que C·dvᵢ/dt es la corriente que entra por la bobina de la izquierda menos la que sale por la de la derecha. Derivando otra vez:

L·C·vᵢ″ = vᵢ₋₁ − 2vᵢ + vᵢ₊₁, con v₀ = v₁₁ = 0

Una oscilación libre con todas las tensiones a la misma frecuencia, **v**(t) = **V**·cos(ωt), da −ω²LC·**V** = −K·**V**, donde K es la matriz tridiagonal con 2 en la diagonal y −1 en las dos vecinas. Es decir, **K·V = (ω²LC)·V**: las formas de oscilación (los **modos**) son los autovectores de K, y las frecuencias salen de sus autovalores, ω = √(λ/(LC)). La misma matriz, con otro significado, es la versión en una dimensión de la que sale al discretizar la ecuación de Laplace, que el capítulo 9 de *Electromagnetismo y ondas* resuelve por relajación. Sus autovalores se conocen en forma cerrada, λₖ = 2 − 2·cos(kπ/11) para k = 1, …, 10, lo que permite comprobar el resultado.

La frecuencia más baja (la fundamental) es la del autovalor más pequeño: potencia inversa con σ = 0. La más alta, la del mayor: potencia directa. Primero, la directa, empezando con todos los nodos a 1 V:

```python
n = 10
L_bobina, C_cond = 1e-6, 100e-12
K = [[2 if i == j else -1 if abs(i - j) == 1 else 0 for j in range(n)] for i in range(n)]
exactos = sorted(2 - 2 * math.cos(k * math.pi / (n + 1)) for k in range(1, n + 1))


def potencia(a, x, pasos):
    for _ in range(pasos):
        y = mat_vec(a, x)
        x = [c / norma(y) for c in y]
    return x, rayleigh(a, x)


v, lam = potencia(K, [1.0] * n, 300)
print(round(lam, 6), round(exactos[-1], 6), round(exactos[-2], 6))  # => 3.682507 3.918986 3.682507
```

Después de 300 pasos, el método da 3,682507… que no es el mayor autovalor (3,918986), sino el **segundo**. Es la hipótesis c₁ ≠ 0 rota. El modo más alto alterna de signo de nodo en nodo y es **antisimétrico** respecto al centro de la cadena (vᵢ = −v₁₁₋ᵢ), mientras que el vector de unos es simétrico: no tiene nada de ese modo, y como K trata igual las dos mitades, cada producto conserva la simetría, también en coma flotante, donde las operaciones de las dos mitades son las mismas en espejo. El redondeo no salva la situación esta vez. Con un vector de partida sin simetría (aleatorio, como hacen las bibliotecas) sí converge, aunque despacio, porque el cociente es 3,6825/3,9190 = 0,94:

```python
import random

azar = random.Random(2026)
x0 = [azar.uniform(-1, 1) for _ in range(n)]
for pasos in (50, 100, 200):
    v, lam = potencia(K, x0, pasos)
    print(pasos, round(lam, 9), f"{abs(lam - exactos[-1]):.1e}")
```

```text
50 3.915987141 3.0e-03
100 3.918979929 6.0e-06
200 3.918985947 2.4e-11
```

Hacen falta doscientos pasos para once cifras. Aquí el error del autovalor baja como 0,94²ᵏ = 0,88ᵏ, el cuadrado del cociente, porque K es simétrica: cada 50 pasos, 0,88⁵⁰ ≈ 1/580, que es lo que se ve de 3,0·10⁻³ a 6,0·10⁻⁶. La potencia inversa, en cambio, va a por el menor con un cociente λ₁/λ₂ = 0,081/0,317 = 0,26, que al cuadrado es 0,065:

```python
for pasos in (2, 4, 8):
    v, lam = potencia_inversa(K, 0.0, x0, pasos)
    print(pasos, f"{abs(lam - exactos[0]):.1e}")
```

```text
2 1.0e-02
4 3.2e-05
8 5.7e-10
```

Cada dos pasos el error baja unas 240 veces, 0,065² ≈ 1/237 (algo más entre el segundo y el cuarto, mientras se apagan los modos más altos). Con veinte pasos llega a la precisión de la máquina, y de ahí sale la frecuencia:

```python
v, lam = potencia_inversa(K, 0.0, x0, 20)
print(abs(lam - exactos[0]) < 1e-15)  # => True
print(all(c > 0 for c in v) or all(c < 0 for c in v))  # => True


def frecuencia_mhz(lam):
    return math.sqrt(lam / (L_bobina * C_cond)) / (2 * math.pi) / 1e6


print(round(frecuencia_mhz(lam), 3), round(frecuencia_mhz(exactos[-1]), 2))  # => 4.53 31.51
```

Con una sola factorización LU y unas pocas sustituciones, la fundamental sale con la precisión de la máquina: 4,53 MHz, con todos los nodos oscilando en fase (todas las componentes del autovector tienen el mismo signo), como una media onda entre los dos cortocircuitos. La frecuencia más alta, 31,51 MHz, es la del modo en que cada nodo va al revés que sus vecinos: con diez tramos, la cadena ya no puede representar ondas más cortas. Para otro modo intermedio, la iteración con desplazamiento: con σ cerca del autovalor que se quiera.

## Resumen

- Un **autovector** de una matriz cuadrada A es un vector **v** ≠ **0** con A·**v** = λ·**v**: una dirección que A no gira, solo estira por el **autovalor** λ. Los autovectores de un mismo λ, con el **0**, forman el subespacio nulo de A − λI. λ = 0 es autovalor si y solo si A es singular.
- Los autovalores son las raíces del **polinomio característico** det(A − λI). En 2×2, λ² − tr(A)·λ + det(A), con λ = (tr ± √(tr² − 4·det))/2. En general, la suma de los autovalores es la traza y su producto, el determinante; los de una matriz triangular son su diagonal.
- No se calculan con el polinomio: no hay fórmula para grado 5 o más (Abel-Ruffini) y sus raíces pueden ser muy sensibles a los coeficientes (Wilkinson). Se hace al revés: las raíces de un polinomio se calculan como autovalores.
- Un **giro** tiene autovalores complejos e^(±iθ); en una matriz real, los autovalores complejos van en parejas conjugadas, y su módulo dice si la matriz estira o encoge.
- Aᵏ, A⁻¹ y A − σI tienen los mismos autovectores que A, con autovalores λᵏ, 1/λ y λ − σ.
- El **método de la potencia** (multiplicar y normalizar) converge al autovector del autovalor de mayor módulo con un factor |λ₂/λ₁| por paso, si ese autovalor es único en módulo y el vector inicial tiene componente en su dirección. Cuesta un producto de matriz por vector por paso. El **cociente de Rayleigh** estima el autovalor.
- La **iteración inversa con desplazamiento** aplica el método a (A − σI)⁻¹ resolviendo con una LU hecha una vez, y encuentra el autovalor más cercano a σ con un factor |λ − σ|/|λ′ − σ| por paso.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Sin hacer ninguna cuenta larga, di los autovalores y los autovectores de la proyección sobre la recta y = x, de la reflexión respecto a esa recta y de la matriz [[2, 5], [0, 3]]. Comprueba los tres resultados con la traza y el determinante.</summary>

La **proyección** sobre la recta de (1, 1) deja igual los vectores de la recta (autovalor 1, autovector (1, 1)) y aplasta los perpendiculares (autovalor 0, autovector (1, −1)). Su matriz es [[½, ½], [½, ½]]: traza 1 = 1 + 0 y determinante 0 = 1·0. Que tenga el autovalor 0 dice que es singular: una proyección pierde información.

La **reflexión** respecto a la misma recta deja igual (1, 1) (autovalor 1) y le da la vuelta a (1, −1) (autovalor −1). Su matriz es [[0, 1], [1, 0]] (intercambia x e y): traza 0 = 1 + (−1) y determinante −1 = 1·(−1). El determinante negativo dice que invierte la orientación, como toda reflexión.

[[2, 5], [0, 3]] es **triangular**: sus autovalores son 2 y 3, la diagonal. El autovector de 2 es **e**₁ = (1, 0), porque la primera columna es (2, 0) = 2·**e**₁. El de 3 sale de A − 3I = [[−1, 5], [0, 0]]: −x + 5y = 0, el vector (5, 1). Comprobación: A·(5, 1) = (10 + 5, 3) = (15, 3) = 3·(5, 1). Traza 5 = 2 + 3, determinante 6 = 2·3.

```python
P = [[0.5, 0.5], [0.5, 0.5]]
S = [[0, 1], [1, 0]]
T = [[2, 5], [0, 3]]
print(mat_vec(P, [1, -1]), mat_vec(S, [1, -1]), mat_vec(T, [5, 1]))  # => [0.0, 0.0] [-1, 1] [15, 3]
```
</details>

<details class="ej" markdown="1">
<summary>2. La matriz M = [[0,6; 0,2], [0,4; 0,8]] tiene autovalores 1 y 0,4. Aplica el método de la potencia desde (1, 0) y comprueba cuántos pasos hacen falta para que el vector normalizado esté a menos de 10⁻⁶ de su límite. ¿Cuántos predice el cociente |λ₂/λ₁|?</summary>

El autovector de 1 sale de M − I = [[−0,4; 0,2], [0,4; −0,2]]: −0,4x + 0,2y = 0, la recta de (1, 2). Normalizado, (1, 2)/√5. El cociente es 0,4/1 = 0,4, así que el error se multiplica por 0,4 en cada paso y harán falta unos k con 0,4ᵏ ≈ 10⁻⁶ (más una constante que depende de la componente inicial): k ≈ 6/0,398 ≈ 15.

```python
M = [[0.6, 0.2], [0.4, 0.8]]
limite = [1 / math.sqrt(5), 2 / math.sqrt(5)]
x = [1.0, 0.0]
pasos = 0
while norma([a - b for a, b in zip(x, limite)]) >= 1e-6:
    y = mat_vec(M, x)
    x = [c / norma(y) for c in y]
    pasos += 1
print(pasos, round(rayleigh(M, x), 6))  # => 16 1.0
```

Dieciséis pasos, como predice el cociente (el paso de más viene de la constante: (1, 0) empieza lejos de (1, 2)). Esta M es una matriz **estocástica** (sus columnas suman 1), como las del capítulo 18, y su autovalor 1 con un autovector de componentes positivas no es casualidad: es el estado estacionario de una cadena de Markov de dos estados. Si lo normalizas para que sus componentes sumen 1, (1/3, 2/3), te dice que a largo plazo la cadena pasa un tercio del tiempo en el primer estado.
</details>

<details class="ej" markdown="1">
<summary>3. En la cadena LC de la última sección, ¿qué σ elegirías para encontrar el modo de 9 MHz (el segundo)? Calcúlalo con la iteración inversa desplazada y compara cuántos pasos necesita con σ = 0,25 y con σ = 0,3. ¿Por qué esta forma de buscar es la que usa un simulador para encontrar las resonancias cerca de una frecuencia de interés?</summary>

El segundo autovalor es λ₂ = 2 − 2·cos(2π/11) = 0,3175, que da f = √(λ₂/(LC))/(2π) = 8,97 MHz. Al revés, para buscar cerca de una frecuencia f se elige σ = (2πf)²·LC. Sus vecinos son λ₁ = 0,081 y λ₃ = 0,690, así que con σ = 0,25 el cociente es |0,3175 − 0,25|/|0,081 − 0,25| = 0,40 y con σ = 0,3, |0,0175|/|0,219| = 0,08.

```python
def pasos_hasta(a, sigma, x, exacto, tol=1e-12):
    for pasos in range(1, 200):
        v, lam = potencia_inversa(a, sigma, x, pasos)
        if abs(lam - exacto) < tol:
            return pasos, lam
    return None


print(pasos_hasta(K, 0.25, x0, exactos[1])[0], pasos_hasta(K, 0.3, x0, exactos[1])[0])  # => 14 5
print(round(frecuencia_mhz(exactos[1]), 2))  # => 8.97
```

Con σ = 0,3, cinco pasos; con 0,25, catorce. (La función repite la iteración desde el principio para cada número de pasos, que es un derroche: es solo para contarlos.) Un simulador que busca resonancias de una estructura grande (un análisis modal de elementos finitos, un estudio de resonancias de una red eléctrica) no quiere todos los autovalores de una matriz de millones de filas, sino los pocos que caen cerca de las frecuencias que importan: las de excitación de un motor, la de conmutación de un convertidor, los armónicos de la red. La iteración desplazada, con σ puesto en esa zona, los encuentra con una factorización dispersa y unas pocas sustituciones. Los métodos de las bibliotecas (como el de Lanczos con *shift-invert*) son refinamientos de esta misma idea.
</details>
