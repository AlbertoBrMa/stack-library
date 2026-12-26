# La transformada de Fourier y el espectro

El capítulo 4 descompuso una señal periódica en armónicos. Pero casi nada de lo que se mide es periódico de verdad: el pulso que arranca el motor, el ruido de un sensor o una grabación de una décima de segundo no se repiten para siempre. Y el ordenador, además, no ve la señal: ve N muestras tomadas cada 1/fs segundos.

Este capítulo da los dos pasos que faltan. El teórico: estirar el periodo hasta el infinito convierte la serie en la **transformada de Fourier**, el espectro de cualquier señal. El práctico: la **transformada discreta** (DFT), lo que calcula un osciloscopio con el botón FFT. Por el camino aparecen las trampas que hacen mentir a un espectro: la **resolución**, las **fugas**, las **ventanas** y el **suelo de ruido**. Al terminar sabrás leer un espectro sin creerte cada pico, y tendrás la DFT directa que el capítulo 6 acelerará con la FFT.

## De la serie a la transformada

Un tren de pulsos de amplitud A, anchura τp y periodo T tiene, como en el capítulo 4, el coeficiente complejo

c_n = (A·τp/T) · sinc(π·n·τp/T),  con sinc(x) = sin(x)/x

en la frecuencia n/T. Si se alarga el periodo dejando el pulso igual, las rayas se acercan (están a 1/T) y se hacen más bajas (llevan el factor 1/T). En el límite queda un solo pulso, con rayas infinitamente juntas e infinitamente bajas. Lo que no se pierde es su **forma**: T·c_n cae siempre sobre la misma curva, A·τp·sinc(π·f·τp).

```python
import cmath
import math


def sinc(x):
    return 1.0 if x == 0 else math.sin(x) / x


def coef_pulso(n, a, tp, t):
    """Coeficiente c_n de un tren de pulsos de amplitud a, anchura tp y periodo t."""
    return a * tp / t * sinc(math.pi * n * tp / t)


A, TP = 1.0, 1e-3                       # pulso de 1 V y 1 ms
# El armónico que cae en 500 Hz es el 2, el 4 o el 8 según el periodo:
print([round(T * coef_pulso(round(500 * T), A, TP, T) * 1e6, 1) for T in (4e-3, 8e-3, 16e-3)])  # => [636.6, 636.6, 636.6]
print(round(A * TP * sinc(math.pi * 500 * TP) * 1e6, 1))  # => 636.6
```

Esa curva es la **transformada de Fourier** del pulso solo. Su definición sale del coeficiente (la media del producto por e^(−j2πnt/T)) multiplicado por T, que convierte la media en una integral; la **transformada inversa** vuelve atrás integrando todas las frecuencias:

X(f) = ∫ x(t)·e^(−j2πft) dt    x(t) = ∫ X(f)·e^(j2πft) df

![Dos gráficas, una encima de otra, con el eje horizontal en hercios de 0 a 3000 Hz y el vertical en T·|c_n|, en milisegundos. Arriba, el espectro de un tren de pulsos de 1 ms con periodo de 4 ms: rayas cada 250 Hz cuya altura sigue una curva sinc en línea discontinua que vale 1 ms en 0 Hz y se anula en 1000, 2000 y 3000 Hz. Abajo, el mismo pulso con periodo de 16 ms: rayas cada 62,5 Hz, cuatro veces más juntas, que caen sobre la misma curva.](figures/05-series-to-transform.svg "Al alargar el periodo, las rayas se juntan, pero T·c_n sigue la misma curva: la transformada")

Ojo a las unidades. Un c_n se mide en voltios: es la amplitud de una senoide que existe. X(f) se mide en **voltios por hercio**: es una **densidad**. Un pulso no contiene ninguna senoide de amplitud finita, sino «un poco» de cada frecuencia. Para leer espectros basta con recordar: **periódica → rayas; no periódica → curva continua**.

La integral se puede hacer en Python con una suma de rectángulos, que es lo que hará la DFT dentro de un momento:

```python
def transformada(x, f, t0, t1, pasos=20000):
    """X(f) por la regla del punto medio entre t0 y t1 (x es cero fuera)."""
    dt = (t1 - t0) / pasos
    suma = 0j
    for k in range(pasos):
        t = t0 + (k + 0.5) * dt
        suma += x(t) * cmath.exp(-2j * math.pi * f * t)
    return suma * dt


def pulso(t):
    return 1.0 if 0 <= t < TP else 0.0


X = transformada(pulso, 500, 0, TP)
print(round(abs(X) * 1e6, 1), round(math.degrees(cmath.phase(X)), 1))  # => 636.6 -90.0
print(abs(transformada(pulso, 1000, 0, TP)) < 1e-9)  # => True
```

El módulo coincide con la fórmula, y en 1 kHz la transformada se anula: en 1 ms cabe un ciclo exacto y el producto se cancela. La fase de −90° sale de que el pulso empieza en t = 0 en vez de estar centrado; enseguida se verá por qué.

