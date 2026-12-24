# Proyecto de mesa: termostato con histéresis

Un termostato es el ejemplo perfecto de firmware pequeño y completo: lee un sensor analógico, lo convierte a unidades, decide con memoria de lo que pasó antes y gobierna una carga, y tiene que seguir haciéndolo bien cuando el sensor se suelta o el programa se cuelga. Vas a construir uno que enciende un ventilador de 5 V cuando la temperatura supera la consigna y lo apaga cuando baja, sin que tiemble en el umbral.

Junta casi todo lo de las partes II y III: el NTC y su divisor (proyecto 12 de *Circuitos*), el ADC (capítulo 16), la máquina de estados (capítulo 5), la histéresis (capítulo 17), el GPIO y los pulsadores (capítulo 12) y el MOSFET con su diodo (capítulos 26 y 27 de *Circuitos*, y el proyecto 15 de este libro). Repásalos antes de empezar.

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA: el objetivo es que el razonamiento sea tuyo. Primero piensa cada etapa con papel y las hojas de datos; usa las pistas plegadas solo si te atascas, y la solución, al final, para comparar. Seguridad: todo va a 5 V del USB. La carga es un ventilador de 5 V o un LED de potencia, **nunca** algo de 230 V; el ventilador es una carga inductiva y lleva su diodo de libre circulación. No calientes el NTC con llama: con los dedos, una taza de agua tibia dentro de una bolsa o un secador a distancia basta.

## Lo que necesitas

- La placa con ATmega328P, su cable USB y la placa de prototipos.
- **Un NTC de 10 kΩ**: las cuentas usan el del proyecto 12 de *Circuitos* (R25 = 10 kΩ ± 5 %, B = 3977 K ± 0,75 %). Si el tuyo es otro, rehaz la tabla con sus datos.
- Una resistencia de 10 kΩ al 1 % y un condensador cerámico de 100 nF (filtro en la entrada del ADC).
- El ventilador de 5 V del capítulo 15 (o un LED de potencia con su resistencia), un MOSFET de canal N de nivel lógico, un diodo 1N4148 o 1N5819 para el ventilador y una resistencia de 100 Ω para la puerta (y otra de 100 kΩ de puerta a masa).
- Dos pulsadores (subir y bajar la consigna) y un LED con 330 Ω (opcional: el de la placa, en PB5, ya sirve).
- El multímetro y un termómetro de referencia (uno de cocina vale).

## El circuito

![Esquema eléctrico del termostato. A la izquierda, el divisor: el NTC de 10 kΩ va de +5 V al nudo de PC0 / ADC0 (A0), y de ese nudo a masa van, en paralelo, la resistencia de 10 kΩ al 1 % y el condensador de 100 nF. Abajo, PD2 (D2) y PD3 (D3) van a masa cada uno a través de un pulsador, el de subir y el de bajar la consigna, con los pull-ups internos. A la derecha, PB1 (D9) llega a la puerta de un MOSFET de canal N de nivel lógico a través de una resistencia de 100 Ω; entre la puerta y masa hay otra de 100 kΩ. La fuente del MOSFET va a masa y el drenador, al ventilador de 5 V, cuyo otro extremo va a +5 V. En paralelo con el ventilador, el diodo (1N4148 o 1N5819), con el cátodo hacia +5 V.](figures/18-thermostat-circuit.svg "El circuito del termostato: sensor, carga y pulsadores")

El NTC va **arriba**, como en *Circuitos*: la tensión de ADC0 sube con la temperatura. El divisor se alimenta de los mismos 5 V que AVCC, la referencia del ADC: la lectura es **ratiométrica**, `ADC = 1024·Rf/(Rf + R_NTC)`, y no depende de lo que valgan exactamente los 5 V del USB. El condensador de 100 nF da al condensador de muestreo del ADC una fuente de baja impedancia (capítulo 16). El diodo va en paralelo con el ventilador, con el cátodo hacia +5 V.

## Las medidas esperadas

La tensión en ADC0 sale del divisor y la ecuación beta. Los márgenes combinan los extremos de las tolerancias del NTC (R25 y B) y de la resistencia fija:

```python
import math
from itertools import product

T25 = 298.15

def r_ntc(t, r25=10e3, b=3977):
    return r25 * math.exp(b * (1 / (t + 273.15) - 1 / T25))

def v_adc(t, vcc=5.0, rf=10e3, **ntc):
    return vcc * rf / (rf + r_ntc(t, **ntc))

def con_margen(t):
    vs = [v_adc(t, r25=10e3 * a, b=3977 * b, rf=10e3 * c)
          for a, b, c in product((0.95, 1.05), (0.9925, 1.0075), (0.99, 1.01))]
    return round(v_adc(t), 3), round(min(vs), 3), round(max(vs), 3)

print(con_margen(20))  # => (2.217, 2.142, 2.295)
print(con_margen(25))  # => (2.5, 2.426, 2.577)
print(con_margen(28))  # => (2.666, 2.591, 2.743)
print(con_margen(30))  # => (2.774, 2.699, 2.851)
print(round(1024 * v_adc(25) / 5), round(1024 * v_adc(28) / 5))  # => 512 546
```

| Medida | Esperado | Margen | De dónde sale |
|---|---|---|---|
| ADC0 a 20 °C | 2,217 V | 2,142–2,295 V | Divisor y ecuación beta |
| ADC0 a 25 °C | 2,500 V (lectura 512) | 2,426–2,577 V | Ídem |
| ADC0 a 28 °C | 2,666 V (lectura 546) | 2,591–2,743 V | Ídem |
| ADC0 a 30 °C | 2,774 V | 2,699–2,851 V | Ídem |
| Temperatura que informa la UART | la del termómetro | ±1,5 °C sin calibrar | Tolerancias del NTC (~1 °C) e interpolación (0,23 °C) |
| Encendido con consigna 27,0 °C | 28,0 °C | — | Consigna + histéresis (firmware simulado) |
| Apagado con consigna 27,0 °C | 26,0 °C | — | Consigna − histéresis (firmware simulado) |
| ADC0 con el NTC suelto | 0 V, estado FALLO | — | La resistencia fija lleva la entrada a masa |
| Tensión en PB1 con la carga encendida | ≈ 5 V | > 4,2 V | Tabla 30-1: VOH con 20 mA; la puerta no consume en reposo |
| V_DS del MOSFET encendido | décimas de voltio o menos | — | Mídelo: si es mayor, el MOSFET no es de nivel lógico |

Un grado a 25 °C mueve unos 56 mV (de 2,500 a 2,556 V) y unas 11 cuentas del ADC: resolución de sobra. La tolerancia del ±5 % del NTC equivale a algo más de un grado (proyecto 12 de *Circuitos*); si quieres más, calibra contra el termómetro de referencia.

## Etapa 1: del ADC a grados, sin coma flotante

Lee ADC0 con la referencia AVCC e imprime la lectura cruda por la UART con el `uart.h` del capítulo 10:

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

Comprueba con el multímetro que la lectura es `1024·V/5` (con la tensión real de tu placa) y luego conviértela a **décimas de grado** en un `int16_t`. La ecuación beta necesita un logaritmo: con `float` y `log()` funciona, pero cuesta más de un kilobyte de flash y miles de ciclos (capítulo 11). La alternativa de casi todo el firmware real es una **tabla**: la lectura del ADC esperada cada pocos grados, calculada en el PC, e **interpolación lineal** entre puntos.

<details class="ej" markdown="1">
<summary>Pista: ¿cada cuántos grados un punto?</summary>

La curva del NTC es suave: entre dos puntos, la recta y la curva casi coinciden. Calcula en Python, para todas las lecturas posibles dentro del rango, la diferencia entre la temperatura exacta (despejando la ecuación beta) y la interpolada. Con un punto cada 5 °C entre −10 y 60 °C (15 puntos, 30 bytes de flash) el error máximo es de unas dos décimas: menos que la tolerancia del sensor. Haz la tabla creciente (el NTC va arriba, así que la lectura sube con la temperatura) para buscar el tramo con un simple recorrido.
</details>

<details class="ej" markdown="1">
<summary>Pista: la cuenta en enteros</summary>

Entre los puntos `(a0, T0)` y `(a1, T0 + 5 °C)`, la temperatura en décimas es `10·T0 + 50·(adc − a0)/(a1 − a0)`. Multiplica **antes** de dividir, o la división entera se comerá la parte fraccionaria. Comprueba que el producto cabe: `50 · 60 = 3000`, sin problema en 16 bits. Y decide qué devuelves fuera de la tabla: ahí está la detección de fallos de la etapa 3.
</details>

