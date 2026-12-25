# Control digital

Los lazos de los capítulos 19 y 20 son analógicos: un operacional, unos condensadores y un comparador hacen las cuentas de forma continua, sin retraso apreciable. Cada vez más fuentes se controlan con un microcontrolador: el mismo chip que mide, protege, comunica y registra puede cerrar el lazo, y cambiar el compensador es cambiar un número en el firmware. Pero un microcontrolador mide a ratos, calcula con enteros, tarda en hacerlo y solo sabe dar ciclos de trabajo a saltos.

Este capítulo cierra el lazo del buck de referencia con el ATmega328P del libro *Electrónica digital y microcontroladores*: el **ADC** con su tiempo de conversión real, el **PWM** del Timer1 con sus 160 pasos, el **retardo** de una muestra, un **PID discreto** en enteros y el **dithering** que salva la resolución del PWM. El lazo se prueba en C en el PC, con la planta simulada periodo a periodo; el firmware, en el simulador del ATmega, que es exacto en ciclos.

## La cadena digital

![Diagrama de bloques del lazo digital. El buck de referencia da Vout, que un divisor de 10 kΩ y 10 kΩ reduce a la mitad y lleva al canal ADC0 del ATmega328P. El ADC convierte cada 50 µs, en 26 µs, y deja un código de 0 a 1023. El PID, en el bucle principal, compara el código con la referencia de 512 (5 V), que sube en rampa durante el arranque, y calcula u en dieciseisavos de cuenta. La interrupción del Timer1, cada 10 µs, reparte u con dithering y escribe OCR1A, que fija cuántas de las 160 cuentas del periodo está en alto la salida OC1A (PB1). OC1A mueve el driver de lado alto del capítulo 8, que enciende el MOSFET del buck.](figures/21-digital-loop.svg "El lazo digital: ADC cada 50 µs, PID en el bucle principal, PWM de 160 pasos con dithering")

El lazo es el del capítulo 19 con las piezas cambiadas: el divisor es el mismo; el amplificador de error y su red son ahora una resta y un PID que se calculan una vez por muestra; el modulador PWM es el Timer1; y la referencia es un número, 512, el código que da el ADC con 2,5 V y AVCC = 5 V. Con la referencia en AVCC, la precisión de la salida es la de la alimentación del ATmega (capítulo 16 de *Electrónica digital*): con un USB a 4,9 V, la fuente daría 4,9 V. El proyecto del capítulo 22 alimenta el ATmega desde un regulador lineal y lo dice; una referencia externa en AREF sería lo correcto para una fuente de laboratorio.

## El PWM: 160 pasos

El Timer1 en *fast PWM* con TOP en ICR1 (modo 14, tabla 16-4 de la hoja del ATmega328P) cuenta de 0 a 159 con el reloj de 16 MHz: 160 cuentas de 62,5 ns, un periodo de 10 µs, 100 kHz. La salida OC1A (PB1) se pone a 1 al empezar el periodo y vuelve a 0 cuando la cuenta pasa por OCR1A, así que está en alto OCR1A + 1 cuentas. El ciclo de trabajo solo puede valer n/160: pasos de 0,625 %. En la salida del buck, cada paso son:

```python
TOP = 159
paso_pwm = 12 / (TOP + 1)                 # voltios de salida por cuenta, con 12 V de entrada
lsb_adc = 5 / 1024 / 0.5                  # voltios de salida por código, con el divisor a la mitad
print(TOP + 1, round(paso_pwm * 1000, 1), round(lsb_adc * 1000, 2), round(paso_pwm / lsb_adc, 1))  # => 160 75.0 9.77 7.7
```

75 mV por cuenta del Timer1. El ADC, en cambio, distingue 9,77 mV en la salida: ve diferencias 7,7 veces más finas de las que el PWM puede corregir. Si la salida correcta cae entre dos pasos del PWM (lo normal: con 1 A y las pérdidas del capítulo 18, 5 V piden 70,6 cuentas), el integrador nunca encuentra un ciclo de trabajo que anule el error. Con 71 cuentas, la salida se pasa, el error cambia de signo, el integrador baja hasta 70, la salida se queda corta, vuelve a subir… La salida oscila entre los dos pasos de forma permanente: un **ciclo límite**. Es un fenómeno puramente digital: con ganancias perfectas y un margen de fase enorme, sigue estando ahí.

La regla de diseño es la inversa: **la resolución del PWM tiene que ser más fina que la del ADC**, medidas las dos en la salida. Las opciones son bajar la frecuencia de conmutación (con TOP = 1023 serían 15,6 kHz: audible, y una bobina seis veces mayor), un microcontrolador con un temporizador más rápido o con PWM de alta resolución (los dsPIC y los STM32 con HRTIM llegan a fracciones de nanosegundo), o el truco de este capítulo: el **dithering**.

## El ADC: cuánto tarda de verdad

La hoja del ATmega328P (sección 24.4) pide un reloj del ADC entre 50 y 200 kHz para tener los 10 bits; con menos resolución admite más, y su tabla de características (29-15) llega a 1 MHz, con una exactitud absoluta típica de 4,5 LSB en lugar de 2. Una conversión dura 13 ciclos de ese reloj; la primera tras encenderlo, 25; y una disparada automáticamente, 13,5 (tabla 24-1). La tensión se retiene 1,5 ciclos después de empezar (2 en las automáticas). A 16 MHz, el reloj del ADC sale de dividir por una potencia de 2:

