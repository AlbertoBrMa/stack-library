# El ADC

El mundo no es digital: el NTC y la LDR del proyecto 12 de *Circuitos*, en un divisor, dan una tensión que sube y baja con el calor y la luz. Para que el firmware decida algo, hay que convertirla en un número. Lo hace el **convertidor analógico-digital** (ADC), y el ATmega328P trae uno de 10 bits con un multiplexor de ocho entradas (seis en la cápsula DIP de un Uno).

Verás cómo convierte por dentro, qué resolución y precisión esperar, por qué pide fuentes de 10 kΩ o menos, qué es el *aliasing*, cómo ganar bits promediando y cómo pasar el NTC a grados en punto fijo. El `uart.h` del capítulo 10:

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

## Aproximaciones sucesivas: una búsqueda binaria

El ADC del ATmega328P es de **aproximaciones sucesivas** (SAR; hoja de datos, sección 24.2). Tiene un **muestreo y retención** (*sample and hold*), un condensador que se carga a la entrada y luego se desconecta para que no cambie; un **DAC** de 10 bits que genera una tensión de prueba, y un **comparador**. Con eso hace una búsqueda binaria: prueba el bit más alto (la mitad de la referencia), lo deja a 1 si la entrada es mayor, y sigue con el siguiente, un bit por ciclo del reloj del ADC.

```python
def sar(v, vref=5.0, bits=10):
    """Aproximaciones sucesivas: prueba cada bit, del más alto al más bajo."""
    codigo, pasos = 0, []
    for bit in reversed(range(bits)):
        prueba = codigo | (1 << bit)
        if v >= prueba * vref / 2**bits:      # el comparador: ¿supera la entrada al DAC?
            codigo = prueba
        pasos.append(codigo)
    return codigo, pasos

codigo, pasos = sar(1.234)
print(codigo)  # => 252
print(pasos[:4])  # => [0, 0, 128, 192]
```

Con 1,234 V: 2,5 V (bit 9) es demasiado, 1,25 V (bit 8) también, 0,625 V (bit 7) no, y así hasta 252, la fórmula de la sección 24.7, `ADC = Vin · 1024 / Vref`, truncada. El 1023 es la referencia **menos un escalón**. La entrada tiene que estar retenida: si cambiara durante la búsqueda, cada bit se decidiría con una tensión distinta.

## Resolución y referencia

Cada escalón (un **LSB**, *least significant bit*) vale `Vref/1024`:

```python
print(f"{5 / 1024 * 1000:.3f} mV, {1.1 / 1024 * 1000:.3f} mV")  # => 4.883 mV, 1.074 mV
```

Con 5 V, 4,9 mV por escalón; con la referencia interna de 1,1 V, 1,07 mV. La referencia se elige con los bits `REFS1:0` de `ADMUX` (tabla 24-3): `00` el pin **AREF** (una tensión externa), `01` **AVCC** (la alimentación analógica, con un condensador en AREF) y `11` la **interna de 1,1 V**. Cada una tiene su pega:

- **AVCC** da todo el rango, pero es la alimentación: si el USB da 4,75 V, todo cambia un 5 %. A un divisor alimentado por la misma tensión (NTC, LDR, potenciómetro) no le afecta: entrada y referencia se mueven juntas y la lectura es una **proporción** (medida *ratiométrica*).
- **La interna de 1,1 V** no depende de la alimentación, pero va de **1,0 a 1,2 V** de un chip a otro (tabla 29-15): estable, no precisa; se calibra una vez.
- **AREF** externa, de un chip de referencia, es la buena para medir. Con tensión en AREF no selecciones las otras dos: la cortocircuitarías (sección 24.5.2).

La hoja de datos avisa de que la primera conversión tras cambiar de referencia puede salir mal y conviene descartarla (sección 24.5.2).

## Leer el ADC

