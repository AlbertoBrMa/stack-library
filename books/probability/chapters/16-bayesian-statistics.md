# Estadística bayesiana

Pruebas 50 placas de un proveedor nuevo y salen 3 defectuosas. La máxima verosimilitud (capítulo 12) dice que la tasa de defectos es del 6 %, y el intervalo de Wilson (capítulo 13), que está entre el 2 % y el 16 %. Pero sabes más: con proveedores parecidos, la tasa típica ronda el 2 %, y un 6 % con tres placas malas se parece mucho a un 2 % con mala suerte. La estadística de los capítulos 12 a 15 no tiene dónde meter lo que ya sabías, y tampoco responde a la pregunta que de verdad te haces: ¿qué probabilidad hay de que la tasa de este proveedor pase del 5 %? Para un frecuentista, la tasa es un número fijo y la pregunta no tiene sentido (capítulo 1). Para un bayesiano, la tasa es incierta, y la incertidumbre se describe con probabilidades.

En este capítulo vas a convertir la regla de Bayes del capítulo 3 en un método de estadística: **priori**, **verosimilitud** y **posteriori**, en una rejilla y con la **beta-binomial**. Con ella reharás el «cero fallos» de *Fiabilidad y reparación* y combinarás un divisor con las lecturas de un voltímetro. Compararás el **intervalo creíble** con el de confianza. Y, sin fórmula, programarás **Metropolis-Hastings** para el ADC del capítulo 12, con el diagnóstico que dice si te puedes fiar de él.

## Prior, verosimilitud y posterior

La regla de Bayes del capítulo 3 ponderaba unas cuantas hipótesis (la placa es defectuosa o no) por su probabilidad a priori y por lo bien que explicaban lo observado. Aquí la hipótesis es el valor de un parámetro, la tasa de defectos p, que puede tomar cualquier valor entre 0 y 1. La regla es la misma, con densidades:

f(p | datos) ∝ f(p) · L(p)

La **priori** f(p) es lo que sabes antes de ver los datos; la **verosimilitud** L(p) = P(datos | p) es la del capítulo 12, y la **posteriori** f(p | datos) es lo que sabes después. El símbolo ∝ (proporcional a) dice que falta dividir entre la constante que hace que la posteriori integre 1, la probabilidad total de los datos, que no depende de p.

La forma más directa de hacer la cuenta es una rejilla: parte [0, 1] en 2000 trozos, evalúa priori por verosimilitud en el centro de cada uno y normaliza. Como priori, una que tenga su máximo cerca del 2 % y deje poca probabilidad por encima del 10 %, f(p) ∝ p·(1 − p)⁹⁷ (de dónde sale esa forma lo dice la sección siguiente). Con 3 defectuosas de 50, la verosimilitud binomial es p³·(1 − p)⁴⁷ (sin el número combinatorio, que no depende de p):

```python
import math
import random
from statistics import NormalDist, fmean, stdev

N_PLACAS, MALAS = 50, 3
PUNTOS = 2000
rejilla = [(i + 0.5) / PUNTOS for i in range(PUNTOS)]


def normalizar(pesos):
    total = sum(pesos)
    return [w / total for w in pesos]


priori = normalizar([p * (1 - p) ** 97 for p in rejilla])
verosimilitud = [p**MALAS * (1 - p) ** (N_PLACAS - MALAS) for p in rejilla]
posteriori = normalizar([a * b for a, b in zip(priori, verosimilitud)])
media = sum(p * w for p, w in zip(rejilla, posteriori))
p_mas_5 = sum(w for p, w in zip(rejilla, posteriori) if p > 0.05)
print(round(media, 4), round(p_mas_5, 3))  # => 0.0333 0.129
```

La tasa más creíble ha subido del 2 % al 3,3 %, y la probabilidad de que pase del 5 % es del 13 %. Sin priori no hay probabilidad del parámetro. Ese es el precio, y la crítica de siempre: dos personas con prioris distintas sacan conclusiones distintas de los mismos datos. La respuesta práctica es escribir la priori, justificarla y cambiarla para ver cuánto pesa (enseguida), y saber que con datos suficientes deja de importar.

La rejilla sirve con uno o dos parámetros; con diez serían 2000¹⁰ evaluaciones. Para eso están los otros dos caminos del capítulo: las fórmulas, cuando las hay, y el muestreo, cuando no.

## La beta-binomial

Mira la forma de la cuenta: la priori era p¹·(1 − p)⁹⁷ y la verosimilitud p³·(1 − p)⁴⁷. Su producto es p⁴·(1 − p)¹⁴⁴, con la misma forma que la priori. La familia de densidades

Beta(a, b): f(p) = p^(a−1)·(1 − p)^(b−1) / B(a, b), con 0 < p < 1,

donde B(a, b) = Γ(a)·Γ(b)/Γ(a + b) es la constante que la normaliza (Γ es la función gamma, el factorial extendido a números reales: Γ(n) = (n − 1)!), se transforma en sí misma al multiplicarla por una verosimilitud binomial:

priori Beta(a, b) + k defectuosas de n → posteriori Beta(a + k, b + n − k)

Se dice que la beta es la **priori conjugada** de la binomial. La media de una Beta(a, b) es a/(a + b), y la regla se lee sola: **a y b funcionan como defectuosas y buenas ya vistas**. La priori de antes, Beta(2, 98), equivale a haber visto 2 defectuosas en 100 placas; las 50 placas nuevas suman 3 y 47, y la posteriori es Beta(5, 145), con media 5/150 = 3,33 %, la de la rejilla. El tamaño a + b de la priori dice cuánto pesa frente a los datos.

Para las probabilidades y los intervalos hace falta la distribución de la beta, la **función beta incompleta regularizada** I_x(a, b) = P(p ≤ x). La biblioteca estándar no la trae. Se calcula con una fracción continua que converge deprisa si x está por debajo de la media, y para x por encima se usa la simetría I_x(a, b) = 1 − I_(1−x)(b, a). Es el algoritmo de Lentz, el mismo que usan las bibliotecas numéricas:

```python
def beta_inc(a, b, x):
    """I_x(a, b) = P(p <= x) para p ~ Beta(a, b), por la fracción continua de Lentz."""
    if x <= 0.0 or x >= 1.0:
        return 0.0 if x <= 0.0 else 1.0
    if x > (a + 1) / (a + b + 2):
        return 1.0 - beta_inc(b, a, 1.0 - x)
    log_delante = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x)
    diminuto = 1e-300
    c, d = 1.0, 1.0 / (1.0 - (a + b) * x / (a + 1))   # positivo: x está por debajo de la media
    f = d
    for m in range(1, 300):
        par = m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m))
        impar = -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1))
        for termino in (par, impar):
            d = 1.0 + termino * d
            d = 1.0 / (d if abs(d) > diminuto else diminuto)
            c = 1.0 + termino / c
            c = c if abs(c) > diminuto else diminuto
            f *= c * d
        if abs(c * d - 1.0) < 1e-15:
            break
    return math.exp(log_delante) * f / a


def beta_cuantil(q, a, b):
    lo, hi = 0.0, 1.0
    for _ in range(80):                      # bisección: 2⁻⁸⁰ de ancho al final
        medio = (lo + hi) / 2
        lo, hi = (medio, hi) if beta_inc(a, b, medio) < q else (lo, medio)
    return (lo + hi) / 2


binomial_9 = sum(math.comb(9, j) * 0.3**j * 0.7 ** (9 - j) for j in range(3, 10))
print(round(1 - beta_inc(5, 145, 0.05), 3), round(beta_inc(3, 7, 0.3), 4), round(binomial_9, 4))  # => 0.129 0.5372 0.5372
```

El 0,129 coincide con la rejilla, y la segunda cifra comprueba un valor que se puede sacar a mano: para a y b enteros, I_x(a, b) es la probabilidad de al menos a éxitos en a + b − 1 ensayos de probabilidad x, y con a = 3, b = 7 y x = 0,3 es la probabilidad de 3 o más éxitos en 9 ensayos, 0,5372.

Con eso, cuánto pesa la priori. Tres opciones: la plana, Beta(1, 1), que da la misma densidad a cualquier tasa; la del historial, Beta(2, 98), y una muy terca, Beta(20, 980), que equivale a mil placas con un 2 %:

```python
for a0, b0 in ((1, 1), (2, 98), (20, 980)):
    a, b = a0 + MALAS, b0 + N_PLACAS - MALAS
    creible = (beta_cuantil(0.025, a, b), beta_cuantil(0.975, a, b))
    print(a0, b0, round(a / (a + b), 4), [round(x, 4) for x in creible], round(1 - beta_inc(a, b, 0.05), 3))
```

```text
1 1 0.0769 [0.0218, 0.1624] 0.749
2 98 0.0333 [0.011, 0.0673] 0.129
20 980 0.0219 [0.0139, 0.0316] 0.0
```

Con la priori plana, la tasa está entre el 2,2 % y el 16,2 % con un 95 % de probabilidad, casi el intervalo de Wilson, y la probabilidad de pasar del 5 % es del 75 %. Con la del historial, entre el 1,1 % y el 6,7 %, y la probabilidad baja al 13 %. Con la terca, los datos apenas mueven nada. La diferencia no está en las cuentas, sino en cuánto crees que este proveedor se parece a los anteriores. Si dudas, usa una priori más ancha que la del historial, como Beta(1, 49): la misma media con el peso de 50 placas.

