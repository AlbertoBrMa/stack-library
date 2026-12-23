# C para microcontroladores

El C del ATmega328P es el lenguaje de *Cómo funciona un ordenador*, en C17. Lo que cambia es la máquina: `int` de 16 bits, 2 KB de RAM, la flash separada de los datos, registros que cambian solos y una CPU de 8 bits sin coma flotante. Código correcto en el PC aquí falla en silencio, y es justo el que una IA genera con aplomo, porque casi todo el C que ha leído es de PC.

Este capítulo repasa lo que hay que mirar distinto: tipos y promoción de enteros, bits, `volatile`, constantes en la flash, la pila y por qué no `malloc`, y el coste real de un `float`, todo medido con avr-gcc 16 y simavr.

## `int` no mide lo mismo

El estándar de C solo exige que `int` tenga al menos 16 bits. En el PC tiene 32; en avr-gcc, 16 (lo imprimió la ficha del capítulo 9). La cuenta más inocente se desborda:

```text
$ avr-gcc -mmcu=atmega328p -DF_CPU=16000000UL -std=c17 -Wall -Wextra -Os ...
a.c:4:17: warning: integer overflow in expression of type 'int' results in '-5536' [-Woverflow]
    4 |     int x = 300 * 200;
      |                 ^
```

Con constantes, el compilador lo ve y avisa (en el libro, con `-Werror`, ni compila). Con variables no puede, y lo hace igual de mal sin decir nada. Para verlo en el chip, el `uart.h` del capítulo 10:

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

Y el mismo cálculo en el chip y en el PC:

```avr
#include "uart.h"

int main(void) {
    uart_iniciar();
    volatile int a = 300, b = 200;     // volatile: que no lo calcule al compilar
    long x = a * b;                    // se multiplica en int y LUEGO se amplía
    long y = (long)a * b;              // se amplía antes de multiplicar
    printf("%ld %ld\n", x, y);  // => -5536 60000
}
```

```c
#include <stdio.h>

int main(void) {
    volatile int a = 300, b = 200;
    long x = a * b;
    printf("%ld, int de %zu bytes\n", x, sizeof(int));  // => 60000, int de 4 bytes
}
```

Guardar el resultado en un `long` no salva nada: C calcula `a * b` con el tipo de los operandos, `int`, y solo después convierte. 60.000 no cabe en un `int` de 16 bits (máximo 32.767). Y como es un desbordamiento con signo, es **comportamiento indefinido**: avr-gcc da −5536 (60.000 − 65.536), pero el estándar le permitiría cualquier cosa. El arreglo es ampliar un operando antes, `(long)a * b`, o usar sin signo, donde el desbordamiento sí está definido (módulo 2¹⁶).

La regla práctica: en firmware, **tipos de tamaño fijo** de `<stdint.h>` siempre (`uint8_t`, `int16_t`, `uint32_t`), `int` solo cuando de verdad te dé igual el tamaño. Además, en avr-gcc 16 con su configuración por defecto `double` es igual que `float`, de 4 bytes (hay una opción `-mdouble=64`): el código de PC que confía en la precisión de `double` pierde la mitad de sus cifras.

## La promoción de enteros

C no opera en tipos más pequeños que `int`: antes de sumar dos `uint8_t`, los **promociona** a `int` (avr-gcc se lo salta cuando el resultado no cambia, porque en 8 bits cuesta). Y eso cambia resultados:

```avr
#include "uart.h"

int main(void) {
    uart_iniciar();
    uint8_t c = 200, d = 100;
    printf("%d\n", c + d);  // => 300
    printf("%u\n", (uint8_t)(c + d));  // => 44
    uint8_t m = 0x0F;
    printf("%d\n", ~m);  // => -16
    printf("%d\n", (uint8_t)~m == 0xF0);  // => 1
}
```

