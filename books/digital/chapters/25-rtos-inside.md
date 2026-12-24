# Un RTOS por dentro

El superbucle del capítulo 24 funciona mientras cada tarea devuelva el control enseguida. El día que una tiene que hacer algo largo que no se puede trocear (60 caracteres a 9600 baudios son 60 ms), las demás esperan y el LED que debía parpadear se queda quieto. Un **sistema operativo de tiempo real** (*RTOS*) lo resuelve quitándole la CPU a una tarea aunque no quiera, como el planificador de Linux (capítulo 6 de *Sistemas operativos*), pero en 2 KB de RAM.

Aquí construyes el corazón de un RTOS para el ATmega328P, con el **cambio de contexto** en ensamblador comprobado en el simulador: qué es el contexto de una tarea, cuánto cuesta cambiarlo, por qué dos tareas que imprimen a la vez mezclan sus letras y qué es la **inversión de prioridades** que reiniciaba la Mars Pathfinder. En el capítulo 27 lo completarás tú.

## Cuándo no basta el superbucle

El superbucle es **cooperativo**: cada tarea hace un poco y vuelve, y el reparto funciona porque todas colaboran. Falla con tareas largas que no se pueden partir (una función de biblioteca de 30 ms), con **plazos** (la lectura de cada 10 ms no puede esperar a que otra acabe) y con el código que se escribe mejor lineal («espera la línea, procésala, responde»).

Un núcleo **expropiativo** usa una interrupción periódica, el ***tick***, para sacar a la tarea en curso y meter otra. La tarea no se entera: al volver, sus registros están como los dejó. El precio: una pila por tarea, ciclos en cada cambio y carreras entre tareas (capítulos 13–15 de *Sistemas operativos*). Antes de meter un RTOS, pregúntate si un superbucle bien hecho no basta: casi siempre basta.

## El contexto de una tarea en un AVR

Para parar una tarea y reanudarla como si nada hay que guardar lo que la CPU sabe de ella (capítulo 9; hoja de datos, sección 7): los **32 registros** (en el convenio de avr-gcc, r18–r27 y r30–r31 los machaca cualquier función, r2–r17 y r28–r29 se conservan, r0 es temporal y **r1 vale siempre 0**), **SREG** con sus indicadores y el bit I (sección 7.3.1: si el *tick* cae entre un `cp` y su `brne`, Z tiene que seguir ahí), el **PC** y el **puntero de pila** SPH:SPL (sección 7.5).

La idea que hace funcionar un RTOS: guardar registros, SREG y PC (35 bytes) **en la pila de la propia tarea** y apuntar solo su SP. Cambiar de tarea es cambiar SP. Cada tarea necesita su pila, y una que llama a `printf` gasta unos 90 bytes (lo medirás en «En la mesa»): ocho pilas de 160 bytes son 1296 de los 2048 de SRAM (sección 8.3). En un AVR, un RTOS es para pocas tareas.

## La pila inicial de una tarea

Una tarea nueva no ha corrido nunca, pero el núcleo la reanuda igual que a las demás. El truco es **fabricarle una pila como si la hubieran interrumpido en la primera instrucción de su función**:

![Mapa de la pila inicial de una tarea, con las direcciones altas arriba (la pila crece hacia abajo). pila[159] guarda el byte bajo del PC y pila[158] el byte alto: es lo que deja una interrupción, y reti salta con él a la función de la tarea. pila[157] guarda r0; pila[156], SREG = 0x80, con I = 1 para que la tarea arranque con interrupciones; de pila[155] a pila[125], los 31 registros r1 a r31, a 0. pila[124] está vacía: es el primer hueco libre, al que apunta el sp de la tarea. De pila[123] a pila[0] hay relleno 0xA5, para medir cuánta pila se usa.](figures/25-initial-task-stack.svg "La pila de una tarea nueva, como si la hubiera interrumpido el tick")

`PUSH` escribe y luego decrementa SP (tabla 7-1), así que SP apunta al primer hueco libre. Un puntero a función en avr-gcc ya es una dirección en palabras de flash, como el PC. (En el ATmega2560 el PC es de 3 bytes y el marco cambia.)

## El cambio de contexto, instrucción a instrucción

Los programas imprimen con el `uart.h` del capítulo 10:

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

