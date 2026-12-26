# Medir dentro del circuito

Desoldar un componente para medirlo es la medida más cara del capítulo 12: calienta los pads, arriesga la placa y, si el componente estaba bien, hay que volver a soldarlo. Por eso casi todo se mide **en la placa**, con el componente en su sitio. El problema es que en la placa ningún componente está solo: tiene en paralelo otras resistencias, uniones PN de diodos y de chips, condensadores. El polímetro no lo sabe y da un número que es correcto para el circuito entero y engañoso para la pieza que te interesa.

Este capítulo trata de leer bien esos números. Verás por qué el óhmetro marca menos de lo que vale una resistencia en placa (nunca más) y por qué la lectura cambia al invertir las puntas; qué hace de verdad el modo diodo y cómo identifica un transistor sin desoldarlo; cómo convertir una placa buena en el instrumento de referencia más fiable que tienes; y cómo un trazador de curvas, con un generador y un osciloscopio, dibuja la **firma** de cada componente y la de cada avería. Los ejemplos son de la placa del ATmega328P de *Diseño de placas*, y los números salen de simulaciones con los modelos de *Electrónica analógica*.

## Lo que engaña al medir en placa

### Lo que hay en paralelo

Un óhmetro mide inyectando una corriente pequeña y leyendo la tensión que aparece entre sus puntas. Si entre esas dos puntas hay otro camino además de la resistencia que quieres medir, parte de la corriente se va por él, la tensión es menor y la lectura también. De ahí la primera regla: **en placa, una resistencia se lee igual o menor que su valor, nunca mayor**. Si lees más, la resistencia está mal (abierta, o de otro valor) o la punta no hace buen contacto.

El camino en paralelo no tiene por qué ser una resistencia. En la placa del ATmega, R3 (10 kΩ) va de +5 V a RESET, y en paralelo con ella está D1, el 1N4148 que recorta los picos de RESET por encima de VCC, con el ánodo en RESET y el cátodo en +5 V (capítulo 15 de *Diseño de placas*). Un diodo no conduce con cualquier tensión: lo hace si está en directa y si la tensión del óhmetro llega a polarizarlo. Para verlo, un óhmetro simplificado: una fuente de 2 V en vacío con 10 kΩ en serie, que convierte la tensión que lee en ohmios (con 10 kΩ en las puntas lee 1 V; los óhmetros reales usan corrientes de prueba distintas según la escala, pero el efecto es el mismo). Los modelos de *Electrónica analógica*, idénticos a los de aquel libro:

```spice
* archivo: modelos.lib
* Modelos del libro: aproximados, ajustados a valores típicos de las hojas de datos.
.model D1N4148 D(IS=1.2n N=1.75 RS=0.6 CJO=4p VJ=0.6 M=0.4 TT=6n BV=100 IBV=100n)
.model DZ5V1 D(IS=1n N=1.8 RS=1 CJO=200p VJ=0.75 M=0.33 BV=5.1 IBV=5m NBV=1.5)
.model DLEDR D(IS=1e-19 N=1.9 RS=8 CJO=20p)
.model Q2N3904 NPN(IS=10f BF=250 VAF=100 IKF=80m ISE=20f NE=1.5 BR=1 RB=10 RC=1 RE=0.2
+ CJE=4.5p CJC=3.5p TF=300p TR=200n)
.model Q2N3906 PNP(IS=10f BF=200 VAF=60 IKF=80m ISE=20f NE=1.5 BR=1 RB=10 RC=1 RE=0.2
+ CJE=6p CJC=4.5p TF=400p TR=200n)
.model MBS170 NMOS(LEVEL=1 VTO=2.1 KP=0.07 LAMBDA=0.01 RD=0.1 RS=0.1 CGSO=200n CGDO=40n CBD=20p)
.model DCLAMP D(IS=1e-15 N=0.01)
* Operacional genérico: entradas inp inn, alimentación vcc vee, salida out.
.subckt OPAMP inp inn vcc vee out params: avol=100k gbw=1meg sr=0.5meg fp2=2meg vos=0 ib=0
+ rin=10meg rout=50 vhi=0.05 vlo=0.05 iq=0.5m
.param cc=1n gm={6.283185307*gbw*cc} imax={sr*cc} ro1={avol/gm}
Rin inp inn {rin}
Iinp inp 0 {ib}
Iinn inn 0 {ib}
Iq vcc vee {iq}
Bmid mid 0 V=(v(vcc)+v(vee))/2
Bg mid n1 I={imax}*tanh({gm}*(v(inp)-v(inn)+{vos})/{imax})
C1 n1 mid {cc}
R1 n1 mid {ro1}
Bhi rh 0 V=v(vcc)-{vhi}
Blo rl 0 V=v(vee)+{vlo}
Dh n1 rh DCLAMP
Dl rl n1 DCLAMP
E2 n2a 0 n1 0 1
R2 n2a n2 1k
C2 n2 0 {1/(6.283185307*1k*fp2)}
Eo no 0 n2 0 1
Ro no out {rout}
.ends OPAMP
* Valores típicos de las hojas de datos (un amplificador del encapsulado doble).
.subckt LM358 inp inn vcc vee out
X1 inp inn vcc vee out OPAMP avol=100k gbw=0.7meg sr=0.3meg fp2=1.4meg vos=3m ib=-20n
+ vhi=1.5 vlo=0.005 iq=0.35m
.ends LM358
.subckt MCP6002 inp inn vcc vee out
X1 inp inn vcc vee out OPAMP avol=400k gbw=1meg sr=0.6meg fp2=2meg vos=0 ib=1p
+ vhi=0.025 vlo=0.025 iq=0.1m
.ends MCP6002
```

