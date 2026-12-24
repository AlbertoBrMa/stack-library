# Qué hay dentro de un microcontrolador

Hasta aquí has montado la lógica con chips sueltos, y cada cambio de comportamiento pedía recablear. Un **microcontrolador** mete en un solo chip una CPU, sus memorias y un puñado de circuitos especializados (temporizadores, puertos serie, un convertidor analógico), y el comportamiento pasa a ser un programa: el contador del capítulo 8 se convierte en una variable y una línea de C.

Este capítulo abre la caja del **ATmega328P**, el chip de un Arduino Uno o Nano, partiendo de la CPU de juguete de *Cómo funciona un ordenador* (capítulos 8–10): sus tres memorias, sus 32 registros, los periféricos que se gobiernan escribiendo en direcciones de memoria, los *fuses* que lo configuran antes de tu programa y lo que pasa entre el reset y `main`. Al terminar sabrás abrir su hoja de datos de 653 páginas por la página que necesitas.

## De la CPU del libro a un chip de verdad

La CPU T16 tenía cuatro registros y una memoria de 256 palabras para todo. Un ordenador pone la CPU en un chip y la memoria y los periféricos en otros, unidos por buses. Un microcontrolador lo mete todo dentro:

![Diagrama de bloques del ATmega328P. Dentro del chip, la flash de 32 KB, con el programa, alimenta a la CPU AVR (32 registros y la ALU) por su propio camino. La CPU, la SRAM de 2 KB y la EEPROM de 1 KB se comunican en ambos sentidos con el bus de datos de 8 bits. Debajo del bus, también conectados en ambos sentidos, están los periféricos: los puertos B, C y D, los temporizadores 0, 1 y 2, los puertos serie (UART, SPI y TWI), el ADC de 10 bits y otros más. Los puertos, los temporizadores y los puertos serie llegan a las patillas en ambos sentidos; al ADC le llegan entradas desde las patillas.](figures/09-atmega328p-blocks.svg "El ATmega328P: CPU, memorias y periféricos en un solo chip")

Las cifras salen de la primera página de la hoja de datos de Microchip («ATmega48A/PA/88A/PA/168A/PA/328/P», DS40002061B, *Features*): 32 KB de flash, 2 KB de SRAM, 1 KB de EEPROM, 23 líneas de E/S, dos temporizadores de 8 bits y uno de 16, seis canales de PWM, un ADC de 10 bits (6 canales en la cápsula DIP, 8 en las de montaje superficial), USART, SPI, un bus compatible con I2C, *watchdog* y comparador analógico. Funciona de 1,8 a 5,5 V, y hasta 20 MHz con más de 4,5 V. En un Arduino va a 5 V y 16 MHz, la configuración de todo el libro.

Sin sistema operativo, memoria virtual ni caché, cada instrucción tarda un número de ciclos fijo: por eso puedes decir «este pin cambia 1,25 µs después de esa interrupción» y que sea verdad siempre.

## Tres memorias con tres trabajos

El AVR es una **arquitectura Harvard** (sección 7.1): programa y datos en memorias separadas, con buses separados, así que la CPU lee la siguiente instrucción mientras ejecuta la actual.

- **Flash (32 KB)**: el programa. No se borra al apagar; se reescribe al grabar, con 10.000 ciclos garantizados. Se organiza en palabras de 16 bits, el tamaño de casi todas las instrucciones.
- **SRAM (2 KB)**: las variables y la pila. Se pierde al apagar. Un búfer de 512 bytes ya es la cuarta parte: el capítulo 11 enseña a vivir con eso.
- **EEPROM (1 KB)**: datos que deben sobrevivir a un apagado, como una calibración. Se escribe byte a byte, en milisegundos, y aguanta al menos 100.000 escrituras por posición (sección 8.4).

La separación tiene una consecuencia en cada programa: una constante como `"hola"` está en la flash, pero C espera encontrarla en la memoria de datos, así que avr-gcc la copia a la SRAM al arrancar y gasta RAM. El capítulo 11 enseña a dejarla en la flash.

## Los 32 registros y el reloj

