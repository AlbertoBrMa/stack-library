# La descomposición en valores singulares

Los autovalores de la parte IV solo existen para matrices cuadradas, y solo las simétricas dan una base de autovectores ortogonales (capítulo 17). Pero casi todas las matrices del trabajo real son rectangulares o no son simétricas: una tabla de 300 medidas de 5 sensores, una imagen de 64 × 64 píxeles, el jacobiano de un ajuste con 21 medidas y 3 parámetros (capítulo 23 de *Cálculo*), los pesos de una capa de una red neuronal. ¿Hay algo que diga, para cualquiera de ellas, qué direcciones estira y cuánto?

Lo hay, y es la herramienta más útil de todo el álgebra lineal numérica: la **descomposición en valores singulares** o **SVD** (del inglés *singular value decomposition*). Dice que **toda** matriz, de cualquier forma, es un giro, un estiramiento a lo largo de los ejes y otro giro. La vas a ver con un círculo que se convierte en elipse, a deducir de los autovalores de AᵀA, a calcular con Jacobi de un lado y a usar para leer el rango y el número de condición, aproximar una matriz por otra de rango bajo y resolver mínimos cuadrados con la pseudoinversa.

## Lo que hace una matriz con un círculo

Empieza por una matriz de 2 × 2 cualquiera, sin ninguna simetría:

```text
A = | 3  0 |
    | 4  5 |
```

En el capítulo 3 viste que una matriz transforma la rejilla del plano en otra rejilla de paralelogramos. Mira ahora qué hace con la circunferencia unidad, los vectores de longitud 1: los convierte en una **elipse** (la figura de `circle_image` del capítulo 3). La pregunta es qué dirección sale más estirada y cuánto. Con números, como siempre: recorre la circunferencia en pasos de una décima de grado y mide la longitud de A·**x**.

```python
import math

A = [[3, 0], [4, 5]]


def aplicar(a, x):
    return [sum(a[i][j] * x[j] for j in range(len(x))) for i in range(len(a))]


def norma(x):
    return math.sqrt(sum(t * t for t in x))


medidas = []
for decimas in range(1800):
    angulo = math.radians(decimas / 10)
    medidas.append((norma(aplicar(A, [math.cos(angulo), math.sin(angulo)])), decimas / 10))
largo, corto = max(medidas), min(medidas)
print(round(largo[0], 4), largo[1], round(corto[0], 4), corto[1])  # => 6.7082 45.0 2.2361 135.0
```

Basta media vuelta (**x** y −**x** dan la misma longitud). La dirección que más se estira es la de 45°, que sale 6,7082 veces más larga; la que menos, la de 135°, perpendicular a la primera, que sale 2,2361 veces más larga. Esos dos números son los **valores singulares** de A, σ₁ = 6,7082 y σ₂ = 2,2361, y las dos direcciones perpendiculares de partida, **v**₁ = (1, 1)/√2 y **v**₂ = (−1, 1)/√2, sus **vectores singulares derechos**.

¿A dónde van? A·**v**₁ = (3, 9)/√2 y A·**v**₂ = (−3, 1)/√2, de producto escalar (−9 + 9)/2 = 0: también son perpendiculares, los semiejes de la elipse. Divididos por su longitud son los **vectores singulares izquierdos**, **u**₁ = (1, 3)/√10 y **u**₂ = (−3, 1)/√10. Lo que hace A se resume en tres pasos:

1. **Gira** el plano para que **v**₁ y **v**₂ caigan sobre los ejes x e y: es multiplicar por Vᵀ, la matriz que tiene **v**₁ y **v**₂ como filas.
2. **Estira** el eje x por σ₁ y el eje y por σ₂: es multiplicar por la matriz diagonal Σ = diag(σ₁, σ₂).
3. **Gira** los ejes hasta **u**₁ y **u**₂: es multiplicar por U, la matriz que tiene **u**₁ y **u**₂ como columnas.

![Cuatro planos en dos filas, con sus ejes. Arriba a la izquierda, la circunferencia unidad con dos flechas perpendiculares de longitud 1: v1 en azul a 45 grados y v2 en amarillo a 135 grados. Arriba a la derecha, tras multiplicar por V traspuesta, la circunferencia girada, con v1 sobre el eje x y v2 sobre el eje y. Abajo a la izquierda, tras multiplicar por Sigma, una elipse con los ejes alineados, de semiejes 6,71 en x y 2,24 en y. Abajo a la derecha, tras multiplicar por U, la elipse girada: el semieje largo, sigma1 por u1 en azul, apunta arriba a la derecha con pendiente 3, y el corto, sigma2 por u2 en amarillo, arriba a la izquierda, perpendicular al primero. Es la imagen de la circunferencia por A.](figures/20-svd-steps.svg "A = U·Σ·Vᵀ: girar, estirar a lo largo de los ejes y volver a girar")

En fórmula, A = U·Σ·Vᵀ, con σ₁ = √45 y σ₂ = √5 (de dónde salen esos números exactos lo verás dentro de dos secciones).

## El teorema: toda matriz es giro, estiramiento y giro

Lo que has visto con una matriz de 2 × 2 vale para todas.

