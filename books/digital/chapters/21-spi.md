# SPI

La UART del capítulo 20 es lenta (a 9600 baudios, unos 960 bytes por segundo) y solo une dos aparatos. Muchos chips que pondrás junto al microcontrolador piden otra cosa: una pantalla que traga miles de bytes por segundo, una memoria flash, un convertidor, un registro de desplazamiento que multiplica tus pines. Para eso existe **SPI** (*Serial Peripheral Interface*), un bus **síncrono**: el maestro envía el reloj por un hilo propio, así que no hay baudios que acordar. Es el bus de la flash donde vive la BIOS de tu PC y de casi todas las pantallas pequeñas.

Al terminar sabrás qué viaja por cada uno de sus cuatro hilos, qué significan los cuatro «modos» de las hojas de datos, cómo se programa el periférico SPI del ATmega328P (y la trampa del pin SS que ha hecho perder tardes a medio mundo) y cómo gobernar con él el 74HC595 del capítulo 4 para encender ocho LED con tres pines.

## Dos registros de desplazamiento en anillo

El maestro y el esclavo tienen cada uno un registro de desplazamiento de 8 bits (el del capítulo 4), unidos **formando un anillo**:

![Diagrama de bloques. A la izquierda, el maestro (el ATmega328P), con un registro de desplazamiento de 8 bits, del bit 7 a la izquierda al 0 a la derecha; a la derecha, el esclavo, con otro igual. Los dos desplazan un bit hacia la izquierda en cada pulso. El bit 7 del maestro sale por MOSI y entra por el extremo del bit 0 del esclavo; el bit 7 del esclavo sale por MISO y entra por el extremo del bit 0 del maestro, de modo que los dos registros forman un anillo. Además, el generador de reloj del maestro lleva SCK al esclavo, y un pin cualquiera del maestro lleva SS, activa a nivel bajo.](figures/21-spi-ring.svg "Maestro y esclavo SPI: dos registros de desplazamiento en anillo")

- **SCK** (*serial clock*): el reloj. Solo lo genera el maestro.
- **MOSI** (*master out, slave in*) y **MISO** (*master in, slave out*): los datos en cada sentido.
- **SS** (*slave select*, o CS): el maestro lo pone a 0 para decirle a un esclavo «esto va contigo». Con SS a 1, el esclavo ignora el reloj y deja MISO en alta impedancia (el triestado del capítulo 6) para que otro pueda usar ese hilo.

En cada pulso de reloj, cada registro saca un bit por un extremo y mete otro por el contrario: tras ocho pulsos, **los dos han intercambiado su contenido**. No existe «solo enviar»: para escribir ignoras el byte que vuelve, y para leer envías uno cualquiera (0x00 o 0xFF). La hoja de datos del ATmega328P (Microchip DS40002061B, capítulo 19) usa estos nombres clásicos; algunos documentos recientes dicen COPI/CIPO.

## Los cuatro modos: CPOL y CPHA

SPI no tiene norma oficial (nació en Motorola), y cada fabricante eligió en qué flanco cambian y se leen los datos. Se describe con dos bits:

- **CPOL** (polaridad): el nivel de SCK en reposo, 0 o 1.
- **CPHA** (fase): 0 si se **muestrea** en el primer flanco de cada bit (el delantero), 1 si en el segundo.

La combinación es el **modo** (tabla 19-2 de la hoja de datos):

| Modo | CPOL | CPHA | Flanco delantero | Flanco trasero |
|---|---|---|---|---|
| 0 | 0 | 0 | muestrea (subida) | prepara (bajada) |
| 1 | 0 | 1 | prepara (subida) | muestrea (bajada) |
| 2 | 1 | 0 | muestrea (bajada) | prepara (subida) |
| 3 | 1 | 1 | prepara (bajada) | muestrea (subida) |

El modo 0, el más común, con el byte 0xA5 = 1010 0101 y el bit más significativo primero:

![Cronograma del SPI en modo 0 con tres señales. SS está a 1, baja a 0 antes del primer pulso y vuelve a 1 después del último. SCK está a 0 en reposo y da ocho pulsos. MOSI lleva los bits 1, 0, 1, 0, 0, 1, 0, 1 (0xA5, el bit 7 primero): cada bit cambia en un flanco de bajada de SCK y está estable en el flanco de subida siguiente, marcado con una línea de puntos, que es cuando el esclavo lo lee. Antes y después del byte, MOSI no importa.](figures/21-spi-mode0-timing.svg "Modo 0: el esclavo lee en los flancos de subida de SCK")

