# Proyecto: un planificador mínimo

En el capítulo 25 viste el corazón de un RTOS: un cambio de contexto en ensamblador que alterna tareas fijas en cada *tick*. Ahora vas a escribir un planificador de verdad, pequeño pero con las piezas de FreeRTOS: tareas que se crean con su propia pila y terminan al volver de su función, cambio de contexto **cooperativo** (`ceder`) y **expropiativo** (el *tick*), `dormir_ms` con una tarea inactiva que corre cuando todas duermen, un *mutex* y **canarios** que detectan una pila desbordada antes de que mate a otra tarea. Son unas 200 líneas de C, y todo se comprueba en el simulador.

Repasa antes el capítulo 25 (contexto, pila inicial, las macros de guardar y restaurar), el 13 (`ISR`, `ATOMIC_BLOCK`), el 14 (el Timer1 en CTC) y el 24 (comparar tiempos con aritmética sin signo). Del lado del sistema operativo, el capítulo 6 de *Sistemas operativos* (estados y turnos) y el 14 (*mutex*).

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si te atascas más de 15 minutos. La solución completa está al final, también plegada. Un error en el cambio de contexto no da mensajes: la tarea salta a cualquier sitio y el simulador dice que el núcleo se ha colgado, o no termina nunca. Avanza etapa a etapa, y ante la duda, vuelve a la pila inicial y cuenta los bytes.

## Qué vas a construir

Un fichero `planificador.c` con la interfaz de `planificador.h`. Como siempre, el primer bloque es el `uart.h` del capítulo 10 (las pruebas imprimen su resultado):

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

La interfaz:

```avr
// archivo: planificador.h
// Un planificador mínimo para el ATmega328P: tareas con pila propia, cooperativo o expropiativo.
#ifndef PLANIFICADOR_H
#define PLANIFICADOR_H
#include <stdbool.h>
#include <stdint.h>

#define MAX_TAREAS 4              // tareas de usuario (sin contar la inactiva)
#define CANARIO 0xA5              // relleno de las pilas
#define CANARIO_BYTES 8           // bytes del fondo de cada pila que se vigilan

typedef void (*funcion_tarea)(void *arg);

enum estado { LIBRE, LISTA, DORMIDA, TERMINADA, DESBORDADA };

// Crea una tarea que ejecutará funcion(arg) con la pila que le das (tam bytes).
// Devuelve su número (0..MAX_TAREAS-1) o -1 si no hay hueco o la pila es menor de 64 bytes.
int8_t tarea_crear(funcion_tarea funcion, void *arg, uint8_t *pila, uint16_t tam);

// Ejecuta las tareas creadas hasta que todas terminen (o se desborden) y vuelve.
// Con expropiativo, el tick de 1 ms (Timer1) reparte la CPU por turnos.
void planificador_arrancar(bool expropiativo);

void ceder(void);                 // deja paso a la siguiente tarea lista
void dormir_ms(uint16_t ms);      // no corre hasta que pasen ms ticks (0: como ceder)
uint16_t ticks(void);             // ticks de 1 ms contados con el planificador en marcha
int8_t tarea_actual(void);        // número de la tarea en ejecución
enum estado tarea_estado(int8_t id);
uint16_t pila_libre(int8_t id);   // bytes del fondo que conservan el relleno

typedef struct {
    volatile int8_t dueno;        // -1: libre
} mutex_t;
#define MUTEX_LIBRE {-1}

void mutex_tomar(mutex_t *m);     // espera (cediendo) hasta tenerlo
bool mutex_soltar(mutex_t *m);    // false si no es de la tarea que lo suelta
#endif
```

La especificación, que las pruebas comprueban al pie de la letra:

- **Crear.** `tarea_crear` usa el primer hueco (de 0 a `MAX_TAREAS - 1`) que esté `LIBRE`, `TERMINADA` o `DESBORDADA`, y devuelve su número; si no hay hueco o la pila tiene menos de 64 bytes, devuelve −1. La pila la pone quien llama (como `xTaskCreateStatic` en FreeRTOS): así cada tarea tiene el tamaño que necesita y no hay memoria dinámica. Toda la pila se rellena con `CANARIO`. La tarea nace `LISTA`, recibe `arg` como parámetro y, cuando su función vuelve, pasa a `TERMINADA`.
- **Arrancar.** `planificador_arrancar` pone en marcha el *tick* de 1 ms y ejecuta las tareas, empezando por la de número más bajo, hasta que no quede ninguna `LISTA` ni `DORMIDA`; entonces para el *tick* y **vuelve**. Se puede llamar varias veces, y así las pruebas van etapa a etapa.
- **Turnos.** La siguiente tarea es la primera `LISTA` después de la última elegida, en orden circular. Si ninguna está lista pero alguna duerme, corre una **tarea inactiva** interna.
- **Cooperativo o expropiativo.** El *tick* siempre cuenta y despierta a las dormidas. Solo cambia de tarea si el planificador es expropiativo, o si está corriendo la inactiva (para que una tarea que despierta no espere a nadie).
- **Ceder y dormir.** `ceder` pasa a la siguiente lista; si no hay otra, sigue la misma. `dormir_ms(ms)` deja la tarea `DORMIDA` hasta el *tick* en que la cuenta llegue a la actual más `ms`; `dormir_ms(0)` es `ceder()`.
- **Mutex.** `mutex_tomar` espera cediendo hasta que el mutex esté libre y lo marca con el número de la tarea; `mutex_soltar` lo libera y devuelve `true`, o devuelve `false` sin tocarlo si no es de la tarea que lo suelta.
- **Canarios.** En cada cambio de contexto, si los `CANARIO_BYTES` primeros bytes de la pila de la tarea que sale no valen todos `CANARIO`, pasa a `DESBORDADA` y no vuelve a correr. `pila_libre` cuenta los bytes, desde el fondo, que conservan el relleno.

Así se usará (este bloque solo se compila: con un parpadeo eterno, no termina nunca):

```avr
// solo-compilar
// cc: -c
#include "planificador.h"
#include "uart.h"

static uint8_t pila_led[96], pila_informe[192];
static mutex_t uart_libre = MUTEX_LIBRE;

static void parpadeo(void *arg) {
    (void)arg;
    DDRB |= _BV(PB5);
    for (;;) {
        PINB = _BV(PB5);
        dormir_ms(250);                   // no gasta CPU mientras duerme
    }
}

static void informe(void *arg) {
    const char *nombre = arg;
    for (;;) {
        dormir_ms(1000);
        mutex_tomar(&uart_libre);
        printf("%s: t=%u ms, pila libre del LED: %u\n", nombre, ticks(), pila_libre(0));
        mutex_soltar(&uart_libre);
    }
}

int main(void) {
    uart_iniciar();
    tarea_crear(parpadeo, 0, pila_led, sizeof pila_led);
    tarea_crear(informe, "informe", pila_informe, sizeof pila_informe);
    planificador_arrancar(true);          // expropiativo; vuelve si acaban todas
}
```

## Las pruebas

Seis etapas, cada una con sus tareas, que se ejecutan con `planificador_arrancar` y se comprueban cuando este vuelve. `COMPROBAR` devuelve el número de línea del primer fallo: dentro de una tarea no se puede hacer `return` a `comprobar`, así que las tareas solo anotan lo que ven. Las pruebas se escriben en `pruebas.c`:

```avr
// archivo: pruebas.c
#include <string.h>
#include "planificador.h"

#define TEXTO(x) #x
#define LINEA(x) TEXTO(x)
#define COMPROBAR(c) do { if (!(c)) return "fallo en la línea " LINEA(__LINE__); } while (0)

static uint8_t pilas[MAX_TAREAS][160];
static char registro[16];
static volatile uint8_t n_registro;

static void anotar(char c) {
    if (n_registro < sizeof registro - 1) {
        registro[n_registro++] = c;
        registro[n_registro] = '\0';
    }
}

static void vaciar(void) {
    n_registro = 0;
    registro[0] = '\0';
}

// Etapas 1 y 2: crear tareas y ejecutarlas por turnos cooperativos.
static void nada(void *arg) { (void)arg; }

static void letras(void *arg) {           // anota su letra tres veces, cediendo entre medias
    for (uint8_t i = 0; i < 3; i++) {
        anotar(*(const char *)arg);
        ceder();
    }
}

static volatile int8_t visto_id[2];
static void quien_soy(void *arg) { visto_id[(uintptr_t)arg] = tarea_actual(); }

static const char *etapa_crear(void) {
    for (int8_t i = 0; i < MAX_TAREAS; i++) {
        COMPROBAR(tarea_crear(nada, 0, pilas[i], sizeof pilas[i]) == i);
    }
    COMPROBAR(tarea_crear(nada, 0, pilas[0], sizeof pilas[0]) == -1);   // no hay hueco
    planificador_arrancar(false);
    COMPROBAR(tarea_estado(0) == TERMINADA && tarea_estado(3) == TERMINADA);
    COMPROBAR(tarea_crear(nada, 0, pilas[0], 32) == -1);                // pila demasiado pequeña
    COMPROBAR(tarea_crear(quien_soy, (void *)0, pilas[0], sizeof pilas[0]) == 0);
    COMPROBAR(tarea_crear(quien_soy, (void *)1, pilas[1], sizeof pilas[1]) == 1);
    planificador_arrancar(false);
    COMPROBAR(visto_id[0] == 0 && visto_id[1] == 1);
    return 0;
}

static const char *etapa_cooperativa(void) {
    static const char a = 'a', b = 'b';
    vaciar();
    tarea_crear(letras, (void *)&a, pilas[0], sizeof pilas[0]);
    tarea_crear(letras, (void *)&b, pilas[1], sizeof pilas[1]);
    planificador_arrancar(false);
    COMPROBAR(strcmp(registro, "ababab") == 0);
    return 0;
}

// Etapa 3: una tarea que no cede solo pierde la CPU si el planificador es expropiativo.
static void glotona(void *arg) {          // ocupa la CPU 5 ticks sin ceder
    (void)arg;
    uint16_t inicio = ticks();
    while ((uint16_t)(ticks() - inicio) < 5) {
    }
    anotar('G');
}

static void rapida(void *arg) { (void)arg; anotar('R'); }

static const char *etapa_expropiativa(void) {
    vaciar();
    tarea_crear(glotona, 0, pilas[0], sizeof pilas[0]);
    tarea_crear(rapida, 0, pilas[1], sizeof pilas[1]);
    planificador_arrancar(false);
    COMPROBAR(strcmp(registro, "GR") == 0);         // cooperativo: la glotona acaba antes
    vaciar();
    tarea_crear(glotona, 0, pilas[0], sizeof pilas[0]);
    tarea_crear(rapida, 0, pilas[1], sizeof pilas[1]);
    planificador_arrancar(true);
    COMPROBAR(strcmp(registro, "RG") == 0);         // expropiativo: el tick la saca
    return 0;
}

// Etapa 4: dormir_ms.
static volatile uint16_t dormido;

static void medir_sueno(void *arg) {
    (void)arg;
    dormir_ms(1);                         // empieza justo después de un tick
    uint16_t inicio = ticks();
    dormir_ms(10);
    dormido = ticks() - inicio;
}

static void dormilona(void *arg) {        // duerme lo que diga arg y anota su letra
    uint16_t ms = (uintptr_t)arg;
    dormir_ms(ms);
    anotar(ms == 30 ? 'L' : 'C');
}

static const char *etapa_dormir(void) {
    tarea_crear(medir_sueno, 0, pilas[0], sizeof pilas[0]);
    planificador_arrancar(false);
    COMPROBAR(dormido == 10);
    vaciar();
    tarea_crear(dormilona, (void *)30, pilas[0], sizeof pilas[0]);
    tarea_crear(dormilona, (void *)10, pilas[1], sizeof pilas[1]);
    planificador_arrancar(false);
    COMPROBAR(strcmp(registro, "CL") == 0);         // la de 10 ms despierta antes
    return 0;
}

// Etapa 5: el mutex.
static mutex_t cerrojo = MUTEX_LIBRE;
static volatile uint16_t compartido;
static volatile bool soltar_ajeno;

static void sumar(void *arg) {            // leer, ceder y escribir: una carrera a propósito
    (void)arg;
    for (uint8_t i = 0; i < 50; i++) {
        mutex_tomar(&cerrojo);
        uint16_t v = compartido;
        ceder();
        compartido = v + 1;
        mutex_soltar(&cerrojo);
    }
}

static void intrusa(void *arg) {          // intenta soltar un mutex que no es suyo
    (void)arg;
    soltar_ajeno = mutex_soltar(&cerrojo);
}

static const char *etapa_mutex(void) {
    tarea_crear(sumar, 0, pilas[0], sizeof pilas[0]);
    tarea_crear(sumar, 0, pilas[1], sizeof pilas[1]);
    tarea_crear(intrusa, 0, pilas[2], sizeof pilas[2]);
    planificador_arrancar(true);
    COMPROBAR(compartido == 100);
    COMPROBAR(!soltar_ajeno && cerrojo.dueno == -1);
    return 0;
}

// Etapa 6: canarios y medida de la pila.
static volatile bool despues_del_desastre;
static volatile uint16_t libre_honda;

static void honda(void *arg) {            // usa 100 bytes de pila
    (void)arg;
    volatile uint8_t bufer[100];
    for (uint8_t i = 0; i < sizeof bufer; i++) {
        bufer[i] = i;
    }
    libre_honda = pila_libre(tarea_actual());
}

static void desbordada(void *arg) {       // simula un desbordamiento: pisa el fondo de su pila
    ((uint8_t *)arg)[2] = 0;
    ceder();                              // el planificador lo ve al salir y no vuelve
    despues_del_desastre = true;
}

static const char *etapa_canarios(void) {
    tarea_crear(honda, 0, pilas[0], sizeof pilas[0]);
    tarea_crear(desbordada, pilas[1], pilas[1], sizeof pilas[1]);
    planificador_arrancar(true);
    COMPROBAR(tarea_estado(0) == TERMINADA && tarea_estado(1) == DESBORDADA);
    COMPROBAR(!despues_del_desastre);
    COMPROBAR(libre_honda > CANARIO_BYTES && libre_honda < sizeof pilas[0] - 100);
    COMPROBAR(pila_libre(1) == 2);
    return 0;
}

const char *comprobar(void) {
    const char *(*etapas[])(void) = {etapa_crear, etapa_cooperativa, etapa_expropiativa,
                                     etapa_dormir, etapa_mutex, etapa_canarios};
    for (uint8_t i = 0; i < sizeof etapas / sizeof etapas[0]; i++) {
        const char *fallo = etapas[i]();
        if (fallo) {
            return fallo;
        }
    }
    return "todas las pruebas superadas";
}
```

