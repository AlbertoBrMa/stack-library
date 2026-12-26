# Filtros IIR

El FIR del capítulo 14 es estable, tiene fase lineal y se lleva bien con la coma fija, pero para separar dos frecuencias cercanas necesita cientos de coeficientes: una transición de 100 Hz a 10 kHz pedía unos 180. El Sallen-Key del capítulo 22 de *Electrónica analógica* hace un paso bajo de segundo orden con dos resistencias y dos condensadores, porque **realimenta**: el condensador C1 devuelve parte de la salida a la entrada. Un filtro digital que también use sus salidas anteriores consigue lo mismo con cinco coeficientes. Su respuesta al impulso, en principio, no se acaba nunca (decae, pero no llega a cero exacto): es un **IIR**, *infinite impulse response*.

La realimentación tiene precio, y este capítulo lo paga entero. Verás cómo convertir un filtro analógico conocido en uno digital con la **transformación bilineal**, por qué se programan como **biquads** (secciones de segundo orden) en cascada, por qué un filtro de orden 4 escrito de un tirón se vuelve inestable al redondear sus coeficientes, y qué les pasa a los biquads en coma fija: el error de ganancia, la **zona muerta**, los **ciclos límite** y el desbordamiento. Termina con el `biquad.h` que usan los capítulos 16 y 17, medido en ciclos en el ATmega, y con un filtro de rechazo de 50 Hz en la mesa.

## La ecuación de un biquad

Un IIR de segundo orden calcula cada salida con las tres últimas entradas y las dos últimas salidas:

y[n] = b0·x[n] + b1·x[n−1] + b2·x[n−2] − a1·y[n−1] − a2·y[n−2]

Con la transformada Z del capítulo 13 (cada retraso, un z⁻¹), la función de transferencia es un cociente de dos polinomios de segundo grado, de ahí el nombre de **biquad** (bicuadrático):

H(z) = (b0 + b1·z⁻¹ + b2·z⁻²) / (1 + a1·z⁻¹ + a2·z⁻²)

El signo menos de la ecuación es una convención (la de este libro y la de casi todas las herramientas): con él, el denominador lleva signos más. Las raíces del numerador son los **ceros**; las del denominador, los **polos**. Y ahora sí hay polos fuera del origen: el filtro es estable solo si los dos están **dentro de la circunferencia unidad** (capítulo 13). Para un segundo orden hay una forma rápida de comprobarlo sin calcular raíces: hace falta |a2| < 1 y |a1| < 1 + a2 (el «triángulo de estabilidad»).

Con dos polos complejos conjugados en r·e^{±jθ}, el denominador es 1 − 2r·cos θ·z⁻¹ + r²·z⁻², así que a2 = r² dice a qué distancia del borde están (cuánto tarda en apagarse la respuesta) y a1 = −2r·cos θ, a qué frecuencia resuenan. Un filtro de 100 Hz muestreado a 10 kHz tiene los polos muy cerca de z = 1, con a1 cerca de −2 y a2 cerca de 1. Eso va a dar guerra en coma fija.

## De un filtro analógico a uno digital

La forma práctica de diseñar un IIR es no diseñarlo: tomar un filtro analógico conocido (Butterworth, Bessel, Chebyshev, con los polos del capítulo 22 de *Electrónica analógica*) y convertir su H(s) en un H(z). El capítulo 13 relacionó los dos planos con z = e^{sTs}, pero esa relación no da un cociente de polinomios en z. Hace falta una aproximación, y la que se usa para filtros es la **transformación bilineal** (o de Tustin):

s ← (2/Ts) · (1 − z⁻¹) / (1 + z⁻¹)

Sale de aproximar la integral por la regla del trapecio, y tiene dos propiedades que la hacen la favorita:

- **Lleva el eje jω entero a la circunferencia unidad**, de 0 a infinito en el plano s a 0 a fs/2 en el plano z. No hay aliasing de la respuesta: lo que el filtro analógico atenúa en el infinito, el digital lo atenúa en fs/2.
- **Lleva el semiplano izquierdo al interior del círculo**: un filtro analógico estable da uno digital estable.

El precio de meter infinitos hercios en fs/2 es que el eje de frecuencias se **comprime**. Sustituyendo s = jωa y z = e^{jΩ}, la frecuencia analógica ωa y la digital Ω quedan ligadas por ωa = (2/Ts)·tan(Ω/2). A frecuencias bajas comparadas con fs, tan(x) ≈ x y casi no se nota; cerca de fs/2, mucho:

```python
import cmath
import math

FS = 10_000

def f_digital(f_analogica, fs=FS):
    """Adónde va a parar una frecuencia analógica después de la bilineal."""
    return fs / math.pi * math.atan(math.pi * f_analogica / fs)

def predistorsion(f_digital_deseada, fs=FS):
    """Qué frecuencia analógica hay que pedir para que, tras la bilineal, caiga donde se quiere."""
    return fs / math.pi * math.tan(math.pi * f_digital_deseada / fs)

print(round(f_digital(100), 2), round(f_digital(1000), 1), round(f_digital(3000), 1))  # => 99.97 968.9 2405.8
print(round(predistorsion(3000), 1))  # => 4381.2
```

![Gráfica de la frecuencia digital resultante frente a la frecuencia analógica en la transformación bilineal a 10 kHz. El eje horizontal va de 0 a 20 kHz analógicos y el vertical de 0 a 5 kHz digitales. Una línea discontinua marca la igualdad, que solo se sigue al principio. La curva se aparta enseguida: 1 kHz analógico cae en 969 Hz, 3 kHz en 2406 Hz y, a partir de ahí, la curva se aplana y se acerca a 5 kHz, fs/2, sin llegar nunca.](figures/15-bilinear-warp.svg "La bilineal comprime el eje de frecuencias: todo el eje analógico cabe hasta fs/2")

Un paso bajo analógico de 3 kHz, convertido sin más, cortaría en 2406 Hz. La cura es la **predistorsión**: se pide al filtro analógico la frecuencia que, una vez comprimida, caerá donde se quiere (4381 Hz para que el corte quede en 3 kHz). Con eso, la frecuencia de corte es exacta; el resto de la curva se deforma un poco, siempre hacia una caída más rápida.

## El biquad de referencia

