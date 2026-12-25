# La frontera con el ADC y el DAC

Toda la cadena analógica acaba en un número dentro de un microcontrolador, o en un número que tiene que volver a ser tensión. El ADC del capítulo 16 de *Electrónica digital* parece una entrada más, pero no quiere frecuencias por encima de la mitad de la de muestreo, quiere una impedancia de fuente baja, quiere la señal dentro de 0–5 V y depende de su referencia. Y la PWM filtrada del capítulo 17 de ese libro es lenta o rizada según el RC. Una placa de sensor que «mide mal» suele fallar en esta frontera, no en el sensor.

Calcularás el antialias para 10 bits, simularás el condensador de muestreo con fuentes de alta impedancia, llevarás una señal bipolar al rango del ADC y la desharás en el firmware, verás cuántos bits efectivos deja el ruido y cómo ganar dos promediando, y harás un DAC decente con la PWM y el filtro del capítulo 22. Los modelos del libro, que se explican en los capítulos 2, 5, 6 y 17:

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

## El filtro antialias

Muestreando a `fs`, lo que haya por encima de `fs/2` se disfraza de una frecuencia más baja (capítulo 16 de *Electrónica digital*) y nada lo distingue después: tiene que llegar al pin atenuado por debajo de la cuantificación. Para que una interferencia de toda la escala quede en medio LSB de 10 bits hay que atenuarla `2·2¹⁰` veces, 66 dB. Con la señal útil hasta 100 Hz y muestreando a 1 kHz, 900 Hz se dobla a 100 Hz, así que el filtro tiene que pasar de 0 dB a 100 Hz a −66 dB a 900 Hz. Un Butterworth de orden `n` atenúa `10·log10(1 + (f/fc)^(2n))`:

```python
import math

att = 20 * math.log10(2 * 2**10)                 # medio LSB de 10 bits, en dB
print(round(att, 1))  # => 66.2

def orden_butterworth(f_paso, f_alias, att_db):
    n = 1
    while 10 * math.log10(1 + (f_alias / f_paso) ** (2 * n)) < att_db:
        n += 1
    return n

print(orden_butterworth(100, 900, att), orden_butterworth(100, 9900, att))  # => 4 2
```

Orden 4: dos Sallen-Key. El truco de todos los ADC modernos es **sobremuestrear**: muestreando a 10 kHz y promediando en el firmware hasta 1 kHz, lo primero que cae en la banda útil está en 9,9 kHz, y basta un segundo orden; el promedio digital filtra el resto (y gana resolución, como verás). En la práctica se dimensiona con lo que de verdad hay por encima de `fs/2` (ruido, el rizado de un convertidor, el PWM de un motor), que rara vez es toda la escala.

## La impedancia que ve el ADC

La hoja de datos del ATmega328P (sección 24.6.1, figura 24-8) describe la entrada: un condensador de **14 pF** que se conecta al pin a través de 1 a 100 kΩ internos durante 1,5 ciclos de reloj del ADC (12 µs a 125 kHz), y recomienda fuentes de **10 kΩ o menos**. El capítulo 16 de *Electrónica digital* simuló una sola muestra; un programa que lee dos canales seguidos hace que el condensador llegue a cada uno con la tensión del **anterior**, una y otra vez. La simulación alterna un canal a masa con otro a 2,5 V, una conversión de 104 µs cada uno, con cuatro fuentes para el de 2,5 V; los interruptores del multiplexor son interruptores controlados (`S`) y la resistencia interna, el peor caso:

![Esquema de la entrada del ADC con dos canales. El canal A, el pin pa, es un cable a masa. El canal B es una fuente VB de 2,5 V que pasa por Rb (10 kΩ o 125 kΩ) al pin pb. Dentro del ATmega328P, el interruptor SA une pa al nodo m y el interruptor SB une pb a m, uno cada vez; de m, Ri de 1 a 100 kΩ va al nodo c, y Cs de 14 pF va de c a masa.](figures/24-adc-mux-input.svg "La entrada del ADC: el multiplexor conecta cada canal, por turnos, al mismo condensador de 14 pF")