![Gráfica de densidades de la tasa de defectos p, de 0 a 0,2 en horizontal y de 0 a 40 en vertical. Tres curvas. La priori Beta(2, 98), gris discontinua, la más alta, con el máximo de casi 37 en 0,01 y casi nula a partir de 0,08. La verosimilitud de 3 defectuosas de 50, normalizada para que integre 1 (que es también la posteriori con priori plana, Beta(4, 48)), en amarillo, baja y ancha, con el máximo de unos 12 en 0,06 y una cola hasta 0,2. La posteriori Beta(5, 145), en azul, entre las dos, con el máximo de unos 30 en 0,027. Una línea vertical discontinua en 0,05 limita la zona sombreada bajo la posteriori a su derecha, con el rótulo P(p > 0,05) = 0,129.](figures/16-prob-prior-posterior.svg "La posteriori queda entre la priori y la verosimilitud, más cerca de la que tenga más información")

## Cero fallos, con Bayes

El capítulo 2 de *Fiabilidad y reparación* da la **regla del 3**: si pruebas n unidades y no falla ninguna, la probabilidad de fallo es menor que 3/n con un 95 % de confianza. Con 100 placas sin defectos, menos del 3 %. Con Bayes y una priori plana, la posteriori es Beta(1, 101), cuya distribución tiene una forma sencilla, P(p ≤ x) = 1 − (1 − x)¹⁰¹, de modo que el límite del 95 % es 1 − 0,05^(1/101):

```python
for nombre, a0, b0 in (("plana", 1, 1), ("Jeffreys", 0.5, 0.5), ("historial", 2, 98)):
    print(nombre, round(beta_cuantil(0.95, a0, b0 + 100), 4))
print(round(1 - 0.05 ** (1 / 101), 4), round(1 - 0.05 ** (1 / 100), 4))  # => 0.0292 0.0295
```

```text
plana 0.0292
Jeffreys 0.019
historial 0.0236
```

La priori plana da un 2,92 %, y el límite frecuentista exacto, el de la binomial, (1 − p)¹⁰⁰ = 0,05, un 2,95 %; la regla del 3 es la aproximación de los dos para n grande. No es casual: con una priori plana, la posteriori es proporcional a la verosimilitud.

Pero «plana» no es «sin información». Una densidad plana en p no es plana en log p, ni en la probabilidad de que dos placas seguidas salgan buenas: depende de cómo midas el parámetro. La priori de **Jeffreys**, Beta(½, ½), es la que no cambia de forma al reparametrizar (se construye a partir de la información de Fisher del capítulo 12), y da un límite más bajo, del 1,9 %, porque pone más peso cerca de 0 y de 1. La del historial, un 2,4 %. Con cero fallos, la priori se nota, y hay que decir cuál usas.

El capítulo 1 dejó una pregunta pendiente: si la tasa de la línea es del 2 %, una racha de 100 placas buenas pasa un 13 % de las veces, así que no demuestra que la tasa haya bajado. Con la priori del historial lo puedes medir: P(p < 2 %) pasa de 0,59 antes de la racha a `beta_inc(2, 198, 0.02)` = 0,91 después. La racha es una evidencia considerable, aunque no una demostración.

## La normal con varianza conocida

El divisor de 10 kΩ y 10 kΩ al 1 % de los capítulos 7 a 11 saca, desde 5,000 V, una tensión de 2,500 V de media y σ₀ = 5,89 mV, si las tolerancias son normales con σ = 1 %/3 (capítulo 9). Eso es lo que sabes de un divisor concreto antes de medirlo: una priori N(2,500 V, σ₀²). Lo mides 4 veces con un voltímetro de σ = 10 mV. ¿Qué tensión tiene?

Con una priori normal y medidas normales de varianza conocida, la posteriori es normal y la cuenta se hace con **precisiones**, las inversas de las varianzas. Las precisiones se suman, y la media de la posteriori es la media de la priori y la de los datos, cada una pesada por su precisión:

1/σ_post² = 1/σ₀² + n/σ²,    μ_post = σ_post²·(μ₀/σ₀² + n·x̄/σ²)

Se deduce completando el cuadrado: el producto de las dos exponenciales es la exponencial de un polinomio de segundo grado en v, una normal. El capítulo 23 llega a lo mismo con el estimador lineal óptimo:

```python
V_IN, TOL, N_LECT, SIGMA_V = 5.0, 0.01, 4, 0.010
SIG_R = TOL / 3                                   # hipótesis: tolerancia normal, ±3σ
SIG_0 = V_IN / 4 * math.sqrt(2) * SIG_R           # salida del divisor, linealizada (capítulo 9)
divisor = random.Random(2026)
r1, r2 = (1 + divisor.gauss(0, SIG_R) for _ in range(2))
v_real = V_IN * r2 / (r1 + r2)
x_media = fmean(v_real + divisor.gauss(0, SIGMA_V) for _ in range(N_LECT))
precision = 1 / SIG_0**2 + N_LECT / SIGMA_V**2
mu_post = (2.5 / SIG_0**2 + N_LECT * x_media / SIGMA_V**2) / precision
peso_priori = (1 / SIG_0**2) / precision
print(round(SIG_0 * 1e3, 2), round(v_real, 4), round(x_media, 4), round(mu_post, 4))  # => 5.89 2.4997 2.4969 2.4982
print(round(1e3 / math.sqrt(precision), 2), round(SIGMA_V / math.sqrt(N_LECT) * 1e3, 2), round(peso_priori, 3))  # => 3.81 5.0 0.419
```

