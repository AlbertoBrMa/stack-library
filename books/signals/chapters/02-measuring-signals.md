# Medir una señal

Antes de transformar una señal hay que saber describirla con unos pocos números. ¿Cuánto vale «de media» la tensión de un PWM? ¿Cuánto calienta? ¿Cuánto ruido lleva una lectura del ADC y cuánto se quita promediando? ¿Qué significa que un espectro marque −40 dBFS o que una tarjeta de sonido tenga 96 dB de relación señal-ruido? Son preguntas de todos los días, y cada una tiene una respuesta precisa con una definición detrás.

El capítulo 19 de *Circuitos* definió la media, el valor de pico a pico, el valor eficaz y el factor de cresta de una senoide, y el 23 introdujo los decibelios para la ganancia de un filtro. Aquí se calculan **a partir de muestras**, que es como los calcula un osciloscopio digital, un multímetro *true RMS* o el firmware, y se va más allá: por qué el valor eficaz de una suma de senoides de frecuencias distintas es la raíz de la suma de cuadrados (la primera aparición de la idea que sostiene a Fourier), qué son la **energía** y la **potencia** de una señal, las referencias de los decibelios (dBV, dBu, dBm, dBFS), la **relación señal-ruido** y de dónde salen los famosos 6,02 dB por bit de un ADC. Al final medirás la media y el valor eficaz con el ATmega y diagnosticarás un promedio que no quita el ruido.

## La media: el nivel de continua

La **media** de una señal en un intervalo es el valor constante que tendría la misma área. Con muestras tomadas a intervalos iguales, es la media aritmética de toda la vida:

x̄ = (x[0] + x[1] + … + x[N − 1]) / N

En una señal periódica, la media en un número entero de periodos es su **componente de continua** (DC): lo que marca un voltímetro en continua, lo que deja pasar un paso bajo muy lento y lo que ve un motor o un horno, que por su inercia promedian. Lo que queda al restarla es la **componente alterna** (AC), de media cero.

```python
import math

def media(x):
    return sum(x) / len(x)

def eficaz(x):
    return math.sqrt(sum(v * v for v in x) / len(x))

N = 1000                                          # 5 periodos, 200 muestras por periodo
x = [2.5 + math.sin(2 * math.pi * 5 * k / N) for k in range(N)]
alterna = [v - media(x) for v in x]
print(round(media(x), 4), round(media(alterna), 12) == 0)  # => 2.5 True
```

La condición del número entero de periodos no es un detalle. Si la ventana corta una senoide a medias, la media incluye un trozo de ciclo sin su pareja y sale desplazada. Un osciloscopio que calcula la media «de la pantalla» tiene ese problema si no se le pide la media «por ciclo»; el firmware que promedia lecturas, también (lo verás en la avería).

```python
x55 = [2.5 + math.sin(2 * math.pi * 5.5 * k / 1100) for k in range(1100)]
print(round(media(x55) - 2.5, 4), round(1 / (5.5 * math.pi), 4))  # => 0.0579 0.0579
```

0,058 V de error, que es exactamente 1/(5,5·π): el área de medio ciclo de senoide sin compensar, repartida entre 5,5 ciclos.

## El valor eficaz desde las muestras

El **valor eficaz** (RMS, *root mean square*) es la raíz de la media de los cuadrados: la función `eficaz` de arriba. Su sentido físico, como viste en el capítulo 19 de *Circuitos*, es el calor: una tensión de valor eficaz V calienta una resistencia lo mismo que una continua de V voltios. Un multímetro *true RMS* hace exactamente esa cuenta, con un circuito o con un ADC y un procesador.

Hay una relación entre los tres números que se usa constantemente. Si se separa la señal en su media x̄ y su parte alterna a[n] = x[n] − x̄, la media del cuadrado es:

media(x²) = media((x̄ + a)²) = x̄² + 2·x̄·media(a) + media(a²) = x̄² + media(a²)

porque la media de a es cero. Es decir:

**Vef² = Vdc² + Vac,ef²**

El cuadrado del valor eficaz total es la suma del cuadrado de la continua y del cuadrado del eficaz de la alterna. Es lo que mide un multímetro *true RMS* en el modo «AC+DC» frente al modo «AC», que quita la continua con un condensador:

```python
print(round(eficaz(x), 4), round(eficaz(alterna), 4))  # => 2.5981 0.7071
print(round(math.sqrt(2.5 ** 2 + eficaz(alterna) ** 2), 4))  # => 2.5981
```

La senoide de 1 V de pico sobre 2,5 V tiene 0,707 V eficaces de alterna (1/√2, la de siempre) y 2,598 V eficaces en total; la suma en cuadratura cuadra.

## El PWM: media, eficaz y lo que calienta

El caso más útil de todo el libro es el PWM de amplitud A y ciclo de trabajo D: vale A durante una fracción D del periodo y 0 el resto.

![Gráfica de tres periodos de un PWM de 1 kHz entre 0 y 5 V con ciclo de trabajo 0,25: pulsos de 5 V que duran D·T, un cuarto de cada milisegundo. Dos líneas horizontales discontinuas: la media, a 5·D = 1,25 V, y el valor eficaz, más arriba, a 5·√D = 2,5 V.](figures/02-pwm-levels.svg "Un PWM de 5 V al 25 %: la media es D veces la amplitud; el valor eficaz, √D veces")

