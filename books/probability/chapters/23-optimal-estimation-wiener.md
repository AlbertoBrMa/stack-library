# Estimación óptima y filtro de Wiener

El disipador de la planta térmica de *Señales y control* lleva dos sensores: un NTC barato, con 0,5 K de ruido eficaz, y un termopar con su amplificador, con 0,2 K. ¿Qué temperatura le das al lazo de control? ¿La del termopar? ¿La media? Ninguna de las dos: hay una combinación que se equivoca menos que el mejor de los sensores, y sale de minimizar una varianza con una derivada. Ese cálculo, generalizado, es el hilo de este capítulo: estimar una magnitud que no se ve a partir de medidas con ruido, de la mejor forma posible y diciendo con qué error.

Vas a ver la combinación de sensores con pesos inversos a la varianza; el **estimador lineal de mínimo error cuadrático** (LMMSE), que usa además lo que se sabía antes de medir; los **mínimos cuadrados recursivos**, que actualizan un ajuste medida a medida; el **filtro de Wiener**, que separa señal y ruido en frecuencia, y, de ahí, el **filtro de Kalman**, deducido como un LMMSE que se repite en cada muestra. *Señales y control* presentó el filtro de Kalman como receta en su capítulo 26; aquí verás de dónde sale cada línea, y el capítulo 24 lo aplicará al motor de referencia.

## Dos sensores, una magnitud

Llama T a la temperatura verdadera, Y1 = T + V1 a la lectura del NTC e Y2 = T + V2 a la del termopar, con ruidos de media cero, varianzas σ1² = 0,25 K² y σ2² = 0,04 K² e **independientes** entre sí. Busca una combinación T̂ = w·Y1 + (1 − w)·Y2. Los pesos suman 1 para que la estimación no tenga sesgo: E[T̂] = w·T + (1 − w)·T = T. Su error es w·V1 + (1 − w)·V2, y como los ruidos son independientes, las varianzas se suman (capítulo 9):

Var(T̂ − T) = w²·σ1² + (1 − w)²·σ2²

Una parábola en w. Su derivada, 2·w·σ1² − 2·(1 − w)·σ2², se anula en

w = σ2²/(σ1² + σ2²) = (1/σ1²)/(1/σ1² + 1/σ2²)

Cada sensor pesa en proporción a la **inversa de su varianza**: el termopar, con una varianza 6,25 veces menor, pesa 6,25 veces más. Sustituyendo, la varianza del resultado es 1/(1/σ1² + 1/σ2²): las inversas de las varianzas (las **precisiones**) se suman. Con estos sensores, w = 0,138 y σ = 0,186 K, menos que los 0,2 K del termopar solo:

```python
import cmath
import math
import random

azar = random.Random(2026)
S1, S2 = 0.5, 0.2                       # K: el NTC y el termopar
T_REAL = 60.0
w = S2**2 / (S1**2 + S2**2)
print(round(w, 4), round(math.sqrt(1 / (1 / S1**2 + 1 / S2**2)), 4))  # => 0.1379 0.1857

N = 100_000
errores = {"NTC": 0.0, "termopar": 0.0, "media": 0.0, "óptima": 0.0}
for _ in range(N):
    y1 = T_REAL + azar.gauss(0, S1)
    y2 = T_REAL + azar.gauss(0, S2)
    for nombre, estimacion in (("NTC", y1), ("termopar", y2), ("media", (y1 + y2) / 2), ("óptima", w * y1 + (1 - w) * y2)):
        errores[nombre] += (estimacion - T_REAL) ** 2
print({k: round(math.sqrt(v / N), 4) for k, v in errores.items()})  # => {'NTC': 0.4997, 'termopar': 0.1991, 'media': 0.2691, 'óptima': 0.1851}
```

La media de los dos (0,269 K) es **peor** que el termopar solo: le da al NTC más peso del que merece. La combinación óptima (0,185 K) mejora al termopar un 7 %. Poco, porque el NTC es mucho peor; con dos sensores iguales, la mejora sería de √2. Con n sensores, el resultado es el mismo: pesos proporcionales a 1/σᵢ² y varianza 1/Σ(1/σᵢ²). Es también lo que da la máxima verosimilitud con ruido gaussiano (capítulo 12) y los mínimos cuadrados ponderados con pesos 1/σᵢ² (capítulo 13 de *Álgebra lineal*): tres caminos al mismo número.

![Gráfica del error eficaz de la combinación w·Y1 + (1 − w)·Y2, en kelvin y de 0 a 0,55, frente al peso w del NTC, de 0 a 1. La curva azul, la raíz de w²·0,25 + (1 − w)²·0,04, empieza en 0,2 K con w = 0 (solo el termopar), baja hasta un mínimo de 0,186 K en w = 0,138, marcado con un punto, y sube hasta 0,5 K en w = 1 (solo el NTC). Un punto amarillo en w = 0,5 marca la media simple, con 0,269 K. Dos rectas horizontales grises discontinuas marcan los 0,2 K del termopar y los 0,5 K del NTC.](figures/23-prob-two-sensors.svg "El error de combinar dos sensores: el mínimo está cerca del mejor, pero por debajo de él")