```python
F_CPU = 16e6
print([(div, F_CPU / div / 1e3, 13 * div / F_CPU * 1e6) for div in (128, 64, 32, 16)])  # => [(128, 125.0, 104.0), (64, 250.0, 52.0), (32, 500.0, 26.0), (16, 1000.0, 13.0)]
```

Con el único divisor que respeta los 200 kHz, 128, cada conversión tarda 104 µs: menos de 10 000 muestras por segundo. Con 32, 26 µs, a cambio de una exactitud que la hoja no especifica a 500 kHz y que estará entre los 2 LSB de 200 kHz y los 4,5 de 1 MHz. Este capítulo usa 32: para un lazo, la exactitud absoluta (que es casi toda error de ganancia y de *offset*, constantes) importa menos que la resolución y la rapidez, y la tensión exacta de salida la fija la referencia.

Y ojo con el simulador: el ADC de simavr no respeta la tabla de tiempos y escala con 1023 en lugar de 1024 (capítulo 16 de *Electrónica digital*). Los tiempos del ADC salen de la hoja de datos; los del procesador, del simulador.

## Muestrear cada 50 µs

¿Una muestra en cada periodo del PWM? Con 26 µs por conversión no cabe, y además el procesador solo tiene 160 ciclos por periodo para todo. El lazo de este capítulo muestrea **cada cinco periodos**, 20 000 veces por segundo, con este reparto del tiempo:

![Cronograma de un periodo de muestreo de 50 µs, que abarca cinco periodos del PWM de 10 µs. Arriba, la salida OC1A, en alto al principio de cada periodo durante unas 4,4 µs. Debajo, la interrupción del Timer1, un pulso corto al final de cada periodo. En la primera de cada cinco arranca la conversión del ADC, que retiene la tensión unos 3 µs después y termina a los 26 µs, cuando salta la interrupción del ADC. A continuación, el bucle principal calcula el PID durante unos 12 µs. El valor nuevo lo recoge la interrupción del Timer1 a los 50 µs y escribe OCR1A, que se carga al empezar el periodo siguiente, a los 60 µs. El retardo total, desde que se retiene la tensión hasta que cambia el ciclo de trabajo, es de unos 56 µs.](figures/21-sampling-timing.svg "Un periodo de muestreo: conversión, cálculo y carga de OCR1A, con un retardo de algo más de una muestra")

1. La interrupción del Timer1, al final de cada periodo, arranca una conversión una de cada cinco veces.
2. El ADC retiene la tensión unos 3 µs después y termina a los 26 µs. Su interrupción guarda el código y avisa al bucle principal.
3. El bucle principal calcula el PID (unos 190 ciclos, 12 µs) y deja el resultado.
4. La interrupción del Timer1 siguiente (a los 50 µs) lo recoge y lo escribe en OCR1A. OCR1A tiene doble búfer en este modo: el valor nuevo se carga al empezar el periodo siguiente (tabla 16-4), a los 60 µs.

Desde que se retiene la tensión hasta que cambia el ciclo de trabajo pasan unos 56 µs: algo más de una muestra. Es el **retardo de cálculo**, y no se puede evitar del todo: aun calculando infinitamente deprisa, la conversión ya son 26 µs. A eso se suma que el ciclo de trabajo se mantiene fijo entre actualizaciones (un **retenedor de orden cero**, ZOH), que equivale a otra media muestra de retraso. Un retraso τ no cambia el módulo, pero quita 360°·f·τ de fase:

```python
import cmath
import math

print(round(360 * 570 * 75e-6, 1), round(360 * 10e3 * 75e-6, 1))  # => 15.4 270.0
```

Con unos 75 µs en total (56 de retardo más 25 de ZOH, redondeando), a 570 Hz se pierden 15°; a 10 kHz, donde cruzaba el lazo analógico, 270°. **Un lazo digital no puede cruzar donde uno analógico**: con esta frecuencia de muestreo y este retardo, el límite está muy por debajo de la resonancia LC.

## El PID discreto

Un PID discreto calcula, en cada muestra k, con el error e_k = ref − y_k:

u_k = Kp·e_k + Ki·Σe + Kd·(e_k − e_{k−1})

La suma es el integrador (el condensador C1 del tipo III) y la diferencia es la derivada (la rama R3-C3, que adelanta fase). En el dominio de la frecuencia, con z = e^{sTs}, el integrador es Ki/(1 − z⁻¹) y la derivada, Kd·(1 − z⁻¹): fórmulas que Python evalúa igual de bien que las del capítulo 19. La ganancia de lazo completa lleva el PID, el ZOH, el retardo de una muestra, la planta con pérdidas del capítulo 18 y las conversiones de unidades: u va en dieciseisavos de cuenta (por el dithering, más abajo), y de u al código del ADC hay 102,4/2560 códigos por cada voltio de ganancia de la planta:

```python
C, ESR, RS, VIN_EF, L = 100e-6, 0.05, 0.12, 12.28, 100e-6
TS = 50e-6
K = 102.4 / 2560

def gvd(f, r=5.0):
    s = 2j * math.pi * f
    zo = 1 / (1 / r + 1 / (ESR + 1 / (s * C)))
    return VIN_EF * zo / (RS + s * L + zo)

def lazo(f, ki, kd, r=5.0, retardo=TS):
    s = 2j * math.pi * f
    z = cmath.exp(s * TS)
    pid = ki / (1 - 1 / z) + kd * (1 - 1 / z)
    zoh = (1 - cmath.exp(-s * TS)) / (s * TS)
    return pid * zoh * cmath.exp(-s * retardo) * gvd(f, r) * K

def margenes(ki, kd, r=5.0):
    """Cruces de 0 dB, margen de fase en el primero y margen de ganancia, de 10 Hz a 10 kHz."""
    fs = [10 * 1000 ** (i / 3000) for i in range(3001)]
    t = [lazo(f, ki, kd, r) for f in fs]
    fase, previa = [], -90.0
    for x in t:
        p = math.degrees(cmath.phase(x))
        p -= 360 * round((p - previa) / 360)          # sin saltos de 360°
        fase.append(p)
        previa = p
    cruces = [i for i in range(1, len(t)) if (abs(t[i - 1]) - 1) * (abs(t[i]) - 1) <= 0]
    giro = next(i for i in range(1, len(t)) if fase[i - 1] > -180 >= fase[i])
    return [round(fs[i]) for i in cruces], round(180 + fase[cruces[0]], 1), round(-20 * math.log10(abs(t[giro])), 1)

print(margenes(0.375, 0), margenes(0.08, 0))  # => ([692, 1346, 1589], 67.8, -0.4) ([123], 86.4, 13.0)
print(margenes(0.375, 1.5), margenes(0.375, 1.5, 20.0))  # => ([568], 73.9, 11.9) ([583], 76.9, 9.9)
```

Tres diseños, y lo que enseñan:

- **Solo integral, Ki = 0,375.** La ganancia de lazo cruza 0 dB tres veces: baja hacia 692 Hz, el pico de resonancia la vuelve a subir por encima de 0 dB entre 1,35 y 1,59 kHz, y justo ahí la fase pasa por −180°: margen de ganancia negativo, oscila.
- **Solo integral, Ki = 0,08.** Estable, con 13 dB de margen de ganancia (el pico de resonancia queda por debajo de 0 dB), pero cruza a 123 Hz: un lazo muy lento.
- **Integral y derivada, Ki = 0,375 y Kd = 1,5.** La derivada actúa sobre todo cerca de la resonancia: adelanta fase y amortigua el pico. Cruza a 568 Hz con 74° de margen de fase y casi 12 dB de margen de ganancia, y con 20 Ω sigue igual de bien.

El término proporcional salió cero al buscar las ganancias: con esta planta y este retardo, Kp sube la ganancia cerca de la resonancia sin aportar fase, y empeora el margen de ganancia. Es un «PID» con la P apagada; en otras plantas, como la del modo corriente (un polo simple), un PI es lo natural.

Fíjate en lo que no se ha conseguido: cruzar por encima de la resonancia. La fase de la planta y la del retardo llegan a −180° antes de 2,5 kHz, y con la derivada no basta para compensar. Un lazo de 570 Hz deja la impedancia de salida casi intacta en la resonancia: el escalón de carga será mucho peor que el del capítulo 19. Para cruzar más arriba, hace falta muestrear más deprisa y con menos retardo: un microcontrolador con ADC rápido y PWM de alta resolución, o un lazo analógico interno con uno digital por fuera.

## En enteros, y sin dividir

El ATmega no tiene coma flotante y una división de 32 bits es una llamada a una rutina de la biblioteca. Las ganancias se eligen como fracciones con denominador potencia de 2 (Ki = 3/8, Kd = 12/8) y todo se lleva multiplicado por 8, para que al final baste un desplazamiento de un número positivo. Otras tres decisiones:

- **El integrador se limita** (*anti-windup*) al mismo rango que la salida, de 1 cuenta al 85 % (136 cuentas): si el ciclo de trabajo está en su tope, el integrador deja de crecer, y al volver no hay que «descargarlo» (el problema del arranque del capítulo 19).
- **La derivada va sobre la medida**, no sobre el error: con la referencia subiendo en el arranque suave, la derivada del error tendría un salto en cada escalón de la rampa; la de la medida, no. Para la ganancia de lazo es lo mismo.
- **El máximo del 85 %** es el límite del ciclo de trabajo, como el 0,9 del capítulo 19.

El mismo fichero sirve para el PC y para el ATmega:

```c
// archivo: pid.h
// pid.h: el controlador del buck, en enteros, igual en el PC y en el ATmega.
#ifndef PID_H
#define PID_H
#include <stdint.h>

#define FINO 16                    // pasos de dithering por cuenta del Timer1
#define U_MIN (1 * FINO)           // al menos una cuenta encendido
#define U_MAX (136 * FINO)         // 85 % como máximo
#define REF_5V 512                 // 5 V con el divisor a la mitad y AVCC = 5 V

typedef struct {
    int32_t integral;              // 8 veces la parte integral, en 1/16 de cuenta
    int16_t medida_ant;            // la muestra anterior, para la derivada
} control_t;

static inline int32_t limitar(int32_t x, int32_t lo, int32_t hi) {
    return x < lo ? lo : (x > hi ? hi : x);
}

// Una muestra. Ganancias en 1/16 de cuenta por código del ADC: Ki = 3/8, Kd = 12/8, Kp = 0.
// Todo va multiplicado por 8 para no dividir: un desplazamiento de un número positivo.
static inline uint16_t pid_paso(control_t *c, int16_t ref, int16_t medida) {
    int16_t error = ref - medida;
    c->integral = limitar(c->integral + 3 * (int32_t)error, 8L * U_MIN, 8L * U_MAX);
    int16_t derivada = medida - c->medida_ant;       // sobre la medida, no sobre el error
    c->medida_ant = medida;
    int32_t u8 = limitar(c->integral - 12 * (int32_t)derivada, 8L * U_MIN, 8L * U_MAX);
    return (uint16_t)(u8 >> 3);
}
#endif
```

