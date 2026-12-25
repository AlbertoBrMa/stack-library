# Paso a paso y brushless

El motor de continua del capítulo 9 tiene escobillas: unas láminas de grafito que rozan el colector y cambian el sentido de la corriente en el rotor a medida que gira. Es sencillo y barato, y también la pieza que antes se gasta, la que echa chispas y la que mete ruido eléctrico. Los dos motores de este capítulo se libran de las escobillas moviendo esa conmutación a la electrónica: el imán está en la pieza que gira y las bobinas, quietas, las alimenta un circuito que decide en cada instante qué corriente lleva cada una.

El **paso a paso** (*stepper*) lo hace para posicionar: cada impulso lo mueve un ángulo fijo, sin sensor, y es el motor de las impresoras 3D y las fresadoras pequeñas. El **brushless** de continua (**BLDC**) lo hace para girar deprisa y con buen rendimiento: los ventiladores de un ordenador, los drones, los patinetes. Al terminar entenderás los pasos completos, los medios pasos y los **micropasos**, cómo un driver como el DRV8825 regula la corriente de cada bobina troceando la tensión, cómo generar una rampa de aceleración con un temporizador del ATmega, la **conmutación en seis pasos** de un BLDC con sensores Hall y sin ellos, y qué hay dentro de un ESC (el variador de un dron). Necesitas el puente H del capítulo 9, los drivers del capítulo 8 y las cargas inductivas del capítulo 10, además de los temporizadores y las interrupciones de *Electrónica digital* (capítulos 13 y 14).

## El paso a paso por dentro

Un paso a paso **híbrido**, el de casi todas las máquinas pequeñas, tiene un rotor con un imán permanente y dos coronas de dientes, y un estator con dientes y **dos fases** (A y B), cada una con sus bobinas repartidas por el contorno. Cuando circula corriente por una fase, el rotor gira hasta que sus dientes quedan alineados con los del estator que esa corriente magnetiza, y se queda ahí sujeto. Cambiando qué fase lleva corriente y en qué sentido, el punto de equilibrio salta un paso y el rotor lo sigue.

Los más comunes dan **200 pasos por vuelta**, 1,8° por paso, por la geometría de sus dientes. Los de cuatro cables son **bipolares**: cada fase es una bobina con sus dos extremos fuera, y la corriente tiene que poder ir en los dos sentidos. Eso es un puente H por fase (capítulo 9): dos puentes H para un motor.

Si alimentas las dos fases a la vez, el equilibrio cae entre los dientes de una y de otra: la secuencia de **paso completo con dos fases** (A+B+, A−B+, A−B−, A+B−) da los 200 pasos con más par que alimentando una sola fase. Si intercalas los estados con una sola fase (A+, A+B+, B+, A−B+…), salen 400 **medios pasos** por vuelta:

```python
completo = [(1, 1), (-1, 1), (-1, -1), (1, -1)]                      # corriente de (A, B)
medio = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
print(360 / (200 * 1), 360 / (200 * 2))  # => 1.8 0.9
print([round((a * a + b * b) ** 0.5, 2) for a, b in medio])  # => [1.0, 1.41, 1.0, 1.41, 1.0, 1.41, 1.0, 1.41]
```

La segunda línea es el defecto del medio paso: el **módulo** del campo, que es lo que da el par, vale 1 en los estados con una fase y 1,41 en los de dos. El par sube y baja en cada medio paso, y el motor vibra.

## Micropasos

La solución es no limitarse a corrientes de +1, 0 y −1: si la fase A lleva `cos θ` y la B `sin θ`, el campo apunta en la dirección θ con módulo constante, y θ puede tomar cualquier valor. Eso son los **micropasos**: el driver reparte cada paso completo en 2, 4, 8, 16 o 32 posiciones intermedias con corrientes senoidales.

El DRV8825 de Texas Instruments, uno de los drivers más usados en las placas de impresoras 3D, lleva ese reparto dentro: su **indexador** guarda una tabla de corrientes y avanza una posición por cada flanco de subida en su entrada STEP, en el sentido que diga DIR. Las patillas MODE0–MODE2 eligen de paso completo a 1/32. La tabla 2 de su hoja de datos da, para 1/32, la corriente de cada fase en porcentaje de la máxima; se puede reproducir con un seno y un coseno:

```python
import math

def micropaso(n, divisiones=32):
    """Corriente (%) de las fases A y B en el micropaso n, con n = 0 en 0° eléctricos."""
    angulo = n * 90 / divisiones
    return round(100 * math.cos(math.radians(angulo))), round(100 * math.sin(math.radians(angulo)))

print(micropaso(1), micropaso(4), micropaso(16))  # => (100, 5) (98, 20) (71, 71)
print(round(360 / (200 * 32), 5), "grados por micropaso")  # => 0.05625 grados por micropaso
```

Los tres pares coinciden con las filas 2, 5 y 17 de la tabla de la hoja (100 % y 5 %, 98 % y 20 %, 71 % y 71 %). El último es el estado inicial del indexador (45°, como dice la hoja) y explica algo de su tabla 1: en **paso completo**, el DRV8825 alimenta las dos fases al 71 %, no al 100 %, para que el módulo del campo sea el mismo que en los micropasos.