Donde T16 tenía cuatro registros, el AVR tiene **32 registros de 8 bits**, R0 a R31 (sección 7.4), y la ALU opera entre dos de ellos en un solo ciclo. Seis se emparejan en tres punteros de 16 bits, **X** (R27:R26), **Y** (R29:R28) y **Z** (R31:R30). Junto a ellos, el registro de estado **SREG**, con los indicadores de siempre y el bit I, que habilita las interrupciones (capítulo 13).

La CPU va al ritmo del reloj y, con su segmentación de una etapa, llega a **1 MIPS por MHz** (sección 7.6): a 16 MHz, un ciclo dura 62,5 ns y la mayoría de las instrucciones tardan uno; los saltos, las llamadas y los accesos a la SRAM, dos o más.

Lo puedes comprobar sin osciloscopio. El temporizador 1 (capítulo 14) es un contador de 16 bits que, con `TCCR1B = _BV(CS10)`, suma uno por ciclo de reloj: lo lees antes y después de diez `nop` (no hacer nada) y restas. Primero, el `uart.h` común que presenta el capítulo 10, para que `printf` salga por el puerto serie:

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
#include "uart.h"

int main(void) {
    uart_iniciar();
    TCCR1B = _BV(CS10);            // temporizador 1: +1 por ciclo de reloj
    uint16_t t0 = TCNT1;
    __asm__ volatile("nop\n nop\n nop\n nop\n nop\n nop\n nop\n nop\n nop\n nop");
    uint16_t t1 = TCNT1;
    __asm__ volatile("" ::: "memory");
    uint16_t t2 = TCNT1;           // dos lecturas seguidas: el coste de medir
    printf("con 10 nop: %u ciclos\n", t1 - t0);  // => con 10 nop: 14 ciclos
    printf("sin nada: %u ciclos\n", t2 - t1);  // => sin nada: 4 ciclos
}
```

Diez `nop`, diez ciclos: los cuatro que sobran son la propia medida (dos `lds` de dos ciclos). El simulador simavr, con el que se ha comprobado todo el código del libro, es exacto en ciclos, y en tu placa saldrá lo mismo; lo que cambia es cuánto dura un ciclo, según la tolerancia del cristal (capítulo 4).

## Los periféricos y los registros mapeados en memoria

No hay una instrucción «enciende el pin 13». Cada periférico expone unos **registros**: biestables (capítulo 4) que se escriben desde el bus de datos como si fueran memoria y cuyas salidas mueven el hardware. Escribir en `PORTB` es escribir en los biestables de los ocho pines del puerto B.

La figura 8-3 de la hoja de datos da el **mapa de la memoria de datos**:

![Mapa de la memoria de datos del ATmega328P, con la dirección 0 arriba. De 0x0000 a 0x001F, los 32 registros de la CPU, R0..R31; desde 0x0020, los 64 registros de E/S (PORTB, SREG, SPL…); desde 0x0060, los 160 registros de E/S extendida (UDR0, TCCR1B…); y de 0x0100 a 0x08FF, los 2048 bytes de SRAM, para las variables y la pila.](figures/09-atmega328p-data-memory.svg "La memoria de datos: registros, E/S y SRAM en un solo espacio de direcciones")

Hasta los 32 registros de la CPU tienen dirección. Los 64 primeros de E/S tienen además una dirección «de E/S» (la de datos menos 0x20) para las instrucciones cortas `in` y `out`; los de 0x60 en adelante solo se alcanzan con `lds`/`sts`. En C da igual: `PORTB` es una macro de avr-libc que se expande, más o menos, a `*(volatile uint8_t *)0x25`, y el compilador elige la instrucción. El `volatile` le prohíbe saltarse o reordenar esos accesos, porque no son memoria normal (capítulo 11). En el programa de la sección siguiente, un puntero cualquiera a la dirección 0x25 basta para cambiar `PORTB`: en la placa, eso enciende el LED de PB5 (el pin D13 de Arduino).

## La ficha del chip, leída por él mismo

Cada AVR lleva grabados tres **bytes de firma** que lo identifican y que el programa puede leer (sección 27.8.10); la tabla 28-10 da los del ATmega328P: 0x1E, 0x95 y 0x0F. Con la misma técnica (sección 27.8.9) se leen los *fuses*. Este programa imprime su propia ficha:

```avr
#include "uart.h"
#include <avr/boot.h>