## Lo estrecho es ancho

El primer cero del espectro del pulso está en 1/τp: uno de 1 ms ocupa sobre todo hasta 1 kHz; uno de 1 µs, hasta 1 MHz. **Lo estrecho en el tiempo es ancho en frecuencia, y al revés.** Una senoide eterna ocupa una sola frecuencia; un impulso infinitamente estrecho, todas por igual.

Ya conoces dos versiones prácticas de esta dualidad: la envolvente del espectro de un trapecio, que se dobla en 1/(π·t_on) y en 1/(π·t_r) (capítulo 26 de *Electrónica de potencia* y capítulo 17 de *Diseño de placas*), y la regla de que el ancho de banda de un osciloscopio limita el tiempo de subida que muestra (capítulo 20 de *Circuitos*). La cifra de esa regla sale del RC de referencia (1 kΩ y 100 nF, el del capítulo 23 de *Circuitos*): su respuesta al escalón (capítulo 3) sube del 10 % al 90 % en t_r = τ·ln 9, y su corte es f_c = 1/(2πτ). El producto no depende de τ:

```python
tau = 1e3 * 100e-9                  # RC de referencia: 100 µs
t_r = tau * math.log(9)             # del 10 % al 90 % de 1 − e^(−t/τ)
f_c = 1 / (2 * math.pi * tau)
print(round(t_r * 1e6, 1), round(f_c), round(t_r * f_c, 4))  # => 219.7 1592 0.3497
```

**t_r · f_c ≈ 0,35** en cualquier sistema de primer orden: un osciloscopio de 100 MHz que se comporte así no muestra flancos de menos de 3,5 ns. En otros órdenes la constante cambia algo, pero la idea no: más rapidez exige más ancho de banda.

## Propiedades que se usan todo el rato

**Linealidad.** La transformada de a·x + b·y es a·X + b·Y: la superposición del capítulo 1, en frecuencia.

**Desplazamiento.** Retrasar una señal t0 multiplica su transformada por e^(−j2πf·t0): el módulo no cambia y la fase baja en línea recta, −360°·f·t0. **Un retardo es una fase lineal.** El pulso de antes es un pulso centrado retrasado 0,5 ms, y a 500 Hz eso son −90°. Retrasarlo otro milisegundo quita 180° más:

```python
def pulso_retrasado(t):
    return pulso(t - 1e-3)


Y = transformada(pulso_retrasado, 500, 1e-3, 1e-3 + TP)
print(round(abs(Y) * 1e6, 1), round(math.degrees(cmath.phase(Y)), 1))  # => 636.6 90.0
```

(−270° es lo mismo que +90°.) Esto importará en el capítulo 21: el retardo del sensor de la planta térmica no atenúa nada, pero quita fase, y la fase es lo que desestabiliza un lazo.

**Convolución ↔ producto.** La salida de un sistema LTI es la convolución de la entrada con h(t) (capítulo 3); en frecuencia, es un producto: Y(f) = H(f)·X(f), con H la transformada de h. Con el RC, h(t) = e^(−t/τ)/τ, y en f_c tiene que dar 1/(1 + j):

```python
def h_rc(t):
    return math.exp(-t / tau) / tau


H = transformada(h_rc, f_c, 0, 30 * tau, pasos=60000)
print(round(abs(H), 4), round(math.degrees(cmath.phase(H)), 2))  # => 0.7071 -45.0
```

−3 dB y −45°, sacados de la respuesta al impulso (más allá de 30τ, h vale menos de 10⁻¹³ de su pico).

**Modulación.** Multiplicar por cos(2π·f0·t) traslada el espectro a ±f0 con la mitad de altura. Es el principio de la radio AM y también lo que hace el muestreo (capítulo 12): un tren de impulsos tiene rayas en fs, 2fs…, y cada una traslada una copia del espectro. De ahí sale el *aliasing*.

Queda un detalle: las **frecuencias negativas**. Una senoide real es la suma de dos giros opuestos (la fórmula de Euler del capítulo 21 de *Circuitos*), cada uno con la mitad de la amplitud, y para una señal real X(−f) es el conjugado de X(f). La mitad negativa no aporta nada nuevo, así que los instrumentos, y este libro, muestran un **espectro de una cara**, de 0 hacia arriba y con el doble de altura.

## La DFT: lo que calcula el ordenador

Con N muestras tomadas a fs (una ventana de T = N/fs segundos), la integral se convierte en una suma evaluada en N frecuencias, las k·fs/N:

X[k] = Σ x[n]·e^(−j2πkn/N),  n y k de 0 a N−1

Es la **transformada discreta de Fourier** (DFT): cada X[k] correlaciona las muestras con un giro de k ciclos exactos en la ventana, lo que hacía el proyecto del capítulo 28 de *Circuitos* para un solo tono. Cada k es un **bin**, y tres reglas lo gobiernan todo:

- El bin k está en **f_k = k·fs/N**.
- La **resolución** es Δf = fs/N = **1/T**: solo depende de cuánto tiempo se observa.
- Los bins útiles van de 0 a N/2 (hasta fs/2); los de arriba son las frecuencias negativas. Lo que pasa por encima de fs/2 es el capítulo 12.

Una senoide de amplitud A que cae justo en un bin da |X[k]| = A·N/2, y la continua da X[0] = N·media: para leer amplitudes de pico se divide entre N/2, salvo en los bins 0 y N/2, que se dividen entre N. La DFT directa hace N productos por bin; la tabla de giros se calcula una vez, porque k·n solo importa módulo N:

```python
def dft(x):
    """DFT directa: N² productos complejos."""
    n = len(x)
    giro = [cmath.exp(-2j * math.pi * m / n) for m in range(n)]
    return [sum(x[i] * giro[k * i % n] for i in range(n)) for k in range(n)]


def amplitudes(xk):
    """Espectro de una cara en amplitud de pico, bins 0..N/2."""
    n = len(xk)
    return [abs(xk[k]) / (n if k in (0, n // 2) else n / 2) for k in range(n // 2 + 1)]


FS, N = 1000, 100                                   # 0,1 s de señal: Δf = 10 Hz
t = [i / FS for i in range(N)]
x = [1.5 + 2 * math.sin(2 * math.pi * 50 * ti) + 0.5 * math.cos(2 * math.pi * 120 * ti)
     for ti in t]
Xk = dft(x)
amp = amplitudes(Xk)
print([(k * FS // N, round(a, 3)) for k, a in enumerate(amp) if a > 1e-9])  # => [(0, 1.5), (50, 2.0), (120, 0.5)]
print(round(math.degrees(cmath.phase(Xk[5]))), round(math.degrees(cmath.phase(Xk[12]))))  # => -90 0
```

Tres bins distintos de cero, con sus amplitudes exactas; la fase distingue el seno (−90°) del coseno (0°). El ejemplo es tramposo a propósito: 50 y 120 Hz caben 5 y 12 veces enteras en 0,1 s. La DFT tiene un supuesto escondido: **trata las N muestras como un periodo de una señal que se repite para siempre**. Es la serie de Fourier de esa repetición. Si cada componente cabe un número entero de veces, la repetición empalma sin costuras. Si no, empiezan los problemas.

## Las fugas: cuando el tono no cae en un bin

Con 55 Hz caben cinco ciclos y medio:

```python
x55 = [math.sin(2 * math.pi * 55 * ti) for ti in t]
amp55 = amplitudes(dft(x55))
print([round(a, 3) for a in amp55[3:9]])  # => [0.164, 0.245, 0.666, 0.61, 0.188, 0.105]
print(round(20 * math.log10(amp55[5]), 2), round(20 * math.log10(amp55[20]), 1))  # => -3.53 -39.4
```

La senoide de 1 V se reparte: 0,666 en el bin de 50 Hz, 0,610 en el de 60 y el resto por todos los demás. El pico pierde 3,5 dB, y en el bin 20 (200 Hz) quedan −39,4 dB de algo que no existe. (La asimetría viene de que la frecuencia negativa también fuga; con N grande, los dos vecinos se quedan en 2/π ≈ 0,637, −3,92 dB.) Es la **fuga espectral**.

Tiene dos lecturas equivalentes. En el tiempo, la repetición tiene un salto en cada empalme, y un salto necesita muchas frecuencias (el Gibbs del capítulo 4). En frecuencia, coger N muestras es multiplicar por un **rectángulo**, y un producto en el tiempo es una convolución en frecuencia: la raya se convierte en una sinc. Si el tono cae en un bin, la DFT muestrea esa sinc en su pico y en sus ceros; si no, en sus lóbulos. Dos daños:

1. **El pico miente**: hasta 3,92 dB de menos a medio bin. Es el **festoneo** (*scalloping loss*).
2. **Los tonos grandes tapan a los pequeños**: la falda de la sinc baja solo 6 dB por octava.

El segundo es el grave. Un tono de 1 V a 100,5 Hz y un armónico de 1 mV (−60 dB) a 140 Hz, con 1000 muestras a 1 kHz (Δf = 1 Hz):

```python
FS2, N2 = 1000, 1000
t2 = [i / FS2 for i in range(N2)]
senal = [math.sin(2 * math.pi * 100.5 * ti) + 1e-3 * math.sin(2 * math.pi * 140 * ti)
         for ti in t2]


def db(v):
    return round(20 * math.log10(v), 1)


rect = amplitudes(dft(senal))
print(db(rect[140]), db(rect[150]))  # => -43.1 -45.4
```

En 140 Hz se leen −43,1 dB, y en 150 Hz, donde no hay nada, −45,4: la falda del tono grande, 17 dB por encima del armónico, lo esconde.

