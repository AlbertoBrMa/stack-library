# Las transformadas de Clarke y Park

Un motor trifásico tiene tres corrientes, y las tres son senoides. Quien quiera controlar su par tiene un problema que el capítulo 20 de *Señales y control* deja ver enseguida: un PI sigue sin error una consigna constante, pero persigue una senoide siempre con retraso y con un error que crece con la frecuencia. A 50 Hz, o a los 400 Hz eléctricos de un motor de gimbal girando deprisa, un PI que regulara cada corriente de fase por separado se quedaría corto. Y además las tres corrientes no son independientes: en una estrella sin neutro suman cero.

La salida es mirar el motor desde otro sitio. El capítulo 11 resumió las tres corrientes en un **vector espacial** que gira con el campo. Si además te subes al rotor y giras con él, ese vector se queda **quieto**: dos números constantes en lugar de tres senoides. Esas dos vistas tienen nombre: la **transformada de Clarke** (de tres fases a dos ejes fijos, α y β) y la **transformada de Park** (de los ejes fijos a dos ejes que giran con el rotor, d y q). Con ellas, el control de un motor de alterna se convierte en el de dos motores de continua, y es la base del control vectorial de los capítulos 24 y 25.

Al terminar sabrás escribir las dos transformadas y sus inversas con la matemática a la vista (rotaciones de dos dimensiones y números complejos), por qué hay dos convenios de escala y cuál usa este libro, qué le pasa a la potencia, cómo aparecen en d y q los armónicos, los desequilibrios y los errores de ángulo, y cómo se programan en coma fija Q15 en C, con su comprobación contra la versión en coma flotante y lo que cuestan en el ATmega.

## Por qué un PI no sigue una senoide

Antes de transformar nada, conviene ver el problema en números. Un PI de corriente sobre una bobina con resistencia (la planta del lazo de corriente del capítulo 25 de *Señales y control*), sintonizado con el cero sobre el polo eléctrico, se convierte en un integrador puro en lazo abierto; en lazo cerrado, en un primer orden de constante 1/ωc. Con las cifras del motor de gimbal de referencia (R = 5 Ω, L = 1,5 mH) y un cruce de 500 Hz:

```python
import cmath
import math

R, L = 5.0, 1.5e-3
WC = 2 * math.pi * 500

def seguimiento(f):
    """Amplitud relativa y retraso (grados) de un lazo de corriente cerrado a 500 Hz."""
    t = 1 / (1 + 1j * 2 * math.pi * f / WC)
    return round(abs(t), 3), round(-math.degrees(cmath.phase(t)), 1)

print([seguimiento(f) for f in (0, 10, 50, 200)])  # => [(1.0, 0.0), (1.0, 1.1), (0.995, 5.7), (0.928, 21.8)]
```

Una consigna constante se sigue sin error. Una senoide de 50 Hz se sigue con 5,7° de retraso; una de 200 Hz (el motor de gimbal, con 7 pares de polos, a unas 1700 rpm) llega con un 7 % menos de amplitud y 22° de retraso. En un motor, un retraso en la corriente es un error en la **dirección** del campo, y un error en la dirección es par perdido. Subir el cruce no siempre se puede: lo limita la frecuencia de muestreo (el capítulo 24 de *Señales y control*). Lo que sí se puede es cambiar de ejes para que las consignas sean constantes.

## De tres fases a dos ejes: Clarke

El vector espacial del capítulo 11 es

x⃗ = (2/3)·(x_a + a·x_b + a²·x_c), con a = e^(j·120°)

y vale para corrientes, tensiones o flujos, en cualquier instante. Su parte real y su parte imaginaria son las componentes α y β: el vector proyectado sobre dos ejes fijos en el estátor, α alineado con la fase a y β a 90° por delante. Con a = −1/2 + j·√3/2 y a² = −1/2 − j·√3/2, separar las dos partes da la **transformada de Clarke**:

x_α = (2/3)·(x_a − x_b/2 − x_c/2)
x_β = (1/√3)·(x_b − x_c)

y una tercera componente, la **homopolar** o de secuencia cero, x₀ = (x_a + x_b + x_c)/3, que es la que el vector espacial no ve (1 + a + a² = 0): la secuencia cero del inversor del capítulo 21. Si las tres corrientes suman cero, como en una estrella sin neutro, basta con medir dos y la transformada se simplifica:

i_α = i_a, i_β = (i_a + 2·i_b)/√3

Por eso muchos variadores miden solo dos corrientes de fase: la tercera no aporta información.

```python
A = cmath.exp(2j * math.pi / 3)

def clarke(xa, xb, xc):
    alfa = 2 / 3 * (xa - xb / 2 - xc / 2)
    beta = (xb - xc) / math.sqrt(3)
    cero = (xa + xb + xc) / 3
    return alfa, beta, cero

def clarke_inversa(alfa, beta, cero=0.0):
    xa = alfa + cero
    xb = -alfa / 2 + math.sqrt(3) / 2 * beta + cero
    xc = -alfa / 2 - math.sqrt(3) / 2 * beta + cero
    return xa, xb, xc

def fases(amplitud, theta):
    return [amplitud * math.cos(theta - 2 * math.pi * k / 3) for k in range(3)]

ia, ib, ic = fases(2.0, math.radians(30))
alfa, beta, cero = clarke(ia, ib, ic)
espacial = 2 / 3 * (ia + A * ib + A * A * ic)
print(round(alfa, 4), round(beta, 4), round(cero, 4))  # => 1.7321 1.0 0.0
print(round(espacial.real, 4), round(espacial.imag, 4))  # => 1.7321 1.0
print(round(abs(espacial), 4), round(math.degrees(cmath.phase(espacial)), 1))  # => 2.0 30.0
print([round(x, 4) for x in clarke_inversa(alfa, beta)] == [round(x, 4) for x in (ia, ib, ic)])  # => True
print(round(ia, 4), round((ia + 2 * ib) / math.sqrt(3), 4))  # => 1.7321 1.0
```