![Gráfica de las corrientes de las dos fases del paso a paso en micropasos de 1/8 a lo largo de un ciclo eléctrico de 360°. La corriente de la fase A es una escalera que sigue un coseno: empieza en el 100 %, baja a 0 en 90°, a −100 % en 180° y vuelve. La de la fase B sigue un seno, desplazada 90°. Cada peldaño corresponde a un flanco de la entrada STEP; en paso completo, las dos fases estarían en ±71 %.](figures/25-microstep-currents.svg "Micropasos de 1/8: las corrientes de las fases siguen un coseno y un seno en escalera")

Los micropasos suavizan el movimiento y reducen la vibración y el ruido, pero no multiplican la **precisión** en la misma proporción. La posición de un micropaso depende de que el par del motor sea proporcional a la corriente y senoidal con el ángulo, y no lo es del todo; además, con carga, el rotor se retrasa respecto al campo. Un micropaso de 1/32 es un objetivo, no una garantía de 0,056°. Lo que sí dan siempre es movimiento suave.

## Regular la corriente troceando

Una bobina de un paso a paso es una inductancia con resistencia: si le aplicas una tensión, la corriente sube con la constante de tiempo `L/R` hasta `V/R` (capítulo 16 de *Circuitos*). Para cambiar la corriente deprisa en cada micropaso hace falta una tensión mucho mayor que la que la bobina aguanta en continua; y entonces, si no se controla, la corriente se pasa. La respuesta es la de los convertidores de la parte III: **trocear**. El driver aplica toda la tensión de alimentación hasta que la corriente llega al valor que toca y entonces deja de empujar hasta el siguiente ciclo. Es control en modo corriente (capítulo 20) aplicado a un motor.

En el DRV8825, el puente de cada fase vuelve a masa a través de una resistencia de medida, y un comparador corta cuando la tensión en ella, multiplicada por 5, alcanza la referencia de la patilla VREF, escalada por el DAC del indexador. Según la ecuación 1 de su hoja:

```python
def i_maxima(vref, r_sense):
    return round(vref / (5 * r_sense), 3)

print(i_maxima(2.5, 0.25))  # => 2.0
print(i_maxima(0.5, 0.1))  # => 1.0
```

La primera línea es el ejemplo de la propia hoja. La segunda es una placa con resistencias de 0,1 Ω (mira las de la tuya: los valores varían entre fabricantes de módulos) ajustada para 1 A. Ojo con un detalle de la hoja: VREF se recomienda entre 1 y 3,5 V, y por debajo de 1 V el driver funciona «pero con peor precisión». Con resistencias de 0,1 Ω, un motor de 1 A pide 0,5 V, en la zona imprecisa: la corriente real puede alejarse bastante de la calculada. Por eso conviene comprobarla.

Cuando el comparador corta, la corriente de la bobina tiene que ir a algún sitio (capítulo 10). El DRV8825 tiene tres modos de **decaimiento**: **lento** (cierra los dos MOSFET de abajo y la bobina se descarga sobre sí misma, despacio), **rápido** (invierte el puente y la corriente cae deprisa contra la alimentación) y **mixto** (rápido durante el 75 % del ciclo y lento el resto, cuando la corriente tiene que bajar). Trocea a una frecuencia fija de unos 30 kHz e ignora la medida durante unos 4 µs al principio de cada ciclo (el **blanking**, porque al encender el puente hay un pico de corriente de las capacidades que dispararía el comparador); ese tiempo es también el mínimo de encendido.

Un troceador con una bobina de ejemplo de 2,8 Ω y 4 mH (valores ilustrativos de un motor de 1 A), alimentada a 12 V. Para no complicar la netlist, este corta con histéresis (entre 0,92 y 0,98 A) en lugar de a frecuencia fija, y decae en modo lento:

```spice
Troceador de corriente en una fase de un paso a paso (histeresis, decaimiento lento)
.model SWT SW(Ron=0.2 Roff=10meg Vt=0.05 Vh=0.03)
Vm vm 0 12
* S1 conecta la bobina a 12 V mientras la corriente es baja; S2 la cortocircuita si no.
S1 vm a ctl 0 SWT
S2 a 0 ctlb 0 SWT
Bctl ctl 0 V=1-i(Vs)
Bctlb ctlb 0 V=0.1-v(ctl)
Rb a b 2.8
Lb b c 4m
Vs c 0 0
.control
tran 0.2u 3m 0 0.2u uic
meas tran tsube when i(Vs)=0.9 rise=1
meas tran imed avg i(Vs) from=1m to=3m
meas tran t1 when v(a)=6 rise=5
meas tran t2 when v(a)=6 rise=6
let fcorte = 1/(t2 - t1)
print tsube  $ => 340 µs ±2 %
print imed  $ => 0,949 A ±1 %
print fcorte  $ => 9,0 kHz ±5 %
.endc
.end
```

La corriente tarda 0,34 ms en llegar a 0,9 A y luego se queda entre los dos umbrales, troceando a unos 9 kHz. En decaimiento lento, la corriente baja despacio (solo la resistencia de la bobina la frena) y el troceo es lento; por eso el driver real usa una frecuencia fija y el decaimiento mixto para bajar deprisa cuando el micropaso lo pide.

