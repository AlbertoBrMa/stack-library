# Proyecto de mesa: placa con averías sembradas

Toda esta parte ha ido montando un método: el ciclo de síntoma, hipótesis, medida y conclusión (capítulo 12), los instrumentos para hacer esas medidas (capítulo 13), la lectura de una placa (capítulo 14) y las trampas de medir dentro del circuito (capítulo 15). En este proyecto lo pones todo en práctica sobre dos placas que conoces a fondo, las de *Diseño de placas*: la del **ATmega328P** (capítulo 16 de aquel libro) y la del **buck de referencia** (capítulo 11). Otra persona siembra averías en ellas, una cada vez, sin decirte cuál, y tú las diagnosticas con el método, apuntando cada medida y su predicción en el cuaderno.

Las seis averías son de las que se ven en la vida real: un condensador del cristal que no se montó, una resistencia de reset con el valor equivocado por un error de lectura de su código, una soldadura fría en el filtro de AVCC, un puente de estaño entre dos patillas del microcontrolador, el diodo del buck abierto y un condensador de salida con la ESR disparada. Cada una tiene sus medidas esperadas calculadas o simuladas (ngspice para el buck, simavr para el firmware de diagnóstico del ATmega), y la solución explicada, plegada al final. Repasa antes los capítulos 24 y 25 de *Diseño de placas* (primer encendido, diseño para probar y reparar) y el 8 de *Electrónica de potencia* (el driver del buck).

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA, y sin mirar la solución hasta haber escrito tu diagnóstico en el cuaderno: el ejercicio es razonar con las medidas, y la tentación de saltar a la respuesta lo arruina. Necesitas a otra persona que siembre las averías. Todo funciona con baja tensión: la placa del ATmega a 5 V y la del buck a 12 V, siempre desde la **fuente de laboratorio con límite de corriente**, nunca nada conectado a la red. En el buck, no toques el MOSFET, el diodo, la bobina ni la carga en funcionamiento ni recién apagado, y conecta la pinza de masa del osciloscopio solo a TP1 o TP3 (la lengüeta del MOSFET es el nodo de conmutación). La avería del diodo abierto calienta el MOSFET: alimenta la placa solo unos segundos, lo justo para medir. Alcohol isopropílico, poca cantidad y sin llama cerca; soldador con ventilación y gafas.

## Lo que necesitas

**Las placas**: la del ATmega328P (`books/pcb/designs/atmega-board/`) y la del buck (`books/pcb/designs/buck/`), montadas y comprobadas según los capítulos 24 de *Diseño de placas* y 11 de aquel libro. Mejor si tienes dos del ATmega: una se queda sana como referencia (capítulo 15). Si no las has fabricado, las averías del ATmega se pueden sembrar en el ATmega328P en placa de prototipos de *Electrónica digital*, y las del buck, en su montaje de *Electrónica de potencia*.

**Para sembrar** (lo prepara la otra persona; cada avería se puede deshacer):

| Avería | Qué hace falta |
|---|---|
| A1, condensador del cristal ausente | desoldar C6 (15 pF, 0603) y guardarlo |
| A2, resistencia de reset equivocada | una resistencia 0603 de 10 Ω (marcada `100`) para poner en lugar de R3 (10 kΩ, `103`) |
| A3, soldadura fría en AVCC | levantar un extremo de L1 (10 µH, 0805) y dejarlo apoyado, sin estaño, sobre su pad |
| A4, puente de estaño | un puente de estaño entre las patillas 3 (GND) y 4 (VCC) del ATmega, que se retira con malla |
| B1, diodo del buck abierto | desoldar un extremo de D1 (SS34, SMA) y levantarlo |
| B2, ESR alta en la salida | levantar el terminal positivo de C4 e intercalar una resistencia de 1 Ω y ¼ W (0805) entre él y su pad |

**Instrumentos**: la fuente de laboratorio con límite de corriente (5 V y 12 V); dos polímetros, uno con resolución de 10 µV si lo tienes; el programador ISP; un adaptador USB-serie o el propio CH340C de la placa; el osciloscopio con sondas ×10 y su muelle de masa; un generador de funciones (onda cuadrada de 0–5 V a 100 kHz con ciclo de trabajo del 43 % para el buck, y de hasta unos pocos megahercios para el ATmega); la carga de 5 Ω y 10 W del capítulo 11 de *Diseño de placas*; un medidor de ESR si lo tienes; lupa, alcohol isopropílico, malla y soldador.

**El cuaderno** del capítulo 12, con una página por avería.

## Las medidas esperadas

Primero, los valores de referencia de las dos placas sanas: los de los capítulos 24 de *Diseño de placas* (ATmega) y 11 de aquel libro (buck), que esta tabla resume:

| Medida | Dónde (figura) | Placa sana | De dónde sale |
|---|---|---|---|
| Resistencia +5 V–GND sin alimentar | ATmega, J2 (1) | sube mientras se cargan 11,4 µF | capítulo 24 de *Diseño de placas* |
| Corriente por el ISP, 5 V, sin USB, 16 MHz | fuente | del orden de 10 mA (hasta unos 18) | estimación desde la hoja del ATmega328P |
| RESET en reposo | ATmega, J2-5 | 5 V | 10 kΩ a VCC |
| R3 en placa, roja en +5 V | ATmega, R3 (4) | 10,0 kΩ | capítulo 15 |
| Firma por ISP | programador | `0x1E 0x95 0x0F` | hoja de datos del ATmega328P |
| Salida del buck con 5 Ω y PWM del 43 % | buck, TP2–TP3 (2) | 5,00 V | simulación (abajo) |
| Rizado de salida | buck, TP2–TP3, con el muelle | 8,8 mV pico a pico | simulación |
| Corriente de entrada del buck | fuente de 12 V | 0,46 A | simulación |
| Valle de SW | buck, lengüeta de M1–TP1 (3) | −0,90 V | simulación |
| ESR de C4 en placa, sin alimentar | buck, C4 (5) | unos 0,03 Ω | cálculo (abajo) |

