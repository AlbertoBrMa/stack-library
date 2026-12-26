# Cascada y prealimentación

Un PID mira un error y empuja. Todo lo que pasa dentro de la planta lo descubre tarde, cuando ya ha movido la salida: si la fuente del motor baja de 12 a 9 V, el lazo de velocidad no se entera hasta que el motor ha perdido velocidad; si le pides que acelere, empuja con todo lo que tiene sin saber que la reductora aguanta un par máximo; si sabes de antemano que la consigna va a subir en rampa, el PID no lo sabe y la persigue con retraso. Las dos herramientas de este capítulo le dan al controlador la información que le falta: la **cascada** mete un lazo rápido dentro del lento para que vigile una variable intermedia (la corriente dentro de la velocidad, la velocidad dentro de la posición), y la **prealimentación** (*feedforward*) actúa sobre lo que ya se conoce, una perturbación que se mide o una consigna que se ha planificado, sin esperar a que aparezca el error.

El ejemplo central es el motor de referencia de *Electrónica de potencia* (capítulo 9) con un encoder: corriente, velocidad y posición, cada lazo dentro del siguiente, con un perfil trapezoidal de posición y su prealimentación. Todo se prueba con el motor simulado en C. La práctica de la mesa vuelve a la planta térmica, con una prealimentación sencilla y muy útil: la de la tensión de la fuente. El capítulo 28 monta el lazo de velocidad y posición en el ATmega.

## Lo que un solo lazo no puede hacer

El motor de referencia tiene una reductora de 187,7:1 que, según su hoja de datos, admite como mucho 1,24 N·m en el eje de salida (capítulo 9 de *Potencia*). Con el rendimiento de 0,72, eso es un par en el eje del motor, y con k = 0,0218 N·m/A, una corriente:

```python
import cmath
import math

R, L, K, J, D = 4.33, 2.34e-3, 0.0218, 1.6e-6, 1.4e-6   # el motor de referencia
TF, REDUCTORA, REND = 2.5e-3, 187.7, 0.72

par_max = 1.24 / (REDUCTORA * REND)                  # N·m en el eje del motor
print(round(par_max * 1000, 3), round(par_max / K, 3), round(TF / K, 3), round(12 / R, 2))  # => 9.175 0.421 0.115 2.77
```

**0,42 A**: por encima, la reductora sufre. Y la corriente de arranque a 12 V, con el rotor parado, son 2,77 A: seis veces y media más. El capítulo 11 de *Potencia* lo resolvía con una rampa del ciclo de trabajo y una protección que recortaba la tensión si la corriente medida pasaba de un umbral. Funciona, pero es un parche: la rampa es fija (lenta de más con poca carga, rápida de más con mucha) y el recorte llega cuando ya ha pasado.

Ahora, un lazo de velocidad «de libro»: un PI que mide la velocidad con el encoder cada milisegundo y manda la tensión del puente. Con el modelo de primer orden del capítulo 19 (la constante mecánica τm = R·J/k² = 14,6 ms domina), el cero del PI se pone sobre el polo mecánico, Ti = τm, y Kp se elige para cruzar a 30 Hz. Ante un escalón de consigna de 0 a 300 rad/s, la simulación de más abajo da un pico de **2,53 A** en el motor: la corriente de arranque casi entera, porque el PI ve un error enorme y pide 12 V. Y si la fuente cae de 12 a 9 V con el motor a 300 rad/s, la velocidad baja **23 rad/s** antes de que el lazo la recupere, porque la caída de tensión tiene que convertirse primero en corriente, luego en par y luego en velocidad para que el PI la vea.

Los dos problemas tienen la misma causa: el controlador no ve la corriente. La cura es dejarle verla.

## La cascada

Un lazo en **cascada** es un lazo cuya salida no va al actuador, sino a la consigna de otro lazo más rápido que lo envuelve por dentro. Para el motor, con tres variables medibles, la cascada completa tiene tres lazos:

![Diagrama de bloques de la cascada de tres lazos del motor, dibujados como tres recuadros, uno dentro de otro. En una fila, de izquierda a derecha: el controlador P de posición, el PI de velocidad, el PI de corriente (al que se suma k·ω, la fuerza contraelectromotriz prealimentada), el puente H, que da d·12 V, y el motor con su encoder. Entre el P y el PI de velocidad viaja la consigna de velocidad ωref; entre el PI de velocidad y el de corriente, la consigna de corriente iref. El recuadro más interno, el lazo de corriente, de 500 Hz, encierra el PI de corriente, el puente y el motor, y su realimentación es la corriente medida con el shunt, que vuelve del motor al PI de corriente. El recuadro intermedio, el lazo de velocidad, de 30 Hz, añade el PI de velocidad, y su realimentación es la velocidad, calculada por diferencias del encoder. El externo, el lazo de posición, de 5 Hz, añade el P, y su realimentación es la posición en cuentas del encoder. Arriba, fuera de los lazos, un generador de perfiles trapezoidal da la consigna de posición al P y, con flechas discontinuas, la velocidad del perfil al PI de velocidad y la corriente (J·a + Tf)/k al PI de corriente: las prealimentaciones.](figures/25-cascade.svg "Corriente dentro de velocidad dentro de posición: cada lazo cruza unas diez veces más abajo que el que lleva dentro")

- El **lazo de corriente**, el más interno, recibe una consigna de corriente y mueve la tensión del puente para que la corriente medida la siga. Visto desde fuera, el motor se convierte en una «fuente de par»: le pides corriente y te la da.
- El **lazo de velocidad** mide la velocidad y da la consigna de corriente. Su salida se limita a ±0,42 A: el límite de la reductora deja de ser una protección que corta y pasa a ser una propiedad del lazo.
- El **lazo de posición**, el externo, mide la posición y da la consigna de velocidad, limitada a la velocidad máxima que quieras permitir.

La regla que hace funcionar la cascada es la **separación de anchos de banda**: cada lazo interno tiene que ser bastante más rápido que el que lo envuelve, de cinco a diez veces en frecuencia de cruce. Así, desde el lazo externo, el interno es casi una ganancia de 1 con un retraso pequeño: el lazo de velocidad «ve» un motor al que le pides corriente y la tiene al instante, y se diseña como si la parte eléctrica no existiera. Si los dos lazos cruzan cerca, sus retrasos de fase se suman en la misma zona de frecuencias y el conjunto pierde margen, aunque cada uno por separado fuera estable (lo comprobarás en el ejercicio 2).

