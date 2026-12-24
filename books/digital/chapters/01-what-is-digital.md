# Qué es la electrónica digital

En *Circuitos* trabajaste con tensiones que podían valer cualquier cosa: 2,88 V en un divisor, una exponencial que sube hacia 9 V, una senoide. Ahora vas a decidir que solo te importan dos valores, «alto» y «bajo», y a construir encima todo lo demás: puertas, biestables, contadores y, al final, un microcontrolador que ejecuta tu C y mueve pines. Parece una pérdida, y es justo lo contrario: es lo que permite que una señal atraviese mil etapas sin degradarse.

Este capítulo explica por qué funciona esa decisión, qué significa de verdad «un 1» en un cable (un rango de tensiones, no un número), qué es un microcontrolador comparado con tu ordenador y cómo vas a trabajar con el libro: el material, la cadena de herramientas y el primer programa, que enciende el LED de la placa y se ejecuta en un simulador del chip.

## Por qué digital: el ruido no se acumula

Imagina que mandas la lectura de un sensor, 3,0 V, a través de diez etapas: cables, amplificadores, conectores. Cada una añade unos cientos de milivoltios de ruido. En una señal **analógica**, el valor *es* la información, y cada error se suma al anterior: nadie en la cadena sabe cuál era el valor bueno. En una señal **digital**, la información es solo si la tensión está arriba o abajo, y cada etapa puede **regenerarla**: si le llega algo por encima de la mitad, entrega una tensión alta limpia; si no, una baja limpia.

```python
ruido = [0.3, -0.2, 0.25, 0.3, -0.1, 0.3, 0.2, -0.3, 0.3, 0.25]

analogica = 3.0
for r in ruido:
    analogica = analogica + r
print(round(analogica, 2))  # => 4.3

def regenera(v):
    return 5.0 if v > 2.5 else 0.0

digital = 5.0
for r in ruido:
    digital = regenera(digital + r)
print(digital)  # => 5.0
```

La analógica llega con 1,3 V de error, un 43 %; la digital, intacta. Esa es la idea entera: **cada puerta es un pequeño amplificador que satura**, y al saturar borra el ruido (el inversor CMOS del capítulo 2 es exactamente eso).

Tiene un precio: el error no puede superar el **margen**. Con un ruido de 2,6 V, la regeneración decide mal, y el error es total:

```python
print(regenera(5.0 - 2.6), regenera(0.0 + 2.6))  # => 0.0 5.0
```

Lo digital es inmune al ruido *pequeño* y catastrófico con el grande; medio libro trata de mantener el ruido por debajo del margen.

## El 0 y el 1 son rangos de tensión

Una salida cargada no da 5 V, sino 4,3; una pista pierde algo y el ruido suma y resta. Por eso cada familia lógica define **rangos**, en dos sitios:

- La **salida** garantiza su nivel bajo por debajo de **V_OL** y el alto por encima de **V_OH** (con una corriente de carga concreta).
- La **entrada** garantiza que lee 0 por debajo de **V_IL** y 1 por encima de **V_IH**.

Entre V_IL y V_IH queda una **zona prohibida**: la entrada puede leer cualquier cosa, o quedarse a medias y consumir corriente (capítulo 2). Estos son los números del 74HC04 de Texas Instruments (hoja de datos SCLS078H, tablas 6.3 y 6.5) a 4,5 V, con 4 mA de carga en la salida:

![Diagrama de niveles de tensión del 74HC04 a 4,5 V, con un eje vertical de 0 a 4,5 V y dos columnas. La columna «la salida garantiza» tiene una banda "1" entre V_OH = 3,98 V y 4,5 V y una banda "0" entre 0 V y V_OL = 0,26 V. La columna «la entrada lee» tiene "1" seguro entre V_IH = 3,15 V y 4,5 V, una zona prohibida entre V_IL = 1,35 V y 3,15 V, y "0" seguro entre 0 y 1,35 V. Entre las columnas, dos flechas marcan los márgenes de ruido: 0,83 V entre 3,98 y 3,15 V, y 1,09 V entre 0,26 y 1,35 V.](figures/01-hc04-logic-levels.svg "Lo que garantiza una salida y lo que exige una entrada del 74HC04 a 4,5 V")