Tres corrientes de 2 A de amplitud con la fase a a 30° de su máximo dan un vector de módulo 2 A a 30°: α y β son sus proyecciones. La inversa devuelve las tres fases, y la versión con dos corrientes da lo mismo que la completa.

![Diagrama de los ejes del estátor. Tres ejes a, b y c, de las tres fases, separados 120°: a hacia la derecha, b a 120° y c a 240°. Superpuestos, dos ejes perpendiculares: α, alineado con a, y β, a 90°. Un vector espacial de corriente de módulo 2 A apunta a 30°; sus proyecciones sobre α y β, en trazo discontinuo, miden 1,73 y 1 A. Las corrientes de las tres fases en ese instante son 1,73, 0 y −1,73 A.](figures/23-clarke-axes.svg "Clarke: el vector espacial y sus dos proyecciones sobre los ejes fijos α y β")

### Dos convenios de escala

El factor 2/3 no es el único posible. Con él, el módulo del vector es la **amplitud** de las corrientes de fase: es el convenio de **amplitud invariante**, el de este libro, el de casi todo el material de los fabricantes de microcontroladores y el que hace que 1 A en el eje q sea 1 A de pico en cada fase. El otro es √(2/3), con el que la matriz de la transformada es ortogonal y la potencia se calcula igual en los dos sistemas: el de **potencia invariante**, común en los libros de máquinas eléctricas. Ninguno es mejor; el problema es mezclarlos. Con amplitud invariante, la potencia instantánea lleva un 3/2:

p = v_a·i_a + v_b·i_b + v_c·i_c = (3/2)·(v_α·i_α + v_β·i_β) + 3·v₀·i₀

```python
va, vb, vc = fases(10.0, math.radians(30) + 0.6)       # tensión de 10 V adelantada 0,6 rad
ia, ib, ic = fases(2.0, math.radians(30))
p_fases = va * ia + vb * ib + vc * ic
va_, vb_, _ = clarke(va, vb, vc)
ia_, ib_, _ = clarke(ia, ib, ic)
print(round(p_fases, 4), round(1.5 * (va_ * ia_ + vb_ * ib_), 4))  # => 24.7601 24.7601
print(round(1.5 * 10 * 2 * math.cos(0.6), 4))  # => 24.7601
```

La potencia sale igual por las tres vías, y la última es la de *Circuitos*: tres fases por V_ef·I_ef·cos φ, que con amplitudes son (3/2)·V̂·Î·cos φ. Es el mismo 3/2 que aparece en el par del PMSM, T = 1,5·p·λm·i_q (capítulo 18): no es un factor mágico, es el convenio de escala. Un error frecuente en código copiado de fuentes distintas es aplicar el 3/2 dos veces, o ninguna: el par calculado sale un 50 % arriba o un 33 % abajo.

## Girar con el rotor: Park

En los ejes α-β, un sistema equilibrado de frecuencia ω es un vector de módulo constante que gira: α y β siguen siendo senoides, desfasadas 90°. Para que se queden quietas hay que mirarlas desde unos ejes que giren a la misma velocidad. Girar un vector un ángulo −θ es multiplicarlo por e^(−jθ) (capítulo 21 de *Circuitos* y capítulo 11), y en componentes eso es una **rotación de dos dimensiones**:

x_d = x_α·cos θ + x_β·sin θ
x_q = −x_α·sin θ + x_β·cos θ

Es la **transformada de Park**: d y q son las proyecciones del vector sobre dos ejes que forman un ángulo θ con α y θ + 90°. Si θ es el ángulo del rotor (en grados eléctricos, p veces el mecánico, capítulo 18), d apunta al flujo del imán y q, a 90° por delante, es la dirección en la que la corriente da par. La inversa es la rotación contraria, de +θ:

x_α = x_d·cos θ − x_q·sin θ
x_β = x_d·sin θ + x_q·cos θ

```python
def park(alfa, beta, theta):
    c, s = math.cos(theta), math.sin(theta)
    return alfa * c + beta * s, -alfa * s + beta * c

def park_inversa(d, q, theta):
    c, s = math.cos(theta), math.sin(theta)
    return d * c - q * s, d * s + q * c

# Un motor girando a 50 Hz eléctricos; la corriente va 90° por delante del eje d, con 2 A.
W = 2 * math.pi * 50
dq = []
for k in range(5):
    t = k * 1.7e-3
    theta = W * t
    ia, ib, ic = fases(2.0, theta + math.pi / 2)
    d, q = park(*clarke(ia, ib, ic)[:2], theta)
    dq.append((round(d, 6) + 0.0, round(q, 6)))
print(dq)  # => [(0.0, 2.0), (0.0, 2.0), (0.0, 2.0), (0.0, 2.0), (0.0, 2.0)]
print([round(x, 4) for x in park_inversa(*park(0.3, -1.2, 0.8), 0.8)])  # => [0.3, -1.2]
```

