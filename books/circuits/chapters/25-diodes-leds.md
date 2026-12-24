# Diodos y LED

Hasta aquí todos los componentes del libro eran **lineales**: si duplicas la tensión en una resistencia, se duplica la corriente. El diodo rompe esa regla. Deja pasar la corriente en un sentido y la bloquea en el otro, y en el sentido en que conduce la corriente no crece en proporción a la tensión, sino de forma **exponencial**. Esa no linealidad permite convertir la alterna en continua, proteger un circuito de una pila puesta al revés o hacer que un LED dé luz.

En el capítulo 6 usaste el LED como una caja negra con «una tensión casi fija». Aquí verás por qué: qué pasa dentro de una unión de silicio, de dónde sale la curva del diodo y por qué los famosos «0,7 V» son una aproximación que a veces falla. Después pondrás los diodos a trabajar: rectificar, proteger contra la polaridad inversa y domar el pico de tensión de la bobina del capítulo 15. Es la última pieza antes del transistor (capítulo 26).

## Semiconductores, lo justo

El **silicio** puro conduce mal: cada átomo comparte sus cuatro electrones exteriores con cuatro vecinos, y a temperatura ambiente pocos escapan de sus enlaces. Ese «mal» se puede controlar con el **dopado**, sustituyendo uno de cada millones de átomos por otro elemento:

- Con **fósforo** (cinco electrones exteriores) sobra un electrón por átomo, libre para moverse: silicio **tipo N**.
- Con **boro** (tres) falta un electrón en un enlace. Ese **hueco** lo ocupa un electrón vecino, que deja otro hueco detrás: el hueco se mueve como una carga positiva. Silicio **tipo P**.

Lo interesante pasa al **juntarlos**: los electrones libres del lado N se difunden al lado P y rellenan huecos. Cerca de la unión queda una franja sin portadores libres, la **zona de agotamiento**, con iones fijos: positivos en el lado N, negativos en el P. Esos iones crean un campo eléctrico (capítulo 13) que frena la difusión, y se llega a un equilibrio con una **barrera de potencial** de unas décimas de voltio.

Eso es el **diodo**: una unión PN con dos terminales, el **ánodo** (P) y el **cátodo** (N, marcado con una banda en la cápsula).

![El símbolo del diodo entre dos terminales: a la izquierda el ánodo, la zona P, que es el triángulo; a la derecha el cátodo, la zona N, que es la raya, como la banda de la cápsula. Encima, una flecha hacia la derecha indica que el triángulo apunta en el sentido en que conduce la corriente.](figures/25-diode-symbol.svg "El diodo: del ánodo (P) al cátodo (N, la banda), en el sentido en que conduce")

En **polarización directa** (ánodo más positivo) la tensión externa estrecha la barrera y los portadores cruzan; en **inversa**, la barrera se ensancha y solo pasa una fuga minúscula.

!!! nota "Dónde falla la analogía hidráulica"
    Suele decirse que un diodo es una «válvula antirretorno». Sirve para el sentido de paso, pero oculta lo importante: una válvula se abre del todo con poca presión, mientras que el diodo no tiene un umbral nítido. Su corriente crece de forma continua y exponencial con la tensión, y eso explica por qué un LED necesita resistencia.

## La curva del diodo: la ecuación de Shockley

La relación entre tensión y corriente en una unión PN ideal es una **ley física**, la ecuación de Shockley:

```text
I = I_S · (e^(V / (n·V_T)) − 1)
```

- I_S es la **corriente de saturación**: diminuta (nanoamperios o menos) y muy sensible a la temperatura.
- V_T = k·T/q es la **tensión térmica**: unos 26 mV a temperatura ambiente.
- n, el **factor de idealidad**, está entre 1 y 2 en los diodos reales.

En inversa, la exponencial se hace casi cero y queda I ≈ −I_S: la fuga. En directa, el «−1» deja de importar y la corriente se multiplica por e (unas 2,72 veces) cada vez que la tensión sube n·V_T. Calculémoslo con parámetros de un modelo genérico parecido a un 1N4148, el diodo de señal más común (no son datos del fabricante):

