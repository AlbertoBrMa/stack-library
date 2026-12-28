# Control vectorial del motor de imanes permanentes

El capítulo 25 de *Electrónica de potencia* movía un brushless en seis pasos y dejaba apuntado lo que hacen los controladores buenos: medir las corrientes, transformarlas a unos ejes que giran con el rotor y regularlas con dos PI. Con el inversor del capítulo 21 y las transformadas del capítulo 23 ya tienes todas las piezas. Este capítulo las monta: el **control vectorial** u **orientado al campo** (FOC, *field-oriented control*) del motor síncrono de imanes permanentes, el que llevan los coches eléctricos, los servos de las máquinas, los patinetes buenos y los gimbals de las cámaras.

La idea cabe en una frase: en los ejes d-q del rotor, el par del PMSM es proporcional a i_q, así que basta con mantener i_d en cero e i_q en lo que pida el par, y un motor de alterna se gobierna como uno de continua. Al terminar sabrás escribir el modelo del motor en ejes d-q y sus límites de tensión y corriente, sintonizar los dos lazos de corriente y el de velocidad (con las reglas de *Señales y control*), por qué hacen falta el desacoplo y el *anti-windup*, simular el accionamiento completo en Python y en C con el motor de gimbal de referencia, qué es el debilitamiento de campo y por qué en este motor casi no sirve, y por qué el ATmega del proyecto final hace un FOC «en tensión», sin medir la corriente. En la mesa verás lo que pasa sin control vectorial: el motor gira con el campo, pero la corriente no da par.

## El PMSM en ejes d-q

El motor de referencia del libro es el de gimbal tipo 2804 del capítulo 18: 7 pares de polos, en estrella, R_s = 5,0 Ω por fase, L_d = L_q = 1,5 mH (imanes superficiales), flujo de los imanes λm = 0,0045 V·s de pico por fase, J = 3·10⁻⁶ kg·m² con el disco del encoder y fricción viscosa B = 1·10⁻⁵ N·m·s. Son valores típicos de un motor de ese tamaño que fija el libro, no el catálogo de un fabricante.

En los ejes d-q, con el eje d alineado con el imán, las ecuaciones de tensión son las del capítulo 23 con ψ_d = L_d·i_d + λm y ψ_q = L_q·i_q:

v_d = R_s·i_d + L_d·di_d/dt − ω_e·L_q·i_q
v_q = R_s·i_q + L_q·di_q/dt + ω_e·(L_d·i_d + λm)

donde ω_e = p·ω_m es la velocidad eléctrica. El par es el del capítulo 18, T = 1,5·p·(λm·i_q + (L_d − L_q)·i_d·i_q), que con L_d = L_q se queda en T = 1,5·p·λm·i_q = K_t·i_q. Y la mecánica, J·dω_m/dt = T − B·ω_m − T_carga.

El techo de tensión lo pone el inversor de referencia (capítulo 21): con 12 V de bus y la secuencia cero inyectada, el vector de tensión puede llegar a Vdc/√3 de módulo. Con eso, tres números que dicen qué puede hacer el motor:

```python
import cmath
import math

P, RS, LS, LAM, J, B = 7, 5.0, 1.5e-3, 0.0045, 3e-6, 1e-5
KT = 1.5 * P * LAM                                 # N·m por amperio de i_q
VMAX = 12 / math.sqrt(3)                           # módulo máximo del vector de tensión

def regimen(w_m, i_q, i_d=0.0):
    """Tensiones v_d y v_q en régimen permanente a la velocidad mecánica w_m (rad/s)."""
    we = P * w_m
    return RS * i_d - we * LS * i_q, RS * i_q + we * (LS * i_d + LAM)

def velocidad_vacio():
    """Velocidad máxima sin carga (solo la fricción), por bisección."""
    lo, hi = 0.0, 400.0
    for _ in range(60):
        w = (lo + hi) / 2
        lo, hi = (w, hi) if math.hypot(*regimen(w, B * w / KT)) < VMAX else (lo, w)
    return lo

w0 = velocidad_vacio()
print(round(KT, 5), round(VMAX, 3))  # => 0.04725 6.928
print(round(w0, 1), round(w0 * 60 / (2 * math.pi)))  # => 212.8 2032
print(round(VMAX / RS, 3), round(KT * VMAX / RS, 4))  # => 1.386 0.0655
```

Sin carga, el motor llega a unos 213 rad/s (unas 2030 rpm): ahí la fuerza contraelectromotriz se come casi toda la tensión. Sin la fricción serían los 2100 rpm del capítulo 18, VMAX/(p·λm); los 45 mA de i_q que pide la fricción caen 0,23 V en los 5 Ω, y eso cuesta 70 rpm. Parado, la tensión máxima hace pasar 1,39 A y da 0,066 N·m, el par de arranque. Dos números más para el control: la constante de tiempo eléctrica, L/R = 0,3 ms, y la mecánica que vería un lazo de velocidad, J/B = 0,3 s (aunque con un lazo de corriente el motor se acelera mucho más deprisa que eso: con 1 A, K_t/J = 15.750 rad/s² de aceleración).

## La idea del control vectorial

Con las ecuaciones en ejes d-q, el control se ordena solo:

- **i_d = 0**: en un motor de imanes superficiales, la corriente en el eje d no da par; solo calienta (y, si es negativa, debilita el campo del imán, como verás más adelante). Se regula a cero.
- **i_q = par/K_t**: la corriente en q da par, y en proporción. Su consigna la da el lazo de velocidad (o la de posición, o directamente el par que se pide, como en un coche: el acelerador es una consigna de par).
- **Dos PI** regulan i_d e i_q midiendo las corrientes de fase, transformándolas con Clarke y Park (capítulo 23) con el ángulo eléctrico del rotor (capítulo 18), y dan las tensiones v_d y v_q.
- La **Park inversa** con el mismo ángulo las pasa a α-β, y la modulación del inversor (la SVPWM o la secuencia cero min-max del capítulo 21) las convierte en ciclos de trabajo.

![Diagrama de bloques del control vectorial de un PMSM. A la izquierda, la consigna de velocidad entra en un PI de velocidad que da la consigna de i_q; la de i_d es cero. Dos PI de corriente, uno para d y otro para q, reciben el error entre consigna y medida y, sumadas las tensiones del desacoplo, dan v_d y v_q. Un bloque de Park inversa con el ángulo θ_e las pasa a v_α y v_β; un bloque de modulación SVPWM da los tres ciclos de trabajo al inversor, que alimenta el motor. Por debajo, el camino de vuelta: las corrientes de fase i_a e i_b medidas entran en Clarke y luego en Park, con el mismo θ_e, y dan i_d e i_q medidas para los PI. El encoder del motor da el ángulo mecánico, que multiplicado por los 7 pares de polos da θ_e, y su derivada da la velocidad medida para el PI de velocidad.](figures/24-foc-blocks.svg "El control vectorial: dos lazos de corriente en ejes d-q dentro de un lazo de velocidad")

Es la cascada del capítulo 25 de *Señales y control* con un lazo de corriente desdoblado en dos y una transformación de coordenadas en cada ciclo. Todo lo que allí se dijo del lazo interno (mucho más rápido que el externo, con su prealimentación, con su límite de corriente) sigue valiendo.

## Los lazos de corriente

Con i_d e i_q como estados y el término cruzado y la fuerza contraelectromotriz como perturbaciones (se compensan aparte), cada eje es una bobina con resistencia: 1/(L·s + R). Es la planta del lazo de corriente del capítulo 25 de *Señales y control*, y se sintoniza igual: el cero del PI sobre el polo eléctrico (Ti = L/R) deja en lazo abierto un integrador puro, Kp/(L·s), y Kp = L·ωc fija el cruce. Con un microcontrolador de 32 bits que muestree las corrientes a 10 kHz (Ts = 100 µs) y aplique la tensión calculada en el periodo siguiente, el retardo total es de Ts de cálculo más medio Ts del retenedor (capítulo 24 de *Señales y control*). Con un cruce de 500 Hz:

```python
WC = 2 * math.pi * 500
KP_I, KI_I = LS * WC, RS * WC                      # V/A y V/(A·s)
TS = 100e-6

def margen(lazo, lo, hi):
    """Cruce de 0 dB (bisección logarítmica) y margen de fase, con el retardo aparte."""
    for _ in range(100):
        m = math.sqrt(lo * hi)
        lo, hi = (m, hi) if abs(lazo(m)[0]) > 1 else (lo, m)
    racional, retardo = lazo(lo)
    return round(lo, 1), round(180 + math.degrees(cmath.phase(racional)) - 360 * lo * retardo, 1)

def lazo_corriente(f):
    s = 2j * math.pi * f
    return (KP_I + KI_I / s) / (LS * s + RS), 1.5 * TS

print(round(KP_I, 3), round(KI_I), round(LS / RS * 1e3, 2))  # => 4.712 15708 0.3
print(margen(lazo_corriente, 1, 1e5))  # => (500.0, 63.0)
```

Kp = 4,71 V/A, Ti = 0,3 ms y 63° de margen de fase: el mismo resultado que el motor de continua de *Señales y control*, porque en los dos casos la planta es un integrador después de cancelar el polo y el retardo es el mismo. Cerrado, cada lazo se parece a un primer orden de 1/ωc = 0,32 ms. Podría ser más rápido con más frecuencia de muestreo, pero 500 Hz es mucho para lo que va a pedir el lazo de velocidad, y deja margen para que el ruido de la medida de corriente no se amplifique.

## El desacoplo

Los términos cruzados −ω_e·L·i_q en v_d y +ω_e·L·i_d en v_q hacen que, cuando el motor gira, un cambio en i_q empuje a i_d y al revés. Y ω_e·λm, la fuerza contraelectromotriz, es una perturbación grande en el eje q: a 100 rad/s son 3,15 V. Los tres se conocen (la velocidad se mide, L y λm están en el modelo), así que se **prealimentan**: se suman a la salida de los PI, que solo tienen que corregir lo que el modelo no explica.

v_d = PI_d(error de i_d) − ω_e·L·i_q
v_q = PI_q(error de i_q) + ω_e·(L·i_d + λm)

Es la prealimentación de la fuerza contraelectromotriz del capítulo 25 de *Señales y control*, con los dos términos de rotación añadidos.

## Saturación y *anti-windup*

