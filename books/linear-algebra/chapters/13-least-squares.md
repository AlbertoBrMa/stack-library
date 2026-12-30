# Mínimos cuadrados

Calibras una sonda Pt100: la metes en un baño a 0 °C, a 10 °C, a 20 °C… hasta 200 °C, y apuntas su resistencia en cada temperatura. Son 21 medidas, y el modelo de la norma IEC 60751 para temperaturas positivas, R(T) = R₀·(1 + A·T + B·T²), tiene tres parámetros. Cada medida es una ecuación lineal en ellos; son 21 ecuaciones con 3 incógnitas y, como cada medida trae su ruido, no hay ningún juego de parámetros que las cumpla todas. ¿Qué parámetros elegir? Los que dejan los errores más pequeños en conjunto, y la forma más útil de medir «en conjunto» es la suma de sus cuadrados.

*Cálculo* resolvió el caso de una recta en el capítulo 22 igualando a cero el gradiente del error, y el caso no lineal en el 26 con Gauss-Newton. Aquí vas a ver lo que hay debajo: que los mínimos cuadrados son una **proyección** (capítulo 12), que las ecuaciones normales salen de la perpendicularidad para cualquier número de parámetros, qué dicen los **residuos** sobre el modelo, y el problema numérico que hace que las bibliotecas no usen las ecuaciones normales: **elevan al cuadrado el número de condición**. Al final calibrarás la Pt100 de referencia, compararás tus coeficientes con los de la norma y medirás una temperatura con ellos. El capítulo 14 resuelve el mismo problema con la herramienta buena, la QR de Householder.

## Sistemas sobredeterminados

Empieza con cuatro puntos que casi están en una recta: en t = 0, 1, 2 y 3 mides y = 1, 2, 4 y 5. La recta y = c₀ + c₁·t tendría que cumplir cuatro ecuaciones:

```text
c₀ + 0·c₁ = 1             | 1  0 |            | 1 |
c₀ + 1·c₁ = 2     A =     | 1  1 |      b =   | 2 |
c₀ + 2·c₁ = 4             | 1  2 |            | 4 |
c₀ + 3·c₁ = 5             | 1  3 |            | 5 |
```

Las dos primeras dan c₀ = 1 y c₁ = 1, y entonces la tercera pediría 3 = 4. No hay solución: con el lenguaje del capítulo 11, A tiene rango 2 y su espacio columna es un plano dentro de R⁴, y **b** no está en ese plano. Es el segundo caso de la tabla de aquel capítulo (más ecuaciones que incógnitas, rango completo por columnas), y es el caso de casi cualquier ajuste de datos reales: el ruido saca a **b** del espacio columna.

Si no hay solución exacta, se busca la mejor aproximada. Cada **x** deja un **residuo** **r** = **b** − A·**x**, el vector de lo que falla cada ecuación, y la solución de **mínimos cuadrados** es la que hace mínima la suma de los cuadrados de los residuos:

‖**b** − A·**x**‖² = r₁² + r₂² + … + rₘ²

¿Por qué cuadrados y no valores absolutos, o el mayor de los errores? Hay tres razones, de peso distinto. La práctica: el cuadrado es derivable y el mínimo sale de un sistema **lineal**; con valores absolutos hay que programar un método iterativo. La geométrica: ‖**b** − A·**x**‖ es la distancia euclídea entre **b** y A·**x**, y minimizarla es buscar el punto de C(A) más cercano a **b**, la proyección del capítulo 12. La estadística: si el ruido de cada medida es gaussiano, independiente y de la misma σ, la solución de mínimos cuadrados es la más verosímil (lo verás en *Probabilidad y procesos aleatorios*). La pega es que el cuadrado da mucho peso a los errores grandes: una sola medida disparatada arrastra todo el ajuste.

## Mínimos cuadrados como proyección

El capítulo 12 ya hizo el trabajo. El punto de C(A) más cercano a **b** es la proyección **p** = A·**x̂**, y el error **b** − A·**x̂** tiene que ser perpendicular a C(A), lo que da las **ecuaciones normales**:

AᵀA·**x̂** = Aᵀ**b**