![Vista de la cara de los componentes de la placa con ATmega328P, leída de su archivo de KiCad, con seis puntos de medida numerados. 1: el conector ISP J2, por donde entra la fuente de 5 V (patilla 2 VCC, patilla 6 GND) y donde se mide RESET (patilla 5). 2: el condensador C7, junto a las patillas 3 (GND) y 4 (VCC) del ATmega, donde se siembra el puente de estaño. 3: el condensador C6 de 15 pF del cristal, en XTAL2, que se desuelda en la avería A1. 4: la resistencia R3 de reset, arriba, junto al diodo D1. 5: la bobina L1 del filtro de AVCC, con C9, que se deja sin soldar en la avería A3. 6: el condensador C1 de 10 µF junto al USB-C, el punto de medida más alejado del ATmega en el raíl de 5 V.](figures/16-atmega-faults.svg "La placa del ATmega con los puntos de medida y de siembra")

### La placa del ATmega

**A2, la resistencia de reset.** El auto-reset del cargador de arranque baja RESET a través de C4 (100 nF) cuando la DTR del CH340C cae, y R3 lo devuelve a 5 V con una constante de tiempo `R3·C4`. Según la hoja de datos del ATmega328P (tabla 29-11), un pulso de 2,5 µs (`tRST`) por debajo del umbral, que está entre 0,2 y 0,9 VCC, **garantiza** el reset. El tiempo que RESET pasa por debajo de un umbral `k·VCC`, suponiendo que la DTR cae de golpe, es `−R·C·ln(1 − k)`:

```python
import math

C4, T_RST = 100e-9, 2.5e-6

def bajo_umbral(r, k):
    """Tiempo que RESET pasa por debajo de k·VCC tras caer DTR."""
    return -r * C4 * math.log(1 - k)

for r in (10e3, 10):
    tiempos = [bajo_umbral(r, k) for k in (0.2, 0.9)]
    print(f"{r:g} Ω: de {tiempos[0] * 1e6:.2f} a {tiempos[1] * 1e6:.2f} µs")
print(bajo_umbral(10, 0.9) < T_RST)  # => True
print(round(5.0 / 10 * 1000), "mA para bajar RESET a 0 V con 10 Ω")  # => 500 mA para bajar RESET a 0 V con 10 Ω
```

```text
10000 Ω: de 223.14 a 2302.59 µs
10 Ω: de 0.22 a 2.30 µs
```

Con 10 kΩ, el pulso dura de 0,22 a 2,3 ms según dónde caiga el umbral de cada chip: mil veces más de lo necesario. Con 10 Ω, de 0,22 a 2,3 µs: **ni en el mejor caso** llega a los 2,5 µs que la hoja garantiza. Y el programador ISP, para entrar en modo de programación, tiene que llevar RESET a masa contra esa resistencia: medio amperio, que ninguna salida de un programador da. Lo que no cambia es la tensión de RESET en reposo, 5 V en los dos casos: la medida estática no discrimina.

**A3, la soldadura fría en AVCC.** El capítulo 16 de *Diseño de placas* estimó que por L1 apenas pasa corriente (con 1 mA y 2 Ω, 2 mV de caída), así que en la placa sana AVCC está a la tensión de VCC. Con L1 sin soldar, AVCC queda sin alimentar a través de su filtro: su tensión depende de por dónde se cuele la corriente que necesita el ADC y el puerto C (la hoja de datos no dice qué pasa con AVCC al aire) y puede variar al tocar la bobina. Lo que sí se puede predecir es cómo lo ve el firmware. Un firmware de diagnóstico que mide la referencia interna de 1,1 V (la entrada 14 del multiplexor, tabla 24-4) con AVCC como referencia, deduce AVCC de ella y lee el canal ADC0, al que llega una tensión conocida de 2,5 V (en la placa, la salida VOUT_ADC del buck, la mitad de sus 5 V). Primero, el `uart.h` común de *Electrónica digital*:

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

Las funciones de diagnóstico, en su propia cabecera:

```avr
// archivo: diag.h
// Diagnóstico del ADC: AVCC a partir de la referencia interna (1,1 V) y lectura de un canal.
#ifndef DIAG_H
#define DIAG_H
#include <avr/io.h>
#include <stdint.h>
#include <util/delay.h>

static uint16_t leer_adc(uint8_t canal) {
    ADMUX = _BV(REFS0) | canal;            // referencia AVCC, canal pedido (14 = 1,1 V interna)
    ADCSRA = _BV(ADEN) | _BV(ADPS2) | _BV(ADPS1) | _BV(ADPS0);   // reloj del ADC: 16 MHz / 128
    _delay_us(100);                        // la referencia tarda hasta 70 µs en arrancar
    ADCSRA |= _BV(ADSC);
    while (ADCSRA & _BV(ADSC)) {}
    return ADC;
}

static uint16_t avcc_mv(void) {            // código = 1,1 V · 1024 / AVCC
    return (uint16_t)(1100UL * 1024UL / leer_adc(14));
}
#endif
```