Las hipótesis importan. La primera es la **independencia**: con ruidos correlacionados, el peso óptimo cambia y puede salir negativo, y el capítulo 8 lo trata con dos sensores que comparten un ruido. La segunda, que los dos sensores **no tienen sesgo**. Si el NTC estuviera descalibrado 0,5 K, su contribución añadiría un sesgo de 0,138 · 0,5 = 0,069 K, y el error cuadrático medio pasaría a 0,185² + 0,069² = 0,039 K²: una σ equivalente de 0,198 K, prácticamente la del termopar solo. Promediar reduce el ruido, no el sesgo; un sensor descalibrado se corrige calibrándolo, no promediándolo.

## El estimador lineal de mínimo error cuadrático

Ahora una sola medida, sabiendo algo de antemano. Una resistencia de 10 kΩ al 1 % sale de un lote cuyos valores reparten, con la hipótesis que usan los capítulos 7 a 11 (tolerancia = 3σ), con media 10.000 Ω y σ_X = 33,3 Ω. La mides con un óhmetro barato, con un ruido de σ_V = 50 Ω, y lees 10.040 Ω. ¿Cuánto vale? Leer 10.040 es fiarse solo de la medida (50 Ω de error); decir 10.000, solo del lote (33 Ω). Algo entre medias debería equivocarse menos.

Busca la mejor estimación **lineal** X̂ = a + b·Y, la que minimiza el error cuadrático medio E[(X − a − b·Y)²]. Derivando respecto a a e igualando a cero, E[X − a − b·Y] = 0: el error tiene media cero, a = μ_X − b·μ_Y. Derivando respecto a b, E[(X − a − b·Y)·Y] = 0. Sustituyendo a y usando la covarianza (capítulo 8):

b = Cov(X, Y)/Var(Y),  X̂ = μ_X + (Cov(X, Y)/Var(Y))·(Y − μ_Y)

y el error que queda tiene varianza Var(X) − Cov(X, Y)²/Var(Y) = Var(X)·(1 − ρ²), con ρ la correlación entre X e Y. Es la recta de regresión de X sobre Y, pero con los momentos verdaderos, no estimados de una muestra. En el caso de la resistencia, Y = X + V con V independiente de X, así que Cov(X, Y) = σ_X², Var(Y) = σ_X² + σ_V² y

b = σ_X²/(σ_X² + σ_V²) = 0,308,  X̂ = 10.000 + 0,308·(10.040 − 10.000) = 10.012,3 Ω

La medida mueve la estimación un 31 % de lo que se aparta del nominal, y el error baja a 27,7 Ω, menos que los dos extremos:

```python
MU_R, SIG_R, SIG_V = 10_000.0, 100 / 3, 50.0
b = SIG_R**2 / (SIG_R**2 + SIG_V**2)
print(round(b, 4), round(MU_R + b * (10_040 - MU_R), 1), round(math.sqrt((1 - b) * SIG_R**2), 2))  # => 0.3077 10012.3 27.74
suma = {"medida": 0.0, "nominal": 0.0, "LMMSE": 0.0}
for _ in range(N):
    r = azar.gauss(MU_R, SIG_R)
    y = r + azar.gauss(0, SIG_V)
    for nombre, est in (("medida", y), ("nominal", MU_R), ("LMMSE", MU_R + b * (y - MU_R))):
        suma[nombre] += (est - r) ** 2
print({k: round(math.sqrt(v / N), 2) for k, v in suma.items()})  # => {'medida': 49.83, 'nominal': 33.37, 'LMMSE': 27.78}
```

Es la misma cuenta que la de los dos sensores: el lote es un «sensor» con varianza σ_X² que dice 10.000, y el óhmetro, otro con varianza σ_V² que dice 10.040; b es el peso del óhmetro, inverso a su varianza. Y es también la posterior de la normal con varianza conocida del capítulo 16: si X y V son normales, la estimación LMMSE es exactamente la media de la posterior bayesiana, y además es la **mejor de todas**, lineal o no, porque en el caso normal la esperanza condicionada E[X | Y] es lineal en Y. Sin normalidad, sigue siendo la mejor entre las lineales y solo necesita medias, varianzas y covarianzas, no las distribuciones enteras.

### La geometría: el error es perpendicular a los datos

Las dos condiciones de arriba, E[X − X̂] = 0 y E[(X − X̂)·Y] = 0, dicen que el error es **ortogonal** a 1 y a Y, si se toma como producto escalar entre variables aleatorias ⟨U, W⟩ = E[U·W]. Con ese producto, las variables aleatorias de varianza finita forman un espacio vectorial (de dimensión infinita, pero la geometría es la misma), la norma al cuadrado de un error es su error cuadrático medio, y la mejor estimación lineal es la **proyección** de X sobre el subespacio generado por 1 e Y: el punto más cercano, el que deja el error perpendicular, como en el capítulo 12 de *Álgebra lineal*. Este **principio de ortogonalidad** es la forma más rápida de deducir cualquier estimador lineal óptimo: escribe la forma del estimador y exige que el error sea ortogonal a cada dato.

