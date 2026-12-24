# Proyecto de mesa: regulador de un ventilador

En este proyecto vas a gobernar la velocidad de un ventilador de 5 V de cuatro hilos, como los de un PC pero a 5 V: el ATmega328P le da un PWM de 25 kHz, lee su **tacómetro** con la captura de entrada, calcula las revoluciones por minuto y ajusta el ciclo de trabajo para seguir una consigna que eliges con dos pulsadores, mientras informa por la UART. Es el mismo bucle que tiene la placa base de tu PC para sus ventiladores: medir, comparar, corregir.

Repasa los temporizadores, el PWM y la captura de entrada (capítulo 14), las interrupciones y la lectura atómica (capítulo 13) y las salidas de drenador abierto con su *pull-up* (capítulo 6).

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA: calcula cada valor esperado antes de medirlo y escribe el firmware por etapas, probando cada una. Si algo no cuadra, averiguar por qué es la parte más valiosa del proyecto.

    **Seguridad**: todo a 5 V desde el USB o una fuente de 5 V. Un ventilador de 12 V **no** se conecta a la placa. Nunca lleves 12 V al pin de PWM de un ventilador: según el documento técnico de un fabricante (Noctua), eso lo daña al instante. No metas los dedos en las aspas.

## Lo que necesitas

- **La placa** con ATmega328P a 16 MHz, el cable USB y el terminal serie del capítulo 10.
- **Un ventilador de 5 V de cuatro hilos** (masa, +5 V, tacómetro y PWM). Mira en su hoja de datos el orden de los cables (en el conector de PC, el PWM va en el pin 4), su corriente y sus revoluciones máxima y mínima. Si el tuyo es de tres hilos, lee «Para ir más allá».
- **Una resistencia de 10 kΩ** (±5 %) de *pull-up* para el tacómetro.
- **Dos pulsadores** de placa, la placa de prototipos y cables.
- **Multímetro**; si lo tienes, el analizador lógico del capítulo 19.

Antes de conectar, suma corrientes: el puerto USB 2.0 da hasta 500 mA por norma, y la placa también consume de ahí. Si el ventilador pide más de unos 200–300 mA, aliméntalo con una fuente de 5 V aparte, con su masa unida a la de la placa.

![Esquema eléctrico. Del ATmega328P salen cuatro patillas. PB0 (D8) recibe los pulsos del hilo del tacómetro del ventilador; ese hilo tiene una resistencia de pull-up de 10 kΩ a +5 V. PD3 (D3) lleva el PWM de 25 kHz a la entrada PWM del ventilador. El ventilador de 5 V tiene su hilo +5 V (rojo) unido a +5 V y su hilo de masa (negro) a masa. PD4 (D4) va a masa a través del pulsador de subir y PD7 (D7) a través del de bajar, los dos con los pull-ups internos del chip.](figures/15-fan-wiring.svg "El ventilador de cuatro hilos y los pulsadores de la consigna")

## Las medidas esperadas

Los dos datos clave vienen de la especificación de Intel para ventiladores de cuatro hilos (*4-Wire Pulse Width Modulation (PWM) Controlled Fans*; consultada en su revisión 1.2): el PWM tiene una frecuencia objetivo de **25 kHz**, con un margen aceptable de 21 a 28 kHz, y su entrada se considera nivel bajo por debajo de 0,8 V, con una tensión de circuito abierto de como mucho 5,25 V y una corriente de cortocircuito de como mucho 5 mA (sección 2.4); el tacómetro da **dos pulsos por vuelta** con una salida de colector o drenador abierto (sección 2.3). El documento de Noctua añade que su salida de tacómetro admite hasta 5 mA en los modelos de 5 V, que el ventilador gira al máximo si no recibe PWM y que por debajo del 20 % de ciclo de trabajo la especificación de Intel no define el comportamiento. Con eso y el firmware de la solución:

```python
F_CPU = 16_000_000
pwm = F_CPU / (8 * (79 + 1))
print(f"PWM: {pwm:.0f} Hz, paso de {100 / 80} %")  # => PWM: 25000 Hz, paso de 1.25 %
print(f"media al 50 % (OCR2B = 39): {5 * (39 + 1) / 80:.2f} V")  # => media al 50 % (OCR2B = 39): 2.50 V
print(f"mínimo del 20 %: OCR2B = {round(0.20 * 80) - 1}")  # => mínimo del 20 %: OCR2B = 15
print(f"1500 rpm -> {1500 * 2 / 60:.1f} Hz en el tacómetro")  # => 1500 rpm -> 50.0 Hz en el tacómetro
gen = F_CPU / (2 * 1024 * (155 + 1))
print(f"generador de prueba: {gen:.2f} Hz = {gen * 30:.1f} rpm")  # => generador de prueba: 50.08 Hz = 1502.4 rpm
print(f"pull-up de 10 k: {5 / 10e3 * 1000:.1f} mA")  # => pull-up de 10 k: 0.5 mA
```

| Medida | Valor esperado | Margen razonable | De dónde sale |
|---|---|---|---|
| Frecuencia del PWM en D3 | 25,0 kHz | ±1 % (el reloj de tu placa) | `16 MHz/(8·80)` |
| Tensión media en D3 al 50 %, sin ventilador | 2,50 V | ±5 % (la Vcc del USB) | `5 V·40/80` |
| Ciclo de trabajo mínimo | 20 % (`OCR2B = 15`) | — | Especificación |
| Tacómetro a 1500 rpm | 50,0 Hz | — | 2 pulsos por vuelta |
| Generador de prueba (etapa 2) | 1502 rpm en la UART | ±1 rpm | Simulado, y `16 MHz/(2·1024·156)·30` |
| Corriente del *pull-up* con el tacómetro a 0 | 0,5 mA | ±5 % | `5 V/10 kΩ` |
| Revoluciones al 100 % | las de la hoja de tu ventilador | la tolerancia de su hoja | Hoja de datos |

Las revoluciones a cada ciclo de trabajo dependen de tu ventilador y no se pueden calcular: las medirás tú, y el firmware las convierte. El simulador no tiene ventilador; en la solución, el tacómetro lo hace una directiva `// entrada:` con una velocidad que no responde al PWM.

## Etapa 1: el PWM de 25 kHz

Los tres temporizadores tienen trabajo: el 0 da el *tick* de 1 ms, el 1 mide el tacómetro con la captura de entrada (que solo tiene él) y el 2 genera el PWM. Para 25 kHz con un temporizador de 8 bits hace falta elegir el tope: el **modo 7** (PWM rápido con tope en `OCR2A`) con `N = 8` y `OCR2A = 79` da 16 MHz/(8·80) = 25 kHz, y la salida va por `OC2B` (PD3, D3) con el ciclo de trabajo en `OCR2B`: 80 niveles, de 1,25 % en 1,25 %. Configura `TCCR2A` con `COM2B1`, `WGM21` y `WGM20`, y `TCCR2B` con `WGM22` y `CS21`.

Prueba primero sin ventilador: con `OCR2B = 39`, el multímetro en continua entre D3 y masa debe dar unos 2,50 V, y con el analizador lógico, 25 kHz y un 50 %.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué no usar el modo 14 del temporizador 1, que da 25 kHz con 640 niveles?</summary>

Porque el modo 14 usa `ICR1` como tope, y la hoja de datos dice que entonces la captura de entrada queda desconectada (capítulo 14). Te quedarías sin la mejor forma de medir el tacómetro. Una salida de 80 niveles es de sobra para un ventilador: nadie distingue un 1 % de velocidad.
</details>

!!! nota "Esta etapa no se puede simular"
    simavr no genera la onda del modo 7 (capítulo 14). La frecuencia sale del cálculo y de la hoja de datos; el resto del firmware sí se simula, porque no depende de que la onda exista en el simulador.