En la placa sana, con AVCC a 5 V:

```avr
// adc: ADC0 = 2,5 V
#include <avr/interrupt.h>
#include <avr/sleep.h>
#include "uart.h"
#include "diag.h"

int main(void) {
    uart_iniciar();
    printf("referencia %u\n", leer_adc(14));  // => referencia 225
    printf("AVCC %u mV\n", avcc_mv());  // => AVCC 5006 mV
    printf("ADC0 %u\n", leer_adc(0));  // => ADC0 511
    cli();
    sleep_mode();
}
```

Y con AVCC a 4,4 V, un valor **de ejemplo** de lo que podría quedar con L1 al aire (el tuyo puede ser otro, y cambiar mientras mides):

```avr
// avcc: 4,4 V
// adc: ADC0 = 2,5 V
#include <avr/interrupt.h>
#include <avr/sleep.h>
#include "uart.h"
#include "diag.h"

int main(void) {
    uart_iniciar();
    printf("referencia %u\n", leer_adc(14));  // => referencia 255
    printf("AVCC %u mV\n", avcc_mv());  // => AVCC 4417 mV
    printf("ADC0 %u\n", leer_adc(0));  // => ADC0 581
    cli();
    sleep_mode();
}
```

!!! nota "Lo que simavr simplifica"
    simavr no simula un AVCC distinto de VCC: su directiva `avcc` cambia las dos a la vez. Para el ADC da igual, porque solo mira la referencia; por eso sirve para este diagnóstico. Además, su ADC escala con 1023 en vez de con los 1024 de la hoja de datos (capítulo 16 de *Electrónica digital*): un escalón de diferencia, que no cambia nada de lo que sigue.

La lectura de 2,5 V pasa de 511 a 581, un 14 % más, y lo mismo le pasaría a **cualquier** canal: cuando todas las lecturas se desplazan en la misma proporción, el problema no son los sensores, sino la referencia. La referencia interna tiene su propia tolerancia (entre 1,0 y 1,2 V según la tabla 29-11 de la hoja de datos), así que con AVCC a 5 V su código puede estar entre 205 y 246; por eso conviene medirla en la placa buena y comparar, no fiarse del valor nominal.

```python
for v_bg in (1.0, 1.2):
    print(round(v_bg * 1024 / 5.0, 1))
```

```text
204.8
245.8
```

**A4, el puente entre las patillas 3 y 4.** Une directamente los dos planos de la placa (masa en L2, +5 V en L3). La resistencia entre raíles se queda en unos pocos miliohmios y no sube, y la fuente a 5 V con 100 mA entra en CC con unos milivoltios. Para localizarlo, la caída en el cobre del capítulo 13 tiene aquí un problema: la corriente no va por una pista sino por dos **planos**, que la reparten en abanico. Una estimación con el modelo de un plano infinito (cada plano, con su resistencia por cuadro de 0,49 mΩ, ve la corriente entrar por un punto y salir por otro; la tensión baja con el logaritmo de la distancia), inyectando 0,5 A por el ISP, con 2 mΩ de puente y vías de 0,15 mm de radio (hipótesis):

```python
import math

R_CUADRO = 1.72e-8 / 35e-6                 # Ω por cuadro (planos de 35 µm: hipótesis)
I, R_PUENTE, R_VIA = 0.5, 2e-3, 0.15       # A, Ω, mm
CORTO, ISP = (129.75, 116.2), (145.3, 129.0)   # mm, en la placa

def distancia(p, q):
    return max(math.dist(p, q), R_VIA)

d = distancia(CORTO, ISP)

def entre_raices(p):
    """Tensión +5 V–GND en el punto p: puente más la caída de los dos planos."""
    k = I * R_CUADRO / math.pi
    return I * R_PUENTE + k * (math.log(d / R_VIA) + math.log(distancia(p, CORTO) / distancia(p, ISP)))

puntos = {"J2": ISP, "C1": (105.0, 111.5), "C2": (121.5, 111.5), "C8": (126.4, 118.2),
          "C7": (126.4, 116.6), "patillas 3-4": CORTO}
for nombre, p in puntos.items():
    print(f"{nombre}: {entre_raices(p) * 1000:.2f} mV")
```

```text
J2: 1.77 mV
C1: 1.34 mV
C2: 1.29 mV
C8: 1.25 mV
C7: 1.23 mV
patillas 3-4: 1.00 mV
```

La tensión entre raíles es mínima junto al corto, como en el capítulo 13, pero las diferencias entre los condensadores son de **centésimas de milivoltio**: los planos son tan buenos conductores que casi no dejan rastro. Hace falta un polímetro de 10 µV y medir en los pads de cada condensador; y con 0,5 A y menos de 2 mV, el corto disipa menos de un milivatio, así que ni el alcohol ni la cámara lo verán. En una placa de cuatro capas, **la lupa** va antes que todo eso.

