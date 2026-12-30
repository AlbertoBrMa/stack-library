# Ruido a través de sistemas lineales

El ruido nunca se mide tal como nace: pasa antes por un amplificador, un filtro antialias, el propio ancho de banda del ADC, un promedio en el firmware. Cada uno de esos bloques es un sistema lineal, y la pregunta práctica es siempre la misma: **si entra un ruido con esta densidad, ¿cuánto sale?** El capítulo 23 de *Electrónica analógica* usó la respuesta sin demostrarla («el ancho de banda equivalente de ruido de un primer orden es π/2 veces su corte»); el capítulo 2 de *Señales y control*, la regla de que promediar N lecturas divide el ruido entre √N, con la advertencia de que solo vale si son independientes. Aquí vas a ver de dónde sale todo eso y dónde se rompe.

Lo central es una fórmula, **S_Y = |H|²·S_X**, demostrada y simulada con ruido blanco por un RC. De ella salen el **ancho de banda equivalente de ruido** de un RC y de un segundo orden, el resultado más sorprendente de este tema, el **ruido kT/C** (el de un condensador muestreado, que no depende de la resistencia), y la explicación de por qué promediar deja de servir con **ruido 1/f**, con la herramienta que se usa para medirlo, la **varianza de Allan**. El capítulo termina eligiendo cuánto tiempo promediar un sensor que deriva.

## Lo que sale de un filtro

Un sistema lineal e invariante en el tiempo (capítulo 3 de *Señales y control*) en tiempo discreto queda descrito por su respuesta al impulso h[i]: la salida es la convolución

Y[n] = Σ_i h[i]·X[n − i]

Si la entrada es un proceso estacionario, la salida también lo es, y sus dos funciones se calculan a partir de las de la entrada. La media, por linealidad de la esperanza: E[Y] = Σ_i h[i]·μ_X = H(0)·μ_X, la ganancia en continua por la media. La autocorrelación, multiplicando dos salidas y tomando esperanzas término a término:

R_Y[k] = E[Y[n + k]·Y[n]] = Σ_i Σ_j h[i]·h[j]·E[X[n + k − i]·X[n − j]] = Σ_i Σ_j h[i]·h[j]·R_X[k − i + j]

Con ruido blanco a la entrada, R_X[m] = σ²·δ[m] y de la doble suma solo quedan los términos con j = i − k:

R_Y[k] = σ²·Σ_i h[i]·h[i + k],       Var(Y) = R_Y[0] = σ²·Σ_i h[i]²

La autocorrelación de la salida es la **autocorrelación de la respuesta al impulso**, y la potencia de ruido que sale es σ² por la energía de h. Un ejemplo que se calcula a mano: la media móvil de M = 8 muestras, h[i] = 1/8 para i = 0…7. Su energía es 8·(1/8)² = 1/8, y R_Y[k] = σ²·(8 − |k|)/64, un triángulo que se anula a partir de k = 8, donde las dos ventanas ya no comparten muestras:

```python
import cmath
import itertools
import math
import random
import statistics

gen = random.Random(2026)
x = [gen.gauss(0, 1) for _ in range(100_000)]
M = 8
y = [sum(x[i - M + 1:i + 1]) / M for i in range(M - 1, len(x))]


def media_producto(señal, k):
    return statistics.fmean(señal[i] * señal[i + k] for i in range(len(señal) - k))


print([round(media_producto(y, k), 4) for k in (0, 3, 8)])  # => [0.1251, 0.0781, 0.0004]
print([round((M - k) / M ** 2, 4) for k in (0, 3, 8)])  # => [0.125, 0.0781, 0.0]
```

Varianza 1/8: la media de 8 muestras independientes divide la desviación entre √8, la regla del capítulo 2 de *Señales y control*. Pero la salida ya no es blanca: muestras de la media móvil separadas menos de 8 comparten entradas.

## S_Y = |H|²·S_X

Ahora en frecuencia. La densidad espectral es la transformada de la autocorrelación (capítulo 18). La fórmula de R_Y es una doble convolución: R_X convolucionada con h y con h invertida en el tiempo. Una convolución se convierte en un producto al transformar (capítulo 5 de *Señales y control*), y la transformada de h invertida es el conjugado H*(f). Así que

S_Y(f) = H(f)·H*(f)·S_X(f) = |H(f)|²·S_X(f)

Es la fórmula más útil de este capítulo. El filtro actúa sobre la **potencia** de cada frecuencia con el cuadrado del módulo de su respuesta: la fase no importa, y frecuencias distintas no se mezclan. Si el ruido de entrada es blanco, la salida tiene la forma de |H|²: un filtro **colorea** el ruido, y ese es el modo habitual de fabricar el ruido de un color concreto.