Cuando tengas tu `planificador.c`, el programa principal de la solución (al final) lo enlaza con las pruebas. Si se cuelga sin imprimir nada, el fallo está en el cambio de contexto o en la pila inicial.

## Etapa 1: la pila inicial y `tarea_crear`

Define la estructura de una tarea (el SP guardado **como primer campo**, la pila y su tamaño, el estado y el instante de despertar) y la tabla de `MAX_TAREAS`. `tarea_crear` busca hueco, rellena la pila con `CANARIO` y fabrica el marco del capítulo 25, con dos diferencias: el argumento y la salida.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo llega <code>arg</code> a la función?</summary>

En el convenio de avr-gcc, el primer argumento de 16 bits va en r25:r24. Si en la pila inicial pones `arg` en los huecos de r24 (byte bajo) y r25 (byte alto), al restaurar el contexto la función se encuentra su argumento donde lo espera, como si alguien la hubiera llamado.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿qué pasa cuando la función de la tarea vuelve?</summary>

Ejecuta `ret`, que saca dos bytes de la pila y salta allí. Si debajo del PC inicial (más arriba en la pila) pones la dirección de una función tuya, `tarea_salir`, con el mismo formato (byte bajo arriba), la tarea «vuelve» a ella. `tarea_salir` marca la tarea como `TERMINADA` y cede; como ya no está lista, nunca se reanuda. Sin esto, `ret` saltaría a lo que hubiera encima de la pila: basura.
</details>

