# Control escalar V/f

El inversor del capítulo 21 fabrica tres fases de la frecuencia y la amplitud que se le pidan. La pregunta de este capítulo es **cuáles** pedir para que un motor de inducción gire a la velocidad que se quiere, con el par que haga falta y sin quemarse. La respuesta más antigua y todavía la más extendida es el **control escalar V/f**: cambiar la frecuencia para cambiar la velocidad y cambiar la tensión en proporción para que el flujo del motor no cambie. Es lo que hace el variador de un ventilador, de una bomba, de una cinta transportadora o de un compresor: sin sensor de velocidad, sin modelo del motor y con un microcontrolador modesto.

Al terminar entenderás por qué la tensión tiene que seguir a la frecuencia, cómo cambian las curvas par-velocidad del motor de referencia a 50, 25, 10 y 5 Hz, por qué la ley V/f pura se queda sin par a baja velocidad y cómo se arregla (la **compensación de IR** y la de **deslizamiento**), qué pasa por encima de la frecuencia nominal (el **debilitamiento de campo**), por qué un variador arranca con rampa y qué hacer con la energía al frenar. Y escribirás la ley V/f en enteros para el inversor de referencia, con el fallo de desbordamiento que más veces se escapa al pasar código del PC al ATmega. Necesitas el circuito equivalente y las curvas par-deslizamiento de los capítulos 13 y 14.

## El motor de referencia y la velocidad de sincronismo

El motor de inducción de referencia del libro (capítulo 13) es un motor de 4 kW, 400 V en estrella, 50 Hz y 4 polos (p = 2), con parámetros típicos de un motor de ese tamaño: R1 = 1,4 Ω, R2' = 1,1 Ω, X1 = X2' = 2,2 Ω y Xm = 75 Ω a 50 Hz, sin pérdidas en el hierro en el modelo. La función que da su par y su corriente para una tensión de fase, una frecuencia y un deslizamiento es la del capítulo 13, con un cambio: **las reactancias son proporcionales a la frecuencia** (X = ω·L), así que a 25 Hz valen la mitad.

```python
import cmath
import math

R1, R2, X1, X2, XM = 1.4, 1.1, 2.2, 2.2, 75.0      # Ω, reactancias a 50 Hz
P, F_NOM = 2, 50.0
V_NOM = 400 / math.sqrt(3)                           # tensión de fase, V eficaces

def motor(v, f, s):
    """Par (N·m), corriente de estátor (A) y su desfase (rad) por fase."""
    k = f / F_NOM
    z1, z2, zm = complex(R1, X1 * k), complex(R2 / s, X2 * k), complex(0, XM * k)
    i1 = v / (z1 + zm * z2 / (zm + z2))
    i2 = i1 * zm / (zm + z2)
    ws = 2 * math.pi * f / P                         # velocidad de sincronismo, rad/s
    return 3 * abs(i2) ** 2 * R2 / s / ws, abs(i1), cmath.phase(i1)

par, i1, fi = motor(V_NOM, 50, 0.035)
print(round(par, 1), round(i1, 2), round(math.cos(fi), 3))  # => 27.7 7.55 0.877
```

El punto nominal coincide con el del capítulo 13: 27,7 N·m, 7,55 A y cos φ = 0,877 a 1448 rpm. La velocidad de sincronismo es 60·f/p: 1500 rpm a 50 Hz, 750 a 25 Hz, 150 a 5 Hz. El rotor gira un poco por debajo, con el deslizamiento que pida la carga. Si el inversor cambia f, toda la curva par-velocidad se desplaza con la velocidad de sincronismo. La cuestión es qué le pasa a su forma.

## Por qué la tensión tiene que seguir a la frecuencia

El flujo del entrehierro lo fija la fuerza electromotriz de la rama magnetizante. Por la ley de Faraday (capítulo 6), una tensión senoidal de valor eficaz E y frecuencia f sobre un devanado de N espiras impone un flujo de pico

Φ = E / (4,44·f·N)

así que **el flujo es proporcional a E/f**. Si el inversor baja la frecuencia a la mitad y deja la tensión igual, el flujo se dobla: el hierro se satura (capítulo 2), la corriente magnetizante se dispara y el motor se calienta sin dar más par. Si sube la frecuencia con la tensión fija, el flujo baja y con él el par que el motor puede dar por amperio. La regla es mantener E/f constante y, como E no se puede medir directamente, se aproxima por la tensión aplicada: **V/f constante**. Para el motor de referencia, 400 V de línea a 50 Hz son 8 V/Hz de línea, 4,62 V/Hz por fase.

