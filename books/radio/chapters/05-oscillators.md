# Osciladores: LC, cristal y ruido de fase

Un transmisor necesita una portadora, y en el capítulo 1 viste que la portadora es el vehículo de la información. Esa portadora sale de un **oscilador**: un circuito que genera una señal senoidal sin que nadie le dé una entrada. Parece magia, pero no lo es: es un amplificador al que se le devuelve una parte de su salida en fase, de modo que lo que sale se realimenta y se mantiene. El oscilador de tu reloj de cuarzo, el de la radio de tu coche y el del ordenador que lees este texto son el mismo principio con distintos componentes.

Este capítulo explica la condición de oscilación, cómo se fija la frecuencia con un circuito LC y con un cristal de cuarzo, por qué el factor de calidad Q decide lo puro que es el oscilador, y qué es el **ruido de fase**, que es la forma en que la pureza de la portadora se degrada y limita tanto los canales cercanos como la sensibilidad. Lo estudiaremos en un oscilador de juguete y con cálculos en Python.

## La condición de oscilación

Imagina un amplificador de ganancia *A* con una realimentación positiva de factor *β*: una parte de la salida vuelve a la entrada. Si multiplicamos la señal que da la vuelta completa por *A·β*, la **ganancia de lazo** del circuito, la condición para que una señal se mantenga sola es la conocida como criterio de Barkhausen:

- **|A·β| = 1**: la señal que vuelve tiene la misma amplitud que la que la produjo.
- **La fase de A·β es 0° (o un múltiplo de 360°)**: la señal que vuelve está en fase con la que se inyectó, así que se suma con ella y no se cancela.

Si la ganancia de lazo es un poco mayor que uno, la amplitud crece y arranca el oscilador; si es menor, se apaga. En la práctica se diseña con una ganancia de lazo algo mayor que uno, y una no linealidad del amplificador (por ejemplo, la saturación) limita la amplitud en el valor en el que |A·β| = 1. Esa limitación es la que da forma senoidal a la salida, y también la que introduce parte del ruido que veremos más adelante.

De aquí sale la primera conclusión práctica: el oscilador necesita **una frecuencia** en la que la fase del lazo valga cero. Ese es el papel del resonador, el elemento que elige la frecuencia.

## El circuito LC

Un circuito LC es una bobina y un condensador que intercambian energía: la energía se pasa de la capacidad (campo eléctrico) a la inductancia (campo magnético) y vuelve, a una frecuencia que se llama frecuencia de resonancia:

f₀ = 1 / (2π · √(L · C))

Es el mismo resultado que el de la carga de un condensador a través de una bobina del capítulo 16 de *Circuitos*: el circuito tiene una frecuencia natural, y lo único que hace el oscilador es reponer las pérdidas para mantenerla. Para un transmisor en 433,92 MHz, con una bobina de 10 nH, el condensador necesario es:

```python
from math import pi

f = 433.92e6  # Hz, frecuencia de la banda de referencia
L = 10e-9     # H

C = 1 / ((2 * pi * f) ** 2 * L)
print(round(C * 1e12, 2))  # => 13.45
```

Un condensador de 13,45 pF con 10 nH resuena a 433,92 MHz. En la práctica, los parásitos de la placa y del transistor se suman a ese condensador, así que el valor real se ajusta: por eso muchos osciladores de RF llevan un condensador variable (un trimmer) o un varactor, cuya capacidad cambia con una tensión.

El circuito tiene además un **factor de calidad** Q, que mide cuánta energía almacena frente a cuánta disipa en cada ciclo. Para un tanque paralelo (una bobina y un condensador en paralelo con una resistencia de pérdidas R_p), Q = R_p / (2π f₀ L). La curva de respuesta del tanque se ve en la figura: cuanto mayor es Q, más estrecha es la campana y más pura es la frecuencia que el circuito deja pasar.

![Gráfica de la respuesta de un tanque LC paralelo normalizada, con la frecuencia en el eje horizontal relativa a la de resonancia y la amplitud de la impedancia en el vertical relativa a su valor en resonancia. Dos curvas: Q = 10, campana ancha, y Q = 100, campana muy estrecha. Ambas valen 1 en la frecuencia de resonancia.](figures/05-rf-tank-resonance.svg "Cuanto mayor es Q, más estrecha y selectiva es la resonancia del tanque")

La anchura de la campana a −3 dB es f₀/Q. Con 434 MHz, un tanque de Q = 10 tiene unos 43 MHz de ancho, y uno de Q = 100, unos 4,3 MHz. Un oscilador LC típico de RF llega a un Q del orden de 100 en el tanque, porque las bobinas y los condensadores reales tienen pérdidas. Esa cifra es la que pondrá límite a la pureza de la señal.

