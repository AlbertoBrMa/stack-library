# Temporizadores y PWM

Medir el tiempo con `_delay_ms` deja al programa quieto, y hay cosas que el software no puede hacer bien: una onda de 25 kHz con flancos exactos al ciclo mientras atiende la UART, o medir un pulso con 62,5 ns de precisión. Para eso el ATmega328P tiene **temporizadores** (*timers*): contadores de hardware que avanzan solos, comparan su cuenta con registros que tú fijas y mueven pines o piden interrupciones sin la CPU.

Verás sus modos, calcularás frecuencias con su error, montarás el *tick* de 1 ms (el `millis()` de Arduino), generarás **PWM** para un LED, un filtro RC y un motor, y medirás periodos con la **captura de entrada**. El `uart.h` del capítulo 10:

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

## Un contador de ciclos con preescalador

Un temporizador es un contador, `TCNTn`, que sube con cada pulso de su reloj, el de la CPU dividido por un **preescalador** que eligen los bits `CSn2:0` (tabla 15-9): 1, 8, 64, 256 o 1024, o parado (`000`, tras el reset). Con 64, avanza cada 4 µs. Hay tres (secciones 15, 16 y 18 de la hoja de datos):

| Temporizador | Bits | Preescaladores | Salidas (pin de Arduino) | Extra |
|---|---|---|---|---|
| 0 | 8 | 1, 8, 64, 256, 1024 | OC0A = PD6 (D6), OC0B = PD5 (D5) | — |
| 1 | 16 | 1, 8, 64, 256, 1024 | OC1A = PB1 (D9), OC1B = PB2 (D10) | captura: ICP1 = PB0 (D8) |
| 2 | 8 | 1, 8, 32, 64, 128, 256, 1024 | OC2A = PB3 (D11), OC2B = PD3 (D3) | cristal de reloj externo |

Cada uno tiene dos **registros de comparación**, `OCRnA` y `OCRnB`. Al coincidir con el contador, el hardware activa una bandera (y puede pedir una interrupción) y puede cambiar el pin `OCnA` u `OCnB` (si es salida en su `DDR`) **en el ciclo exacto**, sin depender de una rutina.

## Los modos: normal, CTC y PWM

El **modo** decide cómo cuenta y hasta dónde. Se elige con los bits `WGMn`, repartidos entre dos registros (en el temporizador 0, `WGM01:00` en `TCCR0A` y `WGM02` en `TCCR0B`; tablas 15-8 y 16-4). Lo esencial:

- **Normal**: cuenta hasta el máximo (255 o 65 535) y vuelve a 0, activando la bandera de desbordamiento `TOVn`.
- **CTC** (*clear timer on compare*): cuenta de 0 hasta `OCRnA` y vuelve a 0. Así eliges el periodo. Si el pin conmuta en cada coincidencia (`COMnA1:0 = 01`), da una onda cuadrada de frecuencia `f = f_CPU / (2·N·(1 + OCRnA))` (sección 15.7.2): el **2** sale de que hacen falta dos conmutaciones por periodo.
- **PWM rápido**: cuenta de 0 al tope y vuelve a 0; el pin se pone a 1 al empezar y a 0 al coincidir con `OCRnx`. Frecuencia `f_CPU / (N·(1 + TOP))`; en los de 8 bits con tope fijo, `f_CPU / (N·256)` (sección 15.7.3).
- **PWM de fase correcta**: cuenta arriba y abajo, y el pin cambia al cruzar `OCRnx` en cada sentido. El pulso queda centrado y la frecuencia es casi la mitad: `f_CPU / (N·510)` en 8 bits (sección 15.7.4).

El temporizador 1 suma modos con tope en `ICR1` u `OCR1A`: el **modo 14** (PWM rápido con tope en `ICR1`) es el que da cualquier frecuencia con resolución fina.

!!! nota "Lo que el simulador no genera"
    simavr (commit 56ceb63) genera bien los modos normal, CTC, PWM rápido con tope fijo y el modo 14 del temporizador 1. En mis pruebas **no** mueve el pin en el PWM de fase correcta de los temporizadores 0 y 2 ni en el PWM rápido con tope en `OCRnA` (modo 7). En tu chip funcionan; aquí van con su cálculo, sin simular la onda.

