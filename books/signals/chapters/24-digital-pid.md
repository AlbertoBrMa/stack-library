# PID digital

El PID del capítulo 20 es una ecuación con una integral y una derivada, y el del capítulo 22 tiene ya sus tres números sintonizados. Pero un microcontrolador no integra ni deriva: lee el ADC cada cierto tiempo, hace unas sumas con enteros y escribe un registro del temporizador. Entre la ecuación y el firmware hay cinco decisiones que ningún método de sintonía toma por ti, y cada una, mal tomada, rompe un lazo que en la simulación continua funcionaba: cómo se discretiza, qué pasa cuando el actuador llega a su tope (*windup*), qué se hace con la derivada y el ruido del sensor, cómo se pasa de manual a automático sin dar un tirón y cada cuánto se muestrea.

Este capítulo toma esas decisiones con la planta térmica de referencia (la resistencia de 10 Ω en su disipador del capítulo 18) y las comprueba con la planta simulada en C, con su NTC y su ADC de 10 bits. Al final, el PI resultante pasa a enteros y corre en el ATmega328P, con su tiempo medido en ciclos. El capítulo 21 de *Electrónica de potencia* ya cerró un lazo digital, el del buck, con un PID en enteros, el integrador limitado y la derivada sobre la medida; aquí se ve por qué funcionan esas decisiones, cuáles son las alternativas y cuándo conviene cada una.

## La planta y el controlador de partida

La planta térmica de referencia se identificó en el capítulo 19 con un escalón: un primer orden con retardo de ganancia K, constante de tiempo τ y tiempo muerto θ, sacados de los instantes en que la respuesta pasa por el 28,3 % y el 63,2 % de su valor final. Con el modelo del libro, G(s) = 5 / ((300 s + 1)(15 s + 1)) K/W, los dos puntos y la sintonía SIMC del capítulo 22 con τc = θ:

```python
import cmath
import math

def escalon(t, t1=300.0, t2=15.0):
    """Respuesta de la planta de referencia a un escalón unidad, normalizada (de 0 a 1)."""
    return 1 - (t1 * math.exp(-t / t1) - t2 * math.exp(-t / t2)) / (t1 - t2)

def instante(fraccion):
    lo, hi = 0.0, 5000.0
    for _ in range(60):                       # bisección: escalon() siempre crece
        m = (lo + hi) / 2
        lo, hi = (m, hi) if escalon(m) < fraccion else (lo, m)
    return lo

t28, t63 = instante(0.283), instante(0.632)
tau = 1.5 * (t63 - t28)
theta = t63 - tau
print(round(t28, 1), round(t63, 1), round(tau), round(theta))  # => 115.2 315.3 300 15

K, TAU, THETA = 5.0, 300.0, 15.0              # K/W, s, s
tc = THETA                                    # SIMC con τc = θ
kp = TAU / (K * (tc + THETA))
ti = min(TAU, 4 * (tc + THETA))
print(kp, ti)  # => 2.0 120.0
```

El primer orden con retardo equivalente tiene τ = 300 s y θ = 15 s: el polo lento queda tal cual y el retardo del NTC se convierte en tiempo muerto. La regla SIMC da un PI con **Kp = 2 W/K** y **Ti = 120 s**: por cada grado que falte, 2 W más, y la integral añade otros 2 W cada 120 s mientras el error siga ahí. Es el controlador de partida de todo el capítulo.

Dos datos del montaje que van a importar. El primero: el firmware limita el ciclo de trabajo al 70 %, así que el calefactor da como mucho 0,7 · 14,4 = 10,08 W, y mantener 60 °C en el disipador pide (60 − 25)/5 = 7 W en régimen permanente. Para subir de 25 a 60 °C, el PI pedirá 35 K · 2 W/K = 70 W: siete veces lo que hay. El actuador va a estar saturado buena parte del arranque. El segundo: el NTC del capítulo 16 de *Electrónica digital* (10 kΩ, B = 3977 K, en un divisor con 10 kΩ) da unos 5,8 códigos por grado a 60 °C. Un escalón del ADC son 0,17 K: el controlador ve la temperatura a saltos.

## De la ecuación a la de diferencias

El PI continuo es u(t) = Kp·e(t) + (Kp/Ti)·∫e dt. Con una muestra cada Ts segundos, la proporcional no tiene misterio, Kp·e_k; la integral hay que aproximarla con sumas. Hay tres formas clásicas, que son las tres aproximaciones de la integral de los métodos numéricos:

- **Euler hacia delante**: I_k = I_{k−1} + (Kp·Ts/Ti)·e_{k−1}. Suma el rectángulo con la altura del error anterior.
- **Euler hacia atrás**: I_k = I_{k−1} + (Kp·Ts/Ti)·e_k. Con la del error actual.
- **Trapecios (Tustin)**: I_k = I_{k−1} + (Kp·Ts/Ti)·(e_k + e_{k−1})/2. La media de los dos.

En el dominio Z (capítulo 13), con z = e^{sTs}, el integrador 1/s se convierte en Ts/(z − 1), Ts·z/(z − 1) y (Ts/2)·(z + 1)/(z − 1), respectivamente; Tustin es la transformación bilineal del capítulo 15. ¿Cuánto se parecen al integrador de verdad? Basta evaluarlos en la frecuencia del cero del PI, 1/(2π·Ti), y comparar módulo y fase con los de 1/s:

```python
def integrador(f, ts, metodo):
    z = cmath.exp(2j * math.pi * f * ts)
    return {"adelante": ts / (z - 1), "atras": ts * z / (z - 1),
            "tustin": ts / 2 * (z + 1) / (z - 1)}[metodo]

def comparar(ts, f=1 / (2 * math.pi * 120)):
    ideal = 1 / (2j * math.pi * f)
    return [(round(abs(integrador(f, ts, m) / ideal), 3),
             round(math.degrees(cmath.phase(integrador(f, ts, m) / ideal)), 1) + 0.0)
            for m in ("adelante", "atras", "tustin")]

print(comparar(1.0))  # => [(1.0, -0.2), (1.0, 0.2), (1.0, 0.0)]
print(comparar(30.0))  # => [(1.003, -7.2), (1.003, 7.2), (0.995, 0.0)]
```

Con Ts = 1 s, los tres son el integrador perfecto a dos décimas de grado. Con Ts = 30 s aparecen las diferencias: Euler hacia delante retrasa 7,2° (usa un error viejo: es un retardo de media muestra), Euler hacia atrás adelanta otro tanto y Tustin acierta la fase. La lección es que **si se muestrea deprisa respecto a la dinámica del lazo, el método da igual**; si no, el método no te salva, porque el problema de muestrear despacio no está en el integrador sino en el retardo del muestreo, como se verá más abajo. Este capítulo usa Euler hacia atrás, el más sencillo que no añade retraso.

Una segunda decisión de forma es qué se guarda entre muestra y muestra. La **forma de posición** guarda la integral y calcula u entera en cada muestra: u_k = Kp·e_k + I_k. La **forma de velocidad** (o incremental) guarda la salida y le suma un incremento:

Δu_k = Kp·(e_k − e_{k−1}) + (Kp·Ts/Ti)·e_k,  u_k = u_{k−1} + Δu_k

Matemáticamente son lo mismo (resta dos u de posición seguidas y sale la de velocidad), pero se comportan distinto en los bordes: en la de velocidad, si u_k se recorta al tope del actuador, el recorte queda guardado y la siguiente muestra parte de él. Es la forma natural cuando el actuador ya integra (un motor paso a paso al que se le mandan pasos, una válvula motorizada a la que se le dice «abre un poco más») y la que usaban los controladores neumáticos. Su punto débil: sin término integral, la salida no tiene a qué volver, y un error de redondeo en Δu se acumula para siempre.

