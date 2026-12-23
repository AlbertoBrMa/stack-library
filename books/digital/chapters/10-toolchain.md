# De C al chip

Entre tu `parpadeo.c` y los bits en la flash del ATmega328P hay una cadena de herramientas: preprocesador, compilador, ensamblador, enlazador, un conversor de formato y un programa que habla con el *bootloader* por el cable USB. El IDE de Arduino la esconde detrás de un botón; aquí la recorrerás paso a paso, porque cuando algo falla (el programa no cabe, `avrdude` no conecta, el LED no parpadea al ritmo esperado) el diagnóstico está en uno de esos pasos.

Al terminar sabrás compilar con `avr-gcc`, leer `avr-size` y el ensamblador generado, descifrar un fichero Intel HEX, grabar con `avrdude`, simular con simavr y qué hace Arduino por debajo. También conocerás el `uart.h` con el que todos los programas del libro imprimen por el puerto serie.

## La cadena, paso a paso

El primer programa es el «hola mundo» de la electrónica: el LED «L» de la placa, en PB5 (el pin D13 de Arduino), parpadeando:

```avr
// simular: 1100 ms
#include <avr/io.h>
#include <util/delay.h>

int main(void) {
    DDRB |= _BV(PB5);              // PB5 como salida (capítulo 12)
    for (;;) {
        PORTB ^= _BV(PB5);         // cambia el LED
        _delay_ms(500);
    }
}
```

No imprime nada: el comprobador lo simula 1,1 s. `avr-gcc` hace todo de una vez, pero se puede parar en cada etapa, como en *Cómo funciona un ordenador* (capítulo 15):

```bash
F="-mmcu=atmega328p -DF_CPU=16000000UL -Os -Wall"
avr-gcc $F -E parpadeo.c -o parpadeo.i    # 1. preprocesar
avr-gcc $F -S parpadeo.c -o parpadeo.s    # 2. compilar a ensamblador
avr-gcc $F -c parpadeo.c -o parpadeo.o    # 3. ensamblar a código objeto
avr-gcc -mmcu=atmega328p parpadeo.o -o parpadeo.elf   # 4. enlazar
```

`-mmcu=atmega328p` elige el chip: instrucciones, mapa de memoria, cabeceras de registros y código de arranque. `-DF_CPU=16000000UL` dice a avr-libc a qué frecuencia irá el chip, porque **el compilador no puede saberlo**: `_delay_ms` y el cálculo de baudios cuentan ciclos con él. `-Os` optimiza para ocupar poco.

1. El **preprocesador** expande los `#include` y las macros. De nueve líneas salen 287, casi todas de `avr/io.h`. Al final está tu `main`, con `PORTB` ya convertido en lo que es, una dirección: `(*(volatile uint8_t *)((0x05) + 0x20)) ^= (1 << (5));`. Es el registro mapeado en memoria del capítulo 9, sin magia.
2. El **compilador** traduce a ensamblador AVR (la sección siguiente).
3. El **ensamblador** produce `parpadeo.o`, código máquina con huecos para las direcciones que aún no se conocen.
4. El **enlazador** lo junta con el código de arranque de avr-libc (capítulo 9) y las funciones de biblioteca que uses, asigna direcciones y produce `parpadeo.elf`, que lleva además símbolos e información de depuración que no van al chip.

## Lo que genera el compilador

Este es el `parpadeo.s` real de avr-gcc 16 con `-Os`, recortado a lo que importa:

```asm
main:
	sbi 0x4,5
	ldi r25,lo8(32)
.L2:
	in r24,0x5
	eor r24,r25
	out 0x5,r24
	ldi r24,lo8(1599999)
	ldi r18,hi8(1599999)
	ldi r19,hlo8(1599999)
1:	subi r24,1
	sbci r18,0
	sbci r19,0
	brne 1b
	rjmp .
	nop
	rjmp .L2
```

`DDRB |= _BV(PB5)` es una sola instrucción, `sbi 0x4,5` («pon a 1 el bit 5 del registro de E/S 4»; capítulo 12). `PORTB ^= _BV(PB5)` son tres: leer, XOR con 0x20 y escribir. Y `_delay_ms(500)` no llama a nada: avr-libc lo convierte con `F_CPU` en un número de ciclos y avr-gcc genera un bucle que los gasta, un contador de 24 bits que baja desde 1.599.999 con cinco ciclos por vuelta (`subi`, dos `sbci` y `brne`, que cuesta dos al saltar), más un `rjmp .` y un `nop` para cuadrar:

```python
ciclos_espera = 3 + 1_599_999 * 5 - 1 + 2 + 1   # ldi x3, bucle, rjmp ., nop
print(ciclos_espera)  # => 8000000
print(ciclos_espera / 16e6)  # => 0.5
semiperiodo = ciclos_espera + 3 + 2              # + in, eor, out y rjmp .L2
print(semiperiodo * 2 / 16e6)  # => 1.000000625
```

El parpadeo completo dura 0,6 µs más de un segundo, por las instrucciones que cambian el LED; en la placa, la tolerancia del cristal desvía mucho más (capítulo 4). Pero con un `F_CPU` falso el error es enorme: con `-DF_CPU=8000000UL` en una placa de 16 MHz, el LED parpadea al doble de velocidad.

## Del ELF al fichero HEX

El *bootloader* no entiende ELF: espera los bytes y su dirección. El formato de toda la vida es **Intel HEX**, texto con una línea por bloque. `avr-objcopy` lo extrae del ELF (`-R .eeprom` deja fuera la EEPROM, que se graba aparte):

```bash
avr-objcopy -O ihex -R .eeprom parpadeo.elf parpadeo.hex
```

```text
:100000000C9434000C943E000C943E000C943E0082
:100010000C943E000C943E000C943E000C943E0068
...
:10007000DEBFCDBF0E9440000C944F000C940000E6
:10008000259A90E285B1892785B98FEF29E638E175
:10009000815020403040E1F700C00000F3CFF894D9
:0200A000FFCF90
:00000001FF
```

Cada línea empieza por `:` y sigue en hexadecimal: número de bytes de datos, dirección de 16 bits, tipo de registro (00 = datos, 01 = fin de fichero), los datos y una suma de comprobación. La línea de la dirección 0x80 es justo tu `main`; descifrada en Python:

```python
linea = ":10008000259A90E285B1892785B98FEF29E638E175"
datos = bytes.fromhex(linea[1:])
n, direccion, tipo = datos[0], int.from_bytes(datos[1:3]), datos[3]
carga, suma = datos[4:4 + n], datos[4 + n]
print(n, hex(direccion), tipo)  # => 16 0x80 0
print(carga[:4].hex(" "))  # => 25 9a 90 e2
print(hex(-sum(datos[:-1]) & 0xFF), hex(suma))  # => 0x75 0x75
palabra = int.from_bytes(carga[:2], "little")    # el AVR guarda las palabras al revés
print(hex(palabra), palabra >> 3 & 0x1F, palabra & 7)  # => 0x9a25 4 5
```

La suma de comprobación es el complemento a dos de la suma de los bytes anteriores: si uno se corrompe, no cuadra. Y los dos primeros bytes, 25 9A, son la palabra 0x9A25 en *little endian*: `sbi` con el registro 4 y el bit 5, el `sbi 0x4,5` de antes.

## Cuánto ocupa: `avr-size`

Con 32 KB de flash y 2 KB de RAM, la pregunta «¿cabe?» es diaria. `avr-size` la responde:

```text
$ avr-size parpadeo.elf
   text	   data	    bss	    dec	    hex	filename
    162	      0	      0	    162	     a2	parpadeo.elf
$ avr-size -C --mcu=atmega328p hola.elf
AVR Memory Usage
----------------
Device: atmega328p

Program:     392 bytes (1.2% Full)
(.text + .data + .bootloader)

Data:         46 bytes (2.2% Full)
(.data + .bss + .noinit)
```

- **`text`**: el código y las constantes que se quedan en la flash. De los 162 bytes del parpadeo, 104 son la tabla de vectores; el resto, el arranque y `main`.
- **`data`**: variables inicializadas. Cuentan **dos veces**: ocupan flash (su valor inicial) y RAM (donde se copian al arrancar). Por eso «Program» suma `.text + .data`.
- **`bss`**: variables a cero. Solo RAM.

`hola.elf` es el programa mínimo de la sección de simavr, que imprime una frase. Sus 46 bytes de RAM son 40 de `.data` (la frase, copiada a la RAM como avisó el capítulo 9, y la estructura `FILE` del `uart.h`) y 6 de `.bss` (los punteros `stdin`, `stdout` y `stderr`). Lo que **no** cuenta `avr-size` es la pila, que crece en tiempo de ejecución: «Data: 46 bytes» no quiere decir que sobren 2002. El capítulo 11 enseña a medir lo que queda de verdad.

