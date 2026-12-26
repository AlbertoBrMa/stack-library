# Filtros FIR

Un filtro analógico es un puñado de resistencias y condensadores: su respuesta la deciden los valores de los componentes, con sus tolerancias, y no hay forma de hacer un paso bajo de orden 30 sin una placa llena de operacionales. Un filtro digital es una cuenta: cada muestra de salida se calcula con unas cuantas muestras de entrada y unos coeficientes que no derivan con la temperatura. El más directo de todos es el **FIR** (*finite impulse response*, respuesta al impulso finita): la salida es una suma ponderada de las últimas N entradas, y nada más.

Este capítulo empieza por el FIR más sencillo, la media móvil, y lee en su respuesta en frecuencia lo que hace (y lo que no). Luego verás por qué un FIR simétrico retrasa todas las frecuencias lo mismo, cómo se diseña uno con la técnica de la ventana del capítulo 5, cuántos coeficientes hacen falta, cómo se lleva a coma fija en Q15 y cómo se programa con un búfer circular. Termina en el ATmega328P, midiendo en el simulador cuántos ciclos cuesta cada coeficiente, y en la mesa, con el generador y el osciloscopio. La transformada Z del capítulo 13 da el lenguaje; la convolución del capítulo 3, el mecanismo.

## La media móvil: el FIR más sencillo

Lees un sensor ruidoso y quieres un valor más estable: sumas las últimas N lecturas y divides entre N. Eso es un filtro:

y[n] = (x[n] + x[n−1] + … + x[n−N+1]) / N

Su respuesta al impulso (la salida cuando la entrada es un 1 aislado, capítulo 3) son N muestras de valor 1/N y luego ceros: **finita**, de ahí el nombre. Cualquier FIR tiene la misma forma, con coeficientes h[k] distintos en lugar de todos iguales:

y[n] = h[0]·x[n] + h[1]·x[n−1] + … + h[N−1]·x[n−N+1]

Es la convolución del capítulo 3 con una respuesta al impulso de N muestras. Con la transformada Z del capítulo 13, cada retraso de una muestra es un factor z⁻¹, así que la función de transferencia es un polinomio en z⁻¹:

H(z) = h[0] + h[1]·z⁻¹ + … + h[N−1]·z^−(N−1)

No hay denominador: todos los polos están en z = 0, dentro de la circunferencia unidad. **Un FIR es siempre estable**, con cualquier coeficiente, en coma flotante o en coma fija. Es su primera gran ventaja.

La respuesta en frecuencia sale de evaluar H(z) en la circunferencia unidad, z = e^{jΩ}, con Ω = 2π·f/fs la frecuencia digital en radianes por muestra (capítulo 13). Para la media móvil de 8 muestras a 10 kHz:

```python
import cmath
import math

FS = 10_000

def respuesta(h, f, fs=FS):
    """H(e^{jΩ}) de un FIR con coeficientes h, a f hercios."""
    w = 2 * math.pi * f / fs
    return sum(c * cmath.exp(-1j * w * k) for k, c in enumerate(h))

def db(x):
    return 20 * math.log10(max(abs(x), 1e-12))

media8 = [1 / 8] * 8
print([round(db(respuesta(media8, f)), 2) for f in (0, 100, 500, 1250, 2500)])  # => [0.0, -0.09, -2.38, -240.0, -240.0]
```

Ganancia 1 en continua, casi nada de atenuación a 100 Hz y **ceros exactos** (−240 dB es el suelo de la función) a 1250 y 2500 Hz. La suma geométrica da la fórmula cerrada:

|H| = |sin(N·Ω/2)| / (N·|sin(Ω/2)|)

que se anula cuando N·Ω/2 es un múltiplo de π, es decir, en f = k·fs/N: 1250, 2500 y 3750 Hz para N = 8. Una senoide cuyo periodo cabe un número entero de veces en la ventana de N muestras suma cero exactamente, porque sus partes positivas y negativas se compensan:

```python
def media_cerrada(n, f, fs=FS):
    w = 2 * math.pi * f / fs
    return 1.0 if w == 0 else abs(math.sin(n * w / 2) / (n * math.sin(w / 2)))

print(all(abs(abs(respuesta(media8, f)) - media_cerrada(8, f)) < 1e-12 for f in range(1, 5000, 7)))  # => True
print([round(media_cerrada(8, f), 3) for f in (1800, 3100)])  # => [0.229, 0.151]
```

![Gráfica del módulo en decibelios de la media móvil de 4 y de 8 muestras a 10 kHz, de 0 a 5 kHz en escala lineal. Las dos empiezan en 0 dB. La de 8 muestras cae a cero en 1250, 2500 y 3750 Hz, y entre los ceros tiene lóbulos que solo bajan hasta unos −13 dB el primero, −16 dB el segundo y −18 dB el tercero. La de 4 muestras cae a cero en 2500 Hz y su único lóbulo, hacia 3,7 kHz, se queda en unos −11 dB.](figures/14-moving-average.svg "La media móvil: ceros exactos en múltiplos de fs/N, pero lóbulos que apenas atenúan entre ellos")

La gráfica enseña lo que la media móvil **no** hace bien: entre los ceros, los lóbulos se quedan en −13 dB el primero, y una senoide de 1800 Hz sale con el 23 % de su amplitud. Es un mal paso bajo. Pero hay dos trabajos en los que es imbatible:

- **Quitar el ruido blanco manteniendo un escalón limpio.** De todos los filtros con N coeficientes, es el que más reduce el ruido aleatorio (lo divide por √N) con la respuesta al escalón más rápida: una rampa de N muestras, sin sobreoscilación.
- **Eliminar una frecuencia conocida y sus armónicos**, poniendo sus ceros encima. Con la red de 50 Hz, una media de 20 ms (200 muestras a 10 kHz) anula 50, 100, 150 Hz… todos los armónicos del zumbido a la vez:

```python
print([round(media_cerrada(200, f), 4) for f in (50, 100, 150, 25, 49)])  # => [0.0, 0.0, 0.0, 0.6366, 0.0204]
```