## Etapa 2: el tacómetro con la captura de entrada

La salida del tacómetro es un transistor que tira a masa: sin *pull-up* no hay nivel alto (capítulo 6). Con 10 kΩ a 5 V, el pin PB0 (ICP1, D8) ve una onda cuadrada de 0 a 5 V, dos periodos por vuelta. Configura el temporizador 1 en modo normal con `N = 64`: cada paso son 4 µs y la cuenta da la vuelta cada 262 ms. La rutina de captura guarda la diferencia con la captura anterior; la suma de dos semiperiodos seguidos es una vuelta, y las revoluciones por minuto salen de `60 s / (vuelta en pasos · 4 µs) = 15 000 000 / pasos`.

Para probarlo sin ventilador, el temporizador 0 genera una señal conocida en PD6 (D6), y un cable de D6 a D8 la lleva a la captura: 16 MHz/(2·1024·156) = 50,08 Hz, que el medidor debe leer como 1502 rpm. En el simulador, el cable es la directiva `// puente:`. El `uart.h` del capítulo 10 va primero:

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
// puente: PD6 -> PB0
#include "uart.h"
#include <avr/interrupt.h>
#include <util/atomic.h>
#include <util/delay.h>

volatile uint16_t medio[2];         // dos semiperiodos del tacómetro, en pasos de 4 µs
volatile uint8_t flancos;

ISR(TIMER1_CAPT_vect) {
    static uint16_t anterior;
    static uint8_t i;
    uint16_t ahora = ICR1;
    medio[i] = ahora - anterior;
    i ^= 1;
    anterior = ahora;
    if (flancos < 3) flancos++;
}

static uint16_t leer_rpm(void) {
    uint16_t a, b;
    uint8_t n;
    ATOMIC_BLOCK(ATOMIC_RESTORESTATE) {
        a = medio[0];
        b = medio[1];
        n = flancos;
    }
    if (n < 3) return 0;                        // aún no hay dos periodos válidos
    return 15000000UL / ((uint32_t)a + b);      // 60 s / (vuelta en pasos de 4 µs)
}

