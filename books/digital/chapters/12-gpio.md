# GPIO: los pines por dentro

Encender un LED es una línea de C, pero detrás hay un circuito por patilla: un excitador de salida con su resistencia interna, un *pull-up* que se conecta y desconecta, un disparador Schmitt y un sincronizador como el del capítulo 4. Cuando un LED brilla poco, un pulsador «se pulsa solo» o una salida cambia cuando no debía, la explicación está ahí.

Este capítulo abre un pin del ATmega328P (GPIO: *General Purpose Input/Output*) con la hoja de datos delante: los registros **DDRx**, **PORTx** y **PINx**, el sincronizador, cuánta corriente puedes sacar, cómo gobernar un LED, un transistor o un relé, cómo leer un pulsador, el problema de leer-modificar-escribir con interrupciones y a qué velocidad conmuta un pin.

## Un pin por dentro

La figura 14-2 de la hoja de datos (sección 14.2, «Ports as General Digital I/O») dibuja la lógica de un pin genérico Pxn (x es el puerto, B, C o D; n, el bit). Simplificada:

![Diagrama simplificado de la lógica de un pin Pxn. El biestable PORTxn entra en un excitador triestado cuya salida va a la patilla Pxn; el biestable DDxn habilita ese excitador (1 = salida, 0 = alta impedancia). Del cable de la patilla sale hacia VCC la resistencia de pull-up R_pu, de 20 a 50 kΩ, conectada solo si DDxn = 0, PORTxn = 1 y PUD = 0; también cuelgan de él los diodos de protección a VCC y a masa. Por el camino de entrada, la patilla pasa por un disparador Schmitt, que la señal SLEEP puede desconectar, y luego por el sincronizador, formado por un cerrojo y un biestable, hasta PINxn.](figures/12-gpio-pin-inside.svg "Un pin por dentro: tres biestables, un excitador, un pull-up y un sincronizador")

Hay tres biestables por pin, uno en cada registro:

- **DDxn** (*Data Direction*): 1 = salida, 0 = entrada. Con 0, el excitador se queda en alta impedancia (el triestado del capítulo 6).
- **PORTxn**: con el pin como salida, el nivel que saca; como entrada, enciende (1) o apaga (0) la resistencia de ***pull-up*** interna hacia VCC.
- **PINxn**: lo que hay en la patilla, leído a través de un **disparador Schmitt** (con histéresis, capítulo 6) y un **sincronizador**. Se lee siempre, también con el pin como salida: así lees lo que de verdad hay en la patilla, no lo que pediste.

Todos los pines tienen además **diodos de protección** a VCC y a masa (figura 14-1, capítulo 2). El bit PUD de MCUCR desactiva todos los *pull-up* a la vez, y SLEEP desconecta la entrada en los modos de reposo profundo (capítulo 26).

## DDRx, PORTx y PINx

Cada puerto tiene tres registros de 8 bits, uno por pin: `DDRB`, `PORTB`, `PINB` para el puerto B, y lo mismo con C y D. La tabla 14-1 resume las combinaciones:

| DDxn | PORTxn | Qué es el pin |
|---|---|---|
| 0 | 0 | Entrada en alta impedancia (al aire si no hay nada fuera) |
| 0 | 1 | Entrada con *pull-up* (suelta, se lee 1) |
| 1 | 0 | Salida a 0: absorbe corriente |
| 1 | 1 | Salida a 1: entrega corriente |

Hay un cuarto truco en la sección 14.2.2: **escribir un 1 en PINxn invierte PORTxn**, sea cual sea DDxn. `PINB = _BV(PB5)` conmuta el LED con una sola escritura, sin leer antes. Para comprobarlo en el simulador, el `uart.h` del capítulo 10:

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

En el programa, PD2 es una entrada con *pull-up* y nada conectado; PD3, otra con *pull-up*, pero un pulsador la tiene apretada contra masa (la directiva `// entrada:` simula ese circuito externo, que manda sobre el *pull-up*):