`c + d` vale 300, no 44: se calcula en `int`. Solo al guardarlo en un `uint8_t` se trunca. Y `~m` no es 0xF0: es el complemento del `int` 0x000F, 0xFFF0, que vale −16. Una comparación `~m == 0xF0` es siempre falsa, y es tan típica que GCC tiene un aviso para ella (`-Wsign-compare`, dentro de `-Wextra`): «comparison of promoted bitwise complement of an unsigned value with constant». Otra del mismo estilo: `uint32_t m = 1 << 20;` da 0 o basura, porque `1` es un `int` de 16 bits; avr-gcc avisa con «left shift count >= width of type». Se escribe `1UL << 20`. Compila siempre con `-Wall -Wextra` y lee los avisos.

## Manipular bits

En firmware, casi todo es encender, apagar y leer bits sueltos de registros. Cuatro operaciones bastan, con la macro `_BV(n)` de avr-libc, que es `(1 << n)`:

```avr
#include "uart.h"

static void binario(const char *nombre, uint8_t valor) {
    printf("%s ", nombre);
    for (int8_t b = 7; b >= 0; b--) {
        putchar(valor & _BV(b) ? '1' : '0');
    }
    putchar('\n');
}

int main(void) {
    uart_iniciar();
    uint8_t r = 0b10010000;
    r |= _BV(2);                   // poner a 1 el bit 2
    binario("|=", r);  // => |= 10010100
    r &= ~_BV(7);                  // poner a 0 el bit 7
    binario("&=", r);  // => &= 00010100
    r ^= _BV(0) | _BV(1);          // invertir los bits 0 y 1
    binario("^=", r);  // => ^= 00010111
    r = (r & ~0b00000111) | 0b101; // escribir un campo de 3 bits
    binario("campo", r);  // => campo 00010101
    printf("bit 4: %u\n", !!(r & _BV(4)));  // => bit 4: 1
}
```

`|=` pone a 1 los bits de la máscara, `&= ~` los pone a 0 (aquí el `~` sobre un `int` no hace daño: se trunca al guardar) y `^=` los invierte. Un **campo** de varios bits (el preescalador de un temporizador) se borra antes de escribirlo: `TCCR1B = 0b101` también lo escribiría, pero borraría los otros cinco bits del registro, el fallo clásico de copiar una línea de un tutorial. Para **leer** un bit, `r & _BV(4)` da 0 o 16 y `!!` lo convierte en 0 o 1. avr-libc da a cada bit su nombre de la hoja de datos (`UCSR0B = _BV(TXEN0) | _BV(RXEN0)`): úsalos en vez de números mágicos.

## `volatile`: lo que cambia sin que el compilador lo vea

El optimizador asume que una variable solo cambia cuando el código que está compilando la cambia. Casi siempre es verdad; en un microcontrolador, a menudo no: un registro de hardware cambia solo (el pin que lees, el contador del temporizador) y una variable global puede cambiarla una **rutina de servicio de interrupción** (*ISR*, capítulo 13) en cualquier momento. Este programa espera a que la interrupción del temporizador 0 ponga `tick` a 1:

```avr
// simular: 50 ms
#include "uart.h"
#include <avr/interrupt.h>

uint8_t tick;                      // ¡sin volatile!

ISR(TIMER0_OVF_vect) { tick = 1; } // cada 256 ciclos

int main(void) {
    uart_iniciar();
    TCCR0B = _BV(CS00);            // temporizador 0 sin preescalador
    TIMSK0 = _BV(TOIE0);           // interrupción al desbordar
    sei();
    for (uint8_t i = 0; i < 3; i++) {
        tick = 0;
        while (!tick) {}           // espera al siguiente desbordamiento
        printf("tick %u\n", i);
    }
}
```

En el simulador no imprime nada: se queda colgado (el comprobador lo para a los 50 ms). El final del `main` que genera avr-gcc 16 con `-Os` dice por qué:

```asm
	sei ; [[len=1]]
	sts tick,__zero_reg__
.L10:
	rjmp .L10
```

Después de `sei`, pone `tick` a 0 y entra en `.L10: rjmp .L10`, un bucle vacío. El resto del programa, `printf` incluido, ha desaparecido. El compilador razonó bien según sus reglas: acaba de escribir `tick = 0`, nadie más la escribe dentro del bucle (la ISR es otra función, que puede ejecutarse «en cualquier momento», algo que C no contempla), luego `!tick` es siempre cierto y lo que hay detrás del bucle es inalcanzable. Con `volatile uint8_t tick;` el bucle queda así:

```asm
.L11:
	sts tick,__zero_reg__
.L10:
	lds r24,tick
	cpi r24,lo8(0)
	breq .L10
```

que vuelve a leer la memoria en cada vuelta, y el programa imprime `tick 0`, `tick 1` y `tick 2`. `volatile` le dice al compilador: **cada lectura y cada escritura de esta variable tiene que hacerse de verdad, en memoria, en el orden del código**. Por eso todos los registros de avr-libc son `volatile`. Lo que **no** hace: no hace atómica una operación. Un `uint16_t` compartido con una ISR se lee en dos instrucciones, y la interrupción puede llegar entre las dos; el capítulo 13 reproduce ese fallo y su arreglo. `volatile` es necesario, no suficiente.

## Las constantes, en la flash

En el capítulo 9 viste que las cadenas de los `printf` se copian a la SRAM al arrancar. Con 2 KB, una docena de mensajes se come un buen trozo. `const` no lo arregla: avr-gcc deja las variables `const` en la memoria de datos, porque un puntero de C normal apunta a la memoria de datos y no a la flash (son espacios de direcciones distintos, la arquitectura Harvard). avr-libc ofrece la solución en `<avr/pgmspace.h>`: el atributo `PROGMEM` deja el dato en la flash, y se lee con `pgm_read_byte`, que usa la instrucción `lpm`. Para cadenas de formato, `PSTR("…")` y las variantes `_P` de las funciones (`printf_P`, `puts_P`).

Tres mensajes impresos con `printf` y luego con `printf_P(PSTR(…))`, según `avr-size`:

```text
   text	   data	    bss	    dec	    hex	filename
   1834	     88	      6	   1928	    788	p1.elf
   1852	     14	      6	   1872	    750	p2.elf
```

La flash es casi la misma, pero la RAM ocupada por `.data` baja de 88 bytes a 14 (los 14 de la estructura `FILE` del `uart.h`). Con una tabla:

```avr
#include "uart.h"
#include <avr/pgmspace.h>

// Códigos de 7 segmentos (bits gfedcba) del 0 al 9: se quedan en la flash.
static const uint8_t SEGMENTOS[10] PROGMEM = {
    0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07, 0x7F, 0x6F};

int main(void) {
    uart_iniciar();
    volatile uint8_t i = 8;        // un índice que el compilador no conoce
    printf_P(PSTR("tabla en 0x%04X de la flash\n"), (unsigned)SEGMENTOS);  // => tabla en 0x00B0 de la flash
    printf_P(PSTR("el 8 es 0x%02X\n"), pgm_read_byte(&SEGMENTOS[i]));  // => el 8 es 0x7F
    printf_P(PSTR("sin pgm_read_byte: 0x%02X\n"), SEGMENTOS[i]);  // => sin pgm_read_byte: 0x00
}
```

La última línea es el error típico: `SEGMENTOS[i]` compila sin avisos, pero lee la dirección 0x00B8 **de la memoria de datos**, donde no está la tabla sino el registro TWBR del bus I2C. El tipo de C no dice en qué memoria está el dato; eres tú quien tiene que acordarse. (GCC tiene una extensión, el calificador `__flash`, que sí lo lleva en el tipo, pero solo con `-std=gnu17`, no con el C17 estricto del libro.)

## La memoria: pila, montón y por qué no `malloc`

Los 2048 bytes de SRAM se reparten así, de abajo arriba: `.data`, `.bss`, el **montón** (*heap*, si usas `malloc`) que crece hacia arriba desde `__heap_start`, y la **pila**, que baja desde 0x08FF. Entre ellos, el hueco libre. No hay sistema operativo ni memoria virtual que avise si se juntan (*Sistemas operativos*, capítulo 9): la pila escribe encima de lo que haya, sin error.

`malloc` existe en avr-libc, pero en firmware se evita: con 2 KB la **fragmentación** (*Sistemas operativos*, capítulo 10) aparece enseguida, un `malloc` que falla a las tres semanas en el campo no tiene a quién avisar, y el montón crece hacia la pila sin frontera. Lo habitual es reservarlo todo de forma estática y que `avr-size` diga al compilar si cabe.

