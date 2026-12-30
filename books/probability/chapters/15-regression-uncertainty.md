# Regresión con incertidumbre

El capítulo 13 de *Álgebra lineal* calibró una Pt100 con mínimos cuadrados: 21 medidas de 0 a 200 °C, un polinomio de segundo grado y unos coeficientes, R₀ = 100,0093 Ω, A = 3,901774·10⁻³ °C⁻¹ y B = −5,4469·10⁻⁷ °C⁻². También dio sus incertidumbres, con una fórmula, σ·√((AᵀA)⁻¹)ₖₖ, cuya deducción dejó para este libro. Y el capítulo 26 de *Cálculo* usó la misma fórmula, con el jacobiano en lugar de A, para la constante de tiempo de un RC. Esas fórmulas responden a preguntas que aparecen en cuanto un ajuste sale del laboratorio: ¿cuánto me puedo fiar de cada coeficiente?, ¿hace falta de verdad el término cuadrático?, ¿qué temperatura corresponde a una lectura y con qué margen?, ¿la próxima medida caerá cerca de la curva?

En este capítulo vas a deducir la **matriz de covarianza de los parámetros**, comprobarla repitiendo la calibración dos mil veces, convertir las incertidumbres en **intervalos** con la t de Student, **contrastar** si el término cuadrático (o uno cúbico) hace falta, y distinguir las **bandas de confianza** de las **de predicción**. Después, dos trampas que ningún número del ajuste avisa: la **regresión hacia la media** y los **errores en la variable x**. Al final, la temperatura de una lectura con toda su incertidumbre.

## El modelo y sus hipótesis

Un ajuste lineal (lineal en los parámetros, aunque el polinomio sea de segundo grado) supone que cada medida es

yᵢ = θ₀·a₀(xᵢ) + θ₁·a₁(xᵢ) + … + εᵢ

o, en forma matricial, **y** = A·**θ** + **ε**, con A la matriz de m filas (las medidas) y n columnas (las funciones a_k evaluadas en cada xᵢ: 1, T y T² para la Pt100). Lo que se sabe de los errores εᵢ es lo que hace del ajuste un problema estadístico, y cada resultado de este capítulo depende de alguna de estas hipótesis:

1. **El modelo es correcto**: la relación verdadera es de esa forma, y lo único que falta es el ruido.
2. Los errores tienen **media cero**: no hay un error sistemático que el modelo no recoja.
3. Tienen **la misma varianza** σ² en todas las medidas (homocedasticidad).
4. Son **incorrelados** entre sí.
5. Las **xᵢ se conocen sin error**: todo el ruido está en y.
6. Para los intervalos y los contrastes exactos, además, son **normales**.

Con las cinco primeras, el estimador de mínimos cuadrados es el mejor de los insesgados que son lineales en **y** (es el teorema de Gauss-Markov, que no demuestro aquí). Con la sexta, coincide con el de máxima verosimilitud del capítulo 12: maximizar el producto de densidades normales es minimizar la suma de cuadrados del exponente. Primero, los datos y el ajuste de la Pt100 exactamente como en *Álgebra lineal*:

```python
import math
import random
from statistics import fmean, stdev

R0_IEC, A_IEC, B_IEC, SIGMA = 100.0, 3.9083e-3, -5.775e-7, 0.05
temps = [10.0 * k for k in range(21)]


def iec(t):
    return R0_IEC * (1 + A_IEC * t + B_IEC * t * t)


azar = random.Random(2026)
medidas = [iec(t) + azar.gauss(0, SIGMA) for t in temps]


def escalar(u, v):
    return sum(a * b for a, b in zip(u, v))


def resolver(m, b):
    """M·x = b por eliminación de Gauss con pivoteo parcial."""
    n = len(m)
    a = [list(fila) + [bi] for fila, bi in zip(m, b)]
    for col in range(n):
        piv = max(range(col, n), key=lambda i: abs(a[i][col]))
        a[col], a[piv] = a[piv], a[col]
        for i in range(col + 1, n):
            f = a[i][col] / a[col][col]
            a[i] = [x - f * y for x, y in zip(a[i], a[col])]
    x = [0.0] * n
    for i in reversed(range(n)):
        x[i] = (a[i][n] - sum(a[i][j] * x[j] for j in range(i + 1, n))) / a[i][i]
    return x


def ajuste(xs, ys, grado):
    """Coeficientes, residuos y (AᵀA)⁻¹ del polinomio de mínimos cuadrados de ese grado."""
    columnas = [[x**k for x in xs] for k in range(grado + 1)]
    ata = [[escalar(ci, cj) for cj in columnas] for ci in columnas]
    coef = resolver(ata, [escalar(c, ys) for c in columnas])
    inversa = [resolver(ata, [float(i == j) for i in range(grado + 1)]) for j in range(grado + 1)]
    residuos = [y - sum(c * x**k for k, c in enumerate(coef)) for x, y in zip(xs, ys)]
    return coef, residuos, inversa


coef, res, inv = ajuste(temps, medidas, 2)
c0, c1, c2 = coef
print(round(c0, 4), round(c1 / c0 * 1e3, 6), round(c2 / c0 * 1e7, 4))  # => 100.0093 3.901774 -5.4469
```