Con esa ley, el modelo responde a cómo queda el par máximo a cada frecuencia. El par máximo sale de la fórmula de Thévenin del capítulo 14 (la rama magnetizante y el estátor vistos desde el rotor), así que no hay que barrer deslizamientos:

```python
def thevenin(v, f):
    k = f / F_NOM
    z1, zm = complex(R1, X1 * k), complex(0, XM * k)
    return v * zm / (z1 + zm), z1 * zm / (z1 + zm)

def par_maximo(v, f):
    """Par máximo (N·m) y el deslizamiento al que se da."""
    vth, zth = thevenin(v, f)
    x = zth.imag + X2 * f / F_NOM
    ws = 2 * math.pi * f / P
    s = R2 / math.hypot(zth.real, x)
    return 3 * abs(vth) ** 2 / (2 * ws * (zth.real + math.hypot(zth.real, x))), s

FRECS = (50, 40, 30, 20, 10, 5)
print([round(par_maximo(V_NOM * f / 50, f)[0], 1) for f in FRECS])  # => [81.8, 75.9, 67.4, 54.1, 32.3, 17.1]
print([round(par_maximo(V_NOM * f / 50, f)[1] * f, 1) for f in FRECS])  # => [12.1, 11.8, 11.2, 9.9, 6.7, 3.8]
```

![Gráfica de las curvas par-velocidad del motor de inducción de referencia alimentado con una ley V/f pura a 50, 25, 10 y 5 Hz, con el par en N·m de 0 a 90 en vertical y la velocidad de 0 a 1600 rpm en horizontal. Cada curva arranca en su par de arranque, sube a un máximo y cae a cero en su velocidad de sincronismo: 1500, 750, 300 y 150 rpm. El máximo de la curva de 50 Hz es de unos 82 N·m; el de 25 Hz, de unos 62; el de 10 Hz, de 32, y el de 5 Hz, de 17. Una línea horizontal discontinua marca el par nominal, 27,7 N·m.](figures/22-vf-curves.svg "Con V/f pura, las curvas se desplazan con la frecuencia, pero a baja frecuencia pierden su par máximo")

A 50, 40 y 30 Hz, la curva casi se traslada entera: el par máximo baja algo, de 82 a 67 N·m, pero sigue siendo más del doble del nominal. La segunda línea es el **deslizamiento en hercios** al que se da el máximo, s·f: entre 11 y 12 Hz de 30 a 50 Hz, y cada vez menos al bajar (el porqué, en el ejercicio 1). Por debajo de 20 Hz, el par máximo se desploma: 32 N·m a 10 Hz y 17 N·m a 5 Hz, por debajo del nominal. Un motor con su carga nominal se calaría a 5 Hz.

La culpa es de **R1**. Todas las reactancias bajan con la frecuencia, pero la resistencia del estátor no. A 50 Hz, la caída en R1 es pequeña frente a la tensión; a 5 Hz, la tensión es una décima parte y R1 se come una fracción grande de ella. La fuerza electromotriz que queda para la rama magnetizante (y con ella el flujo) baja, y el par máximo, que va con el cuadrado del flujo, se hunde.

## La compensación de IR

La solución es dar a baja frecuencia algo más de tensión de lo que dice la recta, para compensar lo que se pierde en R1: la **compensación de IR** o *boost*. La forma más sencilla, y la que llevan casi todos los variadores como ajuste, es una recta que no pasa por el origen:

V = V₀ + (V_nom − V₀)·f/f_nom

donde V₀ es la tensión de *boost* a frecuencia cero. El efecto en el par máximo a 5 Hz y lo que cuesta en vacío:

```python
def ley_vf(f, boost):
    return min(V_NOM, boost + (V_NOM - boost) * f / F_NOM)

def corriente_vacio(v, f):
    return motor(v, f, 1e-6)[1]

BOOSTS = (0, 10, 15, 20)
print([round(ley_vf(5, b), 1) for b in BOOSTS])  # => [23.1, 32.1, 36.6, 41.1]
print([round(par_maximo(ley_vf(5, b), 5)[0], 1) for b in BOOSTS])  # => [17.1, 33.0, 42.9, 54.1]
print([round(corriente_vacio(ley_vf(5, b), 5), 2) for b in BOOSTS])  # => [2.94, 4.09, 4.66, 5.24]
print(round(corriente_vacio(V_NOM, 50), 2))  # => 2.99
```

