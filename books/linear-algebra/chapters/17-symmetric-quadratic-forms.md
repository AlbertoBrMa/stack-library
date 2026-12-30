# Matrices simétricas y formas cuadráticas

Muchas de las matrices que importan en ingeniería son **simétricas**: aᵢⱼ = aⱼᵢ. La matriz de conductancias del análisis nodal lo es, porque la resistencia entre los nodos a y b es la misma que entre b y a (capítulo 9 de *Circuitos*). La hessiana de una función lo es, porque las derivadas cruzadas no dependen del orden (capítulo 21 de *Cálculo*). La matriz AᵀA de las ecuaciones normales lo es (capítulo 13), y también la matriz de covarianzas del PCA (capítulo 21). Y todas tienen además algo en común: describen una **energía** o un **coste**, una cantidad que se escribe como **x**ᵀA**x**.

El capítulo 16 avisó de que la diagonalización puede no existir o estar tan mal condicionada que se pierdan cifras. Las simétricas se libran de los dos problemas. En este capítulo vas a ver por qué (el **teorema espectral**: autovalores reales y autovectores perpendiculares), qué significa geométricamente una **forma cuadrática** (elipses, cuencos y sillas), cómo saber si una matriz es **definida positiva** y qué tiene eso que ver con la energía de un circuito y con los mínimos del capítulo 22 de *Cálculo*, y cómo calculan los autovalores las bibliotecas, con el **algoritmo QR**. Necesitas los autovalores del capítulo 15, las bases ortonormales y Gram-Schmidt del 12 y Cholesky del 6.

## El teorema espectral

Toma la matriz simétrica

```text
S = | 5  2 |
    | 2  2 |
```

Traza 7, determinante 10 − 4 = 6, polinomio λ² − 7λ + 6 = (λ − 6)(λ − 1): autovalores 6 y 1. Los autovectores salen de S − 6I = [[−1, 2], [2, −4]], que da (2, 1), y de S − I = [[4, 2], [2, 1]], que da (1, −2). Mira su producto escalar: 2·1 + 1·(−2) = 0. **Son perpendiculares.** Los de A = [[3, 2], [1, 4]] (capítulos 15 y 16), (1, 1) y (2, −1), no lo eran.

Si se normalizan, los autovectores de S forman una base ortonormal, y la matriz Q que los tiene por columnas es **ortogonal**: QᵀQ = I, así que Q⁻¹ = Qᵀ (capítulo 12). La diagonalización queda

**S = Q·Λ·Qᵀ**

con Λ = diag(6, 1) y sin ninguna inversa que calcular:

```python
import math


def mat_mat(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(len(b))) for j in range(len(b[0]))]
            for i in range(len(a))]


def transpuesta(a):
    return [list(col) for col in zip(*a)]


def mat_vec(a, v):
    return [sum(aij * vj for aij, vj in zip(fila, v)) for fila in a]


r5 = math.sqrt(5)
Q = [[2 / r5, 1 / r5], [1 / r5, -2 / r5]]
L = [[6, 0], [0, 1]]
S = mat_mat(mat_mat(Q, L), transpuesta(Q))
print([[round(x, 12) for x in fila] for fila in S])  # => [[5.0, 2.0], [2.0, 2.0]]
print([[round(x, 12) for x in fila] for fila in mat_mat(transpuesta(Q), Q)])  # => [[1.0, 0.0], [0.0, 1.0]]
```

No es casualidad:

**Teorema espectral.** Si S es una matriz real simétrica de n×n, entonces (1) todos sus autovalores son reales, (2) autovectores de autovalores distintos son ortogonales y (3) existe una base ortonormal de autovectores, es decir, S = Q·Λ·Qᵀ con Q ortogonal y Λ diagonal real.

Las dos primeras partes se demuestran en pocas líneas.

*Autovalores reales.* Sea S·**v** = λ·**v**, con λ y **v** posiblemente complejos, y llama **v̄** al vector de conjugados. Multiplica por la izquierda por **v̄**ᵀ: **v̄**ᵀS**v** = λ·**v̄**ᵀ**v** = λ·Σ|vᵢ|². **v̄**ᵀS**v** es real, porque es igual a su conjugado: su conjugado es **v**ᵀS**v̄** (S es real), y ese número, por ser 1×1, es igual a su traspuesto, **v̄**ᵀSᵀ**v** = **v̄**ᵀS**v** (aquí entra Sᵀ = S). Como Σ|vᵢ|² es real y positivo, λ es real. ∎

*Autovectores ortogonales.* Sean S·**u** = λ·**u** y S·**v** = μ·**v** con λ ≠ μ. Calcula **u**ᵀS**v** de dos maneras: es **u**ᵀ(μ**v**) = μ·**u**·**v**, y también (S**u**)ᵀ**v** = λ·**u**·**v**, usando que **u**ᵀS = (Sᵀ**u**)ᵀ = (S**u**)ᵀ. Restando, (λ − μ)·**u**·**v** = 0, y como λ ≠ μ, **u**·**v** = 0. ∎