Tres registros: `ADMUX` (referencia y canal, con `MUX3:0` según la tabla 24-4: 0 a 7 los pines, 8 el sensor de temperatura, 14 la referencia de 1,1 V, 15 masa), `ADCSRA` (encender con `ADEN`, empezar con `ADSC`, el preescalador con `ADPS2:0`) y el resultado en `ADCL`/`ADCH`, que hay que leer en ese orden para que no se mezclen dos conversiones (sección 24.2); la macro `ADC` de avr-libc lo hace bien.

El reloj del ADC tiene que estar entre **50 y 200 kHz** para tener los 10 bits (sección 24.4): a 16 MHz, el único preescalador que cae dentro es 128 (tabla 24-5), que da 125 kHz. Una conversión dura **13 ciclos** de ese reloj, 104 µs, y la primera tras encenderlo, **25** (tabla 24-1): unas 9600 conversiones por segundo como máximo.

Un truco útil sale del canal 14: si mides la referencia interna con AVCC como referencia, puedes despejar AVCC. Este programa simula una placa alimentada a 4,6 V (un USB flojo, con la directiva `// avcc:`) que lee 1,234 V en ADC0 (PC0, A0 en Arduino):

```avr
// adc: ADC0 = 1,234 V
// avcc: 4,6 V
#include "uart.h"
#include <util/delay.h>

static uint16_t adc_leer(uint8_t mux) {
    ADMUX = _BV(REFS0) | mux;                // referencia AVCC; canal (tabla 24-4)
    ADCSRA |= _BV(ADSC);                     // empieza
    while (ADCSRA & _BV(ADSC)) {}            // ADSC vuelve a 0 al terminar
    return ADC;                              // ADCL y luego ADCH, en ese orden
}

int main(void) {
    uart_iniciar();
    ADCSRA = _BV(ADEN) | _BV(ADPS2) | _BV(ADPS1) | _BV(ADPS0);   // 16 MHz/128 = 125 kHz
    adc_leer(0);                             // la primera conversión, se descarta
    uint16_t c = adc_leer(0);
    printf("ADC0: %u\n", c);  // => ADC0: 274
    adc_leer(14);                            // canal 14: la referencia de 1,1 V
    _delay_ms(1);                            // que se estabilice
    uint16_t vbg = adc_leer(14);
    uint16_t vcc = 1100UL * 1024 / vbg;      // AVCC en mV, despejada
    printf("1,1 V se leen como %u: AVCC = %u mV\n", vbg, vcc);  // => 1,1 V se leen como 244: AVCC = 4616 mV
    printf("ADC0 = %lu mV\n", (uint32_t)c * vcc / 1024);  // => ADC0 = 1235 mV
}
```

Suponiendo 5 V habrías calculado 274 · 5000/1024 = 1337 mV, un 8 % de error; con AVCC medida, 1235 mV. Así mide un circuito con pilas cuánto le queda, sin gastar un pin, con la imprecisión de la referencia interna (±9 % sin calibrar).

!!! nota "Lo que el simulador hace distinto"
    El ADC de simavr (commit 56ceb63) es ideal, y en mis pruebas escala con 1023 en vez de 1024 (2,5 V dan 511, no 512), no respeta los tiempos de la tabla 24-1 y lee 0 en el sensor de temperatura (canal 8). No tiene ruido ni impedancia de fuente. Los tiempos salen de la hoja de datos; lo analógico, de ngspice.

## La impedancia de la fuente

La sección 24.6.1 pide fuentes de unos **10 kΩ o menos**. La figura 24-8 da la razón: el condensador de muestreo, de **14 pF**, se conecta a la entrada a través de 1 a 100 kΩ internos y tiene 1,5 ciclos de ADC (12 µs a 125 kHz) para cargarse (tabla 24-1). Es el RC del capítulo 14 de *Circuitos*: si τ no es mucho menor que 12 µs, la lectura se queda a medio camino de lo que tenía antes, **el canal anterior**.

El peor caso es pasar de un canal a 0 V a otro a 5 V. Con la resistencia interna en su máximo de 100 kΩ, para cuatro fuentes distintas, el error en escalones al final de los 12 µs:

```spice
Muestreo del ADC: 14 pF a traves de la fuente y 100 k del multiplexor
* Cuatro copias: fuente de 10 k, 100 k, 1 M, y 1 M con 100 nF en el pin.
* El condensador de muestreo parte de 0 V (el canal anterior estaba a masa).
V1 in 0 5
Rs1 in p1 10k
Rm1 p1 c1 100k
C1 c1 0 14p IC=0
Rs2 in p2 100k
Rm2 p2 c2 100k
C2 c2 0 14p IC=0
Rs3 in p3 1meg
Rm3 p3 c3 100k
C3 c3 0 14p IC=0
Rs4 in p4 1meg
Cx4 p4 0 100n IC=5
Rm4 p4 c4 100k
C4 c4 0 14p IC=0
.control
tran 10n 12u uic
meas tran v10k FIND v(c1) AT=12u
meas tran v100k FIND v(c2) AT=12u
meas tran v1m FIND v(c3) AT=12u
meas tran vcx FIND v(c4) AT=12u
let lsb = 5/1024
let e10k = (5 - v10k)/lsb
let e100k = (5 - v100k)/lsb
let e1m = (5 - v1m)/lsb
let ecx = (5 - vcx)/lsb
print e10k  $ => 0,423 ±2 %
print e100k  $ => 14,1 ±2 %
print e1m  $ => 470 ±2 %
print ecx  $ => 0,337 ±2 %
.endc
.end
```

Con 10 kΩ, 0,42 LSB, menos de medio escalón: de ahí la cifra. Con 100 kΩ, 14 LSB; con 1 MΩ, casi nada cargado. El remedio para fuentes lentas de alta impedancia es la cuarta copia: un **condensador de 100 nF en el pin** que hace de depósito (0,34 LSB), aunque se recarga con τ = 1 MΩ · 100 nF = 0,1 s: vale para un NTC, no para una señal rápida.

Tus divisores están bien: el del NTC, con 10 kΩ y 10 kΩ, se ve desde el pin como su Thévenin (capítulo 10 de *Circuitos*), 5 kΩ a 25 °C; el de la LDR con 2,2 kΩ, menos de 2,2 kΩ siempre.

## Muestreo y aliasing

Un ADC toma **muestras** a intervalos. Según el teorema de Nyquist-Shannon, hay que muestrear a más del doble de la frecuencia más alta de la señal; si no, aparece información falsa. Una senoide de 1050 Hz muestreada a 1000 Hz da las mismas muestras que una de 50 Hz:

```python
import math
fs = 1000
m1050 = [math.sin(2 * math.pi * 1050 * n / fs) for n in range(20)]
m50 = [math.sin(2 * math.pi * 50 * n / fs) for n in range(20)]
print(max(abs(a - b) for a, b in zip(m1050, m50)) < 1e-9)  # => True
```

Es el ***aliasing***: una frecuencia alta se disfraza de baja y nada posterior las distingue (las ruedas que giran hacia atrás en un vídeo). Por eso la hoja de datos pide filtrar **antes** del ADC lo que pase de la mitad de la frecuencia de muestreo (sección 24.6.1). Una LDR bajo una lámpara de 100 Hz leída 60 veces por segundo da una oscilación de 40 Hz que no existe. El muestreo a fondo, en el libro previsto *Señales y control*.

## Ruido, promediado y sobremuestreo

En la placa, dos lecturas seguidas rara vez coinciden: ruido de la alimentación, del USB, de la CPU. Promediar `n` lecturas lo reduce en √n, y si el ruido es de al menos un escalón, **promediar da resolución** bajo el escalón: 4ⁿ lecturas ganan `n` bits. Con 2,5013 V, entre los códigos 512 (2,5000 V) y 513:

```python
import random
azar = random.Random(1)
lsb = 5 / 1024
v = 2.5013
def muestra(ruido_lsb):
    return int((v + azar.gauss(0, ruido_lsb * lsb)) / lsb)
def estimar(n, ruido_lsb):
    return (sum(muestra(ruido_lsb) for _ in range(n)) / n + 0.5) * lsb
for n in (1, 16, 64):
    errores = [abs(estimar(n, 1.0) - v) for _ in range(200)]
    print(n, f"{sum(errores) / len(errores) * 1000:.2f} mV")
print(f"{abs(estimar(64, 0.0) - v) * 1000:.2f} mV")  # => 1.14 mV
```

```text
1 3.90 mV
16 0.97 mV
64 0.53 mV
```

Con un escalón de ruido, una lectura suelta yerra 3,9 mV de media; promediando 64, 0,5 mV, menos que un escalón. Sin ruido (última línea), 64 lecturas son el mismo código y el error se queda en 1,1 mV. Ese ruido útil se llama *dithering*; por lo mismo, en el simulador, sin ruido, sobremuestrear no gana nada. El precio: 64 conversiones son 6,7 ms.

## Offset, ganancia y la precisión real

Diez bits de resolución no son diez de precisión. La sección 24.6.3 define los errores y la tabla 29-15 da valores típicos (referencia y alimentación de 4 V, reloj de 200 kHz): **offset** de 2 LSB, **ganancia** de 2 LSB, INL de 0,5 y DNL de 0,25, y una **precisión absoluta** de 2 LSB, unos ±10 mV con 5 V. Son típicos, no máximos garantizados. Offset y ganancia se corrigen con dos puntos, como la calibración del proyecto 12 de *Circuitos*. Para un termostato sobra; para un instrumento, un ADC externo (capítulos 21 y 22).

## De la lectura a grados

El divisor del NTC es el del proyecto 12 de *Circuitos* (NTC de 10 kΩ y B = 3977 K arriba, 10 kΩ abajo), a 5 V y ratiométrico. Pasar a grados pide el logaritmo de la ecuación beta, y `log()` en coma flotante es caro en el AVR (capítulo 11). Lo clásico: una **tabla** de lecturas calculada en el PC y una **interpolación** en punto fijo, en décimas de grado:

```python
def r_ntc(t, r25=10e3, b=3977):
    """Ecuación beta (Circuitos, proyecto 12): resistencia a t grados Celsius."""
    return r25 * math.exp(b * (1 / (t + 273.15) - 1 / 298.15))

def codigo(t, rf=10e3):
    """Lectura del ADC (referencia AVCC) con el NTC arriba y rf abajo."""
    return 1024 * rf / (rf + r_ntc(t))

print([round(codigo(t)) for t in range(-10, 61, 10)])  # => [149, 233, 338, 454, 568, 670, 755, 822]
print(round(5 * 10e3 / (10e3 + r_ntc(37)), 4))  # => 3.1312
```

La segunda línea es la tensión del divisor a 37 °C, para usarla en la directiva:

```avr
// adc: ADC0 = 2,5 V; ADC0 = 3,1312 V @ 10 ms
#include "uart.h"
#include <avr/pgmspace.h>
#include <util/delay.h>

// Lecturas del ADC a -10, 0, 10... 60 °C, calculadas en Python con la ecuación beta
static const uint16_t tabla[8] PROGMEM = {149, 233, 338, 454, 568, 670, 755, 822};

static uint16_t adc_leer(uint8_t canal) {
    ADMUX = _BV(REFS0) | canal;
    ADCSRA |= _BV(ADSC);
    while (ADCSRA & _BV(ADSC)) {}
    return ADC;
}

// Décimas de grado, interpolando entre los dos puntos de la tabla que rodean la lectura
static int16_t decimas(uint16_t c) {
    if (c < pgm_read_word(&tabla[0]) || c >= pgm_read_word(&tabla[7])) return INT16_MIN;
    uint8_t i = 0;
    while (c >= pgm_read_word(&tabla[i + 1])) i++;
    uint16_t a = pgm_read_word(&tabla[i]), b = pgm_read_word(&tabla[i + 1]);
    return -100 + 100 * i + (int16_t)(100UL * (c - a) / (b - a));
}

static void informar(void) {
    uint16_t c = adc_leer(0);
    int16_t t = decimas(c);
    printf("ADC %u: %d,%d C\n", c, t / 10, t % 10);
}

int main(void) {
    uart_iniciar();
    ADCSRA = _BV(ADEN) | _BV(ADPS2) | _BV(ADPS1) | _BV(ADPS0);
    adc_leer(0);                              // primera conversión, descartada
    informar();  // => ADC 511: 25,0 C
    _delay_ms(10);
    informar();  // => ADC 640: 37,0 C
}
```

