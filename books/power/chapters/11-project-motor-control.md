# Proyecto de mesa: control de un motor con puente H

En este proyecto vas a juntar la parte II en un aparato completo: un **controlador de motor de continua** gobernado por el ATmega328P. Por la UART le dices «adelante al 75 %», «atrás al 40 %» o «para», y él hace el resto: arranca con una **rampa** para no pedir de golpe la corriente de arranque, **invierte el sentido** solo después de dejar que el motor se pare, **mide la corriente** con un shunt y el ADC, **la limita** cuando pasa del par que aguanta la reductora y, si el motor sigue atascado medio segundo, **se desconecta** y espera a que alguien lo rearme. El motor es el de referencia (el GM8224S026 del capítulo 9) y el puente, el de ese capítulo, con los drivers de lado alto del capítulo 8 y las protecciones del capítulo 10.

Repasa la conmutación del MOSFET (capítulo 7), el driver de lado alto (capítulo 8), el puente H, el modelo del motor, el signo y magnitud y el límite de la reductora (capítulo 9), y el bombeo del bus y las protecciones de la entrada (capítulo 10). Del lado del microcontrolador, lo que necesitas está en *Electrónica digital y microcontroladores*: el Timer1 y el PWM (capítulo 14), el ADC (capítulo 16), la UART (capítulo 20) y la separación entre la lógica y el hardware (capítulo 24).

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA: escribe tú el firmware, pieza a pieza, y prueba cada una antes de sumarla. La lógica de control se prueba en el PC contra un motor simulado antes de grabar nada; un error de signo en un puente H no se depura mirando cómo humea un MOSFET.

    **Seguridad**: la potencia sale de una **fuente de laboratorio de 12 V con el límite de corriente a 1,5 A**; nada usa la red de 230 V. Monta y cambia cables siempre con la fuente apagada. Los MOSFET y el shunt se calientan poco en este proyecto, pero si algo falla (dos transistores de la misma rama encendidos) se calientan en segundos: toca los encapsulados con el dorso de un dedo antes de agarrarlos. No bloquees con la mano el eje de salida de la reductora: con el motor parado da más de 6 N·m (capítulo 9); la protección se prueba con un potenciómetro, como se explica en la etapa 3.

## Lo que necesitas

- **Placa con ATmega328P** a 16 MHz (Uno, Nano o clon), alimentada por su USB, que además lleva la UART al PC.
- **Motorreductor de 12 V**: el de referencia es el Ametek Pittman GM8224S026 (capítulo 9). Cualquier motor de escobillas de 12 V de menos de 1 A en vacío sirve, pero los valores de la tabla son los del de referencia.
- **Dos MIRF9540N** (IRF9540N) arriba y **dos MIRLZ44N** (IRLZ44N) abajo, con un pequeño disipador de aletas para cada uno (con 0,2 A apenas hacen falta; con un motor mayor, sí).
- **Dos drivers de lado alto del capítulo 8**, uno por cada P: por driver, dos 2N3904, un 2N3906, resistencias de 1 kΩ (dos), 10 kΩ y 4,7 Ω, y un condensador cerámico de 220 pF.
- Para las puertas de abajo: dos resistencias de **100 Ω** en serie y dos de **10 kΩ** de puerta a fuente.
- **Dos Schottky SS34**, uno en paralelo con cada transistor de arriba (cátodo hacia +12 V): la recirculación del signo y magnitud pasa por ellos y no por el diodo de cuerpo, que es más lento y cae más.
- **Shunt de 0,22 Ω ± 1 %, 1 W**, de las fuentes de los dos N a masa; filtro de **1 kΩ** y **1 µF** (cerámico X7R) hasta ADC0 (A0).
- Protección de la entrada: un **MF-R110** en serie con el +12 V, un **SMAJ15A** del bus a masa (banda hacia +12 V), un electrolítico de **470 µF y 25 V** y un cerámico de **100 nF** junto al puente.
- Para la etapa 1, una resistencia de **470 Ω y ½ W**; para la etapa 3, una resistencia de **47 kΩ** y un **potenciómetro de 10 kΩ**.
- **Fuente de laboratorio** con límite de corriente, **multímetro** (con escala de 200 mV) y **osciloscopio** de dos canales; el analizador lógico ayuda en la etapa 1.

El diagrama de bloques del conjunto; el esquema del puente es el del capítulo 9 y el de cada driver, el del capítulo 8:

![Diagrama de bloques del controlador. Arriba, la fuente de laboratorio de 12 V y 2 A pasa por el fusible rearmable MF-R110 y llega al SMAJ15A con el electrolítico de 470 µF a masa; de ahí baja al puente H. A la izquierda, el ATmega328P (Timer1 a 20 kHz, ADC con referencia de 1,1 V y UART para órdenes y avisos), conectado por debajo al PC por el USB-serie. De sus pines PD6 y PD7 salen flechas a los drivers de QA y QB (los de lado alto del capítulo 8) y de PB1 y PB2 a las puertas de QC y QD (con 100 Ω y 10 kΩ); las dos cajas atacan el puente H (QA y QB MIRF9540N, QC y QD MIRLZ44N, SS34 en QA y QB). Los nudos A y B del puente van al motor GM8224S026. Del puente baja una flecha al shunt de 0,22 Ω, que está en las fuentes de QC y QD, y de él otra, por el filtro RC de 1 kΩ y 1 µF, a la entrada ADC0 del ATmega.](figures/11-motor-controller.svg "El controlador en bloques: el ATmega decide, los drivers traducen, el shunt informa")

Las conexiones que importan:

- **PD6** mueve el driver de QA (rama izquierda, nudo A) y **PD7** el de QB (rama derecha, nudo B). Un 1 en el pin enciende el P (el driver del capítulo 8 no invierte).
- **PB1 (OC1A)** mueve QC (abajo a la izquierda) y **PB2 (OC1B)** mueve QD (abajo a la derecha), por sus 100 Ω.
- Hacia delante conducen QA y QD (corriente de A a B por el motor); hacia atrás, QB y QC. **QA y QC están en la misma rama**, igual que QB y QD: esas dos parejas no pueden estar encendidas a la vez.
- **Masas**: la masa de la placa del ATmega se une a la del puente en un solo punto, en el extremo de masa del shunt. El 1 µF del filtro va también a ese punto, no a cualquier sitio del cable de masa del motor, por donde pasan los picos de la conmutación (capítulo 26).

## Las medidas esperadas

| Medida | Valor esperado | Margen razonable | Dónde |
|---|---|---|---|
| PWM en PB2 (QD), adelante al 75 % | 20 kHz, 37,5 µs en alto | exacto: lo da el cristal | Etapa 1 |
| Tensión media en 470 Ω entre A y B, al 75 % | 9,0 V | de 8,8 a 9,1 V | Etapa 1 |
| Potencia en esa resistencia | 0,23 W | — | Etapa 1 |
| Velocidad del eje de salida, al 75 % | 19,6 rpm (una vuelta cada 3,1 s) | ±20 %: rozamiento de la reductora | Etapa 2 |
| Corriente del motor (multímetro en serie) | 141 mA | de 110 a 200 mA | Etapa 2 |
| Corriente media de la fuente | 107 mA | de 85 a 150 mA | Etapa 2 |
| Tensión en ADC0 (multímetro, escala de 200 mV) | 23,6 mV | ±20 %, como la corriente | Etapa 2 |
| Lectura del ADC y corriente estimada | 22 cuentas, 143 mA | ±2 cuentas (±13 mA) | Etapa 2 |
| ADC0 a partir de la que se avisa / se limita, al 75 % | 71 mV / 89 mV | — | Etapa 3 |
| De la orden «a 75» al 75 % | 601 ms (300 de pausa y 300 de rampa) | exacto: lo cuenta el firmware | Etapa 3 |
| Cambio de sentido: motor sin tensión | 600 ms | exacto | Etapa 3 |
| Potenciómetro a 325 mV con el motor al 75 % | d cae a 14 en 2 ms; FALLO 0,5 s después | ±2 ms | Etapa 3 |
| Rotor bloqueado (solo simulado) | pico de 1,73 A, media limitada de 510 mA, FALLO a los 0,55 s | — | Solución |

Los valores de la etapa 2 salen de simular el puente completo con los modelos del libro, el motor de referencia, el shunt y el filtro, adelante al 75 %, desde una velocidad cercana a la de régimen:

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