Lo que `avr-size` no cuenta es la pila. Una forma sencilla de medir lo que queda: la dirección de una variable local es la cima de la pila, y `__heap_start` (lo define el enlazador) es el final de `.bss`. La resta es el hueco libre:

```avr
#include "uart.h"

extern char __heap_start;          // primer byte libre tras .data y .bss

static uint16_t ram_libre(void) {
    char marca;                    // variable local: vive en la cima de la pila
    return (uint16_t)(&marca - &__heap_start);
}

__attribute__((noinline)) static uint16_t bajar(uint8_t n) {
    volatile uint8_t marco[32];    // 32 bytes de pila por llamada
    marco[0] = n;
    uint16_t libre = n ? bajar(n - 1) : ram_libre();
    return libre + marco[0] - n;   // usa el marco después de la llamada
}

int main(void) {
    uart_iniciar();
    printf("libre en main: %u\n", ram_libre());  // => libre en main: 1971
    printf("10 llamadas: %u\n", bajar(10));  // => 10 llamadas: 1581
    printf("40 llamadas: %u\n", bajar(40));  // => 40 llamadas: 437
}
```

Cada llamada a `bajar` gasta 38 bytes de pila (el array, 3 registros guardados y la dirección de retorno, según su ensamblador). En la placa saldrán los mismos números: el reparto de la RAM lo decide el compilador. Imprime `ram_libre()` en el punto más profundo de tu programa durante el desarrollo, y deja margen para las interrupciones, que usan la misma pila (capítulo 13).

## Coma flotante frente a punto fijo

El ATmega328P no tiene unidad de coma flotante: cada operación con `float` es una llamada a una rutina de la biblioteca que la hace con enteros. Convertir una lectura del ADC (capítulo 16) a tensión, con `float` y con enteros, contado en ciclos con el temporizador 1 como en el capítulo 9:

```avr
#include "uart.h"

volatile uint16_t lectura = 614;   // lo que daría el ADC con 3 V (capítulo 16)
volatile float voltios;
volatile uint16_t milivoltios;

int main(void) {
    uart_iniciar();
    TCCR1B = _BV(CS10);            // el temporizador 1 cuenta ciclos
    uint16_t t0 = TCNT1;
    voltios = lectura * 5.0f / 1024.0f;                // coma flotante
    uint16_t t1 = TCNT1;
    milivoltios = (uint32_t)lectura * 5000 / 1024;     // punto fijo: enteros en mV
    uint16_t t2 = TCNT1;
    printf("float: %u ciclos\n", t1 - t0);  // => float: 363 ciclos
    printf("enteros: %u ciclos, %u mV\n", t2 - t1, milivoltios);  // => enteros: 49 ciclos, 2998 mV
}
```

Siete veces más lento (363 ciclos son 23 µs), y además ocupa flash: en mis pruebas, la misma conversión con `float` sube el programa de 1776 a 2358 bytes. El **punto fijo** elige la unidad para que todo sean enteros (milivoltios, décimas de grado), multiplica antes de dividir y usa un tipo ancho: `lectura * 5000` llega a 5,1 millones, así que va en `uint32_t`.

Si necesitas imprimir un `float`, hay otra sorpresa:

```avr
#include "uart.h"

volatile uint16_t lectura = 614;

int main(void) {
    uart_iniciar();
    printf("%.3f V\n", lectura * 5.0f / 1024.0f);  // => ? V
}
```

La versión normal de `printf` de avr-libc no sabe formatear coma flotante e imprime `?`. Hay que enlazar la versión completa:

```avr
// cc: -Wl,-u,vfprintf -lprintf_flt -lm
#include "uart.h"

volatile uint16_t lectura = 614;

int main(void) {
    uart_iniciar();
    printf("%.3f V\n", lectura * 5.0f / 1024.0f);  // => 2.998 V
}
```