El filtro que usan este capítulo y los dos siguientes es un **Butterworth paso bajo de segundo orden de 100 Hz a 10 kHz**. Su H(s) es la del Sallen-Key de ganancia unidad con Q = 1/√2 (capítulo 22 de *Electrónica analógica*):

H(s) = ω0² / (s² + (ω0/Q)·s + ω0²)

Dividiendo por ω0² y sustituyendo la bilineal con la predistorsión metida dentro, s/ω0 = (1/K)·(1 − z⁻¹)/(1 + z⁻¹) con K = tan(π·fc/fs). Multiplicando arriba y abajo por K²·(1 + z⁻¹)² y ordenando por potencias de z⁻¹, con n = 1/(1 + K/Q + K²):

b0 = K²·n, b1 = 2·b0, b2 = b0, a1 = 2·(K² − 1)·n, a2 = (1 − K/Q + K²)·n

```python
def butterworth2(fc, fs=FS, q=1 / math.sqrt(2)):
    """Paso bajo de segundo orden por la bilineal con predistorsión: (b, a)."""
    k = math.tan(math.pi * fc / fs)
    n = 1 / (1 + k / q + k * k)
    b0 = k * k * n
    return [b0, 2 * b0, b0], [1.0, 2 * (k * k - 1) * n, (1 - k / q + k * k) * n]

def respuesta(b, a, f, fs=FS):
    """H(e^{jΩ}) de un IIR, evaluando los dos polinomios en z⁻¹ = e^{−jΩ}."""
    zi = cmath.exp(-2j * math.pi * f / fs)
    num = sum(c * zi**k for k, c in enumerate(b))
    den = sum(c * zi**k for k, c in enumerate(a))
    return num / den

def db(x):
    return 20 * math.log10(max(abs(x), 1e-12))

B, A = butterworth2(100)
print([round(c, 6) for c in B], [round(c, 6) for c in A])  # => [0.000945, 0.001889, 0.000945] [1.0, -1.911197, 0.914976]
print(round(db(respuesta(B, A, 100)), 4))  # => -3.0103
```

Exactamente −3,0103 dB en 100 Hz, gracias a la predistorsión. Los polos, de la fórmula de la ecuación de segundo grado:

```python
polo = (-A[1] + cmath.sqrt(A[1] ** 2 - 4 * A[2])) / 2
print(round(abs(polo), 5), round(math.sqrt(A[2]), 5), round(cmath.phase(polo) / (2 * math.pi) * FS, 2))  # => 0.95654 0.95654 70.76
```

Radio 0,9565 (que es √a2, como se dijo) y un ángulo que corresponde a 70,8 Hz. Los dos ceros están en z = −1, fs/2: el numerador es b0·(1 + z⁻¹)². Comparado con el analógico:

```python
W0 = 2 * math.pi * 100

def analogico(f):
    s = 2j * math.pi * f
    return W0**2 / (s * s + math.sqrt(2) * W0 * s + W0**2)

print([(f, round(db(analogico(f)), 1), round(db(respuesta(B, A, f)), 1)) for f in (100, 1000, 3000, 4900)])  # => [(100, -3.0, -3.0), (1000, -40.0, -40.6), (3000, -59.1, -65.7), (4900, -67.6, -120.2)]
```

![Diagrama de Bode del módulo del Butterworth de 100 Hz, de 10 Hz a 5 kHz en escala logarítmica y de −120 a 0 dB. La versión analógica, en línea discontinua, es plana hasta 100 Hz, donde vale −3 dB, y cae después 40 dB por década, hasta unos −68 dB en 5 kHz. La versión digital, en azul, coincide con ella hasta unos 1000 Hz, donde vale −40,6 dB, y a partir de ahí cae cada vez más deprisa, hacia el cero que tiene en fs/2, 5 kHz: −66 dB en 3 kHz y −120 dB en 4,9 kHz.](figures/15-reference-biquad.svg "El biquad de referencia: igual que el analógico hasta 1 kHz, y mejor por encima gracias a su cero doble en fs/2")

Hasta 1 kHz son el mismo filtro; por encima, el digital atenúa más, porque la compresión de frecuencias lleva el infinito analógico (donde el Butterworth tiene sus dos ceros) a fs/2. Con fc cien veces menor que fs, la bilineal es casi perfecta.

Las otras familias se convierten igual: sus polos analógicos (del capítulo 22 de *Electrónica analógica*) dan ω0 y Q de cada sección, y cada sección pasa por la misma fórmula. El paso alto, el paso banda y el rechazo de banda solo cambian el numerador; las fórmulas de todos están en el *Audio EQ Cookbook* de Robert Bristow-Johnson, la referencia que usa medio mundo, y salen de la misma sustitución.

## La forma directa I

La ecuación del biquad se puede calcular en varios órdenes, que en coma flotante dan lo mismo y en coma fija no. La **forma directa I** es la ecuación tal cual: guarda dos entradas y dos salidas anteriores y suma los cinco productos en un acumulador.

![Diagrama de bloques de un biquad en forma directa I. La entrada x[n] pasa por dos retardos z⁻¹ seguidos, que dan x[n−1] y x[n−2]; x[n], x[n−1] y x[n−2] se multiplican por b0, b1 y b2 y llegan a un sumador central. La salida del sumador es y[n], que se realimenta por otros dos retardos z⁻¹, que dan y[n−1] y y[n−2]; estos se multiplican por −a1 y −a2 y vuelven al mismo sumador. Una nota indica que el sumador es un acumulador de 32 bits y que la salida se redondea a 16 bits.](figures/15-biquad-df1.svg "Forma directa I: los ceros a la izquierda, los polos a la derecha y un solo acumulador en medio")

La alternativa de los libros de texto, la **forma directa II**, ahorra dos retardos: calcula primero la parte recursiva, w[n] = x[n] − a1·w[n−1] − a2·w[n−2], y luego los ceros sobre w. En coma flotante es mejor. En coma fija es una trampa: w es la entrada pasada solo por los polos, y la ganancia de los polos solos en continua es 1/(1 + a1 + a2):

```python
print(round(1 / sum(A), 1))  # => 264.6
```

Una señal continua de un 1 % de la escala daría un w de 2,6 veces la escala: desbordamiento en el estado interno, donde no se ve. En la forma directa I, lo único que se guarda son entradas y salidas, que están acotadas por construcción, y el valor grande vive solo un instante dentro del acumulador de 32 bits, que tiene sitio de sobra. Por eso todos los biquads en coma fija de este libro son de forma directa I.