## La planta y el controlador, en C

Para probar todo esto hace falta la planta en el PC. La de referencia tiene dos estados: la temperatura del disipador, que sube con la potencia y se enfría por los 5 K/W hacia el ambiente, y la del NTC, que la sigue con su propio retardo de 15 s. Un método de Euler con pasos de 50 ms (seis mil veces más cortos que τ) basta. El NTC y el ADC van como en el chip: la resistencia de la ecuación beta, el divisor, el código entero truncado y la vuelta a grados que hará el firmware:

```c
// archivo: planta_termica.h
// planta_termica.h: la planta térmica de referencia y su NTC, paso a paso.
#ifndef PLANTA_TERMICA_H
#define PLANTA_TERMICA_H
#include <math.h>

#define T_AMB 25.0      // °C
#define RTH 5.0         // K/W, del disipador al aire
#define CTH 60.0        // J/K, unos 65 g de aluminio
#define TAU_S 15.0      // s, el retardo del NTC pegado al disipador
#define P_MAX 14.4      // W: 12 V sobre 10 ohmios
#define DT_PLANTA 0.05  // s, paso de integración

typedef struct { double td, ts, p_extra; } termica_t;   // disipador y NTC (°C), potencia ajena (W)

// Avanza t segundos con una potencia p (W) en la resistencia.
static inline void termica_avanzar(termica_t *q, double p, double t) {
    for (double h = 0; h < t - 1e-9; h += DT_PLANTA) {
        double total = p + q->p_extra;
        q->td += (total - (q->td - T_AMB) / RTH) / CTH * DT_PLANTA;
        q->ts += (q->td - q->ts) / TAU_S * DT_PLANTA;
    }
}

// El NTC de 10 kΩ (B = 3977 K) arriba y 10 kΩ abajo, a 5 V, y el ADC de 10 bits.
static inline int termica_adc(const termica_t *q) {
    double r = 10e3 * exp(3977.0 * (1 / (q->ts + 273.15) - 1 / 298.15));
    int c = (int)(1024 * 10e3 / (10e3 + r));
    return c < 0 ? 0 : (c > 1023 ? 1023 : c);
}

// Lo que calcula el firmware: del código, de vuelta a grados.
static inline double termica_grados(int codigo) {
    double r = 10e3 * (1024.0 / codigo - 1);
    return 1 / (log(r / 10e3) / 3977.0 + 1 / 298.15) - 273.15;
}

static inline double termica_medir(const termica_t *q) { return termica_grados(termica_adc(q)); }
#endif
```

El controlador, en coma flotante por ahora, con todas las opciones que el capítulo va a ir probando: anti-windup de dos clases, derivada filtrada sobre la medida y un peso b para la referencia en la proporcional (con b = 1, la proporcional ve el error de siempre). Cada opción se explica en su sección:

```c
// archivo: pid.h
// pid.h: un PID discreto de posición con las opciones del capítulo, en coma flotante.
#ifndef PID_H
#define PID_H

enum { SIN_ANTIWINDUP, PINZA, RETROCALCULO };

typedef struct {
    double kp, ti, td, n, ts, b;    // ganancia, tiempos (s), filtro de la derivada, muestreo, peso
    double umin, umax, tt;          // límites del actuador y tiempo de retrocálculo (s)
    int antiwindup;
    double i, d, y_ant;             // estado: integral, derivada filtrada, medida anterior
} controlador_t;

static inline double saturar(double u, double lo, double hi) { return u < lo ? lo : (u > hi ? hi : u); }

static inline double pid_paso(controlador_t *c, double r, double y) {
    double p = c->kp * (c->b * r - y);
    if (c->td > 0) {                // derivada sobre la medida, con un polo (Euler hacia atrás)
        double tf = c->td / c->n;
        c->d = tf / (tf + c->ts) * c->d - c->kp * c->td / (tf + c->ts) * (y - c->y_ant);
    }
    c->y_ant = y;
    double v = p + c->i + c->d;     // lo que pediría el controlador
    double u = saturar(v, c->umin, c->umax);   // lo que da el actuador
    double di = c->kp * c->ts / c->ti * (r - y);  // Euler hacia atrás: el error de ahora
    if (c->antiwindup == PINZA && v != u && (v > u) == (di > 0)) di = 0;
    if (c->antiwindup == RETROCALCULO) di += c->ts / c->tt * (u - v);
    c->i += di;
    return u;
}
#endif
```

![Diagrama de bloques del PID digital del capítulo. La referencia r, multiplicada por el peso b, entra en un sumador junto con la medida y con signo negativo, y el resultado, multiplicado por Kp, es la parte proporcional. El error e, igual a r menos y, multiplicado por Kp·Ts/Ti, entra en un integrador discreto (un acumulador) que da la parte integral I. La medida y, sin la referencia, pasa por una derivada filtrada con constante Td/N y ganancia −Kp·Td, que da la parte derivada D. Las tres partes se suman en v, que pasa por un bloque de saturación entre 0 y 10,08 W y sale como u hacia el calefactor. La diferencia u − v, multiplicada por Ts/Tt, vuelve al acumulador del integrador: es el lazo del retrocálculo, dibujado en discontinuo.](figures/24-pid-structure.svg "El PID del capítulo: proporcional con peso b, integral con anti-windup, derivada filtrada sobre la medida y saturación")

## Windup: cuando el actuador no llega

Primera prueba: el disipador a 25 °C, consigna de 60 °C de golpe y el PI de partida sin protección ninguna. La planta, el controlador y un bucle que cada segundo mide, calcula y aplica la potencia durante el segundo siguiente:

```c
// archivo: prueba.h
// prueba.h: un arranque de 25 a 60 °C y las medidas que interesan.
#ifndef PRUEBA_H
#define PRUEBA_H
#include <stdio.h>
#include "planta_termica.h"
#include "pid.h"

typedef struct { double pico, t_pico, t_banda, umin, umax; } resultado_t;

// Simula 3000 s con el controlador c, consigna 60 °C. t_banda: último instante con el NTC
// a más de 0,5 K de la consigna; umin y umax: la potencia en los últimos 1000 s.
static inline resultado_t arranque(controlador_t c) {
    termica_t q = {T_AMB, T_AMB, 0};
    resultado_t r = {0, 0, 0, 1e9, -1e9};
    c.y_ant = termica_medir(&q);
    for (int k = 0; k < 3000; k++) {
        double u = pid_paso(&c, 60, termica_medir(&q));
        termica_avanzar(&q, u, c.ts);
        if (q.td > r.pico) { r.pico = q.td; r.t_pico = k + 1; }
        if (fabs(q.ts - 60) > 0.5) r.t_banda = k + 1;
        if (k >= 2000) { r.umin = u < r.umin ? u : r.umin; r.umax = u > r.umax ? u : r.umax; }
    }
    return r;
}

static inline controlador_t pi_partida(int antiwindup) {
    return (controlador_t){.kp = 2, .ti = 120, .ts = 1, .b = 1, .umin = 0, .umax = 0.7 * P_MAX,
                           .tt = 60, .antiwindup = antiwindup};
}
#endif
```

```c
#include "prueba.h"

int main(void) {
    resultado_t r = arranque(pi_partida(SIN_ANTIWINDUP));
    printf("pico del disipador: %.2f C a los %.0f s\n", r.pico, r.t_pico);  // => pico del disipador: 72.37 C a los 845 s
    printf("dentro de 0,5 K a partir de %.0f s\n", r.t_banda);  // => dentro de 0,5 K a partir de 1209 s
}
```

