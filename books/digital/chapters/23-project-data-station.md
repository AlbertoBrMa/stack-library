# Proyecto de mesa: estación de datos

En este proyecto vas a juntar la parte de comunicaciones en un aparato que funciona solo: una **estación de datos** que mide la temperatura con el NTC y la luz con la LDR, enseña los grados en un display de dos dígitos gobernado por **SPI** con un 74HC595, guarda un registro de lecturas en una EEPROM 24C02 por **I2C** que sobrevive a los cortes, y atiende órdenes por la **UART**. Todo a la vez, sin que el display parpadee mientras la UART escribe.

Repasa el ADC (capítulo 16), la UART y su búfer circular (capítulo 20), SPI y el 595 (capítulo 21), I2C y la 24C02 (capítulo 22), las interrupciones y las variables compartidas (capítulo 13) y el *tick* de 1 ms (capítulo 14). La estructura del programa, un bucle principal que nunca espera, es un adelanto del capítulo 24.

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA: escribe tú cada parte, pruébala sola y súmala a las anteriores. Cuando algo falle, mide antes de cambiar código: el analizador lógico y el multímetro te dirán si el fallo es eléctrico o tuyo.

    **Seguridad**: todo se alimenta del USB (5 V; un puerto USB 2.0 da 500 mA como mucho). Lo que montas pide menos de 70 mA. Respeta las resistencias de segmentos y bases: un pin del ATmega328P tiene 40 mA de máximo absoluto (sección 30.1 de su hoja) y el 595, 70 mA por su pin de alimentación.

## Lo que necesitas

- **Placa con ATmega328P** a 16 MHz (Uno, Nano o clon) y su cable USB.
- **NTC de 10 kΩ** (las cuentas usan el Vishay NTCLE100E3103JB0 del proyecto 12 de *Circuitos*: R25 = 10 kΩ ± 5 %, B = 3977 K) y una resistencia de **10 kΩ ± 1 %**.
- **LDR** GL5528 y una resistencia de **2,2 kΩ**.
- **Display de 7 segmentos de dos dígitos de cátodo común** (o dos de un dígito), un **74HC595**, ocho resistencias de **470 Ω**.
- Dos **NPN** 2N2222A o BC547 y dos resistencias de **820 Ω** para las bases.
- **EEPROM 24C02** (o 24LC02B) y dos resistencias de **4,7 kΩ** para el bus I2C.
- Dos condensadores de **100 nF** (uno junto al 595, otro junto a la EEPROM), placa de prototipos y cables.
- **Multímetro**; el **analizador lógico** es muy recomendable.

## El circuito

![Esquema eléctrico de los sensores y la EEPROM. El NTC de 10 kΩ va de +5 V al nudo de PC0 (A0), y de ese nudo sale a masa una resistencia de 10 kΩ al 1 %. La LDR va de +5 V al nudo de PC1 (A1), y de ese nudo sale a masa una resistencia de 2,2 kΩ. PC4 SDA (A4) va a la patilla SDA (5) de la EEPROM 24C02 y PC5 SCL (A5) a su patilla SCL (6); cada una de las dos líneas tiene su pull-up de 4,7 kΩ a +5 V. En la 24C02, A0 (patilla 1), A1 (2), A2 (3), WP (7) y GND (4) van a masa, y VCC (8) a +5 V, con un condensador de 100 nF a masa junto al chip.](figures/23-station-sensors-eeprom.svg "Los sensores en divisores y la EEPROM en el bus I2C")

![Esquema eléctrico del display. PB3 MOSI (D11) va a SER (patilla 14) del 74HC595, PB5 SCK (D13) a SRCLK (11) y PB2 (D10) a RCLK (12); SRCLR (10, activa a nivel bajo) va a +5 V y OE (13, activa a nivel bajo) a masa. Las ocho salidas QA a QH (patillas 15 y 1 a 7) van, cada una por su resistencia de 470 Ω, a los segmentos a a g y al punto dp del display de dos dígitos de cátodo común. PB0 (D8) llega por una resistencia de 820 Ω a la base del primer NPN, cuyo colector va al cátodo común de las decenas y su emisor a masa; PB1 (D9), igual, por 820 Ω a la base del segundo NPN, con el colector en el cátodo de las unidades y el emisor a masa.](figures/23-station-display.svg "El display multiplexado: el 595 da los segmentos y cada NPN enciende un dígito")

