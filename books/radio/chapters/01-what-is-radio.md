# Qué es comunicar por radio

Cuando abres una puerta de garaje con el mando o tu reloj recibe la hora de tu móvil sin cable, algo cruza el aire entre dos aparatos: una onda electromagnética que transporta información. Nadie ve esa onda, pero tiene las mismas leyes que la luz, y muchas de las limitaciones que sufres con un mando que no funciona a cinco metros, o con un sensor que se cae de la red cuando hay una pared de hormigón de por medio, salen de ahí.

Este capítulo fija el vocabulario y el modelo mental que usaremos en todo el libro: la **portadora**, el **canal**, el **ancho de banda**, el **ruido** y el **enlace** completo. Lo haremos con cuentas sencillas. Las matemáticas de los campos ya están en *Electromagnetismo y ondas*; aquí solo necesitas saber que una antena convierte corriente en onda y viceversa, y que el aire se comporta como un medio por el que la onda viaja a la velocidad de la luz.

## El problema: enviar información sin hilo

Un cable lleva la señal de un punto a otro con pocas pérdidas porque la guía. En el aire no hay guía: la energía se extiende en todas direcciones y se atenúa con la distancia, y además comparte espacio con otras señales. Por eso la radio necesita resolver tres cosas que un cable no necesita resolver:

- **Separar** tu señal de las demás (una emisora de FM, tu mando y el wifi del vecino ocupan el aire a la vez).
- **Subir** la información a una frecuencia donde una antena de tamaño razonable la emita bien.
- **Recuperarla** en el receptor, a pesar del ruido, cuando llega muy débil.

Las tres tienen que ver con la **frecuencia**, la **longitud de onda** y el **ruido**, y las veremos una a una.

## La portadora: una onda que lleva la información

La información (un byte, una nota de voz, la lectura de un sensor) es una secuencia de valores que cambian despacio. Una antena pequeña no emite bien nada que cambie despacio: para que la energía se propague con eficacia, la antena tiene que tener un tamaño comparable a la longitud de onda. Por eso se monta sobre una **portadora**, una onda senoidal de frecuencia alta que se usa como vehículo, y la información se imprime en ella cambiándole algo: la amplitud, la frecuencia o la fase. Eso es la **modulación**, y el capítulo 12 y el 13 la estudian en detalle.

La portadora tiene una frecuencia *f*, y la longitud de onda en el vacío (o en el aire, casi igual) es

λ = c / f

con c = 299 792 458 m/s. Una frecuencia más alta da una onda más corta, y eso decide el tamaño de la antena: un cuarto de onda es la longitud típica de un elemento de antena sencillo (capítulo 21). Estas son las dos bandas de referencia de este libro, las de los módulos de bajo coste:

```python
C = 299_792_458  # m/s, velocidad de la luz en el vacío

print(round(C / 433.92e6, 3))  # => 0.691
print(round(C / 868e6, 3))  # => 0.345
```

A 433,92 MHz la longitud de onda ronda los 69 cm, así que un cuarto de onda son unos 17 cm. A 868 MHz la onda mide 35 cm y su cuarto de onda, 8,6 cm. Ese es el motivo de que las antenas de los mandos y los sensores sean tan pequeñas: no es magia, es geometría.

!!! nota "Frecuencia y longitud de onda no son lo mismo"
    La frecuencia la fija el emisor y no cambia al atravesar el aire. La longitud de onda sí cambia en un medio distinto del vacío, porque la velocidad de la onda baja. Para cálculos de antena en la placa, dentro de un material, hay que usar la velocidad de ese medio (capítulo 21 y *Electromagnetismo y ondas*, capítulo 21).

## El canal: el aire como medio compartido

Llamamos **canal** al medio por el que viaja la señal, con sus particularidades: la atenuación con la distancia, los obstáculos, las reflexiones que hacen llegar la misma señal dos veces, y las otras señales que ocupan la misma banda. Para el ingeniero de radio, el canal no es un cable que se ignora; es la parte del problema que no se controla.