A 49 Hz deja aún pasar el 2 %, pero la red europea se aparta de 50 Hz normalmente menos de una décima de hercio, y eso basta. Los multímetros de sobremesa hacen exactamente esto: integran durante un número entero de ciclos de red (lo llaman NPLC, *number of power line cycles*).

Doscientas muestras parecen caras, pero la media móvil no necesita 200 multiplicaciones: cada muestra nueva entra en la suma y la que sale de la ventana se resta, dos operaciones por muestra sea cual sea N. Es el principio de los filtros CIC (*cascaded integrator-comb*) que llevan dentro los ADC sigma-delta. Para el resto de los FIR no hay atajo: N coeficientes distintos son N multiplicaciones.

## Fase lineal: todas las frecuencias llegan a la vez

Un filtro no solo cambia la amplitud de cada frecuencia: también la retrasa. Si retrasa unas más que otras, una forma de onda que contiene varias (un pulso, una onda cuadrada, la voz) sale deformada aunque ninguna de sus componentes haya cambiado de amplitud. Es el defecto de los filtros analógicos de corte rápido: el Chebyshev del capítulo 22 de *Electrónica analógica* sobreoscila un 14,6 % en el escalón y el Bessel, que tiene el retardo más constante, se paga con un corte más blando.

Un FIR cuyos coeficientes son **simétricos**, h[k] = h[N−1−k], no tiene ese problema. Emparejando cada término con su simétrico alrededor del centro M = (N−1)/2:

H(e^{jΩ}) = e^{−jΩM} · (h[M] + 2·h[M−1]·cos Ω + 2·h[M−2]·cos 2Ω + …)

El paréntesis es real: solo cambia la amplitud (y el signo). Toda la fase está en e^{−jΩM}, que es un retraso puro de M muestras, **el mismo para todas las frecuencias**. Se llama fase lineal porque la fase cae en línea recta con la frecuencia, −Ω·M. El retardo de grupo, −dφ/dω, es la pendiente de esa recta y vale M muestras en toda la banda:

```python
def fase(h, f):
    return cmath.phase(respuesta(h, f))

def retardo_grupo(h, f, df=1.0):
    """−dφ/dω en muestras, con una diferencia finita (sin salto de 2π entre f y f + df)."""
    dphi = cmath.phase(respuesta(h, f + df) / respuesta(h, f))
    return -dphi / (2 * math.pi * df / FS)

print([round(retardo_grupo(media8, f), 6) for f in (10, 300, 900)])  # => [3.5, 3.5, 3.5]
```

La media de 8 muestras retrasa 3,5 muestras, 350 µs, todas las frecuencias por igual. La fase lineal es la razón de usar un FIR en audio, en comunicaciones (los pulsos de un enlace digital no se pueden deformar) y en medida. El precio es ese retraso, que crece con N: un FIR de 101 coeficientes a 10 kHz retrasa 5 ms. En un lazo de control, como el del capítulo 21 de *Electrónica de potencia*, cada muestra de retraso es fase perdida, y por eso dentro de un lazo casi nunca hay un FIR largo.

## Diseñar con una ventana

¿Qué respuesta al impulso tiene un paso bajo **ideal**, ganancia 1 hasta fc y 0 después? La transformada inversa del capítulo 5: una sinc,

h_ideal[m] = sin(Ωc·m) / (π·m), con Ωc = 2π·fc/fs y h_ideal[0] = Ωc/π

que se extiende hasta el infinito en los dos sentidos. No se puede calcular (necesitaría muestras del futuro y una suma infinita), así que se toma un trozo de N muestras centrado en m = 0 y se retrasa M muestras para que el filtro sea causal. Cortar a lo bruto es multiplicar la sinc por una **ventana rectangular**, y en frecuencia eso convoluciona el escalón ideal con el espectro de la ventana: el rizado de Gibbs del capítulo 4 y las fugas del capítulo 5, ahora en la respuesta del filtro. La cura es la misma: una ventana que baje suave hasta cero en los extremos, como la de Hamming o la de Blackman.

El método completo son tres líneas: sinc, ventana y normalizar para que los coeficientes sumen 1 (ganancia 1 en continua). Para un paso bajo de 1 kHz a 10 kHz con 31 coeficientes:

```python
VENTANAS = {
    "rectangular": lambda n, N: 1.0,
    "hamming": lambda n, N: 0.54 - 0.46 * math.cos(2 * math.pi * n / (N - 1)),
    "blackman": lambda n, N: 0.42 - 0.5 * math.cos(2 * math.pi * n / (N - 1)) + 0.08 * math.cos(4 * math.pi * n / (N - 1)),
}

def paso_bajo(n_coef, fc, ventana, fs=FS):
    """FIR paso bajo por el método de la ventana, con ganancia 1 en continua."""
    m0 = (n_coef - 1) / 2
    wc = 2 * math.pi * fc / fs
    h = []
    for n in range(n_coef):
        m = n - m0
        ideal = wc / math.pi if m == 0 else math.sin(wc * m) / (math.pi * m)
        h.append(ideal * VENTANAS[ventana](n, n_coef))
    total = sum(h)
    return [c / total for c in h]

def lobulo_maximo(h, fc, fs=FS):
    """Atenuación del peor lóbulo, a partir del primer mínimo después de fc (rejilla de 1 Hz)."""
    g = [db(respuesta(h, f, fs)) for f in range(0, fs // 2 + 1)]
    i = fc
    while not g[i] < g[i - 1] or not g[i] < g[i + 1]:
        i += 1
    return i, round(max(g[i:]), 1)

for nombre in VENTANAS:
    h = paso_bajo(31, 1000, nombre)
    print(nombre, round(db(respuesta(h, 1000)), 2), lobulo_maximo(h, 1000))
```

```text
rectangular -6.81 (1207, -22.8)
hamming -6.05 (1574, -51.4)
blackman -6.02 (2000, -76.1)
```