Las lecturas dan 2,4969 V, y la posteriori, 2,4982 V con σ = 3,81 mV: más cerca del valor real (2,4997 V) y con menos incertidumbre que la media sola (5 mV). La priori pesa un 42 %, porque cuatro lecturas de 10 mV (una precisión de 4/100 mV⁻²) apenas superan lo que dicen las tolerancias (1/34,7 mV⁻²). ¿Casualidad? Con veinte mil divisores, el error cuadrático medio de cada estimador:

```python
lote = random.Random(2027)
error_media = error_post = 0.0
for _ in range(20_000):
    r1, r2 = (1 + lote.gauss(0, SIG_R) for _ in range(2))
    v = V_IN * r2 / (r1 + r2)
    x = fmean(v + lote.gauss(0, SIGMA_V) for _ in range(N_LECT))
    error_media += (x - v) ** 2
    error_post += ((2.5 / SIG_0**2 + N_LECT * x / SIGMA_V**2) / precision - v) ** 2
print(round(math.sqrt(error_media / 20_000) * 1e3, 2), round(math.sqrt(error_post / 20_000) * 1e3, 2))  # => 5.02 3.82
```

La posteriori se equivoca un 24 % menos en promedio, y los 3,82 mV son la σ_post que predice la fórmula. Ojo con la condición: en promedio sobre divisores que salen de esa distribución. Si te llega uno con resistencias al 5 % sin saberlo, la priori tira de su tensión hacia 2,5 V cuando no debe: es una hipótesis sobre el mundo, como la normalidad del ruido.

## Intervalos creíbles frente a intervalos de confianza

Un **intervalo creíble** del 95 % es un intervalo que contiene el parámetro con probabilidad 0,95 según la posteriori: «dada mi priori y estos datos, la tasa está entre el 1,1 % y el 6,7 % con un 95 % de probabilidad». Es la frase que la gente quiere decir de un intervalo de confianza y no puede (capítulo 13). El de confianza promete otra cosa: que el procedimiento acierta el 95 % de las veces, sea cual sea el valor verdadero. Las dos promesas se pueden medir con la misma vara: la cobertura frente a la tasa verdadera. Para 50 placas solo hay 51 resultados posibles, así que la cobertura es una suma exacta sobre la binomial:

```python
def creibles(a0, b0):
    return [(beta_cuantil(0.025, a0 + k, b0 + N_PLACAS - k), beta_cuantil(0.975, a0 + k, b0 + N_PLACAS - k))
            for k in range(N_PLACAS + 1)]


def cobertura(p, intervalos):
    return sum(math.comb(N_PLACAS, k) * p**k * (1 - p) ** (N_PLACAS - k)
               for k, (lo, hi) in enumerate(intervalos) if lo <= p <= hi)


historial, plana = creibles(2, 98), creibles(1, 1)
print([round(cobertura(p, historial), 2) for p in (0.01, 0.02, 0.05, 0.08, 0.10)])  # => [0.99, 1.0, 0.72, 0.37, 0.23]
print([round(cobertura(p, plana), 2) for p in (0.01, 0.02, 0.05, 0.08, 0.10)])  # => [0.91, 0.92, 0.96, 0.94, 0.97]
```

Con la priori plana, la cobertura frecuentista ronda el 95 % para cualquier tasa, como la de un buen intervalo de confianza (salvo por debajo del 0,5 %, donde el intervalo central de cero defectuosas ya no llega a 0; para eso está el límite de una cola de la sección anterior). Con la del historial, el intervalo creíble cubre casi siempre si la tasa está cerca del 2 %, y falla casi siempre si es del 8 % o del 10 %: la priori tira del intervalo hacia el 2 %, y si el proveedor es malo de verdad, lo esconde. ¿Está mal? Depende de la pregunta. Si los proveedores salen de verdad de una población con tasas Beta(2, 98), el intervalo creíble cubre el 95 % en promedio sobre esa población; la cobertura media, pesando cada tasa con la priori, es exactamente la que se promete:

```python
pesos = [p * (1 - p) ** 97 for p in rejilla]
media_cobertura = sum(w * cobertura(p, historial) for p, w in zip(rejilla, pesos)) / sum(pesos)
print(round(media_cobertura, 3))  # => 0.952
```

(El 0,952 en lugar de 0,950 es la discreción de la binomial, como en el capítulo 13.) Así que el intervalo creíble es una promesa **en promedio sobre parámetros que salen de la priori**, y el de confianza, una promesa **para cada valor del parámetro**. Si la priori describe bien de dónde salen tus proveedores, el creíble es mejor: más estrecho donde está la mayoría. Si no (un proveedor distinto de los demás), falla justo donde más importa. Por eso, en una homologación, donde el caso raro es el que buscas, se usa la cobertura frecuentista, o una priori plana que casi la reproduce.