Las tres corrientes son senoides de 50 Hz, pero vistas desde los ejes del rotor son **dos constantes**: i_d = 0 e i_q = 2 A. Toda la información está ahí: el módulo de la corriente (√(i_d² + i_q²)) y su ángulo respecto al rotor (atan2(i_q, i_d)). Para el control vectorial del capítulo 24 esto lo cambia todo: los dos PI regulan dos consignas constantes, y la senoide la fabrica la transformada inversa.

![Diagrama de los ejes fijos y giratorios. Los ejes α y β, fijos y en gris, horizontal y vertical. Los ejes d y q, en azul, girados un ángulo θ de 35° respecto a α y β. Un vector de corriente de módulo 2 A apunta a 125°, justo sobre el eje q; sus proyecciones sobre d y q son 0 y 2 A, y sobre α y β, en trazo discontinuo, −1,15 y 1,64 A. Un arco marca el ángulo θ entre α y d, con una flecha que indica que los ejes d y q giran con el rotor a la velocidad ω.](figures/23-park-axes.svg "Park: los ejes d y q giran con el rotor y el vector de corriente se queda quieto sobre ellos")

### El ángulo y sus convenios

Park necesita el ángulo θ en cada muestra, y ese ángulo es el punto débil de todo el control vectorial. En un PMSM, sale del sensor de posición (un encoder, un *resolver*, sensores Hall o el sensor magnético AS5600 del capítulo 28) multiplicado por los pares de polos y corregido con el desfase entre el cero del sensor y el eje del imán, que se mide alineando el rotor una vez. En un motor de inducción, el eje d se alinea con el flujo del rotor, que no se ve, y hay que estimarlo (capítulo 25). En los dos casos, un error δ en el ángulo hace que los ejes de la transformada no sean los del rotor: el vector que de verdad está en q se ve con una parte en d.

```python
d, q = park(*clarke(*fases(2.0, math.pi / 2))[:2], 0.0)         # el rotor en θ = 0
d_err, q_err = park(*clarke(*fases(2.0, math.pi / 2))[:2], math.radians(10))
print(round(d, 3) + 0.0, round(q, 3))  # => 0.0 2.0
print(round(d_err, 3), round(q_err, 3), round(math.cos(math.radians(10)), 3))  # => 0.347 1.97 0.985
```

Con 10° de error, el controlador cree que la corriente tiene 0,35 A en d y 1,97 A en q. Si su consigna es i_d = 0, corregirá: girará la corriente 10° hacia donde **cree** que está q, que es 10° fuera del q de verdad. El par baja con el coseno del error (un 1,5 % con 10°, un 29 % con 45°) y, con 90°, desaparece: la corriente queda entera en el eje del imán y el motor no se mueve, por mucha corriente que meta. Con más de 90°, el par cambia de signo y el lazo de velocidad, que pide más par, empuja hacia el lado equivocado: el motor se embala o se bloquea. Es la avería típica de un desfase mal medido o de unos pares de polos mal configurados.

Una advertencia práctica: no todo el mundo pone q **por delante** de d. Algunos textos y bibliotecas usan q retrasado 90° (cambia el signo de las fórmulas de Park, y con él el de i_q) o alinean α con otro eje. Antes de copiar una transformada de otro sitio, pruébala con tres corrientes conocidas, como arriba: si i_q sale con el signo contrario o en d, la fuente usa otro convenio.

## Lo que no es una senoide equilibrada

Las transformadas son exactas para cualquier forma de onda; lo que deja de ser constante es el resultado. Tres casos que se ven en cualquier motor real, y su firma en d y q:

- **Armónicos de secuencia inversa**, como el 5.º (capítulo 11): giran a −5ω en α-β, y vistos desde unos ejes que giran a +ω, a −6ω. En d y q aparecen como un rizado de **6 veces** la frecuencia eléctrica.
- **Armónicos de secuencia directa**, como el 7.º: giran a +7ω y en d-q, a +6ω. También seis veces la frecuencia.
- **Desequilibrio**: si una fase tiene más amplitud que las otras, el sistema se descompone (capítulo 4) en una componente directa, que en d-q es constante, y una inversa, que gira a −ω y se ve a −2ω: un rizado de **dos veces** la frecuencia.

```python
def rizado_dq(corrientes, pasos=720):
    """Valor medio y rizado de pico a pico de i_q en un periodo eléctrico."""
    qs = []
    for k in range(pasos):
        theta = 2 * math.pi * k / pasos
        ia, ib, ic = corrientes(theta)
        qs.append(park(*clarke(ia, ib, ic)[:2], theta)[1])
    return round(sum(qs) / pasos, 3), round(max(qs) - min(qs), 3)

def con_quinto(theta):
    return [math.cos(theta + math.pi / 2 - 2 * math.pi * k / 3)
            + 0.05 * math.cos(5 * (theta - 2 * math.pi * k / 3)) for k in range(3)]

def desequilibrada(theta):
    f = fases(1.0, theta + math.pi / 2)
    return [1.1 * f[0], f[1], f[2]]

print(rizado_dq(lambda th: fases(1.0, th + math.pi / 2)))  # => (1.0, 0.0)
print(rizado_dq(con_quinto))  # => (1.0, 0.1)
print(rizado_dq(desequilibrada))  # => (1.033, 0.067)
```

