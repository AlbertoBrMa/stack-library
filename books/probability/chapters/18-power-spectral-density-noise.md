# Densidad espectral de potencia y ruido

La hoja de datos de un operacional da su ruido como «28 nV/√Hz». Una resistencia de 10 kΩ, como «13 nV/√Hz». ¿Qué es una tensión dividida entre la raíz de una frecuencia? Es la respuesta a una pregunta que la autocorrelación del capítulo 17 contesta de forma indirecta: **en qué frecuencias está la potencia del ruido**. Un ruido que cambia despacio la tiene en las frecuencias bajas; el ruido blanco, repartida por igual. Y lo que importa en un circuito casi siempre es eso, porque los filtros actúan frecuencia a frecuencia (capítulo 19).

En este capítulo vas a definir la **densidad espectral de potencia** y comprobar con números el teorema de **Wiener-Khinchin**, que la liga con la autocorrelación; vas a ver por qué el **periodograma**, el espectro «obvio» que da una FFT, no mejora por mucho que alargues la grabación, y cómo lo arregla el método de **Welch**; generarás ruido **blanco, rosa y marrón** y medirás sus pendientes; y sacarás de la física, con números, el ruido **térmico** de una resistencia y el **de disparo** de una corriente, las dos fórmulas del capítulo 23 de *Electrónica analógica*, que aquí no se repiten sino que se explican. Por el camino, la trampa del factor dos entre densidades **unilaterales** y **bilaterales**. El capítulo termina midiendo una temperatura con el ruido de una resistencia.

## La potencia repartida en frecuencia

Toma un proceso estacionario X[n] de media cero, muestreado a fs muestras por segundo (Δt = 1/fs). Su potencia es R_X[0] = E[X²], el cuadrado del valor eficaz. La **densidad espectral de potencia** (*power spectral density*, PSD) S_X(f) dice cómo se reparte esa potencia entre las frecuencias: la potencia entre f y f + df es S_X(f)·df, y sumándolas todas sale la potencia total. Para una señal de tensión, S_X se mide en V²/Hz, y su raíz, en V/√Hz: de ahí la unidad de las hojas de datos. No es que el ruido «se divida» entre una raíz de hercios: es la raíz de una potencia por hercio.

La definición precisa es el **teorema de Wiener-Khinchin**: la densidad espectral es la transformada de Fourier de la autocorrelación. Para un proceso muestreado,

S_X(f) = Δt·Σ_k R_X[k]·e^(−j·2π·f·k·Δt),       −fs/2 < f ≤ fs/2

y la transformada inversa devuelve la autocorrelación; en particular, con k = 0,

R_X[0] = ∫ S_X(f) df,  integrando de −fs/2 a fs/2

que es la frase «la potencia total es el área bajo la densidad». Como R_X es par, S_X es real y par: S_X(−f) = S_X(f). Y es siempre ≥ 0, aunque eso no se ve en la fórmula; se ve en la siguiente.

Fíjate en que esa definición incluye las **frecuencias negativas**: es la densidad **bilateral**. Para el ruido blanco de varianza σ², R_X[k] = σ²·δ[k] y la suma tiene un solo término: S_X(f) = σ²·Δt = σ²/fs, constante entre −fs/2 y fs/2. El área es σ²/fs·fs = σ², la potencia. «Blanco» quiere decir eso: densidad plana. Para el AR(1) del capítulo 17, X[n] = a·X[n − 1] + W[n], la suma geométrica da (ejercicio 1)

S_X(f) = σ²·Δt/|1 − a·e^(−j·2π·f·Δt)|²

que con a = 0,9 vale 100·σ²·Δt en f = 0 y 0,28·σ²·Δt en fs/2: la potencia está en las frecuencias bajas, como corresponde a un ruido que cambia despacio.

## Wiener-Khinchin con números

La segunda cara del teorema conecta la densidad con algo que se puede calcular a partir de una señal. Toma N muestras, calcula su transformada discreta X_N(f) = Σ_n x[n]·e^(−j·2π·f·n·Δt) y eleva su módulo al cuadrado:

|X_N(f)|² = Σ_i Σ_j x[i]·x[j]·e^(−j·2π·f·(i − j)·Δt)

Toma esperanzas: E[x[i]·x[j]] = R_X[i − j], y hay N − |k| parejas con la misma separación k = i − j (la misma cuenta que la varianza de la media temporal del capítulo 17). Así,