Con 15 V de *boost*, el par máximo a 5 Hz pasa de 17 a unos 43 N·m: más que el nominal. Pero mira la tercera línea: la corriente **en vacío** a 5 Hz, que con la ley pura es la magnetizante nominal (2,94 A, casi los 2,99 A de vacío a 50 Hz: el flujo es el mismo), sube a 4,7 A con 15 V de *boost* y a 5,2 A con 20. Sin carga, la corriente no pasa por la rama del rotor y no hay caída en R1 que compensar, así que la tensión de más va entera a la rama magnetizante: el flujo sube por encima del nominal. El modelo lineal dice 5 A; un motor real, con el hierro saturándose, pediría bastante más y se calentaría parado. El *boost* fijo es un compromiso: lo que ayuda con carga, sobra en vacío. Por eso se ajusta en la puesta en marcha (los manuales de variadores lo llaman a menudo *torque boost* o refuerzo de par) con el motor real y su carga real, y por eso el modelo calcula, pero no decide.

La compensación buena es la que **mide** la corriente: si el variador conoce R1 (la mide con un ensayo en continua al configurarlo) y mide la corriente de cada instante, puede sumar exactamente la caída R1·I1 que hay, ni más ni menos. Con eso se mantiene constante el flujo del estátor, y el par máximo queda prácticamente igual a cualquier frecuencia: es la compensación «vectorial» de IR de los variadores escalares buenos, a medio camino del control vectorial del capítulo 25. El efecto en el arranque, que es donde más se nota:

```python
def v_compensada(f, s):
    """Tensión que mantiene |V − R1·I1| en la proporción nominal: flujo de estátor constante."""
    e1_nom = abs(V_NOM - motor(V_NOM, 50, 0.035)[1] * cmath.exp(1j * motor(V_NOM, 50, 0.035)[2]) * R1)
    k = f / F_NOM
    z1, z2, zm = complex(R1, X1 * k), complex(R2 / s, X2 * k), complex(0, XM * k)
    z = z1 + zm * z2 / (zm + z2)
    return e1_nom * f / F_NOM / abs(z - R1) * abs(z)

print([round(v_compensada(f, 1.0), 1) for f in (10, 5)])  # => [82.8, 47.1]
print([round(motor(v_compensada(f, 1.0), f, 1.0)[0], 1) for f in (10, 5)])  # => [99.3, 69.7]
print([round(motor(V_NOM * f / 50, f, 1.0)[0], 1) for f in (10, 5)])  # => [30.9, 16.8]
```

A 10 Hz, el motor arranca con casi 100 N·m con la tensión compensada, frente a 31 N·m con la recta pura; a 5 Hz, 70 frente a 17. Lo que cambia es la tensión: 83 V a 10 Hz con el rotor parado, cuando la recta daría 46 V. Y en vacío, la misma ley da la tensión justa, porque la corriente es pequeña.

## La compensación de deslizamiento

El motor de inducción no gira a la velocidad que dice la frecuencia, sino un poco por debajo, y cuánto depende de la carga. Con el flujo constante, el par depende solo de la **frecuencia del rotor**, s·f: lo has visto en el par máximo, que se daba siempre a unos 12 Hz de deslizamiento. Eso dice que, para un par dado, el motor se queda siempre los mismos hercios por debajo de la frecuencia del inversor, vaya a la velocidad que vaya:

```python
def velocidad(f, carga, v):
    """rpm del motor con un par de carga constante, por bisección en el deslizamiento."""
    lo, hi = 1e-5, 0.5
    for _ in range(80):
        s = (lo + hi) / 2
        lo, hi = (s, hi) if motor(v, f, s)[0] < carga else (lo, s)
    return 60 * f / P * (1 - s), s * f

cargado = [velocidad(f, 27.7, v_compensada(f, 0.035 * 50 / f)) for f in (50, 25, 10)]
print([round(n) for n, _ in cargado])  # => [1447, 697, 247]
print([round(fr, 2) for _, fr in cargado])  # => [1.75, 1.75, 1.75]
```

Con el par nominal y el flujo compensado, el motor se queda 1,75 Hz por debajo a 50, 25 y 10 Hz: unas 52 rpm menos que el sincronismo en los tres casos. A 50 Hz son un 3,5 %; a 10 Hz (300 rpm), un 17 %. Para una cinta transportadora que tiene que ir a la misma velocidad cargada o vacía, es mucho. La **compensación de deslizamiento** suma a la consigna de frecuencia un término proporcional al par estimado: el variador estima el par por la corriente activa (la componente de la corriente en fase con la tensión, que se calcula con la potencia), y añade s_nom·f_nom·(par/par nominal), 1,75 Hz con el par nominal. No es exacto, porque el par se estima y R2' cambia con la temperatura (un 30 % entre frío y caliente en el cobre o el aluminio de la jaula), pero reduce el error de velocidad a una fracción. Para más, hace falta medir la velocidad o el control vectorial.