### Por qué un paso a paso pierde par al acelerar

La simulación muestra también el límite de velocidad. Para que la corriente cambie de sentido en una fase hacen falta unos 0,7 ms con 12 V (de +1 A a −1 A contra la inductancia). A 1000 pasos completos por segundo, cada paso dura 1 ms: la corriente ya no llega a su valor y el par cae. Y a esa velocidad aparece otra tensión: el rotor, al girar, induce en las bobinas una **fuerza contraelectromotriz** proporcional a la velocidad, que se resta de la alimentación. Por eso los paso a paso se alimentan a 24 V o más aunque sus bobinas sean de 3 V, y por eso pierden par con la velocidad.

```python
def pasos_por_segundo_max(v, l, i):
    """Aproximación: cada paso necesita invertir la corriente de una fase, de +i a -i."""
    t_inversion = l * 2 * i / v
    return round(1 / t_inversion)

print(pasos_por_segundo_max(12, 4e-3, 1.0))  # => 1500
print(pasos_por_segundo_max(24, 4e-3, 1.0))  # => 3000
```

Es una cota grosera (ignora la resistencia y la fuerza contraelectromotriz), pero muestra la regla: la velocidad máxima crece con la tensión, y el troceador es lo que permite alimentar con más tensión sin pasarse de corriente.

## La rampa de aceleración

Un paso a paso arranca y para en sincronía con los impulsos: si le pides de golpe 2000 pasos por segundo desde parado, el rotor no puede acelerar tan deprisa, se desengancha del campo, vibra y **pierde pasos**. Como no hay sensor, nadie se entera: la impresora sigue imprimiendo desplazada. Hay que acelerar con una **rampa**: intervalos entre pasos que se acortan poco a poco y se alargan al frenar.

Con aceleración constante `a` (en pasos/s²), el paso n llega en el instante `t_n = √(2n/a)`, y el intervalo entre pasos es `t_{n+1} − t_n`. Calcular una raíz cuadrada en cada paso es caro en un ATmega; el método de David Austin («Generate stepper-motor speed profiles in real time», 2005) lo convierte en una recurrencia con una división: si el temporizador cuenta a F hercios, el primer intervalo es `c₀ = 0,676 · F · √(2/a)` (el 0,676 corrige el error de la aproximación en el primer paso) y luego `c_n = c_{n−1} − 2·c_{n−1}/(4n + 1)`.

```c
#include <math.h>
#include <stdio.h>

int main(void) {
    const double f = 2e6, a = 4000.0;       // temporizador a 2 MHz, 4000 pasos/s²
    double c = 0.676 * f * sqrt(2.0 / a);
    double exacto[4] = {0}, aprox[4] = {0};
    int marcas[4] = {1, 2, 10, 100}, k = 0;
    for (int n = 1; n <= 100; n++) {
        c = c - 2.0 * c / (4.0 * n + 1.0);
        if (n == marcas[k]) {
            aprox[k] = c;
            exacto[k] = f * (sqrt(2.0 * (n + 1) / a) - sqrt(2.0 * n / a));
            k++;
        }
    }
    printf("n=1: %.0f frente a %.0f\n", aprox[0], exacto[0]);  // => n=1: 18139 frente a 18524
    printf("n=2: %.0f frente a %.0f\n", aprox[1], exacto[1]);  // => n=2: 14108 frente a 14214
    printf("n=10: %.0f frente a %.0f\n", aprox[2], exacto[2]);  // => n=10: 6900 frente a 6903
    printf("n=100: %.0f frente a %.0f\n", aprox[3], exacto[3]);  // => n=100: 2231 frente a 2231
    return 0;
}
```

El error es del 2 % en el primer paso y desaparece enseguida: en el paso 100, la recurrencia y la raíz coinciden. Para frenar, la misma recurrencia con n negativo: `c_n = c_{n−1} + 2·c_{n−1}/(4n − 1)`, contando n hacia atrás.

El firmware del ATmega usa el Timer1 en modo CTC (capítulo 14 de *Electrónica digital*) a 2 MHz: en cada coincidencia, la interrupción da un impulso en STEP (PD3), calcula el intervalo siguiente con la recurrencia y lo escribe en OCR1A. Los intervalos van en coma fija (multiplicados por 256) para que la división entera no se coma los decimales. El DRV8825 pide que STEP esté al menos 1,9 µs en alto y otros 1,9 µs en bajo. Para comprobar que salen todos los impulsos, un cable lleva STEP a INT0 (PD2), que los cuenta. Primero, el `uart.h` de *Electrónica digital*:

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
// puente: PD3 -> PD2
// Rampa trapezoidal de 1500 pasos: acelera a 4000 pasos/s² hasta 2000 pasos/s, sigue y frena.
#include <avr/interrupt.h>
#include <avr/io.h>
#include <avr/sleep.h>
#include <util/delay.h>
#include "uart.h"

#define PASOS 1500
#define C0_Q8 (30233UL << 8)       // c0 = 0,676 · F · √(2/a), en coma fija (× 256)
#define C_MIN_Q8 (1000UL << 8)     // 1000 ticks a 2 MHz: 2000 pasos/s