## Órdenes altos: siempre en cascada

Un Butterworth de orden 4 son dos secciones de segundo orden (con Q de 1,31 y 0,54, capítulo 22 de *Electrónica analógica*). Se podrían multiplicar sus dos denominadores y programar un solo filtro de orden 4 con cinco coeficientes a. No se hace nunca, y la razón se ve al redondear los coeficientes a 14 bits fraccionarios (los Q2.14 que usará el ATmega, aquí con más bits enteros para que quepan):

```python
def seccion_q(q, fc=100, fs=FS):
    return butterworth2(fc, fs, q)[1]

def multiplicar(p, q):
    r = [0.0] * (len(p) + len(q) - 1)
    for i, x in enumerate(p):
        for j, y in enumerate(q):
            r[i + j] += x * y
    return r

def raices(c, vueltas=500):
    """Raíces de c[0]·z^n + c[1]·z^(n−1) + … por el método de Durand-Kerner."""
    n = len(c) - 1
    c = [x / c[0] for x in c]
    r = [(0.4 + 0.9j) ** k for k in range(n)]
    for _ in range(vueltas):
        nuevas = []
        for i, ri in enumerate(r):
            p = sum(ck * ri ** (n - k) for k, ck in enumerate(c))
            d = 1
            for j, rj in enumerate(r):
                if j != i:
                    d *= ri - rj
            nuevas.append(ri - p / d)
        r = nuevas
    return r

def a_14_bits(c):
    return [round(x * 2**14) / 2**14 for x in c]

s1, s2 = seccion_q(1 / (2 * math.sin(math.pi / 8))), seccion_q(1 / (2 * math.sin(3 * math.pi / 8)))
orden4 = multiplicar(s1, s2)
print([round(x, 4) for x in orden4])  # => [1.0, -3.8358, 5.5208, -3.5335, 0.8486]
print(sorted(round(abs(p), 4) for p in raices(orden4)))  # => [0.9436, 0.9436, 0.9763, 0.9763]
print(sorted(round(abs(p), 4) for p in raices(a_14_bits(orden4))))  # => [0.9095, 0.9095, 1.0128, 1.0128]
print(sorted(round(abs(p), 4) for s in (s1, s2) for p in raices(a_14_bits(s))))  # => [0.9436, 0.9436, 0.9762, 0.9762]
```

Los cuatro polos del filtro de orden 4 están a 0,94 y 0,98 del centro. Redondeando los coeficientes del polinomio de orden 4 a 14 bits, dos de ellos **salen del círculo** (1,0128): el filtro es inestable. Las dos secciones redondeadas por separado no se inmutan, en la cuarta cifra decimal.

![Detalle del plano z cerca de z = 1, de 0,85 a 1,05 en el eje real y de −0,1 a 0,1 en el imaginario, con el arco de la circunferencia unidad. Los cuatro polos exactos del Butterworth de orden 4 de 100 Hz a 10 kHz, marcados con aspas azules, están dentro: dos a 0,976 del centro y dos a 0,944, cerca del eje real. Los polos del mismo filtro con los coeficientes del polinomio de orden 4 redondeados a 14 bits, marcados con aspas amarillas, se han movido: dos a 0,91 y otros dos a 1,013, fuera del círculo.](figures/15-pole-sensitivity.svg "Redondear el polinomio de orden 4 a 14 bits saca dos polos del círculo; las dos secciones redondeadas por separado no se mueven")

La razón es la misma que hace difícil calcular las raíces de un polinomio con raíces cercanas: cuando los polos están apiñados, un cambio diminuto en un coeficiente los mueve mucho. En el polinomio de orden 4, los coeficientes son del orden de 5 y las raíces dependen de diferencias entre ellos de una parte en diez mil. Una sección de segundo orden solo tiene dos polos, y su posición depende de a1 y a2 de forma mucho más tranquila. Que el filtro es inestable de verdad, y no un artefacto del método de las raíces, se comprueba en un momento simulando su respuesta al impulso:

```python
def impulso(a, n=3000):
    y = [0.0] * (len(a) - 1)
    for k in range(n):
        nuevo = (1.0 if k == 0 else 0.0) - sum(c * y[i] for i, c in enumerate(a[1:]))
        y = [nuevo] + y[:-1]
    return abs(y[0])

print(impulso(a_14_bits(orden4)) > 1e10, impulso(orden4) < 1e-20)  # => True True
```

La regla: **cualquier IIR de orden mayor que 2 se programa como una cascada de biquads**. Poner primero la sección de Q más baja evita que la de Q alta, que amplifica cerca de su resonancia, sature la siguiente (lo mismo que en la cascada de Sallen-Key del capítulo 22 de *Electrónica analógica*).

## Coma fija: Q2.14 y la ganancia en continua

Los coeficientes del biquad de referencia no caben en Q15: a1 = −1,91 está fuera del rango ±1. Se guardan en **Q2.14**: el entero n vale n/16384, con un rango de −2 a casi +2. Las muestras siguen en Q15. El producto de un coeficiente Q2.14 por una muestra Q15 es un Q29 de 32 bits; la suma de los cinco cabe en un acumulador de 32 bits (como mucho, 31313·32768 + 14991·32768 + 62·32768 ≈ 1,5·10⁹, menos que 2³¹ ≈ 2,1·10⁹) y se devuelve a Q15 desplazando 14 bits.

```python
A_Q = [16384, round(A[1] * 16384), round(A[2] * 16384)]
print(A_Q, round(B[0] * 16384, 2), sum(A_Q))  # => [16384, -31313, 14991] 15.48 62
```

Aquí aparece el primer problema. b0 vale 15,48 en Q2.14, y b1 = 2·b0, 30,96: los coeficientes del numerador son tan pequeños comparados con su escala que medio escalón es un 3 % de b0. Redondeando cada uno por su lado sale, por ejemplo, b = {15, 31, 15}, y la ganancia en continua (la suma de los b dividida entre la de los a) ya no es 1:

```python
print(round((15 + 31 + 15) / 62, 4), round(20 * math.log10(61 / 62), 2), round((15 + 30 + 15) / 62, 4))  # => 0.9839 -0.14 0.9677
```

