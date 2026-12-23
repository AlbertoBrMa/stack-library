# Arquitectura del firmware

El firmware de verdad hace muchas cosas a la vez, como la estación del capítulo 23: refrescar un display, atender la UART, medir cada medio segundo, guardar cada minuto. Sin sistema operativo ni hilos, ¿cómo se reparte un núcleo de 16 MHz sin que nada se quede esperando?

Con la arquitectura más usada en microcontroladores pequeños: el **superbucle** con tareas que nunca bloquean, un *tick* del sistema, colas entre las interrupciones y el bucle, y un planificador cooperativo de veinte líneas. Verás también el fallo que más firmware ha tumbado en producción, el **desbordamiento del contador de tiempo**, reproducido en el PC y en el AVR, y cómo probar la lógica en el PC con el mismo `.c` que se graba en el chip.

## El problema del bucle con esperas

El primer programa que todos escribimos es un bucle con `_delay_ms`. Funciona mientras hace una sola cosa. Este parpadea el LED de PB5 (D13) cada medio segundo y, de paso, cuenta las pulsaciones de un botón en PD2 (D2). El banco de pruebas pulsa el botón entre los 1200 y los 1300 ms (`// entrada:`). Usa el `uart.h` del capítulo 10:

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
// entrada: PD2 = 1; PD2 = 0 @ 1200 ms; PD2 = 1 @ 1300 ms
#include <util/delay.h>
#include "uart.h"

int main(void) {
    uart_iniciar();
    DDRB |= _BV(PB5);
    PORTD |= _BV(PD2);                       // pull-up del pulsador
    uint8_t pulsaciones = 0;
    for (uint8_t i = 0; i < 6; i++) {        // tres segundos
        PINB = _BV(PB5);                     // conmuta el LED
        _delay_ms(500);
        if (!(PIND & _BV(PD2))) {
            pulsaciones++;
        }
    }
    printf("%u\n", pulsaciones);  // => 0
}
```

Cero pulsaciones: el programa mira el botón a los 500, 1000, 1500... ms, y la pulsación cayó entera dentro de una espera. Partir la espera en trocitos sirve hasta que añades una tercera tarea (la UART, que llega cuando quiere). Y `_delay_ms`, además de perder eventos, tira la CPU contando ciclos.

## El superbucle: tareas que nunca esperan

La alternativa: **ninguna tarea espera**. Cada una mira si le toca hacer algo **ahora**, lo hace deprisa y devuelve el control, y el **superbucle** las llama una tras otra, miles de veces por segundo:

```text
  for (;;) {
      tarea_parpadeo();    // ¿han pasado 500 ms desde el último cambio? conmuta
      tarea_pulsador();    // muestrea el botón y avanza su máquina de estados
      tarea_consola();     // ¿hay caracteres en la cola de la UART? procésalos
  }
```

Dos ingredientes lo hacen posible:

- **Un reloj del sistema**: el *tick* de 1 ms del capítulo 14 incrementa un contador, que se lee con `ATOMIC_BLOCK` si tiene más de un byte (capítulo 13). Es la idea del `millis()` de Arduino, que usa el desbordamiento del temporizador 0 (cada 1,024 ms a 16 MHz, con una corrección para no acumular error).
- **Tareas como máquinas de estados** (capítulo 5): «enciende, espera 500 ms, apaga» se convierte en «si estoy encendido y han pasado 500 ms, apaga y apunta la hora». El antirrebote igual: en vez de «espera 20 ms», un estado «dudando desde el instante t».

La regla que lo sostiene es que **cada tarea termine rápido**: en el peor caso, una tarea espera lo que tardan todas las demás en una vuelta. Un `printf` de 30 caracteres a 9600 baudios, con el `uart.h` común, dura unos 31 ms: en un superbucle, eso ya es una tarea lenta.

## Un planificador cooperativo

El patrón «si han pasado N ms desde la última vez» se repite tanto que conviene meterlo en una tabla: un **planificador cooperativo**, porque cada tarea cede el control al terminar y nadie se lo quita (el capítulo 25 hace lo contrario). Tres tareas: parpadeo cada 500 ms, pulsador con antirrebote cada milisegundo y una consola que cuenta las líneas de la UART. El banco pulsa el botón con rebotes y envía dos líneas:

```avr
// archivo: antirrebote.h
#ifndef ANTIRREBOTE_H
#define ANTIRREBOTE_H
#include <stdbool.h>
#include <stdint.h>