int main(void) {
    uart_iniciar();
    // Generador de prueba: T0 en CTC conmutando OC0A (PD6), N = 1024, OCR0A = 155
    DDRD |= _BV(PD6);
    TCCR0A = _BV(COM0A0) | _BV(WGM01);
    OCR0A = 155;
    TCCR0B = _BV(CS02) | _BV(CS00);
    // Medidor: T1 a 4 µs por paso, captura en el flanco de bajada de PB0, con filtro
    TCCR1B = _BV(ICNC1) | _BV(CS11) | _BV(CS10);
    TIMSK1 = _BV(ICIE1);
    sei();
    _delay_ms(100);
    printf("%u rpm\n", leer_rpm());  // => 1502 rpm
}
```

<details class="ej" markdown="1">
<summary>Pista: ¿por qué guardar dos semiperiodos y no uno?</summary>

Porque los dos pulsos de una vuelta no tienen por qué ser iguales: dependen de dónde estén los imanes del rotor y el sensor Hall. Medir de flanco de bajada a flanco de bajada da medio giro, y dos seguidos dan uno completo, que no depende de esa asimetría. Además, `flancos` evita dar un valor con periodos que todavía no se han medido: hasta la tercera captura no hay dos diferencias válidas.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿para qué sirve <code>ICNC1</code>?</summary>

Activa el filtro de la captura: cuatro muestras iguales seguidas antes de aceptar el flanco (capítulo 14). El cable del tacómetro va junto a los de alimentación de un motor, y un pico de ruido daría una captura falsa con un periodo absurdamente corto y unas revoluciones disparatadas. Cuesta 4 ciclos de retraso, nada al lado de los 4 µs de un paso.
</details>

## Etapa 3: cuando el ventilador se para

Si el ventilador se para, no hay flancos, la rutina no se ejecuta y `medio[]` conserva los últimos valores: el programa seguiría informando de la última velocidad para siempre. Hace falta un tiempo límite: con el *tick* de 1 ms del temporizador 0, la rutina de captura apunta cuándo llegó el último flanco, y si han pasado más de 250 ms, el rotor está parado (o va a menos de 120 rpm, que para un ventilador es lo mismo). Entonces se pone `flancos` a 0, para que los periodos viejos no se usen al volver a arrancar.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué 250 ms y no 1 s?</summary>

Porque además el temporizador 1 da la vuelta cada 262 ms: una diferencia de capturas mayor que eso sería un número sin sentido (la resta módulo 65 536 se come las vueltas enteras). Con un límite por debajo de una vuelta, cualquier periodo que se use es válido. Si necesitaras medir más despacio, cuenta los desbordamientos de `TCNT1` o usa un preescalador mayor.
</details>

## Etapa 4: consigna y control

Dos pulsadores, en PD4 (D4) y PD7 (D7) con los *pull-ups* internos, suben y bajan la consigna de 100 en 100 rpm. Cada 200 ms, el bucle compara la consigna con la medida y corrige el ciclo de trabajo un paso proporcional al error (un paso de PWM por cada 50 rpm de diferencia, como mucho 8), sin bajar del 20 %. Si las revoluciones son 0, aplica un **arranque**: 400 ms al 100 %, porque muchos ventiladores no arrancan con un ciclo de trabajo bajo aunque, una vez girando, lo mantengan.

<details class="ej" markdown="1">
<summary>Pista: ¿esto es un control proporcional?</summary>

No exactamente. Un control proporcional puro haría `ciclo = base + K·error`, y necesitaría un error permanente para mantener el ventilador por encima de la base. Aquí cada vuelta del bucle **suma** al ciclo de trabajo una cantidad proporcional al error: el ciclo de trabajo acumula los errores pasados, que es la parte integral de un PID. Por eso, con el error a cero, el ciclo de trabajo se queda donde estaba, que es lo que quieres. El PID completo, sus ajustes y por qué puede oscilar están en el libro previsto *Señales y control*. Con un paso máximo de 8 y 200 ms entre correcciones, este ajuste es lento pero no oscila con un ventilador, que tarda del orden de un segundo en cambiar de velocidad.
</details>

## Etapa 5: el informe por la UART

Cada 200 ms, una línea con el tiempo, la consigna, las revoluciones y el ciclo de trabajo en porcentaje. El `printf` va en el bucle principal, nunca en una rutina (capítulo 13), y todas las variables que tocan las rutinas se leen con `ATOMIC_BLOCK`.

## Avería

Tres síntomas, cada uno con su causa:

1. Con el ventilador al 100 %, el informe da 4200 rpm, y la hoja de datos dice 2100.
2. El informe da siempre 0 rpm, el ventilador gira, y el firmware pasa una y otra vez por el arranque al 100 %. El multímetro en D8 marca unos 0,2 V con el ventilador girando.
3. Con la consigna mínima, el ventilador se para; al subirla, no arranca hasta que la consigna es muy alta, y a veces nunca.

<details class="ej" markdown="1">
<summary>1. Revoluciones al doble</summary>

El firmware da una vuelta por cada periodo del tacómetro, y son dos (especificación de Intel, sección 2.3). Pasa si calculas con un solo semiperiodo como si fuera una vuelta (`30 000 000 / medio` en lugar de `15 000 000 / (medio[0] + medio[1])`), o si capturas en los dos flancos (subida y bajada) y tratas cada intervalo como un periodo completo. La comprobación de mesa es la de la etapa 2: con un generador de frecuencia conocida, el número tiene que cuadrar.
</details>

<details class="ej" markdown="1">
<summary>2. Siempre 0 rpm</summary>

0,2 V fijos en D8 con el ventilador girando significa que nadie sube la línea a nivel alto: falta el *pull-up* de 10 kΩ (o está a la fila equivocada de la placa). La salida del tacómetro solo sabe tirar a masa, así que sin *pull-up* el pin se queda bajo o flotando, no hay flancos, el firmware decide a los 250 ms que el rotor está parado y aplica el arranque una y otra vez. El *pull-up* interno del ATmega (20–50 kΩ) puede bastar con cables cortos, pero con uno largo y un motor al lado los flancos se ablandan y entra ruido: mejor los 10 kΩ externos. Si en D8 ves 5 V fijos, el problema es el contrario: el cable del tacómetro no llega.
</details>

<details class="ej" markdown="1">
<summary>3. No arranca a ciclos bajos</summary>

Por debajo de cierto ciclo de trabajo, el par del motor no vence el rozamiento estático: girando aguanta, parado no arranca. La especificación de Intel no define el comportamiento por debajo del 20 %, y cada ventilador hace una cosa (algunos se paran, otros mantienen su mínimo). El firmware de la solución ya hace dos cosas: no baja del 20 % y aplica 400 ms al 100 % cuando detecta 0 rpm. Si tu ventilador necesita más, alarga el arranque o sube el mínimo hasta el valor con el que arranca de forma fiable en tu mesa, con un margen.
</details>

## Para ir más allá

- **Ventilador de tres hilos**: sin pin de PWM, se gobierna su alimentación con el MOSFET de nivel lógico del capítulo 27 de *Circuitos* (con el diodo de libre circulación). Pero el sensor del tacómetro se alimenta del mismo cable que el motor: al cortar la alimentación con el PWM, el tacómetro se apaga y da pulsos falsos. Las placas base lo resuelven con PWM de baja frecuencia y midiendo solo durante los pulsos, o con una tensión continua regulada. Pruébalo y compara.
- **Curva de temperatura**: con el NTC del capítulo 16, que la consigna dependa de la temperatura, como en un PC. Es el termostato del capítulo 18 con una salida proporcional.
- **Alarma de rotor bloqueado**: si con el 100 % el informe sigue en 0 rpm durante más de 3 s, enciende un LED y avisa por la UART.
- **Varios ventiladores**: varios tacómetros con PCINT (capítulo 13) y marcas de tiempo del temporizador 1, y PWM por `OC1A`/`OC1B` si sacrificas la captura.

## Solución

<details class="ej" markdown="1">
<summary>El firmware completo, la salida simulada y los detalles</summary>

En el simulador, el ventilador está parado durante los primeros 200 ms, gira a 1000 rpm (semiperiodos de 15 ms) hasta los 600 ms y luego a 750 rpm (20 ms); el pulsador «+» se pulsa de 650 a 850 ms. Las líneas de `// entrada:` del tacómetro las he generado con un pequeño bucle de Python. La consigna empieza en 750 rpm y el ciclo de trabajo en el 50 %.

