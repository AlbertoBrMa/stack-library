# Muestreo y aliasing

Hasta aquí, las señales eran funciones del tiempo continuo: una tensión que existe en cada instante y que Fourier y Laplace tratan como un todo. Un microcontrolador no ve nada de eso. Ve números, uno cada cierto tiempo: lo que el ADC midió en el instante en que cerró su interruptor de muestreo. Entre muestra y muestra, la señal puede hacer lo que quiera, y el firmware no se entera.

La pregunta de este capítulo es cuándo esa lista de números basta para saber cómo era la señal y qué pasa cuando no basta. La respuesta tiene nombre, el **teorema de Nyquist-Shannon**, y una trampa con nombre propio, el ***aliasing***: una frecuencia que se disfraza de otra y que nada de lo que hagas después de muestrear puede quitar. Verás también los otros dos pasos del convertidor, **cuantificar** y **reconstruir**, el error que mete muestrear en un instante equivocado (el ***jitter***) y cómo se comporta como muestreador el ADC del ATmega328P, que ya conoces del capítulo 16 de *Electrónica digital*. Allí se presentó el aliasing en un párrafo y se dejó para este libro; el filtro antialias se dimensionó en el capítulo 24 de *Electrónica analógica*. Aquí se explica por qué funciona todo eso.

## Qué hace un muestreador

Muestrear es quedarse con los valores de una señal x(t) en instantes equiespaciados:

x[n] = x(n·Ts),  n = 0, 1, 2…

Ts es el **periodo de muestreo** y fs = 1/Ts la **frecuencia de muestreo**. Los corchetes marcan la diferencia: x(t) es una función de una variable real; x[n] es una lista indexada por un entero. En este libro, la frecuencia de muestreo de referencia en el ATmega es de 10 kHz: una muestra cada 100 µs, 1600 ciclos de reloj a 16 MHz (capítulo 16).

Una senoide de 1 kHz muestreada a 10 kHz da diez muestras por periodo:

```python
import math

fs = 10_000
x = [math.cos(2 * math.pi * 1000 * n / fs) for n in range(10)]
print([round(v, 3) for v in x])  # => [1.0, 0.809, 0.309, -0.309, -0.809, -1.0, -0.809, -0.309, 0.309, 0.809]
```

Fíjate en lo que aparece dentro del coseno: 2π·f·n/fs. La frecuencia f no aparece sola, sino dividida por fs. Para la lista de números, lo único que existe es el cociente f/fs, o su versión en radianes por muestra, la **frecuencia digital** Ω = 2π·f/fs. Una senoide de 1 kHz a 10 kHz y una de 100 Hz a 1 kHz dan exactamente las mismas muestras: las dos tienen Ω = 0,2π. Esta observación tan simple es el capítulo entero.

## Una frecuencia, muchos disfraces

Como n es entero, sumar 2π a Ω no cambia nada: cos(Ω·n + 2π·n) = cos(Ω·n). Y 2π en Ω es fs en hercios. Así que **f y f + fs dan las mismas muestras**, y f + 2fs, y f − fs… Además, el coseno es par: cos(−Ω·n) = cos(Ω·n), así que −f también, y con ella fs − f. Una senoide de 9 kHz muestreada a 10 kHz es indistinguible de una de 1 kHz:

```python
a = [math.cos(2 * math.pi * 9000 * n / fs) for n in range(50)]
b = [math.cos(2 * math.pi * 1000 * n / fs) for n in range(50)]
print(max(abs(p - q) for p, q in zip(a, b)) < 1e-9)  # => True
```

Con senos sale lo mismo cambiado de signo (el seno es impar): la frecuencia aparente es la misma y la fase, la opuesta.

```python
a = [math.sin(2 * math.pi * 9000 * n / fs) for n in range(50)]
b = [math.sin(2 * math.pi * 1000 * n / fs) for n in range(50)]
print(max(abs(p + q) for p, q in zip(a, b)) < 1e-9)  # => True
```

![Gráfica de 0 a 1 ms. Una senoide de 9 kHz, dibujada en gris fino, da nueve oscilaciones completas. Encima, once muestras tomadas a 10 kHz, una cada 100 µs, marcadas con puntos sobre líneas verticales. Las muestras caen sobre una senoide de 1 kHz, dibujada a trazos en azul, que hace una sola oscilación en el mismo milisegundo: las muestras no distinguen entre las dos.](figures/12-alias-samples.svg "Una senoide de 9 kHz muestreada a 10 kHz deja las mismas muestras que una de 1 kHz")

La frecuencia que «se ve» después de muestrear sale de restar a f el múltiplo de fs más cercano y quedarse con el valor absoluto. Siempre cae entre 0 y fs/2:

```python
def alias(f, fs):
    """Frecuencia aparente de una senoide de f hercios muestreada a fs: entre 0 y fs/2."""
    return abs(f - fs * round(f / fs))

print([alias(f, 10_000) for f in (1000, 4000, 6000, 9000, 9950, 10_000, 20_000, 21_300)])  # => [1000, 4000, 4000, 1000, 50, 0, 0, 1300]
```

Lee la lista despacio, porque cada caso es un fallo real:

- **6 kHz se ve como 4 kHz.** Todo lo que está entre fs/2 y fs se refleja como en un espejo colocado en fs/2. Por eso a fs/2 se le llama también **frecuencia de plegado**.
- **9950 Hz se ve como 50 Hz.** Un tono de casi 10 kHz, que nadie oiría, aparece en el firmware como un zumbido de red.
- **10 kHz y 20 kHz se ven como continua.** Una señal periódica muestreada exactamente a su frecuencia (o a un divisor de ella) da siempre la misma muestra: un nivel fijo que depende de la fase. Es la razón por la que en el capítulo 21 de *Electrónica de potencia* el ADC se disparaba sincronizado con el PWM a propósito: así el rizado de conmutación cae siempre en el mismo punto y desaparece de la medida. Lo que allí era un truco, con el motor y un ADC sin sincronizar es una medida de corriente que deriva sin motivo aparente.
- **21,3 kHz se ve como 1,3 kHz**, por encima de 2fs: el plegado se repite indefinidamente.

## El espectro de una señal muestreada

El capítulo 5 te enseñó a pensar en una señal como una suma de senoides, su espectro. ¿Qué le pasa al espectro al muestrear? Que cada componente de frecuencia f aparece también en todas las frecuencias k·fs ± f, porque las muestras no distinguen entre ellas. El espectro de la señal muestreada es el original **repetido** alrededor de cada múltiplo de fs, con una copia reflejada a cada lado. A esas copias se les llama **imágenes**.

Mientras la señal original solo tenga componentes por debajo de fs/2, las copias no se tocan: la banda de 0 a fs/2 contiene exactamente lo que había, y las imágenes están más arriba. Si hay algo por encima de fs/2, su imagen reflejada cae dentro de la banda, encima de la señal útil, y ya no hay forma de separarlas: un 1 kHz verdadero y el reflejo de un 9 kHz son el mismo número en la lista.

![Espectro de 0 a 25 kHz de una señal muestreada a 10 kHz. Una línea vertical a trazos marca fs/2, 5 kHz, y otras dos marcan fs y 2fs. La señal útil, de 3 kHz, sale en azul en 3 kHz y sus imágenes en 7, 13, 17 y 23 kHz. Una interferencia de 9 kHz, en amarillo, aparece en 9, 11 y 19 kHz y también en 1 kHz, dentro de la banda útil de 0 a 5 kHz, rotulada como su alias, donde ya no se distingue de una señal de verdad.](figures/12-spectrum-folding.svg "Al muestrear, el espectro se repite alrededor de cada múltiplo de fs; lo que había por encima de fs/2 cae dentro de la banda")

La forma rigurosa de decirlo: muestrear equivale a multiplicar x(t) por un tren de impulsos de periodo Ts, y el espectro de un tren de impulsos es otro tren de impulsos, separados fs. Multiplicar en el tiempo es convolucionar en frecuencia (capítulo 5), y convolucionar con un tren de impulsos es copiar el espectro en cada uno. El dibujo de arriba es esa convolución.

## El teorema de Nyquist-Shannon

Con eso, el teorema se lee solo:

> Si una señal no tiene componentes de frecuencia iguales o superiores a B, las muestras tomadas a fs > 2B la determinan por completo: se puede reconstruir exactamente a partir de ellas.

2B es la **tasa de Nyquist** de la señal, y fs/2 la **frecuencia de Nyquist** del muestreador. Tres matices que se suelen perder.

**El límite es estricto.** Con fs = 2f justas, una senoide da dos muestras por periodo, y su valor depende de la fase. En el peor caso caen en los pasos por cero y la senoide desaparece:

```python
for fase in (0, 30, 90):
    print(fase, [round(math.sin(2 * math.pi * 5000 * n / fs + math.radians(fase)), 3) for n in range(4)])
```

```text
0 [0.0, 0.0, -0.0, 0.0]
30 [0.5, -0.5, 0.5, -0.5]
90 [1.0, -1.0, 1.0, -1.0]
```

Tres senoides de 5 kHz con la misma amplitud y tres listas distintas, una de ellas de ceros. En fs/2 la amplitud y la fase se confunden.

**La reconstrucción del teorema es ideal.** El teorema no dice «une los puntos»: dice que la señal es la suma de una función sinc, sinc(u) = sin(πu)/(πu), centrada en cada muestra y escalada por ella:

x(t) = Σ x[n] · sinc(t·fs − n)

Cada sinc vale 1 en su muestra y 0 en todas las demás, así que la suma pasa por todas las muestras; entre ellas, rellena con la única curva que no tiene nada por encima de fs/2. Funciona, pero con **infinitas** muestras, pasadas y futuras:

```python
def sinc(u):
    return 1.0 if u == 0 else math.sin(math.pi * u) / (math.pi * u)

def reconstruir(muestras, n0, t, fs):
    """Valor en el instante t de la señal que pasa por las muestras (la primera es la n0)."""
    return sum(v * sinc(t * fs - (n0 + k)) for k, v in enumerate(muestras))

f, t = 1300, 0.00037                         # 1,3 kHz; un instante entre dos muestras
for mitad in (10, 100, 1000):
    muestras = [math.cos(2 * math.pi * f * n / fs) for n in range(-mitad, mitad + 1)]
    print(mitad, round(abs(reconstruir(muestras, -mitad, t, fs) - math.cos(2 * math.pi * f * t)), 5))
```

```text
10 0.00739
100 9e-05
1000 0.0
```

Con diez muestras a cada lado, el error en un punto intermedio es del 0,7 %; con cien, del 0,01 %. La sinc decae como 1/u, despacio, y por eso un reconstructor práctico nunca es el del teorema: es un filtro paso bajo analógico (o un filtro digital que interpola), y tiene que dejar un margen entre la banda útil y fs/2.