### Varias magnitudes a la vez

El divisor de referencia de los capítulos 7 a 11 tiene dos resistencias de 10 kΩ al 1 %, R1 y R2, independientes. Con X = (R1, R2), Y = H·X + V (un vector de medidas lineales con ruido de covarianza R) y el principio de ortogonalidad aplicado a cada componente, sale la versión matricial:

X̂ = μ_X + K·(y − H·μ_X),  K = C_XY·C_YY⁻¹,  con C_XY = P·Hᵀ y C_YY = H·P·Hᵀ + R

donde P es la matriz de covarianza de X antes de medir (capítulo 21 de *Álgebra lineal*). La covarianza del error después de medir es P − K·C_XYᵀ. Programado con listas, y aplicado a dos medidas posibles: la suma R1 + R2 con un óhmetro de 20 Ω de ruido, o la tensión de salida, que alrededor del nominal es 2,5 V + (R2 − R1)·5 V/(4·10 kΩ), con un voltímetro de 1 mV:

```python
def traspuesta(a):
    return [list(fila) for fila in zip(*a)]


def producto(a, b):
    return [[sum(x * y for x, y in zip(fila, columna)) for columna in zip(*b)] for fila in a]


def suma_m(a, b, signo=1.0):
    return [[x + signo * y for x, y in zip(fa, fb)] for fa, fb in zip(a, b)]


def inversa(a):
    """Gauss-Jordan con pivote parcial (capítulo 7 de Álgebra lineal)."""
    n = len(a)
    m = [list(fila) + [float(i == j) for j in range(n)] for i, fila in enumerate(a)]
    for c in range(n):
        p = max(range(c, n), key=lambda i: abs(m[i][c]))
        m[c], m[p] = m[p], m[c]
        m[c] = [v / m[c][c] for v in m[c]]
        for i in range(n):
            if i != c:
                m[i] = [v - m[i][c] * u for v, u in zip(m[i], m[c])]
    return [fila[n:] for fila in m]


def lmmse(media, P, H, R, y):
    """Estimación de x y covarianza de su error a partir de y = H·x + v, con Cov(v) = R."""
    C_xy = producto(P, traspuesta(H))
    K = producto(C_xy, inversa(suma_m(producto(H, C_xy), R)))
    prevista = [fila[0] for fila in producto(H, [[m] for m in media])]
    correccion = producto(K, [[yi - pi] for yi, pi in zip(y, prevista)])
    return [m + c[0] for m, c in zip(media, correccion)], suma_m(P, producto(K, traspuesta(C_xy)), -1.0)


def sigma_diferencia(P):
    return math.sqrt(P[0][0] + P[1][1] - 2 * P[0][1])


media, P0 = [MU_R, MU_R], [[SIG_R**2, 0.0], [0.0, SIG_R**2]]
H_SUMA, R_SUMA = [[1.0, 1.0]], [[20.0**2]]
H_SALIDA, R_SALIDA = [[-5 / (4 * MU_R), 5 / (4 * MU_R)]], [[0.001**2]]   # V por ohmio
est, P = lmmse(media, P0, H_SUMA, R_SUMA, [20_050.0])
print([round(v, 1) for v in est], [[round(v, 1) for v in f] for f in P], round(sigma_diferencia(P), 1))  # => [10021.2, 10021.2] [[640.3, -470.8], [-470.8, 640.3]] 47.1
est, P = lmmse(media, P0, H_SALIDA, R_SALIDA, [0.004])                    # 4 mV sobre 2,5 V
print([round(v, 1) for v in est], round(math.sqrt(P[0][0]), 1), round(sigma_diferencia(P), 1))  # => [9984.4, 10015.6] 23.9 7.9
est, P = lmmse(est, P, H_SUMA, R_SUMA, [20_050.0])
print([round(v, 1) for v in est], round(math.sqrt(P[0][0]), 1), round(sigma_diferencia(P), 1))  # => [10005.6, 10036.7] 10.0 7.9
```

Medir la suma (20.050 Ω) reparte el exceso a partes iguales y baja la σ de cada resistencia de 33,3 a 25,3 Ω, pero deja sus errores **negativamente correlacionados** (−470,8 Ω²) y la incertidumbre de la diferencia R2 − R1 exactamente igual que antes: 47,1 Ω. La salida del divisor depende de la diferencia, no de la suma, así que esa medida no sirve para saber cuánto se aparta del nominal. Medir la tensión de salida hace lo contrario: la diferencia queda en 7,9 Ω y cada resistencia apenas mejora. Las dos medidas juntas, aplicadas una detrás de otra (la segunda usa como punto de partida el resultado de la primera), dejan cada resistencia en 10 Ω. Esa actualización medida a medida es la idea de lo que queda de capítulo.

## Mínimos cuadrados recursivos

Un caso conocido: estimar una constante con medidas que van llegando. La media de k medidas se puede actualizar sin guardarlas: x̂ₖ = x̂ₖ₋₁ + (1/k)·(yₖ − x̂ₖ₋₁). La forma es «lo que creía, más una ganancia por la sorpresa»: la **innovación** yₖ − x̂ₖ₋₁, lo que la medida tiene de nuevo. La ganancia 1/k baja con cada medida porque cada una pesa menos frente a todo lo acumulado.