![Gráfica del módulo en decibelios de tres FIR paso bajo de 31 coeficientes a 10 kHz, diseñados con la sinc de 1 kHz y tres ventanas, de 0 a 5 kHz. Las tres pasan la banda baja a 0 dB y valen unos −6 dB en 1 kHz. La rectangular cae antes, con su primer cero a 1,2 kHz, pero sus lóbulos se quedan entre −23 y −40 dB. La de Hamming tiene su primer cero hacia 1,57 kHz y lóbulos por debajo de −51 dB. La de Blackman cae más despacio, con el primer cero en 2 kHz, y sus lóbulos quedan por debajo de −76 dB.](figures/14-window-design.svg "Tres ventanas, el mismo número de coeficientes: la transición más estrecha o la banda de rechazo más profunda, no las dos")

Las tres valen unos −6 dB en fc (el método de la ventana pone fc en el punto de media amplitud, no en el de −3 dB) y reparten de forma distinta lo mismo:

| Ventana | Fin de la transición | Peor lóbulo |
|---|---|---|
| Rectangular | 1207 Hz | −22,8 dB |
| Hamming | 1574 Hz | −51,4 dB |
| Blackman | 2000 Hz | −76,1 dB |

La rectangular tiene la transición más estrecha y el peor rechazo; la de Blackman, al revés. La de Hamming es el compromiso habitual. Con los mismos 31 coeficientes, no se puede tener a la vez una transición estrecha y un rechazo profundo: eso es lo que piden más coeficientes.

![Gráfica de los 31 coeficientes del FIR de Hamming, como muestras verticales desde cero, numeradas de 0 a 30. Son simétricos alrededor de la muestra 15, que vale 0,2 y es la mayor. A los lados bajan a 0,185, 0,145 y 0,092, pasan por cero en las muestras 10 y 20, se hacen negativos con un mínimo de −0,025 hacia las muestras 8 y 22, vuelven a cero en las 5 y 25 y tienen un último lóbulo positivo diminuto antes de los ceros de los extremos, 0 y 30.](figures/14-hamming-taps.svg "Los 31 coeficientes: la sinc de 1 kHz, enventanada y simétrica alrededor de la muestra 15")

Los coeficientes valen cero en las muestras 0, 5, 10, 20, 25 y 30: con fc = fs/10, la sinc cruza por cero cada 5 muestras. Son seis multiplicaciones que el ATmega se podrá ahorrar.

### Cuántos coeficientes

La anchura de la transición es inversamente proporcional a N: doblar los coeficientes la estrecha a la mitad. El producto N·Δf/fs, con Δf medida de fc al primer cero, es casi una constante de cada ventana, y de la tabla sale cuánto vale:

```python
for nombre, fin in (("rectangular", 1207), ("hamming", 1574), ("blackman", 2000)):
    print(nombre, round(31 * (fin - 1000) / FS, 2))
```

```text
rectangular 0.64
hamming 1.78
blackman 3.1
```

Con ella se estima el tamaño antes de diseñar (y la simulación lo ajusta después):

```python
def coeficientes(constante, delta_f, fs=FS):
    return round(constante * fs / delta_f) | 1       # impar: un coeficiente central

print(coeficientes(1.78, 574), coeficientes(1.78, 100), coeficientes(3.1, 100))  # => 31 179 311
```

Lo importante es la proporción: una transición de 100 Hz a 10 kHz pide unos **180 coeficientes** con Hamming y más de 300 con Blackman. Separar 50 Hz de 150 Hz a 10 kHz con un FIR es caro; con el IIR del capítulo 15 bastan cinco coeficientes. Cuando la transición es estrecha comparada con fs, el truco es bajar antes la frecuencia de muestreo (diezmar), porque lo que cuenta es la proporción Δf/fs.

## En coma fija: Q15

El ATmega no tiene coma flotante: los coeficientes y las muestras se guardan como enteros de 16 bits que representan fracciones. En **Q15**, el entero n vale n/32768: de −1 a casi +1 en pasos de 1/32768. El producto de dos Q15 es un Q30 en 32 bits, y la suma de productos se hace en un acumulador de 32 bits antes de volver a Q15 con un desplazamiento de 15 bits. Para los coeficientes del filtro de Hamming:

```python
h_ham = paso_bajo(31, 1000, "hamming")
q15 = [round(c * 32768) for c in h_ham]
print(sum(q15), q15[11:16])  # => 32766 [1297, 3011, 4755, 6059, 6542]
```

Redondear cada coeficiente por su lado deja la suma en 32766, no en 32768: en continua, el filtro daría 0,99994 en lugar de 1. Es poco, pero se corrige sin coste sumando la diferencia al coeficiente central, que es el que menos error relativo sufre:

```python
q15[15] += 32768 - sum(q15)
print(sum(q15), q15[15], round(sum(abs(c) for c in q15) / 32768, 4))  # => 32768 6544 1.2939
```

El último número decide si el acumulador puede desbordarse. En el peor caso, cada muestra vale ±32768 con el signo de su coeficiente, y la suma llega a Σ|h|·32768·32768 = 1,29·2³⁰, dentro de los 2³¹ de un `int32_t`. Un filtro con Σ|h| < 2 nunca desborda un acumulador de 32 bits con entradas Q15; si la salida sí pasa de ±1 (un filtro con sobreoscilación lo hace), se **satura** al convertirla a 16 bits en lugar de dejar que dé la vuelta.

¿Cuántos bits necesitan los coeficientes? Cuantizar es sumar a cada coeficiente un error, y ese error tiene su propia respuesta en frecuencia, que se suma a la del filtro y levanta el suelo de la banda de rechazo:

```python
def cuantizar(h, bits):
    escala = 2 ** (bits - 1)
    return [round(c * escala) / escala for c in h]

print([lobulo_maximo(cuantizar(h_ham, b), 1000)[1] for b in (8, 10)])  # => [-32.8, -43.9]
print(lobulo_maximo([c / 32768 for c in q15], 1000)[1])  # => -51.7
```

Con coeficientes de 8 bits, el rechazo cae de 51 a 33 dB; con 10, a 44. Con 16 bits (Q15) queda donde estaba. La regla aproximada: cada bit de los coeficientes da unos 6 dB de suelo, y conviene que ese suelo quede por debajo del rechazo que da la ventana.

## El búfer circular

