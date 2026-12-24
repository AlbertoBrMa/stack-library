# CMOS por dentro

En *Cómo funciona un ordenador* (capítulo 6) construiste puertas con transistores ideales; en *Circuitos* (capítulo 26) viste el MOSFET real, con su umbral y su resistencia de canal. Aquí se juntan: dos MOSFET complementarios forman el **inversor CMOS**, la célula del 74HC04, del ATmega328P y de la CPU de tu portátil.

Entenderlo explica casi todo lo que verás fallar en la mesa: por qué una entrada al aire calienta un chip, por qué consume más cuanto más rápido va, por qué una salida de 3,3 V no siempre la entiende una entrada de 5 V y por qué una señal puede alimentar por la puerta de atrás un chip apagado. Al terminar sabrás sacar de una hoja de datos los márgenes, el consumo y la compatibilidad entre familias.

## Del MOSFET al inversor

Un MOSFET de canal N conduce cuando su puerta supera en su umbral a su fuente; uno de canal P, cuando su puerta está *por debajo* de su fuente en más de su umbral. El inversor pone un P arriba, con la fuente en VCC, y un N abajo, con la fuente en masa, y une sus puertas (la entrada) y sus drenadores (la salida):

![Esquema eléctrico del inversor CMOS: un MOSFET P arriba, con la fuente a VCC, y un MOSFET N abajo, con la fuente a 0 V. Sus puertas están unidas y forman la entrada in; sus drenadores están unidos en el punto medio, que es la salida out.](figures/02-cmos-inverter.svg "El inversor CMOS: un MOSFET P que empuja hacia VCC y uno N que tira hacia masa")

- **Entrada a 0 V**: el P conduce, el N está cortado. La salida queda unida a VCC a través del canal del P: un 1.
- **Entrada a VCC**: el N conduce, el P está cortado. La salida, unida a masa: un 0.

En los dos estados **uno de los transistores está cortado**: no hay camino de VCC a masa y en reposo solo hay fugas. Por eso CMOS ganó a la lógica TTL con bipolares, que consumía miliamperios por puerta todo el tiempo. El 74HC04 garantiza menos de 2 µA para **todo el chip** a 6 V y 25 °C (Texas Instruments, hoja SCLS078H, tabla 6.5, I_CC; 20 µA hasta 85 °C). Un transistor empuja hacia arriba y otro tira hacia abajo: es una salida ***push-pull*** (el capítulo 6 verá las otras).

## La curva de transferencia

Con la entrada a medio camino, los dos transistores conducen en parte y la salida queda donde se equilibran sus corrientes. La **curva de transferencia** (salida frente a entrada) lo resume. La simulamos con ngspice con MOSFET genéricos de nivel 1 (parámetros razonables, no los de un chip real); el P es 2,5 veces más ancho porque, a igual tamaño, conduce menos:

```spice
* archivo: cmos.lib
.model NG NMOS(LEVEL=1 VTO=0.7 KP=100u LAMBDA=0.02)
.model PG PMOS(LEVEL=1 VTO=-0.7 KP=40u LAMBDA=0.02)
.subckt INV in out vdd
Mp out in vdd vdd PG W=25u L=1u
Mn out in 0 0 NG W=10u L=1u
.ends
```

```spice
Inversor CMOS: curva de transferencia
.include cmos.lib
Vdd vdd 0 5
Vin in 0 0
X1 in out vdd INV
.control
dc Vin 0 5 1m
let ganancia = deriv(v(out))
let idd = -i(vdd)
meas dc vm find v(in) when v(out)=v(in)
meas dc vil find v(in) when ganancia=-1 cross=1
meas dc vih find v(in) when ganancia=-1 cross=2
meas dc ipico max idd
meas dc voh find v(out) at=0
print vm  $ => 2,5 V
print vil  $ => 2,01 V
print vih  $ => 2,99 V
print voh  $ => 5 V
print ipico  $ => 1,70 mA
.endc
.end
```

