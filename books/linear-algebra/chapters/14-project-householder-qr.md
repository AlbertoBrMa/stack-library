# Proyecto: QR con reflexiones de Householder

El capítulo 13 terminó con dos avisos. Las ecuaciones normales elevan al cuadrado el número de condición: con la matriz de Läuchli, AᵀA sale exactamente singular en coma flotante, y con la Pt100 en kelvin y un polinomio de grado 5 los coeficientes pierden diez cifras. Y Gram-Schmidt, el remedio del capítulo 12, también pierde la ortogonalidad cuando la matriz está mal condicionada, incluso en su versión modificada. Lo que usan de verdad las bibliotecas numéricas (la rutina `geqrf` de LAPACK, la que hay debajo de `numpy.linalg.qr`; `numpy.linalg.lstsq` va un paso más allá y usa la SVD, capítulos 20 y 24) es otra forma de llegar a A = QR: en lugar de fabricar las columnas de Q una a una, **reflejar** la matriz con espejos bien elegidos hasta dejarla triangular. Cada espejo es una matriz ortogonal exacta, el producto de matrices ortogonales es ortogonal, y la Q que sale es ortogonal hasta el redondeo sea cual sea el condicionamiento de A.

En este proyecto vas a programar la factorización QR de Householder, a usarla para resolver mínimos cuadrados sin formar AᵀA y a calibrar con ella la Pt100 de referencia, comparando el resultado con las ecuaciones normales y con Gram-Schmidt. Repasa antes el capítulo 12 (proyecciones, matrices ortogonales, Gram-Schmidt y su pérdida de ortogonalidad) y el 13 (ecuaciones normales y la Pt100).

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si te atascas más de 15 minutos. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código. Solo necesitas la biblioteca estándar (`math`; las pruebas usan también `fractions` y `random`). Las matrices son listas de filas, como en todo el libro.

## Qué vas a construir

Siete funciones y una excepción:

```py
v, alfa = reflector([3.0, 4.0])          # v = [8.0, 4.0], alfa = -5.0
reflejar(v, [3.0, 4.0])                  # [-5.0, 0.0]: H·x sin formar H
reflectores, r = qr_householder(a)       # A = Q·R, con Q guardada como reflectores
y = aplicar_qt(reflectores, b)           # Qᵀ·b
q = formar_q(reflectores, len(a))        # Q explícita, de m × m
x, residuo = minimos_cuadrados_qr(a, b)  # mínimos cuadrados sin AᵀA
r0, a_iec, b_iec = calibrar(temps, medidas, lambda a, b: minimos_cuadrados_qr(a, b)[0])
```

- `reflector(x) -> (v, alfa)`: el vector **v** de la reflexión de Householder H = I − 2·**v**·**v**ᵀ/(**v**ᵀ**v**) que lleva **x** a (α, 0, …, 0), y el número α. Elige el signo de α para que no haya cancelación. Si **x** es el vector cero, devuelve `(None, 0.0)`: no hay nada que reflejar.
- `reflejar(v, y) -> list`: H·**y** sin formar la matriz H, con unas 4m operaciones.
- `qr_householder(a) -> (reflectores, r)`: para A de m × n con m ≥ n, la lista de los n reflectores (el k-ésimo, de longitud m − k, o `None`) y la matriz R de n × n, triangular superior. Lanza `ValueError` si m < n.
- `aplicar_qt(reflectores, b) -> list`: Qᵀ·**b**, de longitud m, aplicando los reflectores sin formar Q.
- `formar_q(reflectores, m) -> matriz`: Q de m × m, para comprobar.
- `minimos_cuadrados_qr(a, b, tolerancia=1e-12) -> (x, residuo)`: la solución de mínimos cuadrados y la norma del residuo ‖**b** − A·**x**‖. Lanza `RangoDeficiente` (que hereda de `ValueError`) si algún |rⱼⱼ| es menor que `tolerancia` por el mayor de ellos.
- `calibrar(temps, medidas, resolver) -> (R0, A, B)`: los coeficientes de Callendar-Van Dusen de la Pt100 (capítulo 13) con el método de mínimos cuadrados que se le pase, `resolver(a, b) -> coeficientes`.

## Las pruebas

