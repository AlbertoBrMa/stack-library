# Las matrices como transformaciones

Hasta aquí, una matriz ha sido una tabla de coeficientes: los de las ecuaciones del puente, los pesos de una capa de una red neuronal. Este capítulo le da la vuelta al punto de vista, y es el cambio más útil de todo el libro: **una matriz es una función**. Toma un vector y devuelve otro, y lo hace de una forma muy particular, respetando sumas y múltiplos. Girar un dibujo, estirarlo, inclinarlo, reflejarlo en un espejo o aplastarlo contra una recta son funciones de ese tipo, y cada una tiene su matriz. Encadenar dos de ellas es multiplicar sus matrices, lo que explica a la vez cómo se define el producto de matrices y por qué AB y BA no son lo mismo.

Al terminar sabrás leer una matriz de 2 por 2 mirando sus columnas y dibujar lo que hace sin calcular nada, construir la matriz de cualquier transformación del plano, componer transformaciones, trasladar con el truco de las coordenadas homogéneas (el que usan SVG, el canvas del navegador y las tarjetas gráficas) y reconocer en las transformadas de Clarke y Park del control de motores dos matrices de este capítulo.

## Lo que hace una función lineal con la base

En el capítulo 1 viste que una función f es **lineal** si f(**u** + **w**) = f(**u**) + f(**w**) y f(c·**u**) = c·f(**u**), y que multiplicar por una matriz siempre lo es. La pregunta de ahora es la contraria: si alguien te da una función lineal del plano en el plano, sin decirte cómo está hecha por dentro, ¿cuánto tienes que saber de ella para poder calcularla en cualquier punto?

Muy poco: lo que hace con dos vectores. Llama **e**₁ = (1, 0) y **e**₂ = (0, 1) a los vectores unitarios de los ejes, la **base canónica** del plano. Cualquier vector (x, y) es una combinación de ellos, (x, y) = x·**e**₁ + y·**e**₂, y por la linealidad

T(x, y) = T(x·**e**₁ + y·**e**₂) = x·T(**e**₁) + y·T(**e**₂)

Así que basta con saber dónde van a parar **e**₁ y **e**₂. Si T(**e**₁) = (2, 1) y T(**e**₂) = (−1, 1), entonces T(3, 2) = 3·(2, 1) + 2·(−1, 1) = (4, 5), sin necesidad de saber nada más de T. Y esa cuenta es una combinación de columnas: si pones T(**e**₁) y T(**e**₂) como columnas de una matriz,

```text
     ⎡ 2  −1 ⎤
 A = ⎣ 1   1 ⎦
```

entonces T(**v**) = A·**v** para cualquier **v**. Es la matriz del sistema del capítulo 1, ahora leída como función.

**Teorema.** Toda función lineal T de Rⁿ en Rᵐ es la multiplicación por una matriz A de m filas y n columnas, y la columna j de A es T(**e**ⱼ), la imagen del j-ésimo vector de la base canónica.

**Demostración.** Cualquier **x** de Rⁿ se escribe x₁·**e**₁ + … + xₙ·**e**ₙ. Por la linealidad, T(**x**) = x₁·T(**e**₁) + … + xₙ·T(**e**ₙ), que es la combinación de las columnas de A con los pesos x₁, …, xₙ: exactamente A·**x** leída por columnas (capítulo 1). Y la matriz es única, porque si A·**x** = B·**x** para todo **x**, con **x** = **e**ⱼ sale que las columnas j de A y de B coinciden. ∎

Es la frase que conviene recordar: **las columnas de una matriz son las imágenes de la base**. Con ella, para dibujar lo que hace una matriz de 2 por 2 basta con dibujar sus dos columnas: el cuadrado unidad, de lados **e**₁ y **e**₂, se convierte en el paralelogramo de lados A·**e**₁ y A·**e**₂, y toda la rejilla de cuadrados se convierte en una rejilla de paralelogramos iguales, porque las rectas siguen siendo rectas y las paralelas siguen siendo paralelas.

![Gráfica del plano de −3 a 3 en los dos ejes. En gris claro, la rejilla de cuadrados normal; encima, en azul, la rejilla transformada por la matriz A de columnas (2, 1) y (−1, 1): paralelogramos inclinados, todos iguales. El cuadrado unidad, de lados e₁ y e₂, se ha convertido en el paralelogramo sombreado de lados A·e₁ = (2, 1) y A·e₂ = (−1, 1), dibujados como flechas. A la derecha, la matriz A con su primera columna resaltada en azul y la segunda en amarillo.](figures/03-basis-images.svg "Las columnas de A son las imágenes de e₁ y e₂: el cuadrado unidad pasa a ser el paralelogramo de las columnas")