Tres medidas de R3 en la placa: con la punta roja (la positiva) en RESET, con la roja en +5 V, y con un óhmetro de baja tensión, de solo 0,2 V en vacío:

```spice
Óhmetro simplificado sobre R3 (10 kohm) con D1 en paralelo
.include modelos.lib
* a) roja en RESET (nudo ra), negra en +5 V (masa de la simulación): D1 en directa
Va ma 0 2
Ria ma ra 10k
R3a ra 0 10k
D1a ra 0 D1N4148
* b) roja en +5 V, negra en RESET: D1 en inversa
Vb mb 0 2
Rib mb rb 10k
R3b rb 0 10k
D1b 0 rb D1N4148
* c) óhmetro de baja tensión, 0,2 V en vacío, roja en RESET
Vc mc 0 0.2
Ric mc rc 10k
R3c rc 0 10k
D1c rc 0 D1N4148
.control
op
let lectura_a = 10k*v(ra)/(2-v(ra))
let lectura_b = 10k*v(rb)/(2-v(rb))
let lectura_c = 10k*v(rc)/(0.2-v(rc))
print lectura_a  $ => 3,44 kΩ ±2 %
print v(ra)  $ => 0,512 V ±2 %
print lectura_b  $ => 10,0 kΩ
print lectura_c  $ => 9,99 kΩ
.endc
.end
```

Con la roja en RESET, D1 queda en directa, conduce en cuanto la tensión llega a medio voltio y el óhmetro lee 3,44 kΩ: un 66 % menos de lo que vale R3, que está perfectamente. Al invertir las puntas, D1 queda en inversa y la lectura es la buena, 10,0 kΩ. Y con un óhmetro de baja tensión, el diodo no llega a conducir con ninguna polaridad. La cuenta con la ecuación de Shockley del mismo modelo enseña por qué:

```python
import math

I_S, N, V_T = 1.2e-9, 1.75, 0.02585          # el D1N4148 de modelos.lib

def r_equivalente(v):
    """Resistencia que «ve» el óhmetro en el diodo a la tensión v."""
    return v / (I_S * (math.exp(v / (N * V_T)) - 1))

for v in (0.2, 0.3, 0.5):
    print(f"{v} V: {r_equivalente(v) / 1e3:.0f} kΩ")
```

```text
0.2 V: 2028 kΩ
0.3 V: 330 kΩ
0.5 V: 7 kΩ
```

Con 0,2 V el diodo es una resistencia de 2 MΩ, que no molesta a una de 10 kΩ; con 0,5 V es de 7 kΩ, del mismo orden que R3. Por eso muchos polímetros tienen una escala de ohmios de baja tensión, que mide por debajo de lo que polariza una unión de silicio. Si el tuyo no la tiene, el truco es el de la simulación: **medir con las dos polaridades**. Si las dos lecturas coinciden, no hay uniones en paralelo que estorben; si no coinciden, la mayor es la más cercana al valor real.

### Los condensadores

El segundo engaño es el tiempo. Un condensador en paralelo con lo que mides empieza descargado, se comporta como un cortocircuito y se va cargando con la corriente del óhmetro: la lectura empieza baja y sube. El capítulo 24 de *Diseño de placas* lo calculó para los 11,4 µF entre +5 V y masa de esta placa: segundos hasta que la lectura se estabiliza. No es una avería, pero hay que esperar a que la lectura se quede quieta antes de apuntarla, o medir con las dos polaridades sabiendo que la segunda vez el condensador empieza cargado al revés.