**Teorema (descomposición en valores singulares).** Toda matriz real A de m × n se puede escribir como

A = U·Σ·Vᵀ

donde U es una matriz **ortogonal** de m × m, V es ortogonal de n × n y Σ es de m × n, con ceros fuera de la diagonal y en la diagonal los **valores singulares** σ₁ ≥ σ₂ ≥ … ≥ σₚ ≥ 0, con p = mín(m, n).

Recuerda del capítulo 12 que una matriz Q es ortogonal si sus columnas son ortonormales, QᵀQ = I: no cambia longitudes ni ángulos (‖Q·**x**‖ = ‖**x**‖), así que es un giro, una reflexión o las dos cosas. Por eso la lectura geométrica sobrevive en cualquier dimensión: Vᵀ gira el espacio de partida, Σ estira cada eje por su σᵢ (y, si m ≠ n, añade o quita dimensiones) y U gira el espacio de llegada. Los σ son únicos; a los vectores singulares se les puede cambiar el signo a **u**ᵢ y **v**ᵢ a la vez.

Leído columna a columna, A·V = U·Σ dice que

A·**v**ᵢ = σᵢ·**u**ᵢ     para i = 1, …, p

Cada vector singular derecho va a parar a su vector singular izquierdo multiplicado por σᵢ. Se parece a la definición de autovector, A·**v** = λ·**v**, con una diferencia esencial: aquí el vector de llegada es **otro**, que vive en otro espacio si m ≠ n.

Cuando m > n, las últimas m − n columnas de U se multiplican por filas de ceros de Σ y no aportan nada. Quitarlas da la **SVD reducida**, que es la que se guarda en la práctica: U de m × n, Σ cuadrada de n × n y V de n × n. Y si escribes el producto U·Σ·Vᵀ como suma de productos exteriores de columnas por filas (la cuarta forma de ver el producto del capítulo 4), aparece la forma más útil de todas:

A = σ₁·**u**₁·**v**₁ᵀ + σ₂·**u**₂·**v**₂ᵀ + … + σₚ·**u**ₚ·**v**ₚᵀ

Cada término **u**ᵢ·**v**ᵢᵀ es una matriz de m × n de **rango 1** (todas sus filas son múltiplos de **v**ᵢᵀ), y la SVD ordena esas piezas de mayor a menor importancia.

![Dos filas de rectángulos que representan formas de matrices. Arriba, una matriz alta A de m por n es igual al producto de una U alta de m por n, una Sigma cuadrada de n por n con solo la diagonal marcada y una V traspuesta cuadrada de n por n. Abajo, la misma A como suma de piezas de rango 1: sigma1 por una columna u1 por una fila v1 traspuesta, más sigma2 por u2 por v2 traspuesta, y así sucesivamente.](figures/20-svd-shapes.svg "La SVD reducida y la misma matriz como suma de piezas de rango 1")

## De dónde sale: los autovalores de AᵀA

Los números exactos de la primera sección tienen una explicación. Si A = U·Σ·Vᵀ, entonces

AᵀA = V·Σᵀ·Uᵀ·U·Σ·Vᵀ = V·(ΣᵀΣ)·Vᵀ

porque UᵀU = I. ΣᵀΣ es diagonal con los σᵢ² en la diagonal, así que esto es la diagonalización de AᵀA (capítulo 16) con una base ortonormal de autovectores: **los vectores singulares derechos son los autovectores de AᵀA y los valores singulares son las raíces cuadradas de sus autovalores**. Con la A del ejemplo:

```text
AᵀA = | 3  4 | · | 3  0 | = | 25  20 |
      | 0  5 |   | 4  5 |   | 20  25 |
```

Sus autovalores salen de λ² − 50·λ + 225 = 0 (traza 50, determinante 625 − 400 = 225): λ = 45 y λ = 5, con autovectores (1, 1) y (−1, 1). De ahí σ₁ = √45 y σ₂ = √5.

Este razonamiento también sirve al revés, y entonces es la **demostración del teorema**. Es corta y merece la pena:

1. AᵀA es de n × n y simétrica, porque (AᵀA)ᵀ = AᵀA. Por el teorema espectral (capítulo 17) tiene autovalores reales λ₁ ≥ … ≥ λₙ y una base ortonormal de autovectores **v**₁, …, **v**ₙ.
2. Los λᵢ no son negativos: **v**ᵢᵀ·AᵀA·**v**ᵢ = λᵢ·**v**ᵢᵀ·**v**ᵢ = λᵢ, y el lado izquierdo es (A·**v**ᵢ)·(A·**v**ᵢ) = ‖A·**v**ᵢ‖² ≥ 0. Llama σᵢ = √λᵢ. Además, ‖A·**v**ᵢ‖ = σᵢ.
3. Para cada σᵢ > 0 define **u**ᵢ = A·**v**ᵢ/σᵢ. Son ortonormales: **u**ᵢ·**u**ⱼ = **v**ᵢᵀ·AᵀA·**v**ⱼ/(σᵢσⱼ) = λⱼ·(**v**ᵢ·**v**ⱼ)/(σᵢσⱼ), que vale 1 si i = j y 0 si no.
4. Si hay menos **u** que m (porque m > n o porque algún σᵢ es cero), se completan hasta una base ortonormal de todo el espacio con Gram-Schmidt (capítulo 12). Entonces A·**v**ᵢ = σᵢ·**u**ᵢ para todos los i (con σᵢ = 0, A·**v**ᵢ = **0** porque su longitud es σᵢ), que en forma matricial es A·V = U·Σ, y multiplicando por Vᵀ a la derecha, A = U·Σ·Vᵀ. ∎