La tabla ocupa 16 bytes de flash (`PROGMEM`, capítulo 11). Interpolar en recta entre puntos a 10 °C da errores de décimas (en el chip, con su escala de 1024, el código sería 641 y saldría 37,1 °C), mucho menos que el ±5 % del NTC. `INT16_MIN` marca «fuera de la tabla»: un NTC desconectado da 0 y uno en cortocircuito, 1023, y eso es un fallo del sensor, no −10 o 60 °C (capítulo 18). El `%d,%d` solo vale para temperaturas positivas.

## En la mesa

Monta los dos divisores del proyecto 12 de *Circuitos* a 5 V: el NTC arriba y 10 kΩ abajo hacia PC0 (A0), y la LDR arriba y 2,2 kΩ abajo hacia PC1 (A1). Con referencia AVCC, la hoja de datos pide un condensador entre AREF y masa (tabla 24-3): mira el esquema de tu placa y, si no lo lleva, pon 100 nF. Graba un programa que lea los dos canales cada segundo, promedie 16 lecturas de cada uno y lo imprima. Los valores esperados con los componentes nominales, de la ecuación beta y de la ley de la LDR del proyecto 12:

```python
def r_ldr(lux, r10=12.6e3, gamma=0.7):
    return r10 * (lux / 10) ** -gamma
print([int(codigo(t)) for t in (20, 25, 30)])  # => [454, 512, 568]
print([int(1024 * 2.2e3 / (2.2e3 + r_ldr(lux))) for lux in (10, 100, 1000)])  # => [152, 477, 833]
```

El NTC debe dar unas 454, 512 y 568 cuentas a 20, 25 y 30 °C (un par de grados fuera hasta que calibres, por el ±5 % de los componentes), y subir unas decenas al cogerlo con los dedos. La LDR, unas 152, 477 y 833 a 10, 100 y 1000 lux, con márgenes muy anchos (de 8 a 20 kΩ a 10 lux según el ejemplar). Mira cuánto saltan las lecturas sueltas: con USB, uno o dos escalones es normal.

## Avería

Lees ADC0 (el NTC) y ADC1 (la LDR) una detrás de otra. Con la LDR tapada, el NTC lee bien; con la LDR iluminada, el NTC «se calienta» varios grados. Has cambiado la resistencia fija del NTC por una de 100 kΩ, para que consuma menos, y el NTC por uno de 100 kΩ.

<details class="ej" markdown="1">
<summary>¿Por qué la luz cambia la temperatura?</summary>

Con NTC y resistencia de 100 kΩ, el divisor se ve desde el pin como 50 kΩ a 25 °C, cinco veces más de lo que pide la hoja de datos. El condensador de muestreo llega a ADC0 con la tensión que dejó la lectura anterior, la de la LDR, y en 12 µs no le da tiempo a llegar a la del NTC: con la LDR iluminada (más tensión), la lectura del NTC sale más alta, es decir, más caliente. La simulación de arriba da 14 escalones de error con 100 kΩ; aquí, unos cuantos, que en esa zona del NTC son varios grados. Arreglos, de mejor a peor: un condensador de 100 nF de A0 a masa (el NTC cambia despacio, así que no estorba); volver a 10 kΩ; o leer dos veces el canal tras cambiarlo y quedarse con la segunda (la primera hace de carga del condensador). Bajar el reloj del ADC alarga el muestreo, pero a 16 MHz ya estás en el preescalador máximo.
</details>