Y estas dos macros son todo el truco (`.irp`, del ensamblador de GNU, repite la línea para cada número):

```avr
// archivo: contexto.h
// Guardar y restaurar el contexto completo de una tarea en su propia pila.
#ifndef CONTEXTO_H
#define CONTEXTO_H

#define GUARDAR_CONTEXTO()                                       \
    __asm__ volatile(                                            \
        "push r0\n"                                              \
        "in   r0, __SREG__\n"                                    \
        "cli\n"                                                  \
        "push r0\n"               /* SREG */                     \
        "push r1\n"                                              \
        "clr  r1\n"                                              \
        ".irp n,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31\n" \
        "push r\\n\n"             /* r2 ... r31 */               \
        ".endr\n"                                                \
        "lds  r26, actual\n"      /* X = actual */               \
        "lds  r27, actual+1\n"                                   \
        "in   r0, __SP_L__\n"     /* actual->sp = SP */          \
        "st   x+, r0\n"                                          \
        "in   r0, __SP_H__\n"                                    \
        "st   x, r0\n")

#define RESTAURAR_CONTEXTO()                                     \
    __asm__ volatile(                                            \
        "lds  r26, actual\n"      /* X = actual (la nueva) */    \
        "lds  r27, actual+1\n"                                   \
        "ld   r28, x+\n"          /* SP = actual->sp */          \
        "out  __SP_L__, r28\n"                                   \
        "ld   r29, x\n"                                          \
        "out  __SP_H__, r29\n"                                   \
        ".irp n,31,30,29,28,27,26,25,24,23,22,21,20,19,18,17,16,15,14,13,12,11,10,9,8,7,6,5,4,3,2\n" \
        "pop  r\\n\n"             /* r31 ... r2 */               \
        ".endr\n"                                                \
        "pop  r1\n"                                              \
        "pop  r0\n"                                              \
        "out  __SREG__, r0\n"                                    \
        "pop  r0\n"                                              \
        "reti\n")                 /* al PC guardado, con I = 1 */
#endif
```

**Guardar**: r0 primero, porque hace falta para leer SREG; luego SREG con el bit I como estaba. El `cli` sirve cuando se llega desde `ceder()`, con interrupciones activas; en la ISR el hardware ya borró I (sección 7.7). Después r1, que se pone a 0 para el C que viene, y r2–r31. Por último SP se copia en `actual->sp`: `sp` es el primer campo de la estructura, así que se escribe en su dirección tal cual.

**Restaurar** es el espejo: SP = `actual->sp`, que ahora es **otra** tarea; r31 … r2, r1, SREG y r0; y `reti`, que saca el PC de la pila nueva y pone I a 1 (sección 7.7.1). Si los `pop` no van en el orden inverso exacto, cada registro recibe el valor de otro y la tarea muere enseguida. El `portSAVE_CONTEXT()` del port de FreeRTOS para el ATmega323 (`portable/GCC/ATMega323/port.c`) son estas mismas instrucciones en el mismo orden.

## El núcleo

El resto va en C en `nucleo.h`: la tabla de tareas, la pila inicial, la ISR del Timer1 (CTC a 1 kHz, capítulo 14) y `ceder()`, que hace lo mismo llamado a propósito. Ambas son `naked`, sin prólogo ni epílogo (capítulo 13): las macros guardan todo.