E[|X_N(f)|²]·Δt/N = Δt·Σ_(|k| < N) (1 − |k|/N)·R_X[k]·e^(−j·2π·f·k·Δt)  →  S_X(f)

cuando N crece, si la autocorrelación es sumable. El cociente de la izquierda, P(f) = |X_N(f)|²·Δt/N, es el **periodograma**: es un cuadrado, así que es ≥ 0, y su valor esperado es la densidad (de ahí que S_X no pueda ser negativa). Para calcularlo en las frecuencias f_m = m·fs/N basta una FFT. La del capítulo 6 de *Señales y control*, copiada tal cual (la iterativa, con inversión de bits):

```python
import cmath
import itertools
import math
import random
import statistics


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


def periodograma(x, fs):
    """Densidad bilateral estimada en f_m = m·fs/N, m = 0…N−1."""
    n = len(x)
    return [abs(v) ** 2 / (fs * n) for v in fft(x)]


def ar1(n, a, sigma_w, gen):
    x = gen.gauss(0, sigma_w / math.sqrt(1 - a * a))
    salida = []
    for _ in range(n):
        x = a * x + gen.gauss(0, sigma_w)
        salida.append(x)
    return salida
```

Ahora la comprobación del teorema por sus dos caminos, con el AR(1) de a = 0,9, σ = 1 y fs = 1 (frecuencias en ciclos por muestra). Por un lado, la suma de la autocorrelación teórica σ_X²·a^|k| (truncada en |k| = 200, donde 0,9²⁰⁰ ≈ 7·10⁻¹⁰ ya no aporta nada) y la fórmula cerrada; por otro, la media de 1000 periodogramas de 256 muestras:

```python
A = 0.9
N = 256


def s_ar1(f):
    return 1 / abs(1 - A * cmath.exp(-2j * math.pi * f)) ** 2


def s_desde_r(f, k_max=200):
    r = (A ** abs(k) / (1 - A * A) for k in range(-k_max, k_max + 1))
    return sum(rk * cmath.exp(-2j * math.pi * f * k) for rk, k in zip(r, range(-k_max, k_max + 1))).real


gen = random.Random(2026)
media = [0.0] * N
for _ in range(1000):
    media = [m + p / 1000 for m, p in zip(media, periodograma(ar1(N, A, 1.0, gen), 1.0))]

for m in (0, 8, 32, 128):
    print(m, round(s_desde_r(m / N), 2), round(s_ar1(m / N), 2), round(media[m] / s_ar1(m / N), 3))
```

```text
0 100.0 100.0 0.941
8 22.43 22.43 1.013
32 1.86 1.86 0.972
128 0.28 0.28 1.016
```

Las dos primeras columnas coinciden: transformar la autocorrelación da la densidad cerrada. La tercera es la media de los periodogramas dividida por la teoría, y está a pocos por ciento de 1 en todas las frecuencias, de 100 hasta 0,28: con 1000 periodogramas, cada media tiene un error típico de un 3 %. En f = 0 sale algo más baja, 0,94, y no es solo azar: con N = 256, el triángulo (1 − |k|/N) recorta la cola de la autocorrelación, y eso le quita a S(0) un 3,7 % (la suma de |k|·a^|k|·σ_X²/N, ejercicio 1). El periodograma **en media** es la densidad. El problema es lo que hace uno solo.

## El periodograma no converge

Con un único registro, cabría esperar que más muestras dieran un espectro mejor. Prueba con ruido blanco de σ = 1 (densidad bilateral 1 con fs = 1), con 256 y con 4096 muestras, y mira cuánto se dispersan los bins alrededor de su media:

```python
for n in (256, 4096, 65536):
    w = [gen.gauss(0, 1) for _ in range(n)]
    p = periodograma(w, 1.0)[1:n // 2]
    print(n, round(statistics.fmean(p), 2), round(statistics.pstdev(p) / statistics.fmean(p), 2))
```

```text
256 1.09 0.99
4096 0.99 1.02
65536 1.01 0.99
```

La media acierta, pero la desviación de cada bin es **igual que la propia media**, con 256 muestras y con 65.536. Más muestras dan más bins, más finos, cada uno tan ruidoso como antes. El motivo: cada bin es |X_N(f)|², y X_N(f) es una suma de muchas variables, así que (capítulo 10) su parte real y su imaginaria son normales independientes de la misma varianza. La suma de dos normales al cuadrado es una **exponencial** (una χ² con dos grados de libertad), y una exponencial tiene la desviación igual a la media, sea cual sea N. El periodograma es un estimador **inconsistente**: su varianza no va a cero con N.