- **V_M = 2,5 V** es el **umbral de conmutación**, donde la salida iguala a la entrada. Con los transistores equilibrados cae en la mitad; con un N más fuerte, bajaría.
- Entre 2,01 y 2,99 V la pendiente es más empinada que −1: la puerta **amplifica**. Fuera de ese tramo la salida apenas se mueve: es la regeneración del capítulo 1. Esos puntos de pendiente −1 son la definición teórica de V_IL y V_IH; un fabricante no los publica, sino límites garantizados con margen para su proceso, temperatura y tensión.
- En el centro, los dos conducen y pasa de VCC a masa **1,70 mA** en este modelo, casi mil veces lo que el 74HC04 garantiza en reposo para todo el chip.

## Umbrales y márgenes de ruido de un chip real

La hoja de datos del 74HC04 (TI SCLS078H) da, a VCC = 4,5 V (el peor caso de una alimentación de 5 V con un 10 % de tolerancia):

| Parámetro | Valor | Condición | Tabla |
|---|---|---|---|
| V_IH mínima | 3,15 V | | 6.3 |
| V_IL máxima | 1,35 V | | 6.3 |
| V_OH mínima | 4,4 V / 3,98 V | −20 µA / −4 mA, 25 °C | 6.5 |
| V_OL máxima | 0,1 V / 0,26 V | 20 µA / 4 mA, 25 °C | 6.5 |
| I_O máxima absoluta | ±25 mA (±50 mA todo el chip) | | 6.1 |

V_IL y V_IH son el 30 % y el 70 % de VCC (a 6 V, 1,8 y 4,2 V): en la familia HC, los umbrales **escalan con la alimentación**. Los márgenes:

```python
VIH, VIL = 3.15, 1.35
print(round(4.4 - VIH, 2), round(VIL - 0.1, 2))  # => 1.25 1.25
print(round(3.98 - VIH, 2), round(VIL - 0.26, 2))  # => 0.83 1.09
```

Con 20 µA de carga, 1,25 V en los dos niveles; con 4 mA, 0,83 y 1,09 V: **la carga se come el margen** (la corriente cae en la resistencia del canal).

El ATmega328P tiene su tabla (Microchip DS40002061B, tabla 30-1, «Common DC characteristics», que este documento da en la sección de −40 a 105 °C con los valores a 85 °C): con VCC de 2,4 a 5,5 V, V_IL = 0,3·VCC y V_IH = 0,6·VCC, y V_OH ≥ 4,2 V con 20 mA a 5 V. A 5 V entiende un 1 desde **3,0 V**. Ese número volverá.

## Consumo dinámico: P = C·V²·f

Si en reposo no hay corriente, ¿por qué se calienta un chip? Porque cada cambio de la salida carga o descarga una capacidad: la de las entradas que gobierna, las pistas y los propios transistores. Cargar C hasta V saca de la fuente C·V²: la mitad se queda en el condensador y la otra mitad se disipa en el canal del P; al descargar, la mitad almacenada se disipa en el N (*Circuitos*, capítulo 13). Por ciclo, C·V² en calor; a f ciclos por segundo:

```text
P = C · V² · f
```

Con el inversor cargado con 50 pF y una cuadrada de 1 MHz:

```spice
Inversor CMOS cargando 50 pF a 1 MHz
.include cmos.lib
Vdd vdd 0 5
Vin in 0 PULSE(0 5 0 5n 5n 495n 1u)
X1 in out vdd INV
CL out 0 50p
.control
tran 1n 5u
let idd = -i(vdd)
meas tran iavg avg idd from=2u to=4u
let p = 5*iavg
let teorica = 50p*5*5*1meg
print p  $ => 1,25 mW
print teorica  $ => 1,25 mW
.endc
.end
```

La simulación coincide con la fórmula. Las hojas de datos resumen la parte interna en la **capacidad de disipación de potencia**, C_pd: 20 pF por puerta en el 74HC04 (tabla 6.9). Una puerta disipa (C_pd + C_L)·VCC²·f:

```python
cpd, cl, vcc = 20e-12, 50e-12, 5.0
for f in (1e3, 1e6, 10e6):
    print(f"{f:.0e} Hz: {(cpd + cl) * vcc**2 * f * 1e3:.4f} mW")
```