```avr
// archivo: nucleo.h
// Un núcleo expropiativo mínimo: tareas por turnos con un tick de 1 ms (Timer1).
#ifndef NUCLEO_H
#define NUCLEO_H
#include <avr/interrupt.h>
#include <util/atomic.h>
#include "contexto.h"

#define MAX_TAREAS 3
#define PILA 160
#define CANARIO 0xA5

typedef struct {
    uint8_t *sp;              // primer campo: contexto.h lo lee sin desplazamiento
    uint8_t pila[PILA];
} tarea_t;

static tarea_t tareas[MAX_TAREAS];
static uint8_t n_tareas, indice;
tarea_t *volatile actual;     // sin static: el ensamblador lo nombra
static volatile uint16_t ticks;

static inline void tarea_crear(void (*funcion)(void)) {
    tarea_t *t = &tareas[n_tareas++];
    for (uint8_t i = 0; i < PILA; i++) {
        t->pila[i] = CANARIO;               // relleno para medir el uso
    }
    uint8_t *p = &t->pila[PILA - 1];
    uint16_t pc = (uint16_t)funcion;        // dirección en palabras de flash
    *p-- = pc & 0xFF;                       // el PC, como lo deja una interrupción
    *p-- = pc >> 8;
    *p-- = 0;                               // r0
    *p-- = _BV(SREG_I);                     // SREG: interrupciones activas
    for (uint8_t r = 1; r <= 31; r++) {
        *p-- = 0;                           // r1..r31 (r1 tiene que valer 0)
    }
    t->sp = p;                              // SP: el primer hueco libre
}

void cambiar_tarea(void) {    // por turnos
    if (++indice == n_tareas) {
        indice = 0;
    }
    actual = &tareas[indice];
}

void tick(void) {
    ticks++;
    cambiar_tarea();
}

ISR(TIMER1_COMPA_vect, ISR_NAKED) {
    GUARDAR_CONTEXTO();
    __asm__ volatile("call tick");
    RESTAURAR_CONTEXTO();
}

__attribute__((naked, noinline)) void ceder(void) {
    GUARDAR_CONTEXTO();
    __asm__ volatile("call cambiar_tarea");
    RESTAURAR_CONTEXTO();
}

__attribute__((noreturn)) static inline void arrancar(void) {
    TCCR1B = _BV(WGM12) | _BV(CS11) | _BV(CS10);  // CTC, preescalador 64
    OCR1A = 249;                                   // 16 MHz / 64 / 250 = 1 kHz
    TIMSK1 = _BV(OCIE1A);
    actual = &tareas[0];
    RESTAURAR_CONTEXTO();
    __builtin_unreachable();
}

static inline uint16_t ahora(void) {
    uint16_t t;
    ATOMIC_BLOCK(ATOMIC_RESTORESTATE) {
        t = ticks;                          // 16 bits: dos lecturas (capítulo 13)
    }
    return t;
}

typedef volatile uint8_t mutex_t;           // 0 libre, 1 ocupado

static inline void tomar(mutex_t *m) {
    for (;;) {
        cli();                              // mirar y marcar sin que se cuele el tick
        if (!*m) {
            *m = 1;
            sei();
            return;
        }
        sei();
        ceder();                            // ocupado: que avance quien lo tiene
    }
}

static inline void soltar(mutex_t *m) {
    *m = 0;
}

static inline uint16_t pila_libre(const tarea_t *t) {
    uint16_t n = 0;
    while (n < PILA && t->pila[n] == CANARIO) {
        n++;
    }
    return n;
}
#endif
```

`ceder()` se llama con `call`, que deja la dirección de retorno donde una interrupción dejaría el PC: el marco es idéntico, y una tarea que cedió se puede reanudar desde el *tick* y al revés. Como las dos acaban en `reti`, la tarea vuelve siempre con interrupciones; por eso no se puede ceder dentro de una sección crítica. `arrancar()` carga la primera tarea y salta: `main` no vuelve a ejecutarse.

## Dos tareas que no ceden nunca

Dos bucles infinitos que jamás llaman a `ceder()`. Cada tarea apunta su letra cuando nota que le ha tocado; la B, a los 20 *ticks*, imprime el orden y para el chip (`cli` y `sleep`: duerme para siempre, y el simulador da el programa por terminado):

```avr
#include "uart.h"
#include "nucleo.h"
#include <avr/sleep.h>

static volatile uint32_t vueltas_a, vueltas_b;
static volatile char orden[11];
static volatile uint8_t n_orden;

static void anotar(char quien) {          // apunta un cambio de turno
    if (n_orden < 10 && (n_orden == 0 || orden[n_orden - 1] != quien)) {
        orden[n_orden++] = quien;
    }
}

static void tarea_a(void) {
    for (;;) {                            // nunca cede: la echan
        anotar('A');
        vueltas_a++;
    }
}

static void tarea_b(void) {
    for (;;) {
        anotar('B');
        vueltas_b++;
        if (ahora() >= 20) {
            cli();
            printf("%s\n", (const char *)orden);  // => ABABABABAB
            printf("%d\n", vueltas_a > 1000 && vueltas_b > 1000);  // => 1
            sleep_enable();
            sleep_cpu();                  // con cli: duerme para siempre
        }
    }
}

int main(void) {
    uart_iniciar();
    tarea_crear(tarea_a);
    tarea_crear(tarea_b);
    arrancar();
}
```