El filtro necesita las últimas 31 entradas. Desplazar las 31 en cada muestra (`x[30] = x[29]`, …) son 31 copias por muestra: tanto trabajo como el propio filtro. Lo eficiente es dejar las muestras quietas y mover un índice: la muestra nueva se escribe encima de la más vieja, y el índice avanza dando la vuelta al llegar al final. Es el **búfer circular** del capítulo 20 de *Electrónica digital*, ahora leído hacia atrás desde la muestra más reciente.

![Diagrama de bloques de un FIR de N coeficientes en forma directa. La entrada x[n] entra por la izquierda en una cadena de bloques de retardo z⁻¹, de los que salen x[n−1], x[n−2] y así hasta x[n−N+1]. De la entrada y de la salida de cada retardo baja una flecha a un multiplicador por su coeficiente, h0, h1, h2 hasta h(N−1). Los productos llegan a un sumador común, cuya salida es y[n]. Debajo, una nota indica que la cadena de retardos es un búfer circular de N posiciones con un índice que apunta a la muestra más reciente.](figures/14-fir-structure.svg "La forma directa del FIR: una línea de retardos, un multiplicador por coeficiente y una suma")

El mismo fichero sirve en el PC y en el ATmega. Los coeficientes son los Q15 de antes, y el acumulador empieza en 2¹⁴ (medio escalón de la salida) para que el desplazamiento final redondee en lugar de truncar:

```c
// archivo: fir.h
// fir.h: un FIR en Q15 con búfer circular, igual en el PC y en el ATmega.
#ifndef FIR_H
#define FIR_H
#include <stdint.h>

#define FIR_N 31

// Paso bajo de 1 kHz a 10 kHz: sinc enventanada con Hamming, en Q15 (suman 32768).
static const int16_t fir_h[FIR_N] = {
    0, 39, 91, 139, 129, 0, -271, -609, -832, -696, 0, 1297, 3011, 4755, 6059, 6544,
    6059, 4755, 3011, 1297, 0, -696, -832, -609, -271, 0, 129, 139, 91, 39, 0,
};

typedef struct {
    int16_t x[FIR_N];       // las últimas FIR_N entradas
    uint8_t i;              // dónde va la próxima
} fir_t;

static inline int16_t saturar16(int32_t v) {
    return v > INT16_MAX ? INT16_MAX : (v < INT16_MIN ? INT16_MIN : (int16_t)v);
}

static inline int16_t fir_paso(fir_t *f, int16_t x) {
    f->x[f->i] = x;
    int32_t acc = 1L << 14;                  // medio escalón: redondear en vez de truncar
    uint8_t j = f->i;                        // x[n], x[n-1], x[n-2]... hacia atrás
    for (uint8_t k = 0; k < FIR_N; k++) {
        acc += (int32_t)fir_h[k] * f->x[j];
        j = (j == 0) ? FIR_N - 1 : j - 1;
    }
    f->i = (f->i == FIR_N - 1) ? 0 : f->i + 1;
    return saturar16(acc >> 15);             // de Q30 a Q15
}
#endif
```

Tres cosas que no son de adorno. El `(int32_t)` delante del coeficiente obliga a multiplicar en 32 bits: sin él, en el ATmega (donde `int` tiene 16 bits) el producto se calcularía en 16 y se perdería casi entero. El desplazamiento a la derecha de un número negativo es, según el estándar C17, «definido por la implementación»; GCC, Clang y avr-gcc lo hacen aritmético (copian el bit de signo), que es lo que se necesita. Y el índice es de 8 bits porque el ATmega trabaja en bytes: con más de 255 coeficientes habría que cambiarlo.

En el PC se prueba el filtro con un impulso y con senoides de casi media escala, midiendo la amplitud de la salida por su valor eficaz (el pico de las muestras engaña: con 10 muestras por periodo, ninguna cae en la cresta):

```c
#include <math.h>
#include <stdio.h>
#include "fir.h"

// Amplitud de la salida con una senoide de 16000 (casi media escala) a f hercios.
static double amplitud(double f) {
    fir_t s = {0};
    double suma2 = 0;
    for (int n = 0; n < 2100; n++) {
        int16_t x = (int16_t)lround(16000 * sin(6.283185307179586 * f * n / 10000));
        int16_t y = fir_paso(&s, x);
        if (n >= 100) suma2 += (double)y * y;          // sin el arranque
    }
    return sqrt(2 * suma2 / 2000);
}

int main(void) {
    fir_t f = {0};
    int32_t suma = 0;
    for (int k = 0; k < FIR_N; k++) suma += fir_h[k];
    printf("suma de coeficientes: %ld\n", (long)suma);  // => suma de coeficientes: 32768
    int16_t r[4];
    r[0] = fir_paso(&f, 32767);                    // un impulso casi de 1,0
    for (int n = 1; n < 4; n++) r[n] = fir_paso(&f, 0);
    printf("impulso: %d %d %d %d\n", r[0], r[1], r[2], r[3]);  // => impulso: 0 39 91 139
    printf("500 Hz: %.1f dB\n", 20 * log10(amplitud(500) / 16000));  // => 500 Hz: -0.1 dB
    printf("1000 Hz: %.1f dB\n", 20 * log10(amplitud(1000) / 16000));  // => 1000 Hz: -6.1 dB
    printf("2000 Hz: %.1f dB\n", 20 * log10(amplitud(2000) / 16000));  // => 2000 Hz: -69.7 dB
    printf("2500 Hz: %.1f dB\n", 20 * log10(amplitud(2500) / 16000));  // => 2500 Hz: -84.1 dB
}
```

La respuesta al impulso reproduce los coeficientes, como debe. A 500, 1000 y 2000 Hz, la salida coincide con lo que calculó Python con los coeficientes Q15 (−0,1, −6,05 y −70,6 dB) salvo unas décimas. A 2500 Hz, la teoría da más de −100 dB, pero la salida vale −84 dB: es el redondeo de la salida a un entero, ±½ escalón de 16000, que no se puede bajar sin más bits a la salida. Es el suelo de ruido de cuantificación del capítulo 12.

## En el ATmega: cuánto cuesta un coeficiente