Compruébalo con el RC discreto, y[n] = a·y[n − 1] + (1 − a)·x[n], con a = e^(−1/20) (una constante de tiempo de 20 muestras), excitado con ruido blanco de σ = 1 y fs = 1. Su respuesta en frecuencia es H(f) = (1 − a)/(1 − a·e^(−j·2π·f)). La densidad de Welch de la salida (las funciones `fft` y `welch` del capítulo 18, copiadas; en el bloque siguiente) dividida por |H|² debería dar la densidad unilateral de la entrada, 2:

```python
def invertir_bits(i, bits):
    r = 0
    for _ in range(bits):
        r = (r << 1) | (i & 1)
        i >>= 1
    return r


def fft(x):
    n = len(x)
    if n == 0 or n & (n - 1):
        raise ValueError(f"la FFT radix-2 necesita una potencia de dos, no {n} muestras")
    bits = n.bit_length() - 1
    a = [complex(x[invertir_bits(i, bits)]) for i in range(n)]
    giro = [cmath.exp(-2j * math.pi * k / n) for k in range(n // 2)]
    tam = 2
    while tam <= n:
        mitad, paso = tam // 2, n // tam
        for inicio in range(0, n, tam):
            for k in range(mitad):
                t = giro[k * paso] * a[inicio + k + mitad]
                a[inicio + k + mitad] = a[inicio + k] - t
                a[inicio + k] += t
        tam *= 2
    return a


def hann(n):
    return [0.5 - 0.5 * math.cos(2 * math.pi * i / n) for i in range(n)]


def welch(x, fs, largo):
    """Densidad unilateral por Welch (Hann, solape del 50 %): frecuencias, densidad, trozos."""
    w = hann(largo)
    energia = sum(v * v for v in w)
    acumulado = [0.0] * (largo // 2 + 1)
    trozos = 0
    for inicio in range(0, len(x) - largo + 1, largo // 2):
        trozo = x[inicio:inicio + largo]
        media = sum(trozo) / largo
        espectro = fft([(v - media) * wi for v, wi in zip(trozo, w)])
        for i in range(largo // 2 + 1):
            acumulado[i] += abs(espectro[i]) ** 2
        trozos += 1
    densidad = [2 * a / (trozos * fs * energia) for a in acumulado]
    densidad[0] /= 2
    densidad[-1] /= 2
    return [i * fs / largo for i in range(largo // 2 + 1)], densidad, trozos


A_RC = math.exp(-1 / 20)


def h2_rc(f):
    return (1 - A_RC) ** 2 / abs(1 - A_RC * cmath.exp(-2j * math.pi * f)) ** 2


salida = list(itertools.accumulate(x, lambda v, xi: A_RC * v + (1 - A_RC) * xi, initial=0.0))
f, densidad, trozos = welch(salida, 1.0, 1024)
for f_inicio in (1 / 256, 1 / 64, 1 / 16, 1 / 4):
    banda = [d / h2_rc(fi) for fi, d in zip(f, densidad) if f_inicio <= fi < 2 * f_inicio]
    print(round(f_inicio, 4), round(statistics.fmean(banda), 2))
```

```text
0.0039 2.12
0.0156 1.97
0.0625 1.99
0.25 1.99
```

En cada octava, de 0,004 a 0,5 ciclos por muestra, la densidad medida dividida por |H|² da 2 con un error de pocos por ciento, aunque |H|² recorre casi tres décadas en ese intervalo. (`itertools.accumulate` con una función de dos argumentos aplica la recurrencia del filtro muestra a muestra.)

![Gráfica en ejes logarítmicos de la densidad espectral unilateral de la salida del RC discreto con una constante de tiempo de 20 muestras, excitado con ruido blanco de σ = 1, de 10⁻³ a 0,5 ciclos por muestra. La estimación de Welch, en azul, sigue a la curva teórica 2·|H(f)|², en discontinua: plana en 2 hasta unos 0,008 ciclos por muestra, la frecuencia de corte 1/(2π·20), y cayendo después una década de densidad por década de frecuencia hasta 0,0013 cerca de Nyquist. Una línea horizontal gris en 2 marca la densidad de la entrada.](figures/19-prob-rc-psd.svg "El RC colorea el ruido blanco: la densidad de salida es la de entrada por |H|²")

## El ancho de banda equivalente de ruido

Con ruido blanco de densidad unilateral G₀ a la entrada, la potencia de ruido a la salida es

σ_Y² = ∫ |H(f)|²·G₀ df = G₀·|H(0)|²·B_n,       B_n = (1/|H(0)|²)·∫ |H(f)|² df, de 0 a ∞