```spice
* archivo: motor.inc
* Motor de continua de referencia (Pittman GM8224S026): bornes a y b, velocidad en w (1 V = 1 rad/s).
.subckt MOTOR a b w params: tl=0
R1 a x 4.33
L1 x y 2.34m
Vi y z 0
Be z b V=0.0218*v(w)
Bt 0 w I=0.0218*i(Vi) - (2.5m + {tl})*tanh(v(w)/2) - 1.4u*v(w)
Cj w 0 1.6u
.ends MOTOR
```

```spice
Proyecto: puente H adelante al 75 por ciento
.include potencia.lib
.include motor.inc
Vin vin 0 12
MA a ga vin MIRF9540N
MB b gb vin MIRF9540N
MC a gc s MIRLZ44N
MD b gd s MIRLZ44N
DA a vin DSS34
DB b vin DSS34
* QA encendido (el driver deja su puerta a 0,1 V), QB y QC apagados, PWM en QD
Vga ga 0 0.1
Vgb gb 0 12
Vgc gc 0 0
Vpwm pwm 0 pulse(0 5 0 20n 20n 37.5u 50u)
Rgd pwm gd 100
Rpd gd 0 10k
Rsh s 0 0.22
Rf s adc 1k
Cf adc 0 1u
Vsen a am 0
X1 am b w MOTOR
.ic v(w)=380
.control
tran 20n 60m 40m uic
meas tran w_media avg v(w) from=40m to=60m
meas tran i_motor avg i(Vsen) from=40m to=60m
meas tran v_adc avg v(adc) from=40m to=60m
meas tran i_fuente avg i(Vin) from=40m to=60m
let rpm = w_media * 60 / (2 * pi) / 187.7
print rpm  $ => 19,6
print i_motor  $ => 141 mA
print v_adc  $ => 23,6 mV
print i_fuente  $ => -107 mA
.endc
.end
```

Fíjate en las tres corrientes. Por el motor pasan 141 mA casi constantes (la bobina alisa el PWM: capítulo 9). Por el shunt solo pasan mientras QD conduce, el 75 % del tiempo, así que su media es el 75 % de 141 mA, y eso es lo que ve el ADC después del filtro: 141 mA · 0,22 Ω · 0,75 = 23,3 mV (la simulación da 23,6 porque la corriente del motor no es plana del todo). Y la fuente da todavía menos, 107 mA, porque durante el 25 % restante la corriente recircula por QA y el SS34 sin salir de ella. **Para saber la corriente del motor a partir del shunt hay que dividir por el ciclo de trabajo**, y eso es lo que hará el firmware.

Los cálculos del resto de la tabla:

```python
F_CPU, TOP = 16e6, 799
VREF, R_SH = 1.1, 0.22

def cuentas(v):                       # lectura ideal del ADC de 10 bits
    return round(v * 1024 / VREF)

def estimada_ma(adc, d):              # lo mismo que calcula control_corriente_ma()
    return adc * 15625 // (4 * max(d, 80))

def v_adc(i_motor, d, r_sh=R_SH):     # media del shunt filtrado: solo pasa en el encendido
    return i_motor * r_sh * d / 800

print(F_CPU / (TOP + 1))  # => 20000.0
print(round(12 * 600 / 800, 1))  # => 9.0
print(round(12 ** 2 * 0.75 / 470, 2))  # => 0.23
print(cuentas(0.0236), estimada_ma(cuentas(0.0236), 600))  # => 22 143
print(round(v_adc(0.430, 600) * 1000, 1), round(v_adc(0.540, 600) * 1000, 1))  # => 71.0 89.1
print(round(5 * 10 / (47 + 10), 3))  # => 0.877
```

El margen de la tensión media en la resistencia lo dan las caídas en los MOSFET (unos 30 mA por R_DS(on) de décimas de ohmio: milivoltios) y la exactitud de la fuente. El de la velocidad y la corriente del motor, el rozamiento de la reductora y las escobillas, que el modelo solo conoce por los datos típicos de la hoja (capítulo 9). La última línea es el máximo del potenciómetro de la etapa 3, que con 47 kΩ en serie no pasa de 0,88 V y no puede dañar la entrada.

## Etapa 1: el puente sin motor

Monta el puente con sus drivers, el shunt y las protecciones, pero sin motor: entre A y B pon la resistencia de 470 Ω. Antes de conectar la fuente de 12 V, con solo el USB, graba un programa de prueba y comprueba con el osciloscopio o el analizador lógico que los pines hacen lo que deben.

Todo lo que toca los pines del puente va en un único fichero, `puente.h`, y en una única función, `puente_aplicar(dir, d)`: el resto del firmware nunca escribe en `PORTD` ni en `TCCR1A`. Así, la regla de seguridad del puente (QA y QC nunca a la vez, ni QB y QD) se comprueba en un solo sitio. El Timer1 va en modo 14 (*fast PWM* con el TOP en ICR1), con ICR1 = 799 y sin divisor: 16 MHz / 800 = 20 kHz, por encima de lo audible y con 800 pasos de ciclo de trabajo; `d` va de 0 a 800 y `OCRx = d − 1`. En signo y magnitud, el transistor de arriba del sentido elegido se queda encendido y el PWM va al de abajo de la otra rama. Usa el `uart.h` del capítulo 10 de *Digital*:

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
// archivo: puente.h
// El puente H del proyecto: QA y QB (MIRF9540N, con el driver del capítulo 8) en PD6 y PD7;
// QC y QD (IRLZ44N) en OC1A (PB1) y OC1B (PB2). PWM de 20 kHz en signo y magnitud.
#ifndef PUENTE_H
#define PUENTE_H
#include <avr/io.h>

#define TOP_PWM 799u                    // 16 MHz / 800 = 20 kHz

static inline void puente_iniciar(void) {
    PORTD &= ~(_BV(PD6) | _BV(PD7));    // los dos de arriba, apagados
    DDRD |= _BV(PD6) | _BV(PD7);
    PORTB &= ~(_BV(PB1) | _BV(PB2));    // los de abajo, a 0 mientras no haya PWM
    DDRB |= _BV(PB1) | _BV(PB2);
    ICR1 = TOP_PWM;
    TCCR1A = _BV(WGM11);                // modo 14: fast PWM con TOP = ICR1; salidas desconectadas
    TCCR1B = _BV(WGM13) | _BV(WGM12) | _BV(CS10);
}

// La única función que toca los pines del puente. dir: +1 adelante (QA fijo y PWM en QD),
// -1 atrás (QB fijo y PWM en QC), 0 todo apagado. d de 0 a 800.
static inline void puente_aplicar(int8_t dir, uint16_t d) {
    static int8_t dir_actual = 0;
    if (dir != dir_actual) {            // cambio de sentido: primero, todo apagado
        TCCR1A &= ~(_BV(COM1A1) | _BV(COM1B1));
        PORTD &= ~(_BV(PD6) | _BV(PD7));
        dir_actual = 0;
        if (dir == 0) return;
        PORTD |= (dir > 0) ? _BV(PD6) : _BV(PD7);
        dir_actual = dir;
    }
    if (dir == 0) return;
    uint8_t com = (dir > 0) ? _BV(COM1B1) : _BV(COM1A1);
    if (d == 0) {
        TCCR1A &= ~com;                 // 0 %: el pin vuelve a PORTB, que está a 0
    } else {
        if (dir > 0) OCR1B = d - 1; else OCR1A = d - 1;
        TCCR1A |= com;
    }
}
#endif
```

Fíjate en el orden de `puente_aplicar()` al cambiar de sentido: primero desconecta los dos PWM y apaga los dos de arriba, y solo después enciende el nuevo. Y en el 0 %: con `COM1x1` a 0 el pin vuelve a ser una salida normal que vale lo que diga `PORTB`, que es 0, en lugar de dar un pulso de un ciclo de reloj, que es lo que da el modo *fast PWM* con `OCR1x = 0`.

Para comprobar la frecuencia sin osciloscopio, el propio ATmega puede contar flancos: un cable de PB2 a PD4 (T0, la entrada de reloj externo del Timer0) y el Timer0 contando durante 10 ms. Deberían ser 200:

```avr
// puente: PB2 -> PD4
#include "uart.h"
#include "puente.h"
#include <avr/interrupt.h>
#include <avr/sleep.h>
#include <util/delay.h>

