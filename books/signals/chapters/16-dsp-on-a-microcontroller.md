# Procesar señales en un microcontrolador

Los capítulos 14 y 15 diseñaron filtros y los pasaron al ATmega328P casi de paso: un FIR que no cabía hasta aprovechar su simetría, un biquad de unos 410 ciclos y una interrupción del Timer1 que leía el ADC, filtraba y escribía el PWM. Funcionaba, pero quedaron preguntas sin contestar. ¿Por qué Q15 y no `float`? ¿Por qué la entrada a media escala, con `<< 5`? ¿Cuánto cuesta de verdad la interrupción entera, y no solo el filtro? ¿Se toma la muestra en el instante que crees? ¿Y qué pasa el día que el cálculo no cabe?

Este capítulo contesta con números medidos. Primero, las reglas de la aritmética en coma fija: qué representa cada formato, cómo se multiplica, cómo se redondea y cuándo desborda. Después, el tiempo: de dónde salen los ciclos de cada operación en el AVR, cuánto roba la interrupción completa al resto del firmware y cuánto margen hay que dejar. Por último, el reloj: cómo muestrear a una frecuencia fija sin que otras interrupciones muevan el instante de muestreo, y qué ocurre cuando se pierde el ritmo. El caso de trabajo es el de toda la parte: el biquad de referencia (paso bajo Butterworth de 100 Hz, capítulo 15) a 10 kHz, con el ADC en ADC0 y la salida por el PWM del Timer2.

## Los formatos Q: enteros que son fracciones

El AVR no tiene unidad de coma flotante: `float` existe porque el compilador lo emula con rutinas de su biblioteca, y lo paga en ciclos (lo verás medido más abajo). La alternativa es la **coma fija**: guardar cada número como un entero y acordar dónde está la coma. Un formato **Qm.n** con signo usa m bits para el signo y la parte entera y n bits para la fracción; el entero k representa k/2ⁿ. El hardware no sabe nada de esto: suma y multiplica enteros, y la coma la lleva el programador en la cabeza (y en los comentarios).

![Campos de bits de dos formatos de coma fija en un entero de 16 bits. Arriba, Q15: el bit 15 es el signo, que pesa −1, y los bits 14 a 0 son la fracción, con pesos de 2⁻¹ a 2⁻¹⁵. Abajo, Q2.14: el bit 15 es el signo, que pesa −2, el bit 14 es la parte entera, que pesa 1, y los bits 13 a 0 son la fracción, con pesos de 2⁻¹ a 2⁻¹⁴.](figures/16-q-formats.svg "Q15 y Q2.14: los mismos 16 bits, con la coma en otro sitio")

En complemento a dos, el bit de más peso vale negativo: en Q15 pesa −1, así que el rango va de −1 a 1 − 2⁻¹⁵. En Q2.14 pesa −2 y el rango llega a casi ±2, a cambio de un bit menos de fracción. Todo formato es un reparto entre **rango** y **resolución**:

```python
def formato(m, n):
    """Rango y resolución de un Qm.n con signo: m bits de signo y parte entera, n de fracción."""
    lsb = 2.0 ** -n
    return -(2.0 ** (m - 1)), 2.0 ** (m - 1) - lsb, lsb

print(formato(1, 15))  # => (-1.0, 0.999969482421875, 3.0517578125e-05)
print(formato(2, 14))  # => (-2.0, 1.99993896484375, 6.103515625e-05)
print(formato(1, 7))  # => (-1.0, 0.9921875, 0.0078125)
```

El biquad de referencia usa los dos primeros. Las **muestras** van en Q15, porque una señal normalizada vive entre −1 y 1. Los **coeficientes** van en Q2.14, porque a1 = −1,911 no cabe en Q15. Pasar un número real a Qm.n es multiplicarlo por 2ⁿ y redondear:

```python
def a_q(valor, n):
    return round(valor * 2**n)

print(a_q(-1.911197, 14), a_q(0.914976, 14), a_q(0.5, 15))  # => -31313 14991 16384
```

Son los a1 y a2 del capítulo 15. El tercer formato, Q7 en 8 bits, es el que entiende directamente la instrucción `FMULS` del AVR, un producto fraccionario de 8 × 8 bits en 2 ciclos (tabla del resumen del juego de instrucciones, sección 37 de la hoja del ATmega328P). Ocho bits dan 48 dB de rango dinámico: poco para un filtro, aunque basta para un control de volumen o una mezcla de dos señales.

## Multiplicar en Q15

Al sumar dos Q15 sale otro Q15: las comas están en el mismo sitio. Al multiplicar, no. Un Q15 por un Q15 es un **Q30**: (a/2¹⁵)·(b/2¹⁵) = a·b/2³⁰. El producto de dos enteros de 16 bits cabe siempre en 32 bits, así que se calcula en `int32_t` y se vuelve a Q15 desplazando 15 bits a la derecha. Con el biquad pasa lo mismo con otros números: Q2.14 por Q15 es Q29, y se vuelve a Q15 con un desplazamiento de 14, que es el `acc >> 14` del `biquad.h`.

Tres detalles separan una multiplicación correcta de una que casi siempre lo es:

- **Redondear o truncar.** Desplazar a la derecha tira los bits de abajo: es redondear hacia −∞. El error medio es de −½ escalón, siempre del mismo signo: un sesgo que se acumula en un integrador o en un filtro con polos cerca de 1. Sumar medio escalón (2¹⁴) antes de desplazar lo convierte en redondeo al más cercano, con error medio cero.
- **El único producto que no cabe.** −1 × −1 = +1, y +1 no existe en Q15. El producto Q30 vale 2³⁰, que desplazado da 32768: fuera del rango de `int16_t`. Sin saturar, la conversión lo deja en −32768, el signo contrario.
- **La suma que desborda.** 0,9 + 0,3 no cabe en Q15. Sumada en `int16_t`, da la vuelta a un número negativo; hecha en 32 bits y saturada, se queda en el máximo.

Las tres reglas en C, con la conversión a 16 bits saturada del `biquad.h` del capítulo 15:

```c
#include <stdint.h>
#include <stdio.h>

typedef int16_t q15_t;

static inline q15_t saturar16(int32_t v) {
    return v > INT16_MAX ? INT16_MAX : (v < INT16_MIN ? INT16_MIN : (q15_t)v);
}

// Producto Q15 x Q15: Q30 en 32 bits, redondeado y vuelto a Q15.
static inline q15_t q15_mul(q15_t a, q15_t b) {
    int32_t p = (int32_t)a * b;               // Q30: cabe siempre en 32 bits
    return saturar16((p + (1L << 14)) >> 15); // +medio escalón: redondear; satura -1 x -1
}

// Lo mismo truncando: lo que hace un desplazamiento a secas.
static inline q15_t q15_mul_trunc(q15_t a, q15_t b) {
    return saturar16(((int32_t)a * b) >> 15);
}

static inline q15_t q15_sumar(q15_t a, q15_t b) {
    return saturar16((int32_t)a + b);         // en 32 bits, y luego al rango
}

int main(void) {
    printf("%d\n", q15_mul(16384, 16384));                            // => 8192
    printf("%d %d\n", q15_mul(-32768, -32768), (q15_t)(((int32_t)-32768 * -32768) >> 15));  // => 32767 -32768
    printf("%d %d\n", q15_mul(3, 16384), q15_mul_trunc(3, 16384));    // => 2 1
    printf("%d %d\n", q15_mul(-3, 16384), q15_mul_trunc(-3, 16384));  // => -1 -2
    printf("%d %d\n", q15_sumar(30000, 10000), (q15_t)(30000 + 10000));  // => 32767 -25536
}
```