```spice
Multiplexor del ADC: un canal a masa y otro a 2,5 V, alternados
.include modelos.lib
.model SW SW(Ron=10 Roff=1e12 Vt=0.5 Vh=0.1)
* Cada conversion dura 104 us; el condensador de 14 pF muestrea los 12 us primeros.
* Canal A (un cable a masa) y canal B (2,5 V) se alternan: periodo de 208 us.
Vcc vcc 0 5
VA pa 0 0
VB vb 0 2.5
Vca ca 0 PULSE(0 1 0 10n 10n 12u 208u)
Vcb cb 0 PULSE(0 1 104u 10n 10n 12u 208u)
* Cuatro copias del canal B: 10 k, 125 k, 125 k con 100 nF en el pin, y 125 k con seguidor.
Rb1 vb pb1 10k
Rb2 vb pb2 125k
Rb3 vb pb3 125k
Cp3 pb3 0 100n IC=2.5
Rb4 vb in4 125k
X4 in4 pb4 vcc 0 pb4 MCP6002
* Cada copia: interruptores del multiplexor, 100 k internos (el peor caso) y 14 pF.
SA1 pa m1 ca 0 SW
SB1 pb1 m1 cb 0 SW
Ri1 m1 c1 100k
Cs1 c1 0 14p IC=0
SA2 pa m2 ca 0 SW
SB2 pb2 m2 cb 0 SW
Ri2 m2 c2 100k
Cs2 c2 0 14p IC=0
SA3 pa m3 ca 0 SW
SB3 pb3 m3 cb 0 SW
Ri3 m3 c3 100k
Cs3 c3 0 14p IC=0
SA4 pa m4 ca 0 SW
SB4 pb4 m4 cb 0 SW
Ri4 m4 c4 100k
Cs4 c4 0 14p IC=0
.control
tran 0.2u 60m 0 0.2u uic
* justo antes de que acabe una muestra de B: 287 periodos + 104 us + 11,5 us
let lsb = 5/1024
meas tran v1 find v(c1) at=59.8115m
meas tran v2 find v(c2) at=59.8115m
meas tran v3 find v(c3) at=59.8115m
meas tran v4 find v(c4) at=59.8115m
let e10k = (2.5 - v1)/lsb
let e125k = (2.5 - v2)/lsb
let ecap = (2.5 - v3)/lsb
let eseg = (2.5 - v4)/lsb
* errores en LSB
print e10k  $ => 0,291 ±3 %
print e125k  $ => 13,31 ±2 %
print ecap  $ => 4,40 ±2 %
print eseg  $ => 0,138 ±5 %
.endc
.end
```

Con 10 kΩ, 0,29 LSB: de ahí la recomendación. Con 125 kΩ, 13 LSB, arrastrados hacia el canal anterior. Con un seguidor MCP6002, 0,14 LSB: solo queda la resistencia interna. Y con 100 nF en el pin, el remedio del capítulo 16 de *Electrónica digital*, 4,4 LSB: en cada muestra el de 100 nF cede carga al de 14 pF y la recupera por los 125 kΩ, pero si las muestras son frecuentes no le da tiempo, y el pin queda por debajo de la fuente en `Rs·Cs·ΔV·f`, con `f` la frecuencia con la que se lee **ese** canal:

```python
print(round(125e3 * 14e-12 * 2.5 / 208e-6 / (5 / 1024), 1))  # => 4.3
```

La regla: **o fuente de baja impedancia, o condensador en el pin y muestreo lento**. El seguidor tiene sus condiciones: con 5 V, su salida tiene que llegar a donde llega la señal (el MCP6002, a 25 mV de los raíles; el LM358 no pasa de unos 3,5 V, capítulo 17), y si además quieres un condensador grande en el pin, sepáralo de la salida con unos cientos de ohmios para no desestabilizarlo (capítulo 18).

## Escalar y desplazar una señal bipolar

Una señal de ±5 V (un sensor alimentado a ±5 V, audio, un generador) hay que **atenuarla** y **desplazarla** a 0–5 V. Bastan tres resistencias y un seguidor: la señal entra por R1, los 5 V por R2 y R3 va a masa; el nodo es una media ponderada (superposición, capítulo 10 de *Circuitos*):

![Esquema de la red que escala y desplaza. La señal vin pasa por R1 al nodo Va; R2 va de 5 V a Va y R3 de Va a masa. Va entra por la entrada + de un operacional montado como seguidor, con la salida unida a la entrada −, y su salida va al ADC.](figures/24-scale-and-shift.svg "Tres resistencias suman la señal y los 5 V; el seguidor da baja impedancia al ADC")

```text
Va = (vin/R1 + 5/R2) · Rp
Rp = R1 ∥ R2 ∥ R3
```