El paso 3 es lo que viste con el círculo: las direcciones perpendiculares **v**ᵢ llegan a direcciones perpendiculares. No pasa con cualquier pareja perpendicular, solo con los autovectores de AᵀA.

### Por qué no se calcula así

La demostración sugiere un algoritmo: forma AᵀA, calcula sus autovalores y saca raíces. Funciona con matrices bien condicionadas y es un desastre con las demás, por la misma razón que las ecuaciones normales del capítulo 13: AᵀA tiene el número de condición al cuadrado, y los valores singulares pequeños se pierden. Un ejemplo clásico es la matriz de Läuchli, de filas (1, 1), (ε, 0) y (0, ε), con ε = 10⁻⁸, cuya AᵀA tiene 1 + ε² en la diagonal y 1 fuera. Sus valores singulares exactos son √(2 + ε²) y ε. Pero ε² = 10⁻¹⁶ es menor que la mitad del épsilon de la máquina (2,2·10⁻¹⁶, capítulo 3 de *Cómo funciona un ordenador*), así que 1 + ε² se redondea a 1 y AᵀA se queda en una matriz de unos, de rango 1:

```python
eps = 1e-8
AtA = [[1 + eps * eps, 1.0], [1.0, 1 + eps * eps]]
print(AtA[0][0] == 1.0)  # => True
traza, det = AtA[0][0] + AtA[1][1], AtA[0][0] * AtA[1][1] - AtA[0][1] * AtA[1][0]
lam_pequeno = traza / 2 - math.sqrt(traza * traza / 4 - det)
print(lam_pequeno, math.sqrt(max(lam_pequeno, 0.0)))  # => 0.0 0.0
```

El valor singular pequeño, que vale 10⁻⁸ y está perfectamente determinado por los datos (A no tiene nada de malo: sus columnas forman un ángulo de 10⁻⁸ radianes, pequeño pero medible), sale exactamente 0. Los algoritmos de verdad trabajan sobre A sin formar nunca AᵀA. El que vas a programar ahora es uno de ellos.

## Calcularla: Jacobi de un lado

El **método de Jacobi de un lado** (Hestenes, 1958) parte de una idea sencilla. Si consigues una matriz ortogonal V tal que las columnas de A·V sean **ortogonales entre sí**, ya está: llamando σᵢ a la longitud de la columna i y **u**ᵢ a esa columna dividida por σᵢ, A·V = U·Σ, y A = U·Σ·Vᵀ.

Para ortogonalizar las columnas se van girando de dos en dos. Toma dos columnas **x** e **y** que no son perpendiculares. Un giro de ángulo θ en su plano las convierte en c·**x** − s·**y** y s·**x** + c·**y** (con c = cos θ, s = sin θ), y hay un ángulo que las hace perpendiculares. Con α = **x**·**x**, β = **y**·**y** y γ = **x**·**y**, imponer que el producto escalar de las nuevas sea cero da una ecuación de segundo grado en t = tan θ:

ζ = (β − α)/(2γ),   t = signo(ζ)/(|ζ| + √(1 + ζ²)),   c = 1/√(1 + t²),   s = c·t

(la raíz pequeña, |θ| ≤ 45°, la más estable). El mismo giro se aplica a las columnas de V, que empieza siendo la identidad y va acumulando los giros. Un giro estropea un poco la ortogonalidad de otras parejas, pero reduce la suma de los cuadrados de los productos escalares entre columnas distintas, y repitiendo **barridos** por todas las parejas, esa suma tiende a cero (al final, con convergencia cuadrática). Se para cuando ninguna pareja necesita girarse, con el criterio relativo |γ| ≤ tol·√(α·β).

```python
def svd_jacobi(a, tol=1e-12, max_barridos=30):
    """SVD reducida de a (m×n, m ≥ n): devuelve U y V como listas de columnas, y los σ."""
    m, n = len(a), len(a[0])
    cols = [[float(a[i][j]) for i in range(m)] for j in range(n)]
    v = [[1.0 if i == j else 0.0 for i in range(n)] for j in range(n)]
    for barrido in range(1, max_barridos + 1):
        giros = 0
        for p in range(n - 1):
            for q in range(p + 1, n):
                x, y = cols[p], cols[q]
                alfa, beta = sum(t * t for t in x), sum(t * t for t in y)
                gamma = sum(s * t for s, t in zip(x, y))
                if abs(gamma) <= tol * math.sqrt(alfa * beta):
                    continue
                zeta = (beta - alfa) / (2 * gamma)
                t = math.copysign(1.0, zeta) / (abs(zeta) + math.sqrt(1 + zeta * zeta))
                c = 1 / math.sqrt(1 + t * t)
                s = c * t
                cols[p] = [c * xi - s * yi for xi, yi in zip(x, y)]
                cols[q] = [s * xi + c * yi for xi, yi in zip(x, y)]
                vp, vq = v[p], v[q]
                v[p] = [c * xi - s * yi for xi, yi in zip(vp, vq)]
                v[q] = [s * xi + c * yi for xi, yi in zip(vp, vq)]
                giros += 1
        if giros == 0:
            break
    else:
        raise ArithmeticError("Jacobi no ha convergido")
    sigma = [norma(col) for col in cols]
    orden = sorted(range(n), key=lambda j: -sigma[j])
    u = [[x / sigma[j] if sigma[j] > 0 else 0.0 for x in cols[j]] for j in orden]
    return u, [sigma[j] for j in orden], [v[j] for j in orden], barrido
```