La tercera parte dice que hay base ortonormal de autovectores **incluso con autovalores repetidos**, y su demostración es más larga; la idea es una inducción. Se toma un autovector unitario **q**₁ (existe, porque el polinomio tiene alguna raíz y es real). El subespacio de los vectores perpendiculares a **q**₁ es **invariante**: si **x**·**q**₁ = 0, entonces (S**x**)·**q**₁ = **x**·(S**q**₁) = λ₁·**x**·**q**₁ = 0, otra vez por la simetría. Así que S actúa dentro de ese subespacio de dimensión n − 1 como una matriz simétrica más pequeña, y se repite el argumento. Esa es la diferencia con el bloque de Jordan [[1, 1], [0, 1]] del capítulo 16: allí el único autovector, (1, 0), no deja invariante su perpendicular.

Escrito columna a columna, el producto Q·Λ·Qᵀ da la **descomposición espectral**:

S = λ₁·**q**₁**q**₁ᵀ + λ₂·**q**₂**q**₂ᵀ + … + λₙ·**q**ₙ**q**ₙᵀ

Cada **q**ᵢ**q**ᵢᵀ es la proyección sobre la recta de **q**ᵢ (capítulo 12): una simétrica proyecta **x** sobre cada eje propio, estira cada trozo por su λ y vuelve a sumar.

## Formas cuadráticas

Una **forma cuadrática** es una función de la forma q(**x**) = **x**ᵀS**x**, con S simétrica. Con S de antes y **x** = (x, y):

q(x, y) = 5x² + 4xy + 2y²

(el término cruzado 4xy reúne s₁₂ y s₂₁, 2 + 2). Cualquier polinomio homogéneo de grado 2 se escribe así repartiendo el coeficiente cruzado a partes iguales: por eso basta con matrices simétricas.

El término cruzado hace difícil ver la forma de q. En las coordenadas de los autovectores desaparece. Si **y** = Qᵀ**x** son las coordenadas de **x** en la base ortonormal de autovectores, entonces **x** = Q**y** y

q = **x**ᵀS**x** = **y**ᵀQᵀ(QΛQᵀ)Q**y** = **y**ᵀΛ**y** = 6·y₁² + 1·y₂²

En esas coordenadas, la curva de nivel q = 1 es 6·y₁² + y₂² = 1: una **elipse** con semiejes 1/√6 ≈ 0,41 en la dirección de **q**₁ y 1 en la de **q**₂. Los ejes de la elipse son los autovectores, y sus longitudes, uno partido por la raíz de los autovalores. Esto es exactamente lo que el capítulo 21 de *Cálculo* veía en las isotermas de la placa, x² + 2y² = constante, con los ejes ya alineados con x e y.

![Plano de −2 a 2 en los dos ejes. Dos elipses concéntricas en azul, inclinadas: la interior es la curva de nivel q = 1 de la forma 5x² + 4xy + 2y², y la exterior, la curva q = 4, el doble de grande. Dos rectas grises discontinuas marcan sus ejes, en las direcciones de los autovectores q1 = (2, 1)/√5 y q2 = (1, −2)/√5. Sobre la elipse interior, una flecha amarilla corta, de longitud 1/√6 ≈ 0,41, va del origen al borde en la dirección de q1 (autovalor 6), y una flecha azul, de longitud 1, en la dirección de q2 (autovalor 1). El eje largo de la elipse va en la dirección del autovalor pequeño.](figures/17-quadratic-ellipse.svg "Las curvas de nivel de una forma cuadrática definida positiva son elipses con los ejes en los autovectores y semiejes 1/√λ")

Los signos de los autovalores deciden la forma:

- **Todos positivos**: q > 0 salvo en el origen. Las curvas de nivel son elipses y la gráfica de q es un **cuenco** con el mínimo en el origen.
- **Todos negativos**: lo mismo, cabeza abajo: un máximo.
- **De signos mezclados**: q es positiva en unas direcciones y negativa en otras. Las curvas de nivel son **hipérbolas** y la gráfica, una **silla** (la de x² − y², capítulo 22 de *Cálculo*).
- **Alguno nulo**: en la dirección de ese autovector, q no cambia. La gráfica es un **canal**, con una recta entera de mínimos.

Las coordenadas propias dan también los valores extremos de q sobre la esfera unidad. Con ‖**x**‖ = 1 también ‖**y**‖ = 1 (Q no cambia longitudes), y q = Σλᵢyᵢ² es una media de los λᵢ con pesos yᵢ² que suman 1. Así que, para cualquier **x** ≠ **0**:

**λ_min ≤ (x**ᵀS**x)/(x**ᵀ**x) ≤ λ_max**

El cociente del centro es el **cociente de Rayleigh** del capítulo 15, y la desigualdad explica dos cosas que allí quedaron sin explicar. El máximo y el mínimo se alcanzan en los autovectores: λ_max es el valor más alto que puede tomar el cociente. Y cerca de un autovector el cociente es **plano** (es un máximo, un mínimo o un punto crítico del cociente), así que un error ε en el vector produce un error del orden de ε² en el autovalor: por eso, con matrices simétricas, el cociente de Rayleigh converge el doble de deprisa que el vector.

## Matrices definidas positivas

**Definición.** Una matriz simétrica S es **definida positiva** si **x**ᵀS**x** > 0 para todo **x** ≠ **0**, y **semidefinida positiva** si **x**ᵀS**x** ≥ 0 para todo **x**.