**A1, el condensador del cristal.** En el oscilador Pierce (capítulo 15 de *Diseño de placas*), el condensador de XTAL2 forma con la resistencia de salida del inversor parte del desfase que el lazo necesita para oscilar. Sin él, la carga del cristal baja y el lazo cambia: puede oscilar algo por encima de su frecuencia, a ratos, a un armónico o nada, según el chip y el cristal. Eso no se puede predecir con un número; lo que sí se predice es la consecuencia de que no haya reloj: el ATmega con los fusibles del cristal (`0xF7`) no ejecuta nada, el programador ISP no consigue leer la firma (el ISP necesita que el chip tenga reloj) y la corriente se queda muy por debajo de los 10 mA de la placa sana, porque un CMOS sin reloj casi no consume.

### La placa del buck

![Vista de la placa del buck de referencia, leída de su archivo de KiCad, con las dos caras de cobre y siete puntos numerados. 1: la borna J1, arriba a la izquierda, entrada de 12 V desde la fuente con límite. 2: los puntos de prueba TP2 (VOUT) y TP3 (GND), abajo a la derecha, donde se miden la salida y el rizado con el muelle de masa. 3: la lengüeta del MOSFET M1, que es el nodo de conmutación SW: ahí va la punta del osciloscopio, nunca la pinza de masa. 4: el diodo D1 (SS34), junto al MOSFET, que se levanta en la avería B1. 5: el condensador de salida C4 (100 µF de polímero), a la derecha de la bobina L1, que recibe 1 Ω en serie en la avería B2. 6: el conector J3, abajo, con el PWM en la patilla 2 y la masa en la 3. 7: el punto de prueba TP1, masa junto al MOSFET para la pinza del osciloscopio.](figures/16-buck-faults.svg "La placa del buck con los puntos de medida y de siembra")

Los modelos del libro, idénticos a los de *Electrónica de potencia*:

```spice
* archivo: potencia.lib
* Modelos del libro: aproximados, ajustados a valores típicos de las hojas de datos.
.model MIRLZ44N VDMOS(Vto=1.6 Kp=35 Lambda=0.003 Rd=7m Rs=5m Rg=2 Ksubthres=0.1
+ Cgdmax=1.4n Cgdmin=80p A=0.5 Cgs=1.5n Cjo=0.9n M=0.5 Vj=0.8 Is=2p N=1.05 Rb=6m Tt=60n BV=55 trd1=12m)
.model MIRF9540N VDMOS(pchan Vto=-3.1 Kp=8 Lambda=0.003 Rd=55m Rs=20m Rg=3 Ksubthres=0.1
+ Cgdmax=1n Cgdmin=100p A=0.5 Cgs=1.2n Cjo=0.7n M=0.5 Vj=0.8 Is=5p N=1.05 Rb=20m Tt=100n BV=100)
.model D1N4007 D(IS=7n N=1.9 RS=40m CJO=15p M=0.33 VJ=0.5 TT=4u BV=1000 IBV=5u)
.model DSS34 D(IS=5u N=1.1 RS=25m CJO=250p M=0.5 VJ=0.4 BV=40 IBV=0.5m)
.model D1N4148 D(IS=1.2n N=1.75 RS=0.6 CJO=4p VJ=0.6 M=0.4 TT=6n BV=100 IBV=100n)
.model DSMAJ15A D(IS=1p N=1.2 RS=0.4 CJO=600p BV=16.7 IBV=1m NBV=1.3)
.model DLEDR D(IS=1e-19 N=1.9 RS=8 CJO=20p)
.model Q2N3904 NPN(IS=10f BF=250 VAF=100 IKF=80m ISE=20f NE=1.5 BR=1 RB=10 RC=1 RE=0.2
+ CJE=4.5p CJC=3.5p TF=300p TR=200n)
.model Q2N3906 PNP(IS=10f BF=200 VAF=60 IKF=80m ISE=20f NE=1.5 BR=1 RB=10 RC=1 RE=0.2
+ CJE=6p CJC=4.5p TF=400p TR=200n)
* Interruptor ideal controlado por tensión: cerrado por encima de 2,5 V.
.model SWIDEAL SW(Ron=10m Roff=100meg Vt=2.5 Vh=0.1)
```

La placa es el subcircuito del capítulo 11 de *Diseño de placas* (driver, MOSFET con las inductancias de su encapsulado, lazo caliente, cerámicos con la capacidad que les queda a 12 V, bobina con su resistencia, polímero con su ESR, divisores y cable de alimentación) con dos parámetros más para sembrar averías: `rd1`, una resistencia en serie con D1 (1 mΩ en la placa sana, 1 GΩ con el diodo levantado), y `rc4`, la ESR de C4 (24 mΩ, la del polímero según su hoja de datos, o 1,024 Ω con la resistencia de 1 Ω intercalada):

```spice
* archivo: averias.cir
* La placa del buck del capítulo 11 de Diseño de placas, con dos parámetros para sembrar averías:
* rd1 en serie con D1 (1 GOhm = diodo levantado) y rc4, la ESR de C4.
.subckt AVERIA pwm f out params: rg=10 lp=3.25n rcarga=5 rd1=1m rc4=24m
Lcable f f1 1u
Rcable f1 vin 50m
C3 vin c3 100u
RC3 c3 0 130m
C1 vin c1 9.2u
RC1 c1 0 5m
C2 vin c2 9.2u
RC2 c2 0 5m
R1 pwm b1 1k
C6 pwm b1 220p
R3 b1 0 10k
Q1 n b1 0 Q2N3904
R2 vin n 1k
Q2 vin n gdrv Q2N3904
VQ3 q3c 0 0
Q3 q3c n gdrv Q2N3906
R4 gdrv g {rg}
Vm vin s0 0
Ls s0 s 7.5n
M1 d g s MIRF9540N
Ld d sw1 4.5n
Lpcb1 sw1 sw {lp}
D1 a1 sw DSS34
RD1 a a1 {rd1}
Lpcb2 a 0 {lp}
L1 sw x 100u
RL1 x out 100m
C4 out c4 100u
RC4 c4 0 {rc4}
Rcarga out 0 {rcarga}
R7 vin vin_adc 47k
R8 vin_adc 0 10k
C8 vin_adc 0 1n
R5 out vout_adc 10k
R6 vout_adc 0 10k
C7 vout_adc 0 1n
.ends AVERIA
```

