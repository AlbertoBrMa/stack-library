# Firmware que no se cuelga

Un firmware que pasa todas las pruebas de la mesa puede fallar en el campo por razones que en la mesa no existen: un corte de luz justo mientras guardaba la configuración, un bit de la RAM que cambia por una interferencia, un cable del sensor que se suelta, una combinación de interrupciones que solo se da una vez al mes y desborda la pila. No se trata de escribir código sin errores, que no existe, sino de que cuando algo vaya mal el aparato **lo detecte, se ponga en un estado seguro y lo recuerde** para quien venga a repararlo.

El capítulo 26 de *Electrónica digital* puso las primeras piedras: el *watchdog* bien vigilado, la causa del reset y el *brown-out*. Aquí se construye encima: los pines antes de `main`, la configuración en EEPROM que sobrevive a un corte (CRC, doble copia y número de secuencia), el autotest de RAM y flash, la pila, los sensores que dan valores imposibles y los bucles de reinicios. Todo en el ATmega328P simulado con simavr, con fallos sembrados, y la lógica, probada en el PC contra todos los casos posibles.

## Qué puede ir mal en un firmware que funciona

Los fallos vienen de tres sitios, y cada uno tiene su defensa: el **entorno** (la tensión que baja o se corta, un transitorio que cambia un bit de la RAM, la EEPROM que se gasta), las **entradas** (un sensor desconectado o un periférico que no contesta, como el bus I2C colgado del capítulo 22 de *Digital*) y el **propio código** (una espera sin plazo, un estado que ningún `case` contempla, una pila que crece más de lo medido). La respuesta tiene siempre tres partes: **detectar** (un CRC que no cuadra, una lectura fuera de rango, el *watchdog*), **ir a un estado seguro** (el que hace menos daño si el aparato no sabe qué pasa: en la planta térmica de *Señales y control*, calefactor apagado; en otros aparatos lo decide el análisis del capítulo 10) y **recordar**, porque «a veces se reinicia» no se puede diagnosticar y «14 resets por *watchdog* desde la última revisión», sí.

![Diagrama de flujo del arranque defensivo. En una columna, de arriba abajo y unidos por flechas: Reset de cualquier causa, con la nota de que el hardware deja todos los pines en entrada; .init3, que copia y borra MCUSR, apaga el watchdog y pinta la pila; Pines seguros, escribiendo PORT a 0 antes que DDR y con la potencia apagada; Autotest, con March C- de la RAM y CRC de la flash; Configuración, que usa la copia A o B con CRC bien o, si no hay ninguna, los valores por defecto; Contador de resets, que pregunta si ha habido tres resets por watchdog seguidos; y Bucle normal, con los sensores en rango, la pila con margen y el watchdog. Desde Autotest (si falla), desde Contador de resets (si la respuesta es sí) y desde Bucle normal (si hay un fallo) salen líneas hacia una caja a la derecha, Modo seguro: salidas de potencia a 0, aviso por la UART, no reintenta solo y sigue alimentando el watchdog.](figures/09-boot-sequence.svg "El arranque de un firmware defensivo: cada paso puede mandar al modo seguro")

La figura es el mapa del capítulo: cada caja es una sección.

## El estado seguro empieza antes de `main`

Entre que el chip recibe tensión y que tu código escribe el primer registro pasan milisegundos (el retardo de arranque de los *fuses*) o segundos (el *bootloader* del Arduino, o el rato que el programador ISP tiene el chip en reset mientras graba). Durante ese tiempo manda el hardware. La hoja de datos del ATmega328P lo dice en dos sitios: «The I/O ports of the AVR are immediately reset to their initial state when a reset source goes active. This does not require any clock source to be running» (sección 11.1), y «The port pins are tri-stated when reset condition becomes active, even if no clocks are running» (sección 14.2.1). Después del reset, DDRx y PORTx valen 0: **todos los pines son entradas en alta impedancia**.

Eso es bueno, pero no basta: una entrada en alta impedancia no fija nada. La puerta de un MOSFET conectada a un pin al aire queda flotando, y una puerta flotante se carga con cualquier cosa. La cuenta con el IRLZ44N de la planta térmica (hoja de datos de Infineon: V_GS(th) entre 1,0 y 2,0 V, fuga de puerta de 100 nA como máximo, C_iss = 1700 pF y C_rss = 150 pF a 25 V):

```python
fuga = 100e-9                     # A, I_GSS máxima a 16 V
r_puerta = 100e3                  # resistencia de puerta a masa
print(round(fuga * r_puerta * 1000, 1))  # => 10.0
# Sin resistencia, al conectar los 12 V el drenador salta y arrastra la puerta por C_GD:
ciss, crss = 1700e-12, 150e-12
print(round(12 * crss / ciss, 2))  # => 1.06
print(round(r_puerta * ciss * 1e6))  # => 170
```

Con 100 kΩ a masa, la peor fuga deja la puerta a 10 mV: el MOSFET no se entera. Sin ella, el simple escalón de 12 V en el drenador al enchufar la fuente lleva la puerta flotante a algo más de 1 V por el divisor capacitivo (y C_GD crece mucho con poca tensión, capítulo 7 de *Electrónica de potencia*): justo en el umbral mínimo. Y la resistencia descarga esa carga en unos 170 µs. Por eso la planta térmica, el capítulo 18 de *Digital* y todos los montajes de potencia del libro anterior llevan esa resistencia: **el estado seguro durante el reset lo pone el hardware**, no el firmware.

Cuando por fin arranca tu código, el orden de las escrituras importa. Si una salida de potencia tiene que quedar a 0, se escribe primero PORTx (que con DDRx = 0 solo quitaría un *pull-up*) y después DDRx: así el pin pasa de alta impedancia a salida baja sin estados intermedios. Al revés no hay problema para un 0, pero sí para un 1 o si PORTx tenía otro valor: la sección 14.2.3 avisa de que entre alta impedancia y salida alta hay que pasar por un estado intermedio, con *pull-up* o con salida baja. Y otra regla de orden: **lo primero son las salidas peligrosas**; inicializar la UART, leer la configuración y saludar por el puerto serie viene después.

## La configuración en la EEPROM

Un termostato guarda su consigna; una báscula, su calibración (capítulo 27 de *Electrónica analógica*). ¿Qué queda si se corta la luz mientras se escribe? La sección 8.4.2 de la hoja de datos da dos riesgos: con tensión baja, la escritura puede no hacerse bien, y la CPU puede ejecutar instrucciones erróneas. Su remedio es el *brown-out*, y añade un detalle tranquilizador: «If a reset occurs while a write operation is in progress, the write operation will be completed provided that the power supply voltage is sufficient». Pero eso protege **un byte**. Una configuración tiene varios, se escriben de uno en uno, 3,3 ms cada uno (tabla 8-2), y el corte puede llegar entre dos: media configuración nueva y media vieja. Peor aún sin BOD, donde el byte que se estaba escribiendo puede quedar con cualquier valor.