Pruébalo con la matriz del ejemplo y con la de Läuchli:

```python
u, s, v, barridos = svd_jacobi(A)
print([round(x, 4) for x in s], barridos)  # => [6.7082, 2.2361] 2
print([round(x, 4) for x in v[0]], [round(x, 4) for x in u[0]])  # => [0.7071, 0.7071] [0.3162, 0.9487]
u, s, v, barridos = svd_jacobi([[1, 1], [eps, 0], [0, eps]])
print(s)  # => [1.414213562373095, 1e-08]
```

Esta vez, el valor singular pequeño sale bien: 10⁻⁸, sin perder ni una cifra. Jacobi nunca forma AᵀA; los productos escalares que calcula son de columnas de A, y el giro mezcla columnas sin elevar nada al cuadrado. Con la primera matriz, dos barridos bastan (el segundo solo comprueba que ya no hay nada que girar), y **v**₁ = (0,7071; 0,7071) y **u**₁ = (0,3162; 0,9487) son los (1, 1)/√2 y (1, 3)/√10 de la primera sección. Podrían haber salido los dos con el signo cambiado: es la libertad que deja el teorema.

### Cuánto cuesta y cuánto se equivoca

Cada pareja de columnas cuesta tres productos escalares de longitud m (unas 6m operaciones), el giro de las dos columnas (6m) y el de las dos columnas de V (6n). Un barrido recorre n·(n − 1)/2 parejas, así que cuesta unas (12m + 6n)·n²/2 ≈ 6·m·n² + 3·n³ operaciones, y suelen hacer falta entre 6 y 12 barridos. Con una matriz de 64 × 64, eso son unos 2,4 millones de operaciones por barrido; en Python puro, menos de un segundo en total. Es del mismo orden, m·n², que el método de LAPACK (capítulo 24), con una constante mayor. A cambio, Jacobi es más preciso con los valores singulares pequeños, y LAPACK también tiene una versión suya (`gejsv`).

Para saber si el resultado es bueno, se mide: el error de reconstrucción ‖A − U·Σ·Vᵀ‖ relativo a ‖A‖ y la pérdida de ortogonalidad, el mayor elemento de UᵀU − I. Con una matriz aleatoria de 40 × 12:

```python
import random

rng = random.Random(2026)
M = [[rng.uniform(-1, 1) for _ in range(12)] for _ in range(40)]
u, s, v, barridos = svd_jacobi(M)
reconstruida = [[sum(s[k] * u[k][i] * v[k][j] for k in range(12)) for j in range(12)]
                for i in range(40)]
frob = lambda a: math.sqrt(sum(x * x for fila in a for x in fila))
error = frob([[M[i][j] - reconstruida[i][j] for j in range(12)] for i in range(40)]) / frob(M)
ortog = max(abs(sum(u[p][i] * u[q][i] for i in range(40)) - (p == q))
            for p in range(12) for q in range(12))
print(barridos, error < 1e-14, ortog < 1e-11)  # => 8 True True
```

Ocho barridos y un error de reconstrucción de 2·10⁻¹⁵, del orden del épsilon de la máquina: el algoritmo es **estable hacia atrás** (capítulo 8), da la SVD exacta de una matriz que se diferencia de A en el redondeo. La ortogonalidad de U es peor, de 9·10⁻¹³, y no por el redondeo: es la tolerancia de parada. Las columnas se dan por perpendiculares cuando el coseno de su ángulo baja de 10⁻¹², y eso es lo que queda. Con `tol=1e-15` baja al nivel del épsilon a cambio de un barrido más.

## Lo que se lee en la SVD

Con los valores y vectores singulares a mano, varias ideas de los capítulos anteriores se vuelven una línea.

- **Rango** (capítulo 11): el número de valores singulares distintos de cero.
- **Espacio columna y espacio nulo**: las columnas **u**₁, …, **u**ᵣ (las de σ > 0) son una base ortonormal del espacio columna; las **v**ᵣ₊₁, …, **v**ₙ, una del espacio nulo.
- **Norma 2** (capítulo 8): ‖A‖₂, el mayor estiramiento de un vector unitario, es σ₁.
- **Norma de Frobenius**: √(Σ aᵢⱼ²) = √(σ₁² + … + σₚ²), porque las matrices ortogonales no cambian la suma de cuadrados.
- **Número de condición** de una matriz cuadrada invertible: κ₂(A) = ‖A‖₂·‖A⁻¹‖₂ = σ₁/σₙ. A⁻¹ = V·Σ⁻¹·Uᵀ estira como mucho 1/σₙ.