B_n es el **ancho de banda equivalente de ruido** (*equivalent noise bandwidth*, ENBW): el ancho de un filtro rectangular ideal, con la misma ganancia en continua, que dejaría pasar la misma potencia de ruido. Sirve para que el ruido de cualquier filtro se calcule como el de un rectángulo: densidad por ganancia al cuadrado por B_n. Para un RC de corte f_c = 1/(2π·RC), |H|² = 1/(1 + (f/f_c)²), y la integral se hace con el arcotangente (es una integral impropia convergente, capítulo 15 de *Cálculo*):

B_n = ∫ df/(1 + (f/f_c)²) = f_c·[arctan(f/f_c)] de 0 a ∞ = f_c·π/2

El π/2 del capítulo 23 de *Electrónica analógica*: un primer orden deja pasar un 57 % más de ruido que un rectángulo con el mismo corte, porque su caída de −20 dB por década es lenta y la cola aporta. Escrito con la constante de tiempo, B_n = 1/(4·RC). Para un segundo orden paso bajo, H(s) = ω₀²/(s² + (ω₀/Q)·s + ω₀²), la integral es más larga pero el resultado es corto: B_n = (π/2)·Q·f₀. Con Q = 1/√2 (Butterworth), 1,11·f₀; con más Q, el pico de resonancia deja pasar más ruido. Y para un Butterworth de orden n en general, B_n/f_c = (π/(2n))/sin(π/(2n)), que tiende a 1 cuando el filtro se acerca al rectángulo. Con la regla de Simpson (capítulo 13 de *Cálculo*) hasta 100·f_c y la cola, ∫ f^(−2n) df desde 100, sumada aparte:

```python
def simpson(g, a, b, tramos):
    h = (b - a) / tramos
    impares = sum(g(a + (2 * i - 1) * h) for i in range(1, tramos // 2 + 1))
    pares = sum(g(a + 2 * i * h) for i in range(1, tramos // 2))
    return h / 3 * (g(a) + g(b) + 4 * impares + 2 * pares)


def ancho_ruido_butterworth(orden, f_max=100.0):
    """B_n/f_c de un Butterworth de orden n, integrando |H|² = 1/(1 + f^(2n)) con f_c = 1."""
    cola = f_max ** (1 - 2 * orden) / (2 * orden - 1)
    return simpson(lambda f: 1 / (1 + f ** (2 * orden)), 0.0, f_max, 20_000) + cola


for orden in (1, 2, 3, 4):
    exacto = (math.pi / (2 * orden)) / math.sin(math.pi / (2 * orden))
    print(orden, round(ancho_ruido_butterworth(orden), 4), round(exacto, 4))
```

```text
1 1.5708 1.5708
2 1.1107 1.1107
3 1.0472 1.0472
4 1.0262 1.0262
```

Primer orden, 1,571; segundo, 1,111; tercero, 1,047; cuarto, 1,026. Más allá del segundo orden, el corte del filtro ya es casi su ancho de banda de ruido. Para el RC discreto de la sección anterior, σ_Y² = σ²·Σh² = σ²·(1 − a)²/(1 − a²) = σ²·(1 − a)/(1 + a): con a = e^(−1/20), 0,025, la cuenta en el tiempo, que es la misma en frecuencia.

![Gráfica en ejes lineales de |H(f)|² frente a f/f_c, de 0 a 5. En azul, la curva del RC, 1/(1 + (f/f_c)²), que vale 1 en 0, 0,5 en f_c y cae despacio, con una cola larga. En amarillo, la de un Butterworth de segundo orden, 1/(1 + (f/f_c)⁴), más plana y con una caída más brusca. Detrás, dos rectángulos sombreados de altura 1: uno hasta 1,571·f_c, del mismo área que la curva del RC, y otro hasta 1,111·f_c, del mismo área que la del segundo orden. Una línea vertical discontinua marca f_c.](figures/19-prob-noise-bandwidth.svg "El ancho de banda equivalente de ruido: el rectángulo con la misma área que |H|²")

## kT/C: el ruido que no depende de R

Ahora junta dos cosas: una resistencia R, con su ruido térmico de densidad unilateral 4kTR (capítulo 18), y un condensador C conectado a ella, que forman un RC. ¿Qué ruido hay en el condensador? La tensión de ruido de la resistencia ve el RC como un paso bajo de corte 1/(2π·RC), así que

σ_v² = 4·k·T·R·B_n = 4·k·T·R/(4·R·C) = **k·T/C**