```text
1e+03 Hz: 0.0018 mW
1e+06 Hz: 1.7500 mW
1e+07 Hz: 17.5000 mW
```

A 1 kHz, la dinámica (1,8 µW) es menor que la estática (2 µA × 5 V = 10 µW). A 10 MHz, 17,5 mW por puerta, 105 mW los seis inversores: con R_θJA = 60,7 °C/W de la cápsula DIP (tabla 6.4), unos 6 °C más en la unión. Nada en un 74HC; en una CPU con miles de millones de transistores a GHz, todo el problema. Las palancas salen de la fórmula: menos capacidad, menos frecuencia y, sobre todo, **menos tensión**, que pesa al cuadrado (de 5 a 3,3 V, menos de la mitad). Por eso la lógica bajó a 3,3 V, 1,8 V y menos (*Cómo funciona un ordenador*, capítulo 7), y por eso un microcontrolador gasta menos con el reloj más lento (capítulo 26).

## La corriente de cortocircuito en la transición

Los 1,70 mA del centro de la curva apenas cuentan si la entrada pasa por ahí en unos nanosegundos. Con un flanco lento, la puerta pasa mucho tiempo con los dos transistores medio encendidos. El inversor sin carga, con flancos de 5 ns y de 200 ns:

```spice
Corriente de cortocircuito: flancos de 5 ns y de 200 ns
.include cmos.lib
Vdda vdda 0 5
Vddb vddb 0 5
Va ina 0 PULSE(0 5 0 5n 5n 300n 1u)
Vb inb 0 PULSE(0 5 0 200n 200n 300n 1u)
X1 ina outa vdda INV
X2 inb outb vddb INV
.control
tran 1n 5u
let ia = -i(vdda)
let ib = -i(vddb)
meas tran rapido avg ia from=2u to=4u
meas tran lento avg ib from=2u to=4u
print rapido  $ => 4,65 uA ±3 %
print lento  $ => 169 uA ±3 %
.endc
.end
```

Treinta y seis veces más consumo cambiando solo la pendiente. Por eso la hoja limita la **transición de la entrada** a 500 ns a 4,5 V (tabla 6.3, Δt/Δv). Además, una entrada lenta amplifica el ruido en la zona de alta ganancia y la salida puede oscilar varias veces en un flanco. Una señal lenta (un RC, un sensor, un cable largo) pasa antes por una entrada con **histéresis**, un disparador de Schmitt como el 74HC14 (capítulos 4 y 6), como recomienda TI en la hoja del 74HC74 (sección 8.3.2).

## Entradas al aire: nunca

Una entrada CMOS es la puerta de dos MOSFET: un condensador de pocos picofaradios (C_i ≤ 10 pF, tabla 6.5) con menos de 1 µA de fuga. Suelta, su tensión es la de la carga que acumule: la estática de tu mano, el acoplo con la pista de al lado, los 50 Hz de la red. **Flota**, y suele acabar a medio camino, donde conducen los dos transistores: consume corriente de cortocircuito y su salida oscila con el ruido, arrastrando a las puertas siguientes. El chip se calienta y el circuito cambia si acercas la mano. TI lo dice sin matices (74HC04, sección 9.1): «*Unused inputs must be terminated at VCC or GND*»; las salidas sin usar sí se dejan al aire.

La regla: **toda entrada CMOS va conectada a algo**. Las que no usas, a masa o a VCC; las que a veces quedan sueltas (un pulsador abierto, un conector), con *pull-up* o *pull-down*, que TI sugiere de 10 kΩ (74HC74, sección 9.2.1.2). Los pines del ATmega328P configurados como entrada son lo mismo: un pin sin usar va con su *pull-up* interno o como salida (capítulo 12).

## Familias: 74HC, 74HCT y LVC

No todo es 74HC. Tres familias que te encontrarás:

| Familia | VCC | V_IH | V_IL | Entrada admite | Hoja (TI) |
|---|---|---|---|---|---|
| 74HC | 2–6 V | 0,7·VCC (3,15 V a 4,5 V) | 0,3·VCC | hasta VCC | SCLS078H |
| 74HCT | 4,5–5,5 V | 2,0 V | 0,8 V | hasta VCC | SCLS042F |
| 74LVC (1G04) | 1,65–5,5 V | 2,0 V (a 3–3,6 V) | 0,8 V | hasta 5,5 V | SCES214AF |

La **HCT** es CMOS con umbrales de TTL: entiende un 1 desde 2 V alimentada a 5 V, a cambio de consumir hasta 2,9 mA más por cada entrada a 2,4 V (ΔI_CC, SN74HCT04, tabla 5.4). La **LVC** está pensada para 3,3 V y sus entradas **toleran 5 V**.

¿Se puede conectar una salida de 3,3 V a una entrada de 5 V, y al revés? Comparamos la V_OH garantizada de cada salida con la V_IH de cada entrada, y su tensión máxima con lo que admite la entrada (74HC a 4,5 V; LVC a 3,3 V con 16 mA; ATmega a 5 V con 20 mA; el RP2040 de la Raspberry Pi Pico, según su hoja de datos, tablas 643 y 646):

```python
salidas = {  # (V_OH mínima con carga, tensión máxima que da)
    "HC 5V": (3.98, 5.0),
    "ATmega 5V": (4.2, 5.0),
    "LVC 3V3": (2.4, 3.3),
}
entradas = {  # (V_IH, tensión máxima admitida)
    "HC 5V": (3.15, 5.5),
    "HCT 5V": (2.0, 5.5),
    "ATmega 5V": (3.0, 5.5),
    "LVC 3V3": (2.0, 5.5),
    "RP2040": (2.0, 3.8),
}

def veredicto(s, e):
    (voh, vsal), (vih, vmax) = salidas[s], entradas[e]
    if vsal > vmax:
        return "DAÑA"
    return f"{voh - vih:+.2f}" if voh >= vih else "FALLA"

for s in salidas:
    print(s, [veredicto(s, e) for e in entradas])
```

```text
HC 5V ['+0.83', '+1.98', '+0.98', '+1.98', 'DAÑA']
ATmega 5V ['+1.05', '+2.20', '+1.20', '+2.20', 'DAÑA']
LVC 3V3 ['FALLA', '+0.40', 'FALLA', '+0.40', '+0.40']
```

**De 5 V a 3,3 V**, el problema es la tensión: 5 V en el RP2040 (máximo absoluto IOVDD + 0,5 = 3,8 V) lo dañan; con una entrada tolerante, bien; si no, hay que adaptar niveles (capítulo 6). **De 3,3 V a 5 V**, el problema es el umbral: 2,4 V no llegan a los 3,15 V de un HC ni a los 3,0 V del ATmega. Con poca carga, la LVC da VCC − 0,1 V (3,2 V) y el ATmega lo entenderá *en tu mesa*, hasta el día en que la alimentación baje un poco o el pin cargue algo más: el clásico fallo intermitente. Solución: un HCT en medio o un adaptador.

## Diodos de protección y *latch-up*

Cada entrada y cada salida llevan dos diodos de protección, hacia VCC y hacia masa (74HC74, sección 8.3.3): por encima de VCC + 0,6 V, el superior conduce y descarga el exceso en la alimentación. Son para descargas electrostáticas, no para corriente continua: ±20 mA como mucho en el 74HC04 (I_IK, tabla 6.1).

De ahí salen dos fallos. La **alimentación parásita**: un chip apagado que recibe 5 V en una entrada se alimenta a medias por el diodo, y se enciende un LED que no debería o arranca en un estado raro. Una resistencia en serie lo limita: con 10 kΩ, 5 V en un chip de 3,3 V meten (5 − 3,3 − 0,6)/10 kΩ ≈ 0,11 mA en su alimentación. Las entradas LVC no llevan ese diodo hacia VCC (por eso toleran 5,5 V y especifican I_off). Y el ***latch-up***: los transistores P y N forman sin querer un tiristor parásito (PNPN) que una corriente grande por los diodos puede disparar, dejando un cortocircuito entre VCC y masa hasta quitar la alimentación. Se ensaya según JESD78 (la LVC garantiza más de 100 mA), pero la regla es simple: **ninguna entrada fuera de 0…VCC sin limitar su corriente**.