**Teorema.** Si las columnas de A son independientes, **x̂** = (AᵀA)⁻¹Aᵀ**b** es la única solución de mínimos cuadrados: para cualquier otro **x**, ‖**b** − A·**x**‖ > ‖**b** − A·**x̂**‖.

*Demostración.* Escribe **b** − A·**x** = (**b** − A·**x̂**) + A·(**x̂** − **x**). El primer sumando está en N(Aᵀ) (eso dicen las ecuaciones normales) y el segundo en C(A), así que son perpendiculares (capítulo 12) y, por Pitágoras,

‖**b** − A·**x**‖² = ‖**b** − A·**x̂**‖² + ‖A·(**x̂** − **x**)‖²

El segundo término es positivo salvo si A·(**x̂** − **x**) = **0**, y con columnas independientes eso solo pasa si **x** = **x̂**. ∎

Con los cuatro puntos:

```python
from fractions import Fraction


def escalar(u, v):
    return sum(a * b for a, b in zip(u, v))


def resolver(a, b):
    """A·x = b con eliminación y pivoteo parcial (capítulo 5); vale con float y con Fraction."""
    n = len(a)
    m = [list(fila) + [bi] for fila, bi in zip(a, b)]
    for col in range(n):
        piv = max(range(col, n), key=lambda i: abs(m[i][col]))
        m[col], m[piv] = m[piv], m[col]
        for i in range(col + 1, n):
            f = m[i][col] / m[col][col]
            m[i] = [x - f * y for x, y in zip(m[i], m[col])]
    x = [0] * n
    for i in reversed(range(n)):
        x[i] = (m[i][n] - sum(m[i][j] * x[j] for j in range(i + 1, n))) / m[i][i]
    return x


def minimos_cuadrados(columnas, b):
    """Solución de las ecuaciones normales; A se da por columnas."""
    ata = [[escalar(ci, cj) for cj in columnas] for ci in columnas]
    atb = [escalar(ci, b) for ci in columnas]
    return resolver(ata, atb)


t = [Fraction(k) for k in range(4)]
y = [Fraction(v) for v in (1, 2, 4, 5)]
unos = [Fraction(1)] * 4
c0, c1 = minimos_cuadrados([unos, t], y)
residuos = [yi - (c0 + c1 * ti) for ti, yi in zip(t, y)]
print(c0, c1)  # => 9/10 7/5
print([str(r) for r in residuos])  # => ['1/10', '-3/10', '3/10', '-1/10']
print(sum(residuos), escalar(t, residuos))  # => 0 0
```

La recta es y = 0,9 + 1,4·t, y los residuos, (0,1; −0,3; 0,3; −0,1). La última línea comprueba la perpendicularidad: el residuo es ortogonal a las dos columnas de A. Que sea ortogonal a la columna de unos significa que **los residuos suman cero**: la recta pasa por el centro de los datos, tantos errores por arriba como por abajo. Que sea ortogonal a la columna de t significa que no queda ninguna tendencia lineal en los residuos: si la hubiera, inclinar un poco más la recta la reduciría.

![Gráfica con los ejes t, de 0 a 3, e y, de 0 a 6. Cuatro puntos negros de datos en (0, 1), (1, 2), (2, 4) y (3, 5), y la recta de mínimos cuadrados y = 0,9 + 1,4·t, en azul, que no pasa por ninguno. De cada punto baja o sube un segmento vertical amarillo hasta la recta: son los residuos, de 0,1, −0,3, 0,3 y −0,1, rotulados junto a cada segmento. Los puntos primero y tercero quedan por encima de la recta y los otros dos, por debajo.](figures/13-line-fit.svg "La recta de mínimos cuadrados hace mínima la suma de los cuadrados de los segmentos amarillos")

Fíjate en qué se mide: distancias **verticales**, en la dirección de y, no la distancia perpendicular de cada punto a la recta. Es lo correcto cuando el error está en y (la resistencia medida) y la variable t se conoce bien (la temperatura del baño, medida con un termómetro patrón). Si las dos tienen error, el problema es otro, los mínimos cuadrados **totales**, y se resuelve con la SVD (capítulo 20).