La R se cancela. Una resistencia mayor hace más ruido, pero también estrecha el filtro en la misma proporción, y la potencia de ruido en el condensador no cambia. El resultado tiene una lectura física más directa: un condensador en equilibrio térmico guarda una energía ½·C·v², que es un término cuadrático, y la equipartición le asigna ½·k·T de media. ½·C·E[v²] = ½·k·T da E[v²] = k·T/C sin hablar de resistencias. La resistencia solo decide **lo deprisa** que cambia ese ruido (su autocorrelación es (kT/C)·e^(−|τ|/RC)), no cuánto hay.

La simulación lo confirma sin usar la fórmula: ruido térmico de densidad 4kTR, muestreado con un paso de RC/10 (banda de 0 a 1/(2·paso)), filtrado con el RC exacto discretizado (el AR(1) del capítulo 17 con a = e^(−1/10)), para tres resistencias y C = 1 pF:

```python
K = 1.380649e-23              # J/K, exacta
Q = 1.602176634e-19           # C, exacta
T = 300.0                     # K
PASOS_POR_TAU = 10


def ruido_rc(r, c, n, gen):
    """Tensión en el condensador de un RC excitado por el ruido térmico de R (unilateral 4kTR)."""
    paso = r * c / PASOS_POR_TAU
    a = math.exp(-1 / PASOS_POR_TAU)
    sigma = math.sqrt(4 * K * T * r / (2 * paso))       # potencia de 0 a 1/(2·paso)
    v = gen.gauss(0, math.sqrt(K * T / c))              # ya en régimen
    salida = []
    for _ in range(n):
        v = a * v + (1 - a) * gen.gauss(0, sigma)
        salida.append(v)
    return salida


gen = random.Random(2026)
C = 1e-12
for r in (1e3, 10e3, 100e3):
    v = ruido_rc(r, C, 100_000, gen)
    print(r, round(math.sqrt(statistics.pvariance(v)) * 1e6, 1))
print(round(math.sqrt(K * T / C) * 1e6, 1))  # => 64.4
```

```text
1000.0 64.6
10000.0 64.8
100000.0 63.6
```

64,6, 64,8 y 63,6 µV eficaces con 1 kΩ, 10 kΩ y 100 kΩ, frente a los 64,4 de √(kT/C). La simulación tiene dos errores pequeños que conviene saber nombrar. El de **discretización**: la varianza exacta del modelo discreto es (kT/C)·tanh(1/20)·20 = 0,9992·kT/C, porque el ruido se ha cortado en la frecuencia de Nyquist del paso. El **estadístico**: 100.000 muestras con un AR(1) de a = e^(−0,1) valen como N_ef = 100.000·(1 − a)/(1 + a) ≈ 5000 independientes (capítulo 17), y la varianza estimada tiene un error relativo de √(2/5000) ≈ 2 %, un 1 % en el valor eficaz. Las tres cifras caen dentro.

El ruido kT/C aparece cada vez que un interruptor **muestrea** un condensador: en un ADC de muestreo y retención, en un píxel de una cámara, en un filtro de condensadores conmutados. Cuando el interruptor se abre, el condensador se queda con la tensión que tenía en ese instante, que lleva un error aleatorio de desviación √(kT/C), sea cual sea la resistencia del interruptor. Con números:

```python
for c in (14e-12, 1e-12, 10e-15):
    sigma = math.sqrt(K * T / c)
    print(f"{c * 1e12:g} pF: {sigma * 1e6:.1f} uV, {sigma * c / Q:.0f} electrones")
```

```text
14 pF: 17.2 uV, 1503 electrones
1 pF: 64.4 uV, 402 electrones
0.01 pF: 643.6 uV, 40 electrones
```

- El condensador de muestreo del ADC del ATmega328P es de 14 pF (capítulo 24 de *Electrónica analógica*): 17 µV de ruido kT/C, frente a un LSB de 4,9 mV. No se nota.
- Un ADC de 16 bits con 5 V de fondo de escala tiene un LSB de 76 µV y un ruido de cuantificación de 22 µV (LSB/√12): para que el kT/C no lo supere, C ≥ kT/(22 µV)² ≈ 8,5 pF. Con 18 bits, el LSB es cuatro veces menor y hacen falta dieciséis veces más, unos 140 pF. Por eso los ADC de muchos bits tienen condensadores de muestreo grandes, y cargarlos a tiempo exige un amplificador de entrada potente: el ruido fija el tamaño, y el tamaño, el amplificador.
- Un píxel de cámara de 10 fF tiene 40 electrones de ruido de reinicio, comparable a la señal de una escena oscura. Los sensores lo eliminan con el **doble muestreo correlado**: leen el píxel justo después del reinicio y otra vez tras la exposición, y restan. El error kT/C es el mismo en las dos lecturas (se fijó al abrir el interruptor de reinicio) y desaparece en la resta; es la misma idea que la medida en cortocircuito del termómetro de ruido del capítulo 18.