La distancia entre lo que la salida garantiza y lo que la entrada exige es el **margen de ruido**: 3,98 − 3,15 = 0,83 V en el nivel alto y 1,35 − 0,26 = 1,09 V en el bajo. Es lo que una conexión puede gastar en ruido sin equivocarse. El capítulo 2 saca estos números de dentro del transistor y explica por qué mezclar chips de 3,3 V y de 5 V da problemas: sus rangos no encajan.

## Microcontrolador y ordenador

Un **microcontrolador** es la CPU de *Cómo funciona un ordenador* (capítulos 8 y 9) con todo lo demás en el mismo chip: memoria de programa, de datos y **periféricos** que hablan con el mundo eléctrico. El ATmega328P de Microchip, el de un Arduino Uno o Nano, tiene según su hoja de datos (DS40002061B, «Features»):

- Una CPU AVR de 8 bits con 32 registros, casi todo en un ciclo (hasta 20 MHz; en las placas, 16 MHz).
- 32 KB de **flash** para el programa, 2 KB de **SRAM** para los datos y 1 KB de **EEPROM** para lo que deba sobrevivir a un apagado.
- 23 pines de entrada y salida, tres temporizadores, seis canales de PWM, un ADC de 10 bits, UART, SPI, I2C, *watchdog* y comparador analógico.

No tiene sistema operativo, ni memoria virtual, ni caché (*Sistemas operativos*): tu programa es lo único que corre, arranca microsegundos después de recibir alimentación y escribir un bit de un registro pone 5 V en una patilla en el ciclo siguiente. Una Raspberry Pi con Linux tarda segundos en arrancar y no garantiza cuándo atenderá un pin; el microcontrolador del teclado de tu PC o el que vigila los ventiladores de la placa base responde siempre, en microsegundos, con miliamperios. Su programa, grabado en la flash, es el **firmware**.

## El mapa del libro

La **parte I** (capítulos 1–8) es la lógica vista eléctricamente: lo que *Cómo funciona un ordenador* trataba como ceros y unos ideales, ahora con tensiones, corrientes y retardos, hasta un contador con display sin microcontrolador. La **II** (9–15) abre el ATmega328P: de C al chip, pines, interrupciones, temporizadores. La **III** (16–18) trata lo analógico desde el chip; la **IV** (19–23), el analizador lógico, UART, SPI e I2C; la **V** (24–28), el firmware de verdad: arquitectura sin esperas, un RTOS por dentro, bajo consumo y el salto a 32 bits. Cada parte acaba en un proyecto.

## Cómo se trabaja en este libro

Cada capítulo con hardware tiene una sección **«En la mesa»** (qué montar, en qué pines y qué valor esperar, con su margen) y una **avería**: un síntoma con sus medidas y la solución plegada. Saber leer el síntoma (el LED que brilla poco, el contador que salta de tres en tres) vale tanto como el montaje.

**Nada de este libro está medido en una placa.** Los cálculos van en Python, los circuitos en ngspice y el código del ATmega328P se ha compilado con avr-gcc y ejecutado en **simavr**, un simulador del chip exacto en ciclos que modela los periféricos principales; la salida que cada ejemplo imprime por la UART está comprobada automáticamente. simavr no modela los tiempos eléctricos (un pin pasa de 0 a 5 V de golpe), ni el consumo, ni el ruido: eso sale de ngspice o de la hoja de datos, y se dirá en cada caso.

## El material