En el PC, 31 multiplicaciones no se notan. En el ATmega, a 10 kHz, hay 1600 ciclos por muestra para todo: leer el ADC, filtrar, escribir el PWM y lo que el firmware tenga que hacer además. El AVR multiplica dos bytes en 2 ciclos (`MUL`), pero un producto de 16 × 16 bits con resultado de 32 son cuatro `MUL` y unas cuantas sumas, y la suma de 32 bits son cuatro instrucciones más. El Timer1, sin preescalador, cuenta ciclos del procesador, y simavr es exacto en ciclos (como en el capítulo 21 de *Electrónica de potencia*). El `uart.h` es el común de los libros de electrónica:

```avr
// archivo: uart.h
// La UART como salida y entrada estándar: printf y fgets viajan por el cable USB-serie.
#ifndef UART_H
#define UART_H
#include <avr/io.h>
#include <stdio.h>
#define BAUD 9600
#include <util/setbaud.h>

static int uart_escribir(char c, FILE *flujo) {
    (void)flujo;
    while (!(UCSR0A & _BV(UDRE0))) {}
    UDR0 = c;
    return 0;
}

static int uart_leer(FILE *flujo) {
    (void)flujo;
    while (!(UCSR0A & _BV(RXC0))) {}
    return UDR0;
}

static FILE uart = FDEV_SETUP_STREAM(uart_escribir, uart_leer, _FDEV_SETUP_RW);

static inline void uart_iniciar(void) {
    UBRR0H = UBRRH_VALUE;
    UBRR0L = UBRRL_VALUE;
#if USE_2X
    UCSR0A |= _BV(U2X0);
#else
    UCSR0A &= ~_BV(U2X0);
#endif
    UCSR0B = _BV(TXEN0) | _BV(RXEN0);
    stdout = stdin = &uart;
}
#endif
```

Y el mismo `fir.h`, que el comprobador del ATmega escribe aparte (cada comprobador trabaja en su propio directorio):

```avr
// archivo: fir.h
// fir.h: un FIR en Q15 con búfer circular, igual en el PC y en el ATmega.
#ifndef FIR_H
#define FIR_H
#include <stdint.h>

#define FIR_N 31

// Paso bajo de 1 kHz a 10 kHz: sinc enventanada con Hamming, en Q15 (suman 32768).
static const int16_t fir_h[FIR_N] = {
    0, 39, 91, 139, 129, 0, -271, -609, -832, -696, 0, 1297, 3011, 4755, 6059, 6544,
    6059, 4755, 3011, 1297, 0, -696, -832, -609, -271, 0, 129, 139, 91, 39, 0,
};

typedef struct {
    int16_t x[FIR_N];       // las últimas FIR_N entradas
    uint8_t i;              // dónde va la próxima
} fir_t;

static inline int16_t saturar16(int32_t v) {
    return v > INT16_MAX ? INT16_MAX : (v < INT16_MIN ? INT16_MIN : (int16_t)v);
}

static inline int16_t fir_paso(fir_t *f, int16_t x) {
    f->x[f->i] = x;
    int32_t acc = 1L << 14;                  // medio escalón: redondear en vez de truncar
    uint8_t j = f->i;                        // x[n], x[n-1], x[n-2]... hacia atrás
    for (uint8_t k = 0; k < FIR_N; k++) {
        acc += (int32_t)fir_h[k] * f->x[j];
        j = (j == 0) ? FIR_N - 1 : j - 1;
    }
    f->i = (f->i == FIR_N - 1) ? 0 : f->i + 1;
    return saturar16(acc >> 15);             // de Q30 a Q15
}
#endif
```

Tres versiones del mismo filtro. La segunda **duplica el búfer**: cada muestra se escribe en dos sitios, i e i + 31, y así las 31 muestras anteriores a la más reciente están siempre seguidas en memoria, sin preguntar en cada vuelta si hay que dar la vuelta. La tercera aprovecha la **simetría**: h[k] = h[30−k], así que se suman primero las dos muestras que comparten coeficiente y se multiplica una vez, y los coeficientes nulos ni se recorren. Las tres reciben un escalón de 16352, el máximo que dará el ADC en el capítulo 16 ((1023 − 512) << 5):

```avr
#include "uart.h"
#include "fir.h"
#include <avr/interrupt.h>
#include <avr/sleep.h>

// El búfer duplicado: cada muestra se escribe en i y en i + FIR_N, y el bucle recorre
// FIR_N posiciones seguidas sin preguntar nunca por el final.
typedef struct {
    int16_t x[2 * FIR_N];
    uint8_t i;
} fir2_t;

static inline int16_t fir2_paso(fir2_t *f, int16_t x) {
    f->x[f->i] = x;
    f->x[f->i + FIR_N] = x;
    int32_t acc = 1L << 14;
    const int16_t *p = &f->x[f->i + FIR_N];          // x[n], y hacia atrás
    for (uint8_t k = 0; k < FIR_N; k++) acc += (int32_t)fir_h[k] * *p--;
    f->i = (f->i == FIR_N - 1) ? 0 : f->i + 1;
    return saturar16(acc >> 15);
}

// Simétrico: h[k] = h[30 - k]. Se suman primero las dos muestras que comparten coeficiente y se
// multiplica una vez; los coeficientes nulos (k = 0, 5, 10) ni se recorren.
static const uint8_t par_k[] = {1, 2, 3, 4, 6, 7, 8, 9, 11, 12, 13, 14};

static inline int16_t fir3_paso(fir2_t *f, int16_t x) {
    f->x[f->i] = x;
    f->x[f->i + FIR_N] = x;
    const int16_t *p = &f->x[f->i + FIR_N];          // p[-k] es x[n-k]
    int32_t acc = 1L << 14;
    acc += (int32_t)fir_h[15] * p[-15];
    for (uint8_t m = 0; m < sizeof par_k; m++) {
        uint8_t k = par_k[m];
        acc += (int32_t)fir_h[k] * (int16_t)(p[-k] + p[k - 30]);   // cabe: |x| <= 16384
    }
    f->i = (f->i == FIR_N - 1) ? 0 : f->i + 1;
    return saturar16(acc >> 15);
}

fir_t a;
fir2_t b, c;
__attribute__((noinline)) int16_t paso_a(int16_t x) { return fir_paso(&a, x); }
__attribute__((noinline)) int16_t paso_b(int16_t x) { return fir2_paso(&b, x); }
__attribute__((noinline)) int16_t paso_c(int16_t x) { return fir3_paso(&c, x); }

int main(void) {
    uart_iniciar();
    TCCR1B = _BV(CS10);                   // Timer1 sin preescalador: cuenta ciclos
    int16_t ya = 0, yb = 0, yc = 0;
    uint16_t ta = 0, tb = 0, tc = 0;
    for (uint8_t n = 0; n < 40; n++) {    // un escalón de 16352: el máximo que da el ADC, 511 << 5
        TCNT1 = 0;
        ya = paso_a(16352);
        ta = TCNT1;
        TCNT1 = 0;
        yb = paso_b(16352);
        tb = TCNT1;
        TCNT1 = 0;
        yc = paso_c(16352);
        tc = TCNT1;
    }
    printf("circular: %d en %u ciclos\n", ya, ta);  // => circular: 16352 en 2167 ciclos
    printf("duplicado: %d en %u ciclos\n", yb, tb);  // => duplicado: 16352 en 1936 ciclos
    printf("simetrico: %d en %u ciclos\n", yc, tc);  // => simetrico: 16352 en 1146 ciclos
    cli();
    sleep_mode();
}
```