Con números. La matriz de 3 × 3 con 1, 2, …, 9 por filas tiene la tercera fila igual a dos veces la segunda menos la primera, así que su rango es 2:

```python
B = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
u, s, v, _ = svd_jacobi(B)
print([round(x, 4) for x in s[:2]], s[2] < 1e-14)  # => [16.8481, 1.0684] True
print(round(math.sqrt(sum(x * x for fila in B for x in fila)), 6), round(norma(s), 6))  # => 16.881943 16.881943
print([round(x, 4) for x in v[2]])  # => [0.4082, -0.8165, 0.4082]
print([round(x, 12) + 0.0 for x in aplicar(B, v[2])])  # => [0.0, 0.0, 0.0]
```

El tercer valor singular no sale 0 exacto, sino algo del orden de 10⁻¹⁶: el redondeo convierte una matriz singular en una casi singular. Por eso el **rango numérico** se define con una tolerancia: se cuentan los σᵢ mayores que tol = máx(m, n)·ε·σ₁ (es lo que hace `numpy.linalg.matrix_rank`). Las dos normas coinciden, y **v**₃ ∝ (1, −2, 1) es la combinación de columnas que se anula: la columna 1 más la 3 es el doble de la 2.

El puente de referencia (capítulos 5 a 8) tiene la matriz de conductancias G, simétrica, que se resuelve sin problemas. Su número de condición en norma 2:

```python
G = [[1 / 100 + 1 / 1000 + 1 / 2200, -1 / 1000, -1 / 2200],
     [-1 / 1000, 1 / 1000 + 1 / 2200 + 1 / 4700, -1 / 4700],
     [-1 / 2200, -1 / 4700, 1 / 2200 + 1 / 1000 + 1 / 4700]]
u, s, v, _ = svd_jacobi(G)
print([round(x * 1000, 4) for x in s], round(s[0] / s[-1], 2))  # => [11.5744, 1.8678, 1.3469] 8.59
```

Los valores singulares, en mS, van de 11,57 a 1,35: κ₂ = 8,59, y al resolver se pierde como mucho un dígito. Como G es simétrica y definida positiva, sus valores singulares son sus autovalores; para una matriz que no lo sea, no: los autovalores de la A de la primera sección son 3 y 5, y sus valores singulares, 6,71 y 2,24.

## La mejor aproximación de rango bajo

La suma A = Σ σᵢ·**u**ᵢ·**v**ᵢᵀ sugiere una idea: si los últimos σᵢ son pequeños, quedarse con los k primeros términos,

Aₖ = σ₁·**u**₁·**v**₁ᵀ + … + σₖ·**u**ₖ·**v**ₖᵀ

da una matriz de rango k parecida a A. El teorema que justifica esta idea es de 1936.

**Teorema (Eckart-Young-Mirsky).** Entre todas las matrices B de rango k o menos, la que hace mínima la distancia ‖A − B‖ es Aₖ, tanto en norma 2 como en norma de Frobenius, y las distancias mínimas son

‖A − Aₖ‖₂ = σₖ₊₁      ‖A − Aₖ‖_F = √(σₖ₊₁² + … + σₚ²)

Las fórmulas de los errores son fáciles de ver: A − Aₖ es la suma de los términos que faltan, que es una SVD en sí misma, así que su mayor valor singular es σₖ₊₁ y su norma de Frobenius sale de sumar los cuadrados. Lo difícil es que **ninguna** otra matriz de rango k lo haga mejor. La demostración en norma 2 es corta pero usa un argumento de dimensiones que no vas a necesitar: cualquier B de rango k tiene un espacio nulo de dimensión n − k, que por fuerza corta al subespacio generado por **v**₁, …, **v**ₖ₊₁ (de dimensión k + 1); un vector unitario **x** de la intersección cumple ‖(A − B)·**x**‖ = ‖A·**x**‖ ≥ σₖ₊₁. La de Frobenius es más larga y la omito.

Con la imagen de referencia del libro, que es la que vas a comprimir en el proyecto del capítulo 22: 64 × 64 píxeles en escala de grises, de 0 (negro) a 255 (blanco), con un degradado, unas franjas horizontales, un disco claro, una raya diagonal oscura y algo de textura. Se genera siempre con esta función:

```python
def imagen_referencia():
    """64×64 píxeles de 0 (negro) a 255 (blanco): degradado, franjas, disco, raya y textura."""
    rng = random.Random(2026)
    imagen = []
    for i in range(64):
        fila = []
        for j in range(64):
            gris = 40 + 160 * (i + j) // 126                   # degradado en diagonal
            if 8 <= i < 28 and 34 <= j < 58:
                gris = 30 if (i // 4) % 2 == 0 else 70         # franjas horizontales
            if (i - 42) ** 2 + (j - 20) ** 2 <= 13 ** 2:
                gris = 235                                     # disco claro
            if abs(i - j - 6) <= 1 and 36 <= j < 58:
                gris = 10                                      # raya diagonal
            gris += rng.randint(-6, 6)                         # textura
            fila.append(min(255, max(0, gris)))
        imagen.append(fila)
    return imagen


img = imagen_referencia()
print(sum(map(sum, img)))  # => 505911
u, s, v, barridos = svd_jacobi(img)
print([round(x, 1) for x in s[:6]], round(s[-1], 2), barridos)  # => [8542.7, 1217.3, 899.1, 665.9, 489.2, 450.3] 1.24 13
```

El primer valor singular es siete veces mayor que el segundo, y a partir de ahí bajan despacio hasta poco más de 1. Ahora, los errores de Eckart-Young, comprobados de dos formas: con la fórmula y construyendo Aₖ y midiendo la diferencia.

```python
def rango_k(u, s, v, k):
    m, n = len(u[0]), len(v[0])
    return [[sum(s[t] * u[t][i] * v[t][j] for t in range(k)) for j in range(n)]
            for i in range(m)]


total = norma(s)
for k in (1, 5, 20):
    resto = [[img[i][j] - x for j, x in enumerate(fila)] for i, fila in enumerate(rango_k(u, s, v, k))]
    print(k, round(norma(s[k:]) / total, 4), round(frob(resto) / frob(img), 4))
```

```text
1 0.2359 0.2359
5 0.1311 0.1311
20 0.0423 0.0423
```

Las dos columnas coinciden. Con un solo término, la imagen ya queda con un error relativo del 24 %; con 20 términos, del 4 %. La figura muestra cómo bajan los valores singulares, en escala logarítmica: los primeros recogen la estructura grande (el degradado, las franjas, el disco), y los del final, la textura aleatoria, que no tiene ninguna estructura que comprimir.

![Gráfica de los 64 valores singulares de la imagen de referencia, con k de 1 a 64 en horizontal y sigma k en escala logarítmica en vertical, de 1 a 10 000. Empiezan en unos 8500, caen a unos 1200 en k igual a 2 y luego bajan despacio, por encima de 100 hasta pasado k igual a 20, hasta cerca de 1 en el 64. Dos líneas verticales discontinuas marcan k igual a 5 y k igual a 20, con el error relativo de cada aproximación: 13 por ciento y 4 por ciento.](figures/20-image-singular-values.svg "Los valores singulares de la imagen de referencia: unos pocos grandes y una cola larga")

En el proyecto del capítulo 22 verás las imágenes reconstruidas con distintos k, cuánto ocupa guardar Aₖ y por qué las franjas, alineadas con las filas, salen con muy pocos términos, mientras que la raya diagonal necesita muchos.

La misma idea está detrás de los sistemas de recomendación (la tabla de usuarios por productos, aproximada por una de rango bajo) y del ajuste fino de redes neuronales con correcciones de rango pequeño, como LoRA.

## La pseudoinversa

En el capítulo 13, los mínimos cuadrados min ‖A·**x** − **b**‖ se resolvían con las ecuaciones normales o con la QR, siempre que las columnas de A fueran independientes. Si no lo son, hay infinitas soluciones con el mismo residuo mínimo. La SVD resuelve los dos casos de una vez.

Escribe A = U·Σ·Vᵀ y cambia de variables: **y** = Vᵀ·**x** y **c** = Uᵀ·**b**. Como U es ortogonal, no cambia longitudes, y

‖A·**x** − **b**‖ = ‖U·Σ·**y** − **b**‖ = ‖Σ·**y** − **c**‖

El problema se ha vuelto diagonal: cada ecuación es σᵢ·yᵢ = cᵢ, independiente de las demás. Si σᵢ > 0, yᵢ = cᵢ/σᵢ. Si σᵢ = 0, la ecuación es 0 = cᵢ y yᵢ no influye en el residuo: cualquier valor vale, y el más pequeño es yᵢ = 0. Esa elección da la solución de **norma mínima** entre todas las de residuo mínimo, y se escribe con la **pseudoinversa** de Moore-Penrose:

A⁺ = V·Σ⁺·Uᵀ,   donde Σ⁺ invierte los σᵢ no nulos y deja los ceros,    **x** = A⁺·**b**

Si A es cuadrada e invertible, A⁺ = A⁻¹. Si tiene columnas independientes, A⁺ = (AᵀA)⁻¹Aᵀ, la de las ecuaciones normales.

Un caso de columnas dependientes: ajustas una salida como combinación de dos termómetros que, sin que lo sepas, leen lo mismo. Las columnas de A son iguales, y solo se puede determinar la suma de los dos coeficientes.

```python
def pseudoinversa_resolver(a, b, rtol=1e-10):
    u, s, v, _ = svd_jacobi(a)
    x = [0.0] * len(a[0])
    for uk, sk, vk in zip(u, s, v):
        if sk > rtol * s[0]:
            ck = sum(ui * bi for ui, bi in zip(uk, b))
            x = [xi + ck / sk * vi for xi, vi in zip(x, vk)]
    return x


A2 = [[1, 1], [2, 2], [3, 3]]
b2 = [2.0, 4.0, 6.1]
print([round(x, 6) for x in pseudoinversa_resolver(A2, b2)])  # => [1.010714, 1.010714]
```

