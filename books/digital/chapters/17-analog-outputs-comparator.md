# Salidas analógicas y comparador

El ADC del capítulo 16 traduce una tensión a un número. A menudo hace falta lo contrario: un número que se convierta en tensión, para fijar una consigna, generar un tono o atenuar un LED. Eso es un **DAC** (*digital-to-analog converter*), y el ATmega328P no lo tiene. Tiene pines rápidos y temporizadores, y con eso, unas resistencias y un condensador se fabrica una salida analógica razonable.

Al terminar sabrás filtrar un PWM eligiendo el RC con números, construir una escalera **R-2R** y calcular cuánto la estropean las tolerancias, generar una senoide desde una tabla en flash, usar el **comparador analógico** interno y poner **histéresis** a un umbral. Se apoya en el RC del capítulo 14 de *Circuitos*, en Thévenin (su capítulo 10) y en los temporizadores del capítulo 14 de este libro.

## Un microcontrolador sin DAC

Hay tres caminos:

- **PWM filtrado.** Un pin que conmuta deprisa con un ciclo de trabajo D tiene una tensión **media** de D·Vcc; un filtro paso bajo se queda con ella. Un pin, una resistencia y un condensador; a cambio, lentitud o rizado.
- **Escalera R-2R.** Un pin por bit, sumados con resistencias. Instantánea, pero su precisión la ponen las resistencias.
- **Un DAC externo** por I2C o SPI (capítulos 21 y 22), cuando importa la precisión.

## PWM filtrado: rizado frente a rapidez

El capítulo 14 de *Circuitos* ya simuló una cuadrada de 1 kHz en un RC: tras unos 5τ, la salida queda en la media con un rizado alrededor. El temporizador 0 en PWM rápido sin preescalador (capítulo 14) conmuta a 16 MHz / 256 = 62,5 kHz, y eso juega a tu favor.

Si el periodo es mucho menor que τ, el condensador sube casi en rampa en el tiempo en alto y baja en el tiempo en bajo: el rizado pico a pico es `Vpp ≈ Vcc·D·(1 − D)/(f·τ)`, máximo con D = 0,5. El asentamiento tras un salto de toda la escala, hasta medio LSB de 8 bits, es `τ·ln(2⁹) ≈ 6,2τ`. Tiran en sentidos opuestos:

```python
import math

def rizado_pp(vcc, d, f, tau):
    """Rizado pico a pico de un PWM en un RC con f·tau >> 1."""
    return vcc * d * (1 - d) / (f * tau)

f_pwm = 16e6 / 256          # temporizador 0, PWM rápido, sin preescalador
print(f_pwm)  # => 62500.0
for r, c in [(1e3, 100e-9), (10e3, 100e-9), (10e3, 1e-6)]:
    tau = r * c
    pp = rizado_pp(5.0, 0.5, f_pwm, tau)
    asentamiento = tau * math.log(2**9)   # hasta medio LSB de 8 bits
    print(f"{r/1e3:g}k {c*1e9:g}nF: {pp*1e3:.1f} mV, {asentamiento*1e3:.1f} ms")
print(round(5.0 / 256 * 1e3, 1))  # => 19.5
```

```text
1k 100nF: 200.0 mV, 0.6 ms
10k 100nF: 20.0 mV, 6.2 ms
10k 1000nF: 2.0 mV, 62.4 ms
```

Un LSB de 8 bits son 19,5 mV: con 10 kΩ y 100 nF el rizado es de un LSB y la salida sigue a la consigna en unos 6 ms. Vale para una consigna, no para audio. En ngspice, con D = 25 % (OCR0A = 63: en PWM rápido el pin está en alto OCR0A + 1 cuentas de 256):

```spice
PWM de 62,5 kHz al 25 % en un RC de 10 kohm y 100 nF
V1 pwm 0 PULSE(0 5 0 10n 10n 4u 16u)
R1 pwm out 10k
C1 out 0 100n IC=0
.control
tran 0.1u 12m uic
meas tran vmedia avg v(out) from=10m to=12m
meas tran vmax max v(out) from=10m to=12m
meas tran vmin min v(out) from=10m to=12m
meas tran t99 when v(out)=1.2375 rise=1
let rizado = vmax - vmin
print vmedia  $ => 1,25 V
print rizado  $ => 15 mV ±3 %
print t99  $ => 3,99 ms ±3 %
.endc
.end
```