El caso peligroso es el contrario: un condensador **cargado** de antes. Un electrolítico de una fuente que se apagó hace un rato puede guardar varios voltios, y el óhmetro, que espera medir una tensión que él mismo genera, da un número sin sentido o, en el peor caso, se daña. Antes de medir resistencias, mide **tensión** entre los mismos puntos: si no es cero, descarga a través de una resistencia (capítulo 13).

## La prueba de diodo

El modo diodo del polímetro hace una cosa sencilla: inyecta una corriente del orden de un miliamperio, con una tensión en vacío de unos pocos voltios (las cifras exactas dependen del aparato), y **muestra la tensión** entre las puntas. Con un diodo en directa, su caída a esa corriente; en inversa, o con las puntas al aire, la tensión en vacío, que el polímetro muestra como «OL». Es una medida mucho más útil en placa que los ohmios, por dos razones: dice directamente si una unión PN está sana (una caída de 0,5 a 0,7 V en silicio) y no la engañan las resistencias en paralelo de valor medio, porque con un miliamperio una de 10 kΩ solo se lleva 60 µA.

Con una prueba de diodo simplificada (3 V en vacío y 2,4 kΩ, alrededor de 1 mA con una caída de diodo), lo que leería cada componente:

```spice
Prueba de diodo simplificada: 3 V en vacío y 2,4 kohm, alrededor de 1 mA
.include modelos.lib
* 1N4148, LED rojo y zener de 5,1 V en directa
V1 m1 0 3
R1 m1 a1 2.4k
D1 a1 0 D1N4148
V2 m2 0 3
R2 m2 a2 2.4k
D2 a2 0 DLEDR
V3 m3 0 3
R3 m3 a3 2.4k
D3 a3 0 DZ5V1
* el zener en inversa: 3 V no llegan a su ruptura
V4 m4 0 3
R4 m4 a4 2.4k
D4 0 a4 DZ5V1
* 2N3904: base-emisor, base-colector y colector-emisor con la base al aire
V5 m5 0 3
R5 m5 b5 2.4k
Q5 c5 b5 0 Q2N3904
V6 m6 0 3
R6 m6 b6 2.4k
Q6 0 b6 e6 Q2N3904
V7 m7 0 3
R7 m7 c7 2.4k
Q7 c7 b7 0 Q2N3904
* el 1N4148 en placa, con 10 kohm y con 1 kohm en paralelo
V8 m8 0 3
R8 m8 a8 2.4k
D8 a8 0 D1N4148
Rp8 a8 0 10k
V9 m9 0 3
R9 m9 a9 2.4k
D9 a9 0 D1N4148
Rp9 a9 0 1k
.control
op
print v(a1)  $ => 0,617 V
print v(a2)  $ => 1,78 V
print v(a3)  $ => 0,643 V
print v(a4)  $ => 3,00 V
print v(b5)  $ => 0,682 V
print v(b6)  $ => 0,665 V
print v(c7)  $ => 3,00 V
print v(a8)  $ => 0,614 V
print v(a9)  $ => 0,579 V
.endc
.end
```

Lo que enseña la tabla de resultados:

| Componente y puntas (roja → negra) | Lectura | Qué significa |
|---|---|---|
| 1N4148, ánodo → cátodo | 0,62 V | unión de silicio sana |
| LED rojo, ánodo → cátodo | 1,78 V | caída de un LED rojo; puede encenderse un poco |
| Zener de 5,1 V en directa | 0,64 V | en directa, un zener es un diodo más |
| Zener de 5,1 V en inversa | OL | la tensión del polímetro no llega a su ruptura |
| 2N3904, base → emisor | 0,68 V | unión B-E |
| 2N3904, base → colector | 0,67 V | unión B-C, algo menor que la B-E |
| 2N3904, colector → emisor | OL | sin base, no conduce en ningún sentido |
| 1N4148 con 10 kΩ en paralelo | 0,61 V | casi igual: la prueba de diodo apenas se entera |
| 1N4148 con 1 kΩ en paralelo | 0,58 V | ya se nota: una resistencia baja en paralelo engaña |