Cópialas a tu archivo y llama a `comprobar(...)` con tus funciones cuando creas que tienes una etapa terminada. Van en orden: hasta que no tengas una función, pasa otra cualquiera en su lugar y las pruebas fallarán al llegar a ella. Dentro hay tres ayudantes que ya conoces: las ecuaciones normales (que con `Fraction` dan la solución exacta de mínimos cuadrados, la referencia para medir errores), Gram-Schmidt modificado y la pérdida de ortogonalidad del capítulo 12.

```python
import math
from fractions import Fraction


def comprobar(reflector, reflejar, qr_householder, aplicar_qt, formar_q, minimos_cuadrados_qr,
              calibrar, RangoDeficiente):
    def escalar(u, v):
        return sum(a * b for a, b in zip(u, v))

    def perdida(q):
        n = len(q[0])
        return max(abs(escalar([f[i] for f in q], [f[j] for f in q]) - (i == j))
                   for i in range(n) for j in range(n))

    def normales(a, b):
        """Ecuaciones normales con eliminación y pivoteo parcial (sirve con Fraction)."""
        n = len(a[0])
        m = [[sum(f[i] * f[j] for f in a) for j in range(n)] + [sum(f[i] * bi for f, bi in zip(a, b))]
             for i in range(n)]
        for c in range(n):
            p = max(range(c, n), key=lambda i: abs(m[i][c]))
            m[c], m[p] = m[p], m[c]
            for i in range(c + 1, n):
                f = m[i][c] / m[c][c]
                m[i] = [x - f * y for x, y in zip(m[i], m[c])]
        x = [0] * n
        for i in reversed(range(n)):
            x[i] = (m[i][n] - sum(m[i][j] * x[j] for j in range(i + 1, n))) / m[i][i]
        return x

    def gram_schmidt(a, b):
        """Mínimos cuadrados con Gram-Schmidt modificado: R·x = Qᵀ·b."""
        n = len(a[0])
        q, r = [], [[0.0] * n for _ in range(n)]
        for j in range(n):
            v = [f[j] for f in a]
            for i, qi in enumerate(q):
                r[i][j] = escalar(qi, v)
                v = [vk - r[i][j] * qk for vk, qk in zip(v, qi)]
            r[j][j] = math.sqrt(escalar(v, v))
            q.append([vk / r[j][j] for vk in v])
        y = [escalar(qi, b) for qi in q]
        x = [0.0] * n
        for i in reversed(range(n)):
            x[i] = (y[i] - sum(r[i][j] * x[j] for j in range(i + 1, n))) / r[i][i]
        return x

    def error_relativo(aprox, a, b):
        exacta = normales([[Fraction(x) for x in f] for f in a], [Fraction(x) for x in b])
        return max(abs((Fraction(x) - e) / e) for x, e in zip(aprox, exacta))

    # Etapa 1: el reflector
    v, alfa = reflector([3.0, 4.0])
    assert alfa == -5.0 and v == [8.0, 4.0]
    assert reflejar(v, [3.0, 4.0]) == [-5.0, 0.0]
    v, alfa = reflector([-1.0, 1e-9, 2e-9])
    hx = reflejar(v, [-1.0, 1e-9, 2e-9])
    assert alfa > 0 and abs(hx[0] - alfa) < 1e-15 and max(map(abs, hx[1:])) < 1e-24
    assert reflector([0.0, 0.0])[0] is None
    y = [1.0, -2.0, 0.5]
    assert max(abs(p - q) for p, q in zip(reflejar(v, reflejar(v, y)), y)) < 1e-15

    # Etapa 2: la factorización
    a = [[1.0, 1.0], [1.0, 2.0], [1.0, 3.0], [1.0, 4.0]]
    reflectores, r = qr_householder(a)
    assert len(reflectores) == 2 and len(r) == 2 and r[1][0] == 0.0
    assert abs(abs(r[0][0]) - 2.0) < 1e-15 and abs(abs(r[1][1]) - math.sqrt(5)) < 1e-15
    try:
        qr_householder([[1.0, 2.0, 3.0]])
        assert False, "una matriz más ancha que alta tiene que dar ValueError"
    except ValueError:
        pass

    # Etapa 3: Q y Qᵀ·b
    q = formar_q(reflectores, 4)
    assert perdida(q) < 1e-15
    qr = [[sum(q[i][k] * r[k][j] for k in range(2)) for j in range(2)] for i in range(4)]
    assert max(abs(qr[i][j] - a[i][j]) for i in range(4) for j in range(2)) < 1e-14
    b = [1.0, 2.0, 4.0, 5.0]
    qtb = [escalar([q[i][k] for i in range(4)], b) for k in range(4)]
    assert max(abs(x - y) for x, y in zip(aplicar_qt(reflectores, b), qtb)) < 1e-14
    hilbert = [[1 / (i + j + 1) for j in range(10)] for i in range(10)]
    assert perdida(formar_q(qr_householder(hilbert)[0], 10)) < 1e-14

    # Etapa 4: mínimos cuadrados
    x, residuo = minimos_cuadrados_qr([[1.0, t] for t in range(4)], [1.0, 2.0, 4.0, 5.0])
    assert abs(x[0] - 0.9) < 1e-14 and abs(x[1] - 1.4) < 1e-14
    assert abs(residuo - math.sqrt(0.2)) < 1e-14
    eps = 1e-8
    lauchli = [[1.0, 1.0], [eps, 0.0], [0.0, eps]]
    x, residuo = minimos_cuadrados_qr(lauchli, [2.0, eps, eps])
    assert abs(x[0] - 1) < 1e-7 and abs(x[1] - 1) < 1e-7 and residuo < 1e-15
    try:
        minimos_cuadrados_qr([[1.0, 2.0], [2.0, 4.0], [3.0, 6.0]], [1.0, 2.0, 3.0])
        assert False, "columnas dependientes: tiene que dar RangoDeficiente"
    except RangoDeficiente:
        pass

    # Etapa 5: la Pt100 de referencia
    import random
    temps = [10.0 * k for k in range(21)]
    azar = random.Random(2026)
    medidas = [100 * (1 + 3.9083e-3 * t - 5.775e-7 * t * t) + azar.gauss(0, 0.05) for t in temps]
    solo_x = lambda a, b: minimos_cuadrados_qr(a, b)[0]
    r0, a_, b_ = calibrar(temps, medidas, solo_x)
    assert abs(r0 - 100) < 0.05 and abs(a_ - 3.9083e-3) < 2e-5 and abs(b_ + 5.775e-7) < 1e-7
    kelvin = [[(t + 273.15) ** k for k in range(6)] for t in temps]
    assert error_relativo(solo_x(kelvin, medidas), kelvin, medidas) < 1e-9
    assert error_relativo(normales(kelvin, medidas), kelvin, medidas) > 1e-7
    assert error_relativo(gram_schmidt(kelvin, medidas), kelvin, medidas) > 1e-8
    return "todas las pruebas superadas"
```