Se alternan cada milisegundo sin saberlo. ¿Cuánto cuesta cada cambio? El simulador cuenta ciclos exactos: una tarea única lee sin parar el Timer0 sin preescalador (1 por ciclo) y apunta el hueco entre dos lecturas. El *tick* la saca y la vuelve a meter, así que el hueco mayor es una vuelta más un *tick*:

```avr
#include "uart.h"
#include "nucleo.h"
#include <avr/sleep.h>

static void medir(void) {                 // la única tarea: el tick la saca y la vuelve a meter
    uint8_t antes = TCNT0, normal = 255, peor = 0;
    while (ahora() < 50) {
        uint8_t hueco = TCNT0 - antes;    // ciclos desde la lectura anterior
        antes += hueco;
        if (hueco < normal) normal = hueco;
        if (hueco > peor) peor = hueco;
    }
    printf("%u %u\n", normal, peor);      // => 14 233
    cli();
    sleep_enable();
    sleep_cpu();
}

int main(void) {
    uart_iniciar();
    TCCR0B = _BV(CS00);                   // Timer0 sin preescalador: cuenta ciclos
    tarea_crear(medir);
    arrancar();
}
```

El *tick* cuesta 233 − 14 = 219 ciclos, unos 14 µs: el 1,4 % de la CPU a 1 kHz. Con la tabla de instrucciones de la hoja de datos (`push` y `pop`, 2 ciclos; `in` y `out`, 1):

```python
guardar = 33 * 2 + 3 + 1 + 1 + 2 * 2 + 2 * 2      # 33 push, 3 in, cli, clr, 2 lds, 2 st
restaurar = 2 * 2 + 2 * 2 + 2 + 33 * 2 + 1        # 2 lds, 2 ld, 2 out, 33 pop, out
print(guardar, restaurar, 4 + 3 + 4)  # => 79 77 11
```

Los 11 son la respuesta a la interrupción, el `jmp` del vector y el `reti` (sección 7.7.1); unos 40 más, el C de `tick` y `cambiar_tarea`, y el resto, latencia (la tarea medidora pasa parte de cada vuelta con las interrupciones desactivadas en `ahora()`). Un *tick* de 10 kHz costaría el 14 %: por eso los RTOS usan *ticks* de 1 a 10 ms.

## Estados y prioridades

Este núcleo es **por turnos** y todas sus tareas están siempre listas. Un RTOS de verdad da a cada tarea un **estado** (en ejecución, lista, *bloqueada* esperando un tiempo, un mutex o un dato) y una **prioridad**: corre la lista de mayor prioridad, por turnos solo entre iguales, como `SCHED_FIFO`/`SCHED_RR` en Linux. Una tarea alta que no se bloquea mata de hambre a las de abajo, y cuando ninguna está lista corre la **tarea inactiva**, que puede dormir el chip (capítulo 26). Aquí, esperar es dar vueltas llamando a `ceder()`; el estado bloqueado lo añadirás en el capítulo 27.

## Compartir: mutex y semáforos

Dos tareas imprimen una línea cada una. Sin protección (el programa siguiente sin `tomar` ni `soltar`), esto sale en el simulador:

```text
lya  atahroera aA  ltiae nte alrae UaA RBT ,p asrai ne llmae zsocllaa
r letras
```

El *tick* llega en mitad de un `printf` y la otra tarea mete sus caracteres. La UART necesita un **mutex**: una marca que solo una tarea puede tener a la vez. Tomarlo es mirar si está libre y marcarlo sin que el *tick* se cuele en medio (el `cli`); si está ocupado, se cede:

```avr
#include "uart.h"
#include "nucleo.h"
#include <avr/sleep.h>

static mutex_t uart_libre;
static volatile uint8_t terminadas;

static void terminar(void) {
    uint8_t orden;
    ATOMIC_BLOCK(ATOMIC_FORCEON) {
        orden = ++terminadas;             // ++ son tres instrucciones: protegido
    }
    while (orden == 1) {
        ceder();                          // la primera en acabar espera a la otra
    }
    cli();
    sleep_enable();
    sleep_cpu();
}

static void tarea_a(void) {
    tomar(&uart_libre);
    printf("la tarea A tiene la UART para ella sola\n");  // => la tarea A tiene la UART para ella sola
    soltar(&uart_libre);
    terminar();
}

static void tarea_b(void) {
    tomar(&uart_libre);
    printf("y ahora la tarea B, sin mezclar letras\n");  // => y ahora la tarea B, sin mezclar letras
    soltar(&uart_libre);
    terminar();
}

int main(void) {
    uart_iniciar();
    tarea_crear(tarea_a);
    tarea_crear(tarea_b);
    arrancar();
}
```

Un mutex da exclusión, no orden: si A volviera a pedirlo justo al soltarlo, lo recuperaría antes de que B entrara. Y `++terminadas` son tres instrucciones (`lds`, `subi`, `sts`): un *tick* en medio pierde una cuenta. Lo que tocan dos tareas necesita la misma protección que lo compartido con una ISR (capítulo 13).

Un **semáforo** es un contador: tomar lo decrementa (o bloquea en 0), dar lo incrementa. Sirve para contar recursos y para **avisar** (una ISR lo da al llegar un byte y la tarea que esperaba despierta). El mutex, en cambio, tiene **dueño**, y eso permite la herencia de prioridad.

## La inversión de prioridades

En julio de 1997, pocos días después de aterrizar, la Mars Pathfinder empezó a reiniciarse. Glenn Reeves, responsable de su software de vuelo en JPL, lo contó en un correo del 15 de diciembre de 1997, en respuesta al artículo «What really happened on Mars?» que circulaba entonces. Bajo VxWorks, una tarea baja (ASI/MET, meteorología) tenía tomado el semáforo de exclusión del mecanismo de comunicación entre tareas; la de distribución del bus (`bc_dist`, alta) se bloqueaba esperándolo, y tareas **medias** que no lo usaban expulsaban a la baja, que no podía soltarlo. La tarea `bc_sched` veía que `bc_dist` no había terminado su ciclo, declaraba un error y el ordenador se reiniciaba. Lo reprodujeron en tierra con las trazas de VxWorks. El semáforo se había creado sin **herencia de prioridad** (la dueña hereda la prioridad de la más alta que la espera, y las medias ya no la expulsan); cambiando una variable global para activarla y subiendo el parche, los reinicios desaparecieron.

Simulado, un carácter por *tick*: L toma el mutex en el *tick* 1 y lo retiene 4; H llega en el 2 y lo pide; M llega en el 3 y calcula 10 sin tocarlo:

```python
def simular(herencia):
    # Prioridad, tick de llegada y pasos: "c" calcula, "m" trabaja con el mutex.
    tareas = {"L": [1, 0, list("cmmmm")], "H": [3, 2, list("mc")], "M": [2, 3, list("c" * 10)]}
    dueno, linea, t = None, "", 0

    def espera(n):  # su siguiente paso necesita el mutex y lo tiene otra
        return tareas[n][2][:1] == ["m"] and dueno not in (None, n)

    def prioridad(n):
        if herencia and n == dueno:  # hereda la mayor de las que la esperan
            return max(tareas[b][0] for b in activas if b == n or espera(b))
        return tareas[n][0]

    while any(p for _, _, p in tareas.values()):
        activas = [n for n, (_, llega, p) in tareas.items() if llega <= t and p]
        n = max((n for n in activas if not espera(n)), key=prioridad)
        pasos = tareas[n][2]
        if pasos.pop(0) == "m":  # lo toma, o lo suelta tras su último paso "m"
            dueno = n if pasos[:1] == ["m"] else None
        linea += n
        t += 1
    return linea

print(simular(herencia=False))  # => LLLMMMMMMMMMMLLHH
print(simular(herencia=True))  # => LLLLLHHMMMMMMMMMM
```

Sin herencia, H termina en el *tick* 17: ha esperado las diez vueltas de M, menos importante y ajena a su mutex. Con herencia termina en el 7: su espera depende solo de lo que L retiene el mutex, que es acotado.

## FreeRTOS, el de verdad