Dos consecuencias para la mesa. Un zener no se distingue de un diodo normal con el modo diodo; hace falta una tensión mayor (el trazador de curvas de más abajo). Y un transistor bipolar se identifica sin desoldarlo: si desde una pata hacia las otras dos hay una caída de diodo y en sentido contrario nada, esa pata es la base de un NPN (de un PNP, si las caídas aparecen con la negra en ella); la unión con la caída algo mayor es la del emisor; entre colector y emisor, OL en los dos sentidos. Un transistor con una caída de 0 V en alguna pareja está en corto; uno con OL en todas, abierto. Un MOSFET de potencia muestra, en cambio, una sola caída de diodo, la de su diodo de cuerpo (de fuente a drenador en uno de canal N), y nada entre puerta y las demás patas.

### La placa entera en modo diodo

El modo diodo también se usa sobre una placa entera sin alimentar, con las puntas **al revés**: la roja en masa y la negra en un pin. Casi todos los pines de un chip CMOS tienen un diodo de protección hacia masa (y otro hacia VCC), así que en esa posición el polímetro ve una caída de diodo. La hoja de datos del ATmega328P no da sus valores, así que no hay un número absoluto que esperar; pero hay algo mejor: todos los pines del mismo tipo deberían leer **lo mismo**, y una placa buena debería leer lo mismo que la sospechosa. Un pin que lee 0 V tiene su diodo en corto (el pin está dañado, a menudo por una sobretensión o una descarga); uno que lee OL tiene el pin abierto (la soldadura de esa patilla, o el pin quemado por dentro). Es la base de la sección siguiente.

## Comparar con una placa buena

El valor absoluto de una lectura en placa es difícil de predecir: depende del polímetro, de los diodos internos que la hoja de datos no documenta y de lo que haya en paralelo. La **diferencia** entre dos placas iguales, en cambio, se interpreta sola. Una placa que funciona es el instrumento de referencia más preciso para diagnosticar su gemela averiada: misma red, mismos componentes, misma medida. Es la idea de los equipos de prueba de producción (capítulo 25 de *Diseño de placas*) llevada a la mesa.

¿Cuánto tiene que diferir una lectura para que la diferencia importe? Las placas buenas tampoco leen todas igual: los componentes tienen tolerancias (capítulo 6) y los polímetros, su ruido. La pregunta es estadística: si la lectura sospechosa está mucho más lejos de la media que la dispersión entre placas buenas, es significativa. Con unas lecturas **de muestra**, generadas con `random` y una semilla fija (en modo diodo, con la roja en masa, en cinco pines de seis placas buenas y de la sospechosa):

```python
import random
import statistics

random.seed(15)
PINES = ["PB0", "PB1", "PB5", "PC0", "PD2"]
nominal = {"PB0": 0.585, "PB1": 0.583, "PB5": 0.584, "PC0": 0.590, "PD2": 0.586}
buenas = [{p: round(random.gauss(nominal[p], 0.004), 3) for p in PINES} for _ in range(6)]
sospechosa = {"PB0": 0.584, "PB1": 0.581, "PB5": 0.312, "PC0": 0.592, "PD2": 0.588}

for pin in PINES:
    valores = [placa[pin] for placa in buenas]
    media, sigma = statistics.mean(valores), statistics.stdev(valores)
    z = (sospechosa[pin] - media) / sigma
    marca = "  <-- mirar" if abs(z) > 4 else ""
    print(f"{pin}: buenas {media:.3f} ± {sigma:.3f} V, sospechosa {sospechosa[pin]:.3f} V, "
          f"z = {z:.1f}{marca}")
```

```text
PB0: buenas 0.587 ± 0.002 V, sospechosa 0.584 V, z = -1.5
PB1: buenas 0.584 ± 0.003 V, sospechosa 0.581 V, z = -1.0
PB5: buenas 0.582 ± 0.003 V, sospechosa 0.312 V, z = -102.4  <-- mirar
PC0: buenas 0.590 ± 0.006 V, sospechosa 0.592 V, z = 0.3
PD2: buenas 0.583 ± 0.005 V, sospechosa 0.588 V, z = 1.0
```

`z` es cuántas desviaciones típicas se aparta la sospechosa de la media de las buenas. Cuatro pines están dentro del ruido; PB5, a más de cien desviaciones, no lo está, y su lectura de 0,31 V dice además algo concreto: en paralelo con el diodo de protección hay otro camino que conduce. Con seis placas la desviación típica es una estimación tosca (capítulo 2), por eso el umbral es generoso; con una sola placa buena no hay desviación típica que calcular, y lo que se compara es «igual» frente a «muy distinto», que en la práctica basta casi siempre.