- **Una placa con ATmega328P** (Arduino Uno o Nano, o un clon): el chip, su reloj de 16 MHz, el regulador de 5 V y un conversor **USB-serie** que sirve para grabar el programa y para ver la UART en el PC.
- **Placa de prototipos, cables, LED, resistencias y pulsadores**, como en *Circuitos*.
- **Chips 74HC**: 00, 02, 04, 08, 14, 32, 74, 86, 138, 151, 161 y 595, la lógica de la parte I hecha chip.
- Un display de 7 segmentos, un MOSFET de nivel lógico o un BJT, el NTC de 10 kΩ y la LDR del proyecto 12 de *Circuitos*, un ventilador de 5 V con tacómetro (3 o 4 hilos) y una EEPROM I2C 24C02 (o 24LC02).
- **Un analizador lógico USB barato compatible con sigrok**: el multímetro de lo digital. El multímetro da una tensión media; el analizador enseña qué hizo cada pin en cada microsegundo y traduce los bytes de un bus (capítulo 19).
- **El multímetro**. El osciloscopio (*Circuitos*, capítulo 20) es opcional.

## La cadena de herramientas

El programa se compila en tu PC con un **compilador cruzado**: un gcc que corre en x86-64 y genera código AVR. Son cuatro piezas: **avr-gcc** (el compilador), **avr-binutils** (ensamblador, enlazador, `avr-objcopy`, `avr-size`, `avr-objdump`), **avr-libc** (la biblioteca C, con las cabeceras que dan nombre a cada registro, `<avr/io.h>`, las esperas de `<util/delay.h>` y un `printf` pequeño) y **avrdude**, que habla con el *bootloader* de la placa para grabar. Los nombres de paquete, comprobados en los buscadores de cada distribución en diciembre de 2026:

```bash
sudo apt install gcc-avr binutils-avr avr-libc avrdude     # Debian y Ubuntu
sudo dnf install avr-gcc avr-binutils avr-libc avrdude     # Fedora
sudo pacman -S avr-gcc avr-binutils avr-libc avrdude       # Arch y derivadas
```

El libro usa **avr-gcc 16.2, avr-libc 2.3.2 y avrdude 8.3** (los de Arch); Debian 13 trae gcc-avr 14.2, avr-libc 2.2.1 y avrdude 7.1, que sirven igual para este libro (algún aviso o algún byte de diferencia). simavr no hace falta para seguirlo; el capítulo 10 explica cómo usarlo.

## Primer contacto: encender el LED

Las placas Uno y Nano llevan un LED en el pin **PB5** del chip, que en la serigrafía se llama **D13** (`LED_BUILTIN 13` en `variants/standard/pins_arduino.h` del núcleo de Arduino). PB5 es el bit 5 del puerto B: el chip agrupa sus pines en puertos de 8 bits (B, C y D) y cada puerto se gobierna con registros de 8 bits, un bit por pin. Para encender el LED bastan dos:

- **DDRB** (*data direction register*): un 1 en el bit 5 hace de PB5 una **salida**.
- **PORTB**: con el pin como salida, un 1 en el bit 5 lo pone a 5 V.

![Esquema eléctrico: la patilla PB5 (D13) del ATmega328P va a una resistencia R, cuyo valor depende del modelo de placa, y de ella al ánodo del LED de la placa, con el cátodo a 0 V (masa).](figures/01-pb5-led.svg "El LED de la placa, en PB5 (D13), con su resistencia")

```avr
// simular: 1 ms
#include <avr/io.h>

int main(void) {
    DDRB |= _BV(DDB5);     // PB5 como salida
    PORTB |= _BV(PORTB5);  // PB5 a nivel alto: el LED se enciende
    for (;;) {
        // un firmware nunca termina: aquí iría el resto del programa
    }
}
```

`_BV(n)` vale `1 << n`, y `|=` pone ese bit a 1 sin tocar los demás (capítulos 11 y 12). El bucle infinito es lo normal en un firmware: no hay sistema operativo al que volver. `// simular: 1 ms` le dice al comprobador de los ejemplos que simule un milisegundo y pare.

Para saber que funciona sin placa, el chip te lo cuenta por la **UART**, el puerto serie que llega al PC por el USB. El libro usa un fichero común, `uart.h`, que conecta `printf` con la UART; el capítulo 10 lo explica y el 20 lo desmonta. Por ahora, cópialo tal cual:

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

El mismo programa, contando lo que ha hecho. **PINB** devuelve el nivel que hay *de verdad* en cada pin del puerto B:

```avr
#include "uart.h"

int main(void) {
    uart_iniciar();
    DDRB |= _BV(DDB5);
    PORTB |= _BV(PORTB5);
    printf("DDRB = 0x%02X\n", DDRB);    // => DDRB = 0x20
    printf("PINB = 0x%02X\n", PINB);    // => PINB = 0x20
}
```

0x20 es `0010 0000`: el bit 5 y nada más. Al volver de `main`, avr-libc desactiva las interrupciones y se queda en un bucle vacío; el pin conserva su valor y el LED sigue encendido. Las líneas con `// =>` anotan la salida exacta del simulador.

## Compilar y mirar dentro

Fuera del comprobador, el primer programa (guardado como `led.c`) se compila así:

```bash
avr-gcc -mmcu=atmega328p -DF_CPU=16000000UL -Os -o led.elf led.c
avr-size led.elf
```

```text
   text	   data	    bss	    dec	    hex	filename
    138	      0	      0	    138	     8a	led.elf
```

`-mmcu` elige el chip, `-DF_CPU` dice la frecuencia del reloj (para esperas y baudios) y `-Os` optimiza para ocupar poco. 138 bytes de 32 768, casi todos de la tabla de vectores y del arranque de avr-libc (capítulo 9). Tu `main` son dos instrucciones y un salto:

```asm
00000080 <main>:
  80:	25 9a       	sbi	0x04, 5	; 4
  82:	2d 9a       	sbi	0x05, 5	; 5

00000084 <.L2>:
  84:	ff cf       	rjmp	.-2      	; 0x84 <.L2>
```

`sbi 0x04, 5` pone a 1 el bit 5 del registro de E/S 0x04 (DDRB), `sbi 0x05, 5` el de PORTB y `rjmp .-2` salta sobre sí mismo para siempre (salida real de `avr-objdump -d led.elf`). Según la hoja de datos (capítulo 37, «Instruction Set Summary»), `sbi` tarda 2 ciclos: a 16 MHz, 125 ns. Para grabarlo, `avrdude` (capítulo 10; aquí no se puede ejecutar, no hay placa):

```bash
avr-objcopy -O ihex led.elf led.hex
avrdude -p atmega328p -c arduino -P /dev/ttyACM0 -b 115200 -U flash:w:led.hex
```

## Un parpadeo, visto en el simulador

```avr
// simular: 2 s
#include <avr/io.h>
#include <util/delay.h>

int main(void) {
    DDRB |= _BV(DDB5);
    for (;;) {
        PORTB ^= _BV(PORTB5);  // invierte el bit 5: enciende o apaga
        _delay_ms(500);
    }
}
```

`_delay_ms(500)` es una espera activa: un bucle que gasta los ciclos de 500 ms, calculados con `F_CPU`. simavr puede volcar un pin a un fichero VCD (el formato de los visores de señales, capítulo 19); salida real, con el tiempo en ns:

```bash
run_avr -m atmega328p -f 16000000 -o parpadeo.vcd -at 'led=trace@0x25/0x20' parpadeo.elf
```

```text
#1125
1!
#500001437
0!
#1000001750
1!
```

`#1125` es el instante y `1!` el nuevo valor de `led` (PORTB, dirección 0x25 del espacio de datos, bit 5). El LED cambia cada 500 000 312,5 ns: 500 ms más 5 ciclos, los del bucle (leer PORTB, invertir, escribir, saltar). En tu placa, el reloj tiene tolerancia: la Uno usa un resonador cerámico, según la documentación de Arduino, menos preciso que un cristal (capítulo 4).

## Arduino: qué hace y por qué vamos por debajo

Arduino es una placa, un entorno y un **framework** en C++ que esconde el chip detrás de funciones como `digitalWrite(13, HIGH)`. En su núcleo para AVR (`cores/arduino/wiring_digital.c`), `digitalWrite` traduce el número de pin a puerto y bit consultando tres tablas en flash, apaga el PWM por si el pin lo tenía, guarda SREG y desactiva las interrupciones, toca el registro y restaura SREG. Al final hace lo mismo que tu `sbi` de 2 ciclos. Lo que importa es que con Arduino **no ves** los registros, el temporizador que usa `millis()` ni por qué un `Serial.print` dentro de una interrupción cuelga la placa. El capítulo 10 enseña qué hace Arduino antes de llamar a tu `setup()`.