typedef struct {
    bool estable;      // nivel aceptado (true = suelto, con pull-up)
    bool candidato;    // último nivel leído
    uint16_t desde;    // instante en que apareció el candidato
} antirrebote_t;

void antirrebote_iniciar(antirrebote_t *a, bool nivel, uint16_t ahora);
// Devuelve true una sola vez por pulsación, cuando el nivel lleva 20 ms estable a 0.
bool antirrebote_actualizar(antirrebote_t *a, bool nivel, uint16_t ahora);
#endif
```

```avr
// archivo: antirrebote.c
#include "antirrebote.h"

void antirrebote_iniciar(antirrebote_t *a, bool nivel, uint16_t ahora) {
    a->estable = a->candidato = nivel;
    a->desde = ahora;
}

bool antirrebote_actualizar(antirrebote_t *a, bool nivel, uint16_t ahora) {
    if (nivel != a->candidato) {                 // cambio: empieza a contar de nuevo
        a->candidato = nivel;
        a->desde = ahora;
        return false;
    }
    if (nivel != a->estable && (uint16_t)(ahora - a->desde) >= 20) {
        a->estable = nivel;
        return !nivel;                           // solo el paso a pulsado es un evento
    }
    return false;
}
```

```avr
// entrada: PD2 = 1; PD2 = 0 @ 1200 ms; PD2 = 1 @ 1202 ms; PD2 = 0 @ 1204 ms; PD2 = 1 @ 1300 ms
// uart-entrada: hola\nadios\n
// con: antirrebote.c
#include <avr/interrupt.h>
#include <util/atomic.h>
#include "uart.h"
#include "antirrebote.h"

static volatile uint16_t milis;
ISR(TIMER0_COMPA_vect) { milis++; }

static uint16_t ahora(void) {
    uint16_t copia;
    ATOMIC_BLOCK(ATOMIC_RESTORESTATE) { copia = milis; }
    return copia;
}

// Cola de un productor (la ISR) y un consumidor (el bucle): cada índice lo escribe uno solo.
static volatile uint8_t rx[16], rx_escr, rx_lect;
ISR(USART_RX_vect) {
    uint8_t sig = (rx_escr + 1) % sizeof rx;
    uint8_t c = UDR0;
    if (sig != rx_lect) {                    // llena: el carácter se pierde
        rx[rx_escr] = c;
        rx_escr = sig;
    }
}

static uint8_t parpadeos, pulsaciones, lineas;
static antirrebote_t boton;

static void parpadeo(void) {
    PINB = _BV(PB5);
    parpadeos++;
}

static void pulsador(void) {
    if (antirrebote_actualizar(&boton, PIND & _BV(PD2), ahora())) {
        pulsaciones++;
    }
}

static void consola(void) {
    while (rx_lect != rx_escr) {
        if (rx[rx_lect] == '\n') {
            lineas++;
        }
        rx_lect = (rx_lect + 1) % sizeof rx;
    }
}

typedef struct {
    uint16_t periodo;
    uint16_t ultimo;
    void (*funcion)(void);
} tarea_t;

static tarea_t tareas[] = {{500, 0, parpadeo}, {1, 0, pulsador}, {1, 0, consola}};

