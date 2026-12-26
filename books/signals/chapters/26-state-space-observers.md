# Espacio de estados y observadores

Todo lo que el libro ha hecho con lazos de control ha pasado por una función de transferencia: una entrada, una salida y un cociente de polinomios en s o en z. Funciona muy bien mientras lo que interesa es la salida. Pero la planta térmica tiene dentro dos temperaturas, la del disipador y la del NTC, y el controlador solo ve la segunda, con 15 s de retraso; el motor tiene una corriente, una velocidad y una posición, y el encoder solo da la última, a saltos. Lo que hay dentro de la planta es su **estado**, y la descripción en **espacio de estados** lo pone en primer plano: en lugar de un cociente de polinomios, un sistema de ecuaciones de primer orden con todas las variables internas a la vista.

Este capítulo es una introducción, no un curso de control moderno. Verás cómo se escribe una planta en espacio de estados y su relación con la función de transferencia, cómo se discretiza con la matriz de transición, qué es la **realimentación del estado** y, sobre todo, la idea más útil en la práctica: el **observador**, un modelo de la planta que corre en el firmware, en paralelo con la planta real, y que con la medida que hay estima la que no hay. Lo aplicarás a dos problemas reales: conocer la temperatura del disipador 15 s antes de que la vea el NTC, y medir la velocidad del motor a pocas vueltas, donde contar pulsos del encoder ya no sirve. Al final, una idea del **filtro de Kalman** con un ejemplo de un solo estado.

## El estado: lo que hace falta para predecir

El **estado** de un sistema es el conjunto mínimo de números que, junto con las entradas futuras, basta para predecir todo lo que va a pasar. En un circuito, las tensiones de los condensadores y las corrientes de las bobinas: la energía almacenada. En el motor de referencia, la corriente i (la energía de la bobina) y la velocidad ω (la de la inercia). Sus dos ecuaciones, las del capítulo 9 de *Electrónica de potencia*, son de primer orden y están acopladas:

L·di/dt = v − R·i − k·ω
J·dω/dt = k·i − D·ω − (par de fricción y de carga)

Escritas con el vector de estado x = [i, ω] y la entrada u = v, son ẋ = A·x + B·u, con

A = [[−R/L, −k/L], [k/J, −D/J]],  B = [1/L, 0]

y la salida que se mide, y = C·x (con C = [0, 1] si se mide la velocidad). La fricción seca y la carga, que no son lineales ni entradas que se controlen, quedan como una perturbación aparte. La matriz A lo dice todo de la dinámica libre: sus **autovalores** son los polos del sistema (capítulo 8). Para una matriz de 2×2, salen de una ecuación de segundo grado con la traza y el determinante:

```python
import cmath
import math
import random

R, L, K, J, D = 4.33, 2.34e-3, 0.0218, 1.6e-6, 1.4e-6

def autovalores(a):
    """Autovalores de una matriz 2×2: raíces de λ² − traza·λ + det = 0."""
    traza = a[0][0] + a[1][1]
    det = a[0][0] * a[1][1] - a[0][1] * a[1][0]
    raiz = cmath.sqrt(traza * traza / 4 - det)
    return traza / 2 + raiz, traza / 2 - raiz

A_MOTOR = [[-R / L, -K / L], [K / J, -D / J]]
l1, l2 = autovalores(A_MOTOR)
print(round(l1.real, 1), round(l2.real, 1), round(-1000 / l1.real, 2), round(-1000 / l2.real, 2))  # => -72.3 -1779.0 13.84 0.56
```

Dos polos reales, en −72,3 y −1779 s⁻¹: constantes de tiempo de 13,84 ms y 0,56 ms. Son las del primer orden con retardo que el capítulo 19 sacó del escalón del motor (13,8 ms y 0,57 ms): la constante mecánica, algo más corta que R·J/k² = 14,6 ms porque la eléctrica le «roba» un poco al repartirse los polos, y la eléctrica.

¿Por qué molestarse, si la función de transferencia ya daba esos polos? Por tres razones. La primera: el espacio de estados describe igual de bien sistemas con varias entradas y varias salidas, donde los cocientes de polinomios se vuelven una matriz de ellos. La segunda: las variables internas están a la vista, con su nombre y sus unidades, y se pueden limitar, estimar o vigilar. La tercera, la de este capítulo: el modelo en espacio de estados es exactamente lo que se programa en un microcontrolador para simular la planta en tiempo real.

## La planta térmica en espacio de estados

La planta térmica tiene también dos estados: la temperatura del disipador y la del NTC, medidas como incrementos sobre el ambiente para que el modelo sea lineal (con temperaturas absolutas, el ambiente aparecería como una entrada constante). Las ecuaciones son las del capítulo 18:

C·dTd/dt = P − Td/Rth,  τs·dTs/dt = Td − Ts

que dan A = [[−1/(Rth·C), 0], [1/τs, −1/τs]], B = [1/C, 0] y C = [0, 1]: se mide el NTC. (Hay una colisión de nombres inevitable: la C de la capacidad térmica y la C de la matriz de salida; por el contexto se distinguen.) La A es triangular, así que sus autovalores son los de la diagonal: −1/300 y −1/15 s⁻¹, los dos polos de G(s) = 5/((300 s + 1)(15 s + 1)).

Para programarla hace falta la versión discreta: dado el estado en un instante y una entrada constante durante Ts (el retenedor de orden cero del capítulo 12), ¿cuál es el estado Ts segundos después? La respuesta exacta es x_{k+1} = Ad·x_k + Bd·u_k con

Ad = e^{A·Ts},  Bd = (∫₀^Ts e^{A·τ} dτ)·B

La exponencial de una matriz se define con la misma serie que la de un número, e^M = I + M + M²/2! + M³/3! + …, y para Ts pequeño respecto a las constantes de tiempo converge en pocos términos. La integral sale de la misma serie, término a término:

```python
def mat_mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(len(b))) for j in range(len(b[0]))]
            for i in range(len(a))]

def mat_suma(a, b):
    return [[a[i][j] + b[i][j] for j in range(len(a[0]))] for i in range(len(a))]

def mat_escalar(c, a):
    return [[c * x for x in fila] for fila in a]

def discretizar(a, b, ts, terminos=30):
    """Ad = e^(A·Ts) y Bd = (∫ e^(A·τ) dτ)·B, con la serie de la exponencial."""
    n = len(a)
    identidad = [[float(i == j) for j in range(n)] for i in range(n)]
    ad, integral, potencia = identidad, mat_escalar(ts, identidad), identidad
    for k in range(1, terminos):
        potencia = mat_escalar(ts / k, mat_mul(potencia, a))     # (A·Ts)^k / k!
        ad = mat_suma(ad, potencia)
        integral = mat_suma(integral, mat_escalar(ts / (k + 1), potencia))
    return ad, [sum(integral[i][j] * b[j] for j in range(n)) for i in range(n)]

RTH, CTH, TAU_S = 5.0, 60.0, 15.0
A_TERM = [[-1 / (RTH * CTH), 0.0], [1 / TAU_S, -1 / TAU_S]]
B_TERM = [1 / CTH, 0.0]
Ad, Bd = discretizar(A_TERM, B_TERM, 1.0)
a11, a21, a22 = Ad[0][0], Ad[1][0], Ad[1][1]
print([[round(x, 6) for x in fila] for fila in Ad], [round(x, 7) for x in Bd])  # => [[0.996672, 0.0], [0.064384, 0.935507]] [0.0166389, 0.0005428]
print(round(math.exp(-1 / 300), 6), round(math.exp(-1 / 15), 6))  # => 0.996672 0.935507
```

La diagonal de Ad es e^{−Ts/τ} de cada polo, como debe: en un segundo, el disipador conserva el 99,67 % de su incremento y el NTC, el 93,55 % del suyo. El término a21 = 0,064 es el calor que pasa del disipador al NTC en un segundo; Bd dice cuántos kelvin sube cada estado por cada vatio aplicado durante un segundo. Una comprobación: la ganancia en continua del modelo discreto, C·(I − Ad)⁻¹·Bd, tiene que ser la de la planta, 5 K/W. Con Ad triangular, la inversa se resuelve por sustitución:

```python
x_d = Bd[0] / (1 - a11)                       # régimen del disipador con 1 W
x_s = (Bd[1] + a21 * x_d) / (1 - a22)         # y el del NTC
print(round(x_d, 4), round(x_s, 4))  # => 5.0 5.0
```

## Realimentar el estado

Si el controlador conociera todo el estado, podría usarlo: u = −K·x + N·r, con un vector de ganancias K, una por estado, y N para escalar la consigna. El lazo cerrado es x_{k+1} = (Ad − Bd·K)·x_k + Bd·N·r, y sus polos son los autovalores de Ad − Bd·K. Con dos estados y dos ganancias, **se pueden poner los dos polos donde se quiera** (siempre que la entrada llegue a los dos estados, la condición de *controlabilidad*): la traza y el determinante de Ad − Bd·K son funciones lineales de k1 y k2, y basta con igualarlos a los del polinomio deseado. Para la planta térmica, con polos de lazo cerrado de 60 s y 20 s:

```python
def realimentacion(z1, z2):
    """K = [k1, k2] tal que Ad − Bd·K tenga autovalores z1 y z2 (traza y determinante)."""
    b1, b2 = Bd
    # traza: a11 + a22 − b1·k1 − b2·k2;  det: a11·a22 − a22·b1·k1 + (a21·b1 − a11·b2)·k2
    m = [[b1, b2], [-a22 * b1, a21 * b1 - a11 * b2]]
    v = [a11 + a22 - (z1 + z2), z1 * z2 - a11 * a22]
    det = m[0][0] * m[1][1] - m[0][1] * m[1][0]
    return (v[0] * m[1][1] - m[0][1] * v[1]) / det, (m[0][0] * v[1] - m[1][0] * v[0]) / det

z1, z2 = math.exp(-1 / 60), math.exp(-1 / 20)
k1, k2 = realimentacion(z1, z2)
cerrado = [[a11 - Bd[0] * k1, -Bd[0] * k2], [a21 - Bd[1] * k1, a22 - Bd[1] * k2]]
print(round(k1, 3), round(k2, 3), [round(z.real, 5) for z in autovalores(cerrado)], round(z1, 5), round(z2, 5))  # => -0.175 0.726 [0.98347, 0.95123] 0.98347 0.95123
```

Los polos de lazo cerrado quedan exactamente en e^{−1/60} y e^{−1/20}. Las ganancias tienen su lógica: 0,726 W por kelvin del NTC, y −0,175 W por kelvin del disipador. ¿Negativa? El disipador va por delante del NTC; si el disipador ya está caliente pero el NTC aún no se ha enterado, el término k2 seguiría empujando, y k1 lo frena: es una **anticipación**, lo que hacía la derivada del PID pero con el valor de verdad en lugar de una derivada del ruido.

La realimentación del estado tiene dos pegas, y las dos se ven aquí. La primera: no hay integral, así que cualquier error de modelo (otra Rth, otro ambiente) deja un error permanente; en la práctica se añade un estado más, la integral del error, y se coloca también su polo. La segunda, más seria: necesita el estado entero, y el disipador no se mide. Esa es la pregunta importante del capítulo: **¿se puede calcular lo que no se mide?**

## El observador

La idea es simple: si el modelo es bueno y se le dan las mismas entradas que a la planta, el modelo, corriendo en el firmware, tendrá el mismo estado que la planta. Un simulador en paralelo. El problema es que el modelo nunca es perfecto y el estado inicial no se conoce, así que el simulador se iría separando de la realidad. La solución de David Luenberger (1964) es corregirlo con la medida: comparar la salida que el modelo predice con la que mide el sensor y empujar el estado estimado en proporción a la diferencia.

x̂_{k+1} = Ad·x̂_k + Bd·u_k + L·(y_k − C·x̂_k)

La diferencia y − C·x̂ es la **innovación** (o residuo): lo que la medida trae de nuevo, lo que el modelo no ha sabido predecir. L es la ganancia del observador, un número por estado.

![Diagrama de bloques del observador. Arriba, la planta real: la entrada u, la potencia del calefactor, entra en la planta, que tiene el estado x (disipador y NTC), y de ella sale la medida y, la temperatura del NTC. Debajo, el modelo en el firmware: la misma entrada u entra, multiplicada por Bd, en un sumador; la salida del sumador pasa por un retardo de una muestra y da el estado estimado x̂; x̂ vuelve al sumador multiplicado por Ad y, multiplicado por C, da la salida estimada ŷ. Un sumador resta ŷ de la medida y: la diferencia es la innovación, que multiplicada por L entra también en el sumador del modelo. A la derecha sale x̂, que incluye la temperatura estimada del disipador, la que no se mide.](figures/26-observer.svg "El observador: el modelo corre al lado de la planta y la innovación lo corrige")

¿Cuánto vale L? El error de estimación, x − x̂, cumple (restando las dos ecuaciones) e_{k+1} = (Ad − L·C)·e_k: se apaga solo si los autovalores de Ad − L·C están dentro del círculo unidad, y se apaga tan deprisa como se quiera si se pueden colocar a voluntad. Es el mismo problema que la realimentación del estado, transpuesto: ahora la condición es que desde la salida se «vea» cada estado, la **observabilidad**, que con dos estados se comprueba con el determinante de la matriz [C; C·Ad]. Con C = [0, 1], el NTC: se observa el disipador a través de a21, el calor que le llega al NTC. Si a21 fuera cero (un NTC que no tocara el disipador), no habría forma de saber nada de él.