uint8_t con_valor = 42;            // variable inicializada: sección .data
uint8_t sin_valor[10];             // sin inicializar: sección .bss, a cero
extern char __data_start, __bss_start, __bss_end;

int main(void) {
    uint16_t pila = SP;            // puntero de pila al entrar en main
    uart_iniciar();
    DDRB = _BV(PB5);                         // PB5 como salida (capítulo 12)
    *(volatile uint8_t *)0x25 = _BV(PB5);    // escribir en la dirección 0x25...
    printf("PORTB 0x%02X en 0x%02X\n", PORTB, (unsigned)&PORTB);  // => PORTB 0x20 en 0x25
    printf("firma %02X %02X %02X\n", boot_signature_byte_get(0),
           boot_signature_byte_get(2), boot_signature_byte_get(4));  // => firma 1E 95 0F
    printf("fuses %02X %02X\n", boot_lock_fuse_bits_get(GET_LOW_FUSE_BITS),
           boot_lock_fuse_bits_get(GET_HIGH_FUSE_BITS));  // => fuses 62 D9
    printf("pila 0x%04X, RAMEND 0x%04X\n", pila, RAMEND);  // => pila 0x08FD, RAMEND 0x08FF
    printf("tipos: int %u, long %u, puntero %u\n", sizeof(int), sizeof(long), sizeof(void *));  // => tipos: int 2, long 4, puntero 2
    printf(".data en %p, .bss en %p-%p\n", &__data_start, &__bss_start, &__bss_end);  // => .data en 0x100, .bss en 0x1b2-0x1c2
    printf("%u %u\n", con_valor, sin_valor[3]);  // => 42 0
}
```

Hay mucho que leer en esas seis líneas:

- La **firma** es la de la tabla 28-10; `avrdude` la comprueba antes de grabar (capítulo 10).
- Los ***fuses*** 0x62 y 0xD9 son los de fábrica (tablas 28-8 y 28-9), que es lo que modela el simulador. Un Uno dará 0xFF y 0xDE, según el `boards.txt` del núcleo AVR oficial de Arduino.
- La **pila** empieza en RAMEND (0x08FF) y crece hacia abajo (sección 7.5); al entrar en `main` ya guarda la dirección de retorno.
- `int` y los punteros ocupan **2 bytes**: el capítulo 11 explica los errores que trae eso.
- Las variables empiezan en 0x100, el principio de la SRAM. `.data` ocupa 0xB2 bytes (178), mucho más que el byte de `con_valor`: ahí están las cadenas de formato de los `printf`, copiadas a la RAM. Es el problema de las tres memorias, medido.

## Los *fuses*: la configuración de antes del programa

Hay decisiones que deben estar tomadas antes de la primera instrucción: de dónde sale el reloj, dónde empieza a ejecutar el chip, si el pin de reset es un reset. Se guardan en tres bytes no volátiles, los ***fuses*** (sección 28.2), que se escriben con un programador, no desde tu programa. Ojo: un bit de *fuse* **programado vale 0**.

Los más importantes del ATmega328P:

| Byte | Bits | Qué deciden |
|---|---|---|
| Bajo | CKSEL3..0, SUT1..0 | Fuente de reloj (tabla 9-1) y tiempo de arranque |
| Bajo | CKDIV8 | Dividir el reloj entre 8 al arrancar |
| Alto | BOOTSZ1..0, BOOTRST | Tamaño de la zona del *bootloader* y si el reset salta a ella |
| Alto | SPIEN, RSTDISBL, WDTON | Programación por SPI, reset como pin, *watchdog* fijo |
| Extendido | BODLEVEL2..0 | Umbral del detector de caída de tensión (tabla 29-12) |

De fábrica, el chip usa su oscilador RC interno de 8 MHz dividido entre 8: 1 MHz, que funciona sin componentes externos (sección 9.2.1). Este decodificador aplica las tablas 9-1 y 27-13:

```python
def fuente(cksel):
    if cksel >= 0b1000:
        return "cristal de bajo consumo"
    if cksel in (0b0110, 0b0111):
        return "cristal de oscilación completa"
    if cksel in (0b0100, 0b0101):
        return "cristal de baja frecuencia"
    otras = {0b0000: "reloj externo en XTAL1", 0b0010: "RC interno de 8 MHz",
             0b0011: "RC interno de 128 kHz"}
    return otras.get(cksel, "reservado")