La defensa tiene tres piezas.

**Un CRC** para saber si una copia está entera. Una suma de los bytes no sirve: dos errores que se compensan la dejan igual. Un CRC trata los datos como un polinomio binario y se queda con el resto de dividirlo entre un polinomio fijo; el de `_crc_ccitt_update` de avr-libc es x¹⁶ + x¹² + x⁵ + 1 (0x1021; 0x8408 procesado desde el bit menos significativo). Por construcción detecta cualquier error de uno o dos bits (en bloques de menos de 32 767 bits) y cualquier ráfaga de hasta 16 bits, que incluye un byte entero estropeado; de los errores al azar más grandes deja pasar uno de cada 65 536. Como el CRC es lineal, dos errores de un bit solo se confunden si tienen el mismo «síndrome» (el CRC del error solo), y eso se comprueba en un momento:

```python
import random

def crc16(datos, crc=0xFFFF):
    """El CRC de _crc_ccitt_update de avr-libc (CRC-16/MCRF4XX en los catálogos)."""
    for b in datos:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ 0x8408 if crc & 1 else crc >> 1
    return crc

print(hex(crc16(b"123456789")))  # => 0x6f91

def sindrome(bit, n=64):
    error = bytearray(n)
    error[bit // 8] ^= 1 << (bit % 8)
    return crc16(error, crc=0)

sindromes = [sindrome(b) for b in range(64 * 8)]
print(len(sindromes), len(set(sindromes)), 0 in sindromes)  # => 512 512 False
```

Los 512 síndromes de un bloque de 64 bytes son distintos y ninguno es cero: cualquier error de uno o dos bits cambia el CRC. El CRC de «123456789», 0x6F91, sirve para comprobar que dos implementaciones (la del PC y la de avr-libc) hacen la misma cuenta.

**Dos copias**, en dos huecos de la EEPROM, y **escribir siempre en la que no es la buena**. Mientras se escribe una, la otra sigue intacta: un corte deja como mucho una copia rota, que el CRC delata.

**Un número de secuencia** en cada copia, para saber cuál es la más nueva cuando las dos están bien. Se compara con aritmética modular, `(int16_t)(b - a) > 0`, para que el paso de 65 535 a 0 no confunda la más vieja con la más nueva (el mismo truco que los números de secuencia de TCP).

¿Hace falta todo? En el PC se puede probar **cada corte posible**: después de una a cinco escrituras buenas, una más que se corta en cada uno de sus diez bytes, con cada uno de los 256 valores que puede quedar en el byte cortado. Para las tres estrategias:

```c
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

// La misma cuenta que _crc_ccitt_update de avr-libc: polinomio 0x1021 reflejado (0x8408).
static uint16_t crc16(const uint8_t *datos, size_t n) {
    uint16_t crc = 0xFFFF;
    for (size_t i = 0; i < n; i++) {
        crc ^= datos[i];
        for (int b = 0; b < 8; b++) {
            crc = (crc & 1) ? (uint16_t)((crc >> 1) ^ 0x8408) : (uint16_t)(crc >> 1);
        }
    }
    return crc;
}

typedef struct {
    uint16_t seq;        // número de secuencia: gana la copia más nueva
    int16_t consigna;    // décimas de grado
    uint16_t kp, ti;
    uint16_t crc;        // de los 8 bytes anteriores
} config_t;

enum modo { UNA_SIN_CRC, UNA_CON_CRC, DOS_COPIAS };
#define HUECO 16
#define SIN_CORTE ((int)sizeof(config_t))
static uint8_t eeprom[2 * HUECO];

static int valida(enum modo m, const config_t *c) {
    return m == UNA_SIN_CRC || c->crc == crc16((const uint8_t *)c, offsetof(config_t, crc));
}

static int mas_nueva(uint16_t a, uint16_t b) { return (int16_t)(a - b) > 0; }

// Copia buena más nueva en *c; devuelve su hueco, o -1 si no hay ninguna.
static int cargar(enum modo m, config_t *c) {
    config_t a, b;
    memcpy(&a, eeprom, sizeof a);
    memcpy(&b, eeprom + HUECO, sizeof b);
    int va = valida(m, &a), vb = (m == DOS_COPIAS) && valida(m, &b);
    if (va && (!vb || !mas_nueva(b.seq, a.seq))) { *c = a; return 0; }
    if (vb) { *c = b; return 1; }
    return -1;
}

// Escribe en el hueco que NO tiene la copia buena. Un corte en el byte 'corte' deja ese byte
// con 'basura' y los siguientes como estaban.
static void guardar(enum modo m, config_t nueva, int corte, uint8_t basura) {
    config_t actual;
    int hueco = cargar(m, &actual);
    nueva.seq = (hueco < 0) ? 1 : (uint16_t)(actual.seq + 1);
    nueva.crc = crc16((const uint8_t *)&nueva, offsetof(config_t, crc));
    uint8_t *destino = eeprom + ((m == DOS_COPIAS && hueco == 0) ? HUECO : 0);
    const uint8_t *bytes = (const uint8_t *)&nueva;
    for (int i = 0; i < SIN_CORTE; i++) {
        if (i == corte) { destino[i] = basura; return; }
        destino[i] = bytes[i];
    }
}

static int igual(config_t a, config_t b) {
    return a.consigna == b.consigna && a.kp == b.kp && a.ti == b.ti;
}

// Todas las historias: 0 a 5 escrituras buenas y luego una cortada en cada byte, con cada basura.
static void probar(enum modo m, const char *nombre) {
    long casos = 0, erroneas = 0, perdidas = 0;
    for (int previas = 1; previas <= 5; previas++) {
        for (int corte = 0; corte < SIN_CORTE; corte++) {
            for (int basura = 0; basura < 256; basura++) {
                memset(eeprom, 0xFF, sizeof eeprom);     // una EEPROM borrada lee 0xFF
                config_t vieja = {.consigna = 600, .kp = 2, .ti = 120};
                for (int k = 0; k < previas; k++) {
                    vieja.consigna = (int16_t)(500 + k);
                    guardar(m, vieja, SIN_CORTE, 0);
                }
                config_t nueva = {.consigna = 650, .kp = 3, .ti = 90}, leida;
                guardar(m, nueva, corte, (uint8_t)basura);
                casos++;
                if (cargar(m, &leida) < 0) perdidas++;
                else if (!igual(leida, vieja) && !igual(leida, nueva)) erroneas++;
            }
        }
    }
    printf("%s: %ld cortes, %ld erróneas, %ld perdidas\n", nombre, casos, erroneas, perdidas);
}

int main(void) {
    printf("0x%04X\n", crc16((const uint8_t *)"123456789", 9));  // => 0x6F91
    probar(UNA_SIN_CRC, "una copia sin CRC");  // => una copia sin CRC: 12800 cortes, 7665 erróneas, 0 perdidas
    probar(UNA_CON_CRC, "una copia con CRC");  // => una copia con CRC: 12800 cortes, 0 erróneas, 12790 perdidas
    probar(DOS_COPIAS, "dos copias con CRC");  // => dos copias con CRC: 12800 cortes, 0 erróneas, 0 perdidas
}
```