El disipador llega a **72,4 °C** con una consigna de 60: doce grados de sobrepico, y veinte minutos para quedarse dentro de medio grado. Y eso que el PI está bien sintonizado: con un escalón pequeño, que no satura el actuador, el sobrepico es del 6 % (lo verás en la sección del muestreo). El capítulo 20 ya lo vio con una consigna de 50 °C (60,8 °C de pico); con 60 °C la potencia que sobra al llegar es menor, el actuador pasa más tiempo saturado y la integral acumula más.

![Dos gráficas, una encima de otra, de 0 a 1500 segundos. Arriba, la temperatura del NTC en grados: sin anti-windup sube hasta unos 72 °C hacia los 850 s y vuelve despacio a 60; con la pinza, sube con la misma pendiente hasta los 60 °C, apenas se pasa una décima y se queda ahí. Una línea discontinua marca la consigna de 60 °C. Abajo, la potencia del calefactor en vatios: las dos curvas están en el tope de 10,08 W desde el principio; con la pinza baja hacia los 7 W en cuanto la temperatura se acerca a la consigna, hacia los 450 s; sin anti-windup sigue en el tope hasta pasados los 600 s, cae luego a cero un rato y vuelve a los 7 W pasados los 1200 s.](figures/24-windup.svg "Arranque de 25 a 60 °C con el actuador saturado: sin anti-windup, la integral acumulada se paga con doce grados de sobrepico")

Lo que pasa se lee en la gráfica de abajo. Mientras la temperatura sube, el error es grande y positivo, y el actuador está en su tope de 10,08 W: el controlador pide 70 W y da igual lo que pida, la planta recibe 10. Pero la integral no lo sabe: sigue sumando Kp·Ts/Ti·e cada segundo, y cuando la temperatura llega por fin a 60 °C ha acumulado unos cuantos vatios de más. Para deshacerlos, el error tiene que cambiar de signo y quedarse negativo el tiempo suficiente: la temperatura tiene que pasarse. Es el ***windup*** (literalmente, «darle cuerda» al integrador): la integral crece por un error que el actuador no puede corregir.

No es un defecto del PID digital: el analógico lo tiene igual (es el condensador del integrador cargándose hasta la tensión de alimentación del operacional; el capítulo 19 de *Electrónica de potencia* lo vio en el arranque del buck). Pero en digital las curas son baratas.

## Las tres curas del windup

**La pinza (integración condicional).** Si la salida está saturada y el error empujaría la integral hacia el mismo lado de la saturación, no se integra. Es la línea `PINZA` de `pid_paso`: `v != u` dice que el actuador está recortando y `(v > u) == (di > 0)` que la integral iría hacia el tope. Si el error cambia de signo, se vuelve a integrar enseguida, aunque la salida siga saturada, porque eso la saca del tope.

**El retrocálculo (*back-calculation*).** La diferencia entre lo que se pide y lo que se da, u − v, vuelve al integrador multiplicada por Ts/Tt: mientras hay saturación, la integral se descarga sola, con una constante de tiempo Tt, hacia el valor que dejaría la salida justo en el tope. Es la línea discontinua de la figura del principio. La recomendación habitual (la de Åström y Hägglund) es un Tt mayor que Td y menor que Ti; aquí, con un PI, la mitad de Ti: 60 s.

**La forma de velocidad**, que se recorta sola: u_k sale de u_{k−1} + Δu_k y se satura, así que lo guardado nunca pasa del tope.

Primero la de velocidad, que necesita su propio bucle:

```c
#include "prueba.h"

// La forma de velocidad: se guarda la salida, no la integral.
static resultado_t arranque_velocidad(void) {
    termica_t q = {T_AMB, T_AMB, 0};
    resultado_t r = {0, 0, 0, 0, 0};
    double u = 0, e_ant = 60 - termica_medir(&q);
    for (int k = 0; k < 3000; k++) {
        double e = 60 - termica_medir(&q);
        u = saturar(u + 2 * (e - e_ant) + 2.0 * 1 / 120 * e, 0, 0.7 * P_MAX);
        e_ant = e;
        termica_avanzar(&q, u, 1);
        if (q.td > r.pico) r.pico = q.td;
        if (fabs(q.ts - 60) > 0.5) r.t_banda = k + 1;
    }
    return r;
}

int main(void) {
    resultado_t v = arranque_velocidad();
    printf("forma de velocidad: pico %.2f C, dentro de 0,5 K desde %.0f s\n", v.pico, v.t_banda);  // => forma de velocidad: pico 60.10 C, dentro de 0,5 K desde 517 s
}
```

Y la forma de posición, sin anti-windup, con la pinza y con el retrocálculo:

```c
#include "prueba.h"

static void informe(const char *nombre, int aw) {
    resultado_t r = arranque(pi_partida(aw));
    printf("%s: pico %.2f C, dentro de 0,5 K desde %.0f s\n", nombre, r.pico, r.t_banda);
}

int main(void) {
    informe("sin anti-windup", SIN_ANTIWINDUP);  // => sin anti-windup: pico 72.37 C, dentro de 0,5 K desde 1209 s
    informe("pinza", PINZA);  // => pinza: pico 60.10 C, dentro de 0,5 K desde 481 s
    informe("retrocalculo", RETROCALCULO);  // => retrocalculo: pico 60.10 C, dentro de 0,5 K desde 473 s
}
```

Las tres curas dejan el sobrepico del disipador en una décima y llegan a la banda de medio grado en unos 480 s, frente a 1209. Entre ellas apenas hay diferencia con esta planta: el retrocálculo gana ocho segundos a la pinza y la forma de velocidad (517 s) pierde unos cuarenta, porque al salir de la saturación parte del tope y no de lo que pediría la proporcional. En una planta con más inercia, o con saturaciones largas, el retrocálculo suele dar la transición más suave; la pinza tiene la ventaja de no tener parámetros, y es la que usa este libro en enteros.

Hay un cuarto remedio que no toca el controlador: **no pedir lo imposible**. Si la consigna sube en rampa a la velocidad que el actuador puede seguir, el error se queda pequeño y no hay saturación que acumular. Es la idea de las rampas de consigna del capítulo 25 y del arranque suave del buck en el capítulo 21 de *Potencia*.

Un detalle que distingue un anti-windup bien hecho: **los límites del integrador tienen que ser los del actuador real**. Si el firmware recorta la salida al 70 % en una función y el PID cree que el tope es el 100 %, el integrador acumula hasta el 100 % sin que nadie lo detenga. Con la pinza, que compara v con el tope del propio PID, eso apenas se nota (en cuanto la proporcional baja de 14,4 W, la integral se vuelve a mover); con un integrador limitado a un rango fijo, como el del buck de *Potencia*, el sobrepico vuelve.

## La derivada: filtrada y sobre la medida

El PI de partida no tiene derivada. ¿Mejoraría con una? El tiempo muerto de 15 s se parece a un polo de 15 s, y una derivada con Td = 15 s lo cancelaría en buena parte. Pero la derivada pura, en discreto, es Kp·Td·(e_k − e_{k−1})/Ts, y su ganancia a alta frecuencia no tiene límite: en la frecuencia de Nyquist (capítulo 12), con z = −1, vale 2·Kp·Td/Ts. Con Kp = 2 W/K, Td = 15 s y Ts = 1 s:

```python
KP, TD, TS = 2.0, 15.0, 1.0

def derivada_nyquist(n):
    """Ganancia de la derivada filtrada (Euler hacia atrás) en fs/2, en W/K."""
    if n is None:
        return 2 * KP * TD / TS
    tf = TD / n
    a = tf / (tf + TS)
    return KP * TD / (tf + TS) * 2 / (1 + a)

paso_ntc = 1 / 5.78                           # K por código del ADC, a 60 °C
print(derivada_nyquist(None), round(derivada_nyquist(None) * paso_ntc, 1))  # => 60.0 10.4
print(round(derivada_nyquist(5), 2), round(derivada_nyquist(5) * paso_ntc, 2))  # => 8.57 1.48
```