0,5 × 0,5 = 0,25 (8192). −1 × −1 sin saturar da −1. 3 × 0,5 = 1,5 escalones: redondeando sale 2, truncando, 1; y con −3, −1 frente a −2. Truncar siempre redondea hacia abajo, también con los negativos. Y 30000 + 10000 en 16 bits da −25536. Dos notas sobre el C: el desplazamiento a la derecha de un número negativo y la conversión a `int16_t` de un valor que no cabe son **comportamientos definidos por la implementación** en C17; GCC, Clang y avr-gcc desplazan conservando el signo y convierten quedándose con los bits de abajo, que es lo que este libro supone. El desbordamiento de una suma de `int32_t`, en cambio, es **comportamiento indefinido**: no basta con que «dé la vuelta», hay que garantizar que no ocurre.

El sesgo del truncamiento, medido con cien mil productos al azar:

```python
import random

azar = random.Random(16)
pares = [(azar.randint(-32768, 32767), azar.randint(-32768, 32767)) for _ in range(100_000)]

def error_medio(redondear):
    total = 0.0
    for a, b in pares:
        exacto = a * b / 32768                 # el producto en escalones de Q15, sin perder nada
        q = (a * b + (1 << 14 if redondear else 0)) >> 15
        total += q - exacto
    return total / len(pares)

print(round(error_medio(False), 3), round(error_medio(True), 3))  # => -0.5 -0.0
```

Medio escalón de sesgo truncando; cero redondeando. El `biquad.h` del capítulo 15 no suma medio escalón: hace algo mejor, guarda los bits que tira (`resto`) y los suma en la muestra siguiente, la realimentación del error de aquel capítulo. A la larga no se pierde nada, y por eso un escalón de 10000 termina en 10000 exacto.

## El acumulador y el margen de la señal

Un filtro no hace un producto: hace varios y los suma. En el biquad, cinco productos Q29 se suman en un `int32_t` antes del desplazamiento. ¿Cabe la suma? Los coeficientes en Q2.14 suman en valor absoluto 16 + 31 + 15 + 31313 + 14991 = 46366, y con muestras de hasta ±32768 el peor caso es 46366 · 32768 ≈ 1,52·10⁹, por debajo de los 2,15·10⁹ de un `int32_t`. Cabe, aunque sin mucha holgura: el mismo filtro con un a1 un poco mayor (un corte aún más bajo) se acercaría al límite, y entonces la cuenta tendría que llevar más bits o los coeficientes, otro formato.

Que el acumulador no desborde no significa que la **salida** quepa en Q15. Lo que garantiza que la salida no se sale es una propiedad del filtro: si la entrada nunca pasa de un valor A, la salida nunca pasa de A · Σ|h[n]|, la suma de los valores absolutos de la respuesta al impulso (la norma L1). Es la cuenta de la convolución del capítulo 3 en el peor caso: cada muestra de la entrada con el signo de su h[n]. Para el biquad de referencia, simulado en coma flotante con sus coeficientes cuantizados:

```python
b = [16 / 16384, 31 / 16384, 15 / 16384]
a = [1, -31313 / 16384, 14991 / 16384]

def respuesta_impulso(n_muestras):
    x = [1.0] + [0.0] * (n_muestras - 1)
    y = []
    for n in range(n_muestras):
        acc = sum(b[k] * x[n - k] for k in range(3) if n - k >= 0)
        acc -= sum(a[k] * y[n - k] for k in (1, 2) if n - k >= 0)
        y.append(acc)
    return y

h = respuesta_impulso(5000)
escalon = [sum(h[: n + 1]) for n in range(len(h))]
print(round(sum(h), 4), round(sum(abs(v) for v in h), 4), round(max(escalon), 4))  # => 1.0 1.0909 1.0435
```

La ganancia en continua es 1 (la suma de h), el pico del escalón es 1,0435 (el 4,35 % de sobreoscilación del capítulo 15) y la norma L1, 1,0909: ninguna entrada acotada por A da una salida mayor que 1,09·A. Con la entrada a toda escala, la salida podría pasar un 9 % del máximo, y saturaría. De ahí el `<< 5` del capítulo 14: el ADC da de 0 a 1023, al restarle 512 queda en ±512 y, desplazado 5 bits, en ±16384, media escala de Q15. Sobran 6 dB de margen, más que el 9 % que pide la norma L1. Con `<< 6` el filtro funcionaría con señales pequeñas y saturaría, de vez en cuando, con las grandes; con otros atajos, como la suma en 16 bits del FIR simétrico del capítulo 14, ni siquiera saturaría, sino que daría la vuelta.

¿Se pierde algo por dejar ese margen? Nada que importe. El ADC tiene 10 bits: con `<< 5`, cada escalón del ADC son 32 unidades de Q15. El error de redondeo del filtro, con la realimentación del error, es de una fracción de unidad. El ruido de cuantificación de la entrada está 30 dB por encima del que añade la aritmética:

```python
import math

escalon_adc = 32                                 # unidades de Q15 por cada código del ADC
ruido_adc = escalon_adc / 12 ** 0.5              # cuantificación del ADC: q/√12 (capítulo 12)
ruido_filtro = 1 / 12 ** 0.5                     # un redondeo de Q15 por muestra, en el peor caso
print(round(ruido_adc, 2), round(20 * math.log10(ruido_adc / ruido_filtro), 1))  # => 9.24 30.1
```

La regla general: elige el formato para que el **rango** cubra el peor caso (la norma L1, o la sobreoscilación si sabes que la entrada es lenta) y comprueba que la **resolución** que queda está muy por debajo del ruido que ya trae la señal.

## Dónde se van los ciclos

El ATmega328P ejecuta casi todas sus instrucciones en uno o dos ciclos de reloj. La tabla del resumen del juego de instrucciones de la hoja de datos (sección 37) da las que más pesan en un filtro: `MUL` y sus variantes, 2 ciclos (8 × 8 bits con resultado de 16); `LDS` y `STS`, 2 ciclos (leer o escribir un byte de la RAM); `PUSH` y `POP`, 2 ciclos; `CALL`, 4; `RET` y `RETI`, 4. El procesador es de 8 bits: todo lo que sea más ancho se hace por bytes.

Un producto de 16 × 16 bits con resultado de 32, `(int32_t)a * b`, son cuatro `MUL` de 8 × 8 y las sumas de sus productos parciales con acarreo. avr-gcc lo hace en una rutina de su biblioteca, `__mulhisi3`: unas 30 instrucciones entre la llamada, los cuatro productos, las correcciones de signo y el retorno, unos 40 ciclos. Una suma de 32 bits son cuatro instrucciones; un desplazamiento de 32 bits por 14, como no hay instrucción que desplace varios bits, unas cuantas más (el compilador mueve bytes enteros para los primeros 8 y hace el resto de bit en bit). Y un `float` es todo eso con exponentes y normalizaciones. Medido en el simulador, que es exacto en ciclos, con el Timer1 contando ciclos del procesador como en los capítulos 14 y 15. Los dos ficheros comunes, el de la UART:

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