int main(void) {
    uart_iniciar();
    puente_iniciar();
    puente_aplicar(+1, 600);                 // adelante al 75 %: QA encendido, PWM en QD
    TCNT0 = 0;
    TCCR0B = _BV(CS02) | _BV(CS01) | _BV(CS00);   // el Timer0 cuenta flancos en T0 (PD4)
    _delay_ms(10);
    uint8_t flancos = TCNT0;
    printf("%u flancos en 10 ms\n", flancos);  // => 200 flancos en 10 ms
    printf("ICR1 = %u, OCR1B = %u\n", ICR1, OCR1B);  // => ICR1 = 799, OCR1B = 599
    printf("QA %u, QB %u\n", (PORTD >> PD6) & 1, (PORTD >> PD7) & 1);  // => QA 1, QB 0
    cli();
    sleep_mode();
}
```

Y para comprobar la lógica de seguridad, un programa que recorre los casos y lee el estado del puente en los propios registros:

```avr
#include "uart.h"
#include "puente.h"
#include <avr/interrupt.h>
#include <avr/sleep.h>

// Lee el estado real del puente en los registros: QA y QB encendidos, QC y QD con PWM.
static const char *estado(void) {
    static char texto[32];
    uint8_t qa = (PORTD >> PD6) & 1, qb = (PORTD >> PD7) & 1;
    uint8_t qc = (TCCR1A & _BV(COM1A1)) != 0, qd = (TCCR1A & _BV(COM1B1)) != 0;
    snprintf(texto, sizeof texto, "QA%u QB%u QC%u QD%u %s", qa, qb, qc, qd,
             (qa && qc) || (qb && qd) ? "CORTOCIRCUITO" : "bien");
    return texto;
}

int main(void) {
    uart_iniciar();
    puente_iniciar();
    printf("inicio:   %s\n", estado());  // => inicio:   QA0 QB0 QC0 QD0 bien
    puente_aplicar(+1, 400);
    printf("adelante: %s\n", estado());  // => adelante: QA1 QB0 QC0 QD1 bien
    puente_aplicar(+1, 0);
    printf("al 0 %%:   %s\n", estado());  // => al 0 %:   QA1 QB0 QC0 QD0 bien
    puente_aplicar(-1, 400);
    printf("atrás:    %s\n", estado());  // => atrás:    QA0 QB1 QC1 QD0 bien
    puente_aplicar(0, 0);
    printf("parado:   %s\n", estado());  // => parado:   QA0 QB0 QC0 QD0 bien
    cli();
    sleep_mode();
}
```

Con eso bien, conecta la fuente de 12 V (límite a 1,5 A; deberías ver unos pocos miliamperios con el puente apagado) y mide con el multímetro la tensión entre A y B con el programa de la etapa 1: 9,0 V. Con el osciloscopio, mira la puerta de QD (pulsos de 0 a 5 V a 20 kHz) y el nudo B (de 12 V a casi 0, invertido). Repite con `puente_aplicar(-1, 600)`: −9,0 V entre A y B.

<details class="ej" markdown="1">
<summary>Pista: el multímetro marca 12 V, no 9 V</summary>

Lo más probable es que QD esté siempre encendido: mira su puerta con el osciloscopio. Si está fija a 5 V, el PWM no llega (`COM1B1` sin poner, o el pin equivocado: OC1B es PB2, el D10 de la placa). Si en la puerta hay pulsos pero B no baja a cero en cada uno, revisa los 100 Ω y que la fuente de QD vaya al shunt. Un 12 V fijo también lo da QB encendido a la vez que QD, y eso no es una medida: es un cortocircuito limitado por la fuente. Si la fuente entra en limitación de corriente nada más encender, apágala y revisa los drivers antes que nada.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué el 0 % no es OCR1B = 0?</summary>

En *fast PWM* no invertido, la salida se pone a 1 al empezar el periodo (el contador vuelve a 0) y a 0 cuando el contador llega a OCR1B. Con OCR1B = 0, las dos cosas pasan en el mismo ciclo y la hoja de datos del ATmega328P avisa, en la descripción del modo *fast PWM* del Timer1, de que sale un pulso estrecho en cada periodo. Para un LED da igual; para la puerta de un MOSFET es un encendido de 62,5 ns cada 50 µs, demasiado corto para conducir de verdad pero suficiente para meter pérdidas de conmutación sin hacer nada. Desconectar la salida del temporizador es limpio.
</details>

## Etapa 2: la medida de corriente

Quita la resistencia de 470 Ω y conecta el motor entre A y B. Monta el filtro (1 kΩ del extremo alto del shunt a A0 y 1 µF de A0 al extremo de masa del shunt). Escribe una función que lea ADC0 con la **referencia interna de 1,1 V** (`REFS1` y `REFS0` en ADMUX) y otra que convierta la lectura en la corriente del motor.

¿Por qué la referencia de 1,1 V y no los 5 V? Con 141 mA el shunt da 23,6 mV de media: con 5 V de referencia, 4,9 mV por cuenta, serían 4 o 5 cuentas y la corriente saldría con saltos de 30 mA. Con 1,1 V son 1,07 mV por cuenta y 22 cuentas. El precio: la entrada no puede pasar de 1,1 V, que con el 0,22 Ω son 5 A en el shunt: de sobra.

La conversión, con la cadena entera en enteros (el ATmega no tiene coma flotante y la emula despacio):

- el ADC da `adc` cuentas de 1100/1024 mV;
- en el shunt, la media es `adc · 1100/1024 mV`, y dividida por 0,22 Ω, la corriente media del shunt en mA;
- y dividida por el ciclo de trabajo `d/800`, la del motor: `i = adc · 1100 · 800 / (1024 · 0,22 · d) = adc · 15625 / (4 · d)` mA.

Por debajo del 10 % (d < 80) la estimación deja de ser fiable: el shunt solo conduce unos microsegundos por periodo, la corriente media apenas son unas cuentas y dividir por un `d` pequeño multiplica el error. El firmware usa entonces `d = 80` en la cuenta, lo que da una estimación por defecto, menor que la real (vuelve a ella en el apartado de la avería).

Pon el motor adelante al 75 % con el programa de la etapa 1 y mide: la velocidad del eje de salida con un trozo de cinta y un cronómetro (una vuelta cada 3,1 s), la corriente del motor con el multímetro en serie (141 mA; el multímetro promedia) y la tensión en A0 (23,6 mV, con la escala de 200 mV). Luego imprime la lectura del ADC y la estimación: unas 22 cuentas y 143 mA. El programa de prueba de esta etapa, con las tensiones del simulador, está en la solución.

<details class="ej" markdown="1">
<summary>Pista: la primera lectura sale muy alta</summary>

Al cambiar la referencia del ADC a la interna, el condensador de AREF tiene que cargarse a 1,1 V y la referencia tarda en asentarse; la hoja de datos del ATmega328P avisa, en el apartado sobre el cambio de canal o de referencia del ADC, de que la primera conversión después de cambiar de referencia puede salir mal. Espera un milisegundo y tira la primera lectura. Además, la primera conversión tras activar el ADC tarda 25 ciclos de su reloj en lugar de 13.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué un filtro de 1 ms?</summary>

En el shunt hay pulsos de 0 a 31 mV a 20 kHz. Sin filtro, el ADC muestrea en un instante cualquiera y lee 31 mV o 0 según le toque: un ruido enorme. El filtro RC de 1 ms promedia muchos periodos de 50 µs: su rizado es de una fracción de cuenta. Y es lo bastante rápido para el lazo de protección, que mira la corriente una vez por milisegundo. Más lento, la protección llegaría tarde; más rápido, el rizado del PWM volvería a la lectura. La otra solución, muestrear en mitad de cada pulso sincronizado con el Timer1, está en «Para ir más allá».
</details>

## Etapa 3: la lógica de control

Esta es la parte que hay que pensar, y se escribe **en C estándar, sin tocar ni un registro**, para poder probarla en el PC. Una estructura con el estado y tres funciones, en `control.h`:

- `control_consigna(c, dir, d)`: lo que pide el usuario. `dir = 0` (o `d = 0`) es parar, y es la única forma de salir de un fallo.
- `control_paso(c, adc)`: se llama una vez por milisegundo con la lectura del ADC y decide el `dir` y el `d` que el firmware pasa a `puente_aplicar()`.
- `control_corriente_ma(adc, d)`: la conversión de la etapa 2.

La lógica es una máquina de estados (capítulo 5 de *Digital*) con cuatro estados:

- **PARADO**: todo apagado. Si llega una consigna con sentido, pasa a PAUSA.
- **PAUSA**: todo apagado durante 300 ms, para que el motor se pare antes de aplicarle tensión en el otro sentido (frenar a contracorriente pide el doble de corriente que arrancar: capítulo 9). Luego, MARCHA en el sentido de la consigna.
- **MARCHA**: el ciclo de trabajo se acerca a la consigna con una rampa de 2 pasos por milisegundo (del 0 al 100 % en 0,4 s). Si la consigna pide el otro sentido, la rampa baja hasta 0 y, al llegar, PAUSA.
- **FALLO**: todo apagado hasta que llegue una consigna de parada.

Y la protección, en cada paso de MARCHA y antes que la rampa:

- **Limitar**: si la corriente estimada pasa de 540 mA (el límite de par de la reductora: capítulo 9), recorta el ciclo de trabajo en proporción, `d = d · 540 / i`. La corriente de un motor con la velocidad fijada es proporcional a la tensión media, así que un solo paso la deja cerca del límite.
- **Desconectar**: si pasa de 430 mA (el 80 % del límite) durante 500 ms seguidos, el motor está atascado: FALLO. Limitar indefinidamente no es una solución: con el rotor parado, toda la potencia se queda en el bobinado.

El motor simulado para las pruebas está en `planta.h`: el modelo del capítulo 9 resuelto paso a paso cada microsegundo, en el puente en signo y magnitud (con la recirculación por el SS34 y la vuelta a la fuente por los diodos cuando la corriente va contra el sentido aplicado), con el shunt, su filtro y un ADC de 10 bits. Devuelve la lectura del ADC al final de cada milisegundo, que es justo lo que recibirá `control_paso()`:

```c
// archivo: planta.h
// El motor de referencia (capítulo 9) en un puente H con signo y magnitud, simulado paso a paso
// cada microsegundo, con el shunt de 0,22 ohmios, su filtro RC de 1 ms y el ADC de 10 bits a 1,1 V.
#ifndef PLANTA_H
#define PLANTA_H
#include <math.h>
#include <stdint.h>