Con CPHA = 0, el primer bit tiene que estar en la línea **antes** del primer flanco, así que el esclavo lo pone en MISO al ver bajar SS: por eso muchos esclavos necesitan ese flanco para sincronizarse, y con SS siempre a 0 se desalinean.

El modo no lo eliges tú: lo dice el diagrama de tiempos de la hoja del esclavo. El 74HC595 captura el dato en el **flanco de subida** de su reloj SRCLK (tabla 8-1 de la hoja de Texas Instruments, SCLS041J): modo 0. Un modo equivocado no da error: da **datos desplazados un bit**, o basura que a veces parece correcta.

## Lo que SPI no tiene

Comparado con la UART y con el I2C del capítulo 22, SPI es casi un cable desnudo:

- **No hay confirmación.** Sin esclavo, leerás 0x00 o 0xFF sin aviso; si el chip tiene un registro de identificación, léelo al arrancar.
- **No hay direcciones** (cada esclavo, su SS) **ni control de flujo** (un esclavo ocupado lo dice en un registro de estado).
- **No hay velocidad estándar.** El ATmega328P llega a F_CPU/2 como maestro (bit SPI2X, tabla 19-5): 8 MHz con 16 MHz. El 74HC595 acepta al menos 25 MHz a 4,5 V (tabla 6.6 de su hoja).

```python
F_CPU = 16_000_000
# microsegundos por byte (8 bits) con cada divisor del reloj SPI
tiempos = {d: round(8 / (F_CPU / d) * 1e6, 1) for d in (2, 4, 16, 128)}
print(tiempos)  # => {2: 1.0, 4: 2.0, 16: 8.0, 128: 64.0}
uart = 10 / 9600 * 1e6          # 8N1: 10 bits por byte
print(round(uart))  # => 1042
```

Mil veces más rápido que la UART, a cambio de cuatro hilos y de chips a pocos centímetros: a 8 MHz, un cable de 30 cm en una placa de prototipos ya da reflexiones y diafonía (lo verás en el libro previsto *Diseño de placas*). Si algo falla, lo primero es bajar la velocidad.

## El periférico SPI del ATmega328P

El SPI usa pines fijos del puerto B: **SS = PB2 (D10), MOSI = PB3 (D11), MISO = PB4 (D12) y SCK = PB5 (D13)**. PB5 es el pin del LED de la placa, que parpadeará con cada transferencia. Tres registros lo gobiernan todo:

- **SPCR** (control): SPIE (interrupción), **SPE** (encender), DORD (1 = bit menos significativo primero), **MSTR** (1 = maestro), **CPOL**, **CPHA** y SPR1:SPR0 (velocidad).
- **SPSR** (estado): **SPIF** (transferencia terminada), WCOL (escribiste SPDR durante una transferencia) y **SPI2X** (dobla la velocidad).
- **SPDR** (datos): escribir en él **arranca** la transferencia; leerlo da el byte que llegó.

En modo maestro, MISO se fuerza como entrada, pero MOSI, SCK y SS los configuras tú en DDRB (tabla 19-1). Este programa conecta MISO con MOSI (`// spi: eco`, el equivalente a un cable de D11 a D12), mide con el temporizador 1 cuántos ciclos tarda un byte con cuatro velocidades y comprueba que lo que sale vuelve. Usa el `uart.h` del capítulo 10:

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
// spi: eco
#include "uart.h"

static uint8_t spi_transferir(uint8_t dato) {
    SPDR = dato;                          // arranca los 8 pulsos de reloj
    while (!(SPSR & _BV(SPIF))) {}        // espera a que terminen
    return SPDR;                          // el byte que entró por MISO
}

static uint16_t ciclos_por_byte(uint8_t spcr, uint8_t spsr) {
    SPCR = spcr;
    SPSR = spsr;
    TCNT1 = 0;
    spi_transferir(0x3C);
    return TCNT1;
}