## *Fan-out* en CMOS

El *fan-out* (cuántas entradas gobierna una salida) era en TTL una cuenta de corrientes. En CMOS, con menos de 1 µA por entrada, el límite es dinámico: cada entrada añade hasta 10 pF. El 74HC151 publica sus retardos con 50 pF y con 150 pF de carga (TI SCLS110F, tablas 5.5 y 5.6): de una entrada de datos a la salida, a 4,5 V y 25 °C, 39 ns y 51 ns como máximo:

```python
pendiente = (51 - 39) / (150 - 50)
print(round(pendiente, 2), "ns/pF")  # => 0.12 ns/pF
print(round(39 + pendiente * (10 * 10 + 20 - 50)), "ns")  # => 47 ns
```

Diez entradas más 20 pF de pistas (120 pF) llevan el retardo de 39 a unos 47 ns: el *fan-out* de CMOS se paga en **velocidad** y en flancos lentos. Para repartir un reloj a muchas entradas se pone un *buffer* en medio.

## En la mesa

Vas a buscar el umbral de un inversor real y a ver la corriente de cortocircuito. Material: un 74HC04, un potenciómetro de 10 kΩ, un LED rojo, 1 kΩ, un condensador de 100 nF y la placa Arduino como fuente de 5 V.

![Esquema eléctrico del montaje con un 74HC04. +5 V pasa por un multímetro en mA hasta la patilla 14 (VCC); entre ese punto y masa hay un condensador de 100 nF, y la patilla 7 (GND) va a masa. Un potenciómetro de 10 kΩ entre +5 V y masa lleva su cursor a la patilla 1 (1A). La patilla 2 (1Y) va a una resistencia de 1 kΩ y a un LED con el cátodo a masa. Las entradas sin usar, patillas 3 (2A), 5 (3A), 9 (4A), 11 (5A) y 13 (6A), van unidas a masa.](figures/02-hc04-bench.svg "Montaje para buscar el umbral de un inversor del 74HC04")

El multímetro va en serie con el pin 14, en mA, y las cinco entradas sin usar, a masa. El condensador de 100 nF entre 14 y 7 es el **desacoplo**: la reserva de carga para los picos de cada conmutación.

Con el potenciómetro a 0 V, el LED luce. Con un LED rojo de unos 2 V y la V_OH de la tabla (de 3,98 V con 4 mA a 4,4 V con poca carga), el multímetro debe marcar entre 2 y 2,4 mA:

```python
print(round((3.98 - 2.0) / 1e3 * 1e3, 2), round((4.4 - 2.0) / 1e3 * 1e3, 2))  # => 1.98 2.4
```

Sube despacio el potenciómetro midiendo el pin 1 con otro multímetro (o alternando) y anota la tensión a la que se apaga el LED. La hoja solo garantiza que estará entre V_IL y V_IH (a 5 V, unos 1,5 y 3,5 V); en el modelo genérico, 2,5 V. La de tu chip es la que midas. Justo en el umbral, la corriente de alimentación sube por encima de la del LED (en el modelo, un pico de 1,7 mA; el 74HC04 no publica el suyo) y el LED puede titilar: la zona prohibida en directo. No lo dejes ahí mucho rato: es una entrada lenta, lo que la hoja prohíbe.

## Avería

Un compañero usa dos inversores de un 74HC04 en un generador de pulsos y deja el resto del chip sin conectar. Funciona a ratos: la frecuencia cambia sola y, si acerca la mano, el LED de la salida titila. El chip está templado. Con el LED apagado, el chip consume unos 2 mA, cuando debería quedarse en microamperios.

<details class="ej" markdown="1">
<summary>¿Qué le pasa y cómo lo confirmas?</summary>