En el código, la matriz es la lista de sus filas, y sus columnas se sacan con un bucle:

```python
import math
from fractions import Fraction


def mat_vec(A, x):
    return [sum(a * xj for a, xj in zip(fila, x, strict=True)) for fila in A]


def columna(A, j):
    return [fila[j] for fila in A]


A = [[2, -1], [1, 1]]
print(mat_vec(A, [1, 0]), mat_vec(A, [0, 1]), columna(A, 0), columna(A, 1))  # => [2, 1] [-1, 1] [2, 1] [-1, 1]
print(mat_vec(A, [3, 2]))  # => [4, 5]
```

Las dimensiones se leen así: A tiene m filas y n columnas (se dice que es de **m × n**), acepta vectores de n componentes, uno por columna, y devuelve vectores de m componentes, uno por fila. Una matriz de 2 × 3 lleva el espacio al plano (verás una en la transformada de Clarke), y una de 3 × 2 mete el plano dentro del espacio.

## Un catálogo de transformaciones del plano

Con la regla de las columnas, construir la matriz de una transformación geométrica es preguntarse dónde acaban **e**₁ y **e**₂.

**Giro** de un ángulo θ en sentido antihorario. **e**₁ = (1, 0) gira hasta (cos θ, sen θ), y **e**₂ = (0, 1), que está 90° más allá, hasta (−sen θ, cos θ). Esas son las columnas:

```text
        ⎡ cos θ  −sen θ ⎤
 R(θ) = ⎣ sen θ   cos θ ⎦
```

Es la matriz que usaste en el capítulo 1 para girar la nave, y la de la transformada de Park, más abajo.

**Escalado** por sₓ en horizontal y s_y en vertical: **e**₁ va a (sₓ, 0) y **e**₂ a (0, s_y). Es una matriz **diagonal**, con sₓ y s_y en la diagonal y ceros fuera. Si sₓ = s_y, el escalado es uniforme y no deforma los ángulos.

**Cizalla** horizontal de factor k: **e**₁ se queda donde está y **e**₂ se inclina hasta (k, 1). Las rectas horizontales se deslizan más cuanto más arriba están, como una baraja empujada por arriba. Es lo que hace la letra cursiva con la redonda.

**Reflexión** en el eje x: **e**₁ se queda y **e**₂ pasa a (0, −1). En la recta y = x, los dos vectores se intercambian: **e**₁ va a (0, 1) y **e**₂ a (1, 0). Una reflexión **invierte la orientación**: una letra F reflejada ya no se puede girar hasta coincidir con la original.