Algunas pruebas merecen explicación. En la etapa 1, **x** = (−1; 10⁻⁹; 2·10⁻⁹) está casi alineado con el primer eje: con el signo equivocado de α, la primera componente de **v** sería −1 + 1 = 0 más un resto que se pierde en el redondeo, y la reflexión saldría mal (la prueba exige que las componentes que deben ser cero bajen de 10⁻²⁴). Reflejar dos veces tiene que devolver el vector original, porque H² = I. En la etapa 2, R de la matriz de la recta del capítulo 13 tiene en la diagonal ±2 y ±√5: los signos dependen de los de α, y por eso la prueba mira los valores absolutos. En la etapa 3, la matriz de Hilbert de 10 × 10, con la que Gram-Schmidt modificado perdía la ortogonalidad hasta 8·10⁻⁵ (capítulo 12), tiene que dar una Q ortogonal hasta 10⁻¹⁴. En la etapa 4, Läuchli, que las ecuaciones normales no podían ni empezar, tiene que salir (1, 1) con siete cifras: κ(A) ≈ 1,4·10⁸ no deja más. Y en la etapa 5, en el problema de la Pt100 en kelvin con grado 5, la QR tiene que equivocarse menos de 10⁻⁹, mientras que las ecuaciones normales y Gram-Schmidt se equivocan más de 10⁻⁷ y 10⁻⁸.

## Etapa 1: el reflector

Una **reflexión de Householder** es la simetría respecto de un plano (un hiperplano, en más dimensiones) que pasa por el origen. Si **v** es un vector perpendicular al plano, la reflexión de **y** es **y** menos dos veces su proyección sobre **v** (capítulo 12): restar la proyección una vez lleva **y** al plano; dos veces, al otro lado.