Dos ideas bastan por ahora:

1. **La señal se atenúa**. En campo libre, la potencia que llega a una antena receptora cae con el cuadrado de la distancia. El capítulo 2 pondrá cifras en decibelios y la fórmula de pérdida en campo libre que se usa para presupuestar un enlace.
2. **Varias señales comparten el espacio**. Por eso existe la normativa del espectro (capítulo 22): cada banda tiene dueño, límites de potencia y, en las bandas libres, reglas de uso.

## Ancho de banda: cuánto espacio ocupa una señal

Una portadora pura, con una sola frecuencia, no transporta nada. Al modular, la señal ocupa una franja de frecuencias alrededor de la portadora. A esa franja la llamamos **ancho de banda** *B*, y es la cantidad que decide cuánta información cabe.

Piensa en una carretera: cuantos más carriles, más coches por hora, pero también más espacio que ocupas. Un enlace que mande datos rápido necesita más ancho de banda; un sensor que manda una lectura cada minuto necesita muy poco. El ancho de banda es, en el fondo, un recurso que se compra con espectro y con potencia.

## El ruido: lo que pone el límite

Todo receptor tiene ruido propio, y el aire aporta más. El ruido térmico es el más básico: los electrones de cualquier conductor se mueven por agitación térmica, y eso produce una tensión aleatoria cuya potencia es proporcional a la temperatura y al ancho de banda que mide el receptor. La potencia del ruido térmico vale

P_ruido = k · T · B

con *k* la constante de Boltzmann (1,380649·10⁻²³ J/K) y *T* la temperatura absoluta. A la temperatura de referencia de 290 K, la potencia del ruido por hercio es de unos −174 dBm (los dBm los explica el capítulo 2). Es una cifra que conviene memorizar, porque marca el suelo por debajo del cual no puedes distinguir nada:

```python
from math import log10

K = 1.380649e-23  # J/K, constante de Boltzmann
T = 290           # K, temperatura de referencia

p_hz = K * T  # potencia de ruido por hercio, en W
print(round(10 * log10(p_hz * 1000), 1))  # => -174.0
```

Esa cifra es el suelo de ruido térmico por hercio, en dBm. Un receptor que mida 10 kHz de ancho de banda tendrá un suelo 40 dB más alto (10 · log₁₀(10 000) = 40), es decir, unos −134 dBm. Cuanto más ancho escuchas, más ruido entra, y esa es la razón de que un enlace lento (poco ancho de banda) llegue más lejos con la misma potencia.

## Capacidad: cuánta información cabe

Claude Shannon demostró en 1948 que hay un límite teórico para la cantidad de información que puede transmitirse por un canal con ruido. Para un canal con ancho de banda *B* y relación señal/ruido *S/N* (en veces, no en dB), la capacidad máxima es

C = B · log₂(1 + S/N)

La fórmula dice algo que ya intuías: más ancho de banda o más relación señal/ruido permiten más información, y el logaritmo indica que cada mejora cuesta cada vez más. No es un procedimiento para diseñar el enlace, sino un techo que ningún esquema de modulación puede superar.

```python
from math import log2

B = 1e6              # 1 MHz de ancho de banda
snr_db = 10
snr = 10 ** (snr_db / 10)  # de dB a veces
print(round(B * log2(1 + snr) / 1e6, 2))  # => 3.46
```

Con 1 MHz y una relación señal/ruido de 10 dB, el límite son unos 3,46 Mbit/s. Si quieres diez veces más de capacidad con el mismo ancho de banda, la relación señal/ruido tendría que pasar de 10 dB a unos 33 dB, lo que en la práctica significa mucha más potencia o un receptor mucho menos ruidoso. Esa es la ecuación que hay detrás de todas las decisiones de los capítulos 13 a 15.

## El enlace completo