Un 1,6 % de error en continua (un 3,2 % si se respeta b1 = 2·b0 con b0 = 15). Para un filtro que tiene que dejar pasar la continua de un sensor, es inaceptable. La solución limpia es elegir los b **después** de redondear los a, para que su suma sea exactamente 16384 + a1 + a2 = 62: **b = {16, 31, 15}**. La ganancia en continua es entonces exactamente 1, y lo que se pierde es la simetría: los ceros ya no están los dos en −1.

```python
print([round(z.real, 4) for z in raices([16, 31, 15])])  # => [-1.0, -0.9375]
B_Q = [16, 31, 15]
print([round(db(respuesta(B_Q, A_Q, f)) - db(respuesta(B, A, f)), 2) for f in (0, 100, 1000, 4000)])  # => [-0.0, 0.01, 0.01, 0.06]
```

Un cero en −1 y otro en −0,9375. La respuesta cambia una centésima de decibelio hasta 1 kHz y seis centésimas a 4 kHz, cuando ya va por −90 dB. Es un buen trato.

## La zona muerta y los ciclos límite

El segundo problema es más traicionero. Al pasar el acumulador de Q29 a Q15, los 14 bits de abajo se tiran. En un FIR, ese error se suma a la salida y ya está: medio escalón. En un IIR, la salida redondeada **vuelve a entrar** en el cálculo, y el error se realimenta. Esta primera versión del biquad, sin nada especial, puede truncar (el desplazamiento tal cual) o redondear (sumando medio escalón antes):

```c
#include <stdint.h>
#include <stdio.h>

// La primera versión: forma directa I sin realimentación del error.
typedef struct { int16_t b0, b1, b2, a1, a2, x1, x2, y1, y2; } bq_t;

static int16_t paso(bq_t *f, int16_t x, int redondear) {
    int32_t acc = (int32_t)f->b0 * x + (int32_t)f->b1 * f->x1 + (int32_t)f->b2 * f->x2
                - (int32_t)f->a1 * f->y1 - (int32_t)f->a2 * f->y2;
    if (redondear) acc += 1L << 13;            // medio escalón de la salida
    int16_t y = (int16_t)(acc >> 14);          // sin saturar: aquí no hace falta
    f->x2 = f->x1;
    f->x1 = x;
    f->y2 = f->y1;
    f->y1 = y;
    return y;
}

// Escalón de 10000 durante 3000 muestras y luego entrada cero: ¿dónde se para?
static int16_t vuelta_a_cero(int redondear) {
    bq_t f = {16, 31, 15, -31313, 14991, 0, 0, 0, 0};
    int16_t y = 0;
    for (int n = 0; n < 3000; n++) y = paso(&f, 10000, redondear);
    for (int n = 0; n < 20000; n++) y = paso(&f, 0, redondear);
    return y;
}

static int16_t constante(int16_t b0, int16_t b1, int16_t b2, int16_t x, int redondear) {
    bq_t f = {b0, b1, b2, -31313, 14991, 0, 0, 0, 0};
    int16_t y = 0;
    for (int n = 0; n < 20000; n++) y = paso(&f, x, redondear);
    return y;
}

int main(void) {
    printf("vuelta a cero: %d truncando, %d redondeando\n", vuelta_a_cero(0), vuelta_a_cero(1));  // => vuelta a cero: -22 truncando, 110 redondeando
    printf("entrada 37: %d truncando, %d redondeando\n", constante(16, 31, 15, 37, 0), constante(16, 31, 15, 37, 1));  // => entrada 37: 0 truncando, 0 redondeando
    printf("b = 15, 31, 15 y entrada 10000: %d\n", constante(15, 31, 15, 10000, 0));  // => b = 15, 31, 15 y entrada 10000: 9596
    bq_t g = {16, 31, 15, -31313, 14991, 0, 0, 0, 0};     // escalón de 32000: casi la escala
    int16_t lo = INT16_MAX, hi = INT16_MIN;
    for (int n = 0; n < 4000; n++) {
        int16_t y = paso(&g, 32000, 0);
        if (n >= 3000 && y < lo) lo = y;
        if (n >= 3000 && y > hi) hi = y;
    }
    printf("escalon de 32000, muestras 3000 a 3999: de %d a %d\n", lo, hi);  // => escalon de 32000, muestras 3000 a 3999: de -32599 a 32689
}
```

Las tres primeras líneas son malas noticias (la cuarta se explica en el apartado del desbordamiento):

- **Con la entrada a cero, la salida no vuelve a cero**: se queda en −22 truncando y en 110 redondeando, para siempre.
- **Una entrada constante de 37 da 0**: el filtro se «traga» las señales pequeñas.
- Con b = {15, 31, 15} y truncando, 10000 se convierte en 9596: el 1,6 % del error de ganancia (9839) y, encima, unos 240 escalones más de sesgo, que se explican enseguida.

La explicación es la ganancia de 264 del apartado de la forma directa II, ahora aplicada al error. Si la salida está quieta en un valor Y con la entrada a cero, el acumulador vale −(a1 + a2)·Y = 16322·Y, y la salida siguiente es 16322·Y/16384 = Y − 62·Y/16384, redondeado. Mientras 62·|Y|/16384 sea menos de medio escalón, el redondeo devuelve Y otra vez y la salida no se mueve: la **zona muerta** va de −132 a +132. Truncando (redondear siempre hacia −∞), los valores positivos bajan de uno en uno hasta cero, pero los negativos hasta −264 se quedan donde estén:

```python
zona_redondeo = 0.5 * 16384 / 62
print(round(zona_redondeo, 1), math.floor(16384 / 62))  # => 132.1 264
def quieto(y, redondear):
    acc = 16322 * y + (8192 if redondear else 0)
    return (acc >> 14) == y                      # >> de Python: hacia −∞, como el de GCC
print([quieto(y, True) for y in (110, 132, 133)], [quieto(y, False) for y in (-22, -264, -265, 1)])  # => [True, True, False] [True, True, False, False]
```

Para la entrada de 37 vale lo mismo: la salida que la ecuación pide, 37, está dentro de la zona muerta alrededor de 0, y el filtro se queda en 0. Ese atasco es un **ciclo límite** de frecuencia cero. Con otros coeficientes (polos más cerca de fs/2, o más resonantes), el atasco no es un valor fijo sino una oscilación pequeña que se mantiene sola con la entrada a cero: un ciclo límite de verdad, que en audio se oye como un tono débil en los silencios.