Con el NTC arriba, la tensión **sube** con la temperatura. Los dos dígitos comparten los segmentos: el display está **multiplexado**. Cada milisegundo se enciende uno con sus segmentos; a 500 refrescos por segundo y dígito, el ojo ve los dos a la vez.

## Las medidas esperadas

| Medida | Valor esperado | Margen | Dónde |
|---|---|---|---|
| Tensión en A0 a 21,4 °C | 2,297 V | 2,22–2,37 V (NTC ±5 %, R ±1 %) | Etapa 1 |
| Código del ADC en A0 a 21,4 °C | 470 | ±2 (típico, tabla 29-15 de la hoja) | Etapa 1 |
| Error por la tolerancia del NTC | — | ±1,1 °C | Etapa 1 |
| Tensión en A1 con unos 300 lux | 3,27 V | 2,29–4,03 V | Etapa 1 |
| Corriente de pico por segmento | 4,6–6,8 mA | (la mitad de media) | Etapa 2 |
| Corriente de base de cada NPN | 5,1 mA | — | Etapa 2 |
| SDA y SCL en reposo | 5 V | > 4,9 V | Etapa 3 |
| Bloqueo de un volcado de 32 registros por la UART | 0,53 s | — | Etapa 4 |
| Salida de la estación (simulada) | ver la solución | — | Solución |

Los valores eléctricos salen de estos cálculos (la ecuación beta y la ley de la LDR del proyecto 12 de *Circuitos*):

```python
import math
T0 = 273.15

def r_ntc(t, r25=10e3, b=3977):
    return r25 * math.exp(b * (1 / (t + T0) - 1 / (25 + T0)))

def v_ntc(t, rf=10e3, r25=10e3):
    return 5 * rf / (rf + r_ntc(t, r25))

print(round(v_ntc(21.4), 3), int(v_ntc(21.4) / 5 * 1024))  # => 2.297 470
extremos = (v_ntc(21.4, rf=9.9e3, r25=10.5e3), v_ntc(21.4, rf=10.1e3, r25=9.5e3))
print([round(v, 3) for v in extremos])  # => [2.224, 2.373]
print(round(5 / (100 * 3977 / (21.4 + T0) ** 2), 1))  # => 1.1
tabla = [int(1024 * 10e3 / (10e3 + r_ntc(t))) for t in range(-10, 65, 5)]
print(tabla)  # => [148, 187, 233, 283, 338, 395, 454, 512, 568, 621, 670, 714, 754, 790, 821]

def v_ldr(lux, r10=12.6e3, gamma=0.7):
    return 5 * 2.2e3 / (2.2e3 + r10 * (lux / 10) ** -gamma)

casos = [v_ldr(300, r, g) for r in (8e3, 20e3) for g in (0.6, 0.8)]
print(round(v_ldr(300), 2), round(min(casos), 2), round(max(casos), 2))  # => 3.27 2.29 4.03
print(round((5 - 0.85) / 820 * 1000, 1))  # => 5.1
print(round(32 * len("#35 23,6 C 65 %\n") * 10 / 9600, 2))  # => 0.53
```

El código usa la fórmula de la hoja de datos, ADC = Vin·1024/Vref. El ±1,1 °C sale de que la resistencia del NTC cambia un 4,6 % por grado (B/T²): su 5 % de tolerancia es algo más de un grado (calibra en dos puntos si quieres más). La corriente de segmento es la del capítulo 21; la de base da un β forzado de unos 10 con los 54 mA de un dígito entero encendido (capítulo 26 de *Circuitos*).

## Etapa 1: las lecturas

Monta los dos divisores y escribe un programa que lea A0 y A1 cada medio segundo e imprima por la UART el código del ADC, la temperatura en décimas de grado y la luz en tanto por ciento. Usa el `uart.h` del capítulo 10:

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