La figura resume el recorrido de un mensaje. El transmisor genera la portadora y la modula; la antena la emite; el canal la atenúa y le suma ruido e interferencias; la antena receptora la capta; el receptor la amplifica, la filtra, la demodula y entrega el dato.

![Diagrama de bloques de un enlace de radio: el transmisor modula la portadora, la antena emisora la envía por el canal, el canal atenúa la señal y le suma ruido e interferencias, la antena receptora la capta y el receptor la demodula y entrega el dato.](figures/01-rf-link-blocks.svg "De los datos al destino: los bloques de un enlace de radio")

Ese recorrido tiene una propiedad importante: **la cadena es tan buena como su eslabón más débil**, y el ruido se acumula en cada etapa. Por eso el capítulo 2 hace cuentas de cascada, y por eso el capítulo 3 trata de que cada etapa vea la impedancia adecuada: una antena mal adaptada refleja parte de la potencia antes de que salga del transmisor.

## Resumen

- Una comunicación por radio mete información en una **portadora**, una onda de frecuencia alta cuya longitud de onda, λ = c/f, decide el tamaño de la antena.
- El **canal** (el aire) atenúa la señal con la distancia y la comparte con otras señales; la normativa organiza ese uso compartido.
- El **ancho de banda** *B* es el espacio que ocupa la señal y el recurso que se paga con espectro y potencia.
- El **ruido térmico** por hercio vale unos −174 dBm a 290 K y sube 10 dB por cada década de ancho de banda: fija el suelo de la recepción.
- La **capacidad de Shannon**, C = B · log₂(1 + S/N), es el techo teórico de información por canal.
- Un enlace es una cadena de bloques, y su calidad depende del eslabón más débil y de cómo se acumula el ruido.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Longitud de onda de un canal de 2,4 GHz</summary>

Calcula la longitud de onda en el aire de una portadora a 2,4 GHz, y el tamaño aproximado de un cuarto de onda.

Solución: λ = c / f = 299 792 458 / 2,4·10⁹ ≈ 0,1249 m, es decir, unos 12,5 cm. Un cuarto de onda mide unos 3,1 cm. Por eso las antenas de 2,4 GHz caben dentro de un mando o de una tarjeta de red USB. Compruébalo con `print(round(299_792_458 / 2.4e9, 4))`, que da 0.1249.

</details>

<details class="ej" markdown="1">
<summary>2. Ruido de un receptor de 200 kHz</summary>

Un receptor mide 200 kHz de ancho de banda y está a 290 K. ¿Cuál es el suelo de ruido térmico en dBm?

Solución: el suelo por hercio es −174 dBm. Con B = 200 000 Hz, sumamos 10 · log₁₀(200 000) ≈ 53,0 dB. El resultado es unos −121,0 dBm. Fíjate en que el ancho de banda no lo eliges tú por capricho: un receptor que escucha más ancho capta más ruido, y eso reduce la sensibilidad (capítulo 15).

</details>

<details class="ej" markdown="1">
<summary>3. Cuánta relación señal/ruido necesitas para duplicar la capacidad</summary>

Un canal tiene 500 kHz de ancho de banda y una relación S/N de 10 (unos 10 dB). Si quieres duplicar su capacidad sin tocar el ancho de banda, ¿qué S/N necesitas?

Solución: la capacidad actual es C₁ = 500 000 · log₂(11) ≈ 1,73 Mbit/s. Duplicarla exige log₂(1 + S/N) = 2 · log₂(11) = 6,92, así que 1 + S/N = 2⁶·⁹² ≈ 121, y S/N ≈ 120, es decir, unos 21 dB. Hay que subir la relación señal/ruido en unos 11 dB para duplicar la capacidad: es el coste real de pasar de un enlace lento a uno rápido, y por eso no es gratis. Verifícalo con `print(round(2**(2*log2(11)) - 1))`, que da 120.

</details>