## Las ecuaciones normales por dentro

Para la recta, AᵀA y Aᵀ**b** son sumas que el capítulo 22 de *Cálculo* ya escribió a mano:

```text
       | m     Σtᵢ  |           | Σyᵢ    |
AᵀA =  | Σtᵢ   Σtᵢ² |    Aᵀb =  | Σtᵢyᵢ  |
```

Con un polinomio de grado d, las columnas de A son 1, t, t², …, tᵈ evaluadas en los datos (una matriz de **Vandermonde** de m × (d + 1), como la del capítulo 10 pero con más filas que columnas), y el elemento (i, j) de AᵀA es Σtₖ^(i+j). Con un modelo cualquiera **lineal en sus parámetros**, como y = c₁·f₁(t) + … + cₙ·fₙ(t) (por ejemplo, y = c₁ + c₂·sin t + c₃·e^(−t)), las columnas de A son las funciones evaluadas en los datos, y todo lo anterior vale tal cual. «Lineal» se refiere a los parámetros, no a t: una parábola es un modelo lineal; V·(1 − e^(−t/τ)), el del capítulo 26 de *Cálculo*, no lo es en τ.

El coste, contado como en el capítulo 5: formar AᵀA son n² productos escalares de m términos, unas 2m·n² operaciones (la mitad, m·n², aprovechando que es simétrica); Aᵀ**b**, 2m·n; resolver el sistema de n × n, unas n³/3 con Cholesky (capítulo 6), porque AᵀA es simétrica y definida positiva cuando las columnas son independientes. Con m mucho mayor que n, manda m·n²: el coste crece con el número de medidas de forma lineal. Es barato, y por eso las ecuaciones normales son tentadoras. El problema está en otra parte.

## La Pt100 de referencia

La norma IEC 60751 da para el platino industrial, entre 0 y 850 °C, R(T) = R₀·(1 + A·T + B·T²), con R₀ = 100 Ω para una Pt100, A = 3,9083·10⁻³ °C⁻¹ y B = −5,775·10⁻⁷ °C⁻². (Por debajo de 0 °C añade un término C·(T − 100)·T³, con C = −4,183·10⁻¹² °C⁻⁴, que aquí no hace falta.) Una sonda concreta se aparta un poco de esos valores, y calibrarla es medir los suyos. Las medidas de este capítulo y del siguiente son sintéticas: 21 temperaturas de 0 a 200 °C, cada 10 °C, con la resistencia de la norma más un ruido gaussiano de σ = 0,05 Ω, generado siempre del mismo modo:

```python
import math
import random

R0_IEC, A_IEC, B_IEC = 100.0, 3.9083e-3, -5.775e-7
temps = [10.0 * k for k in range(21)]
azar = random.Random(2026)
medidas = [R0_IEC * (1 + A_IEC * t + B_IEC * t * t) + azar.gauss(0, 0.05) for t in temps]
print(round(medidas[0], 4), round(medidas[10], 4), round(medidas[20], 4))  # => 100.0433 138.4951 175.8261
```

El modelo no es lineal en (R₀, A, B), porque R₀ multiplica a los otros dos, pero sí lo es en c₀ = R₀, c₁ = R₀·A y c₂ = R₀·B: R = c₀ + c₁·T + c₂·T². Se ajustan los c y se deshace el cambio: R₀ = c₀, A = c₁/c₀, B = c₂/c₀.

```python
columnas = [[1.0] * 21, temps, [t * t for t in temps]]
c0, c1, c2 = minimos_cuadrados(columnas, medidas)
r0, a, b = c0, c1 / c0, c2 / c0
print(round(r0, 4), round(a * 1e3, 6), round(b * 1e7, 4))  # => 100.0093 3.901774 -5.4469
print(round(100 * (a - A_IEC) / A_IEC, 2), round(100 * (b - B_IEC) / B_IEC, 1))  # => -0.17 -5.7
```