typedef struct {
    double i, w;          // corriente (A, positiva de A a B) y velocidad (rad/s)
    double v_filtro;      // tensión del filtro RC del shunt (V)
    int bloqueado;        // 1: el eje no puede girar
    double i_pico;        // la mayor |i| vista
    double i_media;       // corriente media del último milisegundo
} planta_t;

enum { PERIODO_US = 50 };                 // PWM de 20 kHz
static const double V_BUS = 12.0, R_M = 4.33, L_M = 2.34e-3, K_M = 0.0218, J_M = 1.6e-6;
static const double T_F = 2.5e-3, B_V = 1.4e-6, R_ON = 0.12, V_D = 0.4;
#ifndef R_SH
#define R_SH 0.22                          // el shunt; una prueba puede cambiarlo con -DR_SH=...
#endif

// Tensión en el motor según el estado del puente y el signo de la corriente.
// conduce: el MOSFET de abajo activo está encendido en esta parte del periodo.
static double planta_tension(int dir, int conduce, double i, int *abierto) {
    *abierto = 0;
    if (dir != 0 && conduce) return dir * V_BUS - i * (R_ON + R_SH);
    if (dir != 0 && i * dir > 0) return -dir * V_D;        // recircula por arriba
    if (i > 0) return -(V_BUS + 2 * V_D);                  // vuelve a la fuente por los diodos
    if (i < 0) return V_BUS + 2 * V_D;
    *abierto = 1;                                          // corriente nula: el motor, en vacío
    return 0.0;
}