Para la planta térmica, con los dos polos del error en z = 0,9 (una constante de unos 10 s: el error de estimación se apaga diez veces más deprisa que el polo lento de la planta):

```python
observable = [[0.0, 1.0], [a21, a22]]         # [C; C·Ad] con C = [0, 1]
print(round(observable[0][0] * observable[1][1] - observable[0][1] * observable[1][0], 5))  # => -0.06438

def observador(p1, p2):
    """L = [l1, l2] tal que Ad − L·C tenga autovalores p1 y p2."""
    l2 = a11 + a22 - (p1 + p2)                # la traza de Ad − L·C es a11 + a22 − l2
    l1 = (p1 * p2 - a11 * (a22 - l2)) / a21   # y su determinante, a11·(a22 − l2) + l1·a21
    return l1, l2

L1, L2 = observador(0.9, 0.9)
print(round(L1, 4), round(L2, 4))  # => 0.1452 0.1322
```

El determinante no es cero: observable. Y la ganancia: por cada kelvin de innovación, la estimación del NTC se corrige 0,13 K y la del disipador, 0,15 K.

## El disipador, 15 segundos antes

Al observador, en el firmware, solo le hacen falta las dos medidas que ya tiene: la potencia que acaba de mandar y la temperatura del NTC. La planta en C, ahora con la temperatura ambiente como dato (lo necesitará la avería):

```c
// archivo: planta_termica.h
// planta_termica.h: la planta térmica de referencia, con la temperatura ambiente como dato.
#ifndef PLANTA_TERMICA_H
#define PLANTA_TERMICA_H
#include <math.h>

#define RTH 5.0         // K/W
#define CTH 60.0        // J/K
#define TAU_S 15.0      // s
#define DT_PLANTA 0.05  // s

typedef struct { double td, ts, amb; } termica_t;   // disipador, NTC y ambiente, en °C

static inline void termica_avanzar(termica_t *q, double p, double t) {
    for (double h = 0; h < t - 1e-9; h += DT_PLANTA) {
        q->td += (p - (q->td - q->amb) / RTH) / CTH * DT_PLANTA;
        q->ts += (q->td - q->ts) / TAU_S * DT_PLANTA;
    }
}

static inline int termica_adc(const termica_t *q) {          // el NTC y el ADC de 10 bits
    double r = 10e3 * exp(3977.0 * (1 / (q->ts + 273.15) - 1 / 298.15));
    return (int)(1024 * 10e3 / (10e3 + r));
}

static inline double termica_medir(const termica_t *q) {     // y la vuelta a °C
    double r = 10e3 * (1024.0 / termica_adc(q) - 1);
    return 1 / (log(r / 10e3) / 3977.0 + 1 / 298.15) - 273.15;
}
#endif
```

El observador en coma flotante, con los números de Python, y el PI del capítulo 24 cerrando el lazo con el NTC como siempre (el observador mira, no manda):

```c
// archivo: observador_f.h
// observador_f.h: el observador de la planta térmica, en coma flotante.
#ifndef OBSERVADOR_F_H
#define OBSERVADOR_F_H

typedef struct { double xd, xs, amb; } observador_t;   // incrementos sobre el ambiente supuesto

// Un segundo: potencia aplicada (W) y medida del NTC (°C). Devuelve la innovación (K).
static inline double observador_paso(observador_t *o, double p, double y) {
    double e = (y - o->amb) - o->xs;
    double xd = 0.996672 * o->xd + 0.0166389 * p + 0.1452 * e;
    double xs = 0.064384 * o->xd + 0.935507 * o->xs + 0.0005428 * p + 0.1322 * e;
    o->xd = xd;
    o->xs = xs;
    return e;
}
#endif
```

```c
#include <stdio.h>
#include "planta_termica.h"
#include "observador_f.h"

int main(void) {
    termica_t q = {25, 25, 25};
    observador_t o = {0, 0, 25};
    double integral = 0, emax = 0;
    int t_est = 0, t_ntc = 0;
    for (int k = 1; k <= 3000; k++) {
        double y = termica_medir(&q), e = 60 - y;
        double v = 2 * e + integral, p = v < 0 ? 0 : (v > 10.08 ? 10.08 : v);
        if (v == p || (v > p) != (e > 0)) integral += 2.0 / 120 * e;   // el PI del capítulo 24
        observador_paso(&o, p, y);
        termica_avanzar(&q, p, 1);
        double estimado = o.xd + o.amb;
        if (k > 30 && fabs(estimado - q.td) > emax) emax = fabs(estimado - q.td);
        if (!t_est && estimado > 50) t_est = k;
        if (!t_ntc && q.ts > 50) t_ntc = k;
        if (k == 60) printf("60 s: disipador %.2f C, NTC %.2f C, estimado %.2f C\n", q.td, q.ts, estimado);  // => 60 s: disipador 34.14 C, NTC 32.02 C, estimado 34.10 C
    }
    printf("error maximo desde los 30 s: %.2f K\n", emax);  // => error maximo desde los 30 s: 0.15 K
    printf("50 C: el observador lo ve a los %d s y el NTC a los %d s\n", t_est, t_ntc);  // => 50 C: el observador lo ve a los 207 s y el NTC a los 221 s
}
```

![Dos gráficas frente al tiempo, de 0 a 400 segundos, durante el arranque de 25 a 60 °C con el PI del capítulo 24. Arriba, la temperatura: el disipador real sube primero; la medida del NTC lo sigue por debajo y se le va acercando a medida que la subida se frena; la estimación del observador, en trazo discontinuo, va pegada al disipador real durante todo el arranque. Abajo, la diferencia con el disipador real: la del NTC baja hasta unos −2,1 K hacia los 50 s y se recupera despacio, hasta unas −0,2 K a los 400 s; la de la estimación se queda en todo momento a menos de dos décimas de cero.](figures/26-thermal-estimate.svg "El observador estima la temperatura del disipador con 15 s de adelanto sobre el NTC")

A los 60 s del arranque, el disipador está a 34,14 °C y el NTC aún marca 32,02: dos grados de diferencia, que son los 15 s de retraso por la velocidad de subida. El observador dice 34,10 °C. Desde que se le pasa el transitorio inicial (unos 30 s, tres veces la constante de 10 s que se ha elegido), su error no pasa de 0,15 K: la cuantización del ADC, que el observador filtra pero no puede quitar. El disipador llega a 50 °C a los 207 s, y el observador lo sabe entonces; el NTC se entera 14 s después.