```avr
// entrada: PD3 = 0
#include "uart.h"

int main(void) {
    uart_iniciar();
    PORTD |= _BV(PD2) | _BV(PD3);          // pull-up en PD2 y PD3 (DDRD = 0: entradas)
    __asm__ volatile("nop");               // un ciclo para el sincronizador
    printf("PD2=%u PD3=%u\n", !!(PIND & _BV(PD2)), !!(PIND & _BV(PD3)));  // => PD2=1 PD3=0
    DDRB = _BV(PB5);                       // PB5 (D13) salida, a 0
    PINB = _BV(PB5);                       // escribir en PINB conmuta PORTB
    printf("PORTB=0x%02X\n", PORTB);  // => PORTB=0x20
    PINB = _BV(PB5);
    printf("PORTB=0x%02X\n", PORTB);  // => PORTB=0x00
}
```

PD2, suelto, lee 1 gracias al *pull-up*; PD3, pulsado, lee 0. Y como DDRx y PORTx se escriben por separado, pasar de entrada (00) a salida a 1 (11) obliga a pasar un instante por 01 o por 10: si el circuito no tolera un 0 momentáneo, escribe PORTx antes que DDRx (sección 14.2.3).

## El sincronizador de entrada

Si la patilla cambia justo en un flanco de reloj, el biestable que la captura puede quedar **metaestable** (capítulo 4). La figura 14-2 aplica la receta de ese capítulo: un cerrojo seguido de un biestable, un **sincronizador de dos etapas**. El precio es un retardo: según la sección 14.2.4, un cambio en la patilla tarda entre ½ y 1½ ciclos de reloj en aparecer en PINxn (de 31 a 94 ns a 16 MHz).

La consecuencia práctica está en la figura 14-4: si escribes en PORTx y en la instrucción siguiente lees PINx, **lees el valor antiguo**, porque el nuevo aún está atravesando el sincronizador. La hoja de datos pone un `nop` entre las dos, y por eso está en el programa anterior. Aquí hay un límite del simulador que conviene saber: simavr no modela este retardo (en mis pruebas lee el valor nuevo también sin el `nop`), así que este detalle concreto sale de la hoja de datos, no de una ejecución.

## Cuánta corriente da un pin

El excitador de salida es un par de transistores MOSFET, como el inversor CMOS del capítulo 2, con una resistencia interna. Las cifras, de la hoja de datos:

- **Máximo absoluto** (sección 29.1): 40 mA por pin y 200 mA por los pines VCC y GND. No son de trabajo: no se deben alcanzar nunca.
- **Garantizado** (tabla 30-1, a 5 V y hasta 85 °C): con 20 mA saliendo, la salida alta queda por encima de **4,2 V**; con 20 mA entrando, la baja queda por debajo de **0,9 V**.
- **Por grupos** (notas 3 y 4 de la tabla 30-1): la suma de lo que entregan los pines no debe pasar de 150 mA en cada uno de dos grupos de puertos, y lo que absorben, de 100 mA en cada uno de tres grupos (por ejemplo, PB0–PB5 junto con PD5–PD7 y XTAL1–2 forman uno).
- **Típico** (figura 31-355, solo orientativo): a 25 °C, la salida alta cae de 5 V a unos 4,5 V con 20 mA, como si el excitador tuviera unos 25 Ω en serie.

Un LED rojo con 220 Ω, con el modelo de LED rojo del capítulo 6 de *Circuitos* y el pin modelado como 5 V con 25 Ω, y otro LED conectado de una forma equivocada que verás en la avería:

```spice
Pin del ATmega con LED: salida alta y entrada con pull-up
* salida a 1: unos 25 ohmios internos (figura 31-355, típico)
Vcc vcc 0 5
Rsal vcc pin 25
R1 pin a 220
D1 a 0 LEDROJO
* entrada con pull-up: 20-50 kohmios hasta VCC (tabla 30-1); 35k de valor medio
Rpu vcc pinpu 35k
D2 pinpu 0 LEDROJO
.model LEDROJO D(IS=1.8e-18 N=2 RS=2)
.control
op
let i_salida = (v(pin) - v(a))/220
let i_pullup = (5 - v(pinpu))/35k
print v(pin)  $ => 4,68 V
print i_salida  $ => 12,6 mA
print i_pullup  $ => 96 µA
.endc
.end
```

12,6 mA, con 4,68 V en el pin: bien dentro de lo garantizado. La regla de diseño razonable es no pasar de 10–20 mA por pin y vigilar la suma: ocho LED a 15 mA en el puerto D son 120 mA, más de lo que admite un grupo. Para más corriente, un transistor.