int main(void) {
    uart_iniciar();
    UCSR0B |= _BV(RXCIE0);
    DDRB |= _BV(PB5);
    PORTD |= _BV(PD2);
    TCCR0A = _BV(WGM01);                     // CTC a 1 kHz, como en el capítulo 14
    TCCR0B = _BV(CS01) | _BV(CS00);
    OCR0A = 249;
    TIMSK0 = _BV(OCIE0A);
    antirrebote_iniciar(&boton, true, 0);
    sei();
    while (ahora() < 3000) {
        uint16_t t = ahora();
        for (uint8_t i = 0; i < sizeof tareas / sizeof tareas[0]; i++) {
            if ((uint16_t)(t - tareas[i].ultimo) >= tareas[i].periodo) {
                tareas[i].ultimo = t;
                tareas[i].funcion();
            }
        }
    }
    printf("%u %u %u\n", parpadeos, pulsaciones, lineas);  // => 5 1 2
}
```

Cinco cambios del LED (a los 500, 1000... 2500 ms), **una** pulsación pese a los rebotes (el nivel tiene que estar 20 ms quieto) y las dos líneas recibidas mientras todo lo demás seguía. Fíjate en la cola de la UART: la rutina de servicio solo escribe `rx_escr` y el bucle solo escribe `rx_lect`, ambos de un byte. Leer o escribir un byte es una única instrucción, así que nadie ve un índice a medias y no hace falta desactivar interrupciones. Con índices de 16 bits, o con dos productores, la garantía desaparece.

## El desbordamiento del contador de tiempo

Un contador de milisegundos de N bits **da la vuelta** a 2^N ms. Cuándo depende del tipo:

```python
print(round(2**16 / 1000, 3))           # => 65.536
print(round(2**15 / 1000, 3))           # => 32.768
print(round(2**32 / 1000 / 86400, 2))   # => 49.71
```

Con `uint16_t`, cada 65,5 s; con un `int` de 16 bits (el `int` del AVR, capítulo 11), a los 32,8 s se vuelve negativo; con `uint32_t`, como el `millis()` de Arduino, a los 49,7 días. Que dé la vuelta no es un fallo: la aritmética sin signo de C es **módulo 2^N** (eso sí lo garantiza el estándar, a diferencia del desbordamiento con signo, que es comportamiento indefinido). El fallo es **cómo se compara**. Hay dos formas de preguntar «¿han pasado 500 ms?»:

- `ahora - antes >= intervalo`: la resta sin signo da el tiempo transcurrido aunque `ahora` haya dado la vuelta. **Correcta.**
- `ahora >= antes + intervalo`: si `antes + intervalo` da la vuelta y `ahora` todavía no, se cumple antes de tiempo; con otros tipos, nunca. **Incorrecta.**

En el PC, con `uint32_t` justo antes de la vuelta, y la trampa extra del `uint16_t`:

```c
#include <stdint.h>
#include <stdio.h>

int main(void) {
    uint32_t antes = 4294967000u;             // 296 ms antes de la vuelta
    uint32_t ahora = antes + 100;             // han pasado 100 ms
    printf("%d\n", ahora - antes >= 500);     // => 0
    printf("%d\n", ahora >= antes + 500);     // => 1
    uint16_t a16 = 65000, b16 = 100;          // 636 ms después, ya dio la vuelta
    printf("%d\n", b16 - a16 >= 500);         // => 0
    printf("%d\n", (uint16_t)(b16 - a16) >= 500);  // => 1
}
```

La segunda línea dispara 400 ms antes de tiempo. Las dos últimas son más traicioneras: en el PC, `int` tiene 32 bits, y los `uint16_t` se **promocionan a `int`** antes de restar (capítulo 11): 100 − 65 000 da −64 900, que no es ≥ 500. Hay que volver a convertir el resultado a `uint16_t`. En el AVR, con el mismo código:

```avr
#include "uart.h"

int main(void) {
    uart_iniciar();
    volatile uint16_t a16 = 65000, b16 = 100;
    printf("%d\n", b16 - a16 >= 500);              // => 1
    printf("%d\n", (uint16_t)(b16 - a16) >= 500);  // => 1
}
```

Allí `int` tiene 16 bits y no cabe un `uint16_t` entero, así que la promoción es a `unsigned int` y la resta da la vuelta bien, con o sin conversión. El mismo código, dos resultados: si pruebas en el PC lógica que maneja tiempos de 16 bits, escribe siempre la conversión `(uint16_t)(ahora - antes)`, como hacen el antirrebote y el planificador de este capítulo. Así es correcto en las dos máquinas.

## Capas: la lógica, lejos del hardware

El antirrebote no toca ni un registro: recibe el nivel del pin y la hora y devuelve si hubo pulsación. Por eso se puede probar **en el PC**, con miles de casos y sin grabar nada. El firmware se organiza en capas:

- **Controladores** (*drivers*): lo único que toca registros. `uart.h`, `twi.h`, la lectura del pin.
- **Lógica**: máquinas de estados, filtros, conversiones, protocolos. Solo C estándar y `stdint.h`.
- **Aplicación**: el superbucle que une las dos.

El fichero `antirrebote.c` se compila tal cual para el AVR (lo hizo el planificador, con `// con: antirrebote.c`) y para el PC. Aquí, el mismo fichero con un programa de prueba que simula un botón con rebotes, milisegundo a milisegundo, y que empieza cerca de la vuelta del contador de 16 bits para comprobar también la comparación:

```c
// archivo: antirrebote.h
#ifndef ANTIRREBOTE_H
#define ANTIRREBOTE_H
#include <stdbool.h>
#include <stdint.h>

typedef struct {
    bool estable;      // nivel aceptado (true = suelto, con pull-up)
    bool candidato;    // último nivel leído
    uint16_t desde;    // instante en que apareció el candidato
} antirrebote_t;

void antirrebote_iniciar(antirrebote_t *a, bool nivel, uint16_t ahora);
// Devuelve true una sola vez por pulsación, cuando el nivel lleva 20 ms estable a 0.
bool antirrebote_actualizar(antirrebote_t *a, bool nivel, uint16_t ahora);
#endif
```

```c
// archivo: antirrebote.c
#include "antirrebote.h"

void antirrebote_iniciar(antirrebote_t *a, bool nivel, uint16_t ahora) {
    a->estable = a->candidato = nivel;
    a->desde = ahora;
}

bool antirrebote_actualizar(antirrebote_t *a, bool nivel, uint16_t ahora) {
    if (nivel != a->candidato) {                 // cambio: empieza a contar de nuevo
        a->candidato = nivel;
        a->desde = ahora;
        return false;
    }
    if (nivel != a->estable && (uint16_t)(ahora - a->desde) >= 20) {
        a->estable = nivel;
        return !nivel;                           // solo el paso a pulsado es un evento
    }
    return false;
}
```

```c
// con: antirrebote.c
#include <assert.h>
#include <stdio.h>
#include "antirrebote.h"

// El botón: suelto, rebota al pulsar (ms 10-14), pulsado, rebota al soltar (ms 60-62).
static bool nivel(int ms) {
    if (ms >= 10 && ms < 15) return ms % 2;
    if (ms >= 15 && ms < 60) return false;
    if (ms >= 60 && ms < 63) return ms % 2 == 0;
    return true;
}

int main(void) {
    uint16_t inicio = 65500;                     // la prueba cruza la vuelta del contador
    antirrebote_t a;
    antirrebote_iniciar(&a, true, inicio);
    int eventos = 0, cuando = -1;
    for (int ms = 0; ms < 200; ms++) {
        if (antirrebote_actualizar(&a, nivel(ms), (uint16_t)(inicio + ms))) {
            eventos++;
            cuando = ms;
        }
    }
    assert(eventos == 1);
    printf("%d %d\n", eventos, cuando);  // => 1 34
}
```

Un evento, a los 34 ms: el último rebote fue en el 14 y el nivel estuvo quieto 20 ms. La prueba empieza en 65 500 y cruza la vuelta del contador a mitad de la pulsación; sin la conversión a `uint16_t`, en el PC no saldría ningún evento. Los dos comprobadores del libro usan directorios separados, por eso los ficheros aparecen dos veces (en bloques ```` ```avr ```` para el AVR y ```` ```c ```` para el PC); en tu proyecto son **un solo fichero** en el repositorio, que el `Makefile` compila con `avr-gcc` para el chip y con `gcc` para las pruebas.

## *Asserts* en el firmware

avr-libc trae `assert.h`: un fallo llama a `abort()` (interrupciones desactivadas y un bucle), y si defines `__ASSERT_USE_STDERR` antes de incluirlo, escribe además el mensaje por `stderr`, que puede ser la UART. Muchos proyectos prefieren una macro propia que deje la placa en un estado seguro y reconocible (cargas apagadas, un parpadeo de error) y guarde el fallo en la EEPROM para investigarlo después (con la causa del último reinicio, capítulo 26). Y lo que se sabe al compilar se comprueba al compilar: `_Static_assert(sizeof(registro_t) == 8, "...")`, como en el capítulo 23, no gasta ni un byte.