`avr-size` también dice cuánto cuesta una función. Con avr-gcc 16, un programa con `puts("hola")` ocupa 352 bytes de `text`, y con `printf("%u\n", n)`, 1720: los formatos de `printf` cuestan unos 1,4 KB.

## Grabar: el *bootloader* y `avrdude`

La flash se escribe por la interfaz ISP (sección 28.8), con un programador aparte. Arduino lo evita con un ***bootloader***: un programita al final de la flash (512 bytes en un Uno, capítulo 9) al que salta el chip tras cada reset. Durante un momento escucha la UART; si llega un programa, lo escribe en la flash con la instrucción `spm`; si no, salta a la dirección 0 y arranca el tuyo.

El reset lo da el USB-serie: un condensador une su línea DTR con RESET, y al abrir el puerto el pulso reinicia el chip. Por eso la placa se reinicia cada vez que abres el monitor serie.

En el lado del PC está **`avrdude`** (versión 8.3 en la máquina del autor). Para un Uno:

```bash
avrdude -p m328p -c arduino -P /dev/ttyACM0 -b 115200 -U flash:w:parpadeo.hex:i
```

- `-p m328p`: el chip. `avrdude` lee la firma del capítulo 9 y se niega a seguir si no coincide.
- `-c arduino`: el «programador», aquí el protocolo STK500 versión 1 que habla el *bootloader* Optiboot.
- `-P /dev/ttyACM0`: el puerto. Un Uno oficial aparece como `/dev/ttyACM0`; muchos clones con CH340, como `/dev/ttyUSB0`.
- `-b 115200`: la velocidad del *bootloader*. La del Uno, según `boards.txt` del núcleo AVR de Arduino; un Nano con el *bootloader* antiguo usa 57600.
- `-U flash:w:parpadeo.hex:i`: operación sobre la memoria `flash`, escribir (`w`) este fichero en formato Intel HEX (`i`). `avrdude` verifica después leyendo lo escrito.

La máquina del autor no tiene placa, así que aquí no verás la salida de esta orden; en la avería sí verás errores reales. Sin *bootloader* (un chip nuevo), se graba por ISP en el conector de 2×3 pines: `-c usbasp` con un programador barato, o `-c arduino_as_isp` con otra placa Arduino. Por ISP también se cambian los *fuses*, con los riesgos del capítulo 9.

## El `uart.h` del libro

Casi todos los programas del libro te cuentan algo con `printf`, que aquí sale por la **UART**, el puerto serie del chip, que el USB-serie lleva al PC. Este es el `uart.h` común, idéntico en todos los capítulos:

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

Por encima, porque el capítulo 20 lo explica por dentro:

- **La velocidad** (`BAUD 9600`) se convierte en el divisor `UBRR0` al compilar: `util/setbaud.h` hace la cuenta con `F_CPU` y decide si conviene la doble velocidad (`U2X0`). Si `F_CPU` miente, en el PC verás basura.
- **Escribir** es esperar a que el registro de datos esté libre (bit `UDRE0` de `UCSR0A`) y dejar el carácter en `UDR0`; **leer**, esperar a que llegue uno (`RXC0`) y sacarlo de `UDR0`.
- **`FDEV_SETUP_STREAM`** crea un `FILE` de avr-libc con esas dos funciones; con `stdout` y `stdin` apuntando a él, `printf` y `fgets` funcionan como en el PC.
- La trama queda en la de fábrica de `UCSR0C`: 8 bits, sin paridad, 1 de parada, «8N1» (sección 20.11.4).

Son esperas activas: mientras sale un carácter (algo más de 1 ms a 9600 baudios) la CPU no hace otra cosa; el capítulo 20 lo arregla con interrupciones. Este programa enseña lo que ha calculado `setbaud.h`:

```avr
#include "uart.h"

int main(void) {
    uart_iniciar();
    printf("F_CPU = %lu Hz, %u baudios\n", F_CPU, BAUD);  // => F_CPU = 16000000 Hz, 9600 baudios
    printf("UBRR0 = %u, U2X0 = %u\n", UBRR0, (UCSR0A >> U2X0) & 1);  // => UBRR0 = 103, U2X0 = 0
    printf("UCSR0C = 0x%02X\n", UCSR0C);  // => UCSR0C = 0x06
}
```