## El cristal de cuarzo

Un cristal de cuarzo se corta en una lámina muy precisa. Tiene la propiedad piezoeléctrica: al aplicarle una tensión se deforma, y al deformarlo genera tensión. Eso lo hace equivalente, eléctricamente, a un circuito RLC en serie de muy alto Q, en paralelo con una capacidad estática de la cápsula. Ese circuito tiene dos frecuencias importantes: una de resonancia serie *fs*, donde la impedancia es mínima, y una de resonancia paralela *fp*, algo más alta, donde es máxima.

Para el oscilador, la clave es el Q del resonador. Con un modelo sencillo, en un cristal de 10 MHz con una inductancia motional de 10 mH y una resistencia de 50 Ω, el factor de calidad es:

```python
from math import pi

f = 10e6
L_m = 10e-3
R_m = 50

q = 2 * pi * f * L_m / R_m
print(round(q))  # => 12566
```

Un Q de unas 12 500 está dentro del rango que dan las fuentes para cristales: del orden de 10⁴ a 10⁵ (Microchip y CTS Corporation lo sitúan en unos 10 000 a 100 000 para el cuarzo, frente a unos 100 para un tanque LC). Ese factor de calidad, dos órdenes de magnitud por encima del del tanque LC, es la razón de que el cuarzo sea la referencia de frecuencia de casi todo el equipo digital y de radio. El precio es un rango de ajuste muy pequeño (el cristal solo puede moverse unas pocas partes por millón con la carga) y una frecuencia que depende de la temperatura, cosa que el capítulo 18 trata en detalle.

Para diseñar un oscilador con cristal hay que elegir el circuito adecuado. El de **resonancia serie** oscila a *fs* con una ganancia de lazo sencilla; el de **resonancia paralela** necesita una capacidad de carga que depende del fabricante (por ejemplo, 12 pF o 18 pF) y oscila donde el cristal se comporta como una inductancia. En ambos casos conviene usar el valor de carga que pide la hoja de datos, porque una capacidad distinta desplaza la frecuencia.

## Ruido de fase: la pureza de la portadora

Un oscilador ideal produce una sola línea en el espectro. Uno real produce una línea con «hombros»: a una distancia Δf de la portadora hay una potencia de ruido que la ensucia. Esa potencia, medida en dBc por hercio (decibelios respecto a la portadora, por hercio de ancho de banda) es el **ruido de fase** L(Δf).

La fórmula de Leeson, en su forma más simple (sin el término de ruido parpadeante de bajas frecuencias), dice que el ruido de fase depende de tres cosas: de la potencia de ruido del amplificador (su figura *F*, que ya viste en el capítulo 2), de la potencia de la señal *P_s* y del factor de calidad del resonador:

L(Δf) = 10 · log₁₀[ (2 · F · k · T / P_s) · (1 + (f₀ / (2 · Q · Δf))²) ]

El término entre paréntesis de la derecha es el que cambia con el resonador: para Δf pequeño, el ruido crece con (f₀/(2QΔf))², así que un Q mayor lo reduce en la misma proporción al cuadrado. Vamos a verlo con cuentas, a 434 MHz, con una señal de 1 mW (0 dBm), F = 2 y a 10 kHz de la portadora, comparando un tanque LC de Q = 50 con un cristal de Q = 10 000:

```python
from math import log10, pi

K = 1.380649e-23  # J/K
T = 290           # K
F = 2             # figura de ruido del amplificador, en veces
P_S = 1e-3        # W, potencia de la señal
F0 = 433.92e6     # Hz
DF = 10e3         # Hz, distancia a la portadora

def leeson(q):
    base = 2 * F * K * T / P_S
    return 10 * log10(base * (1 + (F0 / (2 * q * DF)) ** 2))

print(round(leeson(50), 1))  # => -115.2
print(round(leeson(10000), 1))  # => -160.4
```

La diferencia es de unos 45 dB (−115,2 frente a −160,4 dBc/Hz). La razón es que la relación de Q es de 200, y en el ruido el factor entra al cuadrado: 20 · log₁₀(200) ≈ 46 dB, y el término de la unidad, que suma un poco a las dos cifras, la deja en 45 dB. Esa diferencia es la que hace que una radio con referencia de cristal pueda medir un canal vecino con una señal muy débil sin que el ruido de su oscilador lo tape.

La unidad es dBc/Hz, y se mide con un analizador de espectros (capítulo 10). Fíjate en que el ruido de fase no es un ruido en la potencia total, sino una forma de ensuciar la portadora cerca de ella: la distancia a la que pesa depende del Q y de la frecuencia. Un oscilador de mala calidad no molesta en su propio canal, pero sí en el de al lado, y por eso la normativa de las bandas, en el capítulo 22, mira también las emisiones fuera de banda.