Los **mínimos cuadrados recursivos** (RLS) hacen lo mismo con un modelo lineal yₖ = φₖᵀ·θ + ruido, con φₖ el vector de regresores de la medida k. Guardan la estimación θ̂ y una matriz P proporcional a la covarianza de su error, y en cada medida:

1. la ganancia: K = P·φ/(λ + φᵀ·P·φ);
2. la corrección: θ̂ ← θ̂ + K·(y − φᵀ·θ̂);
3. la covarianza: P ← (P − K·φᵀ·P)/λ.

Con λ = 1 es exactamente la actualización LMMSE de la sección anterior con una sola medida escalar: P hace de covarianza a priori de θ y la ganancia es C_XY/C_YY. El factor de olvido λ < 1 es un añadido práctico: infla P en cada paso para que las medidas viejas pesen menos y el ajuste siga a unos parámetros que cambian despacio (una ganancia que deriva con la temperatura, por ejemplo), con una memoria de unas 1/(1 − λ) medidas. Para empezar sin saber nada, θ̂ = 0 y P = p₀·I con p₀ enorme: una covarianza a priori que dice «cualquier valor me vale».

Compruébalo con la Pt100 del capítulo 13 de *Álgebra lineal* (y del capítulo 15 de este libro): sus 21 medidas, generadas del mismo modo, introducidas de una en una. Los regresores son 1, T/100 y (T/100)², escalados para que las tres columnas tengan tamaños parecidos:

```python
R0_IEC, A_IEC, B_IEC = 100.0, 3.9083e-3, -5.775e-7
temps = [10.0 * k for k in range(21)]
azar_pt = random.Random(2026)
medidas = [R0_IEC * (1 + A_IEC * t + B_IEC * t * t) + azar_pt.gauss(0, 0.05) for t in temps]


def rls(filas, ys, p0, olvido=1.0):
    n = len(filas[0])
    theta = [0.0] * n
    P = [[p0 * (i == j) for j in range(n)] for i in range(n)]
    for phi, y in zip(filas, ys):
        P_phi = [sum(P[i][j] * phi[j] for j in range(n)) for i in range(n)]
        K = [v / (olvido + sum(f * p for f, p in zip(phi, P_phi))) for v in P_phi]
        innovacion = y - sum(f * t for f, t in zip(phi, theta))
        theta = [t + k * innovacion for t, k in zip(theta, K)]
        P = [[(P[i][j] - K[i] * P_phi[j]) / olvido for j in range(n)] for i in range(n)]
    return theta


filas = [[1.0, t / 100, (t / 100) ** 2] for t in temps]
for p0 in (1e6, 1e12):
    c0, c1, c2 = rls(filas, medidas, p0)
    print(f"{p0:.0e}", round(c0, 4), round(c1 / 100 / c0 * 1e3, 6), round(c2 / 1e4 / c0 * 1e7, 4))
```

```text
1e+06 100.0093 3.901774 -5.4468
1e+12 100.0093 3.901774 -5.4469
```

Con p₀ = 10¹², el RLS da los mismos R₀ = 100,0093 Ω, A = 3,901774·10⁻³ y B = −5,4469·10⁻⁷ que el ajuste de golpe de *Álgebra lineal*. Con p₀ = 10⁶, la última cifra de B se mueve: ese p₀ es una covarianza a priori que, aunque grande, todavía tira un poco de los parámetros hacia cero. Es la regularización de la regresión *ridge* vista desde el otro lado, y un recordatorio de que el RLS no «empieza sin saber nada»: empieza sabiendo P₀.

## El filtro de Wiener

Ahora la magnitud que se quiere estimar no es una constante, sino una señal que cambia: X[n], medida con ruido blanco, Y[n] = X[n] + V[n]. El ejemplo es el AR(1) de referencia del capítulo 17, X[n] = 0,9·X[n − 1] + W[n], con σ_X = 1, medido con un ruido de σ_V = 1: la relación señal-ruido es 0 dB, el ruido es tan grande como la señal. Un filtro paso bajo ayudará, porque el AR(1) tiene casi toda su potencia en frecuencias bajas y el ruido blanco la reparte por igual. ¿Qué filtro exactamente?

Norbert Wiener lo resolvió durante la Segunda Guerra Mundial, trabajando en la predicción de la trayectoria de los aviones. Busca el filtro lineal e invariante h que minimiza E[(X[n] − (h ∗ Y)[n])²], conocidas las densidades espectrales de la señal, S_X(f), y del ruido, S_V(f), con la señal y el ruido estacionarios e incorrelados entre sí. El principio de ortogonalidad, ahora con infinitos datos, dice que el error tiene que ser incorrelado con todas las muestras de Y; pasado a frecuencia con Wiener-Khinchin (capítulo 18), si se permite usar muestras pasadas y **futuras**, la respuesta es