![Gráfica de tres espectros en decibelios, de 0 a −100 dB, frente a la distancia en bins al tono, de −10 a +10. En gris, un tono que cae justo en un bin: un único punto a 0 dB. En azul, un tono a medio bin con la ventana rectangular: dos puntos a −3,9 dB junto al tono y una falda que baja despacio, hasta unos −30 dB a diez bins. En amarillo, el mismo tono con la ventana de Hann: los dos puntos centrales a −1,4 dB y una falda que cae mucho más deprisa, por debajo de −70 dB a diez bins.](figures/05-leakage.svg "Un tono a medio bin: con la ventana rectangular, la falda baja muy despacio; con la de Hann, cae en picado")

## Ventanas: suavizar los bordes

Si el problema es el salto en el empalme, se quita el salto: antes de la DFT, se multiplican las muestras por una **ventana** que vale 0 en los bordes y 1 en el centro. La más usada es la de **Hann**, w[n] = 0,5 − 0,5·cos(2π·n/N) (la versión «periódica», que deja fuera el punto N para empalmar consigo misma). El precio:

- El **lóbulo principal** se ensancha: ±2 bins en lugar de ±1.
- Los **lóbulos laterales** bajan: el más alto, a −31,5 dB en vez de −13,3, y la falda cae 18 dB por octava.
- La ventana **quita señal**: su media, la **ganancia coherente**, es 0,5, y hay que dividir entre ella.

```python
def hann(n):
    return [0.5 - 0.5 * math.cos(2 * math.pi * i / n) for i in range(n)]


def espectro_ventana(x, w):
    """Amplitudes de pico corregidas por la ganancia coherente de la ventana."""
    gc = sum(w) / len(w)
    return [a / gc for a in amplitudes(dft([xi * wi for xi, wi in zip(x, w)]))]


con_hann = espectro_ventana(senal, hann(N2))
print(db(con_hann[140]), db(con_hann[150]))  # => -60.0 -111.7
```

El armónico sale en −60,0 dB, su valor exacto, con el suelo a −112 dB a su lado.

Cada ventana tiene su compromiso, y sus cifras se calculan de la propia ventana, sin creérselas de una tabla: la **ganancia coherente** (su media), el **festoneo** (la DTFT de la ventana, es decir, su transformada evaluada en cualquier frecuencia, a 0,5 bins), el **ancho de banda equivalente de ruido** (ENBW, N·Σw²/(Σw)², cuánto ruido recoge un bin comparado con la rectangular) y el **lóbulo lateral más alto**, buscado en la DTFT más allá del primer cero:

```python
def coseno_suma(coefs, n):
    """Ventana suma de cosenos: a0 − a1·cos(2πi/n) + a2·cos(4πi/n) − …"""
    return [sum((-1) ** k * a * math.cos(2 * math.pi * k * i / n) for k, a in enumerate(coefs))
            for i in range(n)]


VENTANAS = {  # coeficientes y primer cero del lóbulo principal, en bins
    "rectangular": ([1.0], 1),
    "Hann": ([0.5, 0.5], 2),
    "Hamming": ([0.54, 0.46], 2),
    "Blackman": ([0.42, 0.5, 0.08], 3),
    "flat-top": ([0.21557895, 0.41663158, 0.277263158, 0.083578947, 0.006947368], 5),
}


def metricas(coefs, cero, n=256):
    w = coseno_suma(coefs, n)

    def dtft(bins):
        return abs(sum(wi * cmath.exp(-2j * math.pi * bins * i / n) for i, wi in enumerate(w)))

    pico = dtft(0)
    lateral = max(dtft(cero + 0.05 * m) for m in range(1, 300))
    return (round(sum(w) / n, 3), round(20 * math.log10(dtft(0.5) / pico), 2),
            round(n * sum(v * v for v in w) / sum(w) ** 2, 2), round(20 * math.log10(lateral / pico), 1))


for nombre, (coefs, cero) in VENTANAS.items():
    print(nombre, *metricas(coefs, cero))
print(metricas(*VENTANAS["Hann"]))  # => (0.5, -1.42, 1.5, -31.5)
```

| Ventana | Ganancia coherente | Festoneo | ENBW (bins) | Lóbulo lateral más alto | Lóbulo principal |
|---|---|---|---|---|---|
| Rectangular | 1 | −3,92 dB | 1,00 | −13,3 dB | ±1 bin |
| Hann | 0,5 | −1,42 dB | 1,50 | −31,5 dB | ±2 bins |
| Hamming | 0,54 | −1,75 dB | 1,36 | −42,7 dB | ±2 bins |
| Blackman | 0,42 | −1,10 dB | 1,73 | −58,1 dB | ±3 bins |
| *Flat-top* | 0,216 | −0,01 dB | 3,77 | −92,7 dB | ±5 bins |

La tabla es la salida del bucle. Los coeficientes de la *flat-top* son los de la función `flattopwin` de MATLAB, según su documentación; otros programas usan variantes parecidas. La Hamming cancela el primer lóbulo lateral, pero como no llega a cero en los bordes su falda cae solo 6 dB por octava.