**«Sin componentes por encima de B» no existe en la naturaleza.** Ninguna señal real está estrictamente limitada en banda: el ruido térmico (capítulo 23 de *Electrónica analógica*) llega a frecuencias enormes, cualquier flanco tiene armónicos sin fin (capítulo 4) y la placa capta lo que le llega. La condición del teorema no se cumple sola: hay que **imponerla** con un filtro antes de muestrear.

## El filtro antialias

La hoja de datos del ATmega328P lo dice en el apartado de la circuitería de entrada analógica: no debe haber componentes por encima de la frecuencia de Nyquist, y recomienda quitarlas con un filtro paso bajo antes de la entrada (sección 24.6.1). El filtro tiene que estar **antes** del ADC, en analógico: después, el disfraz ya está puesto.

El capítulo 24 de *Electrónica analógica* dimensionó ese filtro con el criterio más exigente (una interferencia de toda la escala, atenuada a medio LSB) y llegó al orden 4 con la banda útil a 100 Hz y fs = 1 kHz. Aquí interesa la otra mitad del razonamiento: qué hay de verdad por encima de fs/2 y cuánto cuesta cada decibelio. Con fs = 10 kHz y el Sallen-Key de 1 kHz del capítulo 22 de ese libro (R1 = 7,5 kΩ, R2 = 15 kΩ, C1 = 22 nF, C2 = 10 nF), la función de transferencia de la sección de ganancia unidad sale del análisis nodal que se hizo allí:

H(s) = 1 / (1 + s·C2·(R1 + R2) + s²·R1·R2·C1·C2)

```python
R1, R2, C1, C2 = 7.5e3, 15e3, 22e-9, 10e-9

def sallen_key(f):
    s = 2j * math.pi * f
    return 1 / (1 + s * C2 * (R1 + R2) + s * s * R1 * R2 * C1 * C2)

def db(h):
    return 20 * math.log10(abs(h))

print([(f, round(db(sallen_key(f)), 1)) for f in (1000, 4000, 9000, 9950, 20_000)])  # => [(1000, -3.0), (4000, -23.9), (9000, -38.0), (9950, -39.7), (20000, -51.8)]
```

Lo que cae en la banda útil desde 9 kHz (que se pliega a 1 kHz) llega atenuado 38 dB, 80 veces; el 9950 Hz que se disfrazaba de 50 Hz, casi 40 dB. Una interferencia de 10 mV en esas frecuencias se queda en 0,1 mV, por debajo del escalón de 4,9 mV del ADC de 10 bits. Para el ruido de una fuente conmutada de 100 kHz, que se pliega a 0 Hz (100 kHz es múltiplo exacto de 10 kHz), la fórmula da 80 dB y el Sallen-Key real con el MCP6002, unos 63 dB (la simulación del capítulo 22 de *Analógica*): sobra igual.

Dos ideas que cambian el diseño:

- **El filtro se dimensiona con lo que hay, no con el peor caso imaginable.** Mide o estima qué entra por encima de fs/2 (el rizado de una fuente, el PWM de un motor, la red de 50 Hz y sus armónicos) y atenúalo por debajo de la cuantificación. A menudo un RC basta; el criterio de toda la escala del capítulo 24 de *Analógica* es el de un instrumento.
- **Sobremuestrear abarata el filtro.** Si muestreas diez veces más deprisa de lo necesario y filtras en digital (un FIR del capítulo 14 o un IIR del 15) antes de quedarte con una muestra de cada diez, la primera frecuencia que se pliega sobre la banda útil se aleja una década y el filtro analógico puede ser de orden más bajo. El filtrado digital hace el resto, y además gana resolución (capítulo 16 de *Electrónica digital*).

El filtro antialias también tiene precio dentro de la banda: a 1 kHz, el Sallen-Key ya quita 3 dB y retrasa la señal 90°. En un lazo de control (parte IV), ese retraso se suma al del muestreo y resta margen de fase: por eso los filtros antialias de los lazos se ponen bastante por encima del cruce, como el polo a 32 kHz del capítulo 21 de *Potencia*.

## Reconstruir: el retenedor de orden cero

El camino de vuelta, de números a tensión, tampoco es el del teorema. Un DAC, o el PWM filtrado del capítulo 17 de *Electrónica digital*, mantiene cada valor hasta que llega el siguiente: dibuja una escalera. Es el **retenedor de orden cero** (*zero-order hold*, ZOH).

![Gráfica de 0 a 1 ms de una senoide de 1 kHz, en gris, muestreada a 10 kHz. Cada muestra es un punto, y desde cada punto sale un escalón horizontal azul que dura 100 µs, hasta la muestra siguiente: una escalera que sigue a la senoide. Una senoide a trazos, retrasada 50 µs respecto a la original, pasa por el centro de los escalones: la escalera equivale a la señal retrasada medio periodo de muestreo.](figures/12-zoh-staircase.svg "El retenedor de orden cero dibuja una escalera que, de media, va medio periodo de muestreo por detrás")

La escalera tiene dos efectos que se calculan con su respuesta en frecuencia. Un escalón de duración Ts es la respuesta al impulso del ZOH, y su transformada de Fourier (capítulo 5) es una sinc:

|H_ZOH(f)| = |sin(π·f/fs) / (π·f/fs)|,  con un retraso de Ts/2