## Etapa 2: filtrar la lectura

Una lectura cada 100 ms con el ADC baila una o dos cuentas por el ruido (capítulo 16), y un grado son unas 11 cuentas: el ruido ronda las dos décimas. Promedia las últimas 8 lecturas con una **media móvil**.

<details class="ej" markdown="1">
<summary>Pista: la media móvil barata</summary>

No sumes 8 valores en cada muestra: guarda la suma y, al entrar una lectura nueva, resta la que sale y suma la que entra, en un búfer circular de 8 posiciones. Con 8 (potencia de dos), dividir es desplazar 3 bits. La suma máxima, `8 · 1023 = 8184`, cabe en un `uint16_t`. El precio es un retraso: la media tarda 8 muestras (0,8 s) en llegar a un valor nuevo, irrelevante frente a la inercia térmica del NTC (unos 15 s en aire, según su hoja de datos) y de la habitación.
</details>

<details class="ej" markdown="1">
<summary>Pista: el arranque</summary>

Si el búfer empieza a cero, la primera temperatura sale disparatada (la media de una lectura y siete ceros) y el termostato decide con ella. Llénalo entero con la primera lectura buena. Lo mismo cuando el sensor vuelva tras un fallo.
</details>

## Etapa 3: la máquina de estados con histéresis

Con un solo umbral, el ventilador arranca y para cada vez que el ruido cruza la consigna (capítulo 17). Usa **dos**: encender a consigna + 1,0 °C y apagar a consigna − 1,0 °C. Dibuja el diagrama de estados antes de escribir nada: `APAGADO`, `ENCENDIDO` y un tercero, `FALLO`, para cuando la lectura no tiene sentido.

<details class="ej" markdown="1">
<summary>Pista: qué es un fallo de sensor</summary>

Con el NTC suelto, la resistencia fija lleva ADC0 a masa: lectura 0. Con el NTC en cortocircuito (o el cable de ADC0 tocando 5 V): 1023. Ninguna de las dos es una temperatura. Cualquier lectura fuera de la tabla (por debajo de −10 °C o por encima de 60 °C en una habitación) se trata como fallo: la conversión devuelve un valor especial (`INT16_MIN`) que nunca puede ser una temperatura real, y la máquina pasa a `FALLO`.
</details>

<details class="ej" markdown="1">
<summary>Pista: el estado seguro</summary>

¿Qué hace la carga en `FALLO`? Depende de qué es peor. Si controlas un **ventilador** que enfría algo, lo seguro es dejarlo encendido: gasta un poco, pero no deja que nada se caliente. Si controlaras un **calefactor**, lo seguro sería apagarlo. Escríbelo en el código y en un comentario: es una decisión de diseño, no un detalle. Y separa la lógica (conversión y máquina de estados) del hardware en su propio `.c`: así se prueba con valores inventados sin esperar a que cambie la temperatura (el capítulo 24 hace de esto un método).
</details>

## Etapa 4: consigna y carga

Conecta el MOSFET a PB1 (D9) y el LED a PB5 (D13), y los pulsadores a PD2 y PD3 con el *pull-up* interno. Cada pulsación sube o baja la consigna medio grado, entre 15 y 35 °C. Informa por la UART cada segundo y en cada cambio de estado o de consigna.

<details class="ej" markdown="1">
<summary>Pista: el antirrebote gratis</summary>

Si el bucle principal se ejecuta cada 100 ms, no hace falta un antirrebote aparte: mira el pin una vez por vuelta y cuenta una pulsación cuando antes estaba alto y ahora está bajo (un flanco de bajada). Los rebotes duran unos milisegundos (capítulo 14 de *Circuitos*): como mucho, una muestra cae en mitad del rebote y la pulsación se cuenta una vuelta más tarde, pero solo una vez.
</details>

<details class="ej" markdown="1">
<summary>Pista: el MOSFET y el diodo</summary>

La resistencia de 100 Ω limita el pico de corriente que carga la puerta al conmutar; la de 100 kΩ a masa mantiene el MOSFET apagado mientras el pin está en alta impedancia, desde el reset hasta que el firmware configura DDRB. Sin ella, el ventilador puede dar un arranque breve al encender la placa. El diodo recoge la corriente de la bobina del motor al cortar (capítulo 27 de *Circuitos*).
</details>