## Por encima de la frecuencia nominal

Un variador conectado a la red de 400 V no puede dar más de 400 V. Por encima de 50 Hz, la tensión se queda en su máximo y el cociente V/f baja: el flujo se reduce en proporción a 1/f. Es el **debilitamiento de campo**, y tiene dos consecuencias:

- El par que da la corriente nominal baja como 1/f: la potencia, par por velocidad, se queda aproximadamente constante. Es la **zona de potencia constante**, la que usan los husillos de las máquinas herramienta.
- El par máximo baja como 1/f², más deprisa que el par de potencia constante: a cierta frecuencia, el motor ya no puede dar ni la potencia nominal.

```python
ALTAS = (50, 75, 100)
print([round(par_maximo(V_NOM, f)[0], 1) for f in ALTAS])  # => [81.8, 40.2, 23.8]
print([round(27.7 * 50 / f, 1) for f in ALTAS])  # => [27.7, 18.5, 13.8]
```

La segunda línea es el par que daría la potencia nominal a cada velocidad. A 100 Hz (unas 3000 rpm), el par máximo es de 23,8 N·m, y el de la potencia nominal, 13,8: el cociente ha bajado de 2,95 a 1,72. El motor todavía llega, con poco margen; un poco más arriba, ya no. Ojo con el otro límite, que el modelo no ve: la velocidad mecánica que aguantan los rodamientos y el rotor. El fabricante la da en la hoja del motor; un motor de 4 polos estándar suele admitir el doble de su velocidad nominal, pero es un dato a comprobar en cada caso, no una regla.

## Arrancar con rampa

Conectado directamente a la red, el motor de referencia arranca con 46 A, seis veces la nominal (capítulo 14). Con un variador, la frecuencia empieza baja y sube en **rampa**: el motor va siempre cerca de su sincronismo, con un deslizamiento pequeño, y la corriente se queda cerca de la nominal. El precio es el tiempo: la rampa no puede ser más rápida que lo que el par máximo permite acelerar la inercia.

Una simulación con el motor moviendo un ventilador: par de carga proporcional al cuadrado de la velocidad, 25 N·m a 1450 rpm, y un momento de inercia del rodete de 0,1 kg·m² (una hipótesis razonable para un ventilador de ese tamaño) más los 0,012 del rotor. La ecuación mecánica es J·dω/dt = T_motor − T_carga, integrada con Euler. Es un modelo **cuasiestático**: el par se calcula con el circuito equivalente en régimen permanente, a la frecuencia y el deslizamiento de cada instante. Vale para rampas lentas frente a la constante de tiempo eléctrica del rotor (unas decenas de milisegundos); para el arranque directo subestima el pico de los primeros ciclos, que en un motor real es aún mayor.

```python
J = 0.012 + 0.1
W_NOM = 1450 * 2 * math.pi / 60

def ventilador(w):
    return 25 * (w / W_NOM) ** 2

def arranque(t_rampa, boost, dt=1e-4, t_fin=None):
    """Corriente máxima (A), velocidad final (rpm) y tiempo hasta el 95 % (s)."""
    w = t = 0.0
    i_max, t95 = 0.0, None
    t_fin = t_fin or t_rampa + 2
    while t < t_fin:
        f = max(0.5, 50 * min(1.0, t / t_rampa)) if t_rampa else 50.0
        v = ley_vf(f, boost) if t_rampa else V_NOM
        s = 1 - w / (2 * math.pi * f / P)
        par_m, i, _ = motor(v, f, s if abs(s) > 1e-6 else 1e-6)
        i_max = max(i_max, i)
        w += (par_m - ventilador(w)) / J * dt
        t += dt
        if t95 is None and w > 0.95 * 1448 * 2 * math.pi / 60:
            t95 = t
    return round(i_max, 1), round(w * 60 / (2 * math.pi)), round(t95, 2)

print(arranque(0, 0, t_fin=2))  # => (46.3, 1453, 0.3)
print(arranque(2, 10))  # => (8.8, 1453, 1.91)
print(arranque(0.3, 10))  # => (23.1, 1453, 0.32)
print(arranque(2, 20))  # => (13.8, 1453, 1.91)
```