Hay tres criterios equivalentes, cada uno útil en su sitio:

1. **Todos los autovalores son positivos.** Sale de q = Σλᵢyᵢ²: si algún λᵢ ≤ 0, el autovector **q**ᵢ da q ≤ 0; si todos son positivos, la suma es positiva salvo con **y** = **0**. Es el criterio que explica, pero calcular autovalores es caro.
2. **Existe la factorización de Cholesky S = L·Lᵀ** con L triangular inferior y diagonal positiva (capítulo 6). Si S = LLᵀ con L invertible, **x**ᵀS**x** = ‖Lᵀ**x**‖² > 0 para **x** ≠ **0**; el recíproco es el teorema que garantiza que Cholesky funciona con las definidas positivas. Es el criterio práctico: cuesta unas n³/3 operaciones y falla, con una raíz de un número negativo o nulo, justo cuando la matriz no es definida positiva.
3. **Los menores principales son positivos** (el **criterio de Sylvester**, que se da sin demostración): los determinantes de las submatrices de arriba a la izquierda de 1×1, 2×2, …, n×n. En 2×2, s₁₁ > 0 y det S > 0. Es el que viste en el capítulo 22 de *Cálculo* para clasificar puntos críticos: f_xx > 0 y D > 0.

Ojo: **que todos los elementos sean positivos no tiene nada que ver**. [[1, 2], [2, 1]] tiene todos los elementos positivos y no es definida positiva: con **x** = (1, −1), q = 1 − 4 + 1 = −2, y sus autovalores son 3 y −1. Y [[2, −1], [−1, 2]] tiene negativos fuera de la diagonal y sí lo es (autovalores 3 y 1). Cholesky lo detecta sin calcular autovalores:

```python
from fractions import Fraction


def cholesky(s):
    n = len(s)
    l = [[0] * n for _ in range(n)]
    for j in range(n):
        d = s[j][j] - sum(l[j][k] ** 2 for k in range(j))
        if d <= 0:
            return None
        l[j][j] = math.sqrt(d)
        for i in range(j + 1, n):
            l[i][j] = (s[i][j] - sum(l[i][k] * l[j][k] for k in range(j))) / l[j][j]
    return l


for m in ([[5, 2], [2, 2]], [[1, 2], [2, 1]], [[2, -1], [-1, 2]]):
    print(m, cholesky(m) is not None)
```

```text
[[5, 2], [2, 2]] True
[[1, 2], [2, 1]] False
[[2, -1], [-1, 2]] True
```

Hay una fuente inagotable de matrices semidefinidas positivas: **AᵀA, para cualquier A** (no hace falta que sea cuadrada). Porque **x**ᵀAᵀA**x** = (A**x**)·(A**x**) = ‖A**x**‖² ≥ 0, y vale cero solo si A**x** = **0**. Así que AᵀA es definida positiva si y solo si las columnas de A son independientes. La matriz de las ecuaciones normales del capítulo 13 es de este tipo, y por eso allí se podía resolver con Cholesky.

## La energía de un circuito

La matriz de conductancias del puente de referencia, en milisiemens, es

```text
G = | 11,4545  −1,0000  −0,4545 |
    | −1,0000   1,6673  −0,2128 |
    | −0,4545  −0,2128   1,6673 |
```

con las tensiones de nodo (Vt, Va, Vb) = (8,4522; 5,4522; 3) V del capítulo 5. Es simétrica, y la forma cuadrática **v**ᵀG**v** tiene un significado físico. Cada resistencia entre los nodos i y j, de conductancia g, aporta a G una matriz que solo tiene g en las posiciones (i, i) y (j, j) y −g en (i, j) y (j, i): g·(**e**ᵢ − **e**ⱼ)(**e**ᵢ − **e**ⱼ)ᵀ. Una resistencia del nodo i a masa aporta g·**e**ᵢ**e**ᵢᵀ. Sumando todas, G = Σ g·**d**·**d**ᵀ, donde **d** es la diferencia de vectores de la base de cada rama (es la G = AᵀYA de la matriz de incidencia, capítulo 4 de *Sistemas eléctricos de potencia*). Entonces

**v**ᵀG**v** = Σ g·(**d**·**v**)² = Σ g·(Vᵢ − Vⱼ)²

la suma, rama a rama, de la potencia que disipa cada conductancia: **la potencia total disipada**. Con la fuente pasada a su equivalente de Norton (90 mA en paralelo con 100 Ω, capítulo 10 de *Circuitos*), es la potencia que entrega la fuente de corriente, **v**ᵀ**i** = Vt·90 mA, porque G**v** = **i**. Que una potencia disipada en resistencias no pueda ser negativa es la razón física de que G sea semidefinida positiva:

```python
G = [[1 / 100 + 1 / 1000 + 1 / 2200, -1 / 1000, -1 / 2200],
     [-1 / 1000, 1 / 1000 + 1 / 2200 + 1 / 4700, -1 / 4700],
     [-1 / 2200, -1 / 4700, 1 / 2200 + 1 / 1000 + 1 / 4700]]
v = [972 / 115, 627 / 115, 3.0]
potencia = sum(v[i] * G[i][j] * v[j] for i in range(3) for j in range(3))
print(round(potencia, 6), round(v[0] * 0.09, 6))  # => 0.760696 0.760696
print(cholesky(G) is not None)  # => True
```

