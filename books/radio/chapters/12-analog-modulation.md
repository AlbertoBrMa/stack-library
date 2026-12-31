# Modulaciones analógicas: AM, FM y el ancho de banda

Una señal de audio tiene frecuencias de unos pocos kilohercios. Si la conectas a una antena tal cual, la antena no irradia nada útil: una antena necesita un tamaño comparable a una fracción de la longitud de onda, y a 1 kHz esa longitud son 300 km. Además, todas las emisoras querrían usar las mismas frecuencias bajas. La **modulación** resuelve los dos problemas a la vez: sube la información a una **portadora**, una senoidal de alta frecuencia, y la hace llevar ese mensaje cambiando alguna propiedad suya. A 433 MHz, la longitud de onda es de unos 69 cm y la antena de un cuarto de onda mide unos 17 cm.

Este capítulo trata de las dos modulaciones analógicas clásicas, la de amplitud (AM) y la de frecuencia (FM), y de la pregunta que decide cuánto espectro ocupa cada una: el **ancho de banda**, que se calcula con la regla de Carson. Verás la forma de la señal y su espectro, el rendimiento de la AM, la idea de la FM y de la modulación de fase, y cómo se demodula cada una en un circuito sencillo. Al final, una práctica de mesa con un generador de señal. Las modulaciones digitales (ASK, FSK, PSK y QAM) son el capítulo 13.

## Cambiar la amplitud: AM

En la modulación de amplitud, la amplitud de la portadora sigue a la señal de mensaje. Si el mensaje es un tono de frecuencia fₘ y la portadora es de frecuencia f_c, la señal modulada es

s(t) = Aₒ · (1 + m · cos(2π fₘ t)) · cos(2π f_c t)

con Aₒ la amplitud de la portadora y m el **índice de modulación**: el cociente entre la variación de amplitud y la amplitud media. Con m = 0 no hay mensaje; con m = 1, la envolvente llega a cero en cada ciclo del tono, que es el límite de la AM sin distorsión.

Lo que hace interesante la AM es su espectro. Si desarrollas el producto con la identidad del capítulo 7, aparecen tres componentes: la portadora en f_c, y dos **bandas laterales** en f_c − fₘ y f_c + fₘ, cada una con amplitud m/2 respecto a la portadora. El mensaje no está en la portadora, sino en las laterales, que se separan de ella por fₘ. Comprobémoslo con un tono de 20 Hz sobre una portadora de 400 Hz (escalado para que el cálculo sea exacto con 2000 muestras):

```python
import math

FS = 2000
N = 2000
FC, FM, M = 400, 20, 0.5

def amplitud_en(x, f):
    re = sum(x[n] * math.cos(2 * math.pi * f * n / FS) for n in range(N))
    im = sum(x[n] * math.sin(2 * math.pi * f * n / FS) for n in range(N))
    return 2 * math.hypot(re, im) / N

am = [(1 + M * math.cos(2 * math.pi * FM * n / FS)) * math.cos(2 * math.pi * FC * n / FS)
      for n in range(N)]
print(round(amplitud_en(am, FC), 2))       # => 1.0
print(round(amplitud_en(am, FC + FM), 2))  # => 0.25
print(round(amplitud_en(am, FC - FM), 2))  # => 0.25
```

La portadora tiene amplitud 1,0 y cada lateral, m/2 = 0,25. El espectro de la figura es exactamente eso.

![Espectro de una portadora modulada en AM por un tono: una línea alta en la frecuencia de la portadora y dos líneas más bajas, a un lado y a otro, separadas de ella por la frecuencia del tono.](figures/12-am-fm-spectrum.svg "Con m = 0,6, cada banda lateral tiene 0,3 de la amplitud de la portadora")

Hay un coste. La portadora no lleva información, pero consume la mayor parte de la potencia. Con la potencia relativa de cada componente (la amplitud al cuadrado dividida entre dos, con la portadora como referencia), el rendimiento de la AM con un tono es

η = (m² / 2) / (1 + m² / 2)

Con m = 1, η = 0,333: un tercio de la potencia lleva el mensaje y dos tercios se van en la portadora. Un transmisor de AM desperdicia potencia por diseño, y la AM de doble banda lateral con portadora suprimida lo corrige, a cambio de un receptor más complicado. La AM de amplitud pura es la de la radio clásica de onda media, y el **ASK** de los mandos de 433 MHz (capítulo 13) es una AM con m = 1, llamada *on-off keying*: la portadora se apaga y se enciende.

Demodular la AM es fácil: un diodo que recorta la mitad negativa y un condensador con una resistencia que siguen la envolvente. Es el **detector de envolvente**, y funciona si la constante de tiempo RC está entre 1/f_c y 1/fₘ: lo bastante corta para seguir la portadora y lo bastante larga para no seguirla a ella por completo. Es el mismo RC del capítulo 14 de *Circuitos*, aplicado a la envolvente.

## Cambiar la frecuencia: FM

En la modulación de frecuencia, la frecuencia instantánea de la portadora cambia con la señal de mensaje, y la amplitud se mantiene constante. Si el mensaje tiene una amplitud máxima de M y el modulador tiene una sensibilidad k, la desviación de frecuencia es Δf = k · M. La **desviación** es la magnitud más importante de la FM: cuánto se separa la frecuencia de la portadora en lo más alto del mensaje.

El **índice de modulación** de la FM es β = Δf / fₘ, el cociente entre la desviación y la frecuencia del mensaje. Un β pequeño (menor que 0,5) da una señal de **banda estrecha**, parecida a una AM con una sola lateral; un β grande da muchas laterales, que se reparten a ambos lados de la portadora con amplitudes que dependen de las funciones de Bessel. Para el ancho de banda no hace falta saber esas amplitudes: la regla de Carson lo da de una vez.