static volatile uint16_t dados, contados, n_acel;
static volatile uint32_t c_q8 = C0_Q8, ticks_total;
static volatile int16_t n = 0;
static volatile uint8_t fin;

ISR(INT0_vect) { contados++; }

ISR(TIMER1_COMPA_vect) {
    PORTD |= _BV(PD3);             // impulso de STEP
    _delay_us(2);                  // al menos 1,9 µs en alto (hoja del DRV8825)
    PORTD &= ~_BV(PD3);
    ticks_total += OCR1A + 1;
    if (++dados == PASOS) {
        TCCR1B = 0;                // parado
        fin = 1;
        return;
    }
    uint16_t quedan = PASOS - dados;
    if (quedan <= n_acel) {                        // frenar: n hacia atrás
        c_q8 += 2 * c_q8 / (4UL * quedan - 1);
    } else if (c_q8 > C_MIN_Q8) {                  // acelerar
        n++;
        c_q8 -= 2 * c_q8 / (4UL * n + 1);
        if (c_q8 < C_MIN_Q8) c_q8 = C_MIN_Q8;
        n_acel = dados;
    }
    OCR1A = (uint16_t)(c_q8 >> 8) - 1;
}

int main(void) {
    uart_iniciar();
    DDRD |= _BV(PD3);                              // STEP como salida
    EICRA = _BV(ISC01) | _BV(ISC00);               // INT0 en flanco de subida
    EIMSK = _BV(INT0);
    OCR1A = (uint16_t)(C0_Q8 >> 8) - 1;
    TCCR1B = _BV(WGM12) | _BV(CS11);               // CTC, 16 MHz / 8 = 2 MHz
    TIMSK1 = _BV(OCIE1A);
    sei();
    while (!fin) {}
    _delay_us(10);                                 // que llegue el último flanco
    printf("pasos dados: %u, contados: %u\n", dados, contados);  // => pasos dados: 1500, contados: 1500
    printf("pasos de aceleracion: %u\n", n_acel);  // => pasos de aceleracion: 501
    printf("tiempo total: %lu us\n", ticks_total / 2);  // => tiempo total: 1235267 us
    cli();
    sleep_mode();
}
```

Los 1500 impulsos llegan todos. La aceleración termina en el paso 501: con 4000 pasos/s², llegar a 2000 pasos/s cuesta `v²/(2a) = 500` pasos y medio segundo; luego 500 pasos a velocidad constante (un cuarto de segundo) y 500 de frenada. La cuenta ideal da 1,25 s y el programa tarda 1,235 s: la recurrencia acorta un poco cada intervalo frente a la raíz exacta. Con micropasos de 1/16, los mismos números serían 3200 pasos por vuelta, y la rampa se escala igual.

## El brushless de continua

Un **BLDC** es un motor síncrono de imanes permanentes con tres fases en el estator, normalmente en estrella, y el imán en el rotor. Para que gire, el campo de las bobinas tiene que ir siempre por delante del imán, unos 90° eléctricos, como el burro y la zanahoria. A diferencia del paso a paso, no se trata de saltar a posiciones: se trata de girar deprisa y sin perder rendimiento, así que la electrónica tiene que **saber dónde está el rotor** para decidir qué bobinas alimentar.

El puente de un BLDC son **tres semipuentes** (seis MOSFET), uno por fase. En la conmutación más sencilla, la de **seis pasos** o trapezoidal, en cada instante una fase va a la alimentación (su MOSFET de arriba), otra a masa (el de abajo) y la tercera queda **flotando**. Cada 60° eléctricos se cambia de par: seis estados por vuelta eléctrica.

![Esquema eléctrico del puente de un motor brushless. Tres semipuentes cuelgan entre la alimentación VM y masa: el de la fase A con los MOSFET AH arriba y AL abajo, el de la fase B con BH y BL, y el de la fase C con CH y CL. El punto medio de cada semipuente sale hacia un terminal del motor, A, B y C, cuyas tres bobinas se unen en estrella en el punto neutro N. Tres sensores Hall, H1, H2 y H3, junto al rotor, dan la posición al microcontrolador, que gobierna las seis puertas a través de los drivers.](figures/25-bldc-bridge.svg "Tres semipuentes y un motor en estrella: en cada paso, una fase arriba, otra abajo y la tercera al aire")

¿Cómo sabe el circuito dónde está el rotor? La forma clásica son **tres sensores Hall** a 120° eléctricos, que ven el imán y dan tres bits. Las seis combinaciones válidas dicen en cuál de los seis sectores de 60° está el rotor; 000 y 111 no pueden darse con los sensores bien colocados y significan un fallo. La tabla de conmutación asigna a cada código un par de fases:

![Cronograma de la conmutación en seis pasos durante un ciclo eléctrico de 360°, dividido en seis sectores de 60°. Arriba, las tres señales de los sensores Hall, H1, H2 y H3, cuadradas y desfasadas 120° entre sí, cuyos códigos en cada sector son 101, 100, 110, 010, 011 y 001. Debajo, el estado de cada fase: la fase A va a la alimentación en los dos primeros sectores, flota en el tercero, va a masa en el cuarto y el quinto y flota en el sexto; las fases B y C siguen el mismo patrón desplazado 120° y 240°. Los pares conducen en el orden A+B−, A+C−, B+C−, B+A−, C+A−, C+B−.](figures/25-six-step.svg "Seis pasos: los Hall dicen el sector y la tabla elige qué fase va arriba, cuál abajo y cuál flota")

Con un microcontrolador, la conmutación es una tabla indexada por el código Hall y una interrupción por cambio de pin. La tabla nunca debe encender a la vez el MOSFET de arriba y el de abajo de una fase (el *shoot-through* del capítulo 8), y conviene comprobarlo antes de que la tabla toque un puente de verdad:

```c
#include <stdint.h>
#include <stdio.h>