```python
import math

k = 1.380649e-23      # constante de Boltzmann, J/K
q = 1.602176634e-19   # carga elemental, C
T = 300.15            # 27 °C, la temperatura por defecto de ngspice
VT = k * T / q
print(f"{VT * 1000:.2f} mV")  # => 25.86 mV

IS, N = 2.5e-9, 1.75  # modelo genérico aproximado de un diodo de señal

def corriente(v):
    return IS * (math.exp(v / (N * VT)) - 1)

def tension(i):
    return N * VT * math.log(i / IS + 1)

for v in (0.3, 0.5, 0.6, 0.7, 0.8):
    print(f"{v:.1f} V -> {corriente(v) * 1000:.4g} mA")
print(f"{tension(1e-3):.3f} V")  # => 0.584 V
print(f"{tension(100e-3):.3f} V")  # => 0.792 V
print(f"{N * VT * math.log(10) * 1000:.0f} mV por década")  # => 104 mV por década
```

```text
0.3 V -> 0.001887 mA
0.5 V -> 0.1568 mA
0.6 V -> 1.428 mA
0.7 V -> 13.01 mA
0.8 V -> 118.5 mA
```

Dos lecciones. Entre 0,3 y 0,8 V la corriente se multiplica por más de sesenta mil, y por debajo de unos 0,4 V el diodo «no conduce» en la práctica. Y una vez conduciendo, **cada década de corriente solo cuesta unos 100 mV**: de 1 mA a 100 mA, cien veces más corriente, la tensión pasa de 0,58 a 0,79 V.

De ahí sale la **aproximación de ingeniería** de los «0,7 V»: un diodo de silicio que conduce una corriente razonable tiene entre 0,6 y 0,8 V, y para calcular una resistencia en serie basta con suponer 0,7 V. La hoja de datos del 1N4148 de Vishay (documento 81857) garantiza como máximo 1 V a 10 mA. La aproximación falla en tres casos:

- **Corrientes muy pequeñas** (microamperios): la tensión baja a 0,3–0,5 V.
- **Corrientes grandes**: la resistencia del silicio y de los hilos añade una caída lineal. Un 1N4007 a 1 A cae hasta 1,1 V como máximo (serie 1N4001-1N4007 de Vishay General Semiconductor, documento 88503).
- **Temperatura**: con corriente constante, la tensión directa baja unos 2 mV por grado (la hoja del LED rojo WP7113ID de Kingbright da −1,9 mV/°C). Un diodo caliente conduce más con la misma tensión y se calienta más: por eso no se ponen diodos en paralelo «a pelo» para repartir corriente.

## Inversa, ruptura y el Zener

En inversa, la fuga es pequeña pero no nula: el 1N4148 garantiza como máximo 25 nA a 20 V y 25 °C, y hasta 50 µA a 150 °C. Si subes la tensión inversa lo bastante, el campo de la zona de agotamiento arranca electrones que arrancan otros en cascada: la **ruptura**. El 1N4148 aguanta 100 V de pico repetitivo (su V_RRM); por encima conduce en inversa y, si nada limita la corriente, se destruye.

Un **diodo Zener** está fabricado para trabajar en la ruptura a una tensión precisa (3,3 V, 5,1 V…), que casi no cambia aunque cambie la corriente: es una **referencia de tensión** barata. Aquí, uno de 5,1 V con 470 Ω en serie desde 9 V y una carga de 1 kΩ. En la netlist (notación del capítulo 5), el diodo lleva el nombre de su `.model`, un modelo genérico en el que `BV` es la tensión de ruptura:

```spice
Regulador con diodo Zener de 5,1 V
V1 ent 0 9
R1 ent sal 470
DZ 0 sal ZENER51
RL sal 0 1k
.model ZENER51 D(IS=1n N=1 RS=2 BV=5.1 IBV=5m)
.control
op
let iz = (v(ent) - v(sal))/470 - v(sal)/1000
print v(sal)  $ => 5,03 V ±2 %
print iz  $ => 3,26 mA ±5 %
.endc
.end
```

El Zener absorbe la corriente que la carga no usa. Si la carga pide más de los unos 8 mA que deja pasar R1, la salida cae: sirve para referencias, no como fuente de alimentación.

## El LED por dentro

En el silicio, cuando un electrón cae en un hueco, la energía que pierde se va en calor. En otros semiconductores (arseniuro de galio, nitruro de galio e indio…) sale como un **fotón**: eso es un **LED**. La energía del fotón la fija el material, y esa energía determina el color: E = h·c/λ. Un electrón que atraviesa una tensión V gana una energía q·V; en electronvoltios, coincide numéricamente con la tensión. Así que el color predice la tensión mínima de un LED:

```python
h = 6.62607015e-34   # constante de Planck, J·s
c = 299_792_458      # velocidad de la luz, m/s

def energia_ev(longitud_nm):
    return h * c / (longitud_nm * 1e-9) / q

print(f"rojo 627 nm: {energia_ev(627):.2f} eV")  # => rojo 627 nm: 1.98 eV
print(f"azul 460 nm: {energia_ev(460):.2f} eV")  # => azul 460 nm: 2.70 eV
```

Compáralo con las hojas de datos de Kingbright: el rojo WP7113ID (pico a 627 nm) tiene 1,9 V típicos y 2,3 V máximos a 10 mA; el azul WP7113QBC/D (pico a 460 nm), 3,3 V típicos y 4,0 V máximos a 20 mA. El orden es el que predice la física; el resto de la tensión del azul se pierde en resistencias internas. Los LED blancos suelen ser azules con un recubrimiento de fósforo. Dos datos más del WP7113ID: 30 mA de corriente continua máxima y solo **5 V** de tensión inversa máxima.

## Por qué un LED necesita resistencia

La curva del LED es la exponencial de cualquier diodo, desplazada a unos 1,9 V. Con una fuente de tensión «exacta», un error pequeño en la tensión es un error enorme en la corriente. Con un modelo aproximado de LED rojo (ajustado para unos 10 mA a 1,9 V, con 5 Ω de resistencia interna), barremos la fuente con `dc` de 1,9 a 1,995 V; `[0]` y `[1]` son los dos puntos del barrido:

```spice
LED rojo conectado directamente a una fuente de tension
V1 a 0 1.9
D1 a 0 LEDROJO
.model LEDROJO D(IS=3e-18 N=2 RS=5)
.control
dc V1 1.9 1.995 0.095
let i1 = -i(V1)[0]
let i2 = -i(V1)[1]
let factor = i2/i1
print i1  $ => 10,1 mA
print i2  $ => 21,4 mA
print factor  $ => 2,11
.endc
.end
```

Un 5 % más de tensión duplica la corriente. Y la tensión directa de tu LED puede estar entre 1,9 y 2,3 V según la hoja de datos, y baja al calentarse: alimentarlo con tensión fija es apostar.

La **resistencia en serie** cambia el juego: la corriente la fija sobre todo la resistencia, porque la tensión que cae en ella es grande comparada con las variaciones del LED. Lo comprobamos resolviendo por bisección la ecuación del circuito (la corriente con la que las caídas suman la tensión de la fuente, capítulo 7):

```python
IS_LED, N_LED, RS_LED = 3e-18, 2, 5   # el mismo modelo aproximado

def v_led(i):
    return N_LED * VT * math.log(i / IS_LED + 1) + i * RS_LED

def corriente_led(vfuente, r):
    bajo, alto = 0.0, vfuente / r
    for _ in range(100):
        medio = (bajo + alto) / 2
        if medio * r + v_led(medio) > vfuente:
            alto = medio
        else:
            bajo = medio
    return medio

i_a = corriente_led(5.0, 330)
i_b = corriente_led(5.25, 330)   # la fuente sube un 5 %
print(f"{i_a * 1000:.2f} mA")  # => 9.42 mA
print(f"{i_b * 1000:.2f} mA")  # => 10.15 mA
print(f"{(i_b / i_a - 1) * 100:.0f} %")  # => 8 %
```

Con resistencia, un 5 % más de tensión da un 8 % más de corriente, no un 111 %. Y la aproximación del capítulo 6, I = (5 − 1,9)/330 = 9,39 mA, queda a menos de un 1 % de la curva completa: no porque el LED tenga una tensión fija, sino porque la resistencia hace que importe poco.

## Rectificar: de alterna a continua

Un adaptador de pared de alterna (los antiguos de 9 V AC, cerrados y aislados de la red) entrega una senoide de baja tensión: 9 V eficaces son unos 12,7 V de pico (capítulo 19). Para alimentar algo de continua hay que **rectificar**.

!!! nota "Seguridad"
    Todo lo de esta sección trabaja **después** de un adaptador de baja tensión cerrado. No abras nunca un adaptador ni montes nada conectado a la red de 230 V: eso es del libro previsto *Electrónica de potencia*.

Con **un diodo** (media onda) pasan solo los semiciclos positivos. Con **cuatro diodos en puente** (onda completa), los dos semiciclos salen con el mismo signo, a costa de dos caídas de diodo en serie. Después, un **condensador de filtrado** se carga hasta el pico y alimenta la carga entre picos; lo que baja entretanto es el **rizado**. Con lo que sabes del capítulo 14: si la carga se lleva una corriente I durante un tiempo t, el condensador pierde ΔV = I·t/C, con t ≈ 1/(2f) = 10 ms en onda completa a 50 Hz (el doble en media onda).

