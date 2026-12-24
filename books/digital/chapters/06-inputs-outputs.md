# Entradas y salidas

Dentro de un chip, un 0 y un 1 son tensiones bien educadas. Fuera hay un pulsador que rebota, un cable de un metro que capta el motor de al lado, un sensor que vive a 3,3 V y un LED que pide corriente. Casi todas las averías raras de un montaje digital pasan en esa frontera: entradas que leen lo que quieren, salidas que se calientan, chips de 3,3 V que mueren conectados a 5 V.

En este capítulo vas a diseñar esa frontera con números: el valor de un *pull-up*, las salidas *push-pull*, de drenador abierto y triestado (la base del I2C del capítulo 22), la corriente que puedes sacar de un pin, cómo adaptar niveles entre 3,3 V y 5 V, para qué sirve una entrada Schmitt, cómo proteger una entrada y, otra vez, el rebote, ahora en hardware.

## Una entrada CMOS no sabe estar sola

Una entrada CMOS es la puerta de dos MOSFET (capítulo 2): unos picofaradios con una fuga de microamperios. El 74HC14 de Texas Instruments da como máximo ±1 µA de fuga y 10 pF de capacidad de entrada (hoja de datos SCLS085L, tabla 5.5); el ATmega328P, 1 µA de fuga (hoja de datos de Microchip DS40002061B, tabla 30-1). Sin nada conectado, esa entrada está a la tensión que deje la última carga, el ruido o el dedo que se acerca: lee al azar y, cerca de la mitad, consume (capítulo 2).

Un pulsador suelto no fija nada. Por eso todo lo que se puede desconectar lleva una resistencia que da a la entrada un valor por defecto: hacia la alimentación (***pull-up***) o hacia masa (***pull-down***).

![Dos esquemas de un pulsador con su resistencia. A la izquierda, pull-up: +5 V, una resistencia «R pull-up» hasta el nudo de la entrada y, del nudo a masa, el pulsador; suelto = 1, pulsado = 0. A la derecha, pull-down: +5 V, el pulsador hasta el nudo de la entrada y, del nudo a masa, una resistencia «R pull-down»; suelto = 0, pulsado = 1.](figures/06-pull-up-pull-down.svg "Pull-up y pull-down: la resistencia fija el valor cuando el pulsador está suelto")

El *pull-up* con el pulsador a masa es el más habitual: el ATmega lo lleva dentro, y la masa es más fácil de llevar por la placa.

## *Pull-up* y *pull-down*: qué valor

Una resistencia **pequeña** gasta corriente mientras el pulsador está cerrado (5 V/R). Una **grande** sube despacio (la capacidad del pin y del cable se carga a través de ella), deja que la fuga de la entrada le robe tensión y se deja vencer por el ruido. Calcula las tres cosas con la fuga máxima de 1 µA y 100 pF de capacidad, una **suposición** razonable para un pin y un cable corto (los largos tienen más). El tiempo de subida es lo que tarda el RC (capítulo 14 de *Circuitos*) en llegar de 0 V a 3,0 V, desde donde el ATmega garantiza un «1» (0,6·VCC, tabla 30-1):

```python
import math

VCC, VIH = 5.0, 0.6 * 5.0
FUGA = 1e-6          # fuga máxima de la entrada
C = 100e-12          # pin + cable corto (supuesto)
for r in (1e3, 4.7e3, 10e3, 50e3, 1e6):
    i_pulsado = VCC / r * 1000                             # mA
    v_suelto = VCC - r * FUGA                              # V
    t_subida = r * C * math.log(VCC / (VCC - VIH)) * 1e6   # µs hasta VIH
    print(f"{r/1e3:>6.1f} kΩ: {i_pulsado:5.2f} mA  {v_suelto:.2f} V  {t_subida:6.2f} µs")

print(round(10e3 * C * math.log(VCC / (VCC - VIH)) * 1e9))  # => 916
```

```text
   1.0 kΩ:  5.00 mA  5.00 V    0.09 µs
   4.7 kΩ:  1.06 mA  5.00 V    0.43 µs
  10.0 kΩ:  0.50 mA  4.99 V    0.92 µs
  50.0 kΩ:  0.10 mA  4.95 V    4.58 µs
1000.0 kΩ:  0.01 mA  4.00 V   91.63 µs
```