(La inversa de AᵀA se calcula resolviendo AᵀA·**x** = **e**ⱼ para cada columna de la identidad. Con tres parámetros no importa; *Álgebra lineal* explica en su capítulo 13 por qué, con modelos mal condicionados, conviene la QR.)

## La matriz de covarianza de los parámetros

La solución de mínimos cuadrados es **θ̂** = (AᵀA)⁻¹Aᵀ**y**: una matriz fija, M = (AᵀA)⁻¹Aᵀ, por el vector de medidas. Sustituye **y** = A·**θ** + **ε**:

**θ̂** = M·A·**θ** + M·**ε** = **θ** + M·**ε**

porque M·A = (AᵀA)⁻¹AᵀA = I. Toda la aleatoriedad de los parámetros estimados es M·**ε**, una combinación lineal de los errores. De ahí salen dos resultados.

**Insesgado.** E[**θ̂**] = **θ** + M·E[**ε**] = **θ**, con la hipótesis 2.

**Covarianza.** La matriz de covarianza de un vector aleatorio **u** es Cov(**u**) = E[(**u** − E**u**)(**u** − E**u**)ᵀ], con las varianzas en la diagonal y las covarianzas fuera (capítulo 8). Para **u** = M·**ε**:

Cov(**θ̂**) = E[M·**ε**·**ε**ᵀ·Mᵀ] = M·E[**ε**·**ε**ᵀ]·Mᵀ = M·(σ²·I)·Mᵀ = σ²·(AᵀA)⁻¹AᵀA(AᵀA)⁻¹ = σ²·(AᵀA)⁻¹

E[**ε**·**ε**ᵀ] = σ²·I es exactamente lo que dicen las hipótesis 3 y 4: varianzas iguales en la diagonal y covarianzas nulas fuera. Es la propagación de errores del capítulo 9 en forma matricial, y aquí es exacta porque θ̂ es lineal en las medidas; en el caso no lineal del capítulo 26 de *Cálculo*, el jacobiano hace el papel de A y el resultado es una aproximación.

Falta σ, que no conoces. Se estima con los residuos, s² = Σrᵢ²/(m − n), y la razón de dividir por m − n es la misma que la del n − 1 del capítulo 12: los residuos son la parte de **y** perpendicular a las columnas de A (capítulo 12 de *Álgebra lineal*), un subespacio de dimensión m − n, y la suma de sus cuadrados tiene esperanza (m − n)·σ². (La demostración usa que el residuo es (I − P)·**ε**, con P la proyección, y que E[**ε**ᵀ(I − P)**ε**] = σ²·traza(I − P) = σ²·(m − n); es la del capítulo 12 con el centro de los datos sustituido por el subespacio de las columnas.)

```python
m, n_par = len(temps), 3
s = math.sqrt(sum(r * r for r in res) / (m - n_par))
err = [s * math.sqrt(inv[k][k]) for k in range(3)]
corr = [[inv[i][j] / math.sqrt(inv[i][i] * inv[j][j]) for j in range(3)] for i in range(3)]
print(round(s, 4), round(err[0], 4), f"{err[1] / c0:.2e}", f"{err[2] / c0:.2e}")  # => 0.0544 0.0325 7.52e-06 3.63e-08
print([round(corr[0][1], 3), round(corr[0][2], 3), round(corr[1][2], 3)])  # => [-0.841, 0.708, -0.965]
```

Las incertidumbres de c₀, c₁ y c₂ son las de *Álgebra lineal*, que también propagó la correlación entre c₀ y c₁ al pasar a A y B; la sección siguiente explica por qué hace falta y lo comprueba simulando. Lo nuevo son las **correlaciones** de la matriz: la de c₁ y c₂ es −0,965. Sus errores están casi atados: si el ruido inclina el ajuste hacia una pendiente mayor, lo compensa con más curvatura negativa, porque entre 0 y 200 °C las funciones T y T² se parecen mucho. Tratar las incertidumbres como independientes (sumarlas en cuadratura, por ejemplo, al calcular una temperatura) daría un resultado muy equivocado; la sección «Con el ordenador» usa la matriz entera.

¿Funciona de verdad? La fórmula promete lo que verías si repitieras la calibración muchas veces con ruido nuevo. Repítela dos mil veces (con su propia semilla, 2027, para que la figura dibuje las mismas):