## Promediar: √N y cuándo no

Promediar M muestras es un filtro: la media móvil de la primera sección. Con ruido blanco, su varianza es σ²/M, y su ancho de banda equivalente de ruido es fs/(2M) (la energía de h es 1/M, y el ruido blanco unilateral de densidad 2σ²/fs que entra en ese ancho da 2σ²/fs·fs/(2M) = σ²/M). Promediar es **estrechar el ancho de banda**: cada vez que duplicas el tiempo de promedio, el filtro deja pasar la mitad de frecuencias, y si el ruido es blanco, la mitad de potencia.

El razonamiento muestra dónde se rompe. Si la densidad no es plana, estrechar la banda hacia la continua no quita la potencia proporcionalmente: la acerca a las frecuencias donde el ruido tiene más. Con ruido 1/f, la potencia por década es la misma en todas las décadas: alargar el promedio diez veces quita una década de frecuencias por arriba, pero el filtro sigue dejando pasar la década de abajo, que trae la misma potencia que la que se ha quitado. El ruido del promedio **deja de bajar**. Con un paseo aleatorio (una deriva), peor: el promedio de un tramo más largo se aleja más.

Medir esto con la desviación típica de los promedios no funciona, porque con 1/f o con deriva la varianza depende de la longitud total de la grabación (el proceso no es estacionario, o lo es a duras penas: capítulo 18). La solución de David Allan (1966), pensada para los relojes atómicos, es comparar cada promedio con el **siguiente**: la diferencia de dos promedios vecinos de M muestras solo depende de lo que pasa en una escala de 2M muestras. La **varianza de Allan** es

σ_A²(M) = ½·E[(ȳ_(k+1) − ȳ_k)²]

donde ȳ_k es la media del k-ésimo bloque de M muestras. El ½ hace que, para ruido blanco, σ_A²(M) = σ²/M, la varianza de un promedio. Para ruido rosa, σ_A es plana (no depende de M); para un paseo aleatorio, crece como √M. En una gráfica logarítmica de σ_A frente a M, la pendiente dice qué ruido manda en cada escala de tiempo: −½ el blanco, 0 el rosa, +½ la deriva. Así se caracterizan los osciladores de cuarzo y los giróscopos MEMS. Con el generador de ruido rosa del capítulo 18:

```python
def ar1(n, a, sigma_w, gen):
    x = gen.gauss(0, sigma_w / math.sqrt(1 - a * a))
    salida = []
    for _ in range(n):
        x = a * x + gen.gauss(0, sigma_w)
        salida.append(x)
    return salida


def rosa(n, gen):
    total = [0.0] * n
    for tau in (10 ** (k / 2) for k in range(10)):
        a = math.exp(-1 / tau)
        total = [t + v for t, v in zip(total, ar1(n, a, math.sqrt(1 - a * a), gen))]
    return total


def allan(x, m):
    """Desviación de Allan con bloques de m muestras."""
    medias = [sum(x[i:i + m]) / m for i in range(0, len(x) - m + 1, m)]
    saltos = [b - a for a, b in itertools.pairwise(medias)]
    return math.sqrt(sum(d * d for d in saltos) / (2 * len(saltos)))


gen = random.Random(2026)
blanco = [gen.gauss(0, 1) for _ in range(65536)]
ruido_rosa = rosa(65536, gen)
for m in (1, 16, 256, 4096):
    print(m, round(allan(blanco, m), 3), round(1 / math.sqrt(m), 3), round(allan(ruido_rosa, m), 3))
```

```text
1 0.995 1.0 1.02
16 0.251 0.25 1.064
256 0.065 0.062 1.094
4096 0.014 0.016 0.751
```

El blanco baja como 1/√M, de 1 a 0,014 con 4096 muestras (la teoría, 0,016; con solo 16 bloques, la estimación tiene un error de un 18 %). El rosa se queda en torno a 1 de M = 1 a M = 256: promediar 256 muestras da lo mismo que no promediar. Solo empieza a bajar con 4096, cuando el bloque se acerca a la memoria más larga del generador (τ = 30.000 muestras): por debajo de la frecuencia de su trampa más lenta, este ruido deja de ser 1/f, y uno real también lo dejaría en algún sitio, aunque a menudo en escalas de horas o días. El remedio no está en el firmware sino en el circuito: **cambiar la señal de frecuencia** para sacarla de la zona del 1/f, que es lo que hacen los amplificadores *chopper* y de autocero (capítulo 27 de *Electrónica analógica*) y las medidas con excitación alterna de un puente. Si la señal vive en 1 kHz, el 1/f de 0,1 Hz no le afecta.