## LED, transistor y relé

Lo que pida más de unos miliamperios se gobierna como en *Circuitos* (capítulos 26 y 27): el pin manda sobre un transistor y el transistor sobre la carga. Un **BJT NPN** con su resistencia de base para saturar con margen (270 Ω para 150 mA, unos 15 mA del pin); mejor aún, un **MOSFET de nivel lógico**, que conduce del todo con 5 V en la puerta y casi no pide corriente, con unos cientos de ohmios en serie con la puerta y 10 kΩ de puerta a masa. Un **relé** es una bobina: siempre con su **diodo de libre circulación**.

La resistencia de puerta a masa es una lección general: durante el reset y hasta que tu programa configure DDRx, **todos los pines flotan** (sección 14.2.1). Un motor no debe arrancar porque el chip se esté reiniciando.

## Leer un pulsador

El montaje más simple: un pulsador entre el pin y masa, y el *pull-up* interno. Suelto, el pin lee 1; pulsado, 0. La tabla 30-1 da para R_pu entre 20 y 50 kΩ: pulsado, circulan entre 100 y 250 µA. Es una resistencia débil: con un cable largo o un ambiente ruidoso, una de 4,7–10 kΩ externa da más margen (capítulo 6). Y una entrada sin *pull-up* ni nada conectado no lee «0»: lee lo que capte del ambiente. El simulador la lee como 0, pero en tu placa puede cambiar al acercar la mano (capítulo 2).

El otro problema es el **rebote** (capítulo 14 de *Circuitos*): los contactos rebotan durante unos milisegundos y el pin ve varios flancos por pulsación. Con un *pull-up* el antirrebote se puede hacer por software: muestrear el pin y aceptar un valor nuevo solo cuando se mantiene un tiempo (la máquina de estados del capítulo 5). El programa siguiente simula una pulsación con tres rebotes al apretar y uno al soltar, y la cuenta de dos formas:

```avr
// entrada: PD2 = 1; PD2 = 0 @ 10 ms; PD2 = 1 @ 10,4 ms; PD2 = 0 @ 10,9 ms; PD2 = 1 @ 11,2 ms; PD2 = 0 @ 11,6 ms; PD2 = 1 @ 60 ms; PD2 = 0 @ 60,3 ms; PD2 = 1 @ 60,7 ms
#include "uart.h"
#include <util/delay.h>

int main(void) {
    uart_iniciar();
    PORTD |= _BV(PD2);                     // pull-up interno: suelto = 1
    uint8_t anterior = 1, ingenuo = 0;     // cuenta cada flanco de bajada
    uint8_t estable = 1, iguales = 0, filtrado = 0;
    for (uint16_t t = 0; t < 1000; t++) {  // unos 100 ms, una muestra cada 100 µs
        uint8_t ahora = !!(PIND & _BV(PD2));
        if (anterior && !ahora) {
            ingenuo++;
        }
        anterior = ahora;
        if (ahora == estable) {
            iguales = 0;
        } else if (++iguales >= 50) {      // 5 ms seguidos con el valor nuevo
            estable = ahora;
            iguales = 0;
            filtrado += !estable;          // cuenta solo las pulsaciones
        }
        _delay_us(100);
    }
    printf("pulsaciones: ingenuo %u, filtrado %u\n", ingenuo, filtrado);  // => pulsaciones: ingenuo 4, filtrado 1
}
```

El ingenuo ve cuatro flancos (tres al apretar y uno al soltar); el filtrado, la pulsación real, con un retardo de 5 ms imperceptible. Los rebotes reales dependen del pulsador: mídelos con el analizador lógico (capítulo 19).

## Leer-modificar-escribir y la atomicidad

`PORTB |= _BV(PB5)` parece una operación, pero en general son tres: leer PORTB, hacer el OR, escribirlo. avr-gcc la convierte en una sola instrucción `sbi` cuando puede: un solo bit y un registro en las direcciones de E/S 0x00–0x1F, donde están todos los DDRx, PORTx y PINx (el `sbi 0x4,5` del capítulo 10). La sección 14.1 lo dice así: los puertos tienen un verdadero leer-modificar-escribir con `sbi` y `cbi`, que cambian un bit sin tocar los demás. Una instrucción no se puede interrumpir a medias.