Un 5 % de quinto armónico da un rizado de pico a pico del 10 % en i_q. Un 10 % de exceso en una fase sube el valor medio un 3,3 % (la componente directa es la media de las tres amplitudes) y añade un rizado de 2ω de 0,067. Para el control, estos rizados son perturbaciones que los PI persiguen sin alcanzarlas del todo, igual que perseguían las senoides antes de transformar; para el diagnóstico, son una firma. Un rizado de 2ω en i_d e i_q con el motor girando suave dice «ganancias de los sensores de corriente distintas» o «una fase con un problema»; uno de 6ω, «armónicos de la fuerza contraelectromotriz o tiempos muertos sin compensar».

![Tres gráficas apiladas frente al ángulo eléctrico, de 0° a 720°, para un motor con 2 A en el eje q y un 5 % de quinto armónico. Arriba, las tres corrientes de fase ia, ib e ic: tres senoides de 2 A de pico desfasadas 120°, ligeramente deformadas. En medio, las componentes α y β: dos senoides de 2 A desfasadas 90°. Abajo, las componentes d y q: q vale 2 A con un pequeño rizado de seis ondas por periodo eléctrico, y d vale 0 con un rizado igual desplazado.](figures/23-dq-waveforms.svg "De tres senoides a dos constantes: en d-q, el quinto armónico queda como un rizado de 6ω")

## Las ecuaciones del motor en ejes d-q

Hay una consecuencia de girar los ejes que el capítulo 24 necesita y que conviene ver aquí, porque sale de la matemática y no de la física del motor. En los ejes fijos, la ecuación de cada fase de una bobina con resistencia es v⃗ = R·i⃗ + dψ⃗/dt, con ψ⃗ el vector del flujo concatenado. En los ejes que giran, el mismo vector se escribe ψ⃗ = ψ⃗_dq·e^(jθ), y derivar un producto da dos términos:

dψ⃗/dt = (dψ⃗_dq/dt + j·ω·ψ⃗_dq)·e^(jθ)

El primero es la variación del flujo **visto desde el rotor**; el segundo aparece solo porque los ejes giran a ω, y es una tensión de **rotación**: el término cruzado j·ω·ψ⃗_dq. Separado en dos componentes:

v_d = R·i_d + dψ_d/dt − ω·ψ_q
v_q = R·i_q + dψ_q/dt + ω·ψ_d

Con ψ_d = L_d·i_d + λm (el imán está en el eje d) y ψ_q = L_q·i_q, son las ecuaciones del PMSM del capítulo 24. Los términos −ω·L_q·i_q y +ω·L_d·i_d acoplan los dos ejes, y ω·λm es la fuerza contraelectromotriz, que en estos ejes es una tensión constante en el eje q. Comprobarlo numéricamente es fácil: una bobina trifásica de 5 Ω y 1,5 mH con corriente constante en d-q necesita en q una tensión R·i_q + ω·L·i_d y en d una −ω·L·i_q; derivando a mano las corrientes de fase:

```python
def tension_fases(i_d, i_q, w, t, dt=1e-7):
    """v = R·i + L·di/dt en cada fase, con di/dt por diferencias centradas."""
    def corrientes(tt):
        return clarke_inversa(*park_inversa(i_d, i_q, w * tt))
    i0, i1, i2 = corrientes(t - dt), corrientes(t), corrientes(t + dt)
    return [R * b + L * (c - a) / (2 * dt) for a, b, c in zip(i0, i1, i2)]

w, t = 2 * math.pi * 200, 1.3e-3
v_d, v_q = park(*clarke(*tension_fases(0.5, 1.0, w, t))[:2], w * t)
print(round(v_d, 4), round(R * 0.5 - w * L * 1.0, 4))  # => 0.615 0.615
print(round(v_q, 4), round(R * 1.0 + w * L * 0.5, 4))  # => 5.9425 5.9425
```

Sin derivar nada en d-q, las tensiones transformadas tienen justo los términos cruzados. Es lo que hace que, a velocidad alta, un cambio en i_q mueva i_d y al revés; el capítulo 24 los compensa con una **prealimentación** (el desacoplo), como el capítulo 25 de *Señales y control* compensaba la fuerza contraelectromotriz.

## En coma fija: Clarke y Park en Q15

Un microcontrolador sin coma flotante (el ATmega, o los Cortex-M0 de 32 bits) hace estas cuentas en enteros. El formato habitual es **Q15** (capítulo 16 de *Señales y control*): un `int16_t` que representa un número entre −1 y 1 − 2⁻¹⁵, con 1 = 32.768. Las corrientes se escalan al fondo de escala del sensor (por ejemplo, ±2,5 A = ±32.768), y los senos y cosenos salen de una tabla. Tres cuidados:

1. **El producto de dos Q15 es un Q30** en 32 bits: hay que sumar medio LSB y desplazar 15 bits a la derecha para volver a Q15.
2. **Saturar** en lugar de desbordar. i_β = (i_a + 2·i_b)/√3 puede valer más que el fondo de escala si las corrientes medidas no suman cero (ruido, un *offset* mal calibrado, un pico): un `int16_t` que se pasa de 32.767 vuelve por −32.768, y una corriente positiva grande se convierte en una negativa grande. El controlador corregiría al revés.
3. **La tabla** de senos con 32.767 como valor máximo (no 32.768, que no cabe), y el ángulo como un entero que da la vuelta solo: con 8 bits de índice, 256 posiciones por vuelta eléctrica.