## Calcular frecuencias y su error

Elegir preescalador y tope es una búsqueda pequeña: cada preescalador, el tope redondeado, y el de menor error (a igualdad, el de tope mayor):

```python
F_CPU = 16_000_000
PRE_T0_T1 = (1, 8, 64, 256, 1024)
PRE_T2 = (1, 8, 32, 64, 128, 256, 1024)

def mejor(f, bits, preescaladores, divisor=1):
    """(N, TOP) para f = F_CPU / (divisor * N * (TOP + 1)); divisor 2 = CTC conmutando."""
    candidatos = []
    for n in preescaladores:
        top = round(F_CPU / (divisor * n * f)) - 1
        if 0 <= top < 2**bits:
            real = F_CPU / (divisor * n * (top + 1))
            candidatos.append((abs(real - f) / f, -top, n, top, real))
    _, _, n, top, real = min(candidatos)
    return n, top, real, (real - f) / f * 100

for nombre, args in [("tick 1 kHz, T0 CTC", (1000, 8, PRE_T0_T1)),
                     ("La 440 Hz, T2 CTC conmutando", (440, 8, PRE_T2, 2)),
                     ("La 440 Hz, T1 CTC conmutando", (440, 16, PRE_T0_T1, 2)),
                     ("PWM 25 kHz, T1 modo 14", (25_000, 16, PRE_T0_T1))]:
    n, top, real, error = mejor(*args)
    print(f"{nombre}: N={n}, TOP={top}, {real:.3f} Hz, error {error:+.3f} %")
```

```text
tick 1 kHz, T0 CTC: N=64, TOP=249, 1000.000 Hz, error +0.000 %
La 440 Hz, T2 CTC conmutando: N=128, TOP=141, 440.141 Hz, error +0.032 %
La 440 Hz, T1 CTC conmutando: N=1, TOP=18181, 439.996 Hz, error -0.001 %
PWM 25 kHz, T1 modo 14: N=1, TOP=639, 25000.000 Hz, error +0.000 %
```

El tick y los 25 kHz salen exactos; 440 Hz no, y el de 16 bits se acerca más porque tiene más topes. Todo va referido al reloj: la frecuencia real se desvía en la misma proporción que el cristal o el resonador de tu placa (±50 ppm de un cristal son un 0,005 %; un resonador cerámico, bastante más).

## Un tick de 1 ms: el millis() propio

Casi todo firmware necesita la hora: para un antirrebote sin bloquear, un parpadeo, un *timeout*. Una interrupción periódica incrementa un contador; con el modo CTC y la primera línea del cálculo:

```avr
#include "uart.h"
#include <avr/interrupt.h>
#include <util/atomic.h>
#include <util/delay.h>

volatile uint32_t milis_cuenta;

ISR(TIMER0_COMPA_vect) {
    milis_cuenta++;
}

static void milis_iniciar(void) {
    TCCR0A = _BV(WGM01);                 // modo CTC: de 0 a OCR0A y vuelta a 0
    OCR0A = 249;                         // 250 pasos...
    TCCR0B = _BV(CS01) | _BV(CS00);      // ...de 64 ciclos: 16 000 ciclos = 1 ms
    TIMSK0 = _BV(OCIE0A);
}

static uint32_t milis(void) {
    uint32_t copia;
    ATOMIC_BLOCK(ATOMIC_RESTORESTATE) {  // 4 bytes: lectura atómica (capítulo 13)
        copia = milis_cuenta;
    }
    return copia;
}

int main(void) {
    uart_iniciar();
    milis_iniciar();
    sei();
    uint32_t antes = milis();
    _delay_ms(250);
    printf("%lu ms\n", milis() - antes);  // => 250 ms
}
```

Arduino ahorra un temporizador. Según su `wiring.c` (núcleo AVR), el temporizador 0 da PWM rápido con preescalador 64 en D5 y D6, y `millis()` cuelga de su **desbordamiento**, cada 256 × 64 ciclos = **1,024 ms**; la rutina acumula los 24 µs sobrantes y, al juntar un milisegundo, suma uno de más. Por eso `millis()` de Arduino salta de vez en cuando. Un contador de 32 bits en milisegundos da la vuelta a los 49,7 días: cómo comparar tiempos para que no importe, en el capítulo 24.