El otro requisito es práctico: la variable intermedia tiene que **medirse**, y deprisa. La velocidad sale del mismo encoder que la posición, gratis. La corriente necesita un shunt y un ADC que la vean sin el filtro de 1 ms del capítulo 11 de *Potencia*: un filtro así es un polo a 160 Hz que impide cerrar un lazo de corriente a 500 Hz. Hace falta muestrear el shunt sincronizado con el PWM, en el centro del pulso, con un amplificador delante (lo que el capítulo 11 de *Potencia* deja para «Para ir más allá»). Este capítulo simula los tres lazos con esa medida ideal; el capítulo 28, con el hardware del capítulo 11, monta solo los dos de fuera y deja la corriente en una protección, y dice por qué.

## El lazo de corriente

La planta del lazo de corriente es la parte eléctrica del motor, 1/(L·s + R), con la fuerza contraelectromotriz k·ω como perturbación: cambia despacio, con la velocidad. Un PI con su cero sobre el polo eléctrico, Ti = L/R = 0,54 ms, deja una ganancia de lazo que es un integrador puro, Kp/(L·s), y Kp = L·ωc fija el cruce. Muestreando cada 100 µs (10 kHz, una muestra cada dos periodos del PWM de 20 kHz), con retardo de cálculo de una muestra más el medio periodo del retenedor (capítulo 24), el margen de fase con un cruce de 500 Hz:

```python
wci = 2 * math.pi * 500
kp_i, ki_i = L * wci, R * wci                         # V/A y V/(A·s)
TS_I = 100e-6
print(round(kp_i, 2), round(ki_i), round(ki_i * TS_I, 3))  # => 7.35 13603 1.36

def margen(lazo, lo, hi):
    """Cruce de 0 dB (por bisección logarítmica) y margen de fase de una ganancia de lazo.
    lazo(f) devuelve la parte racional y el retardo total, para sumar la fase sin saltos."""
    for _ in range(100):
        m = math.sqrt(lo * hi)
        lo, hi = (m, hi) if abs(lazo(m)[0]) > 1 else (lo, m)
    racional, retardo = lazo(lo)
    return round(lo, 1), round(180 + math.degrees(cmath.phase(racional)) - 360 * lo * retardo, 1)

def lazo_corriente(f):
    s = 2j * math.pi * f
    return (kp_i + ki_i / s) / (L * s + R), 1.5 * TS_I

print(margen(lazo_corriente, 1, 1e5))  # => (500.0, 63.0)
```

Cruza a 500 Hz con 63° de margen: el retardo de 150 µs se come 27° de los 90° del integrador. Cerrado, el lazo de corriente se parece a un primer orden de constante 1/ωc = 0,32 ms: es lo que verá el lazo de velocidad.

La fuerza contraelectromotriz sigue ahí: mientras el motor acelera, k·ω crece y el PI tiene que compensarla con su integral, que va siempre un poco por detrás. Pero k·ω **se conoce**: la velocidad se mide y k está en la hoja de datos. Sumar k·ω medida a la salida del PI es la primera **prealimentación** del capítulo: la tensión que hace falta para vencer la fuerza contraelectromotriz se da directamente, y al PI solo le queda la parte que el modelo no explica. Con una consigna fija de 0,3 A y el motor acelerando, el error de corriente medio pasa de 3,7 mA (un 1,2 %) a prácticamente cero con la prealimentación. Es poco, porque un integrador a 500 Hz persigue bien una rampa lenta; en un motor más rápido, o con un lazo de corriente más lento, la diferencia crece.

## El lazo de velocidad

Con el lazo de corriente cerrado, la planta del lazo de velocidad es el par k·i_ref actuando sobre la inercia: k/(J·s + D), casi un integrador (D/J = 0,9 s⁻¹ es despreciable en la zona de cruce), por el lazo de corriente, que a 30 Hz apenas resta fase. Un integrador puro con un PI se suele sintonizar con el cero una octava larga por debajo del cruce (Ti = 4/ωc) para que el PI no quite más de unos 14° de fase, y Kp = J·ωc/k para que el módulo valga 1 en ωc. La velocidad se mide por diferencias de cuentas del encoder cada milisegundo, lo que añade otro medio periodo de retardo (la diferencia mide la velocidad media del último milisegundo, centrada medio milisegundo atrás):

```python
wcw = 2 * math.pi * 30
kp_w, ti_w = J * wcw / K, 4 / wcw                    # A·s/rad y s
TS_W = 1e-3

def lazo_velocidad(f):
    s = 2j * math.pi * f
    pi = kp_w * (1 + 1 / (ti_w * s))
    return pi / (s / wci + 1) * K / (J * s + D), 1.5 * TS_W

print(round(kp_w, 5), round(ti_w * 1000, 1), margen(lazo_velocidad, 1, 1e4))  # => 0.01383 21.2 (30.8, 56.4)
print(round(2 * math.pi / 2000 / TS_W, 2), round(kp_w * 2 * math.pi / 2000 / TS_W * 1000, 1))  # => 3.14 43.5
```

Cruza a 31 Hz con 56° de margen. La segunda línea es la otra cara de medir la velocidad con un encoder: con 2000 cuentas por vuelta y un milisegundo entre lecturas, una cuenta de diferencia son **3,14 rad/s**, y la velocidad medida va a saltos de ese tamaño. Multiplicado por Kp, cada salto son 43,5 mA de consigna de corriente: el ruido de cuantización del encoder es al lazo de velocidad lo que el del NTC era al PID térmico del capítulo 24. A 300 rad/s, la velocidad medida alterna entre 95 y 96 cuentas por milisegundo; a 10 rad/s, entre 3 y 4, y la medida se vuelve inservible. El capítulo 26 lo arregla con un observador, y el capítulo 28 mide lo que le cuesta al ATmega contar todos esos flancos.

## El motor y la cascada, en C

El motor de la simulación es el modelo del capítulo 9 de *Potencia* promediado: el puente da una tensión igual al ciclo de trabajo por la del bus, sin el rizado del PWM, que a 20 kHz y con τe = 0,54 ms apenas mueve la corriente (el capítulo 11 de *Potencia* tiene el modelo conmutado completo). Se integra con pasos de 5 µs. El encoder cuenta cuatro flancos por línea: 2000 cuentas por vuelta del eje del motor.