## En la mesa

Graba el planificador con un pulsador entre PD2 (D2) y masa, con el bucle para siempre y un `printf` del contador cada vez que cambie. En el terminal (capítulo 10) comprueba tres cosas a la vez: el LED cambia cada 500 ms pase lo que pase (con el error del oscilador de tu placa, cristal o resonador según el modelo: el simulador da 500 ms exactos); cada pulsación suma una, aunque el botón sea malo; y lo que escribes se procesa mientras tanto.

Luego rómpelo: un `printf` largo por cada línea recibida y pega en el terminal un texto de varias líneas. El LED titubeará (con el analizador lógico en PB5, verás periodos más largos): «cada tarea termina rápido», incumplida.

## Avería

Un registrador de temperatura con este planificador funciona bien en el banco de pruebas de su autor, pero en el campo **deja de registrar** poco más de un minuto después de encenderlo y no se recupera hasta un reinicio. El resto (la UART, el LED) sigue funcionando. Su autor guarda el siguiente instante de registro así: `uint32_t siguiente = ahora() + 250;` y comprueba `if (ahora() >= siguiente)`, con el `ahora()` de 16 bits de este capítulo. Este programa reproduce lo que pasa, con el contador puesto en marcha a 1,5 s de su vuelta para no simular un minuto entero:

```avr
#include <avr/interrupt.h>
#include <util/atomic.h>
#include "uart.h"

static volatile uint16_t milis = 64000;        // 1,536 s antes de dar la vuelta
static volatile uint16_t transcurrido;
ISR(TIMER0_COMPA_vect) {
    milis++;
    transcurrido++;
}

static uint16_t leer(volatile uint16_t *contador) {
    uint16_t copia;
    ATOMIC_BLOCK(ATOMIC_RESTORESTATE) { copia = *contador; }
    return copia;
}

int main(void) {
    uart_iniciar();
    TCCR0A = _BV(WGM01);
    TCCR0B = _BV(CS01) | _BV(CS00);
    OCR0A = 249;
    TIMSK0 = _BV(OCIE0A);
    sei();
    uint16_t antes = leer(&milis);
    uint32_t siguiente = leer(&milis) + 250UL;
    uint8_t bien = 0, mal = 0;
    while (leer(&transcurrido) < 3000) {
        uint16_t t = leer(&milis);
        if ((uint16_t)(t - antes) >= 250) {    // forma correcta
            antes = t;
            bien++;
        }
        if (t >= siguiente) {                  // la del registrador
            siguiente = t + 250UL;
            mal++;
        }
    }
    printf("%u %u\n", bien, mal);  // => 11 6
}
```

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

`siguiente` es de 32 bits, así que `t + 250UL` no da la vuelta: cuando `t` vale 65 500, `siguiente` pasa a valer 65 750. Pero `t` es de 16 bits y **nunca** llega a 65 750: al llegar a 65 535 vuelve a 0. La condición no se cumple nunca más y el registro se para, exactamente cuando el contador de 16 bits da su primera vuelta: a los **65,5 s** de encender (en un banco donde se reinicia a menudo para cargar firmware, puede no verse nunca). En la simulación, la forma incorrecta dispara 6 veces (de 64 250 a 65 500) y se calla; la correcta sigue: 11 en 3 s.

Con un `millis()` de 32 bits y un `siguiente` de 64 bits (o en coma flotante), el mismo error para el sistema a los **49,7 días**; con los dos del mismo tipo, dispara muchas veces seguidas antes de cada vuelta. El arreglo: guardar el **instante anterior** en el tipo del contador y comparar `(uint16_t)(ahora - antes) >= intervalo`. Si revisas código (de una IA o de un foro) que calcula un instante futuro sumando, desconfía.
</details>

## Resumen