H·**y** = **y** − 2·((**v**·**y**)/(**v**·**v**))·**v**,     H = I − 2·**v**·**v**ᵀ/(**v**ᵀ**v**)

H es simétrica y ortogonal (HᵀH = H² = I: reflejar dos veces deja todo como estaba), y no hace falta formarla nunca: aplicarla cuesta un producto escalar y una resta de vectores, unas 4m operaciones en lugar de las 2m² de multiplicar por una matriz.

El truco del método: dado un vector **x**, se elige el espejo que lo lleva al primer eje, a (α, 0, …, 0). Como H conserva longitudes, |α| = ‖**x**‖. Y el espejo que lleva **x** a **w** = α·**e**₁ es el plano mediador entre los dos, el perpendicular a **v** = **x** − α·**e**₁.

![Plano con los ejes x e y. El vector x = (3, 4), en negro, y su imagen por la reflexión, α·e₁ = (−5, 0), en azul, sobre el eje x negativo: los dos miden 5. El vector v = x − α·e₁ = (8, 4), en amarillo, va de la punta de α·e₁ a la punta de x. El espejo, una recta gris continua rotulada «espejo», pasa por el origen perpendicular a v y corta a v por la mitad: x y α·e₁ quedan a uno y otro lado, simétricos respecto de ella. En trazo discontinuo, la otra elección del signo: el punto hueco (5, 0) y su propio espejo, la bisectriz entre x y el eje x positivo.](figures/14-householder-mirror.svg "La reflexión de Householder lleva x al eje con un espejo perpendicular a v = x − α·e₁")

Hay dos elecciones de α, +‖**x**‖ y −‖**x**‖, y las dos valen en aritmética exacta. En coma flotante, no: la primera componente de **v** es x₁ − α, y si α tiene el mismo signo que x₁ y **x** está casi sobre el eje, esa resta es de dos números casi iguales y se cancela (capítulo 3 de *Cómo funciona un ordenador*). Con α = −signo(x₁)·‖**x**‖, la resta se convierte en una suma de dos números del mismo signo, y no hay cancelación. Con x₁ = 0, cualquiera de los dos vale; toma α = −‖**x**‖.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo compruebo que el reflector está bien sin formar H?</summary>

Aplica `reflejar(v, x)` y mira que salga (α, 0, …, 0). En papel, con **x** = (3, 4): α = −5, **v** = (3 + 5, 4) = (8, 4), **v**·**x** = 40, **v**·**v** = 80, y H·**x** = (3, 4) − 2·(40/80)·(8, 4) = (−5, 0). El factor 2·(**v**·**x**)/(**v**·**v**) siempre sale 1 cuando se aplica a **x** (compruébalo con el álgebra: **v**·**v** = 2·(‖**x**‖² − α·x₁) = 2·(**v**·**x**)), así que H·**x** = **x** − **v** = α·**e**₁. No uses esa simplificación en `reflejar`: tiene que servir para cualquier **y**.
</details>

## Etapa 2: la factorización

Ahora, la matriz. Toma la primera columna de A y construye su reflector H₁: H₁·A tiene la primera columna (α₁, 0, …, 0). Aplica H₁ a **todas** las columnas, no solo a la primera. Después, olvida la primera fila y la primera columna, y repite con la submatriz de (m − 1) × (n − 1): su primera columna da un reflector H₂ de longitud m − 1, que solo actúa sobre las filas 2 a m y no estropea los ceros de la columna 1. Tras n pasos,

Hₙ···H₂·H₁·A = R (con m − n filas de ceros debajo)

y como cada H es ortogonal y es su propia inversa, A = H₁·H₂···Hₙ·R = Q·R, con Q = H₁·H₂···Hₙ.

![Cuatro matrices de 4 × 3 en fila, unidas por flechas rotuladas H₁, H₂ y H₃. Cada elemento distinto de cero es una ×, y los ceros son 0. La primera, A, está llena de ×. En la segunda, H₁·A, la primera columna tiene una × arriba y tres ceros, resaltados en azul, y el resto sigue lleno. En la tercera, H₂·H₁·A, la segunda columna tiene además dos ceros nuevos debajo de la diagonal, en azul. En la cuarta, R, la tercera columna tiene un cero nuevo debajo de la diagonal: queda triangular superior, con seis × en la diagonal y por encima, y seis ceros debajo.](figures/14-qr-steps.svg "Cada reflexión pone ceros debajo de la diagonal en una columna sin estropear las anteriores")