y el `biquad.h` del capítulo 15, sin cambiar nada:

```avr
// archivo: biquad.h
// biquad.h: una sección de segundo orden en coma fija (forma directa I), igual en el PC y en el ATmega.
#ifndef BIQUAD_H
#define BIQUAD_H
#include <stdint.h>

// Coeficientes en Q2.14 (1,0 = 16384); muestras en Q15 (1,0 = 32768).
// y[n] = b0·x[n] + b1·x[n-1] + b2·x[n-2] - a1·y[n-1] - a2·y[n-2]
typedef struct {
    int16_t b0, b1, b2, a1, a2;     // coeficientes, en Q2.14
    int16_t x1, x2, y1, y2;         // las dos entradas y las dos salidas anteriores
    int32_t resto;                  // lo que se tiró al redondear la salida anterior
} biquad_t;

static inline int16_t saturar16(int32_t v) {
    return v > INT16_MAX ? INT16_MAX : (v < INT16_MIN ? INT16_MIN : (int16_t)v);
}

static inline int16_t biquad_paso(biquad_t *f, int16_t x) {
    int32_t acc = f->resto;                      // realimentación del error de redondeo
    acc += (int32_t)f->b0 * x + (int32_t)f->b1 * f->x1 + (int32_t)f->b2 * f->x2;
    acc -= (int32_t)f->a1 * f->y1 + (int32_t)f->a2 * f->y2;
    f->resto = acc & 0x3FFF;                     // los 14 bits que el desplazamiento tira
    int16_t y = saturar16(acc >> 14);            // desplazamiento aritmético (GCC, Clang, avr-gcc)
    f->x2 = f->x1;
    f->x1 = x;
    f->y2 = f->y1;
    f->y1 = y;
    return y;
}
#endif
```

El programa mide un producto suelto, un producto y una suma en `float`, y un paso del biquad en las dos aritméticas, con el mismo escalón de 10000 (0,305 en Q15):

```avr
#include "uart.h"
#include "biquad.h"
#include <avr/interrupt.h>
#include <avr/sleep.h>

typedef struct { float b0, b1, b2, a1, a2, x1, x2, y1, y2; } biquad_f;

static float biquad_f_paso(biquad_f *f, float x) {
    float y = f->b0 * x + f->b1 * f->x1 + f->b2 * f->x2 - f->a1 * f->y1 - f->a2 * f->y2;
    f->x2 = f->x1;
    f->x1 = x;
    f->y2 = f->y1;
    f->y1 = y;
    return y;
}

biquad_t fq = {16, 31, 15, -31313, 14991, 0, 0, 0, 0, 0};
biquad_f ff = {0.000944692f, 0.001889384f, 0.000944692f, -1.911197f, 0.914976f, 0, 0, 0, 0};
volatile int16_t a = 12345, b = -23456;
volatile int32_t r;
volatile float fa = 1.2345f, fb = -2.3456f, fr;

__attribute__((noinline)) int32_t mul16(int16_t x, int16_t y) { return (int32_t)x * y; }
__attribute__((noinline)) float mulf(float x, float y) { return x * y; }
__attribute__((noinline)) float sumf(float x, float y) { return x + y; }
__attribute__((noinline)) int16_t paso_q(int16_t x) { return biquad_paso(&fq, x); }
__attribute__((noinline)) float paso_f(float x) { return biquad_f_paso(&ff, x); }

#define CICLOS(expr) ({ TCNT1 = 0; expr; TCNT1 - 2; })   // 2: lo que tarda leer TCNT1

int main(void) {
    uart_iniciar();
    TCCR1B = _BV(CS10);                     // Timer1 sin preescalador: cuenta ciclos
    uint16_t t_mul = CICLOS(r = mul16(a, b));
    uint16_t t_mulf = CICLOS(fr = mulf(fa, fb));
    uint16_t t_sumf = CICLOS(fr = sumf(fa, fb));
    printf("producto 16x16->32: %u ciclos\n", t_mul);  // => producto 16x16->32: 70 ciclos
    printf("producto float: %u, suma float: %u\n", t_mulf, t_sumf);  // => producto float: 174, suma float: 141
    uint16_t tq = 0, tf = 0;
    int16_t yq = 0;
    float yf = 0;
    for (uint16_t n = 0; n < 3000; n++) {   // escalón de 10000 (0,305 en Q15)
        tq = CICLOS(yq = paso_q(10000));
        tf = CICLOS(yf = paso_f(10000.0f / 32768));
    }
    printf("biquad Q15: %d en %u ciclos\n", yq, tq);  // => biquad Q15: 10000 en 408 ciclos
    printf("biquad float: %d en %u ciclos\n", (int16_t)(yf * 32768 + 0.5f), tf);  // => biquad float: 9999 en 1348 ciclos
    cli();
    sleep_mode();
}
```

Los 70 ciclos del producto suelto incluyen leer las dos variables `volatile` de la RAM, la llamada a `mul16`, su retorno y guardar el resultado: la multiplicación en sí son unos 40. Un producto en `float` cuesta 174 y una suma, 141: la suma es casi tan cara como el producto, porque hay que alinear los exponentes antes de sumar y normalizar el resultado después. El biquad en Q15 tarda **408 ciclos** y el mismo biquad en `float`, **1348**, más de tres veces. Y el de coma flotante ni siquiera es más exacto: termina en 9999, porque con `float` (24 bits de mantisa) y sin la realimentación del error, los redondeos de cada paso no se compensan.

¿En qué se van los 408? Cinco llamadas a `__mulhisi3`, unos 200 ciclos; leer y escribir el estado del filtro en la RAM (cuatro muestras de 16 bits y el resto de 32), unos 50; guardar y recuperar los diez registros que la función usa, otros 40; y el desplazamiento, la saturación y las sumas de 32 bits, el resto. Leer el código que genera el compilador (`avr-objdump -d programa.elf`) es la forma de saberlo, y la de no perder el tiempo optimizando lo que no pesa: probé a escribir los b0, b1 y b2 del biquad de referencia como sumas de desplazamientos (16·x = x << 4, 31·x = (x << 5) − x) y el compilador generó un código que tardaba un ciclo menos. Los productos que cuestan son los de a1 y a2, que no tienen atajo.

## El presupuesto de una muestra

A 10 kHz y 16 MHz, cada muestra tiene **1600 ciclos** para todo. El filtro no es lo único que hay dentro: la interrupción tiene su propio coste fijo. La hoja de datos (apartado 7.7.1, «Interrupt Response Time») lo detalla: responder a una interrupción cuesta un mínimo de 4 ciclos, en los que se guarda el contador de programa en la pila; el vector es un salto de 3 ciclos a la rutina; si la interrupción llega durante una instrucción de varios ciclos, esa instrucción termina antes; y volver con `RETI` son otros 4. Entre medias, el compilador añade un **prólogo** que guarda en la pila el registro de estado y cada registro que la rutina va a usar, y un **epílogo** que los recupera: 2 ciclos por cada `PUSH` y otros 2 por cada `POP`.