![Gráfica en ejes logarítmicos de la desviación de Allan frente al número de muestras promediadas M, de 1 a 4096. El ruido blanco, en azul, baja en línea recta con pendiente −½, de 1 a 0,016, sobre la recta discontinua 1/√M. El ruido rosa, en amarillo, se queda plano en torno a 1 desde M = 1 hasta M = 1000 y solo baja un poco, a 0,75, en M = 4096. El sensor de la última sección, deriva de paseo aleatorio más ruido blanco, en gris, baja como el blanco hasta un mínimo de 0,11 entre M = 128 y M = 256 y sube después con pendiente +½, junto a su curva teórica en discontinua.](figures/19-prob-allan.svg "Desviación de Allan: el blanco se promedia, el rosa se estanca y la deriva crece")

## La SNR de una medida

La **relación señal/ruido** (capítulo 2 de *Señales y control*) es el cociente de la potencia de la señal entre la del ruido, casi siempre en decibelios. Con lo de este capítulo se calcula antes de montar nada: la potencia de ruido es la integral de |H|²·G, y si G es blanca, G·|H(0)|²·B_n. Lo que mejora la SNR, entonces, es reducir el ancho de banda **hasta el de la señal** y no más: todo el ruido de las frecuencias en las que no hay señal es ruido que se puede quitar.

Un caso completo, el de la galga del ejercicio 3 del capítulo 23 de *Electrónica analógica*: 30 nV/√Hz a la entrada, ganancia 1000, el ancho de banda que deja el operacional (un polo en 1 kHz) y un ADC de 10 bits a 5 V que lee a 1 kHz. La señal de la galga a fondo de escala es de 1 mV a la entrada, 1 V a la salida. ¿Cuánto mejora un RC de 10 Hz tras el amplificador, y cuánto un promedio de 16 lecturas en el firmware? Dos polos reales en cascada tienen B_n = (π/2)·f₁·f₂/(f₁ + f₂) (ejercicio 1), y la varianza de la media de M muestras de un AR(1) es la suma de las covarianzas del capítulo 17:

```python
def varianza_media_ar1(m, a):
    """Var de la media de m muestras de un AR(1) de varianza 1 y coeficiente a."""
    return sum((m - abs(k)) * a ** abs(k) for k in range(-(m - 1), m)) / m ** 2


DENSIDAD = 30e-9 * 1000                     # V/√Hz a la salida
F_AMP, F_RC, FS_ADC = 1e3, 10.0, 1e3
LSB = 5 / 1024
senal_eficaz = 1.0 / math.sqrt(2)           # una senoide de 1 V de pico, lenta


def snr_db(ruido):
    return 20 * math.log10(senal_eficaz / ruido)


sin_rc = DENSIDAD * math.sqrt(math.pi / 2 * F_AMP)
con_rc = DENSIDAD * math.sqrt(math.pi / 2 * F_AMP * F_RC / (F_AMP + F_RC))
a_sin = math.exp(-2 * math.pi * F_AMP / FS_ADC)       # correlación entre lecturas seguidas
a_con = math.exp(-2 * math.pi * F_RC / FS_ADC)
print(round(sin_rc * 1e3, 3), round(con_rc * 1e3, 3), round(LSB / math.sqrt(12) * 1e3, 3))  # => 1.189 0.118 1.41
print(round(sin_rc * math.sqrt(varianza_media_ar1(16, a_sin)) * 1e3, 3))  # => 0.298
print(round(con_rc * math.sqrt(varianza_media_ar1(16, a_con)) * 1e3, 3))  # => 0.101
print(round(snr_db(sin_rc), 1), round(snr_db(con_rc), 1))  # => 55.5 75.5
```

El RC divide el ruido analógico entre 10 (de 1,19 a 0,118 mV): 20 dB, la raíz del cociente de anchos de banda, 1571/15,6. El promedio de 16 lecturas sin RC lo divide entre 4, como dice la regla de √N, porque las lecturas a 1 kHz de un ruido con corte en 1 kHz son casi independientes (a = e^(−2π) = 0,0019). Con el RC, el mismo promedio apenas hace nada (de 0,118 a 0,101 mV): 16 lecturas en 16 ms de un ruido que tarda 16 ms en olvidarse valen como 1,4 independientes (el cociente de varianzas). La cuenta trata la salida del RC como un AR(1) con a = e^(−2π·10/1000), aproximando por el polo dominante. Las dos medidas son honestas; la del RC es mejor, y además no confía en un promedio.