R₀ sale 100,0093 Ω, A se aparta un 0,17 % del de la norma y B, un 5,7 %. ¿Es mucho o poco? Depende de cuánto pueden variar los coeficientes con este ruido, y eso también lo da el álgebra. Si el ruido de cada medida tiene desviación típica σ, la de cada coeficiente es σ·√(elemento de la diagonal de (AᵀA)⁻¹) (la deducción es de estadística y está en *Probabilidad y procesos aleatorios*; el capítulo 26 de *Cálculo* la usó con la propagación de errores). σ se estima con los propios residuos, s = √(Σrᵢ²/(m − n)), dividiendo por m − n = 18 y no por 21 porque tres grados de libertad se los han quedado los parámetros:

```python
def residuos_de(coef, columnas, b):
    return [bi - sum(c * col[i] for c, col in zip(coef, columnas)) for i, bi in enumerate(b)]


res = residuos_de((c0, c1, c2), columnas, medidas)
s = math.sqrt(sum(r * r for r in res) / (21 - 3))
ata = [[escalar(ci, cj) for cj in columnas] for ci in columnas]
inversa = [resolver(ata, [float(i == j) for i in range(3)]) for j in range(3)]
sigma = [s * math.sqrt(inversa[k][k]) for k in range(3)]
print(round(s, 4), round(max(abs(r) for r in res), 4))  # => 0.0544 0.0972
print(round(sigma[0], 4), round(sigma[1] * 1e4, 2), round(sigma[2] * 1e6, 2))  # => 0.0325 7.52 3.63


def sigma_cociente(k):
    """Desviación típica de c_k/c_0, con la correlación entre c_0 y c_k (propagación lineal)."""
    q = (c1, c2)[k - 1] / c0
    var = (inversa[k][k] - 2 * q * inversa[0][k] + q * q * inversa[0][0]) * s * s / (c0 * c0)
    return math.sqrt(var)


print(round(inversa[0][1] / math.sqrt(inversa[0][0] * inversa[1][1]), 2))  # => -0.84
print(f"{sigma_cociente(1):.2e}", round(sigma_cociente(2) * 1e7, 3))  # => 8.61e-06 0.364
```

El ruido estimado, s = 0,054 Ω, es parecido a los 0,05 Ω con que se generaron los datos. R₀ es directamente c₀, con 0,032 Ω de incertidumbre. A y B, en cambio, son cocientes, c₁/c₀ y c₂/c₀, y no basta con dividir la incertidumbre de c₁ entre c₀: c₀ y c₁ están correlacionados (−0,84, de los elementos de fuera de la diagonal de (AᵀA)⁻¹; si la recta sube un poco en el origen, tiende a bajar en pendiente), y eso hay que propagarlo. Con la derivada de un cociente y esa correlación, las incertidumbres son 8,6·10⁻⁶ °C⁻¹ en A y 0,36·10⁻⁷ °C⁻² en B; sin la correlación, A habría salido un 14 % más precisa de lo que es (el capítulo 15 de *Probabilidad y procesos aleatorios* lo comprueba simulando miles de calibraciones). Las diferencias con la norma (0,009 Ω, 6,5·10⁻⁶ y 0,33·10⁻⁷) están todas dentro de una desviación típica: el ajuste es compatible con la norma. B se determina mal (su incertidumbre es un 6 % de su valor) porque la curvatura de una Pt100 es pequeña entre 0 y 200 °C: para medirla mejor habría que llegar a temperaturas más altas.

### Lo que dicen los residuos

Los residuos de un buen ajuste parecen ruido: sin forma, del tamaño esperado, a un lado y a otro de cero. Si tienen forma, el modelo se ha dejado algo. Ajusta solo una recta a los mismos datos:

```python
recta = minimos_cuadrados(columnas[:2], medidas)
res_recta = residuos_de(recta, columnas[:2], medidas)
print([round(res_recta[k], 3) for k in (0, 5, 10, 15, 20)])  # => [-0.311, 0.098, 0.209, 0.142, -0.392]
```

Negativos en los extremos y positivos en el centro: una parábola, la curvatura que la recta no puede seguir. Sus residuos llegan a 0,39 Ω, ocho veces el ruido, y todos los del centro tienen el mismo signo. Mirar los residuos (dibujarlos frente a la variable) es la comprobación más útil de un ajuste, mucho más que cualquier número resumen.