Los dos PI de corriente comparten un recurso: el módulo del vector de tensión no puede pasar de Vdc/√3. Si lo que piden v_d y v_q juntas lo supera, hay que recortar, y la forma de hacerlo importa. Recortar cada eje por separado deforma la dirección del vector; lo correcto es escalar los dos a la vez hasta el círculo (o, en los accionamientos que dan prioridad al par, dar a v_d lo que pida y a v_q lo que quede). Y mientras se recorta, los integradores no deben seguir sumando un error que el actuador no puede corregir: es el *windup* del capítulo 24 de *Señales y control*, y la cura más sencilla es la misma, congelar la integral mientras la salida está saturada. El lazo de velocidad tiene su propio límite, el de corriente (1 A en las simulaciones de este capítulo, para no calentar el motor de gimbal), con su propia pinza.

## El lazo de velocidad

Con el lazo de corriente cerrado, la planta del lazo de velocidad es K_t/(J·s + B) por un primer orden de 0,32 ms: casi un integrador. Las reglas son las de *Señales y control* (capítulo 25): Kp = J·ωc/K_t para que la ganancia de lazo valga 1 en el cruce y Ti = 4/ωc para que el cero del PI no se coma más de unos 14° de fase. Con la velocidad medida cada milisegundo (otro retardo de 1,5 ms) y un cruce de 30 Hz:

```python
WCW = 2 * math.pi * 30
KP_W = J * WCW / KT                                 # A por rad/s
TI_W = 4 / WCW
TSW = 1e-3

def lazo_velocidad(f):
    s = 2j * math.pi * f
    pi = KP_W * (1 + 1 / (TI_W * s))
    return pi / (s / WC + 1) * KT / (J * s + B), 1.5 * TSW + 1.5 * TS

print(round(KP_W, 5), round(TI_W * 1e3, 1), margen(lazo_velocidad, 1, 1e4))  # => 0.01197 21.2 (30.8, 55.5)
```

Cruza a 30,8 Hz con 55,5° de margen. La ganancia es muy pequeña (12 mA por rad/s de error) porque el rotor apenas tiene inercia: un error de 100 rad/s pide 1,2 A, más de lo que permite el límite, así que en los escalones grandes el lazo estará saturado al principio.

## El accionamiento completo, en Python

La simulación junta todo: el motor en ejes d-q integrado con Euler en pasos de 1 µs (cien por periodo de control), el inversor promediado (aplica exactamente la tensión pedida, con un periodo de retardo, y la recorta al círculo de Vdc/√3), los dos PI de corriente con su desacoplo cada 100 µs y el de velocidad cada milisegundo. El ángulo y las corrientes se suponen medidos sin error; la resolución del sensor de posición real aparece en el proyecto del capítulo 28.

```python
TICS, CADA_W, DT = 100, 10, 1e-6                   # pasos del motor por periodo; periodos por lazo de velocidad
I_MAX = 1.0
KI_W = KP_W / TI_W

def simular(periodos, ref_w=None, ref_iq=None, carga=None, cruzados=True, w_fija=None):
    """Devuelve (periodo, i_d, i_q, w_m, i_q de consigna) al principio de cada periodo de 100 µs."""
    i_d = i_q = int_d = int_q = int_w = iq_ref = 0.0
    w = w_fija or 0.0
    v_ap = (0.0, 0.0)                                  # la tensión que el inversor aplica ahora
    reg = []
    for k in range(periodos):
        we = P * w
        if ref_w and k % CADA_W == 0:                  # lazo de velocidad, con su pinza
            e = ref_w(k) - w
            u = KP_W * e + int_w
            if abs(u) > I_MAX:
                u = math.copysign(I_MAX, u)
            else:
                int_w += KI_W * TS * CADA_W * e
            iq_ref = u
        if ref_iq:
            iq_ref = ref_iq(k)
        e_d, e_q = -i_d, iq_ref - i_q                  # consigna de i_d: cero
        v_d = KP_I * e_d + int_d
        v_q = KP_I * e_q + int_q + we * LAM            # prealimentación de la fcem
        if cruzados:
            v_d -= we * LS * i_q
            v_q += we * LS * i_d
        modulo = math.hypot(v_d, v_q)
        if modulo > VMAX:                              # recorta el vector y congela las integrales
            v_d, v_q = v_d * VMAX / modulo, v_q * VMAX / modulo
        else:
            int_d += KI_I * TS * e_d
            int_q += KI_I * TS * e_q
        reg.append((k, i_d, i_q, w, iq_ref))
        for _ in range(TICS):                          # el motor, durante un periodo
            we = P * w
            di_d = (v_ap[0] - RS * i_d + we * LS * i_q) / LS
            di_q = (v_ap[1] - RS * i_q - we * (LS * i_d + LAM)) / LS
            if w_fija is None:
                w += (KT * i_q - B * w - (carga(k) if carga else 0.0)) / J * DT
            i_d += di_d * DT
            i_q += di_q * DT
        v_ap = (v_d, v_q)                              # se aplica en el periodo siguiente
    return reg
```

Primero, el lazo de corriente solo, con el rotor bloqueado: un escalón de 0,5 A en la consigna de i_q.