## PWM: un interruptor muy rápido

Un pin solo da 0 o 5 V, pero si lo conmutas deprisa, una carga lenta ve la media. Eso es la **modulación por ancho de pulso** (PWM): un periodo fijo con una fracción a 1, el **ciclo de trabajo** *D*, y una tensión media `D·Vcc` a la que responden un LED, un motor o un RC.

En PWM rápido no invertido (`COMnx1:0 = 10`), el pin está a 1 desde que el contador vuelve a 0 hasta que coincide con `OCRnx`, así que `D = (OCRnx + 1)/(TOP + 1)`. Con tope 255 hay 256 niveles. La **resolución** y la **frecuencia** compiten: a 16 MHz sin preescalador, el máximo de cada resolución es `16 MHz / 2^bits`:

```python
for bits in (8, 10, 12, 16):
    print(f"{bits} bits: {16e6 / 2**bits:.2f} Hz")  # máximo con N = 1
```

```text
8 bits: 62500.00 Hz
10 bits: 15625.00 Hz
12 bits: 3906.25 Hz
16 bits: 244.14 Hz
```

Para un LED, 8 bits a 976 Hz van sobrados. Para un motor que no pite, hace falta pasar de 20 kHz: con el modo 14 y `ICR1 = 799` tienes 20 kHz con 800 niveles (`TCCR1A = _BV(COM1A1) | _BV(WGM11)`, `TCCR1B = _BV(WGM13) | _BV(WGM12) | _BV(CS10)`, y el ciclo de trabajo en `OCR1A`). Un detalle de la hoja de datos: `OCRnx = 0` no apaga del todo, da un pulso de un ciclo de reloj del temporizador por periodo (sección 15.7.3); para apagar del todo, desconecta la salida (`COMnx1:0 = 00`) y pon el pin a 0.

## PWM filtrado: un RC como DAC

El PWM pasado por el RC del capítulo 14 de *Circuitos* da una continua con rizado: un DAC pobre pero gratis. El RC debe ser mucho más lento que el periodo, y por eso tarda en seguir los cambios. Con 62,5 kHz al 25 %, 10 kΩ y 100 nF (τ = 1 ms), suponiendo que el condensador se carga y descarga casi en línea recta:

```python
d, f, r, c = 0.25, 62_500, 10e3, 100e-9
print(f"rizado: {5 * d * (1 - d) / (f * r * c) * 1000:.1f} mV")  # => rizado: 15.0 mV
print(f"respuesta al 90 %: {2.303 * r * c * 1000:.2f} ms")  # => respuesta al 90 %: 2.30 ms
```

La simulación con ngspice lo confirma (el pulso dura 3,98 µs más las rampas de 10 ns, para que la media dé el 25 %):

```spice
PWM de 62,5 kHz al 25 % filtrado con 10 k y 100 nF
Vpwm pwm 0 PULSE(0 5 0 10n 10n 3.98u 16u)
R1 pwm out 10k
C1 out 0 100n
.control
tran 0.1u 20m
meas tran media AVG v(out) from=15m to=20m
meas tran vmax MAX v(out) from=15m to=20m
meas tran vmin MIN v(out) from=15m to=20m
let rizado = vmax - vmin
meas tran t90 WHEN v(out)=1.125 RISE=1
print media  $ => 1,247 V
print rizado  $ => 15,5 mV ±3 %
print t90  $ => 2,26 ms
.endc
.end
```

1,25 V con 15 mV de rizado y 2,3 ms hasta el 90 %. Menos rizado pide un RC más lento, más frecuencia (menos resolución) o dos etapas: el compromiso entero, en el capítulo 17.

## LED y motores

**El LED.** A 976 Hz el ojo no ve el parpadeo: percibe la media, pero no de forma lineal (de `OCR = 10` a `20` se nota mucho más que de `240` a `250`). Los atenuadores usan una **corrección gamma**, niveles `255·(i/n)^γ` con γ ≈ 2,2 como valor habitual, para que los pasos parezcan iguales:

```python
print([round(255 * (i / 7) ** 2.2) for i in range(8)])  # => [0, 4, 16, 40, 74, 122, 182, 255]
```

