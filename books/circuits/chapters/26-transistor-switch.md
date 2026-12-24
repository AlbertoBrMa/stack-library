# El transistor como interruptor

Un microcontrolador decide, pero no tiene músculo. Su pin de salida puede encender un LED pequeño y poco más; un motor, un relé, una tira de LED o un ventilador piden diez o cien veces más corriente de la que el pin puede dar sin romperse. Entre la decisión y la carga hace falta un intermediario: un componente que una corriente pequeña pueda abrir y cerrar y que deje pasar una grande. Es el **transistor** usado como interruptor.

Ya lo conoces de *Cómo funciona un ordenador* (capítulo 6), donde el MOSFET era un interruptor ideal para construir puertas lógicas. Con cargas reales hay que mirar lo que allí se ignoraba: cuánto hay que excitarlo para que cierre del todo, qué tensión le queda, cuánto se calienta y qué pasa con una bobina. Verás el **BJT** y el **MOSFET** y sabrás elegir entre ellos, como base del proyecto del capítulo 27 y del libro previsto *Electrónica digital y microcontroladores*.

## El problema: un pin no mueve un motor

Mira lo que dicen las hojas de datos de dos microcontroladores muy usados:

- **ATmega328P** (el de un Arduino Uno; Microchip, documento DS40002061B): 40 mA por pin y 200 mA por los pines de alimentación como **máximos absolutos**, es decir, valores que no se deben alcanzar nunca, no de trabajo. En funcionamiento, garantiza que la salida alta se mantiene por encima de 4,2 V con 20 mA y 5 V de alimentación (hasta 85 °C).
- **RP2040** (el de una Raspberry Pi Pico; Raspberry Pi, *RP2040 Datasheet*): la corriente de cada pin se elige por software entre 2, 4, 8 y 12 mA, con 4 mA por defecto, y la suma de todos los pines no debe pasar de 50 mA. Además trabaja a 3,3 V.

Frente a eso, el motor de juguete del capítulo 27 pide unos 70 mA girando libre y hasta 800 mA al arrancar; un relé de 5 V, decenas de miliamperios; una tira corta de LED, cientos. Conectarlos a un pin es pedirle diez veces lo que puede dar: la tensión del pin se hunde o el pin se quema. Y con una bobina, el pico al cortar (capítulo 25) lo remata.

## El BJT, lo justo

El **transistor bipolar** (BJT, *bipolar junction transistor*) es un sándwich de tres capas de silicio. El **NPN**, el más usado como interruptor, tiene una capa P muy fina, la **base**, entre dos N, el **colector** y el **emisor**:

![El símbolo del transistor NPN dentro de un círculo: el colector (C) sale por arriba, la base (B) por la izquierda y el emisor (E) por abajo. La flecha está en el emisor y apunta hacia fuera.](figures/26-npn-symbol.svg "El NPN: colector, base y emisor; la flecha del emisor apunta hacia fuera")

La unión base-emisor es un diodo (capítulo 25): conduce a partir de unos 0,6–0,7 V. Lo interesante es lo que pasa cuando conduce: los electrones que entran por el emisor, en su mayoría, no salen por la base, porque es tan fina que la atraviesan y caen en el campo de la unión base-colector, que los arrastra al colector. Por cada electrón que sale por la base, unos cien o doscientos llegan al colector. Una corriente pequeña de base gobierna una grande de colector:

```text
I_C = β · I_B      (en la región activa)
```

β (o h_FE en las hojas de datos) es la **ganancia de corriente**. Para usar el BJT como interruptor hay que entender sus tres modos:

- **Corte**: sin corriente de base, no hay corriente de colector. Interruptor abierto.
- **Activa**: I_C = β·I_B, y la tensión colector-emisor es la que sobre. Es el modo de los amplificadores, que verás en el libro previsto *Electrónica analógica*. Como interruptor, es el modo malo: el transistor tiene tensión y corriente a la vez, y se calienta.
- **Saturación**: le das más corriente de base de la que necesita. β·I_B pediría más corriente de la que el circuito puede dar, así que manda la carga: el transistor queda «todo lo cerrado que puede», con una tensión colector-emisor pequeña, la **V_CE(sat)**. Interruptor cerrado.