En la placa del ATmega, PB5 es también SCK del conector ISP y lleva el LED D2 con su resistencia R5 de 1 kΩ. Antes de culpar al chip, el ciclo del capítulo 12 pide las hipótesis que explican ese 0,31 V: el pin dañado (su diodo interno con una fuga), el LED (que en modo diodo con la roja en masa está en inversa y no debería conducir) en corto, o un puente de estaño entre PB5 y una patilla vecina. La lupa primero; después, la firma V-I del pin, que distingue entre ellas.

## Curvas V-I: la firma de cada componente

La prueba de diodo da un solo punto de la curva corriente-tensión: la tensión a 1 mA. El trazador del capítulo 7 de *Electrónica analógica* sacaba la curva entera punto a punto, con un potenciómetro y el polímetro. Para diagnosticar hace falta algo más rápido: la curva **entera, en tiempo real** y en las dos polaridades. Eso es un **trazador de firmas** (o análisis de firmas V-I): una senoidal de unos pocos voltios a través de una resistencia en serie, aplicada entre dos puntos de la placa **sin alimentar**, y el osciloscopio en modo XY dibujando la corriente frente a la tensión.

Con un generador de funciones (cuya salida va referida a masa, como la del osciloscopio) el montaje más cómodo es este: el generador, a 10 V de pico y 100 Hz, a través de 1 kΩ al punto de medida; el componente o el par de puntos de la placa entre ese punto y una resistencia de medida de 10 Ω a masa. El canal X mide la tensión del punto (la del componente más la de los 10 Ω, que con 10 mA como máximo son 0,1 V y apenas se notan) y el canal Y, la de la resistencia de 10 Ω, que es la corriente: 10 mV por miliamperio. La resistencia de 1 kΩ limita la corriente a 10 mA, que no daña ningún componente de señal y no basta para encender nada de forma apreciable en una placa apagada.

![Esquema del trazador de firmas. Un generador de funciones con 10 V de pico a 100 Hz, referido a masa, alimenta a través de una resistencia Rs de 1 kΩ el punto A. Entre A y el punto K está el componente que se prueba (el DUT, o dos puntos de una placa sin alimentar). De K, una resistencia de medida Rm de 10 Ω va a masa. El canal X del osciloscopio mide la tensión de A respecto a masa y el canal Y la de K respecto a masa, que es la corriente por Rm, a razón de 10 mV por miliamperio. El osciloscopio está en modo XY.](figures/15-signature-tracer.svg "El trazador de firmas: un generador, dos resistencias y el osciloscopio en modo XY")

Cada componente dibuja una figura propia, y cada avería cambia la figura de una manera reconocible. La simulación del trazador con varios componentes, sanos y averiados:

```spice
Trazador de firmas: 10 V de pico a 100 Hz, 1 kohm en serie, 10 ohm de medida
.include modelos.lib
.subckt TRAZADOR a k
V1 g 0 sin(0 10 100)
Rs g a 1k
Rm k 0 10
.ends
* resistencia de 1 kohm, 1N4148, zener de 5,1 V, LED rojo
X1 a1 k1 TRAZADOR
R1 a1 k1 1k
X2 a2 k2 TRAZADOR
D2 a2 k2 D1N4148
X3 a3 k3 TRAZADOR
D3 a3 k3 DZ5V1
X4 a4 k4 TRAZADOR
D4 a4 k4 DLEDR
* un 1N4148 con una fuga de 2 kohm y un condensador de 1 uF
X5 a5 k5 TRAZADOR
D5 a5 k5 D1N4148
R5 a5 k5 2k
X6 a6 k6 TRAZADOR
C6 a6 k6 1u
.control
tran 10u 20m 10m 10u
meas tran r_max max v(a1) from=10m to=20m
meas tran d_max max v(a2) from=10m to=20m
meas tran d_min min v(a2) from=10m to=20m
meas tran z_min min v(a3) from=10m to=20m
meas tran led_max max v(a4) from=10m to=20m
meas tran fuga_min min v(a5) from=10m to=20m
meas tran c_max max v(a6) from=10m to=20m
meas tran ic_max max v(k6) from=10m to=20m
let ic = ic_max/10
print r_max  $ => 5,02 V
print d_max  $ => 0,815 V
print d_min  $ => -10,0 V
print z_min  $ => -5,15 V
print led_max  $ => 2,06 V
print fuga_min  $ => -6,68 V
print c_max  $ => 8,44 V
print ic  $ => 5,31 mA
.endc
.end
```

