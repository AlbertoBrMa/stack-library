# Interrupciones

Hasta ahora, tus programas preguntaban en un bucle: «¿está pulsado el botón?», «¿ha llegado un byte?». Funciona mientras el bucle no tenga nada más que hacer. En cuanto también imprime, calcula o espera, un pulso corto puede llegar y marcharse mientras miraba hacia otro lado. La **interrupción** le da la vuelta: el hardware avisa, y el procesador deja lo que hacía, atiende el aviso en una **rutina de servicio** (*ISR*, *interrupt service routine*) y vuelve exactamente donde estaba.

Verás qué hace el ATmega328P cuando llega una interrupción y cuánto cuesta, qué genera avr-gcc para una `ISR()`, INT0, INT1 y PCINT, y los dos fallos que más firmware rompen, reproducidos en el simulador: la variable compartida sin `volatile` y la lectura de 16 bits no atómica. Para imprimir, el `uart.h` del capítulo 10:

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

## El problema del sondeo

Preguntar en un bucle se llama **sondeo** (*polling*), y solo ve lo que pasa cuando mira. Este programa cuenta flancos de bajada en PD2 (D2 en un Arduino) una vez por vuelta; los 2 ms de `_delay_ms` son el resto del trabajo. `// entrada:` hace de mundo exterior: cinco pulsos a 0 V de medio milisegundo:

```avr
// entrada: PD2 = 1; PD2 = 0 @ 3 ms; PD2 = 1 @ 3,5 ms; PD2 = 0 @ 17 ms; PD2 = 1 @ 17,5 ms
// entrada: PD2 = 0 @ 31 ms; PD2 = 1 @ 31,5 ms; PD2 = 0 @ 46 ms; PD2 = 1 @ 46,5 ms
// entrada: PD2 = 0 @ 52 ms; PD2 = 1 @ 52,5 ms
#include "uart.h"
#include <util/delay.h>

int main(void) {
    uart_iniciar();
    PORTD |= _BV(PD2);                     // pull-up interno en PD2
    uint8_t pulsos = 0, antes = 1;
    for (uint8_t vuelta = 0; vuelta < 30; vuelta++) {
        uint8_t ahora = !!(PIND & _BV(PD2));
        if (antes && !ahora) {
            pulsos++;                      // flanco de bajada visto
        }
        antes = ahora;
        _delay_ms(2);                      // "el resto del trabajo"
    }
    printf("%u de 5 pulsos\n", pulsos);  // => 2 de 5 pulsos
}
```

Tres pulsos empezaron y acabaron dentro de `_delay_ms`. Mirar más a menudo solo hace el fallo más raro, que es peor. Hace falta que un circuito del propio chip vigile el pin todo el tiempo.

## Qué hace el hardware cuando llega una interrupción

Cada fuente de interrupción tiene una **bandera** (*flag*), un biestable que se pone a 1 con el suceso (un flanco, un byte recibido) y se queda a 1, y un **bit de habilitación**; por encima está el **bit I** de `SREG`, el interruptor general. Con los tres a 1, la CPU, al terminar la instrucción en curso (hoja de datos, secciones 7.7 y 7.7.1):

1. Guarda en la pila el contador de programa (PC).
2. Pone el bit I a 0: no acepta otras interrupciones.
3. Salta al **vector** de esa fuente, una dirección fija al principio de la flash con un `jmp` a tu rutina (tabla 12-6: 0x0000 reset, 0x0002 INT0, 0x0004 INT1… hasta 26).
4. Borra la bandera (en las que la tienen).

La rutina acaba con `reti`, que recupera el PC y pone I a 1. La respuesta cuesta **4 ciclos** como mínimo, el `jmp` **3** y el `reti` **4**; una instrucción de varios ciclos termina antes. Tras un `reti`, la CPU ejecuta siempre al menos una instrucción del programa antes de atender otra interrupción pendiente.

La tabla define también la **prioridad**: con varias banderas activas, gana la de dirección más baja. No hay más niveles, y una interrupción no interrumpe a otra salvo que pongas I a 1 dentro de la rutina (`sei()`, o `ISR(..., ISR_NOBLOCK)`). Anidar rara vez compensa en un AVR: la pila crece con cada nivel. Las prioridades configurables del NVIC de un Cortex-M, en el capítulo 28.