En mis pruebas este programa ocupa 3800 bytes de flash frente a los 2358 del mismo cálculo impreso como entero: 1,4 KB solo para poder escribir `%f`. Con punto fijo, `printf("%u.%03u V", mv / 1000, mv % 1000)` imprime lo mismo sin nada de eso.

## Dónde vive cada cosa

En 2 KB importa saber dónde pone el compilador cada variable. Una **global** o **`static`** (dentro o fuera de una función) tiene un sitio fijo en `.data` o `.bss` durante todo el programa, y `avr-size` la cuenta. Una **local** vive en un registro o en la pila solo mientras su función se ejecuta, y `avr-size` no la ve. Un **`const` con `PROGMEM`** está en la flash; sin `PROGMEM`, en la RAM. `static` además hace privada del fichero una función o una variable global, lo que deja al compilador optimizarla mejor, y `static inline` en una cabecera, como `uart_iniciar`, permite copiar el código en el sitio de la llamada, sin `call` ni `ret`.

## En la mesa

Graba en tu placa el programa de `ram_libre()` y abre el terminal serie (capítulo 10). Debes ver exactamente los tres números del simulador: 1971, 1581 y 437. Luego cambia el tamaño de `marco` a 64 bytes y predice, antes de grabar, cuánto quedará con 10 llamadas (pista: mira cuánto gasta cada llamada ahora y compruébalo). Si el número de la placa no coincide con el del simulador, sospecha de que no has grabado el programa que crees: no hay nada analógico en esta cuenta.

## Avería

Un programa guarda las últimas lecturas de un sensor en `uint8_t historial[1000]`. Funcionaba con un historial de 500; al ampliarlo, a veces aparecen valores absurdos en el historial, sin ningún error ni reinicio. Para investigarlo, este programa llena el historial con 0x55, hace llamadas anidadas como las del programa real y cuenta cuántas posiciones siguen intactas:

```avr
#include "uart.h"
#include <string.h>

extern char __heap_start;
uint8_t historial[1000];           // el registro de lecturas, en .bss

static uint16_t ram_libre(void) {
    char marca;
    return (uint16_t)(&marca - &__heap_start);
}

__attribute__((noinline)) static uint16_t bajar(uint8_t n) {
    volatile uint8_t marco[32];
    marco[0] = n;
    uint16_t libre = n ? bajar(n - 1) : ram_libre();
    return libre + marco[0] - n;
}

static uint16_t intactos(void) {
    uint16_t n = 0;
    for (uint16_t i = 0; i < sizeof historial; i++) {
        n += historial[i] == 0x55;
    }
    return n;
}

int main(void) {
    uart_iniciar();
    memset(historial, 0x55, sizeof historial);
    printf("libre: %u\n", ram_libre());  // => libre: 951
    uint16_t quedan = bajar(20);
    printf("20 llamadas: quedan %u, intactos %u\n", quedan, intactos());  // => 20 llamadas: quedan 181, intactos 1000
    bajar(30);
    printf("30 llamadas: intactos %u\n", intactos());  // => 30 llamadas: intactos 965
}
```

¿Qué está pasando y cómo se arregla?

<details class="ej" markdown="1">
<summary>Solución</summary>

Es un **desbordamiento de pila**. Con el historial en `.bss` quedan 951 bytes libres. 20 llamadas de 38 bytes caben (quedan 181), pero 30 necesitan 1140 y la pila baja dentro del array, lo último de `.bss`. Las llamadas escriben allí direcciones de retorno, registros guardados y su `marco[0]`: 35 posiciones han cambiado, sin error ni aviso, y de forma dispersa, lo peor para diagnosticar. Si la pila hubiera pisado una variable de control, el síntoma sería un reinicio o un cuelgue.

El arreglo es dejar margen: medir `ram_libre()` en el punto más profundo (contando las interrupciones), reducir el historial o llevarlo a una EEPROM (capítulo 22), mover constantes a la flash y evitar la recursión y los arrays grandes en la pila. Una defensa barata es un **canario**: bytes con un valor conocido al final de `.bss` que compruebas de vez en cuando (capítulo 25).
</details>

## Resumen