Con **una copia sin CRC**, 7665 de los 12 800 cortes dejan una configuración que no es ni la vieja ni la nueva, y el firmware la usa sin saberlo: una consigna de 250 °C, una ganancia de calibración absurda. Con **una copia con CRC** ninguna lectura es errónea, pero casi todos los cortes pierden la configuración (las 10 que se salvan son cortes en el último byte en los que la «basura» coincidía con el valor bueno). Con **dos copias**, ni una cosa ni la otra: siempre queda la vieja o la nueva entera.

![Tres situaciones de los dos huecos de la EEPROM, A y B, cada uno con cinco campos de dos bytes: seq, consigna, kp, ti y crc. 1. Primera copia: A tiene seq 1, consigna 550, kp 2, ti 120 y crc bien; B está borrado, con FFFF en todos los campos; B no cuadra y gana A, con seq 1. 2. Corte en B: A sigue igual; B tiene seq 2 y consigna 600 escritos, kp a medias (02 FF) y ti y crc sin escribir (FFFF); el CRC de B está mal y sigue valiendo A. 3. B reescrita: A sigue con seq 1 y B tiene seq 2, consigna 600, kp 2, ti 120 y crc bien; las dos valen y gana B porque su número de secuencia es mayor. Una leyenda dice que azul es escrito y con CRC bien, amarillo a medias y gris borrado.](figures/09-eeprom-double-copy.svg "Doble copia con número de secuencia: un corte deja como mucho una copia rota, y la otra sigue valiendo")

En el ATmega, con la EEPROM interna, las funciones de avr-libc y el `uart.h` común del capítulo 10 de *Electrónica digital*:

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
// archivo: config.h
// Configuración en la EEPROM interna: dos huecos, cada uno con número de secuencia y CRC-16.
#ifndef CONFIG_H
#define CONFIG_H
#include <avr/eeprom.h>
#include <stddef.h>
#include <util/crc16.h>

typedef struct {
    uint16_t seq;
    int16_t consigna;    // décimas de grado
    uint16_t kp, ti;
    uint16_t crc;        // CRC-16 de los 8 bytes anteriores
} config_t;

#define HUECO_A ((uint8_t *)0)
#define HUECO_B ((uint8_t *)16)
static const config_t POR_DEFECTO = {0, 550, 2, 120, 0};

static uint16_t crc_config(const config_t *c) {
    const uint8_t *p = (const uint8_t *)c;
    uint16_t crc = 0xFFFF;
    for (size_t i = 0; i < offsetof(config_t, crc); i++) crc = _crc_ccitt_update(crc, p[i]);
    return crc;
}

static uint8_t leer_hueco(uint8_t *hueco, config_t *c) {   // 1 si la copia es buena
    eeprom_read_block(c, hueco, sizeof *c);
    return c->crc == crc_config(c);
}

// Devuelve 'A', 'B' o 0 (ninguna buena: valores por defecto).
static char config_cargar(config_t *c) {
    config_t a, b;
    uint8_t va = leer_hueco(HUECO_A, &a), vb = leer_hueco(HUECO_B, &b);
    if (va && (!vb || (int16_t)(b.seq - a.seq) <= 0)) { *c = a; return 'A'; }
    if (vb) { *c = b; return 'B'; }
    *c = POR_DEFECTO;
    return 0;
}

// Escribe en el hueco que no tiene la copia buena; corte_en simula un corte tras ese byte.
static void config_guardar(config_t nueva, uint8_t corte_en, void (*cortar)(void)) {
    config_t actual;
    char hueco = config_cargar(&actual);
    nueva.seq = hueco ? actual.seq + 1 : 1;
    nueva.crc = crc_config(&nueva);
    uint8_t *destino = (hueco == 'A') ? HUECO_B : HUECO_A;
    const uint8_t *p = (const uint8_t *)&nueva;
    for (uint8_t i = 0; i < sizeof nueva; i++) {
        if (i == corte_en) cortar();
        eeprom_update_byte(destino + i, p[i]);
    }
}
#endif
```

simavr no puede quitar la alimentación a mitad de programa, pero sí imitar lo que queda en la EEPROM tras el corte: el programa provoca un reset por *watchdog* justo después del quinto byte de la copia nueva. En simavr, la EEPROM interna llega borrada (0xFF) y conserva lo escrito a través de los resets de una misma simulación, como el chip real; las variables en `.noinit` llegan a cero, mientras que en el chip real tienen basura tras un encendido: por eso el contador de arranques va con su complemento, que solo cuadra si lo escribió el propio programa.

```avr
#include "uart.h"
#include "config.h"
#include <avr/interrupt.h>
#include <avr/sleep.h>
#include <avr/wdt.h>

// En .noinit, con su complemento: tras un encendido la RAM tiene basura y no cuadran.
static uint8_t arranque __attribute__((section(".noinit")));
static uint8_t arranque_neg __attribute__((section(".noinit")));

__attribute__((naked, used, section(".init3"))) static void init3(void) {
    MCUSR = 0;                            // capítulo 26 de Electrónica digital
    wdt_disable();
}

static void corte_de_luz(void) {          // simavr no quita la alimentación: un reset la imita
    wdt_enable(WDTO_15MS);
    for (;;) {
        while (!(TWCR & _BV(TWINT))) {}
    }
}

static void mostrar(void) {
    config_t c;
    char hueco = config_cargar(&c);
    printf("arranque %u: copia %c, seq %u, consigna %d\n", arranque, hueco ? hueco : '-', c.seq,
           c.consigna);
}