Media de 1,25 V y 15 mV de rizado, lo que da la fórmula (el 99 % llega antes de los 4,6τ teóricos porque el pico del rizado cruza antes que la media). Tres consecuencias:

- **La salida tiene la impedancia de R**: una carga de 10 kΩ la divide por dos; detrás va un seguidor (el libro previsto *Electrónica analógica*).
- **La referencia es Vcc**: el ruido y la tolerancia de los 5 V del USB pasan a la salida.
- **Resolución frente a frecuencia**: el temporizador 1 da 10 bits, pero a 15,6 kHz, con cuatro veces más rizado. Un filtro de segundo orden corta mucho mejor (otra vez, *Analógica*).

## La escalera R-2R

Con resistencias ponderadas (R, 2R, 4R…) harían falta ocho valores precisos para 8 bits. La escalera R-2R lo consigue con **dos**:

```text
  PB3 (D11)   PB2 (D10)   PB1 (D9)    PB0 (D8)
     |           |           |           |
    20k         20k         20k         20k
     |           |           |           |
 Vout o---10k----o---10k-----o---10k-----o
                                         |
                                        20k
                                         |
                                        GND
```

Es Thévenin: desde cualquier nudo, mirando hacia la derecha, se ve 2R ∥ 2R = R, y con la R en serie, otra vez 2R. Cada nudo divide por dos lo que le llega, así que el bit 3 pesa Vcc/2, el bit 2 Vcc/4… y `Vout = Vcc·N/2ⁿ`. Para resistencias reales, se calcula igual, nudo a nudo desde el bit 0: el Thévenin acumulado y la rama del bit son dos fuentes con su resistencia, que se combinan (teorema de Millman) en otro Thévenin. Cada pin es una fuente de 0 o 5 V con su resistencia `r_pin`:

```python
def r2r(codigo, bits, serie, ramas, termina, vcc=5.0, r_pin=0.0):
    """Salida de una escalera R-2R, reducida a Thévenin desde el bit 0."""
    v, r = 0.0, termina                      # la terminación: 0 V tras 2R
    for i in range(bits):
        if i:
            r += serie[i - 1]                # la R en serie hasta el nudo i
        rb = ramas[i] + r_pin
        vb = vcc if codigo >> i & 1 else 0.0
        v = (v / r + vb / rb) / (1 / r + 1 / rb)   # Millman
        r = r * rb / (r + rb)
    return v

R = 10e3
ideal = dict(bits=4, serie=[R] * 3, ramas=[2 * R] * 4, termina=2 * R)
print([round(r2r(n, **ideal), 4) for n in (1, 2, 4, 8, 15)])  # => [0.3125, 0.625, 1.25, 2.5, 4.6875]
print(round(r2r(15, **ideal, r_pin=40), 4))  # => 4.6865
```

¿Por qué 40 Ω? La hoja de datos garantiza al menos 4,2 V en alto con 20 mA y Vcc = 5 V (tabla 30-1, *Common DC characteristics*): como mucho (5 − 4,2)/0,02 = 40 Ω. Frente a ramas de 20 kΩ es un 0,2 %: por eso se usan resistencias de 10 kΩ o más. En ngspice, con el código 1010:

```spice
Escalera R-2R de 4 bits con el codigo 1010 y 40 ohm por pin
Vb3 p3 0 DC 5
Vb2 p2 0 DC 0
Vb1 p1 0 DC 5
Vb0 p0 0 DC 0
Rp3 p3 a3 40
Rp2 p2 a2 40
Rp1 p1 a1 40
Rp0 p0 a0 40
R3 a3 n3 20k
R2 a2 n2 20k
R1 a1 n1 20k
R0 a0 n0 20k
Rs2 n3 n2 10k
Rs1 n2 n1 10k
Rs0 n1 n0 10k
Rt n0 0 20k
.control
op
print v(n3)  $ => 3,124 V ±0,1 %
.endc
.end
```

### Lo que estropean las tolerancias

