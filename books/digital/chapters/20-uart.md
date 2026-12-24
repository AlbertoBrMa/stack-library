# UART

Desde el capítulo 10, todos los programas del libro hablan por `printf`, y el texto aparece en tu PC por el cable USB. Debajo hay el protocolo de comunicación más viejo y más extendido de la electrónica: la **UART** (*universal asynchronous receiver-transmitter*), dos hilos y ningún reloj compartido. La usan los módulos GPS y Bluetooth, la consola de depuración de un router o de una Raspberry Pi, el *bootloader* de tu placa y medio mundo industrial.

Al terminar sabrás cómo es una trama, por qué funciona sin reloj y cuánto error de velocidad aguanta, de dónde salen el 2,1 % y el −3,5 % de 115 200 baudios a 16 MHz, por qué un puerto RS-232 destroza un pin, qué hace por dentro el `uart.h` del libro y cómo recibir sin perder caracteres con una interrupción y un búfer circular. Necesitas las interrupciones (capítulo 13), los temporizadores (capítulo 14) y el analizador lógico (capítulo 19).

## La trama

En reposo, la línea está **en alto**. Para enviar un byte, el transmisor la baja durante un bit (el **bit de inicio**), envía los 8 bits de datos empezando por el **menos significativo** y vuelve a subirla al menos un bit (el **bit de parada**). Opcionalmente, antes de la parada va un **bit de paridad**. La configuración más común, 8 datos, sin paridad y un bit de parada, se escribe **8N1**. La `O` (0x4F) del capítulo 19:

![Cronograma de la línea de la UART al enviar la O (0x4F = 0100 1111) en 8N1. La línea está en alto en reposo; baja durante el bit de inicio (0); luego van los bits de datos del b0 al b7: 1, 1, 1, 1, 0, 0, 1, 0, el menos significativo primero; después sube en el bit de parada (1) y se queda en alto, en reposo.](figures/20-uart-frame.svg "La trama 8N1 de la O: inicio, ocho bits empezando por b0 y parada")

La UART del ATmega328P (sección 20 de la hoja de datos, «USART0») admite de 5 a 9 bits de datos, paridad par, impar o ninguna, y uno o dos bits de parada: las 30 combinaciones. La **velocidad** se da en **baudios**, símbolos por segundo; aquí cada símbolo es un bit. A 9600 baudios, un bit dura 104 µs y un byte 8N1, diez bits: 1,04 ms, unos 960 bytes por segundo. El 20 % de la línea se va en inicio y parada.

Los dos lados tienen que estar de acuerdo **de antemano** en la velocidad y el formato: no hay negociación. Si no coinciden, el receptor lee basura, como viste en el decodificador del capítulo 19.

## Sin reloj compartido: muestrear en el centro

En SPI e I2C (capítulos 21 y 22), un hilo de reloj dice cuándo leer cada bit. En la UART no hay reloj: cada lado tiene el suyo, y el receptor se **sincroniza en cada byte** con el flanco de bajada del bit de inicio. La hoja de datos (secciones 20.8.1 y 20.8.2) cuenta cómo lo hace el ATmega328P:

- Muestrea la línea **16 veces por bit** (8 con U2X, el modo de doble velocidad).
- Al ver el flanco de bajada, mira las muestras 8, 9 y 10 (el centro del bit de inicio). Si la mayoría está en alto, era un pico de ruido y lo ignora.
- Para cada bit de datos, vota con las muestras 8, 9 y 10. Si el bit de parada sale a 0, marca un **error de trama** (FE0).

Desde el flanco de inicio, el receptor cuenta con **su** reloj: si los relojes difieren, el punto de muestreo se desplaza bit a bit, y en la parada (a 9,5 bits del flanco) el desfase acumulado no puede pasar de medio bit. Tramas más largas toleran menos. La ecuación 1 de la sección 20.8.3 da los límites, con D bits de datos y paridad, S muestras por bit y SF, SM las muestras de votación (8 y 9; con U2X, 4 y 5):

```python
def margen(d, s):
    sf, sm = (8, 9) if s == 16 else (4, 5)
    rslow = (d + 1) * s / (s - 1 + d * s + sf)
    rfast = (d + 2) * s / ((d + 1) * s + sm)
    return round(rslow * 100, 2), round(rfast * 100, 2)

print(margen(8, 16))  # => (95.36, 104.58)
print(margen(8, 8))  # => (96.0, 103.9)
```