**El motor.** El MOSFET de nivel lógico del capítulo 27 de *Circuitos*, con su diodo de libre circulación, convierte el PWM del pin en PWM de la tensión del motor; la bobina del motor alisa la corriente, como el condensador alisaba la tensión. Dos cosas a vigilar: por debajo de unos 20 kHz, el bobinado y las chapas vibran a la frecuencia del PWM y **pitan**; y cuanto más alta la frecuencia, más veces por segundo pasa el MOSFET por la zona en que disipa (lo verás en el libro previsto *Electrónica de potencia*). Unos 20–25 kHz es el compromiso habitual. Los ventiladores de PC de 4 hilos traen su propio transistor y esperan el PWM en un pin aparte, a 25 kHz: es el proyecto del capítulo 15.

## Captura de entrada: medir el tiempo de un flanco

Leer `TCNT1` en una interrupción mete el error de la latencia, que además varía (capítulo 13). La **unidad de captura** del temporizador 1 lo evita: cuando llega el flanco elegido al pin ICP1 (PB0, D8), copia `TCNT1` en el registro `ICR1` en ese mismo ciclo y activa la bandera `ICF1` (sección 16.6). Tú lees `ICR1` cuando quieras, antes del siguiente flanco. El bit `ICES1` de `TCCR1B` elige el flanco (1 subida, 0 bajada), y `ICNC1` activa un filtro que exige cuatro muestras iguales seguidas, a costa de cuatro ciclos de retraso (sección 16.6.2).

Para probarlo sin nada externo, el temporizador 0 genera un PWM conocido en PD6 y la directiva `// puente:` hace de cable de PD6 a PB0:

```avr
// puente: PD6 -> PB0
#include "uart.h"

static uint16_t esperar_flanco(uint8_t subida) {
    if (subida) TCCR1B |= _BV(ICES1); else TCCR1B &= ~_BV(ICES1);
    TIFR1 = _BV(ICF1);                      // borra la bandera (escribiendo un 1)
    while (!(TIFR1 & _BV(ICF1))) {}
    return ICR1;                            // TCNT1 en el instante del flanco
}

int main(void) {
    uart_iniciar();
    // Temporizador 0: PWM rápido en OC0A (PD6), N = 64, OCR0A = 63
    DDRD |= _BV(PD6);
    TCCR0A = _BV(COM0A1) | _BV(WGM01) | _BV(WGM00);
    OCR0A = 63;
    TCCR0B = _BV(CS01) | _BV(CS00);
    // Temporizador 1: cuenta ciclos (N = 1) y captura en ICP1 (PB0)
    TCCR1B = _BV(CS10);
    uint16_t a = esperar_flanco(1);
    uint16_t b = esperar_flanco(0);
    uint16_t c = esperar_flanco(1);
    printf("periodo: %u ciclos\n", c - a);  // => periodo: 16384 ciclos
    printf("en alto: %u ciclos\n", b - a);  // => en alto: 4096 ciclos
}
```

16 384 ciclos son 64 × 256: 976,5625 Hz; 4096 son 64 × 64, un 25 % exacto. La resta `c - a` en `uint16_t` vale aunque el contador dé la vuelta entre capturas (aritmética módulo 65 536), mientras el periodo no pase de una vuelta: 4,1 ms a N = 1. Y si `ICR1` es el tope del modo (el modo 14), la captura queda **desconectada** (descripción de `ICES1`, sección 16.11.2): no puedes generar PWM con tope en `ICR1` y capturar con el mismo temporizador. En el capítulo 15 eso decide qué temporizador hace cada cosa.

## En la mesa

Atenúa un LED en ocho pasos de brillo percibido: el LED con su resistencia (220 Ω con uno rojo) entre PD6 (D6) y masa, y un pulsador entre PD2 (D2) y masa. El temporizador 0 da el PWM y su desbordamiento hace de *tick* de 1,024 ms, como en Arduino; mirar el pulsador cada 16 ticks filtra el rebote:

```avr
// entrada: PD2 = 1; PD2 = 0 @ 50 ms; PD2 = 1 @ 150 ms; PD2 = 0 @ 250 ms; PD2 = 1 @ 350 ms
// entrada: PD2 = 0 @ 450 ms; PD2 = 1 @ 451 ms; PD2 = 0 @ 452 ms; PD2 = 1 @ 550 ms
#include "uart.h"
#include <avr/interrupt.h>

static const uint8_t gamma8[8] = {0, 4, 16, 40, 74, 122, 182, 255};  // de Python

volatile uint8_t desbordes;              // uno cada 256 * 64 ciclos = 1,024 ms

ISR(TIMER0_OVF_vect) {
    desbordes++;
}

int main(void) {
    uart_iniciar();
    DDRD |= _BV(PD6);                    // OC0A (D6): el LED
    PORTD |= _BV(PD2);                   // pulsador a masa, con pull-up
    TCCR0A = _BV(COM0A1) | _BV(WGM01) | _BV(WGM00);   // PWM rápido, no invertido
    TCCR0B = _BV(CS01) | _BV(CS00);      // N = 64: 976,5625 Hz
    TIMSK0 = _BV(TOIE0);                 // interrupción en cada vuelta: el tick
    sei();
    uint8_t nivel = 0, antes = 1, visto = desbordes;
    OCR0A = gamma8[nivel];
    while (nivel < 3) {                  // en la placa: for (;;) y nivel = (nivel + 1) % 8
        if ((uint8_t)(desbordes - visto) < 16) continue;   // mira cada ~16 ms
        visto = desbordes;
        uint8_t ahora = !!(PIND & _BV(PD2));
        if (antes && !ahora) {
            nivel++;
            OCR0A = gamma8[nivel];
            printf("nivel %u: OCR0A = %u\n", nivel, OCR0A);
        }
        antes = ahora;
    }
}
```

El simulador imprime `nivel 1: OCR0A = 4`, `nivel 2: OCR0A = 16` y `nivel 3: OCR0A = 40`: el rebote de 2 ms de la tercera pulsación no lo ve un muestreo cada 16 ms. En la mesa, el brillo debe subir en pasos parecidos. Con el multímetro en continua entre PD6 y masa **sin el LED** (para que la carga no hunda el pin), lo esperado es `Vcc·(OCR0A + 1)/256`:

```python
print([round(5 * (ocr + 1) / 256, 2) for ocr in (40, 122, 255)])  # => [0.8, 2.4, 5.0]
```

Es decir, 0,80 V en el nivel 3, 2,40 V en el 5 y 5,0 V en el 7, escalados con tu Vcc real (el USB da entre 4,75 y 5,25 V) y con lo que promedie tu multímetro. Con el analizador lógico, 976 Hz.

## Avería

Un zumbador en PD6 debía pitar a 1 kHz, calculado como el *tick*, y suena más grave. El programa se mide a sí mismo con la captura, con un puente a PB0:

```avr
// puente: PD6 -> PB0
#include "uart.h"

int main(void) {
    uart_iniciar();
    // "Un pitido de 1 kHz": 16 MHz / 64 / 250 = 1000
    DDRD |= _BV(PD6);
    TCCR0A = _BV(COM0A0) | _BV(WGM01);       // CTC; OC0A conmuta en cada coincidencia
    OCR0A = 249;
    TCCR0B = _BV(CS01) | _BV(CS00);          // N = 64
    // Medida: dos flancos de subida seguidos, con el temporizador 1
    TCCR1B = _BV(ICES1) | _BV(CS10);
    uint16_t t[2];
    for (uint8_t i = 0; i < 2; i++) {
        TIFR1 = _BV(ICF1);
        while (!(TIFR1 & _BV(ICF1))) {}
        t[i] = ICR1;
    }
    uint16_t periodo = t[1] - t[0];
    printf("periodo: %u ciclos, %lu Hz\n", periodo, F_CPU / periodo);  // => periodo: 32000 ciclos, 500 Hz
}
```

<details class="ej" markdown="1">
<summary>¿Por qué sale a la mitad y cómo se arregla? ¿Qué otro error daría también la mitad de la frecuencia?</summary>

En CTC con conmutación, cada coincidencia **cambia** el pin: un periodo son dos coincidencias, y la fórmula lleva un 2, `f = f_CPU/(2·N·(1 + OCR0A))` = 16 MHz/(2·64·250) = 500 Hz. Para 1 kHz, `OCR0A = 124`. En el tick no pasaba porque allí cuenta la interrupción en cada coincidencia, no el periodo del pin.