Cuando sepas lo que hay debajo, usa Arduino sin complejos para un prototipo de una tarde; lo que no conviene es depender de él sin entenderlo.

## Seguridad

Todo el libro trabaja con los 5 V del USB o con fuentes de laboratorio de baja tensión; nada se conecta a la red de 230 V, ni siquiera un relé que «solo» gobierna una lámpara. Un puerto USB 2.0 da como máximo 500 mA, y un cortocircuito puede tumbar el puerto del portátil: un hub con alimentación propia sirve de colchón.

El chip tiene **máximos absolutos**, que no son valores de trabajo (DS40002061B, sección 29.1): 40 mA por pin, 200 mA en total por los pines de alimentación y masa, y ningún pin por encima de VCC + 0,5 V ni por debajo de −0,5 V. Un LED siempre con su resistencia (*Circuitos*, capítulo 25), una carga mayor con transistor (capítulo 26) y una bobina siempre con su diodo de libre circulación (capítulos 15 y 27). Y toca algo conectado a masa antes de coger un chip CMOS: la estática los daña sin avisar.

## En la mesa

1. Conecta la placa al PC por USB. Se enciende el LED «ON»; en una placa nueva, el de D13 probablemente ya parpadea con el programa de fábrica.
2. Localiza el ATmega328P (en una Uno, el chip de 28 patillas; en una Nano, el cuadrado pequeño), el resonador o cristal de 16 MHz a su lado, el regulador de 5 V y el chip USB-serie.
3. Mide con el multímetro entre «5V» y «GND»: entre 4,75 y 5,25 V con USB (el margen de la especificación USB 2.0 en el puerto), algo menos con un cable largo o malo.
4. Si quieres adelantarte, graba el parpadeo con la orden de arriba (el puerto, en el capítulo 10) y cuenta los cambios del LED durante un minuto: 120. La tolerancia del reloj no se nota con un cronómetro.

## Avería

Alguien graba el parpadeo sin errores, pero el LED parece encendido fijo y algo tenue; un osciloscopio enseña unos 16 Hz en PB5. En su `Makefile` aparece `F_CPU=1000000UL`, copiado de un proyecto con el oscilador interno a 1 MHz.

<details class="ej" markdown="1">
<summary>¿Por qué parpadea tan deprisa y cuánto, exactamente?</summary>

`_delay_ms` no mide el tiempo: cuenta ciclos. avr-libc convierte `_delay_ms(500)` en `__builtin_avr_delay_cycles(500 * F_CPU / 1000)`, un número calculado **al compilar** con el `F_CPU` que le digas. Con 1 MHz, son 500 000 ciclos, que el chip, a 16 MHz de verdad, gasta en 31,25 ms. En el simulador, con el temporizador 1 como cronómetro (capítulo 14; aquí da un tic cada 1024 ciclos, 64 µs):

```avr
#include "uart.h"

static void cronometro_a_cero(void) {
    TCNT1 = 0;
    TCCR1B = _BV(CS12) | _BV(CS10);  // en marcha: un tic cada 1024 ciclos
}

int main(void) {
    uart_iniciar();
    cronometro_a_cero();
    __builtin_avr_delay_cycles(500000UL);    // _delay_ms(500) con F_CPU = 1 MHz
    uint16_t mal = TCNT1;
    cronometro_a_cero();
    __builtin_avr_delay_cycles(8000000UL);   // _delay_ms(500) con F_CPU = 16 MHz
    uint16_t bien = TCNT1;
    printf("%u tics = %lu us\n", mal, mal * 64UL);    // => 488 tics = 31232 us
    printf("%u tics = %lu us\n", bien, bien * 64UL);  // => 7812 tics = 499968 us
}
```

