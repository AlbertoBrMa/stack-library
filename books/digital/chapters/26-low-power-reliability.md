# Bajo consumo y fiabilidad

Un sensor con pilas tiene que durar meses; un controlador de caldera, años sin que nadie lo reinicie. Las dos cosas se deciden en el firmware: un ATmega328P despierto a 16 MHz gasta del orden de 10 mA, y dormido, unos pocos µA. Y un programa que se cuelga una vez al mes en el campo no funciona, aunque en la mesa nunca falle.

En este capítulo aprendes a dormir el chip y despertarlo, a calcular cuánto dura una pila, a usar el ***watchdog*** para recuperarte de un cuelgue (y a no usarlo mal), qué protege el ***brown-out***, cuánto vive la EEPROM y cómo saber, al arrancar, por qué se reinició el chip. Una advertencia desde el principio: **el simulador no mide consumo**. Las corrientes salen de la hoja de datos (tabla 29-8 y gráficas de la sección 31), y así se dice en cada caso.

## Dónde se va la energía

La potencia es P = V·I (capítulo 4 de *Circuitos*), y en CMOS casi toda es dinámica: crece con la frecuencia, porque cada flanco carga y descarga capacidades (capítulo 2). Por eso la corriente del chip depende de qué relojes tiene en marcha. La tabla 29-8 de la hoja de datos da los valores típicos (y máximos) del ATmega328P a 25 °C, con todos los periféricos apagados en PRR:

| Estado | Condición | Típica | Máxima |
|---|---|---|---|
| Activo | 8 MHz, 5 V | 5,2 mA | 9 mA |
| *Idle* | 8 MHz, 5 V | 1,2 mA | 2,7 mA |
| *Power-down* con *watchdog* | 3 V | 4,2 µA | 8 µA |
| *Power-down* sin *watchdog* | 3 V | 0,1 µA | 2 µA |

Para 16 MHz y 5 V, la tabla no tiene fila: la figura 31-333 (corriente activa frente a frecuencia) da unos 10 mA, y la 31-343, unos 7 µA en *power-down* con el *watchdog* a 5 V. El **BOD** encendido añade unos 21 µA más (figura 31-374). Son lecturas de gráficas de valores típicos: úsalas como orden de magnitud.

## Los modos de reposo

Dormir es parar relojes. El ATmega328P tiene seis modos (sección 10.1, tabla 10-1), que se eligen con los bits SM2:0 de SMCR y se activan con `SE` y la instrucción `sleep`:

| Modo | Qué se para | Qué lo despierta |
|---|---|---|
| *Idle* | CPU y flash; periféricos siguen | cualquier interrupción |
| *ADC Noise Reduction* | además, clkI/O | ADC, INT0/1, cambio de pin, *watchdog*, TWI, Timer2 asíncrono |
| *Power-down* | todos los relojes y el oscilador | INT0/1 (nivel), cambio de pin, *watchdog*, dirección TWI, reset |
| *Power-save* | como *power-down*, salvo el Timer2 asíncrono | lo mismo y el Timer2 |
| *Standby* / *Extended standby* | como *power-down* / *power-save*, con el oscilador en marcha | lo mismo; despierta en 6 ciclos |

En *power-down* solo queda vivo lo asíncrono, y por eso el *watchdog* (con su propio oscilador de 128 kHz) es el despertador natural. Al despertar, el oscilador tarda en arrancar: con la configuración de los *fuses* de un Arduino Uno (oscilador de cristal de bajo consumo, `lfuse = 0xFF`), 16K ciclos, 1 ms a 16 MHz (tabla 9-4). Con avr-libc: `set_sleep_mode(SLEEP_MODE_PWR_DOWN)` y `sleep_mode()`, que pone `SE`, ejecuta `sleep` y lo quita al despertar.

## Apagar lo que no se usa

Dormir no basta si algo sigue encendido. La sección 10.10 de la hoja de datos lo enumera:

- **PRR** (sección 10.11.3): un bit por periférico (TWI, Timer2, Timer0, Timer1, SPI, USART0, ADC) que le corta el reloj. Sirve despierto y en *idle*; avr-libc trae `power_all_disable()`, `power_adc_enable()`… El periférico se congela: hay que apagarlo antes (por ejemplo, `ADEN = 0`).
- **El ADC**, si está habilitado, sigue en todos los modos: apágalo antes de dormir.
- **El BOD** consume en todos los modos. En el ATmega328P se puede desconectar solo mientras duerme (`sleep_bod_disable()`, bit BODS de MCUCR, sección 10.2): se reactiva al despertar, con unos 60 µs de espera.
- **Entradas digitales**: un pin al aire o a media tensión hace conducir a la vez los dos transistores de la entrada (capítulo 2). Pines sin usar con *pull-up* o como salida, y DIDR0/DIDR1 para los pines analógicos.
- **Bajar el reloj** con CLKPR (sección 9.12.2) divide la frecuencia hasta 256. Pero con un trabajo fijo tardas más con menos corriente, y la energía por tarea apenas cambia: casi siempre compensa terminar deprisa y dormir.

## Un sensor que duerme

El esquema de todo dispositivo con pilas: dormir, despertar, medir, enviar, volver a dormir. El *watchdog* en **modo interrupción** (sin reset) hace de reloj de 1 s. Como siempre, el primer bloque es el `uart.h` del capítulo 10:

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
// adc: ADC0 = 1 V; ADC0 = 2 V @ 1500 ms; ADC0 = 3,3 V @ 2500 ms
#include "uart.h"
#include <avr/interrupt.h>
#include <avr/power.h>
#include <avr/sleep.h>
#include <avr/wdt.h>

static volatile uint8_t despertares;

ISR(WDT_vect) {                           // el watchdog, en modo interrupción: un reloj de 1 s
    despertares++;
}

static void watchdog_cada_segundo(void) {
    cli();
    wdt_reset();
    WDTCSR = _BV(WDCE) | _BV(WDE);        // secuencia temporizada (sección 11.8)
    WDTCSR = _BV(WDIE) | _BV(WDP2) | _BV(WDP1);   // solo interrupción, 128K ciclos: ~1 s
    sei();
}

static uint16_t leer_mv(void) {
    power_adc_enable();                   // PRR: devolver el reloj al ADC
    ADMUX = _BV(REFS0);                   // AVCC, canal 0
    ADCSRA = _BV(ADEN) | _BV(ADSC) | _BV(ADPS2) | _BV(ADPS1) | _BV(ADPS0);
    while (ADCSRA & _BV(ADSC)) {}
    uint16_t mv = (uint32_t)ADC * 5000 / 1024;
    ADCSRA = 0;                           // apagar el ADC antes de dormir (sección 10.10.1)
    power_adc_disable();
    return mv;
}

static void medir_y_dormir(void) {
    set_sleep_mode(SLEEP_MODE_PWR_DOWN);
    sleep_mode();                         // aquí se para todo hasta la interrupción
    printf("despertar %u: %u mV\n", despertares, leer_mv());
    UCSR0A |= _BV(TXC0);                  // borrar TXC0 escribiendo un 1...
    while (!(UCSR0A & _BV(TXC0))) {}      // ...y esperar a que salga el último bit
}

int main(void) {
    power_all_disable();                  // PRR: todo apagado...
    power_usart0_enable();                // ...menos la UART
    uart_iniciar();
    watchdog_cada_segundo();
    medir_y_dormir();  // => despertar 1: 996 mV
    medir_y_dormir();  // => despertar 2: 1997 mV
    medir_y_dormir();  // => despertar 3: 3295 mV
    cli();
    sleep_enable();
    sleep_cpu();
}
```

Tres detalles que fallan en la mesa. La **secuencia temporizada** del *watchdog*: para cambiar WDE o el preescalador hay que escribir WDCE y WDE juntos y, en los cuatro ciclos siguientes, el valor nuevo (sección 11.8). **Esperar a TXC0** antes de dormir: `printf` vuelve cuando el último carácter entra en el registro de la UART, no cuando sale; si duermes en *power-down* entonces, el oscilador se para y el último byte sale cortado. Y **el ADC se apaga** antes de dormir y se enciende al medir (la primera conversión tras encenderlo es más larga, sección 10.10.1).

En el simulador, el ADC cambia de 1 V a 2 V a los 1,5 s y a 3,3 V a los 2,5 s, y las lecturas confirman que despierta hacia 1, 2 y 3 s. simavr modela el *watchdog* con 2^17 ciclos de un oscilador de 128 kHz exacto, 1,024 s; la hoja de datos da «1,0 s típico a 5 V» (tabla 11-2), y el oscilador real varía con la tensión y la temperatura (figuras 31-366 y 31-367). Para un reloj preciso, el Timer2 asíncrono con un cristal de 32,768 kHz en *power-save*. Lo que el simulador **no** hace es parar de verdad los periféricos ni medir nada: que el chip esté dormido solo se ve en el multímetro.

## El presupuesto de consumo

Con un ciclo de trabajo, la corriente media es la media ponderada de despierto y dormido. Con el sensor de arriba y los valores típicos a 5 V y 16 MHz:

```python
activo_ma = 10.0                  # despierto a 16 MHz y 5 V (figura 31-333, leída de la gráfica)
despierto_s = 23 / 960            # 23 caracteres a 9600 baudios: ~24 ms esperando a la UART
pila_mah = 2000                   # supuesto: pon la capacidad de tu batería