```c
// archivo: motor.h
// motor.h: el motor de referencia promediado (sin el rizado del PWM) y su encoder.
#ifndef MOTOR_H
#define MOTOR_H
#include <math.h>

#define R_M 4.33        // ohmios
#define L_M 2.34e-3     // henrios
#define K_M 0.0218      // V·s/rad = N·m/A
#define J_M 1.6e-6      // kg·m², el rotor
#define TF_M 2.5e-3     // N·m, fricción seca
#define D_M 1.4e-6      // N·m·s, fricción viscosa
#define REDUCTORA 187.7
#define RENDIMIENTO 0.72
#define CUENTAS 2000    // encoder de 500 líneas, contado por cuatro
#define DT_MOTOR 5e-6   // s
#define PI_ 3.14159265358979323846   // M_PI no es de C17 estricto

typedef struct { double i, w, theta, par_salida; } motor_t;   // A, rad/s, rad; N·m en la salida

static inline void motor_avanzar(motor_t *m, double v, double t) {
    for (double h = 0; h < t - 1e-12; h += DT_MOTOR) {
        double roce = TF_M * tanh(m->w / 2) + D_M * m->w + m->par_salida / (REDUCTORA * RENDIMIENTO);
        m->i += (v - R_M * m->i - K_M * m->w) / L_M * DT_MOTOR;
        m->w += (K_M * m->i - roce) / J_M * DT_MOTOR;
        m->theta += m->w * DT_MOTOR;
    }
}

static inline long motor_cuentas(const motor_t *m) { return (long)floor(m->theta * CUENTAS / (2 * PI_)); }
#endif
```

El mismo PI sirve para los tres lazos: con su pinza (capítulo 24) y una entrada para la prealimentación, que se suma antes de saturar para que el anti-windup vea la salida completa:

```c
// archivo: pi.h
// pi.h: un PI de posición con prealimentación y pinza, para cualquier lazo del capítulo.
#ifndef PI_H
#define PI_H

typedef struct { double kp, ki, umin, umax, i; } pi_t;   // ki = Kp·Ts/Ti, por muestra

static inline double pi_paso(pi_t *c, double e, double ff) {
    double v = c->kp * e + c->i + ff;
    double u = v < c->umin ? c->umin : (v > c->umax ? c->umax : v);
    double di = c->ki * e;
    if (v == u || (v > u) != (di > 0)) c->i += di;    // pinza
    return u;
}
#endif
```

Y los dos controladores de velocidad que se van a comparar: la cascada (velocidad cada milisegundo, corriente cada 100 µs, con la prealimentación de k·ω) y el lazo simple (velocidad a tensión, cada milisegundo). Los dos miden la velocidad igual, por diferencias del encoder:

```c
// archivo: lazos.h
// lazos.h: la cascada velocidad-corriente y el lazo simple de velocidad, alrededor del motor.
#ifndef LAZOS_H
#define LAZOS_H
#include "motor.h"
#include "pi.h"

#define TS_I 100e-6     // lazo de corriente: 10 kHz
#define TS_W 1e-3       // lazo de velocidad: 1 kHz
#define I_LIM 0.421     // A: el par máximo de la reductora

typedef struct { motor_t m; pi_t ci, cw; double vbus, w_med; long cuentas_ant; } lazo_t;

static inline void puente(motor_t *m, double v, double vbus, double t) {
    double d = v / 12;                         // el firmware supone 12 V en el bus
    d = d > 1 ? 1 : (d < -1 ? -1 : d);
    motor_avanzar(m, d * vbus, t);
}

static inline void medir_velocidad(lazo_t *z) {
    long c = motor_cuentas(&z->m);
    z->w_med = (c - z->cuentas_ant) * 2 * PI_ / CUENTAS / TS_W;
    z->cuentas_ant = c;
}

static inline lazo_t cascada_nueva(void) {
    double wci = 2 * PI_ * 500, wcw = 2 * PI_ * 30, kpw = J_M * wcw / K_M;
    return (lazo_t){.ci = {L_M * wci, R_M * wci * TS_I, -12, 12, 0},
                    .cw = {kpw, kpw * TS_W / (4 / wcw), -I_LIM, I_LIM, 0}, .vbus = 12};
}

// Un milisegundo de cascada: velocidad una vez, corriente diez. iff: corriente prealimentada.
static inline void cascada_ms(lazo_t *z, double wref, double iff) {
    medir_velocidad(z);
    double iref = pi_paso(&z->cw, wref - z->w_med, iff);
    for (int k = 0; k < 10; k++) {
        double v = pi_paso(&z->ci, iref - z->m.i, K_M * z->w_med);   // + k·ω prealimentada
        puente(&z->m, v, z->vbus, TS_I);
    }
}

static inline lazo_t simple_nuevo(void) {
    double wcw = 2 * PI_ * 30, tm = R_M * J_M / (K_M * K_M), kp = wcw * K_M * tm;
    return (lazo_t){.cw = {kp, kp * TS_W / tm, -12, 12, 0}, .vbus = 12};
}

static inline void simple_ms(lazo_t *z, double wref) {
    medir_velocidad(z);
    puente(&z->m, pi_paso(&z->cw, wref - z->w_med, 0), z->vbus, TS_W);
}
#endif
```

Tres pruebas con los dos: un escalón de consigna de 0 a 300 rad/s, una caída del bus de 12 a 9 V con el motor ya a 300 rad/s, y un par de carga de 0,5 N·m en el eje de salida, también de golpe:

```c
#include <stdio.h>
#include "lazos.h"

typedef enum { ESCALON, BUS, CARGA } prueba_t;

// 300 ms para llegar a 300 rad/s; luego, la perturbación y 300 ms más.
static void probar(const char *nombre, int cascada, prueba_t prueba) {
    lazo_t z = cascada ? cascada_nueva() : simple_nuevo();
    double ipico = 0, wmin = 1e9, t90 = 0;
    for (int k = 0; k < 600; k++) {
        if (k == 300 && prueba == BUS) z.vbus = 9;
        if (k == 300 && prueba == CARGA) z.m.par_salida = 0.5;
        if (cascada) cascada_ms(&z, 300, 0); else simple_ms(&z, 300);
        if (fabs(z.m.i) > ipico) ipico = fabs(z.m.i);
        if (t90 == 0 && z.m.w > 270) t90 = k + 1;
        if (k >= 300 && z.m.w < wmin) wmin = z.m.w;
    }
    if (prueba == ESCALON) printf("%s: pico de %.2f A, 90 %% en %.0f ms\n", nombre, ipico, t90);
    else printf("%s: la velocidad baja hasta %.1f rad/s\n", nombre, wmin);
}

int main(void) {
    probar("escalon, simple", 0, ESCALON);  // => escalon, simple: pico de 2.53 A, 90 % en 22 ms
    probar("escalon, cascada", 1, ESCALON);  // => escalon, cascada: pico de 0.42 A, 90 % en 67 ms
    probar("bus a 9 V, simple", 0, BUS);  // => bus a 9 V, simple: la velocidad baja hasta 277.3 rad/s
    probar("bus a 9 V, cascada", 1, BUS);  // => bus a 9 V, cascada: la velocidad baja hasta 297.9 rad/s
    probar("carga, simple", 0, CARGA);  // => carga, simple: la velocidad baja hasta 292.1 rad/s
    probar("carga, cascada", 1, CARGA);  // => carga, cascada: la velocidad baja hasta 289.9 rad/s
}
```