La forma más honrada de medir cuánto cuesta la interrupción es mirarla desde fuera, desde el bucle principal: si el bucle lee TCNT1 sin parar, cada vuelta ve avanzar el contador unos pocos ciclos, salvo cuando la interrupción se ha colado por medio y desaparece un trozo de tiempo. El hueco mayor menos una vuelta normal es lo que roba la interrupción, con su respuesta, su prólogo, su cuerpo, su epílogo y su `RETI`. El firmware es el del capítulo 14 con el biquad en lugar del FIR; la directiva `// adc:` pone 2,5 V en ADC0 y 3 V a partir de los 50 ms:

```avr
// adc: ADC0 = 2,5 V; ADC0 = 3 V @ 50 ms
#include "uart.h"
#include "biquad.h"
#include <avr/interrupt.h>
#include <avr/sleep.h>

static biquad_t filtro = {16, 31, 15, -31313, 14991, 0, 0, 0, 0, 0};
static volatile uint16_t muestras, fin_max;

ISR(TIMER1_COMPA_vect) {                         // cada 100 µs
    int16_t x = (int16_t)(ADC - 512) << 5;       // la conversión anterior, en Q15 a media escala
    ADCSRA |= _BV(ADSC);                         // la siguiente
    int16_t y = biquad_paso(&filtro, x);
    int16_t pwm = (y >> 7) + 128;                // de Q15 a 0..255
    OCR2A = (uint8_t)(pwm < 0 ? 0 : (pwm > 255 ? 255 : pwm));
    muestras++;
    uint16_t t = TCNT1;                          // ciclos desde la comparación
    if (t > fin_max) fin_max = t;
}

int main(void) {
    uart_iniciar();
    DDRB |= _BV(PB3);                                 // OC2A
    TCCR2A = _BV(COM2A1) | _BV(WGM21) | _BV(WGM20);   // fast PWM de 8 bits, no inversor
    TCCR2B = _BV(CS20);                               // 62,5 kHz
    ADMUX = _BV(REFS0);                               // AVCC, canal 0
    ADCSRA = _BV(ADEN) | _BV(ADSC) | _BV(ADPS2) | _BV(ADPS1);   // 250 kHz; la primera, ya
    while (ADCSRA & _BV(ADSC)) {}
    TCCR1B = _BV(WGM12) | _BV(CS10);                  // CTC, sin preescalador
    OCR1A = 1599;                                     // 16 MHz / 1600 = 10 kHz
    TIMSK1 = _BV(OCIE1A);
    uint16_t hueco = 0, paso_min = 0xFFFF, antes = TCNT1;
    sei();
    while (muestras < 1000) {                    // 100 ms: ¿cuánto tiempo desaparece de golpe?
        uint16_t ahora = TCNT1;
        uint16_t d = ahora >= antes ? ahora - antes : ahora + 1600 - antes;
        if (d > hueco) hueco = d;
        if (d < paso_min) paso_min = d;
        antes = ahora;
    }
    cli();
    printf("OCR2A a los 100 ms: %u\n", OCR2A);  // => OCR2A a los 100 ms: 153
    printf("la interrupcion acaba en el ciclo %u\n", fin_max);  // => la interrupcion acaba en el ciclo 462
    printf("una vuelta del bucle: %u ciclos; el hueco mayor: %u\n", paso_min, hueco);  // => una vuelta del bucle: 18 ciclos; el hueco mayor: 560
}
```

La salida, 153, es la del capítulo 14 con 3 V: el filtro ha terminado de subir. El cuerpo de la interrupción acaba en el ciclo 462 contado desde la comparación, y el bucle principal pierde de golpe 560 − 18 = **542 ciclos**: unos 80 más, que son el epílogo y el `RETI`. La interrupción se come el 34 % del procesador:

```python
F_CPU = 16e6
ciclos_muestra = 1600
isr = 560 - 18
print(isr, round(isr / F_CPU * 1e6, 1), round(100 * isr / ciclos_muestra, 1))  # => 542 33.9 33.9
print(round(408 / isr * 100), round((isr - 408) / F_CPU * 1e6, 1))  # => 75 8.4
```

542 ciclos son 33,9 µs de cada 100. El filtro es tres cuartas partes; el cuarto restante (8,4 µs) es leer y arrancar el ADC, convertir al PWM, la respuesta, el prólogo y el epílogo. La figura reparte un periodo de muestreo completo, con lo que hace cada periférico mientras tanto:

![Cronograma de un periodo de muestreo de 100 µs, con cinco carriles. Timer1: una flecha en 0 y otra en 100 µs, las comparaciones con OCR1A = 1599, cada 1600 ciclos. Interrupción: una caja de 0 a unos 34 µs, en la que se lee el ADC, se filtra con el biquad y se escribe OCR2A, y la siguiente empieza en 100 µs. ADC: la conversión se pide hacia los 2 µs, empieza en el siguiente flanco del reloj del ADC (hacia los 8 µs), retiene la tensión 1,5 ciclos de ADC después (hacia los 14 µs) y termina 13 ciclos de ADC después del arranque, hacia los 60 µs; una flecha discontinua lleva el resultado a la interrupción siguiente, en 100 µs. Timer2: marcas cada 16 µs, los BOTTOM del PWM; una flecha desde la escritura de OCR2A, hacia los 28 µs, llega al BOTTOM siguiente, en 36 µs, cuando empieza el ciclo de trabajo nuevo. Bucle principal: libre desde los 34 µs hasta los 100 µs, unos 66 µs de cada 100.](figures/16-isr-timeline.svg "Un periodo de muestreo: un tercio para la interrupción, y el ADC trabajando en paralelo")

Fíjate en dos cosas del cronograma que no son ciclos de CPU:

- **El retraso de la muestra a la salida.** La tensión se retiene hacia los 14 µs del periodo k, pero el resultado de esa conversión se lee en la interrupción del periodo k + 1, se filtra y se escribe en OCR2A hacia los 128 µs, y el Timer2 lo aplica en su siguiente BOTTOM: en *fast PWM*, OCR2A tiene doble búfer y se actualiza en BOTTOM (tabla 18-8 de la hoja). Entre la muestra y el ciclo de trabajo nuevo pasan unos 130 µs: algo más de una muestra de retraso, que en la fase de un filtro de 100 Hz no se nota (4,7°) y en un lazo de control rápido sí, como en el capítulo 21 de *Potencia*.
- **El PWM no está sincronizado con el muestreo.** El Timer2 da una vuelta cada 256 ciclos, y 1600 no es múltiplo de 256: el BOTTOM en el que entra el valor nuevo cae cada vez en un sitio distinto del periodo, y la salida añade hasta 16 µs de incertidumbre en el instante del cambio. Detrás del filtro de reconstrucción del capítulo 17 no se nota; si importara, se elegiría un periodo de muestreo múltiplo del del PWM.

¿Cuánto margen dejar? Los 542 ciclos son el caso que se ha medido, con este código y este compilador. Un cambio de versión de avr-gcc, una rama nueva en la interrupción o la otra interrupción que alguien añada el mes que viene los mueven. La regla habitual es no pasar del 70 u 80 % del periodo en el peor caso y medirlo, no estimarlo. Aquí queda un 66 % libre: sitio de sobra para el bucle principal, la UART o un segundo filtro. Un FIR de 31 coeficientes del capítulo 14 en su forma directa (2167 ciclos) no cabría de ninguna manera, y su versión simétrica (1146 ciclos más los ~130 de la interrupción) dejaría el procesador al 80 %.