Las **cuatro entradas sin usar están al aire**: flotan hacia la zona prohibida, cada inversor conduce corriente de cortocircuito (los miliamperios, frente a los 2 µA garantizados) y sus salidas oscilan con los 50 Hz y con tu mano. Esa conmutación espuria mete picos en la alimentación y acopla ruido a los dos inversores en uso: por eso cambia la frecuencia.

Para confirmarlo, une a masa las entradas sin usar una a una: cada una baja la corriente de reposo, y con todas se queda en microamperios. El arreglo es el de la hoja de datos: entradas sin usar a masa o a VCC, y 100 nF de desacoplo junto al chip. Si después sigue raro, cámbialo: es el componente más barato del circuito.
</details>

## Resumen

- El **inversor CMOS** (P arriba, N abajo) solo consume fugas en reposo: menos de 2 µA el 74HC04 a 25 °C.
- Su **curva de transferencia** amplifica alrededor del umbral V_M y regenera fuera de él.
- Los márgenes salen de la hoja de datos (74HC04 a 4,5 V: V_IH = 3,15 V, V_IL = 1,35 V) y la carga se los come.
- La potencia dinámica es **(C_pd + C_L)·V²·f**: crece con la frecuencia y con el cuadrado de la tensión.
- Los flancos lentos y las entradas a medio camino gastan **corriente de cortocircuito** y oscilan: las señales lentas pasan por un Schmitt, y **ninguna entrada CMOS va al aire**.
- **3,3 V a 5 V** falla por umbral (usa HCT o un adaptador); **5 V a 3,3 V** daña si la entrada no es tolerante. Los diodos de protección no son para corriente continua: limítala.
- El *fan-out* de CMOS se paga en retardo: unos 0,12 ns por picofaradio en el 74HC151.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué la potencia dinámica no depende de la resistencia de los transistores, si es en ellos donde se disipa?</summary>

Porque cargar un condensador a través de una resistencia disipa siempre C·V²/2, sea la resistencia grande o pequeña: una grande deja pasar poca corriente durante más tiempo, y la integral de I²R sale igual. La resistencia cambia la *velocidad* (la τ = R·C del flanco), no la energía. Indirectamente sí cuenta: un flanco más lento hace consumir más corriente de cortocircuito a la puerta siguiente.
</details>

<details class="ej" markdown="1">
<summary>2. Un 74HC08 gobierna 8 entradas de 74HC a 8 MHz, con 15 pF de pistas, a 5 V. ¿Qué potencia disipa esa puerta y qué temperatura gana el chip si es la única que conmuta (DIP, R_θJA ≈ 61 °C/W)?</summary>

Carga: 8 × 10 pF + 15 pF = 95 pF; C_pd = 20 pF (hoja SCLS081J):

```python
cpd, cl, v, f = 20e-12, 8 * 10e-12 + 15e-12, 5.0, 8e6
p = (cpd + cl) * v**2 * f
print(round(p * 1e3, 1), "mW", round(p * 61, 2), "°C")  # => 23.0 mW 1.4 °C
```

23 mW y poco más de un grado. El 80 % lo pone la carga, no la puerta: en un bus con muchas entradas, el consumo lo dominan cables y entradas.
</details>

<details class="ej" markdown="1">
<summary>3. Conectas un sensor con salida de 3,3 V (push-pull) a un pin del ATmega328P a 5 V. En tu mesa lee bien; en la de un cliente, a veces lee 0 cuando el sensor manda 1. ¿Por qué, y qué dos soluciones propones?</summary>

El ATmega a 5 V exige V_IH = 0,6·VCC = 3,0 V (DS40002061B, tabla 30-1): un 1 de 3,3 V le saca solo 0,3 V, en el mejor caso. Con la alimentación del sensor un 5 % baja (3,1 V), algo de carga en su salida o el ATmega a 5,25 V (V_IH = 3,15 V, que USB permite), el margen desaparece y el ruido hace el resto.

Soluciones: (1) un 74HCT en medio (V_IH = 2,0 V a 5 V) o un adaptador de niveles con MOSFET (capítulo 6); (2) si el sensor tiene salida de drenador abierto y su hoja admite 5 V en ese pin, *pull-up* a 5 V. «Funciona en mi mesa» no es un margen.
</details>