int main(void) {
    uart_iniciar();
    if ((uint8_t)~arranque_neg != arranque) arranque = 0;
    arranque_neg = ~++arranque;
    config_t c;
    config_cargar(&c);
    if (arranque == 1) {
        mostrar();  // => arranque 1: copia -, seq 0, consigna 550
        config_guardar(c, 0xFF, 0);       // la primera copia buena, en A
        c.consigna = 600;
        config_guardar(c, 5, corte_de_luz);   // la nueva, en B: se corta tras 5 bytes
    } else if (arranque == 2) {
        mostrar();  // => arranque 2: copia A, seq 1, consigna 550
        c.consigna = 600;
        config_guardar(c, 0xFF, 0);       // ahora sin corte: B, seq 2
        corte_de_luz();
    } else {
        mostrar();  // => arranque 3: copia B, seq 2, consigna 600
        cli();
        sleep_enable();
        sleep_cpu();
    }
}
```

El primer arranque no encuentra ninguna copia buena (la EEPROM está borrada) y usa los valores por defecto; guarda la copia 1 en A y empieza la 2 en B, que se corta. El segundo encuentra B rota y A entera, y sigue con la consigna antigua: el cambio se ha perdido, pero el aparato funciona con una configuración coherente. Tras reescribir B, el tercero elige B por su número de secuencia.

`eeprom_update_byte` solo escribe si el byte cambia, y la configuración se guarda **cuando cambia**, nunca periódicamente: con dos copias alternas, cada hueco se escribe una vez de cada dos.

```python
ciclos = 100_000                  # escrituras por celda (ATmega328P, primera página)
guardados = 2 * ciclos            # dos huecos que se alternan
print(guardados, round(guardados / (60 * 24)))  # => 200000 139
```

Doscientos mil cambios de consigna son una vida; doscientos mil guardados «por si acaso», uno por minuto, son 139 días (la avería del capítulo). Para guardar a menudo está el nivelado de desgaste del capítulo 26 de *Digital*.

## Autotest al arrancar: la RAM y la flash

Una placa que pasó la prueba de fábrica puede tener, años después, una celda de RAM que ya no guarda un bit o una flash con un bit cambiado (la primera página de la hoja de datos garantiza la retención durante 20 años a 85 °C o 100 a 25 °C: mucho, pero no infinito; capítulo 4). En los controles de electrodomésticos cuyo software es de clase B según la norma IEC 60730 (los que evitan que el aparato se vuelva peligroso), pruebas como estas forman parte de lo que exige la norma; en los demás son baratas.

Para la RAM, la prueba ingenua es escribir 0x55 y 0xAA en cada celda y releerla. Encuentra los bits pegados a 0 o a 1, pero no las averías que afectan a **dos** celdas: un decodificador de direcciones que confunde dos posiciones, o una celda que al cambiar vuelca un bit de otra. Para eso están los algoritmos **March**, que recorren la memoria varias veces, hacia arriba y hacia abajo, leyendo lo que esperan encontrar y escribiendo lo contrario. El March C− es ⇕(w0) ⇑(r0, w1) ⇑(r1, w0) ⇓(r0, w1) ⇓(r1, w0) ⇕(r0): diez operaciones por celda. En el PC, con una RAM de juguete de 32 bytes y una avería sembrada en cada posición posible:

```c
#include <stdint.h>
#include <stdio.h>

// Una RAM de juguete de 32 bytes con una avería sembrada.
#define N 32
typedef enum { PEGADO, ALIAS, ACOPLO } tipo_t;
typedef struct { tipo_t tipo; int a, b; uint8_t bit, valor; } averia_t;
static uint8_t celdas[N];
static averia_t av;

static void escribir(int dir, uint8_t v) {
    if (av.tipo == ALIAS && dir == av.a) dir = av.b;      // el decodificador confunde a con b
    uint8_t antes = celdas[dir];
    celdas[dir] = v;
    if (av.tipo == ACOPLO && dir == av.a && antes != v) celdas[av.b] ^= av.bit;  // a vuelca b
}

static uint8_t leer(int dir) {
    if (av.tipo == ALIAS && dir == av.a) dir = av.b;
    uint8_t v = celdas[dir];
    if (av.tipo == PEGADO && dir == av.a) v = av.valor ? (v | av.bit) : (v & ~av.bit);
    return v;
}

// Escribir y releer cada celda con 0x55 y 0xAA, una detrás de otra.
static int damero(void) {
    for (int i = 0; i < N; i++) {
        escribir(i, 0x55);
        if (leer(i) != 0x55) return 1;
        escribir(i, 0xAA);
        if (leer(i) != 0xAA) return 1;
    }
    return 0;
}

// March C-: ⇕(w0) ⇑(r0,w1) ⇑(r1,w0) ⇓(r0,w1) ⇓(r1,w0) ⇕(r0), con 0x00 y 0xFF.
static int march_c(void) {
    for (int i = 0; i < N; i++) escribir(i, 0x00);
    for (int i = 0; i < N; i++) { if (leer(i) != 0x00) return 1; escribir(i, 0xFF); }
    for (int i = 0; i < N; i++) { if (leer(i) != 0xFF) return 1; escribir(i, 0x00); }
    for (int i = N - 1; i >= 0; i--) { if (leer(i) != 0x00) return 1; escribir(i, 0xFF); }
    for (int i = N - 1; i >= 0; i--) { if (leer(i) != 0xFF) return 1; escribir(i, 0x00); }
    for (int i = 0; i < N; i++) if (leer(i) != 0x00) return 1;
    return 0;
}

static void contar(tipo_t tipo, const char *nombre) {
    int total = 0, por_damero = 0, por_march = 0;
    for (int a = 0; a < N; a++) {
        for (int b = 0; b < N; b++) {
            for (int bit = 0; bit < 8; bit++) {
                if (tipo == PEGADO && (b > 1)) continue;          // b hace de valor: 0 o 1
                if (tipo != PEGADO && (a == b || bit > 0)) continue;
                av = (averia_t){tipo, a, b, (uint8_t)(1u << bit), (uint8_t)b};
                total++;
                por_damero += damero();
                por_march += march_c();
            }
        }
    }
    printf("%-22s %4d averías: damero %4d, March C- %4d\n", nombre, total, por_damero, por_march);
}

int main(void) {
    contar(PEGADO, "bit pegado a 0 o a 1");  // => bit pegado a 0 o a 1    512 averías: damero  512, March C-  512
    contar(ALIAS, "direcciones confundidas");  // => direcciones confundidas  992 averías: damero    0, March C-  992
    contar(ACOPLO, "acoplo entre celdas");  // => acoplo entre celdas     992 averías: damero    0, March C-  992
}
```

El damero encuentra todos los bits pegados y **ninguna** de las otras 1984 averías: escribe una celda y la relee enseguida, así que nunca ve lo que escribir en una celda le hace a otra. El March C− las encuentra todas. (Con bytes de 0x00 y 0xFF no encuentra los acoplos entre bits de un mismo byte; para eso se repite con patrones como 0x55 y 0x33.)

Para la flash, un CRC de todo el programa comparado con uno de referencia. El problema es dónde guardar la referencia: si está dentro del programa, cambiarla cambia el programa, y por tanto su CRC. Hay dos soluciones habituales. La de producción: un paso del *build* calcula el CRC de la imagen y lo **añade al final**; con este CRC (sin XOR final), el CRC de la imagen más su CRC en *little-endian* es cero, así que el firmware solo comprueba que el CRC de todo le da 0, sin saber cuál era:

```python
random.seed(9)
imagen = bytes(random.randrange(256) for _ in range(2000))    # un programa cualquiera
crc = crc16(imagen)
print(crc16(imagen + crc.to_bytes(2, "little")))  # => 0
```

La otra, que no necesita tocar el *build* y es la que usa el ejemplo: calcularlo en el primer arranque tras grabar y guardarlo en la EEPROM. Es más débil (si la flash ya llegó mal, la referencia también), pero detecta lo que se estropee después. El *linker* de avr-libc define `__data_load_end`, el final de la imagen (el código más los valores iniciales de `.data`). Y una advertencia del simulador: simavr carga en la EEPROM la sección `.eeprom` del ELF, así que una variable `EEMEM` sin valor inicial llega a 0, no a 0xFF; con `= 0xFFFF` se porta como la EEPROM borrada de un chip real.

```avr
#include "uart.h"
#include <avr/eeprom.h>
#include <avr/interrupt.h>
#include <avr/pgmspace.h>
#include <avr/sleep.h>
#include <avr/wdt.h>
#include <util/crc16.h>