int main(void) {
    uart_iniciar();
    DDRB |= _BV(PB2) | _BV(PB3) | _BV(PB5);   // SS, MOSI y SCK, salidas
    PORTB |= _BV(PB2);                        // SS en reposo, a 1
    TCCR1B = _BV(CS10);                       // temporizador 1 a F_CPU: cuenta ciclos
    uint8_t maestro = _BV(SPE) | _BV(MSTR);   // modo 0, MSB primero
    printf("%u\n", ciclos_por_byte(maestro, _BV(SPI2X)));                     // => 24
    printf("%u\n", ciclos_por_byte(maestro, 0));                              // => 40
    printf("%u\n", ciclos_por_byte(maestro | _BV(SPR0), 0));                  // => 136
    printf("%u\n", ciclos_por_byte(maestro | _BV(SPR1) | _BV(SPR0), 0));      // => 1032
    SPCR = maestro;
    SPSR = _BV(SPI2X);
    printf("%02X\n", spi_transferir(0xA5));                                   // => A5
}
```

El simulador da 24 ciclos con F_CPU/2: 16 de los ocho bits (dos ciclos de CPU por bit) más 8 de escribir SPDR, comprobar SPIF y leer el temporizador; con los otros divisores, 32, 128 y 1024 más esos 8. A 8 MHz, la espera activa es lo más eficiente: una interrupción costaría más ciclos que el propio byte. A velocidades bajas tiene sentido la interrupción `SPI_STC_vect` (bit SPIE).

!!! nota "Lo que el simulador modela del SPI"
    simavr modela el tiempo de cada byte según el divisor y el bit SPIF, que es lo que el programa ve. No modela las señales eléctricas de SCK y MOSI, ni los modos CPOL/CPHA (el byte llega entero sea cual sea el modo), ni el bit WCOL. En tu placa, el cable de D11 a D12 da el mismo A5; si lees 0xFF o 0x00, el cable no está bien puesto.

## El pin SS en modo maestro: el fallo clásico

Este párrafo de la hoja de datos (sección 19.3.2) ha costado muchas tardes: en modo maestro, **si SS está configurado como entrada y se pone a 0**, el SPI entiende que otro maestro quiere hablarle, y para no pelearse por el bus **borra el bit MSTR** (pasa a esclavo, y MOSI y SCK se vuelven entradas) y **activa SPIF**.

Existe para sistemas con varios maestros, pero en un programa normal desconcierta: si no tocas DDRB para PB2, el pin queda como entrada al aire (capítulo 2), y en algún momento el ruido lo pone a 0. El ATmega pasa a esclavo, `SPDR = dato` ya no genera reloj y el programa se cuelga esperando SPIF, según acerques o no la mano a la placa.

La regla: **PB2 siempre como salida** en modo maestro, aunque el esclavo use otro pin de selección. Como salida, «es un pin normal que no afecta al SPI» (19.3.2); es lo que hace la biblioteca SPI de Arduino al iniciar el bus. En código que trabaja por interrupción, comprueba además que MSTR sigue a 1, como recomienda la hoja. El banco de pruebas no puede enseñarte este fallo: simavr no implementa el cambio a esclavo por SS.

## El 74HC595 gobernado por SPI

El 74HC595 del capítulo 4 es un registro de desplazamiento (entrada SER, reloj SRCLK) seguido de un registro de almacenamiento (reloj RCLK) que sostiene las salidas QA–QH. Encaja con SPI sin esfuerzo:

![Esquema del ATmega328P conectado a un 74HC595. PB3 MOSI (D11) va a SER (patilla 14), PB5 SCK (D13) a SRCLK (patilla 11) y PB2 SS (D10) a RCLK (patilla 12). SRCLR (patilla 10, activa a nivel bajo) va a +5 V y OE (patilla 13, activa a nivel bajo) a masa. VCC (patilla 16) va a +5 V con un condensador de 100 nF a masa, y GND (patilla 8) a masa. Cada salida, QA (patilla 15), QB (patilla 1) … QH (patilla 7), lleva una resistencia de 470 Ω y un LED a masa; QH' (patilla 9) sale hacia el siguiente 595.](figures/21-hc595-spi.svg "El 74HC595 en el SPI del ATmega328P (de QC a QG, igual que QA y QB)")

El 595 no tiene MISO ni un SS de verdad: RCLK hace de «fin de mensaje». Mientras llegan los bits, las salidas no cambian; en el **flanco de subida de RCLK** (tabla 8-1), los 8 bits pasan de golpe a las salidas. Es el *latch*: sin él, las salidas mostrarían el byte deslizándose.

La secuencia: enviar el byte, **esperar a que termine** y dar un pulso en RCLK. El banco tiene un 595 en el SPI (`// spi: 74hc595 latch=PB2 salida=PD`) con QA–QH cableadas a las entradas PD0–PD7, para que el programa lea en PIND lo que verían tus LED:

```avr
// spi: 74hc595 latch=PB2 salida=PD
#include "uart.h"

static void spi_enviar(uint8_t valor) {
    SPDR = valor;
    while (!(SPSR & _BV(SPIF))) {}
}

static void hc595_latch(void) {
    PORTB |= _BV(PB2);                // flanco de subida en RCLK: copia a las salidas
    PORTB &= ~_BV(PB2);
}

int main(void) {
    uart_iniciar();
    DDRB |= _BV(PB2) | _BV(PB3) | _BV(PB5);
    SPCR = _BV(SPE) | _BV(MSTR);      // modo 0, MSB primero
    SPSR = _BV(SPI2X);                // 8 MHz
    spi_enviar(0x81);
    hc595_latch();
    printf("%02X\n", PIND);           // => 81
    spi_enviar(0xF0);                 // dos 595 en cadena: primero el byte del lejano,
    spi_enviar(0x0F);                 // luego el del cercano,
    hc595_latch();                    // y un solo pulso para los dos
    printf("%02X\n", PIND);           // => 0F
}
```

Con el bit más significativo primero, el bit 7 acaba en QH y el 0 en QA. Para **encadenar** varios 595, QH' (el último bit del registro de desplazamiento) va a SER del siguiente, y todos comparten SRCLK y RCLK: envías 16 bits y das un solo pulso, y el primer byte acaba en el chip lejano. El banco solo cablea al puerto D el cercano, que muestra 0x0F.

Un detalle del banco: el 595 real copia en el flanco de **subida** de RCLK y el modelo de simavr en el de **bajada**. Con un pulso completo los dos ven su flanco; si dejaras RCLK a 1 entre envíos, simulador y placa no coincidirían.

## Varios esclavos: un SS para cada uno

MOSI, MISO y SCK se comparten; cada esclavo lleva su SS, y solo uno a 0 a la vez. Si te faltan pines, el **74HC138** del capítulo 3 es justo lo que hace falta: tres pines de dirección y ocho salidas activas a nivel bajo, de las que solo una está a 0.

![Esquema eléctrico. Los pines PC0, PC1 y PC2 del ATmega328P van a las entradas de selección A (patilla 1), B (patilla 2) y C (patilla 3) de un 74HC138, y PB2 va a su habilitación G2A (patilla 4, activa a nivel bajo). La otra habilitación activa a nivel bajo, G2B (patilla 5), va a masa, y G1 (patilla 6, activa a nivel alto), a +5 V. Las salidas activas a nivel bajo Y0 (patilla 15), Y1 (patilla 14) e Y2 (patilla 13) son el SS de la flash, el del convertidor y el de la pantalla. Con PB2 a 1, todas las salidas quedan a 1.](figures/21-hc138-chip-select.svg "Tres SS con cuatro pines: el 74HC138 como selector de esclavos")

Cambia la dirección con el decodificador desactivado (PB2 a 1): mientras las líneas cambian una a una, el 138 daría pulsos espurios de SS (los *glitches* del capítulo 3). Y los esclavos sin seleccionar tienen que soltar MISO; algunos módulos baratos no lo hacen.

## *Bit-banging* frente a hardware

Nada te impide generar SPI moviendo pines a mano: es el ***bit-banging***, lo que hace `shiftOut()` de Arduino. Sirve cuando los pines del SPI están ocupados, pero la CPU se dedica entera a cada bit:

```avr
#include "uart.h"

static void enviar_bitbang(uint8_t valor) {
    for (uint8_t i = 0; i < 8; i++) {
        if (valor & 0x80) {
            PORTB |= _BV(PB3);        // dato en MOSI
        } else {
            PORTB &= ~_BV(PB3);
        }
        PORTB |= _BV(PB5);            // flanco de subida: el esclavo lee
        PORTB &= ~_BV(PB5);
        valor <<= 1;
    }
}

int main(void) {
    uart_iniciar();
    DDRB |= _BV(PB2) | _BV(PB3) | _BV(PB5);
    TCCR1B = _BV(CS10);
    TCNT1 = 0;
    enviar_bitbang(0xA5);
    uint16_t a_mano = TCNT1;
    SPCR = _BV(SPE) | _BV(MSTR);
    SPSR = _BV(SPI2X);
    TCNT1 = 0;
    SPDR = 0xA5;
    while (!(SPSR & _BV(SPIF))) {}
    uint16_t periferico = TCNT1;
    printf("%u %u\n", a_mano, periferico);  // => 111 23
}
```

Con avr-gcc 16 y `-Os`, el simulador cuenta 111 ciclos a mano frente a 23 con el periférico. La primera cifra es un detalle del compilador (otra versión dará otra); la segunda la fija el hardware.

## En la mesa

Monta ocho LED rojos en un 74HC595 como en el esquema: 470 Ω por salida, 100 nF pegado al chip, SRCLR a 5 V y OE a masa (los dos pines que más se olvidan: al aire, el registro se borra o las salidas se apagan cuando les parece).

La corriente de cada LED depende de la tensión de salida del 595. Su hoja garantiza, a 4,5 V y 6 mA, al menos 3,84 V (tabla 6.5): una caída de hasta 0,66 V. Suponiendo la misma caída a 5 V (una aproximación: la tabla no da ese punto):

```python
r = 470
voh_min, voh_max = 5.0 - 0.66, 5.0         # salida alta del 595 con unos 6 mA
vf_min, vf_max = 1.8, 2.2                  # LED rojo, según su hoja
i_min = (voh_min - vf_max) / r
i_max = (voh_max - vf_min) / r
print(round(i_min * 1000, 1), round(i_max * 1000, 1))  # => 4.6 6.8
print(round(8 * i_max * 1000))  # => 54
```

Con los ocho encendidos, como mucho 54 mA por el pin de alimentación, por debajo de los 70 mA de máximo absoluto (tabla 6.1, «Continuous current through VCC or GND»). Con 220 Ω se pasarían.

Primero, la prueba más barata: un cable de D11 a D12 y el programa del eco, que debe imprimir A5. Luego, un bucle que haga correr un LED (`spi_enviar(1 << i)`, pulso de RCLK y `_delay_ms(100)`): QA debe ser el bit 0. Con el analizador lógico (capítulo 19) en SCK, MOSI y PB2 verás los pulsos y el byte decodificado; si muestrea a 24 MHz, baja el SPI a F_CPU/16 (tres muestras por periodo de 8 MHz no bastan).

## Avería

Un compañero ha montado los ocho LED con un programa que cuenta en binario cada medio segundo. Los LED cuentan, pero **van un paso por detrás**: cuando la UART dice «5», muestran 4. Con el analizador lógico, el pulso de RCLK aparece **durante** los pulsos de SCK, no después. Su función de envío es esta:

```avr
// spi: 74hc595 latch=PB2 salida=PD
#include "uart.h"

static void hc595_enviar(uint8_t valor) {
    SPDR = valor;
    PORTB |= _BV(PB2);
    PORTB &= ~_BV(PB2);
    while (!(SPSR & _BV(SPIF))) {}
}

int main(void) {
    uart_iniciar();
    DDRB |= _BV(PB2) | _BV(PB3) | _BV(PB5);
    SPCR = _BV(SPE) | _BV(MSTR);
    SPSR = _BV(SPI2X);
    hc595_enviar(4);
    hc595_enviar(5);
    printf("%u\n", PIND);  // => 4
}
```

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Escribir en SPDR **arranca** la transferencia, pero los 8 bits tardan 16 ciclos en salir. El pulso de RCLK llega dos instrucciones después, cuando el registro de desplazamiento del 595 aún contiene casi entero el byte anterior, y el *latch* copia el valor viejo. El simulador lo reproduce: tras enviar 4 y 5, el 595 muestra 4.