Por eso un espectro calculado con una sola FFT larga parece una alfombra de picos (el «suelo que no se alisa» del capítulo 5 de *Señales y control*), y por eso no se debe leer nada en un pico aislado de un periodograma: un bin de ruido blanco supera 3 veces la media con probabilidad e⁻³ ≈ 5 %, así que en 2000 bins habrá unos 100 así sin que signifique nada.

## Welch: promediar trozos

La solución es la de siempre en estadística: promediar estimaciones independientes. El método de **Welch** (Peter Welch, 1967) corta la grabación en K trozos de L muestras, multiplica cada trozo por una **ventana** (la de Hann, capítulo 5 de *Señales y control*, para que las fugas no tapen las frecuencias con poca potencia), calcula el periodograma de cada uno y los promedia. Los trozos se solapan a la mitad: la ventana atenúa los bordes de cada trozo, y el solape recupera esa información sin duplicar casi nada.

El precio es la **resolución**: los bins son de fs/L, no de fs/N. Es el compromiso de cualquier estimación del espectro: con N muestras, más trozos dan menos varianza y peor resolución. El escalado tiene que respetar el área: con la ventana w, el periodograma de cada trozo se divide entre Σw² en lugar de entre L. La función devuelve la densidad **unilateral** (en seguida, por qué), la que usa la electrónica:

```python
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


w = [gen.gauss(0, 1) for _ in range(65536)]
for largo in (4096, 1024, 256):
    f, g, k = welch(w, 1.0, largo)
    bins = g[1:-1]
    dispersion = statistics.pstdev(bins) / statistics.fmean(bins)
    print(largo, k, round(statistics.fmean(bins), 2), round(dispersion, 3), round(1 / math.sqrt(k), 3))
```

```text
4096 31 2.0 0.182 0.18
1024 127 1.99 0.093 0.089
256 511 1.99 0.05 0.044
```

La densidad media sale 2 (unilateral: el doble de la bilateral, 1) y la dispersión relativa baja como 1/√K: con 511 trozos de 256 muestras, cada bin tiene un error del 5 %, frente al 100 % del periodograma. Restar la media de cada trozo quita la continua, que con la ventana se fugaría a los bins bajos. Es lo que hacen `scipy.signal.welch` y el modo de promedio del analizador de espectros, con otros nombres.

![Gráfica de la densidad espectral unilateral estimada de ruido blanco de σ = 1, en decibelios frente a la frecuencia de 0 a 0,5 ciclos por muestra. En gris, el periodograma de una sola FFT de 4096 muestras: una línea que salta de bin en bin, hasta 8 dB por encima y más de 20 dB por debajo de la línea discontinua de 3 dB, la densidad verdadera, 2. En azul, la estimación de Welch de 65.536 muestras con 511 trozos de 256: una línea casi plana que se aparta menos de 0,5 dB de la verdadera.](figures/18-prob-periodogram-welch.svg "El periodograma de una FFT (gris) no se alisa; promediar 511 trozos (Welch, azul) sí")

## Unilateral o bilateral: el factor dos

La definición matemática reparte la potencia entre frecuencias positivas y negativas, la mitad en cada lado: es la densidad **bilateral** S_X(f). La electrónica y casi todas las hojas de datos usan la **unilateral**, que junta las dos mitades en las frecuencias positivas:

G_X(f) = 2·S_X(f) para 0 < f < fs/2,       potencia = ∫ G_X(f) df, de 0 a fs/2

Las dos dan la misma potencia; lo que cambia es el número. Para el ruido térmico de una resistencia, G = 4kTR (la fórmula de las hojas de datos) y S = 2kTR. En amplitud, la diferencia es √2: 12,87 nV/√Hz unilaterales son 9,10 nV/√Hz bilaterales.

El error típico es mezclar: tomar una densidad unilateral de una hoja de datos e integrarla de −B a B (el doble de potencia) o simular ruido blanco con σ² = G·fs en lugar de G·fs/2. Las dos cuentas correctas dan lo mismo:

```python
K = 1.380649e-23              # J/K, exacta en el SI desde 2019
Q = 1.602176634e-19           # C, exacta
T = 300.0                     # K
R = 10e3                      # Ω
B = 20e3                      # Hz

g_termico = 4 * K * T * R     # unilateral, V²/Hz
s_termico = 2 * K * T * R     # bilateral
print(round(math.sqrt(g_termico) * 1e9, 2), round(math.sqrt(s_termico) * 1e9, 2))  # => 12.87 9.1
print(round(math.sqrt(g_termico * B) * 1e6, 3), round(math.sqrt(s_termico * 2 * B) * 1e6, 3))  # => 1.82 1.82
```

1,82 µV eficaces en 20 kHz, como en el capítulo 23 de *Electrónica analógica* (que usa 300,15 K; a tres cifras no se nota). En este libro, cada densidad dirá si es unilateral o bilateral; ante una cifra sin esa indicación, mira cómo se integra en el documento del que sale.

## Blanco, rosa y marrón

El ruido se clasifica por la forma de su densidad. Con una ley de potencias G(f) ∝ 1/f^β, en ejes logarítmicos es una recta de pendiente −β:

- **Blanco** (β = 0): densidad plana. El ruido térmico y el de disparo, hasta frecuencias altísimas.
- **Rosa** o **1/f** (β = 1): la misma potencia en cada década (la integral de 1/f entre f y 10f es ln 10, la misma para cualquier f). Es el ruido de parpadeo de transistores y resistencias (capítulo 23 de *Electrónica analógica*), y también aparece en la deriva de relojes, en el caudal de los ríos o en la música: es omnipresente y no tiene una explicación única.
- **Marrón** o **browniano** (β = 2): el paseo aleatorio, la suma acumulada del blanco. Integrar divide la amplitud de cada frecuencia entre 2πf, así que la densidad se divide entre f². El nombre viene del movimiento browniano (capítulo 21), no del color.

El blanco y el marrón se generan directamente. El rosa es más interesante, porque una forma de generarlo es también una explicación física: el **modelo de McWhorter** (1957) del ruido 1/f de los MOSFET. Cada trampa del óxido de la puerta atrapa y suelta electrones con su propio tiempo característico τ, y produce un ruido con memoria exponencial, un AR(1) con a = e^(−1/τ). Su densidad es plana por debajo de 1/(2πτ) y cae como 1/f² por encima. Si los tiempos de las trampas se reparten de manera uniforme **en escala logarítmica**, cada AR(1) domina en su década y la suma tiene densidad 1/f en todo el intervalo que cubren. Con diez procesos de τ entre 1 y 10^4,5 muestras, dos por década y la misma varianza cada uno:

```python
def pendiente(f, g, f_min, f_max):
    """Pendiente por mínimos cuadrados de log10(g) frente a log10(f) entre f_min y f_max."""
    puntos = [(math.log10(fi), math.log10(gi)) for fi, gi in zip(f, g) if f_min <= fi <= f_max]
    mx = statistics.fmean(p[0] for p in puntos)
    my = statistics.fmean(p[1] for p in puntos)
    return sum((x - mx) * (y - my) for x, y in puntos) / sum((x - mx) ** 2 for x, _ in puntos)


def rosa(n, gen):
    total = [0.0] * n
    for tau in (10 ** (k / 2) for k in range(10)):
        a = math.exp(-1 / tau)
        total = [t + v for t, v in zip(total, ar1(n, a, math.sqrt(1 - a * a), gen))]
    return total


gen = random.Random(2026)
colores = {
    "blanco": [gen.gauss(0, 1) for _ in range(65536)],
    "rosa": rosa(65536, gen),
    "marrón": list(itertools.accumulate(gen.gauss(0, 1) for _ in range(65536))),
}
for nombre, x in colores.items():
    f, g, _ = welch(x, 1.0, 4096)
    print(nombre, round(pendiente(f, g, 1e-3, 1e-1), 2))
```

```text
blanco -0.01
rosa -1.05
marrón -1.99
```

Las pendientes salen −0,01, −1,05 y −1,99: el blanco es plano, el rosa pierde 10 dB por década y el marrón 20. El rosa se aparta algo más (con otras semillas, entre −0,95 y −1,1) porque sus componentes más lentos (τ de 30.000 muestras) apenas caben dos veces en la grabación y están mal muestreados: el 1/f, por definición, tiene potencia en escalas tan largas como mires, y ninguna grabación finita las ve todas.