extern const uint8_t __data_load_end[];   // avr-libc: fin de la imagen del programa en la flash
static uint16_t EEMEM crc_referencia = 0xFFFF;   // como una EEPROM borrada
static uint8_t zona[256];                 // la RAM que se prueba

__attribute__((naked, used, section(".init3"))) static void init3(void) {
    MCUSR = 0;
    wdt_disable();
}

static uint8_t march_c(volatile uint8_t *m, uint16_t n) {   // 0 si no encuentra nada
    for (uint16_t i = 0; i < n; i++) m[i] = 0x00;
    for (uint16_t i = 0; i < n; i++) { if (m[i] != 0x00) return 1; m[i] = 0xFF; }
    for (uint16_t i = 0; i < n; i++) { if (m[i] != 0xFF) return 1; m[i] = 0x00; }
    for (uint16_t i = n; i-- > 0;) { if (m[i] != 0x00) return 1; m[i] = 0xFF; }
    for (uint16_t i = n; i-- > 0;) { if (m[i] != 0xFF) return 1; m[i] = 0x00; }
    for (uint16_t i = 0; i < n; i++) if (m[i] != 0x00) return 1;
    return 0;
}

static uint16_t crc_flash(void) {
    uint16_t crc = 0xFFFF;
    for (uint16_t a = 0; a < (uint16_t)__data_load_end; a++) {
        crc = _crc_ccitt_update(crc, pgm_read_byte(a));
    }
    return crc;
}

int main(void) {
    uart_iniciar();
    TCCR1B = _BV(CS11) | _BV(CS10);       // Timer1 a 16 MHz / 64: 4 µs por cuenta
    uint8_t ram_mal = march_c(zona, sizeof zona);
    uint16_t t_ram = TCNT1;
    TCNT1 = 0;
    uint16_t crc = crc_flash();
    uint16_t t_flash = TCNT1;
    uint16_t referencia = eeprom_read_word(&crc_referencia);
    if (referencia == 0xFFFF) {           // primer arranque tras grabar: se apunta
        eeprom_update_word(&crc_referencia, crc);
        printf("RAM %s; flash de %u bytes: referencia guardada\n", ram_mal ? "MAL" : "bien",
               (uint16_t)__data_load_end);  // => RAM bien; flash de 2388 bytes: referencia guardada
        printf("%u µs la RAM, %u µs la flash\n", 4 * t_ram, 4 * t_flash);  // => 1136 µs la RAM, 4776 µs la flash
        wdt_enable(WDTO_15MS);            // un reset para ver el arranque siguiente
        for (;;) {
            while (!(TWCR & _BV(TWINT))) {}
        }
    }
    printf("RAM %s; flash %s\n", ram_mal ? "MAL" : "bien",
           crc == referencia ? "igual que al grabarla" : "CAMBIADA");  // => RAM bien; flash igual que al grabarla
    cli();
    sleep_enable();
    sleep_cpu();
}
```

El Timer1 mide el coste exacto en ciclos: 4,4 µs por byte de RAM y 2,0 µs (32 ciclos) por byte de flash. Para el chip entero:

```python
ram_us_byte = 1136 / 256          # medido en el simulador
flash_us_byte = 4776 / 2388
print(round(ram_us_byte * 2048 / 1000, 1), round(flash_us_byte * 32768 / 1000, 1))  # => 9.1 65.5
```

Nueve milisegundos para toda la RAM y 65 para una flash llena: imperceptible al arrancar. Pero la RAM entera no se prueba desde C así, porque la pila y las variables están en ella: se hace en ensamblador en `.init`, antes de que existan, o por trozos con las interrupciones apagadas, guardando y restaurando cada trozo. Y en marcha, siempre por trozos, para no pasar 65 ms sin alimentar el *watchdog*.

## La pila: medir la marea

La pila del AVR empieza al final de la RAM (0x08FF) y crece hacia abajo, hacia las variables globales. Si llega a pisarlas, el programa sigue funcionando… mal, y distinto cada vez. Ni el compilador ni el *linker* lo avisan: la profundidad depende de qué se llama desde dónde y de qué interrupciones coinciden (capítulo 25 de *Digital*).

La técnica clásica es **pintar la pila**: al arrancar, antes de usarla, se rellena todo lo libre con un patrón (0xC5) y, en cualquier momento, se cuenta cuánto patrón queda intacto desde abajo. Lo que falta es la **marea máxima**: lo más hondo que ha llegado la pila desde el arranque, aunque ahora esté casi vacía.

![Mapa de la SRAM del ATmega328P con la dirección 0x0100 arriba y 0x08FF abajo. De arriba abajo: .data y .bss, las variables globales, desde 0x0100; a partir de __heap_start, una zona gris con 0xC5 0xC5 0xC5, pintada y nunca tocada, con la nota de que es el margen que queda, 1165 bytes; a partir de la marea máxima, una zona amarilla con borde discontinuo, pisada alguna vez, con la pintura borrada, que es lo más hondo que llegó la pila; y desde SP hasta 0x08FF, en azul, la pila en uso, que crece hacia 0x0100, con direcciones de retorno y variables locales.](figures/09-stack-paint.svg "La pila pintada: lo que queda de 0xC5 es el margen que nunca se ha usado")

```avr
#include "uart.h"
#include <avr/interrupt.h>
#include <avr/sleep.h>

#define PINTURA 0xC5
extern uint8_t __heap_start;              // fin de .data y .bss: aquí empieza lo libre
extern uint8_t __stack;                   // RAMEND, donde empieza la pila

// .init3: la pila aún está vacía. Se pinta todo lo libre, menos unos bytes de margen.
__attribute__((naked, used, section(".init3"))) static void pintar_pila(void) {
    uint8_t *p = &__heap_start;
    while (p < (uint8_t *)SP - 8) *p++ = PINTURA;
}

static uint16_t pila_libre(void) {        // bytes que la pila no ha tocado nunca
    const uint8_t *p = &__heap_start;
    while (*p == PINTURA && p <= &__stack) p++;
    return p - &__heap_start;
}

static volatile uint8_t sumidero;

static uint8_t recursiva(uint8_t n) {     // cada nivel deja 32 bytes en la pila
    volatile uint8_t buf[32];
    buf[0] = n;
    buf[31] = sumidero;
    return n ? recursiva(n - 1) + buf[0] + buf[31] : 0;
}