![Gráfica de la respuesta en frecuencia de cuatro ventanas, en decibelios de 0 a −120 dB, frente a la distancia en bins al centro, de 0 a 12. La rectangular, en gris, tiene el primer cero en 1 bin y lóbulos laterales desde −13 dB que bajan despacio. La de Hann, en azul, tiene el primer cero en 2 bins y lóbulos desde −31 dB que caen deprisa. La de Blackman, en amarillo, el primer cero en 3 bins y lóbulos por debajo de −58 dB. La flat-top, en negro, un lóbulo principal ancho y plano con el primer cero en 5 bins y lóbulos por debajo de −90 dB.](figures/05-windows.svg "Cuanto más bajos los lóbulos laterales, más ancho el principal")

Cómo elegir:

- **Rectangular** (ninguna) si la señal cabe entera en la captura (un transitorio que empieza y acaba dentro) o con **muestreo síncrono**, cuando el instrumento ajusta fs para que entre un número entero de periodos.
- **Hann**, por defecto, para señales cuya frecuencia no controlas.
- **Blackman** (o Blackman-Harris) para ver componentes débiles junto a una fuerte, como la distorsión.
- ***Flat-top*** para leer **amplitudes**: el pico sale igual caiga el tono donde caiga.

## Resolución frente a fugas

Que dos tonos se distingan depende de la resolución y de la ventana. Con 0,1 s (Δf = 10 Hz), tonos de 100 y 105 Hz están a medio bin y ninguna ventana los separa. La única solución es mirar **más tiempo**:

```python
def picos(amp, fs, umbral_db=-20):
    """Frecuencias de los máximos locales que no bajan de umbral_db respecto al mayor."""
    n = 2 * (len(amp) - 1)
    tope = max(amp)
    return [k * fs / n for k in range(1, len(amp) - 1)
            if amp[k] > amp[k - 1] and amp[k] >= amp[k + 1]
            and 20 * math.log10(amp[k] / tope) > umbral_db]


def dos_tonos(n, fs=1000):
    return [math.sin(2 * math.pi * 100 * i / fs) + math.sin(2 * math.pi * 105 * i / fs)
            for i in range(n)]


print(picos(espectro_ventana(dos_tonos(100), hann(100)), 1000))  # => [100.0]
print(picos(espectro_ventana(dos_tonos(400), hann(400)), 1000))  # => [100.0, 105.0]
```

Con 400 muestras (0,4 s, Δf = 2,5 Hz) los tonos quedan a 2 bins y salen los dos. La tentación es el **relleno con ceros** (*zero padding*): añadir 300 ceros a las 100 muestras da 400 bins separados 2,5 Hz. Pero los ceros no son información: la DFT rellena dibuja la misma curva en más puntos.

```python
w100 = hann(100)
relleno = [xi * wi for xi, wi in zip(dos_tonos(100), w100)] + [0.0] * 300
amp_relleno = [a / 0.5 / (400 / 100) for a in amplitudes(dft(relleno))]
print(picos(amp_relleno, 1000))  # => [102.5]
```

Un único pico, entre los dos tonos. El relleno interpola (dibuja más suave, acerca el pico de un tono aislado a su frecuencia y lleva N a una potencia de dos para la FFT del capítulo 6), pero no resuelve: la resolución solo se compra con **tiempo de observación**.

## El suelo de ruido y la ganancia de proceso

Debajo de los picos hay una alfombra, el **suelo de ruido**, y su altura depende de cómo se calcula la DFT. Un tono en un bin da |X[k]| = A·N/2, que crece con N. El ruido blanco de valor eficaz σ (capítulo 23 de *Electrónica analógica*) reparte su potencia por todos los bins y da, de media, |X[k]|² = N·σ²: su amplitud crece solo con √N. Así que

tono / ruido de un bin = (A·N/2)² / (N·σ²) = (N/2) · (A²/2)/σ²

El último factor es la SNR en el tiempo (capítulo 2), y la DFT la mejora en N/2: la **ganancia de proceso**, 10·log₁₀(N/2) dB. Cada bin es un filtro de ancho Δf, y cuanto más estrecho, menos ruido deja pasar mientras el tono entra entero. Con una ventana, cada bin mide ENBW·Δf y la ganancia se reduce en ENBW (1,76 dB con la Hann).

Un tono de 10 mV en ruido de 100 mV eficaces tiene una SNR de −23 dB, invisible en el osciloscopio. Con N = 4096 debería asomar unos 10 dB:

```python
import random

random.seed(5)
FS3 = N3 = 4096                                   # Δf = 1 Hz
x3 = [0.01 * math.sin(2 * math.pi * 500 * i / FS3) + random.gauss(0, 0.1) for i in range(N3)]
giro3 = [cmath.exp(-2j * math.pi * m / N3) for m in range(N3)]


def bin_dft(x, k, giro):
    """Un solo bin de la DFT: N productos."""
    n = len(x)
    return sum(x[i] * giro[k * i % n] for i in range(n))


tono = abs(bin_dft(x3, 500, giro3)) ** 2
suelo = sum(abs(bin_dft(x3, k, giro3)) ** 2 for k in range(400, 600) if k != 500) / 199
snr_tiempo = 10 * math.log10((0.01 ** 2 / 2) / 0.1 ** 2)
print(round(snr_tiempo, 1), round(10 * math.log10(N3 / 2), 1))  # => -23.0 33.1
print(round(10 * math.log10(tono / suelo), 1))  # => 10.8
```