La recta que mejor ajusta tiene pendiente 28,3/14 = 2,021429, y la pseudoinversa la reparte a partes iguales, 1,010714 para cada termómetro: de todas las parejas que suman 2,021429, es la de norma más pequeña.

El caso que de verdad importa es el **casi** dependiente. Si los termómetros no son iguales sino que se diferencian en el ruido, las columnas son independientes por muy poco, el σ pequeño es diminuto y la solución exacta de mínimos cuadrados reparte coeficientes enormes y de signo opuesto que se cancelan: ajustan el ruido. Cortar los σ pequeños (la **SVD truncada**) da una solución estable, a cambio de un residuo algo mayor. Es una forma de **regularización**, pariente de la de Tikhonov (*ridge* en estadística):

```python
A3 = [[1, 1.001], [2, 1.999], [3, 3.002], [4, 3.999]]
b3 = [2.0, 4.0, 6.1, 7.9]
exacta = pseudoinversa_resolver(A3, b3, rtol=1e-12)
truncada = pseudoinversa_resolver(A3, b3, rtol=1e-2)
print([round(x, 2) for x in exacta], [round(x, 4) for x in truncada])  # => [-41.55, 43.54] [0.9983, 0.9983]
```

La solución exacta dice que el sistema multiplica un termómetro por −41,55 y el otro por 43,54, algo que ningún ingeniero se creería; la truncada, que los dos pesan lo mismo, 0,9983. Cuál es «correcta» depende de lo que sepas del problema; la SVD pone la decisión a la vista con un número, σ₂/σ₁.

## Con el ordenador: cuántas fuentes hay de verdad

Seis pinzas de corriente miden en un cuadro eléctrico. Detrás hay dos cargas, una senoidal a 50 Hz y una fuente conmutada que tira de una onda cuadrada de 150 Hz, y cada pinza ve una mezcla distinta de las dos más su ruido. Sin conocer el esquema, ¿cuántas fuentes hay? Es el rango numérico de la tabla de 200 muestras por 6 pinzas:

```python
rng = random.Random(2026)
mezcla = [[1.0, 0.2], [0.8, 0.5], [0.3, 1.0], [0.5, 0.5], [0.9, -0.3], [0.1, 0.7]]
medidas = []
for k in range(200):
    t = k / 10_000                                       # 10 kHz de muestreo
    fuentes = (math.sin(2 * math.pi * 50 * t), 1.0 if (150 * t) % 1 < 0.5 else -1.0)
    medidas.append([f1 * fuentes[0] + f2 * fuentes[1] + rng.gauss(0, 0.02) for f1, f2 in mezcla])
u, s, v, _ = svd_jacobi(medidas)
print([round(x, 1) for x in s])  # => [22.5, 14.1, 0.3, 0.3, 0.3, 0.3]
print(round(norma(s[2:]) / norma(s), 4))  # => 0.0214
```

Dos valores singulares grandes y cuatro al nivel del ruido (0,02 por √200 ≈ 0,28). Hay dos fuentes, y el plano que generan las dos primeras columnas de V es el de las «firmas» de las cargas: cualquier medida nueva que no caiga en ese plano indica una tercera fuente o una avería. Fuera de ese plano solo queda un 2,1 % de la norma de la tabla, y es ruido. El capítulo siguiente convierte esta idea en el análisis de componentes principales.

!!! nota "Cómo se haría con numpy"
    `numpy.linalg.svd(A, full_matrices=False)` devuelve la SVD reducida (U, los σ y Vᵀ, ya traspuesta), calculada con la rutina `gesdd` de LAPACK; `numpy.linalg.pinv`, `numpy.linalg.matrix_rank` y `numpy.linalg.cond` se apoyan en ella. El capítulo 24 explica qué hay debajo.

## Resumen

- Toda matriz real de m × n se factoriza como **A = U·Σ·Vᵀ**, con U y V ortogonales y Σ diagonal con los **valores singulares** σ₁ ≥ σ₂ ≥ … ≥ 0. Geométricamente: girar, estirar cada eje por su σᵢ y girar. La circunferencia unidad va a una elipse de semiejes σᵢ·**u**ᵢ.
- A·**v**ᵢ = σᵢ·**u**ᵢ: los vectores singulares derechos son los autovectores de AᵀA, y los σᵢ, las raíces de sus autovalores. Esa es la demostración, pero no el algoritmo: formar AᵀA eleva al cuadrado el número de condición y borra los σ pequeños.
- **Jacobi de un lado** ortogonaliza las columnas de A con giros de dos en dos, acumulados en V. Cuesta unas 6·m·n² + 3·n³ operaciones por barrido, con 6 a 12 barridos, y es estable hacia atrás.
- La SVD da el **rango** (los σ no nulos, con una tolerancia), bases ortonormales del espacio columna y del nulo, ‖A‖₂ = σ₁, ‖A‖_F = √(Σσᵢ²) y κ₂ = σ₁/σₙ.
- **Eckart-Young**: Aₖ, la suma de los k primeros σᵢ·**u**ᵢ·**v**ᵢᵀ, es la mejor aproximación de rango k, con error σₖ₊₁ en norma 2 y √(σₖ₊₁² + … + σₚ²) en Frobenius.
- La **pseudoinversa** A⁺ = V·Σ⁺·Uᵀ da la solución de mínimos cuadrados de norma mínima, también con columnas dependientes. Cortar los σ pequeños (SVD truncada) regulariza los problemas casi singulares.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una matriz simétrica tiene autovalores 4 y −2. ¿Cuáles son sus valores singulares? ¿Y los de una matriz ortogonal? ¿Puede una matriz tener todos sus autovalores nulos y algún valor singular grande?</summary>