Para la temperatura, no calcules logaritmos en el chip: usa la tabla del bloque de Python (el código del ADC cada 5 °C, de −10 a 60 °C) e interpola linealmente entre los dos puntos que rodean la lectura. Mide con el multímetro la tensión en A0 y compárala con el código que imprime el programa: código ≈ V·1024/5.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué referencia AVCC y no la interna de 1,1 V?</summary>

Porque el divisor se alimenta de los mismos 5 V que la referencia: si el USB da 4,8 V, bajan los dos un 4 % y el código no cambia. La medida es **ratiométrica** (capítulo 16); con la referencia interna, cada variación del USB sería error de temperatura.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿cuánto error mete interpolar cada 5 °C?</summary>

Entre dos puntos de la tabla la curva es casi una recta: el error es de décimas de grado, muy por debajo de la tolerancia del NTC (compruébalo en Python con todos los códigos de 148 a 821). Fuera de la tabla, la lectura no es una temperatura sino un sensor suelto o en corto: trátalo como error.
</details>

## Etapa 2: el display multiplexado

Monta el 595, el display y los dos transistores. Configura el temporizador 0 en modo CTC para una interrupción cada milisegundo (16 MHz / 64 / 250, capítulo 14) y, en su rutina de servicio, refresca un dígito por vez: apaga los dos, envía por SPI los segmentos del que toca, da el pulso de RCLK y enciende su transistor. El bucle principal solo deja en un array de dos bytes los segmentos que hay que mostrar. Mide la corriente de base de un transistor (unos 5 mA con el dígito encendido fijo).

<details class="ej" markdown="1">
<summary>Pista: ¿por qué el refresco en la interrupción y no en el bucle principal?</summary>

Porque el bucle principal no siempre vuelve a tiempo: un `printf` de 16 caracteres a 9600 baudios bloquea unos 17 ms, y un volcado, medio segundo. En la interrupción, el refresco ocurre cada milisegundo pase lo que pase, a cambio de esperar dentro de ella los 16 ciclos de un byte por SPI.
</details>

<details class="ej" markdown="1">
<summary>Pista: veo un «fantasma» tenue del otro dígito</summary>

Es el orden de las operaciones. Si cambias los segmentos con el dígito anterior todavía encendido, durante un instante ese dígito muestra los segmentos del siguiente. Apaga primero los dos transistores, carga y fija los segmentos, y enciende después.
</details>

## Etapa 3: el registro en la EEPROM

Monta la 24C02 con sus *pull-ups* y mide SDA y SCL en reposo (5 V). El controlador del capítulo 22, compactado, es este:

```avr
// archivo: i2c.h
// El TWI como maestro y la 24C02 (del capítulo 22, compactados).
#ifndef I2C_H
#define I2C_H
#include <avr/io.h>
#include <stdbool.h>
#include <util/twi.h>
#define E24_DIR 0x50

static inline void twi_iniciar(void) {
    TWSR = 0;
    TWBR = (F_CPU / 100000UL - 16) / 2;          // 100 kHz
}

static inline uint8_t twi_orden(uint8_t control) {
    TWCR = control | _BV(TWINT) | _BV(TWEN);
    for (uint16_t vueltas = 1; !(TWCR & _BV(TWINT)); vueltas++) {
        if (vueltas == 0) {
            return 0;                            // bus colgado: no esperes para siempre
        }
    }
    return TW_STATUS;
}

static inline uint8_t twi_byte(uint8_t byte) {
    TWDR = byte;
    return twi_orden(0);
}

static inline void twi_parar(void) {
    TWCR = _BV(TWINT) | _BV(TWEN) | _BV(TWSTO);
    while (TWCR & _BV(TWSTO)) {}
}

// START + dirección, repitiendo mientras la memoria graba (ACK polling), y dirección de memoria.
static inline bool e24_abrir(uint8_t dir_memoria) {
    for (uint8_t intento = 0; intento < 100; intento++) {
        if (twi_orden(_BV(TWSTA)) == TW_START && twi_byte(E24_DIR << 1) == TW_MT_SLA_ACK) {
            return twi_byte(dir_memoria) == TW_MT_DATA_ACK;
        }
        twi_parar();
    }
    return false;
}

// Escribe n bytes que no crucen un límite de página (8 bytes).
static inline bool e24_escribir(uint8_t dir, const void *datos, uint8_t n) {
    const uint8_t *p = datos;
    bool bien = e24_abrir(dir);
    for (uint8_t i = 0; bien && i < n; i++) {
        bien = twi_byte(p[i]) == TW_MT_DATA_ACK;
    }
    twi_parar();
    return bien;
}

static inline bool e24_leer(uint8_t dir, void *datos, uint8_t n) {
    uint8_t *p = datos;
    bool bien = e24_abrir(dir) && twi_orden(_BV(TWSTA)) == TW_REP_START &&
                twi_byte((E24_DIR << 1) | 1) == TW_MR_SLA_ACK;
    for (uint8_t i = 0; bien && i < n; i++) {
        bool ultimo = i + 1 == n;
        bien = twi_orden(ultimo ? 0 : _BV(TWEA)) == (ultimo ? TW_MR_DATA_NACK : TW_MR_DATA_ACK);
        p[i] = TWDR;
    }
    twi_parar();
    return bien;
}
#endif
```