El arreglo es dar el pulso **después** del bucle que espera SPIF. La regla vale para cualquier esclavo: SS (o RCLK) no se suelta hasta que SPIF dice que el último byte ha salido. Es un fallo típico de código copiado de un ejemplo por interrupciones, en el que el pulso iba en la rutina de servicio y alguien lo «simplificó».

Si el síntoma fuera otro (los LED se **congelan** tras funcionar un rato, y acercar la mano a D10 lo cambia), mira si PB2 es salida: como entrada al aire, en cuanto el ruido la pone a 0 el SPI pasa a esclavo y deja de generar reloj (19.3.2).
</details>

## Resumen

- SPI son dos registros de desplazamiento en anillo: cada byte que sale por MOSI trae otro por MISO. Para leer hay que enviar.
- SCK lo genera el maestro; SS (activo a 0) elige el esclavo. No hay direcciones, confirmación ni control de flujo.
- CPOL (reposo del reloj) y CPHA (flanco de muestreo) forman el modo, que impone el esclavo; uno equivocado da datos desplazados sin error.
- En el ATmega328P, SS = PB2, MOSI = PB3, MISO = PB4 y SCK = PB5. SPCR configura, SPSR avisa (SPIF) y dobla la velocidad (SPI2X), y escribir SPDR arranca la transferencia: un byte en 1 µs a F_CPU/2.
- En modo maestro, **PB2 debe ser salida**: como entrada a 0, el SPI se vuelve esclavo (19.3.2).
- El pulso de RCLK del 595, siempre **después** de SPIF. Encadenados, el primer byte enviado acaba en el chip más lejano.
- El *bit-banging* sirve en cualquier pin, pero ocupa la CPU.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un sensor dice en su hoja: «SCLK idles high; data is latched on the rising edge». ¿Qué modo es y qué bits de SPCR pones?</summary>

Reposo a 1 es **CPOL = 1**. Con CPOL = 1, el flanco delantero es el de bajada y el trasero el de subida (tabla 19-3); si el sensor captura en subida, captura en el **trasero**: **CPHA = 1**. Es el **modo 3** (tabla 19-2). En SPCR: `_BV(SPE) | _BV(MSTR) | _BV(CPOL) | _BV(CPHA)`, más la velocidad que admita el sensor.

La trampa es fijarse solo en «rising edge» y elegir el modo 0, que también muestrea en subida pero con el reloj en reposo a 0: el primer flanco que ve el sensor es distinto del que espera, y el primer bit se pierde o se desplaza.
</details>

<details class="ej" markdown="1">
<summary>2. Dos 74HC595 encadenados gobiernan 16 LED. ¿En qué orden envías los bytes de <code>uint16_t patron</code> para que el bit 0 quede en QA del chip cercano y el bit 15 en QH del lejano? ¿Cuántos pulsos de RCLK?</summary>

El primer byte enviado atraviesa el chip cercano y termina en el lejano, así que va primero la mitad alta, `(uint8_t)(patron >> 8)`, y después la baja, `(uint8_t)patron`, esperando SPIF tras cada una. Y **un único pulso** de RCLK al final, que copia los 16 bits a la vez. Si dieras un pulso tras cada byte, durante unos microsegundos el chip cercano mostraría la mitad alta, que solo estaba de paso hacia el lejano: con LED no se ve, con un relé sí. Es el mismo esquema del ejemplo de este capítulo con 0xF0 y 0x0F.
</details>

<details class="ej" markdown="1">
<summary>3. Pones en la misma placa un módulo de tarjeta microSD y un display SPI. Por separado funcionan; juntos, la tarjeta da errores de lectura. ¿Qué sospechas y cómo lo compruebas con el multímetro?</summary>

Que el display no suelta MISO cuando no está seleccionado: mientras hablas con la tarjeta, sigue conduciendo la línea y se pelean. Con el programa parado, el SS del display a 1 y la tarjeta desconectada, mide MISO: si flota, una resistencia de 10 kΩ a 0 o a 5 V la mueve; si el display la conduce, el nivel no se mueve. Arreglos: no conectar el MISO del display si nunca lees de él, o ponerle un buffer triestado (74HC125) gobernado por su SS. Otra causa típica: la tarjeta tiene que inicializarse a menos de 400 kHz, y el código del display puede haber subido antes la velocidad del bus.
</details>