```avr
// simular: 1050 ms
// entrada: PD4 = 1; PD7 = 1; PD4 = 0 @ 650 ms; PD4 = 1 @ 850 ms
// entrada: PB0 = 1; PB0 = 0 @ 200 ms; PB0 = 1 @ 215 ms; PB0 = 0 @ 230 ms; PB0 = 1 @ 245 ms; PB0 = 0 @ 260 ms; PB0 = 1 @ 275 ms; PB0 = 0 @ 290 ms; PB0 = 1 @ 305 ms; PB0 = 0 @ 320 ms
// entrada: PB0 = 1 @ 335 ms; PB0 = 0 @ 350 ms; PB0 = 1 @ 365 ms; PB0 = 0 @ 380 ms; PB0 = 1 @ 395 ms; PB0 = 0 @ 410 ms; PB0 = 1 @ 425 ms; PB0 = 0 @ 440 ms; PB0 = 1 @ 455 ms; PB0 = 0 @ 470 ms
// entrada: PB0 = 1 @ 485 ms; PB0 = 0 @ 500 ms; PB0 = 1 @ 515 ms; PB0 = 0 @ 530 ms; PB0 = 1 @ 545 ms; PB0 = 0 @ 560 ms; PB0 = 1 @ 575 ms; PB0 = 0 @ 590 ms; PB0 = 1 @ 600 ms; PB0 = 0 @ 620 ms
// entrada: PB0 = 1 @ 640 ms; PB0 = 0 @ 660 ms; PB0 = 1 @ 680 ms; PB0 = 0 @ 700 ms; PB0 = 1 @ 720 ms; PB0 = 0 @ 740 ms; PB0 = 1 @ 760 ms; PB0 = 0 @ 780 ms; PB0 = 1 @ 800 ms; PB0 = 0 @ 820 ms
// entrada: PB0 = 1 @ 840 ms; PB0 = 0 @ 860 ms; PB0 = 1 @ 880 ms; PB0 = 0 @ 900 ms; PB0 = 1 @ 920 ms; PB0 = 0 @ 940 ms; PB0 = 1 @ 960 ms; PB0 = 0 @ 980 ms
#include "uart.h"
#include <avr/interrupt.h>
#include <util/atomic.h>

#define PWM_TOPE 79                 // 16 MHz / (8 * 80) = 25 kHz
#define PWM_MIN 15                  // (15 + 1) / 80 = 20 %
#define PARADO_MS 250               // sin flancos en este tiempo: rotor parado

volatile uint16_t milis;            // tick de 1 ms (temporizador 0)
volatile uint16_t medio[2];         // dos semiperiodos del tacómetro, en pasos de 4 µs
volatile uint8_t flancos;           // flancos seguidos desde el último paro (hasta 3)
volatile uint16_t ultimo_flanco;    // milis del último flanco

ISR(TIMER0_COMPA_vect) {
    milis++;
}

ISR(TIMER1_CAPT_vect) {
    static uint16_t anterior;
    static uint8_t i;
    uint16_t ahora = ICR1;
    medio[i] = ahora - anterior;    // módulo 65 536: vale aunque TCNT1 dé la vuelta
    i ^= 1;
    anterior = ahora;
    ultimo_flanco = milis;          // estamos en una ISR: nadie nos interrumpe
    if (flancos < 3) flancos++;
}

static void iniciar(void) {
    TCCR0A = _BV(WGM01);                            // T0: CTC, 1 ms
    OCR0A = 249;
    TCCR0B = _BV(CS01) | _BV(CS00);
    TIMSK0 = _BV(OCIE0A);
    TCCR1B = _BV(ICNC1) | _BV(CS11) | _BV(CS10);    // T1: N = 64, flanco de bajada, filtro
    TIMSK1 = _BV(ICIE1);
    DDRD |= _BV(PD3);                               // T2: PWM rápido, tope OCR2A, en OC2B
    TCCR2A = _BV(COM2B1) | _BV(WGM21) | _BV(WGM20);
    TCCR2B = _BV(WGM22) | _BV(CS21);                // N = 8
    OCR2A = PWM_TOPE;
    PORTD |= _BV(PD4) | _BV(PD7);                   // pulsadores + y - con pull-up
}

static uint16_t leer_rpm(void) {
    uint16_t a, b, desde;
    uint8_t n;
    ATOMIC_BLOCK(ATOMIC_RESTORESTATE) {
        a = medio[0];
        b = medio[1];
        n = flancos;
        desde = milis - ultimo_flanco;
        if (desde > PARADO_MS) flancos = n = 0;     // parado: los periodos ya no valen
    }
    if (n < 3) return 0;
    return 15000000UL / ((uint32_t)a + b);          // 60 s / (vuelta * 4 µs)
}

static uint16_t leer_milis(void) {
    uint16_t m;
    ATOMIC_BLOCK(ATOMIC_RESTORESTATE) { m = milis; }
    return m;
}

int main(void) {
    uart_iniciar();
    iniciar();
    sei();
    uint16_t consigna = 750, rpm = 0, antes = 0;
    uint8_t ciclo = 39, arranque = 0, botones = 0xFF;
    OCR2B = ciclo;
    for (;;) {
        uint16_t ahora = leer_milis();
        if ((uint16_t)(ahora - antes) < 200) continue;
        antes = ahora;
        // Pulsadores: se miran cada 200 ms y cuentan al pulsar (flanco de bajada)
        uint8_t leidos = PIND, pulsados = botones & ~leidos;
        botones = leidos;
        if ((pulsados & _BV(PD4)) && consigna < 3000) consigna += 100;
        if ((pulsados & _BV(PD7)) && consigna > 600) consigna -= 100;
        // Control: arranque a tope si está parado; si no, ajuste incremental
        rpm = leer_rpm();
        if (rpm == 0 && arranque == 0) {
            arranque = 2;                               // 2 x 200 ms al 100 %
        }
        if (arranque > 0) {
            arranque--;
            ciclo = PWM_TOPE;
        } else {
            int16_t paso = ((int16_t)consigna - (int16_t)rpm) / 50;
            if (paso > 8) paso = 8;
            if (paso < -8) paso = -8;
            int16_t nuevo = ciclo + paso;
            ciclo = nuevo > PWM_TOPE ? PWM_TOPE : nuevo < PWM_MIN ? PWM_MIN : nuevo;
        }
        OCR2B = ciclo;
        printf("t=%u ms consigna=%u rpm=%u pwm=%u%%\n",
               ahora, consigna, rpm, (ciclo + 1) * 100 / (PWM_TOPE + 1));
    }
}
```