Y la tercera cifra avisa de lo que viene después: el ruido de cuantificación del ADC es de 1,41 mV, más que cualquiera de los analógicos. Con el RC, el ruido de la entrada es de 0,12 mV, la cuadragésima parte de un LSB, y todas las lecturas caen en el mismo código: el ADC ya no ve el ruido y promediar no puede recuperar resolución (el ruido de al menos un LSB que hacía falta en el capítulo 24 de *Electrónica analógica*). La SNR de 75,5 dB del cálculo analógico no se alcanza: la cadena queda limitada por los 61,96 dB de un ADC ideal de 10 bits. Para aprovecharla, hace falta un ADC de más bits o una ganancia mayor delante.

## Con el ordenador: cuánto tiempo promediar un sensor que deriva

Un giróscopo MEMS en reposo, una báscula o un sensor de temperatura con su referencia tienen dos ruidos a la vez: uno blanco rápido y una **deriva** lenta, un paseo aleatorio que se acumula. Promediar poco deja el blanco; promediar mucho deja que la deriva se mueva durante el promedio. Hay un tiempo óptimo, y la varianza de Allan lo encuentra.

El modelo: cada muestra es la deriva más ruido blanco de σ = 1 (en las unidades del sensor), y la deriva da un paso gaussiano de q = 0,01 en cada muestra. Para un paseo aleatorio, la varianza de Allan crece como q²·M/3 (para M grande; el ejercicio 2 lo comprueba), así que

σ_A²(M) ≈ σ²/M + q²·M/3

que tiene un mínimo donde las dos partes se igualan en derivada: M* = √3·σ/q ≈ 173 muestras, con σ_A(M*) = √(2·σ·q/√3) ≈ 0,107. La simulación, con 131.072 muestras:

```python
SIGMA_BLANCO, PASO_DERIVA = 1.0, 0.01
gen = random.Random(2026)
deriva = list(itertools.accumulate(gen.gauss(0, PASO_DERIVA) for _ in range(2 ** 17)))
sensor = [d + gen.gauss(0, SIGMA_BLANCO) for d in deriva]


def allan_teorica(m):
    return math.sqrt(SIGMA_BLANCO ** 2 / m + PASO_DERIVA ** 2 * m / 3)


m_optimo = math.sqrt(3) * SIGMA_BLANCO / PASO_DERIVA
print(round(m_optimo), round(allan_teorica(m_optimo), 4))  # => 173 0.1075
for m in (10, 50, 173, 600, 2000):
    print(m, round(allan(sensor, m), 4), round(allan_teorica(m), 4))
```

```text
10 0.3143 0.3168
50 0.1456 0.1472
173 0.1092 0.1075
600 0.1584 0.1472
2000 0.2997 0.2592
```

La medida sigue a la teoría: 0,109 en M = 173, frente a 0,1075. Con bloques largos hay pocos (65 con M = 2000) y la deriva hace que las diferencias vecinas estén correladas, así que la estimación se aparta más, un 16 % en M = 2000. Promediar 173 muestras divide el ruido entre 9,2; promediar 2000, que parecería mejor, lo deja el doble de mal que promediar 50. La regla para un sensor real es la misma: graba un buen rato en reposo, dibuja su desviación de Allan, y el mínimo te dice cuánto promediar antes de recalibrar el cero. Si el tiempo de promedio que necesitas para tu resolución está a la derecha del mínimo, ningún firmware lo arregla: hace falta un sensor con menos deriva o una forma de medir el cero mientras tanto (el filtro de Kalman del capítulo 24 estima precisamente un sesgo que deriva).

## Resumen

- Un filtro lineal con ruido estacionario a la entrada: E[Y] = H(0)·μ_X y, con ruido blanco, R_Y[k] = σ²·Σ h[i]·h[i + k] y Var(Y) = σ²·Σ h².
- **S_Y = |H|²·S_X**: el filtro actúa sobre la potencia de cada frecuencia con el cuadrado de su módulo; la fase no importa. Un filtro colorea el ruido blanco con la forma de |H|².
- **Ancho de banda equivalente de ruido** B_n = ∫|H|²/|H(0)|²: π/2·f_c para un RC (1/(4RC)), (π/2)·Q·f₀ para un segundo orden, cada vez más cerca de f_c al subir el orden.
- **kT/C**: el ruido de un condensador con una resistencia no depende de R; es la equipartición. Fija el tamaño mínimo del condensador de muestreo de un ADC y el ruido de reinicio de un píxel, que el doble muestreo correlado elimina.
- **Promediar M muestras** es un filtro de ancho de banda fs/(2M): divide el ruido blanco entre √M, apenas mejora si las muestras están correladas y deja de mejorar con ruido 1/f; con deriva, empeora.
- La **varianza de Allan** compara promedios vecinos: pendiente −½ el blanco, 0 el rosa, +½ la deriva; su mínimo da el tiempo óptimo de promedio.
- La SNR se mejora reduciendo el ancho de banda al de la señal, pero el ADC pone su propio suelo.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Dos polos reales en cascada, f₁ y f₂, sin interacción. Demuestra que B_n = (π/2)·f₁·f₂/(f₁ + f₂) y compruébalo con Simpson para 1 kHz y 10 Hz.</summary>