60 W por kelvin a la frecuencia más alta que el lazo puede ver. Un salto de un código del ADC, 0,17 K, son **10,4 W de golpe**: el rango entero del calefactor. El ruido de cuantización del NTC, que en la proporcional mueve 0,35 W, en la derivada lo mueve todo.

La cura es la de siempre: un polo en la derivada, con constante Tf = Td/N. En continuo, la derivada filtrada es Kp·Td·s/(1 + s·Td/N), y su ganancia a alta frecuencia se queda en Kp·N. Con N entre 5 y 20 (lo habitual), la derivada actúa igual por debajo de N/Td rad/s y deja de amplificar por encima. Discretizada con Euler hacia atrás, es la línea de `pid_paso` con `tf`: D_k = (Tf/(Tf + Ts))·D_{k−1} − (Kp·Td/(Tf + Ts))·(y_k − y_{k−1}). Con N = 5, la ganancia en Nyquist baja de 60 a 8,6 W/K y un código del ADC mueve 1,5 W.

Fíjate en el signo menos y en la y: la derivada va **sobre la medida, no sobre el error**. Si la consigna salta de 40 a 60 °C, el error salta 20 K en una muestra, y una derivada del error daría un pico de 20 · 60 = 1200 W (recortado al tope, pero un tope a destiempo). La medida no salta nunca: es una temperatura. Mientras la consigna esté quieta, derivar −y o e es lo mismo. Por la misma razón existe el peso b en la proporcional: con b < 1, un salto de consigna mueve menos la proporcional, el sobrepico ante cambios de consigna baja, y la respuesta ante perturbaciones (que no pasan por r) queda igual.

Ahora, la prueba en la planta, mirando la potencia en régimen permanente (los últimos 1000 s del arranque), con el PI, con la derivada sin filtrar y con N = 5:

```c
#include "prueba.h"

static void informe(const char *nombre, double td, double n) {
    controlador_t c = pi_partida(PINZA);
    c.td = td;
    c.n = n;
    resultado_t r = arranque(c);
    printf("%s: potencia entre %.2f y %.2f W; dentro de 0,5 K desde %.0f s\n", nombre, r.umin, r.umax, r.t_banda);
}

int main(void) {
    informe("PI", 0, 1);  // => PI: potencia entre 6.89 y 7.24 W; dentro de 0,5 K desde 481 s
    informe("PID sin filtro", 15, 1e9);  // => PID sin filtro: potencia entre 1.57 y 10.08 W; dentro de 0,5 K desde 454 s
    informe("PID con N = 5", 15, 5);  // => PID con N = 5: potencia entre 5.97 y 8.43 W; dentro de 0,5 K desde 433 s
}
```

![Gráfica de la potencia del calefactor en vatios frente al tiempo, de 2000 a 2300 segundos, con la temperatura ya en la consigna. El PI da una línea casi plana alrededor de 7 W, con pequeños escalones entre 6,9 y 7,2 W. El PID sin filtro salta sin parar entre unos 2 W y el tope de 10,08 W. El PID con la derivada filtrada con N igual a 5 oscila entre 6 y 8,4 W.](figures/24-derivative-noise.svg "La potencia en régimen permanente: la derivada sin filtrar convierte cada escalón del ADC en un salto de casi todo el rango")

El PI ya tiene su propio ruido: la potencia se mueve entre 6,89 y 7,24 W porque la temperatura medida salta de código en código, y la integral persigue un valor que cae entre dos. Es el ciclo límite de cuantización, el mismo del PWM de 160 pasos del buck (capítulo 21 de *Potencia*), aquí por el lado del sensor. A 0,35 W de pico a pico y con una planta de 300 s, el disipador ni se entera: su temperatura se mueve menos de una centésima.

La derivada sin filtro hace saltar la potencia de 1,6 a 10 W, cada pocos segundos. Al disipador tampoco le importa mucho, porque su capacidad térmica lo filtra todo, pero es un actuador trabajando el triple sin motivo, y con un motor o una válvula sería desgaste puro. Con N = 5, la potencia baila entre 6 y 8,4 W y la respuesta mejora algo: 433 s hasta la banda de medio grado, 48 s menos que el PI. **Para esta planta, la derivada no compensa**: poca mejora, mucho más ruido en el actuador y un parámetro más que justificar. Es lo habitual en control de temperatura con un sensor de 10 bits: un PI con buen anti-windup, y la derivada solo si el sensor es muy limpio (un termopar con un ADC de 24 bits, una media de muchas muestras) o el tiempo muerto domina.

## Cambiar de manual a automático sin saltos

Un controlador de verdad tiene un modo **manual**, en el que alguien fija la potencia a mano (para identificar la planta, como en el capítulo 19, o para arrancar con cuidado), y un modo **automático**, en el que manda el PID. El problema está en el cambio. Supón que llevas un rato en manual con 5 W, el disipador se ha estabilizado en unos 50 °C y pasas a automático con la consigna en 50 °C. En el instante del cambio, el error es casi cero; la proporcional, casi cero; y la integral, la que hubiera, normalmente cero porque el PID no ha estado funcionando. El PID da 0 W, la temperatura empieza a caer y la integral tarda minutos en recuperar los 5 W.

La transferencia **sin salto** (*bumpless*) consiste en inicializar la integral, en el instante del cambio, con el valor que hace que la salida del PID sea exactamente la potencia manual: I = u_manual − P − D. A partir de ahí, el PID sigue desde donde estaba la mano:

```c
#include "prueba.h"

static void cambio(const char *nombre, int enganchar) {
    termica_t q = {T_AMB, T_AMB, 0};
    termica_avanzar(&q, 5.0, 3000);           // media hora en manual con 5 W
    double y0 = termica_medir(&q), tmin = 99;
    controlador_t c = pi_partida(PINZA);
    c.y_ant = y0;
    if (enganchar) c.i = 5.0 - c.kp * (50 - y0);    // la integral que da 5 W ahora mismo
    for (int k = 0; k < 1500; k++) {
        termica_avanzar(&q, pid_paso(&c, 50, termica_medir(&q)), 1);
        if (q.ts < tmin) tmin = q.ts;
    }
    printf("%s: medida al cambiar %.2f C, minimo despues %.2f C\n", nombre, y0, tmin);
}

int main(void) {
    cambio("integral a cero", 0);  // => integral a cero: medida al cambiar 49.87 C, minimo despues 47.99 C
    cambio("sin salto", 1);  // => sin salto: medida al cambiar 49.87 C, minimo despues 50.00 C
}
```

Con la integral a cero, el disipador cae casi dos grados antes de que el PID lo recupere. Con la integral enganchada, no se mueve. El mismo truco sirve para otras dos situaciones que dan saltos parecidos:

- **Cambiar Kp en marcha.** En la forma de posición, si la integral se guarda ya multiplicada por su ganancia (`c->i` lleva vatios, no grados·segundo), cambiar Kp o Ti solo cambia lo que se suma a partir de ahora, y no hay salto. Si se guardara la suma de errores y se multiplicara por Kp/Ti al calcular u, cambiar Ti en marcha haría saltar la salida en proporción a toda la historia del error. `pid_paso` guarda vatios por esa razón; el PID del buck de *Potencia* hace lo mismo.
- **Volver de una protección.** Si el firmware ha cortado el calefactor por una alarma y lo vuelve a dar, la integral tiene que reiniciarse desde un valor sensato (cero, o el que dé la potencia del momento), no desde donde la dejó la alarma.