![Gráfica de la salida del biquad de referencia en coma fija tras un escalón de 10000 que vuelve a cero en la muestra 0, de la muestra 0 a la 3000, con el eje vertical de −150 a 150. En las primeras 200 muestras la salida viene de 10000, pasa por debajo de cero y vuelve. Con truncamiento, se queda en −22 y ya no se mueve. Con redondeo, se queda en 110. Con la realimentación del error, baja hasta 0 y se queda ahí. Una banda sombreada marca la zona muerta del redondeo, de −132 a 132.](figures/15-deadband.svg "Sin la realimentación del error, la salida se atasca dentro de la zona muerta; con ella, llega a cero")

### La realimentación del error

La cura más barata es no tirar los 14 bits: guardarlos y sumarlos al acumulador en la muestra siguiente. Lo que se perdió en un redondeo se recupera en el siguiente. El error de cuantificación pasa entonces por (1 − z⁻¹) antes de entrar en la recursión: un cero en continua, justo donde la parte recursiva amplificaba 264 veces. Se llama **realimentación del error** (*error feedback*) o conformado del ruido de primer orden, y es el mismo principio que el *dithering* del PWM del capítulo 21 de *Electrónica de potencia*:

```python
def ganancia_error(f, con_realimentacion):
    zi = cmath.exp(-2j * math.pi * f / FS)
    recursion = 1 / (1 + A[1] * zi + A[2] * zi * zi)
    return abs(recursion * (1 - zi if con_realimentacion else 1))

print([round(ganancia_error(f, False), 1) for f in (0, 100, 1000)], [round(ganancia_error(f, True), 3) for f in (0, 100, 1000)])  # => [264.6, 187.3, 2.7] [0.0, 11.767, 1.691]
```

En continua, el error deja de amplificarse 265 veces y no llega a la salida; a 100 Hz se amplifica 12 veces en lugar de 187, y a 1 kHz, 1,7 en lugar de 2,7. Cuesta una variable de 32 bits y una suma.

## Desbordamiento y saturación

El tercer problema es el más ruidoso. El Butterworth de segundo orden sobreoscila un 4,3 % ante un escalón (capítulo 22 de *Electrónica analógica*). Si la entrada está cerca de la escala completa, la salida pide más de 32767, y convertida a `int16_t` sin más **da la vuelta** a un número negativo enorme. En un FIR eso estropea unas cuantas muestras; en un IIR, la salida errónea vuelve a entrar y el filtro puede quedarse oscilando de un extremo al otro de la escala para siempre: es la última línea del primer programa en C de este capítulo, que con un escalón de 32000 y la conversión directa (sin saturar) oscila de un extremo a otro de la escala mucho después de que el escalón debería haberse asentado. Por eso la salida se **satura**: si pide más de 32767, se queda en 32767. Y por eso la entrada del ADC llega a **media escala** (capítulo 16): con ±16384, la sobreoscilación del 4,3 % nunca llega a saturar.

## El biquad.h final

Las tres cosas juntas (b elegidos para que la ganancia en continua sea exacta, realimentación del error y saturación) dan el fichero que usan los capítulos 16 y 17, igual en el PC y en el ATmega:

```c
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

`acc & 0x3FFF` son los 14 bits que el desplazamiento tira; con un acumulador negativo, en complemento a dos, siguen siendo un resto entre 0 y 16383 que cumple acc = (acc >> 14)·16384 + resto, así que no se pierde nada. (C17 deja el desplazamiento de un negativo a la implementación y C23 ya exige complemento a dos; los tres compiladores del libro hacen lo esperado.) La prueba, en el PC, repite los casos de antes y mide la respuesta en frecuencia con senoides:

```c
#include <math.h>
#include <stdio.h>
#include "biquad.h"

static biquad_t nuevo(void) {
    return (biquad_t){16, 31, 15, -31313, 14991, 0, 0, 0, 0, 0};
}

// Amplitud de salida con una senoide de 10000 a f hercios (fs = 10 kHz), por su valor eficaz.
static double amplitud(double f) {
    biquad_t q = nuevo();
    double suma2 = 0;
    for (int n = 0; n < 40000; n++) {
        int16_t y = biquad_paso(&q, (int16_t)lround(10000 * sin(6.283185307179586 * f * n / 10000)));
        if (n >= 20000) suma2 += (double)y * y;
    }
    return sqrt(2 * suma2 / 20000);
}

int main(void) {
    biquad_t f = nuevo();
    int16_t y = 0, pico = 0;
    for (int n = 0; n < 3000; n++) {
        y = biquad_paso(&f, 10000);
        if (y > pico) pico = y;
    }
    printf("escalon de 10000: final %d, pico %d\n", y, pico);  // => escalon de 10000: final 10000, pico 10435
    for (int n = 0; n < 20000; n++) y = biquad_paso(&f, 0);
    printf("vuelta a cero: %d\n", y);  // => vuelta a cero: 0
    biquad_t g = nuevo(), h = nuevo();
    int16_t yg = 0, yh = 0;
    for (int n = 0; n < 20000; n++) {
        yg = biquad_paso(&g, 37);
        yh = biquad_paso(&h, -37);
    }
    printf("entradas de 37 y -37: %d y %d\n", yg, yh);  // => entradas de 37 y -37: 37 y -37
    biquad_t s = nuevo();
    pico = 0;
    for (int n = 0; n < 3000; n++) {
        y = biquad_paso(&s, 32000);
        if (y > pico) pico = y;
    }
    printf("escalon de 32000: pico %d, final %d\n", pico, y);  // => escalon de 32000: pico 32767, final 32000
    printf("100 Hz: %.2f dB; 1 kHz: %.1f dB\n", 20 * log10(amplitud(100) / 10000), 20 * log10(amplitud(1000) / 10000));  // => 100 Hz: -3.00 dB; 1 kHz: -40.5 dB
}
```

El escalón llega a 10000 exactos y sobreoscila a 10435 (el 4,35 % del Butterworth), la salida vuelve a 0, las entradas pequeñas pasan enteras, la saturación corta la sobreoscilación a 32767 sin dar la vuelta, y la respuesta a 100 Hz y 1 kHz es la de Python.

## En el ATmega: ciclos y bits idénticos

¿Cuánto cuesta en el ATmega? Y, tan importante: ¿da exactamente los mismos números que en el PC? En coma fija debería, porque todas las cuentas son enteras y su tamaño está fijado por los tipos (`int16_t`, `int32_t`), no por `int`, que en el AVR tiene 16 bits y en el PC 32. Si alguna operación dependiera de `int`, el PC y el ATmega darían resultados distintos con la misma entrada. La prueba es pasar a los dos la misma secuencia de ruido (de un generador congruencial en enteros, sin coma flotante) y comparar una suma de comprobación de las salidas:

```c
#include <stdio.h>
#include "biquad.h"