def fuse_bajo(valor):
    divide = not (valor >> 7) & 1          # CKDIV8 programado = 0
    return fuente(valor & 0x0F) + (", entre 8" if divide else "")

def zona_arranque(alto):
    palabras = 256 << (3 - ((alto >> 1) & 0b11))   # BOOTSZ, tabla 27-13
    return palabras * 2, not alto & 1              # bytes, ¿salta el reset?

print(fuse_bajo(0x62))  # => RC interno de 8 MHz, entre 8
print(fuse_bajo(0xFF))  # => cristal de bajo consumo
print(zona_arranque(0xDE))  # => (512, True)
print(32768 - zona_arranque(0xDE)[0])  # => 32256
```

El Uno usa un cristal o resonador externo de 16 MHz sin dividir y reserva 512 bytes al final de la flash para el *bootloader*, con BOOTRST programado para que el reset salte allí: por eso caben 32.256 bytes de programa (`uno.upload.maximum_size=32256` en `boards.txt`). El byte extendido 0xFD pone el detector de caída de tensión en 2,7 V típicos.

Este libro **no cambia los *fuses***: el *bootloader* no puede tocarlos. Pero son la causa de la avería más temida, la del final del capítulo.

## Del reset a `main`

Cuando se suelta el reset (al encender, con el botón, por el *watchdog* o por caída de tensión: sección 11.2), el chip pone sus registros de E/S en su valor inicial, con los pines como entradas, espera el tiempo de arranque de los *fuses* SUT y empieza a ejecutar en la dirección 0 (o en el *bootloader*, con BOOTRST). El registro MCUSR guarda la causa (capítulo 26).

En la dirección 0 no está tu `main`. Está la **tabla de vectores**: 26 instrucciones de salto, una para el reset y otra para cada fuente de interrupción (tabla 12-6). Este es el desensamblado real (`avr-objdump -d`) de un programa mínimo compilado con avr-gcc 16; he recortado los vectores repetidos, los contadores de los bucles y las etiquetas locales:

```asm
00000000 <__vectors>:
   0:	0c 94 34 00 	jmp	0x68	; 0x68 <__ctors_end>
   4:	0c 94 51 00 	jmp	0xa2	; 0xa2 <__bad_interrupt>
   ...
00000068 <__ctors_end>:
  68:	11 24       	eor	r1, r1
  6a:	1f be       	out	0x3f, r1	; 63
0000006c <__init_sp>:
  6c:	cf ef       	ldi	r28, 0xFF	; 255
  6e:	d8 e0       	ldi	r29, 0x08	; 8
  70:	de bf       	out	0x3e, r29	; 62
  72:	cd bf       	out	0x3d, r28	; 61
00000074 <__do_copy_data>:
  ...
  80:	05 90       	lpm	r0, Z+
  82:	0d 92       	st	X+, r0
  ...
0000008a <__do_clear_bss>:
  ...
  92:	1d 92       	st	X+, r1
  ...
0000009a <__call_main>:
  9a:	0e 94 53 00 	call	0xa6	; 0xa6 <main>
  9e:	0c 94 5e 00 	jmp	0xbc	; 0xbc <_exit>
000000bc <_exit>:
  bc:	f8 94       	cli
000000be <__stop_program>:
  be:	ff cf       	rjmp	.-2      	; 0xbe <__stop_program>