El coste, contado como en el capítulo 5: en el paso k, el reflector se aplica a n − k + 1 columnas de m − k + 1 componentes, a unas 4 operaciones por componente. Sumando, unas **2mn² − 2n³/3** operaciones: con m mucho mayor que n, el doble que formar AᵀA (unas mn², capítulo 13), y con A cuadrada, 4n³/3, el doble que la LU. Es el precio de la estabilidad, y casi siempre merece la pena pagarlo.

<details class="ej" markdown="1">
<summary>Pista: ¿guardo Q o no?</summary>

No la guardes como matriz: guarda los reflectores. Q de m × m tendría m² números (con m = 10.000 medidas, cien millones), y para los mínimos cuadrados solo hace falta aplicar Qᵀ a un vector, que con los reflectores cuesta unas 4mn operaciones. LAPACK guarda los **v** en la parte de la matriz que queda por debajo de la diagonal, donde estarían los ceros de R, para no gastar memoria extra; aquí basta con una lista.

Y pon los ceros a mano: después de reflejar la columna k, las componentes por debajo de la diagonal valen 10⁻¹⁷ o así, no exactamente 0. Escribir 0.0 es lo correcto, porque ese es su valor exacto.
</details>

## Etapa 3: Q y Qᵀ·b

Qᵀ = (H₁·H₂···Hₙ)ᵀ = Hₙ···H₂·H₁ (cada H es simétrica), así que Qᵀ·**b** es aplicar a **b** los reflectores **en el mismo orden** en que se construyeron: H₁ primero. Para formar Q, al revés: Q·**e**ⱼ = H₁·(H₂·(···(Hₙ·**e**ⱼ))), aplicando los reflectores del último al primero a cada columna de la identidad. Recuerda que el reflector k solo actúa sobre las componentes k a m.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué la Q de Householder sale ortogonal y la de Gram-Schmidt no?</summary>

Gram-Schmidt **calcula** cada columna de Q restando proyecciones, y el redondeo de esas restas deja la columna un poco torcida; las columnas siguientes se ortogonalizan contra las ya torcidas y el error se acumula, tanto más cuanto más parecidas son las columnas de A (más grande es κ). Householder **multiplica** matrices que son ortogonales por construcción: cada H calculada en coma flotante es la reflexión exacta de un **v** ligeramente distinto, y sigue siendo ortogonal. El error de redondeo de Q queda en unas pocas veces ε, sin depender de κ(A).
</details>

## Etapa 4: mínimos cuadrados sin AᵀA

Con A = QR y Q ortogonal (de m × m), la distancia que hay que minimizar no cambia al multiplicar por Qᵀ (capítulo 12):

‖**b** − A·**x**‖ = ‖Qᵀ**b** − R·**x**‖

R tiene n filas útiles y m − n de ceros. Si llamas **y** = Qᵀ**b**, las primeras n componentes del vector Qᵀ**b** − R·**x** son **y**₁ₙ − R₁·**x** (con R₁ la parte de n × n) y las últimas m − n son **y** sin más, porque ahí R es cero. Las segundas no dependen de **x**; las primeras se anulan resolviendo el sistema triangular R₁·**x** = **y**₁ₙ con sustitución hacia atrás (capítulo 5). Así que

**x̂** es la solución de R₁·**x** = (Qᵀ**b**)₁ₙ, y el residuo mínimo es ‖(Qᵀ**b**)ₙ₊₁…ₘ‖

Y κ(R₁) = κ(A) (Q no cambia nada), no κ(A)²: es el número de condición que merece el problema, sin el cuadrado de las ecuaciones normales.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo detecto que las columnas son dependientes?</summary>

R₁ es invertible si y solo si las columnas de A son independientes (A = Q·R y Q es invertible). En coma flotante, una columna dependiente no da un rⱼⱼ exactamente cero, sino uno del tamaño del redondeo comparado con los demás: por eso la comparación es relativa, con `tolerancia` por el mayor |rᵢᵢ|. Es el rango numérico del capítulo 10. LAPACK tiene una versión con **pivoteo de columnas** (`geqp3`) que en cada paso elige la columna restante de mayor norma, de modo que los |rⱼⱼ| salen ordenados de mayor a menor y el rango se lee donde caen bruscamente.
</details>