// Avanza un milisegundo con el sentido y el ciclo de trabajo dados; devuelve la lectura del ADC.
static uint16_t planta_ms(planta_t *p, int dir, uint16_t d) {
    const double dt = 1e-6;
    double suma = 0.0;
    for (int t = 0; t < 1000; t++) {
        int conduce = (t % PERIODO_US) * 800 < (int)d * PERIODO_US;
        int abierto;
        double e = K_M * p->w;
        double v = planta_tension(dir, conduce, p->i, &abierto);
        if (abierto) v = e;                         // sin corriente, el borne sigue a E
        double i_nueva = p->i + (v - e - R_M * p->i) / L_M * dt;
        if (!conduce || dir == 0) {                 // los diodos no dejan que la corriente cambie de signo
            if ((p->i > 0 && i_nueva < 0) || (p->i < 0 && i_nueva > 0)) i_nueva = 0;
        }
        p->i = i_nueva;
        if (fabs(p->i) > p->i_pico) p->i_pico = fabs(p->i);
        suma += p->i;
        double par = K_M * p->i;
        if (p->bloqueado || (fabs(p->w) < 0.01 && fabs(par) <= T_F)) {
            p->w = 0.0;                             // parado: la fricción seca lo retiene
        } else {
            double signo = p->w > 0 ? 1.0 : (p->w < 0 ? -1.0 : (par > 0 ? 1.0 : -1.0));
            p->w += (par - T_F * signo - B_V * p->w) / J_M * dt;
        }
        double i_shunt = (dir != 0 && conduce) ? p->i * dir : 0.0;
        p->v_filtro += (R_SH * i_shunt - p->v_filtro) / 1e-3 * dt;
    }
    p->i_media = suma / 1000.0;
    double cuentas = p->v_filtro * 1024.0 / 1.1;
    if (cuentas < 0) cuentas = 0;
    return cuentas > 1023 ? 1023 : (uint16_t)(cuentas + 0.5);
}
#endif
```

Con `control.h` escrito, el programa de prueba tiene que comprobar, con este motor simulado, que:

1. con «a 75», el ciclo de trabajo llega a 600 a los 601 ms de la orden (300 ms de pausa y 300 de rampa), sin picos de corriente apreciables (menos de 0,3 A: el arranque directo da 2,5 A, capítulo 9), y que la estimación de corriente se parece a la real;
2. con «t 75» desde ahí, el sentido cambia a los 600 ms (300 de rampa de bajada y 300 de pausa) y el motor acaba a la misma velocidad al revés;
3. con el rotor bloqueado, la corriente media queda limitada a unos 510 mA y el control pasa a FALLO en algo más de medio segundo;
4. en FALLO, una consigna nueva no rearma, y una parada sí.

En la mesa, la protección se prueba con una corriente de mentira: desconecta el 1 kΩ del shunt y llévalo al cursor de un potenciómetro de 10 kΩ que esté entre masa y una resistencia de 47 kΩ a 5 V (de 0 a 0,88 V). Con el potenciómetro abajo, pon el motor al 75 % y súbelo poco a poco: por encima de unos 71 mV el firmware empieza a contar; por encima de 89 mV recorta el ciclo de trabajo y el motor frena; medio segundo después, se para y el informe dice FALLO. A partir de 89 mV la corriente estimada sube al recortar (la tensión del potenciómetro no baja con el ciclo de trabajo, como sí haría la de un motor real), y el ciclo de trabajo cae a casi nada en dos pasos: es el peor caso, el que obliga a desconectar.

Por último, el firmware: un *tick* de 1 ms con el Timer0 en modo CTC, un bucle principal que nunca espera (lee las órdenes de la UART carácter a carácter, sin `fgets`), y en cada *tick* la lectura del ADC, `control_paso()` y `puente_aplicar()`. Cada 100 ms, un informe por la UART con el sentido, el ciclo de trabajo, la corriente estimada y el estado.

<details class="ej" markdown="1">
<summary>Pista: la rampa no termina nunca</summary>

Las consignas son múltiplos de 8 (el porcentaje por 8), pero después de un recorte de la protección `d` puede quedar impar. Con pasos de 2, un `d` impar salta por encima de la consigna y vuelve, sin pararse nunca en ella. La comparación tiene que acercarse sin pasarse: si falta menos de un paso, ir directamente al objetivo. Y cuidado con restar enteros sin signo: `c->d - objetivo` con `d < objetivo` no es negativo, sino un número enorme.
</details>

<details class="ej" markdown="1">
<summary>Pista: el informe por la UART desordena el control</summary>

A 9600 baudios, cada carácter tarda 1,04 ms. Un `printf` de 40 caracteres en mitad del bucle lo bloquea unos 42 ms: durante ese tiempo no hay lecturas, ni rampa, ni protección, y los *ticks* se pierden. Prepara el informe en un búfer con `snprintf` y saca **un carácter por milisegundo**, solo si el registro de la UART está libre (`UDRE0`). Los 40 caracteres salen en 40 ms, antes del siguiente informe.
</details>

<details class="ej" markdown="1">
<summary>Pista: el motor bloqueado no llega nunca a FALLO</summary>

Mira el orden: hay que contar antes de limitar. Si se limita primero y se sale de la función (como hace la solución, para no aplicar la rampa en el mismo paso), y la cuenta va después, nunca se llega a contar mientras se limita y el motor bloqueado no pasa nunca a FALLO. Es un error fácil de cometer y fácil de detectar con la prueba 3.
</details>

## Avería

Un compañero ha montado el proyecto y dice que su motor «no tiene fuerza»: con «a 75», el eje de salida apenas se mueve (menos de una vuelta por minuto) y el motor zumba. El informe de la UART dice MARCHA, un ciclo de trabajo que baila entre 60 y 80 y unos 520 mA, nunca FALLO. Su multímetro en serie con el motor marca 116 mA, y la tensión en A0 es de unos 80 mV. Con el motor desconectado del puente y en vacío, a 9 V directos de la fuente, gira normal.

<details class="ej" markdown="1">
<summary>Solución</summary>

El firmware cree que pasan 520 mA y en realidad pasan 116: la estimación es unas 4,5 veces la corriente real. El motor está bien (gira normal a 9 V) y el control hace lo que debe con lo que lee: como la corriente «pasa del límite», recorta el ciclo de trabajo, y como al recortar la estimación cae por debajo de 430 mA de vez en cuando, el contador de FALLO se reinicia y nunca se desconecta. El motor se arrastra con un 9 % de ciclo de trabajo.

Un factor constante entre la corriente real y la estimada apunta al shunt o a la referencia del ADC. 4,5 es casi exactamente 1 Ω / 0,22 Ω: ha puesto una resistencia de **1 Ω** (marrón-negro-oro-oro) en lugar de 0,22 Ω (rojo-rojo-plata-oro), que es fácil confundir con mala luz. Las cuentas con 1 Ω, al 75 % y la corriente del motor en vacío:

```python
v = v_adc(0.141, 600, r_sh=1.0)
print(round(v * 1000, 1), cuentas(v), estimada_ma(cuentas(v), 600))  # => 105.8 98 638
```

Con el motor al 75 %, el firmware estimaría 638 mA, por encima del límite: recorta, el motor frena y se queda donde el recorte y la rampa se equilibran. La simulación de la solución, con la planta modificada para usar 1 Ω, da un ciclo de trabajo medio de 72, 517 mA estimados frente a 116 reales y 0,7 rpm en el eje de salida, sin pasar nunca a FALLO. Para confirmarlo en la mesa, mide la resistencia del shunt con el puente sin alimentar (o la caída en él con el multímetro, que con el motor parado da la corriente directamente). Es una avería sutil: nada se calienta y nada se rompe, y el informe parece razonable si no se compara con un amperímetro. Por eso la etapa 2 compara la estimación con una medida independiente antes de confiar en ella.
</details>

## Para ir más allá

- **Disparo rápido con el comparador analógico.** El lazo del ADC actúa cada milisegundo, y con el filtro de 1 ms un cortocircuito en el motor pasaría varios milisegundos sin cortar (los MOSFET y el fusible lo aguantan, pero no es elegante). El comparador analógico del ATmega (capítulo 17 de *Digital*) puede comparar el shunt sin filtrar con una referencia (la de 1,1 V con un divisor) y disparar una interrupción que apague el puente en microsegundos.
- **Medir sincronizado con el PWM.** En lugar de filtrar, dispara el ADC desde el Timer1 en mitad de cada encendido (el ADC admite arranque automático por una comparación del Timer1): lees la corriente del motor directamente, sin dividir por `d`, y sin el retraso del filtro. Pide cuidado con el tiempo de muestreo del ADC frente a la duración del pulso a ciclos de trabajo bajos.
- **Recirculación rápida o mixta.** Cambia el signo y magnitud por el *locked anti-phase* del capítulo 9 (QA y QD contra QB y QC, en complementario, con tiempo muerto). Necesita el Timer1 con las dos salidas complementarias y el tiempo muerto hecho a mano, y la medida de corriente cambia porque el shunt ve la corriente con los dos signos.
- **Velocidad.** Un encoder en el eje del motor (los GM8224 se venden con uno) y un PI de velocidad por encima del lazo de corriente: un lazo en cascada como el del capítulo 20.
- **Protección contra la polaridad inversa** con el P-MOSFET del capítulo 10 en la entrada.

## Solución

<details class="ej" markdown="1">
<summary>Solución completa</summary>

La lógica de control, en C estándar: el mismo fichero se compila para el PC y para el ATmega.

```c
// archivo: control.h
// Lógica del control del motor: rampa, cambio de sentido y protección por corriente.
// No toca el hardware: se prueba igual en el PC que en el ATmega. Se llama una vez por milisegundo.
#ifndef CONTROL_H
#define CONTROL_H
#include <stdint.h>

#define D_MAX 800u           // 100 %: TOP + 1 del Timer1 (ICR1 = 799)
#define D_MIN_MEDIDA 80u     // por debajo del 10 %, la estimación de corriente no es fiable
#define RAMPA 2u             // pasos por milisegundo: de 0 al 100 % en 0,4 s
#define I_LIMITE_MA 540u     // el par máximo de la reductora (capítulo 9)
#define I_AVISO_MA 430u      // el 80 % del límite
#define T_LIMITE_MS 500u     // tanto tiempo seguido por encima del aviso: motor bloqueado
#define T_PAUSA_MS 300u      // todo apagado antes de invertir: el motor se para (capítulo 9)

typedef enum { PARADO, MARCHA, PAUSA, FALLO } estado_t;

typedef struct {
    estado_t estado;
    int8_t dir;           // sentido aplicado al puente: +1, -1 o 0 (todo apagado)
    uint16_t d;           // ciclo de trabajo aplicado, de 0 a D_MAX
    int8_t dir_obj;       // consigna
    uint16_t d_obj;
    uint16_t contador;    // ms en PAUSA o limitando
    uint16_t i_ma;        // última corriente estimada del motor
} control_t;

// Corriente del motor a partir del ADC (referencia de 1,1 V, shunt de 0,22 ohmios filtrado):
// i = adc · 1100/1024 mV / 0,22 ohmios · D_MAX/d = adc · 15625 / (4 · d) mA.
static inline uint16_t control_corriente_ma(uint16_t adc, uint16_t d) {
    if (d < D_MIN_MEDIDA) d = D_MIN_MEDIDA;
    uint32_t i = (uint32_t)adc * 15625u / (4u * d);
    return i > 65535u ? 65535u : (uint16_t)i;
}

static inline void control_iniciar(control_t *c) {
    *c = (control_t){.estado = PARADO};
}

// Nueva consigna. dir = 0 para: y es la única forma de salir de FALLO.
static inline void control_consigna(control_t *c, int8_t dir, uint16_t d) {
    if (d > D_MAX) d = D_MAX;
    if (dir == 0 || d == 0) {
        dir = 0;
        d = 0;
        if (c->estado == FALLO) control_iniciar(c);
    }
    c->dir_obj = dir;
    c->d_obj = d;
}

static inline void control_paso(control_t *c, uint16_t adc) {
    c->i_ma = control_corriente_ma(adc, c->d);
    switch (c->estado) {
    case FALLO:
        c->dir = 0;
        c->d = 0;
        return;
    case PAUSA:
        if (++c->contador >= T_PAUSA_MS) {
            c->contador = 0;
            c->dir = c->dir_obj;
            c->estado = c->dir ? MARCHA : PARADO;
        }
        return;
    case PARADO:
        if (c->dir_obj != 0) {
            c->dir = 0;
            c->contador = 0;
            c->estado = PAUSA;
        }
        return;
    case MARCHA:
        break;
    }
    // MARCHA: primero la protección, luego la rampa hacia la consigna.
    uint16_t objetivo = (c->dir_obj == c->dir) ? c->d_obj : 0;
    if (c->i_ma > I_AVISO_MA) {          // cerca del límite: ¿bloqueado?
        if (++c->contador >= T_LIMITE_MS) {
            c->estado = FALLO;
            c->dir = 0;
            c->d = 0;
            return;
        }
    } else {
        c->contador = 0;
    }
    if (c->i_ma > I_LIMITE_MA && c->d >= D_MIN_MEDIDA) {
        c->d = (uint16_t)((uint32_t)c->d * I_LIMITE_MA / c->i_ma);   // la corriente va con d
        return;
    }
    if (c->d < objetivo) {
        c->d = (uint16_t)(objetivo - c->d) > RAMPA ? c->d + RAMPA : objetivo;
    } else if (c->d > objetivo) {
        c->d = (uint16_t)(c->d - objetivo) > RAMPA ? c->d - RAMPA : objetivo;
    }
    if (c->d == 0 && objetivo == 0) {
        c->dir = 0;
        c->estado = (c->dir_obj != 0) ? PAUSA : PARADO;
    }
}
#endif
```

El programa de prueba, con el motor simulado de la etapa 3:

```c
#include "control.h"
#include "planta.h"
#include <stdio.h>