- La media es A·D: el área de un pulso, A·D·T, dividida entre T.
- La media del cuadrado es A²·D, así que el valor eficaz es **A·√D**.
- El eficaz de la alterna, por la relación de arriba, es √(A²·D − A²·D²) = **A·√(D·(1 − D))**, que es máximo con D = 0,5.

```python
def pwm_muestras(d, amplitud=5.0, periodos=10, por_periodo=100):
    return [amplitud if (k % por_periodo) < d * por_periodo else 0.0
            for k in range(periodos * por_periodo)]

p = pwm_muestras(0.25)
ac = [v - media(p) for v in p]
print(media(p), eficaz(p), round(eficaz(ac), 4))  # => 1.25 2.5 2.1651
print(round(5 * math.sqrt(0.25 * 0.75), 4))  # => 2.1651
```

Con D = 0,25, la media es 1,25 V y el valor eficaz, el doble: 2,5 V. Las dos cifras responden a preguntas distintas, y confundirlas es un error clásico:

- **La media manda cuando la carga promedia linealmente**: un motor (su velocidad sigue a la tensión media, porque su inductancia y su inercia filtran; capítulo 9 de *Electrónica de potencia*) o un RC usado como DAC (capítulo 14 de *Electrónica digital*).
- **El valor eficaz manda cuando la carga convierte en calor**: una resistencia calefactora, como la del horno de juguete. La potencia media en una resistencia R es Vef²/R = A²·D/R: **proporcional a D, no a D²**.

Ese último detalle es el que hace cómodo el horno: a 12 V sobre 10 Ω, el ciclo de trabajo es directamente una fracción de la potencia máxima de 14,4 W. El firmware la limita al 70 %:

```python
V, R = 12.0, 10.0
print(round(V ** 2 / R, 2), round(V ** 2 * 0.7 / R, 2))  # => 14.4 10.08
print(round((V * 0.7) ** 2 / R, 2))  # => 7.06
```

10,08 W con D = 0,7. Si alguien calcula la potencia con la tensión media (12·0,7 = 8,4 V), obtiene 7,06 W: un 30 % de menos. Con una conmutación más rápida que la constante de tiempo térmica, el horno ve la potencia media, que es lineal en D; esa es la razón de que el control del horno (partes IV y V) pueda tratar D como la entrada de un sistema lineal, con la potencia en vatios como unidad.

## Sumar señales: cuándo se suman los cuadrados

Si dos señales se suman, ¿cuánto vale el eficaz de la suma? Depende de cómo sean entre sí, y la respuesta es la primera semilla de la idea de Fourier.

La media del cuadrado de una suma es media((x + y)²) = media(x²) + media(y²) + 2·media(x·y). El último término, la media del producto, se llama **correlación** de las dos señales (sin restar medias ni normalizar, que es la forma más simple). Si vale cero, los cuadrados se suman: **Vef² = Vx,ef² + Vy,ef²**. Y vale cero en dos casos que aparecen continuamente:

- **Senoides de frecuencias distintas**, promediadas en un intervalo que contenga un número entero de periodos de las dos. El producto de dos senoides de frecuencias f₁ y f₂ es la suma de dos senoides de f₁ − f₂ y f₁ + f₂ (la identidad del producto de cosenos), y cada una tiene media cero en ese intervalo.
- **Ruidos independientes**: dos fuentes que no tienen nada que ver entre sí, como el ruido térmico de dos resistencias. Su producto es tan pronto positivo como negativo, y su media tiende a cero con muchas muestras. Es la suma en cuadratura de ruidos del capítulo 23 de *Electrónica analógica*.

Si las senoides tienen **la misma frecuencia**, en cambio, lo que se suma depende de la fase: en fase, se suman las amplitudes, como fasores (capítulo 21 de *Circuitos*).

```python
fs = 48000
def tono(f, amplitud, fase=0.0, n=48):
    return [amplitud * math.sin(2 * math.pi * f * k / fs + fase) for k in range(n)]

def suma(a, b):
    return [p + q for p, q in zip(a, b)]

distintas = suma(tono(1000, 1.0), tono(3000, 0.5, fase=1.0))      # 1 ms: 1 y 3 periodos
iguales = suma(tono(1000, 1.0), tono(1000, 0.5))                   # misma frecuencia, en fase
print(round(eficaz(distintas), 4), round(math.sqrt(0.5 + 0.125), 4))  # => 0.7906 0.7906
print(round(eficaz(iguales), 4), round(1.5 / math.sqrt(2), 4))  # => 1.0607 1.0607
```

Con 1 kHz y 3 kHz, el eficaz es √(0,707² + 0,354²) = 0,791 V, sea cual sea la fase entre las dos. Con las dos a 1 kHz y en fase, 1,061 V: se han sumado las amplitudes. Y el número entero de periodos vuelve a importar: con 1 kHz y 1,1 kHz en una ventana de 1 ms, la segunda no cierra su ciclo y el resultado sale mal; con 10 ms, cierran las dos (10 y 11 periodos) y vuelve a salir bien:

```python
corta = suma(tono(1000, 1.0), tono(1100, 0.5))
larga = suma(tono(1000, 1.0, n=480), tono(1100, 0.5, n=480))
print(round(eficaz(corta), 4), round(eficaz(larga), 4))  # => 1.0301 0.7906
```

Esta propiedad tiene nombre: las senoides de frecuencias distintas son **ortogonales**. El capítulo 4 la usa para separar una señal periódica en sus armónicos, cada uno con su potencia, y el teorema de Parseval dirá que la potencia total es la suma de la de cada armónico. El problema de la ventana que no cierra los ciclos reaparecerá en el capítulo 5 con nombre propio: las **fugas** del espectro.

## Energía y potencia de una señal

En física, la energía y la potencia dependen de la carga. Para comparar señales sin hablar de resistencias, el análisis de señales usa una convención: la potencia **normalizada**, como si la señal fuera una tensión aplicada a 1 Ω.

- La **potencia instantánea** es x(t)².
- La **energía** es el área de x², E = ∫ x(t)² dt, en todo el tiempo; en muestras, E = T·Σ x[n]².
- La **potencia media** es la energía por unidad de tiempo: la media de x², es decir, el valor eficaz al cuadrado.

Para pasar a vatios reales se divide por la resistencia de verdad: P = media(x²)/R si x es una tensión, o se multiplica por R si es una corriente.

Con esas definiciones, las señales se dividen en dos grupos:

- **Señales de energía**: tienen energía finita y, por tanto, potencia media cero si se promedia en un tiempo infinito. Son los transitorios que empiezan y se acaban: un pulso, la descarga de un condensador, la respuesta al impulso de un sistema estable.
- **Señales de potencia**: duran indefinidamente y tienen energía infinita, pero potencia media finita: la senoide, el PWM, el ruido de fondo, una continua.

La exponencial de amplitud A y constante τ, A·e^(−t/τ) desde t = 0, es la señal de energía típica. Su energía es ∫ A²·e^(−2t/τ) dt = A²·τ/2:

```python
def energia(x, dt):
    return dt * sum(v * v for v in x)

A, tau, dt = 2.0, 1e-3, 1e-7
descarga = [A * math.exp(-(k + 0.5) * dt / tau) for k in range(int(20 * tau / dt))]
print(round(energia(descarga, dt) * 1000, 6), A ** 2 * tau / 2 * 1000)  # => 2.0 2.0
```

2 mJ normalizados (julios por ohmio, si x es una tensión). Si fuera la descarga de un condensador de 1 µF desde 2 V a través de 1 kΩ (τ = 1 ms), la energía disipada en la resistencia sería esa cifra dividida entre 1000 Ω: 2 µJ, que es justo ½·C·V², la energía que guardaba el condensador (capítulo 13 de *Circuitos*). Las cuentas cuadran por dos caminos.

La distinción no es académica: el capítulo 5 verá que la transformada de Fourier de una señal de energía es una curva continua (su densidad de energía por hercio) y que la de una señal de potencia periódica son rayas.

## Decibelios con referencia

El capítulo 23 de *Circuitos* introdujo el decibelio como cociente entre dos señales: 10·log₁₀ de un cociente de potencias, o 20·log₁₀ de un cociente de amplitudes (porque la potencia va con el cuadrado). Así se expresa una **ganancia** o una **atenuación**, sin unidades: un filtro que deja pasar la décima parte de la tensión atenúa 20 dB.

Para expresar un **nivel absoluto** en decibelios hace falta fijar el denominador, y cada campo eligió el suyo. La letra que sigue a «dB» dice cuál:

| Unidad | Referencia (0 dB) | Dónde se usa |
|---|---|---|
| dBV | 1 V eficaz | instrumentación, FFT de osciloscopios, audio de consumo |
| dBu | 0,7746 V eficaces | audio profesional |
| dBm | 1 mW (en la impedancia del sistema, casi siempre 50 Ω) | radiofrecuencia, analizadores de espectro |
| dBFS | el fondo de escala de un convertidor | ADC, DAC, tarjetas de sonido |
| dBµV | 1 µV eficaz | compatibilidad electromagnética (capítulo 26 de *Electrónica de potencia*) |

El dBu tiene un número raro por motivos históricos: 0,7746 V eficaces es la tensión que disipa 1 mW sobre 600 Ω, la impedancia de las antiguas líneas telefónicas. Hoy se usa como referencia de tensión, sin importar la impedancia. El dBm sí es una potencia, y para pasarlo a voltios hay que saber sobre qué resistencia: 0 dBm sobre 50 Ω son 0,224 V eficaces.

```python
def db_potencia(p, ref):
    return 10 * math.log10(p / ref)

def db_amplitud(v, ref):
    return 20 * math.log10(v / ref)

print(round(math.sqrt(1e-3 * 600), 4), round(math.sqrt(1e-3 * 50), 4))  # => 0.7746 0.2236
print(round(db_amplitud(1.0, 0.7746), 2), round(db_amplitud(0.7746, 1.0), 2))  # => 2.22 -2.22
v = 1.0                                           # 1 V eficaz sobre 50 Ω
print(round(db_potencia(v ** 2 / 50, 1e-3), 2))  # => 13.01
```