![Esquema del rectificador en puente: el adaptador, una fuente senoidal de 9 V eficaces, está entre el borne a y el borne b. Del borne a, D1 sube a la línea de salida sal y D3 baja a la línea de 0 V, con el cátodo hacia a; del borne b, D2 sube a sal y D4 viene de 0 V. Todos los diodos apuntan hacia arriba, de 0 V hacia sal. Entre sal y 0 V, a la derecha, el condensador C1 de 1000 µF (con el + arriba) y la carga RL de 100 Ω.](figures/25-bridge-rectifier.svg "Puente de cuatro diodos, condensador de filtrado de 1000 µF y carga de 100 Ω")

Cada borne del adaptador va a la salida por un diodo (D1, D2) y a masa por otro (D3, D4): en cada semiciclo conduce un diodo de arriba y uno de abajo.

```spice
Rectificador de onda completa con filtro
V1 a b sin(0 12.73 50)
Rb b 0 10meg
D1 a sal D1N400X
D2 b sal D1N400X
D3 0 a D1N400X
D4 0 b D1N400X
C1 sal 0 1000u
RL sal 0 100
.model D1N400X D(IS=15n N=1.8 RS=0.03)
.control
tran 50u 0.5 0 50u
meas tran vmax max v(sal) from=0.4 to=0.5
meas tran vmin min v(sal) from=0.4 to=0.5
let rizado = vmax - vmin
print vmax  $ => 11,16 V
print rizado  $ => 0,87 V ±3 %
.endc
.end
```

La salida llega a unos 11,2 V, no a 12,7: se pierden dos caídas de diodo de casi 0,8 V. El rizado (0,87 V) es algo menor que la estimación (110 mA durante 10 ms con 1000 µF dan 1,1 V) porque el condensador se recarga durante parte de cada semiciclo: la estimación es pesimista, que es lo que quieres al elegir el condensador. Con media onda, la misma simulación da unos 1,95 V de rizado. Y un adaptador real da más tensión en vacío que la nominal (capítulo 24).

## Proteger contra la polaridad inversa

Un broche de 9 V al revés o una clavija cambiada matan muchos circuitos integrados. La protección más simple es **un diodo en serie** con la alimentación: al revés no conduce. El precio es su caída y la potencia que disipa: con un 1N4001 a 1 A, hasta 1,1 V y 1,1 W, y de 9 V solo llegan unos 7,9 V al circuito.

El diodo **Schottky** une un metal con silicio N, y cae menos: la serie 1N5817-1N5819 (Vishay General Semiconductor, documento 88525) garantiza como máximo 0,45–0,60 V a 1 A. A cambio fuga más en inversa (hasta 1 mA a su tensión nominal y 25 °C) y aguanta menos tensión (20–40 V en esa serie).

## El diodo de libre circulación

En el capítulo 15 viste el problema: al cortar la corriente de una bobina, v = L·di/dt intenta mantenerla y la tensión se dispara. Simulemos una bobina de relé de 5 V con valores representativos (70 Ω y 20 mH; mide los de tu relé), un interruptor que se abre a los 10 ms y la capacidad parásita del montaje (100 pF), lo único que limita el pico. `S1` es un interruptor controlado por la tensión de `ctl`:

![Esquema: de +5 V baja la bobina del relé, dibujada dentro de un recuadro discontinuo como L1 de 20 mH en serie con RL de 70 Ω, hasta el nodo sw. Del nodo sw bajan a 0 V el interruptor S1, que se abre a los 10 ms, y en paralelo la capacidad parásita Cp de 100 pF. En discontinuo y en azul, solo en la segunda simulación, el diodo D1 va de sw a +5 V con el cátodo a +5 V, en paralelo con la bobina.](figures/25-flyback-diode.svg "La bobina del relé, el interruptor S1 y, en la segunda simulación, el diodo D1 de libre circulación")

```spice
Bobina de rele sin diodo de libre circulacion
V1 vcc 0 5
L1 vcc m 20m
RL m sw 70
Cp sw 0 100p
S1 sw 0 ctl 0 INTERRUPTOR
Vctl ctl 0 pulse(5 0 10m 1u 1u 1 2)
.model INTERRUPTOR SW(VT=2.5 VH=0.1 RON=0.1 ROFF=1G)
.control
tran 1n 10.2m 9.9m 1n
meas tran pico max v(sw)
print pico  $ => 1009 V ±5 %
.endc
.end
```