int main(void) {
    biquad_t f = {16, 31, 15, -31313, 14991, 0, 0, 0, 0, 0};
    uint32_t semilla = 1, suma = 0;
    for (uint16_t n = 0; n < 5000; n++) {
        semilla = semilla * 1103515245u + 12345u;            // congruencial lineal, en 32 bits
        int16_t x = (int16_t)((semilla >> 16) & 0x7FFF) - 16384;   // ruido de media escala
        suma = suma * 31u + (uint16_t)biquad_paso(&f, x);
    }
    printf("suma de comprobacion: %lu\n", (unsigned long)suma);  // => suma de comprobacion: 800810106
}
```

En el ATmega, el comprobador escribe aparte el `uart.h` común y el mismo `biquad.h`:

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

El mismo programa, con el Timer1 contando los ciclos de una llamada:

```avr
#include "uart.h"
#include "biquad.h"
#include <avr/interrupt.h>
#include <avr/sleep.h>

biquad_t f = {16, 31, 15, -31313, 14991, 0, 0, 0, 0, 0};
__attribute__((noinline)) int16_t paso(int16_t x) { return biquad_paso(&f, x); }

int main(void) {
    uart_iniciar();
    TCCR1B = _BV(CS10);                                     // Timer1 sin preescalador: ciclos
    uint32_t semilla = 1, suma = 0;
    uint16_t t_min = 0xFFFF, t_max = 0;
    for (uint16_t n = 0; n < 5000; n++) {
        semilla = semilla * 1103515245u + 12345u;
        int16_t x = (int16_t)((semilla >> 16) & 0x7FFF) - 16384;
        TCNT1 = 0;
        int16_t y = paso(x);
        uint16_t t = TCNT1;
        if (t < t_min) t_min = t;
        if (t > t_max) t_max = t;
        suma = suma * 31u + (uint16_t)y;
    }
    printf("suma de comprobacion: %lu\n", (unsigned long)suma);  // => suma de comprobacion: 800810106
    printf("biquad_paso: de %u a %u ciclos\n", t_min, t_max);  // => biquad_paso: de 409 a 418 ciclos
    cli();
    sleep_mode();
}
```

La misma suma de comprobación que en el PC: el ATmega y el PC calculan, bit a bit, el mismo filtro. Eso es lo que permite probar el firmware en el PC con toda la comodidad (y con los comprobadores de este libro) y grabarlo después sin sorpresas. Y unos 410 ciclos por muestra: una cuarta parte de los 1600 que hay a 10 kHz, frente a los 1146 del FIR simétrico del capítulo 14, que además corta mucho peor. Son cinco productos de 16 × 16 bits con resultado de 32 y sus sumas de 32 bits, más la saturación y el resto; el capítulo 16 mira dónde se van esos ciclos.

## En la mesa: un filtro de rechazo de 50 Hz

El zumbido de la red es el enemigo de cualquier medida lenta (un termopar, una báscula, una señal biológica): llega por los cables como 50 Hz y sus armónicos. Un **filtro de rechazo** (*notch*) de segundo orden lo quita sin tocar lo demás. Su H(s) tiene dos ceros en ±jω0, justo sobre el eje, y los polos del mismo ω0 con una Q que fija el ancho de la muesca (el ancho a −3 dB es f0/Q):

H(s) = (s² + ω0²) / (s² + (ω0/Q)·s + ω0²)

Por la bilineal con predistorsión, con el mismo K y el mismo n de antes, b0 = b2 = (1 + K²)·n, b1 = a1 = 2·(K² − 1)·n y a2 = (1 − K/Q + K²)·n. Con Q = 5 (una muesca de 10 Hz de ancho) y a 10 kHz, ¿cuánto atenúa en Q2.14?

```python
def rechazo(f0, q, fs):
    k = math.tan(math.pi * f0 / fs)
    n = 1 / (1 + k / q + k * k)
    b0, a1, a2 = (1 + k * k) * n, 2 * (k * k - 1) * n, (1 - k / q + k * k) * n
    return [b0, a1, b0], [1.0, a1, a2]

def en_q14(c):
    return [round(x * 16384) for x in c]

def muesca(f0, q, fs):
    """Coeficientes Q2.14, dónde queda el cero y cuánto atenúa a 50 Hz exactos."""
    b, a = rechazo(f0, q, fs)
    bq, aq = en_q14(b), en_q14(a)
    f_cero = math.acos(-bq[1] / (2 * bq[0])) * fs / (2 * math.pi)
    return bq, aq, round(f_cero, 2), round(db(respuesta(bq, aq, 50, fs)), 1)

print(muesca(50, 5, 10_000))  # => ([16333, -32649, 16333], [16384, -32649, 16281], 51.35, -11.3)
```

Solo −11 dB: la muesca se ha ido a 51,35 Hz. Los ceros de un biquad con b0 = b2 están siempre sobre la circunferencia unidad (su producto es b2/b0 = 1), y su ángulo sale de cos θ = −b1/(2·b0). Con θ tan pequeño (50 Hz son 1,8° a 10 kHz), el coseno es casi 1 y cambia muy poco con θ: un escalón de b1 en Q2.14 mueve la muesca 1,5 Hz. Es la sensibilidad del apartado de la cascada otra vez, ahora con los ceros: **los polos y ceros muy cerca de z = 1 piden mucha precisión**. Las salidas son más bits (coeficientes de 32 bits, caros en el ATmega) o bajar la frecuencia de muestreo, porque lo que cuenta es f0/fs. A 1 kHz:

```python
print(muesca(50, 5, 1000))  # => ([15893, -30230, 15893], [16384, -30230, 15402], 50.0, -60.6)
```

La muesca cae en 50,00 Hz y atenúa 60 dB, con los mismos 16 bits. Además, b0 + b1 + b2 = 1556 = 16384 + a1 + a2: la ganancia en continua es exactamente 1 sin tocar nada.

Monta el ATmega como en el capítulo 14 (PC0 desde el generador a través de 1 kΩ; PB3 por los dos RC de 3,3 kΩ y 4,7 nF al osciloscopio) con este firmware: el Timer1 a 1 kHz (OCR1A = 15999), el ADC con el preescalador de 128 (125 kHz, dentro de los 50–200 kHz que pide la hoja de datos para 10 bits; a 1 kHz hay tiempo de sobra) y el biquad de rechazo. En el simulador, con 3 V fijos en la entrada, la continua tiene que pasar entera:

```avr
// adc: ADC0 = 3 V
#include "uart.h"
#include "biquad.h"
#include <avr/interrupt.h>
#include <avr/sleep.h>