```python
r = simular(25, ref_iq=lambda k: 0.5 if k >= 10 else 0.0, w_fija=0.0)
print([round(x[2], 3) for x in r[10:20]])  # => [0.0, 0.0, 0.134, 0.274, 0.383, 0.457, 0.5, 0.522, 0.53, 0.53]
```

Dos periodos sin moverse (el retardo de cálculo y el del inversor), y luego una subida de primer orden con un 6 % de sobrepico: llega al 90 % medio milisegundo después del escalón. Ahora el desacoplo, con el motor girando a 100 rad/s (700 rad/s eléctricos) y el mismo escalón, con los términos cruzados y sin ellos:

```python
con = simular(50, ref_iq=lambda k: 0.5 if k >= 20 else 0.0, w_fija=100.0)
sin = simular(50, ref_iq=lambda k: 0.5 if k >= 20 else 0.0, w_fija=100.0, cruzados=False)
print(round(max(abs(x[1]) for x in con[20:]), 3), round(max(abs(x[1]) for x in sin[20:]), 3))  # => 0.022 0.05
print(round(700 * LS, 2))  # => 1.05
```

Sin los términos cruzados, el escalón de i_q arrastra a i_d hasta 50 mA; con ellos, a 22 mA (lo que queda es el retardo: el desacoplo usa las corrientes de hace un periodo). En este motor el efecto es pequeño porque ω_e·L = 1,05 Ω es poco frente a R = 5 Ω. En el motor de tracción de un coche, con resistencias de milésimas de ohmio y miles de radianes eléctricos por segundo, ω_e·L es cientos de veces R, y sin desacoplo los dos lazos se pelean.

Y el accionamiento completo: escalón de velocidad de 0 a 100 rad/s (955 rpm) a los 10 ms y, a los 150 ms, un par de carga de 0,02 N·m, el 42 % del que da 1 A:

```python
r = simular(3000, ref_w=lambda k: 100.0 if k >= 100 else 0.0, carga=lambda k: 0.02 if k >= 1500 else 0.0)
t90 = (next(x[0] for x in r if x[3] >= 90) - 100) * TS
print(round(t90 * 1e3, 1), round(max(x[3] for x in r), 1), round(max(x[2] for x in r), 3))  # => 8.9 109.4 1.053
print(round(min(x[3] for x in r[1500:]), 1), round(r[-1][3], 2), round(r[-1][2], 3))  # => 72.4 100.0 0.444
```

![Dos gráficas frente al tiempo, de 0 a 300 ms, del accionamiento simulado. Arriba, la velocidad mecánica: la consigna salta de 0 a 100 rad/s a los 10 ms; la velocidad sube muy deprisa, llega al 90 % en 9 ms, se pasa hasta 109 rad/s y vuelve a 100 hacia los 50 ms; a los 150 ms, al aparecer la carga, cae hasta 72 rad/s y se recupera en unos 50 ms. Abajo, las corrientes i_q e i_d: i_q salta al límite de 1 A al arrancar y en unos 20 ms baja casi a cero, y con la carga sube a 0,44 A y se queda ahí; i_d se mantiene prácticamente en cero todo el tiempo.](figures/24-speed-step.svg "El accionamiento completo: acelera en el límite de corriente, se pasa un 9 % y aguanta la carga")

El motor arranca con i_q en el límite (llega a 1,05 A: el lazo de corriente se pasa un poco de la consigna de 1 A); en cuanto la velocidad crece, el lazo de velocidad sale de la saturación y suelta corriente, y el 90 % de la velocidad llega a los 8,9 ms. Se pasa un 9 %, porque el lazo de velocidad ha estado saturado y, aunque la integral se congela, la consigna de corriente tarda en bajar. Cuando entra la carga, la velocidad cae a 72 rad/s: el rotor de un motor de gimbal casi no tiene inercia y pierde 6,7 rad/s por milisegundo antes de que el lazo, que solo mira cada milisegundo, reaccione. Al final, la integral pone los 0,444 A que dan el par de la carga más el de la fricción, e i_d se ha quedado en cero todo el tiempo: el par por amperio es el máximo posible.

## El mismo lazo, en C

El firmware de un accionamiento no corre en Python. El mismo algoritmo en C, con la planta simulada en C, sirve para dos cosas: comprobar que la traducción no ha cambiado nada (los números tienen que salir iguales) y tener un banco de pruebas del controlador que se compila con el mismo código que irá al microcontrolador. Aquí, en `double`; en un Cortex-M4 con unidad de coma flotante iría en `float`, y en un microcontrolador sin ella, en Q15 como las transformadas del capítulo 23:

```c
#include <math.h>
#include <stdio.h>

#define P 7
#define RS 5.0
#define LS 1.5e-3
#define LAM 0.0045
#define JM 3e-6
#define BM 1e-5
#define TS 100e-6
#define DT 1e-6
#define TICS 100
#define CADA_W 10
#define I_MAX 1.0
#define PI_ 3.14159265358979323846

typedef struct { double kp, ki, integral; } Pi;
typedef struct { double i_d, i_q, w; } Motor;

static const double KT = 1.5 * P * LAM;

// Un periodo de control: lazo de velocidad (si toca), dos PI de corriente con desacoplo y
// recorte del vector al círculo de Vdc/√3. Devuelve la tensión para el periodo siguiente.
static void control(const Motor *m, double ref_w, int toca_w, Pi *pw, Pi *pd, Pi *pq,
                    double *iq_ref, double *v_d, double *v_q) {
    const double vmax = 12.0 / sqrt(3.0), we = P * m->w;
    if (toca_w) {
        double e = ref_w - m->w, u = pw->kp * e + pw->integral;
        if (fabs(u) > I_MAX) u = copysign(I_MAX, u);
        else pw->integral += pw->ki * TS * CADA_W * e;
        *iq_ref = u;
    }
    double e_d = -m->i_d, e_q = *iq_ref - m->i_q;
    double vd = pd->kp * e_d + pd->integral - we * LS * m->i_q;
    double vq = pq->kp * e_q + pq->integral + we * LAM + we * LS * m->i_d;
    double mod = hypot(vd, vq);
    if (mod > vmax) {
        vd *= vmax / mod;
        vq *= vmax / mod;
    } else {
        pd->integral += pd->ki * TS * e_d;
        pq->integral += pq->ki * TS * e_q;
    }
    *v_d = vd;
    *v_q = vq;
}

static void planta(Motor *m, double v_d, double v_q, double carga) {
    for (int n = 0; n < TICS; n++) {
        double we = P * m->w;
        double di_d = (v_d - RS * m->i_d + we * LS * m->i_q) / LS;
        double di_q = (v_q - RS * m->i_q - we * (LS * m->i_d + LAM)) / LS;
        m->w += (KT * m->i_q - BM * m->w - carga) / JM * DT;
        m->i_d += di_d * DT;
        m->i_q += di_q * DT;
    }
}

int main(void) {
    const double wc = 2 * PI_ * 500, wcw = 2 * PI_ * 30;
    Pi pd = {LS * wc, RS * wc, 0}, pq = pd;
    Pi pw = {JM * wcw / KT, JM * wcw / KT / (4 / wcw), 0};
    Motor m = {0, 0, 0};
    double iq_ref = 0, vd_ap = 0, vq_ap = 0, w_max = 0, iq_max = 0, w_min = 1e9;
    int t90 = -1;
    for (int k = 0; k < 3000; k++) {
        double vd, vq;
        if (m.w > w_max) w_max = m.w;
        if (m.i_q > iq_max) iq_max = m.i_q;
        if (k >= 1500 && m.w < w_min) w_min = m.w;
        if (t90 < 0 && m.w >= 90) t90 = k - 100;
        control(&m, k >= 100 ? 100.0 : 0.0, k % CADA_W == 0, &pw, &pd, &pq, &iq_ref, &vd, &vq);
        planta(&m, vd_ap, vq_ap, k >= 1500 ? 0.02 : 0.0);
        vd_ap = vd;
        vq_ap = vq;
    }
    printf("t90 = %.1f ms, maximo %.1f rad/s, iq maxima %.3f A\n", t90 * TS * 1e3, w_max, iq_max);  // => t90 = 8.9 ms, maximo 109.4 rad/s, iq maxima 1.053 A
    printf("con carga: minimo %.1f, final %.2f rad/s, iq %.3f A\n", w_min, m.w, m.i_q);  // => con carga: minimo 72.4, final 100.00 rad/s, iq 0.444 A
    return 0;
}
```

Las cifras coinciden con las de Python hasta el último decimal impreso. La estructura es la que tendría el firmware: `control` es lo que corre en la interrupción del PWM, y `planta` se sustituye por las medidas del ADC y del encoder. Lo único que cambia al pasar al microcontrolador es de dónde salen `m->i_d`, `m->i_q` y `m->w`: de Clarke y Park sobre las corrientes medidas, y de las diferencias del encoder.

## Más velocidad: el debilitamiento de campo

¿Y si hace falta ir más deprisa que los 213 rad/s de vacío? La fuerza contraelectromotriz ω_e·λm ha llegado al techo de tensión. En el eje q no se puede hacer nada, pero en el d sí: una i_d **negativa** crea un flujo que se opone al del imán, ψ_d = λm + L_d·i_d baja, y con él la tensión de rotación. Es el **debilitamiento de campo**, el mismo que el del motor de inducción por encima de su frecuencia nominal (capítulo 22), conseguido con corriente en lugar de bajando el flujo de excitación.

```python
def velocidad_maxima(i_d):
    lo, hi = 0.0, 1000.0
    for _ in range(60):
        w = (lo + hi) / 2
        lo, hi = (w, hi) if math.hypot(*regimen(w, B * w / KT, i_d)) < VMAX else (lo, w)
    return round(lo, 1)

print([velocidad_maxima(i) for i in (0.0, -0.5, -1.0)])  # => [212.8, 234.8, 212.6]
print(round(-LAM / LS, 1))  # => -3.0
```

En este motor sirve poco: con −0,5 A en el eje d, la velocidad máxima sube un 10 %, y con −1 A vuelve a donde estaba. La razón es la misma que hacía pequeño el acoplamiento: R_s es grande, y la caída R_s·i_d, que está en el eje d, crece con la corriente hasta comerse la tensión que se ahorra en el eje q al bajar la fuerza contraelectromotriz. Hay una i_d óptima, y aquí es pequeña. Para anular del todo el flujo del imán harían falta −λm/L_d = −3 A, más del doble de lo que el motor aguanta. En un motor de coche, con resistencias diminutas y la L_d grande de un IPM (capítulo 18), el debilitamiento de campo duplica o triplica la velocidad útil, y es la razón de que un motor de tracción pueda dar su potencia en un margen de velocidades tan amplio sin caja de cambios.