![Gráfica de barras horizontales con los ciclos de procesador por muestra, medidos en simavr, y una línea discontinua vertical en 1600 ciclos, una muestra a 10 kHz. De menor a mayor: el biquad en Q15, 408 ciclos; la interrupción completa con el biquad Q15, 542; el FIR de 31 coeficientes simétrico del capítulo 14, 1146; el biquad en float, 1348; la interrupción completa con el biquad en float, 1661, que pasa de la línea; y el FIR de 31 coeficientes en su forma directa, del capítulo 14, 2167, que también pasa.](figures/16-cycle-budget.svg "Lo que cuesta cada pieza frente a los 1600 ciclos de una muestra a 10 kHz")

## Muestrear a una frecuencia fija

Un filtro digital solo es el filtro que diseñaste si las muestras están **equiespaciadas**: sus coeficientes llevan fs dentro. El capítulo 12 calculó lo que cuesta un instante de muestreo que baila, el *jitter*: con σ segundos eficaces, una senoide de frecuencia f no pasa de una relación señal/ruido de −20·log10(2π·f·σ). Hay tres formas de marcar el ritmo en el ATmega, de peor a mejor:

1. **Un bucle con una espera** (`_delay_us(100)` y leer el ADC). El periodo real es la espera más lo que tarde el resto del bucle, que cambia con cada rama del código. La frecuencia de muestreo ni siquiera es la que crees, y el *jitter* es todo lo que varíe el bucle. Sirve para un termómetro, no para un filtro.
2. **La interrupción de un temporizador que arranca la conversión** (`ADSC`), lo que hacen los capítulos 14 y 15 y este. El Timer1 marca el ritmo exacto con el cristal; el instante de muestreo es la comparación más la latencia de la interrupción, que varía.
3. **El disparo automático del ADC por hardware.** El evento del temporizador arranca la conversión sin pasar por el procesador.

La segunda es la habitual, y su *jitter* depende de qué más esté pasando. Este programa mide en qué ciclo, contado desde la comparación, la interrupción de muestreo lee TCNT1 y arranca la conversión, en tres situaciones: sola (con el bucle principal ocupado en cuentas de 32 bits), con otra interrupción de unos 190 ciclos cada milisegundo (un reloj de milisegundos que además hace algo de trabajo, como leer un teclado), y con esa misma interrupción permitiendo que la interrumpan (`sei()` al principio: una interrupción **anidable**). Para cada caso imprime el primer y el último ciclo y la suma de los retrasos al cuadrado, para calcular σ:

```avr
#include "uart.h"
#include <avr/interrupt.h>
#include <avr/sleep.h>
#include <util/delay.h>

static volatile uint16_t muestras, ent_min, ent_max;
static volatile uint32_t suma2;             // suma de los retrasos al cuadrado, en ciclos²
static volatile uint8_t modo;                // 0: sola; 1: con otra tarea; 2: la otra, anidable
static volatile uint32_t milis, azar;

ISR(TIMER1_COMPA_vect) {
    uint16_t t = TCNT1;                      // ciclos desde la comparación: el instante de la muestra
    ADCSRA |= _BV(ADSC);
    if (t < ent_min) ent_min = t;
    if (t > ent_max) ent_max = t;
    uint16_t d = t - 39;                     // 39 ciclos: entrar y leer TCNT1, sin esperas
    suma2 += (uint32_t)d * d;
    muestras++;
}

ISR(TIMER0_OVF_vect) {                       // otra tarea, a 977 Hz: un reloj de milisegundos
    if (modo == 2) sei();                    // deja que la de muestreo la interrumpa
    milis++;
    _delay_us(12);                           // unos 190 ciclos de trabajo
}

static void medir(uint8_t m) {
    modo = m;
    muestras = 0;
    ent_min = 0xFFFF;
    ent_max = 0;
    suma2 = 0;
    TIMSK0 = m ? _BV(TOIE0) : 0;             // la otra tarea, solo en los modos 1 y 2
    TCNT1 = 0;
    TIFR1 = _BV(OCF1A);                      // olvida la comparación que llegó con cli()
    sei();
    while (muestras < 5000) azar = azar * 1103515245UL + 12345;   // el bucle principal, ocupado
    cli();
    printf("modo %u: del ciclo %u al %u; suma de cuadrados %lu\n", m, ent_min, ent_max, suma2);
}

int main(void) {
    uart_iniciar();
    ADMUX = _BV(REFS0);
    ADCSRA = _BV(ADEN) | _BV(ADPS2) | _BV(ADPS1);
    TCCR0B = _BV(CS01) | _BV(CS00);          // Timer0: 16 MHz / 64 / 256 = 977 Hz
    TCCR1B = _BV(WGM12) | _BV(CS10);         // Timer1 en CTC: 10 kHz
    OCR1A = 1599;
    TIMSK1 = _BV(OCIE1A);
    medir(0);  // => modo 0: del ciclo 39 al 42; suma de cuadrados 5050
    medir(1);  // => modo 1: del ciclo 39 al 232; suma de cuadrados 1090038
    medir(2);  // => modo 2: del ciclo 39 al 50; suma de cuadrados 6236
    sleep_mode();
}
```

Lo mínimo son 39 ciclos: 4 de respuesta, 3 del salto del vector y el prólogo, que guarda los registros antes de la primera línea de C. Sola, la interrupción entra entre el ciclo 39 y el 42: el bucle principal llama a la multiplicación de 32 bits, y una instrucción `CALL` o `RET` de 4 ciclos que esté a medias retrasa la entrada hasta 3. Con la otra tarea, de vez en cuando, la comparación llega mientras se atiende la interrupción del Timer0, y la de muestreo espera a que termine: hasta el ciclo 232, 12 µs tarde. Haciendo anidable la del Timer0, solo espera a que esa llegue a su `sei()`: hasta el ciclo 50. En σ y en relación señal/ruido, con la fórmula del capítulo 12:

```python
def jitter(suma2, n=5000, f_cpu=16e6):
    """σ del instante de muestreo, en segundos, a partir de la suma de retrasos al cuadrado."""
    return math.sqrt(suma2 / n) / f_cpu

for suma2 in (5050, 1090038, 6236):
    s = jitter(suma2)
    print(round(s * 1e9), round(-20 * math.log10(2 * math.pi * 1000 * s), 1))
```

```text
63 68.1
923 44.7
70 67.2
```

Sola o con la otra tarea anidable, unos 65 ns eficaces: una senoide de 1 kHz se queda en 67–68 dB, por encima de los 62 dB de la cuantificación de 10 bits. Con la otra tarea sin anidar, 923 ns: 44,7 dB, poco más de siete bits. La interrupción del Timer0 solo coincide con unas pocas de las 5000 muestras, pero esas pocas, desplazadas hasta 12 µs, bastan para hundir la relación señal/ruido de una señal rápida. Y el simulador se queda corto: en el chip real, como explicó el capítulo 12, la conversión pedida con `ADSC` empieza en el siguiente flanco del reloj del ADC (sección 24.4), que con el preescalador de 64 llega cada 4 µs. Un retraso de 193 ciclos cruza tres flancos: el *jitter* real se redondea a múltiplos de 64 ciclos y sale incluso algo peor.