!!! nota "Lo que no se guarda solo"
    La CPU guarda el PC y nada más: ni los registros ni `SREG` (sección 7.7). Si la rutina los cambia sin restaurarlos, el programa principal se los encuentra cambiados a mitad de una cuenta. En C lo hace el compilador, como verás ahora.

## ISR() y el código que genera el compilador

En avr-libc, una rutina se declara con la macro `ISR()` y el nombre del vector (`INT0_vect`, `TIMER0_COMPA_vect`, `USART_RX_vect`…, de `<avr/interrupt.h>`). Los mismos cinco pulsos, ahora con la **interrupción externa INT0**, que vigila PD2:

```avr
// entrada: PD2 = 1; PD2 = 0 @ 3 ms; PD2 = 1 @ 3,5 ms; PD2 = 0 @ 17 ms; PD2 = 1 @ 17,5 ms
// entrada: PD2 = 0 @ 31 ms; PD2 = 1 @ 31,5 ms; PD2 = 0 @ 46 ms; PD2 = 1 @ 46,5 ms
// entrada: PD2 = 0 @ 52 ms; PD2 = 1 @ 52,5 ms
#include "uart.h"
#include <avr/interrupt.h>
#include <util/delay.h>

volatile uint8_t pulsos;

ISR(INT0_vect) {
    pulsos++;
}

int main(void) {
    uart_iniciar();
    PORTD |= _BV(PD2);           // pull-up interno en PD2 (INT0)
    EICRA = _BV(ISC01);          // ISC01:0 = 10: flanco de bajada
    EIMSK = _BV(INT0);           // habilita INT0
    sei();                       // bit I a 1
    _delay_ms(60);               // el programa trabaja sin mirar el pin
    printf("%u de 5 pulsos\n", pulsos);  // => 5 de 5 pulsos
}
```

Cinco de cinco, sin que `main` mire el pin. La rutina, tal como la deja avr-gcc 16 con `-Os` (salida real de `avr-objdump -d`; los ciclos, del manual del juego de instrucciones AVR):

```asm
__vector_1:
  push r24              ; 2  prólogo: guarda el registro que va a usar
  in   r24, 0x3f        ; 1  y SREG
  push r24              ; 2
  lds  r24, 0x0112      ; 2  pulsos
  subi r24, 0xFF        ; 1  +1 (resta -1: no hay "sumar inmediato")
  sts  0x0112, r24      ; 2
  pop  r24              ; 2  epílogo: todo como estaba
  out  0x3f, r24        ; 1
  pop  r24              ; 2
  reti                  ; 4
```

Guarda `SREG` porque `subi` cambia las banderas de la ALU. En total, 4 de entrada, 3 del `jmp` y 19 de la rutina: **26 ciclos**, 1,6 µs a 16 MHz. El compilador solo guarda lo que usa, salvo si la rutina llama a una función que no ve (de otro fichero, o por un puntero): entonces supone que machaca todos los registros que el convenio de llamada permite, y el prólogo crece a 15 `push` (comprobado con `avr-gcc -S`), unos 70 ciclos de gasto. Es lo que hace `attachInterrupt()` de Arduino, que llama a tu función por un puntero.

### La latencia, en el simulador

La **latencia** es el tiempo entre el suceso y la primera instrucción útil de la rutina. Para medirla, el temporizador 0 cuenta ciclos (capítulo 14; aquí basta con saber que `TCNT0` sube uno por ciclo) y pide una interrupción al llegar a 200. Lo primero que hace la rutina es leer el contador:

```avr
#include "uart.h"
#include <avr/interrupt.h>

volatile uint8_t leido;

ISR(TIMER0_COMPA_vect) {
    leido = TCNT0;                 // lo primero: leer el contador
}

int main(void) {
    uart_iniciar();
    OCR0A = 200;
    TIMSK0 = _BV(OCIE0A);          // interrupción por comparación A
    sei();
    TCCR0B = _BV(CS00);            // en marcha: un paso por ciclo
    __asm__ volatile(".rept 300\n nop\n .endr");  // 300 instrucciones de 1 ciclo
    TIMSK0 = 0;
    printf("%u\n", leido);  // => 206
}
```