Diseña el registro: un **búfer circular** en los 256 bytes de la memoria, en el que cada lectura (temperatura en décimas y luz) ocupa un hueco y, al llenarse, la más nueva sustituye a la más antigua. Lo difícil no es escribir, sino **saber al arrancar dónde toca escribir la siguiente**: el «puntero» tiene que sobrevivir a un reinicio y a un corte de alimentación en mitad de una escritura.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué no guardar el puntero en el byte 0?</summary>

Una: el byte 0 se escribiría en cada lectura y se gastaría 32 veces antes que los demás (un millón de ciclos, con una escritura por minuto, son unos dos años). Dos: registro y puntero son dos escrituras, y un corte entre ellas los desfasa. Mejor que **cada registro lleve un número de secuencia** y una comprobación: al arrancar, el más reciente es el registro válido cuyo sucesor no existe o no lleva el número siguiente. El puntero se deduce, no se guarda.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿qué tamaño de registro?</summary>

Ocho bytes, una página de la 24C02, alineados a múltiplos de 8: cada registro es **una sola operación** y caben 32. Secuencia (1 byte), temperatura (2), luz (1) y comprobación (1), y 3 de relleno. La comprobación rechaza un registro a medias y también los huecos vacíos (todo 0xFF no cuadra).
</details>

## Etapa 4: órdenes por la UART sin bloquear

Recibe por interrupción (`USART_RX_vect`) en un búfer circular, como en el capítulo 20, y en el bucle principal junta los caracteres en una línea; al llegar `\n` o `\r`, ejecútala. Órdenes: `v` vuelca el registro, `b` lo borra, `i 30` pone el intervalo en 30 segundos (por defecto, 60). El bucle principal hace tres cosas, ninguna de las cuales espera: atender la UART, medir cada 500 ms (y actualizar el display) y guardar un registro cada intervalo. Para los tiempos, guarda el instante de la última vez y compara `ahora - antes >= intervalo` con enteros sin signo (el capítulo 24 explica por qué así y no de otra forma).

<details class="ej" markdown="1">
<summary>Pista: el contador de milisegundos lo cambia la interrupción</summary>

Es un `uint32_t`, cuatro bytes, y el AVR lo lee byte a byte: si el *tick* llega en mitad de la lectura, puedes leer una mezcla de dos valores (capítulo 13). Léelo con las interrupciones desactivadas (`ATOMIC_BLOCK`) en una función `ahora()`. Los segmentos del display, en cambio, son bytes sueltos: escribir uno es atómico y no necesitan protección.
</details>

## Avería

**1.** Al pedir un volcado del registro, el display se queda casi un segundo con un dígito muy brillante y el otro apagado, y luego vuelve a la normalidad. Con el analizador lógico en RCLK, los pulsos (uno por milisegundo normalmente) desaparecen durante ese tiempo.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