El otro clásico: quedarse en **fase correcta** por olvidar un bit `WGM` (`WGM00` sin `WGM01` en el temporizador 0): de `N·256` a `N·510`, de 976,6 Hz a 490,2 Hz, la diferencia entre los pines 5 y 6 de Arduino y los demás según `wiring.c`. Este no lo puedo reproducir: el simulador no genera la salida de fase correcta.
</details>

## Resumen

- Un temporizador es un contador con **preescalador**; compara su cuenta con `OCRnA`/`OCRnB` y puede mover los pines `OCnx` en el ciclo exacto y pedir interrupciones.
- Modos: **normal** (hasta el máximo), **CTC** (hasta `OCRnA`), **PWM rápido** (`f_CPU/(N·(1 + TOP))`) y **fase correcta** (aproximadamente la mitad). En CTC conmutando, `f = f_CPU/(2·N·(1 + OCR))`.
- Un **tick** de 1 ms en CTC (`N = 64`, `OCR0A = 249`) es la base del tiempo del firmware; se lee con `ATOMIC_BLOCK`.
- En PWM, resolución y frecuencia compiten: `16 MHz/2^bits` como máximo. Los LED se atenúan con corrección gamma; los motores, por encima de 20 kHz para que no piten.
- Un PWM con un RC es un DAC lento: menos rizado cuesta más tiempo de respuesta.
- La **captura de entrada** copia `TCNT1` en `ICR1` en el instante del flanco: periodos sin el error de la latencia. No funciona si `ICR1` es el tope del PWM.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué el temporizador 2 tiene un preescalador de 32 y de 128 y los otros no? ¿En qué cálculo de los de arriba se nota?</summary>

Porque el temporizador 2 tiene su propio preescalador, pensado también para funcionar con un cristal de reloj externo de 32 768 Hz (el modo asíncrono, sección 18.9 de la hoja de datos), y ofrece divisores intermedios. En el La de 440 Hz se nota en la resolución: con el temporizador 0, N = 64 pediría un tope de 283, que no cabe en 8 bits, y hay que saltar a N = 256 con tope 70. Da los mismos 440,141 Hz (256 × 71 = 128 × 142), pero los topes vecinos dan 446,4 y 434,0 Hz, mientras que con N = 128 dan 443,3 y 437,1 Hz: si quisieras afinar o tocar otras notas, los escalones son la mitad de grandes.
</details>

<details class="ej" markdown="1">
<summary>2. Quieres PWM de 20 kHz para un motor con el temporizador 1 en el modo 14. Calcula <code>ICR1</code> y el <code>OCR1A</code> para un 30 % de ciclo de trabajo, y cuántos niveles distintos tienes.</summary>

`f = f_CPU/(N·(1 + ICR1))`: con N = 1, `ICR1 = 16 000 000/20 000 − 1 = 799`. El pin está a 1 de 0 a `OCR1A` incluido, así que `D = (OCR1A + 1)/800`, y para un 30 %, `OCR1A + 1 = 240`, `OCR1A = 239`. Hay 800 niveles, unos 9,6 bits. Con N = 8 serían `ICR1 = 99` y 100 niveles: el preescalador más pequeño que quepa da más resolución.
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero dice que su motor «pita» con <code>analogWrite()</code> de Arduino en el pin 9 y que con el pin 6 pita «más agudo». ¿Qué frecuencias son y cómo lo arreglarías sin cambiar de placa?</summary>

Según `wiring.c`, el pin 9 (OC1A) usa el temporizador 1 en PWM de fase correcta de 8 bits con preescalador 64: 16 MHz/(64·510) ≈ **490 Hz**. El pin 6 (OC0A) usa el temporizador 0 en PWM rápido con preescalador 64: 16 MHz/(64·256) ≈ **977 Hz**, el doble, de ahí el pitido más agudo. Las dos están en plena zona audible. El arreglo es reconfigurar el temporizador 1 a mano, por ejemplo en el modo 14 con `ICR1 = 799` (20 kHz, ejercicio 2), sin tocar el temporizador 0, que Arduino usa para `millis()` y `delay()`.
</details>