```python
repite = random.Random(2027)
ajustes, s2s = [], []
for _ in range(2000):
    ys = [iec(t) + repite.gauss(0, SIGMA) for t in temps]
    cf, rs, _ = ajuste(temps, ys, 2)
    ajustes.append(cf)
    s2s.append(sum(r * r for r in rs) / (m - n_par))
for k in range(3):
    columna = [cf[k] for cf in ajustes]
    teorico = SIGMA * math.sqrt(inv[k][k])
    print(k, round(stdev(columna) / teorico, 3), round((fmean(columna) - [100.0, 100 * A_IEC, 100 * B_IEC][k]) / teorico, 2))
print(round(fmean(s2s) / SIGMA**2, 3))  # => 0.991
```

```text
0 0.997 0.03
1 0.991 -0.04
2 0.998 0.05
```

Las desviaciones típicas de los coeficientes en las dos mil calibraciones coinciden con σ·√((AᵀA)⁻¹)ₖₖ con un error menor del 1 % (lo que permite una simulación de dos mil: √(1/(2·2000)) ≈ 1,6 %), las medias están a cinco centésimas de error típico o menos de los valores verdaderos (insesgado) y la media de s² es σ² (un 0,9 % abajo, también dentro del error de la simulación).

## Intervalos para los parámetros

Con errores normales, cada coeficiente estimado es normal (combinación lineal de normales), y el cociente (θ̂ₖ − θₖ)/(s·√((AᵀA)⁻¹)ₖₖ) sigue una t de Student con m − n grados de libertad, por la misma razón que en el capítulo 13: s es independiente de **θ̂** y s²·(m − n)/σ² es una χ² con m − n grados de libertad. El intervalo del 95 % de cada coeficiente es

θ̂ₖ ± t(0,975; m − n)·s·√((AᵀA)⁻¹)ₖₖ

Con 18 grados de libertad, t = 2,101 (con el `t_cuantil` del capítulo 13, que copio). A y B no son coeficientes del ajuste, sino cocientes, c₁/c₀ y c₂/c₀, y su incertidumbre se calcula con el método delta del capítulo 9: el gradiente de A respecto a (c₀, c₁, c₂) es **g** = (−c₁/c₀², 1/c₀, 0), y su varianza, s²·**g**ᵀ(AᵀA)⁻¹**g** (la misma cuenta que la de cualquier combinación lineal de los parámetros). Dividir la incertidumbre de c₁ entre c₀, como hizo *Álgebra lineal*, es despreciar el error de c₀. Parece razonable, porque el error relativo de c₀ es seis veces menor que el de c₁, pero los dos están correlados (−0,84), y la correlación pesa:

```python
def t_densidad(t, nu):
    c = math.exp(math.lgamma((nu + 1) / 2) - math.lgamma(nu / 2)) / math.sqrt(nu * math.pi)
    return c * (1 + t * t / nu) ** (-(nu + 1) / 2)


def t_distribucion(t, nu, pasos=2000):
    if t < 0:
        return 1 - t_distribucion(-t, nu, pasos)
    h = t / pasos
    suma = t_densidad(0, nu) + t_densidad(t, nu)
    suma += sum((4 if k % 2 else 2) * t_densidad(k * h, nu) for k in range(1, pasos))
    return 0.5 + suma * h / 3


def t_cuantil(p, nu):
    a, b = 0.0, 100.0
    for _ in range(60):
        mid = (a + b) / 2
        a, b = (mid, b) if t_distribucion(mid, nu) < p else (a, mid)
    return (a + b) / 2


t18 = t_cuantil(0.975, m - n_par)


def gradiente_cociente(k):
    """Gradiente de c_k/c0 respecto a (c0, c1, c2)."""
    g = [-coef[k] / c0**2, 0.0, 0.0]
    g[k] = 1 / c0
    return g


def sigma_de(g, escala=s):
    return escala * math.sqrt(sum(g[i] * inv[i][j] * g[j] for i in range(3) for j in range(3)))


err_a, err_b = sigma_de(gradiente_cociente(1)), sigma_de(gradiente_cociente(2))
print(f"{err_a:.2e}", f"{err_b:.2e}", round(err_a / (err[1] / c0), 3), round(err_b / (err[2] / c0), 3))  # => 8.61e-06 3.64e-08 1.145 1.003
a_simulada = [cf[1] / cf[0] for cf in ajustes]
print(round(stdev(a_simulada) / sigma_de(gradiente_cociente(1), SIGMA), 3))  # => 0.991
```

La incertidumbre de A es 8,6·10⁻⁶, un 14,5 % mayor que si se dividiera sin más la de c₁ entre c₀ (7,5·10⁻⁶); la de B apenas cambia. Las dos mil calibraciones simuladas lo confirman: la dispersión de sus A coincide con la del método delta (0,991, dentro del error de la simulación), y quedaría un 13 % por encima de la aproximación sin correlación. Con eso, los intervalos del 95 %:

```python
a_int = ((c1 / c0 - t18 * err_a) * 1e3, (c1 / c0 + t18 * err_a) * 1e3)
b_int = ((c2 / c0 - t18 * err_b) * 1e7, (c2 / c0 + t18 * err_b) * 1e7)
r0_int = (c0 - t18 * err[0], c0 + t18 * err[0])
print(round(t18, 3), [round(x, 3) for x in r0_int], [round(x, 4) for x in a_int], [round(x, 3) for x in b_int])  # => 2.101 [99.941, 100.078] [3.8837, 3.9199] [-6.212, -4.682]
```

R₀ está entre 99,941 y 100,078 Ω; A, entre 3,8837 y 3,9199 por mil; B, entre −6,21 y −4,68 por diez millones. Los tres intervalos contienen los valores de la norma (100, 3,9083 y −5,775), lo que es coherente con que la sonda la cumpla. Pero hay que leerlos con cuidado: son intervalos para cada coeficiente por separado, y como A y B están correlados (−0,95, por la de c₁ y c₂), la región conjunta del 95 % no es el rectángulo que forman, sino la elipse estrecha y torcida de la figura. Una pareja (A, B) puede estar dentro de los dos intervalos y fuera de la elipse.

![Nube de 2000 puntos azules pequeños, una por calibración simulada, con el coeficiente A estimado en horizontal, de 3,875 a 3,945 por mil, y B en vertical, de −7,2 a −4,4 por diez millones. La nube es una elipse estrecha muy inclinada hacia abajo: cuando A sale alto, B sale más negativo. Encima, dos elipses en tinta calculadas con el método delta a partir de σ²·(AᵀA)⁻¹: la de una desviación típica, que encierra el 40 % de los puntos (la teoría da 39 %), y la de dos, que encierra el 86 % (la teoría, 86,5 %). Una cruz amarilla marca los valores de la norma, A = 3,9083 y B = −5,775, en el centro, y un punto amarillo hueco la calibración del capítulo, 3,9018 y −5,447.](figures/15-prob-coefficient-cloud.svg "Dos mil calibraciones simuladas: A y B se reparten en la elipse que predice σ²·(AᵀA)⁻¹, con una correlación de −0,95")

## ¿Hace falta el término cuadrático?

La pregunta tiene forma de contraste (capítulo 14): H₀ dice que el coeficiente de T² es cero, y el estadístico es el de siempre, t = ĉ₂/(s·√((AᵀA)⁻¹)₂₂), que con H₀ sigue una t de 18 grados de libertad. De paso, prueba si hace falta un término cúbico, ajustando un polinomio de tercer grado y mirando su último coeficiente:

```python
def p_valor_t(t, nu):
    return 2 * (1 - t_distribucion(abs(t), nu))


t_cuad = c2 / err[2]
coef3, res3, inv3 = ajuste(temps, medidas, 3)
s3 = math.sqrt(sum(r * r for r in res3) / (m - 4))
t_cub = coef3[3] / (s3 * math.sqrt(inv3[3][3]))
print(round(t_cuad, 1), p_valor_t(t_cuad, 18) < 1e-9, round(t_cub, 2), round(p_valor_t(t_cub, 17), 2))  # => -15.0 True -1.31 0.21
```

El término cuadrático tiene un t de −15: su coeficiente está quince errores típicos lejos de cero, y el p-valor es menor que 10⁻⁹. Hace falta, como ya decían los residuos en forma de parábola de *Álgebra lineal*. El cúbico tiene t = −1,31 y p = 0,21: nada indica que haga falta, y añadirlo empeora los demás coeficientes, porque T, T² y T³ se parecen todavía más que T y T²:

```python
err3 = [s3 * math.sqrt(inv3[k][k]) for k in range(4)]
print(round(err3[1] / err[1], 1), round(err3[2] / err[2], 1))  # => 2.3 5.7
```

Con el término cúbico, la incertidumbre de c₁ se multiplica por 2,3 y la de c₂ por 5,7. Un parámetro de más no es inocuo: no mejora el ajuste (los residuos ya eran ruido) y deja peor determinados todos los demás.

Hay otra forma de hacer la misma pregunta, que vale también para quitar o añadir varios términos a la vez: comparar las sumas de cuadrados de los residuos de los dos modelos. El **contraste F** usa F = ((SR₁ − SR₂)/q)/(SR₂/(m − n₂)), donde el modelo 2 tiene q parámetros más que el 1. Con un solo parámetro, F es exactamente t²:

```python
_, res1, _ = ajuste(temps, medidas, 1)
sr1, sr2 = sum(r * r for r in res1), sum(r * r for r in res)
f_estad = (sr1 - sr2) / (sr2 / (m - 3))
print(round(f_estad, 1), round(t_cuad**2, 1))  # => 225.2 225.2
```

## Bandas de confianza y de predicción