## FOC en tensión: cuando no se mide la corriente

Medir dos corrientes de fase con buena resolución, sincronizadas con el PWM, y hacer Clarke, Park, dos PI y la Park inversa a 10 kHz es mucho para un ATmega (el capítulo 23 midió 350 ciclos solo para Clarke y Park). El motor de gimbal tiene una ventaja que lo hace innecesario: su resistencia es tan alta que, en régimen, la corriente la deciden la tensión y la fuerza contraelectromotriz, sin dinámica que valga la pena regular (L/R = 0,3 ms). Si se conoce el modelo, se puede calcular la tensión que da la corriente que se quiere:

v_d = −ω_e·L·i_q,ref, v_q = R_s·i_q,ref + ω_e·λm

y aplicarla sin medir nada. Es el **FOC en tensión** (o en lazo abierto de corriente) que usan muchos controladores de gimbal y el proyecto del capítulo 28. Sigue siendo control vectorial: la tensión se orienta con el ángulo medido del rotor, y la corriente sale en el eje q. Lo que se pierde es la robustez: si el modelo se equivoca, la corriente también. El cobre aumenta su resistencia un 0,39 % por grado (el coeficiente del cobre recocido), y un motor de gimbal trabajando se calienta fácilmente 40 o 50 K:

```python
def iq_real(iq_ref, w_m, rs_real):
    """i_q de régimen si la tensión se calcula con RS pero el motor tiene rs_real (i_d ≈ 0)."""
    we = P * w_m
    vq = RS * iq_ref + we * LAM
    return (vq - we * LAM) / rs_real

caliente = RS * (1 + 0.0039 * 50)
print(round(caliente, 2), round(iq_real(0.5, 100, caliente), 3))  # => 5.98 0.418
```

Con el motor 50 K más caliente, R_s pasa a 5,98 Ω y, con 0,5 A pedidos, salen 0,418 A: el par cae un 16 % sin que el controlador se entere (a cualquier velocidad, porque la fuerza contraelectromotriz prealimentada se cancela con la real). Para un gimbal, que cierra un lazo de posición por encima, es una pérdida de ganancia que el lazo externo absorbe; para un servo de par, sería inaceptable. Por eso el FOC en tensión es una solución para motores pequeños de alta resistencia y microcontroladores modestos, y los accionamientos de verdad miden la corriente.

## El ángulo: alinear y no equivocarse

Todo depende de θ_e. El encoder da el ángulo mecánico desde un cero arbitrario; el control necesita el ángulo eléctrico desde el eje del imán. El capítulo 18 explicó la conversión (multiplicar por p y restar un desfase) y el capítulo 23, lo que cuesta un error: el par cae con cos δ y, pasados 90°, cambia de signo. El desfase se mide **alineando**: con el motor libre, se aplica una tensión fija en el eje α (por ejemplo, 2 V: unos 0,4 A en la fase a con estos 5 Ω), el rotor gira hasta que su imán se alinea con el campo, y la lectura del encoder en ese momento es el cero eléctrico. Dos cuidados que se ven mucho en código revisado:

- Alinear con poca corriente y esperar a que el rotor se pare (con la inercia y la fricción de un gimbal, unas décimas de segundo). Si hay una carga que tire del eje, el rotor no llega al equilibrio y el desfase queda mal.
- Comprobar el **sentido**: después de alinear, girar el campo un poco en el sentido positivo y verificar que el encoder cuenta hacia arriba. Si cuenta al revés, la realimentación es positiva y el primer escalón de par embala o bloquea el motor (la avería del capítulo 28 de *Señales y control*, ahora en tres fases).

## En la mesa

La práctica muestra lo que el control vectorial evita. Sin sensor de posición (llega en el capítulo 28), el inversor de referencia alimenta el motor de gimbal con un vector de tensión que gira a velocidad fija: el motor lo sigue como un paso a paso, sincronizado, pero el ángulo entre el campo y el imán lo decide la física, no el control. Con la carga de un motor de gimbal sin nada en el eje (solo la fricción), el imán se queda casi alineado con el campo: casi toda la corriente va al eje d, calienta y no da par.

- El inversor de referencia del capítulo 21, con la fuente a **12 V y el límite de corriente en 0,3 A**.
- El motor de gimbal de referencia, **sujeto a la mesa** con una brida o un soporte impreso, con un trozo de cinta adhesiva en la campana como marca para ver el giro. No toques la campana mientras gira (es un outrunner: gira la carcasa).
- El firmware del capítulo 21 con `inv_amplitud(43)` (2,02 V de pico por fase) y la frecuencia eléctrica por la UART: 5, 10, 20 y 40 Hz son 43, 86, 171 y 343 rpm del motor.
- El multímetro en serie con la alimentación de 12 V, para medir la corriente de la fuente.