¿Para qué sirve saberlo antes? Para las **protecciones** del capítulo 27: un corte por sobretemperatura que mire el NTC llega 15 s tarde, y en 15 s, con 10 W, el disipador sube 2,5 K. Para el **lazo**: un PI que realimente la estimación en lugar de la medida tiene 15 s menos de retardo y admite más ganancia (pruébalo en el ejercicio 2). Y para el **diagnóstico**, que es lo siguiente.

## La innovación como alarma

Si el modelo es bueno, la innovación es pequeña: ruido del ADC y poco más. Si la innovación se queda grande durante mucho tiempo, el modelo ya no describe la planta, y eso quiere decir que **algo ha cambiado en la planta**. Tres casos, con el arranque de antes durante diez minutos: la planta sana; la fuente a 10,5 V en lugar de 12 (el calefactor da un 23 % menos de lo que cree el firmware, que es lo que se le pasa al observador); y el calefactor desconectado (un fusible, un cable suelto, el MOSFET abierto), con el firmware convencido de que está dando potencia:

```c
#include <stdio.h>
#include "planta_termica.h"
#include "observador_f.h"

// Diez minutos de arranque; ganancia: la potencia que llega de verdad / la que cree el firmware.
static void probar(const char *nombre, double ganancia) {
    termica_t q = {25, 25, 25};
    observador_t o = {0, 0, 25};
    double integral = 0, e = 0;
    for (int k = 0; k < 600; k++) {
        double y = termica_medir(&q), err = 60 - y;
        double v = 2 * err + integral, p = v < 0 ? 0 : (v > 10.08 ? 10.08 : v);
        if (v == p || (v > p) != (err > 0)) integral += 2.0 / 120 * err;
        e = observador_paso(&o, p, y);
        termica_avanzar(&q, ganancia * p, 1);
    }
    printf("%s: NTC %.2f C, estimado %.2f C, innovacion %+.3f K\n", nombre, q.ts, o.xd + o.amb, e);
}

int main(void) {
    probar("sana", 1);  // => sana: NTC 59.92 C, estimado 59.90 C, innovacion +0.006 K
    probar("fuente a 10,5 V", 0.766);  // => fuente a 10,5 V: NTC 57.96 C, estimado 58.89 C, innovacion -0.236 K
    probar("calefactor abierto", 0);  // => calefactor abierto: NTC 25.00 C, estimado 28.22 C, innovacion -1.081 K
}
```

Con la planta sana, la innovación es de milésimas. Con la fuente baja, se queda en −0,24 K: el modelo predice más calor del que llega, y la corrección de L no basta para alcanzar a la medida. Con el calefactor abierto, −1,08 K de forma permanente, con la estimación del disipador en 28 °C y la medida clavada en 25. La innovación no se corrige con el tiempo porque no es un error inicial: es un desacuerdo entre el modelo y la planta. Una comprobación tan sencilla como «si la innovación pasa de 0,5 K durante un minuto, avisa» detecta un calefactor roto, un NTC despegado o una fuente caída, cosas que el PI por sí solo no distingue de una planta lenta. Es la base de la **detección de fallos con modelo**, que en los aviones, los coches y las plantas industriales vigila sensores y actuadores comparándolos con lo que deberían hacer.

## La velocidad del motor, a pocas vueltas

El segundo problema es el del capítulo 25: la velocidad se calcula por diferencias de cuentas del encoder cada milisegundo, y una cuenta son 3,14 rad/s. A 300 rad/s es un 1 % de error; a 10 rad/s, un 30 %. Medir durante más tiempo (contar durante 10 ms) da más resolución, pero diez veces más retardo; medir el tiempo entre pulsos (el método del periodo) va bien a poca velocidad pero se complica cuando no llega ningún pulso. Un observador ofrece otra salida: un modelo de la mecánica del motor que integra el par conocido, corregido con la posición medida.

El estado es x = [θ, ω] y la entrada, el par que se conoce: k·i (con la corriente medida) menos el modelo de la fricción. En un milisegundo, con par constante, la mecánica de una inercia da exactamente:

θ_{k+1} = θ_k + T·ω_k + (T²/(2J))·par,  ω_{k+1} = ω_k + (T/J)·par

y se mide θ, con C = [1, 0]. Las cuentas del observador son las mismas que las de la planta térmica: con los dos polos del error en p, la traza de Ad − L·C fija l1 = 2 − 2p y el determinante, l2 = (p − 1)²/T. La medida que se compara es el centro del escalón de la cuenta (la posición real está, en promedio, media cuenta por encima del flanco que se ha contado).

Pero el par que se conoce no es todo el par: hay una carga en el eje que el firmware no mide, y la fricción del modelo no es exactamente la real. Un par desconocido d es, para el observador, un error de modelo permanente, y deja la estimación de la velocidad sesgada. La cura clásica es añadirlo al estado: x = [θ, ω, d], con d constante (d_{k+1} = d_k), y dejar que el observador lo estime también. Con tres estados y la salida θ, el polinomio característico de Ad − L·C, escrito con u = z − 1, es u³ + l1·u² + (T·l2 + c·l3)·u + (T²/J)·l3, con c = T²/(2J); igualándolo a (u + q)³ con q = 1 − p, salen las tres ganancias. El motor y los dos observadores, en C:

```c
// archivo: motor.h
// motor.h: el motor de referencia promediado (capítulo 25) y su encoder.
#ifndef MOTOR_H
#define MOTOR_H
#include <math.h>

#define R_M 4.33
#define L_M 2.34e-3
#define K_M 0.0218
#define J_M 1.6e-6
#define TF_M 2.5e-3
#define D_M 1.4e-6
#define REDUCTORA 187.7
#define RENDIMIENTO 0.72
#define CUENTAS 2000
#define DT_MOTOR 5e-6
#define PI_ 3.14159265358979323846

typedef struct { double i, w, theta, par_salida; } motor_t;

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

```c
// archivo: observador_v.h
// observador_v.h: velocidad del motor a partir del encoder y del par conocido, cada milisegundo.
#ifndef OBSERVADOR_V_H
#define OBSERVADOR_V_H
#include "motor.h"

#define T_OBS 1e-3

typedef struct { double th, w, d; int con_par; } observador_v_t;   // rad, rad/s, N·m