```c
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#define INV_SQRT3_Q15 18919            // round(32768 / √3)
#define PI 3.14159265358979323846

static int16_t coseno[256];            // en el firmware, en la flash

static int16_t sat16(int32_t x) {
    return x > 32767 ? 32767 : (x < -32768 ? -32768 : (int16_t)x);
}

static int16_t mul_q15(int32_t a, int32_t b) {
    return sat16((a * b + (1L << 14)) >> 15);
}

// Clarke con dos corrientes (ia + ib + ic = 0) y Park con el ángulo en 1/256 de vuelta.
static void clarke_park(int16_t ia, int16_t ib, uint8_t th, int16_t *d, int16_t *q) {
    int16_t alfa = ia;
    int16_t beta = mul_q15((int32_t)ia + 2 * (int32_t)ib, INV_SQRT3_Q15);
    int16_t c = coseno[th], s = coseno[(uint8_t)(th - 64)];
    *d = sat16(((int32_t)alfa * c + (int32_t)beta * s + (1L << 14)) >> 15);
    *q = sat16(((int32_t)beta * c - (int32_t)alfa * s + (1L << 14)) >> 15);
}

int main(void) {
    for (int k = 0; k < 256; k++) coseno[k] = (int16_t)lround(32767 * cos(2 * PI * k / 256));
    // Comparación con la versión en double: corriente de 0,5 de fondo de escala en q, con
    // 4096 combinaciones de ángulo eléctrico real y ángulo de la transformada.
    int peor = 0;
    for (int k = 0; k < 256; k++) {
        for (int e = -8; e < 8; e++) {
            double th = 2 * PI * k / 256, err = 2 * PI * e / 256;
            double ia = 0.5 * cos(th + err + PI / 2), ib = 0.5 * cos(th + err + PI / 2 - 2 * PI / 3);
            int16_t d, q;
            clarke_park((int16_t)lround(ia * 32768), (int16_t)lround(ib * 32768), (uint8_t)k, &d, &q);
            double dd = -0.5 * sin(err) * 32768, qq = 0.5 * cos(err) * 32768;
            int ed = abs(d - (int)lround(dd)), eq = abs(q - (int)lround(qq));
            if (ed > peor) peor = ed;
            if (eq > peor) peor = eq;
        }
    }
    printf("peor error frente a double: %d LSB de 32768\n", peor);  // => peor error frente a double: 2 LSB de 32768
    int16_t d, q;
    clarke_park(30000, 30000, 0, &d, &q);           // corrientes imposibles: no suman cero
    printf("saturado: d = %d, q = %d\n", d, q);  // => saturado: d = 29999, q = 32766
    int16_t beta_sin_saturar = (int16_t)(((30000 + 2 * 30000) * (int32_t)INV_SQRT3_Q15) >> 15);
    printf("sin saturar, beta = %d\n", beta_sin_saturar);  // => sin saturar, beta = -13574
    return 0;
}
```

La versión en enteros se queda a 2 LSB como mucho de la de coma flotante en todos los ángulos: con 32.768 cuentas para 2,5 A, un LSB son 76 µA. La segunda prueba es la que importa en una revisión: con dos medidas de 30.000 (las dos corrientes por encima del 90 % del fondo de escala, que no pueden sumar cero con la tercera), la versión con saturación da i_q = 32.766, prácticamente el máximo, con el signo correcto; la que no satura da una β **negativa**, y el lazo de corriente frenaría el motor en el peor momento.

Y lo que cuesta en el ATmega, que no tiene multiplicador de 32 bits (multiplica 8 × 8 bits en dos ciclos, y el compilador encadena esas multiplicaciones para hacer las de 16 × 16 → 32): la tabla de cosenos se calcula al arrancar con `cos` de avr-libc (en el firmware de verdad iría en la flash), y el Timer1 en modo normal, sin preescalado, cuenta los ciclos:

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
// archivo: dq.h
// Clarke y Park en Q15 para el ATmega. Ángulo eléctrico en 1/256 de vuelta.
#ifndef DQ_H
#define DQ_H
#include <math.h>
#include <stdint.h>

#define INV_SQRT3_Q15 18919            // round(32768 / √3)
#define TERCIO_Q15 10923               // round(32768 / 3)

static int16_t coseno[256];

static inline void dq_iniciar(void) {  // en el firmware de verdad, una tabla en la flash
    for (uint16_t k = 0; k < 256; k++) coseno[k] = (int16_t)lround(32767.0 * cos(k * (2 * M_PI / 256)));
}

static inline int16_t sat16(int32_t x) {
    return x > 32767 ? 32767 : (x < -32768 ? -32768 : (int16_t)x);
}

// Clarke con tres medidas (quita la secuencia cero) o con dos (si suman cero).
static inline void clarke3(int16_t a, int16_t b, int16_t c, int16_t *alfa, int16_t *beta) {
    *alfa = sat16(((2 * (int32_t)a - b - c) * TERCIO_Q15 + (1L << 14)) >> 15);
    *beta = sat16((((int32_t)b - c) * INV_SQRT3_Q15 + (1L << 14)) >> 15);
}

static inline void clarke2(int16_t a, int16_t b, int16_t *alfa, int16_t *beta) {
    *alfa = a;
    *beta = sat16((((int32_t)a + 2 * (int32_t)b) * INV_SQRT3_Q15 + (1L << 14)) >> 15);
}