Con dos bits a la vez ya no vale: `PORTB ^= _BV(PB1) | _BV(PB2)` son `in`, `eor`, `out`. Si una interrupción (capítulo 13) llega entre el `in` y el `out` y cambia otro bit de PORTB, el `out` escribe el valor leído antes y **deshace** el cambio de la interrupción. En este programa, la rutina del temporizador 0 conmuta PB0 cada 256 ciclos y comprueba si su último cambio sigue ahí, mientras `main` conmuta PB1 y PB2:

```avr
#include "uart.h"
#include <avr/interrupt.h>
#include <util/atomic.h>

volatile uint8_t perdidos;                 // conmutaciones de PB0 deshechas

ISR(TIMER0_OVF_vect) {                     // cada 256 ciclos
    static uint8_t esperado;
    if ((PORTB & _BV(PB0)) != esperado) {  // alguien ha deshecho la última
        perdidos++;
    }
    PINB = _BV(PB0);                       // conmuta PB0 con una sola escritura
    esperado = PORTB & _BV(PB0);
}

static uint8_t probar(uint8_t protegido) {
    perdidos = 0;
    for (uint16_t i = 0; i < 10000; i++) {
        if (protegido) {
            ATOMIC_BLOCK(ATOMIC_RESTORESTATE) { PORTB ^= _BV(PB1) | _BV(PB2); }
        } else {
            PORTB ^= _BV(PB1) | _BV(PB2);  // in, eor, out: tres instrucciones
        }
    }
    return perdidos;
}

int main(void) {
    uart_iniciar();
    DDRB = _BV(PB0) | _BV(PB1) | _BV(PB2);
    TCCR0B = _BV(CS00);                    // temporizador 0 a 16 MHz
    TIMSK0 = _BV(TOIE0);
    sei();
    printf("sin proteger: %u perdidas\n", probar(0));  // => sin proteger: 64 perdidas
    printf("con ATOMIC_BLOCK: %u perdidas\n", probar(1));  // => con ATOMIC_BLOCK: 0 perdidas
}
```

64 conmutaciones de PB0 deshechas en 10.000 vueltas, sin aviso: en la placa, un pulso que falta de vez en cuando, imposible de reproducir a voluntad. `ATOMIC_BLOCK` (de `<util/atomic.h>`) desactiva las interrupciones durante el bloque (capítulo 13). Otras salidas: un bit cada vez (`sbi`/`cbi`), PINx para conmutar o no compartir un puerto entre `main` y una interrupción.

## A qué velocidad conmuta un pin

¿Cuántas veces por segundo puede cambiar un pin desde el programa? Depende de las instrucciones, y se cuenta en ciclos con el temporizador 1, como en el capítulo 9:

```avr
#include "uart.h"

int main(void) {
    uart_iniciar();
    DDRB = _BV(PB5);
    TCCR1B = _BV(CS10);                    // el temporizador 1 cuenta ciclos
    uint16_t t0 = TCNT1;
    for (uint8_t i = 0; i < 100; i++) {
        PORTB ^= _BV(PB5);                 // leer, invertir, escribir
    }
    uint16_t t1 = TCNT1;
    for (uint8_t i = 0; i < 100; i++) {
        PINB = _BV(PB5);                   // escribir en PINB conmuta el pin
    }
    uint16_t t2 = TCNT1;
    printf("PORTB ^=: %u ciclos\n", t1 - t0);  // => PORTB ^=: 605 ciclos
    printf("PINB =: %u ciclos\n", t2 - t1);  // => PINB =: 405 ciclos
}
```

El desensamblado (`avr-objdump -d`) lo explica: el primer bucle es `in`, `eor`, `out`, `subi`, `brne`, 6 ciclos por vuelta; el segundo, `out 0x03, r25`, `subi`, `brne`, 4. Los 5 que sobran son la medida y la preparación. Un bucle infinito con `PINB = _BV(PB5)` queda en `out` y `rjmp`, 3 ciclos por cambio:

```python
def frecuencia_mhz(ciclos_por_cambio, f_cpu=16e6):
    return round(f_cpu / (2 * ciclos_por_cambio) / 1e6, 2)   # un periodo = dos cambios

print(frecuencia_mhz(6))  # => 1.33
print(frecuencia_mhz(4))  # => 2.0
print(frecuencia_mhz(3))  # => 2.67
```