Es además **definida** positiva, porque todos los nodos tienen un camino a masa: no disipar nada obliga a que todas las diferencias de tensión, también con masa, sean cero, es decir, a **v** = **0**. Quita las tres conexiones a masa (la fuente, R2 y R4) y deja solo R1, R3 y R5 entre t, a y b: el circuito queda **flotante**. Entonces subir las tres tensiones a la vez no cambia ninguna corriente, **v** = (1, 1, 1) da potencia cero y es un autovector de autovalor 0. La matriz es singular y semidefinida, pero no definida positiva. Con fracciones, para que el redondeo no esconda el cero, Cholesky llega al último pivote y lo encuentra nulo:

```python
g1, g3, g5 = Fraction(1, 1000), Fraction(1, 2200), Fraction(1, 4700)
G_flotante = [[g1 + g3, -g1, -g3], [-g1, g1 + g5, -g5], [-g3, -g5, g3 + g5]]
print(mat_vec(G_flotante, [1, 1, 1]))  # => [Fraction(0, 1), Fraction(0, 1), Fraction(0, 1)]


def pivotes_cholesky(s):
    n = len(s)
    a = [fila[:] for fila in s]
    pivotes = []
    for k in range(n):
        pivotes.append(a[k][k])
        if a[k][k] == 0:
            break
        for i in range(k + 1, n):
            factor = a[i][k] / a[k][k]
            for j in range(k, n):
                a[i][j] -= factor * a[k][j]
    return pivotes


print([p > 0 for p in pivotes_cholesky(G_flotante)], pivotes_cholesky(G_flotante)[-1])  # => [True, True, False] 0
```

(Los pivotes de la eliminación sin pivoteo son los cuadrados de la diagonal de Cholesky: con números exactos no hace falta ninguna raíz.) Es el nodo flotante del capítulo 11 visto desde la energía: el autovector del cero es la tensión de referencia que nadie ha fijado.

Con la energía almacenada pasa lo mismo. Dos bobinas acopladas guardan W = ½·**i**ᵀL**i**, con L = [[L₁, M], [M, L₂]] (capítulo 17 de *Electromagnetismo y ondas*); como W no puede ser negativa, L es semidefinida positiva y, por Sylvester, L₁·L₂ ≥ M²: el **coeficiente de acoplamiento** k = M/√(L₁L₂) no pasa de 1.

## La hessiana y las curvaturas principales

Cerca de un punto **x**₀, una función suave de varias variables se aproxima por su desarrollo de orden dos (capítulo 22 de *Cálculo*):

f(**x**₀ + **h**) ≈ f(**x**₀) + ∇f·**h** + ½·**h**ᵀH**h**

donde H es la hessiana, la matriz simétrica de las segundas derivadas. El último término es una forma cuadrática, y sus autovalores son las **curvaturas principales**: la segunda derivada de f a lo largo de cada autovector. En un punto crítico (∇f = **0**) mandan ellas, y la clasificación del capítulo 22 de *Cálculo* se generaliza a n variables:

- H definida positiva: **mínimo** local;
- H definida negativa (−H definida positiva): **máximo** local;
- H con autovalores de signos distintos: **punto de silla**;
- H semidefinida con algún autovalor nulo: el orden dos no decide.

Vuelve a la placa del capítulo 21 de *Cálculo*, T(x, y) = 25 + 40·e^(−(x² + 2y²)/4) °C. En el centro, el punto más caliente, la hessiana es diagonal: H = diag(−20, −40) K/cm². Definida negativa: un máximo, con la curvatura doble a lo largo de y, que es por lo que las isotermas son elipses con el eje x √2 veces más largo. Más interesante es el punto (1,2; −0,6) que usaba el capítulo 22 de *Cálculo*, que no es crítico. Las segundas derivadas, derivando dos veces la exponencial, son T_xx = E·(x²/4 − ½), T_yy = E·(y² − 1) y T_xy = E·x·y/2, con E = 40·e^(−(x² + 2y²)/4):

```python
def hessiana_placa(x, y):
    e = 40 * math.exp(-(x * x + 2 * y * y) / 4)
    return [[e * (x * x / 4 - 0.5), e * x * y / 2], [e * x * y / 2, e * (y * y - 1)]]


def autopares_simetrica_2x2(s):
    (a, b), (_, d) = s
    media, radio = (a + d) / 2, math.hypot((a - d) / 2, b)
    pares = []
    for lam in (media + radio, media - radio):
        v = [b, lam - a] if b != 0 else ([1, 0] if lam == a else [0, 1])
        largo = math.hypot(*v)
        pares.append((lam, [c / largo for c in v]))
    return pares


H = hessiana_placa(1.2, -0.6)
print([[round(x, 3) for x in fila] for fila in H])  # => [[-3.263, -8.392], [-8.392, -14.918]]
for lam, q in autopares_simetrica_2x2(H):
    print(round(lam, 3), [round(c, 3) for c in q])
```

```text
1.126 [-0.886, 0.463]
-19.307 [-0.463, -0.886]
```