El marrón tiene una sutileza. No es estacionario (capítulo 17: su varianza crece sin límite), así que su «densidad espectral» no existe en sentido estricto. Lo que mide Welch, restando la media de cada trozo, es la densidad de un proceso estacionario que se le parece en las escalas que caben en un trozo. El rosa está en la frontera: su potencia total, la integral de 1/f, diverge hacia las frecuencias bajas (como ln f), aunque despacio. Esa es la razón de fondo por la que promediar deja de funcionar con ruido 1/f, que verás en el capítulo 19.

![Dos gráficas. Arriba, tres trazas de 1000 muestras apiladas: el ruido blanco, una franja que salta de muestra en muestra; el rosa, con detalles rápidos pequeños montados sobre ondulaciones lentas de varias escalas; y el marrón, una curva suave que se aleja y vuelve en excursiones largas. Abajo, sus densidades espectrales estimadas por Welch en ejes logarítmicos, de 10⁻³ a 0,5 ciclos por muestra: el blanco, una recta horizontal; el rosa, una recta que baja una década de densidad por década de frecuencia; el marrón, una recta que baja dos décadas por década; cada una con una línea discontinua de la pendiente teórica 0, −1 y −2.](figures/18-prob-noise-colors.svg "Blanco, rosa y marrón: el mismo azar con memoria nula, de todas las escalas y sin olvido")

## El ruido térmico, desde la física

En 1928, John B. Johnson midió en los Laboratorios Bell que cualquier resistencia produce una tensión de ruido cuyo cuadrado medio es proporcional a su resistencia y a su temperatura, y Harry Nyquist lo explicó en el artículo siguiente de la misma revista (*Physical Review*). La idea de Nyquist merece la pena porque solo usa una ley de la física estadística, la **equipartición**: en equilibrio térmico, cada forma independiente en que un sistema puede guardar energía con un término cuadrático (½·m·v², ½·C·v², ½·L·i²) tiene de media ½·k·T.

El razonamiento, en tres pasos:

1. Une dos resistencias iguales R con una línea de transmisión ideal de longitud ℓ adaptada a R (capítulo 12 de *Diseño de placas*). Las dos están a la misma temperatura T. El ruido de cada una viaja por la línea y se absorbe entero en la otra, sin reflexiones.
2. Cortocircuita los dos extremos de golpe: la línea queda aislada y su energía, atrapada en sus **modos** de oscilación. Una línea de longitud ℓ tiene un modo cada c/(2ℓ) hercios (c, la velocidad en la línea), así que en un ancho de banda B hay 2ℓ·B/c modos. Cada modo es un oscilador con dos términos cuadráticos (eléctrico y magnético) y guarda k·T de media.
3. Esa energía, 2ℓ·B·k·T/c, es la que había en tránsito: la que una resistencia envía a la otra durante el tiempo de viaje ℓ/c, en los dos sentidos. Cada resistencia entrega, pues, una **potencia disponible** de k·T·B a una carga adaptada.

Una fuente de tensión v_n con resistencia interna R entrega a una carga igual la potencia v_n²/(4R). Igualando a k·T·B: **v_n² = 4·k·T·R·B**, la fórmula de Johnson y Nyquist. No depende del material, ni de la corriente, ni de nada más que R y T, porque sale de un argumento de equilibrio que vale para cualquier resistencia.

Tres consecuencias con números:

- **k·T es la escala de todo**: a 300 K, k·T = 4,14·10⁻²¹ J, y una resistencia ofrece −174 dBm por hercio de ruido a una carga adaptada, la cifra de partida de cualquier cálculo de sensibilidad de un receptor de radio.
- **Es blanco, pero no hasta el infinito**: la equipartición falla cuando la energía de un cuanto, h·f, se acerca a k·T. La fórmula completa de Nyquist lleva un factor (h·f/(k·T))/(e^(h·f/(k·T)) − 1), igual a 1 a frecuencias bajas. A 300 K, k·T/h = 6,25 THz: para cualquier circuito electrónico, el ruido térmico es blanco.
- **Es gaussiano**: es la suma de los empujones de muchísimos electrones independientes, y el teorema central del límite (capítulo 10) hace el resto.

```python
H = 6.62607015e-34            # J·s, exacta
print(f"{K * T:.3e} J, {10 * math.log10(K * T / 1e-3):.1f} dBm/Hz, {K * T / H / 1e12:.2f} THz")  # => 4.142e-21 J, -173.8 dBm/Hz, 6.25 THz
```

Para simular ruido térmico muestreado a fs, basta ruido blanco gaussiano con la varianza de la potencia en la banda de 0 a fs/2: σ² = G·fs/2. Welch debe devolver la densidad de partida:

```python
FS = 40e3                                   # Hz: banda de 0 a 20 kHz
termico = [gen.gauss(0, math.sqrt(g_termico * FS / 2)) for _ in range(65536)]
f, densidad, k = welch(termico, FS, 1024)
medida = statistics.fmean(densidad[1:-1])
print(round(math.sqrt(medida) * 1e9, 2), round(math.sqrt(g_termico) * 1e9, 2), k)  # => 12.89 12.87 127
```

12,89 nV/√Hz medidos frente a 12,87. Con 127 trozos promediados en 511 bins, la densidad media tiene un error relativo de unas pocas milésimas (los bins vecinos están correlados por la ventana, así que algo más que 1/√(127·511)), y la diferencia, un 0,15 % en amplitud, es de ese orden.

## El ruido de disparo: los electrones de uno en uno

Una corriente que cruza una barrera, como la unión de un fotodiodo, no es un fluido: son electrones que pasan de uno en uno en instantes al azar. Si cruzan de manera independiente, los instantes forman un **proceso de Poisson** de tasa λ = I/q electrones por segundo (capítulo 20). En un intervalo Δt pasan N electrones, con N de Poisson de media λ·Δt y, como toda Poisson (capítulo 4), varianza igual a la media. La corriente medida en ese intervalo, i = q·N/Δt, tiene

E[i] = q·λ = I,       Var(i) = q²·λ/Δt = q·I/Δt

Muestrear cada Δt es ver la banda de 0 a fs/2 = 1/(2Δt), así que la densidad unilateral es Var(i)/(fs/2) = 2·q·I: la fórmula de Schottky (Walter Schottky, 1918), que en bilateral es q·I. Lo que la sostiene es que los electrones crucen **independientemente**: en un conductor metálico, donde se repelen y se ordenan, el ruido de disparo casi desaparece; en una unión PN o un fotodiodo, se cumple muy bien.

Simúlalo de verdad, electrón a electrón, con tiempos entre llegadas exponenciales (capítulo 20). Con 1 pA pasan 6,24 millones de electrones por segundo; en 16.384 intervalos de 10 µs, unos 1,02 millones:

```python
I = 1e-12                                   # A
DT = 10e-6                                  # s
N_INTERVALOS = 16384
tasa = I / Q
cuentas = [0] * N_INTERVALOS
t = gen.expovariate(tasa)
while t < N_INTERVALOS * DT:
    cuentas[min(int(t / DT), N_INTERVALOS - 1)] += 1
    t += gen.expovariate(tasa)

print(round(tasa * DT, 1), round(statistics.fmean(cuentas), 1), round(statistics.pvariance(cuentas), 1))  # => 62.4 62.5 61.8
corriente = [Q * c / DT for c in cuentas]
f, densidad, _ = welch(corriente, 1 / DT, 1024)
medida = statistics.fmean(densidad[1:-1])
print(round(math.sqrt(medida) * 1e15, 3), round(math.sqrt(2 * Q * I) * 1e15, 3))  # => 0.563 0.566
```

La media y la varianza de las cuentas coinciden (62,5 y 61,8, Poisson; la varianza de una varianza estimada con 16.384 valores tiene un error de un 1 %), y la densidad medida es 0,563 fA/√Hz frente a los 0,566 de Schottky: la cifra del MCP6002 en el capítulo 23 de *Electrónica analógica*. La consecuencia práctica es la **relación señal/ruido** de una corriente pequeña: I/√(2·q·I·B) = √(I/(2·q·B)), que mejora con la raíz de la corriente. Con 1 pA en 1 kHz de banda, √(6,24·10⁶/2000) ≈ 56, unos 35 dB: un fotodiodo con poca luz no puede ser silencioso, por bueno que sea el amplificador, porque el ruido viene de la propia luz.

## Con el ordenador: un termómetro de ruido

La fórmula 4kTR se puede usar al revés: si conoces R y mides la densidad, sabes T. Es la **termometría de ruido Johnson**, una técnica real de metrología que no necesita calibrar ningún sensor, porque solo depende de k. El problema es que el amplificador también hace ruido, y más que la resistencia.