## Etapa 2: cambio de contexto cooperativo

Escribe las macros de guardar y restaurar (las del capítulo 25 sirven tal cual), `ceder` como función `naked` y `cambiar_tarea`, que elige la siguiente. Lo difícil es `planificador_arrancar`: tiene que **volver** cuando acaben las tareas.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo vuelve <code>planificador_arrancar</code>?</summary>

Trata a quien la llama como una tarea más, con su propio hueco (`principal`), que no está en la tabla. Si `actual` apunta a `principal` y llamas a `ceder()`, el contexto de `planificador_arrancar` queda guardado en su pila (la de `main`) y salta a la primera tarea. Cuando `cambiar_tarea` no encuentra ninguna viva, elige `principal`: restaurar su contexto es volver de aquel `ceder()`, dentro de `planificador_arrancar`, que apaga el *tick* y retorna. No hace falta ensamblador nuevo.
</details>

<details class="ej" markdown="1">
<summary>Pista: el turno rotatorio</summary>

Guarda el número de la última tarea de usuario elegida y busca desde la siguiente, con módulo, dando una vuelta completa: así la tarea que acaba de ceder es la última candidata. Antes de la primera elección, pon esa «última» en `MAX_TAREAS - 1` para empezar por la 0. Si `actual` es la inactiva o `principal`, la «última» sigue siendo la de usuario de antes.
</details>

## Etapa 3: expropiación con el *tick*

Configura el Timer1 en CTC a 1 kHz (capítulos 14 y 25) y escribe la ISR `naked`: guardar, llamar a una función C que cuente y decida, restaurar. La prueba de la glotona comprueba la diferencia: en cooperativo, la tarea que no cede termina antes que la rápida; en expropiativo, el *tick* la saca.

<details class="ej" markdown="1">
<summary>Pista: el <em>tick</em> en modo cooperativo</summary>

En cooperativo el *tick* sigue haciendo falta: cuenta el tiempo y despierta a las dormidas. Pero no debe quitarle la CPU a una tarea; solo a la inactiva, que no hace nada útil. Una variable `expropiar` decide.
</details>

## Etapa 4: `dormir_ms` y la tarea inactiva

`dormir_ms` apunta el instante de despertar y el estado `DORMIDA` (las dos cosas juntas, en un `ATOMIC_BLOCK`) y cede. El *tick* recorre las dormidas y pasa a `LISTA` las que han llegado a su instante. Cuando no hay ninguna lista pero sí dormidas, corre la inactiva: una tarea interna con su pila pequeña y un bucle vacío.

<details class="ej" markdown="1">
<summary>Pista: comparar instantes</summary>

La cuenta es de 16 bits y da la vuelta a los 65,5 s. Compara como en el capítulo 24: `(int16_t)(cuenta - despertar) >= 0`. Con `cuenta >= despertar`, una tarea que se duerme cerca del final de la vuelta no despertaría hasta la vuelta siguiente.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué la prueba empieza con <code>dormir_ms(1)</code>?</summary>

Para empezar justo tras un *tick*. Si el *tick* llegara entre leer `ticks()` y entrar en `dormir_ms(10)`, el instante de despertar se calcularía un *tick* más tarde y saldrían 11. Pasa con cualquier retardo contado en *ticks* (también con `vTaskDelay` de FreeRTOS): N *ticks* duran entre N − 1 y N periodos, según el punto del periodo en que se empiece.
</details>

## Etapa 5: el mutex

`mutex_tomar` mira y marca dentro de un `ATOMIC_BLOCK`; si está ocupado, sale del bloque y cede. `mutex_soltar` comprueba el dueño. La prueba fuerza la carrera: cada suma lee, cede y escribe; sin exclusión, las dos tareas leen el mismo valor y se pierden sumas.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué no se puede ceder dentro del <code>ATOMIC_BLOCK</code>?</summary>