- **Cae dentro de la banda.** La escalera atenúa las frecuencias altas: a fs/2 pierde casi 4 dB.
- **Retrasa medio periodo de muestreo**, que es lo que se ve en la figura: la senoide a trazos que pasa por el centro de los escalones. En un lazo de control, Ts/2 de retraso son 360°·f·Ts/2 de fase perdida; es el término del ZOH que entraba en la ganancia de lazo del capítulo 21 de *Potencia*.

```python
def zoh(f, fs):
    u = math.pi * f / fs
    return math.sin(u) / u

print([round(db(zoh(f, fs)), 2) for f in (100, 1000, 2500, 5000)])  # => [-0.0, -0.14, -0.91, -3.92]
```

Y la escalera tiene escalones: sus esquinas son las imágenes de la sección anterior, que siguen ahí (atenuadas por la sinc, que tiene ceros en cada múltiplo de fs). Un tono de 1 kHz reconstruido a 10 kHz deja componentes en 9 y 11 kHz, en 19 y 21 kHz… Si van a un altavoz o a la entrada de otro circuito, hace falta un **filtro de reconstrucción**, otro paso bajo, que es el mismo problema que el antialias en sentido contrario. En el proyecto del capítulo 17, las dos mitades de un MCP6002 hacen los dos papeles con el mismo Sallen-Key.

## Cuantificar: el otro paso del ADC

Muestrear discretiza el tiempo; **cuantificar** discretiza el valor. El ADC de 10 bits del ATmega con referencia de 5 V solo puede dar 1024 códigos, separados por un escalón q = 5/1024 V = 4,88 mV. El error de redondear un valor al código más cercano está entre −q/2 y +q/2 y, si la señal se mueve lo bastante, se reparte por igual en ese intervalo. Un error así, uniforme, tiene un valor eficaz de q/√12 (capítulo 2: la media del cuadrado de una variable uniforme entre −q/2 y q/2 es q²/12).

Ahora compáralo con la mayor senoide que cabe en el ADC, de pico a pico 2^N·q, cuyo valor eficaz es 2^N·q/(2√2). La relación señal-ruido de cuantificación sale:

SNR = 20·log10( (2^N·q/(2√2)) / (q/√12) ) = 20·log10(2^N) + 20·log10(√1,5) = 6,02·N + 1,76 dB

Seis decibelios por bit: cada bit más divide el escalón por dos. Para comprobarlo, una senoide de casi toda la escala, cuantificada con N bits, y su error medido:

```python
def snr_cuantificacion(bits, muestras=20_000):
    q = 2 / 2**bits                              # escala de −1 a +1
    señal = error = 0.0
    for n in range(muestras):
        v = 0.999 * math.sin(2 * math.pi * 0.1234567 * n)    # frecuencia que no repite muestras
        vq = q * round(v / q)
        señal += v * v
        error += (v - vq) ** 2
    return 10 * math.log10(señal / error)

print(round(snr_cuantificacion(10), 1), round(6.02 * 10 + 1.76, 2), round(snr_cuantificacion(8), 1))  # => 61.8 61.96 50.1
```

61,8 dB medidos frente a 61,96 teóricos (la senoide es un 0,1 % menor que la escala); con 8 bits, 50,1 dB, doce menos. La fórmula supone dos cosas que conviene recordar: que la senoide ocupa toda la escala (cada 6 dB que le falten son un bit perdido) y que el error es «aleatorio» respecto a la señal. Una señal lenta o constante no cumple lo segundo: su error de cuantificación es fijo, no ruido. Es lo que obligaba a añadir ruido (*dithering*) para ganar resolución promediando, en el capítulo 16 de *Electrónica digital* y en el 24 de *Analógica*, donde también se vio el **número efectivo de bits** que deja el ruido analógico real.

## Jitter: muestrear en el instante equivocado

El teorema supone muestras exactamente equiespaciadas. Si la muestra n se toma en n·Ts + δn, con δn un pequeño error aleatorio, el valor leído es el de otro instante. Para una senoide A·sin(2π·f·t), el error es aproximadamente la pendiente por el retraso, 2π·f·A·cos(…)·δn, y su valor eficaz, con un *jitter* de σ segundos eficaces:

SNR_jitter = −20·log10(2π·f·σ)

No depende de la amplitud ni del número de bits: depende de lo **rápida** que sea la señal. Comprobado con un *jitter* gaussiano de 250 ns sobre una senoide de 1 kHz:

```python
import random

azar = random.Random(1)

def snr_jitter(f, sigma, fs=10_000, muestras=20_000):
    señal = error = 0.0
    for n in range(muestras):
        t = n / fs
        ideal = math.sin(2 * math.pi * f * t)
        real = math.sin(2 * math.pi * f * (t + azar.gauss(0, sigma)))
        señal += ideal * ideal
        error += (real - ideal) ** 2
    return 10 * math.log10(señal / error)

print(round(snr_jitter(1000, 250e-9), 1), round(-20 * math.log10(2 * math.pi * 1000 * 250e-9), 1))  # => 56.1 56.1
print(round(10 ** (-61.96 / 20) / (2 * math.pi * 1000) * 1e9))  # => 127
```

Con 250 ns de *jitter*, una senoide de 1 kHz no pasa de 56 dB: el *jitter* ya se come un bit del ADC de 10 bits. Para que no estropee los 62 dB de cuantificación a 1 kHz, el instante de muestreo tiene que ser estable a unos 127 ns: dos ciclos de un ATmega a 16 MHz. ¿De dónde sale el *jitter* en un microcontrolador?