|H|² = 1/((1 + u/f₁²)·(1 + u/f₂²)) con u = f². Por fracciones simples (capítulo 12 de *Cálculo*), busca α y β con

1/((1 + u/f₁²)·(1 + u/f₂²)) = α/(1 + u/f₁²) + β/(1 + u/f₂²)

Igualando numeradores, 1 = α·(1 + u/f₂²) + β·(1 + u/f₁²) para todo u: α + β = 1 y α/f₂² + β/f₁² = 0, de donde α = f₂²/(f₂² − f₁²) y β = −f₁²/(f₂² − f₁²). Cada término integra como un RC, ∫ df/(1 + (f/f_i)²) = (π/2)·f_i, así que

B_n = (π/2)·(f₁·f₂² − f₂·f₁²)/(f₂² − f₁²) = (π/2)·f₁·f₂·(f₂ − f₁)/((f₂ − f₁)·(f₂ + f₁)) = (π/2)·f₁·f₂/(f₁ + f₂)

Con Simpson hasta 100 kHz (la cola que queda es despreciable, unos 10⁻³ Hz):

```python
F1, F2 = 1000.0, 10.0
cascada = simpson(lambda f: 1 / ((1 + (f / F1) ** 2) * (1 + (f / F2) ** 2)), 0.0, 1e5, 200_000)
print(round(cascada, 3), round(math.pi / 2 * F1 * F2 / (F1 + F2), 3))  # => 15.552 15.552
```

La fórmula dice que el ancho de banda de ruido de la cascada es el de un RC con el «paralelo» de las dos frecuencias: si una es mucho menor, manda ella (15,55 Hz, casi los 15,71 del RC de 10 Hz solo).
</details>

<details class="ej" markdown="1">
<summary>2. Comprueba con el paseo aleatorio solo (sin ruido blanco) que la varianza de Allan crece como q²·M/3. ¿De dónde sale el tercio?</summary>

La diferencia de dos medias de bloques vecinos de un paseo aleatorio es una suma ponderada de los pasos: los pasos del primer bloque pesan de 1/M a 1 en una rampa, los del segundo de 1 a 1/M en otra, y los anteriores se anulan. La varianza es q² por la suma de los pesos al cuadrado, y la suma de una rampa al cuadrado es una integral de x² de 0 a 1, que vale 1/3: de ahí el tercio. La cuenta exacta da q²·(2M² + 1)/(6M), que para M grande es q²·M/3.

```python
pasos = list(itertools.accumulate(gen.gauss(0, 1) for _ in range(2 ** 17)))
print(round(allan(pasos, 16) ** 2, 1), round((2 * 16 * 16 + 1) / (6 * 16), 1))  # => 5.3 5.3
print(round(allan(pasos, 64) ** 2, 1), round((2 * 64 * 64 + 1) / (6 * 64), 1))  # => 21.3 21.3
```
</details>

<details class="ej" markdown="1">
<summary>3. El condensador de muestreo de un ADC de 12 bits con 3,3 V de fondo de escala es de 5 pF. ¿Su ruido kT/C es despreciable? ¿Y si sobremuestreas para conseguir 16 bits?</summary>

```python
lsb12 = 3.3 / 4096
ruido_ktc = math.sqrt(K * T / 5e-12)
print(round(lsb12 * 1e6), round(lsb12 / math.sqrt(12) * 1e6), round(ruido_ktc * 1e6, 1))  # => 806 233 28.8
print(round(3.3 / 65536 / math.sqrt(12) * 1e6, 1))  # => 14.5
```

Con 12 bits, 28,8 µV de kT/C frente a 233 µV de cuantificación: despreciable (se suman en cuadratura, capítulo 23 de *Electrónica analógica*, y el kT/C añade un 0,8 %). Si sobremuestreas para llegar a 16 bits, el ruido de cuantificación equivalente baja a 14,5 µV y el kT/C de cada muestra es el doble. Pero el kT/C de cada muestra es independiente del de la siguiente (cada vez que el interruptor se cierra y se abre se sortea uno nuevo), así que también se promedia: con 256 muestras (4⁴, cuatro bits más), baja a 28,8/16 = 1,8 µV. Lo que no se promedia es lo que está correlado entre muestras: el 1/f de la referencia y del amplificador de entrada. Es el mismo argumento de la sección del promedio: lo independiente se promedia, lo lento no.
</details>