Con 8N1, la velocidad entrante puede desviarse un ±4,6 % **en total** (−4,0 %/+3,9 % con U2X): las filas D = 8 de las tablas 20-2 y 20-3. Como el error se reparte entre los dos lados, la hoja de datos **recomienda** ±2,0 % en el receptor (±1,5 % con U2X).

## El error de baudios

El generador de baudios divide el reloj del chip por un número entero. La tabla 20-1 da las fórmulas: `baudios = F_CPU / (16·(UBRR0 + 1))` en modo normal y `F_CPU / (8·(UBRR0 + 1))` con U2X. Como UBRR0 es entero, casi nunca sale la velocidad exacta:

```python
def ubrr(f_cpu, baudios, u2x):
    div = 8 if u2x else 16
    n = round(f_cpu / (div * baudios)) - 1
    real = f_cpu / (div * (n + 1))
    return n, round((real / baudios - 1) * 100, 1)

print(ubrr(16e6, 9600, False), ubrr(16e6, 9600, True))  # => (103, 0.2) (207, 0.2)
print(ubrr(16e6, 115200, False), ubrr(16e6, 115200, True))  # => (8, -3.5) (16, 2.1)
```

Son los de la tabla 20-7 para 16 MHz. A 9600 baudios, un 0,2 %. A 115 200, un −3,5 % en modo normal y un +2,1 % con U2X, por encima del ±1,5 % recomendado. Suele funcionar porque los puentes USB-serie generan los baudios con precisión y casi todo el margen total (+3,9 %) queda para el AVR; con otro AVR al otro lado, ya no. Por eso existen los cristales de 18,432 o 14,7456 MHz: 0,0 % en todas las velocidades de la tabla.

`util/setbaud.h` de avr-libc hace esta cuenta en el preprocesador: calcula UBRR redondeando, comprueba si el error supera `BAUD_TOL` (un 2 % si no defines otra cosa), prueba U2X si hace falta y, si ni así cabe, avisa:

```bash
avr-gcc -mmcu=atmega328p -DF_CPU=16000000UL -c baudios.c   # baudios.c: BAUD 115200 y setbaud.h
```

```text
In file included from baudios.c:2:
/usr/avr/include/util/setbaud.h:221:4: warning: #warning "Baud rate achieved is higher than allowed" [-Wcpp]
  221 | #  warning "Baud rate achieved is higher than allowed"
      |    ^~~~~~~
```

Con el `-Werror` de los ejemplos del libro, ese aviso es un error. Si decides aceptar el 2,1 %, dilo en el código con `BAUD_TOL`. Este programa calcula los valores para 115 200 baudios después de haber incluido el `uart.h` del capítulo 10 (que fija 9600; `setbaud.h` está pensado para incluirse varias veces):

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
#undef BAUD
#undef BAUD_TOL
#define BAUD 115200
#define BAUD_TOL 3          // aceptado: +2,1 % con U2X (tabla 20-7)
#include <util/setbaud.h>