// par: el par que se conoce (k·i menos la fricción del modelo); p: polo del error (por muestra).
static inline void observador_v_paso(observador_v_t *o, double par, long cuentas, double p) {
    double c = T_OBS * T_OBS / (2 * J_M);
    double e = (cuentas + 0.5) * 2 * PI_ / CUENTAS - o->th;     // el centro de la cuenta
    double l1, l2, l3 = 0;
    if (o->con_par) {                       // tres estados: (u + q)³ con u = z − 1 y q = 1 − p
        double q = 1 - p;
        l1 = 3 * q;
        l3 = q * q * q * J_M / (T_OBS * T_OBS);
        l2 = (3 * q * q - c * l3) / T_OBS;
    } else {                                // dos estados: (z − p)²
        l1 = 2 - 2 * p;
        l2 = (p - 1) * (p - 1) / T_OBS;
    }
    double total = par + o->d;
    o->th += T_OBS * o->w + c * total + l1 * e;
    o->w += T_OBS / J_M * total + l2 * e;
    o->d += l3 * e;
}
#endif
```

La prueba: el motor a 1,5 V con 0,2 N·m de carga en el eje de salida, que el observador no conoce; la fricción del modelo, un 30 % más baja que la real; y la corriente medida con un ruido de ±10 mA. Se compara, durante el segundo segundo, la velocidad real con la de diferencias y con la de los dos observadores, con los polos del error en p = 0,9 (unos 10 ms):

```c
#include <stdio.h>
#include "observador_v.h"

static unsigned semilla = 1;
static double ruido(void) {                 // de −1 a 1, siempre la misma secuencia
    semilla = semilla * 1103515245u + 12345u;
    return ((int)((semilla >> 16) % 2001) - 1000) / 1000.0;
}

static void probar(const char *nombre, int con_par) {
    motor_t m = {0};
    m.par_salida = 0.2;
    observador_v_t o = {0, 0, 0, con_par};
    long antes = 0;
    double s_dif = 0, s_obs = 0, sesgo = 0;
    semilla = 1;
    for (int k = 0; k < 2000; k++) {
        motor_avanzar(&m, 1.5, T_OBS);
        long c = motor_cuentas(&m);
        double w_dif = (c - antes) * 2 * PI_ / CUENTAS / T_OBS;
        antes = c;
        double par = K_M * (m.i + 0.01 * ruido()) - 0.7 * TF_M * tanh(o.w / 2) - D_M * o.w;
        observador_v_paso(&o, par, c, 0.9);
        if (k >= 1000) {
            s_dif += (w_dif - m.w) * (w_dif - m.w) / 1000;
            s_obs += (o.w - m.w) * (o.w - m.w) / 1000;
            sesgo += (o.w - m.w) / 1000;
        }
    }
    printf("%s: %.1f rad/s; error eficaz %.2f (diferencias) y %.2f (observador), sesgo %.2f\n", nombre, m.w, sqrt(s_dif), sqrt(s_obs), sesgo);
    if (con_par) printf("par desconocido estimado: %.2f mN.m\n", o.d * 1000);
}

int main(void) {
    probar("dos estados", 0);  // => dos estados: 32.1 rad/s; error eficaz 1.32 (diferencias) y 26.77 (observador), sesgo 26.77
    probar("tres estados", 1);  // => tres estados: 32.1 rad/s; error eficaz 1.32 (diferencias) y 0.23 (observador), sesgo 0.00
    // => par desconocido estimado: -2.24 mN.m
}
```

El observador de dos estados es un desastre: 26,8 rad/s de sesgo, casi la velocidad entera. El par que no conoce (los 1,48 mN·m de la carga reflejada por la reductora más los 0,75 de fricción que le faltan al modelo) lo empuja como un error constante, y la única forma que tiene de cuadrar la posición medida con un par equivocado es equivocarse en la velocidad. El de tres estados estima ese par (−2,24 mN·m: los 2,23 que faltan, con el signo de un par que frena) y deja la velocidad con 0,23 rad/s de error eficaz y sesgo nulo: seis veces mejor que las diferencias, sin su retardo de medio milisegundo.

![Gráfica de la velocidad del motor frente al tiempo, de 1000 a 1100 milisegundos, con el motor a unos 32 rad/s. La velocidad calculada por diferencias del encoder salta entre unos 31,4 y 34,6 rad/s, de cuenta en cuenta. La estimación del observador de tres estados es una línea casi plana pegada a la velocidad real, con un rizado de unas décimas. La del observador de dos estados está fuera de escala, hacia 59 rad/s, y se indica con una flecha hacia arriba.](figures/26-speed-observer.svg "A pocas vueltas, las diferencias del encoder saltan de cuenta en cuenta; el observador con el par desconocido como estado da la velocidad limpia")

La lección es general: **un observador es tan bueno como su modelo**, y lo que el modelo no sabe hay que meterlo en el estado. El par de perturbación estimado, además, es útil por sí mismo: se puede prealimentar (capítulo 25) para que el lazo de velocidad lo compense antes de ver el error, o vigilar, como la innovación térmica, para detectar un atasco.

## Una idea del filtro de Kalman

En todos los observadores de este capítulo, los polos del error se han elegido a ojo: «unos 10 s», «unos 10 ms». Más rápidos, el observador sigue antes los cambios reales, pero deja pasar más ruido de la medida; más lentos, filtra mejor el ruido, pero se fía más del modelo y tarda más en corregir sus errores. El **filtro de Kalman** (Rudolf Kálmán, 1960) es el observador que elige L de forma óptima con esa misma lógica, a partir de dos números: cuánto se equivoca el modelo en cada paso (la varianza Q del «ruido de proceso») y cuánto ruido trae la medida (la varianza R).

Con un solo estado se ve entero. Sea el disipador como un primer orden, x_{k+1} = a·x_k + b·u_k + w_k, medido directamente con un sensor ruidoso, y_k = x_k + v_k (por ejemplo, un termopar con un amplificador barato, con 0,2 K de ruido eficaz). El filtro lleva, además de la estimación, su **incertidumbre** P (la varianza del error de estimación), y en cada muestra hace dos cosas:

1. **Predice**: x̂⁻ = a·x̂ + b·u, y la incertidumbre crece: P⁻ = a²·P + Q.
2. **Corrige** con la medida, con la ganancia K = P⁻/(P⁻ + R): x̂ = x̂⁻ + K·(y − x̂⁻), y la incertidumbre baja: P = (1 − K)·P⁻.

La ganancia es un reparto de confianza: si la predicción es muy incierta (P⁻ grande frente a R), K se acerca a 1 y se cree a la medida; si la medida es la ruidosa, K se acerca a 0 y se cree al modelo. Empezando sin saber nada (P = 1 K²), con Q = (0,02 K)² y R = (0,2 K)²:

```python
a = math.exp(-1 / 300)
b = 5 * (1 - a)                               # K por vatio aplicado durante un segundo
Q, R_MEDIDA = 0.02**2, 0.2**2
P, ganancias = 1.0, []
for _ in range(60):
    P_pred = a * a * P + Q
    k_kalman = P_pred / (P_pred + R_MEDIDA)
    P = (1 - k_kalman) * P_pred
    ganancias.append(k_kalman)