¿Cuánto cuesta en el ATmega? El Timer1 en modo normal y sin preescalador cuenta ciclos del procesador, y simavr es exacto en ciclos. Para el ATmega, el comprobador escribe aparte el fichero común de la UART (capítulo 20 de *Electrónica digital*) y el mismo `pid.h`:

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
// archivo: pid.h
// pid.h: el controlador del buck, en enteros, igual en el PC y en el ATmega.
#ifndef PID_H
#define PID_H
#include <stdint.h>

#define FINO 16                    // pasos de dithering por cuenta del Timer1
#define U_MIN (1 * FINO)           // al menos una cuenta encendido
#define U_MAX (136 * FINO)         // 85 % como máximo
#define REF_5V 512                 // 5 V con el divisor a la mitad y AVCC = 5 V

typedef struct {
    int32_t integral;              // 8 veces la parte integral, en 1/16 de cuenta
    int16_t medida_ant;            // la muestra anterior, para la derivada
} control_t;

static inline int32_t limitar(int32_t x, int32_t lo, int32_t hi) {
    return x < lo ? lo : (x > hi ? hi : x);
}

// Una muestra. Ganancias en 1/16 de cuenta por código del ADC: Ki = 3/8, Kd = 12/8, Kp = 0.
// Todo va multiplicado por 8 para no dividir: un desplazamiento de un número positivo.
static inline uint16_t pid_paso(control_t *c, int16_t ref, int16_t medida) {
    int16_t error = ref - medida;
    c->integral = limitar(c->integral + 3 * (int32_t)error, 8L * U_MIN, 8L * U_MAX);
    int16_t derivada = medida - c->medida_ant;       // sobre la medida, no sobre el error
    c->medida_ant = medida;
    int32_t u8 = limitar(c->integral - 12 * (int32_t)derivada, 8L * U_MIN, 8L * U_MAX);
    return (uint16_t)(u8 >> 3);
}
#endif
```

La primera versión que escribí dividía por 8 y por 2 en 32 bits; la del fichero desplaza:

```avr
#include "uart.h"
#include "pid.h"
#include <avr/interrupt.h>
#include <avr/sleep.h>

// La primera versión: dividir por 8 y por 2 con signo, en 32 bits.
static uint16_t pid_ingenuo(control_t *c, int16_t ref, int16_t medida) {
    int16_t error = ref - medida;
    c->integral = limitar(c->integral + 3 * (int32_t)error, 8L * U_MIN, 8L * U_MAX);
    int32_t derivada = (int32_t)medida - c->medida_ant;
    c->medida_ant = medida;
    int32_t u = c->integral / 8 - 3 * derivada / 2;
    return (uint16_t)limitar(u, U_MIN, U_MAX);
}

control_t a = {8L * 400, 500}, b = {8L * 400, 500};

__attribute__((noinline)) uint16_t paso_ingenuo(int16_t m) { return pid_ingenuo(&a, REF_5V, m); }
__attribute__((noinline)) uint16_t paso_bueno(int16_t m) { return pid_paso(&b, REF_5V, m); }

int main(void) {
    uart_iniciar();
    TCCR1B = _BV(CS10);                  // Timer1 en modo normal, sin preescalador: cuenta ciclos
    TCNT1 = 0;
    uint16_t u1 = paso_ingenuo(505);
    uint16_t t1 = TCNT1;
    TCNT1 = 0;
    uint16_t u2 = paso_bueno(505);
    uint16_t t2 = TCNT1;
    printf("con divisiones: u = %u en %u ciclos\n", u1, t1);  // => con divisiones: u = 395 en 820 ciclos
    printf("con desplazamientos: u = %u en %u ciclos\n", u2, t2);  // => con desplazamientos: u = 395 en 192 ciclos
    cli();
    sleep_mode();
}
```

Las mismas cuentas, el mismo resultado, y cuatro veces menos tiempo: 820 ciclos son 51 µs, más que el periodo de muestreo entero; 192 ciclos son 12 µs. La división con signo de 32 bits del AVR es una rutina de cientos de ciclos (`__divmodsi4`); el desplazamiento de un número que se sabe positivo, unas pocas instrucciones. Las funciones llevan `noinline` para que el compilador no mezcle su código con las lecturas de TCNT1.

## El lazo, en el PC

El firmware se prueba antes de grabarlo cerrando el lazo con una planta simulada en C. La planta es el buck de referencia cuenta a cuenta del Timer1 (pasos de 62,5 ns): con el MOSFET encendido, el nodo de conmutación vale Vin menos la caída en la Rds(on); apagado, menos la recta del diodo (capítulo 18); y si la corriente de la bobina llega a cero con el MOSFET apagado, el diodo se corta (modo discontinuo). Es un método de Euler de paso fijo, como el simulador del capítulo 17, pero ahora conmutado de verdad y con el rizado incluido:

```c
// archivo: planta.h
// planta.h: el buck de referencia, cuenta a cuenta del Timer1 (62,5 ns), y el ADC.
#ifndef PLANTA_H
#define PLANTA_H
#include <stdint.h>

#define DT 62.5e-9

typedef struct { double il, vc, vin, rcarga; } buck_t;