int main(void) {
    uart_iniciar();
    uint16_t total = &__stack - &__heap_start + 1;
    uint16_t antes = pila_libre();
    sumidero = recursiva(20);
    uint16_t despues = pila_libre();
    printf("pila: %u bytes; libres al empezar, %u\n", total, antes);  // => pila: 1923 bytes; libres al empezar, 1914
    printf("tras 20 niveles de recursión, %u\n", despues);  // => tras 20 niveles de recursión, 1165
    printf("margen suficiente: %s\n", despues >= 256 ? "sí" : "NO");  // => margen suficiente: sí
    cli();
    sleep_enable();
    sleep_cpu();
}
```

La función de pintar va en `.init3`, cuando la pila todavía está vacía; avr-libc define `__heap_start` (el final de las variables) y `__stack` (el principio de la pila, RAMEND). Veinte niveles de una función con 32 bytes de locales han gastado 749 bytes, unos 37 por nivel: los 32 del búfer, la dirección de retorno y los registros que guarda cada llamada. Fíjate también en el total: 1923 bytes libres de 2048, porque las cadenas de los `printf` están en la RAM (avr-libc las copia de la flash al arrancar). Cada cadena con `PSTR` y `printf_P` se queda en la flash y devuelve esos bytes a la pila.

En marcha, la comprobación es la última línea: si el margen baja de un umbral (aquí, 256 bytes), el firmware lo apunta y va al modo seguro **antes** de que la pila pise nada. Una variante más barata es el **canario**: un solo valor conocido justo encima de las variables, que se comprueba en el bucle principal; si ha cambiado, la pila ya llegó hasta ahí. El canario avisa tarde (cuando ya ha pisado); la marea avisa con margen y además da el número que necesitas para dimensionar.

## Sensores que mienten

Un sensor desconectado no da un error: da un número. Con el NTC de la planta térmica arriba en el divisor (capítulo 27 de *Señales y control*), un cable suelto deja la entrada a 0 V y un corto, a 5 V, y un firmware sin comprobaciones lee 0 o 1023 como cualquier otra temperatura: un frío o un calor imposibles, que el PI convierte en calefactor al 70 % para siempre o apagado para siempre. La defensa es comprobar el **rango físico**: la tabla del NTC va de 0 a 80 °C (códigos 233 a 909), y fuera de ella la lectura no es una temperatura, es un fallo.

Dos matices. Un **solo** valor fuera de rango puede ser un chispazo: se exige que se repita (aquí, tres lecturas seguidas) y los fallos sueltos se cuentan, porque un contacto que falla de vez en cuando es una avería que empieza. Y el estado seguro se **retiene**: aunque el sensor vuelva, el firmware no sale solo. La directiva `adc` del banco siembra los dos fallos: un pico a 0 V entre 190 y 230 ms y el cable que se suelta del todo a los 450 ms.

```avr
// adc: ADC0 = 2,5 V; ADC0 = 0 V @ 190 ms; ADC0 = 2,5 V @ 230 ms; ADC0 = 0 V @ 450 ms
#include "uart.h"
#include <avr/interrupt.h>
#include <avr/sleep.h>

#define NTC_MIN 233          // 0 °C: por debajo, NTC abierto (o un congelador)
#define NTC_MAX 910          // 80 °C: por encima, NTC en corto (o fuego)
#define SEGUIDAS 3           // lecturas malas seguidas antes de declarar el fallo

typedef enum { SENSOR_BIEN, SENSOR_ABIERTO, SENSOR_EN_CORTO } sensor_t;

static uint16_t leer_adc0(void) {
    ADMUX = _BV(REFS0);
    ADCSRA = _BV(ADEN) | _BV(ADSC) | _BV(ADPS2) | _BV(ADPS1) | _BV(ADPS0);
    while (ADCSRA & _BV(ADSC)) {}
    return ADC;
}

static sensor_t clasificar(uint16_t c) {
    if (c < NTC_MIN) return SENSOR_ABIERTO;
    if (c >= NTC_MAX) return SENSOR_EN_CORTO;
    return SENSOR_BIEN;
}

int main(void) {
    PORTB &= ~_BV(PB1);                   // primero el valor, luego la dirección
    DDRB |= _BV(PB1);
    uart_iniciar();
    TCCR1B = _BV(WGM12) | _BV(CS12);      // CTC, 16 MHz / 256
    OCR1A = 6249;                         // 100 ms
    uint8_t malas = 0, sueltas = 0;
    for (uint16_t t = 0;; t += 100) {
        sensor_t s = clasificar(leer_adc0());
        if (s == SENSOR_BIEN) {
            if (malas > 0) sueltas++;     // un fallo que se ha curado solo: se apunta
            malas = 0;
            PORTB |= _BV(PB1);            // aquí iría el PWM del calefactor
        } else if (++malas >= SEGUIDAS) {
            PORTB &= ~_BV(PB1);           // estado seguro: salida a 0, activa (no al aire)
            printf("t = %u ms: sensor %s, calefactor apagado\n", t,
                   s == SENSOR_ABIERTO ? "abierto" : "en corto");  // => t = 700 ms: sensor abierto, calefactor apagado
            printf("fallos sueltos antes: %u; PB1 = %u\n", sueltas,
                   (PINB >> PB1) & 1);  // => fallos sueltos antes: 1; PB1 = 0
            cli();
            sleep_enable();
            sleep_cpu();
        }
        while (!(TIFR1 & _BV(OCF1A))) {}
        TIFR1 = _BV(OCF1A);
    }
}
```

La lectura de los 200 ms cae en el pico y no hace nada más que sumar un fallo suelto; a los 450 ms el cable se suelta y, tras las lecturas de 500, 600 y 700 ms, el firmware declara el fallo y deja la salida **a 0 y como salida**, no en alta impedancia: un pin activo a 0 aguanta mejor las interferencias que la resistencia de 100 kΩ sola. Además del rango, se puede comprobar la **plausibilidad**: un disipador con 300 s de constante de tiempo no sube 5 K en un segundo, y un salto así es un mal contacto aunque los dos valores estén en rango. El capítulo 27 de *Señales y control* va un paso más allá con el observador, que detecta un calefactor que no calienta comparando la planta con su modelo.

## Diseño defensivo en el código

Un puñado de costumbres que cuestan poco y convierten cuelgues en fallos detectados:

- **Toda espera tiene un plazo.** `while (!(TWCR & _BV(TWINT))) {}` es el cuelgue del capítulo 26 de *Digital*; con un plazo, el bus que no contesta es un error que se puede tratar (reiniciar el bus, marcar el sensor como fallido) en lugar de un reset por *watchdog*.
- **Todo `switch` tiene `default`**, y el `default` va al estado seguro: si la variable de estado vale algo que no es ningún estado, la RAM se ha corrompido o hay un error de programación, y en los dos casos lo prudente es parar.
- **Los estados, lejos unos de otros.** Si los tres estados valen 0, 1 y 2, un bit volcado lleva de uno válido a otro válido sin que nadie se entere; con valores separados por varios bits, cae en el `default`.

```c
#include <stdint.h>
#include <stdio.h>