static control_t c;
static planta_t p;

// Avanza ms milisegundos; devuelve el primero en que se cumple la condición (o -1).
static int correr(int ms, int (*condicion)(void)) {
    int primero = -1;
    for (int t = 0; t < ms; t++) {
        control_paso(&c, planta_ms(&p, c.dir, c.d));
        if (primero < 0 && condicion && condicion()) primero = t + 1;
    }
    return primero;
}

static int en_consigna(void) { return c.estado == MARCHA && c.d == c.d_obj; }
static int atras(void) { return c.dir == -1; }
static int en_fallo(void) { return c.estado == FALLO; }

int main(void) {
    control_iniciar(&c);
    control_consigna(&c, +1, 600);                    // «a 75»
    int t = correr(1000, en_consigna);
    printf("al 75 %% a los %d ms: %.0f rad/s, pico %.2f A\n", t, p.w, p.i_pico);  // => al 75 % a los 601 ms: 385 rad/s, pico 0.28 A
    printf("estimada %u mA, real %.0f mA\n", c.i_ma, p.i_media * 1000);  // => estimada 143 mA, real 139 mA
    p.i_pico = 0;
    control_consigna(&c, -1, 600);                    // «t 75»
    t = correr(2000, atras);
    printf("atrás a los %d ms: %.0f rad/s, pico %.2f A\n", t, p.w, p.i_pico);  // => atrás a los 600 ms: -385 rad/s, pico 0.28 A
    p.i_pico = 0;
    p.bloqueado = 1;                                  // algo atasca el eje
    double suma = 0;
    for (int ms = 0; ms < 300; ms++) {                // la media entre los 100 y los 400 ms
        correr(1, NULL);
        if (ms >= 100) suma += p.i_media;
    }
    t = correr(700, en_fallo) + 300;
    printf("bloqueado: media %.0f mA, pico %.2f A\n", suma / 200 * 1000, p.i_pico);  // => bloqueado: media -510 mA, pico 1.73 A
    printf("fallo a los %d ms; d = %u\n", t, c.d);  // => fallo a los 555 ms; d = 0
    control_consigna(&c, -1, 600);                    // en FALLO, otra consigna no lo rearma
    correr(10, NULL);
    printf("consigna en fallo: estado %d\n", c.estado);  // => consigna en fallo: estado 3
    control_consigna(&c, 0, 0);                       // «p»: rearma
    printf("tras parar: estado %d\n", c.estado);  // => tras parar: estado 0
    return 0;
}
```

Detalles que merece la pena mirar:

- **El arranque no pasa de 0,28 A** frente a los 2,5 A del arranque directo del capítulo 9: la rampa de 0,3 s es más lenta que la constante de tiempo mecánica (14,6 ms), así que el motor sigue al ciclo de trabajo y la fuerza contraelectromotriz nunca se queda atrás. La estimación (143 mA) y la corriente real (139 mA) difieren en el redondeo del ADC.
- **El cambio de sentido no da pico**: la rampa de bajada frena el motor con el propio puente (al bajar `d`, la tensión media queda por debajo de la fuerza contraelectromotriz y la corriente se invierte, devolviendo energía al bus; con 0,28 A es poca y el condensador de 470 µF la absorbe), y la pausa de 300 ms lo deja casi parado antes de invertir.
- **Con el rotor bloqueado**, el pico de 1,73 A dura solo el primer milisegundo, el que tarda el filtro en enterarse. El primer recorte se pasa (el filtro va retrasado respecto a la corriente): en tres pasos el ciclo de trabajo cae de 600 a 41, la corriente baja de 430 mA y la cuenta vuelve a cero. La rampa lo sube otra vez, a los 52 ms la corriente vuelve a pasar del aviso y desde ahí el recorte la mantiene en unos 510 mA de media, por debajo del límite de 540; 500 ms después, a los 555 ms, llega el FALLO. La media es negativa porque la prueba bloquea el motor cuando gira hacia atrás.
- **La protección no confía en la consigna**: una orden nueva no saca de FALLO, solo una parada explícita, para que nadie rearme un motor atascado sin darse cuenta.

La misma `control.h` para el banco de pruebas del ATmega (es idéntica; el banco del AVR trabaja en su propio directorio y hay que escribirla otra vez):

```avr
// archivo: control.h
// Lógica del control del motor: rampa, cambio de sentido y protección por corriente.
// No toca el hardware: se prueba igual en el PC que en el ATmega. Se llama una vez por milisegundo.
#ifndef CONTROL_H
#define CONTROL_H
#include <stdint.h>

#define D_MAX 800u           // 100 %: TOP + 1 del Timer1 (ICR1 = 799)
#define D_MIN_MEDIDA 80u     // por debajo del 10 %, la estimación de corriente no es fiable
#define RAMPA 2u             // pasos por milisegundo: de 0 al 100 % en 0,4 s
#define I_LIMITE_MA 540u     // el par máximo de la reductora (capítulo 9)
#define I_AVISO_MA 430u      // el 80 % del límite
#define T_LIMITE_MS 500u     // tanto tiempo seguido por encima del aviso: motor bloqueado
#define T_PAUSA_MS 300u      // todo apagado antes de invertir: el motor se para (capítulo 9)

typedef enum { PARADO, MARCHA, PAUSA, FALLO } estado_t;

typedef struct {
    estado_t estado;
    int8_t dir;           // sentido aplicado al puente: +1, -1 o 0 (todo apagado)
    uint16_t d;           // ciclo de trabajo aplicado, de 0 a D_MAX
    int8_t dir_obj;       // consigna
    uint16_t d_obj;
    uint16_t contador;    // ms en PAUSA o limitando
    uint16_t i_ma;        // última corriente estimada del motor
} control_t;

// Corriente del motor a partir del ADC (referencia de 1,1 V, shunt de 0,22 ohmios filtrado):
// i = adc · 1100/1024 mV / 0,22 ohmios · D_MAX/d = adc · 15625 / (4 · d) mA.
static inline uint16_t control_corriente_ma(uint16_t adc, uint16_t d) {
    if (d < D_MIN_MEDIDA) d = D_MIN_MEDIDA;
    uint32_t i = (uint32_t)adc * 15625u / (4u * d);
    return i > 65535u ? 65535u : (uint16_t)i;
}

static inline void control_iniciar(control_t *c) {
    *c = (control_t){.estado = PARADO};
}

// Nueva consigna. dir = 0 para: y es la única forma de salir de FALLO.
static inline void control_consigna(control_t *c, int8_t dir, uint16_t d) {
    if (d > D_MAX) d = D_MAX;
    if (dir == 0 || d == 0) {
        dir = 0;
        d = 0;
        if (c->estado == FALLO) control_iniciar(c);
    }
    c->dir_obj = dir;
    c->d_obj = d;
}