static inline void park(int16_t alfa, int16_t beta, uint8_t th, int16_t *d, int16_t *q) {
    int16_t c = coseno[th], s = coseno[(uint8_t)(th - 64)];
    *d = sat16(((int32_t)alfa * c + (int32_t)beta * s + (1L << 14)) >> 15);
    *q = sat16(((int32_t)beta * c - (int32_t)alfa * s + (1L << 14)) >> 15);
}
#endif
```

```avr
// Cuánto cuestan Clarke y Park en el ATmega, en ciclos del Timer1.
#include <avr/interrupt.h>
#include <avr/io.h>
#include <avr/sleep.h>
#include "uart.h"
#include "dq.h"

static volatile int16_t ia = 12000, ib = -20000;   // volatile: que el compilador no lo precalcule
static volatile uint8_t th = 37;

int main(void) {
    uart_iniciar();
    dq_iniciar();
    int16_t alfa, beta, d, q;
    TCCR1B = _BV(CS10);                            // Timer1 en modo normal: un tic por ciclo
    uint16_t t0 = TCNT1;
    clarke2(ia, ib, &alfa, &beta);
    uint16_t t1 = TCNT1;
    park(alfa, beta, th, &d, &q);
    uint16_t t2 = TCNT1;
    uint16_t t3 = TCNT1;                           // lo que cuesta leer TCNT1
    printf("clarke: %u ciclos, park: %u ciclos\n", t1 - t0 - (t3 - t2), t2 - t1 - (t3 - t2));  // => clarke: 91 ciclos, park: 259 ciclos
    printf("d = %d, q = %d\n", d, q);  // => d = -5362, q = -19405
    cli();
    sleep_mode();
}
```

La transformada da lo mismo que la cuenta en coma flotante (−5361,5 y −19.405,9), y cuesta 91 ciclos Clarke y 259 Park: 350 ciclos, 22 µs a 16 MHz. Un lazo de corriente completo necesita además la Park inversa (otro tanto), dos PI y la modulación del capítulo 21 (141 ciclos): más de 900 ciclos, casi el doble del periodo de PWM del inversor de referencia (510 ciclos). El ATmega puede hacer control vectorial, pero no a 31 kHz ni con lazos de corriente rápidos: el proyecto del capítulo 28 lo hace a menor frecuencia y regulando tensión en lugar de corriente, aprovechando que el motor de gimbal tiene mucha resistencia (el porqué, en el capítulo 24). Los microcontroladores pensados para motores (Cortex-M4 con unidad de coma flotante, o los DSP de control) hacen todo esto en unos pocos microsegundos, y por eso mandan en los accionamientos.

## En la mesa

La práctica cierra el círculo con el capítulo 21: el inversor de referencia genera tres fases lentas, el propio ATmega las mide con su ADC y las transforma, con el ángulo que él mismo está generando. Si todo está bien, en d y q tienen que salir dos constantes.

- El inversor de referencia del capítulo 21 a 12 V, con la fuente limitada a 0,2 A, sin motor.
- En cada salida, un divisor con filtro: 10 kΩ desde OUTx hasta la entrada ADCx (ADC0 la fase a, ADC1 la b, ADC2 la c), 6,8 kΩ de ahí a masa y 1 µF en paralelo con los 6,8 kΩ. El divisor deja los 12 V en 4,86 V, dentro del ADC, y el filtro (corte en 39 Hz) se queda con la media de los pulsos.
- El firmware: el del capítulo 21 a 1,915 Hz (`inv_frecuencia(262144)`, `inv_amplitud(128)`) y, cada 50 ms, las tres lecturas del ADC, `clarke3`, `park` con el índice de la tabla menos 64 (la tabla del inversor es de senos y Park usa cosenos: el seno va 90° por detrás) y d y q por la UART.

La cuenta de lo esperado: la amplitud de la fundamental en cada fase es 6 V con m = 1, el divisor la multiplica por 6,8/16,8, el ADC da 1024 cuentas por cada 5 V, y el filtro atrasa la fase un poco, lo que pasa parte de d a q:

```python
DIV = 6.8 / 16.8
fc = 1 / (2 * math.pi * (10e3 * 6.8e3 / 16.8e3) * 1e-6)
f_inv = 262144 * 16e6 / 510 / 2**32
h = 1 / (1 + 1j * f_inv / fc)
amp = 6.0 * DIV * abs(h) * 1024 / 5
retraso = -cmath.phase(h)
print(round(fc, 1), round(f_inv, 3), round(math.degrees(retraso), 2))  # => 39.3 1.915 2.79
print(round(amp * math.cos(retraso)), round(-amp * math.sin(retraso)))  # => 496 -24
print([round((128 / 255 * 12 * DIV + 6 * DIV * math.cos(math.radians(45 - 120 * k))), 3) for k in range(3)])  # => [4.155, 3.067, 0.092]
```

Antes de montar, la parte del ATmega se prueba en simavr con las tres tensiones que verían las entradas en un instante concreto: el ángulo de 45° (índice 32 de 256), con los ejes bien puestos, con un error de 7 índices (9,8°) y con las fases b y c cambiadas, que es girar al revés:

```avr
// adc: ADC0 = 4,155 V; ADC1 = 3,067 V; ADC2 = 0,092 V; ADC1 = 0,092 V @ 200 ms; ADC2 = 3,067 V @ 200 ms
// Clarke y Park de tres tensiones medidas con el ADC, en un instante fijo.
#include <avr/interrupt.h>
#include <avr/io.h>
#include <avr/sleep.h>
#include <util/delay.h>
#include "uart.h"
#include "dq.h"