El tono sale 10,8 dB sobre la media de los bins vecinos, cerca de los 10,1 de la cuenta; la diferencia es el azar de este ruido. Consecuencias:

- **Más muestras bajan el suelo, no el tono**: de 1000 a 100.000 puntos de FFT, el suelo baja 20 dB y aparecen picos nuevos sin que la señal cambie.
- **El suelo no se alisa con N**: cada bin de ruido baila igual. Para alisarlo se **promedian espectros** (método de Welch, modo *average* del osciloscopio).
- Un nivel de ruido no significa nada sin el ancho de cada bin: por eso se da como **densidad** (nV/√Hz) o con el **ancho de banda de resolución**, RBW = ENBW·fs/N.

## Leer un espectro de verdad

El botón FFT de un osciloscopio hace lo de este capítulo: toma la captura, aplica la ventana elegida, calcula la DFT con una FFT y dibuja el módulo en dB. Antes de interpretar, mira el **intervalo** (de 0 a fs/2, que cambia con la base de tiempos), la **resolución** (1/T: una captura de 1 ms no separa nada más fino que 1 kHz), la **escala** (dBV suele ser respecto a 1 V **eficaz**: una senoide de 1 V de pico sale a −3,01 dBV; con la tarjeta de sonido, dBFS, capítulo 2) y la **ventana**.

Luego, qué buscar: el **bin 0** (una continua grande fuga sobre las frecuencias bajas: resta la media antes); la **fundamental y sus armónicos** (solo impares indica una forma simétrica, capítulo 4); rayas en **50 Hz y múltiplos**, la red que se cuela por acoplamiento aunque tu circuito no la use; **espurios** que no son múltiplo de nada conocido (otro reloj, una fuente conmutada, o un **alias** doblado desde más arriba de fs/2, capítulo 12: si cambias fs, el alias se mueve y una raya real no), y el **suelo**, que solo se compara entre capturas con los mismos ajustes.

## En la mesa

Vas a medir el espectro de la onda cuadrada de 1 kHz del capítulo 4 con la tarjeta de sonido, como en el capítulo 20 de *Circuitos* (repasa allí el divisor que protege la entrada: no más de unos cientos de milivoltios), y a ver el festoneo y las ventanas. Con un osciloscopio con FFT sirve igual. Graba a 48 kHz y analiza trozos de N = 4800 muestras (0,1 s): Δf = 10 Hz, y 1000 Hz cae en el bin 100.

```bash
arecord -D hw:1 -f S16_LE -r 48000 -c 1 -d 1 cuadrada.wav   # ajusta hw:1 a tu tarjeta (arecord -l)
```

El análisis lee el WAV con el `leer_wav` del capítulo 20 de *Circuitos* y calcula solo los bins que importan (la DFT completa de 4800 puntos es lenta en Python puro; el capítulo 6 lo arregla). Aquí se comprueba con una cuadrada sintética de ±0,2 V:

```python
FS_T, N_T = 48000, 4800
giro_t = [cmath.exp(-2j * math.pi * m / N_T) for m in range(N_T)]


def cuadrada(f, n=N_T, fs=FS_T, a=0.2):
    """Cuadrada de ±a con los armónicos que pasan el filtro antialias (ideal) de la tarjeta."""
    hs = range(1, int(fs / 2 / f) + 1, 2)
    return [sum(4 * a / math.pi * math.sin(2 * math.pi * h * f * i / fs) / h for h in hs)
            for i in range(n)]


def armonicos_db(x, f0, w, fs=FS_T, hasta=7):
    """Nivel de los armónicos impares respecto a la fundamental, en el bin más cercano."""
    xw = [xi * wi for xi, wi in zip(x, w)]
    niv = {h: abs(bin_dft(xw, round(h * f0 * len(x) / fs), giro_t)) for h in range(1, hasta + 1, 2)}
    return [round(20 * math.log10(niv[h] / niv[1]), 2) for h in (3, 5, 7)]


rect_t, hann_t = [1.0] * N_T, hann(N_T)
print(armonicos_db(cuadrada(1000), 1000, rect_t))  # => [-9.54, -13.98, -16.9]
print([round(20 * math.log10(1 / h), 2) for h in (3, 5, 7)])  # => [-9.54, -13.98, -16.9]
```

En un bin, incluso sin ventana, salen los niveles teóricos (el armónico n mide 1/n de la fundamental). La cuadrada sintética lleva solo los armónicos por debajo de 24 kHz, como la que llega al convertidor tras el filtro antialias; una cuadrada «perfecta» muestreada sin más daría −9,49 dB en el tercero, porque sus armónicos altos se doblan sobre los bajos (capítulo 12).