int main(void) {
    uart_iniciar();          // la UART sigue a 9600: solo se imprimen los valores
    printf("UBRR=%lu U2X=%d\n", UBRR_VALUE, USE_2X);  // => UBRR=16 U2X=1
}
```

El otro lado de la cuenta es el **reloj**. Un cristal de 16 MHz tiene errores de decenas de ppm, despreciables aquí. Un resonador cerámico es menos preciso: la propia hoja de datos avisa de que con un resonador el reloj «puede diferir más de un 2 %» según su tolerancia. Y el oscilador RC interno de 8 MHz sale de fábrica calibrado con un ±10 % (a 3 V y 25 °C, tabla 29-9); calibrándolo tú se llega al ±1 %. Sin calibrar, no sirve para una UART fiable.

## TTL frente a RS-232

La UART del chip trabaja con **niveles lógicos**: 0 V es un 0 y Vcc es un 1, en reposo alto. Se le llama «serie TTL». El puerto serie de los PC antiguos y de muchos equipos industriales es **RS-232** (norma TIA-232): la misma trama, pero **invertida** y a otras tensiones. Un 1 (y el reposo) es una tensión **negativa**, entre −3 y −15 V; un 0, positiva, entre +3 y +15 V.

Conectar un RS-232 a un pin del ATmega328P es dañarlo: la sección 29.1 (*Absolute Maximum Ratings*) permite entre −0,5 V y Vcc + 0,5 V en un pin. Los diodos de protección (capítulo 2) conducen y, según la corriente que pueda dar el otro lado, el pin muere. Entre los dos va un chip **transceptor** (los clásicos son de la familia MAX232) que genera las tensiones con bombas de carga y hace la inversión. Antes de conectar un equipo desconocido, mide su TX en reposo con el multímetro: ~5 V o ~3,3 V es TTL; negativo, RS-232.

El otro error clásico es cruzar mal: el **TX** de uno va al **RX** del otro, y las masas, unidas. Con 3,3 V en un lado y 5 V en el otro, el TX de 5 V necesita un adaptador de niveles hacia el RX de 3,3 V (capítulo 6).

## El USB-serie de la placa

El ATmega328P no tiene USB. En la placa hay otro chip (un ATmega16U2 en el Uno original, un CH340 o un FT232 en muchos clones) que hace de **puente USB-serie**: para el PC es un puerto serie (`/dev/ttyACM0` o `/dev/ttyUSB0`, capítulo 10), y por el otro lado saca una UART TTL hacia PD0 (RXD, D0) y PD1 (TXD, D1) del ATmega. La velocidad que eliges en el PC viaja por USB hasta el puente, que la genera.

Un detalle con consecuencias: la línea DTR del puente está conectada, a través de un condensador, al reset del ATmega. Al **abrir el puerto**, el PC mueve DTR y la placa se reinicia; el *bootloader* espera unos instantes por si llega un programa nuevo y luego arranca el tuyo. Así graba `avrdude` sin pulsar reset, pero también significa que tu programa de Python reinicia la placa cada vez que abre el puerto, y que lo que envíe en los primeros instantes se lo come el *bootloader*.

## El `uart.h` por dentro

Todo el periférico son cuatro grupos de registros (sección 20.11):

- **UBRR0** (UBRR0H y UBRR0L, 12 bits): el divisor de baudios. Escribir UBRR0L actualiza el divisor al instante, por eso `uart_iniciar` escribe primero la parte alta.
- **UCSR0A**, estado: **RXC0** (hay un byte por leer), **TXC0** (la trama ha salido entera y no queda nada), **UDRE0** (cabe otro byte en el registro de transmisión), los errores **FE0** (trama), **DOR0** (desbordamiento) y **UPE0** (paridad), y **U2X0**.
- **UCSR0B**, control: **RXEN0** y **TXEN0** encienden receptor y transmisor (y le quitan los pines PD0 y PD1 al GPIO); **RXCIE0**, **TXCIE0** y **UDRIE0** habilitan las tres interrupciones.
- **UCSR0C**, formato: modo, paridad, bits de parada y tamaño. Su valor tras el reset, 0x06, ya es asíncrono 8N1: por eso `uart_iniciar` no lo toca.
- **UDR0**: escribir en él envía; leerlo saca el byte recibido. Son dos registros distintos en la misma dirección.

`uart_escribir` espera a **UDRE0**, no a TXC0: el transmisor tiene un registro de espera además del de desplazamiento, así que se puede escribir el byte siguiente mientras sale el anterior y la línea no para entre tramas. TXC0 sirve cuando necesitas saber que el último bit ha salido **del todo**: antes de dormir el chip o de soltar la línea en un bus RS-485. `uart_leer` espera a **RXC0** y lee UDR0, lo que borra la bandera. `FDEV_SETUP_STREAM` construye un `FILE` de avr-libc con esas dos funciones, y `stdout = stdin = &uart` hace que `printf` y `fgets` pasen por ellas. Compruébalo leyendo los registros tras `uart_iniciar`:

```avr
#include "uart.h"