(En una simétrica de 2×2, los autovalores son la media de la diagonal más o menos √(((a − d)/2)² + b²).) Las curvaturas principales tienen **signos opuestos**: aunque la placa tiene un único máximo, su superficie en ese punto tiene forma de silla. En la dirección (−0,886; 0,463), que es casi exactamente la radial (el punto está en la dirección (0,894; −0,447) desde el centro: 1° de diferencia, contando con que el signo de un autovector no importa), la curvatura es +1,13 K/cm²: el punto está en la ladera, más allá de la inflexión de la campana, donde el perfil radial ya se curva hacia arriba. En la dirección perpendicular, que forma unos 17° con la tangente a la isoterma, es −19,3: moverse casi a lo largo de la isoterma mantiene la temperatura en primer orden, y en segundo orden la hace bajar deprisa, porque la isoterma se curva y uno se sale de ella hacia fuera.

![Isotermas de la placa en azul, cada 5 grados de 30 a 60, elipses centradas en el origen con el eje largo horizontal, para x entre −3 y 3 y y entre −2,4 y 2,4 centímetros. En el punto (1,2; −0,6), marcado con un punto negro, salen dos flechas perpendiculares: una amarilla, en la dirección (0,886; −0,463), hacia fuera y casi exactamente en la prolongación de la línea gris discontinua que une el centro con el punto, rotulada con la curvatura +1,13; y una negra, en la dirección (0,463; 0,886), que sube hacia la derecha cruzando las isotermas en ángulo agudo, rotulada con la curvatura −19,31. Las direcciones son las de los autovectores del texto con el signo cambiado, que no importa.](figures/17-plate-curvatures.svg "Las direcciones principales de la hessiana de la placa en (1,2; −0,6): curvatura positiva en la dirección radial y muy negativa en la perpendicular")

Las curvaturas principales deciden también el descenso de gradiente del capítulo 22 de *Cálculo*: el cuenco (x² + 10y²)/2 tenía κ = 10, y girado seguiría teniendo autovalores 1 y 10 y el mismo comportamiento, aunque su hessiana ya no fuese diagonal. La última sección lo aplica a un ajuste real.

## El algoritmo QR

En el capítulo 15 viste que los autovalores no se calculan con el polinomio, y que el método de la potencia solo da uno. ¿Cómo se obtienen todos a la vez? El método que usan las bibliotecas desde los años sesenta (lo publicaron John Francis y Vera Kublanovskaya, de forma independiente, hacia 1961) es sorprendentemente sencillo de escribir:

1. Factoriza A₀ = A como A₀ = Q₀R₀ (Q ortogonal, R triangular superior: la QR de los capítulos 12 y 14).
2. Multiplica los factores **al revés**: A₁ = R₀Q₀.
3. Repite con A₁, A₂…

Como R₀ = Q₀ᵀA₀, el paso 2 es A₁ = Q₀ᵀA₀Q₀: una **semejanza** con una matriz ortogonal, que no cambia los autovalores y conserva la simetría. Lo que no es evidente es que la sucesión Aₖ converge, cuando los autovalores tienen módulos distintos, a una matriz **triangular** (diagonal, si A es simétrica), y entonces los autovalores se leen en su diagonal (capítulo 15). La razón es que el algoritmo QR es el método de la potencia aplicado a la vez a todas las columnas, ortonormalizándolas en cada paso para que no se colapsen sobre el autovector dominante. No se demuestra aquí, pero se puede medir.

Para la QR usa Gram-Schmidt modificado (capítulo 12), suficiente para matrices pequeñas y bien condicionadas como estas:

```python
def qr(a):
    n = len(a)
    columnas = [list(col) for col in zip(*a)]
    q_cols, r = [], [[0.0] * n for _ in range(n)]
    for j in range(n):
        v = columnas[j][:]
        for i, q in enumerate(q_cols):
            r[i][j] = sum(x * y for x, y in zip(q, v))
            v = [x - r[i][j] * y for x, y in zip(v, q)]
        r[j][j] = math.sqrt(sum(x * x for x in v))
        q_cols.append([x / r[j][j] for x in v])
    return transpuesta(q_cols), r


def fuera_diagonal(a):
    return max(abs(a[i][j]) for i in range(len(a)) for j in range(i))


def algoritmo_qr(a, pasos):
    historia = []
    for _ in range(pasos):
        q, r = qr(a)
        a = mat_mat(r, q)
        historia.append(fuera_diagonal(a))
    return a, historia


G_ms = [[1000 * x for x in fila] for fila in G]
final, historia = algoritmo_qr(G_ms, 60)
autovalores = [final[i][i] for i in range(3)]
print([round(x, 4) for x in autovalores])  # => [11.5744, 1.8678, 1.3469]
print(round(sum(autovalores), 4), round(sum(G_ms[i][i] for i in range(3)), 4))  # => 14.7892 14.7892
print(round(autovalores[0] * autovalores[1] * autovalores[2], 3))  # => 29.119
print([f"{historia[k]:.1e}" for k in (0, 9, 19, 39, 59)])  # => ['2.6e-01', '2.3e-02', '8.8e-04', '1.3e-06', '1.8e-09']
```