1 V eficaz son 0 dBV, +2,22 dBu y, si está aplicado a 50 Ω, +13 dBm. Una misma tensión, tres números distintos según la referencia: por eso un nivel en dB sin la letra no dice nada.

El **dBFS** necesita un cuidado especial, porque su referencia, el «fondo de escala», se puede interpretar de dos maneras. La norma de medida de audio digital AES17 la fija así: 0 dBFS es el nivel de una **senoide cuyos picos llegan al código máximo** del convertidor. Con esa definición, una senoide a fondo de escala está a 0 dBFS, y una onda cuadrada a fondo de escala, cuyo valor eficaz es √2 veces mayor, puede marcar hasta +3,01 dBFS. Algunos programas calculan el valor eficaz y lo comparan con el pico, y muestran esa misma senoide a −3,01 dBFS. La AES revisó la norma en 2020 precisamente para aclarar esa confusión. En la práctica: antes de comparar dos cifras en dBFS, mira cómo las calcula cada herramienta, y prueba con una senoide de amplitud conocida.

El fondo de escala del ADC del ATmega con referencia AVCC es la tensión de alimentación, 5 V, y la entrada solo admite de 0 a 5 V. Una senoide que lo llena tiene 2,5 V de amplitud alrededor de 2,5 V, 1,768 V eficaces, y es la que está a 0 dBFS. Una señal de 0,1 V de amplitud sobre el mismo punto medio está a:

```python
print(round(db_amplitud(0.1, 2.5), 2))  # => -27.96
```

−28 dBFS. Lo verás enseguida: cada decibelio por debajo del fondo de escala es un decibelio menos de relación señal-ruido.

## Ruido y relación señal-ruido

Toda medida real lleva **ruido**: una parte aleatoria que se suma a la señal. Sus fuentes físicas (el ruido térmico de las resistencias, el de disparo de las uniones, el 1/f de los transistores) están en el capítulo 23 de *Electrónica analógica*. Aquí interesa cómo se describe con números y cómo se compara con la señal.

Un ruido de media cero se describe por su valor eficaz, que, como tiene media cero, coincide con su **desviación típica**, σ. La comparación con la señal es la **relación señal-ruido** (SNR, *signal-to-noise ratio*): el cociente de potencias, casi siempre en decibelios.

SNR = 10·log₁₀(P_señal/P_ruido) = 20·log₁₀(V_señal,ef/V_ruido,ef)

Para simular ruido en Python se usa `random.gauss` con una semilla fija: así los resultados se repiten de una ejecución a otra, y en cualquier versión de Python.

```python
import random

rng = random.Random(4)
ruido = [rng.gauss(0, 0.010) for _ in range(10_000)]        # σ = 10 mV
senal = [math.sin(2 * math.pi * k / 100) for k in range(10_000)]
medida = suma(senal, ruido)
residuo = [m - s for m, s in zip(medida, senal)]
print(round(eficaz(residuo) * 1000, 2))  # => 10.01
print(round(db_amplitud(eficaz(senal), eficaz(residuo)), 2))  # => 36.98
```

Una senoide de 1 V de pico (0,707 V eficaces) con 10 mV eficaces de ruido tiene una SNR de 37 dB. Fíjate en cómo se ha medido el ruido: restando la señal conocida. En una medida real no se conoce la señal; se mide el ruido con la entrada en reposo, o se separa en el espectro, donde la señal es una raya y el ruido un suelo repartido por todas las frecuencias (capítulo 5).

Dos reglas para trabajar con ruido:

- **Los ruidos independientes se suman en cuadratura**, como las senoides de frecuencias distintas: 3 mV y 4 mV eficaces dan 5 mV, no 7. La consecuencia práctica es que manda la fuente mayor: reducir a la mitad una fuente que es la tercera parte de la otra apenas mejora el total.
- **Promediar N lecturas independientes divide el ruido entre √N**: la SNR mejora en 10·log₁₀(N) dB. Dieciséis lecturas, 12 dB; cien, 20 dB. Sale de la regla anterior: la suma de N ruidos iguales e independientes tiene σ·√N, y al dividir entre N queda σ/√N.

```python
print(round(math.sqrt(3 ** 2 + 4 ** 2), 1))  # => 5.0
rng = random.Random(5)
lecturas = [1.0 + rng.gauss(0, 0.010) for _ in range(16_000)]
promedios = [media(lecturas[i:i + 16]) for i in range(0, 16_000, 16)]
desviacion = lambda v: eficaz([p - media(v) for p in v])
print(round(desviacion(lecturas) * 1000, 2), round(desviacion(promedios) * 1000, 2))  # => 9.98 2.49
print(round(10 * math.log10(16), 2))  # => 12.04
```

De 10 mV a 2,5 mV con 16 lecturas: la cuarta parte, 12 dB. Es la base del sobremuestreo del capítulo 24 de *Electrónica analógica*. Pero la palabra importante de la regla es **independientes**. Si el «ruido» es en realidad una interferencia que cambia despacio comparada con el tiempo que dura el promedio (un zumbido de 50 Hz, una deriva térmica), las lecturas seguidas valen casi lo mismo, la media no lo quita y los 12 dB no aparecen. Lo verás en la avería.