El montaje: una resistencia de 10 kΩ a una temperatura desconocida (330 K en la simulación, que el cálculo no conoce), un amplificador de ganancia 1000 con 28 nV/√Hz de ruido propio (el MCP6002 del capítulo 23 de *Electrónica analógica*), un ADC a 50 kHz y 1 mV de zumbido de 50 Hz colado en la salida. Se hacen dos medidas: con la resistencia en la entrada, la densidad es 1000²·(4kTR + e_n²); con la entrada en cortocircuito, 1000²·e_n². La diferencia es la de la resistencia sola. Para estimar la incertidumbre, se repite la pareja de medidas en 8 lotes independientes de medio segundo, y la dispersión de los lotes da el error (el método de los lotes del capítulo 22):

```python
T_REAL = 330.0                              # K: lo que el cálculo no sabe
E_N = 28e-9                                 # V/√Hz del amplificador
GANANCIA = 1000.0
FS_ADC = 50e3
ZUMBIDO = 1e-3                              # V de pico a la salida, 50 Hz


def grabar(gen, n, con_resistencia):
    densidad = E_N ** 2 + (4 * K * T_REAL * R if con_resistencia else 0.0)
    sigma = math.sqrt(densidad * FS_ADC / 2)
    return [GANANCIA * gen.gauss(0, sigma) + ZUMBIDO * math.sin(2 * math.pi * 50 * i / FS_ADC)
            for i in range(n)]


def densidad_banda(x, f_min=1e3, f_max=20e3):
    f, densidad, _ = welch(x, FS_ADC, 1024)
    return statistics.fmean(d for fi, d in zip(f, densidad) if f_min <= fi <= f_max)


gen = random.Random(2026)
temperaturas = []
for _ in range(8):
    con = densidad_banda(grabar(gen, 25_000, True))
    sin = densidad_banda(grabar(gen, 25_000, False))
    temperaturas.append((con - sin) / GANANCIA ** 2 / (4 * K * R))
media_t = statistics.fmean(temperaturas)
error_t = statistics.stdev(temperaturas) / math.sqrt(len(temperaturas))
print([round(t) for t in temperaturas])  # => [326, 331, 321, 331, 344, 346, 312, 289]
print(round(media_t, 1), round(error_t, 1))  # => 325.0 6.5
```

325 ± 6,5 K, y con 7 grados de libertad el intervalo al 95 % es la media más y menos 2,36 errores (la t de Student del capítulo 13): de 310 a 340 K, que contiene los 330 reales. Fíjate en lo que cuesta: cada lote mide la densidad con un 1 % de error, pero la resistencia aporta solo el 19 % de la densidad total (4kTR = 1,82·10⁻¹⁶ V²/Hz frente a e_n² = 7,84·10⁻¹⁶), y al restar dos medidas casi iguales el error relativo se multiplica por cinco. La banda de 1 a 20 kHz deja fuera el zumbido, que en el espectro es un pico en el bin de 50 Hz y no afecta a la densidad en la banda; si integraras toda la potencia, el zumbido (0,5 mV² de potencia) se sumaría al ruido. Los montajes de precisión evitan la resta con dos amplificadores en paralelo y la **correlación cruzada** de sus salidas: el ruido de cada amplificador es independiente del otro y se promedia a cero, y el de la resistencia, que comparten, queda.

## Resumen

- La **densidad espectral de potencia** reparte la potencia de un proceso estacionario entre las frecuencias; su área es la potencia y su raíz se da en V/√Hz.
- **Wiener-Khinchin**: la densidad es la transformada de Fourier de la autocorrelación, y también el límite del valor esperado del periodograma |X_N(f)|²·Δt/N.
- El **periodograma** de una FFT no converge: cada bin es exponencial, con desviación igual a su media, sea cual sea N. **Welch** promedia K trozos con ventana y baja la dispersión a 1/√K a cambio de resolución.
- **Bilateral** S(f) y **unilateral** G(f) = 2·S(f): misma potencia, factor 2 en la densidad y √2 en amplitud. Las hojas de datos usan la unilateral.
- **Blanco** (plano), **rosa** (1/f, la misma potencia por década; una suma de procesos con memorias repartidas en escala logarítmica) y **marrón** (1/f², el paseo aleatorio, no estacionario).
- **Ruido térmico**: G = 4kTR, de la equipartición (k·T por modo); blanco hasta k·T/h ≈ 6 THz y gaussiano. **De disparo**: G = 2qI, de los electrones de Poisson.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Deduce la densidad espectral del AR(1) a partir de su autocorrelación σ_X²·a^|k| (con Δt = 1) y comprueba que vale σ²/(1 − a)² en f = 0 y σ²/(1 + a)² en f = 1/2.</summary>