![Dos gráficas, una encima de otra, de los residuos de la calibración de la Pt100 frente a la temperatura, de 0 a 200 °C, con una línea discontinua en residuo cero y una banda azul claro de ±0,05 Ω que marca el ruido de las medidas. Arriba, con el título «recta: los residuos tienen forma», los residuos del ajuste de una recta: 21 puntos que forman una parábola invertida, de unos −0,31 Ω a 0 °C, suben hasta unos +0,21 Ω a 100 °C y bajan a −0,39 Ω a 200 °C. Abajo, con la misma escala vertical, de −0,4 a 0,4 Ω, y el título «segundo grado: los residuos son ruido», los residuos del ajuste de segundo grado: 21 puntos repartidos sin forma alrededor de cero, todos entre −0,1 y +0,1 Ω, la mayoría dentro de la banda del ruido.](figures/13-pt100-residuals.svg "Residuos de la Pt100: con una recta tienen forma de parábola; con el modelo de segundo grado son ruido")

## Las ecuaciones normales elevan al cuadrado el condicionamiento

Hasta aquí, las ecuaciones normales han funcionado bien. Ahora, el problema. El capítulo 8 mide lo sensible que es un sistema con el número de condición κ: un error relativo de ε en los datos puede convertirse en uno de κ·ε en la solución. Para un problema de mínimos cuadrados, la sensibilidad la mide κ(A) (definido con la SVD, capítulo 20, como el cociente entre el mayor y el menor valor singular). Y la matriz que resuelven las ecuaciones normales es AᵀA, que tiene

κ(AᵀA) = κ(A)²

(en la norma 2; el capítulo 20 lo demuestra en una línea). Un problema con κ(A) = 10⁶, que con un buen algoritmo pierde unas 6 de las 16 cifras de un `float`, pierde 12 por el camino de las ecuaciones normales. Y uno con κ(A) = 10⁸ lo pierde todo.

El ejemplo extremo es el de Läuchli, que el capítulo 12 usó contra Gram-Schmidt clásico. Con ε = 10⁻⁸,

```text
    | 1  1 |                  | 1 + ε²    1     |
A = | ε  0 |         AᵀA =    |   1     1 + ε²  |
    | 0  ε |
```

A tiene columnas claramente independientes, y κ(A) = √(2 + ε²)/ε ≈ 1,4·10⁸: es un problema delicado pero resoluble. AᵀA, en cambio, tiene κ = (2 + ε²)/ε² ≈ 2·10¹⁶, y peor aún, en coma flotante 1 + ε² = 1 + 10⁻¹⁶ se redondea a 1: la matriz que se forma es [[1, 1], [1, 1]], **exactamente singular**. La información que distinguía las dos columnas, el ε, estaba en A y se ha perdido al formar AᵀA, antes de empezar a resolver.

```python
eps = 1e-8
lauchli = [[1.0, eps, 0.0], [1.0, 0.0, eps]]
b_l = [2.0, eps, eps]
ata_l = [[escalar(ci, cj) for cj in lauchli] for ci in lauchli]
print(ata_l)  # => [[1.0, 1.0], [1.0, 1.0]]
try:
    minimos_cuadrados(lauchli, b_l)
except ZeroDivisionError:
    print("AᵀA es singular en coma flotante")  # => AᵀA es singular en coma flotante
exacta = minimos_cuadrados([[Fraction(x) for x in col] for col in lauchli], [Fraction(x) for x in b_l])
print([float(x) for x in exacta])  # => [1.0, 1.0]
```

Con fracciones exactas sobre los mismos números, la solución es (1, 1), que es la evidente: **b** = (2, ε, ε) es exactamente la suma de las dos columnas. El capítulo 14 la obtendrá en coma flotante, sin fracciones, con la QR.

### Con la Pt100

La Pt100 no es tan dramática, pero el efecto se ve si se elige mal la variable. Muchos programas ajustan en kelvin, y muchos ajustes usan polinomios de grado alto «por si acaso». Mide el error relativo de los coeficientes calculados con las ecuaciones normales en `float`, comparándolos con la solución exacta del mismo problema (las ecuaciones normales resueltas con fracciones, que dan la solución de mínimos cuadrados exacta para esos datos):