Las tres dan 16352, el escalón entero: la ganancia en continua es exactamente 1. Los tiempos son el aviso:

- **La versión directa, 2167 ciclos**: unos 70 ciclos por coeficiente. No cabe en los 1600 ciclos de una muestra a 10 kHz, ni sin hacer nada más.
- **El búfer duplicado, 1936**: se ahorra la comprobación del índice en cada vuelta, a cambio de 62 bytes más de RAM. Sigue sin caber.
- **La versión simétrica, 1146**: 13 multiplicaciones en lugar de 31. Cabe, con unos 450 ciclos para el resto del firmware.

La primera versión simétrica que escribí recibía un escalón de 16384 y devolvía −9840. La suma de dos muestras, 16384 + 16384 = 32768, no cabe en un `int16_t` (el máximo es 32767) y da la vuelta a −32768. La conversión `(int16_t)` es lo que hace rápida esa línea (multiplica 16 × 16 bits en lugar de 32 × 16), y es segura solo porque las entradas que llegan del ADC no pasan de ±16384 en Q15: la **media escala** que fija el capítulo 16 para dejar margen. Un truco de rendimiento en coma fija es siempre un contrato sobre el rango de los datos; si alguien lo cambia sin saberlo, el filtro se rompe solo con señales grandes, como verás en la avería.

El capítulo 16 se ocupa del presupuesto entero: lo que cuestan la interrupción, la lectura del ADC y la escritura del PWM, y cuánto margen hay que dejar.

## En la mesa

Monta el ATmega328P a 16 MHz (un Uno o la placa del capítulo 10 de *Electrónica digital*) con este firmware: el Timer1 en CTC a 10 kHz (OCR1A = 1599), y en su interrupción se lee la conversión anterior, se arranca la siguiente, se filtra con `fir3_paso` y se escribe el resultado en el PWM del Timer2 (8 bits, 62,5 kHz, salida OC2A en PB3, el pin 11 del Uno). El capítulo 16 explica esta estructura a fondo; aquí basta con que funcione:

```avr
// adc: ADC0 = 2,5 V; ADC0 = 3 V @ 20 ms
#include "uart.h"
#include "fir.h"
#include <avr/interrupt.h>
#include <avr/sleep.h>

typedef struct {
    int16_t x[2 * FIR_N];
    uint8_t i;
} fir2_t;

static const uint8_t par_k[] = {1, 2, 3, 4, 6, 7, 8, 9, 11, 12, 13, 14};

static inline int16_t fir3_paso(fir2_t *f, int16_t x) {
    f->x[f->i] = x;
    f->x[f->i + FIR_N] = x;
    const int16_t *p = &f->x[f->i + FIR_N];
    int32_t acc = 1L << 14;
    acc += (int32_t)fir_h[15] * p[-15];
    for (uint8_t m = 0; m < sizeof par_k; m++) {
        uint8_t k = par_k[m];
        acc += (int32_t)fir_h[k] * (int16_t)(p[-k] + p[k - 30]);
    }
    f->i = (f->i == FIR_N - 1) ? 0 : f->i + 1;
    return saturar16(acc >> 15);
}

static fir2_t filtro;
static volatile uint16_t muestras, fin_max;
static volatile uint8_t ocr_20ms, ocr_40ms;

ISR(TIMER1_COMPA_vect) {                         // cada 100 µs
    int16_t x = (int16_t)(ADC - 512) << 5;       // la conversión anterior, en Q15 a media escala
    ADCSRA |= _BV(ADSC);                         // la siguiente
    int16_t y = fir3_paso(&filtro, x);
    int16_t pwm = (y >> 7) + 128;                // de Q15 a 0..255
    OCR2A = (uint8_t)(pwm < 0 ? 0 : (pwm > 255 ? 255 : pwm));
    muestras++;
    if (muestras == 199) ocr_20ms = OCR2A;
    if (muestras == 399) ocr_40ms = OCR2A;
    uint16_t t = TCNT1;                          // cuánto ha durado, en ciclos desde el disparo
    if (t > fin_max) fin_max = t;
}

int main(void) {
    uart_iniciar();
    DDRB |= _BV(PB3);                                 // OC2A
    TCCR2A = _BV(COM2A1) | _BV(WGM21) | _BV(WGM20);   // fast PWM de 8 bits, no inversor
    TCCR2B = _BV(CS20);                               // sin preescalador: 62,5 kHz
    ADMUX = _BV(REFS0);                               // AVCC, canal 0
    ADCSRA = _BV(ADEN) | _BV(ADSC) | _BV(ADPS2) | _BV(ADPS1);   // 250 kHz; la primera, ya
    while (ADCSRA & _BV(ADSC)) {}
    OCR1A = 1599;                                     // 16 MHz / 1600 = 10 kHz
    TCCR1B = _BV(WGM12) | _BV(CS10);                  // CTC, sin preescalador
    TIMSK1 = _BV(OCIE1A);
    sei();
    while (muestras < 400) {}
    cli();
    printf("%u muestras; OCR2A: %u y %u\n", muestras, ocr_20ms, ocr_40ms);  // => 400 muestras; OCR2A: 127 y 153
    printf("la interrupcion acaba, como tarde, en el ciclo %u de 1600\n", fin_max);  // => la interrupcion acaba, como tarde, en el ciclo 1255 de 1600
    sleep_mode();
}
```