Con 1 MΩ, la fuga de una sola entrada baja el «1» a 4 V. Con 1 kΩ, el pulsador cerrado gasta 5 mA, mucho para un aparato a pilas. Entre **4,7 y 10 kΩ** está el compromiso habitual. La simulación de los 10 kΩ (el pulsador se abre en t = 1 µs) lo confirma:

```spice
Subida de una entrada con pull-up de 10 k y 100 pF
V1 vcc 0 5
R1 vcc in 10k
C1 in 0 100p
S1 in 0 ctl 0 PULS
Vctl ctl 0 PWL(0 1 1u 1 1.001u 0)
.model PULS SW(VT=0.5 VH=0.1 RON=0.1 ROFF=1G)
.control
tran 1n 10u
meas tran t3v when v(in)=3 rise=1
let tsub = t3v - 1.0005u
print tsub  $ => 916 ns ±2 %
.endc
.end
```

El ***pull-up* interno** del ATmega328P mide entre **20 y 50 kΩ** (R_PU, tabla 30-1): es un transistor, no una resistencia de precisión. Para un pulsador junto al chip sobra. Con un cable largo o ruido cerca, es débil: tarda cinco veces más en subir y el ruido acoplado al cable necesita cinco veces menos corriente para moverlo. Ahí va una resistencia externa de 4,7–10 kΩ (es la avería del capítulo). El I2C es el caso extremo: su *pull-up* se calcula con la capacidad del bus (capítulo 22).

## *Push-pull*, drenador abierto y triestado

La salida normal CMOS es ***push-pull***: un MOSFET de canal P la lleva a VCC para dar un 1 y uno de canal N a masa para dar un 0. Es rápida, pero **dos salidas *push-pull* no se pueden unir**: si una da 1 y otra 0, los dos MOSFET que conducen cortocircuitan VCC con masa.

Una salida de **drenador abierto** (*open-drain*; con BJT, colector abierto) solo tiene el MOSFET de abajo: tira a 0 o suelta. El 1 lo pone un *pull-up* compartido, y varias salidas pueden ir al mismo cable:

![Esquema de un bus de drenador abierto. Una resistencia «R pull-up» une +5 V con el cable del bus. Del bus cuelgan tres salidas, chip A, chip B y chip C, cada una con un único MOSFET de canal N: el drenador al bus y la fuente a masa; su puerta, gobernada por el chip, tira el bus a 0 o lo suelta.](figures/06-open-drain-bus.svg "Drenador abierto: cada chip solo puede tirar a 0; el 1 lo pone el pull-up")

El cable vale 1 solo si **todas** sueltan y 0 en cuanto **una** tira: una **AND cableada** sin puertas, en la que nadie puede dañar a nadie. Es lo que necesita un bus donde varios hablan por turnos, detectan si otro habla o piden esperar sujetando la línea: el I2C (capítulo 22). El precio es la subida, que es un RC.

La salida **triestado** añade un tercer estado, **alta impedancia** (Z): los dos MOSFET abiertos, como si el chip no estuviera. El 74HC125 (SCLS104F) tiene cuatro *buffers* así, cada uno con una patilla OE que, a 0, lo habilita. Sirve para buses rápidos compartidos si la lógica garantiza que **solo uno** se habilita a la vez, como el MISO del SPI (capítulo 21).

Los pines del ATmega328P son *push-pull* con los tres estados (tabla 14-1 de su hoja de datos): con DDxn = 0 el pin es entrada, en alta impedancia o con *pull-up*. Para imitar un drenador abierto se deja PORTxn = 0 y se cambia solo DDxn: 1 tira a masa, 0 suelta. Así se hace un I2C por software.

## Gobernar cargas desde un pin

La hoja de datos del ATmega328P da dos tipos de número (sección 30.1 y tabla 30-1):

- **Máximos absolutos**: 40 mA por pin y 200 mA por los pines VCC y GND. No son de trabajo: a partir de ahí el chip puede dañarse.
- **Condiciones de prueba**: con 5 V y 20 mA, la salida alta garantiza al menos 4,2 V y la baja como mucho 0,9 V (hasta 85 °C). Las notas 3 y 4 añaden límites por grupos: lo que dan PC0–PC5 y PD0–PD4, por un lado, y PB0–PB5 y PD5–PD7, por otro, no debe pasar de 150 mA; lo que absorbe cada grupo de la nota 4, de 100 mA.

De los 4,2 V con 20 mA sale una resistencia equivalente de salida de, como mucho, unos 40 Ω (una aproximación lineal del peor caso; a temperatura ambiente el pin es mejor). Con ella, un LED rojo de 5 mm (el WP7113ID de Kingbright cae 1,9 V típicos y 2,3 V como máximo a 10 mA) y 270 Ω ±5 %:

```python
R_PIN = (5.0 - 4.2) / 0.020                 # peor caso a 85 °C
print(round(R_PIN))  # => 40

corrientes = [(5.0 - vf) / (r + rp) * 1000
              for vf in (1.9, 2.3) for r in (270 * 0.95, 270 * 1.05) for rp in (0, R_PIN)]
print(f"{min(corrientes):.1f} a {max(corrientes):.1f} mA")  # => 8.3 a 12.1 mA

# Dos salidas push-pull unidas, una a 1 y otra a 0, con ese peor caso:
print(round(5.0 / (2 * R_PIN) * 1000))  # => 63
```

Entre 8 y 12 mA, lejos de los 20 mA de prueba. La última línea es un aviso: dos pines enfrentados pasarían de los 40 mA de máximo absoluto incluso con el peor transistor.

Un 74HC es más débil: ±25 mA de máximo absoluto por salida y ±50 mA por VCC y GND (74HC14, tabla 5.1), y su VOH solo está garantizado con 4 mA: para un LED, unos 4 mA. Lo que pida más (un relé, un motor, una tira de LED) lo gobierna un **transistor**, como en el capítulo 26 de *Circuitos*, con su diodo si es una bobina.

## Adaptar niveles entre 3,3 V y 5 V

Cada vez más chips viven a 3,3 V (sensores, módulos de radio, una Raspberry Pi Pico). Unirlos al ATmega a 5 V falla de dos maneras:

- **De 5 V a 3,3 V, se rompe.** El RP2040 no admite en un pin más de IOVDD + 0,5 V (*RP2040 Datasheet*, sección 5.5.3.1). Los 5 V entran por su diodo de protección hacia VCC (sección «Proteger una entrada»).
- **De 3,3 V a 5 V, funciona a veces.** El RP2040 garantiza un «1» de al menos 2,62 V (tabla 646); el ATmega a 5 V solo garantiza leer «1» desde 3,0 V. En ese hueco de 0,38 V, el resultado depende del chip y de la temperatura.

Para **bajar**, un **divisor** basta. Con 1,8 kΩ arriba y 3,3 kΩ abajo:

```python
r_arriba, r_abajo, c_entrada = 1.8e3, 3.3e3, 10e-12
v_salida = 5 * r_abajo / (r_arriba + r_abajo)
r_thevenin = r_arriba * r_abajo / (r_arriba + r_abajo)
print(f"{v_salida:.2f} V")  # => 3.24 V
print(f"{5 / (r_arriba + r_abajo) * 1000:.2f} mA en reposo a 1")  # => 0.98 mA en reposo a 1
print(f"{2.2 * r_thevenin * c_entrada * 1e9:.0f} ns de subida (10-90 %)")  # => 26 ns de subida (10-90 %)
```

Vale para una UART o un SPI de pocos MHz. Para **subir**, un *buffer* de la serie **74HCT** alimentado a 5 V: sus umbrales son de TTL, VIH = 2,0 V (SN74HCT04, SCLS042F, tabla 5.2), y con los 2,62 V del RP2040 quedan 0,62 V de margen (capítulo 2). Para un bus de drenador abierto en los dos sentidos, como el I2C, el circuito clásico es un **MOSFET de canal N** con la puerta a 3,3 V y un *pull-up* en cada lado (capítulo 22). Y hay **traductores integrados** con dos alimentaciones: el SN74LVC1T45 (SCES515N), con una patilla que fija el sentido, o el TXS0108E (SCES642L), que lo detecta solo, con condiciones que hay que leer en su hoja de datos.

## Entradas Schmitt

Una entrada normal tiene un umbral. Si la señal lo cruza despacio y con ruido, lo cruza muchas veces, y la salida da una ráfaga donde había un cambio. Por eso las hojas de datos limitan la transición de las entradas: el 74HC161 pide flancos de menos de 500 ns a 4,5 V (SCLS297D, condiciones recomendadas) y avisa de que, si no, puede contar dos veces.

Una entrada **Schmitt** tiene dos umbrales: sube a 1 al pasar de VT+ y no vuelve a 0 hasta bajar de VT−. La diferencia es la **histéresis** (ΔVT): el ruido menor que ella no hace rebotar la salida. El 74HC14 a 4,5 V da VT+ típico de 2,5 V y VT− típico de 1,6 V; la histéresis es típicamente de 0,9 V y como mínimo de 0,4 V (tabla 5.5). Sobre una rampa lenta de 1 ms con 0,45 V de ruido de pico (con los umbrales estimados para 5 V que verás en la sección del rebote):

