# El bucle de enganche de fase (PLL) y los sintetizadores

Un oscilador controlado por tensión (VCO) da una frecuencia que depende de la tensión de control, y esa tensión deriva con la temperatura, con la alimentación y con el envejecimiento. Un transmisor de 433,92 MHz con un VCO libre se va unos megahercios en cuanto cambia la temperatura de la sala. Lo que hace falta es que la frecuencia de salida quede **atada** a una referencia estable, por ejemplo un cristal de 25 kHz o de 5 kHz, y que pueda elegirse entre muchos valores. Eso es un **bucle de enganche de fase**, o PLL (*phase-locked loop*), y su uso más extendido, el **sintetizador de frecuencia**.

Este capítulo explica cómo el PLL fuerza la frecuencia de salida a ser un múltiplo entero de la referencia, por qué ese múltiplo define los canales, y qué compromiso impone el ancho del bucle entre la velocidad de cambio, el ruido y las espurias. Usa las ideas de realimentación y de filtros de *Señales y control* (capítulos 18 y 7 a 9) y de *Circuitos* (filtros RC, capítulo 14).

## El bucle

Un PLL tiene cuatro bloques que forman un lazo cerrado (figura 17-pll):

- el **detector de fase y frecuencia** (PFD) compara la fase de la referencia con la de la señal dividida y entrega un pulso cuya anchura es proporcional al error;
- la **bomba de carga** convierte esos pulsos en corriente que entra o sale de un condensador;
- el **filtro de lazo**, un filtro paso bajo, convierte la corriente en una tensión suave;
- el **VCO** cambia su frecuencia con esa tensión, y un **divisor entero** ÷N devuelve una fracción de su salida al detector.

![Diagrama de bloques de un PLL de división entera. Una referencia de 25 kilohercios entra en el detector de fase y frecuencia; de ahí sale una bomba de carga, después el filtro de lazo, y después el VCO, cuya salida va a la derecha, marcada como f_out igual a N por f_ref. Desde la salida del VCO, un divisor entero ÷N baja por debajo y vuelve a la izquierda, hasta el detector de fase, que compara su señal con la referencia.](figures/17-pll.svg "Un PLL de división entera: el divisor cierra el lazo y fuerza f_out = N · f_ref")

Imagina el bucle en equilibrio. Si la salida dividida va por delante de la referencia, el detector manda una corriente que baja la tensión de control, y el VCO se frena. Si va por detrás, la corriente sube la tensión y el VCO se acelera. Como la diferencia de fase tiene que ser cero en régimen permanente, la frecuencia dividida es exactamente la de la referencia:

$$f_{out} = N \cdot f_{ref}$$

Esa es la ecuación de todo el capítulo. La frecuencia de salida es un múltiplo entero de la referencia, y el divisor $N$ es el único control que hay que cambiar para cambiar de canal.

## Los canales y el paso

Como $N$ es entero, la frecuencia de salida se mueve en saltos de $f_{ref}$. Ese salto es el **paso de canal**, y en un sintetizador de división entera es también la resolución de la frecuencia. Para cubrir 433,92 MHz hay que elegir una referencia que divida bien esa frecuencia. Con 25 kHz no cae justo, y con 5 kHz sí:

```python
F_OBJETIVO = 433.92e6  # Hz
print(25e3, round(F_OBJETIVO / 25e3, 3))  # => 25000.0 17356.8
print(5e3, round(F_OBJETIVO / 5e3, 3))  # => 5000.0 86784.0
```

El primer resultado no es entero: con una referencia de 25 kHz no hay divisor que dé 433,92 MHz exactos, y la salida caería en 433,925 MHz (divisor 17 357) o en 433,900 MHz (divisor 17 356), con 25 kHz de error. Con 5 kHz, el divisor es 86 784, entero, y la frecuencia cae justo. ¿Por qué no usar siempre la referencia más pequeña? Porque el paso y el ancho del bucle están ligados, como verás a continuación.

## El ancho del bucle

El filtro de lazo decide cuánto tarda el PLL en fijarse en un canal nuevo y qué ruido deja pasar. Un filtro RC de primer orden, con resistencia $R$ y condensador $C$, tiene su frecuencia de corte en $f_c = 1/(2\pi RC)$:

```python
import math

R = 1e3   # Ω
C = 10e-9  # F
print(round(1 / (2 * math.pi * R * C) / 1e3, 1), "kHz")  # => 15.9 kHz
```

Con un filtro de ese orden, el ancho del bucle queda por debajo de la frecuencia de corte del filtro. Lo que decide el diseño son dos efectos opuestos:

- **Bucle ancho**: el PLL cambia de canal deprisa y sigue bien la referencia, pero deja pasar más ruido de la referencia y de la bomba de carga, y las espurias en $f_{ref}$ (pequeños picos a ±$f_{ref}$ de la portadora, causados por la fuga de la bomba de carga) están menos atenuadas.
- **Bucle estrecho**: el ruido de la referencia queda filtrado y las espurias caen, pero el cambio de canal tarda más y el bucle puede necesitar mucho tiempo para fijarse.

Esa es la razón de la regla práctica: el ancho del bucle se pone a una fracción de la referencia, de un décimo a un tercio, y si el paso es de 5 kHz, el bucle tiene que ser de unos cientos de hercios. El canal se cambia entonces en milisegundos, no en microsegundos. Para un transmisor de telemetría que cambia de canal pocas veces al día, es lo correcto; para un salto de frecuencia rápido, no.

## El ruido que el bucle multiplica