El refresco del display está en el bucle principal, no en la interrupción del temporizador. Mientras `registro_volcar()` imprime, cada `printf` espera a que la UART saque cada carácter (el `uart.h` común espera en `UDRE0`): unos 1,04 ms por carácter, 0,53 s para 32 registros según el cálculo de las medidas esperadas. Durante ese tiempo nadie refresca, y el último dígito encendido se queda encendido el doble de brillante (ya no comparte el tiempo con el otro). La ausencia de pulsos en RCLK lo confirma: el 595 no recibe nada.

Arreglos: mover el refresco a la rutina del *tick*, como en la solución, o (mejor aún si el programa crece) hacer la transmisión de la UART también por interrupción con un búfer de salida, para que ningún `printf` bloquee. La regla general es del capítulo 24: nada que tenga un plazo puede depender de un bucle que espera.
</details>

**2.** Tras un corte de luz mientras la estación guardaba, el volcado muestra entre dos registros normales uno de −0,1 °C y 255 % de luz, y desde entonces los nuevos salen en orden equivocado. Esa versión guardaba el puntero en el byte 0 de la EEPROM y los registros, sin comprobación, desde el byte 8.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

El corte cayó entre escribir el registro y actualizar el puntero. El registro quedó a medias (−0,1 °C y 255 % son bytes 0xFF leídos como datos: 0xFFFF es −1 décimas), y sin comprobación el firmware lo imprime. Y el puntero no avanzó: desde entonces puntero y datos van desfasados.

La solución robusta es la de la etapa 3: ningún dato de control aparte, sino un número de secuencia y una comprobación **dentro de cada registro**, escrito en una sola operación de página. Al arrancar, un registro que no cuadra se ignora, y el más reciente se deduce de las secuencias. Lo peor que puede hacer un corte es perder el registro que se estaba escribiendo y, como mucho, el más antiguo que ocupaba ese hueco. La prueba de la solución lo comprueba simulando un registro a medias seguido de un reinicio por *watchdog*. Contra los cortes en sí, el detector de *brown-out* del capítulo 26 evita que el chip siga escribiendo con la tensión cayendo.
</details>

## Para ir más allá

- Guarda el intervalo en la EEPROM interna del ATmega para que sobreviva a un reinicio.
- Añade la hora con un reloj de tiempo real I2C (un DS3231, en el mismo bus) en los bytes de relleno.
- Cambia la suma por un CRC-8, que detecta más tipos de corrupción con el mismo byte.
- Transmite por la UART con interrupción y búfer de salida.
- Un pulsador que alterne el display entre temperatura y luz, con antirrebote como máquina de estados (capítulo 5).

## Solución

<details class="ej" markdown="1">
<summary>Solución completa</summary>

El registro, en su propio fichero para poder probarlo aparte:

```avr
// archivo: registro.h
// Registro circular de lecturas en la 24C02: 32 registros de 8 bytes, uno por página.
#ifndef REGISTRO_H
#define REGISTRO_H
#include <stdio.h>
#include "i2c.h"
#define REG_NUM 32

typedef struct {
    uint8_t seq;              // número de secuencia: dice cuál es el más reciente
    int16_t t10;              // temperatura en décimas de grado
    uint8_t luz;              // 0..100 %
    uint8_t suma;             // comprobación de los cuatro primeros bytes
    uint8_t relleno[3];
} registro_t;
_Static_assert(sizeof(registro_t) == 8, "un registro por página");

static uint8_t reg_siguiente, reg_seq, reg_cuenta;

static inline uint8_t reg_suma(const registro_t *r) {
    const uint8_t *b = (const uint8_t *)r;
    return (uint8_t)~(b[0] + b[1] + b[2] + b[3]);
}

static inline bool reg_leer(uint8_t hueco, registro_t *r) {
    return e24_leer(hueco * 8, r, sizeof *r) && r->suma == reg_suma(r);
}

// El más reciente es el registro válido cuyo sucesor no existe o no lleva el número siguiente.
static inline void registro_abrir(void) {
    registro_t r, s;
    reg_cuenta = reg_siguiente = reg_seq = 0;
    for (uint8_t i = 0; i < REG_NUM; i++) {
        if (!reg_leer(i, &r)) {
            continue;
        }
        reg_cuenta++;
        uint8_t j = (i + 1) % REG_NUM;
        if (!reg_leer(j, &s) || s.seq != (uint8_t)(r.seq + 1)) {
            reg_siguiente = j;
            reg_seq = r.seq + 1;
        }
    }
}

static inline bool registro_anadir(int16_t t10, uint8_t luz) {
    registro_t r = {.seq = reg_seq, .t10 = t10, .luz = luz, .relleno = {0, 0, 0}};
    r.suma = reg_suma(&r);
    if (!e24_escribir(reg_siguiente * 8, &r, sizeof r)) {
        return false;
    }
    reg_siguiente = (reg_siguiente + 1) % REG_NUM;
    reg_seq++;
    if (reg_cuenta < REG_NUM) {
        reg_cuenta++;
    }
    return true;
}

static inline void registro_borrar(void) {
    const uint8_t borrado[8] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};
    for (uint8_t i = 0; i < REG_NUM; i++) {
        e24_escribir(i * 8, borrado, sizeof borrado);
    }
    registro_abrir();
}

static inline void imprimir_t10(int16_t t10) {
    if (t10 < 0) {
        putchar('-');
        t10 = -t10;
    }
    printf("%d,%d", t10 / 10, t10 % 10);
}

static inline void registro_volcar(void) {
    registro_t r;
    if (reg_cuenta == 0) {
        printf("registro vacio\n");
    }
    for (uint8_t k = 0; k < reg_cuenta; k++) {
        uint8_t hueco = (uint8_t)(reg_siguiente + REG_NUM - reg_cuenta + k) % REG_NUM;
        if (reg_leer(hueco, &r)) {
            printf("#%u ", r.seq);
            imprimir_t10(r.t10);
            printf(" C %u %%\n", r.luz);
        }
    }
}
#endif
```

La prueba del registro: llena la memoria con 35 lecturas (da la vuelta), simula un corte escribiendo **medio** registro y reinicia el chip de verdad con el *watchdog* (el del capítulo 26, aquí solo como forma de reiniciar desde el programa). La EEPROM del banco, como la real, no se entera del reinicio. En el segundo arranque (bit WDRF de MCUSR), reconstruye el estado:

```avr
// i2c-eeprom: 0x50
#include <avr/wdt.h>
#include "uart.h"
#include "registro.h"

int main(void) {
    uint8_t causa = MCUSR;
    MCUSR = 0;
    wdt_disable();
    uart_iniciar();
    twi_iniciar();
    if (!(causa & _BV(WDRF))) {                       // primer arranque
        registro_borrar();
        for (uint8_t i = 0; i < 35; i++) {
            registro_anadir(200 + i, 50);
        }
        printf("%u %u %u\n", reg_cuenta, reg_siguiente, reg_seq);   // => 32 3 35
        const uint8_t medio[4] = {35, 0x33, 0x01, 77};  // corte a mitad de un registro
        e24_escribir(reg_siguiente * 8, medio, sizeof medio);
        wdt_enable(WDTO_15MS);
        for (;;) {
            __asm__ volatile("nop");                  // espera al watchdog
        }
    }
    registro_abrir();
    printf("%u %u %u\n", reg_cuenta, reg_siguiente, reg_seq);       // => 31 3 35
    registro_anadir(-15, 3);
    printf("%u %u\n", reg_cuenta, reg_siguiente);                   // => 32 4
}
```

Tras el reinicio hay 31 registros válidos: el hueco 3 tenía el registro número 3 (el más antiguo) y el corte lo dejó a medias; la comprobación lo rechaza, y el siguiente se escribe justo ahí. El número de secuencia de un byte da la vuelta a los 256, pero solo se compara con el del hueco vecino, así que la vuelta no importa.