La placa sana y la de la avería B2, con el PWM del 43 % y la carga de 5 Ω, ya en régimen:

```spice
Buck: placa sana y placa con 1 ohm en serie con C4
.include potencia.lib
.include averias.cir
Vf1 f1 0 12
Vf2 f2 0 12
Vpwm pwm 0 pulse(0 5 0 10n 10n 4.3u 10u)
X1 pwm f1 out1 AVERIA
X2 pwm f2 out2 AVERIA rc4=1.024
.control
tran 2n 3m 2.9m 2n
meas tran vo_sana avg v(out1) from=2.9m to=3m
meas tran rizado_sana pp v(out1) from=2.9m to=3m
meas tran ient_sana avg i(Vf1) from=2.9m to=3m
meas tran swmin_sana min v(x1.sw) from=2.9m to=3m
meas tran vo_esr avg v(out2) from=2.9m to=3m
meas tran rizado_esr pp v(out2) from=2.9m to=3m
let iin_sana = -ient_sana
print vo_sana  $ => 5,00 V
print rizado_sana  $ => 8,8 mV ±3 %
print iin_sana  $ => 0,458 A
print swmin_sana  $ => -0,90 V ±3 %
print vo_esr  $ => 5,00 V
print rizado_esr  $ => 257 mV ±3 %
.endc
.end
```

La placa sana reproduce los valores del capítulo 11 de *Diseño de placas*: 5,00 V, 8,8 mV de rizado, 0,46 A de entrada y −0,90 V en el valle de SW. Con 1 Ω en serie con C4, la tensión media no cambia (el condensador sigue estando ahí), pero el rizado sube a unos 257 mV: casi treinta veces más. Es la corriente de rizado de la bobina por la ESR, como calcula el capítulo 12 de *Electrónica de potencia*.

```python
d, f, l = 0.43, 100e3, 100e-6
di = (12.0 - 5.0) * d / f / l              # rizado de corriente de la bobina, pico a pico
print(round(di, 3), "A")  # => 0.301 A
print(round(di * 1.024 * 1000), "mV en la ESR")  # => 308 mV en la ESR
```

La cuenta simple da algo más que la simulación (308 frente a 257 mV) porque supone que todo el rizado de corriente va por C4; en la placa, la carga de 5 Ω se lleva una parte cuando la impedancia de C4 sube a 1 Ω. Con el medidor de ESR del capítulo 13, sin alimentar, C4 se mide en placa sin problema: a 100 kHz su reactancia es de 16 mΩ y lo que tiene en paralelo (la carga, si está, el divisor de 20 kΩ y la bobina, con 63 Ω de reactancia) es mucho mayor:

```python
import math
x_c4 = 1 / (2 * math.pi * 100e3 * 100e-6)
for esr in (0.024, 1.024):
    print(round(abs(complex(esr, -x_c4)), 3), "Ω")
print(round(2 * math.pi * 100e3 * 100e-6), "Ω de la bobina")  # => 63 Ω de la bobina
```

```text
0.029 Ω
1.024 Ω
```

Y la avería B1, con D1 levantado:

```spice
Buck: D1 levantado
.include potencia.lib
.include averias.cir
Vf f 0 12
Vpwm pwm 0 pulse(0 5 0 10n 10n 4.3u 10u)
X1 pwm f out AVERIA rd1=1g
.control
tran 2n 3m 2.9m 2n
let pm1 = (v(x1.s) - v(x1.d)) * i(v.x1.vm)
meas tran vo avg v(out) from=2.9m to=3m
meas tran ient avg i(Vf) from=2.9m to=3m
meas tran swmin min v(x1.sw) from=2.9m to=3m
meas tran pm avg pm1 from=2.9m to=3m
let iin = -ient
print vo  $ => 0,54 V ±3 %
print iin  $ => 0,119 A ±3 %
print swmin  $ => -88,7 V ±2 %
print pm  $ => 1,16 W ±5 %
.endc
.end
```

Sin diodo, cuando M1 se apaga la bobina no tiene por dónde seguir y lleva SW hacia abajo hasta que algo conduce: el diodo de cuerpo de M1 en **avalancha**, a unos −89 V (su ruptura de 100 V por debajo de los 12 V de la entrada), el mismo mecanismo que el capítulo 10 de *Electrónica de potencia* explica con un motor. La bobina se descarga en un instante contra esos −89 V, la corriente apenas llega a la salida (0,54 V) y la energía de cada ciclo se la come M1: 1,16 W, que en un TO-220 sin disipador, con los 62 °C/W de la hoja de datos de Infineon (capítulo 14 de *Electrónica de potencia*), son unos 72 °C de subida. Por eso, solo unos segundos.

```python
print(round(1.16 * 62))  # => 72
```