H(f) = S_X(f)/(S_X(f) + S_V(f))

Una ganancia entre 0 y 1 en cada frecuencia: cerca de 1 donde la señal domina al ruido, cerca de 0 donde el ruido domina, y 1/2 donde son iguales. Es el reparto de confianza de los dos sensores, frecuencia a frecuencia. El error cuadrático que queda es la integral de S_X·S_V/(S_X + S_V) en frecuencia. Para el AR(1), con densidades **bilaterales** en f de −1/2 a 1/2 ciclos por muestra, S_X(f) = σ_W²/|1 − a·e^(−j2πf)|² y S_V = σ_V² = 1.

![Dos gráficas, una encima de otra, frente a la frecuencia de 0 a 0,5 ciclos por muestra. Arriba, con el eje vertical logarítmico de 0,01 a 100, la densidad espectral bilateral del AR(1) con a = 0,9 en azul, que empieza en 19 en frecuencia cero y baja hasta 0,053 en 0,5, y la del ruido blanco de medida en amarillo, una recta horizontal en 1; se cruzan hacia 0,07 ciclos por muestra. Abajo, de 0 a 1, la ganancia del filtro de Wiener, S_X/(S_X + S_V), en azul: empieza en 0,95, pasa por 0,5 donde las dos densidades se cruzan y baja hasta 0,05 en 0,5 ciclos por muestra.](figures/23-prob-wiener-spectra.svg "El filtro de Wiener deja pasar cada frecuencia en proporción a cuánto domina la señal al ruido")

El filtro no causal se aplica a un registro ya grabado: transformada de Fourier (la FFT recursiva del capítulo 6 de *Señales y control*), multiplicar por H, transformada inversa. Con 4096 muestras generadas con su propio generador (semilla 2027, para que la figura de más abajo pueda repetirlas):

```python
A_AR, N_AR = 0.9, 4096
SIGMA_W = math.sqrt(1 - A_AR**2)                  # para que σ_X = 1
azar_ar = random.Random(2027)
xk = azar_ar.gauss(0, 1.0)                        # arranca ya en régimen
x = []
for _ in range(N_AR):
    xk = A_AR * xk + azar_ar.gauss(0, SIGMA_W)
    x.append(xk)
y = [v + azar_ar.gauss(0, 1.0) for v in x]


def fft(v):
    n = len(v)
    if n == 1:
        return [complex(v[0])]
    pares, impares = fft(v[0::2]), fft(v[1::2])
    salida = [0j] * n
    for k in range(n // 2):
        t = cmath.exp(-2j * math.pi * k / n) * impares[k]
        salida[k], salida[k + n // 2] = pares[k] + t, pares[k] - t
    return salida


def ifft(espectro):
    return [z.conjugate() / len(espectro) for z in fft([z.conjugate() for z in espectro])]


def S_X(f):
    return SIGMA_W**2 / abs(1 - A_AR * cmath.exp(-2j * math.pi * f)) ** 2


def ecm(estimacion):
    return sum((e - v) ** 2 for e, v in zip(estimacion, x)) / len(x)


frecuencias = [k / N_AR if k < N_AR // 2 else k / N_AR - 1 for k in range(N_AR)]
Y = fft(y)
x_wiener = [z.real for z in ifft([S_X(f) / (S_X(f) + 1.0) * Yk for f, Yk in zip(frecuencias, Y)])]
M = 20_000
teoria = sum(S_X(f) / (S_X(f) + 1.0) for f in [(k + 0.5) / M - 0.5 for k in range(M)]) / M
print(round(ecm(y), 3), round(ecm(x_wiener), 3), round(teoria, 4))  # => 0.992 0.207 0.2179
```

El error cuadrático baja de 0,992 (la medida tal cual) a 0,207, cerca de los 0,218 de la teoría (el producto circular de la FFT y la propia muestra explican la diferencia). Cinco veces menos error. Pero el filtro es **no causal**: para estimar X[n] usa Y[n + 1], Y[n + 2]… Sirve para limpiar un registro grabado (los datos de una prueba, una señal de un ensayo) y no sirve para un lazo de control, que necesita la estimación ahora. Wiener también resolvió el caso causal, con una factorización espectral que no se verá aquí; para este ejemplo hay un camino mucho más corto.

## Del filtro de Wiener al de Kalman

Rudolf Kálmán, en 1960, planteó el mismo problema de otra forma: en lugar de espectros, un **modelo de estado**. El AR(1) ya lo es: X[n] = a·X[n − 1] + W[n], con W de varianza Q = σ_W², medido como Y[n] = X[n] + V[n], con V de varianza R. Supón que, tras la muestra n − 1, tienes una estimación x̂ con un error de varianza P, y que ese error es incorrelado con los ruidos que vienen. Dos pasos:

1. **Predecir.** Antes de ver Y[n], la mejor estimación de X[n] = a·X[n − 1] + W[n] es x̂⁻ = a·x̂ (W tiene media cero y no se puede prever), y su error, a·(X[n − 1] − x̂) + W[n], tiene varianza P⁻ = a²·P + Q: la incertidumbre crece con la del modelo.
2. **Corregir.** Ahora llega Y[n] = X[n] + V[n], y es exactamente el problema de la resistencia: un conocimiento previo con media x̂⁻ y varianza P⁻, y una medida con ruido de varianza R. La LMMSE da x̂ = x̂⁻ + K·(Y[n] − x̂⁻), con K = P⁻/(P⁻ + R), y deja un error de varianza P = (1 − K)·P⁻.

Esa es la receta del capítulo 26 de *Señales y control*, ahora con su justificación: cada corrección es una proyección, y la predicción propaga media y varianza por el modelo. Con más estados, P es una matriz de covarianza, la predicción es P⁻ = A·P·Aᵀ + Q (la covarianza de una transformación lineal, capítulo 8) y la corrección es la función `lmmse` de este capítulo, con H en el papel de la C de *Señales y control*. Con ruidos normales, el filtro de Kalman da la esperanza condicionada a todas las medidas pasadas: el mejor estimador posible. Sin normalidad, el mejor estimador **lineal** de los que solo usan el pasado.

En régimen permanente, la ganancia deja de cambiar y el filtro de Kalman se convierte en un filtro lineal invariante y causal de primer orden: x̂[n] = a·x̂[n − 1] + K·(Y[n] − a·x̂[n − 1]). Ese es, para este ejemplo, el filtro de Wiener causal. Compruébalo con las mismas muestras, empezando con P = 1, la varianza del AR(1), que es lo que se sabe antes de la primera medida:

```python
Q_AR, R_AR = SIGMA_W**2, 1.0
P, ganancias = 1.0, []
estimacion, x_kalman = 0.0, []
for yk in y:
    P_pred = A_AR**2 * P + Q_AR
    K = P_pred / (P_pred + R_AR)
    prediccion = A_AR * estimacion
    estimacion = prediccion + K * (yk - prediccion)
    P = (1 - K) * P_pred
    ganancias.append(K)
    x_kalman.append(estimacion)
print([round(ganancias[i], 4) for i in (0, 1, 2, 5, 30)], round(P, 4), round(ecm(x_kalman), 3))  # => [0.5, 0.373, 0.3298, 0.3051, 0.3036] 0.3036 0.297


def media_movil(valores, m):
    return [sum(valores[max(0, k - m + 1):k + 1]) / len(valores[max(0, k - m + 1):k + 1]) for k in range(len(valores))]


print([round(ecm(media_movil(y, m)), 3) for m in (2, 4, 6, 8)])  # => [0.536, 0.399, 0.415, 0.453]
```

La ganancia empieza en 0,5 (la primera medida vale tanto como lo que se sabía) y se estabiliza en 0,3036 en unas pocas muestras; el filtro promete un error de varianza P = 0,3036 y consigue 0,297. Es peor que los 0,207 del filtro no causal, que ve el futuro, y mejor que cualquier media móvil de las últimas m muestras (la mejor, con m = 4, da 0,399): con el mismo coste, una multiplicación y una suma por muestra, el filtro que sale del modelo gana a la media móvil que se elige a ojo. Fíjate en que P y K salen iguales: con R = 1, P = (1 − K)·P⁻ = K·R. (El filtro no causal también tiene versión con modelo de estado, que el ejercicio 3 presenta; con ella está hecha la figura, sin FFT.)

El filtro de Kalman tiene además lo que al de Wiener le falta: funciona sin estacionariedad (la ganancia cambia con el tiempo, como en el arranque), con sensores que llegan a ritmos distintos, con entradas conocidas (la tensión que se aplica al motor) y con varios estados, todo con la misma receta. Y necesita lo mismo: un modelo y las varianzas de su error (Q) y de la medida (R). Si el modelo está mal, el filtro se equivoca con mucha seguridad, y la herramienta para darse cuenta es la innovación, que el capítulo 24 vigila.

![Gráfica de 150 muestras del AR(1) con a = 0,9 medido con ruido de la misma potencia. La señal verdadera, una curva azul que sube y baja despacio entre −2 y 2; las medidas, puntos grises dispersos alrededor de ella, con desviaciones de hasta 2 o 3; el filtro de Kalman causal, una curva amarilla que sigue a la señal con un pequeño retraso y algo de ruido; y el suavizado no causal, equivalente al filtro de Wiener, una curva gris oscura discontinua más pegada a la señal y sin retraso.](figures/23-prob-wiener-time.svg "El AR(1) con ruido: el filtro causal sigue a la señal con retraso; el no causal, que ve el futuro, se pega más")

## Con el ordenador: suavizar una métrica sin adivinar el factor

Un panel muestra la latencia mediana de un servicio minuto a minuto. La latencia de verdad deriva despacio (más carga, una caché que se calienta, un despliegue) y cada minuto trae además su ruido de muestreo. Para la alarma, se suaviza con una media exponencial, x̂ ← x̂ + α·(y − x̂), y la pregunta de siempre es qué α poner. La respuesta sale del capítulo: la media exponencial es el filtro de Kalman en régimen del modelo de **nivel local**, un paseo aleatorio medido con ruido:

X[n] = X[n − 1] + W[n],  Y[n] = X[n] + V[n],  Var(W) = q,  Var(V) = r

En régimen, P⁻ = P + q y P = (1 − K)·P⁻ dan la ecuación P⁻² − q·P⁻ − q·r = 0, así que P⁻ = (q + √(q² + 4·q·r))/2 y el α óptimo es K = P⁻/(P⁻ + r). Solo depende del cociente q/r. Falta estimar q y r de los propios datos, y hay un truco: las diferencias a distancia m, Y[n] − Y[n − m], suman m pasos del paseo y dos ruidos de medida, así que su varianza es m·q + 2·r. Una recta frente a m da q por la pendiente y 2·r por la ordenada en el origen. Con 5000 minutos sintéticos de un nivel que empieza en 50 ms, con q = (0,5 ms)² y r = (4 ms)²:

```python
Q_NIVEL, R_NIVEL = 0.5**2, 4.0**2
azar_nivel = random.Random(2026)
nivel, niveles, lecturas = 50.0, [], []
for _ in range(5000):
    nivel += azar_nivel.gauss(0, math.sqrt(Q_NIVEL))
    niveles.append(nivel)
    lecturas.append(nivel + azar_nivel.gauss(0, math.sqrt(R_NIVEL)))


def varianza_diferencias(valores, m):
    d = [valores[k] - valores[k - m] for k in range(m, len(valores))]
    return sum(v * v for v in d) / len(d)


distancias = list(range(1, 31))
varianzas = [varianza_diferencias(lecturas, m) for m in distancias]
m_med, v_med = sum(distancias) / 30, sum(varianzas) / 30
q_est = sum((m - m_med) * (v - v_med) for m, v in zip(distancias, varianzas)) / sum((m - m_med) ** 2 for m in distancias)
r_est = (v_med - q_est * m_med) / 2
print(round(math.sqrt(q_est), 3), round(math.sqrt(r_est), 3))  # => 0.525 3.936


def alfa_optimo(q, r):
    p_pred = (q + math.sqrt(q * q + 4 * q * r)) / 2
    return p_pred / (p_pred + r)


def error_suavizado(alfa):
    est, suma = lecturas[0], 0.0
    for k, (y_k, x_k) in enumerate(zip(lecturas, niveles)):
        est += alfa * (y_k - est)
        if k >= 100:
            suma += (est - x_k) ** 2
    return math.sqrt(suma / (len(lecturas) - 100))


alfa = alfa_optimo(q_est, r_est)
print(round(alfa, 4), round(alfa_optimo(Q_NIVEL, R_NIVEL), 4))  # => 0.1247 0.1174
for a in (1.0, 0.3, alfa, 0.05):
    print(round(a, 4), round(error_suavizado(a), 3))
```

```text
1.0 3.95
0.3 1.757
0.1247 1.364
0.05 1.62
```

Las estimaciones, √q = 0,525 ms y √r = 3,94 ms, están cerca de los 0,5 y 4 de verdad, y el α que sale de ellas, 0,125, del óptimo con los valores verdaderos, 0,117. Con ese α, el nivel estimado se equivoca 1,36 ms; sin suavizar, 3,95 ms (el ruido de cada minuto); con el α = 0,3 que se elige «para que no se mueva mucho», 1,76 ms, y con un α = 0,05 «para que sea muy estable», 1,62 ms: demasiado lento para seguir los cambios de verdad. El óptimo reparte el error entre el ruido que deja pasar y el retraso que añade, y ese reparto lo deciden q y r, que los propios datos dicen. (Con la distancia 1 sola, q saldría de restar dos números grandes y ruidosos, porque aquí es cien veces menor que 2·r; la recta con 30 distancias es mucho más estable.)

## Resumen

- Dos medidas independientes y sin sesgo de la misma magnitud se combinan con **pesos inversos a su varianza**; la varianza del resultado es 1/Σ(1/σᵢ²), menor que la del mejor sensor. Promediar no corrige sesgos.
- El **estimador lineal de mínimo error cuadrático** de X a partir de Y es X̂ = μ_X + (Cov(X, Y)/Var(Y))·(Y − μ_Y), con error de varianza Var(X)·(1 − ρ²). Solo necesita medias y covarianzas; con variables normales, es el mejor estimador de todos y coincide con la media posterior del capítulo 16.
- **Principio de ortogonalidad**: el error óptimo es incorrelado con todos los datos; geométricamente, la estimación es la proyección de X sobre lo que generan los datos.
- Versión vectorial: K = P·Hᵀ·(H·P·Hᵀ + R)⁻¹ y covarianza del error P − K·H·P. Una medida informa solo en las direcciones que ve: la suma de dos resistencias no dice nada de su diferencia.
- Los **mínimos cuadrados recursivos** actualizan un ajuste medida a medida con la ganancia LMMSE; con p₀ muy grande coinciden con el ajuste de golpe, y el factor de olvido les da una memoria finita.
- El **filtro de Wiener** no causal es H(f) = S_X/(S_X + S_V): cinco veces menos error en el AR(1) a 0 dB, pero necesita el futuro.
- El **filtro de Kalman** es una predicción con el modelo (P⁻ = A·P·Aᵀ + Q) seguida de una corrección LMMSE con la medida. En régimen permanente, para un modelo estacionario, es el filtro de Wiener causal.
- La media exponencial es el Kalman del **nivel local**; su α óptimo depende de q/r, que se estiman con la varianza de las diferencias a varias distancias.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Añades al disipador un tercer sensor, el diodo de temperatura de un microcontrolador, con 2 K de ruido eficaz. ¿Cuánto mejora la estimación combinada? ¿Y si además tiene un sesgo de 1 K?</summary>