La ganancia es `Rp/R1` y el centro `5·Rp/R2`. Para llevar ±5 V a 0,5–4,5 V (ganancia 0,4, centro 2,5 V) con `Rp` = 4 kΩ:

```python
k, centro, Rp = 0.4, 2.5, 4e3
R1, R2 = Rp / k, Rp / (centro / 5)
R3 = 1 / (1 / Rp - 1 / R1 - 1 / R2)
print(round(R1), round(R2), round(R3))  # => 10000 8000 40000

def red(vin, R1=10e3, R2=8.2e3, R3=39e3):
    rp = 1 / (1 / R1 + 1 / R2 + 1 / R3)
    return (vin / R1 + 5 / R2) * rp, rp / R1, 5 * rp / R2

print([round(red(v)[0], 3) for v in (-5, 0, 5)])  # => [0.443, 2.463, 4.482]
print(round(red(0)[1], 4), round(red(0)[2], 4))  # => 0.4039 2.4627
```

Con los E24 de 10 kΩ, 8,2 kΩ y 39 kΩ, el rango queda en 0,44–4,48 V, con ganancia 0,4039 y centro en 2,463 V; ngspice, con el MCP6002 de seguidor, da lo mismo:

```spice
Escalar y desplazar: de -5..5 V a 0,44..4,48 V con tres resistencias y un seguidor
.include modelos.lib
Vcc vcc 0 5
Vin in 0 0
R1 in a 10k
R2 vcc a 8.2k
R3 a 0 39k
X1 a out vcc 0 out MCP6002
.control
op
print v(out)  $ => 2,463 V ±0,1 %
alter Vin dc=-5
op
print v(out)  $ => 0,443 V ±0,3 %
alter Vin dc=5
op
print v(out)  $ => 4,482 V ±0,1 %
.endc
.end
```

El centro sale de la alimentación: con AVCC como referencia, el desplazamiento es **ratiométrico** (se mueve con la referencia y no afecta a la lectura); la señal, no. La red carga a la fuente con `R1 + R2∥R3` ≈ 16,8 kΩ. El firmware deshace la red con los valores montados, no con los ideales. Con −2 V y luego 3,5 V a la entrada (1,655 V y 3,876 V en el pin, según `red`) y el `uart.h` común de *Electrónica digital*:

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

```avr
// adc: ADC0 = 1,655 V; ADC0 = 3,8764 V @ 5 ms
#include "uart.h"
#include <util/delay.h>

static uint16_t adc_leer(uint8_t canal) {
    ADMUX = _BV(REFS0) | canal;                  // referencia AVCC
    ADCSRA |= _BV(ADSC);
    while (ADCSRA & _BV(ADSC)) {}
    return ADC;
}

// De la lectura a la tensión de la señal original, deshaciendo la red de entrada:
// Vadc = 2,463 V + 0,4039·Vin, con los valores de R1 = 10 k, R2 = 8,2 k y R3 = 39 k.
static int32_t entrada_mv(uint16_t c) {
    int32_t v = (int32_t)c * 5000 / 1024;        // mV en el pin
    return (v - 2463) * 10000 / 4039;
}

int main(void) {
    uart_iniciar();
    ADCSRA = _BV(ADEN) | _BV(ADPS2) | _BV(ADPS1) | _BV(ADPS0);
    adc_leer(0);                                 // la primera, descartada
    uint16_t c = adc_leer(0);
    printf("%u -> %ld mV\n", c, entrada_mv(c));  // => 338 -> -2012 mV
    _delay_ms(5);
    c = adc_leer(0);
    printf("%u -> %ld mV\n", c, entrada_mv(c));  // => 793 -> 3488 mV
}
```

−2012 y 3488 mV: un LSB del pin (4,9 mV) son 12 mV a la entrada tras deshacer la ganancia de 0,4, y el ADC de simavr escala con 1023 en vez de 1024 (capítulo 16 de *Electrónica digital*). Atenuar cuesta resolución.

Y la **referencia** manda: su error o su ruido pasan a la medida en proporción. AVCC en una placa con USB puede valer 4,75 V y traer decenas de milivoltios de ruido; a un divisor alimentado por la misma tensión (potenciómetro, NTC, el puente del capítulo 26) le da igual, pero a una tensión absoluta como la de esta red no. La interna de 1,1 V es estable pero va de 1,0 a 1,2 V; para medir, una referencia externa en AREF (capítulo 4).

## Bits efectivos y sobremuestreo