int main(void) {
    uart_iniciar();
    printf("UBRR0=%u U2X0=%d\n", UBRR0, !!(UCSR0A & _BV(U2X0)));  // => UBRR0=103 U2X0=0
    printf("UCSR0C=%02X\n", UCSR0C);  // => UCSR0C=06
}
```

Ojo con `printf` en sí: espera activamente a que salga cada byte. Un mensaje de 35 caracteres a 9600 baudios bloquea el programa unos 36 ms. Para el primer firmware no importa; en el capítulo 24, sí.

## Recibir con interrupción y búfer circular

`uart_leer` tiene un problema más grave: si el programa está ocupado cuando llegan los bytes, no los recoge. El receptor del ATmega328P guarda **dos** bytes en UDR0 y un tercero en el registro de desplazamiento; si empieza a llegar un cuarto, ese se pierde y se activa **DOR0** (sección 20.11.2). A 9600 baudios llega un byte cada 1,04 ms: con estar 4 ms ocupado (un `_delay_ms`, una conversión lenta, un `printf` largo), pierdes datos.

**Un límite del simulador:** simavr guarda los bytes entrantes en una cola de 64 posiciones y no modela el desbordamiento. Un programa que espera 30 ms y luego lee con `uart_leer` recibe en el simulador los diez bytes de `abcdefghij`; en el chip, según la hoja de datos, leería tres y DOR0 a 1. Por eso esa versión no sale aquí como ejemplo.

La solución: una **ISR** (USART_RX, habilitada con RXCIE0) saca cada byte en cuanto llega y lo deja en un **búfer circular** del que el bucle lee cuando puede. Con un productor y un consumidor no hace falta deshabilitar interrupciones: cada índice lo escribe solo uno de los dos y, con 8 bits, se lee de una vez (capítulo 13).

![Un búfer circular de 8 casillas dibujado dos veces. A la izquierda, como un anillo de casillas numeradas de 0 a 7 en el sentido del reloj; las casillas 2 a 5 guardan 'h', 'o', 'l' y 'a', y el resto están vacías. Una flecha marca la cola en la casilla 2 (el siguiente byte que leerá el bucle) y otra la cabeza en la casilla 6 (donde escribirá la ISR el siguiente byte). A la derecha, el mismo búfer como el array datos[8] que lo guarda en memoria, con la cola en el índice 2 y la cabeza en el 6. Al pasar de la casilla 7, los índices vuelven a la 0.](figures/20-ring-buffer.svg "Búfer circular: la ISR escribe en la cabeza y el bucle lee en la cola; los dos índices dan la vuelta")

Primero, probado en el PC:

```c
// archivo: cola.h
// Búfer circular de bytes para un productor (la ISR) y un consumidor (el bucle principal).
#ifndef COLA_H
#define COLA_H
#include <stdbool.h>
#include <stdint.h>

#define COLA_TAM 64                     // potencia de dos: el índice se ajusta con una máscara
#define COLA_MASCARA (COLA_TAM - 1)

typedef struct {
    volatile uint8_t datos[COLA_TAM];   // también volatile: ver el texto
    volatile uint8_t cabeza;            // donde escribe el productor
    volatile uint8_t cola;              // donde lee el consumidor
} cola_t;

static inline bool cola_meter(cola_t *c, uint8_t byte) {
    uint8_t siguiente = (c->cabeza + 1) & COLA_MASCARA;
    if (siguiente == c->cola) {
        return false;                   // llena: se pierde el byte
    }
    c->datos[c->cabeza] = byte;
    c->cabeza = siguiente;              // publicar después de escribir el dato
    return true;
}

static inline bool cola_sacar(cola_t *c, uint8_t *byte) {
    if (c->cola == c->cabeza) {
        return false;                   // vacía
    }
    *byte = c->datos[c->cola];
    c->cola = (c->cola + 1) & COLA_MASCARA;
    return true;
}
#endif
```

```c
#include <stdio.h>
#include "cola.h"

int main(void) {
    cola_t c = {0};
    int metidos = 0;
    while (cola_meter(&c, (uint8_t)metidos)) {
        metidos++;
    }
    printf("caben %d\n", metidos);  // => caben 63
    uint8_t b, ultimo = 0;
    for (int i = 0; i < 40; i++) {
        cola_sacar(&c, &b);
    }
    for (int i = 0; i < 30; i++) {
        cola_meter(&c, (uint8_t)(100 + i));   // da la vuelta al final del array
    }
    int sacados = 0;
    while (cola_sacar(&c, &b)) {
        sacados++;
        ultimo = b;
    }
    printf("%d %u\n", sacados, ultimo);  // => 53 129
}
```

Caben 63, no 64: una posición queda siempre libre para distinguir «llena» (la cabeza alcanzaría a la cola) de «vacía» (son iguales). El orden importa: `cola_meter` escribe el dato y **después** avanza la cabeza, y `cola_sacar` lee el dato y después avanza la cola; al revés, el otro lado podría ver un índice que apunta a una posición aún sin escribir, o ya reutilizada. Por eso `datos` también es `volatile`: el compilador puede reordenar un acceso normal respecto a uno `volatile`, pero no dos `volatile` entre sí (capítulo 11). El comprobador de los ejemplos del AVR trabaja en otro directorio, así que el mismo `cola.h` se repite para él:

```avr
// archivo: cola.h
// Búfer circular de bytes para un productor (la ISR) y un consumidor (el bucle principal).
#ifndef COLA_H
#define COLA_H
#include <stdbool.h>
#include <stdint.h>