def dias(periodo_s, dormido_ua, extra_ma=0.0):
    dormido_mah = dormido_ua / 1000 * (periodo_s - despierto_s)
    media_ma = (activo_ma * despierto_s + dormido_mah) / periodo_s + extra_ma
    return round(pila_mah / media_ma / 24)


print(dias(despierto_s, 0))  # => 8
print(dias(1, 7 + 21), dias(1, 7))  # => 312 338
print(dias(60, 7 + 21), dias(60, 7))  # => 2606 7582
led_ma = (5 - 2) / 1.0            # LED de encendido con 1 kΩ (supuesto: mira tu esquema)
print(dias(60, 7, extra_ma=led_ma))  # => 28
```

Siempre despierto, la pila de 2000 mAh dura 8 días. Despertando cada segundo, unos 312: manda el rato despierto, casi todo esperando a la UART a 9600 baudios (a 115 200, 12 veces menos). Cada minuto, manda el chip dormido: con BOD, unos 7 años; sin él, más de 20, que en la práctica limita la autodescarga de la pila. La última línea es la decepción de quien lo prueba en un Arduino: un LED de encendido de 3 mA deja la pila en un mes. **La placa no es el chip**: el regulador tiene su corriente de reposo, el chip USB-serie (en el Uno, un ATmega16U2) no duerme y el LED no se apaga. Para pilas se usa el chip solo, o una placa mínima sin USB ni LED, a 3,3 V y 8 MHz (16 MHz piden más tensión: según la sección 29.3, la frecuencia máxima sube linealmente de 10 MHz a 2,7 V a 20 MHz a 4,5 V).

## El *watchdog*

El *watchdog* (sección 11.8) es un contador con su propio oscilador que, si el programa no lo reinicia (`wdt_reset()`, instrucción `wdr`) antes de su plazo (16 ms a 8 s, tabla 11-2), da una interrupción, un reset o las dos cosas (tabla 11-1). Si el firmware se cuelga, el reset lo devuelve a un estado conocido. El *fuse* WDTON lo deja siempre activo, sin que el software pueda apagarlo.

La parte difícil es **dónde** reiniciarlo. Si lo haces en la ISR de un temporizador, el *watchdog* ya no vigila nada: la ISR sigue llegando aunque el bucle principal esté colgado esperando a un sensor. Si lo haces en el bucle principal sin más, una tarea colgada que no bloquea el bucle tampoco se detecta. El patrón: cada tarea marca un bit cuando avanza, y el bucle solo reinicia el *watchdog* cuando están **todos**. Así se vigila un superbucle (capítulo 24); en un RTOS, la idea es la misma con una tarea vigilante.

```avr
#include "uart.h"
#include <avr/interrupt.h>
#include <avr/sleep.h>
#include <avr/wdt.h>
#include <util/delay.h>

// En .noinit: el arranque de avr-libc no las borra, sobreviven a un reset.
static uint8_t mcusr_copia __attribute__((section(".noinit")));
static uint16_t marca __attribute__((section(".noinit")));
static uint8_t arranques __attribute__((section(".noinit")));

// .init3 corre antes que main y antes de inicializar .data y .bss: lo antes posible.
__attribute__((naked, used, section(".init3"))) static void guardar_mcusr(void) {
    mcusr_copia = MCUSR;
    MCUSR = 0;                            // primero WDRF: si no, WDE no se deja borrar
    wdt_disable();
}