Las dos rutas del cambio de contexto acaban en `reti`, que activa las interrupciones: cederías con ellas desactivadas y volverías con ellas activadas, a mitad de tu bloque atómico. Además, mientras tú tienes las interrupciones desactivadas, el *tick* no puede repartir la CPU. Mira y marca dentro; espera fuera.
</details>

## Etapa 6: canarios y medida de la pila

Al principio de `cambiar_tarea`, antes de elegir, comprueba los `CANARIO_BYTES` primeros bytes de la pila de la tarea que sale (si es de usuario). `pila_libre` cuenta desde el fondo los que siguen valiendo `CANARIO`. La prueba simula el desbordamiento escribiendo en el fondo de la pila, para no corromper memoria de verdad.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué en el cambio de contexto?</summary>

Porque es el único momento en que el planificador tiene el control con regularidad y la tarea que sale está parada. Es lo que hace FreeRTOS con `configCHECK_FOR_STACK_OVERFLOW` en su método 2. No es infalible: una tarea que salta de golpe por encima del canario con un *array* grande sin escribirlo entero, o que se desborda y se cuelga antes del siguiente cambio, se escapa. Por eso los canarios se complementan con `pila_libre` durante el desarrollo, para dimensionar las pilas con margen.
</details>

## Para ir más allá

- **Prioridades.** Un campo de prioridad y elegir la lista de mayor prioridad (turnos solo entre iguales). Después, **herencia de prioridad** en el mutex, y reproduce la Pathfinder del capítulo 25 con tres tareas.
- **Mutex sin espera activa.** Un estado `BLOQUEADA` y una lista de espera por mutex: `mutex_soltar` despierta a la primera.
- **`dormir_hasta`.** El ejemplo de «Qué vas a construir» informa a los 1000, 2048, 3096 ms en el simulador: el tiempo del `printf` se acumula. Un `dormir_hasta(instante)` con instantes absolutos lo arregla (capítulo 24; en FreeRTOS, `vTaskDelayUntil`).
- **Dormir el chip.** Que la inactiva ejecute `sleep` en modo *idle* (capítulo 26) en vez de dar vueltas.
- **Colas.** Un búfer circular (capítulo 20) con `cola_enviar` y `cola_recibir` que duermen si está llena o vacía.

## Solución

<details class="ej" markdown="1">
<summary>Solución completa</summary>