#define COLA_TAM 64                     // potencia de dos: el índice se ajusta con una máscara
#define COLA_MASCARA (COLA_TAM - 1)

typedef struct {
    volatile uint8_t datos[COLA_TAM];   // también volatile: ver el texto
    volatile uint8_t cabeza;            // donde escribe el productor
    volatile uint8_t cola;              // donde lee el consumidor
} cola_t;

static inline bool cola_meter(cola_t *c, uint8_t byte) {
    uint8_t siguiente = (c->cabeza + 1) & COLA_MASCARA;
    if (siguiente == c->cola) {
        return false;                   // llena: se pierde el byte
    }
    c->datos[c->cabeza] = byte;
    c->cabeza = siguiente;              // publicar después de escribir el dato
    return true;
}

static inline bool cola_sacar(cola_t *c, uint8_t *byte) {
    if (c->cola == c->cabeza) {
        return false;                   // vacía
    }
    *byte = c->datos[c->cola];
    c->cola = (c->cola + 1) & COLA_MASCARA;
    return true;
}
#endif
```

## Un mini intérprete de órdenes

Con la cola, el bucle principal puede juntar líneas sin bloquearse y ejecutar órdenes. Este intérprete entiende `led 1`, `led 0` (el LED de PB5, D13), `eco <texto>` y `fin`. Para demostrar que no se pierde nada, nada más arrancar se pone a «trabajar» 40 ms mientras llegan las órdenes, un carácter por milisegundo:

```avr
// uart-entrada: led 1\nled 0\neco hola\nxyz\nfin\n
#include "uart.h"
#include "cola.h"
#include <avr/interrupt.h>
#include <string.h>
#include <util/delay.h>

static cola_t rx;
static volatile uint8_t perdidos;

ISR(USART_RX_vect) {
    uint8_t byte = UDR0;                 // leer UDR0 borra RXC0
    if (!cola_meter(&rx, byte)) {
        perdidos++;
    }
}

static char linea[32];
static uint8_t largo;

static bool linea_lista(void) {          // no bloquea: junta lo que haya llegado
    uint8_t b;
    while (cola_sacar(&rx, &b)) {
        if (b == '\n' || b == '\r') {    // los terminales envían \r al pulsar Intro
            if (largo == 0) {
                continue;                // línea vacía (o el \n de un \r\n)
            }
            linea[largo] = '\0';
            largo = 0;
            return true;
        }
        if (largo < sizeof linea - 1) {
            linea[largo++] = (char)b;
        }
    }
    return false;
}