Con la calibración hecha, el modelo predice la resistencia en cualquier temperatura T: R̂(T) = **g**ᵀ**θ̂**, con **g** = (1, T, T²). Hay dos preguntas distintas con dos respuestas distintas, y confundirlas es un error común.

**¿Dónde está la curva verdadera?** R̂(T) es una combinación lineal de los parámetros, así que su varianza es **g**ᵀ·Cov(**θ̂**)·**g** = σ²·**g**ᵀ(AᵀA)⁻¹**g** (es la cuenta que hizo *Álgebra lineal* para convertir resistencia en grados). La **banda de confianza** es R̂(T) ± t·s·√(**g**ᵀ(AᵀA)⁻¹**g**): con un 95 % de confianza, contiene el valor de la curva verdadera en T.

**¿Dónde caerá la próxima medida?** Una medida nueva en T es la curva verdadera más su propio ruido, independiente del de la calibración, así que su diferencia con R̂(T) tiene varianza σ²·(1 + **g**ᵀ(AᵀA)⁻¹**g**). La **banda de predicción** es R̂(T) ± t·s·√(1 + **g**ᵀ(AᵀA)⁻¹**g**).

```python
def h(t, inversa=inv):
    g = [1.0, t, t * t]
    return sum(g[i] * inversa[i][j] * g[j] for i in range(3) for j in range(3))


for t in (0.0, 100.0, 200.0, 250.0):
    print(t, round(t18 * s * math.sqrt(h(t)), 4), round(t18 * s * math.sqrt(1 + h(t)), 4))
```

```text
0.0 0.0682 0.133
100.0 0.0375 0.1202
200.0 0.0682 0.133
250.0 0.1583 0.1952
```

A 100 °C, la curva verdadera está a menos de ±0,0375 Ω de la ajustada, pero una medida nueva puede caer a ±0,12 Ω: la banda de predicción nunca baja de t·s, el ruido de una medida, por muchas medidas de calibración que haya. Las dos se ensanchan hacia los extremos y mucho más fuera del rango calibrado: a 250 °C la de confianza es cuatro veces más ancha que en el centro, y eso suponiendo que el modelo cuadrático siga valiendo allí, que es justo lo que los datos no pueden comprobar.

Cada banda promete una cobertura distinta, y se comprueba con las calibraciones repetidas de antes, más una medida nueva por calibración en T = 130 °C:

```python
punto = 130.0
dentro_conf = dentro_pred = 0
for cf in ajustes:
    ys = [iec(t) + repite.gauss(0, SIGMA) for t in temps]
    cf, rs, _ = ajuste(temps, ys, 2)
    s_i = math.sqrt(sum(r * r for r in rs) / (m - n_par))
    pred = cf[0] + cf[1] * punto + cf[2] * punto**2
    nueva = iec(punto) + repite.gauss(0, SIGMA)
    dentro_conf += abs(pred - iec(punto)) <= t18 * s_i * math.sqrt(h(punto))
    dentro_pred += abs(pred - nueva) <= t18 * s_i * math.sqrt(1 + h(punto))
print(dentro_conf / len(ajustes), dentro_pred / len(ajustes))  # => 0.9435 0.9505
```

(El bucle recorre `ajustes` solo para hacer dos mil repeticiones; cada una genera su calibración nueva.) La banda de confianza contiene la curva verdadera el 94,4 % de las veces, y la de predicción contiene la medida nueva el 95,1 %: las dos, el 95 % que prometen, con un error típico de la simulación del 0,5 %. Usar la de confianza para decidir si una medida nueva es «anómala» marcaría como anómalas muchas medidas normales.

![Residuos de la calibración de la Pt100 respecto a la curva ajustada, frente a la temperatura de 0 a 250 °C, con el eje vertical de −0,25 a 0,25 Ω. Los 21 residuos son puntos azules entre 0 y 200 °C, repartidos sin forma alrededor de cero entre −0,1 y +0,1. Alrededor de cero, dos bandas: la de confianza, azul claro, estrecha, de ±0,068 Ω en los extremos y ±0,0375 Ω en el centro; y la de predicción, delimitada por dos curvas amarillas discontinuas, de ±0,120 a ±0,133 Ω, que contiene todos los puntos. A partir de 200 °C, en la zona sombreada en gris de extrapolación, las dos bandas se abren deprisa: a 250 °C llegan a ±0,16 y ±0,20 Ω.](figures/15-prob-bands.svg "Bandas del 95 % de la Pt100: la de confianza es para la curva, la de predicción para la próxima medida; las dos se abren al extrapolar")

## Regresión hacia la media

En una línea de montaje se mide el offset de cada amplificador operacional. Los que dan más de 2 mV se apartan, se les cambia una resistencia de compensación y se vuelven a medir: casi todos mejoran. Antes de celebrar la eficacia del arreglo, simula lo que pasaría si el arreglo no hiciera **nada**. Cada chip tiene un offset verdadero (normal, σ = 1 mV) y cada medida le suma un ruido de 0,5 mV:

```python
chips = random.Random(2028)
verdad = [chips.gauss(0.0, 1.0) for _ in range(10000)]
primera = [v + chips.gauss(0.0, 0.5) for v in verdad]
segunda = [v + chips.gauss(0.0, 0.5) for v in verdad]
malos = [i for i, x in enumerate(primera) if abs(x) > 2.0]
mejora = fmean([abs(primera[i]) - abs(segunda[i]) for i in malos])
print(len(malos), round(fmean([abs(primera[i]) for i in malos]), 2), round(mejora, 2))  # => 776 2.43 0.49
```

De los 776 chips apartados (más de 2 mV en la primera medida, con una media de 2,43 mV), la segunda medida da, de media, 0,49 mV menos, sin haber tocado nada. Es la **regresión hacia la media**: elegir los casos extremos de una medida con ruido elige, a la vez, los que tuvieron ruido a favor del extremo, y en la medida siguiente ese ruido ya no está. La pendiente de la recta de la segunda medida frente a la primera no es 1, sino var(verdad)/(var(verdad) + var(ruido)) = 1/(1 + 0,25) = 0,8:

```python
mp, ms = fmean(primera), fmean(segunda)
pendiente = sum((x - mp) * (y - ms) for x, y in zip(primera, segunda)) / sum((x - mp) ** 2 for x in primera)
print(round(pendiente, 3))  # => 0.805
```

El nombre viene de Francis Galton, que en el siglo XIX vio que los hijos de padres muy altos son, de media, más bajos que sus padres. Aparece en todas partes: el servidor más lento de la semana pasada mejora esta semana sin que nadie lo toque; el comercial con peores ventas en un trimestre «responde» a la reprimenda; la placa que falló la prueba pasa la repetición. La forma de evaluar el arreglo es un experimento con grupo de control (capítulo 14): apartar los chips malos, arreglar solo la mitad elegida al azar y comparar las dos mitades en la segunda medida.

![Nube de 2500 puntos pequeños, uno por chip (los primeros 2500 de los 10.000), con el offset de la primera medida en horizontal y el de la segunda en vertical, los dos de −4 a 4 mV. La nube es una elipse inclinada. Una recta discontinua gris marca la diagonal, segunda igual a primera, y una recta azul, la de regresión, de pendiente 0,8, más tendida. Dos franjas verticales sombreadas en amarillo marcan los chips apartados, con la primera medida por debajo de −2 o por encima de 2 mV; sus puntos, en amarillo, quedan en su mayoría más cerca del cero en vertical que en horizontal.](figures/15-prob-regression-to-mean.svg "Regresión hacia la media: los chips con offset extremo en la primera medida mejoran en la segunda sin que nadie los toque")

## Errores en las dos variables

La hipótesis 5 dice que las xᵢ se conocen sin error. En la Pt100 es razonable: la temperatura la da un baño de calibración con una incertidumbre de centésimas de grado, mucho menor que el efecto del ruido de la resistencia. Pero si comparas dos sondas que miden la misma temperatura, las dos con ruido, y ajustas una frente a otra, la pendiente sale **atenuada**, más plana que la verdadera, por el mismo mecanismo de la sección anterior: el ruido en x se cuela en la dispersión de x sin aparecer en y.

```python
sondas = random.Random(2029)
temperatura = [sondas.uniform(20.0, 30.0) for _ in range(5000)]
sonda_a = [t + sondas.gauss(0.0, 1.5) for t in temperatura]
sonda_b = [t + sondas.gauss(0.0, 1.5) for t in temperatura]
ma, mb = fmean(sonda_a), fmean(sonda_b)
pend = sum((x - ma) * (y - mb) for x, y in zip(sonda_a, sonda_b)) / sum((x - ma) ** 2 for x in sonda_a)
var_t = 10.0**2 / 12
print(round(pend, 3), round(var_t / (var_t + 1.5**2), 3))  # => 0.781 0.787
```

Las dos sondas tienen la misma ganancia (pendiente 1), pero el ajuste da 0,781, el factor de atenuación var(T)/(var(T) + σₓ²) = 0,787 que predice la cuenta. Con más datos no mejora: es un sesgo, no un ruido. Si la varianza del error de x se conoce (por la hoja de datos de la sonda), se puede corregir dividiendo por ese factor; si no, hay métodos que tratan las dos variables por igual (la regresión de Deming, o los **mínimos cuadrados totales**, que minimizan las distancias perpendiculares a la recta y se calculan con la SVD del capítulo 20 de *Álgebra lineal*). Lo importante es saber cuándo hace falta: siempre que el ruido de x no sea pequeño frente a la dispersión de las x.

## Con el ordenador: una temperatura con toda su incertidumbre