Las lecciones son de diseño, no de este programa:

- **Las interrupciones cortas** no se notan; las largas retrasan a todas las demás. Una interrupción que hace trabajo de verdad (escribir por la UART esperando, recorrer un teclado con esperas, calcular un `float`) debería dejar ese trabajo al bucle principal.
- **Anidar** la interrupción lenta (con `ISR_NOBLOCK` en avr-libc o un `sei()` al principio) deja pasar a la de muestreo. El precio: la pila tiene que tener sitio para las dos a la vez, y la lenta puede ser interrumpida en cualquier punto, así que lo que comparta con la de muestreo necesita protección.
- **El disparo por hardware** quita el problema de raíz. La sección 24.3 de la hoja lo describe: con `ADATE` a 1, un flanco de la fuente elegida en `ADTS` (tabla 24-6: entre otras, la comparación B del Timer1) pone a cero el preescalador del ADC y arranca la conversión, que retiene la tensión 2 ciclos de ADC después (tabla 24-1). La muestra se toma siempre en el mismo instante respecto al temporizador, pase lo que pase en el procesador. Una advertencia de la misma sección: la bandera de la interrupción que dispara tiene que borrarse para que el flanco siguiente vuelva a disparar, aunque esa interrupción no esté habilitada.

Con disparo por hardware, el filtro se calcula en la interrupción del ADC, cuando la conversión termina. El simulador de este libro no implementa estos disparos (solo el modo libre), así que este bloque solo se compila:

```avr
// solo-compilar
#include "biquad.h"
#include <avr/interrupt.h>

static biquad_t filtro = {16, 31, 15, -31313, 14991, 0, 0, 0, 0, 0};

ISR(ADC_vect) {                                  // la conversión que disparó el Timer1 ha terminado
    TIFR1 = _BV(OCF1B);                          // sin borrarla, la comparación B no vuelve a disparar
    int16_t x = (int16_t)(ADC - 512) << 5;
    int16_t y = biquad_paso(&filtro, x);
    int16_t pwm = (y >> 7) + 128;
    OCR2A = (uint8_t)(pwm < 0 ? 0 : (pwm > 255 ? 255 : pwm));
}

int main(void) {
    DDRB |= _BV(PB3);
    TCCR2A = _BV(COM2A1) | _BV(WGM21) | _BV(WGM20);
    TCCR2B = _BV(CS20);
    ADMUX = _BV(REFS0);
    ADCSRB = _BV(ADTS2) | _BV(ADTS0);            // disparo: comparación B del Timer1 (tabla 24-6)
    ADCSRA = _BV(ADEN) | _BV(ADATE) | _BV(ADIE) | _BV(ADPS2) | _BV(ADPS1);
    TCCR1B = _BV(WGM12) | _BV(CS10);             // CTC con TOP en OCR1A: 10 kHz
    OCR1A = 1599;
    OCR1B = 0;                                   // la comparación B, al empezar cada periodo
    sei();
    for (;;) {}
}
```

El precio del disparo por hardware es el retraso: el filtro no puede empezar hasta que la conversión termina, 13,5 ciclos de ADC después del disparo (54 µs con el preescalador de 64), y la salida sale más tarde que con el esquema de leer la conversión anterior. Para un filtro da igual; para un lazo de control, es retraso que se resta del margen de fase, y el diseño del capítulo 24 lo tendrá en cuenta.

## Cuando no cabe

¿Qué pasa si la interrupción tarda más que el periodo? Nada visible, y eso es lo peligroso. La comparación siguiente llega mientras la rutina todavía está en marcha: el hardware pone a 1 la bandera `OCF1A`, y en cuanto la rutina termina con `RETI`, el procesador ejecuta una sola instrucción del bucle principal y vuelve a entrar. Las muestras no se pierden una a una: se toman **cada vez que termina la anterior**, a un ritmo que ya no marca el temporizador, sino la duración de la rutina. Y el bucle principal recibe una instrucción por cada interrupción: se queda prácticamente parado.

Detectarlo cuesta una línea: al final de la rutina, si `OCF1A` ya está a 1, ha llegado otra comparación mientras se calculaba. Un contador de esos retrasos, impreso de vez en cuando por la UART, es un seguro barato para cualquier firmware que muestree a frecuencia fija; la avería de este capítulo muestra cómo se ve en la mesa cuando no está.

Si no cabe, las opciones, de menos a más trabajo:

- **Medir dónde se van los ciclos** antes de cambiar nada (el desensamblado y el Timer1, como arriba).
- **Quitar trabajo de la interrupción**: que la rutina solo lea el ADC, arranque la conversión y escriba la salida calculada en la vuelta anterior, y que el filtro se calcule en el bucle principal con un búfer circular entre los dos (el del capítulo 20 de *Electrónica digital*). El instante de muestreo sigue siendo exacto; el precio es una muestra más de retraso y que el bucle principal tiene que dar abasto en promedio.
- **Bajar fs**, si la señal lo permite (el capítulo 12 dice cuánto), o **diezmar**: muestrear rápido, promediar o filtrar con algo barato (una media de 4 muestras son tres sumas y un desplazamiento) y hacer el filtro caro a un cuarto de la frecuencia.
- **Cambiar de filtro**: un IIR hace con 5 productos lo que un FIR hace con decenas (capítulos 14 y 15).
- **Cambiar de procesador**: un Cortex-M4 multiplica y acumula 32 × 32 bits en un ciclo y tiene instrucciones para Q15 (capítulo 28 de *Electrónica digital*). Es la respuesta correcta cuando el procesado es el producto, no un detalle.

## En la mesa

Lo que has medido en el simulador se puede ver con el osciloscopio, sin simulador, con un truco universal: **un pin que sube al entrar en la interrupción y baja al salir**. El ancho del pulso es lo que dura la rutina (sin la respuesta, el prólogo ni el epílogo), su periodo es el de muestreo y, si disparas el osciloscopio con una señal que marque el instante exacto de la comparación, la dispersión del flanco de subida es el *jitter*. Esa señal la da el propio Timer1: con `COM1A0` a 1, en modo CTC, el pin OC1A (PB1, el 9 del Uno) cambia de estado en cada comparación, por hardware y sin retraso de software, una onda cuadrada de 5 kHz.

```avr
// simular: 20 ms
#include "biquad.h"
#include <avr/interrupt.h>

static biquad_t filtro = {16, 31, 15, -31313, 14991, 0, 0, 0, 0, 0};

ISR(TIMER1_COMPA_vect) {
    PORTD |= _BV(PD7);                           // el pulso empieza: osciloscopio, canal 2
    int16_t x = (int16_t)(ADC - 512) << 5;
    ADCSRA |= _BV(ADSC);
    int16_t y = biquad_paso(&filtro, x);
    int16_t pwm = (y >> 7) + 128;
    OCR2A = (uint8_t)(pwm < 0 ? 0 : (pwm > 255 ? 255 : pwm));
    PORTD &= ~_BV(PD7);                          // el pulso acaba
}

int main(void) {
    DDRD |= _BV(PD7);                            // el pin 7 del Uno
    DDRB |= _BV(PB1) | _BV(PB3);                 // OC1A (referencia) y OC2A (salida)
    TCCR2A = _BV(COM2A1) | _BV(WGM21) | _BV(WGM20);
    TCCR2B = _BV(CS20);
    ADMUX = _BV(REFS0);
    ADCSRA = _BV(ADEN) | _BV(ADSC) | _BV(ADPS2) | _BV(ADPS1);
    while (ADCSRA & _BV(ADSC)) {}
    TCCR1A = _BV(COM1A0);                        // OC1A cambia en cada comparación: canal 1
    TCCR1B = _BV(WGM12) | _BV(CS10);
    OCR1A = 1599;
    TIMSK1 = _BV(OCIE1A);
    sei();
    for (;;) {}
}
```