Con 2,5 V en la entrada, el simulador lee 511 (escala con 1023, capítulo 16 de *Electrónica digital*) y la salida queda en 127, medio escalón por debajo de 128. Con 3 V, lee 613: x = 101·32 = 3232, y la salida, 3232/128 + 128 = 153. La interrupción termina, en el peor caso, en el ciclo 1255 de cada 1600 (TCNT1 cuenta desde el disparo, así que incluye la entrada en la interrupción; faltan los `pop` y el `reti` de la salida, unas decenas de ciclos): queda algo menos de un 20 % del procesador.

El montaje: la salida del generador, una senoide de 1 V de pico a pico con 2,5 V de *offset*, a PC0 (A0) a través de una resistencia de 1 kΩ (protege el pin si el *offset* se va de madre). La salida, PB3, por dos filtros RC en cascada de 3,3 kΩ y 4,7 nF, que dejan pasar la banda útil y atenúan la portadora de 62,5 kHz del PWM. Lo que llega al osciloscopio es la respuesta del FIR multiplicada por la del retenedor (el PWM se mantiene fijo 100 µs, el retenedor de orden cero del capítulo 12, que atenúa como sin(πf/fs)/(πf/fs)) y por la de los dos RC:

```python
def rc_doble(f, r=3.3e3, c=4.7e-9):
    """Dos RC en cascada (el segundo carga al primero): tensión de salida / tensión de entrada."""
    zc = 1 / (2j * math.pi * f * c)
    z_rama = r + zc                                  # el segundo RC visto desde el primer nodo
    z_par = zc * z_rama / (zc + z_rama)
    return z_par / (r + z_par) * zc / z_rama

def retenedor(f, fs=FS):
    x = math.pi * f / fs
    return math.sin(x) / x

h_q15 = [c / 32768 for c in q15]
def esperado_mv(f):
    return 1000 * abs(respuesta(h_q15, f)) * retenedor(f) * abs(rc_doble(f))

print([round(esperado_mv(f)) for f in (100, 500, 1000, 1500)])  # => [999, 977, 475, 8]
print(round(abs(rc_doble(62_500)), 4), round(abs(rc_doble(1000)), 3))  # => 0.0247 0.968
```

| Entrada (1 V pp) | Salida esperada (pp) | Qué se ve |
|---|---|---|
| 100 Hz | 1,00 V | la senoide entera, retrasada 1,5 ms más lo que añaden el RC y la conversión |
| 500 Hz | 0,98 V | casi entera |
| 1 kHz | 0,48 V | la mitad: fc está en el punto de −6 dB |
| 1,5 kHz | 8 mV | menos de un escalón del PWM (5 V/256 = 19,5 mV): la salida casi no se mueve |
| 9 kHz | 0,48 V a 1 kHz | ***aliasing***: 9 kHz se disfraza de 1 kHz (capítulo 12) y el filtro lo trata como tal |

Las tolerancias apenas mueven estos valores: el filtro digital no tiene ninguna, y los RC al 5 % cambian la columna de la salida en menos de un 1 % hasta 1 kHz. Lo que sí se verá es el escalonado de 19,5 mV del PWM de 8 bits y un rizado de la portadora de unos 150 mV de pico a pico en el peor caso (el ciclo de trabajo al 50 %); pon el osciloscopio en modo promedio (16 adquisiciones, disparando en el canal de la entrada) y ambos desaparecen de la pantalla, porque no están sincronizados con la señal. Para ver el retraso de fase lineal, pon a la vez un pulso de 200 Hz: sale con la misma forma, redondeada, y 1,5 ms más tarde, sin sobreoscilar más que lo que añaden los lóbulos del filtro.

La fila de 9 kHz es la lección del capítulo 12 en la mesa: sin un filtro analógico delante del ADC, el FIR no tiene forma de saber que esos 1000 Hz no existen.

## Avería

Un compañero ha cambiado una línea de la interrupción para «aprovechar todo el rango de 16 bits»: `int16_t x = (int16_t)(ADC - 512) << 6;`. Con la senoide de 1 V pico a pico todo sigue igual, pero al subir el generador a 4 V de pico a pico (con 2,5 V de *offset*) la salida de 100 Hz tiene, en cada cresta, un pico estrecho que salta al otro extremo, de 0 a 5 V y vuelta.

<details class="ej" markdown="1">
<summary>¿Qué ha pasado, y qué dos arreglos hay?</summary>

Con `<< 6`, el ADC da entradas Q15 de hasta ±32704, el rango entero. Las líneas de la versión simétrica suman dos muestras en un `int16_t` antes de multiplicar, `(int16_t)(p[-k] + p[k - 30])`, y eso solo cabe si cada muestra está por debajo de 16384 en valor absoluto. Con 1 V pico a pico, la entrada no pasa de ±102 códigos (±6528 en Q15 con el cambio), y las sumas caben. Con 4 V pico a pico, ±409 códigos dan ±26176: dos muestras cercanas a la cresta suman más de 32767, la suma da la vuelta a un número negativo enorme y la salida salta al otro extremo durante unas pocas muestras, mientras esas dos muestras estén dentro de la ventana. Con señales pequeñas no se nota nada, que es lo peor de estos fallos.