- `_delay_ms` en el bucle principal pierde eventos y tira la CPU. En un superbucle, ninguna tarea espera: mira si le toca, actúa rápido y vuelve.
- Un *tick* de 1 ms y un contador leído atómicamente dan la hora del sistema; cada tarea es una máquina de estados que compara la hora con la de su último cambio.
- Un planificador cooperativo es una tabla de tareas con periodo y último instante. El tiempo de respuesta de cada tarea es la suma de lo que tardan las demás en una vuelta.
- Las colas entre una ISR y el bucle, con un productor y un consumidor e índices de un byte, no necesitan desactivar interrupciones.
- Los contadores sin signo dan la vuelta (65,5 s con 16 bits, 49,7 días con 32 a 1 ms). Compara siempre con `(tipo)(ahora - antes) >= intervalo`, nunca con `ahora >= antes + intervalo`. En el PC, la promoción a `int` de 32 bits rompe la resta de `uint16_t` si no conviertes el resultado.
- Separa controladores, lógica y aplicación: la lógica sin registros se prueba en el PC con el mismo `.c` que va al chip.
- Usa `_Static_assert` para lo que se sabe al compilar y una macro de *assert* que deje la placa en estado seguro para el resto.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. La cola de la UART de este capítulo usa índices <code>uint8_t</code> y no desactiva las interrupciones. ¿Seguiría siendo segura con 300 posiciones e índices <code>uint16_t</code>? ¿Y si dos interrupciones distintas metieran datos en la misma cola?</summary>

Con índices de 16 bits, no: el AVR lee un `uint16_t` en dos instrucciones, y si la interrupción cambia `rx_escr` de 255 a 256 entre una y otra, el bucle puede leer 0 o 511, un índice que nunca existió. Habría que leerlo con `ATOMIC_BLOCK` (capítulo 13). Con dos productores, tampoco en general: los dos leerían el mismo `rx_escr` y escribirían en la misma posición. Si los dos son rutinas de servicio que no se anidan (lo normal en el AVR), no se interrumpen entre sí y funcionaría, pero basta que una habilite interrupciones, o que el segundo productor sea el bucle, para que deje de valer. La garantía es para un productor y un consumidor con índices que se leen de una vez.
</details>

<details class="ej" markdown="1">
<summary>2. Un compañero sube el <i>tick</i> a 0,1 ms para medir con más resolución, con el contador de 32 bits. ¿Cada cuánto da la vuelta ahora? ¿Y si en vez de eso usa el temporizador 1 a F_CPU como contador de microsegundos de 16 bits?</summary>

2^32 × 0,1 ms ≈ 429 497 s, unos 4,97 días: un error de comparación que antes salía a los 49,7 días sale ahora cada 5. Con el temporizador 1 a 16 MHz, 2^16 ciclos son 4,096 ms: da la vuelta 244 veces por segundo, y un intervalo de más de 4 ms no se puede medir con una resta. Se combinan los dos contadores: milisegundos para lo largo, el temporizador para afinar. La resta sigue siendo correcta mientras el intervalo sea menor que el periodo de vuelta.
</details>

<details class="ej" markdown="1">
<summary>3. Te piden revisar este fragmento generado por una IA para un termostato. Encuentra los problemas: <code>ISR(INT0_vect) { _delay_ms(20); if (!(PIND &amp; _BV(PD2))) consigna++; }</code> y, en el bucle, <code>if (millis() &gt; ultima + 1000) { ultima = millis(); medir(); }</code>, con <code>consigna</code> un <code>uint8_t</code> global sin <code>volatile</code>.</summary>

Cuatro. Uno: **una espera dentro de una ISR**: durante 20 ms no se atiende ninguna otra interrupción, ni el *tick* (`millis()` se retrasa) ni la UART (pierde caracteres). El antirrebote va fuera, como máquina de estados, muestreando el pin desde una tarea. Dos: **`consigna` sin `volatile`**: el bucle puede tenerla en un registro y no ver nunca el cambio de la ISR (capítulo 11). Tres: **la comparación por suma**, que dispara de golpe antes de cada vuelta del contador; lo correcto es `millis() - ultima >= 1000`. Cuatro, sutil: **`millis()` se llama dos veces**, así que `ultima` no es el instante comparado y el periodo deriva; guarda el valor en una variable.
</details>