static double vsalida(const buck_t *b) {          // la ESR reparte la corriente del condensador
    return (b->vc + 0.05 * b->il) / (1 + 0.05 / b->rcarga);
}

static void paso(buck_t *b, int encendido) {
    double vout = vsalida(b);
    double vsw = encendido ? b->vin - 0.093 * b->il       // MOSFET: Rds(on)
                           : -(0.317 + 0.053 * b->il);   // Schottky: VF0 + rd·i
    if (!encendido && b->il <= 0) vsw = vout;             // diodo cortado: discontinuo
    b->il += (vsw - 0.05 * b->il - vout) / 100e-6 * DT;   // bobina: 100 µH y 50 mΩ
    if (!encendido && b->il < 0) b->il = 0;
    b->vc += (b->il - vout / b->rcarga) / 100e-6 * DT;    // condensador: 100 µF
}

static int16_t adc(double v) {                     // divisor a la mitad, AVCC = 5 V
    int c = (int)(v * 0.5 * 1024 / 5);
    return (int16_t)(c < 0 ? 0 : (c > 1023 ? 1023 : c));
}
#endif
```

Y el firmware de un periodo, con sus retardos tal cual los da la figura: el PID usa la muestra de hace 50 µs, la retención es a los 4 µs del periodo y OCR1A se carga un periodo después de escribirse. El dithering está en la variable `dither`, que se explica más abajo:

```c
// archivo: lazo.h
// lazo.h: el firmware de un periodo del PWM, con su retardo, alrededor de la planta.
#ifndef LAZO_H
#define LAZO_H
#include "pid.h"
#include "planta.h"

typedef struct {
    buck_t buck;
    control_t ctl;
    uint16_t u_fino;
    uint8_t acum, dither;
    int ocr_sig;
    int16_t muestra;
    int32_t ref16;
    long periodo;
} lazo_t;

// Un periodo de 10 µs. Devuelve la tensión media de salida en él.
static double periodo(lazo_t *z) {
    long p = z->periodo++;
    int alto = z->ocr_sig + 1;                    // OCR1A se cargó al final del periodo anterior
    if (p % 5 == 0 && p > 0) {                    // el PID con la muestra de hace 50 µs
        if (z->ref16 < 16L * REF_5V) z->ref16 += 41;    // arranque suave: 10 ms
        z->u_fino = pid_paso(&z->ctl, (int16_t)(z->ref16 / 16), z->muestra);
    }
    uint8_t base = (uint8_t)(z->u_fino / FINO);
    if (z->dither) {
        z->acum += z->u_fino % FINO;
        if (z->acum >= FINO) { z->acum -= FINO; base++; }
    }
    z->ocr_sig = base - 1;
    double suma = 0;
    for (int k = 0; k < 160; k++) {
        if (p % 5 == 0 && k == 64) z->muestra = adc(vsalida(&z->buck));   // a los 4 µs
        paso(&z->buck, k < alto);
        suma += vsalida(&z->buck);
    }
    return suma / 160;
}

static lazo_t lazo_nuevo(double vin, double rcarga, int dither) {
    return (lazo_t){.buck = {0, 0, vin, rcarga}, .ctl = {8L * U_MIN, 0}, .u_fino = U_MIN, .dither = (uint8_t)dither};
}
#endif
```

Arranque con 0,5 A, escalón a 1 A a los 30 ms:

```c
#include <stdio.h>
#include "lazo.h"

int main(void) {
    lazo_t z = lazo_nuevo(12, 10, 1);              // 0,5 A de carga
    double v = 0, t95 = 0, pico = 0, vmin = 99, antes = 0, trec = 0;
    for (long p = 0; p < 6000; p++) {              // 60 ms, en periodos de 10 µs
        if (p == 3000) z.buck.rcarga = 5;          // a los 30 ms, 1 A
        v = periodo(&z);
        if (p < 3000) {
            if (t95 == 0 && v > 4.75) t95 = p * 0.01;
            if (v > pico) pico = v;
            if (p >= 2900) antes += v / 100;
        } else {
            if (v < vmin) vmin = v;
            if (v < 4.95) trec = (p - 3000) * 0.01;
        }
    }
    printf("arranque: 95 %% en %.2f ms, pico %.3f V\n", t95, pico);  // => arranque: 95 % en 9.73 ms, pico 5.005 V
    printf("antes del escalon: %.3f V\n", antes);  // => antes del escalon: 4.997 V
    printf("caida: %.0f mV, por debajo del 1 %% durante %.2f ms\n", (antes - vmin) * 1000, trec);  // => caida: 402 mV, por debajo del 1 % durante 1.39 ms
    printf("al final: %.3f V\n", v);  // => al final: 4.999 V
}
```

El arranque suave lleva la salida al 95 % en 9,7 ms (la rampa de la referencia dura 10 ms) sin pasarse más de 5 mV. La salida en reposo, 4,997 V: el código 512 abarca de 5,000 a 5,0098 V, y la muestra cae en un punto del rizado, no en su media. Y el escalón: 402 mV de caída y 1,4 ms por debajo del 1 %, seis veces la caída del lazo analógico del capítulo 19 (65 mV) y cuarenta veces su recuperación. Es lo que cuesta cruzar a 570 Hz en lugar de a 10 kHz.

## Dithering: los dieciséis pasos que faltan

Si el PWM solo da 160 pasos, el truco es no repetir el mismo paso en todos los periodos. Para pedir 68,25 cuentas, se ponen 69 en uno de cada cuatro periodos y 68 en los otros tres: la media es 68,25, y el filtro LC, que corta a 1,6 kHz, promedia de sobra cuatro periodos de 10 µs (un patrón que se repite a 25 kHz). Es el mismo principio que el sobremuestreo del ADC del capítulo 24 de *Electrónica analógica*, pero a la salida.

El firmware lleva u en dieciseisavos de cuenta (`FINO = 16`): la parte entera es la cuenta y la fraccionaria se acumula en cada periodo, y cuando el acumulador pasa de 16 ese periodo lleva una cuenta más. Es un modulador sigma-delta de primer orden: el error de cada periodo se arrastra al siguiente en lugar de perderse. La resolución efectiva pasa de 75 mV a 4,7 mV, por debajo de los 9,8 mV del ADC: se cumple la regla de diseño. Con la misma planta, sin dithering y con dithering:

```c
#include <stdio.h>
#include "lazo.h"