| Medida | Valor esperado | Margen razonable |
|---|---|---|
| 3.er armónico (3 kHz) | −9,54 dB | ±0,5 dB |
| 5.º armónico (5 kHz) | −13,98 dB | ±0,5 dB |
| 7.º armónico (7 kHz) | −16,90 dB | ±0,5 dB |
| 2.º armónico (2 kHz) | por debajo de −40 dB | depende del ciclo de trabajo del generador |

El margen cubre la respuesta de la tarjeta, que no es plana del todo, y los flancos del generador; por encima de unos 15 kHz el filtro antialias recorta, así que no compares más allá del 13.º armónico. Después sube el generador a 1003 Hz y repite con tres ventanas. Lo que vas a ver:

```python
x_desv = cuadrada(1003)
gc_hann = sum(hann_t) / N_T
flat_t = coseno_suma(VENTANAS["flat-top"][0], N_T)


def pico_fundamental(x, w, gc):
    xw = [xi * wi for xi, wi in zip(x, w)]
    return round(20 * math.log10(abs(bin_dft(xw, 100, giro_t)) / (N_T / 2) / gc / (4 * 0.2 / math.pi)), 2)


print(pico_fundamental(x_desv, rect_t, 1.0), pico_fundamental(x_desv, hann_t, gc_hann))  # => -1.32 -0.51
print(armonicos_db(x_desv, 1003, rect_t))  # => [-8.39, -16.57, -15.75]
print(armonicos_db(x_desv, 1003, hann_t))  # => [-9.09, -14.9, -16.45]
print(armonicos_db(x_desv, 1003, flat_t))  # => [-9.54, -13.99, -16.9]
```

La fundamental está a 0,3 bins de su bin y pierde 1,32 dB sin ventana y 0,51 con la Hann. Los armónicos se descolocan más, porque el desvío se multiplica: el quinto (5015 Hz) cae justo a medio bin. Sin ventana, el tercero parece **subir** a −8,4 dB y el quinto baja a −16,6, por debajo del séptimo: los números ya no dicen nada de la forma de onda. Con la Hann, el error baja de un decibelio, y con la *flat-top*, a una centésima.

## Avería

Un compañero mide la distorsión del amplificador de auriculares del capítulo 14 de *Electrónica analógica* con un tono de 1 kHz y la DFT de 4800 muestras a 48 kHz, sin ventana. Sus notas: «con el generador en 1000 Hz, el pico está en −6,02 dBFS y el tercer armónico en −80 dBFS. Al día siguiente, sin tocar el montaje, el pico sale en −9,9 dBFS y hay una alfombra de "armónicos" entre −40 y −50 dBFS; el generador marca 1005 Hz porque alguien tocó la rueda». ¿Se ha estropeado el amplificador?

<details class="ej" markdown="1">
<summary>Ver el diagnóstico</summary>

No: ha cambiado el tono. Con 1005 Hz y Δf = 10 Hz, la fundamental cae a medio bin, y sin ventana pierde los 3,92 dB del festoneo: de −6,02 a −9,94 dBFS. La falda de la sinc, que baja solo 6 dB por octava, reparte energía por todos los bins: a diez bins del tono está todavía unos 30 dB por debajo de él, hacia −36 dBFS, y sigue bajando despacio. Esa alfombra son fugas, y tapan el tercer armónico de −80 dBFS.

Se demuestra sin el amplificador: con el generador conectado directamente a la tarjeta (con el divisor) sale la misma alfombra. Ante una medida rara, lo primero es **medir la medida**, como la calibración del capítulo 28 de *Circuitos*.

Arreglos, de mejor a peor: elegir N para que entre un número entero de ciclos (con 1005 Hz a 48 kHz, N = 9600 da 201 ciclos exactos), usar la Blackman o la *flat-top* (lóbulos por debajo de −58 y −93 dB) o, al menos, la Hann. Los analizadores de audio hacen lo primero: generan ellos el tono a una frecuencia que encaja con su fs.
</details>

## Resumen

- La **transformada de Fourier**, X(f) = ∫x(t)·e^(−j2πft)dt, es el límite de la serie cuando el periodo crece sin fin. Periódica → rayas; no periódica → espectro continuo, una densidad (V/Hz).
- **Lo estrecho es ancho**: un pulso de anchura τp ocupa hasta 1/τp; un sistema de primer orden cumple t_r·f_c ≈ 0,35.
- **Propiedades**: linealidad; un retardo es una fase lineal; la convolución es un producto (Y = H·X); modular traslada el espectro. Las señales reales se muestran con una cara.
- La **DFT** de N muestras da bins en k·fs/N; la **resolución** es 1/T y solo mejora observando más tiempo. Un tono en un bin da |X| = A·N/2.
- La DFT supone que la captura se repite. Si un tono no cabe entero, hay **fugas**: el pico pierde hasta 3,92 dB y la falda tapa los tonos débiles.
- Las **ventanas** bajan los lóbulos laterales a cambio de ensanchar el principal: Hann por defecto, Blackman para rango dinámico, *flat-top* para amplitudes, ninguna para transitorios completos o muestreo síncrono. Su ganancia coherente se corrige.
- El **relleno con ceros** interpola, no resuelve.
- El **suelo de ruido** baja con N (ganancia de proceso 10·log₁₀(N/2) dB, menos la ENBW), pero no se alisa: para eso se promedian espectros.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Grabas a 48 kHz y calculas una DFT de 4096 puntos. ¿Cuál es la resolución? ¿Distinguirías tonos de 1000 y 1005 Hz con la Hann? ¿Qué cambiarías?</summary>