static biquad_t rechazo50 = {15893, -30230, 15893, -30230, 15402, 0, 0, 0, 0, 0};
static volatile uint16_t muestras, fin_max;

ISR(TIMER1_COMPA_vect) {                         // cada milisegundo
    int16_t x = (int16_t)(ADC - 512) << 5;       // la conversión anterior, en Q15 a media escala
    ADCSRA |= _BV(ADSC);                         // la siguiente
    int16_t pwm = (biquad_paso(&rechazo50, x) >> 7) + 128;
    OCR2A = (uint8_t)(pwm < 0 ? 0 : (pwm > 255 ? 255 : pwm));
    muestras++;
    uint16_t t = TCNT1;
    if (t > fin_max) fin_max = t;
}

int main(void) {
    uart_iniciar();
    DDRB |= _BV(PB3);                                 // OC2A
    TCCR2A = _BV(COM2A1) | _BV(WGM21) | _BV(WGM20);   // fast PWM de 8 bits, 62,5 kHz
    TCCR2B = _BV(CS20);
    ADMUX = _BV(REFS0);                               // AVCC, canal 0
    ADCSRA = _BV(ADEN) | _BV(ADSC) | _BV(ADPS2) | _BV(ADPS1) | _BV(ADPS0);   // 125 kHz
    while (ADCSRA & _BV(ADSC)) {}
    OCR1A = 15999;                                    // 16 MHz / 16000 = 1 kHz
    TCCR1B = _BV(WGM12) | _BV(CS10);
    TIMSK1 = _BV(OCIE1A);
    sei();
    while (muestras < 300) {}
    cli();
    printf("%u muestras; OCR2A = %u\n", muestras, OCR2A);  // => 300 muestras; OCR2A = 153
    printf("la interrupcion acaba en el ciclo %u de 16000\n", fin_max);  // => la interrupcion acaba en el ciclo 456 de 16000
    sleep_mode();
}
```

Los 3 V dan 613 en el simulador y 153 en el PWM, como en el capítulo 14: la continua pasa sin error. La interrupción ocupa un 3 % del procesador. Con el generador, 2 V de pico a pico y 2,5 V de *offset*, lo esperado en la salida (el filtro, el retenedor del PWM a 1 kHz y los RC, que a estas frecuencias no cuentan):

```python
BQ, AQ = en_q14(rechazo(50, 5, 1000)[0]), en_q14(rechazo(50, 5, 1000)[1])
def salida_mv(f, fs=1000):
    zoh = math.sin(math.pi * f / fs) / (math.pi * f / fs)
    return round(2000 * abs(respuesta(BQ, AQ, f, fs)) * zoh)