La resistencia de 1 kΩ es una recta que llega a 5 V (la mitad de los 10 V, repartidos con la de 1 kΩ del trazador). El 1N4148 es un codo: en directa no pasa de 0,82 V, aunque la corriente suba a 9 mA; en inversa se lleva los −10 V enteros sin conducir. El zener tiene dos codos, a +0,85 V y a −5,15 V: aquí sí se distingue de un diodo normal. El LED dobla en 2,06 V. Un diodo con una fuga de 2 kΩ ya no llega a −10 V en inversa: la fuga es una recta inclinada que se suma a la curva, y la tensión inversa se queda en −6,7 V. El condensador de 1 µF dibuja una **elipse**: su corriente está adelantada un cuarto de periodo respecto a su tensión, así que cuando la tensión es máxima (8,44 V) la corriente es cero y viceversa (5,3 mA de pico).

![Ocho pequeñas gráficas de corriente (eje vertical, de −10 a 10 mA) frente a tensión (eje horizontal, de −10 a 10 V), en dos filas de cuatro: las firmas V-I con el trazador de 10 V de pico y 1 kΩ. Primera fila: resistencia de 1 kΩ, una recta inclinada que pasa por el origen y llega a 5 V y 5 mA; diodo 1N4148, una línea horizontal sobre el eje en inversa hasta −10 V y un codo vertical en unos 0,7 V en directa; zener de 5,1 V, con un codo en directa a unos 0,8 V y otro en inversa a −5,1 V; LED rojo, con el codo en directa a unos 1,9 V. Segunda fila: condensador de 1 µF, una elipse centrada en el origen; diodo con una fuga de 2 kΩ, cuya parte inversa ya no es horizontal sino una recta inclinada; circuito abierto, una línea horizontal sobre el eje de −10 a 10 V; cortocircuito, una línea vertical sobre el eje de corriente, de −10 a 10 mA.](figures/15-vi-signatures.svg "Firmas V-I con el trazador: cada componente y cada avería dibuja una figura propia")

En placa, la firma entre dos puntos es la suma de todo lo que hay entre ellos, y por eso tampoco tiene un valor «correcto» absoluto. Pero es la herramienta perfecta para **comparar con la placa buena**: se mide el mismo par de puntos en las dos placas, con el mismo trazador, y se superponen las figuras (muchos osciloscopios guardan una traza de referencia). Una firma de diodo que en la placa sospechosa se ha inclinado es una fuga; una que se ha convertido en una recta casi vertical, un corto; una que se ha quedado plana, una abertura. Y como el trazador limita la corriente a 10 mA y la placa está apagada, se puede pasar por todos los pines de un chip sin riesgo.

Volviendo a PB5: en la placa buena, su firma respecto a masa es la de los diodos de protección del pin (más el LED, que conduce en un sentido con su resistencia de 1 kΩ en serie); en la sospechosa, si el pin está dañado, aparece una recta de pocos cientos de ohmios superpuesta: la avería del apartado siguiente.

## En la mesa

Necesitas la placa del ATmega328P de *Diseño de placas* (o el ATmega en placa de prototipos de *Electrónica digital*, con el LED en PB5 y su *pull-up* de reset), y mejor dos; el polímetro; y, para la última parte, un generador de funciones que dé 10 V de pico, el osciloscopio con modo XY y dos resistencias, de 1 kΩ y de 10 Ω.

1. Con la placa sin alimentar, mide R3 en placa con las dos polaridades del óhmetro. Apunta las dos lecturas y explica la diferencia con D1. Si tu polímetro tiene escala de baja tensión, repite con ella.
2. En modo diodo, mide D1 en placa en los dos sentidos, y el LED D2 (con su R5 en serie).
3. Con la roja en masa y la negra en cada pin del conector J3, apunta la lectura en modo diodo de todos los pines. Repite en la otra placa y compara.
4. Monta el trazador de firmas. Comprueba primero las firmas de una resistencia de 1 kΩ, un 1N4148, un zener, un LED y un condensador de 1 µF sueltos, y compáralas con la figura.
5. Con el trazador, mira la firma de varios pines del ATmega respecto a masa en las dos placas. Guarda una como referencia y superpón la otra.