- En avr-gcc, `int` es de **16 bits**, `long` de 32 y `double` igual que `float`. `a * b` con `int` se desborda antes de guardarse en un `long`: amplía un operando antes. Usa `<stdint.h>`.
- La **promoción de enteros** calcula en `int`: `uint8_t` 200 + 100 vale 300 hasta que se guarda; `~` de un `uint8_t` tiene los bits altos a 1. `-Wall -Wextra` avisa de muchas de estas.
- Bits: `|=` pone, `&= ~` quita, `^=` invierte, `& _BV(n)` lee; un campo se borra antes de escribirlo.
- **`volatile`** obliga a leer y escribir de verdad cada vez: imprescindible para registros y variables compartidas con una ISR. No hace atómico nada.
- `const` no basta para dejar un dato en la flash: hace falta **`PROGMEM`** y `pgm_read_byte`, o `PSTR` y las funciones `_P`. Leer un dato `PROGMEM` sin ellas lee otra memoria.
- Nada de `malloc`: memoria estática, comprobada con `avr-size`, y la pila medida con `ram_libre()`. Un desbordamiento de pila corrompe datos en silencio.
- `float` es software: unos 363 ciclos frente a 49 en enteros, y `%f` en `printf` cuesta 1,4 KB. El **punto fijo** (mV, décimas de grado) lo evita.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Qué imprime en el ATmega328P <code>uint16_t t = 250; uint32_t us = t * 1000;</code> y cómo lo arreglarías?</summary>

La promoción convierte a `int` solo si `int` puede representar todos los valores del tipo; un `uint16_t` llega a 65.535, que no cabe en un `int` de 16 bits, así que se convierte a `unsigned int`. `t * 1000` se calcula en 16 bits sin signo: 250.000 módulo 65.536 = 53.392. No es indefinido (es sin signo), pero es erróneo, y se amplía a 32 bits ya roto.

```python
print(250 * 1000 % 65536)  # => 53392
```

El arreglo es el mismo que con `int`: ampliar antes, `uint32_t us = (uint32_t)t * 1000;` o `t * 1000UL`. En el PC el original funciona, porque `int` es de 32 bits: por eso este fallo aparece al portar código.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una función <code>temperatura_decimas(uint16_t lectura)</code> que convierta una lectura de un sensor LM35 (10 mV por grado, ADC de 10 bits con referencia de 5 V) a décimas de grado, sin <code>float</code>, y compruébala.</summary>

Tensión en mV = lectura × 5000 / 1024; grados = mV / 10; décimas = mV. Es decir, las décimas de grado son directamente los milivoltios: lectura × 5000 / 1024. Para redondear en vez de truncar se suma la mitad del divisor antes de dividir.

```avr
#include "uart.h"

static int16_t temperatura_decimas(uint16_t lectura) {
    return (int16_t)(((uint32_t)lectura * 5000 + 512) / 1024);
}

int main(void) {
    uart_iniciar();
    printf("%d\n", temperatura_decimas(0));  // => 0
    printf("%d\n", temperatura_decimas(51));  // => 249
    printf("%d\n", temperatura_decimas(1023));  // => 4995
}
```

51 cuentas son 249 décimas, 24,9 °C. Se imprime como grados con `printf("%d.%d", t / 10, t % 10)` (cuidado con los negativos, que el LM35 así montado no da). Todo en enteros, sin la biblioteca de coma flotante. El `uint32_t` es imprescindible: 1023 × 5000 = 5.115.000 no cabe en 16 bits.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te propone este bucle para una espera: <code>for (uint16_t i = 0; i &lt; 60000; i++) {}</code>. En tu placa «no espera nada». ¿Por qué, y qué deberías usar?</summary>

El bucle no tiene efectos observables, así que avr-gcc con `-Os` lo elimina entero (en el ensamblador de un `main` con solo ese bucle no queda nada de él). Con `volatile uint16_t i` sí se ejecutaría, pero su duración dependería del compilador y sus opciones. Para esperas fijas están `_delay_ms`/`_delay_us`, que cuentan ciclos con `F_CPU` (capítulo 10); para esperas largas en firmware real, un temporizador (capítulo 14) y un bucle principal que no se bloquee (capítulo 24).
</details>