## Etapa 5: el watchdog

Un termostato que se cuelga con el ventilador apagado es peligroso. El ***watchdog*** (sección 11.8 de la hoja de datos; el capítulo 26 lo trata a fondo) es un temporizador con su propio oscilador de 128 kHz que reinicia el chip si el firmware no lo «alimenta» con `wdt_reset()` antes de que venza su plazo, entre 16 ms y 8 s (tabla 11-2). La causa del último reinicio queda en el registro **MCUSR**: el bit WDRF dice «fue el *watchdog*».

Hay una trampa documentada: tras un reinicio por *watchdog*, el bit WDRF **fuerza** WDE a 1 (sección 11.9.2), así que el *watchdog* sigue activo con el plazo mínimo. Si el arranque no borra MCUSR y apaga el *watchdog* lo primero, el chip se reinicia en bucle antes de llegar a configurarlo. Este programa se cuelga a propósito esperando un byte por la UART que nunca llega:

```avr
#include "uart.h"
#include <avr/wdt.h>

int main(void) {
    uint8_t causa = MCUSR;
    MCUSR = 0;                       // primero borrar WDRF...
    wdt_disable();                   // ...y solo entonces se puede apagar
    uart_iniciar();
    if (!(causa & _BV(WDRF))) {
        printf("arranque normal (MCUSR=%02X)\n", causa);  // => arranque normal (MCUSR=01)
        wdt_enable(WDTO_60MS);
        while (!(UCSR0A & _BV(RXC0))) {}   // espera un byte que no llega: colgado
    }
    printf("reinicio por watchdog (MCUSR=%02X)\n", causa);  // => reinicio por watchdog (MCUSR=08)
}
```

El primer arranque es por encendido (PORF, el bit 0); a los 60 ms nominales, el *watchdog* reinicia y el segundo arranque lo cuenta (WDRF, el bit 3). Elige el plazo con margen sobre la vuelta más larga del bucle: con 100 ms por vuelta, 500 ms. Y llama a `wdt_reset()` **solo** desde el bucle principal: si lo haces desde una interrupción de temporizador, la interrupción seguirá alimentándolo aunque el bucle esté colgado.

<details class="ej" markdown="1">
<summary>Pista: un detalle del simulador</summary>

Si escribes el cuelgue como `for (;;) {}` con las interrupciones deshabilitadas, simavr lo interpreta como el final del programa (un salto a sí mismo que nada puede interrumpir) y para antes de que venza el *watchdog*. En el chip real, el *watchdog* lo reiniciaría igual. Por eso el ejemplo se cuelga esperando un bit.
</details>

## Avería

**Avería 1.** Un compañero ha montado el termostato y el ventilador «zumba»: cerca de la consigna arranca y para varias veces por segundo durante un rato. Por la UART ve la temperatura bailar entre 26,9 y 27,1 °C con la consigna en 27,0 °C. Con el multímetro, la tensión de PB1 salta entre 0 y 5 V.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La lectura baila dos décimas y la carga cambia con cada baile: el firmware decide con **un solo umbral**. Ese ±0,1 °C es el ruido normal (una o dos cuentas del ADC son una o dos décimas). Mirando el código, la condición es `t >= consigna` para encender y `t < consigna` para apagar, o la constante `HISTERESIS` vale 0. Con 1,0 °C a cada lado, el ruido de dos décimas ya no cruza ningún umbral. Si además no hay media móvil, el baile es mayor y el síntoma, peor. La regla: la banda de histéresis tiene que ser mayor que el ruido pico a pico de la medida.
</details>

**Avería 2.** Otro termostato informa `t=--.- FALLO` y el ventilador no para. El NTC mide 11 kΩ con el óhmetro fuera del circuito. En ADC0, con la placa encendida, el multímetro marca 0,00 V; entre el pin de 5 V de la placa y el extremo superior del NTC, 5,0 V.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

El firmware hace lo que debe: lectura 0, fallo de sensor, carga encendida como estado seguro. ¿Por qué 0 V? Si el NTC está bien y le llegan 5 V por arriba, la corriente no llega a la unión con la resistencia fija: falta la conexión entre la **patilla inferior del NTC** y el nudo de ADC0 (un cable de la placa de prototipos en la fila de al lado, o una patilla que no entró en el contacto). Sin ella, la resistencia de 10 kΩ lleva ADC0 a masa. Mide la tensión en la propia patilla inferior del NTC: si marca 5 V (sin corriente no cae tensión en el NTC), el corte está entre esa patilla y el nudo. Un termostato sin detección de fallo habría leído «−273 °C» o lo que diera la cuenta, y con lógica de ventilador lo habría dejado apagado para siempre.
</details>