Los `nop` (un ciclo) evitan que una instrucción larga retrase la respuesta. La rutina compilada empieza con `push r24` e `in r24, 0x26` (leer `TCNT0`). La bandera se activa cuando el contador pasa de 200 a 201; el `jmp` (3) y el `push` (2) llevan a 206. Faltan los 4 ciclos de entrada: **simavr no los cobra** (en `sim_interrupts.c`, commit 56ceb63, guarda el PC pero no suma esos ciclos). En tu placa saldría unos 210. Un simulador es exacto en lo que modela y ciego en lo que no.

## Interrupciones externas: INT0 e INT1

El ATmega328P tiene dos pines con interrupción externa completa: **INT0 en PD2** (D2) e **INT1 en PD3** (D3). Se configuran con tres registros (sección 13.2):

- **EICRA**: qué las dispara. Para INT0, ISC01 e ISC00 (tabla 13-2): `00` nivel bajo, `01` cualquier cambio, `10` flanco de bajada, `11` flanco de subida. INT1, igual con ISC11 e ISC10.
- **EIMSK**: las habilitaciones, INT0 e INT1.
- **EIFR**: las banderas, INTF0 e INTF1. El hardware las borra al entrar en la rutina; para borrarlas tú se escribe un **1** en ellas, como en todas las banderas del AVR.

Un pulso de más de un periodo de reloj (62,5 ns a 16 MHz) dispara seguro la interrupción por flanco. El modo **por nivel** no tiene bandera: dispara mientras el pin esté bajo, y si sigue bajo al salir, vuelve a entrar. Sirve para despertar al chip (capítulo 26); para contar, usa flancos. Dos detalles: la interrupción funciona aunque el pin sea **salida** (la hoja de datos lo propone como interrupción por software), y el pin necesita un nivel definido: un *pull-up* (capítulo 12), porque una entrada al aire (capítulo 2) dispara con el ruido.

## Interrupciones por cambio de pin: PCINT

Para más pines están las interrupciones de **cambio de pin** (PCINT), disponibles en los 23 pines de los puertos B, C y D, con dos limitaciones: **un vector por puerto** (PCINT0 para el B, PCINT1 para el C, PCINT2 para el D) y disparan con **cualquier cambio**. La rutina averigua qué pin cambió guardando el estado anterior del puerto en una variable `static`: `antes & ~ahora` da los bits que estaban a 1 y ahora están a 0, los flancos de bajada. `PCMSK0` elige los pines del puerto B, `PCICR` activa los grupos (`PCIE0` para el B) y `PCIFR` guarda las banderas (secciones 13.2.4 a 13.2.8). Si dos cambios llegan muy juntos, la rutina puede perder el primero: vale para un teclado, no para pulsos de microsegundos (INT0/INT1 o la captura de entrada del capítulo 14).

## Variables compartidas: volatile

Una rutina se comunica con el programa por **variables globales**, y ahí empiezan los problemas. Este programa espera una bandera que pone la rutina:

```avr
// simular: 30 ms
// entrada: PD2 = 1; PD2 = 0 @ 15 ms
#include "uart.h"
#include <avr/interrupt.h>

uint8_t pulsado;                 // falta volatile

ISR(INT0_vect) {
    pulsado = 1;
}

int main(void) {
    uart_iniciar();
    PORTD |= _BV(PD2);
    EICRA = _BV(ISC01);
    EIMSK = _BV(INT0);
    sei();
    printf("esperando\n");  // => esperando
    while (!pulsado) {}
    printf("pulsado\n");         // nunca llega
}
```

El pulso llega a los 15 ms y a los 30 ms la segunda línea sigue sin salir. El ensamblador (real, recortado):

```asm
  lds  r24, 0x0120      ; lee pulsado UNA vez
  cpse r24, r1          ; si no es cero, salta el bucle
  rjmp .+2
.L11:
  rjmp .-2              ; bucle infinito que no vuelve a leer
```

El compilador razona como en el capítulo 11: dentro del bucle nadie escribe `pulsado`, así que basta con leerlo una vez. **`volatile`** le dice que puede cambiar a sus espaldas: «léela de memoria cada vez». Regla: **toda variable que comparten una ISR y el programa principal es `volatile`**. Es lo primero que buscar en firmware generado por una IA.