## Cuánto tiempo entre muestras

Muestrear más deprisa cuesta procesador y no siempre mejora nada; muestrear despacio retrasa el lazo. ¿Dónde está el límite? El retenedor de orden cero del capítulo 12 (la salida se mantiene fija entre muestras) equivale a un retardo de Ts/2, y un retardo quita fase sin tocar el módulo: 360°·f·Ts/2 a la frecuencia de cruce. Con el PI de partida y el modelo identificado, el cruce y el margen de fase para varios periodos de muestreo (la fase se suma por partes para que no salte de −180° a +180°):

```python
def lazo(f, ts):
    s = 2j * math.pi * f
    pi = kp * (1 + 1 / (ti * s))
    return pi * K / (TAU * s + 1), THETA + ts / 2      # parte racional y retardo total (s)

def margen(ts):
    lo, hi = 1e-5, 1.0
    for _ in range(80):                                # cruce de 0 dB, por bisección logarítmica
        m = math.sqrt(lo * hi)
        lo, hi = (m, hi) if abs(lazo(m, ts)[0]) > 1 else (lo, m)
    racional, retardo = lazo(lo, ts)
    fase = math.degrees(cmath.phase(racional)) - 360 * lo * retardo
    return round(lo * 1000, 2), round(180 + fase, 1)

print([(ts, margen(ts)) for ts in (1, 5, 15, 30, 60)])  # => [(1, (5.44, 51.5)), (5, (5.44, 47.6)), (15, (5.44, 37.8)), (30, (5.44, 23.2)), (60, (5.44, -6.2))]
```

El lazo cruza a 5,4 mHz (un periodo de unos tres minutos) y el margen de fase, con Ts = 1 s, es de 51,5° (el capítulo 22 da 52,5° para el lazo continuo: el medio segundo del retenedor quita un grado). A 5 s se pierden cuatro grados; a 15 s, catorce; a 30 s, casi treinta; y a 60 s el lazo es inestable. En la planta en C, con un escalón pequeño de consigna (de 40 a 45 °C, que no satura) y mirando el sobrepico y el tiempo hasta quedarse dentro del 5 %:

```c
#include "prueba.h"

static void muestreo(double ts) {
    termica_t q = {T_AMB, T_AMB, 0};
    termica_avanzar(&q, 3.0, 4000);           // estable con 3 W: unos 40 °C
    double y0 = termica_medir(&q), r = y0 + 5, pico = 0, t5 = 0;
    controlador_t c = pi_partida(PINZA);
    c.ts = ts;
    c.i = 3.0;                                // sin salto: arranca con los 3 W de antes
    c.y_ant = y0;
    for (int k = 0; k * ts < 2000; k++) {
        double u = pid_paso(&c, r, termica_medir(&q));
        for (int j = 0; j < ts; j++) {        // la planta, segundo a segundo, con u fija
            termica_avanzar(&q, u, 1);
            if (q.ts > pico) pico = q.ts;
            if (fabs(q.ts - r) > 0.25) t5 = k * ts + j + 1;
        }
    }
    printf("Ts = %2.0f s: sobrepico %2.0f %%, dentro del 5 %% desde %3.0f s\n", ts, (pico - r) / 5 * 100, t5);
}

int main(void) {
    muestreo(1);  // => Ts =  1 s: sobrepico  6 %, dentro del 5 % desde 124 s
    muestreo(5);  // => Ts =  5 s: sobrepico  6 %, dentro del 5 % desde 117 s
    muestreo(15);  // => Ts = 15 s: sobrepico 13 %, dentro del 5 % desde 139 s
    muestreo(30);  // => Ts = 30 s: sobrepico 23 %, dentro del 5 % desde 205 s
}
```

Hasta 5 s, nada cambia (el tiempo hasta el 5 % baila unos segundos según dónde caigan las muestras). A 15 s, el sobrepico se duplica; a 30 s, se cuadruplica. Coincide con lo que anunciaba el margen de fase (capítulo 21): con 51°, un 6 % de sobrepico; con 38°, un 13 %; con 23°, un 23 %.

De ahí las reglas prácticas, que dicen lo mismo con palabras distintas:

- **Ts entre una décima y una cuarta parte del tiempo muerto**, o del orden de una vigésima parte de la constante de tiempo de lazo cerrado. Aquí, entre 1,5 y 4 s.
- **Diez a veinte muestras por tiempo de subida** del lazo cerrado.
- **Pérdida de fase del ZOH en el cruce por debajo de 5–10°**: ωc·Ts/2 < 0,1–0,2 rad.

Y las razones para no exagerar por el otro lado: con Ts muy corto, la integral suma incrementos diminutos (Kp·Ts/Ti·e) que en enteros se pierden por redondeo, y la derivada ve diferencias de un código entre muestras cada vez más seguidas. Este capítulo usa **Ts = 1 s**: holgado respecto a las reglas, sincronizado con el PWM lento del calefactor (un periodo por muestra) y con tiempo de sobra en el ATmega.

## En enteros, en el ATmega

El ATmega328P no tiene coma flotante por hardware: una multiplicación de `double` (que en avr-gcc es de 32 bits) son cientos de ciclos de rutina de biblioteca. Con Ts = 1 s sobraría tiempo, pero el PI en enteros es más pequeño, más predecible y el mismo código que se prueba en el PC. Las decisiones:

- **La medida, en décimas de grado** (`int16_t`): el NTC se convierte con una tabla de 17 puntos, de 0 a 80 °C cada 5 °C, y una interpolación lineal, como en el capítulo 16 de *Electrónica digital* pero con el doble de puntos (el error de interpolar baja de unas décimas a menos de 0,2 °C). La consigna, también en décimas: 600 son 60 °C.
- **La salida, en cuentas del Timer1**: en modo 14 (*fast PWM* con TOP en ICR1), con el divisor de 1024 e ICR1 = 15624, el periodo es de 15 625 cuentas de 64 µs: exactamente un segundo. El tope del 70 % son 10 937 cuentas.
- **Las ganancias, en esas unidades y multiplicadas por 64**, para que la integral no pierda las fracciones de cuenta que suma cada segundo.

```python
CUENTAS_POR_W = 15625 / 14.4                  # el periodo entero da 14,4 W
kp_cuentas = 2.0 * CUENTAS_POR_W / 10         # 2 W/K, por décima de grado
ki_cuentas = kp_cuentas * 1 / 120             # Kp·Ts/Ti por muestra
print(round(kp_cuentas, 1), round(ki_cuentas, 3), 64 * round(kp_cuentas), round(64 * ki_cuentas))  # => 217.0 1.808 13888 116
print(int(0.7 * 15625), round(13888 * 700 / 2**31 * 100, 2))  # => 10937 0.45
```

Kp son 217 cuentas por décima (por 64, 13 888: se redondea Kp a cuentas enteras antes de multiplicar), y la parte integral, 1,81 cuentas por décima y por segundo: si se guardara la integral en cuentas enteras, un error de media décima sumaría cero para siempre, y el PI dejaría un error permanente. Por 64, el incremento de la integral es 116 por décima, y la resolución, 1/64 de cuenta. El producto más grande, Kp·64 por 700 décimas de error, ocupa el 0,45 % del rango de un `int32_t`: sobra sitio.

El controlador, con la pinza y el enganche sin salto, en un fichero que compilan igual el PC y el ATmega. La tabla del NTC, en otro:

```c
// archivo: ntc.h
// ntc.h: lectura del ADC a décimas de grado, con la tabla de 0 a 80 °C cada 5 °C.
#ifndef NTC_H
#define NTC_H
#include <stdint.h>

// Códigos del ADC a 0, 5, 10... 80 °C (NTC de 10 kΩ y B = 3977 K arriba, 10 kΩ abajo).
static const uint16_t NTC_TABLA[17] = {233, 284, 338, 396, 454, 512, 568, 621, 670,
                                       715, 755, 790, 822, 849, 872, 893, 910};
#define NTC_FALLO INT16_MIN       // fuera de la tabla: sensor abierto, en corto o fuera de rango

static inline int16_t ntc_decimas(uint16_t c) {
    if (c < NTC_TABLA[0] || c >= NTC_TABLA[16]) return NTC_FALLO;
    uint8_t i = 0;
    while (c >= NTC_TABLA[i + 1]) i++;
    uint16_t a = NTC_TABLA[i], b = NTC_TABLA[i + 1];
    return (int16_t)(50 * i + 50 * (c - a) / (b - a));
}
#endif
```

```c
// archivo: pi_horno.h
// pi_horno.h: el PI de la planta térmica en enteros, igual en el PC y en el ATmega.
#ifndef PI_HORNO_H
#define PI_HORNO_H
#include <stdint.h>

#define PERIODO 15625      // cuentas del Timer1 por segundo (16 MHz / 1024)
#define U_MAX 10937        // el 70 % del periodo: unos 10 W
#define KP64 13888         // Kp = 2 W/K = 217 cuentas por décima de grado, por 64
#define KI64 116           // Kp·Ts/Ti = 217/120 = 1,81 cuentas por décima y segundo, por 64

typedef struct { int32_t i64; } pi_t;       // la parte integral, en 1/64 de cuenta

static inline int32_t limitar(int32_t x, int32_t lo, int32_t hi) {
    return x < lo ? lo : (x > hi ? hi : x);
}

// Una muestra (cada segundo): referencia y medida en décimas de grado; devuelve las cuentas en alto.
static inline uint16_t pi_paso(pi_t *c, int16_t ref, int16_t medida) {
    int16_t e = ref - medida;
    int32_t v64 = KP64 * (int32_t)e + c->i64;
    int32_t u64 = limitar(v64, 0, 64L * U_MAX);
    int32_t di = KI64 * (int32_t)e;
    if (v64 == u64 || (v64 > u64) != (di > 0))   // pinza: no integrar hacia el tope
        c->i64 = limitar(c->i64 + di, 0, 64L * U_MAX);
    return (uint16_t)(u64 >> 6);
}

// Paso de manual a automático sin salto: la integral que da la misma salida ahora mismo.
static inline void pi_enganchar(pi_t *c, int16_t ref, int16_t medida, uint16_t u) {
    c->i64 = limitar(64L * u - KP64 * (int32_t)(ref - medida), 0, 64L * U_MAX);
}
#endif
```

Además de la pinza, la integral se limita al rango del actuador, de 0 a U_MAX: es una red de seguridad, no el anti-windup (con la pinza nunca debería llegar ahí en un arranque normal). El desplazamiento final, `u64 >> 6`, se hace sobre un número que ya se ha limitado a positivo: así no hay que pensar en cómo redondea un desplazamiento de un número negativo.

¿Hace lo mismo que el de coma flotante? La prueba es el mismo arranque de 25 a 60 °C, ahora con la tabla, las décimas y las cuentas:

```c
#include <stdio.h>
#include "planta_termica.h"
#include "ntc.h"
#include "pi_horno.h"

static void arranque_fijo(int16_t ref) {
    termica_t q = {T_AMB, T_AMB, 0};
    pi_t c = {0};
    double pico = 0;
    int t_banda = 0;
    uint16_t umin = PERIODO, umax = 0;
    for (int k = 0; k < 3000; k++) {
        uint16_t n = pi_paso(&c, ref, ntc_decimas((uint16_t)termica_adc(&q)));
        termica_avanzar(&q, n * P_MAX / PERIODO, 1);
        if (q.td > pico) pico = q.td;
        if (fabs(q.ts - ref / 10.0) > 0.5) t_banda = k + 1;
        if (k >= 2000) { umin = n < umin ? n : umin; umax = n > umax ? n : umax; }
    }
    printf("consigna %d: pico %.2f C, en banda desde %d s, en reposo de %u a %u cuentas\n", ref, pico, t_banda, umin, umax);
}

int main(void) {
    arranque_fijo(600);  // => consigna 600: pico 60.11 C, en banda desde 473 s, en reposo de 7612 a 7612 cuentas
    arranque_fijo(610);  // => consigna 610: pico 61.15 C, en banda desde 480 s, en reposo de 7611 a 8061 cuentas
}
```

Con la consigna en 60 °C, el mismo sobrepico de una décima y 473 s hasta la banda, frente a los 481 del PI en coma flotante. Pero hay una diferencia curiosa: en reposo, la salida no se mueve ni una cuenta. El código 822 es justo un punto de la tabla, el de 60 °C, y da exactamente 600 décimas: el error puede valer cero, y con error cero la integral se para. Con la consigna en 61 °C, que ningún código da exactamente (los códigos vecinos caen en 60,9 y 61,1 °C), vuelve el ciclo límite: de 7611 a 8061 cuentas, 0,4 W, como el de coma flotante. En la planta real, el ruido del ADC hará saltar la medida de todos modos; lo que importa es que la cuantización no deja error permanente ni oscilaciones que el disipador note.

## El firmware

En el ATmega, el comprobador escribe aparte el `uart.h` común (capítulo 20 de *Electrónica digital*) y los dos ficheros de arriba, sin cambiar una línea:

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
// archivo: ntc.h
// ntc.h: lectura del ADC a décimas de grado, con la tabla de 0 a 80 °C cada 5 °C.
#ifndef NTC_H
#define NTC_H
#include <stdint.h>

// Códigos del ADC a 0, 5, 10... 80 °C (NTC de 10 kΩ y B = 3977 K arriba, 10 kΩ abajo).
static const uint16_t NTC_TABLA[17] = {233, 284, 338, 396, 454, 512, 568, 621, 670,
                                       715, 755, 790, 822, 849, 872, 893, 910};
#define NTC_FALLO INT16_MIN       // fuera de la tabla: sensor abierto, en corto o fuera de rango

static inline int16_t ntc_decimas(uint16_t c) {
    if (c < NTC_TABLA[0] || c >= NTC_TABLA[16]) return NTC_FALLO;
    uint8_t i = 0;
    while (c >= NTC_TABLA[i + 1]) i++;
    uint16_t a = NTC_TABLA[i], b = NTC_TABLA[i + 1];
    return (int16_t)(50 * i + 50 * (c - a) / (b - a));
}
#endif
```

```avr
// archivo: pi_horno.h
// pi_horno.h: el PI de la planta térmica en enteros, igual en el PC y en el ATmega.
#ifndef PI_HORNO_H
#define PI_HORNO_H
#include <stdint.h>

#define PERIODO 15625      // cuentas del Timer1 por segundo (16 MHz / 1024)
#define U_MAX 10937        // el 70 % del periodo: unos 10 W
#define KP64 13888         // Kp = 2 W/K = 217 cuentas por décima de grado, por 64
#define KI64 116           // Kp·Ts/Ti = 217/120 = 1,81 cuentas por décima y segundo, por 64

typedef struct { int32_t i64; } pi_t;       // la parte integral, en 1/64 de cuenta

static inline int32_t limitar(int32_t x, int32_t lo, int32_t hi) {
    return x < lo ? lo : (x > hi ? hi : x);
}