- **La latencia de las interrupciones.** Si la muestra se dispara desde una interrupción del temporizador, la hoja de datos garantiza un mínimo de cuatro ciclos de respuesta, pero si la interrupción llega durante una instrucción de varios ciclos, esa instrucción termina antes (apartado «Interrupt Response Time»). Y si está atendiéndose otra interrupción, hay que esperar a que acabe: cientos de ciclos con una UART mal escrita. El capítulo 16 lo mide en el simulador.
- **El reloj del propio ADC.** La hoja de datos explica que el preescalador del ADC corre libre mientras ADEN está a 1, y que una conversión pedida con ADSC empieza en el siguiente flanco de subida del reloj del ADC (sección 24.4). Con el preescalador de 64, ese reloj tiene flancos cada 4 µs: si la interrupción del temporizador cae cada vez en una fase distinta de ese reloj, la muestra baila hasta 4 µs. El remedio es que el periodo de muestreo sea múltiplo de 64 ciclos (los 1600 ciclos de 10 kHz son 25 × 64), para que la fase se repita.
- **El disparo automático evita las dos cosas**: con *auto trigger*, el preescalador se pone a cero con el evento de disparo y la muestra se retiene dos ciclos de ADC después, con un retraso fijo (sección 24.4). Las fuentes de disparo incluyen las comparaciones del Timer0 y del Timer1 (tabla 24-6). El simulador de este libro no implementa esos disparos (solo el modo libre, *free running*), así que los ejemplos arrancan la conversión a mano en la interrupción; en una placa real, el disparo por temporizador es lo correcto.

```python
sigma = 4e-6 / math.sqrt(12)                     # fase del reloj del ADC al azar: uniforme en 4 µs
print(round(sigma * 1e9), round(-20 * math.log10(2 * math.pi * 1000 * sigma), 1), round(-20 * math.log10(2 * math.pi * 50 * sigma), 1))  # => 1155 42.8 68.8
```

Con la fase del reloj del ADC al azar, una senoide de 1 kHz no pasaría de 43 dB: siete bits. Una de 50 Hz, en cambio, se queda en 69 dB, mejor que la cuantificación. Para el NTC de un termostato, el *jitter* da igual; para audio, o para el lazo de corriente de un motor, es la diferencia entre medir y adivinar.

## El ADC del ATmega como muestreador

Con todo lo anterior, el ADC del ATmega328P se lee de otra forma. Según la hoja de datos (tabla 24-1), una conversión normal dura 13 ciclos del reloj del ADC y la tensión se retiene 1,5 ciclos después de empezar; la primera tras encender el ADC dura 25 y retiene a los 13,5; las disparadas automáticamente, 13,5 y 2. Con las decisiones de este libro (16 MHz y preescalador de 64, capítulo 16):

```python
F_CPU = 16e6
ciclo_adc = 64 / F_CPU
print(round(ciclo_adc * 1e6), round(1.5 * ciclo_adc * 1e6), round(13 * ciclo_adc * 1e6), round(1 / (13 * ciclo_adc)))  # => 4 6 52 19231
```

El reloj del ADC va a 250 kHz, algo por encima de los 200 kHz que pide la hoja para la resolución completa (sección 24.4): se gana velocidad a cambio de una exactitud que la hoja no especifica a esa frecuencia, como el divisor de 32 del capítulo 21 de *Potencia*. Cada conversión dura 52 µs y retiene la tensión a los 6 µs; encadenando conversiones, el máximo serían unas 19 000 muestras por segundo, y a 10 kHz sobra casi la mitad del periodo. Con el preescalador de 128, el único que respeta los 200 kHz, cada conversión dura 104 µs y 10 kHz ya no caben.

Lo que el ADC **no** tiene es un filtro antialias. El circuito de muestreo (el condensador de 14 pF tras 1 a 100 kΩ del capítulo 16 de *Electrónica digital*) es rapidísimo comparado con fs: deja pasar sin atenuar frecuencias de cientos de kilohercios, y todas se pliegan. El filtro es tuyo.

En el simulador, un ADC que muestrea a 1 kHz una onda cuadrada de 909 Hz (entre 1 V y 4 V, medio periodo de 0,55 ms) se puede ver en acción. La directiva `// adc:` fija la tensión del canal ADC0 en cada instante, y el programa guarda doce muestras disparadas por el Timer1 y las imprime como `#` (alta) o `.` (baja). El fichero común de la UART, el del capítulo 16 de *Electrónica digital*:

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