Los autovalores de G son 11,5744; 1,8678 y 1,3469 mS, todos positivos, como tenía que ser en una matriz definida positiva. Su suma es la traza, 14,7892, y su producto, 29,119 mS³, el determinante de G (capítulo 7). Pero la convergencia es lenta: 60 pasos para dejar los elementos de fuera de la diagonal en 2·10⁻⁹. El elemento (i + 1, i) baja como |λᵢ₊₁/λᵢ|ᵏ, y aquí el cociente entre los dos autovalores pequeños es 1,3469/1,8678 = 0,72: cada paso solo gana un 28 %.

La cura es la misma que en el capítulo 15: el **desplazamiento**. Se factoriza Aₖ − σI = QR y se toma Aₖ₊₁ = RQ + σI, que sigue siendo semejante a Aₖ, eligiendo como σ el último elemento de la diagonal, la mejor estimación disponible de un autovalor. La última fila converge entonces muchísimo más deprisa (cuadráticamente en general, cúbicamente con matrices simétricas): el número de cifras correctas se triplica en cada paso.

```python
def paso_desplazado(a):
    n = len(a)
    sigma = a[n - 1][n - 1]
    q, r = qr([[a[i][j] - (sigma if i == j else 0) for j in range(n)] for i in range(n)])
    rq = mat_mat(r, q)
    return [[rq[i][j] + (sigma if i == j else 0) for j in range(n)] for i in range(n)]


a = G_ms
for paso in range(1, 6):
    a = paso_desplazado(a)
    print(paso, f"{max(abs(a[2][0]), abs(a[2][1])):.1e}", round(a[2][2], 10))
```

```text
1 2.2e-01 1.7523881136
2 7.7e-02 1.856078012
3 1.8e-03 1.8678236212
4 2.2e-08 1.8678300264
5 4.2e-23 1.8678300264
```

Del paso 3 al 4, el error pasa de 10⁻³ a 10⁻⁸, y del 4 al 5, a 10⁻²³: cada vez se eleva aproximadamente al cubo, y el autovalor 1,86783 está calculado. Entonces se **deflaciona**: se quita la última fila y la última columna, y se sigue con la matriz de 2×2 que queda. La figura compara las dos versiones.

![Gráfica en escala logarítmica, de 1 a 10 elevado a −10, del mayor elemento de fuera de la diagonal frente al número de pasos, de 0 a 60. La curva azul, del algoritmo QR sin desplazamiento sobre la matriz de conductancias del puente, empieza en 1 y baja en una recta poco inclinada, con pendiente de 0,72 por paso, hasta 2 por 10 elevado a −9 en el paso 60. La curva amarilla, de la última fila con desplazamiento, cae casi en vertical: 0,45 al principio, 0,2 en el primer paso, 10 elevado a −3 en el tercero y 2 por 10 elevado a −8 en el cuarto; el quinto paso, 4 por 10 elevado a −23, queda fuera de la gráfica. Una línea gris discontinua marca la pendiente 0,72 que predice el cociente de los dos autovalores pequeños.](figures/17-qr-convergence.svg "El algoritmo QR sin desplazamiento avanza con el cociente 0,72 de los autovalores; con desplazamiento, la última fila converge en cuatro o cinco pasos")

Las versiones de verdad reducen antes la matriz a **tridiagonal** (si es simétrica; a Hessenberg si no) con reflexiones de Householder (capítulo 14), una sola vez; esa forma se conserva al iterar, y cada paso cuesta del orden de n operaciones (n² con Hessenberg) en lugar de n³. Con el desplazamiento de Wilkinson bastan muy pocos pasos por autovalor, y los autovectores salen de acumular el producto de las Q. Son las rutinas de LAPACK que usa numpy (capítulo 24).

## Con el ordenador: por qué el descenso de gradiente no ajusta la Pt100

El capítulo 13 ajusta la curva de la Pt100, R(T) = R₀·(1 + A·T + B·T²), con 21 medidas de 0 a 200 °C, por mínimos cuadrados. Es un modelo lineal en los parámetros **p** = (R₀, R₀A, R₀B), con columnas 1, T y T² en la matriz X. En aprendizaje automático se resolvería con descenso de gradiente sobre el error E(**p**) = ‖X**p** − **r**‖². ¿Funcionaría?

La hessiana de E es H = 2XᵀX, constante, simétrica y definida positiva (las tres columnas son independientes). Según el capítulo 22 de *Cálculo*, el descenso con el mejor paso fijo multiplica el error en cada iteración por algo cercano a 1 − 1/κ, donde κ = λ_max/λ_min es el número de condición de H. Calcula sus autovalores con el algoritmo QR de este capítulo:

```python
temperaturas = [10 * k for k in range(21)]


def hessiana_ajuste(escala):
    x = [[1, t / escala, (t / escala) ** 2] for t in temperaturas]
    return x, [[2 * e for e in fila] for fila in mat_mat(transpuesta(x), x)]


for escala in (1, 200):
    _, H = hessiana_ajuste(escala)
    final, _ = algoritmo_qr(H, 300)
    lams = sorted(final[i][i] for i in range(3))
    print(escala, [f"{lam:.4g}" for lam in lams], f"{lams[-1] / lams[0]:.3g}")
```

```text
1 ['5.611', '3.578e+04', '1.445e+10'] 2.58e+09
200 ['0.1356', '5.607', '59.64'] 440
```