int main(void) {
    uart_iniciar();
    UCSR0B |= _BV(RXCIE0);
    DDRB |= _BV(PB5);
    sei();
    _delay_ms(40);                       // trabajo largo: mientras, llegan bytes
    uint8_t esperando = (rx.cabeza - rx.cola) & COLA_MASCARA;
    printf("listo: %u bytes esperando\n", esperando);  // => listo: 29 bytes esperando
    for (;;) {
        if (!linea_lista()) {
            continue;                    // aquí irían las demás tareas
        }
        if (strcmp(linea, "led 1") == 0) {
            PORTB |= _BV(PB5);
            printf("ok\n");  // => ok
        } else if (strcmp(linea, "led 0") == 0) {
            PORTB &= ~_BV(PB5);
            printf("ok\n");  // => ok
        } else if (strncmp(linea, "eco ", 4) == 0) {
            printf("%s\n", linea + 4);  // => hola
        } else if (strcmp(linea, "fin") == 0) {
            break;
        } else {
            printf("? %s\n", linea);  // => ? xyz
        }
    }
    printf("fin (%u perdidos)\n", perdidos);  // => fin (0 perdidos)
}
```

Los 29 bytes llegaron mientras el programa estaba ocupado y la ISR los guardó todos (las órdenes van en el orden de las ramas del código para que cada respuesta corresponda a su `printf` anotado). Con 63 posiciones a 9600 baudios, el bucle puede estar ocupado unos 65 ms sin perder nada. La transmisión se hace igual, con otra cola y la interrupción **USART_UDRE**, y `printf` deja de bloquear.

**Control de flujo.** Si ni con búfer da abasto, hay que frenar al emisor: con **RTS/CTS**, dos hilos más; con **XON/XOFF**, los caracteres 0x13 (para) y 0x11 (sigue) por la propia línea. El ATmega328P no implementa ninguno: se hacen con un pin o en la ISR.

## En la mesa

Graba el intérprete en la placa (sin el `_delay_ms(40)`, que solo estaba para la demostración) y habla con él desde el PC. Con un terminal: `picocom -b 9600 /dev/ttyACM0` (o `ttyUSB0`; se sale con Ctrl-A Ctrl-X), escribe `led 1` y pulsa Intro. Esperado: `ok` y el LED de D13 encendido. `picocom` no muestra lo que escribes salvo que añadas `--echo`.

Desde Python, con **pyserial**, que no está en la biblioteca estándar (`pip install pyserial` en un entorno virtual): por eso este ejemplo no se ejecuta aquí.

```py
import time
import serial   # pyserial

with serial.Serial("/dev/ttyACM0", 9600, timeout=1) as placa:
    time.sleep(2)                 # abrir el puerto reinicia la placa: espera al bootloader
    placa.reset_input_buffer()    # descarta el "listo" y lo que haya llegado
    for orden in (b"led 1\n", b"eco desde Python\n", b"led 0\n"):
        placa.write(orden)
        print(placa.readline())   # b'ok\n', b'desde Python\n', b'ok\n'