De 0111 1111 a 1000 0000 se apagan siete bits y se enciende uno. Si el bit 7 pesa un poco menos y los otros un poco más, ese escalón encoge o se vuelve **negativo**: el DAC deja de ser **monótono**. El peor caso pone cada resistencia en el extremo que más estrecha el escalón:

```python
def peor_escalon(bits, tol, R=10e3):
    """Escalón central en LSB con cada resistencia en su peor extremo."""
    medio = 2 ** (bits - 1)
    def escalon(f):   # f: factores de las 2·bits resistencias (serie, ramas, terminación)
        v = dict(serie=[R * x for x in f[:bits - 1]], ramas=[2 * R * x for x in f[bits - 1:-1]])
        return r2r(medio, bits, termina=2 * R * f[-1], **v) - r2r(medio - 1, bits, termina=2 * R * f[-1], **v)
    base = [1.0] * (2 * bits)
    peor = [1 - tol if escalon(base[:k] + [1 + 1e-6] + base[k + 1:]) > escalon(base) else 1 + tol
            for k in range(2 * bits)]
    return round(escalon(peor) / (5.0 / 2 ** bits), 2)

print(peor_escalon(4, 0.01))  # => 0.84
print(peor_escalon(8, 0.01))  # => -1.58
print(peor_escalon(8, 0.001))  # => 0.74
```

Con 4 bits al 1 %, el peor escalón es de 0,84 LSB. Con 8 bits, la tensión puede **bajar** 1,6 LSB de 127 a 128. Es el peor caso, pero la lección es clara: **la resolución de una R-2R la ponen las resistencias, no los pines**. Para 8 bits hacen falta redes igualadas o del 0,1 %.

## Una senoide desde una tabla en flash

Para una forma de onda, el firmware escribe muestras a ritmo constante. `sin()` en coma flotante es carísimo en un AVR (capítulo 11): se usa una **tabla** en flash con `PROGMEM`, generada en el PC:

```python
import math
tabla = [round(127.5 + 127.5 * math.sin(2 * math.pi * i / 64)) for i in range(64)]
print(tabla[:8])  # => [128, 140, 152, 165, 176, 188, 198, 208]
print(min(tabla), max(tabla), len(tabla))  # => 0 255 64
```

La frecuencia se elige con un **acumulador de fase** (la idea de la síntesis digital directa, DDS): una variable de 16 bits a la que se suma un incremento en cada muestra; sus 6 bits altos indexan la tabla. Da una vuelta cada 65 536/incremento muestras: `f = incremento · f_muestreo / 65 536`. El reloj de muestreo es el desbordamiento del temporizador 0 (62,5 kHz), cuyo PWM hace de DAC; para 1 kHz, el incremento es `1000 · 65 536 / 62 500 = 1048,6 ≈ 1049`. El `uart.h` del capítulo 10:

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

El generador cuenta muestras hasta diez vueltas de fase y se apaga, para comprobar la frecuencia:

```avr
#include "uart.h"
#include <avr/interrupt.h>
#include <avr/pgmspace.h>

static const uint8_t seno[64] PROGMEM = {
    128, 140, 152, 165, 176, 188, 198, 208, 218, 226, 234, 240, 245, 250, 253, 254,
    255, 254, 253, 250, 245, 240, 234, 226, 218, 208, 198, 188, 176, 165, 152, 140,
    128, 115, 103, 90, 79, 67, 57, 47, 37, 29, 21, 15, 10, 5, 2, 1,
    0, 1, 2, 5, 10, 15, 21, 29, 37, 47, 57, 67, 79, 90, 103, 115,
};
#define INCREMENTO 1049u  // 1000 Hz · 65 536 / 62 500 Hz

static volatile uint16_t fase;
static volatile uint16_t muestras;
static volatile uint8_t vueltas;

ISR(TIMER0_OVF_vect) {          // una vez por periodo de PWM: 62,5 kHz
    uint16_t antes = fase;
    fase += INCREMENTO;
    OCR0A = pgm_read_byte(&seno[fase >> 10]);  // 6 bits altos: 0..63
    muestras++;
    if (fase < antes && ++vueltas == 10) {
        TIMSK0 = 0;              // diez periodos: se para
    }
}

int main(void) {
    uart_iniciar();
    DDRD |= _BV(PD6);                                 // OC0A = PD6 (D6)
    TCCR0A = _BV(COM0A1) | _BV(WGM01) | _BV(WGM00);   // PWM rápido, no invertido
    TCCR0B = _BV(CS00);                               // sin preescalador
    TIMSK0 = _BV(TOIE0);
    sei();
    while (vueltas < 10) {}
    printf("%u muestras en 10 periodos\n", muestras);  // => 625 muestras en 10 periodos
    printf("%u Hz\n", (uint16_t)(62500UL * 10 / muestras));  // => 1000 Hz
}
```