## Atomicidad: el bug del valor de 16 bits

`volatile` no basta. En un procesador de 8 bits, leer un `uint16_t` son **dos** `lds`: primero el byte bajo, luego el alto. Si la interrupción llega entre los dos y cambia la variable, te quedas con medio valor viejo y medio nuevo. Aquí, una interrupción cada 100 ciclos incrementa un contador de 16 bits, y el programa lo lee a la vez a lo bruto y dentro de un `ATOMIC_BLOCK` de `<util/atomic.h>`, que para las interrupciones mientras dura:

```avr
#include "uart.h"
#include <avr/interrupt.h>
#include <util/atomic.h>

volatile uint16_t ticks;

ISR(TIMER0_COMPA_vect) {
    ticks++;
}

static uint16_t leer_ticks(void) {
    uint16_t copia;
    ATOMIC_BLOCK(ATOMIC_RESTORESTATE) {    // cli; al salir, el bit I como estaba
        copia = ticks;
    }
    return copia;
}

int main(void) {
    uart_iniciar();
    TCCR0A = _BV(WGM01);                   // modo CTC (capítulo 14)
    OCR0A = 99;                            // una interrupción cada 100 ciclos
    TIMSK0 = _BV(OCIE0A);
    TCCR0B = _BV(CS00);
    sei();
    uint16_t rotas = 0, ejemplo = 0, real = 0, rotas_atomicas = 0;
    while (leer_ticks() < 20000) {
        uint16_t ingenua = ticks;          // dos lds: el byte bajo y luego el alto
        uint16_t buena = leer_ticks();
        if (ingenua > buena) {             // imposible: el contador solo crece
            rotas++;
            ejemplo = ingenua;
            real = buena;
        }
        if (buena > leer_ticks()) {
            rotas_atomicas++;
        }
    }
    printf("sin proteger: %u, con ATOMIC_BLOCK: %u\n", rotas, rotas_atomicas);  // => sin proteger: 3, con ATOMIC_BLOCK: 0
    printf("leyó %u cuando valía %u\n", ejemplo, real);  // => leyó 18431 cuando valía 18176
}
```

Tres lecturas imposibles en unos dos millones de ciclos; ninguna con el bloque atómico. 18431 es 0x47FF y 18176 es 0x4700: leyó el byte bajo cuando el contador valía 0x46FF, la interrupción lo pasó a 0x4700 y leyó el alto nuevo. Un error de 255, muy de vez en cuando: el fallo que en la mesa aparece «a veces».

`ATOMIC_RESTORESTATE` guarda `SREG`, hace `cli` y lo restaura al salir del bloque, así que vale aunque ya estuvieran paradas; la interrupción que llegue mientras tanto espera en su bandera. Lo mismo para **escribir** una variable de varios bytes que lee la rutina, y para toda lectura-modificación-escritura compartida (un `++` sobre un `uint8_t` son tres instrucciones). Es la condición de carrera de *Sistemas operativos* (capítulo 13), en miniatura.

## Qué no hacer dentro de una rutina

Mientras una rutina se ejecuta, las demás esperan, y una bandera recuerda **un** suceso, no cuántos. Si la rutina dura más que el intervalo entre sucesos, se pierden: en el simulador, una rutina de INT0 con un `_delay_ms(2)` contó 4 de 6 pulsos separados 1 ms. Reglas:

- **Corta**: anota lo que pasó (un contador, una marca de tiempo, un byte en un búfer) y sal; el trabajo largo, en el bucle principal.
- **Sin esperas** ni bucles que esperen a otro periférico.
- **Sin `printf`**: a 9600 baudios, 1 ms por carácter, y no es reentrante.
- **Pocas llamadas opacas**: cada una cuesta el prólogo grande.

## El rebote en una interrupción

Un pulsador rebota durante milisegundos (capítulo 18 de *Circuitos*), y una interrupción, que reacciona en microsegundos, ve **cada** rebote. Con una pulsación que rebota tres veces al apretar y una al soltar (la entrada del programa de abajo), el contador de INT0 del principio del capítulo marca 4 en el simulador. Remedios: filtrar en hardware (RC y Schmitt, capítulo 6) o ignorar los flancos un tiempo. Por software, lo más sencillo: la rutina se **deshabilita a sí misma** y avisa; el bucle cuenta, espera a que pase el rebote, a que suelten y al rebote de la suelta, borra la bandera y la rehabilita:

```avr
// entrada: PD2 = 1; PD2 = 0 @ 5 ms; PD2 = 1 @ 5,1 ms; PD2 = 0 @ 5,3 ms; PD2 = 1 @ 5,4 ms; PD2 = 0 @ 5,6 ms
// entrada: PD2 = 1 @ 60 ms; PD2 = 0 @ 60,2 ms; PD2 = 1 @ 60,3 ms
#include "uart.h"
#include <avr/interrupt.h>
#include <util/delay.h>

volatile uint8_t aviso;

ISR(INT0_vect) {
    EIMSK &= ~_BV(INT0);             // sorda hasta que el bucle diga
    aviso = 1;
}

int main(void) {
    uart_iniciar();
    PORTD |= _BV(PD2);
    EICRA = _BV(ISC01);
    EIMSK = _BV(INT0);
    sei();
    uint8_t pulsaciones = 0;
    for (uint8_t ms = 0; ms < 100; ms++) {
        if (aviso) {
            aviso = 0;
            pulsaciones++;
            _delay_ms(20);                  // deja pasar el rebote al pulsar
            while (!(PIND & _BV(PD2))) {}  // espera a que lo suelten
            _delay_ms(20);                  // y el rebote al soltar
            EIFR = _BV(INTF0);              // olvida los flancos del rebote
            EIMSK |= _BV(INT0);
        }
        _delay_ms(1);
    }
    printf("%u pulsaciones\n", pulsaciones);  // => 1 pulsaciones
}
```

Sin el primer `_delay_ms(20)` cuenta dos (mi primera versión): el bucle llega durante un rebote, ve el pin a 1 y cree que ya lo han soltado. Sin `EIFR = _BV(INTF0)`, la bandera de los rebotes dispararía la rutina nada más rehabilitarla. Estas esperas bloquean el programa; en el capítulo 24 lo harás sin bloquear, con un *tick* y la máquina de estados del capítulo 5.

## En la mesa

Monta un pulsador entre PD2 (D2) y masa, sin resistencia: el *pull-up* interno (de 20 a 50 kΩ, tabla 30-1 de la hoja de datos) lo mantiene alto. Graba un programa que cuente flancos de bajada con INT0 y que el bucle principal imprima el contador cuando cambie:

![Esquema de la práctica. La patilla PD2 (D2) del ATmega328P va por un pulsador a masa; en su nudo, el pull-up interno R_pu, de 20 a 50 kΩ, la une a +5 V dentro del chip. La patilla PD1 (TXD) va al adaptador USB-serie y este al PC.](figures/13-int0-button-serial.svg "Un pulsador en INT0 y la UART hacia el PC")

Pulsa diez veces mirando el terminal serie (capítulo 10). Con el programa ingenuo lo esperado **no** es 10: saltos de 1, 2 o más por pulsación, según el pulsador (eso el simulador no lo sabe). Con antirrebote, diez y diez. El analizador lógico (capítulo 19) a 1 MHz o más te enseña los rebotes.

## Avería

Un contador de piezas: un sensor óptico da un pulso bajo de 1 ms por pieza en PD2, la rutina de INT0 hace `piezas++` sobre un `volatile uint16_t`, y el bucle principal, cada segundo, copia `uint16_t copia = piezas;`, lo imprime y enciende un LED en PB5 (D13) si `copia >= 1000`. Casi siempre funciona. Pero con la cinta a unas 200 piezas por segundo, de vez en cuando el LED de «caja llena» se enciende con unas 750 piezas, y el registro muestra saltos como 767, 1023, 769.

<details class="ej" markdown="1">
<summary>¿Qué pasa y cómo se arregla?</summary>