// Dos codificaciones de los mismos tres estados.
static const uint8_t SEGUIDOS[3] = {0, 1, 2};
static const uint8_t SEPARADOS[3] = {0x3C, 0x5A, 0xA5};   // al menos 4 bits de distancia

// ¿Cuántos volcados de un bit llevan de un estado válido a OTRO estado válido?
static int confusiones(const uint8_t estados[3]) {
    int n = 0;
    for (int i = 0; i < 3; i++) {
        for (int bit = 0; bit < 8; bit++) {
            uint8_t v = (uint8_t)(estados[i] ^ (1u << bit));
            for (int j = 0; j < 3; j++) n += (v == estados[j]);
        }
    }
    return n;
}

enum { REPOSO = 0x3C, CALENTANDO = 0x5A, FALLO = 0xA5 };

static uint8_t paso(uint8_t estado, int temperatura_bien) {
    switch (estado) {
    case REPOSO:
    case CALENTANDO:
        return temperatura_bien ? CALENTANDO : FALLO;
    case FALLO:
        return FALLO;                     // de aquí solo se sale con un reset a mano
    default:
        return FALLO;                     // un valor que no existe: la RAM se ha corrompido
    }
}

int main(void) {
    printf("%d de 24 frente a %d de 24\n", confusiones(SEGUIDOS), confusiones(SEPARADOS));  // => 4 de 24 frente a 0 de 24
    printf("0x%02X\n", paso(CALENTANDO ^ 0x10, 1));  // => 0xA5
}
```

Con los estados en 0, 1 y 2, cuatro de los 24 volcados posibles de un bit llevan a otro estado válido; con 0x3C, 0x5A y 0xA5, que se diferencian en cuatro bits o más, ninguno, y el volcado cae en el `default`. Otras costumbres de la misma familia: comprobar los argumentos de las funciones que reciben datos de fuera (una orden por la UART con una consigna de 900 °C se rechaza, como en el capítulo 27 de *Señales y control*), no usar memoria dinámica en un chip de 2 KB, y guardar las variables críticas dos veces (el valor y su complemento), como el contador de arranques del ejemplo de la EEPROM.

## Contar los resets y no entrar en bucle

El *watchdog* convierte un cuelgue en un reset. Pero si el fallo es **permanente** (un sensor I2C roto que cuelga cada arranque), el reset solo repite el cuelgue: el aparato se reinicia cada 120 ms para siempre y, en cada vuelta, enciende un instante el calefactor antes de colgarse. La defensa es contar los resets por *watchdog* **seguidos** y, a partir de un número, dejar de intentarlo: modo seguro, avisar y esperar a que alguien lo mire. El contador va en `.noinit` con su complemento (sobrevive a un reset, no a un corte, que es lo que se quiere: tras apagar y encender, se vuelve a intentar), y los totales por causa, en la EEPROM, para el diagnóstico.

```avr
#include "uart.h"
#include <avr/eeprom.h>
#include <avr/interrupt.h>
#include <avr/sleep.h>
#include <avr/wdt.h>

static uint8_t mcusr_copia __attribute__((section(".noinit")));
static uint8_t seguidos __attribute__((section(".noinit")));      // resets por watchdog seguidos
static uint8_t seguidos_neg __attribute__((section(".noinit")));  // su complemento

static uint16_t EEMEM contador[4];        // encendido, patilla RESET, brown-out, watchdog

__attribute__((naked, used, section(".init3"))) static void init3(void) {
    mcusr_copia = MCUSR;
    MCUSR = 0;
    wdt_disable();
}

static void apuntar_causa(void) {
    for (uint8_t i = 0; i < 4; i++) {
        if (mcusr_copia & _BV(i)) {       // PORF, EXTRF, BORF y WDRF son los bits 0 a 3
            uint16_t n = eeprom_read_word(&contador[i]);
            eeprom_update_word(&contador[i], n == 0xFFFF ? 1 : n + 1);   // 0xFFFF: borrada
        }
    }
    uint8_t valido = (uint8_t)~seguidos_neg == seguidos;
    if (!(mcusr_copia & _BV(WDRF))) seguidos = 0;     // un encendido o un reset a mano
    else seguidos = valido ? seguidos + 1 : 1;
    seguidos_neg = ~seguidos;
}

static void informe(void) {
    printf("DDRB = 0x%02X, watchdog seguidos %u, en EEPROM %u\n", DDRB, seguidos,
           eeprom_read_word(&contador[3]));
}

static void trabajar(void) {              // el firmware normal, con un fallo que lo cuelga
    DDRB |= _BV(PB1);
    PORTB |= _BV(PB1);                    // calefactor encendido
    wdt_enable(WDTO_120MS);
    for (;;) {
        while (!(TWCR & _BV(TWINT))) {}   // espera a un bus que no contesta
        wdt_reset();
    }
}