Mil voltios; en la realidad salta una chispa o rompe el transistor antes. El orden de magnitud cuadra con la energía: los ½·L·I² de la bobina (capítulo 15) pasan a la pequeña capacidad, ½·C·V², y V = I·√(L/C) = 0,071 · √(0,02 / 10⁻¹⁰) ≈ 1000 V.

La solución es un diodo **en paralelo con la bobina, en inversa** respecto a la alimentación (cátodo al positivo). Con el interruptor cerrado, el diodo está en inversa. Al abrir, la tensión de `sw` sube y, en cuanto supera la alimentación en una caída de diodo, este conduce: la corriente **circula libremente** por el lazo bobina-diodo hasta extinguirse en el devanado:

```spice
Bobina de rele con diodo de libre circulacion
V1 vcc 0 5
L1 vcc m 20m
RL m sw 70
Cp sw 0 100p
D1 sw vcc D1N4148G
S1 sw 0 ctl 0 INTERRUPTOR
Vctl ctl 0 pulse(5 0 10m 1u 1u 1 2)
.model INTERRUPTOR SW(VT=2.5 VH=0.1 RON=0.1 ROFF=1G)
.model D1N4148G D(IS=2.5n N=1.75 RS=0.5)
.control
tran 1n 10.2m 9.9m 1n
meas tran pico max v(sw)
print pico  $ => 5,82 V ±2 %
.endc
.end
```

De 1000 V a 5,8 V: la alimentación más una caída de diodo. El precio es que la corriente se extingue con la constante de tiempo L/R ≈ 0,29 ms en lugar de cortarse de golpe, y el relé tarda algo más en soltar. Para un relé o un motor de juguete, un 1N4148 (o un 1N4001 si la corriente pasa de los 150 mA medios del 1N4148) basta.

## En la mesa

Vas a medir la curva I–V de un LED rojo con una pila de 9 V, tres resistencias (10 kΩ, 2,2 kΩ y 470 Ω) y el multímetro.

![Esquema: de +9 V baja una resistencia R y después un LED con el ánodo arriba (la pata larga) y el cátodo a 0 V.](figures/25-led-curve-bench.svg "La práctica: una resistencia R y el LED entre +9 V y 0 V")

Para cada resistencia, mide la tensión en el LED y en la resistencia, y calcula la corriente como V_R/R con el valor **medido** de R (más preciso que intercalar el amperímetro, que añade su propia caída: capítulo 7). Con 470 Ω la corriente ronda los 15 mA, por debajo de los 30 mA máximos. Esto da la simulación con el modelo aproximado y 9,0 V:

```spice
Curva I-V de un LED rojo con varias resistencias
V1 a 0 9
R1 a k 10k
D1 k 0 LEDROJO
.model LEDROJO D(IS=3e-18 N=2 RS=5)
.control
op
print v(k)  $ => 1,717 V
print (9 - v(k))/10k  $ => 0,728 mA
alter R1 2.2k
op
print v(k)  $ => 1,807 V
alter R1 470
op
print v(k)  $ => 1,945 V
print (9 - v(k))/470  $ => 15,0 mA
.endc
.end
```

Qué esperar de verdad: corrientes a menos de un 5–10 % de la simulación si usas la tensión real de tu pila, medida con el circuito conectado (capítulo 2). La tensión del LED depende del ejemplar (de 1,9 a 2,3 V a 10 mA según la hoja de datos): la tuya puede quedar hasta unos 0,3 V por encima. Lo que **sí** debe salir igual es la forma: con veinte veces más corriente (de 0,73 a 15 mA), la tensión del LED solo sube unos 0,23 V. Dibuja corriente frente a tensión: es la exponencial de Shockley con tus propios números.

## Avería

Montas la linterna del capítulo 6: pila de 9 V, 470 Ω y un LED. No luce. Mides: la pila da 9,2 V; en la resistencia, 0 V; en el LED, 9,2 V. Con el multímetro en **prueba de diodo** (inyecta una corriente pequeña, cerca de 1 mA, y muestra la tensión), el LED fuera del circuito marca «OL» con la punta roja en la pata larga, y también al revés.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Si en la resistencia hay 0 V, por ella no pasa corriente (I = 0/470). Toda la tensión está en el LED: se comporta como un circuito abierto. O está **al revés** o está **abierto** (quemado).