```avr
// adc: ADC0 = 1 V; ADC0 = 4 V @ 0,56 ms; ADC0 = 1 V @ 1,11 ms; ADC0 = 4 V @ 1,66 ms; ADC0 = 1 V @ 2,21 ms; ADC0 = 4 V @ 2,76 ms; ADC0 = 1 V @ 3,31 ms; ADC0 = 4 V @ 3,86 ms; ADC0 = 1 V @ 4,41 ms; ADC0 = 4 V @ 4,96 ms; ADC0 = 1 V @ 5,51 ms; ADC0 = 4 V @ 6,06 ms; ADC0 = 1 V @ 6,61 ms; ADC0 = 4 V @ 7,16 ms; ADC0 = 1 V @ 7,71 ms; ADC0 = 4 V @ 8,26 ms; ADC0 = 1 V @ 8,81 ms; ADC0 = 4 V @ 9,36 ms; ADC0 = 1 V @ 9,91 ms; ADC0 = 4 V @ 10,46 ms; ADC0 = 1 V @ 11,01 ms; ADC0 = 4 V @ 11,56 ms; ADC0 = 1 V @ 12,11 ms
#include "uart.h"
#include <avr/interrupt.h>

#define N 12
static volatile uint16_t muestras[N];
static volatile uint8_t n;

ISR(TIMER1_COMPA_vect) {
    if (n < N) {
        muestras[n++] = ADC;           // la conversión que arrancó la interrupción anterior
    }
    ADCSRA |= _BV(ADSC);               // y la siguiente
}

int main(void) {
    uart_iniciar();
    ADMUX = _BV(REFS0);                                  // referencia AVCC, canal 0
    ADCSRA = _BV(ADEN) | _BV(ADPS2) | _BV(ADPS1);        // 16 MHz/64 = 250 kHz
    ADCSRA |= _BV(ADSC);                                 // la primera conversión (25 ciclos), se tira
    while (ADCSRA & _BV(ADSC)) {}
    OCR1A = 15999;                                       // 16 000 ciclos: 1 ms, fs = 1 kHz
    TCCR1B = _BV(WGM12) | _BV(CS10);                     // CTC, sin preescalador
    TIMSK1 = _BV(OCIE1A);
    ADCSRA |= _BV(ADSC);                                 // la muestra 0
    sei();
    while (n < N) {}
    cli();
    for (uint8_t k = 0; k < N; k++) {
        putchar(muestras[k] > 512 ? '#' : '.');
    }
    printf("\n");  // => ..######....
    printf("bajo: %u, alto: %u\n", muestras[0], muestras[2]);  // => bajo: 204, alto: 818
}
```

La onda tiene 909 Hz, casi un periodo por muestra, y el ADC ve una cuadrada de unas 11 muestras de periodo: 90,9 Hz, que es `alias(1000 / 1.1, 1000)`. Cada muestra llega 1 ms después de la anterior, es decir, 0,1 ms antes en el ciclo de la onda (que dura 1,1 ms): la muestra recorre la onda hacia atrás, despacio, como las ruedas de los coches en una película. Con el instante de la primera muestra (en el simulador, a los 0,183 ms: lo que tardan la configuración y la primera conversión de 25 ciclos), el patrón se calcula:

```python
t0, medio = 0.183, 0.55                          # ms
patron = "".join("#" if t0 + k > 0.56 and (t0 + k - 0.56) % (2 * medio) < medio else "." for k in range(12))
print(patron, round(alias(1000 / 1.1, 1000), 1))  # => ..######.... 90.9
```

Los códigos, 204 y 818, son los de 1 V y 4 V con la escala de 1023 que usa simavr (capítulo 16 de *Electrónica digital*): 1·1023/5 = 204,6, truncado.

## En la mesa

Monta el ATmega (un Arduino Uno vale) con el generador de funciones en ADC0 (A0): una senoide de 1 V de pico a pico con 2,5 V de *offset*, comprobada antes con el osciloscopio para que no baje de 0 V ni pase de 5 V. Una resistencia de 1 kΩ en serie entre el generador y el pin protege la entrada si te equivocas con el *offset*. **Sin** filtro antialias: el objetivo es verlo plegarse.

El firmware muestrea a 1 kHz y copia cada muestra, reducida a 8 bits, en el PWM del Timer2 (62,5 kHz en OC2A, PB3, la patilla 11 del Uno). Del PWM sale una escalera cuyo valor medio sigue a las muestras; un filtro RC doble (1 kΩ y 100 nF, y después 10 kΩ y 10 nF, los dos con el corte en 1,6 kHz, como en el capítulo 17 de *Electrónica digital*) quita la portadora de 62,5 kHz y deja unos 5 mV de rizado:

```avr
// adc: ADC0 = 2,5 V
#include "uart.h"
#include <avr/interrupt.h>

static volatile uint8_t cuenta;

ISR(TIMER1_COMPA_vect) {
    OCR2A = ADC >> 2;                  // 10 bits → 8 bits: la escalera, en el PWM
    ADCSRA |= _BV(ADSC);               // la muestra siguiente
    cuenta++;
}

int main(void) {
    uart_iniciar();
    DDRB = _BV(PB3);                                     // OC2A
    TCCR2A = _BV(COM2A1) | _BV(WGM21) | _BV(WGM20);      // fast PWM de 8 bits, no invertido
    TCCR2B = _BV(CS20);                                  // sin preescalador: 62,5 kHz
    ADMUX = _BV(REFS0);
    ADCSRA = _BV(ADEN) | _BV(ADPS2) | _BV(ADPS1);        // 250 kHz
    ADCSRA |= _BV(ADSC);
    OCR1A = 15999;                                       // fs = 1 kHz
    TCCR1B = _BV(WGM12) | _BV(CS10);
    TIMSK1 = _BV(OCIE1A);
    sei();
    while (cuenta < 10) {}             // en la placa: for (;;) {} y nada más
    cli();
    printf("OCR2A = %u\n", OCR2A);  // => OCR2A = 127
}
```

En la placa, quita las tres últimas líneas y deja el bucle infinito vacío. Con el osciloscopio, un canal en el generador y otro a la salida del filtro, barre la frecuencia y anota la que ves a la salida:

| Generador | Salida esperada | Por qué |
|---|---|---|
| 100 Hz | 100 Hz, escalera de 10 escalones por periodo, casi 1 V pp | dentro de la banda |
| 400 Hz | 400 Hz, solo 2,5 muestras por periodo: una onda irregular que «late» | cerca de fs/2 |
| 900 Hz | 100 Hz | 1000 − 900 |
| 1000 Hz | un nivel casi fijo que deriva despacio | múltiplo de fs |
| 1100 Hz | 100 Hz | 1100 − 1000 |
| 1900 Hz | 100 Hz | 2000 − 1900 |

A 1000 Hz, el generador nunca está exactamente a 1000,000 Hz ni el cristal del Uno a 16,000000 MHz: si el generador va a 1000,3 Hz, la salida es una senoide de 0,3 Hz, un periodo cada tres segundos. Mueve el ajuste fino del generador alrededor de 1 kHz y verás esa senoide lenta acelerar y frenar: tienes un medidor de la diferencia entre dos relojes. La amplitud de los 100 Hz de salida es casi la de la entrada: la escalera de 10 muestras por periodo pierde un 1,6 % (`zoh(100, 1000)` da 0,984) y el RC doble apenas toca 100 Hz.

Después, pon el Sallen-Key de 1 kHz del capítulo 22 de *Electrónica analógica* entre el generador y el pin y repite el barrido. Con fs = 1 kHz, ese filtro está mal colocado (su corte está en fs, no por debajo de fs/2) y sigue dejando pasar el alias de 900 Hz con solo 2,2 dB de atenuación; el de 1900 Hz, 11 dB. Es la lección práctica: **el corte del antialias se elige con fs/2**, y para muestrear a 1 kHz hace falta un filtro de unos 100–200 Hz, o muestrear mucho más deprisa.

```python
print(round(db(sallen_key(900)), 1), round(db(sallen_key(1900)), 1))  # => -2.2 -11.3
```

## Avería

El termostato del capítulo 18 de *Electrónica digital* lee el NTC cada 20 ms, en una interrupción del temporizador, y muestra la temperatura con una décima. Funciona, pero la lectura oscila ±0,2 °C despacio, con un periodo de casi un minuto, y la amplitud cambia según la mesa donde esté la placa: en la del soldador, más. Con el osciloscopio en el pin del ADC ves 20 mV de pico a pico de 50 Hz encima de la tensión del NTC, captados por el cable largo del sensor. Si el periodo de muestreo es exacto, ¿por qué la oscilación es tan lenta y no de 50 Hz?

<details class="ej" markdown="1">
<summary>¿Qué está pasando y cómo lo arreglas?</summary>

Muestrear cada 20 ms es muestrear a 50 Hz, justo la frecuencia de la red: el zumbido se pliega a 0 Hz. Pero la red no va exactamente a 50 Hz: su frecuencia varía unas centésimas de hercio alrededor del valor nominal a lo largo del día. Con la red a 49,98 Hz, el alias está en 0,02 Hz, una oscilación de 50 s de periodo. Su amplitud es la del zumbido, 10 mV de pico, unos dos códigos del ADC, que en la zona de trabajo del NTC son un par de décimas de grado:

```python
print(round(alias(49.98, 50), 4), round(1 / alias(49.98, 50)), round(0.010 / (5 / 1024), 2))  # => 0.02 50 2.05
```

Muestrear más deprisa no lo arregla solo: a 1 kHz, el zumbido de 50 Hz quedaría dentro de la banda, como 50 Hz. Lo que lo arregla es **filtrar antes de quedarse con una muestra**. Un condensador de 100 nF en el pin (con los 5 kΩ de Thévenin del divisor, polo a 318 Hz) no basta para 50 Hz; con 10 µF, el polo baja a 3,2 Hz, de sobra para una temperatura que cambia en minutos. O en digital: muestrear a 1 kHz y promediar exactamente 20 muestras, 20 ms, un número entero de periodos de red. La media móvil de 20 muestras tiene un cero en 50 Hz y en todos sus armónicos (capítulo 14), y a 49,98 Hz todavía atenúa 68 dB:

```python
def media_movil(f, n, fs):
    u = math.pi * f / fs
    return math.sin(n * u) / (n * math.sin(u))

print(round(db(media_movil(49.98, 20, 1000)), 1), round(db(media_movil(49.5, 20, 1000)), 1))  # => -67.9 -39.9
```

El valor medio no se pierde, y la lectura sale cada 20 ms como antes. La regla general: un periodo de muestreo múltiplo del periodo de una interferencia no la elimina, la convierte en continua (o en una deriva lenta); integrar durante un número entero de periodos, sí.
</details>

## Resumen

- Muestrear es quedarse con x[n] = x(n·Ts). Para las muestras solo existe la frecuencia relativa **f/fs**: f, f + k·fs y k·fs − f dan las mismas muestras.
- La frecuencia aparente es |f − fs·round(f/fs)|, entre 0 y **fs/2**, la frecuencia de plegado. Una señal muestreada a su propia frecuencia, o a un divisor, se convierte en continua.
- El espectro de una señal muestreada es el original **repetido** alrededor de cada múltiplo de fs. Lo que hubiera por encima de fs/2 cae dentro de la banda y ya no se puede separar.
- **Nyquist-Shannon**: con fs > 2B, las muestras de una señal limitada a B la determinan por completo. El límite es estricto, la reconstrucción ideal (con sincs) necesita infinitas muestras y ninguna señal real está limitada en banda: el **filtro antialias**, analógico y antes del ADC, impone la condición.
- El antialias se dimensiona con lo que hay por encima de fs/2; **sobremuestrear** y filtrar en digital lo abarata. Su retraso de fase cuenta en los lazos de control.
- El **retenedor de orden cero** atenúa como una sinc (−3,9 dB en fs/2), retrasa **Ts/2** y deja imágenes que quita un filtro de reconstrucción.
- La cuantificación de N bits da una SNR de **6,02·N + 1,76 dB** con una senoide de toda la escala.
- El *jitter* limita la SNR a **−20·log10(2π·f·σ)**: 250 ns bastan para perder un bit a 1 kHz. En el ATmega viene de la latencia de las interrupciones y del reloj del ADC; el disparo automático por temporizador da un retraso fijo.
- El ADC del ATmega retiene la tensión 1,5 ciclos de ADC después de empezar y convierte en 13: con el preescalador de 64, a los 6 µs y en 52 µs. No trae filtro antialias.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un ADC muestrea a 48 kHz. ¿A qué frecuencia aparecen tonos de 30 kHz, 47 kHz, 96 kHz y 100 kHz? ¿Cuáles serían audibles?</summary>