print([salida_mv(f) for f in (40, 45, 50, 55, 60, 100)])  # => [1827, 1458, 2, 1387, 1753, 1951]
```

| Entrada | Salida esperada (pp) | Qué se ve |
|---|---|---|
| 40 Hz | 1,83 V | casi entera |
| 45 Hz | 1,46 V | el flanco de la muesca |
| 50 Hz | 2 mV | nada: está por debajo de un escalón del PWM (19,5 mV); se ve el PWM quieto o saltando un escalón |
| 55 Hz | 1,39 V | el otro flanco (algo más atenuado: la muesca es simétrica en escala logarítmica, no en hercios) |
| 60 Hz | 1,75 V | casi entera |
| 100 Hz | 1,95 V | entera, salvo el 2 % del retenedor |

Busca el mínimo moviendo la frecuencia del generador en pasos de 0,1 Hz. Si cae a 50,0 Hz, el reloj del ATmega es bueno: la muesca está en f0/fs, y fs sale del reloj de 16 MHz. Un cristal se equivoca unas decenas de ppm, nada a estos efectos; un resonador cerámico (algunas placas lo llevan en lugar de un cristal) puede equivocarse unas décimas por ciento, y la muesca se mueve con él: con un 0,5 % de error en el reloj, el rechazo a 50 Hz cae a unos −26 dB (`respuesta(BQ, AQ, 50, 1000 * 1.005)`). La red tampoco está quieta en 50,00 Hz. Un rechazo de 30 o 40 dB es lo realista; los 60 dB de la tabla son para 50 Hz exactos con un reloj exacto.

Un aviso: a 1 kHz de muestreo, cualquier cosa por encima de 500 Hz que llegue al pin se dobla a la banda útil (capítulo 12). Con el generador y una senoide limpia no pasa nada; con una señal real, delante del ADC hace falta un filtro analógico de unos 100 Hz.

## Avería

Para «tener más ancho de banda», alguien sube la frecuencia de muestreo del filtro de rechazo a 10 kHz (OCR1A = 1599) y, con buen criterio, recalcula los coeficientes con la misma función de Python para fs = 10 kHz. Compila, funciona y la continua pasa entera. Pero el zumbido de 50 Hz de la señal real, que antes desaparecía, ahora sale con casi un tercio de su amplitud, y barriendo con el generador, el mínimo está en 51,3 Hz.

<details class="ej" markdown="1">
<summary>¿Qué ha pasado? ¿Por qué no es un error de cálculo, y cómo lo arreglarías?</summary>

Los coeficientes son los correctos para 10 kHz, pero al redondearlos a Q2.14 la muesca se ha movido: `muesca(50, 5, 10_000)` da el cero en 51,35 Hz y −11,3 dB a 50 Hz, un 27 % de la amplitud. A 10 kHz, 50 Hz son 1,8° en la circunferencia unidad; los ceros están tan cerca de z = 1 que el coseno de su ángulo apenas cambia, y la resolución de b1 en 14 bits fraccionarios mueve la muesca de 1,5 en 1,5 Hz. No hay error de cálculo: el filtro en coma flotante tiene su cero en 50 Hz exactos. Lo que falla es la precisión de los coeficientes frente a lo cerca que están de z = 1.

Arreglos: volver a 1 kHz (el rechazo de 50 Hz no necesita más ancho de banda, y la sensibilidad baja unas cien veces); si hace falta muestrear a 10 kHz por otra razón, diezmar (un FIR o una media antes) y aplicar el rechazo a 1 kHz; o, si no hay más remedio, coeficientes con más bits (Q2.30 en `int32_t`, que en el AVR multiplica 32 × 16 bits y cuesta varias veces más ciclos). La lección general: un IIR con polos o ceros a una frecuencia muy baja comparada con fs es un IIR difícil en coma fija.
</details>

## Resumen

- Un **IIR** realimenta sus salidas: un **biquad** (cinco coeficientes) hace lo que un FIR de cientos. Es estable si sus polos están dentro de la circunferencia unidad (|a2| < 1 y |a1| < 1 + a2).
- La **transformación bilineal** convierte un filtro analógico en uno digital conservando la estabilidad y sin aliasing de la respuesta, a cambio de comprimir las frecuencias; la **predistorsión** deja la frecuencia de corte exacta.
- El **biquad de referencia** (Butterworth de 100 Hz a 10 kHz) es el del Sallen-Key analógico hasta 1 kHz y atenúa más por encima, con un cero doble en fs/2.
- En coma fija, **forma directa I**: solo guarda entradas y salidas, acotadas; la forma directa II tiene un estado interno con ganancia 264 en continua.
- Los órdenes altos se programan como **cascada de biquads**: el polinomio de orden 4 redondeado a 14 bits es inestable; las dos secciones, no.
- En **Q2.14**, el biquad de referencia tiene a1 = −31313, a2 = 14991 y **b = {16, 31, 15}**, elegidos para que la ganancia en continua sea exactamente 1 (redondeando cada b por su lado, un 1,6 % de error).
- Al redondear la salida, el error se realimenta: **zona muerta** de ±132 (redondeando) y **ciclos límite**. La **realimentación del error** (guardar el resto) lo cura con una suma. La salida se **satura**, porque un desbordamiento en un IIR puede quedarse oscilando.
- El `biquad.h` final cuesta unos **410 ciclos** en el ATmega y da los mismos bits que en el PC. Los polos y ceros muy cerca de z = 1 piden precisión: el rechazo de 50 Hz va a 1 kHz, no a 10.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Sin calcular raíces, ¿es estable el biquad con a1 = −1,95 y a2 = 0,96? ¿Y con a1 = −1,97 y a2 = 0,96? ¿Cuánto tarda en apagarse la respuesta del primero?</summary>

El triángulo de estabilidad pide |a2| < 1 y |a1| < 1 + a2 = 1,96. El primero cumple (1,95 < 1,96): es estable, pero por poco. El segundo no (1,97 > 1,96): tiene un polo real fuera del círculo. Para el primero, los polos son complejos (a1² < 4·a2: 3,8025 < 3,84) con radio r = √a2 = 0,98; la respuesta decae como 0,98ⁿ, y baja a un 1 % en ln(0,01)/ln(0,98) ≈ 228 muestras. Comprobado:

```python
print(abs(-1.95) < 1 + 0.96, abs(-1.97) < 1 + 0.96, round(math.log(0.01) / math.log(math.sqrt(0.96))))  # => True False 226
print(impulso([1, -1.95, 0.96], 2000) < 1e-10, impulso([1, -1.97, 0.96], 2000) > 1e5)  # => True True
```

226 muestras con el radio exacto (√0,96 = 0,9798, no 0,98 redondeado).
</details>

<details class="ej" markdown="1">
<summary>2. Diseña con `butterworth2` un paso bajo de 1 kHz a 10 kHz en Q2.14 con ganancia en continua exacta. ¿Qué zona muerta tiene sin la realimentación del error? Compárala con la del biquad de 100 Hz.</summary>

```python
b1k, a1k = butterworth2(1000)
aq = en_q14(a1k)
suma_a = sum(aq)
print(aq, suma_a, round(b1k[0] * 16384, 2))  # => [16384, -18727, 6763] 4420 1105.19
bq = [1105, 2210, 1105]
print(sum(bq) == suma_a, round(0.5 * 16384 / suma_a, 1))  # => True 1.9
```

Los a quedan en −18727 y 6763; la suma 16384 + a1 + a2 es 4420, y aquí el redondeo natural, b = {1105, 2210, 1105}, ya suma 4420: la ganancia en continua es exacta sin retocar nada. La zona muerta redondeando es 0,5·16384/4420 = 1,9 escalones, frente a 132 del filtro de 100 Hz: con fc diez veces mayor, los polos están más lejos de z = 1, la suma de los a es unas 70 veces mayor y el error se amplifica 70 veces menos. Es la misma lección que la de la muesca: cuanto más baja es fc comparada con fs, más difícil es el filtro en coma fija.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te propone, para ahorrar ciclos, quitar del biquad.h la variable `resto` «porque solo corrige un bit». ¿Qué le contestarías, con números?</summary>

Que corrige un bit en cada muestra, pero ese bit se realimenta y la parte recursiva del filtro de 100 Hz lo amplifica 264 veces en continua. Sin `resto`, la salida se atasca en cualquier valor entre −132 y 132 redondeando (o entre −264 y 0 truncando), una entrada constante de 37 da 0 y, tras una señal, la salida puede no volver a cero: lo enseña el primer programa en C de este capítulo. En el proyecto del capítulo 17, con la entrada a media escala, 132 escalones de Q15 son 132/32768·2·5 V ≈ 40 mV de error posible en la salida, más de dos escalones del PWM. El ahorro: una suma de 32 bits y un AND, unas decenas de ciclos de 410 (lo puedes medir quitándolo del programa del ATmega). Si de verdad sobran 10 ciclos, hay sitios más baratos para buscarlos; la zona muerta no.
</details>