## La SNR de un ADC ideal

Un ADC añade su propio ruido aunque la señal sea perfecta: el error de cuantificación, la diferencia entre la escalera de códigos y la tensión real.

![Dos gráficas. Arriba, un periodo de una senoide (en discontinua) y su versión cuantificada con 3 bits (en continua): una escalera de 8 niveles, del 0,5 al 7,5, cada uno en el centro de su escalón q. Abajo, el error, la salida menos la entrada, a lo largo del mismo periodo: dientes de sierra que van de −q/2 a +q/2 donde la senoide cruza escalones deprisa, y arcos más lentos cerca de los picos.](figures/02-quantization.svg "La cuantificación con 3 bits y su error: siempre entre −q/2 y +q/2")

Con un escalón de q voltios y una señal que recorre muchos escalones, el error se reparte de manera uniforme entre −q/2 y +q/2, y su valor eficaz es q/√12, como viste en el capítulo 24 de *Electrónica analógica*. Con eso se puede calcular la mejor SNR que un ADC de N bits puede dar, la de una senoide que llena el fondo de escala:

- El fondo de escala son 2ᴺ escalones, así que la senoide tiene una amplitud de 2ᴺ·q/2 y un valor eficaz de 2ᴺ·q/(2·√2).
- El ruido tiene q/√12.
- El cociente es 2ᴺ·√12/(2·√2) = 2ᴺ·√(3/2), y en decibelios, 20·log₁₀(2ᴺ) + 20·log₁₀(√1,5).

**SNR ideal = 6,02·N + 1,76 dB**

Cada bit duplica el número de escalones y gana 20·log₁₀(2) = 6,02 dB. Para el ADC de 10 bits del ATmega, 61,96 dB. La simulación lo confirma: una senoide casi a fondo de escala, muestreada a una frecuencia que no guarda relación con la de la señal (para que el error recorra todos los valores), cuantificada con el `adc` de 10 bits:

```python
q = 5 / 1024
amplitud = 2.5 - q / 2                            # sin llegar a recortar
f = 0.0123456                                     # ciclos por muestra, sin relación con 1
original = [2.5 + amplitud * math.sin(2 * math.pi * f * k) for k in range(100_000)]
cuantificada = [min(1023, int(v / q)) * q + q / 2 for v in original]
error = [c - o for c, o in zip(cuantificada, original)]
print(round(eficaz(error) / q, 3), round(1 / math.sqrt(12), 3))  # => 0.286 0.289
snr = db_amplitud(amplitud / math.sqrt(2), eficaz(error))
print(round(snr, 1), round(6.02 * 10 + 1.76, 2))  # => 62.0 61.96
```

62,0 dB frente a 61,96: la diferencia es que el error no es exactamente uniforme con esta señal concreta. Tres consecuencias prácticas:

- **La cifra es para una señal a fondo de escala.** Una señal a −28 dBFS (los 0,1 V del apartado anterior) tiene 28 dB menos: unos 34 dB de SNR, como un ADC ideal de algo más de 5 bits. Por eso se amplifica y se desplaza la señal para que llene el rango del ADC antes de convertirla (capítulo 24 de *Electrónica analógica*).
- **Un ADC real da menos**, porque a la cuantificación se suman el ruido de la referencia, el de la entrada y la no linealidad. El fabricante lo resume en la SNR o la SINAD medidas, y de ahí sale el número efectivo de bits (ENOB) despejando N en la fórmula.
- **Una tarjeta de sonido de 16 bits** tiene un techo teórico de 98 dB; de 24 bits, 146 dB, muy por encima de lo que su electrónica analógica permite. Los 96 dB que suelen anunciarse para 16 bits salen de 6,02 × 16 sin el término de 1,76.

```python
print(round(6.02 * 16 + 1.76, 1), round(6.02 * 24 + 1.76, 1), round(6.02 * 16, 1))  # => 98.1 146.2 96.3
```

## En la mesa

La práctica mide con el ATmega la media y los valores eficaces de una señal conocida, con la misma cuenta que hace un multímetro *true RMS*, y la compara con lo calculado. Necesitas la placa con el ATmega328P a 16 MHz y su adaptador USB-serie, una resistencia de 1 kΩ, el generador de funciones y el osciloscopio.

!!! nota "Antes de conectar el generador al ATmega"
    La entrada del ADC solo admite tensiones entre 0 y 5 V (la de alimentación). Ajusta el generador **mirándolo primero con el osciloscopio, sin conectarlo al ATmega**: onda cuadrada de 50 Hz, 1 V de pico a pico y 2,5 V de offset, es decir, entre 2 y 3 V. Comprueba que el generador está en modo «alta impedancia» (si está en 50 Ω, muestra la mitad de lo que entrega a circuito abierto; capítulo 20 de *Circuitos*). Conecta su salida al pin ADC0 a través de la resistencia de 1 kΩ, que limita la corriente si algo sale mal, y las masas juntas.