```avr
// archivo: planificador.c
#include <avr/interrupt.h>
#include <util/atomic.h>
#include "planificador.h"

typedef struct {
    uint8_t *sp;                  // primer campo: el ensamblador lo usa sin desplazamiento
    uint8_t *pila;
    uint16_t tam;
    uint16_t despertar;
    volatile uint8_t estado;
} tarea_t;

static tarea_t tareas[MAX_TAREAS];
static tarea_t principal;         // el contexto de quien llamó a planificador_arrancar
static tarea_t inactiva;          // corre cuando todas duermen
static uint8_t pila_inactiva[80];
static uint8_t ultima;            // última tarea de usuario elegida: turno rotatorio
static volatile uint16_t cuenta;
static bool expropiar;
tarea_t *volatile actual;         // sin static: lo nombra el ensamblador

#define GUARDAR_CONTEXTO()                                       \
    __asm__ volatile(                                            \
        "push r0\n"                                              \
        "in   r0, __SREG__\n"                                    \
        "cli\n"                                                  \
        "push r0\n"                                              \
        "push r1\n"                                              \
        "clr  r1\n"                                              \
        ".irp n,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31\n" \
        "push r\\n\n"                                            \
        ".endr\n"                                                \
        "lds  r26, actual\n"                                     \
        "lds  r27, actual+1\n"                                   \
        "in   r0, __SP_L__\n"                                    \
        "st   x+, r0\n"                                          \
        "in   r0, __SP_H__\n"                                    \
        "st   x, r0\n")

#define RESTAURAR_CONTEXTO()                                     \
    __asm__ volatile(                                            \
        "lds  r26, actual\n"                                     \
        "lds  r27, actual+1\n"                                   \
        "ld   r28, x+\n"                                         \
        "out  __SP_L__, r28\n"                                   \
        "ld   r29, x\n"                                          \
        "out  __SP_H__, r29\n"                                   \
        ".irp n,31,30,29,28,27,26,25,24,23,22,21,20,19,18,17,16,15,14,13,12,11,10,9,8,7,6,5,4,3,2\n" \
        "pop  r\\n\n"                                            \
        ".endr\n"                                                \
        "pop  r1\n"                                              \
        "pop  r0\n"                                              \
        "out  __SREG__, r0\n"                                    \
        "pop  r0\n"                                              \
        "reti\n")

static bool canario_intacto(const tarea_t *t) {
    for (uint8_t i = 0; i < CANARIO_BYTES; i++) {
        if (t->pila[i] != CANARIO) {
            return false;
        }
    }
    return true;
}

// Elige la siguiente: la primera lista tras la última, por turnos; si todas duermen, la
// inactiva; si no queda ninguna viva, se vuelve a planificador_arrancar.
void cambiar_tarea(void) {
    if (actual >= tareas && actual < tareas + MAX_TAREAS && !canario_intacto(actual)) {
        actual->estado = DESBORDADA;          // no vuelve a correr nunca
    }
    bool vivas = false;
    for (uint8_t k = 1; k <= MAX_TAREAS; k++) {
        uint8_t i = (uint8_t)((ultima + k) % MAX_TAREAS);
        if (tareas[i].estado == LISTA) {
            ultima = i;
            actual = &tareas[i];
            return;
        }
        vivas |= tareas[i].estado == DORMIDA;
    }
    actual = vivas ? &inactiva : &principal;
}

void tick_planificador(void) {
    cuenta++;
    for (uint8_t i = 0; i < MAX_TAREAS; i++) {
        if (tareas[i].estado == DORMIDA && (int16_t)(cuenta - tareas[i].despertar) >= 0) {
            tareas[i].estado = LISTA;
        }
    }
    if (expropiar || actual == &inactiva) {
        cambiar_tarea();
    }
}

ISR(TIMER1_COMPA_vect, ISR_NAKED) {
    GUARDAR_CONTEXTO();
    __asm__ volatile("call tick_planificador");
    RESTAURAR_CONTEXTO();
}

__attribute__((naked, noinline)) void ceder(void) {
    GUARDAR_CONTEXTO();
    __asm__ volatile("call cambiar_tarea");
    RESTAURAR_CONTEXTO();
}

static void tarea_salir(void) {     // a donde vuelve una tarea al terminar su función
    actual->estado = TERMINADA;
    ceder();                        // no vuelve: ya no está lista
}

static void preparar(tarea_t *t, void (*inicio)(void), void *arg, uint8_t *pila, uint16_t tam) {
    for (uint16_t i = 0; i < tam; i++) {
        pila[i] = CANARIO;
    }
    uint8_t *p = pila + tam - 1;
    uint16_t salida = (uint16_t)tarea_salir;
    uint16_t pc = (uint16_t)inicio;
    *p-- = salida & 0xFF;           // dirección de retorno de la función de la tarea
    *p-- = salida >> 8;
    *p-- = pc & 0xFF;               // el PC con el que arranca (lo saca reti)
    *p-- = pc >> 8;
    *p-- = 0;                       // r0
    *p-- = _BV(SREG_I);             // SREG
    for (uint8_t r = 1; r <= 31; r++) {
        uint16_t a = (uint16_t)arg;
        *p-- = r == 24 ? a & 0xFF : r == 25 ? a >> 8 : 0;   // arg llega en r25:r24
    }
    t->sp = p;
    t->pila = pila;
    t->tam = tam;
}

int8_t tarea_crear(funcion_tarea funcion, void *arg, uint8_t *pila, uint16_t tam) {
    if (tam < 64) {
        return -1;
    }
    for (int8_t id = 0; id < MAX_TAREAS; id++) {
        tarea_t *t = &tareas[id];
        if (t->estado == LIBRE || t->estado == TERMINADA || t->estado == DESBORDADA) {
            preparar(t, (void (*)(void))funcion, arg, pila, tam);
            t->estado = LISTA;
            return id;
        }
    }
    return -1;
}

static void bucle_inactivo(void *arg) {
    (void)arg;
    for (;;) {
    }
}

void planificador_arrancar(bool expropiativo) {
    preparar(&inactiva, (void (*)(void))bucle_inactivo, 0, pila_inactiva, sizeof pila_inactiva);
    expropiar = expropiativo;
    ultima = MAX_TAREAS - 1;                      // empieza por la tarea 0
    TCCR1A = 0;
    TCCR1B = _BV(WGM12) | _BV(CS11) | _BV(CS10);  // CTC, preescalador 64
    OCR1A = 249;                                   // 16 MHz / 64 / 250 = 1 kHz
    TIMSK1 = _BV(OCIE1A);
    actual = &principal;
    ceder();                    // guarda este contexto en principal y salta a las tareas
    TIMSK1 = 0;                 // de vuelta: no queda ninguna viva
}

void dormir_ms(uint16_t ms) {
    if (ms == 0) {
        ceder();
        return;
    }
    ATOMIC_BLOCK(ATOMIC_FORCEON) {
        actual->despertar = cuenta + ms;
        actual->estado = DORMIDA;
    }
    ceder();
}

uint16_t ticks(void) {
    uint16_t t;
    ATOMIC_BLOCK(ATOMIC_RESTORESTATE) {
        t = cuenta;
    }
    return t;
}

int8_t tarea_actual(void) {
    if (actual >= tareas && actual < tareas + MAX_TAREAS) {
        return (int8_t)(actual - tareas);
    }
    return -1;
}

enum estado tarea_estado(int8_t id) {
    return (enum estado)tareas[id].estado;
}

uint16_t pila_libre(int8_t id) {
    const tarea_t *t = &tareas[id];
    uint16_t n = 0;
    while (n < t->tam && t->pila[n] == CANARIO) {
        n++;
    }
    return n;
}

void mutex_tomar(mutex_t *m) {
    for (;;) {
        ATOMIC_BLOCK(ATOMIC_FORCEON) {
            if (m->dueno < 0) {
                m->dueno = tarea_actual();
                return;
            }
        }
        ceder();
    }
}

bool mutex_soltar(mutex_t *m) {
    if (m->dueno != tarea_actual()) {
        return false;
    }
    m->dueno = -1;
    return true;
}
```