Δf = 48000/4096 ≈ 11,7 Hz: la captura dura 85 ms. Los tonos están a menos de medio bin, y con la Hann (±2 bins) se ven como uno solo; ni la rectangular los separaría.

Para separarlos con la Hann deben estar a unos 2 bins: Δf ≈ 2,5 Hz y T = 0,4 s, unas 19.200 muestras a 48 kHz (en la práctica 32.768 para la FFT). Bajar fs no cambia Δf para el mismo tiempo, pero reduce las muestras: a 8 kHz bastan 4096 (0,51 s). Rellenar con ceros no serviría: más bins, la misma curva.

```python
print(round(48000 / 4096, 1), round(4096 / 48000 * 1000, 1), round(2 * 48000 / 5))  # => 11.7 85.3 19200
```
</details>

<details class="ej" markdown="1">
<summary>2. Con la Hann, un tono a δ bins de su bin k (0 ≤ δ ≤ 1) cumple con mucha aproximación |X[k+1]|/|X[k]| = (1 + δ)/(2 − δ). Despeja δ y estima la frecuencia del tono de 1003 Hz de «En la mesa» con dos bins.</summary>

Con α el cociente, α·(2 − δ) = 1 + δ, así que δ = (2α − 1)/(α + 1). La relación sale de la forma del lóbulo principal de la Hann, proporcional a sinc(πδ)/(1 − δ²) para N grande: al dividir el valor en δ − 1 entre el valor en δ, los senos se cancelan. Con una senoide pura de 1003 Hz:

```python
tono_1003 = [math.sin(2 * math.pi * 1003 * i / FS_T) * hann_t[i] for i in range(N_T)]
x100, x101 = abs(bin_dft(tono_1003, 100, giro_t)), abs(bin_dft(tono_1003, 101, giro_t))
alfa = x101 / x100
delta = (2 * alfa - 1) / (alfa + 1)
print(round(delta, 4), round((100 + delta) * FS_T / N_T, 2))  # => 0.3 1003.0
```

δ = 0,3 bins: 1003,0 Hz, con una resolución de 10 Hz. Es el truco de los afinadores y frecuencímetros por FFT: la resolución limita **separar** dos tonos, pero la frecuencia de **uno solo** se estima mucho mejor interpolando. Con δ también se corrige el festoneo, dividiendo |X[k]| por la ganancia de la ventana a δ bins.
</details>

<details class="ej" markdown="1">
<summary>3. La planta térmica de referencia (capítulo 19), con un lazo mal sintonizado, oscila. Guardas la temperatura del NTC cada segundo durante 20 minutos. ¿Cómo sacas el periodo con una DFT? ¿Por qué conviene restar la media?</summary>

Con fs = 1 Hz y N = 1200, Δf ≈ 0,83 mHz: un periodo de 170 s cae en el bin 7,06. La continua (unos 50 °C) es enorme frente a una oscilación de menos de un grado, y sus fugas tapan justo los bins bajos. Restando la media y con la Hann, el pico sale limpio. Con datos sintéticos (0,8 °C de oscilación, periodo de 170 s, 0,1 °C de ruido):

```python
random.seed(7)
temp = [50 + 0.8 * math.sin(2 * math.pi * i / 170) + random.gauss(0, 0.1) for i in range(1200)]
media = sum(temp) / len(temp)
w1200 = hann(1200)
amp_t = espectro_ventana([v - media for v in temp], w1200)
k_max = max(range(1, 100), key=lambda k: amp_t[k])
print(k_max, round(1200 / k_max, 1), round(amp_t[k_max], 2))  # => 7 171.4 0.81
sin_restar = espectro_ventana(temp, w1200)
print(round(sin_restar[1], 1), round(sin_restar[7], 2))  # => 50.0 0.81
```

Pico en el bin 7: unos 171 s, con la resolución de un bin (entre 150 y 200 s); la interpolación del ejercicio 2 lo afina. La amplitud, 0,81 °C. Sin restar la media, la Hann extiende la continua al bin 1 con la mitad de altura, y la corrección de ganancia coherente la deja en 50 °C: aquí el bin 7 aún se libra, pero sin ventana, o con una oscilación más lenta, la falda de la continua la taparía. El periodo de oscilación sirve después para sintonizar el lazo (capítulo 22).
</details>