FreeRTOS es un RTOS completo con licencia MIT (al escribir esto, el kernel va por la 11.3.3): prioridades y estado bloqueado, **colas** (también desde ISR), semáforos, **mutex con herencia de prioridad**, temporizadores software y **comprobación de desbordamiento de pila** (`configCHECK_FOR_STACK_OVERFLOW`, que puede mirar si el fondo de la pila conserva su relleno, como `pila_libre`).

Para AVR, el repositorio FreeRTOS-Kernel tiene el port clásico `GCC/ATMega323` (para el ATmega328P hay que adaptar registros, como `TIMSK` → `TIMSK1`), uno genérico en `ThirdParty/GCC/ATmega` que puede usar el *watchdog* como *tick*, y ports para megaAVR 0 y AVR Dx; para el Arduino Uno hay una biblioteca de la comunidad (Arduino_FreeRTOS_Library). Con 2 KB caben pocas tareas: FreeRTOS brilla en los Cortex-M del capítulo 28.

## En la mesa

El LED de PB5 (D13; vale el de la placa) y el monitor serie a 9600 baudios. Una tarea conmuta el LED cada 250 ms y otra informa tres veces, una por segundo, las dos como código lineal. `esperar_hasta` cede hasta un instante absoluto, para que lo que tarda el `printf` no se acumule (capítulo 24); la tarea de la UART va desfasada para no despertar en el mismo *tick* que la del LED:

```avr
#include "uart.h"
#include "nucleo.h"
#include <avr/sleep.h>

static volatile uint8_t cambios;

static void esperar_hasta(uint16_t instante) {   // cede el turno hasta ese tick
    while ((int16_t)(ahora() - instante) < 0) {  // resta con signo: capítulo 24
        ceder();
    }
}

static void tarea_led(void) {
    DDRB |= _BV(PB5);
    uint16_t siguiente = ahora();
    for (;;) {
        PINB = _BV(PB5);                  // escribir en PINB conmuta el pin (capítulo 12)
        cambios++;
        siguiente += 250;
        esperar_hasta(siguiente);
    }
}

static void informar(uint16_t instante) {   // imprime una línea en ese instante
    esperar_hasta(instante);
    printf("t=%u ms, LED: %u cambios, pila libre: %u\n",
           ahora(), cambios, pila_libre(&tareas[1]));
}

static void tarea_uart(void) {            // desfasada: no despierta con el LED
    informar(600);   // => t=600 ms, LED: 3 cambios, pila libre: 113
    informar(1600);  // => t=1600 ms, LED: 7 cambios, pila libre: 68
    informar(2600);  // => t=2600 ms, LED: 11 cambios, pila libre: 68
    cli();
    sleep_enable();
    sleep_cpu();
}

int main(void) {
    uart_iniciar();
    tarea_crear(tarea_led);
    tarea_crear(tarea_uart);
    arrancar();
}
```

En tu placa verás el LED medio segundo encendido y medio apagado y una línea por segundo, con la precisión del oscilador de la placa (capítulo 4). La pila libre baja de 113 a 68 bytes tras el primer `printf` (160 − 68 = 92 usados): mídela cuando cada tarea haya pasado por su camino más hondo.

## Avería

Añades a la tarea de la UART un búfer `char texto[76]` para formatear con `snprintf`. Al grabarlo no sale nada por la UART y el LED tampoco parpadea, aunque su tarea no se ha tocado.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Que falle una tarea que no has tocado apunta a la memoria compartida: **la pila de la UART se ha desbordado**. Crece hacia abajo, pasa de `pila[0]` y pisa su `sp` y el final de la pila de la tarea 0, donde está guardado el contexto del LED; al reanudarla, `reti` salta a una dirección basura. Midiéndolo con 56 bytes:

```avr
#include "uart.h"
#include "nucleo.h"
#include <avr/sleep.h>

static void tarea_led(void) {
    for (;;) {
        ceder();
    }
}

static void vuelta(uint8_t n) {           // imprime una línea
    char texto[56];                       // con 76 bytes, el simulador se cuelga
    snprintf(texto, sizeof texto, "vuelta %u", n);
    printf("%s, pila libre: %u\n", texto, pila_libre(&tareas[1]));
}

static void tarea_uart(void) {
    vuelta(1);  // => vuelta 1, pila libre: 38
    vuelta(2);  // => vuelta 2, pila libre: 15
    vuelta(3);  // => vuelta 3, pila libre: 15
    cli();
    sleep_enable();
    sleep_cpu();
}

int main(void) {
    uart_iniciar();
    tarea_crear(tarea_led);
    tarea_crear(tarea_uart);
    arrancar();
}
```