## Para ir más allá

- **Calibración en dos puntos**: mide en agua con hielo y a temperatura ambiente con el termómetro de referencia y guarda un offset y una ganancia en la EEPROM (como en el proyecto 12 de *Circuitos*).
- **Control proporcional del ventilador** con el PWM del proyecto 15: velocidad proporcional al exceso sobre la consigna. El PID completo es del libro previsto *Señales y control*.
- **Un registro de temperaturas** en la EEPROM 24C02 por I2C: es el proyecto 23.
- **Sin esperas**: el `printf` bloquea unos 36 ms cada segundo (35 caracteres a 9600 baudios), así que la vuelta del bucle no dura exactamente 100 ms. Reescríbelo con un *tick* de temporizador y la UART por interrupción (capítulos 20 y 24).

## Solución

<details class="ej" markdown="1">
<summary>Solución completa</summary>

**La tabla.** Se calcula en el PC con la ecuación beta, junto con el error de interpolar (la conversión del firmware, reproducida en Python con división entera):

```python
def adc_ideal(t):
    return 1024 * v_adc(t) / 5

def t_exacta(adc):
    r = 10e3 * (1024 / adc - 1)
    return 1 / (1 / T25 + math.log(r / 10e3) / 3977) - 273.15

grados = list(range(-10, 61, 5))
tabla = [round(adc_ideal(t)) for t in grados]
print(tabla)  # => [149, 188, 233, 284, 338, 396, 454, 512, 568, 621, 670, 715, 755, 790, 822]

def interpolar(adc):
    for i in range(1, len(tabla)):
        if tabla[i - 1] <= adc < tabla[i]:
            return grados[i - 1] * 10 + 50 * (adc - tabla[i - 1]) // (tabla[i] - tabla[i - 1])
    return None

error = max(abs(interpolar(a) / 10 - t_exacta(a)) for a in range(tabla[0], tabla[-1]))
print(round(error, 2))  # => 0.23
```

**La lógica**, separada del hardware:

```avr
// archivo: termostato.h
// La lógica del termostato, sin tocar el hardware: se prueba sola.
#ifndef TERMOSTATO_H
#define TERMOSTATO_H
#include <stdint.h>

#define SIN_LECTURA INT16_MIN   // sensor abierto, en cortocircuito o fuera de rango
#define HISTERESIS 10           // décimas de grado a cada lado de la consigna

typedef enum { APAGADO, ENCENDIDO, FALLO } estado_t;

int16_t adc_a_decimas(uint16_t adc);
estado_t termostato_paso(estado_t estado, int16_t t, int16_t consigna);
#endif
```

```avr
// archivo: termostato.c
#include <avr/pgmspace.h>
#include "termostato.h"

// Lectura del ADC cada 5 °C, de -10 a 60 °C (NTC de 10 kΩ y B = 3977 arriba, 10 kΩ abajo).
static const uint16_t tabla[] PROGMEM = {
    149, 188, 233, 284, 338, 396, 454, 512, 568, 621, 670, 715, 755, 790, 822,
};
#define PUNTOS (sizeof tabla / sizeof tabla[0])

int16_t adc_a_decimas(uint16_t adc) {
    uint16_t abajo = pgm_read_word(&tabla[0]);
    if (adc < abajo) {
        return SIN_LECTURA;
    }
    for (uint8_t i = 1; i < PUNTOS; i++) {
        uint16_t arriba = pgm_read_word(&tabla[i]);
        if (adc < arriba) {   // entre los puntos i-1 e i: interpolación lineal
            return (int16_t)(-100 + 50 * (i - 1) + 50 * (adc - abajo) / (arriba - abajo));
        }
        abajo = arriba;
    }
    return SIN_LECTURA;
}

estado_t termostato_paso(estado_t estado, int16_t t, int16_t consigna) {
    if (t == SIN_LECTURA) {
        return FALLO;
    }
    switch (estado) {
    case ENCENDIDO:
        return t <= consigna - HISTERESIS ? APAGADO : ENCENDIDO;
    case APAGADO:
    case FALLO:     // vuelve el sensor: se decide como si estuviera apagado
        return t >= consigna + HISTERESIS ? ENCENDIDO : APAGADO;
    }
    return FALLO;   // estado imposible (capítulo 5): al estado seguro
}
```