!!! nota "β no es un dato fiable"
    La hoja de datos del P2N2222A de onsemi da una h_FE **mínima** de 100 a 150 mA (con V_CE = 10 V), un máximo de 300, y solo 50 si V_CE baja a 1 V; además cambia con la temperatura y de un ejemplar a otro. Por eso un circuito de conmutación nunca se diseña para un β concreto, sino para que sature con cualquier β razonable.

## Calcular la resistencia de base

El método de diseño, para una carga de 150 mA a 5 V gobernada desde un pin de 5 V de un ATmega328P:

1. **Corriente de colector**: la fija la carga. Aquí, 5 V sobre una resistencia de 33 Ω (que podría representar una tira de LED): unos 150 mA.
2. **Corriente de base**: no I_C/β, sino mucho más, para saturar con margen. La regla habitual es un **β forzado de 10**: I_B = I_C/10 = 15 mA. No es un número mágico: es la condición con la que la hoja de datos del P2N2222A garantiza V_CE(sat) ≤ 0,3 V (I_C = 150 mA, I_B = 15 mA).
3. **Resistencia de base**: lo que sobra de tensión entre el pin y la base, dividido por la corriente. Con V_BE(sat) de unos 0,85 V (la hoja da entre 0,6 y 1,2 V en esas condiciones): R_B = (5 − 0,85)/0,015 ≈ 277 Ω. Valor E12: **270 Ω**.
4. **Comprobar el pin**: 15 mA está por debajo de los 20 mA con los que el ATmega328P garantiza su salida alta. Bien.

Lo comprobamos con un modelo genérico aproximado de NPN de pequeña señal (parámetros razonables, no los del fabricante). `Q1 c b 0 NPNG` es un transistor con colector, base y emisor en ese orden; `Vpin#branch` es la corriente que sale de la fuente (negativa si sale por su borne positivo):

![Esquema: de +5 V baja RL de 33 Ω hasta el colector c del transistor Q1, un NPN; su emisor e va a 0 V. El pin (5 V) llega a la base b a través de RB de 270 Ω.](figures/26-npn-switch.svg "El NPN como interruptor: el pin lo gobierna a través de RB de 270 Ω y la carga RL de 33 Ω va en el colector")

```spice
NPN saturado gobernado desde un pin de 5 V
Vcc vcc 0 5
Vpin pin 0 5
RB pin b 270
Q1 c b 0 NPNG
RL vcc c 33
.model NPNG NPN(IS=1e-14 BF=200 BR=3 VAF=100 RB=5 RC=0.3 RE=0.1)
.control
op
let ic = (5 - v(c))/33
let ib = -vpin#branch
let p = v(c)*ic
print v(c)  $ => 0,102 V ±5 %
print ib  $ => 15,2 mA
print ic  $ => 148 mA
print p  $ => 15,1 mW ±5 %
.endc
.end
```

V_CE = 0,10 V, muy por debajo de los 0,3 V máximos de la hoja: saturado. El transistor disipa P = V_CE·I_C = 15 mW, nada. La carga recibe 4,9 de los 5 V.

¿Y desde un RP2040? Con 3,3 V y 12 mA como mucho por pin (y 4 mA por defecto), un 2N2222A solo puede saturar con garantías cargas de unos 100 mA. Para más, o para cargas de amperios, la respuesta es el MOSFET.

## Sin saturación: el transistor que se calienta

El fallo más típico de un transistor de conmutación es una resistencia de base demasiado grande. Mismo circuito con 10 kΩ:

```spice
NPN con resistencia de base excesiva
Vcc vcc 0 5
Vpin pin 0 5
RB pin b 10k
Q1 c b 0 NPNG
RL vcc c 33
.model NPNG NPN(IS=1e-14 BF=200 BR=3 VAF=100 RB=5 RC=0.3 RE=0.1)
.control
op
let ic = (5 - v(c))/33
let p = v(c)*ic
print v(c)  $ => 2,18 V
print ic  $ => 85,5 mA
print p  $ => 186 mW ±2 %
.endc
.end
```

Ahora I_B ≈ 0,42 mA y β·I_B ≈ 85 mA: menos de lo que pide la carga. El transistor está en **región activa**: la carga solo recibe 2,8 V, y el transistor se come 2,2 V con 85 mA, doce veces más potencia que saturado. Con este modelo β vale unos 200; con un ejemplar de β = 100 la carga recibiría la mitad. El síntoma en la mesa es inconfundible: la carga funciona «a medias» y el transistor se calienta.

## Cuánto se calienta: el cálculo térmico

La potencia que disipa un componente tiene que salir en forma de calor, y para salir necesita una diferencia de temperatura. La hoja de datos lo resume en la **resistencia térmica** unión-ambiente, θ_JA (o R_θJA), en °C/W: cuántos grados sube la unión por cada vatio, sin disipador. Es la «ley de Ohm» del calor:

```text
T_unión = T_ambiente + P · θ_JA
```

Para el P2N2222A (cápsula TO-92), θ_JA = 200 °C/W y la unión aguanta hasta 150 °C:

```python
def t_union(p_w, theta_ja, t_amb=25):
    return t_amb + p_w * theta_ja

print(f"{t_union(0.0151, 200):.0f} °C")  # => 28 °C
print(f"{t_union(0.186, 200):.0f} °C")  # => 62 °C
print(f"{(150 - 40) / 200 * 1000:.0f} mW como mucho a 40 °C de ambiente")  # => 550 mW como mucho a 40 °C de ambiente
```

Saturado, el transistor ni se entera. En activa, 62 °C: quema al tacto, aunque aún no se rompe. El «625 mW» de la primera línea de la hoja es a 25 °C de ambiente; en una caja a 40 °C quedan 550 mW, y lo prudente es no pasar de la mitad. Si la cuenta no sale, hace falta un **disipador** (libro previsto *Electrónica de potencia*) o, casi siempre mejor, un transistor que disipe menos. Lo mismo vale para el «110 W» del IRLZ44N que verás enseguida: es con la cápsula mantenida a 25 °C, algo imposible sin un disipador enorme.

## El MOSFET de canal N

El **MOSFET** se gobierna por **tensión**, no por corriente. Su **puerta** está aislada del resto por una capa finísima de óxido: es un pequeño condensador. Con tensión positiva entre puerta y fuente, el campo eléctrico atrae electrones bajo el óxido y forma un **canal** entre **drenador** y **fuente**. Por la puerta no pasa corriente continua: solo la necesaria para cargar su capacidad al conmutar. Un pin de 4 mA basta para mantenerlo encendido.

![El símbolo del MOSFET de canal N: el drenador (D) sale por arriba, la fuente (S) por abajo y la puerta (G) por la izquierda, separada del canal por un hueco (el óxido aislante). La flecha del sustrato apunta hacia el canal.](figures/26-nmos-symbol.svg "El MOSFET de canal N: drenador, puerta y fuente")

Los datos que importan para conmutar:

- **V_GS(th)**, la tensión umbral: a partir de ella **empieza** a conducir (con 250 µA en la hoja). No es la tensión a la que conduce bien: confundirlas es el error clásico.
- **R_DS(on)**: la resistencia del canal completamente formado, **a una V_GS concreta**. Conducido, el MOSFET se comporta como una resistencia pequeña, y disipa P = I²·R_DS(on).