El circuito de medida lee 150,00 Ω, con un ruido propio de σ = 0,05 Ω (el mismo de la calibración). ¿Qué temperatura es, y con qué incertidumbre? *Álgebra lineal* calculó la parte debida a la calibración, 0,044 °C a 130 °C; falta la de la propia lectura, y combinarlas bien. La temperatura sale de despejar T en ĉ₀ + ĉ₁·T + ĉ₂·T² = R. Linealizando (capítulo 9), un error δR en la lectura y un error δ**θ** en los coeficientes mueven la temperatura en

δT = (δR − **g**ᵀδ**θ**)/R̂′(T)

con R̂′(T) = ĉ₁ + 2·ĉ₂·T la pendiente. Los dos errores son independientes, así que las varianzas se suman: Var(T) = (σ² + σ²·**g**ᵀ(AᵀA)⁻¹**g**)/R̂′(T)². Es la banda de predicción convertida en grados. Compruébalo con Monte Carlo (capítulo 11): repite la calibración entera y la lectura dos mil veces y mira cómo se reparten las temperaturas.

```python
def temperatura(r, c):
    return (-c[1] + math.sqrt(c[1] ** 2 - 4 * c[2] * (c[0] - r))) / (2 * c[2])


t_lectura = temperatura(150.0, coef)
pendiente_r = c1 + 2 * c2 * t_lectura
sigma_cal = s * math.sqrt(h(t_lectura)) / pendiente_r
sigma_lect = s / pendiente_r
sigma_total = math.sqrt(sigma_cal**2 + sigma_lect**2)
print(round(t_lectura, 3), round(sigma_cal, 3), round(sigma_lect, 3), round(sigma_total, 3))  # => 130.488 0.044 0.145 0.151

t_real = temperatura(150.0, [R0_IEC, R0_IEC * A_IEC, R0_IEC * B_IEC])
monte = random.Random(2030)
ts = []
for _ in range(2000):
    cf, _, _ = ajuste(temps, [iec(t) + monte.gauss(0, SIGMA) for t in temps], 2)
    ts.append(temperatura(iec(t_real) + monte.gauss(0, SIGMA), cf))
print(round(fmean(ts) - t_real, 3), round(stdev(ts), 3))  # => -0.008 0.141
```

La lectura de 150,00 Ω corresponde a 130,488 °C. La calibración aporta una incertidumbre de 0,044 °C, y la propia lectura, 0,145 °C (el ruido de 0,05 Ω dividido entre la pendiente, 0,376 Ω/°C, con s en lugar de σ): la lectura domina, y mejorar la calibración apenas cambiaría el resultado. En cuadratura, 0,151 °C. El Monte Carlo, que usa la σ verdadera de 0,05 Ω en lugar de la s = 0,054 estimada, da 0,141 °C (algo menos, en la proporción de 0,05 a 0,054) y ningún sesgo que importe (−0,008 °C, a dos errores típicos y medio de cero, 0,003 °C cada uno; aunque fuera real, sería veinte veces menor que la incertidumbre): la linealización basta, porque la curva de la Pt100 apenas se curva en ±0,15 °C. Para mejorar, hay que reducir el ruido de la lectura, por ejemplo **promediando** varias lecturas (con n lecturas independientes, la parte de la lectura baja como 1/√n; el capítulo 19 explica cuándo deja de bajar), no calibrar con más puntos.

## Resumen

- Hipótesis del ajuste por mínimos cuadrados: modelo correcto, errores de media cero, misma varianza, incorrelados, x sin error y, para intervalos exactos, normales. Con ellas, **θ̂** = (AᵀA)⁻¹Aᵀ**y** es insesgado y **Cov(θ̂) = σ²·(AᵀA)⁻¹**, exacto por ser lineal en **y**; σ² se estima con s² = Σr²/(m − n).
- Las calibraciones repetidas confirman la fórmula (desviaciones dentro del 1 %); los coeficientes de la Pt100 están muy **correlados** (−0,965 entre c₁ y c₂, −0,95 entre A y B), así que sus incertidumbres no se pueden tratar por separado. Las de A y B, que son cocientes, salen del método delta: dividir entre c₀ olvida la correlación con c₀ y subestima la de A un 14 %.
- **Intervalos**: θ̂ₖ ± t(0,975; m − n)·s·√((AᵀA)⁻¹)ₖₖ, con t = 2,101 para 18 grados de libertad. La región conjunta es una elipse, no un rectángulo.
- **¿Hace falta un término?** t = θ̂ₖ/error típico, o el contraste F con las sumas de cuadrados (F = t² con un término). El cuadrático de la Pt100, t = −15; un cúbico, t = −1,31, y empeoraría las incertidumbres de los demás (×2,3 y ×5,7).
- **Banda de confianza**: dónde está la curva, ±t·s·√(**g**ᵀ(AᵀA)⁻¹**g**). **Banda de predicción**: dónde caerá una medida nueva, ±t·s·√(1 + **g**ᵀ(AᵀA)⁻¹**g**); nunca más estrecha que el ruido. Las dos se abren al extrapolar.
- **Regresión hacia la media**: seleccionar extremos con una medida ruidosa garantiza que «mejoren» en la siguiente; pendiente var(verdad)/(var(verdad) + var(ruido)). Se evalúa un arreglo con grupo de control.
- **Errores en x** atenúan la pendiente por var(x)/(var(x) + σₓ²); no mejora con más datos.
- La temperatura de una lectura: 130,49 ± 0,15 °C, dominada por el ruido de la lectura, no por la calibración.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Explica sin cuentas por qué la banda de confianza de un ajuste es más estrecha en el centro de los datos que en los extremos, y por qué la banda de predicción se ensancha mucho menos en proporción.</summary>