Diez periodos en 625 muestras: 1000 Hz en el simulador (la cuenta exacta, 1000,4 Hz; el redondeo del incremento es el error). En tu placa se suma la tolerancia del cristal o del resonador (capítulo 4). Y el coste: la ISR salta cada 256 ciclos; si dura 50, se come un 20 % de la CPU.

Para oírla: D6 → RC con corte entre 1 y 62,5 kHz (1 kΩ y 22 nF, unos 7 kHz) → condensador de 1 µF → entrada de unos altavoces de PC con amplificador, nunca un altavoz de 8 Ω directo al pin. Compárala con el tono de 1 kHz de `escribir_tono` (capítulo 20 de *Circuitos*) o grábala y pásale `medir`.

## El comparador analógico

A veces basta saber si una tensión está por encima de otra: la batería ha bajado, la corriente de un motor se ha disparado. El ADC tarda más de 100 µs por lectura (capítulo 16); un **comparador** responde en menos de un microsegundo y puede interrumpir. El del ATmega328P (sección 23 de la hoja de datos) compara **AIN0 = PD6 (D6)**, positiva, con **AIN1 = PD7 (D7)**, negativa: si AIN0 es mayor, **ACO** = 1. El registro es **ACSR**:

| Bit | Nombre | Qué hace |
|---|---|---|
| 7 | ACD | Apaga el comparador (ahorra consumo) |
| 6 | ACBG | Sustituye AIN0 por la referencia interna de *bandgap* |
| 5 | ACO | Salida, sincronizada con el reloj (1–2 ciclos de retraso) |
| 4 | ACI | Bandera de interrupción; se borra escribiendo un 1 |
| 3 | ACIE | Habilita la interrupción `ANALOG_COMP_vect` |
| 2 | ACIC | Conecta la salida a la captura de entrada del temporizador 1 |
| 1–0 | ACIS1:0 | Flanco que interrumpe: 00 cualquier cambio, 10 bajada, 11 subida |

Con **ACME** (en ADCSRB) y el ADC apagado, la entrada negativa es el canal ADC0–ADC7 que diga ADMUX (tabla 23-1). Con **ACBG**, la positiva es la referencia de *bandgap*: entre 1,0 y 1,2 V, 1,1 V típicos, con un arranque de 40–70 µs (tabla 29-11). **DIDR1** desconecta el *buffer* digital de AIN0 y AIN1, que con tensiones intermedias consume (capítulo 2). La tabla 30-1 da un **offset** de menos de 10 mV típicos y 40 mV como máximo (Vcc = 5 V, entrada a Vcc/2) y un retardo típico de 500 ns con 4 V; es la tabla de los chips de 105 °C, porque en la copia de la hoja de datos que he usado la de 85 °C no trae esa tabla común en texto. Dos tensiones a menos de 40 mV pueden dar cualquier resultado.

**El límite del simulador.** simavr modela los registros del comparador (ACO, ACI, la interrupción), pero el banco de pruebas no conecta tensiones a AIN0, AIN1 ni al multiplexor: para él valen siempre 0 V. Por eso aquí el comparador solo se compila; lo que cambia con el tiempo se enseña con el ADC, en la sección siguiente.

Lo habitual es usarlo por interrupción. Este programa vigila una batería (por un divisor en AIN1) y apaga una carga en PB0 (D8) si baja de 1,1 V:

```avr
// solo-compilar
#include <avr/interrupt.h>
#include <avr/io.h>
#include <util/delay.h>

ISR(ANALOG_COMP_vect) {     // ACO ha subido: 1,1 V > AIN1, la batería ha bajado
    PORTB &= ~_BV(PB0);     // apaga la carga
}

int main(void) {
    DDRB |= _BV(PB0);
    PORTB |= _BV(PB0);
    DIDR1 = _BV(AIN1D) | _BV(AIN0D);
    ACSR = _BV(ACBG) | _BV(ACIS1) | _BV(ACIS0);   // flanco de subida de ACO
    _delay_us(70);                                // arranque del bandgap: 70 µs como máximo
    ACSR |= _BV(ACI);                             // por si el arranque la ha puesto
    ACSR |= _BV(ACIE);                            // y solo entonces, la interrupción
    sei();
    for (;;) {}
}
```

El orden importa: la hoja de datos pide cambiar ACIS1:0 y ACD con ACIE a 0, porque el cambio puede disparar una interrupción falsa. Y con **ACIC**, la captura del temporizador 1 (capítulo 14) guarda el instante en que la tensión cruza el umbral: así se mide una capacidad cargándola por una resistencia.

## Histéresis: que el umbral no tiemble

Una señal lenta con ruido cruza un umbral varias veces: la salida tiembla. El remedio es el del 74HC14 (capítulo 6): **dos umbrales**. En software, una máquina de dos estados (capítulo 5). Este programa lee ADC0 cada milisegundo mientras la tensión ronda 2,5 V con ruido y luego sube; compara un umbral en 2,5 V (512) con una histéresis entre 2,4 y 2,6 V (492 y 532):

```avr
// adc: ADC0 = 2,45 V; ADC0 = 2,53 V @ 2 ms; ADC0 = 2,47 V @ 4 ms; ADC0 = 2,56 V @ 6 ms; ADC0 = 2,49 V @ 8 ms; ADC0 = 2,58 V @ 10 ms; ADC0 = 2,65 V @ 12 ms; ADC0 = 2,8 V @ 14 ms
#include "uart.h"
#include <util/delay.h>

static uint16_t leer_adc0(void) {
    ADCSRA |= _BV(ADSC);
    while (ADCSRA & _BV(ADSC)) {}
    return ADC;
}

int main(void) {
    uart_iniciar();
    ADMUX = _BV(REFS0);                                   // AVCC, canal 0
    ADCSRA = _BV(ADEN) | _BV(ADPS2) | _BV(ADPS1) | _BV(ADPS0);  // 125 kHz
    uint8_t simple = 0, histeresis = 0;
    uint8_t cambios_simple = 0, cambios_histeresis = 0;
    for (uint8_t ms = 0; ms < 20; ms++) {
        uint16_t v = leer_adc0();
        uint8_t nuevo = v >= 512;
        if (nuevo != simple) { simple = nuevo; cambios_simple++; }
        if (!histeresis && v >= 532) { histeresis = 1; cambios_histeresis++; }
        if (histeresis && v < 492) { histeresis = 0; cambios_histeresis++; }
        _delay_ms(1);
    }
    printf("umbral unico: %u cambios\n", cambios_simple);  // => umbral unico: 5 cambios
    printf("histeresis: %u cambios\n", cambios_histeresis);  // => histeresis: 1 cambios
}
```

Cinco cambios frente a uno (en un termostato, cinco arranques del ventilador). La banda tiene que superar el ruido pico a pico más el offset, sin hacer reaccionar tarde al sistema.

En hardware se hace con **realimentación positiva**: parte de la salida vuelve a la entrada positiva y desplaza el umbral a favor del estado actual. La salida del comparador interno no sale a un pin, pero una ISR puede copiar ACO a PB1 (D9). Con la señal en AIN1, un divisor R1 (a 5 V) y R2 (a masa) en AIN0, y R3 de PB1 a AIN0:

```python
def paralelo(*rs):
    return 1 / sum(1 / r for r in rs)

def umbral(r1, r2, r3, salida, vcc=5.0):
    """Tensión en AIN0 con PB1 a 'salida' voltios (superposición, capítulo 10 de Circuitos)."""
    return (vcc * paralelo(r2, r3) / (r1 + paralelo(r2, r3))
            + salida * paralelo(r1, r2) / (r3 + paralelo(r1, r2)))

r1, r2, r3 = 10e3, 10e3, 100e3
alto, bajo = umbral(r1, r2, r3, 5.0), umbral(r1, r2, r3, 0.0)
print(round(alto, 3), round(bajo, 3), round(alto - bajo, 3))  # => 2.619 2.381 0.238
```