La cuantificación de un ADC ideal es un ruido de `LSB/√12` eficaces. El ruido analógico de la señal, la referencia o la alimentación se le suma en cuadratura (capítulo 23), y el resultado equivale a un ADC ideal con menos bits, el **número efectivo de bits** (ENOB): `N − log2(ruido total/ruido de cuantificación)`.

```python
q = 5 / 1024 / math.sqrt(12)                     # cuantificación de 10 bits: 1,41 mV
print([round(10 - math.log2(math.sqrt(q * q + r * r) / q), 2) for r in (0.0, 1.2e-3, 5e-3)])  # => [10.0, 9.61, 8.12]
```

Con 1,2 mV de ruido (la placa del ejercicio 3 del capítulo 23), 9,6 bits; con 5 mV, 8,1. Pero el ruido también ayuda: si es de al menos un LSB, las lecturas caen unas veces en un código y otras en el siguiente en proporción a dónde está la tensión, y el promedio recupera esa proporción. 4ⁿ lecturas ganan `n` bits. En el ATmega, con una tensión de 2,5039 V de media y unos 4 mV de ruido (16 valores sorteados en la directiva `// adc:`, uno por milisegundo):

```avr
// adc: ADC0 = 2,5034 V; ADC0 = 2,5080 V @ 1 ms; ADC0 = 2,4993 V @ 2 ms; ADC0 = 2,5070 V @ 3 ms; ADC0 = 2,5020 V @ 4 ms; ADC0 = 2,5020 V @ 5 ms; ADC0 = 2,5106 V @ 6 ms; ADC0 = 2,5036 V @ 7 ms; ADC0 = 2,5028 V @ 8 ms; ADC0 = 2,5059 V @ 9 ms; ADC0 = 2,5075 V @ 10 ms; ADC0 = 2,5029 V @ 11 ms; ADC0 = 2,5054 V @ 12 ms; ADC0 = 2,4991 V @ 13 ms; ADC0 = 2,5015 V @ 14 ms; ADC0 = 2,5012 V @ 15 ms
#include "uart.h"
#include <util/delay.h>

static uint16_t adc_leer(uint8_t canal) {
    ADMUX = _BV(REFS0) | canal;
    ADCSRA |= _BV(ADSC);
    while (ADCSRA & _BV(ADSC)) {}
    return ADC;
}

int main(void) {
    uart_iniciar();
    ADCSRA = _BV(ADEN) | _BV(ADPS2) | _BV(ADPS1) | _BV(ADPS0);
    adc_leer(0);
    uint16_t suelta = adc_leer(0);
    uint16_t suma = 0;
    for (uint8_t i = 0; i < 16; i++) {           // 16 lecturas = 4^2: dos bits más
        _delay_ms(1);
        suma += adc_leer(0);
    }
    uint16_t doce = (suma + 8) >> 2;             // 12 bits; el +8 compensa el truncado
    printf("suelta: %u, suma: %u, 12 bits: %u\n", suelta, suma, doce);  // => suelta: 512, suma: 8188, 12 bits: 2049
    printf("%lu uV\n", (uint32_t)doce * 78125 / 64);  // => 2501220 uV
}
```

Una lectura suelta da 512 (2,5000 V). El promedio de 16 da 2049 en 12 bits (2,5012 V, escalones de 1,2 mV); la media real, con la escala de 1023 de simavr, equivale a 2,5014 V. El `+ 8` corrige el truncamiento del ADC, que en 16 lecturas acumula 8 LSB de sesgo. Sin ruido no se ganaría nada, y lo que se gana es resolución, no exactitud: offset, ganancia y referencia siguen ahí (capítulo 27).

## La PWM filtrada como DAC

El capítulo 17 de *Electrónica digital* filtró la PWM de 10 bits (15,6 kHz) con un RC de 33 kΩ y 1 µF para dejar el rizado en medio LSB, a costa de un asentamiento de unos 230 ms. Un segundo orden cae 40 dB por década: con la misma atenuación, el corte sube y el asentamiento baja en proporción.

```python
fpwm = 16e6 / 1024                               # temporizador 1, PWM rápido de 10 bits
fundamental = 4 / math.pi * 2.5                  # amplitud de la fundamental con D = 0,5
att = 20 * math.log10(fundamental / (5 / 1024 / 4))   # rizado pico a pico de medio LSB
print(round(att, 1), round(fpwm / 10 ** (att / 40)))  # => 68.3 306
print(round(33e3 * 1e-6 * math.log(2.5 / (5 / 2048)) * 1e3))  # => 229
```