En el centro de los datos, la recta (o la curva) está sujeta por medidas a los dos lados: si el ruido la sube por un extremo, el otro extremo y el centro tiran de ella. En los extremos, un pequeño error de pendiente o de curvatura se nota más, porque se multiplica por la distancia al centro (en una recta, la varianza de la predicción es σ²·(1/m + (x − x̄)²/Σ(xᵢ − x̄)²), mínima en x̄ y creciente como el cuadrado de la distancia). La banda de predicción suma a eso el ruido de la medida nueva, σ², que es igual en todas partes y casi siempre mucho mayor que la incertidumbre de la curva: en la Pt100, en el centro, 0,0375 frente a 0,12 Ω. Como las varianzas se suman, √(1 + h) cambia poco cuando h es pequeño, y la banda de predicción solo se abre de verdad cuando h se acerca a 1, que es lejos de los datos (a 250 °C, h ya es comparable al ruido).
</details>

<details class="ej" markdown="1">
<summary>2. Recalcula la calibración usando solo las 11 medidas de 0 a 100 °C. ¿Cuánto empeoran las incertidumbres de A y B? ¿Sigue siendo significativo el término cuadrático?</summary>

```python
mitad_t, mitad_y = temps[:11], medidas[:11]
coef_m, res_m, inv_m = ajuste(mitad_t, mitad_y, 2)
s_m = math.sqrt(sum(r * r for r in res_m) / (11 - 3))
err_m = [s_m * math.sqrt(inv_m[k][k]) for k in range(3)]
t_m = coef_m[2] / err_m[2]
print(round(err_m[1] / err[1], 1), round(err_m[2] / err[2], 1), round(t_m, 2), round(p_valor_t(t_m, 8), 3))  # => 2.3 4.5 -2.99 0.017
```

Con la mitad del rango, la incertidumbre de A se multiplica por 2,3 y la de B por 4,5, y el término cuadrático pasa de t = −15 a t = −2,99 (p = 0,017): sigue siendo significativo, pero por poco. En 100 °C la curvatura de una Pt100 es de unos 0,58 Ω (B·R₀·T²), apenas diez veces el ruido, y con 11 medidas cuesta distinguirla de la pendiente; con un poco más de ruido o menos medidas, el contraste ya no la vería, y eso no significaría que no existe, sino que esos datos no bastan para verla. Para medir bien un término de orden alto, hace falta un rango de x amplio: la varianza de un coeficiente depende mucho más de lo separadas que estén las x que del número de medidas.
</details>

<details class="ej" markdown="1">
<summary>3. Un equipo ajusta la latencia de una API frente al número de peticiones por segundo y, con un R² = 0,95, extrapola linealmente para decidir cuántos servidores harán falta con el triple de carga. ¿Qué hipótesis de este capítulo es probable que no se cumplan y qué puede salir mal?</summary>

Varias. La primera es la del modelo correcto: la latencia de un servidor no crece linealmente con la carga, sino que se dispara cuando la utilización se acerca a 1 (el capítulo 20 lo deduce para una cola M/M/1: el tiempo en el sistema es proporcional a 1/(1 − ρ)). En el rango medido la curva puede parecer una recta con R² = 0,95 (un R² alto no dice que el modelo sea correcto, solo que explica mucha varianza dentro del rango), y al triple de carga la predicción lineal puede quedarse corta por un factor enorme. La segunda es la varianza constante: la dispersión de la latencia crece con la carga, así que las bandas calculadas con un σ común son demasiado estrechas justo donde importa. La tercera es la independencia: medidas consecutivas en el tiempo están correladas (cachés, recolector de basura, picos de tráfico), lo que hace que s y los intervalos subestimen la incertidumbre. Y por encima de todo, la extrapolación: las bandas se abren fuera de los datos incluso con el modelo correcto, y con el modelo equivocado no dicen nada. Lo prudente es medir cerca de la carga objetivo (una prueba de carga) o usar un modelo con la forma correcta, como el simulador de colas del capítulo 22.
</details>