static inline void control_paso(control_t *c, uint16_t adc) {
    c->i_ma = control_corriente_ma(adc, c->d);
    switch (c->estado) {
    case FALLO:
        c->dir = 0;
        c->d = 0;
        return;
    case PAUSA:
        if (++c->contador >= T_PAUSA_MS) {
            c->contador = 0;
            c->dir = c->dir_obj;
            c->estado = c->dir ? MARCHA : PARADO;
        }
        return;
    case PARADO:
        if (c->dir_obj != 0) {
            c->dir = 0;
            c->contador = 0;
            c->estado = PAUSA;
        }
        return;
    case MARCHA:
        break;
    }
    // MARCHA: primero la protección, luego la rampa hacia la consigna.
    uint16_t objetivo = (c->dir_obj == c->dir) ? c->d_obj : 0;
    if (c->i_ma > I_AVISO_MA) {          // cerca del límite: ¿bloqueado?
        if (++c->contador >= T_LIMITE_MS) {
            c->estado = FALLO;
            c->dir = 0;
            c->d = 0;
            return;
        }
    } else {
        c->contador = 0;
    }
    if (c->i_ma > I_LIMITE_MA && c->d >= D_MIN_MEDIDA) {
        c->d = (uint16_t)((uint32_t)c->d * I_LIMITE_MA / c->i_ma);   // la corriente va con d
        return;
    }
    if (c->d < objetivo) {
        c->d = (uint16_t)(objetivo - c->d) > RAMPA ? c->d + RAMPA : objetivo;
    } else if (c->d > objetivo) {
        c->d = (uint16_t)(c->d - objetivo) > RAMPA ? c->d - RAMPA : objetivo;
    }
    if (c->d == 0 && objetivo == 0) {
        c->dir = 0;
        c->estado = (c->dir_obj != 0) ? PAUSA : PARADO;
    }
}
#endif
```

El programa de prueba de la etapa 2. El banco pone en ADC0 los 23,6 mV de la simulación del motor al 75 % y, a los 5 ms, los que daría el rotor bloqueado al 75 % sin protección, con la corriente limitada solo por el bobinado y el shunt:

```python
i_bloqueado = 12 * 0.75 / (4.33 + 0.22)
print(round(i_bloqueado, 2), round(v_adc(i_bloqueado, 600) * 1000))  # => 1.98 326
```

Con las caídas en los MOSFET, algo menos; el banco usa 325 mV:

```avr
// adc: ADC0 = 23.6 mV; ADC0 = 325 mV @ 5 ms
#include "uart.h"
#include "control.h"
#include <avr/interrupt.h>
#include <avr/sleep.h>
#include <util/delay.h>

static uint16_t adc_leer(void) {
    ADCSRA |= _BV(ADSC);                  // 13 ciclos del ADC: 104 µs a 125 kHz
    while (ADCSRA & _BV(ADSC)) {}
    return ADC;
}

int main(void) {
    uart_iniciar();
    ADMUX = _BV(REFS1) | _BV(REFS0);      // referencia interna de 1,1 V, canal ADC0
    ADCSRA = _BV(ADEN) | _BV(ADPS2) | _BV(ADPS1) | _BV(ADPS0);   // 16 MHz / 128 = 125 kHz
    _delay_ms(1);                         // la referencia interna tarda en asentarse
    (void)adc_leer();                     // y la primera conversión tras cambiarla no vale
    uint16_t marcha = adc_leer();
    printf("en marcha: %u cuentas, %u mA\n", marcha, control_corriente_ma(marcha, 600));  // => en marcha: 22 cuentas, 143 mA
    _delay_ms(5);
    uint16_t bloqueado = adc_leer();
    printf("bloqueado: %u cuentas, %u mA\n", bloqueado, control_corriente_ma(bloqueado, 600));  // => bloqueado: 302 cuentas, 1966 mA
    cli();
    sleep_mode();
}
```

Y el firmware completo. Con `-DPRUEBA`, en lugar de los informes periódicos imprime un resumen al final, y así se comprueba en el simulador: la orden «a 75» llega por la UART al empezar, la tensión en ADC0 es cero durante la pausa y la rampa (con `d` pequeño, la estimación por defecto lo haría saltar), los 23,6 mV del motor a los 700 ms y los 325 mV de la etapa 3 a partir de los 1500 ms:

```avr
// adc: ADC0 = 0 mV; ADC0 = 23.6 mV @ 700 ms; ADC0 = 325 mV @ 1500 ms
// uart-entrada: a 75\n
// cc: -DPRUEBA
#include "uart.h"
#include "puente.h"
#include "control.h"
#include <avr/interrupt.h>
#include <avr/sleep.h>
#include <stdlib.h>

#ifdef PRUEBA
#define INFORMAR 0                        // en la prueba, solo el resumen final
#else
#define INFORMAR 1                        // un informe cada 100 ms por la UART
#endif

static const char *const NOMBRE[] = {"PARADO", "MARCHA", "PAUSA", "FALLO"};
static char informe[48];                  // el informe sale de carácter en carácter: printf
static uint8_t pos, largo;                // bloquearía el bucle unos 40 ms a 9600 baudios

static volatile uint8_t tic;              // lo pone a 1 la interrupción de cada milisegundo

ISR(TIMER0_COMPA_vect) {
    tic = 1;
}

static void reloj_iniciar(void) {
    TCCR0A = _BV(WGM01);                  // CTC: 16 MHz / 64 / 250 = 1 kHz
    OCR0A = 249;
    TCCR0B = _BV(CS01) | _BV(CS00);
    TIMSK0 = _BV(OCIE0A);
}

static uint16_t adc_leer(void) {          // ADC0 con la referencia interna de 1,1 V
    ADCSRA |= _BV(ADSC);
    while (ADCSRA & _BV(ADSC)) {}
    return ADC;
}

// Órdenes por la UART, una por línea: "a 75" (adelante al 75 %), "t 40" (atrás), "p" (parar).
static void orden(control_t *c, const char *linea) {
    uint16_t pct = (uint16_t)atoi(linea + 1);
    if (pct > 100) pct = 100;
    uint16_t d = pct * 8u;
    if (linea[0] == 'a') control_consigna(c, +1, d);
    else if (linea[0] == 't') control_consigna(c, -1, d);
    else if (linea[0] == 'p') control_consigna(c, 0, 0);
}

static void uart_sondear(control_t *c) {  // sin bloquear: un carácter, si ha llegado
    static char linea[16];
    static uint8_t n;
    if (!(UCSR0A & _BV(RXC0))) return;
    char car = (char)UDR0;
    if (car == '\n' || car == '\r') {
        linea[n] = '\0';
        if (n > 0) orden(c, linea);
        n = 0;
    } else if (n < sizeof linea - 1) {
        linea[n++] = car;
    }
}

int main(void) {
    static control_t c;
    uart_iniciar();
    puente_iniciar();
    ADMUX = _BV(REFS1) | _BV(REFS0);      // referencia interna de 1,1 V, canal ADC0
    ADCSRA = _BV(ADEN) | _BV(ADPS2) | _BV(ADPS1) | _BV(ADPS0);   // 125 kHz
    reloj_iniciar();
    control_iniciar(&c);
    sei();
    uint32_t ms = 0;
#ifdef PRUEBA
    uint16_t d_1000 = 0, i_1000 = 0, d_1502 = 0, t_fallo = 0;
#endif
    for (;;) {
        uart_sondear(&c);
        if (!tic) continue;
        tic = 0;
        ms++;
        control_paso(&c, adc_leer());
        puente_aplicar(c.dir, c.d);
#ifdef PRUEBA
        if (ms == 1000) { d_1000 = c.d; i_1000 = c.i_ma; }
        if (ms == 1502) d_1502 = c.d;
        if (t_fallo == 0 && c.estado == FALLO) t_fallo = ms;
        if (ms == 2600) break;
#endif
        if (INFORMAR && ms % 100 == 0 && pos == largo) {
            largo = (uint8_t)snprintf(informe, sizeof informe, "%lu ms: %d %u %u mA %s\n",
                                      (unsigned long)ms, c.dir, c.d, c.i_ma, NOMBRE[c.estado]);
            pos = 0;
        }
        if (pos < largo && (UCSR0A & _BV(UDRE0))) UDR0 = informe[pos++];   // un carácter por ms
    }
#ifdef PRUEBA
    printf("a los 1000 ms: d = %u, %u mA\n", d_1000, i_1000);  // => a los 1000 ms: d = 600, 143 mA
    printf("a los 1502 ms: d = %u\n", d_1502);  // => a los 1502 ms: d = 14
    printf("fallo a los %u ms\n", t_fallo);  // => fallo a los 1999 ms
    printf("puente: sentido %d, d = %u\n", c.dir, c.d);  // => puente: sentido 0, d = 0
#endif
    cli();
    sleep_mode();
}
```

Lo que dice el resumen: a los 1000 ms el motor va al 75 % (d = 600) y la corriente estimada es la de la etapa 2; dos milisegundos después de llegar los 325 mV, el recorte proporcional ha bajado el ciclo de trabajo a 14 (en dos pasos, porque con una tensión fija la estimación sube al bajar `d`); y el FALLO llega medio segundo después, a los 1999 ms del contador del firmware, que va un milisegundo por detrás del tiempo simulado (el primer *tick* llega un poco después del arranque). Al final, el puente está apagado.

Detalles del firmware:

- **El bucle no espera nunca**: ni `fgets` (bloquearía hasta el salto de línea) ni `printf` en marcha (bloquearía 40 ms). La orden se junta carácter a carácter; el informe sale de carácter en carácter, uno por *tick*.
- **El ADC se lee en el *tick***: la conversión dura 104 µs con el reloj del ADC a 125 kHz, dentro del milisegundo de sobra. Esperar a que termine (`while (ADCSRA & _BV(ADSC))`) es aceptable aquí; con un lazo más rápido, el ADC iría por interrupción.
- **`tic` es `volatile`** porque lo escribe una interrupción y lo lee el bucle (capítulo 13 de *Digital*); es un solo byte, así que no hace falta desactivar las interrupciones para leerlo.
- **El contador de milisegundos es de 32 bits**: uno de 16 daría la vuelta a los 65 s y el informe periódico se saltaría un turno.

Y la avería, simulada: la misma planta con un shunt de 1 Ω (la planta lee `R_SH` de una macro para poder cambiarla), con el control intacto:

```c
// cc: -DR_SH=1.0
#include "control.h"
#include "planta.h"
#include <stdio.h>