Un segundo orden con el corte en unos 300 Hz. Con la función del capítulo 22, 220 nF y 100 nF dan 4,88 kΩ y 2,62 kΩ; con 4,7 kΩ y 2,7 kΩ, `f0` = 301 Hz y Q = 0,71. El RC tarda 229 ms en llegar a medio LSB de 2,5 V. Simulados con un 50 % de PWM:

```spice
PWM de 10 bits (15,6 kHz) al 50 %: RC de 33 k y 1 uF frente a Sallen-Key de 300 Hz
.include modelos.lib
Vcc vcc 0 5
Vpwm pwm 0 PULSE(0 5 0 20n 20n 31.98u 64u)
* RC del libro 2, ya cargado a la media para medir solo su rizado
R1 pwm rc 33k
C1 rc 0 1u IC=2.5
* Sallen-Key de ganancia 1, Butterworth, f0 = 301 Hz, desde 0 V, directo del pin
R2 pwm x 4.7k
R3 x p 2.7k
C2 x sk 220n IC=0
C3 p 0 100n IC=0
X1 p sk vcc 0 sk MCP6002
* El mismo con un RC de 1 k y 10 nF delante, que suaviza los flancos
R4 pwm f 1k
C4 f 0 10n IC=0
R5 f y 3.7k
R6 y q 2.7k
C5 y sk2 220n IC=0
C6 q 0 100n IC=0
X2 q sk2 vcc 0 sk2 MCP6002
.control
tran 0.5u 40m 0 0.5u uic
meas tran rc_max max v(rc) from=30m to=40m
meas tran rc_min min v(rc) from=30m to=40m
meas tran a_max max v(sk) from=30m to=40m
meas tran a_min min v(sk) from=30m to=40m
meas tran b_max max v(sk2) from=30m to=40m
meas tran b_min min v(sk2) from=30m to=40m
* rizados en mV pico a pico; asentamiento a ±2,44 mV (medio LSB de 10 bits)
let rizado_rc = (rc_max - rc_min)*1e3
let rizado_sk = (a_max - a_min)*1e3
let rizado_sk_rc = (b_max - b_min)*1e3
meas tran t_arriba when v(sk2)=2.50244 cross=last
meas tran t_abajo when v(sk2)=2.49756 cross=last
meas tran media avg v(sk2) from=30m to=40m
let ultima_arriba_ms = t_arriba*1e3
let ultima_abajo_ms = t_abajo*1e3
print rizado_rc  $ => 2,55 ±2 %
print rizado_sk  $ => 102,8 ±2 %
print rizado_sk_rc  $ => 3,36 ±3 %
print media  $ => 2,5000 V ±0,001
print ultima_arriba_ms  $ => 4,03 ±2 %
print ultima_abajo_ms  $ => 5,92 ±2 %
.endc
.end
```

Con un RC de 1 kΩ y 10 nF delante, el Sallen-Key deja 3,4 mV de rizado (el RC solo, 2,6) y se asienta en 5,9 ms: casi cuarenta veces antes. Sin ese RC aparece la línea del medio: cada flanco del pin mete por C1 un pulso de corriente que llega a la salida antes de que el operacional reaccione, y salen picos de 100 mV. Es el efecto de alta frecuencia del capítulo 22: a megahercios, la salida vale su impedancia en lazo abierto. Su tamaño real depende de esa impedancia, que el macromodelo solo aproxima (50 Ω); suavizar los flancos vale igual.

## En la mesa

Lee con el ATmega dos canales alternados, sin pausa: ADC0 con un cable a masa y ADC1 con el cursor de un potenciómetro de 100 kΩ (entre 5 V y masa) a través de una resistencia de 100 kΩ en serie, que hace de sensor de alta impedancia (unos 125 kΩ con el cursor en el centro). Saca por la UART la lectura de ADC1 alternada y la de ADC1 leída dos veces seguidas (la segunda). Cursor en el centro, unos 2,5 V en el multímetro.

Lo esperado, de la simulación: la lectura alternada sale por debajo de la repetida, hasta unos 13 LSB (65 mV) si tu chip tiene la resistencia interna del peor caso; la repetida, a uno o dos escalones del multímetro. Tu chip seguramente tenga menos resistencia interna y verás menos error, pero en el mismo sentido. Con un seguidor MCP6002 delante del pin, las dos lecturas deben coincidir en un escalón. Con 100 nF en el pin y sin seguidor, en bucle rápido, unos 4 LSB por debajo; con 50 ms de pausa entre lecturas, nada.