Lo engañoso: la fuente marca solo 0,12 A, **menos** que la placa sana. Nada en el consumo sugiere una avería de potencia; lo dice el osciloscopio en SW y el calor de M1.

### Resumen de las averías

| Avería | Síntoma | Medida que discrimina | Sana | Con la avería |
|---|---|---|---|---|
| A1, sin C6 | no se programa por ISP | corriente por ISP; firma con un reloj inyectado en XTAL1 | unos 10 mA; firma correcta | muy por debajo de 1 mA; con reloj inyectado, firma correcta |
| A2, R3 de 10 Ω | no se programa por USB ni por ISP | R3 en placa | 10,0 kΩ | 10 Ω |
| A3, L1 al aire | todas las lecturas del ADC altas, inestables | AVCC frente a VCC; código de la referencia | 5,00 V; 225 | menor y variable; p. ej. 255 con 4,4 V |
| A4, puente 3–4 | la fuente entra en CC | resistencia entre raíles | sube (condensadores) | miliohmios, fija |
| B1, D1 abierto | salida casi a 0 V, M1 caliente | SW con el osciloscopio | valle de −0,9 V | valle de −89 V |
| B2, ESR de C4 | rizado grande | rizado; ESR de C4 en placa | 8,8 mV; 0,03 Ω | 257 mV; 1,0 Ω |

## Etapa 1: la referencia

Antes de sembrar nada, mide las dos placas sanas y apunta en el cuaderno cada valor de la primera tabla, con el instrumento y el punto exacto. Esas lecturas son tu referencia (capítulo 15): las que harás luego en las placas averiadas se comparan con ellas, no con un valor teórico. Añade las lecturas en modo diodo, con la roja en masa, de todos los pines de J3 y J4 del ATmega, y la firma V-I (capítulo 15) de un par de pines.

Carga en el ATmega sano el firmware de diagnóstico de arriba (adaptado: que repita las medidas cada segundo) y apunta el código de la referencia interna de **tu** chip, que no tiene por qué ser 225.

<details class="ej" markdown="1">
<summary>Pista: por qué medir lo que ya sabes</summary>

Porque tu polímetro, tu chip y tu montaje no son los del libro. La referencia interna de tu ATmega puede estar en cualquier punto entre 1,0 y 1,2 V; tu modo diodo puede leer 0,55 V donde otro lee 0,62. Si no tienes tu propia lectura de la placa sana, una diferencia del 5 % en la averiada no te dice nada. La placa sana medida es el instrumento de calibración del resto del proyecto.
</details>

## Etapa 2: sembrar

La otra persona elige una avería de la lista, la siembra sin que la veas, y te devuelve la placa con una frase de síntoma, como la diría un cliente: «no se deja programar», «el sensor marca de más», «no sale tensión». Tú abres una página del cuaderno y aplicas el ciclo del capítulo 12: hipótesis, medida que discrimina con su predicción, conclusión. Cuenta las medidas y el tiempo. Solo cuando tengas un diagnóstico escrito, se deshace la avería y se comprueba que la placa vuelve a sus valores de referencia.

<details class="ej" markdown="1">
<summary>Pista para quien siembra</summary>

Siembra con cuidado de no crear otra avería: calienta poco, usa flux y no fuerces los pads (capítulo 23). Para la A3, basta con fundir el estaño de un extremo de L1 y retirarlo con malla, dejando la bobina en su sitio sin soldar: así parece correcta a simple vista. Para la A4, un puente pequeño y limpio, del tipo que deja una soldadura con demasiado estaño. Y apunta tú también lo que has hecho, por si hay que deshacerlo y no se ve.
</details>

## Etapa 3: «no se deja programar» (A1 o A2)

Las dos averías dan el mismo síntoma: el programador ISP no lee la firma. Escribe las hipótesis que lo explicarían (alimentación, RESET, reloj, el propio programador o su cable, el chip) y busca la medida más barata que las separe.

<details class="ej" markdown="1">
<summary>Pista: lo que no discrimina</summary>

La tensión de RESET en reposo es 5 V con R3 de 10 kΩ y con R3 de 10 Ω: no separa nada, aunque sea lo primero que se mide. Tampoco la tensión de alimentación. Lo que sí separa: la **corriente** (con reloj, unos 10 mA; sin reloj, casi nada) y la resistencia de R3 medida en placa con la roja en +5 V (D1 queda en inversa, capítulo 15). Y para el reloj, el truco del capítulo 13: inyectar una onda cuadrada en XTAL1 y ver si el programador responde.
</details>

<details class="ej" markdown="1">
<summary>Pista: inyectar el reloj</summary>

Una onda cuadrada de 0 a 5 V de un megahercio o más en XTAL1 (la patilla 7 del ATmega, o el pad de C5 que va a ella), a través de una resistencia de 100 Ω, hace de reloj externo: el inversor del oscilador la amplifica. Con el reloj inyectado, el programador con SCK lento debería leer la firma. Si la lee, el chip, la alimentación y RESET están bien y la avería está en el oscilador; si no, en otra parte. El SCK del programador tiene que ser más lento que una cuarta parte del reloj del chip, según la hoja de datos.
</details>

## Etapa 4: «el sensor marca de más» (A3)

El firmware de diagnóstico da lecturas mayores en todos los canales, y cambian si tocas la placa cerca del cristal o del filtro de AVCC. Antes de medir, piensa qué hace que **todas** las lecturas suban en la misma proporción.

<details class="ej" markdown="1">
<summary>Pista</summary>