static int16_t leer(uint8_t canal) {
    ADMUX = _BV(REFS0) | canal;                   // referencia AVCC, 5 V
    ADCSRA |= _BV(ADSC);
    while (ADCSRA & _BV(ADSC)) {}
    return (int16_t)ADC;
}

static void medir(uint8_t th, int16_t *d, int16_t *q) {
    int16_t alfa, beta;
    clarke3(leer(0), leer(1), leer(2), &alfa, &beta);
    park(alfa, beta, th, d, q);
}

int main(void) {
    uart_iniciar();
    dq_iniciar();
    ADCSRA = _BV(ADEN) | _BV(ADPS2) | _BV(ADPS1) | _BV(ADPS0);   // reloj del ADC a 125 kHz
    int16_t d, q;
    medir(32, &d, &q);
    printf("45 grados: d = %d, q = %d\n", d, q);  // => 45 grados: d = 498, q = 0
    medir(39, &d, &q);
    printf("error de 9,8 grados: d = %d, q = %d\n", d, q);  // => error de 9,8 grados: d = 490, q = -85
    _delay_ms(200);                               // ya con b y c cambiadas
    medir(32, &d, &q);
    printf("b y c cambiadas: d = %d, q = %d\n", d, q);  // => b y c cambiadas: d = 0, q = -498
    cli();
    sleep_mode();
}
```

Con los ejes bien puestos, todo en d: 498 cuentas, la amplitud de 2,43 V en cuentas del ADC (sin el filtro, que en un instante fijo no actúa), y q = 0. Con 9,8° de error, el vector se ve girado: d = 498·cos 9,8° = 490 y q = −498·sin 9,8° = −85. Y con b y c cambiadas, el sistema es de secuencia inversa: su vector está a −45° en lugar de +45°, y desde unos ejes a +45° queda entero en −q. Con el inversor girando de verdad, ese vector inverso giraría a −ω mientras los ejes giran a +ω: en d y q se vería una oscilación de 2ω y la amplitud entera. La prueba tarda en arrancar porque `dq_iniciar` calcula 256 cosenos en coma flotante por software, unos 50 ms de simulación: otra razón para llevar la tabla hecha en la flash.

| Medida | Valor esperado | Margen razonable |
|---|---|---|
| Frecuencia de las tensiones filtradas | 1,915 Hz | ±0,5 % |
| Tensión media de cada entrada del ADC | 2,44 V | ±3 % (resistencias del 1 %) |
| Amplitud de cada tensión filtrada en el ADC | 2,43 V de pico | ±3 % |
| d por la UART | 496 cuentas, sin oscilar | ±15 cuentas; oscilación menor que ±5 |
| q por la UART | −24 cuentas | ±10 cuentas |
| Con dos salidas del inversor cambiadas | d y q oscilan a 3,83 Hz con ±496 cuentas | ±15 cuentas |

## Avería

Un compañero ha montado la práctica y d y q no salen constantes: d oscila entre unos 420 y 505 cuentas y q entre −70 y 25, y si se cuentan las oscilaciones por la UART hay de dos clases mezcladas, una cada medio segundo largo y otra al doble de ritmo. Las tres tensiones del ADC tienen la forma esperada, pero la media de ADC1 es 2,15 V en lugar de 2,44.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La pista está en la media de ADC1: 2,15 V es lo que da el divisor de la fase b con una resistencia de 5,6 kΩ en lugar de 6,8 kΩ (12·0,502·5,6/15,6 = 2,16 V). Esa fase tiene a la vez menos ganancia y menos tensión media. Las dos cosas dejan una firma distinta en d y q:

- Clarke con tres medidas quita lo que es común a las tres fases, pero el *offset* de más o de menos en una sola **no** es común: queda como un vector fijo en α-β, que visto desde los ejes que giran da vueltas a la frecuencia eléctrica. Es la oscilación de 1,9 Hz, una cada 0,52 s.
- La ganancia distinta es un desequilibrio, que deja una componente inversa y un rizado al doble de frecuencia, 3,8 Hz.

```python
def dq_mesa(div_b, pasos=720):
    """Mínimo y máximo de d y q (cuentas) en un periodo, con el divisor de la fase b cambiado."""
    ds, qs = [], []
    for k in range(pasos):
        th = 2 * math.pi * k / pasos
        v = []
        for n, div in enumerate((DIV, div_b, DIV)):
            fase = th - retraso - 2 * math.pi * n / 3
            v.append((128 / 255 * 12 + 6 * abs(h) * math.cos(fase)) * div * 1024 / 5)
        alfa, beta, _ = clarke(*v)
        d, q = park(alfa, beta, th)
        ds.append(d)
        qs.append(q)
    return [round(min(ds)), round(max(ds)), round(min(qs)), round(max(qs))]