Sin sesgo, la precisión total pasa de 1/0,25 + 1/0,04 = 29 K⁻² a 29 + 1/4 = 29,25 K⁻²:

```python
precisiones = [1 / 0.5**2, 1 / 0.2**2, 1 / 2.0**2]
sigma = math.sqrt(1 / sum(precisiones))
peso_diodo = precisiones[2] / sum(precisiones)
print(round(math.sqrt(1 / sum(precisiones[:2])), 4), round(sigma, 4), round(peso_diodo, 4))  # => 0.1857 0.1849 0.0085
print(round(math.sqrt(sigma**2 + (peso_diodo * 1.0) ** 2), 4))  # => 0.1851
```

La σ baja de 0,1857 a 0,1849 K: un sensor sin sesgo e independiente siempre mejora la combinación, aunque sea muy poco, porque la varianza 1/Σ(1/σᵢ²) baja con cada término que se añade. Con un sesgo de 1 K, su peso de 0,0085 mete un sesgo de 0,0085 K y el error total sube a 0,1851 K, todavía por debajo de 0,1857 por los pelos. Con un sesgo de 2 K ya empeoraría. La regla práctica: un sensor mucho peor que los demás aporta poco, y si no está calibrado, puede restar.
</details>

<details class="ej" markdown="1">
<summary>2. El offset de un sensor es 1,00 mV hasta la medida 500 y salta a 1,50 mV después; cada medida tiene 0,2 mV de ruido. Estímalo con mínimos cuadrados recursivos (un solo parámetro, φ = 1) con factor de olvido 1 y 0,98. ¿Cuánto tardan en seguir el salto y con qué ruido?</summary>

```python
azar_off = random.Random(2027)
offset = [1.0 if k < 500 else 1.5 for k in range(1000)]
lect = [o + azar_off.gauss(0, 0.2) for o in offset]


def rls_escalar(ys, olvido):
    theta, P, salida = 0.0, 1e6, []
    for y_k in ys:
        K = P / (olvido + P)
        theta += K * (y_k - theta)
        P = (1 - K) * P / olvido
        salida.append(theta)
    return salida


for olvido in (1.0, 0.98):
    est = rls_escalar(lect, olvido)
    tarda = next((k - 500 for k in range(500, 1000) if est[k] > 1.4), None)
    ruido = math.sqrt(sum((est[k] - 1.0) ** 2 for k in range(300, 500)) / 200)
    print(olvido, round(est[999], 3), tarda, round(ruido, 4))
```

```text
1.0 1.24 None 0.0213
0.98 1.495 75 0.0241
```

Con λ = 1, el RLS es la media de todas las medidas: después de 500 medidas nuevas todavía da 1,24 mV, casi la media de los dos tramos, y no llega a 1,4 dentro de la prueba (`None`). Con λ = 0,98, la memoria es de unas 1/(1 − 0,98) = 50 medidas: pasa de 1,4 a las 75 medidas del salto, a cambio de un ruido de 0,024 mV en la estimación antes del salto (la teoría para una media exponencial con esa memoria da 0,2·√((1 − λ)/(1 + λ)) = 0,028 mV), frente a 0,021 mV con λ = 1, que a esas alturas ya promedia cientos de medidas. De hecho, el RLS con olvido es un filtro de Kalman con un ruido de proceso implícito que infla P en cada paso.
</details>

<details class="ej" markdown="1">
<summary>3. En el registro de un ensayo del motor quieres la mejor estimación posible de la velocidad para analizarla después, y en el firmware quieres la mejor estimación para el lazo de velocidad. ¿Usarías el mismo filtro en los dos casos?</summary>

No. En el análisis posterior, todas las muestras están disponibles, y una estimación que use también las muestras futuras (el filtro de Wiener no causal, o su equivalente con un modelo de estado, el **suavizador** de Rauch-Tung-Striebel, que pasa un filtro de Kalman hacia delante y corrige hacia atrás) se equivoca menos: en el AR(1) de este capítulo, 0,207 frente a 0,297 de error cuadrático. En el lazo de control, la estimación de la muestra n solo puede usar hasta la muestra n, y cada muestra de retraso que se añada para «ver el futuro» es retardo dentro del lazo, que resta margen de fase (capítulo 21 de *Señales y control*). Ahí va el filtro causal, el de Kalman, y la comparación justa no es con el suavizador, sino con lo que se usaba antes: las diferencias del encoder o un observador con polos elegidos a ojo. Es lo que mide el capítulo 24.
</details>