![Gráfica de la cobertura de los intervalos creíbles del 95 % para la tasa de defectos con 50 placas, de 0 a 1 en vertical, frente a la tasa verdadera de 0 a 0,12 en horizontal. Una línea gris discontinua horizontal marca el 0,95. La curva amarilla, con priori plana, oscila en dientes de sierra entre 0,88 y 1 alrededor de 0,95 en todo el rango, salvo un bajón a 0,79 cerca de 0,005. La curva azul, con la priori del historial Beta(2, 98), está pegada a 1 entre 0,007 y 0,037 y a partir de ahí cae en escalones: 0,72 en 0,05, por debajo de 0,5 desde 0,067 y 0,23 en 0,10. Debajo, en gris claro y sin escala, la densidad de la priori del historial, con su máximo en 0,01.](figures/16-prob-credible-coverage.svg "El intervalo creíble con una priori informativa cubre de sobra donde la priori espera y poco donde no")

## Cuando no hay fórmula: Metropolis-Hastings

El ADC del capítulo 12 leía una tensión de 512,3 LSB con un ruido de σ = 0,3 LSB, y de las 400 lecturas, 1 fue 511, 296 fueron 512 y 103 fueron 513. La verosimilitud de (μ, σ) es un producto de diferencias de Φ, y no hay priori conjugada que la convierta en algo con nombre. Con dos parámetros cabría una rejilla, pero el camino que escala a cien es otro: sacar **muestras** de la posteriori y estimar con ellas cualquier cosa (medias, intervalos, probabilidades) como en el Monte Carlo del capítulo 11.

El algoritmo de **Metropolis-Hastings** construye una cadena de Markov cuyas visitas, a la larga, se reparten como la posteriori. Desde el punto actual x:

1. propone un punto cercano, y = x + un paso normal de desviación típica h;
2. lo acepta con probabilidad mín(1, f(y)/f(x)), donde f es la posteriori sin normalizar; si no lo acepta, se queda en x (y x vuelve a contar como muestra).

Subir siempre se acepta; bajar, a veces. La constante de normalización se cancela en el cociente. Por qué funciona: con una propuesta simétrica, la probabilidad de estar en x y saltar a y es f(x)·mín(1, f(y)/f(x)) = mín(f(x), f(y)), simétrica en x e y. Si la cadena ya se reparte según f, el flujo de x a y es igual al de y a x (el **equilibrio detallado**), y el reparto no cambia: f es la distribución estacionaria de la cadena (las cadenas de Markov y su distribución estacionaria son el tema de los capítulos 18 y 19 de *Álgebra lineal*).

Como priori, plana en μ y plana en ln σ (f(σ) ∝ 1/σ, la de Jeffreys para una escala). Se trabaja con logaritmos, para que 400 probabilidades multiplicadas no se vayan a cero:

```python
RECUENTOS = {511: 1, 512: 296, 513: 103}            # capítulo 12, tensión en 512,3 LSB
normal = NormalDist()


def log_post(mu, sigma):
    if sigma <= 0:
        return -math.inf
    total = -math.log(sigma)                          # priori plana en ln σ
    for k, veces in RECUENTOS.items():
        p = normal.cdf((k + 0.5 - mu) / sigma) - normal.cdf((k - 0.5 - mu) / sigma)
        if p <= 0:
            return -math.inf
        total += veces * math.log(p)
    return total


def metropolis(inicio, paso, n, semilla):
    azar = random.Random(semilla)
    x, lx = inicio, log_post(*inicio)
    cadena, aceptados = [], 0
    for _ in range(n):
        y = (x[0] + azar.gauss(0, paso), x[1] + azar.gauss(0, paso))
        ly = log_post(*y)
        if math.log(azar.random()) < ly - lx:         # acepta con probabilidad mín(1, f(y)/f(x))
            x, lx = y, ly
            aceptados += 1
        cadena.append(x)
    return cadena, aceptados / n


lejos, _ = metropolis((511.0, 1.0), 0.03, 600, 2028)
print([tuple(round(v, 2) for v in lejos[i]) for i in (0, 50, 100, 200, 500)])
```

```text
[(510.99, 1.01), (511.62, 0.9), (512.08, 0.75), (512.31, 0.3), (512.31, 0.29)]
```

Arrancada lejos a propósito, en (511, 1), la cadena tarda unas 200 iteraciones en llegar a la zona de la posteriori, cerca de (512,3; 0,3), y después se queda dando vueltas por ella. Esas primeras iteraciones no son muestras de la posteriori, sino el camino hasta ella: se descartan (el **calentamiento**, *burn-in*). Cuántas, lo dice la traza, no una fórmula.