static uint8_t vivas;                     // un bit por tarea que ha dado señales de vida

static void tarea_sensor(uint8_t vuelta) {
    if (vuelta == 5) {                    // a la quinta vuelta espera al bus I2C,
        while (!(TWCR & _BV(TWINT))) {}   // que no responde nunca: se cuelga
    }
    vivas |= 1;
}

static void tarea_uart(void) { vivas |= 2; }

int main(void) {
    uart_iniciar();
    if (marca != 0xCAFE) {                // primer arranque: la RAM tenía basura
        marca = 0xCAFE;
        arranques = 0;
    }
    arranques++;
    if (arranques == 1) {
        printf("arranque 1, MCUSR = 0x%02X\n", mcusr_copia);  // => arranque 1, MCUSR = 0x01
    } else {
        printf("arranque 2, MCUSR = 0x%02X\n", mcusr_copia);  // => arranque 2, MCUSR = 0x08
        printf("causa: %s\n", (mcusr_copia & _BV(WDRF)) ? "watchdog" : "otra");  // => causa: watchdog
        cli();
        sleep_enable();
        sleep_cpu();
    }
    wdt_enable(WDTO_120MS);
    for (uint8_t vuelta = 0;; vuelta++) {
        tarea_sensor(vuelta);
        tarea_uart();
        if (vivas == 3) {                 // solo si todas han avanzado
            wdt_reset();
            vivas = 0;
        }
        _delay_ms(50);
    }
}
```

La tarea del sensor se cuelga a la quinta vuelta esperando un bus I2C que no responde (el bus colgado del capítulo 22), los bits dejan de completarse y, 120 ms después, el *watchdog* reinicia el chip. Las variables en la sección `.noinit` no las inicializa el arranque de avr-libc, así que sobreviven al reset (la «marca» distingue el primer arranque, con la RAM llena de basura).

## La causa del último reset

MCUSR (sección 11.9.1) dice qué causó el último reset: PORF (encendido, bit 0), EXTRF (patilla RESET), BORF (*brown-out*) y WDRF (*watchdog*, bit 3). Los bits se quedan a 1 hasta que los borras, así que hay que leerlos y borrarlos **lo antes posible**: el programa anterior lo hace en una función en `.init3`, que el arranque de avr-libc ejecuta antes de `main` (es el ejemplo de la documentación de `<avr/wdt.h>`). En el simulador, el primer arranque da 0x01 (PORF, como en el chip real) y el segundo, 0x08 (WDRF).

Guardarla en un registro de fallos en EEPROM es medio diagnóstico en el campo («14 resets por *watchdog* y 3 por *brown-out*»). Con un Arduino hay una trampa: el *bootloader* del Uno (la versión de optiboot que trae el núcleo AVR de Arduino) lee MCUSR, lo **pone a cero** y apaga el *watchdog* antes de saltar a tu programa, que leerá siempre 0. Las versiones recientes de optiboot dejan la copia en el registro r2; y grabando por ISP sin *bootloader*, MCUSR llega intacto.

## El *brown-out*

Cuando la tensión baja despacio (una pila que se agota, una fuente que se apaga), hay un intervalo en que el chip sigue funcionando pero mal: la CPU puede ejecutar instrucciones erróneas y una escritura en EEPROM a medias corromper datos (sección 8.4.2). El **detector de *brown-out*** (BOD, sección 11.5) mantiene el chip en reset mientras la tensión está por debajo de un umbral elegido con los *fuses* BODLEVEL (tabla 29-12): 1,8, 2,7 o 4,3 V típicos (márgenes de 1,7–2,0, 2,5–2,9 y 4,1–4,5 V). Los *fuses* del Uno (`efuse = 0xFD`) lo dejan en 2,7 V. A 16 MHz el chip necesita unos 3,8 V según la figura 29-1, así que el umbral de 4,3 V es el coherente con 16 MHz; 2,7 V protege la EEPROM pero no garantiza que la CPU funcione bien entre 2,7 y 3,8 V. Cuesta esos ~21 µA: en pilas se desconecta al dormir con BODS.

## La EEPROM y su vida

La EEPROM del ATmega328P (1 KB) aguanta 100 000 ciclos de escritura por celda (primera página de la hoja de datos) y cada escritura tarda 3,3 ms típicos (tabla 8-2):

```python
ciclos = 100_000                  # escrituras por celda (hoja de datos, primera página)
print(round(ciclos / (60 * 24), 1))  # => 69.4
huecos = 1024 // 4                # un registro de 4 bytes rotando por los 1024 bytes
print(round(ciclos * huecos / (60 * 24 * 365.25), 1))  # => 48.7
```

Escribir el mismo byte cada minuto lo gasta en 69 días. Repartiendo un registro de 4 bytes entre los 256 huecos (**nivelado de desgaste**), casi 49 años; cada registro lleva un número de secuencia para encontrar el más reciente tras un reset. Y escribe solo si el valor cambió (`eeprom_update_byte` compara antes). Lo mismo hace, a otra escala, el controlador de un SSD.

## Fallos que solo aparecen en el campo

En el campo aparecen las bajadas de tensión al arrancar un motor (capítulo 27 de *Circuitos*), el bus I2C colgado tras un reset (capítulo 22), el desbordamiento de `millis` a los 49 días (capítulo 24), la EEPROM gastada y la pila que solo se desborda con una combinación rara de interrupciones (capítulo 25). Tres defensas baratas: *watchdog* bien vigilado, BOD y un registro de la causa de cada reset.

## En la mesa

Graba el sensor que duerme con un potenciómetro en A0 (PC0): verás una línea por segundo, más o menos, según el oscilador del *watchdog* de tu chip. Para el consumo, el multímetro va en **serie** con la alimentación (capítulo 5 de *Circuitos*; la caída de tensión de la escala de µA puede dejar al chip sin tensión al despertar). En una placa Uno o Nano medirás el regulador, el USB y el LED, decenas de mA. Los µA del chip solo se ven con el ATmega328P solo en la placa de prototipos, con su cristal y a 5 V: del orden de 10 mA en los pulsos despierto y unos 7 µA dormido sin BOD (unos 28 con él), con la dispersión de los valores típicos. Calcula la autonomía con tus medidas en la función `dias`.

## Avería

Activas el *watchdog* en un firmware sin la función de `.init3` y lo grabas por ISP, sin *bootloader*. Al primer cuelgue, la placa se reinicia… y ya no deja de reiniciarse: por la UART sale el principio del mensaje de arranque, cortado, una y otra vez. Para estudiarlo en el simulador, este firmware cuenta los arranques y se detiene en el cuarto:

```avr
#include "uart.h"
#include <avr/interrupt.h>
#include <avr/sleep.h>
#include <avr/wdt.h>
#include <util/delay.h>