El ADC compara cada entrada con su referencia: si la referencia baja, todas las lecturas suben en la misma proporción (`código = V·1024/V_ref`). La referencia es AVCC. Mide AVCC (en C9) y VCC (en C7) con el polímetro: en la placa sana son iguales hasta el milivoltio. Si AVCC es menor o se mueve, sigue el camino de VCC a AVCC: L1, sus dos soldaduras. Sin alimentar, la resistencia entre los dos pads exteriores de L1 tiene que ser la de la bobina, de pocos ohmios como mucho.
</details>

## Etapa 5: «la fuente se queda en el límite» (A4)

Con la fuente a 5 V y 100 mA por el ISP, la tensión cae a unos milivoltios y el indicador de CC se enciende. La placa sin alimentar da una resistencia entre raíles que no sube.

<details class="ej" markdown="1">
<summary>Pista</summary>

Es un cortocircuito metálico entre raíles (capítulo 13: unos miliohmios). En esta placa de cuatro capas, la caída en los planos es de centésimas de milivoltio entre un condensador y otro, y el corto no se calienta. Empieza por la lupa en las zonas con pasos finos: el TQFP del ATmega y el SOIC del CH340C, y en particular las parejas de patillas VCC y GND, que en el TQFP están juntas (3 y 4, 5 y 6). Si no lo ves, mide la tensión entre raíles en los pads de cada condensador de desacoplo con el polímetro más fino que tengas: el menor está junto al corto.
</details>

## Etapa 6: «no sale tensión» (B1)

En la placa del buck, con el PWM del 43 % y la carga de 5 Ω, la salida da medio voltio y la fuente marca 0,12 A, menos que la placa sana. Al cabo de unos segundos, el MOSFET está caliente. Desconecta en cuanto lo notes.

<details class="ej" markdown="1">
<summary>Pista</summary>

Menos corriente de entrada y menos salida no significa «menos avería»: algo se come la energía. El osciloscopio en SW (punta en la lengüeta de M1, masa en TP1) dice qué pasa cuando M1 se apaga: en la placa sana, SW baja hasta −0,9 V (la caída del Schottky); si baja mucho más, la corriente de la bobina no encuentra su camino. Con la placa sin alimentar, el modo diodo sobre D1 en placa, en los dos sentidos.
</details>

## Etapa 7: «hace ruido y reinicia lo que alimenta» (B2)

La salida media es 5,00 V, pero lo que se conecta a ella se reinicia a veces. Con el osciloscopio en TP2, con el muelle de masa, el rizado es mucho mayor que en la referencia.

<details class="ej" markdown="1">
<summary>Pista</summary>

Un rizado triangular a 100 kHz con la forma de la corriente de la bobina es corriente por una resistencia: la ESR del condensador de salida. Con la placa sin alimentar y C4 descargado, mide su ESR en placa con el medidor del capítulo 13. Si no tienes medidor de ESR, compara la forma del rizado: el de un condensador sano a esta frecuencia es pequeño y redondeado; el de una ESR alta, un triángulo con la amplitud `ΔI·ESR`.
</details>

## Avería

Tras reparar la placa del buck, alguien cambia R4, la resistencia de puerta de 10 Ω, porque «se veía oscura». La placa vuelve con este síntoma, medido unos segundos con el PWM del 43 % y la carga de 5 Ω:

- La salida da 8,3 V en vez de 5,0 V, y la fuente marca 1,4 A en vez de 0,46.
- M1 se calienta mucho más deprisa que en la avería B1.
- En el osciloscopio, la puerta de M1 sube despacio al apagarse, en una rampa que ocupa buena parte del periodo.
- La R4 nueva lleva la marca `102`.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

`102` son 10 y dos ceros: 1 kΩ, no 10 Ω (que se marca `100`, o `10R0`). Con 1 kΩ en serie con la puerta del MOSFET, la carga y la descarga de su capacidad son cien veces más lentas: M1 tarda casi todo el periodo en apagarse, el pulso de conducción efectivo se alarga mucho más allá del 43 % y la salida sube; y mientras se apaga, M1 está a medio camino, con tensión y corriente a la vez. La simulación con el mismo subcircuito:

```spice
Buck con R4 de 1 kohm
.include potencia.lib
.include averias.cir
Vf f 0 12
Vpwm pwm 0 pulse(0 5 0 10n 10n 4.3u 10u)
X1 pwm f out AVERIA rg=1k
.control
tran 2n 3m 2.9m 2n
let pm1 = (v(x1.s) - v(x1.d)) * i(v.x1.vm)
meas tran vo avg v(out) from=2.9m to=3m
meas tran ient avg i(Vf) from=2.9m to=3m
meas tran pm avg pm1 from=2.9m to=3m
let iin = -ient
print vo  $ => 8,33 V ±2 %
print iin  $ => 1,41 A ±3 %
print pm  $ => 2,43 W ±5 %
.endc
.end
```

8,3 V, 1,4 A y 2,4 W en M1, que en un TO-220 sin disipador son unos 150 °C de subida: M1 no aguantaría mucho. Y los 8,3 V en la salida pueden dañar lo que se conecte a ella, que esperaba 5 V. La reparación es una R4 de 10 Ω, medida con el óhmetro antes de soldarla. La lección es la del capítulo 14, otra vez: el código de una resistencia no es su valor en ohmios.

```python
print(round(2.43 * 62))  # => 151
```
</details>

## Para ir más allá