El IRLZ44N de Infineon (TO-220, muy usado en prototipos) tiene V_GS(th) entre 1,0 y 2,0 V y una R_DS(on) máxima de 22 mΩ con 10 V, 25 mΩ con 5 V y 35 mΩ con 4 V. La «L» del nombre indica que está pensado para **nivel lógico**: garantiza su resistencia con 4 y 5 V en la puerta. Uno de puerta «normal» solo la garantiza con 10 V. Y fíjate en lo que **no** dice: nada con 3,3 V. Con un microcontrolador de 3,3 V tienes que buscar un MOSFET cuya hoja dé la R_DS(on) a 2,5 o 3,3 V (los hay, sobre todo en cápsulas pequeñas de montaje superficial) o usar un BJT o un pequeño circuito intermedio.

Veamos el efecto con un modelo genérico de MOSFET de nivel lógico (umbral de 1,8 V; un modelo sencillo, no el del fabricante) y una carga de 2 A a 5 V. `M1 d g 0 0 NMOSG` es drenador, puerta, fuente y sustrato:

```spice
MOSFET de canal N con distintas tensiones de puerta
Vcc vcc 0 5
Vg g 0 5
M1 d g 0 0 NMOSG
RL vcc d 2.5
.model NMOSG NMOS(LEVEL=1 VTO=1.8 KP=20)
.control
op
let rds5 = v(d)/((5 - v(d))/2.5)
print rds5  $ => 15,7 mΩ ±2 %
alter Vg dc = 3.3
op
let rds33 = v(d)/((5 - v(d))/2.5)
print rds33  $ => 34,1 mΩ ±2 %
alter Vg dc = 2.2
op
let p = v(d)*(5 - v(d))/2.5
print v(d)  $ => 1,00 V
print p  $ => 1,60 W
.endc
.end
```

Con 5 V en la puerta, 16 mΩ: con 2 A disipa 2²·0,016 ≈ 64 mW. Con 3,3 V, el doble de resistencia, todavía aceptable *en este modelo* (en uno real, solo si la hoja lo garantiza). Con 2,2 V, por encima del umbral pero lejos de conducir del todo, el MOSFET queda a medias: 1 V entre drenador y fuente con 1,6 A, **1,6 W**. Con los 62 °C/W de θ_JA del IRLZ44N sin disipador, son unos 100 °C de subida. Es la versión MOSFET del BJT sin saturar.

!!! nota "La resistencia de puerta a masa"
    La puerta es un condensador aislado: si queda al aire (el pin del microcontrolador mientras arranca, un cable suelto), guarda carga o la recoge del ambiente y el MOSFET puede quedarse medio encendido. Una resistencia de **pull-down** de 10 a 100 kΩ entre puerta y fuente la descarga y garantiza que, sin señal, el MOSFET está apagado. Suele añadirse también una resistencia pequeña en serie con la puerta (unos 100 Ω) para limitar el pico de corriente que carga su capacidad al conmutar.

## Lado bajo, lado alto y cargas inductivas

Todos los montajes de este capítulo son de **lado bajo**: el transistor está entre la carga y masa, con el emisor o la fuente a 0 V, y la señal de control se mide respecto a masa. En **lado alto** (entre la alimentación y la carga) la fuente de un NMOS sube con la carga y haría falta una tensión de puerta mayor que la alimentación; ahí se usan PNP o MOSFET de canal P (libro previsto *Electrónica de potencia*).

Si la carga es una bobina (relé, motor, solenoide), al cortar el transistor aparece el pico del capítulo 15, que en la simulación del capítulo 25 llegaba a mil voltios; el P2N2222A aguanta 40 V entre colector y emisor y el IRLZ44N, 55 V entre drenador y fuente. El **diodo de libre circulación** en paralelo con la bobina, con el cátodo al positivo, es obligatorio:

```spice
Rele gobernado por un NPN con diodo de libre circulacion
Vcc vcc 0 5
L1 vcc m 20m
RL m c 70
D1 c vcc D1N4148G
Q1 c b 0 NPNG
RB pin b 1k
Vpin pin 0 pulse(5 0 10m 1u 1u 1 2)
.model NPNG NPN(IS=1e-14 BF=200 BR=3 VAF=100 RB=5 RC=0.3 RE=0.1)
.model D1N4148G D(IS=2.5n N=1.75 RS=0.5)
.control
tran 1u 12m 9m 1u
meas tran vce_max max v(c)
print vce_max  $ => 5,8 V ±2 %
.endc
.end
```

El colector no pasa de 5,8 V. Con 71 mA de bobina, R_B = 1 kΩ da 4,2 mA de base: β forzado de 17, saturación de sobra.

## BJT o MOSFET

| | BJT NPN (2N2222A) | MOSFET N de nivel lógico (IRLZ44N) |
|---|---|---|
| Se gobierna con | corriente de base (I_C/10) | tensión de puerta (≥ la de la hoja) |
| Consumo del control | continuo: mA mientras conduce | casi nulo en continua |
| Caída conduciendo | V_CE(sat) ≈ 0,1–0,3 V | I·R_DS(on): mV con decenas de mΩ |
| Corriente típica | hasta unos cientos de mA (600 mA máx.) | amperios |
| Con 3,3 V | funciona si la base tiene corriente | solo si la hoja garantiza R_DS(on) a 3,3 V |
| Sensible a | β bajo, resistencia de base alta | V_GS insuficiente, puerta al aire |

Regla práctica: para un LED o un relé pequeño, cualquiera de los dos; para motores y cargas de más de unos cientos de miliamperios, MOSFET.

## De interruptores a puertas lógicas

En *Cómo funciona un ordenador* (capítulo 6) viste que una puerta NOT en tecnología CMOS son dos transistores: un pMOS hacia la alimentación y un nMOS hacia masa. Ahora puedes simularla: el pMOS es el «lado alto» y el nMOS el «lado bajo», y la misma entrada enciende uno y apaga el otro. El canal P conduce con la puerta **por debajo** de su fuente, de ahí su umbral negativo:

```spice
Inversor CMOS con dos MOSFET
Vdd vdd 0 5
Vin ent 0 0
M1 sal ent 0 0 NMOSG
M2 sal ent vdd vdd PMOSG
Rc sal 0 1meg
.model NMOSG NMOS(LEVEL=1 VTO=1.8 KP=20)
.model PMOSG PMOS(LEVEL=1 VTO=-1.8 KP=10)
.control
op
print v(sal)  $ => 5 V ±0,01
alter Vin dc = 5
op
print v(sal)  $ => 0 V ±0,01
.endc
.end
```

Entrada a 0 V, salida a 5 V, y al revés. En reposo nunca conducen los dos a la vez, y por eso un chip CMOS gasta sobre todo al conmutar. Un MOSFET de potencia como el IRLZ44N es la misma idea con un canal enorme.

## En la mesa

Vas a encender cinco LED rojos en paralelo (cada uno con su resistencia, como en el capítulo 6) con un 2N2222A gobernado por un pulsador. La pila de 9 V hace de alimentación y de «pin de control».

Material: pila de 9 V, cinco LED rojos, cinco resistencias de 330 Ω, un 2N2222A (o P2N2222A; mira en su hoja qué pata es cada una, el orden cambia entre fabricantes), resistencias de 820 Ω y 10 kΩ, un pulsador.

![Esquema de la práctica: una pila de 9 V alimenta la línea de +9 V. De ella baja una rama con una resistencia de 330 Ω y un LED hasta el colector c del transistor Q1; un recuadro discontinuo indica que hay cinco ramas iguales en paralelo. También de +9 V baja el pulsador, que llega a la base b a través de RB de 820 Ω. De la base, una resistencia de 10 kΩ baja a masa (base a masa), y el emisor e de Q1 va a 0 V.](figures/26-led-bench.svg "Cinco ramas de 330 Ω y LED gobernadas por un NPN: el pulsador lleva la base a través de RB de 820 Ω")