Lo esperado sale del régimen permanente del modelo en ejes d-q: a cada velocidad, el ángulo δ entre el vector de tensión y el eje d del rotor se ajusta solo hasta que el par iguala la fricción. Para la corriente de la fuente se suma a R_s la resistencia de un transistor del DRV8313 (0,24 Ω típicos), que está en serie con cada fase en todo momento:

```python
def sincrono(v, fe, carga=0.0):
    """Ángulo δ (grados), i_d, i_q y |i| en régimen con un vector de tensión v que gira a fe."""
    we = 2 * math.pi * fe
    falta = (B * we / P + carga) / KT                  # la i_q que pide la fricción y la carga
    def corrientes(d):
        vd, vq = v * math.cos(d), v * math.sin(d) - we * LAM
        det = RS * RS + (we * LS) ** 2
        return (RS * vd + we * LS * vq) / det, (RS * vq - we * LS * vd) / det
    lo, hi = -math.pi / 2, math.pi / 2
    for _ in range(100):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if corrientes(m)[1] < falta else (lo, m)
    i_d, i_q = corrientes(lo)
    return round(math.degrees(lo), 1), round(i_d, 3), round(i_q, 4), round(math.hypot(i_d, i_q), 3)

V_MESA = 6 * 43 / 128
FES = (5, 10, 20, 40)
res = [sincrono(V_MESA, fe) for fe in FES]
print([x[3] for x in res])  # => [0.402, 0.398, 0.381, 0.311]
print([x[2] for x in res])  # => [0.0009, 0.0019, 0.0038, 0.0076]
print([round(1.5 * (RS + 0.24) * x[3] ** 2 / 12 * 1000) for x in res])  # => [106, 104, 95, 63]
```

| Medida | Valor esperado | Margen razonable |
|---|---|---|
| Velocidad del motor a 5, 10, 20 y 40 Hz | 43, 86, 171 y 343 rpm (exactas: síncrono) | — |
| Corriente de la fuente a 5, 10, 20 y 40 Hz | 106, 104, 95 y 63 mA | ±30 % (la R real del motor, la fricción, las pérdidas del DRV8313) |
| Temperatura de la campana tras 5 minutos a 5 Hz | tibia: más de 1 W en un motor de unos 20 g | — |
| Frecuencia a la que el motor pierde el sincronismo y vibra | entre 60 y 70 Hz | ±20 % |

La segunda línea es la lección: unos 0,4 A de corriente de fase y entre 1 y 8 **miliamperios** en el eje q. El motor gira, pero casi toda la corriente va al eje d, empujando el imán contra sí mismo: más de un vatio que calienta el motor para dar un par de fricción de milésimas de N·m. Con FOC, la misma fricción se vencería con unos pocos miliamperios de i_q y el motor estaría frío. A medida que sube la frecuencia, la fuerza contraelectromotriz se acerca a la tensión aplicada y la corriente baja, hasta que, entre 60 y 70 Hz, ya no hay tensión para dar ni el par de la fricción y el motor se desengancha.

## Avería

Un compañero ha preparado el firmware con una orden que recibe la velocidad en rpm y la convierte en frecuencia eléctrica. Pide 86 rpm y el motor gira a 171 (lo ha medido grabando la marca de la campana con el móvil). Pide 200 rpm y el motor vibra, hace ruido y se queda casi parado. La corriente de la fuente a 86 rpm pedidas es la que la tabla da para 20 Hz.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

El motor gira justo al doble de lo pedido, y la corriente es la de 20 Hz en lugar de la de 10: el firmware genera el doble de frecuencia eléctrica de la que toca. La conversión es f_e = p·n/60, y el factor 2 sale de usar el número de **polos** (14, los imanes que se cuentan en la campana de un 2804) en lugar del de **pares de polos** (7):

```python
def fe_pedida(rpm, pares):
    return pares * rpm / 60

print(round(fe_pedida(86, 7), 1), round(fe_pedida(86, 14), 1), round(fe_pedida(200, 14), 1))  # => 10.0 20.1 46.7
```

Con 14, las 86 rpm se convierten en 20,1 Hz (172 rpm reales) y las 200 en 46,7 Hz… que deberían funcionar, pero el firmware arranca de golpe a esa frecuencia: el rotor, parado, no puede saltar a 400 rpm en un instante, se queda atrás del campo, el par oscila entre positivo y negativo y el motor vibra sin arrancar. Es la pérdida de sincronismo en el arranque de cualquier motor síncrono sin control (capítulo 17), y por eso un arranque en lazo abierto necesita una rampa de frecuencia, como el V/f del capítulo 22. Las dos correcciones: `PARES = 7` (y un comentario que diga «pares de polos, no imanes») y una rampa. Con FOC, el primer error haría que el ángulo eléctrico calculado girase al doble que el real: el par cambiaría de signo varias veces por vuelta y el motor vibraría en cualquier caso.
</details>

## Resumen