![Dos gráficas, una encima de otra, de 0 a 100 milisegundos, de un escalón de consigna de velocidad de 0 a 300 rad/s. Arriba, la velocidad: el lazo simple llega al 90 % a los 22 ms, sin sobrepico apreciable; la cascada sube en línea recta, con pendiente constante, y llega al 90 % a los 67 ms, sin sobrepico. Una línea discontinua marca la consigna de 300 rad/s. Abajo, la corriente del motor: el lazo simple pega un pico de unos 2,5 A en los primeros milisegundos y cae; la cascada se queda plana en 0,42 A, el límite de la reductora (línea discontinua), mientras acelera, y baja a unos 0,13 A al llegar.](figures/25-speed-step.svg "Escalón de velocidad: el lazo simple pide la corriente de arranque; la cascada acelera con la corriente justa que aguanta la reductora")

Lo que enseña cada par:

- **El escalón.** El lazo simple llega antes (22 ms frente a 67), pero con 2,53 A de pico: seis veces el par que admite la reductora. La cascada acelera con la corriente clavada en 0,42 A, es decir, con el par máximo permitido, y la velocidad sube en recta. Más lento, pero el más rápido posible sin romper nada: con la corriente limitada, la aceleración máxima es (k·0,42 − Tf)/J, unos 4200 rad/s², y 270 rad/s piden 64 ms. El lazo de velocidad no ha tenido que saber nada de la reductora: lo sabe el límite de su salida.
- **La caída del bus.** La cascada apenas lo nota (2 rad/s): en cuanto la tensión baja, la corriente cae, y el lazo de corriente, que mira cada 100 µs y cruza a 500 Hz, la recupera antes de que la velocidad se entere. El lazo simple pierde 23 rad/s, diez veces más. Es la ventaja de libro de la cascada: **las perturbaciones que entran por el lazo interno las corrige el lazo interno**, mucho más deprisa.
- **La carga.** Aquí no hay ventaja (290 frente a 292 rad/s): un par en el eje entra por la parte mecánica, que es la planta del lazo de velocidad, y los dos lazos de velocidad cruzan a 30 Hz. Las perturbaciones que entran por el lazo externo las corrige el externo, con cascada o sin ella.

## El lazo de posición

Con el lazo de velocidad cerrado, la posición es la integral de la velocidad: la planta del lazo de posición es un integrador, 1/s, por el lazo de velocidad. Un integrador ya da error permanente cero ante una consigna fija, así que el controlador de posición suele ser **un proporcional**: velocidad pedida = Kp·(posición pedida − posición medida). ¿Y la fricción, que en una planta integradora deja un error permanente con un P? La compensa la integral del lazo de velocidad, que está dentro: para que la velocidad sea cero con un par de fricción, el PI de velocidad encuentra solo la corriente que lo vence. Poner otra integral en la posición añadiría 90° de retraso más a un lazo que no la necesita.

Con Kp = 2π·5 s⁻¹, el lazo de posición cruza a unos 5 Hz, seis veces por debajo del de velocidad:

```python
kp_p = 2 * math.pi * 5

def lazo_posicion(f):
    s = 2j * math.pi * f
    t, retardo = lazo_velocidad(f)
    tw = t * cmath.exp(-s * retardo)
    return kp_p * tw / (1 + tw) / s, 0.0      # el lazo de velocidad cerrado, por el integrador

print(margen(lazo_posicion, 0.1, 1000))  # => (5.5, 86.2)
```

86° de margen: el lazo de velocidad cerrado es casi un 1 a 5 Hz. La posición se mide en cuentas del eje del motor, y como la reductora divide por 187,7, una cuenta son 0,00096° del eje de salida: una resolución enorme que el juego de los engranajes (que en una reductora como esta suele ser de una fracción de grado) deja en papel mojado. El capítulo 28 vuelve sobre ello.

## Perfiles y prealimentación de la consigna

¿Qué consigna de posición se le da al lazo? Lo más sencillo es un escalón: «ve a 90°». El lazo de posición pide entonces Kp·error, que con 90° de salida (295 rad del motor) es una velocidad de 9300 rad/s, recortada al límite de 400 rad/s; el lazo de velocidad pide aceleración máxima, recortada a 0,42 A; y al acercarse, la proporcional va reduciendo la velocidad. Funciona, y bien, gracias a los límites. Pero el movimiento lo deciden las saturaciones: no se sabe de antemano cuándo llegará, no se puede coordinar con otro eje, y el error de posición, enorme durante todo el trayecto, no dice nada útil.

La alternativa es un **perfil de movimiento**: una trayectoria planificada en el tiempo que el eje puede seguir. El más usado es el **trapezoidal de velocidad**: acelera con aceleración constante hasta una velocidad máxima, sigue a velocidad constante y frena con la misma aceleración, de modo que la posición es una parábola, una recta y otra parábola. Si la distancia es corta y no da tiempo a llegar a la velocidad máxima, el trapecio se queda en triángulo. Para 90° del eje de salida con 400 rad/s y 3000 rad/s² en el motor:

```python
def trapecio(distancia, vmax, amax):
    """Tiempos de aceleración y de crucero de un perfil trapezoidal (triangular si no llega a vmax)."""
    ta = vmax / amax
    if amax * ta * ta > distancia:
        ta = math.sqrt(distancia / amax)
        vmax = amax * ta
    return ta, (distancia - amax * ta * ta) / vmax

distancia = math.pi / 2 * REDUCTORA                   # 90° del eje de salida, en rad del motor
ta, tc = trapecio(distancia, 400, 3000)
i_acel = (J * 3000 + TF) / K
print(round(distancia, 1), round(ta, 3), round(tc, 3), round(2 * ta + tc, 3), round(i_acel, 3))  # => 294.8 0.133 0.604 0.87 0.335
```

0,87 s en total. Acelerar a 3000 rad/s² pide 0,22 A para la inercia y 0,115 A para la fricción: 0,335 A, por debajo de los 0,42 del límite, para que el lazo tenga margen para corregir.

Con un perfil, el lazo de posición tiene un problema nuevo: la consigna se mueve, y un P con una planta integradora sigue una rampa con un error constante, error = velocidad/Kp. A 400 rad/s y Kp = 31,4 s⁻¹, son 12,7 rad del motor: casi 4° de retraso en el eje de salida durante todo el crucero. La cura es la **prealimentación de la consigna**: si el perfil sabe a qué velocidad se mueve la consigna, se la da al lazo de velocidad directamente, y el P de posición solo corrige lo que falte. Y si sabe su aceleración, la corriente que hace falta para acelerar la inercia (J·a/k) y vencer la fricción (Tf/k) se suma a la salida del PI de velocidad. Es la línea discontinua de la figura de la cascada: cada lazo recibe del perfil lo que debería pedir, y su controlador solo trabaja con el error de modelo.