La resistencia de 10 kΩ entre base y emisor mantiene el transistor cortado con el pulsador suelto (la base no queda «al aire»). Cálculo: cada rama lleva unos (9 − 1,9 − 0,1)/330 ≈ 21 mA, cinco ramas unos 105 mA; con β forzado de 10, I_B ≈ 10 mA y R_B = (9 − 0,85)/0,010 ≈ 815 Ω → 820 Ω. La simulación, con los modelos aproximados de LED rojo (capítulo 25) y de NPN:

```spice
Cinco LED rojos gobernados por un NPN
Vbat vbat 0 9
R1 vbat a1 330
R2 vbat a2 330
R3 vbat a3 330
R4 vbat a4 330
R5 vbat a5 330
D1 a1 c LEDROJO
D2 a2 c LEDROJO
D3 a3 c LEDROJO
D4 a4 c LEDROJO
D5 a5 c LEDROJO
Q1 c b 0 NPNG
RB vbat b 820
RBE b 0 10k
.model LEDROJO D(IS=3e-18 N=2 RS=5)
.model NPNG NPN(IS=1e-14 BF=200 BR=3 VAF=100 RB=5 RC=0.3 RE=0.1)
.control
op
let irama = (v(vbat) - v(a1))/330
let ib = (9 - v(b))/820 - v(b)/10k
print v(c)  $ => 0,086 V ±5 %
print v(b)  $ => 0,844 V ±2 %
print irama  $ => 21,1 mA ±2 %
print ib  $ => 9,9 mA ±2 %
.endc
.end
```

Mide, con el pulsador apretado: la tensión colector-emisor (debería ser **menor de 0,3 V**, el máximo de la hoja; el modelo da menos de 0,1 V), la base-emisor (0,7–0,9 V), la tensión en una resistencia de 330 Ω (unos 7 V, que dan unos 21 mA; con la tolerancia de las tensiones de los LED, 1,9–2,3 V, entre unos 20 y 21 mA) y, con el dedo, la temperatura del transistor: con unos 105 mA y 0,1 V son unos 10 mW, no debe notarse.

## Avería

Un compañero ha montado el mismo circuito, pero los LED lucen flojos y el transistor está caliente. Mides con el pulsador apretado: V_CE = 5,5 V, V_BE = 0,72 V, y en cada resistencia de 330 Ω unos 1,7 V. La resistencia de base tiene las bandas amarillo, violeta y naranja.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La pista principal es V_CE = 5,5 V: un transistor saturado tendría décimas. Está en región activa. En cada rama hay 1,7/330 ≈ 5,2 mA, unos 26 mA en total, y el transistor disipa 5,5 V · 0,026 A ≈ 0,14 W: con 200 °C/W, unos 29 °C por encima del ambiente, caliente al tacto.

Amarillo, violeta y naranja es 47 kΩ (capítulo 3), no 820 Ω (gris, rojo, marrón). Con 47 kΩ la corriente de base es de unos (9 − 0,72)/47.000 ≈ 0,18 mA, menos lo que se lleva la de 10 kΩ (0,07 mA): unos 0,1 mA. Un β de unos 250 da los 26 mA observados (depende del ejemplar: con otro transistor el síntoma cambia, y por eso este fallo desconcierta). La corriente de colector la limita β·I_B, no la carga.

El arreglo es poner la de 820 Ω. Y la comprobación que delata el fallo en cualquier circuito de conmutación es siempre la misma: **mide V_CE (o V_DS) con la carga encendida**. Si no es casi cero, el transistor no está saturado y sobra resistencia de base (o falta tensión de puerta).
</details>

## Resumen