Con la señal por debajo, ACO = 1, PB1 alto y el umbral en 2,62 V; al cruzarlo, PB1 baja y el umbral salta a 2,38 V. Unos 240 mV de banda, muy por encima del offset.

## ¿Analógico o digital?

Con un NTC y el ADC, la calibración, la referencia, el filtrado y el ruido del cable son cosa tuya; un sensor digital por I2C (capítulo 22) lo trae dentro y entrega grados, a cambio de un protocolo. Si la medida viaja más de unos centímetros o necesitas precisión sin calibrar, digital; si quieres rapidez, un umbral o lo más barato, analógico.

## En la mesa

Monta la escalera de 4 bits del esquema en PB0–PB3 (D8–D11), con resistencias de 10 kΩ y 20 kΩ al 1 % (o dos de 10 kΩ en serie). Un pulsador entre PD2 (D2) y masa, con el *pull-up* interno, sube el código; el multímetro, en continua, en Vout. Mide antes los 5 V reales de tu placa: lo esperado es Vcc·N/16.

```avr
// entrada: PD2 = 1; PD2 = 0 @ 10 ms; PD2 = 1 @ 60 ms; PD2 = 0 @ 100 ms; PD2 = 1 @ 150 ms; PD2 = 0 @ 190 ms; PD2 = 1 @ 240 ms
// simular: 300 ms
#include "uart.h"
#include <util/delay.h>

static void mostrar(uint8_t n) {
    PORTB = (PORTB & 0xF0) | n;                          // PB3..PB0 = el código
    uint16_t mv = (uint16_t)((5000UL * n + 8) / 16);     // esperado con Vcc = 5,000 V
    printf("codigo %2u: %u mV\n", n, mv);
}

int main(void) {
    uart_iniciar();
    DDRB |= 0x0F;
    PORTD |= _BV(PD2);              // pull-up del pulsador
    uint8_t n = 0;
    mostrar(n);
    for (;;) {
        if (!(PIND & _BV(PD2))) {
            _delay_ms(20);          // antirrebote (capítulo 12)
            if (!(PIND & _BV(PD2))) {
                n = (n + 1) & 0x0F;
                mostrar(n);
                while (!(PIND & _BV(PD2))) {}   // espera a que lo sueltes
            }
        }
    }
}
```

Con tres pulsaciones simuladas imprime:

```text
codigo  0: 0 mV
codigo  1: 313 mV
codigo  2: 625 mV
codigo  3: 938 mV
```

Recorre los 16 códigos. El peor caso con resistencias del 1 % (las 256 combinaciones de extremos) da estos márgenes, más la precisión de tu multímetro:

```python
from itertools import product

def margen_4bits(codigo, tol=0.01, R=10e3):
    vs = []
    for f in product((1 - tol, 1 + tol), repeat=8):
        serie = [R * x for x in f[:3]]
        ramas = [2 * R * x for x in f[3:7]]
        vs.append(r2r(codigo, 4, serie, ramas, 2 * R * f[7]))
    return round(min(vs), 3), round(max(vs), 3)

print(margen_4bits(1))  # => (0.303, 0.322)
print(margen_4bits(8))  # => (2.475, 2.525)
print(margen_4bits(15))  # => (4.678, 4.697)
```

Cada escalón, unos 312 mV; el de 7 a 8 es el delicado.

## Avería

Un compañero ha montado la escalera y dice que «sube a saltos». Estas son sus lecturas (calculadas con `r2r` para el fallo que tiene, con Vcc = 5 V):