// Bits de las puertas: AH AL BH BL CH CL, de PD2 a PD7.
enum { AH = 1 << 2, AL = 1 << 3, BH = 1 << 4, BL = 1 << 5, CH = 1 << 6, CL = 1 << 7 };

// Índice: código Hall (H3 H2 H1). 0 y 7 son imposibles: todo apagado.
static const uint8_t tabla[8] = {
    0, CH | BL, BH | AL, CH | AL, AH | CL, AH | BL, BH | CL, 0,
};

int main(void) {
    int cortos = 0, activos = 0;
    for (int h = 0; h < 8; h++) {
        uint8_t p = tabla[h];
        if (((p & AH) && (p & AL)) || ((p & BH) && (p & BL)) || ((p & CH) && (p & CL))) cortos++;
        int bits = 0;
        for (int b = 2; b < 8; b++) bits += (p >> b) & 1;
        if (bits == 2) activos++;
    }
    printf("estados con dos puertas: %d, con cortocircuito: %d\n", activos, cortos);  // => estados con dos puertas: 6, con cortocircuito: 0
    return 0;
}
```

El firmware del ATmega lee los Hall en PC0–PC2 con la interrupción de cambio de pin del puerto C y escribe las puertas en el puerto D. Para el banco de pruebas, la directiva `entrada` hace de motor: cambia los Hall cada 25 ms en la secuencia de un giro (un motor muy lento, para que dé tiempo a imprimir cada estado a 9600 baudios) y al final pone un código imposible, 111, como si se hubiera soltado el conector de los sensores (con *pull-up*, los tres leerían 1):

```avr
// entrada: PC0 = 1; PC1 = 0; PC2 = 1; PC0 = 0 @ 25 ms; PC1 = 1 @ 50 ms; PC2 = 0 @ 75 ms; PC0 = 1 @ 100 ms; PC1 = 0 @ 125 ms; PC2 = 1 @ 150 ms; PC1 = 1 @ 175 ms
// simular: 200 ms
// Conmutación en seis pasos con sensores Hall: PC0-PC2 son H1-H3; PD2-PD7, las seis puertas.
#include <avr/interrupt.h>
#include <avr/io.h>
#include "uart.h"

enum { AH = 1 << 2, AL = 1 << 3, BH = 1 << 4, BL = 1 << 5, CH = 1 << 6, CL = 1 << 7 };
static const uint8_t tabla[8] = {
    0, CH | BL, BH | AL, CH | AL, AH | CL, AH | BL, BH | CL, 0,
};
static const char *const nombre[8] = {
    "fallo", "C+ B-", "B+ A-", "C+ A-", "A+ C-", "A+ B-", "B+ C-", "fallo",
};

static void conmutar(void) {
    uint8_t h = PINC & 0x07;
    PORTD = (PORTD & 0x03) | tabla[h];     // apaga y enciende en una sola escritura
    printf("hall %u%u%u: %s\n", (h >> 2) & 1, (h >> 1) & 1, h & 1, nombre[h]);
}

ISR(PCINT1_vect) { conmutar(); }

int main(void) {
    uart_iniciar();
    DDRD |= 0xFC;                          // PD2-PD7: puertas
    PORTC |= 0x07;                         // pull-up en los Hall
    PCICR = _BV(PCIE1);
    PCMSK1 = _BV(PCINT8) | _BV(PCINT9) | _BV(PCINT10);
    conmutar();
    sei();
    for (;;) {}
}
```

```text
hall 101: A+ B-
hall 100: A+ C-
hall 110: B+ C-
hall 010: B+ A-
hall 011: C+ A-
hall 001: C+ B-
hall 101: A+ B-
hall 111: fallo
```

La salida del banco es esta (sin anotaciones en el código, porque la imprime siempre la misma línea). En la secuencia correcta solo cambia un sensor cada vez; si cambiaran dos casi a la vez, por un sensor algo desplazado, durante unos microsegundos aparecería un código intermedio que encendería el par equivocado. Por eso los firmwares serios filtran los Hall o comprueban que el código nuevo es el **siguiente** de la secuencia, y por eso este programa escribe las seis puertas en una sola instrucción.

En un motor real, además, la tabla no se escribe tal cual en las puertas: el MOSFET de arriba se trocea con PWM para regular la velocidad (el ciclo de trabajo es el «acelerador»), y entre apagar uno y encender otro de la misma fase hay un tiempo muerto (capítulo 8). Lo de este programa es la columna vertebral.

## La fuerza contraelectromotriz

Un motor que gira es también un generador. En cada fase de un BLDC, el imán que pasa induce una tensión proporcional a la velocidad, la **fuerza contraelectromotriz** `E = K_e · ω`. En los motores de aeromodelismo se da al revés, como **Kv**: revoluciones por minuto por voltio, sin carga. Es la misma constante: en unidades del SI, `K_e = 60 / (2π · Kv)` voltios por radián por segundo, y la constante de par `K_t` (newton-metro por amperio) tiene el mismo valor numérico.

```python
import math