```python
import math

def senal(t):        # rampa de 0 a 5 V en 1 ms con ruido
    return (5 * t / 1e-3 + 0.3 * math.sin(2 * math.pi * 47e3 * t)
            + 0.15 * math.sin(2 * math.pi * 131e3 * t))

def cambios(muestras, sube, baja):     # sube == baja: un solo umbral
    salida = n = 0
    for v in muestras:
        if (salida == 0 and v > sube) or (salida == 1 and v < baja):
            salida, n = 1 - salida, n + 1
    return n

muestras = [senal(k * 10e-9) for k in range(100_000)]     # cada 10 ns
print(cambios(muestras, 2.5, 2.5))  # => 15
print(cambios(muestras, 2.77, 1.73))  # => 1
```

Quince cambios con un umbral, uno con histéresis. Los pines del ATmega328P tienen un Schmitt a la entrada (sección 14.2.5 y figura 14-2 de su hoja de datos), y el termostato del capítulo 18 usará la misma idea en software.

## Proteger una entrada

Toda entrada CMOS lleva **diodos de protección** a VCC y a masa (figura 14-1 de la hoja de datos del ATmega): si la entrada pasa de VCC + 0,6 V o baja de −0,6 V, conducen. Son para picos breves: el 74HC14 admite como máximo ±20 mA por ellos (I_IK, tabla 5.1), y el ATmega no garantiza nada fuera de −0,5 V a VCC + 0,5 V (sección 30.1).

Si una entrada puede recibir más tensión de la debida (un cable que sale de la placa, una señal de 12 V), se pone una **resistencia en serie**: para 12 V y 1 mA en un 74HC a 5 V, R ≥ (12 − 5 − 0,6)/1 mA ≈ 6,4 kΩ, así que 10 kΩ. Esa corriente entra en el **VCC** del chip: si el circuito consume menos, la alimentación sube, y con la fuente apagada la entrada llega a alimentar el chip por el diodo. Contra las descargas electrostáticas, el 74HC14 aguanta ±2000 V con el modelo del cuerpo humano (tabla 5.2); las entradas que salen al mundo llevan protecciones externas, del libro previsto *Diseño de placas*.

## El rebote otra vez: en hardware o en software

En el capítulo 18 de *Circuitos* filtraste el rebote con un RC; en el 5, con una máquina de estados. La versión hardware completa es RC + Schmitt:

![Esquema del antirrebote en hardware. De +5 V, R1 de 10 kΩ hasta el nudo a; de a, R2 de 10 kΩ hasta el nudo c, que es la entrada de un inversor Schmitt del 74HC14, cuya salida es la salida del circuito. El pulsador va del nudo a a masa y el condensador C de 1 µF, del nudo c a masa.](figures/06-rc-schmitt-debounce.svg "RC + Schmitt: el condensador filtra el rebote y la histéresis limpia el flanco")

Suelto, C se carga a 5 V. Al pulsar, se descarga por R2 (τ = R2·C) y la salida sube cuando C baja de VT−. Al soltar, se carga por R1 + R2 (τ doble) y la salida baja cuando C pasa de VT+. Un rebote dura décimas de milisegundo: C apenas se mueve, y la histéresis se come el resto.

La hoja de datos da los umbrales a 4,5 V y a 6 V, no a 5 V. Interpolar entre las dos columnas es una estimación, pero el margen entre mínimo y máximo es tan grande que domina cualquier error de esa estimación:

```python
import math

def a_5v(v45, v6):                  # estimación lineal entre las columnas de 4,5 V y 6 V
    return v45 + (v6 - v45) * (5 - 4.5) / (6 - 4.5)

VT_SUBE = [a_5v(1.55, 2.1), a_5v(2.5, 3.3), a_5v(3.13, 4.2)]    # mín, típ, máx
VT_BAJA = [a_5v(0.9, 1.2), a_5v(1.6, 2.0), a_5v(2.45, 3.2)]
print([round(v, 2) for v in VT_SUBE])  # => [1.73, 2.77, 3.49]
print([round(v, 2) for v in VT_BAJA])  # => [1.0, 1.73, 2.7]

def retardos_ms(r1, r2, c):
    pulsar = [r2 * c * math.log(5 / v) * 1e3 for v in VT_BAJA]
    soltar = [(r1 + r2) * c * math.log(5 / (5 - v)) * 1e3 for v in VT_SUBE]
    return [round(t, 1) for t in pulsar], [round(t, 1) for t in soltar]

print(retardos_ms(10e3, 10e3, 1e-6))  # => ([16.1, 10.6, 6.2], [8.5, 16.1, 23.9])
```