Las pruebas de la lógica, con valores inventados. La serie de temperaturas recorre los dos umbrales y un fallo; cada letra es el estado tras cada paso (A, E, F):

```avr
// con: termostato.c
#include "uart.h"
#include "termostato.h"

int main(void) {
    uart_iniciar();
    printf("%d\n", adc_a_decimas(512));  // => 250
    printf("%d\n", adc_a_decimas(546));  // => 280
    printf("%d\n", adc_a_decimas(454));  // => 200
    printf("%d %d\n", adc_a_decimas(0) == SIN_LECTURA, adc_a_decimas(1023) == SIN_LECTURA);  // => 1 1
    static const int16_t serie[] = {265, 279, 280, 275, 261, 260, SIN_LECTURA, 270};
    estado_t e = APAGADO;
    for (uint8_t i = 0; i < sizeof serie / sizeof serie[0]; i++) {
        e = termostato_paso(e, serie[i], 270);
        putchar("AEF"[e]);
    }
    putchar('\n');  // => AAEEEAFA
}
```

**El firmware.** Las tensiones de la directiva `// adc:` salen de `v_adc` para 25,0; 26,5; 27,5; 28,5; 29,5; 28,0; 27,0 y 25,5 °C (`round(v_adc(t) * 1000)` milivoltios), con el NTC desconectado entre los 10 y los 11 s y una pulsación de «subir» a los 12,5 s:

```avr
// adc: ADC0 = 2500 mV; ADC0 = 2583 mV @ 1 s; ADC0 = 2639 mV @ 2 s; ADC0 = 2693 mV @ 3 s; ADC0 = 2747 mV @ 4 s; ADC0 = 2666 mV @ 6 s; ADC0 = 2611 mV @ 7 s; ADC0 = 2528 mV @ 8 s; ADC0 = 0 V @ 10 s; ADC0 = 2500 mV @ 11 s
// entrada: PD2 = 1; PD3 = 1; PD2 = 0 @ 12,5 s; PD2 = 1 @ 12,8 s
// simular: 13,5 s
// con: termostato.c
#include "uart.h"
#include "termostato.h"
#include <avr/wdt.h>
#include <util/delay.h>

#define MUESTRAS 8
static uint16_t ventana[MUESTRAS];
static uint16_t suma;
static uint8_t pos;

static void media_llenar(uint16_t v) {
    for (uint8_t i = 0; i < MUESTRAS; i++) {
        ventana[i] = v;
    }
    suma = v * MUESTRAS;
}

static uint16_t media_meter(uint16_t v) {
    suma = suma - ventana[pos] + v;
    ventana[pos] = v;
    pos = (pos + 1) % MUESTRAS;
    return suma / MUESTRAS;
}

static uint16_t leer_adc(void) {
    ADCSRA |= _BV(ADSC);
    while (ADCSRA & _BV(ADSC)) {}
    return ADC;
}

static void decimas(int16_t d) {
    if (d == SIN_LECTURA) {
        printf("--.-");
    } else {
        printf("%s%d.%d", d < 0 ? "-" : "", (d < 0 ? -d : d) / 10, (d < 0 ? -d : d) % 10);
    }
}

static void informar(int16_t t, int16_t consigna, estado_t e) {
    static const char *const nombre[] = {"APAGADO", "ENCENDIDO", "FALLO"};
    printf("t=");
    decimas(t);
    printf(" consigna=");
    decimas(consigna);
    printf(" %s\n", nombre[e]);
}

int main(void) {
    uint8_t causa = MCUSR;
    MCUSR = 0;                       // borrar WDRF antes de poder apagar el watchdog
    wdt_disable();
    uart_iniciar();
    DDRB |= _BV(PB1) | _BV(PB5);     // PB1 (D9): MOSFET de la carga; PB5 (D13): LED
    PORTD |= _BV(PD2) | _BV(PD3);    // pulsadores de consigna con pull-up
    ADMUX = _BV(REFS0);              // AVCC, canal 0 (PC0 = A0)
    ADCSRA = _BV(ADEN) | _BV(ADPS2) | _BV(ADPS1) | _BV(ADPS0);
    if (causa & _BV(WDRF)) {
        printf("reinicio por watchdog\n");
    }
    int16_t consigna = 270;
    estado_t estado = APAGADO;
    uint8_t llena = 0, tics = 0;
    uint8_t antes = PIND & (_BV(PD2) | _BV(PD3));
    wdt_enable(WDTO_500MS);
    for (;;) {
        wdt_reset();
        uint16_t bruto = leer_adc();
        int16_t t = SIN_LECTURA;
        if (adc_a_decimas(bruto) != SIN_LECTURA) {
            if (!llena) {
                media_llenar(bruto);
                llena = 1;
            }
            t = adc_a_decimas(media_meter(bruto));
        } else {
            llena = 0;               // al volver el sensor, la media empieza de cero
        }
        uint8_t ahora = PIND & (_BV(PD2) | _BV(PD3));
        uint8_t pulsados = antes & ~ahora;   // flancos de bajada
        antes = ahora;
        if ((pulsados & _BV(PD2)) && consigna < 350) {
            consigna += 5;
        }
        if ((pulsados & _BV(PD3)) && consigna > 150) {
            consigna -= 5;
        }
        estado_t nuevo = termostato_paso(estado, t, consigna);
        if (nuevo == APAGADO) {
            PORTB &= ~(_BV(PB1) | _BV(PB5));
        } else {
            PORTB |= _BV(PB1) | _BV(PB5);   // encendido y también en fallo: estado seguro
        }
        if (nuevo != estado || pulsados || ++tics == 10) {
            informar(t, consigna, nuevo);
            tics = 0;
        }
        estado = nuevo;
        _delay_ms(100);
    }
}
```