Las dos instrucciones del pin (`sbi` y `cbi`, 2 ciclos cada una) apenas cambian las cuentas. Con lo medido en el simulador, lo esperado en la pantalla:

```python
F_CPU = 16e6
print(round(39 / F_CPU * 1e6, 1), round((462 - 39) / F_CPU * 1e6, 1), round((232 - 39) / F_CPU * 1e6, 1))  # => 2.4 26.4 12.1
```

| Qué mirar | Lo esperado | Por qué |
|---|---|---|
| Canal 1 (PB1) | cuadrada de 5 kHz, 0 a 5 V | cambia en cada comparación: cada flanco es una muestra |
| Periodo del pulso de PD7 | 100 µs (10 kHz) | uno por cada flanco del canal 1 |
| Retraso del flanco de subida de PD7 | unos 2,5 µs tras cada flanco del canal 1 | respuesta, salto y prólogo (39 ciclos) |
| Ancho del pulso de PD7 | unos 26 µs | el cuerpo de la interrupción: ADC, biquad y PWM |
| Dispersión del flanco de subida | casi nula (decenas de ns) | no hay otra interrupción que la retrase |

Dispara en los dos flancos del canal 1 (modo «ambos flancos», si tu osciloscopio lo tiene, o en uno solo y mira un pulso de cada dos) y pon persistencia infinita: los flancos de PD7 se superponen en una línea fina. Ahora añade al firmware la interrupción del Timer0 con `_delay_us(12)` del apartado anterior: con persistencia, el flanco de subida de PD7 se convierte en una mancha que se extiende hasta unos 12 µs, y algún pulso aparece retrasado (no más corto: la rutina hace lo mismo, solo empieza más tarde). Con el `sei()` al principio de la del Timer0, la mancha se encoge a un microsegundo escaso. Es el *jitter* del apartado anterior, visto con tus ojos. Para medir el porcentaje de procesador que se lleva la interrupción, usa la medida de ciclo de trabajo del osciloscopio sobre PD7: un 26 %, que es el cuerpo; lo que falta hasta el 34 % de la medida del simulador son la respuesta, el prólogo y el epílogo, que el pin no ve.

## Avería

Un compañero ha pasado el biquad a `float` «para tener más precisión», sin tocar nada más. El filtro sigue filtrando: la salida tiene la forma esperada y la frecuencia de corte se ha movido poco (mide unos 96 Hz en lugar de 100). Pero el menú por la UART del bucle principal ya no contesta, y en el osciloscopio, PD7 está en alto casi todo el tiempo, con unos picos hacia abajo muy estrechos que no coinciden con los flancos de OC1A.

<details class="ej" markdown="1">
<summary>¿Qué ha pasado, por qué se ha movido el corte y cómo lo confirmarías en el firmware?</summary>

La interrupción ya no cabe en el periodo. El biquad en `float` cuesta 1348 ciclos y, con lo demás (la conversión de la entrada a `float`, la división de la salida y el prólogo, que ahora guarda casi todos los registros porque llama a las rutinas de coma flotante), la rutina se pasa de los 1600. Cuando termina, la comparación siguiente ya ha llegado: el procesador ejecuta una instrucción del bucle principal y vuelve a entrar. PD7 baja un instante y vuelve a subir, y esos picos estrechos no siguen al canal 1, sino a la duración de la rutina. El bucle principal recibe una instrucción por interrupción: el menú no contesta.

El corte se mueve porque las muestras ya no llegan cada 100 µs, sino cada vez que termina la rutina anterior. El filtro tiene fs metida en sus coeficientes: diseñado para 10 kHz, a 9,63 kHz todas sus frecuencias se escalan por 0,963, y el corte de 100 Hz pasa a 96,3 Hz. Este programa lo confirma: cuenta las muestras que se toman en 100 ms (medidos con el Timer0, un reloj independiente) y cuántas veces estaba `OCF1A` a 1 al terminar la rutina:

```avr
// adc: ADC0 = 3 V
#include "uart.h"
#include <avr/interrupt.h>
#include <avr/sleep.h>

typedef struct { float b0, b1, b2, a1, a2, x1, x2, y1, y2; } biquad_f;
static biquad_f filtro = {0.000944692f, 0.001889384f, 0.000944692f, -1.911197f, 0.914976f, 0, 0, 0, 0};
static volatile uint16_t muestras, retrasos;

ISR(TIMER1_COMPA_vect) {
    float x = (float)((int16_t)ADC - 512);
    ADCSRA |= _BV(ADSC);
    biquad_f *f = &filtro;
    float y = f->b0 * x + f->b1 * f->x1 + f->b2 * f->x2 - f->a1 * f->y1 - f->a2 * f->y2;
    f->x2 = f->x1;
    f->x1 = x;
    f->y2 = f->y1;
    f->y1 = y;
    int16_t pwm = (int16_t)(y / 4) + 128;
    OCR2A = (uint8_t)(pwm < 0 ? 0 : (pwm > 255 ? 255 : pwm));
    muestras++;
    if (TIFR1 & _BV(OCF1A)) retrasos++;          // ya ha llegado la comparación siguiente
}

int main(void) {
    uart_iniciar();
    DDRB |= _BV(PB3);
    TCCR2A = _BV(COM2A1) | _BV(WGM21) | _BV(WGM20);
    TCCR2B = _BV(CS20);
    ADMUX = _BV(REFS0);
    ADCSRA = _BV(ADEN) | _BV(ADSC) | _BV(ADPS2) | _BV(ADPS1);
    while (ADCSRA & _BV(ADSC)) {}
    TCCR1B = _BV(WGM12) | _BV(CS10);
    OCR1A = 1599;
    TIMSK1 = _BV(OCIE1A);
    TCCR0B = _BV(CS02) | _BV(CS00);              // Timer0 a 15,625 kHz: un reloj para medir 100 ms
    sei();
    uint16_t tiempo = 0;
    uint8_t antes = TCNT0;
    while (tiempo < 1563) {                      // 1563 cuentas de 64 µs: 100 ms
        uint8_t ahora = TCNT0;
        tiempo += (uint8_t)(ahora - antes);
        antes = ahora;
    }
    cli();
    printf("%u muestras en 100 ms, %u con retraso\n", muestras, retrasos);  // => 963 muestras en 100 ms, 960 con retraso
}
```

963 muestras en lugar de 1000, y casi todas con la comparación siguiente ya pendiente: la rutina dura unos 100 ms / 963 = 104 µs, 1661 ciclos. Arreglos: volver al biquad en Q15 (408 ciclos, y además exacto, como se vio arriba); si de verdad hiciera falta más precisión, la que falta no está en el tipo de dato, sino en los coeficientes o en el orden de las operaciones, y se mide con el banco del capítulo 15 en el PC. Y, pase lo que pase, dejar en el firmware el contador de retrasos: el síntoma «el corte se ha movido un 4 %» es de los que se atribuyen a las tolerancias y nadie investiga.
</details>