El programa toma una lectura del ADC cada milisegundo (con el Timer1 en modo CTC, capítulo 14 de *Electrónica digital*), 40 lecturas, dos periodos completos de 50 Hz, y calcula la media, el eficaz de la alterna con la relación Vef² = Vdc² + Vac,ef² y el eficaz total, en enteros y con una raíz cuadrada entera escrita a mano para no arrastrar la biblioteca de coma flotante. La simulación aplica en ADC0 una cuadrada de 3 V y 2 V con los flancos entre dos lecturas, y el `uart.h` común de *Electrónica digital*:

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
// adc: ADC0 = 3,0 V; ADC0 = 2,0 V @ 9,5 ms; ADC0 = 3,0 V @ 19,5 ms; ADC0 = 2,0 V @ 29,5 ms; ADC0 = 3,0 V @ 39,5 ms
#include "uart.h"
#include <avr/interrupt.h>
#include <avr/sleep.h>

#define N 40                                     // dos periodos de 20 ms, una muestra por ms

static uint16_t adc_leer(void) {
    ADCSRA |= _BV(ADSC);
    while (ADCSRA & _BV(ADSC)) {}
    return ADC;
}

static uint16_t raiz(uint32_t v) {               // raíz cuadrada entera, bit a bit
    uint32_t r = 0, bit = 1UL << 30;
    while (bit > v) bit >>= 2;
    while (bit) {
        if (v >= r + bit) { v -= r + bit; r = (r >> 1) + bit; }
        else r >>= 1;
        bit >>= 2;
    }
    return (uint16_t)r;
}

int main(void) {
    uart_iniciar();
    ADMUX = _BV(REFS0);                          // canal 0, referencia AVCC
    ADCSRA = _BV(ADEN) | _BV(ADPS2) | _BV(ADPS1) | _BV(ADPS0);
    TCCR1B = _BV(WGM12) | _BV(CS11) | _BV(CS10); // CTC, preescalador 64
    OCR1A = 249;                                 // 16 MHz / 64 / 250 = 1 kHz
    uint32_t suma = 0, suma2 = 0;
    for (uint8_t k = 0; k < N; k++) {
        while (!(TIFR1 & _BV(OCF1A))) {}         // espera el tic de 1 ms
        TIFR1 = _BV(OCF1A);
        uint16_t c = adc_leer();
        suma += c;
        suma2 += (uint32_t)c * c;
    }
    uint32_t var = (N * suma2 - suma * suma) / ((uint32_t)N * N);   // en códigos²
    uint32_t media_mv = suma * 5000 / (1024UL * N);
    uint32_t ac_mv = (uint32_t)raiz(var) * 5000 / 1024;
    uint32_t total_mv = (uint32_t)raiz(suma2 / N) * 5000 / 1024;
    printf("media %lu mV, eficaz AC %lu mV, eficaz total %lu mV\n", media_mv, ac_mv, total_mv);  // => media 2495 mV, eficaz AC 498 mV, eficaz total 2543 mV
    cli();
    sleep_mode();
}
```

El resultado, frente a lo esperado: media 2,495 V (2,5 V), eficaz de la alterna 0,498 V (0,5 V: la cuadrada vale ±0,5 V alrededor de su media) y eficaz total 2,543 V (√(2,5² + 0,5²) = 2,550 V). Las diferencias son de la cuantificación: 3 V da el código 613 y 2 V el 409 (con la escala de simavr, que multiplica por 1023), y la conversión de vuelta multiplica por 5000/1024. En tu placa, la referencia es la tensión real del USB, que puede estar entre 4,75 y 5,25 V, y las lecturas en milivoltios se desvían en proporción: si quieres más precisión, mide la alimentación con el multímetro y usa ese valor en la conversión.

```python
c3, c2 = 3000 * 1023 // 5000, 2000 * 1023 // 5000            # códigos de simavr
codigos = [c3] * 20 + [c2] * 20
media_mv = sum(codigos) * 5000 // (1024 * 40)
ac_mv = math.isqrt(round(media([c * c for c in codigos]) - media(codigos) ** 2)) * 5000 // 1024
print(c3, c2, media_mv, ac_mv)  # => 613 409 2495 498
```

Después, cambia el generador a **senoide** con los mismos ajustes (entre 2 y 3 V): la media sigue en 2,5 V, pero el eficaz de la alterna baja a 0,5/√2 = 0,354 V, porque una senoide pasa menos tiempo en sus extremos que una cuadrada. Y por último, a **triangular**: 0,5/√3 = 0,289 V. Tres formas con la misma amplitud de pico y tres valores eficaces: es lo que distingue a un medidor *true RMS* de uno que mide el pico y lo divide entre √2.

```python
print(round(0.5 / math.sqrt(2), 3), round(0.5 / math.sqrt(3), 3))  # => 0.354 0.289
```

Si cambias la frecuencia del generador a 47 Hz sin tocar el programa, los 40 ms de la ventana ya no contienen un número entero de periodos y las lecturas empiezan a variar de una medida a otra: es el problema de la ventana del principio del capítulo, en vivo. Con la cuadrada, la media puede moverse hasta varias decenas de milivoltios según dónde caiga el corte.

## Avería

Un sensor de presión da una tensión casi continua de 1 V que el ATmega lee por el ADC0. Las lecturas sueltas bailan unos ±25 mV y, para estabilizarlas, el firmware promedia 16 conversiones seguidas, con el ADC encadenando una tras otra (unas 9600 por segundo con el preescalador de 128). Se esperaba que el baile bajara a la cuarta parte (12 dB), pero apenas cambia: la desviación típica de las lecturas sueltas es de unos 15 mV y la de los promedios, de unos 14 mV. Con el osciloscopio en la entrada del ADC se ve la continua de 1 V con una ondulación lenta de unos 40 mV de pico a pico, más un poco de ruido fino. ¿Qué pasa, y cómo se arregla sin tocar el hardware?

<details class="ej" markdown="1">
<summary>Solución</summary>

La ondulación lenta es un **zumbido de 50 Hz** (la red eléctrica que se acopla a los cables del sensor), de unos 20 mV de amplitud: 14,1 mV eficaces. El ruido fino, de unos 5 mV eficaces, es el único que es independiente de una lectura a otra. Sumados en cuadratura dan los 15 mV de las lecturas sueltas.

Dieciséis conversiones seguidas duran 16/9615 s ≈ 1,7 ms, menos de la décima parte de un periodo de 50 Hz (20 ms). Durante ese tiempo el zumbido casi no cambia, así que las 16 lecturas llevan el mismo error y su media también: el promedio solo reduce el ruido fino, de 5 a 1,25 mV, y el total pasa de 15 a √(14,1² + 1,25²) ≈ 14,2 mV. La regla de √N exige lecturas **independientes**, y estas no lo son.

```python
import statistics