// Cuánto oscila la salida (media de cada periodo) entre los 30 y los 40 ms.
static double oscilacion(int dither) {
    lazo_t z = lazo_nuevo(12, 5, dither);
    double lo = 99, hi = 0;
    for (long p = 0; p < 4000; p++) {
        double v = periodo(&z);
        if (p >= 3000) {
            if (v < lo) lo = v;
            if (v > hi) hi = v;
        }
    }
    return (hi - lo) * 1000;
}

int main(void) {
    printf("sin dithering: %.1f mV\n", oscilacion(0));  // => sin dithering: 57.1 mV
    printf("con dithering: %.1f mV\n", oscilacion(1));  // => con dithering: 0.4 mV
}
```

Sin dithering, la salida (media de cada periodo, sin el rizado de conmutación) oscila 57 mV de pico a pico, de forma permanente, entre dos pasos del PWM. Con dithering, 0,4 mV. El precio es una componente de rizado a la frecuencia del patrón (de fsw/16 a fsw/2), que el LC atenúa, y una interrupción en cada periodo del PWM, que hay que pagar con tiempo de procesador.

## El firmware

El firmware real reparte el trabajo como la figura del cronograma: la interrupción de desbordamiento del Timer1 (`TIMER1_OVF_vect`, en el TOP de cada periodo) hace el dithering y arranca el ADC una de cada cinco veces; la del ADC guarda la muestra; el bucle principal calcula el PID. El simulador no cierra el lazo con un buck (el banco de pruebas del libro no tiene planta), así que el programa lee **tensiones fijas** en ADC0 con la directiva `adc`: 2,4 V al principio (la salida estaría en 4,8 V) y 2,6 V a partir de los 20 ms (5,2 V). Sin planta, el lazo está abierto y lo que se ve es el PID respondiendo a un error constante. Usa el mismo `uart.h` y el mismo `pid.h` que el bloque de los ciclos:

```avr
// adc: ADC0 = 2,4 V; ADC0 = 2,6 V @ 20 ms
#include "uart.h"
#include "pid.h"
#include <avr/interrupt.h>
#include <avr/sleep.h>
#include <util/atomic.h>

#define ADC_ARRANCAR (_BV(ADEN) | _BV(ADSC) | _BV(ADIE) | _BV(ADPS2) | _BV(ADPS0))  // 500 kHz

static volatile uint8_t base = 1, frac;     // u_fino ya partido: cuentas y dieciseisavos
static volatile int16_t muestra;
static volatile uint8_t lista, fin_isr, min_isr = 255;

ISR(TIMER1_OVF_vect) {                       // al final de cada periodo: cada 10 µs
    static uint8_t acum, cuenta;
    uint8_t alto = base;
    acum += frac;                            // dithering: la parte fraccionaria se acumula
    if (acum >= FINO) {
        acum -= FINO;
        alto++;
    }
    OCR1A = alto - 1;                        // alto cuentas en alto, desde el periodo siguiente
    if (++cuenta == 5) {                     // cada 50 µs, una conversión
        cuenta = 0;
        ADCSRA = ADC_ARRANCAR;               // sin |=: no borra ADIF por accidente
    }
    uint8_t t = TCNT1L;
    if (t > fin_isr) fin_isr = t;
    if (t < min_isr) min_isr = t;
}

ISR(ADC_vect) {
    muestra = ADC;
    lista = 1;
}