```python
def error_normales(tt, grado):
    cols = [[x ** k for x in tt] for k in range(grado + 1)]
    aprox = minimos_cuadrados(cols, medidas)
    exacta = minimos_cuadrados([[Fraction(x) for x in col] for col in cols],
                               [Fraction(x) for x in medidas])
    return max(abs((Fraction(a) - e) / e) for a, e in zip(aprox, exacta))


kelvin = [t + 273.15 for t in temps]
for grado in (2, 3, 4, 5):
    print(grado, f"{float(error_normales(temps, grado)):.0e}", f"{float(error_normales(kelvin, grado)):.0e}")
```

```text
2 6e-14 1e-12
3 3e-11 1e-09
4 1e-12 7e-08
5 5e-10 1e-05
```

Con la temperatura en grados Celsius y grado 2, el error es de 6·10⁻¹⁴: unas pocas centenas de épsilon, irrelevante frente a la incertidumbre de 0,2 % que pone el ruido. En kelvin, con grado 5, los coeficientes salen con un error relativo de 10⁻⁵: diez cifras perdidas. Las columnas 1, T, T², …, T⁵ con T entre 273 y 473 son casi paralelas (todas crecen casi igual en ese intervalo), A está muy mal condicionada, y AᵀA lo está con el cuadrado.

La cura más barata es cambiar de variable: **centrar y escalar**. Con x = (T − 100)/100, que va de −1 a 1, las columnas 1, x, x², … son mucho menos parecidas entre sí:

```python
centrada = [(t - 100) / 100 for t in temps]
print(f"{float(error_normales(centrada, 5)):.0e}")  # => 2e-12
```

El mismo polinomio de grado 5, escrito en otra variable, se resuelve con un error de 2·10⁻¹², siete órdenes de magnitud menos que en kelvin. El problema estaba en la **representación** (la base de polinomios 1, T, T², … en un intervalo lejos del cero), no en los datos; es la idea del ejercicio 2 del capítulo 12, donde Gram-Schmidt fabricaba polinomios ortogonales. Pero no siempre hay un cambio de variable tan claro, y la solución general es no formar AᵀA: factorizar A = QR con matrices ortogonales, que no alteran κ, y resolver R·**x̂** = Qᵀ**b**, con κ(R) = κ(A). Es el proyecto del capítulo 14.

## El caso no lineal, en una línea

El modelo de la carga de un condensador, V·(1 − e^(−t/τ)), no es lineal en τ, y el capítulo 26 de *Cálculo* lo ajustó con **Gauss-Newton**: en cada paso, linealizar el modelo alrededor de los parámetros actuales con el jacobiano J (capítulo 23 de *Cálculo*) y resolver un problema de mínimos cuadrados **lineal** para la corrección, JᵀJ·Δ = Jᵀ**r**. Son las ecuaciones normales de este capítulo con J en el papel de A, y heredan su problema: si J está mal condicionado (parámetros casi redundantes, como V y τ cuando las medidas no llegan a la zona plana de la curva), formar JᵀJ lo empeora. Los programas de ajuste serios (Levenberg-Marquardt en MINPACK, el que hay detrás de `scipy.optimize.least_squares` en su modo `lm`) resuelven cada paso con una QR, no con JᵀJ.

## Con el ordenador

Con la sonda calibrada, la usas: el circuito de medida lee 150,00 Ω. ¿Qué temperatura es? Hay que despejar T de c₀ + c₁·T + c₂·T² = R, una ecuación de segundo grado: T = (−c₁ + √(c₁² − 4·c₂·(c₀ − R)))/(2·c₂), con el signo que da la raíz entre 0 y 850 °C (la otra está por encima de 3000 °C, fuera del modelo).

```python
def temperatura(r, c0, c1, c2):
    return (-c1 + math.sqrt(c1 * c1 - 4 * c2 * (c0 - r))) / (2 * c2)


t_cal = temperatura(150.0, c0, c1, c2)
t_iec = temperatura(150.0, R0_IEC, R0_IEC * A_IEC, R0_IEC * B_IEC)
print(round(t_cal, 3), round(t_iec, 3), round(t_cal - t_iec, 3))  # => 130.488 130.447 0.041
```