## El diagnóstico: aceptación y autocorrelación

La cadena da muestras de la posteriori, pero no independientes: cada punto es el anterior o uno cercano. Lo que cuenta es cuántas muestras independientes valen las que tienes, y eso depende del paso h. Tres pasos, con la misma semilla y 20.000 iteraciones, descartando las 2000 primeras:

```python
def autocorrelacion(xs, desfase):
    m = fmean(xs)
    var = sum((x - m) ** 2 for x in xs)
    return sum((xs[i] - m) * (xs[i + desfase] - m) for i in range(len(xs) - desfase)) / var


def tamano_efectivo(xs, max_desfase=300):
    suma = 0.0
    for desfase in range(1, max_desfase):
        rho = autocorrelacion(xs, desfase)
        if rho < 0.05:                    # corta cuando la autocorrelación ya es ruido
            break
        suma += rho
    return len(xs) / (1 + 2 * suma)


cadenas = {}
for paso in (0.002, 0.03, 0.3):
    cadena, aceptacion = metropolis((512.3, 0.3), paso, 20_000, 2028)
    cadenas[paso] = cadena[2000:]
    mus = [c[0] for c in cadenas[paso]]
    print(paso, round(aceptacion, 2), round(autocorrelacion(mus, 1), 2), round(autocorrelacion(mus, 10), 2), round(tamano_efectivo(mus), -1))
```

```text
0.002 0.95 1.0 0.95 60.0
0.03 0.43 0.82 0.18 1650.0
0.3 0.01 0.98 0.84 150.0
```

Con un paso diminuto se acepta el 95 % de las propuestas, pero cada una se mueve tan poco que la cadena se arrastra: la autocorrelación a 10 pasos es 0,95, y las 18.000 muestras valen como 60 independientes. Con un paso enorme, casi todas las propuestas caen en zonas de posteriori ínfima y se rechazan (un 1 % de aceptación): la cadena se queda quieta cientos de iteraciones y vale como 150. Con el paso intermedio, un 43 % de aceptación y unas 1650 muestras efectivas: diez veces más que con el paso largo y casi treinta más que con el corto. La regla práctica para una propuesta normal en pocas dimensiones es buscar una aceptación entre el 20 % y el 50 % (la teoría da un óptimo del 44 % en una dimensión y del 23 % en muchas), y medir siempre el tamaño efectivo, que es el que fija el error de Monte Carlo: σ/√N_ef, no σ/√N.

![Tres trazas de la cadena de Metropolis-Hastings, una debajo de otra: μ de 512,2 a 512,4 LSB frente a las primeras 2000 iteraciones, arrancadas en 512,3. Arriba, con paso 0,002 y aceptación del 95 %, la traza deriva despacio, en ondulaciones de cientos de iteraciones entre 512,27 y 512,34, como un paseo aleatorio. En medio, con paso 0,03 y aceptación del 43 %, la traza es una banda de ruido que se mueve deprisa entre 512,24 y 512,38 alrededor de 512,31: el comportamiento bueno. Abajo, con paso 0,3 y aceptación del 1 %, la traza es una escalera de tramos horizontales de hasta 400 iteraciones, con saltos de vez en cuando. Una línea amarilla marca en las tres la media de la posteriori, 512,31.](figures/16-prob-mh-traces.svg "El paso de la propuesta decide si la cadena explora: demasiado corto se arrastra, demasiado largo se queda quieto")

Con la cadena buena, la posteriori de (μ, σ):

```python
buena = cadenas[0.03]
mus, sigmas = [c[0] for c in buena], [c[1] for c in buena]
ordenadas = sorted(sigmas)
intervalo_sigma = (ordenadas[int(0.025 * len(buena))], ordenadas[int(0.975 * len(buena))])
print(round(fmean(mus), 3), round(stdev(mus), 3), round(fmean(sigmas), 3), round(stdev(sigmas), 3))  # => 512.314 0.024 0.287 0.027
print([round(s, 3) for s in intervalo_sigma], round(sum(m > 512.25 for m in mus) / len(mus), 3))
```

```text
[0.232, 0.338] 0.998
```

La media de la posteriori es 512,314 ± 0,024 LSB, y la de σ, 0,287 ± 0,027: lo mismo que la máxima verosimilitud y la hessiana del capítulo 12 (512,312 ± 0,024 y 0,289 ± 0,027). Con 400 lecturas, la priori casi no pesa, y la posteriori es casi la normal que describe la curvatura de la verosimilitud en el máximo. Lo que aporta la cadena es lo que la hessiana no da: un intervalo creíble de σ sin suponer simetría, [0,232; 0,338], y probabilidades de cualquier cosa, como la de que la tensión esté por encima de 512,25 LSB (99,8 %), contando muestras. Con muchos parámetros o una posteriori de forma rara, la aproximación normal falla, y el muestreo sigue funcionando.