static uint16_t marca __attribute__((section(".noinit")));
static uint8_t arranques __attribute__((section(".noinit")));

int main(void) {                          // sin .init3: nadie borra WDRF al arrancar
    uart_iniciar();
    if (marca != 0xCAFE) {
        marca = 0xCAFE;
        arranques = 0;
    }
    arranques++;
    printf("arranque %u, WDTCSR = 0x%02X\n", arranques, WDTCSR);
    if (arranques == 4) {                 // para que el ejemplo termine
        cli();
        sleep_enable();
        sleep_cpu();
    }
    _delay_ms(30);                        // inicializar sensores, esperar a la fuente...
    wdt_enable(WDTO_250MS);
    for (;;) {
        while (!(TWCR & _BV(TWINT))) {}   // el cuelgue que el watchdog debía arreglar
    }
}
```

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La clave es WDTCSR = 0x08 tras el primer reset: WDE a 1 y WDP = 0000. «WDE is overridden by WDRF in MCUSR» (sección 11.9.2): mientras WDRF siga a 1, WDE está forzado y el *watchdog* sigue activo con el plazo más corto, **16 ms** (tabla 11-2). En el chip real, el `printf` del arranque (unos 27 ms a 9600 baudios) no termina antes del siguiente reset: bucle infinito, mensaje cortado. La nota de la sección 11.8 lo advierte: borra siempre WDRF y WDE al inicializar, aunque no uses el *watchdog*.

El simulador muestra bien el registro, pero no el plazo de 16 ms tras el reset (reinicia su cuenta de ciclos y el plazo se alarga), así que aquí el bucle lo provoca el cuelgue de cada arranque.

El arreglo es la función `guardar_mcusr` en `.init3`: `MCUSR = 0` primero (si no, WDE no se deja borrar) y `wdt_disable()`, antes de cualquier inicialización lenta. En un Uno no lo habrías visto porque optiboot lo hace; con el *bootloader* antiguo del Nano (el *Old Bootloader* del IDE, compilado sin la opción `WATCHDOG_MODS`), sí, y la placa entra en el bucle sin llegar a tu programa.
</details>

## Resumen

- Despierto a 16 MHz y 5 V, el ATmega328P gasta unos 10 mA; en *power-down* con el *watchdog*, unos 7 µA (gráficas de la hoja de datos; el simulador no mide consumo).
- Los modos de reposo paran relojes: en *power-down* solo despiertan el *watchdog*, INT0/1, cambio de pin, TWI y reset. Apaga ADC, comparador y BOD, y no dejes entradas al aire.
- La corriente media es la media ponderada: lo que manda es cuánto tiempo pasas despierto. Termina deprisa y duerme.
- La placa no es el chip: regulador, chip USB y LED de encendido gastan mil veces más que el ATmega dormido.
- El *watchdog* se reinicia solo cuando **todas** las tareas han dado señales de vida, nunca en una ISR de temporizador.
- Lee y borra MCUSR en `.init3`, y desactiva el *watchdog* allí: tras un reset por *watchdog*, WDRF fuerza WDE y el plazo es de 16 ms.
- El BOD evita que el chip funcione mal y corrompa la EEPROM con tensión baja. La EEPROM aguanta 100 000 escrituras por celda: reparte el desgaste.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué despertar el ADC, medir y dormir no ahorra nada si la conversión se hace en modo <em>idle</em> con la UART enviando a la vez? ¿Qué modo usarías para la conversión?</summary>

En *idle* solo se paran la CPU y la flash; la UART, los temporizadores y el ADC siguen, y la corriente típica es de 1,2 mA a 8 MHz y 5 V (tabla 29-8): ahorra algo, pero es mil veces más que *power-down*. Para convertir, el modo **ADC Noise Reduction** para también clkI/O (y con él la UART): gasta menos y el ADC mide con menos ruido digital (sección 10.4); su interrupción despierta al chip. Antes de entrar, espera a TXC0, o cortarás el carácter en curso.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula la autonomía del sensor si envía cada 10 s a 115 200 baudios en vez de cada segundo a 9600, con el BOD desconectado al dormir.</summary>

A 115 200 baudios, 23 caracteres tardan 23 / 11 520 ≈ 2 ms. Con la misma función del presupuesto, `despierto_s = 23 / 11520`, periodo 10 s y 7 µA dormido: la media es (10 mA · 0,002 s + 0,007 mA · 9,998 s) / 10 s ≈ 0,0090 mA, y 2000 mAh / 0,0090 mA ≈ 222 000 h, unos 25 años: en la práctica, lo que dure la pila por autodescarga. Las dos mejoras (enviar menos y enviar más deprisa) multiplican: el rato despierto pasa de 24 ms por segundo a 2 ms cada 10 s, 120 veces menos. Eso sí, a 115 200 baudios con 16 MHz el error de reloj es del 2,1 % con U2X y del −3,5 % sin él (capítulo 20).
</details>

<details class="ej" markdown="1">
<summary>3. Revisas un firmware generado con ayuda de una IA: llama a <code>wdt_reset()</code> en la ISR del Timer0 que cuenta los milisegundos, «para no tener que acordarse en el bucle». ¿Qué le dices?</summary>

Que así el *watchdog* no vigila nada útil. Si el bucle principal se cuelga (esperando a un sensor, en un bucle infinito por un estado imposible, con la pila de una tarea desbordada pero el *tick* aún vivo), la ISR del Timer0 sigue entrando cada milisegundo y reiniciando el *watchdog*: el chip queda colgado para siempre, que es justo lo que el *watchdog* debía evitar. Solo detectaría un fallo que parara también las interrupciones. La hoja de datos insiste en la misma idea al hablar del modo interrupción y reset (sección 11.9.2: no reactivar WDIE dentro de la propia ISR). Hay que reiniciarlo en el bucle principal, y solo cuando todas las tareas hayan marcado su bit de vida, como en el programa del capítulo.
</details>