De 1,33 a 2,67 MHz, con la CPU dedicada solo a eso; los temporizadores (capítulo 14) sacan una onda por un pin sin gastar ni un ciclo. El simulador da los tiempos lógicos: en la placa, cada flanco tarda además en subir según la capacidad del pin y del cable (capítulo 6).

## En la mesa

Monta un LED rojo con 330 Ω de PB1 (D9) a masa y un pulsador de PD2 (D2) a masa, sin resistencia: usarás el *pull-up* interno.

![Esquema de la práctica. La patilla PB1 (D9) del ATmega328P va por una resistencia de 330 Ω y un LED rojo a masa. La patilla PD2 (D2) va por un pulsador a masa, sin resistencia: la sube el pull-up interno.](figures/12-gpio-led-button.svg "Un LED con su resistencia y un pulsador a masa")

El firmware conmuta el LED en cada pulsación, con el antirrebote de 5 ms. La simulación aprieta el pulsador a los 20 ms (con un rebote) y a los 120 ms, y mete a los 170 ms un pulso espurio de 0,6 ms que el filtro debe ignorar:

```avr
// simular: 200 ms
// entrada: PD2 = 0 @ 20 ms; PD2 = 1 @ 20,3 ms; PD2 = 0 @ 20,8 ms; PD2 = 1 @ 70 ms; PD2 = 0 @ 120 ms; PD2 = 1 @ 170 ms; PD2 = 0 @ 170,2 ms; PD2 = 1 @ 170,6 ms
#include "uart.h"
#include <util/delay.h>

#define LED     PB1                        // D9, con 330 ohmios a masa
#define BOTON   PD2                        // D2, pulsador a masa

int main(void) {
    uart_iniciar();
    DDRB |= _BV(LED);
    PORTD |= _BV(BOTON);                   // pull-up interno
    uint8_t estable = 1, cuenta = 0;
    for (;;) {
        uint8_t ahora = !!(PIND & _BV(BOTON));
        if (ahora == estable) {
            cuenta = 0;
        } else if (++cuenta >= 5) {        // 5 ms seguidos con el valor nuevo
            estable = ahora;
            cuenta = 0;
            if (!estable) {                // flanco de bajada filtrado: pulsación
                PINB = _BV(LED);
                if (PORTB & _BV(LED)) {
                    printf("LED encendido\n");  // => LED encendido
                } else {
                    printf("LED apagado\n");  // => LED apagado
                }
            }
        }
        _delay_ms(1);
    }
}
```

El simulador imprime una línea por pulsación y ninguna por el pulso espurio; en la mesa, cada pulsación debe cambiar el LED una sola vez. Con el multímetro, la caída en la resistencia da la corriente: con un LED rojo de unos 1,9 V, algo menos de (5 − 1,9) / 330 ≈ 9,4 mA, por la caída dentro del pin. Entre PD2 y masa, con el pulsador suelto, unos 5 V: el *pull-up*.

## Avería

Montas el LED de PB1 con su resistencia de 220 Ω y escribes `PORTB |= _BV(PB1);`. El LED se enciende, pero tan débil que casi no se ve. Mides en el pin 1,6 V respecto a masa, y si quitas el LED, 5 V. ¿Qué pasa?

<details class="ej" markdown="1">
<summary>Solución</summary>

Falta `DDRB |= _BV(PB1);`. Sin él, el pin sigue siendo una **entrada** (el estado tras el reset), y `PORTB` a 1 en una entrada no saca un 1: conecta el *pull-up* interno (tabla 14-1). El LED recibe corriente a través de 20–50 kΩ, no del excitador. La simulación de la sección de corrientes lo cuantificó con 35 kΩ: 96 µA y unos 1,64 V en el pin, frente a 12,6 mA con el pin como salida, más de cien veces menos. Sin el LED, el *pull-up* sube el pin a 5 V porque no circula corriente: la medida que despista.

```python
print(round((5 - 1.64) / 20e3 * 1e6))  # => 168
print(round((5 - 1.64) / 50e3 * 1e6))  # => 67
```