```

Es el **código de arranque** de avr-libc, el `_start` de *Cómo funciona un ordenador* (capítulo 15), y hace cuatro cosas:

1. Pone R1 a cero (avr-gcc lo usa como «registro que siempre vale 0») y borra SREG (dirección de E/S 0x3F).
2. Carga el **puntero de pila** con RAMEND, 0x08FF (`out 0x3e` y `out 0x3d` son SPH y SPL).
3. **Copia `.data`**: el valor inicial de las variables está en la flash, porque la SRAM se pierde al apagar, y el bucle lo copia con `lpm r0, Z+` (leer de la flash) y `st X+, r0` (escribir en la SRAM).
4. **Pone `.bss` a cero** escribiendo R1 en cada byte: lo garantiza el estándar de C, pero alguien tiene que hacerlo.

Luego llama a `main`. Si `main` vuelve, `_exit` desactiva las interrupciones y se queda en un bucle eterno (el simulador lo da por terminado). Y los vectores sin rutina saltan a `__bad_interrupt`, que salta a 0: una interrupción habilitada sin su rutina reinicia el programa (capítulo 13). Nada de esto es de Arduino: lo pone avr-libc en cualquier programa en C para AVR.

## Cómo leer una hoja de datos de 653 páginas

La hoja de datos es la fuente de la verdad, y está escrita para consultarse, no para leerse de corrido. Su estructura se repite en casi todos los fabricantes:

- **Las primeras páginas** (*Features*, *Pin Configurations*): qué tiene el chip y qué funciones tiene cada patilla (PB3 es también MOSI y OC2A).
- **Un capítulo por bloque** (CPU, memorias, reloj, cada periférico): cómo funciona, con diagramas, y al final, siempre, ***Register Description***, bit a bit. Es lo que más consultarás.
- **El resumen de registros** (sección 36): todos los registros con su dirección y sus bits. Ideal para descifrar un `TCCR1B = 0x0A` de código ajeno.
- **Características eléctricas** (secciones 29 y 30): los **máximos absolutos**, que no se deben alcanzar nunca (40 mA por pin), y las condiciones **garantizadas** (la salida alta supera 4,2 V con 20 mA, tabla 30-1).
- **Características típicas** (sección 31): curvas medidas en unos cuantos ejemplares. Orientativas, no garantías.
- **Erratas**: los fallos conocidos del silicio, en un documento aparte (sección 40).

Describe una **familia** (48A, 88A, 168A, 328P…): busca la tabla de tu modelo. Y lee las notas al pie, donde suelen estar los límites de verdad.

## En la mesa

Localiza los bloques de tu placa (Uno, Nano o clon), sin encenderla:

1. **El microcontrolador**: el chip de 28 patillas (DIP) o el cuadrado de 32 (TQFP). La serigrafía debe decir ATMEGA328P; algunos clones llevan un 328PB u otro, que no es lo mismo.
2. **El oscilador de 16 MHz**: un cristal metálico o un resonador cerámico, junto a XTAL1 y XTAL2 (PB6 y PB7). Un resonador es menos preciso que un cristal (mira la hoja de datos del componente si lo identificas), y eso afecta a los tiempos y a la UART (capítulo 20).
3. **El USB-serie** junto al conector USB (un ATmega16U2 en un Uno oficial; un CH340 o similar en muchos clones): une el PC con la UART del ATmega (PD0 y PD1).
4. **El regulador** de 5 V, el **LED de encendido** y el **LED «L»**, conectado a PB5 (D13).
5. **El conector ICSP** de 2×3 pines: MISO, SCK, MOSI, RESET, VCC y GND, para programar el chip sin *bootloader*.
6. **El pulsador de reset**, que lleva la patilla RESET a masa.

Con el capítulo 10, graba el programa de la ficha: la firma debe ser 1E 95 0F y los *fuses*, FF DE en un Uno (en un Nano, DA de *fuse* alto); el LED «L» se enciende. Si la firma es otra, tu chip no es un 328P.

## Avería

Un compañero ha escrito con un programador ISP el *fuse* bajo con 0xE0 en vez de 0xFF. Desde entonces la placa no responde: `avrdude` por USB no conecta, el LED «L» no parpadea al pulsar reset y por ISP lee la firma 00 00 00. Hay 5,0 V entre VCC y GND. ¿Qué ha pasado y cómo se recupera?

<details class="ej" markdown="1">
<summary>Solución</summary>

0xE0 es 1110 0000: CKSEL3..0 = 0000, **reloj externo** según la tabla 9-1. El chip espera una onda cuadrada en XTAL1 y ha desconectado el amplificador que hacía oscilar al cristal, así que no tiene reloj: no ejecuta el *bootloader* ni atiende al ISP, que también necesita «un reloj válido según los *fuses* CKSEL» (sección 28.8). No está roto: está parado.

Se recupera dándole ese reloj: con otra placa, saca por un pin una onda cuadrada de 1–8 MHz con un temporizador (capítulo 14) y llévala a XTAL1, con las masas unidas. Entonces el ISP responde, siempre que su reloj SCK sea lento (la sección 28.8 pide más de 2 ciclos de CPU por semiperiodo: en `avrdude`, la opción `-B`). Reescribe el *fuse* bajo con 0xFF y quita el reloj externo. Con RSTDISBL programado ni eso bastaría: haría falta la programación de alta tensión (sección 28.7).
</details>

## Resumen

- Un microcontrolador es una CPU con sus memorias y periféricos en un chip. El ATmega328P: 32 KB de flash, 2 KB de SRAM, 1 KB de EEPROM, a 5 V y 16 MHz en un Arduino.
- **Arquitectura Harvard**: programa en la flash y datos en la SRAM. Las constantes de C se copian a la RAM por defecto.
- 32 registros de 8 bits (X, Y y Z son punteros); casi todas las instrucciones duran un ciclo de 62,5 ns.
- Los periféricos se gobiernan con **registros mapeados en memoria**: escribir en `PORTB` (0x25) mueve pines.
- Los ***fuses*** (programado = 0) configuran el reloj, el *bootloader*, el reset y el detector de caída de tensión. Un Uno: cristal de 16 MHz y *bootloader* de 512 bytes.
- Antes de `main`, el código de arranque de avr-libc pone R1 a 0, carga la pila, copia `.data` desde la flash y pone `.bss` a cero.
- La hoja de datos se consulta por bloques; distingue las garantías eléctricas de las curvas típicas.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué una variable global sin inicializar vale 0 al empezar <code>main</code> y una local no?</summary>

La global va a la sección `.bss`, y el código de arranque de avr-libc (`__do_clear_bss`) escribe R1, que vale 0, en cada uno de sus bytes antes de llamar a `main`: el estándar de C exige que valga 0 y alguien lo cumple. La local vive en la pila o en un registro, que se reutiliza en cada llamada y conserva lo que dejó la anterior; nadie la inicializa si tú no lo haces.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula cuánta flash puede ocupar tu programa en un Nano con <i>fuse</i> alto 0xDA y por qué es distinto del Uno.</summary>

0xDA = 1101 1010: BOOTSZ1..0 = 01, que según la tabla 27-13 reserva 1024 palabras (2048 bytes). Quedan 30.720 bytes, el `upload.maximum_size` del Nano en `boards.txt`.

```python
alto = 0xDA
bootsz = (alto >> 1) & 0b11
palabras = 256 << (3 - bootsz)
print(bootsz, palabras * 2, 32768 - palabras * 2)  # => 1 2048 30720
```

El Nano reserva cuatro veces más que el Uno aunque hoy los dos usan el mismo Optiboot (`boards.txt`): los Nano antiguos llevaban un *bootloader* más grande.
</details>

<details class="ej" markdown="1">
<summary>3. Un programa con un búfer global <code>uint8_t registro[1500] = {1};</code> se comporta de forma errática. Razona qué pasa en el arranque y en la SRAM.</summary>

Con inicializador, el búfer va a `.data`: sus 1500 bytes se guardan en la flash y el código de arranque los copia a la SRAM. Con las cadenas de los `printf` y el resto de variables, quedan unos pocos cientos de bytes para la pila, que empieza en 0x08FF y crece hacia abajo. En cuanto las llamadas anidadas bajen lo bastante, la pila pisa el final del búfer, o el programa escribe en el búfer encima de direcciones de retorno: comportamiento errático y reinicios. `avr-size` (capítulo 10) habría avisado, y el capítulo 11 enseña a medir la RAM libre. Quitar el `= {1}` lo movería a `.bss` y ahorraría flash, pero no RAM: el problema es el tamaño.
</details>