Medio periodo de 31,25 ms (el temporizador redondea al tic): un periodo de 62,5 ms, 16 Hz. El LED, encendido la mitad del tiempo y demasiado deprisa para distinguir los cambios, parece fijo y más tenue.

El arreglo es definir `F_CPU` con la frecuencia real, 16 MHz. `F_CPU` no configura el reloj (eso lo hacen los *fuses* y el cristal, capítulo 9): solo le *cuenta* al compilador a qué velocidad irá. Si mientes, todo lo que depende del tiempo sale escalado, también la UART (capítulo 20).
</details>

## Resumen

- Cada etapa digital **regenera** la señal: el ruido menor que el margen desaparece; el mayor produce un error total.
- Un 0 y un 1 son **rangos**: la salida garantiza V_OL y V_OH, la entrada exige V_IL y V_IH, y entre medias hay una zona prohibida. La diferencia es el **margen de ruido** (74HC04 a 4,5 V y 4 mA: 0,83 V arriba, 1,09 V abajo).
- Un **microcontrolador** es CPU, flash, RAM y periféricos en un chip, sin sistema operativo: el ATmega328P tiene 32 KB de flash, 2 KB de SRAM y 1 KB de EEPROM.
- El código del libro se compila con avr-gcc y se comprueba en **simavr**, exacto en ciclos pero sin tiempos eléctricos ni consumo.
- **DDRx** elige entrada o salida, **PORTx** fija el nivel y **PINx** lee el nivel real. Encender el LED de PB5 (D13) son dos `sbi`.
- `F_CPU` no configura el reloj: informa al compilador; si no coincide con el real, todo el tiempo sale escalado.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una salida da «1» como 3,98 V en el peor caso, la entrada exige 3,15 V y el cable suma 0,9 V de ruido hacia abajo. ¿Qué lee la entrada? ¿Y si la señal fuera analógica?</summary>

3,08 V: en la **zona prohibida**, entre V_IL (1,35 V) y V_IH (3,15 V). El ruido (0,9 V) supera el margen alto (0,83 V) y la entrada puede leer cualquier cosa; con 0,8 V habría leído un 1 perfecto. Ese escalón es lo característico de lo digital. En analógico, el error sería 0,9 V, ni más ni menos grave que 0,8 V, pero siempre presente y sumándose al de las etapas siguientes.
</details>

<details class="ej" markdown="1">
<summary>2. Enciende a la vez PB5 y PB0 (D8) con una sola escritura en cada registro. ¿Qué imprime PINB?</summary>

Se combinan los bits con `|`:

```avr
#include "uart.h"

int main(void) {
    uart_iniciar();
    DDRB |= _BV(DDB5) | _BV(DDB0);
    PORTB |= _BV(PORTB5) | _BV(PORTB0);
    printf("PINB = 0x%02X\n", PINB);  // => PINB = 0x21
}
```

0x21 = 0x20 + 0x01. En la placa, PB0 necesita un LED externo con su resistencia hasta GND (1 kΩ: unos 3 mA con un LED rojo). Con dos bits, el compilador ya no usa `sbi`, que toca uno solo: genera `in`, `ori` y `out`, una lectura, un OR y una escritura (el capítulo 12 explica por qué importa con interrupciones).
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te propone un parpadeo de un segundo para una Nano con <code>#define F_CPU 8000000UL</code> en la primera línea. ¿Qué verás y cómo lo detectas sin osciloscopio?</summary>

La Nano corre a 16 MHz: `_delay_ms(1000)` serán 8 000 000 de ciclos, 0,5 s, y el LED cambiará **el doble de rápido**. Cuenta durante un minuto: 120 cambios en vez de 60 (con UART, verías basura). Además, definirlo en el fuente es frágil: si también llega por `-D`, el compilador avisa de la redefinición, y si se define después de incluir `<util/delay.h>`, avr-libc ya habrá puesto su valor por defecto, 1 MHz, con un aviso. Lo robusto es un único sitio, la línea de compilación o el `Makefile`, con el valor real.
</details>