UBRR0 = 103 sin doble velocidad: es el valor de la tabla 20-4 de la hoja de datos para 16 MHz y 9600 baudios, con un error del 0,2 %.

## simavr: el chip sin chip

**simavr** es un simulador del AVR de código abierto: carga el ELF, ejecuta las instrucciones ciclo a ciclo y modela los periféricos (puertos, temporizadores, UART, ADC, SPI, TWI…). Su programa de línea de órdenes es `run_avr`:

```text
$ run_avr -m atmega328p -f 16000000 hola.elf
Loaded 352 bytes of Flash data at 0
Loaded 40 bytes of Flash data at 0x160
hola desde el ATmega328P
```

`hola.c` es `uart_iniciar()` y un `printf("hola desde el ATmega328P\n")`, que avr-gcc ha cambiado por un `puts` (por eso ocupa 352 bytes y no 1720). Las dos primeras líneas dicen qué ha cargado en la flash; la tercera es lo que el programa envía por la UART.

Todo el código del libro se ha comprobado con un banco de pruebas propio sobre la biblioteca de simavr, que compara lo impreso con las anotaciones `// =>` y, con directivas al principio del bloque, simula lo que rodea al chip: un tiempo de simulación (`// simular: 1100 ms`), un pulsador, tensiones en el ADC, una EEPROM I2C. «El simulador da 14 ciclos» es una ejecución, no una estimación. Lo que no da es lo analógico: consumos, tiempos de subida, ruido.

Para depurar sin placa, `run_avr -g` espera a un depurador en el puerto 1234 (responde `avr_gdb_init listening on localhost:1234`), y `avr-gdb parpadeo.elf` con `target remote :1234` permite puntos de ruptura y avanzar instrucción a instrucción. `avr-gdb` no está instalado en la máquina del autor: esa parte no está probada.

## Un `Makefile` mínimo

Escribir las órdenes a mano cansa enseguida. Este `Makefile` (probado con GNU make) compila, convierte, enseña el tamaño, graba y simula:

```makefile
MCU    = atmega328p
F_CPU  = 16000000UL
PUERTO = /dev/ttyACM0
CFLAGS = -mmcu=$(MCU) -DF_CPU=$(F_CPU) -std=c17 -Os -Wall -Wextra
PROG   = parpadeo

$(PROG).hex: $(PROG).elf
	avr-objcopy -O ihex -R .eeprom $< $@
	avr-size -C --mcu=$(MCU) $<

$(PROG).elf: $(PROG).c
	avr-gcc $(CFLAGS) -o $@ $<

grabar: $(PROG).hex
	avrdude -p m328p -c arduino -P $(PUERTO) -b 115200 -U flash:w:$<:i

simular: $(PROG).elf
	run_avr -m $(MCU) -f 16000000 $<

.PHONY: grabar simular
```

`make` compila; `make grabar` compila si hace falta y graba; `make simular PROG=hola` simula otro programa. Las líneas de las reglas empiezan por un tabulador, no por espacios.

## Qué hace Arduino por ti

Un *sketch* de Arduino tiene `setup()` y `loop()`, pero el chip sigue necesitando un `main`. Está en el núcleo AVR oficial de Arduino (repositorio ArduinoCore-avr, `cores/arduino/main.cpp`): llama a `init()`, a `setup()` y luego a `loop()` en un bucle infinito (además de `initVariant()`, `serialEventRun()` y el USB de las placas que lo tienen). Lo interesante es `init()`, en `wiring.c`, que en un ATmega328P a 16 MHz:

- Activa las interrupciones (`sei()`).
- Pone el **temporizador 0** en PWM rápido con preescalador 64 y activa su interrupción de desbordamiento: es el reloj de `millis()`, `micros()` y `delay()`.
- Pone los **temporizadores 1 y 2** en PWM de fase correcta de 8 bits, para `analogWrite()`.
- Enciende el **ADC** con preescalador 128 (125 kHz), para `analogRead()`.
- Desconecta la UART que dejó el *bootloader* (`UCSR0B = 0`), para liberar D0 y D1 hasta `Serial.begin()`.

El temporizador 0 desborda cada 64 × 256 ciclos, 1024 µs. Su rutina de interrupción suma 1 ms a un contador de 32 bits y acumula la fracción sobrante (24 µs, guardados divididos entre 8) hasta completar otro milisegundo. Con las constantes de `wiring.c`:

```python
us_por_desbordamiento = 64 * 256 * 1_000_000 // 16_000_000
MILLIS_INC = us_por_desbordamiento // 1000
FRACT_INC = (us_por_desbordamiento % 1000) >> 3
FRACT_MAX = 1000 >> 3
print(us_por_desbordamiento, MILLIS_INC, FRACT_INC, FRACT_MAX)  # => 1024 1 3 125

m = f = saltos = 0
for _ in range(977):                  # 977 desbordamientos: un segundo
    antes = m
    m += MILLIS_INC
    f += FRACT_INC
    if f >= FRACT_MAX:
        f -= FRACT_MAX
        m += 1
    saltos += m - antes == 2
print(m, saltos)  # => 1000 23
```

`millis()` no se desvía a la larga, pero **se salta valores**: 23 por segundo, cuando avanza 2 de golpe. Un `if (millis() == 5000)` puede no cumplirse nunca. Y es un `unsigned long` de 32 bits que vuelve a cero a los 2³² ms, unos 49,7 días (capítulo 24). Al leerlo, desactiva las interrupciones mientras copia los cuatro bytes, por la razón del capítulo 13.

¿Por qué no usar Arduino en el libro? Porque quieres ver lo de debajo: el temporizador 0 ocupado sin pedirlo, `digitalWrite()` traduciendo cada vez el número de pin a puerto y bit (donde `sbi` tarda dos ciclos), un `Serial` con búferes de 64 bytes de envío y 64 de recepción (`HardwareSerial.h`). Es un compromiso razonable para empezar rápido, y cuando un proyecto solo tiene que funcionar, Arduino es una buena herramienta. No he podido medir lo que ocupa un *sketch* con `Serial.print` (no hay entorno de Arduino en la máquina del autor); el IDE lo dice al compilar, con la cuenta de `avr-size`. Lo que aprendas aquí sirve dentro de un *sketch*: es el mismo chip.

## En la mesa

1. Busca el puerto de la placa: `ls /dev/ttyACM* /dev/ttyUSB*` antes y después de enchufarla, o el final de `dmesg`.
2. Tu usuario necesita el grupo del puerto (`ls -l /dev/ttyACM0`): `dialout` en Debian, Ubuntu y Fedora, `uucp` en Arch y derivadas. Añádete con `sudo usermod -aG dialout $USER` (o `uucp`) y vuelve a iniciar sesión.
3. Graba el parpadeo con el `Makefile`: el LED «L», medio segundo encendido y medio apagado. Diez parpadeos deben durar 10 s, con un error invisible para un cronómetro.
4. Graba el programa de los baudios (con `uart.h` junto al `.c`) y abre un terminal a 9600 baudios: `picocom -b 9600 /dev/ttyACM0` (sale con Ctrl+A, Ctrl+X) o `screen /dev/ttyACM0 9600` (Ctrl+A, K). La placa se reinicia al abrir el puerto y verás las tres líneas.

Con el terminal a 19200 verás basura: el PC muestrea los bits a otro ritmo (capítulo 20).

## Avería

`make grabar` falla. Dos errores reales de `avrdude` 8.3 en la máquina del autor:

```text
OS error: cannot open port /dev/ttyUSB9: No such file or directory
Error: unable to open port /dev/ttyUSB9 for programmer arduino
```

```text
OS error: cannot open port /dev/ttyS0: Permission denied
Error: unable to open port /dev/ttyS0 for programmer arduino
```

El tercer caso, que no se puede reproducir sin placa, es que el puerto se abra pero el programador no responda. ¿Qué comprobarías en cada uno?

<details class="ej" markdown="1">
<summary>Solución</summary>

- **No such file or directory**: el puerto no existe. La placa no está enchufada, el cable USB solo lleva alimentación (la causa más tonta y frecuente), falta el controlador del USB-serie del clon o el nombre es otro (`/dev/ttyUSB0` frente a `/dev/ttyACM0`). Mira `dmesg` al enchufar.
- **Permission denied**: tu usuario no está en el grupo del puerto (`uucp` en la máquina del autor, una Arch). Añádete; no uses `sudo avrdude` como arreglo.
- **No responde**: el puerto se abre pero el *bootloader* calla. Otro programa tiene el puerto abierto (un terminal serie); la velocidad no es la de tu *bootloader* (un Nano antiguo usa 57600); la placa no se reinicia (pulsa reset justo al lanzar `avrdude`); o el chip no tiene *bootloader* (grábalo por ISP). Si nada responde por ningún medio, recuerda los *fuses* del capítulo 9.
</details>