La estación completa. Las directivas simulan 2,297 V en A0 (21,4 °C) que pasan a 2,427 V (23,7 °C) a los 1,5 s, 3,269 V en A1, el 595 y la EEPROM; por la UART llegan `i 1` y `v`:

```avr
// adc: ADC0 = 2,297 V; ADC1 = 3,269 V; ADC0 = 2,427 V @ 1500 ms
// spi: 74hc595 latch=PB2 salida=PD
// i2c-eeprom: 0x50
// uart-entrada: i 1\nv\n
// simular: 3200 ms
#include <avr/interrupt.h>
#include <avr/pgmspace.h>
#include <stdlib.h>
#include <util/atomic.h>
#include "uart.h"
#include "registro.h"

static volatile uint32_t milis;
static volatile uint8_t segmentos[2];          // decenas (PB0) y unidades (PB1)

ISR(TIMER0_COMPA_vect) {                       // cada milisegundo, un dígito
    static uint8_t digito;
    milis++;
    PORTB &= ~(_BV(PB0) | _BV(PB1));           // los dos dígitos, apagados
    SPDR = segmentos[digito];
    while (!(SPSR & _BV(SPIF))) {}
    PORTB |= _BV(PB2);                         // latch del 595
    PORTB &= ~_BV(PB2);
    PORTB |= digito ? _BV(PB1) : _BV(PB0);     // enciende el que toca
    digito ^= 1;
}

static uint32_t ahora(void) {
    uint32_t copia;
    ATOMIC_BLOCK(ATOMIC_RESTORESTATE) { copia = milis; }
    return copia;
}

static const uint8_t cifras[10] PROGMEM = {0x3F, 0x06, 0x5B, 0x4F, 0x66,
                                           0x6D, 0x7D, 0x07, 0x7F, 0x6F};

static void mostrar(int16_t t10, bool valida) {
    int16_t grados = (t10 + (t10 < 0 ? -5 : 5)) / 10;    // redondeo
    uint8_t d = 0x40, u = 0x40;                           // "--": fuera de rango
    if (valida && grados >= 0 && grados <= 99) {
        d = grados >= 10 ? pgm_read_byte(&cifras[grados / 10]) : 0;
        u = pgm_read_byte(&cifras[grados % 10]);
    } else if (valida && grados < 0 && grados > -10) {
        u = pgm_read_byte(&cifras[-grados]);              // "-5"
    }
    segmentos[0] = d;
    segmentos[1] = u;
}

static uint16_t adc_leer(uint8_t canal) {
    ADMUX = _BV(REFS0) | canal;                // referencia AVCC
    ADCSRA |= _BV(ADSC);
    while (ADCSRA & _BV(ADSC)) {}              // unos 104 µs a 125 kHz
    return ADC;
}

static const uint16_t tabla_ntc[15] PROGMEM = {148, 187, 233, 283, 338, 395, 454, 512,
                                               568, 621, 670, 714, 754, 790, 821};

static bool temperatura(uint16_t c, int16_t *t10) {
    for (uint8_t i = 0; i < 14; i++) {
        uint16_t a = pgm_read_word(&tabla_ntc[i]), b = pgm_read_word(&tabla_ntc[i + 1]);
        if (c >= a && c <= b) {
            uint16_t paso = b - a;
            *t10 = (int16_t)(i * 50 - 100) + (int16_t)((50u * (c - a) + paso / 2) / paso);
            return true;
        }
    }
    return false;                              // sensor suelto o en corto
}

static volatile uint8_t rx[32], rx_cab, rx_cola;

ISR(USART_RX_vect) {
    uint8_t c = UDR0;
    uint8_t sig = (rx_cab + 1) % sizeof rx;
    if (sig != rx_cola) {
        rx[rx_cab] = c;
        rx_cab = sig;
    }
}

static uint32_t intervalo = 60000;

static void orden(char *linea) {
    if (linea[0] == 'v') {
        registro_volcar();
    } else if (linea[0] == 'b') {
        registro_borrar();
        printf("borrado\n");
    } else if (linea[0] == 'i') {
        long s = atol(linea + 1);
        if (s >= 1 && s <= 3600) {
            intervalo = s * 1000;
            printf("intervalo: %ld s\n", s);
        }
    }
}

static void atender_uart(void) {
    static char linea[16];
    static uint8_t n;
    while (rx_cola != rx_cab) {
        char c = (char)rx[rx_cola];
        rx_cola = (rx_cola + 1) % sizeof rx;
        if (c == '\n' || c == '\r') {
            linea[n] = '\0';
            if (n > 0) {
                orden(linea);
            }
            n = 0;
        } else if (n < sizeof linea - 1) {
            linea[n++] = c;
        }
    }
}

int main(void) {
    uart_iniciar();
    UCSR0B |= _BV(RXCIE0);
    DDRB |= _BV(PB0) | _BV(PB1) | _BV(PB2) | _BV(PB3) | _BV(PB5);
    SPCR = _BV(SPE) | _BV(MSTR);
    SPSR = _BV(SPI2X);
    ADCSRA = _BV(ADEN) | _BV(ADPS2) | _BV(ADPS1) | _BV(ADPS0);   // 125 kHz
    TCCR0A = _BV(WGM01);                       // CTC: 16 MHz / 64 / 250 = 1 kHz
    TCCR0B = _BV(CS01) | _BV(CS00);
    OCR0A = 249;
    TIMSK0 = _BV(OCIE0A);
    twi_iniciar();
    registro_abrir();
    printf("estacion: %u registros\n", reg_cuenta);
    sei();
    uint32_t ultima_medida = 0, ultimo_registro = 0;
    int16_t t10 = 0;
    bool valida = false;
    uint8_t luz = 0;
    for (;;) {
        atender_uart();
        uint32_t t = ahora();
        if (t - ultima_medida >= 500) {
            ultima_medida = t;
            valida = temperatura(adc_leer(0), &t10);
            luz = (uint8_t)((adc_leer(1) * 100UL + 511) / 1023);
            mostrar(t10, valida);
        }
        if (t - ultimo_registro >= intervalo) {
            ultimo_registro = t;
            if (valida && registro_anadir(t10, luz)) {
                printf("#%u ", (uint8_t)(reg_seq - 1));
                imprimir_t10(t10);
                printf(" C %u %% [%02X %02X]\n", luz, segmentos[0], segmentos[1]);
            }
        }
    }
}
```