print([round(ganancias[i], 4) for i in (0, 1, 2, 5, 10, 20, 40, 59)], round(math.sqrt(P), 4))  # => [0.9613, 0.4911, 0.3324, 0.1778, 0.1171, 0.0953, 0.0924, 0.0923] 0.0608
```

Al principio, sin historia, K ≈ 0,96: la primera medida se toma casi tal cual. Después, a medida que se acumulan medidas, la estimación se vuelve más fiable que cada medida suelta, y K baja hasta estabilizarse en **0,092**, con una incertidumbre de 0,061 K: tres veces menos que el ruido del sensor. Esa ganancia final es la de un observador de Luenberger con un polo concreto; el filtro de Kalman en régimen permanente *es* un observador, con la ganancia que minimiza el error cuadrático medio para esos Q y R.

¿Y no bastaría con una media exponencial de la medida con la misma ganancia, sin modelo? Comparando, con ruido de verdad (con semilla fija), durante un calentamiento a 10 W y un enfriamiento a 4 W:

```python
random.seed(7)
x = x_kalman = x_media = 0.0
P_k = 1.0
s_medida = s_kalman = s_media = 0.0
for k in range(1200):
    u = 10.0 if k < 600 else 4.0
    y = x + random.gauss(0, 0.2)                          # la medida ruidosa
    P_pred = a * a * P_k + Q
    g = P_pred / (P_pred + R_MEDIDA)
    x_kalman += g * (y - x_kalman)
    P_k = (1 - g) * P_pred
    x_media += ganancias[-1] * (y - x_media)              # misma ganancia, sin modelo
    if k >= 100:
        s_medida += (y - x) ** 2 / 1100
        s_kalman += (x_kalman - x) ** 2 / 1100
        s_media += (x_media - x) ** 2 / 1100
    x = a * x + b * u + random.gauss(0, 0.02)             # la planta, con su error de modelo
    x_kalman = a * x_kalman + b * u                       # la predicción para la muestra siguiente
print(round(math.sqrt(s_medida), 3), round(math.sqrt(s_kalman), 3), round(math.sqrt(s_media), 3))  # => 0.201 0.061 0.516
```

La medida suelta se equivoca 0,20 K (su ruido); el filtro de Kalman, 0,061 K, lo que prometía P; la media exponencial, **0,52 K**: peor que no filtrar. La media no sabe que la temperatura está subiendo, así que va siempre por detrás; el filtro de Kalman lo sabe por el modelo y la entrada, y solo usa la medida para corregir lo que el modelo no explica. Esa es la diferencia entre filtrar una señal y estimar un estado.

Con más estados, las fórmulas son las mismas con matrices: P es la matriz de covarianzas, K = P⁻·Cᵀ·(C·P⁻·Cᵀ + R)⁻¹, y el resto igual. Es lo que corre dentro de un GPS, de la unidad inercial de un dron o del estimador del estado de carga de una batería (capítulo 23 de *Potencia*). Elegir Q y R es la parte difícil: R se mide (el ruido del sensor con la planta quieta); Q es una confesión de cuánto se fía uno del modelo, y se ajusta probando.

## En el ATmega

El observador térmico, en enteros, con el mismo estilo que el PI del capítulo 24: estados en 1/256 de kelvin por encima del ambiente supuesto, coeficientes en Q15 (multiplicados por 32 768) y los de la entrada en Q20, porque son muy pequeños: un segundo de una cuenta del Timer1 (0,92 mW) sube el disipador 0,004 unidades de 1/256 K. Los productos caben en 32 bits (el mayor, el estado del disipador con 50 K por A11, unos 4·10⁸):

```c
// archivo: ntc.h
// ntc.h: lectura del ADC a décimas de grado, con la tabla de 0 a 80 °C cada 5 °C (capítulo 24).
#ifndef NTC_H
#define NTC_H
#include <stdint.h>

static const uint16_t NTC_TABLA[17] = {233, 284, 338, 396, 454, 512, 568, 621, 670,
                                       715, 755, 790, 822, 849, 872, 893, 910};
#define NTC_FALLO INT16_MIN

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
// archivo: observador.h
// observador.h: el observador de la planta térmica en enteros, igual en el PC y en el ATmega.
#ifndef OBSERVADOR_H
#define OBSERVADOR_H
#include <stdint.h>

// Estados en 1/256 de kelvin por encima del ambiente supuesto (25 °C).
#define OBS_A11 32659L     // 0,996672 en Q15: el disipador se enfría por Rth
#define OBS_A21 2110L      // 0,064384: el calor que llega al NTC
#define OBS_A22 30655L     // 0,935507: el NTC, con su retardo de 15 s
#define OBS_L1 4758L       // 0,1452: corrección del disipador
#define OBS_L2 4332L       // 0,1322: corrección del NTC
#define OBS_B1 4116L       // 1/256 K por cuenta del Timer1 en el disipador, en Q20
#define OBS_B2 134L        // y en el NTC
#define OBS_AMB 250        // el ambiente supuesto, en décimas de grado

typedef struct { int32_t xd, xs; } observador_t;

// Un segundo: n cuentas de calefactor aplicadas y la medida del NTC en décimas.
// Devuelve la innovación (medida menos estimación del NTC), en 1/256 de kelvin.
static inline int32_t observador_paso(observador_t *o, uint16_t n, int16_t decimas) {
    int32_t y = ((int32_t)(decimas - OBS_AMB) * 128) / 5;      // décimas a 1/256 K
    int32_t e = y - o->xs;
    int32_t xd = ((OBS_A11 * o->xd + OBS_L1 * e + 16384) >> 15) + ((OBS_B1 * n + 524288L) >> 20);
    int32_t xs = ((OBS_A21 * o->xd + OBS_A22 * o->xs + OBS_L2 * e + 16384) >> 15)
                 + ((OBS_B2 * n + 524288L) >> 20);
    o->xd = xd;
    o->xs = xs;
    return e;
}

// La temperatura estimada del disipador, en décimas de grado.
static inline int16_t observador_disipador(const observador_t *o) {
    return (int16_t)(OBS_AMB + (o->xd * 10 + 128) / 256);
}
#endif
```

Los `+ 16384` y `+ 524288` redondean al desplazar (la mitad del divisor), y los desplazamientos de números negativos, que solo aparecen por debajo del ambiente supuesto, son aritméticos en GCC y en Clang, como en el PC. Con la planta en el PC, en lazo abierto (diez minutos a 10 W y otros diez a 4,6 W), comparando con la temperatura real del disipador:

```c
#include <stdio.h>
#include "planta_termica.h"
#include "ntc.h"
#include "observador.h"