```

Sin el `sleep`, las primeras órdenes llegan mientras el *bootloader* está escuchando y se pierden: es el reinicio por DTR. Prueba también a enviar 100 caracteres de golpe con `placa.write(b"eco " + b"x" * 100 + b"\n")`: la respuesta sale recortada a 27 `x` (la línea tiene 32 posiciones) y no se pierde nada más. Si quitas la ISR y vuelves a `fgets` con un `_delay_ms(20)` en el bucle, verás desaparecer caracteres.

## Avería

**Avería 1.** Un compañero graba un programa que imprime `hola` y espera un segundo con `_delay_ms(1000)`, en bucle. En el terminal, a 9600 baudios, aparecen caracteres como `�x�`, y además cada dos segundos, no cada uno. Con el analizador lógico en PD1, el bit más corto mide 208 µs.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Un bit de 208 µs es de 4800 baudios, justo la mitad de lo configurado, y el retardo de un segundo dura dos: **todo** va a la mitad. Eso no es un error de la UART, sino del reloj: el programa se compiló con `F_CPU=16000000UL`, `setbaud.h` y `_delay_ms` hicieron sus cuentas para 16 MHz, y el chip va a 8 MHz (una placa de 3,3 V a 8 MHz, o los *fuses* configurados para el oscilador interno, capítulo 9). El arreglo es compilar con la `F_CPU` real, o devolver los *fuses* a su sitio.

La lección general: **cuando la UART da basura, mide el bit**. Un factor 2 exacto apunta a `F_CPU` o a U2X; un factor raro, a otra `BAUD` en un lado o a un reloj fuera de tolerancia; si el bit mide lo correcto, el problema es el formato (paridad, bits de parada) o la inversión (RS-232).
</details>

**Avería 2.** El intérprete de órdenes funciona tecleando, pero cuando un script le envía cinco órdenes seguidas sin esperar, responde a la primera y a veces a la segunda, y el resto se pierde. Es una versión anterior que lee con `fgets(linea, sizeof linea, stdin)` y que, tras cada orden, llama a una función que mide el ADC promediando 64 lecturas con `_delay_ms(1)` entre ellas.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Durante los 64 ms de la función del ADC nadie lee UDR0; llegan unos 60 caracteres y el receptor solo guarda tres. El resto se pierde y DOR0 se pone a 1 (compruébalo imprimiendo `UCSR0A` tras la función lenta: el bit 3). Tecleando no pasa porque nadie escribe tan deprisa. El arreglo: recibir en la ISR hacia el búfer circular, y que la función lenta no bloquee (una lectura por vuelta del bucle, capítulo 24). En el simulador no lo verías: no modela el desbordamiento.
</details>

## Resumen

- La UART envía tramas con **bit de inicio**, datos (el menos significativo primero), paridad opcional y **bit de parada**; la línea reposa en alto. 8N1 a 9600 baudios: 1,04 ms por byte.
- No hay reloj compartido: el receptor se sincroniza con cada bit de inicio y vota en el **centro** de cada bit (muestras 8, 9 y 10 de 16). El error total tolerable con 8N1 es de unos ±4,5 % (tabla 20-2); se recomienda ±2 % por lado.
- `baudios = F_CPU/(16·(UBRR0+1))` (u 8 con **U2X**). A 16 MHz, 9600 da un 0,2 % y 115 200, un −3,5 % o un +2,1 % con U2X; `setbaud.h` lo calcula y avisa si pasa de `BAUD_TOL`.
- **TTL** (0 y Vcc) no es **RS-232** (invertido, ±3 a ±15 V): conectar RS-232 a un pin lo daña; entre medias, un transceptor.
- El puente USB-serie de la placa reinicia el ATmega al abrir el puerto (DTR).
- El receptor solo guarda tres bytes: recibe en la ISR de **USART_RX** hacia un **búfer circular** de un productor y un consumidor. simavr no modela el desbordamiento (DOR0).

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un sensor envía tramas de 8 bits con paridad par y un bit de parada (8E1) a 19 200 baudios, y tu ATmega328P va a 16 MHz. ¿Qué UBRR0 y qué error salen? ¿Cuánto error total tolera esta trama?</summary>

`round(16e6/(16·19 200)) − 1 = 51`, que da 19 230,8 baudios: +0,2 % (tabla 20-7). Con paridad, D = 9: la tabla 20-2 da +4,14 %/−4,19 % en total y ±1,5 % recomendado; sobra. En el código, `UCSR0C = _BV(UPM01) | _BV(UCSZ01) | _BV(UCSZ00)` (UPM01:00 = 10 es paridad par, tabla 20-9), y UPE0 se mira **antes** de leer UDR0, porque leerlo descarta los indicadores de ese byte.
</details>

<details class="ej" markdown="1">
<summary>2. En una cola de transmisión, el bucle principal mete bytes y la ISR de <code>USART_UDRE</code> los saca. ¿Qué falla si <code>cola_meter</code> avanza la cabeza antes de escribir el dato?</summary>

El bucle hace `c->cabeza = siguiente` y, antes de escribir el dato, salta la interrupción de UDRE. La ISR ve la cola no vacía, envía el contenido viejo de esa posición, y al volver el bucle escribe el dato bueno donde ya nadie lo leerá. Tiene que coincidir la interrupción entre dos instrucciones: en las pruebas casi nunca sale y en el campo, de vez en cuando (un carácter cambiado en un mensaje largo). En la recepción no puede pasar, porque el bucle no interrumpe a la ISR, pero «primero el dato, luego el índice» hace la cola correcta en los dos sentidos. Y si `datos` no fuera `volatile`, el compilador podría reordenar las dos escrituras aunque el fuente esté en orden.
</details>

<details class="ej" markdown="1">
<summary>3. Conectas un módulo GPS que transmite a 9600 baudios (8N1) frases de unos 70 caracteres, una por segundo, y tu bucle principal tarda hasta 50 ms por vuelta. ¿Te basta la cola de 64 bytes del capítulo? ¿Y si el GPS envía cinco frases seguidas cada segundo?</summary>

En 50 ms llegan unos 48 caracteres (uno cada 1,04 ms): caben en 63, y en cada vuelta el bucle vacía la cola y va juntando la línea. Con cinco frases seguidas el flujo es continuo, pero entre dos vaciados siguen llegando como mucho 48: también cabe. Lo que importa no es el tamaño de la ráfaga, sino cuántos bytes llegan **entre dos vaciados**. Con vueltas de 70 ms llegarían 67 y se perderían cuatro: agranda la cola a 128 (64 bytes más de RAM) o acorta el peor tiempo de vuelta.
</details>