// Una muestra (cada segundo): referencia y medida en décimas de grado; devuelve las cuentas en alto.
static inline uint16_t pi_paso(pi_t *c, int16_t ref, int16_t medida) {
    int16_t e = ref - medida;
    int32_t v64 = KP64 * (int32_t)e + c->i64;
    int32_t u64 = limitar(v64, 0, 64L * U_MAX);
    int32_t di = KI64 * (int32_t)e;
    if (v64 == u64 || (v64 > u64) != (di > 0))   // pinza: no integrar hacia el tope
        c->i64 = limitar(c->i64 + di, 0, 64L * U_MAX);
    return (uint16_t)(u64 >> 6);
}

// Paso de manual a automático sin salto: la integral que da la misma salida ahora mismo.
static inline void pi_enganchar(pi_t *c, int16_t ref, int16_t medida, uint16_t u) {
    c->i64 = limitar(64L * u - KP64 * (int32_t)(ref - medida), 0, 64L * U_MAX);
}
#endif
```

Primero, cuánto cuesta. El Timer1 en modo normal y sin divisor cuenta ciclos del procesador:

```avr
#include "uart.h"
#include "ntc.h"
#include "pi_horno.h"
#include <avr/interrupt.h>
#include <avr/sleep.h>

pi_t pi = {64L * 7000};

__attribute__((noinline)) int16_t convertir(uint16_t c) { return ntc_decimas(c); }
__attribute__((noinline)) uint16_t paso(int16_t m) { return pi_paso(&pi, 600, m); }

int main(void) {
    uart_iniciar();
    TCCR1B = _BV(CS10);                   // modo normal, sin divisor: cuenta ciclos
    TCNT1 = 0;
    int16_t t = convertir(803);
    uint16_t c1 = TCNT1;
    TCNT1 = 0;
    uint16_t u = paso(t);
    uint16_t c2 = TCNT1;
    printf("ADC 803: %d decimas en %u ciclos\n", t, c1);  // => ADC 803: 570 decimas en 460 ciclos
    printf("PI: u = %u en %u ciclos\n", u, c2);  // => PI: u = 10937 en 199 ciclos
    cli();
    sleep_mode();
}
```

La conversión cuesta más que el PI (460 ciclos, casi todos en la división de 16 bits de la interpolación); juntos, 659 ciclos, 41 µs cada segundo. El procesador está libre el 99,996 % del tiempo: con esta planta, el control es lo de menos, y el firmware del capítulo 27 dedica el resto a las protecciones y a la UART.

Y el firmware que cierra el lazo. La interrupción de desbordamiento del Timer1, al empezar cada periodo, marca el segundo; el bucle principal lee el NTC, calcula y deja el valor nuevo en OCR1A, que en este modo tiene doble búfer y se carga al empezar el periodo siguiente (tabla 16-4 de la hoja del ATmega328P). Con u = 0, la salida se desconecta del temporizador en lugar de escribir OCR1A = 0, que daría un pulso de un ciclo por periodo (el mismo detalle del capítulo 11 de *Potencia*). En el simulador no hay planta térmica, así que la directiva `adc` fija la tensión del divisor: la de 40 °C los dos primeros segundos y la de 59,5 °C después (con la escala de 1023 de simavr, códigos 669 y 817):

```python
def tension(t):
    r = 10e3 * math.exp(3977 * (1 / (t + 273.15) - 1 / 298.15))
    return 5 * 10e3 / (10e3 + r)

print(round(tension(40), 4), round(tension(59.5), 4))  # => 3.2726 3.9977
```

```avr
// adc: ADC0 = 3,2726 V; ADC0 = 3,9977 V @ 2,5 s
#include "uart.h"
#include "ntc.h"
#include "pi_horno.h"
#include <avr/interrupt.h>
#include <avr/sleep.h>

static volatile uint8_t tic;
ISR(TIMER1_OVF_vect) { tic = 1; }         // una vez por segundo, al empezar cada periodo

static uint16_t adc_leer(void) {
    ADCSRA |= _BV(ADSC);
    while (ADCSRA & _BV(ADSC)) {}
    return ADC;
}

static void calefactor(uint16_t u) {       // u cuentas en alto de las 15625 del periodo
    if (u == 0) {
        TCCR1A &= ~_BV(COM1A1);             // PB1 vuelve a valer PORTB1, que es 0
        return;
    }
    OCR1A = u - 1;
    TCCR1A |= _BV(COM1A1);
}