def ke(kv):
    return 60 / (2 * math.pi * kv)          # V·s/rad, igual a Kt en N·m/A

kv = 1000                                   # un motor de ejemplo de 1000 rpm/V
print(round(ke(kv) * 1000, 3), "mV·s/rad")  # => 9.549 mV·s/rad
print(round(11.1 * kv), "rpm en vacío con 3 celdas de litio")  # => 11100 rpm en vacío con 3 celdas de litio
print(round(ke(kv) * 20, 3), "N·m con 20 A")  # => 0.191 N·m con 20 A
```

Esa tensión manda en todo. Fija la velocidad máxima: en vacío, el motor acelera hasta que su fuerza contraelectromotriz iguala casi la alimentación, y la corriente que queda es la de las pérdidas. Fija la corriente: con carga, la diferencia entre la alimentación y E, dividida por la resistencia del bobinado, es la corriente que da el par. Y explica el peligro del **arranque**: parado, E vale cero y solo la resistencia del bobinado (decenas de miliohmios en un motor de dron) limita la corriente; por eso el ESC arranca con un ciclo de trabajo pequeño y limita la corriente.

## Sin sensores

Los sensores Hall cuestan dinero, cables y fiabilidad, y en un dron o un ventilador sobran: la fuerza contraelectromotriz **dice dónde está el rotor**. En cada paso, una fase flota; su tensión es la fuerza contraelectromotriz que el imán induce en ella, que cruza por cero (respecto al punto neutro) justo a mitad del sector, 30° eléctricos después de la conmutación anterior. El firmware mide la fase flotante con un comparador o el ADC, detecta ese **paso por cero** y programa la conmutación siguiente 30° más tarde. Como no sabe cuánto tiempo son 30° a priori, lo estima: la mitad del tiempo entre los dos últimos pasos por cero, que están separados 60°.

El neutro de la estrella no suele estar accesible: se reconstruye con tres resistencias iguales desde las tres fases (un **neutro virtual**), o se compara con la mitad de la alimentación. Y la fase flotante no es una señal limpia: el PWM la trocea y la desmagnetización de la bobina recién apagada da un pico al principio del sector, así que se mide en el centro del PWM y se ignora un rato después de cada conmutación.

Este programa simula la detección mientras el motor acelera: los sectores duran al principio 1 ms y cada uno un 2 % menos que el anterior. La fase flotante sube en rampa de −1 a +1 durante el sector (la forma trapezoidal de un BLDC), y el firmware la muestrea cada 25 µs (un PWM de 40 kHz), detecta el cambio de signo y programa la conmutación:

```c
#include <math.h>
#include <stdio.h>