La calibración da 130,488 °C y la curva de la norma, 130,447 °C. Aquí sabes que la sonda cumple exactamente la norma (los datos se generaron así), de modo que los 0,041 °C de diferencia son el error de calibración que ha dejado el ruido. ¿Es razonable? La incertidumbre de la resistencia que predice el modelo en un punto T es σ_R(T) = s·√(**g**ᵀ(AᵀA)⁻¹**g**), con **g** = (1, T, T²): la misma fórmula de las incertidumbres de los coeficientes, pero en la dirección de esa combinación. Dividida por la pendiente de la curva, c₁ + 2·c₂·T (unos 0,376 Ω/°C a 130 °C), se convierte en grados:

```python
def incertidumbre_t(t):
    g = [1.0, t, t * t]
    var_r = s * s * sum(g[i] * inversa[j][i] * g[j] for i in range(3) for j in range(3))
    return math.sqrt(var_r) / (c1 + 2 * c2 * t)


print([round(incertidumbre_t(t), 3) for t in (0.0, 100.0, 130.0, 200.0)])  # => [0.083, 0.047, 0.044, 0.088]
```

A 130 °C, la calibración deja una incertidumbre de 0,044 °C, y el error real, 0,041 °C, es de ese tamaño: el ajuste se ha comportado como dice la teoría. La incertidumbre es menor en la zona central (0,044–0,047 °C entre 100 y 130 °C), crece hacia los extremos (0,083 °C a 0 °C y 0,088 °C a 200 °C), y fuera de ellos crecería deprisa: **extrapolar** un ajuste fuera del rango de calibración es pedirle lo que no ha medido. Para mejorar, hay que tomar más medidas (la incertidumbre baja como 1/√m) o reducir el ruido, no subir el grado del polinomio.

## Resumen

- Un sistema A·**x** = **b** con más ecuaciones que incógnitas casi nunca tiene solución. La de **mínimos cuadrados** hace mínima ‖**b** − A·**x**‖², la suma de los cuadrados de los **residuos**.
- Es una **proyección**: A·**x̂** es el punto de C(A) más cercano a **b**, el residuo es perpendicular a C(A) y eso da las **ecuaciones normales** AᵀA·**x̂** = Aᵀ**b**. Con columnas independientes la solución es única (Pitágoras).
- Con una columna de unos, los residuos suman cero; con la columna de t, no les queda tendencia lineal. «Lineal» en los mínimos cuadrados lineales se refiere a los parámetros: un polinomio es un modelo lineal.
- La Pt100 de referencia se ajusta en c₀ = R₀, c₁ = R₀·A, c₂ = R₀·B. La incertidumbre de cada coeficiente es s·√((AᵀA)⁻¹ₖₖ), con s = √(Σr²/(m − n)), y los coeficientes ajustados coinciden con los de la IEC 60751 dentro de ella.
- Los **residuos** de un buen ajuste parecen ruido; si tienen forma (la parábola de una recta ajustada a la Pt100), el modelo se ha dejado algo.
- Las ecuaciones normales cuestan unas m·n² operaciones, pero **κ(AᵀA) = κ(A)²**: con Läuchli, AᵀA sale exactamente singular en coma flotante; con la Pt100 en kelvin y grado 5, se pierden diez cifras. Centrar y escalar la variable lo arregla en ese caso; la solución general es la QR (capítulo 14).
- Gauss-Newton (capítulo 26 de *Cálculo*) resuelve un problema de mínimos cuadrados lineal en cada paso, con los mismos riesgos numéricos.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Ajustas una constante, y = c, a unas medidas y₁, …, yₘ por mínimos cuadrados. ¿Qué valor sale para c? ¿Y si ajustas una recta que pasa por el origen, y = c·t?</summary>