int main(void) {
    uart_iniciar();
    DDRB |= _BV(PB1);                       // OC1A: la puerta del IRLZ44N
    ICR1 = PERIODO - 1;
    TCCR1A = _BV(WGM11);                    // modo 14: fast PWM con TOP en ICR1
    TCCR1B = _BV(WGM13) | _BV(WGM12) | _BV(CS12) | _BV(CS10);   // reloj / 1024
    TIMSK1 = _BV(TOIE1);
    ADMUX = _BV(REFS0);                     // AVCC, canal 0: el NTC
    ADCSRA = _BV(ADEN) | _BV(ADPS2) | _BV(ADPS1) | _BV(ADPS0);
    adc_leer();                             // la primera conversión, descartada
    sei();
    pi_t pi = {0};
    uint16_t c[5], u[5];
    int16_t t[5];
    for (uint8_t s = 0; s < 5; s++) {
        while (!tic) {}
        tic = 0;
        c[s] = adc_leer();
        t[s] = ntc_decimas(c[s]);
        u[s] = pi_paso(&pi, 600, t[s]);
        calefactor(u[s]);
    }
    cli();
    printf("1 s: ADC %u, %d decimas, u = %u\n", c[0], t[0], u[0]);  // => 1 s: ADC 669, 398 decimas, u = 10937
    printf("3 s: ADC %u, %d decimas, u = %u\n", c[2], t[2], u[2]);  // => 3 s: ADC 817, 592 decimas, u = 1736
    printf("5 s: ADC %u, %d decimas, u = %u, OCR1A = %u\n", c[4], t[4], u[4], OCR1A);  // => 5 s: ADC 817, 592 decimas, u = 1765, OCR1A = 1764
    sleep_mode();
}
```

Cómo leerlo:

- **A 40 °C**, el error es de 202 décimas: la proporcional pide 217 · 202 = 43 834 cuentas y el actuador da su tope, 10 937. La pinza impide que la integral crezca mientras tanto: sigue en cero.
- **A 59,2 °C** (el código 817 cae en 59,2 °C con la tabla), el error es de 8 décimas: la proporcional da 1736 cuentas, que es lo que sale a los 3 s: la integral sigue en cero porque en la muestra anterior el actuador estaba en el tope. Desde ahí suma 116 · 8 / 64 = 14,5 cuentas por segundo: 1765 a los 5 s, subiendo despacio hacia lo que haga falta.
- **OCR1A = 1764**: una cuenta menos que u, porque la salida está en alto OCR1A + 1 cuentas.

## En la mesa

Monta la planta térmica de referencia como en el capítulo 18: la resistencia de 10 Ω y 25 W en TO-220 atornillada con pasta térmica al disipador, el IRLZ44N de lado bajo con su puerta en PB1 a través de 100 Ω y 100 kΩ de puerta a masa, el 1N4007 en antiparalelo con la resistencia, el NTC pegado al disipador con pasta y cinta de aluminio y su divisor de 10 kΩ en PC0 (A0). La resistencia va a 12 V de una fuente de laboratorio con el límite de corriente en 1,3 A. **El disipador pasa de 60 °C y la resistencia, más**: no los toques en marcha ni recién apagados, apóyalos en algo que no se derrita y no dejes el montaje encendido sin vigilar. El firmware limita el ciclo de trabajo al 70 %; no quites ese límite.

Graba el firmware de arriba con dos cambios: que el bucle no termine, y que cada segundo envíe por la UART el tiempo, las décimas y u, para registrarlo en el PC. Con el disipador a temperatura ambiente, consigna 600:

- **El arranque.** Durante los primeros cinco minutos, u debe estar en 10 937 (el tope), y la temperatura, subir unos 2 °C por minuto al principio. La simulación da 60 °C en el NTC hacia los 400 s sin pasarse más de una o dos décimas; tu planta no es la del modelo (la resistencia térmica real del disipador puede ser un 30 % distinta), así que espera el mismo comportamiento con otros números.
- **El reposo.** Con la temperatura en la consigna, u se queda hacia las 7600 cuentas (7 W) y baila unas pocas centenas por el ruido del ADC, que la simulación no tiene; la temperatura no se aparta más de una o dos décimas.
- **El windup.** Cambia `pi_paso` por una versión sin la pinza (integrando siempre, con la integral limitada solo a ±64·10⁶) y repite el arranque desde frío: el NTC debe pasar de 70 °C antes de volver. Hazlo mirando: si pasa de 75 °C, corta la fuente.

## Avería

Has añadido al PI la derivada con Td = 15 s, en enteros, sin filtro, «para que llegue antes». El arranque es algo más rápido y la temperatura en reposo es tan estable como antes, pero el registro de la UART muestra que u salta cada pocos segundos entre unas 1700 y las 10 937 cuentas, y con el osciloscopio en la puerta del MOSFET se ve que el ancho del pulso cambia en casi cada periodo.

<details class="ej" markdown="1">
<summary>¿Qué pasa, por qué la temperatura no lo nota y qué harías?</summary>

La derivada sin filtro tiene una ganancia de 2·Kp·Td/Ts = 60 W/K a la frecuencia de Nyquist: cada vez que la temperatura medida cambia un código del ADC (0,17 K a 60 °C), la derivada pega un salto de unos 10 W, casi todo el rango del calefactor. En reposo, la medida cambia de código cada pocos segundos aunque la temperatura real esté quieta (está entre dos códigos y cualquier ruido la hace saltar), así que la potencia salta de 1,6 a 10 W, que son las 1700 y las 10 937 cuentas del registro. La simulación del capítulo da exactamente esos extremos.

La temperatura no lo nota porque la planta es un filtro paso bajo de 300 s: la media de la potencia sigue siendo 7 W y la capacidad térmica del disipador se come los saltos. Pero el actuador trabaja de más, y con otro actuador (un ventilador, una válvula, un motor) sería ruido, desgaste y consumo.

Arreglos, de mejor a peor: quitar la derivada (con esta planta mejora la llegada en unos 50 s, nada que justifique el ruido); filtrarla con N = 5, que deja los saltos en 1,5 W; o medir mejor (promediar 16 lecturas del ADC por muestra baja el ruido de cuantización, como en el capítulo 24 de *Electrónica analógica*). Y una comprobación de rutina: si añades una derivada, mira la salida del controlador, no solo la variable controlada.
</details>

## Resumen

- Pasar un PID a discreto es elegir cómo se aproxima la integral: Euler hacia delante, hacia atrás o Tustin. **Con Ts pequeño respecto al lazo, da igual**; con Ts grande, el problema es el retardo del muestreo, no el método.
- La **forma de posición** guarda la integral; la **de velocidad**, la salida. Son iguales en el centro y distintas en los topes.
- Con el actuador saturado, la integral sigue creciendo: es el ***windup***. En la planta térmica, 12 °C de sobrepico. Las curas: la **pinza** (no integrar hacia el tope), el **retrocálculo** (descargar la integral con u − v) y la forma de velocidad; las tres dejan el sobrepico en una décima. Los límites del integrador tienen que ser los del actuador real.
- La derivada pura amplifica el ruido sin límite: **2·Kp·Td/Ts** en Nyquist. Se filtra con **Td/N** (N de 5 a 20) y se aplica **a la medida, no al error**. Con un NTC de 10 bits, para esta planta no compensa.
- Para pasar de **manual a automático sin salto**, se inicializa la integral con u_manual − P − D. Guardar la integral ya multiplicada por su ganancia permite cambiar los parámetros en marcha.
- El muestreo añade un retardo de **Ts/2**: con Ts = 30 s, el margen de fase cae de 51° a 23° y el sobrepico se cuadruplica. Regla práctica: Ts de una décima a una cuarta parte del tiempo muerto.
- En el ATmega, el PI va en **décimas de grado y cuentas del Timer1**, con las ganancias por 64 para no perder la integral: 199 ciclos por muestra, más 460 de la tabla del NTC.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En la forma de velocidad, ¿por qué no se puede quitar el término integral y quedarse con un «P incremental»? Pruébalo en la cabeza con un error constante.</summary>

Con Ki = 0, el incremento es Δu_k = Kp·(e_k − e_{k−1}). Si el error se queda constante, aunque no sea cero, Δu = 0 y la salida no se mueve: igual que un P de posición, deja error permanente. Pero hay algo peor: la salida es la suma de todos los incrementos desde que se encendió el controlador, así que depende de la historia. Si el actuador estuvo saturado un rato, los incrementos que se recortaron no vuelven, y la salida queda desplazada respecto a la que daría un P de posición con el mismo error: el «P» ya no es una función del error, y cada saturación lo cambia. Con el término integral, en cambio, el controlador tiene un sitio al que volver: la salida que anula el error. Por eso la forma de velocidad se usa siempre con integral, y la mayoría de los fabricantes la ofrecen solo como PI o PID.
</details>

<details class="ej" markdown="1">
<summary>2. Con la planta en C, cambia la consigna del arranque de 60 a 45 °C. ¿Sigue habiendo windup sin anti-windup? ¿Y con 35 °C?</summary>

Modifica `arranque()` para que la consigna sea un parámetro y repite las tres pruebas. A 45 °C, el error inicial es de 20 K y el PI pide 40 W: sigue saturando, durante menos tiempo, y el sobrepico sin anti-windup es menor que con 60 °C pero sigue siendo de varios grados. Con 35 °C, el error inicial es de 10 K, el PI pide 20 W y el actuador da 10,08: satura solo los primeros segundos, la integral apenas se carga y el sobrepico se parece al del escalón pequeño (un 6 % del salto). La moraleja es que el windup depende del tamaño del cambio, no de la sintonía: un PI que funciona perfectamente con escalones pequeños puede pasarse mucho con uno grande, y una prueba de sintonía con escalones pequeños no lo detecta. Prueba siempre el caso con el actuador saturado.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te propone, para el PI del ATmega, guardar la integral como la suma de errores en un `int16_t` y calcular u = (KP·e + KI·suma) / 64. ¿Qué problemas le ves?</summary>

Tres. El primero, el desbordamiento: con un error de 350 décimas durante 300 s de arranque, la suma llega a 105 000, que no cabe en un `int16_t` (máximo 32 767); al desbordar, salta a negativo y el calefactor se apaga a mitad del arranque. El segundo, el windup: la propuesta no tiene pinza, y la suma crece mientras el actuador está saturado. El tercero, cambiar ganancias en marcha: con la suma de errores guardada, cambiar KI multiplica toda la historia por el factor nuevo y la salida pega un salto, mientras que guardar la integral ya multiplicada (como `pi_t.i64`) solo cambia lo que se suma desde ese momento. Y un detalle más: dividir por 64 un número con signo no es lo mismo que desplazarlo seis posiciones (la división redondea hacia cero y el desplazamiento hacia abajo), y la división de 32 bits con signo es una rutina de cientos de ciclos en el AVR. Pide que la integral se guarde en su propio `int32_t`, en unidades de la salida, con la pinza y limitada al rango del actuador, y que el desplazamiento se haga sobre un valor ya limitado a positivo.
</details>