## Resumen

- `avr-gcc -mmcu=atmega328p -DF_CPU=… -Os` preprocesa, compila, ensambla y enlaza con el arranque de avr-libc, y da un ELF.
- **`F_CPU` no lo adivina nadie**: `_delay_ms` (un bucle de ciclos contados) y los baudios se calculan con él.
- `avr-objcopy -O ihex` produce el **Intel HEX** que entiende el *bootloader*: líneas con longitud, dirección, tipo, datos y suma de comprobación.
- `avr-size`: `text` (flash), `data` (flash y RAM), `bss` (RAM). La pila no aparece. Un `printf` con formato cuesta unos 1,4 KB.
- El ***bootloader*** escucha la UART tras cada reset; `avrdude -c arduino -p m328p -P … -b 115200 -U flash:w:…:i` le envía el programa. Sin *bootloader*, ISP.
- El **`uart.h`** común conecta `printf` y `fgets` con la UART a 9600 baudios, 8N1, con esperas activas.
- **simavr** ejecuta el ELF ciclo a ciclo; no modela lo analógico.
- Arduino es `main()` + `init()` (temporizadores, ADC, `sei`) + `setup()` + `loop()`; `millis()` usa el desbordamiento del temporizador 0 cada 1024 µs y se salta valores.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Compilas el parpadeo con <code>-DF_CPU=1000000UL</code> y lo grabas en un Uno. ¿Qué verás y por qué?</summary>

El LED parpadeará 16 veces más rápido: unos 31 ms encendido y 31 ms apagado, un temblor de 16 destellos por segundo. `_delay_ms(500)` calcula los ciclos con el `F_CPU` que le das: 500 ms × 1 MHz = 500.000 ciclos. En la placa, que va a 16 MHz de verdad, 500.000 ciclos son 31,25 ms. El compilador no tiene forma de comprobar la frecuencia real: es una promesa tuya. Es un error típico al copiar un `Makefile` de un proyecto con el chip a 1 MHz (los *fuses* de fábrica) o a 8 MHz (las placas de 3,3 V).
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una función en Python que compruebe la suma de todas las líneas de un fichero Intel HEX y diga cuántos bytes de datos contiene.</summary>

Una línea es válida si la suma de todos sus bytes, comprobación incluida, es 0 módulo 256. Solo el tipo 00 lleva datos.

```python
def revisar_hex(texto):
    total = 0
    for numero, linea in enumerate(texto.split(), 1):
        datos = bytes.fromhex(linea.removeprefix(":"))
        if sum(datos) & 0xFF:
            return f"línea {numero}: suma incorrecta"
        if datos[3] == 0x00:
            total += datos[0]
    return total

hexa = """:10008000259A90E285B1892785B98FEF29E638E175
:10009000815020403040E1F700C00000F3CFF894D9
:0200A000FFCF90
:00000001FF"""
print(revisar_hex(hexa))  # => 34
print(revisar_hex(hexa.replace("259A", "259B")))  # => línea 1: suma incorrecta
```

Es lo que hace `avrdude` al leer el fichero: un byte cambiado se detecta. La suma no corrige, y dos errores que se compensen pasarían, pero para líneas de 16 bytes basta.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te genera un <i>sketch</i> que comprueba <code>if (millis() % 1000 == 0) { enviar(); }</code> dentro de <code>loop()</code> para enviar un dato cada segundo. A veces no envía nada durante varios segundos y otras envía dos veces. Explica las dos cosas.</summary>

Silencios: `millis()` se salta 23 valores de cada 1000, y algunos múltiplos de 1000 caen entre ellos; además, si `loop()` tarda más de 1 ms (el propio `enviar()`, a 9600 baudios, tarda más de un milisegundo por carácter), salta del 999 al 1001 sin mirar el 1000. Envíos dobles: si `loop()` es rápido, pasa varias veces por el mismo milisegundo. La forma correcta es recordar cuándo se envió y comparar la diferencia: `if (millis() - antes >= 1000) { antes += 1000; enviar(); }`, con aritmética sin signo para que funcione también cuando el contador vuelve a cero (capítulo 24).
</details>