Un PLL no es un filtro perfecto del ruido. Dentro del ancho del bucle, el ruido de fase de la referencia se transfiere a la salida **multiplicado por $N$**, porque el lazo fuerza la fase dividida a seguir a la referencia. En decibelios, el aumento del ruido de fase es $20\log_{10}N$:

```python
import math

N_CANAL_25K = 17357
print(round(20 * math.log10(N_CANAL_25K), 1), "dB")  # => 84.8 dB
```

Ese número, 84,8 dB, es grande. Significa que un cristal de referencia con cierto ruido de fase, multiplicado por 17 357, sale con un ruido de fase unos 85 dB peor en la salida, dentro del ancho del bucle. Por eso los transmisores con PLL no usan cualquier referencia: el ruido del cristal y el divisor de referencia importan mucho, y el capítulo 18 trata el ruido de fase de la referencia en detalle. Fuera del ancho del bucle, en cambio, el ruido de la salida es el del propio VCO, que el bucle no puede corregir por encima de su ancho. El PLL, en suma, pone el ruido bajo del cristal dentro del ancho y el ruido bajo del VCO fuera de él.

## Cambiar de canal

Cuando cambias $N$, la tensión de control del VCO tiene que llegar a un nuevo valor, y el bucle transitorio tarda lo que tarda el filtro en asentarse. Durante ese tiempo, la salida tiene un error de frecuencia que decae, con oscilaciones si el margen de fase es pequeño. Un bucle con margen de fase de 45° a 60° se asienta con poco rebasamiento; uno de 20° oscila varias veces antes de quedarse quieto. La fórmula exacta depende del filtro, así que el diseño se hace con simulación (en *Señales y control*, capítulo 21, tienes el margen de fase y la estabilidad), pero la intuición es esta: un cambio de canal con un bucle estrecho tarda decenas de milisegundos, y un bucle ancho lo hace en unas pocas.

El bucle también puede **no** engancharse: si el cambio de frecuencia es mayor que el ancho de captura, el detector ve una diferencia de frecuencia en vez de de fase y el VCO da vueltas. Por eso los PLL tienen un detector de frecuencia además del de fase, que lleva el VCO a la zona de captura antes de que el lazo de fase tome el control.

## Sintetizadores fraccionarios

Cuando el paso de canal tiene que ser pequeño y la referencia no puede bajar sin que el bucle se vuelva lento, se usa el **PLL fraccionario**: el divisor cambia $N$ entre dos enteros a una tasa alta, de modo que la media da una fracción. Eso permite pasos de canal menores que la referencia, a costa de espurias de fraccionario que hay que filtrar. Muchos transceptores integrados usan un PLL fraccionario. Para los módulos de este libro, que usan un cristal y un PLL de división entera, la regla de los pasos vale tal cual.

## Resumen

- Un PLL fuerza $f_{out} = N \cdot f_{ref}$: la salida es un múltiplo entero de la referencia, y $N$ elige el canal.
- El paso de canal es $f_{ref}$; una referencia pequeña da pasos finos, pero obliga a un bucle más estrecho.
- El ancho del bucle se pone de un décimo a un tercio de la referencia: más ancho cambia deprisa y deja pasar más espurias; más estrecho filtra mejor y cambia despacio.
- El ruido de fase de la referencia se multiplica por $N$ dentro del bucle, $20\log_{10}N$ decibelios.
- Un cambio de canal decae con oscilaciones si el margen de fase es pequeño; un salto grande puede no engancharse sin ayuda del detector de frecuencia.
- El PLL fraccionario permite pasos menores que la referencia, a costa de espurias que hay que filtrar.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Quieres un canal de 868,30 MHz con paso de 25 kHz. ¿Qué divisor necesitas y qué frecuencia sale realmente con el divisor entero más próximo?</summary>

$N = 868{,}30 \cdot 10^6 / 25 \cdot 10^3 = 34\,732$, que es entero, así que el canal cae justo en 868,30 MHz. Compruébalo multiplicando: $34\,732 \cdot 25$ kHz $= 868{,}30$ MHz. Si el resultado no fuera entero, el error sería el resto de la división multiplicado por $f_{ref}$, y ese es el error de canal que el PLL de división entera no puede evitar.

</details>

<details class="ej" markdown="1">
<summary>2. Un diseñador quiere el mismo canal de 433,92 MHz con paso de 5 kHz, pero con un filtro de lazo que da un ancho de 2 kHz. ¿Qué problema tiene?</summary>

El ancho de 2 kHz está por encima de un tercio de la referencia de 5 kHz (unos 1,7 kHz), así que el bucle deja pasar las espurias en ±5 kHz con poca atenuación. La solución es bajar el ancho a unos 500 Hz a 1 kHz, aceptando que el cambio de canal tardará más, o usar un PLL fraccionario con una referencia mayor. Es el compromiso del capítulo: el paso fino se paga con un bucle lento o con espurias.

</details>

<details class="ej" markdown="1">
<summary>3. Un cristal de referencia tiene un ruido de fase que, en el ancho del bucle, vale −130 dBc/Hz. Si el divisor de salida es de 86 784, ¿cuánto vale el ruido de fase de la salida dentro del bucle, por encima del de la referencia?</summary>

El ruido se multiplica por $N$: en decibelios suma $20\log_{10} 86\,784 \approx 98{,}8$ dB. El ruido de la salida dentro del bucle sería $-130 + 98{,}8 \approx -31$ dBc/Hz, que es muy alto. Este es el motivo por el que los sintetizadores de paso fino necesitan referencias de muy bajo ruido, o un bucle tan estrecho que el ruido de la referencia no llegue a dentro del ancho. Es un buen argumento para bajar $N$: por eso se prefiere un paso de 25 kHz con un divisor de 17 357 cuando se puede.

</details>