## Etapa 5: la Pt100 de referencia

`calibrar` construye la matriz de las columnas 1, T y T² con las 21 temperaturas, llama a `resolver` y deshace el cambio de variables del capítulo 13: R₀ = c₀, A = c₁/c₀, B = c₂/c₀. Con la QR y con los datos de siempre tienen que salir los coeficientes del capítulo 13 (100,0093 Ω, 3,901774·10⁻³ y −5,4469·10⁻⁷). Después, la comparación: en el problema bien condicionado (grados Celsius, grado 2) los tres métodos coinciden en casi todas las cifras; en el mal condicionado (kelvin, grado 5), la QR mantiene el error por debajo de 10⁻⁹ y los otros dos no.

<details class="ej" markdown="1">
<summary>Pista: ¿con qué comparo para saber cuál se equivoca?</summary>

Con la solución exacta de mínimos cuadrados de esos mismos datos: las ecuaciones normales resueltas con `Fraction` sobre los `float` de las medidas convertidos exactamente. Así se mide solo el error del algoritmo, sin mezclarlo con el ruido de las medidas, que es mucho mayor (los coeficientes de la Pt100 tienen una incertidumbre del 0,2 % al 6 %, capítulo 13). La prueba lo hace con `error_relativo`. Una comprobación que no necesita fracciones: el residuo de la QR tiene que ser perpendicular a las columnas de A con una precisión del orden de ε·‖A‖·‖**b**‖.
</details>

## Para ir más allá

- **Mínimos cuadrados con pesos.** Si unas medidas son más fiables que otras (el baño a 200 °C es menos estable que el de 0 °C), cada ecuación se multiplica por 1/σᵢ antes de ajustar. Añade un parámetro `pesos` y compara los coeficientes de la Pt100 con un ruido que crezca con la temperatura.
- **Givens en lugar de Householder.** Una rotación de Givens pone a cero **un** elemento girando dos filas (una matriz de giro del capítulo 3). Es más cara para una matriz llena, pero ideal para matrices dispersas o para añadir una medida nueva a una QR ya calculada sin rehacerla: es lo que hace un filtro de mínimos cuadrados recursivo.
- **Pivoteo de columnas.** Programa la versión con pivoteo de la pista de la etapa 4 y úsala para estimar el rango numérico de los datos de las tres fases del capítulo 10. ¿Se ve el salto entre los dos |rⱼⱼ| grandes y el pequeño?
- **Contar operaciones.** Añade un contador a `reflejar` y comprueba que el total se acerca a 2mn² − 2n³/3 para matrices de 200 × 10, 200 × 50 y 100 × 100.

## Solución

<details class="ej" markdown="1">
<summary>Solución completa (ábrela solo al terminar)</summary>