int main(void) {
    uart_iniciar();
    apuntar_causa();
    if (seguidos == 0) {
        informe();  // => DDRB = 0x00, watchdog seguidos 0, en EEPROM 0
    } else if (seguidos == 1) {
        informe();  // => DDRB = 0x00, watchdog seguidos 1, en EEPROM 1
    } else if (seguidos == 2) {
        informe();  // => DDRB = 0x00, watchdog seguidos 2, en EEPROM 2
    } else {
        informe();  // => DDRB = 0x00, watchdog seguidos 3, en EEPROM 3
        printf("modo seguro: calefactor apagado, esperando servicio\n");  // => modo seguro: calefactor apagado, esperando servicio
        cli();
        sleep_enable();
        sleep_cpu();
    }
    trabajar();
}
```

El simulador confirma que DDRB vale 0 al empezar cada arranque aunque el anterior dejara PB1 en alto (sección 11.1), que los totales sobreviven en la EEPROM y que al tercer reset seguido el firmware ya no llama a `trabajar`. Una celda borrada vale 0xFFFF y sumarle 1 daría 0: por eso el contador la trata como «nunca contado» (en el banco, la sección `.eeprom` llega con ceros; en el chip, si no grabas el `.eep`, con 0xFFFF).

¿Por qué tres? Uno puede ser un transitorio, dos una casualidad, tres ya es un patrón. Si no hay nadie cerca que lo reinicie, se puede reintentar con esperas crecientes (un minuto, una hora, un día) en lugar de rendirse del todo.

## En la mesa

Con la placa del ATmega328P (la de *Diseño de placas* o un Uno grabado por ISP, para que el *bootloader* no borre MCUSR):

1. **Pines durante el reset.** El IRLZ44N con su resistencia de 100 kΩ de puerta a masa y un LED con 1 kΩ a 5 V como carga. Con el reset pulsado, LED apagado y puerta a 0 V. Sin la resistencia, toca la pista de la puerta con el dedo: el LED puede encenderse a medias.
2. **Cortes de verdad.** Un programa que en bucle cambie la consigna, envíe por la UART el número de secuencia y la guarde. Desconecta el USB al azar unas veinte veces: cada arranque debe cargar el último número que viste o el siguiente, nunca «copia -».
3. **El sensor.** Con el divisor del NTC en A0, desconecta un extremo del NTC: en menos de medio segundo, «sensor abierto» y PB1 a 0 V. Con A0 unido a 5 V, «en corto».
4. **La pila.** Añade `pila_libre()` a un firmware tuyo de *Digital* y envía el mínimo cada segundo, con todas las interrupciones activas: es el número que dice si cabe otro búfer.

## Avería

Un termostato con la doble copia de este capítulo lleva cuatro meses y medio instalado. Desde hace unos días, cada vez que se va la luz arranca con la consigna por defecto, 55,0 °C, y por la UART de servicio dice «copia -». Si se le cambia la consigna, la recuerda… hasta el siguiente corte o, a veces, hasta el minuto siguiente. Los contadores de resets de la EEPROM, en otra zona, se leen bien. Revisando el código, el bucle principal llama a `config_guardar` una vez por minuto «para no perder nada si se va la luz».

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La EEPROM está **gastada** en los dos huecos de la configuración. Guardar una vez por minuto con dos copias alternas escribe cada hueco una vez cada dos minutos: 100 000 ciclos por celda dan 200 000 minutos, unos 139 días, cuatro meses y medio (la cuenta de la sección de la EEPROM). `eeprom_update_byte` no lo salva: el número de secuencia cambia en cada guardado, así que esos bytes se escriben siempre, y el CRC también cambia. Las celdas gastadas no retienen bien lo escrito, el CRC de las dos copias deja de cuadrar y el firmware hace lo que debe: valores por defecto. Que los contadores de otra zona se lean bien encaja: esas celdas se han escrito muy pocas veces.

El CRC y la doble copia han funcionado: el aparato nunca ha usado una configuración corrupta. El error es de diseño: guardar periódicamente no protege de nada que la doble copia no proteja ya. El arreglo es guardar solo cuando la configuración cambia; si de verdad hubiera que guardar a menudo (un contador de horas de uso), nivelar el desgaste por toda la EEPROM (capítulo 26 de *Digital*). Para la unidad ya instalada, el firmware nuevo puede mover los dos huecos a direcciones nunca usadas de la EEPROM.
</details>

## Resumen

- Un firmware robusto **detecta** el fallo, se pone en un **estado seguro** y lo **recuerda** (contadores y registros en la EEPROM).
- Durante el reset todos los pines están en alta impedancia (secciones 11.1 y 14.2.1): el estado seguro de una salida de potencia lo pone una resistencia, como los 100 kΩ de puerta a masa. En el código, PORT antes que DDR y las salidas peligrosas lo primero.
- La configuración en EEPROM lleva **CRC, dos copias y número de secuencia**, y se escribe siempre en la copia que no es la buena. Probado contra todos los cortes posibles: una copia sin CRC da 7665 configuraciones erróneas de 12 800; dos copias con CRC, ninguna errónea ni perdida.
- Se guarda cuando cambia, no periódicamente: 100 000 ciclos por celda se gastan en meses guardando cada minuto.
- La RAM se prueba con **March C−**, no con un damero, que no ve las averías entre celdas; la flash, con un **CRC** (añadido al final de la imagen, para que el total dé 0, o guardado en el primer arranque). Las dos cosas cuestan unos 75 ms en un ATmega328P lleno.
- **Pintar la pila** da la marea máxima y el margen que queda; un umbral en marcha avisa antes de que la pila pise las variables.
- Un sensor fuera de su rango físico es un fallo, no una medida: se confirma con varias lecturas, se cuentan los fallos sueltos y el estado seguro se retiene.
- Toda espera con plazo, todo `switch` con `default`, los estados lejos unos de otros y las variables críticas con su complemento.
- Contar los resets por *watchdog* seguidos y, tras unos pocos, quedarse en modo seguro: el *watchdog* arregla cuelgues, no averías permanentes.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué no basta con escribir la configuración nueva y su CRC al final, en un único hueco, si el CRC ya detecta el corte?</summary>

Porque detectar no es recuperar. Con una sola copia, el CRC avisa de que está rota, pero la vieja ya no existe: la nueva se escribió encima. Solo quedan los valores por defecto: 12 790 configuraciones perdidas de 12 800 cortes en la simulación. Para un termostato puede valer; para la calibración de una báscula, no, porque sin ella mide con un error de hasta el 15 % (capítulo 27 de *Analógica*). La segunda copia permite volver a un estado bueno conocido, y el número de secuencia, saber cuál de las dos buenas es la última. El orden de escritura da igual: un corte en cualquier byte deja el bloque incoherente y el CRC lo ve.
</details>

<details class="ej" markdown="1">
<summary>2. Cambia el programa de la pila para que imprima la marea tras una recursión de 40 niveles. ¿Cuánto margen esperas y qué pasaría con 60?</summary>

A unos 37 bytes por nivel (749 bytes para 20), 40 niveles gastan unos 1500 bytes y deberían quedar unos 1914 − 1500 ≈ 414 libres; el simulador da 445 (cada nivel gasta 36,7 bytes de media): margen suficiente para el umbral de 256. Con 60 niveles harían falta unos 2250 bytes, más de los 1914 libres: la pila pisaría `.bss` y `.data` (el `FILE` de la UART, las cadenas de los `printf`) y el programa haría cosas imprevisibles, probablemente un `printf` con basura o un reinicio. La comprobación de la última línea no lo evitaría porque llega tarde, después de la recursión: en un firmware real, la comprobación va en el bucle principal y la profundidad de la recursión (mejor, su ausencia) se decide al diseñar. Pruébalo en el simulador: con 40 sale el número; con 60, lo que salga no tiene por qué repetirse si cambias el código.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas un firmware generado con ayuda de una IA para un calefactor: en el arranque inicializa la UART, imprime un saludo, lee la configuración, espera 2 s «a que se estabilice la tensión» y, por último, configura PB1 (la puerta del MOSFET) como salida a 0. ¿Qué le cambiarías?</summary>

El orden. Durante esos más de 2 s, PB1 está en alta impedancia (sección 14.2.1): con la resistencia de puerta a masa no pasa nada, pero la seguridad depende solo de ella, y si falta, la puerta flota 2 s en cada arranque y en cada reset por *watchdog*. Lo primero de `main` son las salidas de potencia (PORTB a 0 y luego DDRB); después, la UART, la configuración y las esperas. Además, 2 s sin alimentar el *watchdog* no caben en un *watchdog* más corto, y «a que se estabilice la tensión» es trabajo del BOD y del retardo de arranque de los *fuses*, no de un `_delay_ms`. Y el `.init3` debe borrar MCUSR y apagar el *watchdog* antes de esa espera (capítulo 26 de *Digital*).
</details>