![Gráfica de dos arranques del motor de referencia con el ventilador, durante 3 segundos. Arriba, la velocidad en rpm: el arranque directo llega a unas 1450 rpm en unos 0,3 s; con la rampa de 2 s, la velocidad sube casi en línea recta siguiendo la frecuencia y llega a las mismas rpm a los 2 s. Abajo, la corriente eficaz de fase en amperios: el arranque directo empieza en 46 A y cae a unos 7 A al llegar a la velocidad; con la rampa, la corriente no pasa de unos 9 A en todo el arranque. Una línea horizontal discontinua marca la corriente nominal, 7,55 A.](figures/22-ramp-start.svg "Con rampa, el motor tarda más pero la corriente no pasa de algo más de la nominal")

El arranque directo dura 0,3 s con un pico de 46 A. Con una rampa de 2 s y 10 V de *boost*, la corriente no pasa de 8,8 A, poco más de la nominal, y el motor llega igual. Si la rampa es demasiado corta (0,3 s), el motor no puede seguirla: el deslizamiento crece, la corriente sube a 23 A y la protección de sobrecorriente del variador saltaría. Y con demasiado *boost* (20 V), el pico de corriente sube a 13,8 A, y ya no está en la aceleración sino **en el primer instante**, a 0,5 Hz, por la sobreexcitación de la que avisaba el apartado anterior. Los variadores tienen un **limitador de corriente** que frena la rampa cuando la corriente pasa de un umbral: la rampa programada es la más rápida permitida, no una obligación.

## Frenar: la energía vuelve

Al bajar la frecuencia más deprisa de lo que el motor se frena solo, el sincronismo queda por debajo de la velocidad del rotor: el deslizamiento se hace negativo y el motor funciona como **generador** (capítulo 15). La energía cinética de la carga vuelve al inversor, atraviesa los diodos de los transistores y carga los condensadores del bus. Un variador con un rectificador de diodos no puede devolverla a la red, así que la tensión del bus sube. ¿Cuánto?

```python
w = 1448 * 2 * math.pi / 60
energia = 0.5 * J * w ** 2                            # J, sin restar pérdidas
c_bus, v_bus, v_max = 470e-6, 565, 800               # un bus típico y su disparo por sobretensión
cabe = 0.5 * c_bus * (v_max ** 2 - v_bus ** 2)
print(round(energia), round(cabe), round(energia / cabe, 1))  # => 1288 75 17.1
```

El ventilador guarda unos 1,3 kJ y el bus (con un condensador de 470 µF, un valor del orden de los que lleva un variador de 4 kW) solo admite unos 75 J antes de llegar a los 800 V del disparo por sobretensión. Hay tres salidas: frenar más despacio (las pérdidas del motor y del ventilador se comen la energía; el variador alarga la rampa de bajada solo si detecta que el bus sube), una **resistencia de frenado** con un transistor (el *chopper* de frenado) que quema el exceso, o un **rectificador activo** que devuelve la energía a la red, como hacen los ascensores y las grúas modernas. En un patinete o un coche eléctrico el bus es una batería y la energía se recupera sin más: es el **frenado regenerativo**, y la razón de que un patinete gane autonomía en las bajadas.

## La ley V/f en el inversor de referencia

En el inversor del capítulo 21, la amplitud va en Q7 (128 es m = 1) y la frecuencia en el paso del DDS. Una ley V/f para el firmware recibe la frecuencia en décimas de hercio y devuelve la amplitud, con su *boost* y su techo:

amp = boost + (128 − boost)·f/500, limitada a 147

y una rampa que cada milisegundo acerca la frecuencia a la consigna, sin pasar de cierta aceleración. Antes de grabarlo conviene probarlo en el PC. Pero el PC tiene `int` de 32 bits y el ATmega de **16**: un cálculo intermedio que en el PC cabe, en el ATmega se desborda. La prueba lo emula con `int16_t` en las operaciones donde el ATmega usaría `int`:

```c
#include <stdint.h>
#include <stdio.h>

#define BOOST 10
#define F_MAX 500                       // décimas de hercio: 50,0 Hz

// Versión ingenua: en el ATmega, (128 - BOOST) * f se calcula en int, de 16 bits.
static uint8_t amp_ingenua(uint16_t f) {
    int16_t producto = (int16_t)((128 - BOOST) * f);       // lo que haría el ATmega
    return (uint8_t)(BOOST + (uint8_t)(producto / F_MAX));
}

// Versión correcta: el producto en 32 bits (hasta 118 · 500 = 59 000) y el techo de 147.
static uint8_t amp_vf(uint16_t f) {
    uint32_t a = BOOST + (uint32_t)(128 - BOOST) * f / F_MAX;
    return a > 147 ? 147 : (uint8_t)a;
}

// Paso del DDS del capítulo 21: f · 2³² / (16 MHz / 510), con f en décimas de hercio.
static uint32_t paso_dds(uint16_t f) {
    return (uint32_t)((((uint64_t)f * 51 << 32) + 8000000) / 16000000);
}

// Rampa: cada milisegundo, como mucho `acel` décimas de hercio por segundo.
static uint16_t rampa(uint16_t f, uint16_t consigna, uint32_t *resto, uint16_t acel) {
    *resto += acel;
    uint16_t salto = (uint16_t)(*resto / 1000);
    *resto %= 1000;
    if (f + salto < consigna) return f + salto;
    return consigna;
}

int main(void) {
    printf("ingenua: %u %u %u\n", amp_ingenua(250), amp_ingenua(270), amp_ingenua(300));  // => ingenua: 69 73 206
    printf("correcta: %u %u %u\n", amp_vf(250), amp_vf(270), amp_vf(300));  // => correcta: 69 73 80
    printf("pasos: %lu %lu %lu\n", (unsigned long)paso_dds(50), (unsigned long)paso_dds(250),
           (unsigned long)paso_dds(500));  // => pasos: 684510 3422552 6845104
    uint16_t f = 0;
    uint32_t resto = 0;
    int ms = 0;
    while (f < 500) { f = rampa(f, 500, &resto, 250); ms++; }   // 25 Hz/s
    printf("rampa a 25 Hz/s: 50 Hz en %d ms\n", ms);  // => rampa a 25 Hz/s: 50 Hz en 2000 ms
    return 0;
}
```

En el PC, con `int` de 32 bits, las dos versiones dan lo mismo y nadie ve el fallo. En el ATmega, (128 − 10)·f deja de caber en 16 bits con signo a partir de f = 278 (27,8 Hz): el producto se vuelve negativo, la división da un número negativo, el `uint8_t` lo convierte en uno grande y el inversor recibe la amplitud máxima. El síntoma está en la avería de la práctica. Desbordar un `int` con signo es, además, comportamiento indefinido en C: el compilador no está obligado ni a dar el número que da aquí.

## En la mesa

Sin un motor de inducción de baja tensión a mano, la práctica usa algo que se comporta como su rama magnetizante: una bobina con una resistencia en serie por fase, en estrella. La corriente de la bobina es proporcional a su flujo, y la resistencia hace el papel de R1. Con la ley V/f verás el mismo fenómeno que en el motor: la corriente (el flujo) constante a frecuencias altas y hundiéndose a frecuencias bajas, y el *boost* que la recupera.

- El inversor de referencia del capítulo 21, con la fuente a **12 V y el límite de corriente en 1 A**.
- Tres resistencias de 3,3 Ω y 2 W y tres bobinas de 33 mH que aguanten al menos 0,5 A (de ferrita, de las de filtro), en estrella: cada salida OUTx a su resistencia, de ahí a su bobina y las tres bobinas unidas. Si tus bobinas tienen resistencia propia apreciable (mídela con el polímetro), súmala a los 3,3 Ω en las cuentas.
- El osciloscopio de dos canales: la corriente de la fase a se mide como la tensión en su resistencia, con un canal a cada lado y la función A − B, dividida entre 3,3 Ω.

El firmware es el del capítulo 21 con `amp_vf` y `paso_dds` de arriba, y una orden por la UART para cambiar la frecuencia. Lo esperado, con la tensión fundamental de fase m·Vdc/2 y la impedancia de cada rama:

```python
R_MESA, L_MESA = 3.3, 33e-3

def i_pico_mesa(f, boost):
    """Corriente de pico (mA) en una rama con la ley de amp_vf (amplitud en Q7) a 12 V."""
    amp = min(147, boost + (128 - boost) * f * 10 // 500)
    v = 6.0 * amp / 128
    return round(1000 * v / abs(complex(R_MESA, 2 * math.pi * f * L_MESA)))

FMESA = (50, 25, 10, 5)
print([i_pico_mesa(f, 0) for f in FMESA])  # => [551, 488, 301, 163]
print([i_pico_mesa(f, 10) for f in FMESA])  # => [551, 526, 397, 285]
print([i_pico_mesa(f, 20) for f in FMESA])  # => [551, 564, 493, 407]
```