Con 1 µF, la salida reacciona entre 6 y 16 ms después de pulsar y entre 8,5 y 24 ms después de soltar: más que un rebote y menos de lo que nota una persona. La simulación, con un pulsador que rebota al cerrar (de 1 a 2 ms) y al abrir:

```spice
Antirrebote RC con pulsador que rebota
V1 vcc 0 5
R1 vcc a 10k
R2 a c 10k
C1 c 0 1u IC=5
S1 a 0 ctl 0 PULS
Vctl ctl 0 PWL(0 0 1m 0 1.001m 1 1.2m 1 1.201m 0 1.5m 0 1.501m 1 1.6m 1 1.601m 0 2m 0 2.001m 1 50m 1 50.001m 0 50.3m 0 50.301m 1 50.5m 1 50.501m 0 120m 0)
.model PULS SW(VT=0.5 VH=0.1 RON=0.1 ROFF=1G)
.control
tran 10u 120m uic
meas tran tbaja when v(c)=1.733 fall=1
meas tran tsube when v(c)=2.767 rise=1
meas tran vrebote find v(c) at=2m
let retbaja = tbaja - 1m
let retsube = tsube - 50.5m
print vrebote  $ => 4,86 V ±2 %
print retbaja  $ => 11,3 ms ±2 %
print retsube  $ => 15,7 ms ±2 %
.endc
.end
```

Al acabar los rebotes, C sigue en 4,86 V, lejos de cualquier umbral. La salida cambia una vez, a los 11,3 ms (algo más que los 10,6 ideales, porque C se recargó durante los rebotes), y otra al soltar.

¿Hardware o software? Con microcontrolador, casi siempre **software** (capítulo 5): cero componentes. El hardware gana cuando la señal va a algo que no filtra: el reloj de un 74HC161 (capítulo 4), una interrupción (capítulo 13) o un cable largo y ruidoso.

## En la mesa

Monta el antirrebote con un 74HC14 alimentado por los 5 V del USB de tu placa (VCC en la patilla 14, masa en la 7, la entrada 1A en la 1 y la salida 1Y en la 2) y un LED rojo con 680 Ω de la salida a masa. Une a masa **las cinco entradas que no usas** (patillas 3, 5, 9, 11 y 13) y pon 100 nF entre las patillas 14 y 7, junto al chip.

**A cámara lenta**, con C = 100 µF (electrolítico, negativo a masa): τ al pulsar es de 1 s. Cronometra con el móvil cuánto tarda el LED en encenderse al pulsar y en apagarse al soltar (tras mantenerlo pulsado más de cinco segundos, para que C se descargue). **De verdad**, con C = 1 µF: el LED parece instantáneo; con el analizador lógico (capítulo 19) u osciloscopio, captura a la vez el pulsador y la salida y mide el retardo.

| Medida | Valor esperado | Margen razonable |
|---|---|---|
| Tensión en C, suelto | la del USB, unos 5 V | la norma USB 2.0 admite 4,75–5,25 V |
| Retardo al pulsar, C = 100 µF | 1,06 s típico | 0,5–1,9 s (umbrales y C ±20 %) |
| Retardo al soltar, C = 100 µF | 1,6 s típico | 0,7–2,9 s |
| Retardo al pulsar, C = 1 µF | 10,6 ms típico | 5–19 ms |
| Corriente del LED | unos 4 mA | 3,1–4,8 mA |

Los márgenes salen de `retardos_ms` con los umbrales extremos y C ±20 %; la corriente del LED, de su V_F (1,9–2,3 V), 680 Ω ±5 % y el VOH garantizado del 74HC14 con 4 mA (3,84 V a 4,5 V), unos 165 Ω de salida en el peor caso. Dos 74HC14 pueden dar retardos muy distintos y estar los dos dentro de su hoja de datos.

## Avería

Pones un pulsador a 1,5 m de la placa, con dos cables sueltos, entre PD2 y masa, con el *pull-up* interno. En la mesa funciona; junto al ventilador del proyecto 15, el programa cuenta pulsaciones que nadie ha hecho, sobre todo al arrancar el motor. El multímetro en PD2, suelto, marca 4,99 V estables. En otra placa con el mismo montaje marca 1,8 V que bailan al acercar la mano, y las pulsaciones fantasma salen con el motor apagado.