## Resumen

- El ADC de **aproximaciones sucesivas** retiene la entrada en un condensador de 14 pF y hace una búsqueda binaria de 10 pasos con un DAC y un comparador: `ADC = Vin·1024/Vref`, de 0 a 1023.
- Un LSB son 4,9 mV con 5 V y 1,07 mV con la referencia de 1,1 V, que varía entre 1,0 y 1,2 V de un chip a otro. Con AVCC, los divisores son ratiométricos y no les afecta Vcc; el canal 14 permite medir Vcc.
- Reloj del ADC de 50 a 200 kHz (preescalador 128 a 16 MHz): 13 ciclos por conversión, 104 µs; 25 la primera.
- Fuentes de **10 kΩ o menos**, o un condensador en el pin; si no, cada canal arrastra parte del anterior.
- Muestrea a más del doble de la frecuencia más alta o filtra antes: el *aliasing* no se arregla después.
- Promediar reduce el ruido; con al menos un escalón de ruido, 4ⁿ muestras ganan `n` bits.
- Precisión típica de unos 2 LSB (offset y ganancia se calibran con dos puntos). Para convertir, mejor una tabla calculada en el PC e interpolación en punto fijo que `log()` en coma flotante.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Con la referencia interna, un pin lee 800 cuentas. ¿Qué tensión es, y entre qué valores puede estar realmente si no has calibrado la referencia?</summary>

`V = 800 · 1,1/1024 = 0,859 V` con la referencia nominal. Pero la tabla 29-15 da la referencia entre 1,0 y 1,2 V, así que la tensión real puede estar entre `800 · 1,0/1024 = 0,781 V` y `800 · 1,2/1024 = 0,938 V`: ±9 %, mucho más que el error de cuantificación (1 mV). Por eso la referencia interna se calibra: midiendo una vez una tensión conocida con el multímetro y guardando el valor real de la referencia en la EEPROM (capítulo 26).
</details>

<details class="ej" markdown="1">
<summary>2. Quieres leer un potenciómetro de 100 kΩ conectado entre 5 V y masa, con el cursor al pin. ¿Cumple la recomendación de 10 kΩ? ¿Qué haces?</summary>

La resistencia de Thévenin vista desde el cursor es `R1 ∥ R2`, donde R1 y R2 son los dos tramos del potenciómetro; es máxima en el centro, con `50 k ∥ 50 k = 25 kΩ`, y casi cero en los extremos. 25 kΩ supera los 10 kΩ, y si lees otros canales entre medias, el de este arrastrará parte del anterior. Como un potenciómetro se mueve despacio (comparado con 12 µs), la solución es un condensador de 100 nF del cursor a masa: τ = 25 kΩ · 100 nF = 2,5 ms, invisible para la mano. O un potenciómetro de 10 kΩ, que consume 0,5 mA en vez de 50 µA.
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero lee la corriente de un motor con un sensor que da una tensión proporcional, una vez cada 10 ms, y le salen lecturas que oscilan lentamente, unas cinco veces por segundo, aunque el motor va a velocidad constante. El motor se gobierna con PWM a 105 Hz. ¿Qué pasa?</summary>

*Aliasing*. La corriente del motor tiene un rizado a la frecuencia del PWM, 105 Hz. Muestreando a 100 Hz (cada 10 ms), por debajo del doble de 105, esa componente aparece disfrazada de `105 − 100 = 5 Hz`, como el ejemplo de 1050 Hz y 50 Hz de este capítulo. No es una oscilación real del motor. Soluciones: filtrar la señal con un RC antes del pin para quitar los 105 Hz (o, mejor, subir el PWM a 20 kHz, capítulo 14, y filtrar); sincronizar la lectura con el PWM (disparando el ADC desde el temporizador, con `ADATE` y `ADTS`, para medir siempre en el mismo punto del periodo); o tomar muchas muestras repartidas en un periodo del PWM y promediarlas.
</details>