```python
import math


class RangoDeficiente(ValueError):
    """Las columnas de A no son independientes (o casi): R tiene un cero en la diagonal."""


def escalar(u, v):
    return sum(a * b for a, b in zip(u, v))


def reflector(x):
    """Vector v y número alfa con H·x = (alfa, 0, …, 0), H = I − 2·v·vᵀ/(vᵀ·v)."""
    norma = math.sqrt(escalar(x, x))
    if norma == 0.0:
        return None, 0.0
    alfa = -norma if x[0] >= 0 else norma
    v = list(x)
    v[0] -= alfa
    return v, alfa


def reflejar(v, y):
    """H·y sin formar H: 4·len(y) operaciones."""
    k = 2 * escalar(v, y) / escalar(v, v)
    return [yi - k * vi for yi, vi in zip(y, v)]


def qr_householder(a):
    """Reflectores (uno por columna, v_k de longitud m − k) y R de n × n, para A de m × n."""
    m, n = len(a), len(a[0])
    if m < n:
        raise ValueError("hace falta al menos tantas filas como columnas")
    trabajo = [list(map(float, fila)) for fila in a]
    reflectores = []
    for k in range(n):
        v, alfa = reflector([trabajo[i][k] for i in range(k, m)])
        reflectores.append(v)
        if v is None:
            continue
        for j in range(k, n):
            col = reflejar(v, [trabajo[i][j] for i in range(k, m)])
            for i in range(k, m):
                trabajo[i][j] = col[i - k]
        for i in range(k + 1, m):
            trabajo[i][k] = 0.0
    return reflectores, [fila[:n] for fila in trabajo[:n]]


def aplicar_qt(reflectores, b):
    """Qᵀ·b = Hₙ···H₂·H₁·b, aplicando los reflectores en orden."""
    y = list(map(float, b))
    for k, v in enumerate(reflectores):
        if v is not None:
            y[k:] = reflejar(v, y[k:])
    return y


def formar_q(reflectores, m):
    """Q de m × m: Q = H₁·H₂···Hₙ, aplicado a las columnas de la identidad."""
    columnas = []
    for j in range(m):
        y = [float(i == j) for i in range(m)]
        for k in reversed(range(len(reflectores))):
            if reflectores[k] is not None:
                y[k:] = reflejar(reflectores[k], y[k:])
        columnas.append(y)
    return [list(fila) for fila in zip(*columnas)]


def minimos_cuadrados_qr(a, b, tolerancia=1e-12):
    """Solución de mínimos cuadrados y norma del residuo, con la QR de Householder."""
    reflectores, r = qr_householder(a)
    n = len(r)
    escala = max(abs(r[i][i]) for i in range(n))
    if escala == 0 or min(abs(r[i][i]) for i in range(n)) <= tolerancia * escala:
        raise RangoDeficiente("las columnas de A son dependientes")
    y = aplicar_qt(reflectores, b)
    x = [0.0] * n
    for i in reversed(range(n)):
        x[i] = (y[i] - sum(r[i][j] * x[j] for j in range(i + 1, n))) / r[i][i]
    return x, math.sqrt(escalar(y[n:], y[n:]))


def calibrar(temps, medidas, resolver):
    """R0, A y B de la Pt100 con el método de mínimos cuadrados `resolver(a, b) -> coeficientes`."""
    a = [[1.0, t, t * t] for t in temps]
    c0, c1, c2 = resolver(a, medidas)
    return c0, c1 / c0, c2 / c0

funciones = (reflector, reflejar, qr_householder, aplicar_qt, formar_q, minimos_cuadrados_qr,
             calibrar, RangoDeficiente)
print(comprobar(*funciones))  # => todas las pruebas superadas
```

Detalles que merece la pena mirar:

- **El reflector de un vector nulo es `None`.** Una columna que ya es cero por debajo de la diagonal (incluida la diagonal) no necesita reflexión, y calcular **v**/‖**v**‖ dividiría entre cero. Ese caso significa que la columna es dependiente de las anteriores, y `minimos_cuadrados_qr` lo detecta después con el rⱼⱼ = 0.
- **`reflejar` no normaliza v.** Muchas implementaciones guardan **v** con norma 1, o con la primera componente igual a 1 y el factor 2/(**v**ᵀ**v**) aparte (la «τ» de LAPACK). Aquí se recalcula **v**·**v** en cada aplicación, que cuesta m operaciones más por columna; con matrices grandes conviene guardarlo.
- **La Q de m × m es solo para comprobar.** `minimos_cuadrados_qr` nunca la forma: aplica los n reflectores a **b** en unas 4mn operaciones. Formar Q cuesta del orden de 4m²n, y para m = 21 da igual, pero con m grande sería lo más caro de todo.
- **La comparación con Gram-Schmidt es justa a medias.** Gram-Schmidt modificado calcula Qᵀ**b** con su Q, que ha perdido la ortogonalidad; hay una variante estable, que añade **b** como columna extra de A y lee Qᵀ**b** de la última columna de R, y que se acerca mucho a Householder. Las bibliotecas usan Householder igualmente, porque además da la Q completa de m × m y se organiza en bloques que aprovechan la caché (capítulo 4).
- **Los números de la Pt100 son los del capítulo 13**, salvo en las últimas cifras: en un problema bien condicionado, cualquier método estable da el mismo resultado, y el error que importa es el del ruido de las medidas, no el del algoritmo. La QR marca la diferencia cuando el problema está mal planteado (variables sin centrar, polinomios de grado alto, parámetros casi redundantes), que es justo cuando no sabes que lo está.

</details>