Si A es simétrica, A = Q·Λ·Qᵀ con Q ortogonal (capítulo 17). Para convertirla en una SVD hace falta que los números de la diagonal sean no negativos: basta pasar el signo de los autovalores negativos a la columna correspondiente de una de las dos matrices ortogonales (cambiar de signo una columna de una matriz ortogonal la deja ortogonal). Los valores singulares de una simétrica son los **valores absolutos** de sus autovalores: 4 y 2. También sale de AᵀA = A² = Q·Λ²·Qᵀ, de autovalores 16 y 4.

Una matriz ortogonal cumple QᵀQ = I, de autovalores todos 1: sus valores singulares son todos 1. Tiene sentido: no estira nada, convierte la circunferencia unidad en sí misma.

Sí puede: N = [[0, 100], [0, 0]] tiene sus dos autovalores nulos (λ² = 0), pero manda (0, 1) a (100, 0). NᵀN = [[0, 0], [0, 10000]] da σ₁ = 100 y σ₂ = 0. Los autovalores dicen qué pasa al aplicar la matriz muchas veces (N² = 0); los valores singulares, cuánto estira una vez. Por eso el número de condición se define con los σ.
</details>

<details class="ej" markdown="1">
<summary>2. Usa la SVD para resolver por mínimos cuadrados el ajuste de una recta v = a + b·T a las medidas (0, 1,02), (10, 1,41), (20, 1,79), (30, 2,22) y (40, 2,58), y comprueba que da lo mismo que las ecuaciones normales. Calcula κ₂ de la matriz del ajuste y di cuánto cambia si centras las temperaturas.</summary>

La matriz tiene una columna de unos y otra con las temperaturas; como son independientes, la pseudoinversa da la solución de las ecuaciones normales (la pendiente coincide con la fórmula del capítulo 13):

```python
T = [0, 10, 20, 30, 40]
vm = [1.02, 1.41, 1.79, 2.22, 2.58]
X = [[1, t] for t in T]
a, b = pseudoinversa_resolver(X, vm)
print(round(a, 3), round(b, 4))  # => 1.018 0.0393
_, s, _, _ = svd_jacobi(X)
_, s_c, _, _ = svd_jacobi([[1, t - 20] for t in T])
print(round(s[0] / s[1], 1), round(s_c[0] / s_c[1], 2))  # => 42.5 14.14
```

La recta es v = 1,018 + 0,0393·T. El número de condición de la matriz con las temperaturas tal cual es de 42,5: la columna de unos y la de temperaturas apuntan en direcciones parecidas (todas las T son positivas). Al centrar las temperaturas en su media, las dos columnas quedan ortogonales (la suma de las T centradas es cero), los valores singulares son simplemente las longitudes de las columnas, √5 y √1000, y κ₂ = √200 ≈ 14,1. Centrar los datos es lo primero que hace el análisis de componentes principales del capítulo siguiente, y por la misma razón.
</details>

<details class="ej" markdown="1">
<summary>3. Una capa densa de una red neuronal tiene una matriz de pesos W de 512 × 512. Quieres sustituirla por dos capas más pequeñas, con una matriz de 512 × k seguida de una de k × 512. ¿Qué k hace que ocupen la mitad? ¿Cómo elegirías las dos matrices, y cómo sabrías cuánto se estropea la salida?</summary>

W tiene 512² = 262.144 pesos; las dos matrices, 2·512·k. Para la mitad, 1024·k = 131.072, k = 128. Y la capa hace también la mitad de operaciones.

La mejor elección, por Eckart-Young, es la SVD truncada: W ≈ Wₖ = Uₖ·Σₖ·Vₖᵀ, con los factores (Uₖ·Σₖ) de 512 × k y Vₖᵀ de k × 512: ninguna otra pareja de esos tamaños aproxima mejor W.

El error sale de los valores singulares que se tiran: para cualquier entrada, ‖(W − Wₖ)·**x**‖ ≤ σₖ₊₁·‖**x**‖, y el error relativo medio con entradas en direcciones al azar es √(Σᵢ>ₖ σᵢ²)/√(Σ σᵢ²). Si los σ de W caen deprisa, k = 128 pierde poco; si son todos parecidos (una matriz aleatoria sin entrenar), no hay nada que ganar. En la práctica se mide además con datos reales, que no ocupan todas las direcciones por igual, y se reentrena un poco tras la poda.
</details>