int main(void) {
    double t_conm = 0.0, sector = 1e-3, t_zc_ant = -0.5e-3;   // el primer cruce, supuesto
    double peor = 0.0, ultimo_error = 0.0;
    const double muestreo = 25e-6;
    for (int paso = 0; paso < 12; paso++) {
        // La fase flotante va de -1 a +1 a lo largo del sector: cruza por cero a la mitad.
        double t = t_conm + muestreo, v_ant = -1.0, t_zc = 0.0;
        for (;; t += muestreo) {
            double v = -1.0 + 2.0 * (t - t_conm) / sector;
            if (v_ant < 0.0 && v >= 0.0) { t_zc = t; break; }
            v_ant = v;
        }
        double siguiente = t_zc + (t_zc - t_zc_ant) / 2.0;        // 30° estimados
        double ideal = t_conm + sector;                            // la que tocaba
        ultimo_error = (siguiente - ideal) * 1e6;
        if (paso > 1 && fabs(ultimo_error) > peor) peor = fabs(ultimo_error);
        t_zc_ant = t_zc;
        t_conm = ideal;                    // el motor real conmuta donde toca
        sector *= 0.98;                    // y va acelerando
    }
    printf("peor error tras arrancar: %.1f us\n", peor);  // => peor error tras arrancar: 33.3 us
    printf("error en el paso 12: %.1f us de %.0f us\n", ultimo_error, sector / 0.98 * 1e6);  // => error en el paso 12: 32.8 us de 801 us
    return 0;
}
```

El error es del orden de una muestra (25 µs) más lo que acelera el motor entre la medida y la conmutación: la estimación usa el sector anterior, un 2 % más largo. Unos 2,5° eléctricos en un sector de 60°: aceptable. Con aceleraciones más bruscas el error crece, y si pasa de unos 30° el motor pierde el sincronismo. Por eso los ESC sin sensores no pueden arrancar con este método: parado no hay fuerza contraelectromotriz que medir. Arrancan **a ciegas**, conmutando como un paso a paso a una velocidad creciente, hasta que la fuerza contraelectromotriz es lo bastante grande para engancharse a ella. Si el motor está frenado por la carga (una hélice atascada), el arranque falla y el ESC lo reintenta.

## Qué hace un ESC

Un **ESC** (*electronic speed controller*) de dron o de aeromodelo junta todo lo de este capítulo:

- Un **microcontrolador**, a menudo de 32 bits (capítulo 28 de *Electrónica digital*), con comparadores para detectar los pasos por cero.
- **Seis MOSFET** de canal N en tres semipuentes, con sus **drivers** de lado alto con *bootstrap* (capítulo 8), porque el MOSFET de arriba de cada fase necesita una puerta por encima de la alimentación.
- Medida de **corriente** y de tensión de la batería, para limitar el arranque y cortar cuando la batería baja (la protección de sobredescarga del capítulo 23, que en una batería de dron sin BMS es la única).
- La **entrada de mando**: tradicionalmente un impulso de 1 a 2 ms repetido, el de los servos de aeromodelismo; hoy, protocolos digitales.
- Condensadores de entrada de baja ESR muy cerca de los MOSFET, por lo mismo que en el buck del capítulo 14: la corriente del puente es pulsante y el cable de la batería tiene inductancia (capítulo 26).

La conmutación en seis pasos tiene un defecto: el par ondula en cada conmutación, porque la corriente salta de una fase a otra. Los controladores de gama alta usan **control vectorial** (FOC, *field-oriented control*): miden las corrientes de las tres fases, las transforman a un sistema de referencia que gira con el rotor y regulan con dos PID la componente que da par y la que no, generando corrientes senoidales en las tres fases. Es lo mismo que los micropasos de un paso a paso, pero en lazo cerrado y con una transformación de coordenadas en cada ciclo de PWM; por eso necesita un microcontrolador de 32 bits.

Un aviso de mesa: un motor de dron con la hélice puesta corta. Las pruebas de un ESC se hacen **sin hélice** y con el motor sujeto.

## En la mesa

Vas a mover un paso a paso bipolar NEMA 17 de 200 pasos por vuelta con un módulo DRV8825, una fuente de 12 V (el DRV8825 pide al menos 8,2 V en su entrada de motor) y el ATmega dando los impulsos de STEP con el programa de la rampa. Antes de conectar el motor:

1. Mira la corriente nominal de tu motor (en su hoja o en su etiqueta) y el valor de las resistencias de medida del módulo. Calcula `VREF = 5 · R_SENSE · I`; con 0,1 Ω y 1 A, 0,5 V.
2. Alimenta solo el módulo (sin motor) y ajusta el potenciómetro midiendo VREF con el multímetro entre su cursor y masa. Usa un destornillador de plástico si puedes: rozar con uno metálico otro pin de la placa puede quemarla.
3. **Nunca** conectes ni desconectes el motor con el driver alimentado: la corriente de las bobinas no puede cortarse de golpe (capítulo 10) y el pico destruye el driver.
4. Conecta las dos fases. Para saber qué cables son una fase, mide la resistencia entre ellos sin alimentar: unos pocos ohmios entre los dos cables de una misma bobina, circuito abierto entre bobinas distintas.

Con el motor girando, comprueba:

- En paso completo (MODE a 000), 200 impulsos dan una vuelta. Con 1/16 (MODE2 a 1), hacen falta 3200, y el giro se oye mucho más suave.
- La rampa del programa termina en 2000 pasos por segundo: en paso completo, 10 vueltas por segundo. Si el motor se queda vibrando sin girar al acelerar, baja la aceleración o la velocidad final; si arranca bien pero se para al llegar a la velocidad máxima, sube la tensión (hasta los 24 V que aguante tu fuente) o baja la velocidad: es el límite de par de la sección anterior.
- El driver y el motor se calientan, incluso parado: el DRV8825 mantiene la corriente en las bobinas para sujetar el rotor. Un motor a 60–70 °C (no se puede tener el dedo encima) es normal para muchos paso a paso; el driver necesita su disipador si pasas de un amperio.

## Avería

Montas el NEMA 17 con el DRV8825 en paso completo y el programa de la rampa. El motor zumba y vibra en el sitio, a veces da un paso adelante y otro atrás, pero no gira. Mides:

- VREF: 0,5 V, lo calculado.
- La resistencia entre los cables del motor, en el orden en que están en el conector del driver (1A, 1B, 2A, 2B): entre 1A y 1B, circuito abierto; entre 1A y 2A, 2,8 Ω; entre 1B y 2B, 2,8 Ω.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Una bobina tiene que ir entre 1A y 1B (las dos salidas de un puente H) y la otra entre 2A y 2B. Las medidas dicen que las bobinas están entre 1A y 2A y entre 1B y 2B: los cables están **cruzados entre fases**. Cada puente H del driver ve un extremo de cada bobina, y la corriente que manda la «fase A» del driver atraviesa las dos bobinas en serie, cerrándose por el otro puente. Los dos puentes se pelean por las mismas bobinas: el campo no gira, oscila, y el rotor vibra en el sitio.

La solución es intercambiar los cables 1B y 2A del conector, para que cada bobina quede en su puente. Si después el motor gira al revés de lo que querías, basta con invertir una sola bobina (cambiar 1A por 1B) o la señal DIR.

Es una avería frecuentísima porque los colores de los cables no son estándar entre fabricantes de motores, y la regla de medir la resistencia antes de conectar la evita en un minuto.
</details>

## Resumen

- Paso a paso y BLDC no tienen escobillas: la electrónica decide qué corriente lleva cada bobina del estator.
- Un paso a paso híbrido de dos fases da 200 pasos por vuelta; cada fase bipolar necesita un puente H. Los micropasos alimentan las fases con un coseno y un seno en escalera; el DRV8825 lleva la tabla dentro y avanza un micropaso por cada flanco de STEP.
- El driver regula la corriente troceando una tensión alta: compara la caída en una resistencia de medida con VREF (`I = VREF / (5 · R_SENSE)` en el DRV8825), con decaimiento lento, rápido o mixto. La velocidad máxima crece con la tensión de alimentación.
- Un paso a paso pierde pasos si se le pide velocidad de golpe: se acelera con una rampa, que la recurrencia de Austin calcula con una división por paso.
- Un BLDC conmuta en seis pasos: una fase arriba, otra abajo y una flotando, elegidas por la posición del rotor que dan los Hall o la fuerza contraelectromotriz. La tabla de conmutación no debe encender nunca los dos MOSFET de una fase.
- La fuerza contraelectromotriz es proporcional a la velocidad (Kv); fija la velocidad en vacío y la corriente con carga. Sin sensores se detecta su paso por cero en la fase flotante y se conmuta 30° más tarde; el arranque se hace a ciegas.
- Un ESC junta microcontrolador, seis MOSFET con drivers de *bootstrap*, medidas de corriente y tensión y la entrada de mando; los buenos usan control vectorial.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué el DRV8825 alimenta las dos fases al 71 % en paso completo y no al 100 %?</summary>

Porque en paso completo las dos fases conducen a la vez, y el par depende del **módulo** del campo, que es la suma vectorial de las dos corrientes:

```python
print(round((0.71**2 + 0.71**2) ** 0.5, 2), round((1.0**2 + 1.0**2) ** 0.5, 2))  # => 1.0 1.41
```

Con el 71 % en cada fase, el módulo es 1, el mismo que en cualquier micropaso (coseno y seno). Así, cambiar de modo no cambia el par ni el calor, y la corriente ajustada con VREF vale para todos los modos. Con el 100 % en las dos, el par sería un 41 % mayor, pero también la disipación (el doble de `I²R`) y el motor se calentaría más de lo que su corriente nominal permite.
</details>

<details class="ej" markdown="1">
<summary>2. Un motor de dron de 2300 Kv con una batería de 4 celdas de ion de litio (14,8 V nominales) tiene una resistencia de bobinado de 60 mΩ. ¿Cuánta corriente pediría si el ESC le aplicara toda la tensión parado? ¿Y a 25.000 rpm?</summary>

Parado no hay fuerza contraelectromotriz; girando, `E = rpm / Kv`:

```python
v, kv, r = 14.8, 2300, 0.060
print(round(v / r))  # => 247
e = 25000 / kv
print(round(e, 2), round((v - e) / r, 1))  # => 10.87 65.5
```

Parado, 247 A: ningún ESC pequeño lo aguanta, y la batería tampoco. A 25.000 rpm, la fuerza contraelectromotriz se lleva 10,9 V y quedan 65 A. Por eso el ESC arranca con un ciclo de trabajo pequeño, sube a medida que el motor acelera y limita la corriente: la tensión efectiva que ve el motor (ciclo de trabajo por tensión de la batería) tiene que ir solo un poco por delante de su fuerza contraelectromotriz.
</details>

<details class="ej" markdown="1">
<summary>3. Una impresora 3D empieza a fallar: algunas capas salen desplazadas en el eje X, sobre todo en las piezas grandes con movimientos rápidos. ¿Qué compruebas, por orden?</summary>

Las capas desplazadas son **pasos perdidos**: el motor no siguió los impulsos y nadie se enteró, porque no hay sensor. Por orden de probabilidad y facilidad:

1. **Mecánica**: una correa floja, una polea con el tornillo suelto, algo que roza. Mover el carro a mano con el motor desconectado lo dice en un minuto.
2. **Temperatura del driver**: si el DRV8825 se calienta demasiado, entra en su protección térmica y corta un instante. Tocar el disipador (con cuidado) o mirar si los fallos aparecen tras un rato largo de impresión.
3. **Corriente**: VREF desajustado o en la zona imprecisa por debajo de 1 V (con resistencias de 0,1 Ω). Medir VREF y, si hace falta, subirlo dentro de lo que el motor admite.
4. **Aceleración y velocidad** del firmware: si los fallos están en los movimientos más rápidos, el par no llega a esa velocidad con esa tensión. Bajar la aceleración de X o la velocidad máxima, o subir la tensión de alimentación si la placa lo admite.

La causa eléctrica más típica es la 3 o la 4; la más frecuente de todas, la 1.
</details>