Lo que debes ver: R3 como 10 kΩ en una polaridad y bastante menos en la otra (el valor exacto depende de la tensión de prueba de tu polímetro); D1 con su caída de diodo en un sentido y OL en el otro (ligeramente menos de lo que mediría suelto, por R3 en paralelo); lecturas en modo diodo casi idénticas entre pines del mismo tipo y entre las dos placas; y firmas que se superponen. Si algún pin se aparta, ya tienes una avería que diagnosticar.

## Avería

Una placa del ATmega328P de *Diseño de placas* carga el programa por ISP sin problemas y todo funciona salvo el LED de PB5, que no se enciende. Con la placa sin alimentar mides:

- En modo diodo, con la roja en masa y la negra en PB5, 0,31 V. En su placa gemela, 0,58 V, igual que los demás pines.
- Con el trazador de firmas entre PB5 y masa, la placa buena dibuja la firma de los diodos de protección del pin; la sospechosa, la misma figura girada hacia una recta inclinada que pasa por el origen, con unos 4 mA a 1 V.
- La lupa no enseña ningún puente de estaño alrededor de la patilla 17 ni de R5.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La firma nueva es una resistencia en paralelo con los diodos del pin: unos 4 mA a 1 V son unos 250 Ω. Explica las dos medidas: en modo diodo, esa resistencia se lleva parte del miliamperio de la prueba y la caída baja de 0,58 a 0,31 V; en el trazador, la recta se suma a la curva de los diodos.

```python
print(round(1.0 / 4e-3), "Ω")  # => 250 Ω
```

¿Dónde está esa resistencia? Las hipótesis: el pin de PB5 dañado por dentro (una sobretensión o una descarga electrostática que ha perforado su diodo de protección o su transistor de salida, dejando un camino resistivo a masa), el LED D2 en corto (pero entonces la firma sería la de R5, 1 kΩ, no 250 Ω), o un puente que la lupa no ve debajo del chip. Para separarlas sin desoldar el ATmega: levanta un extremo de R5 (es una 0603, mucho más fácil de desoldar que un TQFP). Si la firma de PB5 sigue igual, el camino está en el pin; si vuelve a la normal, estaba en el LED o en R5.

Si es el pin, la reparación es cambiar el ATmega o, si la placa lo permite, usar otro pin para el LED. Antes, la pregunta del capítulo 12: ¿qué mató el pin? En esta placa, PB5 es también SCK del conector ISP: un programador con otra tensión (uno de 3,3 V contra los 5 V de la placa, o al revés) o un cable de ISP enchufado con la placa alimentada por otra fuente son los sospechosos habituales. Si no se corrige, el siguiente ATmega acabará igual.
</details>

## Resumen

- En placa, una resistencia se lee igual o menor que su valor, nunca mayor: lo que tiene en paralelo se lleva parte de la corriente del óhmetro. Si lees más, la resistencia o el contacto están mal.
- Las uniones PN en paralelo conducen si el óhmetro pasa de medio voltio: R3 con D1 en paralelo se lee 3,44 kΩ en una polaridad y 10,0 kΩ en la otra. Se mide con las dos polaridades (la mayor es la buena) o con una escala de baja tensión.
- Los condensadores en paralelo hacen subir la lectura mientras se cargan; un condensador cargado de antes falsea la medida y puede dañar el polímetro: mide tensión antes que ohmios.
- La prueba de diodo inyecta alrededor de 1 mA y muestra la caída: 0,62 V un 1N4148, 1,8 V un LED rojo, OL en inversa. Un zener se lee como un diodo normal. Identifica las patas de un bipolar y su tipo sin desoldarlo, y apenas la engañan resistencias en paralelo de 10 kΩ.
- Con la roja en masa, cada pin de un chip CMOS lee la caída de su diodo de protección: 0 V es un pin en corto; OL, un pin abierto. Sin valores en la hoja de datos, la referencia es la placa buena: una lectura importa si se aparta de las placas buenas mucho más que su dispersión.
- El trazador de firmas (una senoidal de 10 V de pico a través de 1 kΩ, una resistencia de medida de 10 Ω y el osciloscopio en XY) dibuja la curva V-I completa: recta la resistencia, codo el diodo, dos codos el zener, elipse el condensador. Las averías cambian la figura: una fuga la inclina, un corto la pone vertical, una abertura la deja plana. Se compara con la misma medida en la placa buena.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Mides en placa una resistencia marcada 472. El óhmetro da 2,9 kΩ con una polaridad y 3,1 kΩ con la otra. ¿Está bien la resistencia? ¿Qué harías para estar seguro sin desoldarla del todo?</summary>