Y el programa principal, que compila `planificador.c` y `pruebas.c` junto con él:

```avr
// con: planificador.c pruebas.c
#include "uart.h"

const char *comprobar(void);

int main(void) {
    uart_iniciar();
    printf("%s\n", comprobar());  // => todas las pruebas superadas
}
```

Detalles que merece la pena mirar:

- `planificador_arrancar` no tiene ensamblador: llama a `ceder()` con `actual` apuntando a `principal`. Todo el truco de «volver» está en que `cambiar_tarea` elige `principal` cuando no queda nadie. Es la misma idea con la que un sistema operativo arranca su primer proceso desde el código de inicio.
- La dirección de `tarea_salir` está **encima** del PC inicial: `reti` consume el PC y deja la pila exactamente como si `tarea_salir` hubiera llamado a la función de la tarea.
- `cambiar_tarea` corre en la pila de la tarea que sale (dentro de la ISR o de `ceder`): cada pila tiene que dejar sitio para el marco de 37 bytes y para el planificador. Por eso la pila mínima es de 64 bytes y la de la inactiva, de 80; la tarea del LED del ejemplo, con 96, termina con 55 libres en el simulador.
- `dormir_ms` escribe el instante y el estado en un bloque atómico: si el *tick* llegara entre las dos escrituras con el estado ya en `DORMIDA` y un `despertar` viejo, la tarea despertaría al momento.
- La comprobación del canario va antes de elegir y solo para tareas de usuario: `principal` usa la pila de `main` y no tiene relleno.
- Con las pruebas, `avr-size` da 813 bytes de `.bss` y 478 de `.data` (las cuatro pilas de 160 bytes y, sobre todo, las cadenas de los mensajes de fallo, que avr-gcc copia a RAM): con 2048 bytes, un planificador con cuatro tareas ya usa más de la mitad de la memoria.
</details>