## Un oscilador de juguete: el arranque

Para ver el criterio de Barkhausen en acción, piensa en un oscilador LC con un amplificador de ganancia 3 y un tanque de Q suficientemente alto. La ganancia de lazo inicial, con el amplificador en su zona lineal, es mayor que uno, así que la oscilación arranca desde el ruido de encendido y crece hasta que la saturación del amplificador la limita. En régimen permanente, la ganancia media baja justo a uno. Un oscilador con ganancia de lazo inicial igual a uno no arranca nunca, y uno con ganancia muy grande produce una señal distorsionada, con armónicos. El ajuste fino de la ganancia es la parte difícil del diseño real.

En el capítulo 21 de *Señales y control* verás cómo un sistema realimentado se vuelve inestable justo en ese punto, y por qué la estabilidad es el mismo problema visto desde otro lado: el oscilador es un sistema realimentado que ha perdido el margen de fase.

## Resumen

- Un **oscilador** es un amplificador con realimentación positiva que cumple |A·β| ≥ 1 y fase de lazo nula: el resonador elige la frecuencia.
- Un tanque **LC** resuena a f₀ = 1/(2π√(LC)); su **Q** decide la anchura de la resonancia (f₀/Q) y del orden de 100 en una placa real.
- Un **cristal de cuarzo** tiene Q del orden de 10⁴–10⁵ y una frecuencia muy estable; su hoja de datos fija la capacidad de carga que hay que usar.
- El **ruido de fase** ensucia la portadora cerca de ella: con la fórmula de Leeson, un Q 200 veces mayor reduce el ruido a 10 kHz en unos 45 dB.
- El arranque y la amplitud se gobiernan con la ganancia de lazo: justo por encima de uno arranca; en régimen queda en uno.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un tanque para 868 MHz</summary>

Quieres un oscilador en 868 MHz con una bobina de 3,3 nH. ¿Qué capacidad hace falta? ¿Y qué anchura tiene la resonancia si el tanque tiene Q = 30?

Solución: C = 1 / ((2π · 868·10⁶)² · 3,3·10⁻⁹) ≈ 10,19 pF. La anchura a −3 dB es f₀/Q = 868 MHz / 30 ≈ 28,9 MHz. Es una campana muy ancha para una frecuencia tan alta: el oscilador será poco selectivo y su ruido llegará lejos de la portadora. Compruébalo con `print(round(1 / ((2 * pi * 868e6) ** 2 * 3.3e-9) * 1e12, 2))`, que da 10.19.

</details>

<details class="ej" markdown="1">
<summary>2. ¿Cuánto cambia el ruido si el cristal tiene Q de 1000?</summary>

Usando la función `leeson` del capítulo con Q = 1000 en lugar de 10 000, calcula el ruido de fase a 10 kHz. ¿Cuánto empeora respecto al cristal de 10 000?

Solución: el término (f₀/(2QΔf))² con Q = 1000 es (433,92·10⁶/(2·1000·10⁴))² = 21,7² ≈ 470, así que el corchete vale 471. Con Q = 10 000 era (2,17)² ≈ 4,7, y el corchete, 5,7. La diferencia es de 10 · log₁₀(471/5,7) ≈ 19 dB: el cristal de Q = 1000 es unos 19 dB peor que el de 10 000, y no los 7 que sugiere un cálculo a ojo. Compruébalo llamando a `leeson(1000)`, que da −141,2 dBc/Hz frente a −160,4 de Q = 10 000.

</details>

<details class="ej" markdown="1">
<summary>3. ¿Por qué el oscilador deja de arrancar?</summary>

Un oscilador LC tiene una ganancia de lazo inicial de 0,9 (menor que uno) a temperatura normal. Explica qué pasa al encenderlo, qué cambiaría para que arrancara y por qué no conviene tenerla muy por encima de uno.

Solución: con |A·β| = 0,9, la señal que vuelve es menor que la que la produjo, así que el ruido de encendido se amortigua y la oscilación no arranca. Para que arranque hay que subir la ganancia de lazo por encima de uno, por ejemplo a 1,2 (aumentando la ganancia del amplificador o reduciendo las pérdidas del tanque). Pero con 1,2 la amplitud crece hasta que la saturación del amplificador baja la ganancia a 1; si la ganancia inicial es muy grande, la saturación es brusca y la forma de onda se distorsiona, con armónicos. El diseño busca un margen moderado: suficiente para arrancar en todas las condiciones (temperatura, envejecimiento) y no tanto como para distorsionar.

</details>