La salida del simulador (el programa no termina, así que no lleva anotaciones `// =>`; esta es su salida real):

```text
t=200 ms consigna=750 rpm=0 pwm=100%
t=400 ms consigna=750 rpm=1000 pwm=100%
t=600 ms consigna=750 rpm=1000 pwm=93%
t=800 ms consigna=850 rpm=750 pwm=96%
t=1000 ms consigna=850 rpm=750 pwm=98%
```

Detalles que merece la pena mirar:

- **A los 200 ms**, sin flancos, `leer_rpm()` da 0 y arranca el ventilador al 100 % durante dos vueltas del bucle. A los 400 ms ya mide 1000 rpm, pero el arranque todavía no ha terminado.
- **A los 600 ms**, 1000 rpm con consigna de 750: error de −250, paso de −5, de 79 a 74 (`(74 + 1)/80` = 93 %). Con un ventilador de verdad, las revoluciones bajarían y el ajuste seguiría hasta igualarlas; el del simulador no responde, así que verás cómo actúa el control, no cómo converge.
- **A los 800 ms**, la pulsación sube la consigna a 850 y el ventilador «simulado» ha bajado a 750: error de +100, paso de +2.
- **La resta `(uint16_t)(ahora - antes)`** funciona aunque `milis` (16 bits) dé la vuelta cada 65,5 s: es la comparación correcta del capítulo 24.
- **`ultimo_flanco = milis` dentro de la rutina** es seguro sin bloque atómico porque dentro de una rutina nadie la interrumpe; en `leer_rpm()`, todas las lecturas compartidas van dentro del `ATOMIC_BLOCK`, y la decisión de «parado» también, para que la rutina no meta un flanco entre la comprobación y el `flancos = 0`.
- **Los pulsadores** se leen cada 200 ms: más lento que cualquier rebote, así que no hace falta otro antirrebote. Una pulsación más corta que 200 ms puede perderse: para una consigna, aceptable.
- **Lo que no se ha simulado**: la onda de 25 kHz (el simulador no genera el modo 7) y la respuesta del ventilador. La frecuencia sale de la fórmula de la hoja de datos; la respuesta, de tu mesa.
</details>