- **Averías intermitentes.** Siembra una soldadura fría «de verdad» en un extremo de C5 (poco estaño, sin flux) y diagnostícala con el espray de frío y el aire caliente a baja temperatura (capítulo 13), con CKOUT programado para ver el reloj en PB0.
- **Dos averías a la vez.** Que la otra persona siembre dos (por ejemplo, A2 y A3). El ciclo sigue funcionando, pero una hipótesis puede explicar solo parte del síntoma: es el caso en que hay que exigir que la causa lo explique **todo**.
- **Un autotest en el firmware.** Amplía el firmware de diagnóstico para que compare la referencia interna con la que guardaste de la placa sana en la EEPROM y avise si AVCC se aparta más de un 2 % (el capítulo 9 enseña a guardar la configuración con CRC).
- **La placa de la báscula.** Repite el proyecto con la placa del capítulo 26 de *Diseño de placas*: siembra una resistencia del puente con otro valor y diagnostícala con el ADC.

## Solución

<details class="ej" markdown="1">
<summary>Las seis averías, diagnosticadas</summary>

**A1, sin C6.** Hipótesis ante «no se programa»: alimentación, RESET, reloj, programador o chip. La alimentación (5,00 V en C7) y RESET (5 V, R3 de 10,0 kΩ con la roja en +5 V) están bien. La corriente por el ISP es muy inferior a los 10 mA de la referencia: el chip no tiene reloj. Con una cuadrada de 1 MHz en XTAL1 y el programador con SCK lento, la firma se lee: el chip y su programación están bien, y la avería está en el oscilador. La lupa enseña el pad vacío de C6. Al reponerlo, la corriente vuelve a la de referencia y CKOUT da 16 MHz en PB0. Si no se hubiera visto el pad vacío, el siguiente paso habría sido medir C5 y C6 fuera de la placa (un rollo equivocado, como en la avería del capítulo 15 de *Diseño de placas*).

**A2, R3 de 10 Ω.** Mismo síntoma, pero la corriente es la normal (hay reloj: el chip ejecuta su programa). RESET en reposo, 5 V: no discrimina. R3 en placa con la roja en +5 V: 10 Ω en lugar de 10,0 kΩ. Explica todo: el programador no puede llevar RESET a masa contra 10 Ω (500 mA) y el auto-reset por la DTR dura como mucho 2,3 µs, menos de los 2,5 µs que garantiza la hoja de datos. La marca de la pieza, `100`, confirma la confusión con `103`.

**A3, L1 al aire.** Todas las lecturas del ADC suben en la misma proporción y se mueven al tocar: la referencia. AVCC en C9 es menor que VCC en C7 y cambia al apoyar la punta en L1. Sin alimentar, entre los pads exteriores de L1, circuito abierto o una lectura que salta. La lupa enseña el extremo sin menisco de estaño. Al soldarlo, AVCC vuelve a VCC y el código de la referencia, al de tu placa sana.

**A4, puente entre 3 y 4.** Resistencia entre raíles de miliohmios y fija; la fuente en CC con milivoltios. La caída en los planos no da diferencias útiles salvo con un polímetro de 10 µV (y, aun así, centésimas de milivoltio). La lupa sobre el TQFP encuentra el puente entre las patillas 3 y 4; se retira con malla y flux, y la resistencia entre raíles vuelve a subir mientras se cargan los condensadores.

**B1, D1 abierto.** Salida a 0,54 V, entrada a 0,12 A, M1 caliente. En SW, agujas de unos −89 V en cada apagado: la avalancha de M1. Sin alimentar, D1 en modo diodo en placa da OL en los dos sentidos (sano: una caída de Schottky en un sentido). La lupa, el extremo levantado. Al soldarlo, la salida vuelve a 5,00 V y el valle de SW, a −0,9 V. Antes de dar la placa por buena, comprueba M1: tras varios segundos en avalancha, mide su diodo de cuerpo en modo diodo y la salida con carga; si algo ha cambiado respecto a la referencia, cámbialo.

**B2, ESR alta en C4.** Salida media de 5,00 V pero rizado de unos 257 mV (sano: 8,8 mV), triangular a 100 kHz. Sin alimentar, el medidor de ESR da 1,0 Ω en C4 en placa (sano: unos 0,03 Ω). Al retirar la resistencia intercalada (o, en la vida real, cambiar el condensador), el rizado vuelve a su valor.

**Detalles que merece la pena mirar:**

- En tres de las seis averías, la primera medida que casi todo el mundo hace (la tensión de alimentación, RESET en reposo, la tensión media de salida) **no discrimina**. El método del capítulo 12 lo habría avisado: antes de medir, ¿qué predice cada hipótesis?
- En B1 la corriente de entrada **baja** con la avería. Una regla del tipo «más consumo = más avería» lleva a mirar en el sitio equivocado.
- En A4, el método de la caída de tensión, tan eficaz en una pista, casi no sirve en una placa con planos. Cada instrumento tiene su terreno, y saber cuándo no sirve es parte de usarlo.
- En A3, el valor exacto de AVCC con L1 al aire no se puede predecir; lo que se predice es la **forma** del síntoma (todas las lecturas desplazadas en la misma proporción). Muchas averías se diagnostican así: por el patrón, no por el número.
- En la avería extra de R4, el error no estaba en la placa, sino en la reparación anterior. Medir la pieza nueva antes de soldarla habría costado diez segundos.
</details>