`472` son 4,7 kΩ. Las dos lecturas son menores que su valor, y eso es compatible con una resistencia sana con algo en paralelo: en placa, la lectura nunca puede pasar del valor real. Como las dos polaridades dan casi lo mismo, lo que hay en paralelo no es una unión PN (la diferencia sería grande) sino, probablemente, otra resistencia o una red de ellas. Si lo que hay en paralelo es una resistencia R_p, la cuenta dice cuánto valdría:

```python
r, leido = 4.7e3, 3.0e3
r_p = 1 / (1 / leido - 1 / r)
print(round(r_p / 1e3, 1), "kΩ")  # => 8.3 kΩ
```

Unos 8,3 kΩ en paralelo explicarían la lectura. Si en el esquema (o en tu reconstrucción, capítulo 14) hay un camino así, la resistencia está bien. Para estar seguro, se levanta **un solo extremo** de la resistencia (se calienta un pad y se separa un poco con unas pinzas): queda fuera del circuito sin desoldarla del todo, se mide y se vuelve a soldar. Si da 4,7 kΩ, estaba bien; si da más, no.
</details>

<details class="ej" markdown="1">
<summary>2. En modo diodo, un SOT-23 de tres patas da: de la pata 1 a la 2, 0,69 V; de la 1 a la 3, 0,67 V; de la 2 a la 1, de la 3 a la 1 y entre 2 y 3 en los dos sentidos, OL (la primera pata de cada pareja es la de la roja). ¿Qué es y cuál es cada pata?</summary>

Desde la pata 1, con la roja (la positiva) en ella, hay una caída de diodo hacia las otras dos; al revés, nada; y entre 2 y 3, nada en ningún sentido. Es el patrón de un **NPN**: la pata 1 es la base (la zona P, el ánodo de las dos uniones), y las otras dos son colector y emisor. La unión con la caída algo mayor es la de base-emisor, como en la simulación del 2N3904 (0,68 V la B-E y 0,67 V la B-C): la pata 2 es el emisor y la 3, el colector.

En SOT-23, la disposición más habitual en transistores de señal pequeña como el MMBT3904 es justamente 1 = base, 2 = emisor, 3 = colector; la medida lo confirma sin necesidad de saber el código. Si las caídas hubieran aparecido con la **negra** en la pata 1, sería un PNP. La diferencia entre B-E y B-C es de solo unas decenas de milivoltios y depende del transistor; si dudas, el contexto del circuito (capítulo 14) decide: el emisor suele ir a masa en un NPN de conmutación.
</details>

<details class="ej" markdown="1">
<summary>3. Con el trazador de firmas del capítulo, entre dos puntos de una placa apagada ves una elipse inclinada (no centrada en los ejes) en vez de la elipse «recta» de un condensador. ¿Qué componente o combinación de componentes la produce, y qué cambiaría si el condensador perdiera la mitad de su capacidad?</summary>

Una elipse con los ejes alineados con los de la gráfica es un condensador (o una bobina) solo: la corriente y la tensión están desfasadas un cuarto de periodo. Si la elipse está inclinada, el desfase es menor que un cuarto de periodo: hay una parte resistiva, por ejemplo un condensador **con una resistencia en paralelo** (una fuga, o una resistencia del circuito) o en serie (su ESR, si es grande). La inclinación da la parte resistiva y la anchura, la capacitiva.

Con la resistencia de 1 kΩ del trazador y 100 Hz, un condensador de 1 µF tiene una reactancia de unos 1,6 kΩ. Si pierde la mitad de la capacidad, la reactancia se duplica:

```python
import math
for c in (1e-6, 0.5e-6):
    x = 1 / (2 * math.pi * 100 * c)
    i_pico = 10 / math.hypot(1e3, x)
    print(f"{c * 1e6} µF: X = {x:.0f} Ω, corriente de pico {i_pico * 1e3:.2f} mA")
```

```text
1.0 µF: X = 1592 Ω, corriente de pico 5.32 mA
0.5 µF: X = 3183 Ω, corriente de pico 3.00 mA
```

La elipse se hace más baja (5,3 a 3,0 mA de pico) y más ancha en tensión (se acerca más a los 10 V): tiende a la línea horizontal de un circuito abierto. Comparando con la placa buena se ve enseguida. Con este trazador, a 100 Hz, los condensadores de pocos nanofaradios son casi un circuito abierto, y los de cientos de microfaradios, casi un corto: la frecuencia del generador se elige según lo que se quiera ver.
</details>