La prueba de diodo los distingue. Un LED rojo sano, con la punta roja en el ánodo, muestra su tensión directa con la poca corriente del multímetro (unos 1,6–1,8 V, a menudo con un brillo tenue), y al revés marca «OL». «OL» en los dos sentidos significa unión abierta: LED muerto. (Algunos multímetros dan menos de 3 V en la prueba de diodo y no encienden un LED azul o blanco; mira en el manual la tensión de la tuya antes de condenar uno.)

¿Por qué murió? Lo típico es haberlo conectado alguna vez sin resistencia: con la curva exponencial, la corriente solo la limitan las resistencias internas de la pila y del LED, cientos de miliamperios, y la unión se funde. La otra causa es ponerlo al revés con más de 5 V (su tensión inversa máxima). La resistencia va siempre, y un LED no protege contra la polaridad inversa.
</details>

## Resumen

- Una unión PN forma una barrera que deja pasar la corriente en un solo sentido: es el diodo.
- La ecuación de Shockley es exponencial: cada década de corriente cuesta unos 100 mV. Los «0,7 V» son una aproximación que falla con corrientes muy pequeñas, muy grandes y con la temperatura (unos −2 mV/°C).
- En inversa solo hay fuga hasta la ruptura. El Zener trabaja en ruptura como referencia, con una resistencia en serie.
- El color de un LED fija la energía de sus fotones y su tensión directa mínima (rojo ~1,9 V, azul ~3,3 V según las hojas de datos).
- Con tensión fija, un 5 % más puede duplicar la corriente de un LED; con resistencia en serie, apenas la cambia.
- Puente de diodos y condensador: continua con rizado ΔV ≈ I/(2·f·C). Un diodo en serie protege contra la polaridad inversa; el Schottky cae menos pero fuga más.
- El diodo de libre circulación (cátodo al positivo, en paralelo con la bobina) convierte un pico de cientos de voltios en una caída de diodo sobre la alimentación.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un diodo conduce 2 mA con 0,60 V y su n·V<sub>T</sub> vale unos 45 mV. ¿Qué tensión tendrá a 20 mA y a 200 mA? ¿Por qué la segunda será mayor en la práctica?</summary>

Cada década añade n·V_T·ln 10 ≈ 0,045 · 2,303 ≈ 0,104 V: unos 0,70 V a 20 mA y 0,81 V a 200 mA.

A 200 mA, la resistencia del silicio y de los hilos deja de ser despreciable: con solo 0,5 Ω añade 0,1 V. El calentamiento tira al revés (−2 mV/°C), pero a corrientes altas suele ganar la resistencia.
</details>

<details class="ej" markdown="1">
<summary>2. Quieres encender un LED azul WP7113QBC/D a unos 10 mA con un USB de 5 V. Calcula la resistencia y elige un valor E12. ¿Qué pasa si tu LED es de los que tienen 4,0 V?</summary>

Con la tensión típica (3,3 V): R = (5 − 3,3)/0,010 = 170 Ω. El valor E12 inmediatamente superior es 180 Ω, que da (5 − 3,3)/180 ≈ 9,4 mA; en la resistencia se disipan 1,7 · 0,0094 ≈ 16 mW, nada para una de 1/4 W.

Con un LED de 4,0 V, la corriente baja a (5 − 4)/180 ≈ 5,6 mA: luce menos, sin peligro. Con una alimentación cercana a la tensión del LED, su tolerancia pesa mucho; con 9 V y 560 Ω, la misma diferencia de 0,7 V cambiaría la corriente solo un 13 %.
</details>

<details class="ej" markdown="1">
<summary>3. Un relé de 5 V gobernado por un transistor se lleva por delante el transistor cada pocas semanas. En paralelo con la bobina hay un 1N4148, pero con la banda (cátodo) hacia el lado del transistor. ¿Qué pasa?</summary>

El diodo está al revés: cuando el transistor conduce, queda **en directa** entre +5 V y el colector (casi 0 V), un cortocircuito a través de una unión. Lo normal es que el diodo se funda y quede abierto; desde entonces el circuito «funciona» sin protección, y cada corte lanza el pico de la bobina (cientos de voltios en la simulación) contra un transistor que, si es un 2N2222A, aguanta 40 V entre colector y emisor. Se degrada con cada pico hasta morir.

Hay que poner el diodo con el cátodo a +5 V, para que en funcionamiento normal esté en inversa, y cambiarlo: compruébalo con la prueba de diodo, porque probablemente esté dañado.
</details>