int main(void) {
    termica_t q = {25, 25, 25};
    observador_t o = {0, 0};
    double emax = 0;
    for (int k = 1; k <= 1200; k++) {
        uint16_t n = k <= 600 ? 10937 : 5000;
        observador_paso(&o, n, ntc_decimas((uint16_t)termica_adc(&q)));
        termica_avanzar(&q, n * 14.4 / 15625, 1);
        double estimado = observador_disipador(&o) / 10.0;
        if (k > 30 && fabs(estimado - q.td) > emax) emax = fabs(estimado - q.td);
        if (k == 120) printf("120 s: disipador %.2f, NTC %.2f, estimado %.1f\n", q.td, q.ts, estimado);  // => 120 s: disipador 41.62, NTC 39.85, estimado 41.6
    }
    printf("error maximo desde los 30 s: %.2f K\n", emax);  // => error maximo desde los 30 s: 0.22 K
}
```

Lo mismo que en coma flotante, con un error máximo algo mayor (0,22 K) por la tabla del NTC y el redondeo a décimas de la salida. En el chip, el paso cuesta:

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
// archivo: observador.h
// observador.h: el observador de la planta térmica en enteros, igual en el PC y en el ATmega.
#ifndef OBSERVADOR_H
#define OBSERVADOR_H
#include <stdint.h>

// Estados en 1/256 de kelvin por encima del ambiente supuesto (25 °C).
#define OBS_A11 32659L     // 0,996672 en Q15: el disipador se enfría por Rth
#define OBS_A21 2110L      // 0,064384: el calor que llega al NTC
#define OBS_A22 30655L     // 0,935507: el NTC, con su retardo de 15 s
#define OBS_L1 4758L       // 0,1452: corrección del disipador
#define OBS_L2 4332L       // 0,1322: corrección del NTC
#define OBS_B1 4116L       // 1/256 K por cuenta del Timer1 en el disipador, en Q20
#define OBS_B2 134L        // y en el NTC
#define OBS_AMB 250        // el ambiente supuesto, en décimas de grado

typedef struct { int32_t xd, xs; } observador_t;

// Un segundo: n cuentas de calefactor aplicadas y la medida del NTC en décimas.
// Devuelve la innovación (medida menos estimación del NTC), en 1/256 de kelvin.
static inline int32_t observador_paso(observador_t *o, uint16_t n, int16_t decimas) {
    int32_t y = ((int32_t)(decimas - OBS_AMB) * 128) / 5;      // décimas a 1/256 K
    int32_t e = y - o->xs;
    int32_t xd = ((OBS_A11 * o->xd + OBS_L1 * e + 16384) >> 15) + ((OBS_B1 * n + 524288L) >> 20);
    int32_t xs = ((OBS_A21 * o->xd + OBS_A22 * o->xs + OBS_L2 * e + 16384) >> 15)
                 + ((OBS_B2 * n + 524288L) >> 20);
    o->xd = xd;
    o->xs = xs;
    return e;
}

// La temperatura estimada del disipador, en décimas de grado.
static inline int16_t observador_disipador(const observador_t *o) {
    return (int16_t)(OBS_AMB + (o->xd * 10 + 128) / 256);
}
#endif
```

```avr
#include "uart.h"
#include "observador.h"
#include <avr/interrupt.h>
#include <avr/sleep.h>

observador_t obs = {16L * 256, 15L * 256};      // disipador a 41 °C y NTC a 40 °C

__attribute__((noinline)) int32_t paso(uint16_t n, int16_t d) { return observador_paso(&obs, n, d); }

int main(void) {
    uart_iniciar();
    TCCR1B = _BV(CS10);                   // el Timer1 cuenta ciclos
    TCNT1 = 0;
    int32_t e = paso(10937, 400);
    uint16_t ciclos = TCNT1;
    printf("innovacion %ld/256 K en %u ciclos; disipador %d decimas\n", e, ciclos, observador_disipador(&obs));  // => innovacion 0/256 K en 1174 ciclos; disipador 411 decimas
    cli();
    sleep_mode();
}
```

1174 ciclos, 73 µs: más que el PI y la tabla del NTC juntos (659 ciclos, capítulo 24), porque son cinco multiplicaciones de 32 bits, que el AVR hace con una rutina. Una vez por segundo, irrelevante. Con el disipador a 41 °C, el NTC a 40 °C y la medida coincidiendo con la estimación, la innovación es cero y la estimación del disipador sube a 41,1 °C con los 10 W del segundo.

## En la mesa

Añade al firmware de la planta térmica (el del capítulo 24) el observador en enteros: cada segundo, después de calcular el PI, `observador_paso` con las cuentas que se aplicaron el segundo anterior y la medida del NTC. Envía por la UART el tiempo, el NTC, la estimación del disipador y la innovación. Para comparar con la realidad, sujeta la punta de un termopar del multímetro al disipador con cinta de aluminio, junto a la resistencia (o, mejor, en un taladro pequeño con pasta térmica), y apunta su lectura cada 30 s. **Las precauciones de siempre**: no toques el disipador ni la resistencia, no dejes la planta sola, la fuente con el límite en 1,3 A.

| Medida | Valor esperado | Margen razonable |
|---|---|---|
| Arranque desde 25 °C, a los 60 s: termopar, NTC y estimación | 34,1, 32,0 y 34,1 °C | ±2 K los absolutos; la estimación, a menos de 0,5 K del termopar |
| A los 200 s: termopar menos NTC | unos 1,4 K | del doble a la mitad, según el pegado del NTC |
| Innovación con la planta sana, en reposo | menos de 0,1 K | hasta 0,3 K con un modelo de otra planta |
| Innovación con el calefactor desconectado y el PI al 70 % | −1,1 K, quieta | de −0,7 a −1,5 K |

Los valores salen del modelo de referencia; tu disipador no es el modelo. Si la estimación va sistemáticamente por delante o por detrás del termopar en el arranque, el modelo tiene otra capacidad térmica o otra Rth: identifica tu planta (capítulo 19), recalcula Ad, Bd y L en Python y vuelve a probar. Para provocar la avería del calefactor sin tocar nada caliente, apaga la salida de la fuente de laboratorio con el disipador frío y deja que el firmware siga funcionando: en un minuto, la innovación debe quedarse hacia −1 K.

## Avería

Has dejado el observador funcionando en un taller en invierno. A media mañana, con el disipador regulado a 60 °C desde hace una hora, la UART dice que la estimación del disipador está en 60,4 °C, el NTC en 60,1 °C y la innovación en −0,22 K, quieta; el termopar marca 60,1 °C. El día anterior, en verano, estimación y termopar coincidían a la décima. Nadie ha tocado el montaje.