## Avería

Una placa lee una LDR (en un divisor con 220 kΩ, para consumir poco) en ADC2 y un potenciómetro de 10 kΩ en ADC3, alternando cada milisegundo. Al girar el potenciómetro, la lectura de la luz cambia unos cuantos escalones con la misma luz; al cambiar la luz, el potenciómetro no se inmuta.

<details class="ej" markdown="1">
<summary>¿Por qué el potenciómetro contamina a la luz y no al revés?</summary>

Por sus impedancias. El potenciómetro se ve desde el pin como 2,5 kΩ como mucho y carga el condensador de muestreo en 12 µs venga de donde venga. El divisor de la LDR, en penumbra (LDR de cientos de kilohmios), se ve como más de 100 kΩ, y el condensador arrastra parte de la tensión del canal anterior, el potenciómetro: la segunda copia de la simulación. Remedios: un seguidor en el canal de la LDR; 100 nF en el pin si lees la luz despacio (el arrastre medio es `Rs·Cs·ΔV·f`); leer ADC2 dos veces y quedarte con la segunda; o bajar el divisor a 10–22 kΩ, gastando más.
</details>

## Resumen

- El **antialias** atenúa lo que haya por encima de `fs/2` hasta medio LSB (66 dB con 10 bits); **sobremuestrear** y promediar lo relaja.
- El condensador de muestreo arrastra el canal anterior con fuentes de más de unos 10 kΩ. Un condensador en el pin sirve con muestreo lento (`Rs·Cs·ΔV·f`); un **seguidor** con salida a los raíles, siempre.
- **Escalar y desplazar** con tres resistencias y un seguidor; el firmware deshace la red con los valores reales.
- La referencia entra en la medida: ratiométrico para divisores, referencia externa para tensiones absolutas.
- El ruido baja el **ENOB**, pero con al menos un LSB de ruido, 4ⁿ lecturas ganan `n` bits de resolución (no de exactitud).
- Un Sallen-Key de 300 Hz tras la PWM de 10 bits iguala el rizado de un RC de 33 kΩ y 1 µF y se asienta cuarenta veces antes.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Con la misma fuente de 125 kΩ y 100 nF en el pin, ¿por qué el NTC leído una vez por segundo sale bien y un canal leído 5000 veces por segundo no?</summary>

El de 100 nF hace de depósito: cede la carga de cada muestra casi sin cambiar de tensión, y la fuente lo recarga con τ = 125 kΩ × 100 nF = 12,5 ms. Una vez por segundo, sobra tiempo. Con 200 µs entre muestras no: la corriente media que se lleva el muestreo, `Cs·ΔV·f`, produce en la resistencia de la fuente una caída constante, `Rs·Cs·ΔV·f`. Un condensador mayor no lo arregla, porque la caída media no depende de él.
</details>

<details class="ej" markdown="1">
<summary>2. Diseña la red para llevar ±10 V a 0,25–4,75 V. ¿Qué valores E24 usarías?</summary>

Ganancia `4,5/20 = 0,225` y centro 2,5 V. Con `Rp` = 4,5 kΩ: `R1 = Rp/0,225` = 20 kΩ, `R2 = Rp/0,5` = 9 kΩ y `R3 = 1/(1/4500 − 1/20000 − 1/9000)` ≈ 16,4 kΩ. En E24, 20 kΩ, 9,1 kΩ y 16 kΩ; recalcula centro y ganancia con `red()` y ponlos en el firmware. La red carga la fuente con unos 26 kΩ, y si la señal puede salirse de ±10 V, el nodo se saldrá de 0–5 V: protégelo (capítulo 3).
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero promedia 64 lecturas de un sensor de temperatura para «tener 13 bits», pero el resultado salta de escalón en escalón de 10 bits. La señal es limpia y lleva un RC de 1 Hz delante. ¿Por qué?</summary>

Porque no hay ruido: las 64 lecturas dan el mismo código y su media es ese código. El sobremuestreo necesita que la entrada varíe al menos un LSB entre lecturas (*dither*). Se puede añadir a propósito (una triangular pequeña o uno o dos LSB de ruido sumados a la entrada, que el promedio quita) o aceptar que 10 bits bastan. Y aunque se gane resolución, la exactitud sigue limitada por la referencia, el offset y la ganancia (capítulo 27).
</details>