| Código | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Vout (V) | 0,000 | 0,227 | 0,455 | 0,682 | 1,818 | 2,045 | 2,273 | 2,500 | 2,273 | 2,500 | 2,727 | 2,955 | 4,091 | 4,318 | 4,545 | 4,773 |

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Los códigos de un bit aíslan cada peso: 1 → 0,227 V, 2 → 0,455 V, 4 → 1,818 V, 8 → 2,273 V, frente a 0,3125, 0,625, 1,25 y 2,5 V. El bit 2 pesa demasiado y los demás se quedan cortos: su rama tiene **menos** resistencia de la debida, mete más corriente y carga a los nudos vecinos. Por eso de 7 a 8 la tensión **baja**.

`r2r` con la rama del bit 2 a 10 kΩ da exactamente estas lecturas: faltaba la segunda resistencia de 10 kΩ en serie (o hay una de 10 kΩ, marrón-negro-naranja, en vez de 20 kΩ, rojo-negro-naranja). El método vale para cualquier escalera: códigos de un bit, el peso que no es la mitad del siguiente, y el óhmetro (sin alimentación) en ese nudo.
</details>

## Resumen

- Sin DAC, las salidas analógicas se hacen con **PWM filtrado**, una **escalera R-2R** o un DAC externo.
- PWM filtrado: rizado `Vcc·D·(1 − D)/(f·τ)`, asentamiento de unos 6τ para 8 bits; la salida tiene la impedancia de R y la referencia es Vcc.
- La R-2R usa dos valores y responde al instante; su precisión la ponen las resistencias (con el 1 %, 8 bits pueden no ser monótonos).
- Una forma de onda se genera con una **tabla en flash** y un **acumulador de fase**: `f = incremento · f_muestreo / 65 536`.
- El **comparador** enfrenta AIN0 (PD6) o el *bandgap* (1,0–1,2 V) con AIN1 (PD7) o un canal del ADC; avisa por interrupción o por la captura del temporizador 1. Offset de hasta 40 mV. El banco de pruebas no conecta tensiones a sus entradas.
- La **histéresis** evita que el ruido haga temblar una decisión: en software, dos estados; en hardware, realimentación positiva.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Quieres una consigna de 10 bits con el temporizador 1 en PWM rápido de 10 bits y el rizado por debajo de medio LSB en el peor caso. ¿Qué τ necesitas y cuánto tarda en asentarse?</summary>

El PWM de 10 bits va a 15 625 Hz y medio LSB son 5/1024/2 ≈ 2,44 mV. Con D = 0,5: `5 · 0,25 / (15 625 · τ) ≤ 0,00244`, τ ≥ 32,8 ms (33 kΩ y 1 µF). El asentamiento es `τ·ln(2¹¹) ≈ 7,6τ`, unos 250 ms: con un RC simple, cada bit más sale muy caro en rapidez.
</details>

<details class="ej" markdown="1">
<summary>2. Cambia el generador de senoide para que dé un la de 440 Hz. ¿Qué incremento usas, qué frecuencia sale de verdad y cuántas muestras tardará en dar 10 vueltas?</summary>

`440 · 65 536 / 62 500 = 461,4`, redondeado a 461; sale `461 · 62 500 / 65 536 = 439,6 Hz`. La décima vuelta llega cuando la fase acumulada pasa de 655 360: `⌈655 360 / 461⌉ = 1422` muestras. Con `INCREMENTO 461u`, el simulador imprime 1422 muestras y 439 Hz (división entera). Para afinar, un acumulador de 24 o 32 bits divide el error de redondeo por 256 o por 65 536.
</details>

<details class="ej" markdown="1">
<summary>3. Un detector de batería baja hecho con el comparador y el bandgap apaga el equipo con pilas nuevas en unas placas y no en otras. El divisor está calculado para que la entrada valga 1,1 V justo con la tensión de corte. ¿Qué ha pasado?</summary>

El *bandgap* no vale 1,1 V: la tabla 29-11 lo da entre 1,0 y 1,2 V, un ±9 %, distinto en cada chip. El corte real cae en cualquier punto de esa banda (más el offset y las resistencias); con un *bandgap* de 1,2 V, unas pilas aún buenas ya lo disparan. Arreglos: dar margen (que el peor caso, 1,2 V, no corte con pilas buenas) o calibrar cada placa midiendo el *bandgap* con el ADC (es un canal del multiplexor, capítulo 16) con una alimentación conocida y guardándolo en la EEPROM. La referencia interna es estable, pero no exacta.
</details>