Quedan 15. Repitiéndolo en el simulador, con 64 quedan 7, con 72 ninguno y con 76 el simulador informa de que el núcleo se ha colgado.

Arreglos: búfer `static` (si solo lo usa esa tarea), más pila para esa tarea (FreeRTOS deja un tamaño por tarea) o imprimir sin búfer. Y detectarlo antes de que mate a otra: comprobar en cada cambio que el fondo de la pila sigue valiendo `0xA5` (un **canario**). Lo harás en el capítulo 27.
</details>

## Resumen

- Un RTOS **expropiativo** saca a la tarea en curso en cada *tick*; el superbucle es cooperativo y casi siempre basta.
- El **contexto** en el AVR son r0–r31, SREG y el PC: 35 bytes en la pila de la tarea. Cambiar de tarea es cambiar SP.
- Una tarea nueva arranca con una pila **fabricada** como si la hubieran interrumpido en su primera instrucción.
- Guardar y restaurar siguen un orden estricto, como en FreeRTOS. Este *tick* cuesta 219 ciclos, el 1,4 % de la CPU.
- Una tarea con `printf` gasta unos 90 bytes de pila: mídela con un relleno y vigila el fondo con un canario.
- Lo compartido necesita **mutex** (exclusión, con dueño) o **semáforos** (contar y avisar).
- La **inversión de prioridades** se evita con **herencia de prioridad**: a la Mars Pathfinder le faltaba.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Qué pasaría si <code>RESTAURAR_CONTEXTO</code> sacara r1 antes que r31–r2? ¿Y si <code>tarea_crear</code> pusiera SREG a 0?</summary>

r1 recibiría lo guardado como r31, r31 lo de r30, etc.: todo desplazado. r1 dejaría de valer 0 y el C calcularía mal; en cuanto la tarea usara un puntero o volviera de una función, saltaría a cualquier sitio.

Con SREG = 0, el `out SREG` dejaría I a 0, pero el `reti` la vuelve a poner: **en este núcleo** no pasaría nada. En uno que acabara con `ret` (FreeRTOS cambia de contexto en una función llamada desde la ISR), la tarea arrancaría sin interrupciones, el *tick* no llegaría y se quedaría la CPU: por eso FreeRTOS pone `portFLAGS_INT_ENABLED` (0x80) en la pila inicial.
</details>

<details class="ej" markdown="1">
<summary>2. Añade al programa de «En la mesa» una tarea que imprima «hola» cada 700 ms. ¿Qué tienes que proteger?</summary>

`MAX_TAREAS` ya es 3: basta con `tarea_crear` y una función con su `siguiente` y su `esperar_hasta`. Pero ahora **dos tareas imprimen**: a los 5600 ms despiertan en el mismo *tick*, y basta con que una empiece mientras la otra aún envía su línea (unos 45 ms) para mezclarlas. Declara `static mutex_t uart_libre;` y envuelve cada `printf` con `tomar` y `soltar`.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas un firmware con FreeRTOS generado con ayuda de una IA: una tarea alta lee un sensor I2C cada 5 ms, una media gestiona la pantalla y una baja guarda datos en una EEPROM del mismo bus, protegido con un semáforo binario. A veces se pierden lecturas. ¿Qué miras?</summary>

Es la receta de la Pathfinder: recurso compartido entre una alta y una baja, y una media que expulsa a la baja mientras lo retiene. Un **semáforo binario** no tiene dueño y no recibe herencia de prioridad; un **mutex** (`xSemaphoreCreateMutex`) sí: primer cambio. Después, que la baja no espere el tiempo de escritura de la EEPROM (capítulo 22) **con el mutex tomado**. Y que la alta lo pida con un tiempo de espera finito (`xSemaphoreTake(m, pdMS_TO_TICKS(2))`) y cuente los fallos: mejor saber que se perdió una lectura que bloquearse sin límite.
</details>