![Nube de 1800 puntos azules, muestras de la posteriori del ADC, con μ en horizontal de 512,22 a 512,40 LSB y σ en vertical de 0,16 a 0,40 LSB: una mancha ovalada centrada en (512,31; 0,29) e inclinada hacia abajo, con una correlación de −0,6 (cuando μ sale más alto, σ sale más bajo). Una cruz amarilla marca el máximo de verosimilitud del capítulo 12, 512,312 y 0,289, en el centro de la mancha, y un círculo amarillo hueco los valores reales con que se simularon las lecturas, 512,3 y 0,3, dentro de ella.](figures/16-prob-adc-posterior.svg "La posteriori del ADC con Metropolis-Hastings: 1800 muestras, una de cada diez de la cadena buena")

## Con el ordenador: un test A/B bayesiano

El test A/B del capítulo 14 contó 196 compras de 5000 visitas con la versión A y 233 con la B, y dio p = 0,068: no significativo al 5 %. El jefe de producto pregunta lo que de verdad le importa: ¿qué probabilidad hay de que B sea mejor? Con prioris planas, las conversiones de A y de B tienen posterioris Beta(197, 4805) y Beta(234, 4768), independientes. P(p_B > p_A) es una integral doble sin fórmula sencilla, pero sacar muestras de una beta es inmediato con `betavariate`:

```python
VISITAS, COMPRAS_A, COMPRAS_B = 5000, 196, 233
ab = random.Random(2029)
N_MUESTRAS = 40_000
mejor = perdida = 0.0
for _ in range(N_MUESTRAS):
    pa = ab.betavariate(1 + COMPRAS_A, 1 + VISITAS - COMPRAS_A)
    pb = ab.betavariate(1 + COMPRAS_B, 1 + VISITAS - COMPRAS_B)
    mejor += pb > pa
    perdida += max(pa - pb, 0.0)                     # lo que pierdes si eliges B y era peor
print(round(mejor / N_MUESTRAS, 3), round(perdida / N_MUESTRAS * 1e4, 2))  # => 0.965 0.58
```

Un 96,5 % de probabilidad de que B sea mejor, y una pérdida esperada, si eliges B y resulta peor, de 0,58 compras cada 10.000 visitas. El p-valor de una cola del capítulo 14 es 0,068/2 = 0,034, y 1 − 0,965 = 0,035. Con prioris planas y muestras grandes, «la probabilidad de que B sea peor» y el p-valor de una cola casi coinciden, pero se leen distinto: el p-valor es P(datos así | sin diferencia), y el 3,5 % es P(B peor | datos). El segundo es lo que el jefe quería saber, y la decisión cambia con lo que cueste equivocarse: si cambiar a B es gratis, con un 96,5 % y una pérdida esperada ínfima, adelante; si cuesta un mes de desarrollo, quizá no compense.

Dos cautelas. Con prioris planas, una conversión del 50 % parece tan creíble como una del 4 %; una priori común sacada de otras páginas encogería las dos tasas hacia la misma media y daría un resultado más prudente, una vacuna parcial contra la maldición del ganador del capítulo 14. Y mirar la probabilidad cada día y parar cuando pase del 95 % sesga la estimación hacia los efectos exagerados que provocaron la parada: Bayes no te libra de pensar en cómo vas a parar el experimento.

## Resumen

- La estadística bayesiana trata el parámetro como incierto: **posteriori ∝ priori × verosimilitud**. Responde a «¿qué probabilidad hay de que la tasa pase del 5 %?», que la frecuentista no puede, a cambio de escribir una priori.
- Una **rejilla** sirve con uno o dos parámetros; con más, hacen falta fórmulas o muestreo.
- La **beta-binomial**: Beta(a, b) + k éxitos de n → Beta(a + k, b + n − k). a y b son éxitos y fracasos «ya vistos», y a + b, el peso de la priori. La distribución de la beta es la beta incompleta regularizada, programada con la fracción continua de Lentz.
- **Cero fallos** con priori plana: el límite del 95 % es 1 − 0,05^(1/(n+1)), casi la regla del 3. La priori de **Jeffreys** y la del historial dan límites más bajos; con pocos datos, la priori se nota y hay que decirla.
- **Normal con varianza conocida**: las precisiones se suman y la media de la posteriori pesa priori y datos por su precisión. Reduce el error en promedio si la priori describe bien de dónde salen los casos.
- Un **intervalo creíble** cubre en promedio sobre parámetros que salen de la priori; uno de confianza, para cada valor. Con priori plana se parecen; con una informativa, el creíble falla en los casos que no se parecen a los demás.
- **Metropolis-Hastings** muestrea cualquier posteriori conociéndola salvo una constante: propone, acepta con mín(1, f(y)/f(x)), y el equilibrio detallado garantiza el reparto. Hay que descartar el **calentamiento**, buscar una **aceptación** del 20–50 % y medir la **autocorrelación** y el **tamaño efectivo**, que es el que fija el error.
- En un **test A/B**, P(B > A) sale de muestras de dos betas; con prioris planas, 1 − P(B > A) se parece al p-valor de una cola, pero responde a la pregunta que importa.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Con la priori del historial, Beta(2, 98), compara la posteriori tras 3 defectuosas de 50 con la que queda tras 30 de 500. Las dos tienen una tasa observada del 6 %. ¿Por qué se parecen tan poco?</summary>