El perfil, en C:

```c
// archivo: perfil.h
// perfil.h: perfil trapezoidal de posición (rad del motor): posición, velocidad y aceleración.
#ifndef PERFIL_H
#define PERFIL_H
#include <math.h>

typedef struct { double dist, vmax, amax, ta, tc; } perfil_t;

static inline perfil_t perfil_nuevo(double dist, double vmax, double amax) {
    perfil_t p = {dist, vmax, amax, vmax / amax, 0};
    if (amax * p.ta * p.ta > dist) { p.ta = sqrt(dist / amax); p.vmax = amax * p.ta; }
    p.tc = (dist - amax * p.ta * p.ta) / p.vmax;
    return p;
}

static inline void perfil_en(const perfil_t *p, double t, double *x, double *v, double *a) {
    double fin = 2 * p->ta + p->tc;
    if (t <= 0) { *x = 0; *v = 0; *a = 0; }
    else if (t < p->ta) { *x = 0.5 * p->amax * t * t; *v = p->amax * t; *a = p->amax; }
    else if (t < p->ta + p->tc) { *x = 0.5 * p->amax * p->ta * p->ta + p->vmax * (t - p->ta); *v = p->vmax; *a = 0; }
    else if (t < fin) { double r = fin - t; *x = p->dist - 0.5 * p->amax * r * r; *v = p->amax * r; *a = -p->amax; }
    else { *x = p->dist; *v = 0; *a = 0; }
}
#endif
```

Y cuatro formas de mover 90° el eje de salida: con un escalón, con el perfil solo, con el perfil y la velocidad prealimentada, y con el perfil y la velocidad y la corriente prealimentadas. Se mide el error de seguimiento máximo (la diferencia entre el perfil y la posición medida durante el movimiento), cuánto se pasa al final, el pico de corriente y cuándo se queda dentro de 0,05° del destino, todo en grados del eje de salida:

```c
#include <stdio.h>
#include "lazos.h"
#include "perfil.h"

#define W_MAX 400.0     // rad/s, en el eje del motor

static void mover(const char *nombre, int perfil, int ff_v, int ff_i) {
    lazo_t z = cascada_nueva();
    double kp_p = 2 * PI_ * 5, dist = PI_ / 2 * REDUCTORA, g = 360 / (2 * PI_ * REDUCTORA);
    perfil_t p = perfil_nuevo(dist, W_MAX, 3000);
    double emax = 0, ipico = 0, pico = 0;
    int t_final = 0;
    for (int k = 0; k < 2000; k++) {
        double x = dist, v = 0, a = 0;
        if (perfil) perfil_en(&p, k * TS_W, &x, &v, &a);
        double pos = motor_cuentas(&z.m) * 2 * PI_ / CUENTAS;
        double wref = kp_p * (x - pos) + (ff_v ? v : 0);
        wref = wref > W_MAX ? W_MAX : (wref < -W_MAX ? -W_MAX : wref);
        double iff = ff_i ? (J_M * a + (v > 0 ? TF_M : 0)) / K_M : 0;
        cascada_ms(&z, wref, iff);
        if (perfil && fabs(x - pos) > emax) emax = fabs(x - pos);
        if (fabs(z.m.i) > ipico) ipico = fabs(z.m.i);
        if (z.m.theta > pico) pico = z.m.theta;
        if (fabs(z.m.theta - dist) * g > 0.05) t_final = k + 1;
    }
    printf("%s: seguimiento %.3f, se pasa %.3f grados, %.2f A, quieto a los %d ms\n", nombre, emax * g, (pico - dist) * g, ipico, t_final);
}

int main(void) {
    mover("escalon", 0, 0, 0);  // => escalon: seguimiento 0.000, se pasa 0.012 grados, 0.42 A, quieto a los 881 ms
    mover("perfil", 1, 0, 0);  // => perfil: seguimiento 3.887, se pasa 0.012 grados, 0.38 A, quieto a los 976 ms
    mover("perfil + v", 1, 1, 0);  // => perfil + v: seguimiento 0.085, se pasa 0.004 grados, 0.42 A, quieto a los 860 ms
    mover("perfil + v + i", 1, 1, 1);  // => perfil + v + i: seguimiento 0.014, se pasa 0.003 grados, 0.42 A, quieto a los 861 ms
}
```

![Gráfica del error de seguimiento en grados del eje de salida frente al tiempo, de 0 a 1 segundo, durante un movimiento de 90° con un perfil trapezoidal, en escala de −0,5 a 4,5 grados. Sin prealimentación, el error sube durante la aceleración hasta unos 3,9° y se queda ahí durante todo el crucero, de 0,13 a 0,74 s; en la frenada baja a cero y apenas se pasa. Con la velocidad prealimentada, el error es una línea casi plana en cero, con pequeños picos de menos de una décima de grado al empezar y al terminar la aceleración y la frenada. Con la velocidad y la corriente prealimentadas, el error es todavía menor, de una centésima de grado.](figures/25-following-error.svg "El error de seguimiento: sin prealimentación, el lazo de posición va casi 4° por detrás durante todo el movimiento")

- **El escalón** llega en 881 ms, con 0,012° de exceso: no está mal, porque los límites hacen de perfil improvisado. Pero el error de seguimiento no existe (no hay trayectoria con la que comparar) y la corriente toca el límite.
- **El perfil sin prealimentación** va 3,9° por detrás durante todo el crucero, el error calculado arriba, y llega casi una décima de segundo más tarde que el propio perfil.
- **Con la velocidad prealimentada**, el error de seguimiento baja a 0,085°: cuarenta y cinco veces menos. Queda el error de los tramos de aceleración, donde el lazo de velocidad tiene que crear la corriente con su error.
- **Con la corriente prealimentada**, 0,014°: el PI de velocidad apenas trabaja.

Los picos de corriente de los dos últimos llegan al límite durante un instante (0,42 A frente a los 0,335 previstos): el arranque desde el reposo pide vencer la fricción seca de golpe, y el lazo se pasa un poco. En una máquina de verdad se suaviza el perfil con una sacudida (*jerk*) limitada, el perfil en S, para que la aceleración tampoco salte.

El error de seguimiento, además, es el mejor diagnóstico que tiene un eje: con prealimentación, en condiciones normales es de centésimas de grado; si un día pasa de un grado, algo frena el eje (un atasco, una correa, un objeto en el camino) y el firmware puede pararlo antes de que la corriente llegue al límite durante segundos. Los controladores de máquinas herramienta llaman a esto *following error* y lo usan como protección.

## Prealimentar una perturbación medible