**Proyección** sobre una recta de dirección **u**: es la del capítulo 2, proy_**u**(**v**) = (**u**·**v**/**u**·**u**)·**u**. Sobre el eje x, **e**₁ se queda y **e**₂ se proyecta en (0, 0). Sobre la recta de **u** = (2, 1), las imágenes de la base son (4/5, 2/5) y (2/5, 1/5), que también se pueden escribir como (1/**u**·**u**) por la tabla de productos uᵢ·uⱼ. Una proyección aplasta todo el plano contra una recta: dos puntos distintos pueden acabar en el mismo, y no hay forma de deshacerla.

![Seis viñetas en una rejilla de tres columnas y dos filas, cada una con el plano de −2 a 2. En cada una, los ejes, la letra F original en contorno gris fino y, en azul, la rejilla de cuadrados ya transformada y la letra F transformada. Arriba: giro de 30°, con la F girada; escalado de 1,5 en horizontal y 0,5 en vertical, con la F ancha y aplastada; cizalla horizontal de factor 1, con la F inclinada como en cursiva. Abajo: reflexión en el eje x, con la F boca abajo y en espejo; reflexión en la recta y = x, con la F tumbada y en espejo; proyección sobre la recta de dirección (2, 1), con la F aplastada en un segmento de esa recta y todas las líneas de la rejilla convertidas en la misma recta.](figures/03-transform-gallery.svg "Seis transformaciones lineales del plano aplicadas a la rejilla y a una letra F")

```python
def giro(grados):
    c, s = math.cos(math.radians(grados)), math.sin(math.radians(grados))
    return [[c, -s], [s, c]]


def escalado(sx, sy):
    return [[sx, 0], [0, sy]]


def cizalla(k):
    return [[1, k], [0, 1]]


def proyeccion_recta(u):
    uu = u[0] * u[0] + u[1] * u[1]
    return [[Fraction(u[i] * u[j], uu) for j in range(2)] for i in range(2)]


reflexion_x = [[1, 0], [0, -1]]
reflexion_diagonal = [[0, 1], [1, 0]]
P = proyeccion_recta([2, 1])
print(P)  # => [[Fraction(4, 5), Fraction(2, 5)], [Fraction(2, 5), Fraction(1, 5)]]
print(mat_vec(P, [3, -1]), mat_vec(P, [2, -3]))  # => [Fraction(2, 1), Fraction(1, 1)] [Fraction(2, 5), Fraction(1, 5)]
print([round(x, 4) for x in mat_vec(giro(30), [2, 0])])  # => [1.7321, 1.0]
```

La proyección lleva (3, −1) a (2, 1), sobre la recta, y un vector perpendicular a (2, 1), como (1, −2), lo lleva a (0, 0). Cualquier punto de la recta de (2, 1) se queda donde está.

Fíjate en lo que cada transformación hace con el área del cuadrado unidad: el giro y la cizalla la conservan (la cizalla deforma el cuadrado en un paralelogramo de la misma base y la misma altura), el escalado la multiplica por sₓ·s_y, la reflexión la conserva pero le da la vuelta, y la proyección la deja en cero. Ese factor, con un signo que dice si la orientación se invierte, es el **determinante** (capítulo 7), y que una matriz tenga inversa depende de que no valga cero.

## Componer es multiplicar

Ahora encadena dos transformaciones: primero B y luego A. La transformación compuesta lleva **v** a A·(B·**v**), y como la composición de dos funciones lineales es lineal (compruébalo con la definición), tiene su propia matriz. Por la regla de las columnas, su columna j es la imagen de **e**ⱼ: A·(B·**e**ⱼ) = A·(columna j de B). Esa matriz es el **producto** AB:

**la columna j de AB es A por la columna j de B.**

Elemento a elemento, el de la fila i y la columna j es la fila i de A por la columna j de B, término a término y sumado:

(AB)ᵢⱼ = aᵢ₁·b₁ⱼ + aᵢ₂·b₂ⱼ + … + aᵢₙ·bₙⱼ

Para que la cuenta tenga sentido, las filas de A tienen que ser tan largas como las columnas de B: A de m × n por B de n × p da una matriz de m × p. Es la misma condición que para componer funciones: lo que sale de B (vectores de n componentes) tiene que poder entrar en A. El capítulo 4 está dedicado entero a esta multiplicación; aquí basta con una versión directa:

```python
def mat_mul(A, B):
    """AB: el elemento (i, j) es la fila i de A por la columna j de B."""
    return [[sum(A[i][k] * B[k][j] for k in range(len(B))) for j in range(len(B[0]))]
            for i in range(len(A))]


def redondea(M, cifras=12):
    return [[round(x, cifras) + 0.0 for x in fila] for fila in M]


print(redondea(mat_mul(giro(30), giro(45))) == redondea(giro(75)))  # => True
print(redondea(mat_mul(giro(40), giro(-40))))  # => [[1.0, 0.0], [0.0, 1.0]]
print(mat_mul(P, P) == P)  # => True
```

Tres comprobaciones con significado geométrico. Girar 45° y luego 30° es girar 75°: multiplicando las matrices aparecen cos 30°·cos 45° − sen 30°·sen 45°, que es cos 75° por la fórmula del coseno de la suma; las fórmulas trigonométricas de la suma de ángulos son, en el fondo, el producto de dos matrices de giro. Girar 40° y deshacerlo da la **identidad** I, la matriz que deja todo como está (unos en la diagonal, ceros fuera). Y proyectar dos veces es lo mismo que proyectar una: P·P = P, porque lo que ya está en la recta no se mueve. Una matriz con P² = P se llama **idempotente**, y es la marca de las proyecciones del capítulo 12.

(La función `redondea` está porque cos 75° calculado directamente y como producto pueden diferir en el último bit; el `+ 0.0` convierte el −0,0 en 0,0.)

## El orden importa

Con números, a·b = b·a. Con matrices, no: AB y BA son, en general, distintas. Geométricamente es evidente en cuanto lo pruebas. Toma la letra F, gírala 90° y aplícale después una cizalla horizontal; luego haz lo mismo en el otro orden:

![Dos viñetas, una al lado de la otra, con el plano de −2,5 a 2,5. En las dos, la letra F original en gris fino. A la izquierda, «primero el giro, después la cizalla»: la F tumbada 90° y luego inclinada, en azul. A la derecha, «primero la cizalla, después el giro»: la F inclinada en cursiva y luego tumbada, en amarillo. Las dos F finales tienen formas distintas: la de la izquierda tiene el palo tumbado sobre el eje x, hacia la izquierda, y los brazos hacia arriba inclinados 45°; la de la derecha tiene el palo en diagonal, del origen hacia arriba a la izquierda, y los brazos horizontales.](figures/03-composition-order.svg "Girar y después inclinar no es lo mismo que inclinar y después girar: CR ≠ RC")

```python
R, C = giro(90), cizalla(1)
print(redondea(mat_mul(C, R)), redondea(mat_mul(R, C)))  # => [[1.0, -1.0], [1.0, 0.0]] [[0.0, -1.0], [1.0, 1.0]]
```

CR (primero R, que es la que está más cerca del vector) y RC dan matrices distintas. Cuidado con el orden de lectura: en A·B·**v**, la que actúa primero es la de la derecha, B, igual que en f(g(x)) se aplica primero g. Es una fuente inagotable de errores en código de gráficos, donde una biblioteca acumula las transformaciones multiplicando por la derecha y otra por la izquierda. Algunas parejas sí conmutan: dos giros entre sí (girar 30° y 45° da 75° en cualquier orden), un escalado uniforme con cualquier cosa, cualquier matriz con la identidad. Pero son la excepción.

Lo que sí se cumple siempre es la **propiedad asociativa**: (AB)C = A(BC). La demostración más corta no tiene ni un índice: las dos son la matriz de la función que aplica primero C, luego B y luego A, y una función es la misma la agrupes como la agrupes. Gracias a eso se puede escribir ABC sin paréntesis, y se puede elegir el orden de las multiplicaciones para que cueste menos: con A de 1000 × 1000, B de 1000 × 1000 y **v** un vector, A·(B·**v**) son dos productos de matriz por vector (dos millones de multiplicaciones) y (AB)·**v** obliga a calcular primero AB (mil millones). El capítulo 4 cuenta esas operaciones con calma.

Y la **inversa** de una transformación, la que la deshace, tiene también su matriz cuando existe: la del giro de θ es el giro de −θ, la del escalado divide por sₓ y s_y, la de la cizalla de factor k es la cizalla de factor −k, cada reflexión es su propia inversa, y la proyección no tiene, porque aplasta puntos distintos en el mismo. Para el giro hay un atajo que será importante en el capítulo 12: su inversa es su **transpuesta** (la matriz con las filas convertidas en columnas), R(θ)ᵀ = R(−θ), porque cambiar el signo de θ solo cambia el signo de los senos, que están fuera de la diagonal.

```python
def transpuesta(A):
    return [list(col) for col in zip(*A)]


print(redondea(transpuesta(giro(25))) == redondea(giro(-25)))  # => True
print(mat_mul(cizalla(3), cizalla(-3)))  # => [[1, 0], [0, 1]]
```

## Trasladar: coordenadas homogéneas

Hay una transformación que todo programa de gráficos necesita y que no está en el catálogo: la **traslación**, mover todos los puntos un mismo vector **t** = (tx, ty). No es lineal, porque lleva el origen a **t** y una función lineal siempre deja el **0** en su sitio (capítulo 1). Es **afín**, lineal más una constante, como la capa W·**x** + **b** de la red neuronal.

El truco para tratarla como lineal es añadir una dimensión. El punto (x, y) se escribe como (x, y, 1), sus **coordenadas homogéneas**, y la traslación pasa a ser la multiplicación por una matriz de 3 × 3:

```text
 ⎡ 1  0  tx ⎤ ⎡ x ⎤   ⎡ x + tx ⎤
 ⎢ 0  1  ty ⎥ ⎢ y ⎥ = ⎢ y + ty ⎥
 ⎣ 0  0  1  ⎦ ⎣ 1 ⎦   ⎣   1    ⎦
```

La tercera columna, la que multiplica al 1, es la que suma la constante. Cualquier transformación lineal de matriz M se escribe igual, con M en la esquina de arriba a la izquierda, ceros en la tercera columna y la última fila (0, 0, 1). Así, giros, escalados y traslaciones se componen con un solo producto de matrices, en el orden que haga falta. Por ejemplo, girar alrededor de un punto **p** que no es el origen es: trasladar **p** al origen, girar y devolverlo a su sitio, T(**p**)·R(θ)·T(−**p**).

```python
def homogenea(M, t=(0, 0)):
    return [[M[0][0], M[0][1], t[0]], [M[1][0], M[1][1], t[1]], [0, 0, 1]]


def traslacion(tx, ty):
    return homogenea([[1, 0], [0, 1]], (tx, ty))


centro = (2, 1)
giro_en_centro = mat_mul(traslacion(*centro),
                         mat_mul(homogenea(giro(90)), traslacion(-centro[0], -centro[1])))
print([round(x, 9) + 0.0 for x in mat_vec(giro_en_centro, [2, 1, 1])])  # => [2.0, 1.0, 1.0]
print([round(x, 9) + 0.0 for x in mat_vec(giro_en_centro, [3, 1, 1])])  # => [2.0, 2.0, 1.0]
```

El centro no se mueve, y el punto (3, 1), que está una unidad a su derecha, pasa a estar una unidad por encima: un giro de 90° alrededor de (2, 1). Todo en una sola matriz que se puede aplicar a miles de puntos.

Este es exactamente el mecanismo de los gráficos por ordenador. En SVG, `transform="matrix(a b c d e f)"` es la matriz homogénea de columnas (a, b), (c, d) y (e, f), y cada `translate`, `rotate` y `scale` que encadenas en un atributo `transform` se multiplica por la derecha; el `setTransform(a, b, c, d, e, f)` del canvas del navegador usa los mismos seis números. En 3D, los puntos tienen cuatro coordenadas homogéneas y las transformaciones son matrices de 4 × 4, y la cuarta coordenada permite además hacer la perspectiva, dividiendo al final por ella. Las figuras de este libro, por cierto, son SVG generados con Python que aplican estas mismas matrices a la rejilla.

## Un ejemplo real: Clarke y Park

El control vectorial de un motor trifásico (capítulo 23 de *Máquinas eléctricas y accionamientos*) mide tres corrientes de fase, i_a, i_b e i_c, y las convierte en dos números que, con el motor girando a velocidad constante, se quedan quietos. Lo hace con dos transformaciones que, escritas como matrices, son de este capítulo.

La **transformada de Clarke**, en el convenio de amplitud invariante de *Máquinas eléctricas y accionamientos*, lleva las tres fases a dos ejes fijos, α y β:

i_α = (2/3)·(i_a − i_b/2 − i_c/2)
i_β = (i_b − i_c)/√3

Es lineal, de R³ en R², así que es una matriz de 2 × 3. Sus columnas son las imágenes de las tres fases puras: (2/3, 0) para la fase a, (−1/3, 1/√3) para la b y (−1/3, −1/√3) para la c, tres vectores a 120° entre sí, como los devanados del estátor. La **transformada de Park** mira esos dos ejes desde unos ejes d y q que giran con el rotor un ángulo θ: es un giro de −θ, la matriz R(−θ) = R(θ)ᵀ. Las dos juntas son el producto de una matriz de 2 × 2 por una de 2 × 3, una matriz de 2 × 3 que cambia con θ:

```python
def clarke():
    r3 = math.sqrt(3)
    return [[2 / 3, -1 / 3, -1 / 3], [0, 1 / r3, -1 / r3]]


def park(theta):
    c, s = math.cos(theta), math.sin(theta)
    return [[c, s], [-s, c]]


def fases(pico, theta):
    return [pico * math.cos(theta - 2 * math.pi * k / 3) for k in range(3)]


W = 2 * math.pi * 50
dq = []
for k in range(4):
    theta = W * k * 1.7e-3                      # el rotor gira a 50 Hz eléctricos
    i_abc = fases(2.0, theta + math.pi / 2)     # corriente de 2 A, 90° por delante de d
    dq.append([round(x, 6) + 0.0 for x in mat_vec(mat_mul(park(theta), clarke()), i_abc)])
print(dq)  # => [[0.0, 2.0], [0.0, 2.0], [0.0, 2.0], [0.0, 2.0]]
```

Tres senoides de 50 Hz entran y salen dos constantes, i_d = 0 e i_q = 2 A, los mismos números que en *Máquinas eléctricas y accionamientos*. La inversa de Park es su transpuesta, como en cualquier giro, y eso es lo que permite al controlador volver de d-q a las tres fases sin invertir nada.

Las matrices explican también un detalle que *Máquinas eléctricas y accionamientos* presenta como convenio: el 3/2 que aparece al calcular la potencia en los ejes α-β. Añade a Clarke la tercera fila, la componente homopolar i₀ = (i_a + i_b + i_c)/3, para tener una matriz K de 3 × 3. La potencia instantánea es el producto escalar de tensiones y corrientes de fase, **v**·**i** (capítulo 2). Si la matriz de la transformada tuviera la propiedad de los giros, que su inversa es su transpuesta, la potencia se calcularía igual en los dos sistemas de ejes. La de amplitud invariante no la tiene: K·Kᵀ no es la identidad, sino una diagonal con 2/3, 2/3 y 1/3, y de ahí salen los factores 3/2 y 3. Con el factor √(2/3) en lugar de 2/3, y 1/√2 en la fila homopolar, la matriz sí cumple K·Kᵀ = I (es **ortogonal**, capítulo 12) y la potencia no necesita factor: es el convenio de **potencia invariante** que *Máquinas eléctricas y accionamientos* menciona.

```python
r3 = math.sqrt(3)
K_amplitud = [[2 / 3, -1 / 3, -1 / 3], [0, 1 / r3, -1 / r3], [1 / 3, 1 / 3, 1 / 3]]
k = math.sqrt(2 / 3)
K_potencia = [[k, -k / 2, -k / 2], [0, k * r3 / 2, -k * r3 / 2], [k / math.sqrt(2)] * 3]
print(redondea(mat_mul(K_amplitud, transpuesta(K_amplitud)), 9))  # => [[0.666666667, 0.0, 0.0], [0.0, 0.666666667, 0.0], [0.0, 0.0, 0.333333333]]
print(redondea(mat_mul(K_potencia, transpuesta(K_potencia)), 9))  # => [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
```

## Con el ordenador: las marcas fiduciales de una placa

Una máquina de montaje (o una fresadora que taladra una placa) tiene que saber dónde está cada componente en sus propias coordenadas, pero el diseño de KiCad da las posiciones en coordenadas de la placa (capítulo 3 de *Diseño de placas*). La placa nunca queda colocada perfecta: está un poco desplazada y un poco girada. Para corregirlo, la placa lleva tres **marcas fiduciales**, unos círculos de cobre en posiciones conocidas, y la cámara de la máquina mide dónde las ve. Con tres puntos y sus imágenes se calcula la transformación afín que lleva unas coordenadas a las otras, y con ella, la posición de todo lo demás.

La transformación afín tiene seis incógnitas: x′ = a·x + b·y + tₓ e y′ = c·x + d·y + t_y. Cada marca da una ecuación para x′ y otra para y′, así que salen dos sistemas de 3 × 3 con la misma matriz, uno para (a, b, tₓ) y otro para (c, d, t_y). Las marcas están en (5, 5), (95, 5) y (5, 75) mm de la placa, y la cámara las ve, con una resolución de una micra, en estas posiciones:

```python
def resolver(A, b):
    """Resuelve A·x = b por eliminación gaussiana con fracciones exactas (Circuitos, cap. 9)."""
    n = len(A)
    M = [[Fraction(v) for v in fila] + [Fraction(bi)] for fila, bi in zip(A, b)]
    for k in range(n):
        p = next((i for i in range(k, n) if M[i][k] != 0), None)
        if p is None:
            raise ValueError("matriz singular: el sistema no tiene solución única")
        M[k], M[p] = M[p], M[k]
        for i in range(k + 1, n):
            f = M[i][k] / M[k][k]
            for j in range(k, n + 1):
                M[i][j] -= f * M[k][j]
    x = [Fraction(0)] * n
    for i in reversed(range(n)):
        resto = sum(M[i][j] * x[j] for j in range(i + 1, n))
        x[i] = (M[i][n] - resto) / M[i][i]
    return x


placa = [(5, 5), (95, 5), (5, 75)]
camara = [("14.822", "10.171"), ("104.768", "13.312"), ("12.379", "80.129")]
filas = [[x, y, 1] for x, y in placa]
a, b, tx = resolver(filas, [Fraction(xc) for xc, _ in camara])
c_, d, ty = resolver(filas, [Fraction(yc) for _, yc in camara])
T = [[float(a), float(b), float(tx)], [float(c_), float(d), float(ty)], [0, 0, 1]]
print([[round(x, 5) for x in fila] for fila in T[:2]])  # => [[0.9994, -0.0349, 9.9995], [0.0349, 0.9994, 4.9995]]
print(round(math.degrees(math.atan2(float(c_), float(a))), 4), round(math.hypot(float(a), float(c_)), 5))  # => 2.0 1.00001
```

La matriz que sale tiene la forma de un giro: la parte lineal es como R(θ), con cos θ ≈ 0,9994 y sen θ ≈ 0,0349, y la traslación es (9,9995; 4,9995) mm. El ángulo, leído de la primera columna (la imagen de **e**₁), es 2,0000°, y la escala, la longitud de esa columna, 1,00001. Las medidas se generaron con un giro de 2° exactos, escala 1 y traslación (10, 5): las diferencias, de una centésima de milésima en la escala y media micra en la traslación, son el redondeo de la cámara a la micra. Ahora cualquier componente se lleva a coordenadas de la máquina con una multiplicación:

```python
for referencia, posicion in (("U1", (50, 40)), ("C7", (80, 12.5))):
    x, y, _ = mat_vec(T, [posicion[0], posicion[1], 1])
    print(referencia, round(x, 3), round(y, 3))
print([round(v, 3) for v in mat_vec(T, [50, 40, 1])[:2]])  # => [58.573, 46.721]
```

```text
U1 58.573 46.721
C7 89.515 20.284
```

Fíjate en dos detalles. Si la máquina ignorara el giro y solo corrigiera la traslación, U1 quedaría en (60, 45), a 2,2 mm de su sitio: con 2° de giro, el error crece con la distancia al punto que se toma como referencia, unos 35 µm por cada milímetro. Y la matriz no se ha supuesto un giro: el sistema admite cualquier transformación afín, también una cizalla o un escalado distinto en cada eje (una placa que ha encogido al soldarse, una cámara mal calibrada), y las columnas dicen después qué ha salido. Con más de tres marcas, el sistema tendría más ecuaciones que incógnitas y se resolvería por mínimos cuadrados (capítulo 13), promediando el error de medida.

## Resumen

- Una **función lineal** queda determinada por lo que hace con la base: T(x·**e**₁ + y·**e**₂) = x·T(**e**₁) + y·T(**e**₂).
- **Toda función lineal de Rⁿ en Rᵐ es una matriz de m × n**, y **las columnas son las imágenes de la base**. El cuadrado unidad se convierte en el paralelogramo de las columnas.
- Catálogo: giro R(θ) de columnas (cos θ, sen θ) y (−sen θ, cos θ); escalado diagonal; cizalla; reflexión (invierte la orientación); proyección sobre la recta de **u**, de elementos uᵢuⱼ/**u**·**u** (idempotente: P² = P, y sin inversa).
- **Componer es multiplicar**: la columna j de AB es A por la columna j de B; (AB)ᵢⱼ es la fila i de A por la columna j de B. A·B·**v** aplica primero B.
- El producto **no es conmutativo** (girar e inclinar no es inclinar y girar) pero sí **asociativo**, y el orden en que se agrupan los productos cambia su coste.
- La inversa del giro es su **transpuesta**: R(θ)ᵀ = R(−θ).
- Las **coordenadas homogéneas** (x, y, 1) convierten la traslación en una matriz de 3 × 3, y con ella cualquier transformación afín; es lo que usan SVG, el canvas y los gráficos 3D (con 4 × 4).
- Clarke es una matriz de 2 × 3 y Park un giro; el 3/2 de la potencia en α-β sale de que la matriz de amplitud invariante no es ortogonal.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Qué matriz lleva e₁ a (0, 1) y e₂ a (−1, 0)? ¿Qué transformación es? Calcula su cuadrado y su cuarta potencia y explica el resultado sin hacer cuentas.</summary>

Por la regla de las columnas, la matriz tiene columnas (0, 1) y (−1, 0):

```python
J = [[0, -1], [1, 0]]
J2 = mat_mul(J, J)
print(J2, mat_mul(J2, J2))  # => [[-1, 0], [0, -1]] [[1, 0], [0, 1]]
```

Es el giro de 90°: R(90°) tiene cos 90° = 0 y sen 90° = 1. Su cuadrado es girar 180°, que lleva cada vector a su opuesto: −I. Y cuatro giros de 90° son una vuelta completa: la identidad. Fíjate en que J² = −I es la matriz real que hace de «raíz cuadrada de −1»: multiplicar por J en el plano es lo mismo que multiplicar por j en el plano complejo (capítulo 19 de *Cálculo*), que también gira 90°. El capítulo 15 vuelve a esta matriz, porque no tiene ninguna dirección que se quede quieta y sus autovalores son ±j.
</details>

<details class="ej" markdown="1">
<summary>2. Construye la matriz de la reflexión en la recta que pasa por el origen con un ángulo de 30°. Pista: reflejar es ir desde el punto hasta su proyección sobre la recta y seguir otro tanto, así que H = 2P − I.</summary>

Si **p** es la proyección de **v** sobre la recta, el reflejo es **p** + (**p** − **v**) = 2**p** − **v**, es decir, H·**v** = (2P − I)·**v**:

```python
u30 = [math.cos(math.radians(30)), math.sin(math.radians(30))]
P30 = [[u30[i] * u30[j] for j in range(2)] for i in range(2)]
H = [[2 * P30[i][j] - (1 if i == j else 0) for j in range(2)] for i in range(2)]
print(redondea(H, 4))  # => [[0.5, 0.866], [0.866, -0.5]]
print(redondea(mat_mul(H, H)))  # => [[1.0, 0.0], [0.0, 1.0]]
print([round(x, 4) for x in mat_vec(H, u30)] == [round(x, 4) for x in u30])  # => True
```

La matriz tiene columnas (cos 60°, sen 60°) y (sen 60°, −cos 60°): **e**₁, que forma 30° con la recta, acaba a 30° al otro lado, a 60° del eje x. En general, la reflexión en la recta de ángulo α tiene en la primera columna (cos 2α, sen 2α). Reflejar dos veces deja todo como estaba, H² = I, y los puntos de la recta no se mueven. Comparada con un giro, la diferencia está en el signo de la segunda columna: la reflexión invierte la orientación, y su determinante (capítulo 7) será −1 en lugar de 1.
</details>

<details class="ej" markdown="1">
<summary>3. Un icono de un SVG lleva transform="translate(100, 50) rotate(30) scale(2)". ¿Dónde acaba su punto (10, 0)? ¿Y si el orden fuera scale(2) rotate(30) translate(100, 50)? Escribe también los seis números del matrix(a b c d e f) equivalente al primero.</summary>

En SVG, las transformaciones de una lista se multiplican de izquierda a derecha, así que la de la derecha es la que actúa primero sobre el punto: el icono se escala, luego se gira y por último se traslada.

```python
S2 = homogenea(escalado(2, 2))
R30 = homogenea(giro(30))
T100 = traslacion(100, 50)
M1 = mat_mul(T100, mat_mul(R30, S2))
M2 = mat_mul(S2, mat_mul(R30, T100))
print([round(x, 3) for x in mat_vec(M1, [10, 0, 1])[:2]])  # => [117.321, 60.0]
print([round(x, 3) for x in mat_vec(M2, [10, 0, 1])[:2]])  # => [140.526, 196.603]
print([round(M1[0][0], 4), round(M1[1][0], 4), round(M1[0][1], 4), round(M1[1][1], 4), M1[0][2], M1[1][2]])  # => [1.7321, 1.0, -1.0, 1.7321, 100.0, 50.0]
```

Con el primer orden, (10, 0) se escala a (20, 0), se gira 30° hasta (17,32; 10) y se traslada a (117,32; 60). Con el segundo, primero se traslada a (110, 50), después se gira alrededor del origen (no del icono), y al final se escala por 2 todo, incluida la traslación: acaba en (140,5; 196,6), muy lejos. El `matrix` equivalente al primero es `matrix(1.7321 1 -1 1.7321 100 50)`: las dos primeras columnas de la parte lineal (2·cos 30°, 2·sen 30°) y (−2·sen 30°, 2·cos 30°), y la traslación. Cuando un icono aparece donde no debe, el primer sospechoso es el orden de su lista de transformaciones.
</details>