def lectura(t, rng):
    return 1.0 + 0.020 * math.sin(2 * math.pi * 50 * t) + rng.gauss(0, 0.005)

def baile(n, fs, rng, repeticiones=2000):
    """Desviación típica del promedio de n lecturas seguidas, empezando en instantes al azar."""
    medias = []
    for _ in range(repeticiones):
        t0 = rng.uniform(0, 0.02)
        medias.append(sum(lectura(t0 + i / fs, rng) for i in range(n)) / n)
    return round(statistics.pstdev(medias) * 1000, 1)

fs_adc = 16e6 / 128 / 13                           # 13 ciclos de ADC por conversión
rng = random.Random(7)
print(round(fs_adc), round(fs_adc * 0.02, 1))  # => 9615 192.3
print(baile(1, fs_adc, rng), baile(16, fs_adc, rng), baile(192, fs_adc, rng))  # => 14.9 14.1 0.4
```

La solución es **promediar durante un número entero de periodos de 50 Hz**: 192 conversiones seguidas duran 19,97 ms, casi exactamente un periodo, y la senoide del zumbido se cancela consigo misma (su media en un periodo completo es cero; es la ortogonalidad del capítulo, con una de las dos señales de frecuencia cero). El baile baja a 0,4 mV, lo que deja el ruido fino entre √192. También vale tomar las 16 lecturas repartidas a lo largo de 20 ms (una cada 1,25 ms), que da 16 muestras de un ciclo completo.

![Gráfica de lecturas de un sensor frente al tiempo, de 0 a 100 ms, con el eje vertical de 960 a 1040 mV. Los puntos sueltos dibujan una senoide de 50 Hz de unos 20 mV de amplitud alrededor de 1000 mV, con ruido. La media de 16 lecturas seguidas, en amarillo, sigue la misma senoide casi sin reducirla. La media de 192 lecturas, unos 20 ms, en azul, es una línea casi plana en 1000 mV.](figures/02-hum-averaging.svg "Promediar 1,7 ms no quita un zumbido de 50 Hz; promediar un periodo entero, sí")

Este truco (integrar durante un número entero de periodos de red) es el que usan los multímetros de sobremesa para rechazar el zumbido: su tiempo de integración se ajusta a múltiplos de 20 ms (o de 16,7 ms en los países de 60 Hz). La lección general: antes de promediar, pregúntate si el ruido que quieres quitar cambia más deprisa que tu promedio. Si no, necesitas un filtro que lo ataque en su frecuencia, que es lo que harán los filtros digitales de la parte III (una media de 20 ms es, de hecho, un filtro FIR con un cero en 50 Hz y en todos sus múltiplos; capítulo 14).
</details>

## Resumen

- La **media** es la componente de continua; el **valor eficaz**, la raíz de la media de los cuadrados, la tensión continua que calienta lo mismo. Las dos se calculan bien solo en un **número entero de periodos**.
- **Vef² = Vdc² + Vac,ef²**: el cuadrado del eficaz total es la suma de los cuadrados de la continua y de la alterna.
- Un PWM de amplitud A y ciclo D tiene media A·D, eficaz A·√D y eficaz de la alterna A·√(D·(1 − D)). Un motor o un RC siguen a la media; una resistencia calefactora disipa A²·D/R, **proporcional a D**.
- Señales de frecuencias distintas (y ruidos independientes) son **ortogonales**: sus potencias se suman, y sus valores eficaces, en cuadratura. Con la misma frecuencia, manda la fase.
- **Energía** = ∫x² dt; **potencia media** = media de x², normalizadas a 1 Ω. Los transitorios son señales de energía; las periódicas y el ruido, de potencia.
- Un nivel en dB necesita referencia: dBV (1 V), dBu (0,7746 V), dBm (1 mW), dBFS (fondo de escala; según AES17, 0 dBFS es una senoide cuyos picos llegan al código máximo).
- **SNR** = 20·log₁₀(Vseñal,ef/Vruido,ef). Promediar N lecturas **independientes** la mejora en 10·log₁₀(N) dB; con una interferencia lenta, no.
- La SNR máxima de un ADC ideal de N bits es **6,02·N + 1,76 dB** (62 dB para los 10 bits del ATmega), y solo con la señal a fondo de escala: cada dB por debajo es un dB menos.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un multímetro *true RMS* en modo AC marca 1,5 V sobre una señal, y en modo DC, 2 V. ¿Cuánto marcaría en modo AC+DC? ¿Puede ser esa señal un PWM entre 0 y 5 V? ¿Con qué ciclo de trabajo?</summary>

El modo AC mide el eficaz de la alterna y el DC la media, así que el total es √(2² + 1,5²) = 2,5 V. Si es un PWM de 5 V, la media fija D = 2/5 = 0,4, y entonces el eficaz de la alterna tendría que ser 5·√(0,4·0,6) = 2,449 V, no 1,5 V. No puede ser un PWM de 5 V:

```python
print(math.sqrt(2 ** 2 + 1.5 ** 2), round(5 * math.sqrt(0.4 * 0.6), 3))  # => 2.5 2.449
```

¿Y un PWM de otra amplitud A? Hacen falta A·D = 2 y A²·D·(1 − D) = 1,5² = 2,25. Dividiendo la segunda entre el cuadrado de la primera: (1 − D)/D = 2,25/4, así que D = 0,64 y A = 3,125 V. Un PWM entre 0 y 3,125 V con D = 0,64 cumple las dos lecturas; también una senoide de 2,12 V de amplitud sobre 2 V, o infinitas otras. Dos números no identifican una forma de onda: para eso está el espectro.
</details>

<details class="ej" markdown="1">
<summary>2. Una cadena de medida tiene tres fuentes de ruido independientes referidas a la entrada del ADC: 2 mV del sensor, 0,8 mV del amplificador y la cuantificación del ADC de 10 bits con 5 V de referencia. La señal útil es una senoide de 1 V de amplitud. ¿Cuál es la SNR? ¿Qué mejora más: un amplificador con la mitad de ruido o un ADC de 12 bits?</summary>

La cuantificación de 10 bits son q/√12 = 4,88 mV/3,46 = 1,41 mV. Sumando en cuadratura:

```python
def snr(ruidos_mv, amplitud=1.0):
    total = math.sqrt(sum(r * r for r in ruidos_mv)) / 1000
    return round(20 * math.log10(amplitud / math.sqrt(2) / total), 1)