int main(void) {
    uart_iniciar();
    DDRB |= _BV(PB1);                        // OC1A
    ICR1 = 159;                              // TOP: 160 cuentas, 100 kHz
    OCR1A = 0;
    TCCR1A = _BV(COM1A1) | _BV(WGM11);       // no inversor; modo 14 (WGM13:0 = 1110)
    TCCR1B = _BV(WGM13) | _BV(WGM12) | _BV(CS10);
    TIMSK1 = _BV(TOIE1);
    ADMUX = _BV(REFS0);                      // AVCC; canal 0: la salida por el divisor
    ADCSRA = _BV(ADEN) | _BV(ADPS2) | _BV(ADPS0);
    sei();
    control_t ctl = {8L * U_MIN, 0};
    int32_t ref16 = 0;
    uint16_t n = 0, u = 0, a5 = 0, a10 = 0, a20 = 0, a21 = 0;
    while (n < 590) {
        if (!lista) continue;
        lista = 0;
        if (ref16 < 16L * REF_5V) ref16 += 41;
        u = pid_paso(&ctl, (int16_t)(ref16 / 16), muestra);
        ATOMIC_BLOCK(ATOMIC_RESTORESTATE) {
            base = (uint8_t)(u / FINO);
            frac = u % FINO;
        }
        n++;
        if (n == 100) a5 = u;
        if (n == 200) a10 = u;
        if (n == 399) a20 = u;
        if (n == 410) a21 = u;
    }
    cli();
    printf("5 ms: %u; 10 ms: %u; 20 ms: %u\n", a5, a10, a20);  // => 5 ms: 16; 10 ms: 52; 20 ms: 1559
    printf("20,5 ms: %u; 29,5 ms: %u\n", a21, u);  // => 20,5 ms: 1481; 29,5 ms: 198
    printf("%u muestras; la ISR acaba entre la cuenta %u y la %u\n", n, min_isr, fin_isr);  // => 590 muestras; la ISR acaba entre la cuenta 44 y la 52
    sleep_mode();
}
```

Cómo leer la salida (con la escala de 1023 de simavr, 2,4 V dan el código 491 y 2,6 V, el 531):

- **A los 5 ms**, la referencia va por la mitad de su rampa (256) y la salida «medida» está por encima: el error es negativo, el integrador está en su tope inferior y u = 16, una cuenta.
- **A los 10 ms**, la referencia ha llegado a 512, el error es +21 y el integrador sube 21·3/8 ≈ 7,9 unidades por muestra: u = 52 y subiendo.
- **A los 20 ms**, 1559. Sin planta que suba la tensión, seguiría hasta el tope del 85 % (2176) y allí se pararía: el *anti-windup*.
- **A los 20,5 ms**, la medida ha pasado a 531: el error es −19 y el integrador baja 7,1 unidades por muestra. En la muestra del cambio, además, la derivada restó 12·40/8 = 60 unidades de golpe. A los 29,5 ms va por 198.
- **590 muestras en 29,5 ms**: no se ha perdido ninguna. La interrupción del Timer1 termina, según la lectura de TCNT1 en su última línea, entre la cuenta 44 y la 52 del periodo siguiente. Con su epílogo (los `pop` y el `reti`, unos 17 ciclos más según el desensamblado), ocupa unos 60 de cada 160 ciclos: casi el 40 % del procesador, solo por el dithering. El PID son 192 ciclos de cada 800 (24 %) y la interrupción del ADC, unos 40 (5 %). Queda un tercio para todo lo demás: protecciones, comunicaciones, la pantalla.

Tres detalles del código que no son de adorno:

- **`ADCSRA = ADC_ARRANCAR`, no `ADCSRA |= _BV(ADSC)`.** La bandera ADIF está en el mismo registro y se borra escribiendo un 1. Una lectura-modificación-escritura con ADIF a 1 (una conversión terminada cuya interrupción aún no se ha atendido) la borraría, y esa muestra se perdería sin aviso.
- **El reparto en `base` y `frac` se hace en el bucle principal**, con las interrupciones desactivadas (`ATOMIC_BLOCK`): son dos bytes que la interrupción lee, y no puede ver uno nuevo y otro viejo. Hacer la división dentro de la interrupción la alargaba en cada periodo, que es justo donde más duele.
- **La interrupción del Timer1 tiene prioridad** sobre la del ADC (su vector, el 14, va antes que el del ADC, el 22; sección 12 de la hoja: cuanto más baja la dirección, más prioridad): si coinciden, el dithering no se retrasa.

## En la mesa

Con el buck del capítulo 14 y el driver de lado alto del capítulo 8, la fuente de 12 V limitada a 1,5 A y una carga de 10 Ω y 10 W (**se calienta**), graba el firmware con dos cambios: que la referencia suba hasta 512 y se quede ahí (quita la parte de imprimir y deja el bucle principal en marcha para siempre), y que un pin libre (PD7) se ponga a 1 al empezar el cálculo del PID y a 0 al terminar. El divisor, 10 kΩ y 10 kΩ al 1 % entre la salida y PC0, con un condensador de 1 nF de PC0 a masa junto al chip (un filtro antisolapamiento con polo a 32 kHz, que apenas quita fase a 570 Hz).

Mide con el osciloscopio de dos canales:

- **PD7** (canal 1) y **PB1** (canal 2), disparando en PD7: el pulso del PID dura unos 12 µs y se repite cada 50 µs. Entre pulso y pulso, cinco periodos de PB1 de unos 4,4 µs en alto, que no son todos iguales: el dithering alterna dos anchuras que se diferencian en 62,5 ns. Con la base de tiempos rápida y persistencia, se ve el doble flanco de bajada.
- **La salida**, en alterna: el rizado de 15 mV de la conmutación y, debajo, nada más si el dithering funciona.
- **El escalón de carga**: conecta otra resistencia de 10 Ω con un IRLZ44N movido por otro pin que cambie cada 50 ms. La simulación da unos 400 mV de caída y 1,4 ms de recuperación: mucho más lento que el lazo analógico, como se ha calculado.

Para ver el ciclo límite, comenta las tres líneas del dithering en la interrupción y vuelve a grabar: la salida, en alterna con 20 mV por división, oscila unos 57 mV de pico a pico en un patrón irregular de unos cientos de hercios.

## Avería

Has añadido al firmware una tarea que, cada segundo, envía por la UART una línea con la tensión de salida y el ciclo de trabajo, con `printf` desde el bucle principal. Cada segundo, durante unos 30 ms, la salida cae hasta 4,7 V y luego vuelve, y en la UART las líneas salen bien.

<details class="ej" markdown="1">
<summary>¿Qué está pasando y cómo lo arreglas?</summary>

El PID se calcula en el bucle principal, y `printf` con la UART del capítulo 20 de *Electrónica digital* espera a que se vacíe el registro de datos en cada carácter: a 9600 baudios, algo más de 1 ms por carácter, unos 30 ms para una línea de 30. Durante ese tiempo, el bucle principal no atiende la bandera `lista`: el ADC sigue convirtiendo y las interrupciones siguen funcionando (el dithering sigue con el último u), pero el lazo está abierto. La salida no se desploma porque el ciclo de trabajo se queda en el último valor, pero cualquier deriva (la carga, el calentamiento) queda sin corregir, y al volver el PID encuentra un error acumulado de golpe.

Arreglos, de mejor a peor: calcular el PID en la interrupción del ADC (12 µs, aceptables, y entonces el lazo no depende del bucle principal), o enviar por la UART con una interrupción y un búfer circular (capítulo 20 de *Electrónica digital*), de modo que `printf` solo copie a memoria. La regla general: en un firmware de control, lo que cierra el lazo no puede esperar a nada.
</details>

## Resumen

- Un lazo digital mide con el **ADC**, calcula un **PID discreto** y actúa con el **PWM** de un temporizador. Cada pieza tiene su límite: tiempo de conversión, resolución y retardo.
- El ADC del ATmega328P convierte en **13 ciclos** de su reloj (25 la primera vez, 13,5 en automático); a 16 MHz, con 10 bits completos (125 kHz), 104 µs. Con el divisor de 32, 26 µs y algo menos de exactitud.
- Muestreando cada **50 µs** y con un **retardo** de algo más de una muestra (más el ZOH), el lazo pierde 15° a 570 Hz: **no puede cruzar por encima de la resonancia** LC.
- Un **I+D** (Ki = 3/8, Kd = 12/8, Kp = 0) cruza a 568 Hz con 74° de margen de fase y 12 dB de margen de ganancia. Solo con integral, o es inestable o cruza a 120 Hz.
- En el ATmega, **ganancias con denominador potencia de 2** y desplazamientos: 192 ciclos en lugar de 820. *Anti-windup* limitando el integrador y **derivada sobre la medida**.
- El PWM de **160 pasos** da 75 mV por paso en la salida, más grueso que el ADC (9,8 mV): sin más, aparece un **ciclo límite** de 57 mV. El **dithering** de 4 bits lo reduce a 0,4 mV a costa de casi el 40 % del procesador.
- El lazo se prueba en el PC con la **planta simulada en C**; en el simulador del ATmega se comprueban los registros, los tiempos en ciclos y la respuesta a tensiones fijas.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Si muestrearas cada dos periodos (50 kHz) con el ADC a 1 MHz, ¿qué ganarías y qué te costaría? Usa `lazo` y `margenes` cambiando TS.</summary>

El retardo bajaría a algo más de 20 µs y el ZOH a 10 µs: unos 30 µs en total frente a 75, así que a la misma frecuencia se pierde menos de la mitad de fase y el lazo podría cruzar más arriba (con `TS = 20e-6`, Ki = 0,26 y Kd = 5,5, cruza a 1,0 kHz con 56° de margen de fase y casi 14 dB de margen de ganancia). A cambio: con 1 MHz, la exactitud típica del ADC baja a 4,5 LSB (tabla 29-15), la conversión de 13 µs cabe justa en dos periodos, y el presupuesto del procesador se acaba: 320 ciclos cada muestra, de los que el PID se come 192 y el dithering, 120. No queda sitio para nada más. Por eso las fuentes digitales serias usan microcontroladores con ADC de un microsegundo y PWM por hardware de alta resolución, que no necesitan dithering por software.
</details>

<details class="ej" markdown="1">
<summary>2. Cambia en `lazo.h` el momento de la muestra (`k == 64`) por el final del periodo (`k == 159`) y por mitad del tiempo de apagado (`k == 115`). ¿Cambia la tensión de salida en reposo? ¿Por qué?</summary>

Sí, unos milivoltios. El ADC no mide la media de la salida, sino su valor en un instante, y la salida tiene un rizado de 15 mV: según dónde caiga la muestra, el lazo regula el valor de ese punto del rizado, y la media queda unos milivoltios por encima o por debajo. En la mitad del tiempo de apagado (y en la mitad del de encendido), la corriente de la bobina pasa por su valor medio y la tensión de salida está cerca de su media: es el instante que eligen los controladores digitales para muestrear corriente. Muestrear justo en un flanco del MOSFET es lo peor: el ruido de conmutación cae encima de la muestra.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te propone mejorar el lazo digital subiendo Kd a 6 «para que reaccione antes». ¿Qué comprobarías?</summary>

Primero, con `margenes(0.375, 6)`: la derivada sube la ganancia a alta frecuencia sin límite (en una derivada discreta sin filtro, la ganancia en fs/2 es 2·Kd), así que el margen de ganancia, que se mide hacia los 2 kHz, cae y puede hacerse negativo. Segundo, el ruido: con Kd = 6, un código de ruido del ADC mueve u en 6 unidades de golpe, más de un tercio de cuenta del PWM, en cada muestra; la salida se vuelve ruidosa. Tercero, el lazo en el PC: es la prueba que cuenta, con el retardo y la cuantización reales. Si hace falta derivada fuerte, se filtra (un polo en la derivada, como el C2 del tipo III) y se comprueba otra vez.
</details>