- En ejes d-q, el PMSM se describe con v_d = R·i_d + L_d·di_d/dt − ω_e·L_q·i_q y v_q = R·i_q + L_q·di_q/dt + ω_e·(L_d·i_d + λm); el par es 1,5·p·(λm·i_q + (L_d − L_q)·i_d·i_q). Con L_d = L_q, solo i_q da par.
- El **control vectorial** regula i_d = 0 e i_q = par/K_t con dos PI en ejes d-q; las tensiones vuelven a las tres fases con la Park inversa y la SVPWM.
- Cada lazo de corriente es la planta 1/(L·s + R): Ti = L/R y Kp = L·ωc. Con Ts = 100 µs y un cruce de 500 Hz, 63° de margen.
- El **desacoplo** prealimenta −ω_e·L·i_q, +ω_e·L·i_d y la fuerza contraelectromotriz ω_e·λm; pesa más cuanto mayor es ω_e·L frente a R.
- El vector de tensión se recorta al círculo de Vdc/√3 escalando v_d y v_q a la vez, con las integrales congeladas mientras tanto.
- El motor de referencia llega a unos 213 rad/s en vacío con 12 V; el debilitamiento de campo (i_d < 0) apenas lo mejora porque R es grande.
- El **FOC en tensión** calcula v_d y v_q con el modelo, sin medir la corriente: vale para motores de alta resistencia, pero el par depende de R, que cambia con la temperatura.
- Todo depende del ángulo eléctrico: un desfase mal medido o un número de pares de polos equivocado rompen el control.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué, en un motor de imanes superficiales, la consigna de i_d es cero y no, por ejemplo, la que haga mínima la corriente total para cada par?</summary>

Porque son lo mismo. Con L_d = L_q, el par es K_t·i_q y no depende de i_d. Para un par dado, i_q está fijada, y el módulo de la corriente, √(i_d² + i_q²), es mínimo con i_d = 0. Como las pérdidas en el cobre van con el cuadrado del módulo (1,5·R·|i|²), i_d = 0 es también la consigna de mínimas pérdidas: el **máximo par por amperio** (MTPA). En un IPM, con L_d < L_q, cambia: una i_d negativa añade par de reluctancia, (L_d − L_q)·i_d·i_q > 0, y el MTPA está en un ángulo de corriente por encima de 90°. Los accionamientos de coches calculan ese ángulo (o lo sacan de una tabla medida en el banco de pruebas) para cada par. Las dos excepciones en un SPM son el debilitamiento de campo, a alta velocidad, y algunas técnicas de estimación de posición sin sensor que inyectan señal en d.
</details>

<details class="ej" markdown="1">
<summary>2. Con los mismos lazos, ¿qué par de carga constante puede aguantar el motor a 150 rad/s? ¿Qué lo limita?</summary>

En régimen, con i_d = 0, la tensión necesaria es v_q = R·i_q + ω_e·λm y v_d = −ω_e·L·i_q, y su módulo no puede pasar de Vdc/√3. La corriente máxima a 150 rad/s sale de igualar:

```python
def iq_max_tension(w_m):
    lo, hi = 0.0, 5.0
    for _ in range(60):
        i = (lo + hi) / 2
        lo, hi = (i, hi) if math.hypot(*regimen(w_m, i)) < VMAX else (lo, i)
    return lo

i150 = iq_max_tension(150)
print(round(i150, 3), round(KT * i150 - B * 150, 4))  # => 0.434 0.019
```

A 150 rad/s, la fuerza contraelectromotriz ya son 4,7 V de los 6,9 disponibles, y lo que queda solo deja pasar unos 0,43 A, menos que el límite de 1 A: el motor da unos 0,019 N·m de carga útil (descontada la fricción). Lo limita la **tensión**, no la corriente. Es la curva par-velocidad de un accionamiento: par constante (el del límite de corriente) hasta cierta velocidad, y a partir de ahí cayendo, hasta cero en la velocidad de vacío. Un escalón de carga de 0,02 N·m a 150 rad/s haría bajar la velocidad hasta donde el par disponible la iguale, con los PI saturados.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas el código de FOC de un patinete y ves que el PI de i_q tiene Kp = 0,05 V/A y Ti = 0,3 ms, copiados de un ejemplo para un motor de gimbal. El motor del patinete tiene R = 0,1 Ω y L = 0,15 mH. ¿Qué pasa? ¿Qué valores pondrías?</summary>

La sintonía depende de la planta: Ti = L/R y Kp = L·ωc. El motor del patinete tiene una constante de tiempo de 0,15 mH/0,1 Ω = 1,5 ms, no 0,3 ms, y con Kp = 0,05 V/A el cruce queda en Kp/(2π·L) = 53 Hz, diez veces más lento de lo previsto. El lazo de corriente responderá lento y con un cero mal colocado (que deja una cola lenta en la respuesta); el lazo de velocidad, sintonizado suponiendo un lazo de corriente rápido, puede perder margen. Para el mismo cruce de 500 Hz:

```python
r_p, l_p = 0.1, 0.15e-3
print(round(l_p * WC, 3), round(l_p / r_p * 1e3, 2), round(0.05 / (2 * math.pi * l_p)))  # => 0.471 1.5 53
```

Kp = 0,471 V/A y Ti = 1,5 ms. La regla para revisar: las ganancias de un PI de corriente no se copian entre motores; se calculan con su R y su L (medidas o de la hoja), y se comprueba el margen con el retardo real del muestreo. Y una advertencia del lado contrario: si el patinete usara la Kp grande del gimbal (4,7 V/A) con su L pequeña, el cruce subiría a 5 kHz, por encima de lo que permite muestrear a 10 kHz, y el lazo oscilaría.
</details>