Con T en grados, κ = 2,6·10⁹. Los autovalores van de 5,6 a 1,4·10¹⁰ porque las columnas tienen escalas muy distintas: la de T² llega a 40.000, la de unos vale 1. El paso tiene que ser menor que 2/λ_max para no divergir, y con ese paso la componente del error en la dirección del autovalor pequeño se reduce un factor 1 − 5,6/1,4·10¹⁰ por iteración: harían falta miles de millones de iteraciones. Si la temperatura se escala a t = T/200, entre 0 y 1, las tres columnas son comparables y κ baja a 440. Pruébalo con medidas sin ruido, para saber exactamente dónde está el mínimo: con t, los parámetros correctos son (100; 0,39083·200; −5,775·10⁻⁵·200²) = (100; 78,166; −2,31).

```python
def descenso(escala, iteraciones):
    x, H = hessiana_ajuste(escala)
    exactos = [100, 3.9083e-1 * escala, -5.775e-5 * escala ** 2]
    r = mat_vec(x, exactos)
    final, _ = algoritmo_qr(H, 300)
    paso = 1 / max(final[i][i] for i in range(3))
    p = [0.0, 0.0, 0.0]
    for _ in range(iteraciones):
        residuo = [e - ri for e, ri in zip(mat_vec(x, p), r)]
        gradiente = [2 * sum(x[i][j] * residuo[i] for i in range(21)) for j in range(3)]
        p = [pj - paso * gj for pj, gj in zip(p, gradiente)]
    return p, exactos


p, _ = descenso(1, 5000)
print([f"{c:.3g}" for c in p])  # => ['0.000755', '0.0288', '0.00612']
p, exactos = descenso(200, 5000)
print([round(c, 3) for c in p], max(abs(a - b) for a, b in zip(p, exactos)) < 1e-3)  # => [100.0, 78.166, -2.31] True
```

Con T en grados, tras 5000 iteraciones el descenso da R₀ = 0,00076 Ω en lugar de 100: solo ha ajustado la dirección de curvatura enorme (la del término en T²). Con t escalada, las mismas 5000 iteraciones dan los tres parámetros con tres decimales: (1 − 1/440)⁵⁰⁰⁰ ≈ e^(−11,4) ≈ 10⁻⁵, que es lo que se ve. Por eso cualquier tutorial de redes neuronales pide **normalizar las entradas** antes de entrenar: cambia el número de condición de la hessiana en órdenes de magnitud. Y por eso, con 3 parámetros lineales, lo sensato es resolver directamente (con QR, capítulo 14), que no depende de κ para converger, aunque sí para la precisión (capítulo 8).

## Resumen

- Una matriz real **simétrica** tiene autovalores reales y una base ortonormal de autovectores: S = Q·Λ·Qᵀ con Q ortogonal (**teorema espectral**). Equivalentemente, S = Σλᵢ**q**ᵢ**q**ᵢᵀ, una suma de proyecciones pesadas.
- Una **forma cuadrática** q(**x**) = **x**ᵀS**x** se escribe sin términos cruzados en las coordenadas propias: Σλᵢyᵢ². Si todos los λ son positivos, sus curvas de nivel son elipses con ejes en los autovectores y semiejes 1/√λᵢ; con signos mezclados, hipérbolas.
- El **cociente de Rayleigh** de una simétrica está entre λ_min y λ_max, y es plano cerca de un autovector.
- S es **definida positiva** si **x**ᵀS**x** > 0 para todo **x** ≠ **0**: todos los autovalores positivos, Cholesky funciona, o los menores principales son positivos. AᵀA es siempre semidefinida, y definida si las columnas de A son independientes.
- **v**ᵀG**v** es la potencia disipada en una red de resistencias: G es definida positiva si todos los nodos llegan a masa, y singular (con (1, …, 1) en el espacio nulo) si el circuito flota. Que la energía magnética no sea negativa obliga a k ≤ 1 en dos bobinas acopladas.
- Los autovalores de la **hessiana** son las curvaturas principales: clasifican los puntos críticos en n variables y su cociente, el número de condición, marca la velocidad del descenso de gradiente.
- El **algoritmo QR** (factorizar Aₖ = QR y tomar Aₖ₊₁ = RQ) converge a una matriz diagonal (o triangular) con los autovalores, con un factor |λᵢ₊₁/λᵢ| por paso; con **desplazamientos** converge cúbicamente en matrices simétricas. Las bibliotecas reducen antes a forma tridiagonal o de Hessenberg.
- Escalar las variables de un ajuste cambia el número de condición de su hessiana: en la Pt100, de 2,6·10⁹ a 440.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Cuáles de estas matrices son definidas positivas? [[4, 2], [2, 1]]; [[4, 2], [2, 3]]; [[−2, 1], [1, −2]]; [[1, 1, 0], [1, 2, 1], [0, 1, 2]]. Razona con el criterio que te resulte más rápido en cada caso y di qué forma tienen las curvas de nivel de las dos primeras.</summary>