Con la regla de restar el múltiplo de fs más cercano:

```python
print([alias(f, 48_000) for f in (30_000, 47_000, 96_000, 100_000)])  # => [18000, 1000, 0, 4000]
```

30 kHz, inaudible, se pliega a 18 kHz (el espejo en 24 kHz: 48 − 30). 47 kHz aparece como un tono de 1 kHz, en plena banda de la voz. 96 kHz, que es 2·fs, se convierte en continua: no se oye, pero desplaza la señal. Y 100 kHz, por encima de 2fs, sigue plegándose: 100 − 96 = 4 kHz. Por eso los convertidores de audio llevan un filtro antialias muy abrupto o, más a menudo, sobremuestrean a varios megahercios con un modulador sigma-delta y filtran en digital: el filtro analógico solo tiene que quitar lo que esté por encima de esos megahercios.
</details>

<details class="ej" markdown="1">
<summary>2. Quieres medir la corriente de un motor, con información útil hasta 200 Hz, y en la señal hay rizado del PWM a 20 kHz de 50 mV de pico. El ADC es el del ATmega (10 bits, 5 V). Propón fs y un filtro RC de primer orden que deje el rizado por debajo de medio LSB. ¿Qué cambia si muestreas sincronizado con el PWM?</summary>

Medio LSB son 2,44 mV, así que el rizado hay que atenuarlo 50/2,44 = 20,5 veces, 26 dB, **a 20 kHz** (sea cual sea fs, lo que hay a 20 kHz es lo que se pliega). Un RC de primer orden atenúa 20 dB por década a partir de su corte:

```python
lsb = 5 / 1024
veces = 0.050 / (lsb / 2)
fc_max = 20_000 / math.sqrt(veces**2 - 1)        # |H| = 1/√(1 + (f/fc)²)
print(round(veces, 1), round(fc_max), round(db(1 / complex(1, 200 / 900)), 2))  # => 20.5 978 -0.21
```

Con el corte en unos 900 Hz (por ejemplo, 1,8 kΩ y 100 nF, 884 Hz), el rizado queda bajo medio LSB y la señal útil a 200 Hz pierde 0,2 dB. fs: con la banda útil hasta 200 Hz y el filtro empezando a caer en 900 Hz, 5 kHz es una elección holgada (fs/2 = 2,5 kHz, donde el RC ya atenúa 9 dB, y lo que hay entre 900 Hz y 2,5 kHz es poco). Si muestreas sincronizado con el PWM (una muestra por periodo, o cada N periodos), los 20 kHz se pliegan exactamente a 0 Hz y el rizado se convierte en un error constante que depende de dónde caiga la muestra dentro del periodo; eligiendo ese instante en el centro del tiempo de encendido, la muestra coincide con la corriente media (como en el ejercicio 2 del capítulo 21 de *Potencia*) y el filtro puede ser mucho más suave. Es lo que hacen los controladores de motores: muestreo sincronizado y un RC pequeño.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te propone este código para leer un sensor de vibración «a 2 kHz»: en el bucle principal, `adc_leer(0)`, guardar el valor, `_delay_us(500)` y repetir. ¿Qué le pasa a la frecuencia de muestreo y qué problemas ves?</summary>

La frecuencia no es 2 kHz: el periodo es 500 µs **más** lo que tarde todo lo demás. Con el preescalador de 128, `adc_leer` dura 104 µs más unos ciclos de llamada, así que el periodo real ronda los 605 µs, 1,65 kHz; y si el bucle hace algo más (enviar por la UART, atender interrupciones), el periodo cambia de una vuelta a otra. Eso es *jitter* de decenas o cientos de microsegundos, que según la fórmula de este capítulo limita la SNR a valores ridículos para una vibración de cientos de hercios:

```python
print(round(-20 * math.log10(2 * math.pi * 500 * 50e-6), 1))  # => 16.1
```

Con 50 µs de *jitter* y una vibración de 500 Hz, 16 dB: menos de tres bits. Además, si el análisis posterior (una FFT del capítulo 6) supone 2 kHz, todas las frecuencias saldrán escaladas un 20 % mal. Y no hay antialias: con un acelerómetro que responde hasta varios kilohercios, todo lo que pase de fs/2 se pliega. Lo correcto es muestrear desde la interrupción de un temporizador en CTC (o mejor, con el disparo automático del ADC por el Timer1, que da un retraso fijo), con un filtro antialias por debajo de 1 kHz, y procesar las muestras fuera de la interrupción.
</details>