## Resumen

- En **coma fija Qm.n** el entero k vale k/2ⁿ; el formato reparte 16 bits entre rango y resolución. Las muestras van en **Q15** (de −1 a casi 1) y los coeficientes del biquad en **Q2.14** (hasta casi ±2).
- Q15 × Q15 da **Q30** en 32 bits; se vuelve a Q15 desplazando 15. Truncar tiene un sesgo de −½ escalón; sumar medio escalón lo **redondea**, y la realimentación del error lo compensa del todo. −1 × −1 y las sumas que se salen se **saturan**.
- La **norma L1** de la respuesta al impulso (Σ|h|) acota la salida: para el biquad de referencia, 1,09. La entrada a **media escala** (`<< 5`) deja 6 dB de margen, y la resolución que se sacrifica está 30 dB por debajo del ruido del ADC.
- En el AVR, un producto 16 × 16 → 32 son cuatro `MUL` y unos **40 ciclos**; el biquad en Q15 cuesta **408** y en `float`, **1348**, sin ser más exacto.
- La **interrupción completa** (respuesta, prólogo, cuerpo, epílogo y `RETI`) roba **542 ciclos** de 1600: el 34 %. Se mide desde el bucle principal o con un **pin que sube y baja** y el osciloscopio. Deja un margen del 20–30 % en el peor caso.
- Entre la muestra y el PWM nuevo pasan unos **130 µs**: la conversión se lee en la interrupción siguiente y OCR2A se actualiza en el BOTTOM del Timer2.
- Disparar el ADC desde una interrupción tiene el *jitter* de su latencia: 3 ciclos sola, **hasta 193** con otra interrupción larga (σ de 923 ns, 44,7 dB a 1 kHz). Las interrupciones cortas o anidables lo reducen; el **disparo automático** por hardware lo elimina.
- Si la interrupción no cabe, las muestras se toman al ritmo de la rutina, el filtro se desplaza en frecuencia y el bucle principal se para. Un **contador de retrasos** (`OCF1A` a 1 al salir) lo detecta.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un filtro de media móvil de 4 muestras se implementa en Q15 como y = (x0 + x1 + x2 + x3) >> 2, sumando en int16_t. ¿Con qué entradas desborda? ¿Y si se suma en int32_t, puede desbordar la salida? ¿Qué cambia si se calcula como (x0 >> 2) + (x1 >> 2) + (x2 >> 2) + (x3 >> 2)?</summary>

Sumando en `int16_t`, la suma de cuatro Q15 puede llegar a 4·32767 = 131068, que no cabe: desborda en cuanto la suma pasa de 32767, por ejemplo con cuatro muestras de 0,25 o más del mismo signo. Con la entrada a media escala (±16384), basta con que dos de las cuatro estén cerca del máximo. (Además, el desbordamiento de una suma de `int16_t` en C se calcula en `int`; en el AVR `int` tiene 16 bits y la suma da la vuelta, en el PC tiene 32 y no: el mismo código daría resultados distintos en los dos.)

Sumando en `int32_t` no hay desbordamiento posible (cuatro Q15 caben de sobra) y la salida, la media, nunca pasa del máximo de las entradas: la norma L1 de h = [¼, ¼, ¼, ¼] es exactamente 1. Es el caso ideal: acumulador ancho y salida acotada.

Desplazando antes de sumar tampoco desborda (cada término es como mucho 8191), pero cada desplazamiento tira 2 bits por su lado: cuatro truncamientos en lugar de uno. Con entradas al azar, el error medio pasa de −0,375 escalones de la salida (un truncamiento de 2 bits) a −1,5, y el error máximo, de casi −1 a casi −4. Es lo que se hace cuando no hay acumulador ancho; en el AVR, una suma de 32 bits son cuatro instrucciones, así que no compensa.
</details>

<details class="ej" markdown="1">
<summary>2. Quieres añadir al firmware de este capítulo un segundo biquad en cascada (un paso bajo de 4.º orden, capítulo 15). Con lo medido, ¿cuánto procesador quedaría libre? ¿Y si además quisieras subir fs a 20 kHz?</summary>

La interrupción con un biquad roba 542 ciclos, de los que 408 son el filtro. Un segundo biquad añade otros ~408 (algo menos si el compilador reaprovecha registros del prólogo, algo más si tiene que guardar más):

```python
uno = 542
dos = uno + 408
print(dos, round(100 * dos / 1600), round(100 * dos / 800))  # => 950 59 119
```

A 10 kHz, unos 950 ciclos de 1600: el 59 %, con un 41 % libre, dentro de la regla del 70–80 %. A 20 kHz cada muestra tiene 800 ciclos y la interrupción con dos biquads necesita 950: no cabe (119 %). Con uno solo (542 de 800, el 68 %) cabría justo, sin margen para nada más. Además, a 20 kHz el ADC con el preescalador de 64 tarda 52 µs de los 50 que dura el periodo: tampoco cabe la conversión, y habría que bajar el preescalador a 32 (26 µs), con menos exactitud (capítulo 12). Subir fs no compensa: un paso bajo de 100 Hz no gana nada muestreando más deprisa, y sus coeficientes se acercan todavía más a 1 (capítulo 15).
</details>

<details class="ej" markdown="1">
<summary>3. En un variador de motor, el firmware muestrea la corriente a 20 kHz en la interrupción del Timer1 y, en el mismo procesador, una interrupción de la UART recibe órdenes de un PC y las interpreta (unos 600 ciclos por carácter). El lazo de corriente tiene ruido «raro» que aumenta cuando el PC manda órdenes. ¿Qué está pasando y qué tres soluciones propondrías, ordenadas de menos a más trabajo?</summary>

Es el modo 1 del apartado de muestreo, en peor: cuando la interrupción de la UART está atendiéndose al llegar la comparación del Timer1, la muestra de corriente se toma hasta 600 ciclos (37,5 µs) tarde, casi un periodo entero de 50 µs. La corriente de un motor con PWM tiene un rizado rápido (capítulo 9 de *Potencia*): medirla en un instante distinto del previsto es medir otro punto del rizado, y el lazo ve un error que no existe. Por eso el ruido aparece solo cuando llegan caracteres.

Soluciones:

1. **Acortar la interrupción de la UART**: que solo guarde el carácter en un búfer circular (unas decenas de ciclos) y que el bucle principal interprete la orden. Es lo correcto siempre, haya o no muestreo.
2. **Hacerla anidable** (`ISR_NOBLOCK`), si no se puede acortar: la del Timer1 la interrumpe y solo espera a su prólogo. Hay que vigilar la pila y lo que compartan.
3. **Disparar el ADC por hardware** con la comparación B del Timer1 (tabla 24-6), sincronizada con el PWM para medir siempre en el centro del pulso. El instante de muestreo deja de depender del software, y la interrupción del ADC solo tiene que llegar a tiempo para el cálculo, que admite un retraso mucho mayor. Es lo que hacen los microcontroladores para motores, que además disparan el ADC directamente desde el temporizador del PWM.
</details>