La fuerza contraelectromotriz del lazo de corriente era una perturbación que se medía (a través de la velocidad) y cuyo efecto se conocía (k·ω). El principio es general: **si una perturbación se puede medir y se conoce su efecto, se cancela antes de que mueva la salida**, sumando al actuador lo contrario de su efecto. La realimentación queda para lo que no se mide y para los errores del modelo de la prealimentación.

En la planta térmica hay una perturbación muy común y muy fácil de medir: la **tensión de la fuente**. El calefactor da P = d·V²/R: con 12 V y el 50 %, 7,2 W; si la fuente baja a 10,5 V (una batería que se descarga, un cargador de mesa, un cable largo), el mismo ciclo de trabajo da 5,5 W, un 23 % menos. El PI lo corregirá, pero después de que la temperatura haya bajado. Si el ATmega mide la tensión de la fuente con un divisor y un canal del ADC, puede calcular el ciclo de trabajo que da la potencia que pide el PI con la tensión real:

d = P · R / V²

El PI sigue calculando en vatios; la prealimentación traduce vatios a ciclo de trabajo con la tensión de cada momento, y la caída de la fuente desaparece del lazo. Con la planta en C, el disipador estable a 60 °C y la fuente cayendo de 12 a 10,5 V; en la tercera prueba la compensación está **al revés**, multiplicando por (V/12)² en lugar de dividir (la avería del final del capítulo):

```c
// archivo: planta_termica.h
// planta_termica.h: la planta térmica de referencia y su NTC, paso a paso (capítulo 24).
#ifndef PLANTA_TERMICA_H
#define PLANTA_TERMICA_H
#include <math.h>

#define T_AMB 25.0      // °C
#define RTH 5.0         // K/W
#define CTH 60.0        // J/K
#define TAU_S 15.0      // s
#define P_MAX 14.4      // W
#define DT_PLANTA 0.05  // s

typedef struct { double td, ts, p_extra; } termica_t;

static inline void termica_avanzar(termica_t *q, double p, double t) {
    for (double h = 0; h < t - 1e-9; h += DT_PLANTA) {
        double total = p + q->p_extra;
        q->td += (total - (q->td - T_AMB) / RTH) / CTH * DT_PLANTA;
        q->ts += (q->td - q->ts) / TAU_S * DT_PLANTA;
    }
}

static inline double termica_medir(const termica_t *q) {
    double r = 10e3 * exp(3977.0 * (1 / (q->ts + 273.15) - 1 / 298.15));
    int c = (int)(1024 * 10e3 / (10e3 + r));
    double rm = 10e3 * (1024.0 / c - 1);
    return 1 / (log(rm / 10e3) / 3977.0 + 1 / 298.15) - 273.15;
}
#endif
```

```c
#include <stdio.h>
#include "planta_termica.h"
#include "pi.h"

typedef enum { SIN_COMPENSAR, COMPENSADA, AL_REVES } modo_t;

static void caida(const char *nombre, modo_t modo) {
    termica_t q = {T_AMB, T_AMB, 0};
    pi_t c = {2, 2.0 / 120, 0, 10.08, 0};           // el PI del capítulo 24, en vatios
    double vbus = 12, tmin = 99;
    for (int k = 0; k < 6000; k++) {
        if (k == 3000) vbus = 10.5;
        double f = modo == SIN_COMPENSAR ? 1 : (modo == COMPENSADA ? 144 / (vbus * vbus) : vbus * vbus / 144);
        c.umax = 10.08 / f;                         // el tope del PI, también compensado
        double p = pi_paso(&c, 60 - termica_medir(&q), 0);
        termica_avanzar(&q, p * f * vbus * vbus / 144, 1);   // d = p·f/14,4; potencia = d·V²/10
        if (k >= 3000 && q.ts < tmin) tmin = q.ts;
    }
    printf("%s: el NTC baja hasta %.2f C\n", nombre, tmin);
}

int main(void) {
    caida("sin compensar", SIN_COMPENSAR);  // => sin compensar: el NTC baja hasta 59.27 C
    caida("compensada", COMPENSADA);  // => compensada: el NTC baja hasta 60.06 C
    caida("al reves", AL_REVES);  // => al reves: el NTC baja hasta 58.36 C
}
```

Sin compensar, la caída de la fuente baja la temperatura 0,73 K, y el PI tarda varios minutos en devolverla. Compensada, la temperatura no se mueve: el disipador recibe los mismos vatios antes y después. Fíjate en la línea de `c.umax`: con 10,5 V, el 70 % de ciclo de trabajo da 7,7 W en lugar de 10,08, y el anti-windup del PI tiene que saberlo. La prealimentación cambia la escala del actuador, y el tope del integrador tiene que cambiar con ella (la regla del capítulo 24: los límites del PI son los del actuador real).

Dos advertencias que valen para cualquier prealimentación:

- **Es lazo abierto.** Si el modelo está mal (la resistencia no es de 10 Ω, el divisor tiene un 5 % de error), la prealimentación se equivoca y nadie la corrige... salvo la realimentación, que sigue ahí. Por eso se suman, no se sustituyen. Un error de escala constante, como un divisor mal calibrado, aquí ni siquiera importa: el cociente entre la tensión de antes y la de después es el mismo, y la integral absorbe la diferencia en reposo.
- **El signo importa más que el valor.** Una prealimentación con la mitad de la ganancia correcta corrige la mitad de la perturbación; una con el signo cambiado la duplica: 1,64 K de caída en lugar de 0,73. Compruébala siempre con una perturbación provocada a propósito.

## Rampas de consigna

La consigna se puede prealimentar también en la planta térmica. El arranque de 25 a 60 °C del capítulo 24 satura el calefactor durante cinco minutos; con una consigna que sube en **rampa**, a una velocidad que el actuador pueda seguir, no hay saturación, y el windup deja de ser un problema incluso sin anti-windup. Seguir la rampa pide la potencia de mantener la temperatura más la de calentar la masa térmica: P = (T − T_amb)/Rth + C·dT/dt, que al final de una rampa de 0,04 K/s son 7 + 2,4 = 9,4 W, por debajo de los 10,08 del tope:

```c
#include <stdio.h>
#include "planta_termica.h"

// Consigna en rampa de 25 a 60 °C a vel K/s (0: escalón). ff: prealimentar la potencia de la rampa.
static void rampa(const char *nombre, double vel, int pinza, int ff) {
    termica_t q = {T_AMB, T_AMB, 0};
    double i = 0, pico = 0, emax = 0;
    int t_banda = 0;
    for (int k = 0; k < 3000; k++) {
        double r = vel > 0 ? fmin(25 + vel * k, 60) : 60;
        double drdt = (vel > 0 && r < 60) ? vel : 0;
        double uff = ff ? CTH * drdt + (r - T_AMB) / RTH : 0;
        double e = r - termica_medir(&q), v = 2 * e + i + uff;
        double u = v < 0 ? 0 : (v > 10.08 ? 10.08 : v);
        if (!pinza || v == u || (v > u) != (e > 0)) i += 2.0 / 120 * e;
        termica_avanzar(&q, u, 1);
        if (q.td > pico) pico = q.td;
        if (fabs(q.ts - 60) > 0.5) t_banda = k + 1;
        if (fabs(r - q.ts) > emax) emax = fabs(r - q.ts);
    }
    printf("%s: pico %.2f C, en banda desde %d s, error maximo %.2f K\n", nombre, pico, t_banda, emax);
}

int main(void) {
    rampa("escalon sin anti-windup", 0, 0, 0);  // => escalon sin anti-windup: pico 72.37 C, en banda desde 1209 s, error maximo 34.99 K
    rampa("rampa sin anti-windup", 0.04, 0, 0);  // => rampa sin anti-windup: pico 60.88 C, en banda desde 986 s, error maximo 1.12 K
    rampa("rampa prealimentada", 0.04, 1, 1);  // => rampa prealimentada: pico 60.69 C, en banda desde 860 s, error maximo 0.47 K
    rampa("rampa doble, prealimentada", 0.08, 1, 1);  // => rampa doble, prealimentada: pico 60.51 C, en banda desde 453 s, error maximo 1.27 K
}
```

Sin anti-windup, la rampa de 0,04 K/s deja el sobrepico en 0,9 K en lugar de 12, porque el actuador no satura nunca: el error es de un grado como mucho. Pero la rampa cuesta tiempo (875 s de subida frente a los 480 s del escalón con pinza). Prealimentando la potencia de la rampa, el error baja a 0,47 K. Y con una rampa del doble de rápida, que sí satura al final, la prealimentación más la pinza llegan en 453 s, el mejor resultado de todos, sin pasarse más de medio grado: el actuador trabaja al máximo cuando hace falta y la trayectoria sigue siendo conocida.

## En la mesa

Con la planta térmica y el firmware del capítulo 24, añade la medida de la fuente: un divisor de **47 kΩ y 10 kΩ** al 1 % de la entrada de 12 V a PC2 (ADC2), con 100 nF de PC2 a masa (el mismo del capítulo 22 de *Potencia*: 12 V dan 2,105 V y el código 431, y el divisor protege el pin hasta unos 28 V). El PI sigue calculando en cuentas «a 12 V»; dos funciones traducen a la tensión real. Para el simulador, el `uart.h` de siempre:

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
// archivo: bus.h
// bus.h: prealimentación de la tensión de la fuente para el calefactor de 10 ohmios.
#ifndef BUS_H
#define BUS_H
#include <stdint.h>

#define U_MAX 10937          // el 70 % de las 15625 cuentas del periodo
#define VBUS_12V 431UL       // código de ADC2 con 12 V (divisor de 47 kΩ y 10 kΩ, AVCC = 5 V)
#define VBUS_MIN 300U        // por debajo de 8,4 V, la fuente se considera caída

// El PI calcula u «a 12 V»; esto da las cuentas que dan la misma potencia con la tensión real.
static inline uint16_t bus_compensar(uint16_t u12, uint16_t vbus) {
    if (vbus < VBUS_MIN) return 0;
    uint32_t d = (uint32_t)u12 * (VBUS_12V * VBUS_12V) / ((uint32_t)vbus * vbus);
    return d > U_MAX ? U_MAX : (uint16_t)d;
}

// El tope del PI, «a 12 V»: la potencia que da el 70 % con la tensión real.
static inline uint16_t bus_tope(uint16_t vbus) {
    if (vbus < VBUS_MIN) return 0;
    uint32_t t = (uint32_t)U_MAX * vbus * vbus / (VBUS_12V * VBUS_12V);
    return t > 0xFFFF ? 0xFFFF : (uint16_t)t;
}
#endif
```

La `L` de `431UL` no es de adorno. En el AVR, `int` tiene 16 bits: la primera versión decía `431U`, y `431U * 431U` se calculaba en 16 bits sin signo y daba 54 689 en lugar de 185 761, sin ningún aviso. La compensación salía tres veces y media más pequeña. En el PC, con `int` de 32 bits, el mismo código funciona: es el tipo de error que solo aparece en el chip. Lo comprueba el simulador, con la fuente a 12 V y a 10,5 V (2,1053 y 1,8421 V en ADC2; con la escala de 1023 de simavr, códigos 430 y 376):

```avr
// adc: ADC2 = 2,1053 V; ADC2 = 1,8421 V @ 1 ms
#include "uart.h"
#include "bus.h"
#include <util/delay.h>
#include <avr/interrupt.h>
#include <avr/sleep.h>

static uint16_t adc_leer(uint8_t canal) {
    ADMUX = _BV(REFS0) | canal;
    ADCSRA |= _BV(ADSC);
    while (ADCSRA & _BV(ADSC)) {}
    return ADC;
}