Con 30 de 500, la posteriori es Beta(32, 568):

```python
for malas, n in ((3, 50), (30, 500)):
    a, b = 2 + malas, 98 + n - malas
    print(n, round(a / (a + b), 4), round(1 - beta_inc(a, b, 0.05), 3))
```

```text
50 0.0333 0.129
500 0.0533 0.624
```

La priori «vale» 100 placas (a + b = 100). Frente a 50 placas nuevas, pesa el doble que los datos, y la media de la posteriori, 3,3 %, queda más cerca del 2 % que del 6 %. Frente a 500, pesa la sexta parte, y la media sube al 5,3 %; la probabilidad de que la tasa pase del 5 % salta del 13 % al 62 %. La media de la posteriori pesa la de la priori y la observada con pesos a + b y n: con datos suficientes, la priori deja de importar.
</details>

<details class="ej" markdown="1">
<summary>2. Un enlace pierde 2, 4, 3, 1, 5, 3, 2 y 4 paquetes en ocho minutos (Poisson de tasa λ por minuto). Con una priori plana en λ > 0, la posteriori es una gamma de forma 1 + Σxᵢ y tasa n, con media 25/8 y desviación típica 5/8. Compruébalo con Metropolis-Hastings, eligiendo tú el paso.</summary>

La log-posteriori es Σ(xᵢ·ln λ − λ) salvo constantes (los xᵢ! no dependen de λ), con λ > 0. La cadena es la misma de antes con un solo parámetro:

```python
PERDIDOS = [2, 4, 3, 1, 5, 3, 2, 4]


def log_post_poisson(lam):
    return sum(PERDIDOS) * math.log(lam) - len(PERDIDOS) * lam if lam > 0 else -math.inf


azar = random.Random(2030)
lam, l_lam = 3.0, log_post_poisson(3.0)
muestras, aceptados = [], 0
for _ in range(30_000):
    nuevo = lam + azar.gauss(0, 1.0)
    l_nuevo = log_post_poisson(nuevo)
    if math.log(azar.random()) < l_nuevo - l_lam:
        lam, l_lam = nuevo, l_nuevo
        aceptados += 1
    muestras.append(lam)
muestras = muestras[1000:]
print(round(aceptados / 30_000, 2), round(fmean(muestras), 2), round(stdev(muestras), 2), round(tamano_efectivo(muestras), -2))
```

```text
0.56 3.12 0.62 5700.0
```

Con un paso de 1 (algo más que la desviación típica de la posteriori, 0,625), la aceptación es del 56 % y las 29.000 muestras valen como unas 5700. La media, 3,12, y la desviación típica, 0,62, coinciden con las de la gamma, 3,125 y 0,625, dentro del error de Monte Carlo (0,625/√5700 ≈ 0,008). Comprobar la cadena contra un caso con fórmula antes de usarla en uno sin ella es la mejor prueba del código: un error de signo en la log-posteriori da una cadena que funciona y una respuesta equivocada.
</details>

<details class="ej" markdown="1">
<summary>3. Un proveedor promete menos de un 1 % de placas defectuosas. Pruebas 200 y no sale ninguna mala. Con una priori plana, ¿qué probabilidad hay de que cumpla? ¿Cuántas placas seguidas sin defectos harían falta para que fuera del 95 %? Compáralo con la regla del 3.</summary>

Con 0 defectuosas de n y priori plana, la posteriori es Beta(1, n + 1), y P(p < x) = 1 − (1 − x)^(n+1):

```python
print(round(1 - 0.99**201, 3), math.ceil(math.log(0.05) / math.log(0.99)) - 1)  # => 0.867 298
```

Con 200 placas sin defectos, la probabilidad de que la tasa sea menor del 1 % es del 87 %: buena señal, pero no la garantía que pedirías para homologar al proveedor. Para llegar al 95 % hace falta (0,99)^(n+1) ≤ 0,05, es decir, n + 1 ≥ ln 0,05/ln 0,99 = 298,1, y n = 298 placas. La regla del 3 dice 3/0,01 = 300, y el cálculo frecuentista exacto de *Fiabilidad y reparación* 2, 299: las tres respuestas son la misma cuenta con matices (la regla redondea −ln 0,05 = 2,996 a 3, y la priori plana suma una placa «ficticia» al exponente). Lo que cambia es la frase: «con un 95 % de probabilidad, la tasa es menor del 1 %» es una afirmación sobre este proveedor, válida si la priori plana te parece razonable; la frecuentista es una afirmación sobre el procedimiento de prueba.
</details>