q10 = 5 / 1024 / math.sqrt(12) * 1000
q12 = 5 / 4096 / math.sqrt(12) * 1000
print(round(q10, 2), snr([2, 0.8, q10]), snr([2, 0.4, q10]), snr([2, 0.8, q12]))  # => 1.41 48.8 49.1 50.2
```

48,8 dB de partida. Reducir el ruido del amplificador a la mitad gana 0,3 dB; un ADC de 12 bits, 1,4 dB. Ninguno de los dos es la solución: manda el sensor, con 2 mV. La regla de la suma en cuadratura dice que, para mejorar, hay que atacar la fuente mayor; con el sensor tal como está, la única mejora grande es promediar (si su ruido es independiente entre lecturas) o filtrar en frecuencia.
</details>

<details class="ej" markdown="1">
<summary>3. Una grabación de una tarjeta de sonido de 16 bits muestra un tono de prueba a −6 dBFS y un suelo de ruido de fondo con un valor eficaz de −90 dBFS. ¿Cuál es la SNR? ¿Cuántos bits efectivos aprovecha esa grabación? ¿Qué pasaría si el tono se grabara a −30 dBFS?</summary>

Con las dos cifras en la misma escala, la SNR es la diferencia: −6 − (−90) = 84 dB (suponiendo que la herramienta da el tono y el ruido con el mismo convenio; si el tono se expresa en el convenio de AES17 y el ruido como eficaz respecto al pico, hay 3 dB de diferencia que corregir). Los bits efectivos salen de despejar N en 6,02·N + 1,76, pero con la SNR que daría una señal a fondo de escala, es decir, sumando los 6 dB que le faltan al tono:

```python
snr_db = -6 - (-90)
enob = (snr_db + 6 - 1.76) / 6.02
print(snr_db, round(enob, 1), round((-30 - (-90) + 30 - 1.76) / 6.02, 1))  # => 84 14.7 14.7
```

Unos 14,7 bits efectivos de los 16: es la tarjeta la que limita, no el formato. A −30 dBFS, la SNR baja a 60 dB, porque el ruido de fondo no cambia y el tono es 24 dB más débil, pero el número de bits efectivos de la **tarjeta** sigue siendo el mismo: es una propiedad del convertidor, referida al fondo de escala. Lo que se pierde es la SNR **de esa grabación**: 60 dB, lo que daría un convertidor ideal de unos 9,7 bits. Es el mismo motivo por el que la señal se acondiciona para llenar el rango del ADC antes de convertirla.
</details>