Lo que imprime en el simulador durante esos 13,5 s:

```text
t=24.9 consigna=27.0 APAGADO
t=26.4 consigna=27.0 APAGADO
t=27.4 consigna=27.0 APAGADO
t=28.1 consigna=27.0 ENCENDIDO
t=29.2 consigna=27.0 ENCENDIDO
t=29.4 consigna=27.0 ENCENDIDO
t=27.9 consigna=27.0 ENCENDIDO
t=26.9 consigna=27.0 ENCENDIDO
t=25.9 consigna=27.0 APAGADO
t=25.4 consigna=27.0 APAGADO
t=--.- consigna=27.0 FALLO
t=24.9 consigna=27.0 APAGADO
t=24.9 consigna=27.0 APAGADO
t=24.9 consigna=27.5 APAGADO
```

Detalles que merece la pena mirar:

- **El encendido llega a 28,1 °C, no a 28,0**, y el apagado a 25,9: la media móvil persigue a la temperatura con 0,8 s de retraso y, cuando por fin cruza el umbral, ya lo ha pasado una décima. Con la temperatura de una habitación, que cambia en minutos, el retraso no se nota.
- **25,0 °C se lee como 24,9.** El simulador convierte con `V·1023/Vref` y trunca: 2500 mV dan 511, no 512. La hoja de datos dice `V·1024/Vref`, y en el chip real el ruido mueve la lectura una o dos cuentas de todas formas. Es una décima, muy por debajo de la tolerancia del NTC.
- **El fallo se detecta en una muestra** (no pasa por la media: una lectura de 0 promediada con siete buenas daría una temperatura falsa pero creíble) y la carga queda **encendida**. Al volver el sensor, la media se rellena con la primera lectura buena.
- **La pulsación de las 12,5 s** cambia la consigna a 27,5 y se informa en el acto. Con la consigna nueva, los umbrales pasan a 28,5 y 26,5 °C.
- **La lógica no sabe nada del hardware.** `termostato.c` no incluye `avr/io.h`; con cambiar `pgm_read_word` por un acceso normal compilaría en el PC y se probaría con `gcc` (capítulo 24). Las pruebas recorren en milisegundos de simulación lo que en la mesa costaría media hora de calentar y enfriar el NTC.
- **El watchdog** solo se alimenta en el bucle principal, con 500 ms de plazo para una vuelta de unos 100 ms (más lo que tarde el `printf`). Si `leer_adc` se quedara esperando un ADC que nunca termina, el chip se reiniciaría e informaría `reinicio por watchdog`.
</details>