| Medida | Valor esperado | Margen razonable |
|---|---|---|
| Corriente de pico de la fase a con V/f pura (*boost* 0) a 50, 25, 10 y 5 Hz | 551, 488, 301 y 163 mA | ±10 % (tolerancia de la bobina y su resistencia) |
| Lo mismo con *boost* 10 | 551, 526, 397 y 285 mA | ±10 % |
| Lo mismo con *boost* 20 | 551, 564, 493 y 407 mA | ±10 % |
| Desfase de la corriente respecto a la tensión de fase filtrada a 50 Hz | 72° de retraso | ±5° |

A 50 Hz la bobina manda (X = 10,4 Ω frente a 3,3 Ω) y la corriente es la del flujo nominal; a 5 Hz, la reactancia es de 1 Ω y la resistencia se come buena parte de la tensión: la corriente, y con ella el «flujo», cae a menos de un tercio. Es lo mismo que le pasa al par máximo del motor: el *boost* la levanta, pero un *boost* fijo sobra a frecuencias medias (564 mA a 25 Hz con 20, por encima de los 551 de 50 Hz: sobreexcitación).

## Avería

Con el firmware que ha escrito un compañero, la corriente de la práctica es la esperada hasta 25 Hz (526 mA de pico con *boost* 10), pero a 30 Hz salta a casi 1 A y a 45 Hz está en unos 0,7 A, cuando debería quedarse por encima de 0,5 A. La fuente no llega a limitar. Las pruebas en el PC de la ley V/f habían salido bien.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

El salto entre 25 y 30 Hz es el desbordamiento de 16 bits de `amp_ingenua`: a partir de 27,8 Hz, (128 − 10)·f no cabe en un `int` del ATmega, la amplitud sale enorme y `inv_amplitud` la limita a 147, el máximo con secuencia cero. A partir de ahí, la amplitud ya no depende de la frecuencia: la tensión es la máxima y la corriente baja según sube la reactancia. Lo que verías con la ley correcta y con la rota:

```python
def i_pico_amp(f, amp):
    return round(1000 * 6.0 * amp / 128 / abs(complex(R_MESA, 2 * math.pi * f * L_MESA)))

print(i_pico_amp(30, 147), i_pico_amp(45, 147))  # => 979 696
print(i_pico_amp(30, 10 + 118 * 300 // 500), i_pico_amp(45, 10 + 118 * 450 // 500))  # => 533 549
```

Con la ley correcta, la corriente se quedaría en unos 0,53–0,55 A; con el desbordamiento, 0,98 A a 30 Hz y 0,70 A a 45 Hz, bajando según sube la reactancia. La tensión de fase filtrada lo confirma: tiene la amplitud máxima (la silla toca casi los raíles) a cualquier frecuencia por encima de 27,8 Hz. La prueba del PC no lo vio porque el `int` del PC tiene 32 bits. La corrección es hacer el producto en `uint32_t` (como `amp_vf`) y, sobre todo, **probar en el PC con los tipos del ATmega**: `int16_t` donde el firmware use `int`, o compilar las pruebas con `-m16`… que no existe en x86-64: lo único fiable es escribir los tipos con su tamaño (`uint16_t`, `uint32_t`) y no depender nunca del tamaño de `int`.
</details>

## Resumen

- El flujo del motor es proporcional a E/f: para cambiar la velocidad sin saturar el hierro ni perder par, la tensión tiene que seguir a la frecuencia (**V/f constante**: 8 V/Hz de línea en el motor de referencia).
- Con V/f pura, las curvas par-velocidad se trasladan con la frecuencia y, entre 30 y 50 Hz, el par máximo se da a unos 11–12 Hz de deslizamiento; pero por debajo de 20 Hz la caída en R1 se come la tensión y el par máximo se desploma (17 N·m a 5 Hz, por debajo del nominal).
- La **compensación de IR** sube la tensión a baja frecuencia. Un *boost* fijo ayuda con carga y sobreexcita en vacío; la compensación que mide la corriente mantiene el flujo del estátor y el par máximo a cualquier frecuencia.
- Con el flujo constante, el par depende de la frecuencia del rotor: la **compensación de deslizamiento** suma a la frecuencia unos hercios proporcionales al par estimado.
- Por encima de la frecuencia nominal, la tensión no puede subir: el flujo baja como 1/f (**debilitamiento de campo**), la potencia se mantiene y el par máximo cae como 1/f².
- La **rampa** limita la corriente de arranque a poco más de la nominal; al frenar, la energía vuelve al bus y hay que disiparla, devolverla a la red o guardarla en una batería.
- En el firmware: la ley V/f en Q7 y la frecuencia en el paso del DDS. Los productos intermedios, en tipos de tamaño explícito: el `int` del ATmega tiene 16 bits.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué, entre 30 y 50 Hz, el par máximo del motor de referencia se da casi al mismo deslizamiento en hercios? ¿Y por qué deja de pasar a baja frecuencia?</summary>