- [[4, 2], [2, 1]]: s₁₁ = 4 > 0 pero det = 4 − 4 = 0. Es **semidefinida**, no definida: el autovalor 0 tiene autovector (1, −2) (4 − 4 = 0, 2 − 2 = 0), y q(1, −2) = 0. Sus curvas de nivel son pares de rectas paralelas: q = (2x + y)², un canal a lo largo de la recta 2x + y = 0.
- [[4, 2], [2, 3]]: s₁₁ = 4 > 0 y det = 12 − 4 = 8 > 0: **definida positiva**. Curvas de nivel elípticas; autovalores (7 ± √17)/2 = 5,56 y 1,44.
- [[−2, 1], [1, −2]]: s₁₁ < 0, así que no. Es **definida negativa** (autovalores −1 y −3): −S es definida positiva. Es la hessiana de un máximo.
- La de 3×3: menores 1, 1·2 − 1 = 1 y det = 1·(4 − 1) − 1·(2 − 0) + 0 = 1, todos positivos: **definida positiva**.

```python
for m in ([[4, 2], [2, 1]], [[4, 2], [2, 3]], [[-2, 1], [1, -2]], [[1, 1, 0], [1, 2, 1], [0, 1, 2]]):
    print(cholesky(m) is not None, [p > 0 for p in pivotes_cholesky([[Fraction(x) for x in f] for f in m])])
```

```text
False [True, False]
True [True, True]
False [False, False]
True [True, True, True]
```

Con la primera, el segundo pivote exacto es cero, no negativo: semidefinida.
</details>

<details class="ej" markdown="1">
<summary>2. Demuestra que los autovalores de una matriz ortogonal tienen módulo 1 y que los de una matriz de proyección (P² = P, Pᵀ = P) solo pueden ser 0 o 1. Compruébalo con el giro de 30° y con la proyección sobre la recta de (1, 2).</summary>

*Ortogonal.* Si Q**v** = λ**v**, como Q conserva las longitudes (‖Q**v**‖² = **v**ᵀQᵀQ**v** = **v**ᵀ**v**, capítulo 12), ‖**v**‖ = ‖Q**v**‖ = |λ|·‖**v**‖, y |λ| = 1. Con autovalores complejos el argumento es el mismo con el módulo complejo. Un giro de 30° tiene autovalores e^(±i·30°), de módulo 1 (capítulo 15); una reflexión, 1 y −1.

*Proyección.* Si P**v** = λ**v**, aplicando P otra vez, P²**v** = λ²**v**; como P² = P, también P²**v** = λ**v**. Así que λ² = λ, λ = 0 o 1, y la traza (la suma de los autovalores) es la dimensión del subespacio sobre el que proyecta.

```python
u = [1 / math.sqrt(5), 2 / math.sqrt(5)]
P = [[u[i] * u[j] for j in range(2)] for i in range(2)]
pares = autopares_simetrica_2x2(P)
print([round(lam, 12) + 0.0 for lam, _ in pares], round(P[0][0] + P[1][1], 12))  # => [1.0, 0.0] 1.0
print([round(c, 6) for c in pares[0][1]])  # => [0.447214, 0.894427]
```

El autovector de 1 es (1, 2)/√5, la recta sobre la que se proyecta.
</details>

<details class="ej" markdown="1">
<summary>3. Una red de cuatro nodos tiene resistencias de 1 kΩ entre cada par de nodos consecutivos de un anillo (1–2, 2–3, 3–4, 4–1) y una de 10 kΩ del nodo 1 a masa. Calcula los autovalores de su matriz de conductancias con el algoritmo QR y explica el más pequeño. ¿Qué dice ese autovalor sobre la precisión con que se pueden calcular las tensiones?</summary>

En milisiemens, cada resistencia del anillo es 1 mS y la de masa, 0,1 mS. La matriz tiene 2 en la diagonal (dos vecinos), 2,1 en el nodo 1 y −1 entre vecinos del anillo.

```python
Ga = [[2.1, -1, 0, -1], [-1, 2, -1, 0], [0, -1, 2, -1], [-1, 0, -1, 2]]
final, _ = algoritmo_qr(Ga, 200)
lams = sorted(final[i][i] for i in range(4))
print([round(x, 4) for x in lams], round(lams[-1] / lams[0], 1))  # => [0.0242, 2.0, 2.05, 4.0258] 166.1
```

Los autovalores son 0,0242; 2; 2,050 y 4,026 mS. Sin la resistencia de masa, la matriz sería la de un anillo flotante, con autovalores 0, 2, 2 y 4 (el 0 con el autovector (1, 1, 1, 1): subir todas las tensiones a la vez). La conexión a masa, muy débil (0,1 mS frente a los 1 mS del anillo), levanta ese cero solo hasta 0,0242 (casi 0,1/4: el modo común reparte la conexión a masa entre los cuatro nodos), y retoca algo los demás. El autovector del autovalor pequeño sigue siendo casi (1, 1, 1, 1): es el «modo común» de la red, que solo está sujeto a masa por un hilo. Como la matriz es simétrica, su número de condición en norma 2 es el cociente de sus autovalores extremos, κ = 4,026/0,0242 ≈ 166 (capítulo 8): se pierden poco más de dos cifras, nada grave. Con una conexión a masa de 10 MΩ, el autovalor pequeño bajaría a unos 2,5·10⁻⁵ y κ subiría a 1,6·10⁵: un nodo casi flotante, que SPICE delata con avisos de matriz mal condicionada o con el clásico «no DC path to ground».
</details>