- Un pin de microcontrolador da unos mA (ATmega328P: 40 mA como máximo absoluto, 20 mA garantizados; RP2040: 2–12 mA, 50 mA en total): para cargas mayores hace falta un transistor.
- El BJT NPN se gobierna con corriente de base: I_C = β·I_B en región activa. Como interruptor se lleva a **saturación** con un β forzado de unos 10, sin fiarse del β de la hoja.
- R_B = (V_control − V_BE)/(I_C/10). Una R_B demasiado alta deja el transistor en activa: carga a medias y transistor caliente.
- El MOSFET se gobierna con tensión. V_GS(th) es donde empieza a conducir; lo que importa es la R_DS(on) garantizada **a tu tensión de puerta**. Con 3,3 V hace falta un MOSFET que la especifique.
- La puerta necesita una resistencia a masa para no quedar al aire.
- T_unión = T_ambiente + P·θ_JA. Saturado o conducido del todo, un transistor apenas disipa; a medias, puede pasar de cien grados.
- Las cargas inductivas necesitan diodo de libre circulación.
- Un inversor CMOS es un MOSFET de lado alto y uno de lado bajo: las puertas lógicas de *Cómo funciona un ordenador* son estos mismos interruptores.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una hoja de datos dice «V<sub>GS(th)</sub> = 2,0 V a 4,0 V» y da la R<sub>DS(on)</sub> solo con V<sub>GS</sub> = 10 V. ¿Sirve para gobernar un motor de 1 A desde un pin de 3,3 V?</summary>

No. El umbral es donde **empieza** a conducir (con 250 µA): un ejemplar de 3–4 V de umbral ni conduciría con 3,3 V, y uno de 2 V quedaría a medias, disipando vatios como el MOSFET con 2,2 V de este capítulo. Y no hay R_DS(on) garantizada por debajo de 10 V. Hace falta uno que la garantice a 2,5 o 3,3 V, o un circuito intermedio.
</details>

<details class="ej" markdown="1">
<summary>2. Quieres gobernar con un 2N2222A, desde un pin de 5 V, un relé cuya bobina de 5 V mide 56 Ω. Calcula R<sub>B</sub> y comprueba la corriente del pin y la temperatura del transistor.</summary>

Corriente de bobina: (5 − 0,2)/56 ≈ 86 mA (restando una V_CE(sat) de unos 0,2 V). Con β forzado de 10, I_B ≈ 8,6 mA, y R_B = (5 − 0,85)/0,0086 ≈ 483 Ω. El E12 inmediatamente inferior es 470 Ω (8,8 mA): por debajo de los 20 mA del ATmega328P. Con un RP2040 a 3,3 V, R_B = (3,3 − 0,85)/0,0086 ≈ 285 Ω, y el pin tendría que dar 8,6 mA: habría que configurarlo a 12 mA, al límite. Mejor un MOSFET de nivel lógico.

Disipación: 0,2 V · 0,086 A ≈ 17 mW, con 200 °C/W unos 3,4 °C de subida. Sin problema. Y el diodo de libre circulación en paralelo con la bobina, con el cátodo a +5 V.
</details>

<details class="ej" markdown="1">
<summary>3. Un ventilador de 12 V gobernado por un MOSFET se pone en marcha solo, a medio gas, cuando se desconecta el cable que va del microcontrolador a la puerta. ¿Qué está pasando y cómo se arregla?</summary>

Con el cable suelto, la puerta queda **al aire**. Es un condensador aislado: conserva la carga que tenía o recoge la del entorno (el cable hace de antena, y basta tocarlo con la mano) y su tensión acaba en algún valor intermedio. Si queda por encima del umbral, el MOSFET conduce a medias: el ventilador gira despacio y el MOSFET disipa mucho, como en la simulación con 2,2 V.

El arreglo es la resistencia de pull-down de 10–100 kΩ entre puerta y fuente, junto al MOSFET (no junto al microcontrolador: así protege también si el cable se suelta). Sin señal, la puerta se descarga y el MOSFET queda apagado.
</details>