Con z = a·e^(−j·2π·f), la suma de la autocorrelación se parte en las dos geométricas de k ≥ 0 y k < 0:

S(f) = σ_X²·[Σ_(k≥0) z^k + Σ_(k≥1) z̄^k] = σ_X²·[1/(1 − z) + z̄/(1 − z̄)] = σ_X²·(1 − |z|²)/|1 − z|²

y como σ_X² = σ²/(1 − a²) y |z|² = a², queda S(f) = σ²/|1 − a·e^(−j·2π·f)|². En f = 0, e⁰ = 1 y sale σ²/(1 − a)²; en f = 1/2, e^(−jπ) = −1 y sale σ²/(1 + a)². Con a = 0,9, 100·σ² y 0,277·σ², las cifras de la comprobación. El cociente entre los dos extremos, ((1 + a)/(1 − a))², es 361: 25,6 dB entre la continua y Nyquist. Y fíjate en que, por la propia definición, S(0) = Σ_k C[k], la suma de la autocovarianza, la misma que fijaba el tamaño efectivo N_ef del capítulo 17: la densidad en frecuencia cero es lo que decide cuánto se puede promediar.

El sesgo del periodograma en f = 0 sale de la misma cuenta: el triángulo quita Σ_k (|k|/N)·C[k] = σ_X²·2a/((1 − a)²·N), que con a = 0,9 y N = 256 es 5,26·180/256 = 3,7, un 3,7 % de S(0) = 100.
</details>

<details class="ej" markdown="1">
<summary>2. Con el periodograma de 65.536 muestras de ruido blanco, ¿cuántos bins esperas por encima de 3 veces la densidad media? Cuéntalos y compara.</summary>

Cada bin (salvo el de continua y el de Nyquist) es una exponencial de media S, así que P(bin > 3·S) = e⁻³ = 0,0498. Entre los bins 1 a 32.767 hay 32.767; se esperan 1631, con una desviación de unos √1631 ≈ 40 (es una binomial con p pequeña):

```python
w = [gen.gauss(0, 1) for _ in range(65536)]
p = periodograma(w, 1.0)[1:32768]
print(sum(v > 3 for v in p), round(32767 * math.exp(-3)))  # => 1611 1631
```

1611 frente a 1631: medio error típico. Por eso, en un periodograma largo, un pico de 5 dB sobre el suelo no es una señal: es lo que el ruido hace un 5 % de las veces. Para decidir si una raya es real, promedia (Welch) o compara con un umbral calculado para el número de bins que miras, el mismo problema de las comparaciones múltiples del capítulo 14.
</details>

<details class="ej" markdown="1">
<summary>3. Un fotodiodo da 10 nA con luz y se lee con un transimpedancia de 1 MΩ en 10 kHz de ancho de banda. ¿Qué ruido domina, el de disparo de la corriente o el térmico de la resistencia de realimentación? ¿Con qué corriente se igualan?</summary>

Las dos son corrientes de ruido en paralelo en la entrada: 2qI frente a 4kT/R (el ruido térmico de una resistencia también se puede escribir como una corriente, dividiendo la tensión entre R).

```python
I_FOTO, R_F, B_FOTO = 10e-9, 1e6, 10e3
disparo = 2 * Q * I_FOTO
termica = 4 * K * T / R_F
print(round(math.sqrt(disparo) * 1e15, 1), round(math.sqrt(termica) * 1e15, 1))  # => 56.6 128.7
print(round(2 * K * T / (Q * R_F) * 1e9, 1))  # => 51.7
```

Con 10 nA, el térmico de la resistencia (129 fA/√Hz) supera al de disparo (57 fA/√Hz). Se igualan cuando 2qI = 4kT/R, es decir, I = 2kT/(qR) = 51,7 nA: por encima, manda la luz y el amplificador ya es tan silencioso como puede ser (está **limitado por el ruido de disparo**). La corriente de igualdad es 2·(kT/q)/R, el doble de la tensión térmica (25,9 mV a 300 K, capítulo 2 de *Electrónica analógica*) dividida entre R: con R mayor, el térmico baja como 1/√R y la corriente de igualdad baja, por eso los receptores ópticos sensibles usan resistencias de realimentación grandes. En 10 kHz, el ruido total es √((56,6² + 128,7²)·10⁴) fA ≈ 14 pA eficaces, frente a 10 nA de señal: 57 dB.
</details>