Entre 67 y 168 µA según el ejemplar. Es el error más común al empezar, también en Arduino (`digitalWrite()` sin `pinMode(…, OUTPUT)`), y la pista es siempre la misma: una «salida» cuya tensión depende de lo que le conectes.
</details>

## Resumen

- Cada pin tiene tres bits: **DDxn** (dirección), **PORTxn** (salida o *pull-up*) y **PINxn** (la patilla, tras un Schmitt y un sincronizador). Un 1 en PINxn **conmuta** PORTxn.
- Tras el reset, todos los pines flotan: lo que no deba moverse al arrancar necesita una resistencia que fije su estado.
- El **sincronizador** retrasa la lectura de ½ a 1½ ciclos; para releer lo que acabas de escribir, un `nop`. simavr no modela este retardo.
- Corriente: 40 mA es el máximo absoluto, no de trabajo; la salida alta garantiza 4,2 V con 20 mA, y hay límites por grupos de pines (100 y 150 mA). Más allá, un transistor o un MOSFET; con bobinas, su diodo.
- El *pull-up* interno es de 20–50 kΩ: suficiente para un pulsador cercano. El rebote se filtra por software exigiendo unos milisegundos de valor estable.
- `sbi`/`cbi` cambian un bit de forma atómica; una operación de varios bits es `in`/modificar/`out` y una interrupción en medio deshace cambios. `ATOMIC_BLOCK`, un bit cada vez o PINx para conmutar.
- Desde el software, un pin conmuta como mucho a 2,67 MHz; para señales continuas, los temporizadores.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Qué diferencia hay entre <code>PORTB = _BV(PB5);</code>, <code>PORTB |= _BV(PB5);</code> y <code>PINB = _BV(PB5);</code>?</summary>

`PORTB = _BV(PB5)` pone PB5 a 1 y **todos los demás bits a 0**: apaga las otras salidas y desconecta los *pull-up* de las entradas del puerto. `PORTB |= _BV(PB5)` pone PB5 a 1 y deja los demás, con un `sbi` atómico. `PINB = _BV(PB5)` **invierte** PB5 (sección 14.2.2): los ceros escritos en PINB no hacen nada. Es la forma más rápida y segura de conmutar, porque no lee antes.
</details>

<details class="ej" markdown="1">
<summary>2. Quieres encender a la vez 8 LED rojos, uno por cada pin del puerto D, a 15 mA cada uno. ¿Puedes? Calcula y razona con la tabla 30-1.</summary>

15 mA por pin está por debajo de los 20 mA de prueba; el problema es la suma. Con los LED a masa, los pines **entregan** corriente, y la nota 3 de la tabla 30-1 limita a 150 mA cada grupo: D0–D4 van con C0–C5, ADC7 y RESET; D5–D7, con B0–B5, ADC6 y el cristal.

```python
grupo_1 = 5 * 15   # PD0-PD4
grupo_2 = 3 * 15   # PD5-PD7
print(grupo_1, grupo_2, grupo_1 + grupo_2)  # => 75 45 120
```

Cabe (75 y 45 mA frente a 150, y 120 mA frente a los 200 del pin VCC), con poco margen si hay más cargas en B y C. Con los LED a VCC (el pin **absorbe**), la nota 4 limita a 100 mA por grupo. Y PD0 y PD1 son la UART: con LED ahí no tendrías puerto serie. Mejor 5–10 mA por LED, un 74HC595 (capítulo 21) o transistores.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te genera un firmware que lee un pulsador así: <code>if (PIND & _BV(PD2)) { contador++; }</code> dentro de un bucle sin esperas, con el pulsador de PD2 a VCC y sin resistencia. El contador sube «solo» y, al pulsar, salta miles de veces. Explica los dos síntomas.</summary>

Suelto, el pin **flota**: una entrada CMOS de altísima impedancia lee lo que capte (la mano cerca, el cable como antena), así que el contador sube solo. Hace falta un *pull-down* externo (el ATmega no lo tiene) o, mejor, el pulsador a masa con el *pull-up* interno y la lógica invertida. El segundo síntoma no es el rebote: el código cuenta **niveles**, no **flancos**, y mientras el pulsador está apretado cada vuelta del bucle suma uno. Hay que detectar el cambio comparando con la lectura anterior y filtrar el rebote, como en el programa de la mesa.
</details>