## La regla de Carson

La **regla de Carson** estima el ancho de banda que ocupa una señal FM que contiene la mayor parte de su energía:

B ≈ 2 · (Δf + fₘ)

Es una aproximación, pero es la que se usa en la planificación de canales. Con los números de la radio de FM comercial, una desviación de 75 kHz y un mensaje de hasta 15 kHz, el ancho de banda sale de 2 · (75 + 15) = 180 kHz, que es lo que ocupa un canal de 200 kHz con sus márgenes. En banda estrecha, β pequeño, Carson se reduce a 2 · fₘ, es decir, el ancho de banda de la señal de mensaje dos veces.

```python
print(2 * (75e3 + 15e3))  # => 180000.0
print(75e3 / 15e3)        # => 5.0
```

El índice β = 5 de ese ejemplo es una FM de banda ancha, con muchas laterales. Fíjate en lo que dice Carson: el ancho depende de la desviación, no del índice, y crece al subir la desviación aunque bajes la frecuencia del mensaje. Por eso una FM de voz (banda estrecha) cabe en 25 kHz y una de radio comercial necesita 200.

## Demodular la FM

Un demodulador de FM convierte la frecuencia en amplitud. El más sencillo es un **discriminador**: un circuito resonante cuya respuesta en frecuencia tiene una pendiente lineal alrededor de f_c, de modo que una frecuencia más alta da una amplitud más alta y una más baja da una más baja. Un detector de envolvente después recupera el mensaje. Los demoduladores modernos lo hacen en el dominio digital (con la señal IQ del capítulo 14), pero la idea es la misma: la frecuencia se traduce en algo que se pueda medir.

Hay una consecuencia práctica que te interesa para el resto del libro. La FM resiste mejor el ruido de amplitud, porque el limitador del receptor quita las variaciones de amplitud antes de demodular. Por eso se usa en radio de calidad. La contrapartida es el ancho de banda, que es mayor, y la señal necesita una relación señal/ruido suficiente para que el limitador funcione (capítulo 15).

## Qué se mide en la mesa

Con un generador de señal que tenga AM y FM (o con un módulo de baja potencia que permita modular), genera una portadora de 433 MHz modulada en AM con m = 0,5 y un tono de 1 kHz. Mide el espectro con el analizador del capítulo 10 y busca las dos laterales a ±1 kHz. Después cambia a FM con una desviación de 5 kHz: mide el ancho de banda a −20 dB y compara con la regla de Carson, que da 2 · (5 + 1) = 12 kHz. Recuerda que los valores que esperas son los calculados, no medidos aquí; las diferencias de unos pocos kilohercios son normales en el banco.

## Resumen

- La modulación sube la información a una portadora, que tiene una antena razonable. A 433 MHz la antena de un cuarto de onda mide unos 17 cm.
- En AM, s(t) = Aₒ(1 + m cos(2π fₘ t)) cos(2π f_c t). El espectro tiene la portadora y dos laterales de amplitud m/2 a ±fₘ.
- La AM con tono tiene un rendimiento η = (m²/2)/(1 + m²/2): con m = 1, un tercio de la potencia lleva el mensaje.
- En FM, la amplitud es constante y la frecuencia cambia con el mensaje. La desviación Δf y el índice β = Δf/fₘ describen la señal.
- La regla de Carson, B ≈ 2(Δf + fₘ), da el ancho de banda. La radio FM comercial, con 75 kHz de desviación y 15 kHz de mensaje, ocupa unos 180 kHz.
- Un detector de envolvente demodula la AM; un discriminador, la FM. La FM resiste el ruido de amplitud a cambio de más ancho de banda.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Rendimiento con m = 0,3</summary>

¿Qué fracción de la potencia de una AM con tono lleva el mensaje si m = 0,3? ¿Y con m = 1?

Solución: con m = 0,3, η = (0,09/2) / (1 + 0,09/2) = 0,045 / 1,045 = 0,043, es decir, el 4,3 %. Con m = 1, η = 0,333. Comprobación con Python: `round((0.3**2 / 2) / (1 + 0.3**2 / 2), 3)` da 0,043. Se ve por qué la AM con m bajo desperdicia casi toda la potencia en la portadora.

</details>

<details class="ej" markdown="1">
<summary>2. Ancho de banda de una FM de voz</summary>

Una FM de voz tiene una desviación de 5 kHz y un mensaje de hasta 3 kHz. ¿Cuánto ocupa según Carson? ¿Y en un canal de 25 kHz, cuánto margen queda?

Solución: B ≈ 2 · (5 + 3) = 16 kHz. El margen es 25 − 16 = 9 kHz, que es lo que el canal deja para separarse del vecino y los filtros. Comprobación: `2 * (5e3 + 3e3)` da 16000.

</details>

<details class="ej" markdown="1">
<summary>3. Por qué la FM no sufre por la amplitud</summary>

Un receptor recibe una FM con un ruido que hace variar la amplitud de la señal. ¿Por qué el ruido de amplitud no cambia el mensaje demodulado, y qué condición tiene que cumplir el receptor?

Solución: el mensaje de la FM está en la frecuencia, no en la amplitud. El limitador del receptor fija la amplitud a un valor constante antes del discriminador, así que las variaciones de amplitud desaparecen y el mensaje sale intacto. La condición es que la señal sea lo bastante grande para que el limitador trabaje en la zona de amplitud constante: si la relación señal/ruido baja mucho, el ruido de fase y de frecuencia ya no se puede separar de la señal, y el mensaje se degrada. Ese límite es el que estudiamos en el capítulo 15.

</details>