<details class="ej" markdown="1">
<summary>¿Qué le pasa al observador? ¿Es grave?</summary>

El observador trabaja con incrementos sobre un **ambiente supuesto de 25 °C** (`OBS_AMB`). En el taller hace unos 18 °C. Para mantener 60 °C hacen falta entonces (60 − 18)/5 = 8,4 W en lugar de 7, y el modelo, que recibe esos 8,4 W, predice un disipador a 25 + 8,4·5 = 67 °C en régimen. La corrección de L lo baja hacia la medida, pero con una ganancia finita no del todo: queda un error permanente. La simulación con el ambiente real a 18 °C da exactamente eso: estimación a 60,40 °C con la planta a 60,07, una innovación de −0,22 K que no se va y hasta 0,44 K de error en el arranque. Lo grave sería creérselo para una protección (dispara antes de tiempo) o para el lazo (regula 0,4 K por debajo de lo previsto).

Es un error de modelo como el par desconocido del motor, y tiene la misma cura: **meter lo desconocido en el estado**. Un tercer estado, el desplazamiento del ambiente (constante, como el par d), con su ganancia en L, hace que el observador lo estime solo y que la estimación del disipador vuelva a coincidir con el termopar en régimen. La alternativa barata, medir el ambiente con otro NTC y pasárselo al observador, funciona si ese NTC mide el aire y no el calor del propio disipador. Y la regla general: una innovación pequeña pero constante no es ruido; es el modelo diciéndote que algo no cuadra.
</details>

## Resumen

- El **estado** es lo mínimo que hay que saber para predecir el futuro con las entradas: la energía almacenada (corrientes de bobinas, tensiones de condensadores, velocidades, temperaturas). En **espacio de estados**, ẋ = A·x + B·u, y = C·x; los **autovalores de A** son los polos.
- Se discretiza exactamente con **Ad = e^{A·Ts}** (la serie de la exponencial) y **Bd = (∫e^{A·τ}dτ)·B**. La planta térmica: Ad = [[0,9967, 0], [0,0644, 0,9355]] con Ts = 1 s.
- La **realimentación del estado**, u = −K·x + N·r, coloca todos los polos donde se quiera si el sistema es **controlable**; necesita todo el estado y una integral aparte para no dejar error.
- Un **observador** es el modelo corriendo en el firmware, corregido con la **innovación** y − C·x̂ multiplicada por L. Los polos del error, los autovalores de Ad − L·C, se colocan si el sistema es **observable**.
- En la planta térmica, el observador estima el **disipador con 15 s de adelanto** sobre el NTC y 0,15 K de error; la **innovación** sostenida detecta un calefactor abierto (−1,08 K) o una fuente baja.
- Para la velocidad del motor, un observador de dos estados con un par desconocido da un **sesgo** enorme; con el **par como tercer estado**, 0,23 rad/s de error eficaz, seis veces mejor que las diferencias. Lo que el modelo no sabe, se mete en el estado.
- El **filtro de Kalman** elige L de forma óptima a partir del ruido del modelo (Q) y de la medida (R): predice, corrige y lleva su propia incertidumbre. Con un estado, K pasa de 0,96 a 0,092 y el error baja de 0,20 a 0,061 K; una media exponencial con la misma ganancia, sin modelo, se queda en 0,52 K.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Calcula L para el observador térmico con los polos en 0,7 y en 0,98. ¿Qué esperas de cada uno con el ruido del ADC y con un error de modelo?</summary>

Con `observador(0.7, 0.7)` y `observador(0.98, 0.98)`. Con 0,7 (una constante de unos 3 s), las ganancias crecen mucho, sobre todo l1 (la del disipador, que depende de a21 en el denominador y del cuadrado de la distancia de los polos): el observador corrige en cuanto la medida se mueve, así que cada salto de código del ADC (0,17 K) mueve la estimación del disipador varias décimas. Sigue muy bien los cambios reales y se equivoca poco con un error de modelo, porque se fía de la medida. Con 0,98 (unos 50 s), las ganancias son pequeñas: la estimación es suave y casi no ve el ruido, pero tarda en corregir el estado inicial y, con un error de modelo (otra Rth, el ambiente de la avería), el error permanente crece, porque el modelo manda. Ninguno es «el bueno»: el compromiso entre ruido y error de modelo es el que el filtro de Kalman resuelve con Q y R. Comprueba las dos versiones con `observador_f.h` y la prueba del arranque.
</details>

<details class="ej" markdown="1">
<summary>2. Cambia el PI del arranque para que realimente la estimación del disipador en lugar de la medida del NTC. ¿Qué ganas? ¿Puedes subir Kp?</summary>

El retardo del NTC desaparece del lazo: la planta que ve el PI pasa a ser casi el primer orden de 300 s del disipador, con el retardo que añada el propio observador (unos segundos, por sus polos de 10 s). Con un θ efectivo menor, la regla SIMC del capítulo 22 admite una Kp mayor y una Ti menor, y el arranque llega antes con el mismo sobrepico. El precio: el lazo depende del modelo. Si el modelo se equivoca (el ambiente de la avería), el lazo regula la estimación, no el disipador, y deja el error del observador como error de regulación: 0,4 K en el caso del invierno. Y si el observador falla (un error en el firmware, un desbordamiento), el lazo se queda sin realimentación de verdad. La solución habitual es una protección independiente que mire la medida cruda del NTC, y vigilar la innovación.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te propone, para el ATmega, medir la velocidad del motor con un filtro de Kalman «completo» de tres estados, con las matrices de covarianza actualizadas en cada milisegundo en coma flotante. ¿Qué le contestas?</summary>

Que en régimen permanente la ganancia de Kalman es constante (lo has visto con un estado: a las cuarenta muestras ya no cambia), así que recalcular las covarianzas cada milisegundo es pagar mucho por nada: con tres estados son productos de matrices de 3×3 en coma flotante por software, miles de ciclos, cuando el presupuesto del lazo de velocidad es de 16 000 ciclos por milisegundo para todo. Lo sensato es calcular la ganancia de régimen en el PC, en Python, con los Q y R que se elijan, y usar en el chip un observador con esa L fija, en enteros, como el térmico: es exactamente el filtro de Kalman en régimen permanente. El filtro completo solo merece la pena si la planta o el ruido cambian con el tiempo (un sensor que se degrada, una planta no lineal que obliga a relinealizar, el filtro de Kalman extendido) o si hay que fusionar sensores que llegan a ritmos distintos. Y pídele que justifique Q y R: sin eso, «óptimo» no significa nada.
</details>