La salida del banco de pruebas (copiada de la simulación: el bloque no lleva anotaciones porque imprime desde un bucle), que es lo que verías en el terminal:

```text
estacion: 0 registros
intervalo: 1 s
registro vacio
#0 21,3 C 65 % [5B 06]
#1 23,6 C 65 % [5B 66]
#2 23,6 C 65 % [5B 66]
```

Detalles que merece la pena mirar:

- **21,3 y no 21,4.** El simulador convierte con 1023/Vref y da el código 469; la hoja de datos dice 1024/Vref, que da 470 y 21,4 °C. Es un LSB, una décima de grado, muy por debajo de la tolerancia del NTC. Los bytes entre corchetes son los segmentos: 0x5B es un 2, 0x06 un 1 y 0x66 un 4 (23,6 redondea a 24).
- **El primer registro llega al segundo, no al arrancar.** `ultimo_registro` empieza en 0 y la primera comparación que se cumple es a los 1000 ms; las órdenes llegaron antes (un carácter por milisegundo), y por eso el volcado dice «registro vacio».
- **Nada espera en el bucle salvo lo inevitable**: la conversión del ADC (unos 104 µs) y la EEPROM. Grabar un registro bloquea hasta unos 5 ms en el chip real por el *ACK polling* del siguiente acceso; el display no lo nota porque vive en la interrupción, y la UART tampoco porque recibe por interrupción.
- **La flash**: con avr-gcc 16 y `-Os`, `avr-size` da 4044 bytes de código y 136 de datos iniciales, unos 4,2 KB de 32 KB; buena parte es `printf`.
- **Lo que no se ha simulado**: los niveles eléctricos del bus I2C y del SPI, el tiempo de grabación de la EEPROM, el brillo del display y el ruido del ADC. El banco comprueba la lógica; la mesa, el resto.
</details>