int main(void) {
    static control_t c;
    static planta_t p;
    control_iniciar(&c);
    control_consigna(&c, +1, 600);                    // «a 75», con el shunt de 1 ohmio
    double d = 0, i_est = 0, i_real = 0, w = 0;
    int fallos = 0;
    for (int t = 1; t <= 3000; t++) {
        control_paso(&c, planta_ms(&p, c.dir, c.d));
        fallos += c.estado == FALLO;
        if (t > 2000) { d += c.d; i_est += c.i_ma; i_real += p.i_media; w += p.w; }
    }
    printf("d medio %.0f, estimada %.0f mA, real %.0f mA\n", d / 1000, i_est / 1000, i_real);  // => d medio 72, estimada 517 mA, real 116 mA
    printf("eje de salida: %.1f rpm; ms en fallo: %d\n", w / 1000 * 60 / (2 * 3.14159265) / 187.7, fallos);  // => eje de salida: 0.7 rpm; ms en fallo: 0
    return 0;
}
```

El control recorta hasta un ciclo de trabajo medio de 72 (el 9 %) y se queda ahí: la estimación pasa de 430 mA en unos pasos y no en otros, así que la cuenta del FALLO se reinicia una y otra vez. Una mejora razonable sería no reiniciar la cuenta de golpe, sino descontarla despacio (o integrar el exceso de corriente en el tiempo, como hace el fusible térmico de un variador industrial): así, un motor que pasa la mayor parte del tiempo cerca del límite también acabaría en FALLO.
</details>

## Resumen

- El controlador separa tres capas: `puente.h` (lo único que toca los pines del puente, con la regla de seguridad dentro), `control.h` (la lógica en C estándar, sin registros) y el bucle principal que las une con un *tick* de 1 ms.
- El PWM de 20 kHz sale del Timer1 en modo 14 con ICR1 = 799; el 0 % se hace desconectando la salida del temporizador, no con `OCR1x = 0`.
- En signo y magnitud con el shunt en las fuentes de los N, el shunt solo ve la corriente del motor durante el encendido: la media filtrada es `I · R · D`, y la corriente del motor se obtiene dividiendo por el ciclo de trabajo.
- La referencia interna de 1,1 V del ADC multiplica por 4,5 la resolución con un shunt pequeño; la primera conversión después de cambiarla se descarta.
- La rampa evita el pico de arranque (0,28 A frente a 2,5 A), y la pausa antes de invertir evita frenar a contracorriente.
- La protección tiene dos niveles: recortar el ciclo de trabajo en proporción por encima del límite de la reductora y desconectar si el motor sigue cerca del límite medio segundo; solo una parada explícita rearma.
- La lógica se prueba en el PC contra un motor simulado; en el ATmega se comprueban los registros, los tiempos y lo que sale por la UART. En la mesa, la protección se prueba con un potenciómetro, no bloqueando la reductora.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué la corriente media de la fuente (107 mA) es menor que la del motor (141 mA) con el puente al 75 %? ¿Se está creando energía?</summary>

No. La fuente solo da corriente mientras QD conduce (el 75 % del tiempo): durante ese tiempo, la corriente del motor sale de la fuente por QA, cruza el motor y vuelve por QD y el shunt. Durante el 25 % restante, la corriente del motor (que la bobina mantiene) recircula por QA y el SS34 de QB, en un lazo cerrado que no pasa por la fuente. La media de la fuente es, por tanto, el 75 % de la del motor:

```python
print(round(0.75 * 141), round(12 * 0.107, 2), round(12 * 0.75 * 0.141, 2))  # => 106 1.28 1.27
```

106 mA, que coincide con los 107 de la simulación. Y el balance de potencias cuadra: la fuente da 1,28 W y el motor recibe una tensión media de algo menos de 9 V con 141 mA, unos 1,27 W; la pequeña diferencia se queda en los MOSFET, el shunt y el SS34. Un convertidor que baja tensión sube corriente: es la misma idea que la del buck (capítulo 12), y por eso al motor llega más corriente de la que sale de la fuente.
</details>

<details class="ej" markdown="1">
<summary>2. Quieres que el motor no pase nunca de 300 mA (por ejemplo, para un mecanismo más frágil). ¿Qué cambias en control.h y qué lectura del ADC corresponde al nuevo límite con el motor al 50 %?</summary>

`I_LIMITE_MA` a 300 y `I_AVISO_MA` a 240 (el 80 %). Nada más: el recorte proporcional y la cuenta usan esas constantes. Al 50 % (d = 400), el límite en el ADC:

```python
print(round(v_adc(0.300, 400) * 1000, 1), cuentas(v_adc(0.300, 400)))  # => 33.0 31
```

33 mV, 31 cuentas: la resolución sigue siendo de un 3 % a ese ciclo de trabajo. Pero hay una trampa: la corriente en vacío del motor de referencia es de unos 0,15 A y el arranque con la rampa llega a 0,28 A, así que con 300 mA de límite y 240 de aviso, una carga moderada ya haría saltar el FALLO. Hay que bajar también la rampa (`RAMPA` a 1) o subir el tiempo de la cuenta. Y por debajo del 10 % de ciclo de trabajo la estimación es por defecto, así que a velocidades muy bajas el límite no protege: si eso importa, mide sincronizado con el PWM.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te propone simplificar el firmware: «elimina la PAUSA y el cambio de sentido con rampa; para invertir, llama directamente a puente_aplicar(-1, d), que ya apaga todo antes de cambiar». ¿Qué pasaría con este motor y este puente?</summary>

Dos problemas, uno eléctrico y uno mecánico.

El eléctrico: `puente_aplicar()` apaga QA y enciende QB y el PWM de QC **en la misma llamada**, con unas pocas instrucciones de diferencia (menos de un microsegundo). El driver de lado alto del capítulo 8 tarda unos 155 ns en apagar el P, así que aquí no habría cortocircuito en la rama, pero va justo: con un driver más lento o una puerta más grande, sí. La pausa de 300 ms da un margen enorme.

El mecánico, que es el grave: el motor va a 385 rad/s. Al invertir de golpe al 75 %, al bobinado le llegan los −9 V del puente más la fuerza contraelectromotriz, que sigue empujando en el sentido de antes:

```python
e = 0.0218 * 385
print(round(e, 1), round((12 * 0.75 + e) / 4.33, 1))  # => 8.4 4.0
```

Más de 17 V sobre 4,33 Ω: es el frenado a contracorriente del capítulo 9, con un pico de unos 4 A (casi el doble que el arranque directo al 75 %, 2,1 A). El firmware recortaría el ciclo de trabajo enseguida, pero el primer milisegundo, antes de que el filtro se entere, el pico llega entero. Y la reductora recibe un par de frenado enorme de golpe. La rampa de bajada frena con suavidad (devolviendo una energía pequeña al bus, que el condensador y el SMAJ15A absorben: capítulo 10) y la pausa deja que el motor se pare. Revisar código generado por IA es justo esto: la propuesta es más corta y «funciona» sin carga, pero ignora la física del motor.
</details>