int main(void) {
    uart_iniciar();
    ADCSRA = _BV(ADEN) | _BV(ADPS2) | _BV(ADPS1) | _BV(ADPS0);
    adc_leer(2);                          // la primera conversión, descartada
    uint16_t v12 = adc_leer(2);
    _delay_ms(2);
    uint16_t v105 = adc_leer(2);
    TCCR1B = _BV(CS10);                   // el Timer1 cuenta ciclos
    TCNT1 = 0;
    uint16_t d = bus_compensar(7600, v105);
    uint16_t ciclos = TCNT1;
    printf("12 V: ADC2 %u, 7600 -> %u, tope %u\n", v12, bus_compensar(7600, v12), bus_tope(v12));  // => 12 V: ADC2 430, 7600 -> 7635, tope 10886
    printf("10,5 V: ADC2 %u, 7600 -> %u en %u ciclos, tope %u\n", v105, d, ciclos, bus_tope(v105));  // => 10,5 V: ADC2 376, 7600 -> 9986 en 641 ciclos, tope 8323
    cli();
    sleep_mode();
}
```

Las 7600 cuentas que pide el PI para mantener 60 °C (7 W a 12 V) se convierten en 9986 con 10,5 V: (431/376)² = 1,31 veces más. Y el tope del PI baja de 10 937 a 8323 cuentas «a 12 V»: lo que da el 70 % con 10,5 V. El código 430 en lugar de 431 con 12 V es la escala de 1023 de simavr (capítulo 16 de *Electrónica digital*). La división de 32 bits cuesta 641 ciclos: 40 µs por segundo.

En la planta: lleva el disipador a 60 °C con la fuente a 12 V y espera diez minutos a que se asiente. Sin prealimentación (pasa `vbus = 431` fijo a las dos funciones), baja la fuente a 10,5 V de golpe y registra la temperatura: la simulación da una caída de unas siete décimas, con el mínimo hacia el minuto y medio, y una vuelta lenta. Sube a 12 V, espera, activa la prealimentación y repite: la temperatura no debería moverse más que el ruido del ADC. **Las mismas precauciones del capítulo 24**: no toques el disipador, no dejes la planta sola y no subas la fuente de 12 V.

## Avería

Has añadido la prealimentación de la fuente. Para probarla, bajas la fuente de 12 a 10,5 V con el disipador estable a 60 °C, y la temperatura cae más que sin prealimentación: el registro muestra un mínimo de 58,4 °C hacia el minuto y medio, frente a los 59,3 °C de la prueba sin ella. En reposo, a 12 V, todo funciona igual que antes.

<details class="ej" markdown="1">
<summary>¿Qué está mal y cómo lo localizas sin mirar el código?</summary>

Una prealimentación que empeora la perturbación tiene el **signo cambiado**: en lugar de subir el ciclo de trabajo cuando la tensión baja, lo baja. Lo típico es haber escrito el cociente al revés, multiplicando por (vbus/431)² en lugar de por (431/vbus)². Con 10,5 V, el calefactor recibe entonces (10,5/12)⁴ = 0,59 veces la potencia en lugar de 0,77: casi el doble de pérdida, y la simulación da exactamente 58,36 °C. En reposo a 12 V no se nota porque el factor vale 1.

Para localizarlo sin el código: con el lazo abierto (modo manual, la potencia fija en 7 W), mide el ancho de pulso en PB1 con el osciloscopio a 12 V y a 10,5 V. Con la prealimentación bien hecha, el ancho sube un 31 % al bajar la tensión; si baja, el signo está mal. Es la prueba de cualquier prealimentación: provoca la perturbación con el lazo abierto y mira hacia dónde se mueve el actuador. Y fíjate en el detalle de que el error no se vea en reposo: las pruebas en un único punto de trabajo nunca comprueban una prealimentación.
</details>

## Resumen

- Un lazo simple solo ve el error de la salida: las perturbaciones internas las descubre tarde y no puede limitar variables que no mide (la corriente de un motor).
- En una **cascada**, la salida de un lazo es la consigna de otro más rápido que mide una variable intermedia. Cada lazo interno, **de cinco a diez veces más rápido** que el externo: desde fuera, es casi una ganancia de 1.
- El motor en cascada: **corriente a 500 Hz** (PI con Ti = L/R), **velocidad a 30 Hz** (PI con Ti = 4/ωc) y **posición a 5 Hz** (un P: la integral la pone el lazo de velocidad). El límite de la salida del lazo de velocidad, 0,42 A, es el **par máximo de la reductora**.
- La cascada corrige deprisa **las perturbaciones que entran por el lazo interno** (una caída del bus: 2 rad/s frente a 23); las que entran por el externo (un par de carga), igual que sin cascada.
- Un **perfil trapezoidal** convierte un movimiento en una trayectoria conocida. Un P de posición la sigue con un error de velocidad/Kp (casi 4°); **prealimentando la velocidad** baja a 0,085° y con **la corriente de aceleración y de fricción**, a 0,014°.
- **Prealimentar una perturbación medible** la cancela antes de que mueva la salida: k·ω en el lazo de corriente, la tensión de la fuente en la planta térmica (de 0,73 K de caída a nada). Es lazo abierto: se suma a la realimentación, y su **signo** se comprueba provocando la perturbación.
- Una **rampa de consigna** evita la saturación y el windup; prealimentando su potencia y con el anti-windup puesto, se puede apurar hasta el límite del actuador.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué el lazo de posición del motor es un P y no un PI? ¿Qué pasaría si le añadieras integral?</summary>

Porque la planta del lazo de posición ya es un integrador (la posición es la integral de la velocidad) y su ganancia en continua es infinita: un P basta para que el error en reposo sea cero ante una consigna fija. La fricción, que en un lazo de posición directo a tensión dejaría un error, la compensa la integral del lazo de velocidad, que está dentro. Una integral en la posición haría del lazo un doble integrador: 180° de fase de partida, que solo se salvan con un cero bien colocado y un cruce muy bajo, y la respuesta ante un escalón tendría sobrepico obligado (un sistema de tipo 2 siempre se pasa ante un escalón). La única razón para ponerla sería seguir rampas sin error, y eso lo hace mejor la prealimentación de la velocidad, que no toca la estabilidad.
</details>

<details class="ej" markdown="1">
<summary>2. Con `lazos.h`, haz el lazo de corriente diez veces más lento (cruce a 50 Hz) y deja el de velocidad a 30 Hz. ¿Qué esperas y qué sale?</summary>

Primero, la cuenta: en `lazo_velocidad`, cambia `wci` por 2π·50. El lazo de corriente cerrado ya no es «casi 1» a 30 Hz: quita atan(30/50) ≈ 31° de fase en lugar de 3,4°, y el margen de fase del lazo de velocidad cae de 56° a unos 31° (y algo menos en realidad, porque la cuenta no incluye el retardo propio del lazo de corriente). Después, la simulación: cambia `wci` a 2π·50 en `cascada_nueva` y prueba un escalón pequeño, de 100 a 150 rad/s, que no satura la corriente. El sobrepico pasa del 6 % al 14 %. En la caída del bus, la ventaja de la cascada se reduce mucho, porque el lazo de corriente ya no es más rápido que el de velocidad. Es la regla de la separación de anchos de banda vista desde el fallo: si el lazo interno es lento, o se baja el externo (otro factor de cinco o diez) o se acelera el interno.
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero quiere añadir al horno una prealimentación de la temperatura ambiente con un segundo NTC: «si la habitación está a 18 °C en lugar de 25, sumo (25 − 18)/5 = 1,4 W». ¿Tiene sentido? ¿Qué ganaría y qué riesgos ves?</summary>

Tiene sentido: la temperatura ambiente es una perturbación medible y su efecto en régimen es conocido, (T_amb_nominal − T_amb)/Rth vatios, porque la potencia necesaria para mantener la consigna es (T − T_amb)/Rth. Lo que gana es poco en reposo, porque la integral ya compensa un ambiente distinto (es una perturbación constante), y algo en los cambios de ambiente, que el PI tarda minutos en corregir. Los riesgos: el NTC del ambiente tiene que medir el aire que enfría el disipador y no el calor que el propio disipador irradia hacia él (ponlo lejos y a la sombra del disipador); Rth no es una constante (cambia con la temperatura y con el aire), así que la ganancia de la prealimentación será aproximada; y añade un sensor que puede fallar, con su propia comprobación de rango. Para una planta de 300 s en una habitación cuya temperatura cambia en horas, el PI solo basta: la prealimentación del ambiente compensa en procesos con cambios rápidos y grandes, como un horno industrial con la puerta que se abre.
</details>