Es la lectura no atómica de 16 bits. 767 es 0x02FF y el siguiente, 0x0300. Si la interrupción llega entre la lectura del byte bajo (0xFF, viejo) y la del alto (0x03, nuevo), `copia` vale 0x03FF = **1023**. Solo puede pasar cuando el byte bajo da la vuelta, una vez cada 256 piezas, y si el pulso cae en una ventana de un par de ciclos: por eso es raro. El arreglo es copiar la variable dentro de un `ATOMIC_BLOCK(ATOMIC_RESTORESTATE)`. `volatile` obliga a leer de memoria, no a leer de una vez.
</details>

## Resumen

- La **bandera** recuerda el suceso; con su habilitación y el **bit I**, la CPU guarda el PC, pone I a 0 y salta al **vector**; `reti` vuelve. La prioridad es el orden de la tabla.
- Coste (hoja de datos, 7.7.1): 4 ciclos de entrada, 3 del `jmp`, 4 del `reti`, más prólogo y epílogo. simavr no cobra los 4 de entrada.
- **INT0 (PD2) e INT1 (PD3)**: flanco o nivel, con EICRA, EIMSK y EIFR. **PCINT**: cualquier pin, un vector por puerto, solo «ha cambiado».
- Variable compartida con una ISR: **`volatile`**; y si tiene más de un byte o se modifica, accesos en un **`ATOMIC_BLOCK`**.
- Rutinas cortas: sin esperas, sin `printf`. Una bandera cuenta hasta uno.
- Un pulsador en una interrupción rebota: filtra en hardware o ignora los flancos un tiempo, y borra la bandera antes de rehabilitar.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una rutina tarda 40 ciclos en total. ¿Cuántas interrupciones por segundo podría atender el chip a 16 MHz como máximo teórico? ¿Por qué en la práctica son muchas menos?</summary>

16 000 000 / 40 = **400 000 por segundo**, una cada 2,5 µs. Pero eso dejaría al programa una sola instrucción entre interrupciones (la que garantiza la hoja de datos tras cada `reti`). Además, otras rutinas y las secciones con `cli` retrasan la respuesta, y si un suceso llega antes de atender el anterior, la bandera solo recuerda uno. El intervalo mínimo entre sucesos debe ser varias veces la rutina más larga más el bloque atómico más largo.
</details>

<details class="ej" markdown="1">
<summary>2. Quieres que INT0 dispare con el flanco de subida e INT1 con cualquier cambio. ¿Qué valor escribes en <code>EICRA</code>? ¿Y si luego activas las dos con <code>EIMSK</code> y hay flancos viejos en las banderas?</summary>

INT0 en subida es ISC01:00 = `11` (bits 1 y 0); INT1 con cualquier cambio, ISC11:10 = `01` (bits 3 y 2): `EICRA = _BV(ISC10) | _BV(ISC01) | _BV(ISC00);`, 0x07. Si INTF0 o INTF1 ya estaban a 1 (al activar el *pull-up*, el pin sube: es un flanco), las rutinas se ejecutarán una vez nada más habilitarlas. Borra antes las banderas escribiendo unos: `EIFR = _BV(INTF0) | _BV(INTF1);`.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas este código generado por una IA para medir el tiempo entre pulsaciones. Encuentra tres fallos.</summary>

```avr
// solo-compilar
#include "uart.h"
#include <avr/interrupt.h>

uint32_t milis;                       // la incrementa otra ISR cada 1 ms
uint32_t ultima;

ISR(INT0_vect) {
    printf("intervalo: %lu ms\n", milis - ultima);
    ultima = milis;
}

int main(void) {
    uart_iniciar();
    EICRA = _BV(ISC01);
    EIMSK = _BV(INT0);
    sei();
    for (;;) {}
}
```

1. **`milis` no es `volatile`**: cualquier bucle del programa principal que la use puede quedarse con una copia en un registro.
2. **`printf` en la ISR**: unos 20 caracteres a 9600 baudios son unos 20 ms con las interrupciones paradas; la rutina del milisegundo pierde casi todos esos ticks y el reloj se atrasa. La ISR guarda el intervalo y avisa; el `printf`, en el bucle.
3. **Sin antirrebote**: cada pulsación dará varios intervalos de 0 o 1 ms. Ignora los flancos que lleguen menos de unos 20 ms después del anterior.

Dentro de esta ISR, leer `milis` (32 bits) es seguro porque nada la interrumpe; desde el programa principal, necesita `ATOMIC_BLOCK`.
</details>