<details class="ej" markdown="1">
<summary>Diagnóstico y arreglo</summary>

**Son dos fallos.** En la segunda placa la entrada **flota**: 1,8 V que cambian con la mano los da una capacidad cargada al azar, no una resistencia. El *pull-up* no está activo: falta `PORTD |= _BV(PD2);`, se escribió en `DDRD` o un `PORTD = valor;` posterior lo borró (capítulo 12).

En la primera el *pull-up* funciona, pero son 20–50 kΩ sujetando un cable de 1,5 m que recoge los picos del motor. Un pico de nanosegundos no lo ve el multímetro, que promedia, pero el sincronizador del pin (capítulo 12) puede capturarlo como un 0. Se ve con el analizador lógico o el osciloscopio, disparando en el flanco de bajada de PD2. El arreglo es bajar la impedancia y filtrar: 4,7 kΩ de *pull-up* externo y 100 nF a masa, los dos junto al pin, cable trenzado con su masa, el antirrebote por software del capítulo 5, y el cable lejos del motor.
</details>

## Resumen

- Una entrada CMOS al aire flota. Todo lo que se desconecta lleva *pull-up* o *pull-down*: 4,7–10 kΩ para un pulsador (corriente, fuga y tiempo de subida). El interno del ATmega, de 20–50 kΩ, es débil para cables largos.
- ***Push-pull*** no se une con otra salida. **Drenador abierto** comparte cable con un *pull-up* (AND cableada, I2C). **Triestado** añade la alta impedancia para buses rápidos.
- Del ATmega, 40 mA por pin y 200 mA en total son máximos absolutos; se trabaja con la condición de prueba (20 mA) y los límites por grupo. De un 74HC, unos 4 mA. Lo demás, con transistor.
- 5 V hacia 3,3 V rompe; 3,3 V hacia 5 V funciona a veces: divisor, 74HCT, MOSFET bidireccional o traductor.
- La **histéresis** limpia señales lentas o ruidosas; los umbrales del 74HC14 varían mucho entre chips.
- Los diodos de protección son para picos: con tensiones ajenas, resistencia en serie.
- Rebote: RC + Schmitt si la señal va a hardware que no filtra; con microcontrolador, software.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué el I2C usa drenador abierto y no <em>push-pull</em>, si es más rápido?</summary>

Porque varios dispositivos manejan el mismo cable: se turnan en SDA, el esclavo puede sujetar SCL a 0 para pedir tiempo y dos maestros pueden hablar a la vez. Con *push-pull*, un 1 contra un 0 es un cortocircuito (más de 60 mA con el peor transistor del ATmega). Con drenador abierto, el 0 gana sin daño, y quien escribe un 1 puede leer el cable y descubrir que otro escribe un 0: así se arbitra. Se pierde velocidad en la subida, un RC (capítulo 22).
</details>

<details class="ej" markdown="1">
<summary>2. Un sensor de 3,3 V con salida <em>push-pull</em> manda una señal de 1 kHz a un pin del ATmega a 5 V. ¿Qué pones en medio?</summary>

En ese sentido no se rompe nada, pero el «1» no está garantizado: si el sensor da como mínimo algo como los 2,62 V del RP2040, queda por debajo de los 3,0 V del ATmega. Lo robusto es una puerta 74HCT alimentada a 5 V: VIH de 2,0 V y salida de 5 V completos; a 1 kHz la velocidad da igual. En el sentido contrario bastaría el divisor de 1,8 y 3,3 kΩ. La regla: compara el VOH mínimo del que emite con el VIH mínimo del que recibe.
</details>

<details class="ej" markdown="1">
<summary>3. Haces el antirrebote hardware para el reloj de un 74HC161 con un 74HC04 en lugar de un 74HC14. ¿Qué pasa?</summary>

La rampa lenta cruza el único umbral del 74HC04 muy despacio, y el ruido la hace cruzar varias veces: una ráfaga de flancos, y el contador salta varios números. Además, el 74HC04 pide flancos de menos de 500 ns a 4,5 V, y con una rampa de milisegundos sus dos MOSFET de entrada conducen a la vez mucho tiempo. Con al menos 0,4 V de histéresis, el 74HC14 ignora el ruido menor que eso.
</details>