Mira la fórmula de `par_maximo`: el deslizamiento del máximo es s = R2'/√(Rth² + (Xth + X2')²). Sin R1, el equivalente de Thévenin del estátor y la rama magnetizante es puramente inductivo: Rth = 0 y Xth = X1·Xm/(X1 + Xm), que, como X2', es proporcional a la frecuencia. Entonces

s·f = R2'·f / (Xth + X2') = R2'·f_nom / (Xth,nom + X2',nom)

que no depende de f. Con los números del motor, Xth,nom = 2,2·75/77,2 = 2,14 Ω y s·f = 1,1·50/(2,14 + 2,2) = 12,7 Hz. Es el resultado de fondo: con el flujo constante, el par depende de la frecuencia del rotor, no de la del estátor, y cada par corresponde a un deslizamiento en hercios fijo. Por eso funciona la compensación de deslizamiento, y es la base del control vectorial indirecto del motor de inducción (capítulo 25).

R1 rompe la cuenta porque no escala con la frecuencia: a 50 Hz, Rth (unos 1,3 Ω) es pequeño frente a Xth + X2' = 4,3 Ω y apenas mueve el máximo (12,1 Hz en lugar de 12,7); a 5 Hz, Xth + X2' vale 0,67 Ω y Rth (1,28 Ω) domina, así que el denominador crece en proporción y el máximo se va a 3,8 Hz. Es el mismo R1 que hunde el par máximo.
</details>

<details class="ej" markdown="1">
<summary>2. Un variador alimenta el motor de referencia a 10 Hz con la ley V/f pura y una carga de par constante de 20 N·m. ¿A qué velocidad gira? ¿Y con 15 V de boost?</summary>

Con la función `velocidad` del capítulo, cambiando la tensión:

```python
print([round(x, 2) for x in velocidad(10, 20, V_NOM * 10 / 50)])  # => [249.23, 1.69]
print([round(x, 2) for x in velocidad(10, 20, ley_vf(10, 15))])  # => [273.16, 0.89]
```

Con la ley pura, el motor gira a 249 rpm: 1,69 Hz de deslizamiento sobre 10 Hz, un 17 %. Con el flujo hundido por R1, para dar 20 N·m necesita casi el doble de frecuencia de rotor que con el flujo nominal (0,89 Hz con 15 V de *boost*, que gira a 273 rpm). Más frecuencia de rotor es más corriente en la jaula y más pérdidas: R2'·I2² crece aunque el par sea el mismo. La conclusión práctica: a baja frecuencia con carga, la ley pura funciona mal mucho antes de calarse, y el motor se calienta más de lo que el par sugiere; con el par máximo en 32 N·m, cualquier pico de carga de un 60 % lo para.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas la configuración de un variador de una bomba: rampa de subida de 1 s, rampa de bajada de 0,5 s y sin resistencia de frenado. La bomba se para con frecuencia con un fallo de sobretensión del bus. ¿Qué cambias?</summary>

El fallo sale al **bajar**: la rampa de 0,5 s exige frenar la bomba más deprisa de lo que la frenan el agua y las pérdidas, el motor pasa a generador y la energía sube la tensión del bus hasta el disparo. Las salidas, de más barata a más cara:

1. **Alargar la rampa de bajada** hasta que no salte. Una bomba centrífuga se frena muy deprisa sola, porque su par de carga crece con el cuadrado de la velocidad; casi siempre basta con unos segundos. Muchos variadores tienen además una función que alarga la rampa automáticamente cuando el bus sube (el nombre varía según el fabricante).
2. Si el proceso no necesita una parada controlada, programar la parada **por inercia** (el variador apaga el puente y la bomba se para sola).
3. Si hace falta frenar deprisa, añadir la **resistencia de frenado** que el variador admita, con su potencia calculada.

Antes de nada, comprueba que la rampa de subida de 1 s no esté disparando el limitador de corriente: si lo hace, la bomba tarda más de lo programado y alguien puede haber acortado la de bajada para «compensar». En las bombas, además, una parada brusca produce golpe de ariete en la tubería: las rampas largas no son solo un problema eléctrico.
</details>