Arreglos: volver a `<< 5` (el contrato del capítulo 16: media escala, 6 dB de margen) o hacer la suma en 32 bits, `(int32_t)p[-k] + p[k - 30]`, que es correcto con cualquier entrada pero multiplica 32 × 16 bits y sube el filtro a unos 1400 ciclos (los comprobé al escribir la primera versión: 1433). La resolución no mejora nada con `<< 6`: el ADC sigue teniendo 10 bits, y el filtro en Q15 ya tiene muchos más de los que necesita.
</details>

## Resumen

- Un **FIR** calcula cada salida como una suma ponderada de las últimas N entradas. Su H(z) es un polinomio en z⁻¹, sin polos fuera del origen: **siempre es estable**.
- La **media móvil** tiene ceros exactos en f = k·fs/N y lóbulos de solo −13 dB entre ellos: mal paso bajo, pero ideal para el ruido blanco y para anular una frecuencia y sus armónicos (200 muestras a 10 kHz anulan 50, 100, 150 Hz…).
- Con coeficientes **simétricos**, el FIR tiene **fase lineal**: retrasa (N−1)/2 muestras todas las frecuencias y no deforma las formas de onda. El precio es ese retraso.
- El **método de la ventana**: sinc del paso bajo ideal, recortada y multiplicada por una ventana, normalizada a ganancia 1. Con 31 coeficientes, la rectangular rechaza 23 dB; Hamming, 51; Blackman, 76, con transiciones cada vez más anchas. Una transición de 100 Hz a 10 kHz pide unos **180 coeficientes** con Hamming.
- En **Q15**, los coeficientes se ajustan para que sumen exactamente 32768, el acumulador es de 32 bits (no desborda si Σ|h| < 2) y la salida se **satura**. Cada bit de los coeficientes da unos 6 dB de rechazo.
- El **búfer circular** evita mover las muestras; duplicarlo evita comprobar el índice en cada vuelta.
- En el ATmega, el FIR de 31 coeficientes cuesta **2167 ciclos** en la forma directa y **1146** aprovechando la simetría y los ceros: lo segundo cabe en los 1600 de una muestra a 10 kHz. Cada atajo en coma fija es un contrato sobre el rango de los datos.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un FIR de 5 coeficientes tiene h = [1, 2, 3, 2, 1]/9. ¿Cuánto retrasa la señal, cuál es su ganancia en continua y en fs/2, y por qué no hace falta calcular su fase para saber que no deforma un pulso?</summary>

Los coeficientes son simétricos alrededor del central (h[k] = h[4−k]), así que tiene fase lineal y retrasa (5 − 1)/2 = 2 muestras todas las frecuencias: un pulso sale con la forma suavizada por el módulo, pero sin dispersión, y por eso no hace falta mirar la fase. La ganancia en continua es la suma de los coeficientes, 9/9 = 1. En fs/2, z⁻¹ = e^{−jπ} = −1, así que H = (1 − 2 + 3 − 2 + 1)/9 = 1/9, unos −19 dB. Con `respuesta`:

```python
tri = [c / 9 for c in (1, 2, 3, 2, 1)]
print(round(abs(respuesta(tri, 0)), 6), round(abs(respuesta(tri, 5000)), 6), round(retardo_grupo(tri, 700), 6))  # => 1.0 0.111111 2.0
```

Es la media móvil de 3 aplicada dos veces (su respuesta al impulso es la convolución de [1, 1, 1] consigo misma, una triangular): su módulo es el de la media de 3 al cuadrado, con lóbulos más bajos, y sus ceros (en fs/3 = 3333 Hz) son dobles.
</details>

<details class="ej" markdown="1">
<summary>2. Diseña con `paso_bajo` un FIR de Hamming que deje pasar hasta 50 Hz y rechace al menos 40 dB a partir de 150 Hz, a 1 kHz de muestreo. ¿Cuántos coeficientes necesita? ¿Y si lo hicieras a 10 kHz?</summary>

Con fc a mitad de camino (100 Hz) y probando N impares hasta que el peor valor por encima de 150 Hz quede bajo −40 dB y la caída a 50 Hz sea pequeña:

```python
def peor_desde(h, f0, fs):
    return max(db(respuesta(h, f, fs)) for f in range(f0, fs // 2 + 1))

n = 3
while peor_desde(paso_bajo(n, 100, "hamming", 1000), 150, 1000) > -40:
    n += 2
h = paso_bajo(n, 100, "hamming", 1000)
print(n, round(db(respuesta(h, 50, 1000)), 2))  # => 31 -0.1
```

31 coeficientes a 1 kHz, que dejan 50 Hz casi intactos (−0,1 dB): el mismo filtro de antes con todas las frecuencias divididas por diez, porque lo que cuenta es f/fs. A 10 kHz, la misma transición de 50 Hz entre 100 y 150 Hz es diez veces más estrecha en proporción a fs, así que harían falta unas diez veces más coeficientes (del orden de 300) y diez veces más muestras por segundo: cien veces más trabajo. Por eso se **diezma**: se filtra primero con un FIR barato a 10 kHz (o una media móvil), se toma una de cada diez muestras y el filtro estrecho trabaja a 1 kHz.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te propone, para el FIR de 31 coeficientes del ATmega, «guardar los coeficientes en Q7 en un int8_t: la mitad de memoria y multiplicaciones de 8 bits, mucho más rápidas». ¿Qué le contestarías?</summary>

Que es más rápido pero estropea el filtro, y se puede medir antes de grabar nada. Con 8 bits de coeficientes, el peor lóbulo sube de −51 a −33 dB (`lobulo_maximo(cuantizar(h_ham, 8), 1000)`): 18 dB menos de rechazo, una interferencia que antes salía 360 veces más pequeña ahora sale 45 veces más pequeña. Además, en Q7 los coeficientes pequeños de los extremos (39, 91, 129… en Q15, 0,0012 a 0,004) se redondean a 0 o a 1/128, y la suma ya no es exactamente 1 sin otro ajuste. Si el rechazo de 33 dB basta para la aplicación, adelante; si no, el ahorro está en otro sitio: en la simetría y en los coeficientes nulos, que no cuestan nada de precisión y ya dejaron el filtro en 1146 ciclos. La memoria no es el problema: 31 coeficientes de 16 bits son 62 bytes de flash.
</details>