print(dq_mesa(DIV))  # => [496, 496, -24, -24]
print(dq_mesa(5.6 / 15.6))  # => [421, 506, -72, 26]
```

La medida que lo confirma es la del divisor (o la de la resistencia, con la placa sin alimentar). La lección, para los sensores de corriente de un variador, es la misma: el *offset* de cada canal se calibra con el motor parado (corriente cero) y la ganancia, con una corriente conocida; un rizado de ω en d y q apunta al primero y uno de 2ω, al segundo.
</details>

## Resumen

- Un PI sigue sin error una consigna constante, no una senoide: por eso el control de corriente de un motor de alterna se hace en unos ejes donde las corrientes son constantes.
- La **transformada de Clarke** pasa de tres fases a dos ejes fijos: x_α = (2/3)·(x_a − x_b/2 − x_c/2), x_β = (x_b − x_c)/√3, y la componente homopolar aparte. Si las fases suman cero, bastan dos medidas.
- Con el factor 2/3 (**amplitud invariante**, el de este libro), el módulo del vector es la amplitud de fase y la potencia lleva un 3/2: p = (3/2)·(v_α·i_α + v_β·i_β). Mezclar convenios es un error clásico.
- La **transformada de Park** gira los ejes con el ángulo eléctrico del rotor: x_d = x_α·cos θ + x_β·sin θ, x_q = −x_α·sin θ + x_β·cos θ. Un sistema equilibrado se ve como dos constantes. Un error δ en el ángulo reduce el par con cos δ.
- En d-q, los armónicos 5.º y 7.º dan rizado de 6ω, un desequilibrio de ganancia da 2ω y un *offset* da ω.
- Girar los ejes añade a las ecuaciones de la máquina los términos cruzados ±ω·ψ: v_d = R·i_d + dψ_d/dt − ω·ψ_q y v_q = R·i_q + dψ_q/dt + ω·ψ_d.
- En coma fija Q15: productos en 32 bits con redondeo, saturación en lugar de desbordamiento y tabla con 32.767 como máximo. En el ATmega, Clarke y Park cuestan unos 350 ciclos.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Con el convenio de potencia invariante (√(2/3) en lugar de 2/3), ¿cuánto vale el módulo del vector de tres corrientes de 2 A de pico? ¿Cómo queda la fórmula del par del PMSM?</summary>

El vector se multiplica por √(2/3)/(2/3) = √(3/2) = 1,225: tres corrientes de 2 A de pico dan un vector de 2,449 A. La potencia, en cambio, se escribe sin factor: p = v_α·i_α + v_β·i_β (de ahí el nombre). El par del PMSM, que con amplitud invariante es T = 1,5·p·λm·i_q, pasa a ser T = p·λm'·i_q', con λm' e i_q' los valores en el otro convenio (los dos multiplicados por √(3/2)): 1,5·λm·i_q = λm·√(3/2)·i_q·√(3/2). El par físico es el mismo, como tiene que ser. La moraleja para leer código ajeno: si la fórmula del par no lleva el 1,5, o el autor usa potencia invariante, o se ha olvidado el factor; hay que mirar cómo escala su Clarke.

```python
alfa, beta, _ = clarke(*fases(2.0, 0.4))
print(round(math.hypot(alfa, beta) * math.sqrt(3 / 2), 3))  # => 2.449
```
</details>

<details class="ej" markdown="1">
<summary>2. Un motor de 7 pares de polos gira a 600 rpm y en sus corrientes hay un 3 % de quinto armónico. ¿A qué frecuencia oscilan i_d e i_q? ¿Y si el problema fuera que un sensor de corriente tiene un 5 % más de ganancia?</summary>

La frecuencia eléctrica es p·n/60 = 7·600/60 = 70 Hz. El quinto armónico da rizado a 6·70 = **420 Hz** en d y q; la ganancia distinta, un desequilibrio, a 2·70 = **140 Hz**. Con la función del capítulo, el tamaño:

```python
def desequilibrio_ganancia(theta):
    f = fases(1.0, theta + math.pi / 2)
    return [1.05 * f[0], f[1], f[2]]

def con_quinto_3(theta):
    return [math.cos(theta + math.pi / 2 - 2 * math.pi * k / 3)
            + 0.03 * math.cos(5 * (theta - 2 * math.pi * k / 3)) for k in range(3)]

print(rizado_dq(con_quinto_3), rizado_dq(desequilibrio_ganancia))  # => (1.0, 0.06) (1.017, 0.033)
```

Un 6 % de pico a pico con el quinto armónico y un 3,3 % con el sensor. El lazo de corriente (con un cruce de 500 Hz, como el del principio) persigue los 140 Hz bastante bien y los 420 Hz mal: el rizado de 6ω se queda casi entero en el par. Una forma de distinguirlos en la mesa: cambia la velocidad y mira cómo se mueve la frecuencia del rizado respecto a la eléctrica; el cociente (6 o 2) dice qué es.
</details>

<details class="ej" markdown="1">
<summary>3. Un asistente te propone esta Park «optimizada» para el ATmega: `d = (alfa * c + beta * s) >> 15;` con `alfa`, `beta`, `c` y `s` de tipo `int16_t`. ¿Funciona?</summary>

No. En el ATmega, `int` tiene 16 bits: `alfa * c` se calcula en `int` (los `int16_t` se promueven a `int`, que ya es de 16 bits) y el producto de dos Q15, que necesita 31 bits, se desborda; desbordar un entero con signo es comportamiento indefinido, y en la práctica da basura. En el PC, con `int` de 32 bits, la misma línea funciona (salvo la suma de dos productos grandes, que puede pasar de 2³¹), así que una prueba en el PC no lo detecta. Hacen falta tres cosas:

- convertir un factor a 32 bits antes de multiplicar: `(int32_t)alfa * c`;
- redondear antes de desplazar (sumar 1 << 14), o el error sistemático de truncar se acumula en los integradores de los PI;
- saturar el resultado antes de guardarlo en 16 bits.

Es exactamente lo que hace `park` en `dq.h`. Y desplazar a la derecha un número negativo en C es un comportamiento definido por la implementación hasta C23 (GCC y Clang hacen desplazamiento aritmético), algo que conviene saber al revisar código que tenga que compilarse con otros compiladores.
</details>