Con y = c, A es una columna de unos. AᵀA = m y Aᵀ**b** = Σyᵢ, así que c = (Σyᵢ)/m: **la media**. La media es la solución de mínimos cuadrados del problema «resumir unos datos en un número», y por eso es tan sensible a los valores atípicos (un error grande cuenta al cuadrado). Si se minimiza la suma de los valores absolutos en lugar de los cuadrados, sale la **mediana**, que es mucho más robusta.

Con y = c·t, A es la columna de los tᵢ: c = (Σtᵢyᵢ)/(Σtᵢ²). Es la proyección de **b** sobre la recta de **t** del capítulo 12, (**t**·**b**)/(**t**·**t**). Ojo: forzar la recta por el origen solo tiene sentido si el modelo físico lo exige (una resistencia ideal, V = R·I). Si no, los residuos ya no suman cero y el ajuste se tuerce para compensar el término independiente que falta.
</details>

<details class="ej" markdown="1">
<summary>2. Ajusta y = c₀ + c₁·t + c₂·t² a los puntos (−1, 2), (0, 1), (1, 2), (2, 5), (3, 9) con fracciones exactas. Comprueba que el residuo es perpendicular a las tres columnas y calcula la suma de los cuadrados de los residuos.</summary>

```python
tt = [Fraction(v) for v in (-1, 0, 1, 2, 3)]
yy = [Fraction(v) for v in (2, 1, 2, 5, 9)]
cols = [[Fraction(1)] * 5, tt, [x * x for x in tt]]
coef = minimos_cuadrados(cols, yy)
r = residuos_de(coef, cols, yy)
print([str(c) for c in coef])  # => ['8/7', '3/35', '6/7']
print([escalar(col, r) for col in cols], sum(x * x for x in r))  # => [Fraction(0, 1), Fraction(0, 1), Fraction(0, 1)] 4/35
```

La parábola es y = 8/7 + (3/35)·t + (6/7)·t², unos 1,143 + 0,086·t + 0,857·t². Los tres productos escalares del residuo con las columnas son exactamente cero: el residuo está en N(Aᵀ), como exigen las ecuaciones normales. La suma de los cuadrados de los residuos es 4/35 ≈ 0,114.

Puedes comprobar que es un mínimo moviendo un coeficiente: con c₂ = 0,9 en lugar de 6/7, y los otros dos iguales, la suma sale mayor (prueba con `residuos_de`). Y el teorema de la sección de la proyección dice cuánto mayor: exactamente ‖A·Δ**c**‖², con Δ**c** el cambio en los coeficientes.
</details>

<details class="ej" markdown="1">
<summary>3. Un registrador mide la descarga de una batería cada minuto durante una hora y quieres la tensión en circuito abierto (el término independiente) y la pendiente. A mitad de la prueba, el registrador mete una lectura errónea de 0 V. ¿Qué le pasa al ajuste? ¿Cómo lo detectarías y qué harías?</summary>

Con 61 medidas de unos 12 V y una de 0 V, el residuo de esa medida sería de unos 12 V si la recta la ignorase, y su cuadrado, 144 V², pesa más que todos los demás juntos (con un ruido de, digamos, 10 mV, los otros 60 cuadrados suman 60·10⁻⁴ = 0,006 V²). Los mínimos cuadrados reparten el daño: bajan la recta entera, unos 12/61 ≈ 0,2 V en su centro, y como el error está a mitad de la prueba casi no cambian la pendiente (si estuviera en un extremo, también la torcería). El resultado está mal en todos los puntos, no solo en uno.

Se detecta mirando los **residuos**: el de la lectura errónea es enorme comparado con la s estimada, y los demás tienen todos el mismo signo, desplazados por igual (otro aviso de que algo los empuja). Una regla práctica es marcar los residuos de más de 3 o 4 veces s, quitar esas medidas si hay una razón física para hacerlo (un fallo del registrador, aquí evidente) y volver a ajustar. Lo que no se debe hacer es quitar medidas solo porque estropean el ajuste, sin una causa. Cuando los valores atípicos son frecuentes, hay ajustes **robustos** que pesan menos los residuos grandes (minimizar Σ|rᵢ|, o los mínimos cuadrados con pesos que se recalculan en cada iteración), que se resuelven con varios mínimos cuadrados ponderados seguidos.
</details>
