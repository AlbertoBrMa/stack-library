# Ecuaciones rígidas

El Dormand-Prince del capítulo 15 elige el paso para mantener el error en la tolerancia, y en la órbita de Kepler ahorraba un orden de magnitud frente al paso fijo. Ahora dale un circuito corriente: el RC de referencia con un filtro RC de 100 µs detrás, como el de la entrada de un ADC. Para simular 5 s necesita 15.133 pasos diminutos, aunque desde el primer milisegundo la solución es una exponencial lenta. ngspice lo resuelve con 37 (con un error del orden del 1 % si no se le limita el paso, como verás al final).

Estos problemas se llaman **rígidos** (*stiff*), y en electrónica son la norma: un desacoplo de nanosegundos junto a un condensador de segundos, o una barra discretizada en trozos pequeños (capítulo 21). Vas a ver por qué un método explícito no puede con ellos (la **región de estabilidad**), qué son la **A-estabilidad** y la **L-estabilidad**, por qué el trapecio de SPICE a veces oscila y el **BDF2** no, cómo se resuelve cada paso implícito con **Newton** y qué hace ngspice con `method=gear`.

## Un circuito con dos constantes de tiempo

La fuente de 5 V carga C1 = 100 µF a través de R1 = 10 kΩ (el RC de referencia, τ = 1 s). Del nudo a cuelga un filtro, R2 = 1 kΩ y C2 = 100 nF, con su propia constante de tiempo de R2·C2 = 100 µs; el ADC lee la tensión de C2, v_b. Las leyes de Kirchhoff en los dos nudos dan

```text
C1·va′ = (5 − va)/R1 − (va − vb)/R2
C2·vb′ = (va − vb)/R2
```

que con los valores son va′ = 5 − 11·va + 10·vb y vb′ = 10⁴·(va − vb): un sistema lineal **x**′ = A·**x** + **b** como los del capítulo 10. Sus autovalores dicen todo (capítulo 23 de *Álgebra lineal*):

```python
import math

A = [[-11.0, 10.0], [1e4, -1e4]]
B = [5.0, 0.0]


def filtro(t, y):
    return tuple(sum(a * x for a, x in zip(fila, y)) + b for fila, b in zip(A, B))


traza, det = A[0][0] + A[1][1], A[0][0] * A[1][1] - A[0][1] * A[1][0]
raiz = math.sqrt(traza * traza / 4 - det)
LENTO, RAPIDO = traza / 2 + raiz, traza / 2 - raiz
print(round(LENTO, 4), round(RAPIDO, 1))  # => -0.999 -10010.0
print(round(-1 / LENTO, 4), round(-1e6 / RAPIDO, 2), round(RAPIDO / LENTO))  # => 1.001 99.9 10020
```

Un modo lento con τ = 1,001 s (el RC de referencia, apenas tocado por el filtro) y uno rápido con τ = 99,9 µs (el filtro), diez mil veces más rápido: e^(−10010·t) se apaga en un milisegundo y después solo queda la exponencial lenta. Con los dos autovectores, la solución exacta sale en una línea por componente:

```python
def exacta(t):
    """x(t) = x* + c1·e^(λ1·t)·u1 + c2·e^(λ2·t)·u2, desde x(0) = (0, 0) y x* = (5, 5)."""
    u1, u2 = (A[0][1], LENTO - A[0][0]), (A[0][1], RAPIDO - A[0][0])
    det_u = u1[0] * u2[1] - u2[0] * u1[1]
    c1, c2 = (-5 * u2[1] + 5 * u2[0]) / det_u, (-5 * u1[0] + 5 * u1[1]) / det_u
    return tuple(5 + c1 * math.exp(LENTO * t) * p + c2 * math.exp(RAPIDO * t) * q
                 for p, q in zip(u1, u2))


print([round(v, 4) for v in exacta(1.0)], [round(v, 4) for v in exacta(5.0)])  # => [3.1588, 3.1586] [4.9661, 4.9661]
```

Ahora dale el circuito al Dormand-Prince del capítulo 15 (el código, copiado y recortado, está en el bloque de abajo) y mira qué paso elige en cada tramo:

```python
from fractions import Fraction as Fr

DP_C = [0, Fr(1, 5), Fr(3, 10), Fr(4, 5), Fr(8, 9), 1, 1]
DP_A = [[], [Fr(1, 5)], [Fr(3, 40), Fr(9, 40)], [Fr(44, 45), Fr(-56, 15), Fr(32, 9)],
        [Fr(19372, 6561), Fr(-25360, 2187), Fr(64448, 6561), Fr(-212, 729)],
        [Fr(9017, 3168), Fr(-355, 33), Fr(46732, 5247), Fr(49, 176), Fr(-5103, 18656)],
        [Fr(35, 384), 0, Fr(500, 1113), Fr(125, 192), Fr(-2187, 6784), Fr(11, 84)]]
DP_B = [Fr(35, 384), 0, Fr(500, 1113), Fr(125, 192), Fr(-2187, 6784), Fr(11, 84), 0]
DP_B4 = [Fr(5179, 57600), 0, Fr(7571, 16695), Fr(393, 640), Fr(-92097, 339200),
         Fr(187, 2100), Fr(1, 40)]
C_, A_ = [float(x) for x in DP_C], [[float(x) for x in f] for f in DP_A]
B_, D_ = [float(x) for x in DP_B], [float(x - y) for x, y in zip(DP_B, DP_B4)]


def dormand_prince(f, t, y, t_fin, rtol, atol, h=1e-6):
    """El integrador del capítulo 15 (FSAL). Devuelve los puntos y las evaluaciones de f."""
    ks, puntos, evaluaciones = [f(t, y)], [(t, y)], 1
    while t < t_fin:
        h = min(h, t_fin - t)
        ks = ks[:1]
        for ci, fila in zip(C_[1:], A_[1:]):
            yi = tuple(v + h * sum(a * k[j] for a, k in zip(fila, ks)) for j, v in enumerate(y))
            ks.append(f(t + ci * h, yi))
        evaluaciones += 6
        nuevo = tuple(v + h * sum(b * k[j] for b, k in zip(B_, ks)) for j, v in enumerate(y))
        error = [h * sum(d * k[j] for d, k in zip(D_, ks)) for j in range(len(y))]
        err = math.sqrt(sum((e / (atol + rtol * max(abs(a), abs(b)))) ** 2
                            for e, a, b in zip(error, y, nuevo)) / len(y))
        factor = 0.9 * err ** -0.2 if err > 0 else 5.0
        if err <= 1:
            t, y, ks = t + h, nuevo, [ks[-1]]
            puntos.append((t, y))
            h *= min(5.0, max(0.2, factor))
        else:
            ks, h = ks[:1], h * max(0.2, factor)
    return puntos, evaluaciones


puntos, evaluaciones = dormand_prince(filtro, 0.0, (0.0, 0.0), 5.0, 1e-6, 1e-6)
pasos_tarde = [b[0] - a[0] for a, b in zip(puntos, puntos[1:-1]) if a[0] > 1.0]
print(len(puntos) - 1, evaluaciones)  # => 15133 93103
print(f"{min(pasos_tarde):.2e} {max(pasos_tarde):.2e}")  # => 3.01e-04 3.66e-04
print(max(abs(a - b) for a, b in zip(puntos[-1][1], exacta(5.0))) < 1e-5)  # => True
```

Entre 1 y 5 s, con el filtro asentado y la solución casi recta, el paso se queda entre 301 y 366 µs. El resultado es correcto; lo absurdo es el coste. Cuando el control intenta alargar el paso, el siguiente sale con un error enorme y se rechaza: de ahí los 384 rechazos.

![Gráfica del paso h de Dormand-Prince en el circuito del filtro, en escala logarítmica de 10⁻⁶ a 10⁻¹ s, frente al tiempo al final de cada paso, también logarítmico, de 10⁻⁶ a 5 s. La línea azul empieza en 1 µs, crece mientras el integrador sigue la carga rápida del filtro, llega a unos 400 µs hacia t = 1,5 ms y desde ahí se queda pegada, con pequeñas oscilaciones, a una línea discontinua horizontal en 330 µs, el límite de estabilidad de Dormand-Prince, hasta t = 5 s. Muy por encima, una línea amarilla horizontal en 50 ms marca el paso fijo con el que Euler implícito y el trapecio resuelven el mismo circuito en 100 pasos.](figures/16-ode-stiff-steps.svg "El paso de Dormand-Prince se queda en el límite de estabilidad aunque la solución sea casi una recta")

El paso no lo limita la **precisión** sino la **estabilidad**. Es la definición práctica de rigidez (la de Hairer y Wanner, en el libro de referencia sobre el tema): un problema es rígido cuando un método explícito necesita, para no volverse inestable, un paso mucho más pequeño que el que pediría la precisión. Suele venir de un modo **muy rápido y estable**, que se apaga enseguida y no interesa, junto a uno lento que sí interesa. El cociente entre los dos autovalores, aquí unos 10⁴, da una idea, pero no es toda la historia: un modo rápido que oscila sin apagarse (una portadora de radio) no es rigidez, es una solución rápida que hay que seguir.

## La ecuación de prueba y la región de estabilidad

¿Por qué 300 µs? En el capítulo 25 de *Cálculo* viste que Euler, en la descarga y′ = −y/τ, multiplica en cada paso por 1 − h/τ y explota si h > 2τ. La herramienta general es la misma, aplicada a la **ecuación de prueba** de Dahlquist:

y′ = λ·y,  con λ complejo

Cualquier sistema lineal **x**′ = A·**x** con A diagonalizable se desacopla en ecuaciones de esas, una por autovalor (capítulo 16 de *Álgebra lineal*), y un método de Runge-Kutta trata cada una por separado, porque es lineal en f. Un paso sobre y′ = λ·y da siempre y_(n+1) = R(z)·y_n, con z = h·λ. R es la **función de estabilidad** del método, y la solución numérica se apaga si |R(z)| < 1; el conjunto de los z con |R(z)| ≤ 1 es la **región de estabilidad**. Para que un sistema rígido no explote, h·λ tiene que caer dentro para **todos** los autovalores, también el rápido.

Para Euler, R(z) = 1 + z, un círculo de radio 1 centrado en −1. Para RK4, el desarrollo de Taylor de e^z hasta z⁴. Para Dormand-Prince, un polinomio de grado 6 que no hace falta escribir: basta con aplicar sus etapas a y′ = λ·y con h = 1 y números complejos. El borde de la región sobre el eje real negativo se encuentra por bisección:

```python
def r_euler(z):
    return 1 + z


def r_rk4(z):
    return 1 + z + z**2 / 2 + z**3 / 6 + z**4 / 24


def r_dormand_prince(z):
    """Un paso de Dormand-Prince sobre y' = z·y desde y = 1 con h = 1 (las etapas k_i = z·Y_i)."""
    etapas = []
    for fila in A_:
        etapas.append(z * (1 + sum(a * k for a, k in zip(fila, etapas))))
    return 1 + sum(b * k for b, k in zip(B_, etapas))


def borde_real(r):
    """El z < 0 donde |R(z)| pasa de menor a mayor que 1, entre −10 y −0,5."""
    lo, hi = -10.0, -0.5
    for _ in range(60):
        medio = (lo + hi) / 2
        lo, hi = (medio, hi) if abs(r(medio)) > 1 else (lo, medio)
    return hi


for r in (r_euler, r_rk4, r_dormand_prince):
    z = borde_real(r)
    print(r.__name__, round(z, 3), round(z / RAPIDO * 1e6, 1), "µs")
```

```text
r_euler -2.0 199.8 µs
r_rk4 -2.785 278.3 µs
r_dormand_prince -3.307 330.3 µs
```

El paso más largo con el que Dormand-Prince es estable en el filtro es 3,307/10.010 s = 330 µs: justo el que el control eligió por su cuenta, sin saber nada de autovalores. Ningún método explícito escapa a esto: su R(z) es siempre un **polinomio** (cada etapa solo multiplica por z y suma), y un polinomio no constante crece sin límite, así que la región de estabilidad es **acotada**. Cuanto más rápido el modo rápido, más corto el paso, aunque ese modo valga cero desde hace mucho.

![Dos planos complejos, uno encima del otro, con z = h·λ, de −4,5 a 4,5 en el eje real y de −4 a 4 en el imaginario. Arriba, las regiones de estabilidad sombreadas de los explícitos: el círculo de Euler, de radio 1 centrado en −1, en gris; la región de RK4, más grande, que llega a −2,79 en el eje real y a ±2,83 en el imaginario, en amarillo; y la de Dormand-Prince, algo mayor aún, hasta −3,31 en el eje real y unos ±3 en el imaginario, en azul, con dos islas pequeñas separadas cerca de 0,9 ± 3,7i. Todas son acotadas. Abajo, los implícitos, con el semiplano izquierdo sombreado, estable para los tres: Euler implícito es inestable solo dentro del círculo de radio 1 centrado en +1, en gris; el trapecio tiene como borde exactamente el eje imaginario, en amarillo; y BDF2 es inestable solo dentro de una región ovalada del semiplano derecho, de 0 a 4 en el eje real y de unos −2,2 a 2,2 en el imaginario, en azul.](figures/16-ode-stability-regions.svg "Regiones de estabilidad: acotadas para los explícitos, el semiplano izquierdo entero para los implícitos")

## Euler implícito y el trapecio: A-estabilidad

El capítulo 25 de *Cálculo* dio la salida: evaluar la pendiente al final del paso, y_(n+1) = y_n + h·f(t_(n+1), y_(n+1)). Sobre la ecuación de prueba, y_(n+1) = y_n + z·y_(n+1), así que R(z) = 1/(1 − z): un cociente, no un polinomio. |R(z)| ≤ 1 fuera del círculo de radio 1 centrado en +1, que incluye **todo** el semiplano izquierdo: con cualquier λ de parte real negativa y **cualquier** paso, la solución numérica se apaga, como la exacta. Un método así es **A-estable**.

El trapecio, que promedia las pendientes del principio y del final, da R(z) = (1 + z/2)/(1 − z/2). Con z = x + i·y, |1 + z/2|² − |1 − z/2|² = 2x, así que |R| < 1 exactamente cuando x < 0: su región es el semiplano izquierdo. También es A-estable, y de orden 2 (los dos los programaste como modelos compañeros en el capítulo 17 de *Circuitos*).

En un sistema lineal, cada paso implícito es resolver un sistema: (I − h·A)·**x**_(n+1) = **x**_n + h·**b** para Euler, y algo parecido para el trapecio. Con el filtro, de 2×2, basta la regla de Cramer. Los dos aguantan pasos de 50 ms, quinientas veces la constante de tiempo rápida:

```python
def resolver_2x2(m, r):
    det = m[0][0] * m[1][1] - m[0][1] * m[1][0]
    return ((r[0] * m[1][1] - m[0][1] * r[1]) / det, (m[0][0] * r[1] - m[1][0] * r[0]) / det)


def theta_metodo(h, pasos, theta):
    """x_n+1 = x_n + h·[(1 − θ)·f(x_n) + θ·f(x_n+1)]: θ = 1 Euler implícito, θ = 1/2 trapecio."""
    m = [[(i == j) - theta * h * A[i][j] for j in range(2)] for i in range(2)]
    x, salida = (0.0, 0.0), [(0.0, 0.0)]
    for _ in range(pasos):
        derecha = tuple(xi + h * (1 - theta) * fi + h * theta * b
                        for xi, fi, b in zip(x, filtro(0, x), B))
        x = resolver_2x2(m, derecha)
        salida.append(x)
    return salida


H = 0.05
for nombre, theta in (("Euler implícito", 1.0), ("trapecio", 0.5)):
    x = theta_metodo(H, 100, theta)
    error = max(abs(a - b) for a, b in zip(x[-1], exacta(5.0)))
    print(nombre, f"{error:.1e}", [round(1000 * (a - b), 2) for a, b in x[1:7]])
```

```text
Euler implícito 4.3e-03 [0.47, 0.45, 0.43, 0.41, 0.39, 0.37]
trapecio 2.6e-04 [0.97, -0.04, 0.92, -0.07, 0.87, -0.11]
```

Cien pasos para 5 s, frente a los 15.133 de Dormand-Prince. El trapecio es más preciso al final (orden 2 frente a 1), pero mira la segunda columna: va − vb en milivoltios, que en el circuito real vale vb′·R2·C2 ≈ 0,5 mV y baja despacio. Euler implícito la sigue bien. El trapecio da 0,97; −0,04; 0,92; −0,07…: el zigzag del ***ringing* numérico** (capítulo 17 de *Circuitos*). El modo rápido, con z = 0,05·(−10.010) ≈ −500, se multiplica en cada paso por

```python
z = H * RAPIDO
print(round(1 / (1 - z), 4), round((1 + z / 2) / (1 - z / 2), 4))  # => 0.002 -0.992
```

Euler implícito lo reduce a la quinientésima parte en un paso; el trapecio le cambia el signo y lo deja casi igual. Para z → −∞, el R del trapecio tiende a −1: un modo infinitamente rápido se queda oscilando para siempre. Un método A-estable cuya R(z) tiende a 0 cuando z → −∞ es **L-estable**: los modos rápidos mueren en un paso. Euler implícito lo es; el trapecio, no.

## BDF2: orden 2 sin oscilaciones

Euler implícito es L-estable pero de orden 1; el trapecio, de orden 2 pero no L-estable. Las **fórmulas de diferenciación hacia atrás** (BDF, *backward differentiation formulas*) consiguen las dos cosas con más puntos del pasado: pasa un polinomio por los últimos puntos y el que buscas, y exige que su derivada en el nuevo sea f. Con tres puntos igualmente espaciados, la parábola tiene en t_(n+1) la derivada (3·y_(n+1) − 4·y_n + y_(n−1))/(2h), y el método es

y_(n+1) − (4/3)·y_n + (1/3)·y_(n−1) = (2/3)·h·f(t_(n+1), y_(n+1))

Es un **método multipaso**: necesita dos puntos para arrancar (el primer paso se da con Euler implícito). Sobre la ecuación de prueba, sustituir y_n = ρⁿ da (3/2 − z)·ρ² − 2·ρ + 1/2 = 0, y el método es estable si las dos raíces tienen módulo menor que 1. Cuando z → −∞, las dos tienden a 0: los modos rápidos mueren. El borde de la región es el **lugar de las raíces de módulo 1**: para cada ρ = e^(iθ), la z que lo hace raíz es z = (3·ρ² − 4·ρ + 1)/(2·ρ²), la curva de la figura de arriba, toda en el semiplano derecho.

```python
def bdf2(h, pasos):
    salida = theta_metodo(h, 1, 1.0)
    m = [[(i == j) - 2 / 3 * h * A[i][j] for j in range(2)] for i in range(2)]
    for _ in range(pasos - 1):
        x1, x0 = salida[-1], salida[-2]
        derecha = tuple(4 / 3 * a - 1 / 3 * c + 2 / 3 * h * b for a, c, b in zip(x1, x0, B))
        salida.append(resolver_2x2(m, derecha))
    return salida


x = bdf2(H, 100)
error, diferencias = max(abs(a - b) for a, b in zip(x[-1], exacta(5.0))), [a - b for a, b in x[1:7]]
print(f"{error:.1e}", [round(1000 * d, 2) for d in diferencias])  # => 8.1e-05 [0.47, 0.45, 0.43, 0.41, 0.39, 0.37]
for nombre, metodo in (("Euler implícito", lambda h, n: theta_metodo(h, n, 1.0)),
                       ("trapecio", lambda h, n: theta_metodo(h, n, 0.5)), ("BDF2", bdf2)):
    errores = [abs(metodo(h, round(1 / h))[-1][0] - exacta(1.0)[0]) for h in (0.01, 0.005, 0.0025)]
    print(nombre, [round(a / b, 2) for a, b in zip(errores, errores[1:])])
```

```text
Euler implícito [2.0, 2.0]
trapecio [4.0, 4.0]
BDF2 [4.01, 4.01]
```

BDF2 sigue la diferencia va − vb sin zigzag, como Euler implícito, y termina con un error de 8·10⁻⁵, menor que el del trapecio con el mismo paso (el trapecio arrastra el resto del modo rápido). Al dividir el paso entre dos, su error se divide entre cuatro: orden 2.

¿Por qué no seguir subiendo? Con más puntos salen BDF3… hasta BDF6 (BDF7 ya es inestable incluso con z = 0). Pero Germund Dahlquist demostró en 1963 su **segunda barrera**: ningún método multipaso lineal A-estable tiene orden mayor que 2, y entre los de orden 2 el trapecio es el de menor error. BDF3 a BDF6 pierden una cuña cada vez mayor alrededor del eje imaginario (son estables en un sector |arg(−z)| < α: A(α)-estabilidad), que basta para los modos rápidos que se apagan, pero no para los que oscilan poco amortiguados. Son los **métodos de Gear**, por C. William Gear, que los convirtió a principios de los años 70 en un integrador de orden y paso variables: lo que hay detrás de `method=gear` en ngspice y del `BDF` de scipy.

## Ecuaciones no lineales: Newton en cada paso

En un circuito con un diodo, o en cualquier sistema no lineal, el paso implícito ya no es un sistema lineal. Euler implícito pide resolver, para la incógnita **y** = **y**_(n+1),

**G**(**y**) = **y** − **y**_n − h·**f**(t_(n+1), **y**) = **0**

y la herramienta es Newton (capítulo 8 de *Cálculo*), con el jacobiano de **G**: J_G = I − h·J_f, donde J_f es la matriz jacobiana de **f**, la de las derivadas parciales de cada componente (la del capítulo 26 de *Cálculo*). Cada iteración resuelve J_G·**Δ** = −**G** y suma **Δ**. Hay dos detalles que hacen que funcione:

- **El punto de partida**: **y**_n está a un paso de la solución, así que Newton empieza cerca y converge en dos o tres iteraciones. Un predictor mejor (extrapolar con los puntos anteriores) ahorra alguna.
- **El coste**: evaluar y factorizar J_G es lo más caro. **Newton simplificado** reutiliza el mismo jacobiano en varias iteraciones, e incluso en varios pasos, y solo lo recalcula si la convergencia se frena. Converge más despacio (linealmente en vez de cuadráticamente), pero cada iteración es mucho más barata.

Es lo mismo que hace el simulador no lineal del capítulo 21 de *Electrónica analógica* para el punto de trabajo, ahora una vez por paso de tiempo. Pruébalo con Van der Pol con μ = 1000 desde x = 2, x′ = 0, con su jacobiano escrito a mano y Gauss con pivoteo (capítulo 5 de *Álgebra lineal*):

```python
MU = 1000.0


def van_der_pol(t, y):
    x, v = y
    return (v, MU * (1 - x * x) * v - x)


def jacobiano_vdp(t, y):
    x, v = y
    return [[0.0, 1.0], [-2 * MU * x * v - 1, MU * (1 - x * x)]]


def resolver(m, r):
    """Eliminación de Gauss con pivoteo parcial sobre una copia de [m | r]."""
    n = len(r)
    a = [list(fila) + [ri] for fila, ri in zip(m, r)]
    for k in range(n):
        p = max(range(k, n), key=lambda i: abs(a[i][k]))
        a[k], a[p] = a[p], a[k]
        for i in range(k + 1, n):
            factor = a[i][k] / a[k][k]
            a[i] = [x - factor * y for x, y in zip(a[i], a[k])]
    x = [0.0] * n
    for i in reversed(range(n)):
        x[i] = (a[i][n] - sum(a[i][j] * x[j] for j in range(i + 1, n))) / a[i][i]
    return x


def euler_implicito(f, jac, t, y, h, tol=1e-10, max_iter=8):
    """Un paso con Newton completo. Devuelve el estado nuevo y las evaluaciones de f y de J."""
    z = list(y)
    for iteracion in range(1, max_iter + 1):
        j = jac(t + h, z)
        g = [zi - yi - h * fi for zi, yi, fi in zip(z, y, f(t + h, z))]
        m = [[(i == k) - h * j[i][k] for k in range(len(z))] for i in range(len(z))]
        delta = resolver(m, [-gi for gi in g])
        z = [zi + di for zi, di in zip(z, delta)]
        if max(abs(d) / (1e-6 + abs(zi)) for d, zi in zip(delta, z)) < tol:
            return tuple(z), iteracion
    raise ArithmeticError(f"Newton no converge en t = {t + h}")


t, y, evaluaciones, peor = 0.0, (2.0, 0.0), 0, 0
try:
    while t < 3000:
        y, iteraciones = euler_implicito(van_der_pol, jacobiano_vdp, t, y, 1.0)
        t, evaluaciones, peor = t + 1.0, evaluaciones + iteraciones, max(peor, iteraciones)
except ArithmeticError as fallo:
    print(fallo, [round(v, 3) for v in y])
print(evaluaciones, peor)
```

```text
Newton no converge en t = 805.0 [1.036, -0.014]
2466 6
```

Con pasos de 1 (en las unidades de la ecuación), Euler implícito recorre la rama lenta del ciclo, de x = 2 a x ≈ 1, en 804 pasos, con 2466 evaluaciones de f (y otras tantas del jacobiano) y nunca más de 6 iteraciones por paso. Dormand-Prince, que necesita del orden de 5600 evaluaciones por unidad de tiempo en esa misma rama (ejercicio 2), habría gastado unos cuatro millones y medio.

Y en t ≈ 805 Newton deja de converger. Es el pliegue de la curva lenta del capítulo 12: al llegar a x = 1, la rama lenta se acaba y la solución salta en unas milésimas de unidad a la otra rama, cerca de x = −2. Con un paso de 1, la ecuación del paso no tiene ninguna solución cerca de donde empieza Newton, o tiene varias. La estabilidad no sirve de nada si no puedes resolver la ecuación: hace falta un integrador implícito con **paso variable**, que lo reduzca en el salto y lo alargue después. Es el proyecto del capítulo 19.

## Lo que hace SPICE

Casi todo circuito es rígido. ngspice usa por defecto el **trapecio** con paso variable, con el control del error (`TRTOL`) y el remedio contra el *ringing* de la sección anterior (`XMU`) que contó el capítulo 17 de *Circuitos*. La alternativa, según el manual, es `METHOD=Gear`: los BDF de orden variable, de 2 (el `MAXORD` por defecto) hasta 6. Cuando Newton no converge en un instante, ngspice divide el paso entre 8 y lo intenta de nuevo, como harás en el capítulo 19.

El circuito del filtro, con Gear de orden 2 y un paso máximo de 10 ms:

```spice
Dos constantes de tiempo: el RC de referencia y un filtro de 100 us, con Gear
V1 in 0 DC 5
R1 in a 10k
C1 a 0 100u IC=0
R2 a b 1k
C2 b 0 100n IC=0
.options method=gear maxord=2
.tran 1m 5 0 10m uic
.control
run
meas tran va1 find v(a) at=1
meas tran vb5 find v(b) at=5
print va1  $ => 3,1588 V ±0,05 %
print vb5  $ => 4,9661 V ±0,05 %
print length(time)
.endc
.end
```

Coincide con la solución exacta en las cinco cifras, con unos 520 instantes (el paso máximo de 10 ms limita a unos 500). Sin ese límite (`.tran 1m 5 0 0.5 uic`), ngspice 47 cubre los 5 s con 37 instantes, con Gear o con el trapecio, pero el valor en 1 s se queda un 0,4 % por debajo con Gear y un 1,3 % con el trapecio: su control de error es generoso, y un `tmax` razonable es la forma de pedirle precisión.

## Con el ordenador: ¿es rígido mi problema?

Robertson propuso en 1966 un modelo de tres reacciones químicas que se ha convertido en la prueba clásica de los integradores rígidos: un reactivo A que se convierte despacio en B (k1 = 0,04), y B, que reacciona muy deprisa consigo mismo (k2 = 3·10⁷) y con C (k3 = 10⁴):

```text
y1′ = −0,04·y1 + 10⁴·y2·y3
y2′ =  0,04·y1 − 10⁴·y2·y3 − 3·10⁷·y2²
y3′ =  3·10⁷·y2²
```

con las concentraciones (1, 0, 0) al principio.

![Gráfica de las tres concentraciones de Robertson frente al tiempo en escala logarítmica, de 10⁻⁶ a 10⁵, con Euler implícito y un paso que crece un 2 % en cada paso. La de A, y1, en azul, se queda en 1 hasta t ≈ 0,1, cruza 0,5 hacia t ≈ 300 y baja a casi 0 en 10⁵. La de C, y3, en negro, hace lo contrario: sale de 0 hacia t ≈ 1, cruza a y1 en 0,5 y llega a casi 1. La de B, y2, en amarillo, multiplicada por 10⁴ para que se vea, sube muy deprisa entre 10⁻⁴ y 10⁻³ hasta un máximo de 3,6·10⁻⁵ hacia t ≈ 0,003, se mantiene hasta t ≈ 1 y luego baja despacio.](figures/16-ode-robertson.svg "Robertson: B se forma en milisegundos y se mantiene escasísima mientras A se convierte en C durante 10⁵ unidades de tiempo")

La suma de las tres derivadas es cero: y1 + y2 + y3 = 1 siempre (se conserva la masa). Como el sistema no es lineal, mandan los autovalores del jacobiano en cada punto, y el diagnóstico es calcularlos sobre la marcha. Uno es siempre 0 (las filas del jacobiano suman cero) y los otros dos son las raíces de λ² − traza·λ + M, con M la suma de los menores principales de 2×2. Con 3,307/|λ_rápido| se predice el paso de Dormand-Prince:

```python
K1, K2, K3 = 0.04, 3e7, 1e4


def robertson(t, y):
    a, b, c = y
    return (-K1 * a + K3 * b * c, K1 * a - K2 * b * b - K3 * b * c, K2 * b * b)


def jacobiano_robertson(t, y):
    a, b, c = y
    return [[-K1, K3 * c, K3 * b], [K1, -2 * K2 * b - K3 * c, -K3 * b], [0.0, 2 * K2 * b, 0.0]]


def autovalores_no_nulos(j):
    traza = j[0][0] + j[1][1] + j[2][2]
    menores = sum(j[p][p] * j[q][q] - j[p][q] * j[q][p] for p, q in ((0, 1), (0, 2), (1, 2)))
    raiz = math.sqrt(max(traza * traza / 4 - menores, 0.0))
    return traza / 2 + raiz, traza / 2 - raiz


puntos, evaluaciones = dormand_prince(robertson, 0.0, (1.0, 0.0, 0.0), 40.0, 1e-6, 1e-10)
print(len(puntos) - 1, evaluaciones, round(puntos[-1][1][0], 6))  # => 34562 214327 0.715827
for t_mira in (0.01, 1.0, 10.0):
    k = next(i for i, (t, _) in enumerate(puntos) if t > t_mira) - 1
    rapido = autovalores_no_nulos(jacobiano_robertson(0, puntos[k][1]))[1]
    print(t_mira, round(rapido), f"{3.307 / -rapido:.2e}", f"{puntos[k + 1][0] - puntos[k][0]:.2e}")
```

```text
0.01 -2190 1.51e-03 1.76e-03
1.0 -2180 1.52e-03 1.38e-03
10.0 -2560 1.29e-03 1.27e-03
```

El autovalor rápido vale unos −2000 en todo el tramo, y el paso de Dormand-Prince ronda el que predice la estabilidad: 34.562 pasos y 214.327 evaluaciones hasta t = 40, donde y1 = 0,715827 (el valor de referencia). El autovalor lento vale unas décimas, y la química interesante dura hasta t = 10⁵: ahí un método explícito necesitaría unos 500 millones de evaluaciones.

Euler implícito con Newton, en cambio, puede alargar el paso según la solución se calma. Con un paso que crece un 5 % en cada paso, desde 1 µs (el paso adaptativo de verdad es para el capítulo 19), llega a t = 10⁵ en unos cientos de pasos:

```python
t, y, h, pasos, newton, deriva = 0.0, (1.0, 0.0, 0.0), 1e-6, 0, 0, 0.0
for t_fin in (40.0, 1e5):
    while t < t_fin:
        paso = min(h, t_fin - t)
        y, iteraciones = euler_implicito(robertson, jacobiano_robertson, t, y, paso)
        t, h, pasos, newton = t + paso, h * 1.05, pasos + 1, newton + iteraciones
        deriva = max(deriva, abs(sum(y) - 1))
    print(t_fin, pasos, newton, [f"{v:.4g}" for v in y])
print(deriva < 1e-14)  # => True
```

```text
40.0 298 975 ['0.7177', '9.258e-06', '0.2823']
100000.0 458 1575 ['0.01851', '7.541e-08', '0.9815']
```

298 pasos hasta t = 40, con 975 evaluaciones de f y otros tantos jacobianos: doscientas veces menos que Dormand-Prince. El precio es la precisión: con orden 1 y un paso que crece sin mirar el error, y1(40) sale 0,7177 en lugar de 0,7158, y y1(10⁵), 0,0185 en lugar de 0,01787 (el de una solución de referencia muy precisa). La conservación no falla: los métodos de Runge-Kutta y los multipaso lineales conservan exactamente los **invariantes lineales**, porque cada paso suma combinaciones de valores de f, cuyas componentes suman cero.

!!! nota "Lo mismo con scipy"
    `solve_ivp` tiene tres integradores para problemas rígidos: `Radau` (un Runge-Kutta implícito de orden 5), `BDF` (los de Gear, de orden 1 a 5, con paso variable) y `LSODA`, que empieza con un método para problemas no rígidos (Adams) y cambia a BDF cuando detecta rigidez. Con Robertson hasta t = 40 y las tolerancias de antes, frente a `RK45` (`nfev`, `njev` y `nlu` son las evaluaciones de f, de jacobianos y las factorizaciones LU que cuenta scipy):

    ```py
    from scipy.integrate import solve_ivp

    for metodo in ("RK45", "Radau", "BDF", "LSODA"):
        s = solve_ivp(robertson, (0, 40), [1, 0, 0], method=metodo, rtol=1e-6, atol=1e-10)
        print(f"{metodo:6}", s.nfev, s.njev, s.nlu, len(s.t) - 1, round(s.y[0, -1], 6))
    ```

    ```text
    RK45   242066 0 0 34537 0.715827
    Radau  647 18 100 78 0.715827
    BDF    366 4 33 144 0.715828
    LSODA  414 28 28 200 0.715827
    ```

    `RK45` hace prácticamente lo mismo que el Dormand-Prince de este capítulo (34.537 pasos frente a 34.562); los tres implícitos llegan al mismo resultado con unos cientos de evaluaciones.

## Resumen

- Un problema es **rígido** cuando la **estabilidad**, no la precisión, limita el paso de un método explícito. Suele tener modos muy rápidos y estables junto a otros lentos: en el filtro, τ = 1 s y 100 µs.
- La **función de estabilidad** R(z), con z = h·λ, dice por cuánto multiplica el método la ecuación de prueba y′ = λ·y. La **región de estabilidad** son los z con |R(z)| ≤ 1; h·λ tiene que caer dentro para todos los autovalores.
- La región de cualquier método explícito es **acotada** (R es un polinomio): Dormand-Prince llega a −3,31 en el eje real, y eso fija su paso en el filtro (330 µs) aunque el modo rápido valga cero.
- **A-estable**: estable en todo el semiplano izquierdo (Euler implícito, trapecio, BDF2). **L-estable**: además R(z) → 0 cuando z → −∞, de modo que los modos rápidos mueren en un paso. El trapecio no lo es (R → −1) y da *ringing*.
- **BDF2**, y_(n+1) − (4/3)·y_n + (1/3)·y_(n−1) = (2/3)·h·f_(n+1), es de orden 2 y amortigua como Euler implícito. Por la **segunda barrera de Dahlquist**, ningún multipaso lineal A-estable pasa de orden 2; BDF3–6 (Gear) son A(α)-estables.
- Con **f** no lineal, cada paso es un sistema que se resuelve con **Newton** con J = I − h·J_f, desde el punto anterior; **Newton simplificado** reutiliza el jacobiano. En un salto brusco (Van der Pol con μ = 1000), Newton falla con pasos fijos y hace falta paso variable.
- SPICE usa el **trapecio** con paso variable; `.options method=gear maxord=…` cambia a BDF. Los autovalores del jacobiano a lo largo de la solución diagnostican la rigidez y predicen el paso de un método explícito.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un amigo simula un circuito con un oscilador de cristal de 32 kHz (poco amortiguado) y un condensador de alimentación que tarda 1 s en cargarse, y dice que como es rígido usará BDF de orden 5. ¿Es buena idea?</summary>

No del todo. El oscilador no es un modo rápido que se apaga, sino una solución que dura: hace falta un paso corto frente a su periodo (31 µs) con cualquier método, y la «rigidez» solo ayuda con el condensador. Además, sus autovalores, −α ± i·ω con α muy pequeño, están casi sobre el eje imaginario, en la cuña que BDF3–6 no cubren: con un paso grande la oscilación puede crecer, y con uno pequeño BDF5 la amortigua cuando no debería. Para un modo poco amortiguado conviene un método A-estable que no amortigüe: el trapecio (por eso es el de SPICE) o BDF2 con un paso corto frente al periodo.
</details>

<details class="ej" markdown="1">
<summary>2. Mide cuántas evaluaciones de f necesita el Dormand-Prince del capítulo en Van der Pol con μ = 1000 entre t = 0 y t = 10, y compáralo con el autovalor rápido del jacobiano en x = 2, v = 0.</summary>

En la rama lenta, x ≈ 2 y v ≈ −x/(μ·(x² − 1)) es casi cero. El jacobiano queda [[0, 1], [−1, −3000]], con autovalores cerca de −1/3000 y −3000. El paso de estabilidad de Dormand-Prince es 3,307/3000 ≈ 1,1·10⁻³, unas 900 por unidad de tiempo y 5400 evaluaciones:

```python
puntos, evaluaciones = dormand_prince(van_der_pol, 0.0, (2.0, 0.0), 10.0, 1e-6, 1e-6)
j = jacobiano_vdp(0, (2.0, 0.0))
traza, det = j[0][0] + j[1][1], j[0][0] * j[1][1] - j[0][1] * j[1][0]
rapido = traza / 2 - math.sqrt(traza * traza / 4 - det)
print(len(puntos) - 1, evaluaciones, round(rapido), round(10 * 6 * -rapido / 3.307))  # => 9034 55579 -3000 54430
```

55.579 evaluaciones en 10 unidades de tiempo, casi exactamente las 54.400 que predice la estabilidad. Un periodo entero del ciclo dura unas 1614 unidades: harían falta del orden de nueve millones de evaluaciones, frente a las 2466 de Euler implícito para llegar al pliegue.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: un simulador de circuitos usa el trapecio con paso fijo h. Un condensador de desacoplo de 100 nF con su ESR de 50 mΩ forma con la fuente un modo con τ = 5 ns. ¿Con qué factor se multiplica ese modo en cada paso si h = 1 µs? ¿Y con Euler implícito y con BDF2? ¿Cuántos pasos tarda en bajar a la milésima parte con cada uno?</summary>

z = h·λ = 10⁻⁶·(−1/5·10⁻⁹) = −200. Para el trapecio, R = (1 − 100)/(1 + 100) ≈ −0,980; para Euler implícito, 1/201 ≈ 0,005. Para BDF2, el factor de un modo es la mayor raíz (en módulo) de (3/2 − z)·ρ² − 2ρ + 1/2 = 0:

```python
import cmath

z = 1e-6 * (-1 / 5e-9)
r_trap, r_euler = (1 + z / 2) / (1 - z / 2), 1 / (1 - z)
a, b, c = 1.5 - z, -2.0, 0.5
raices = [(-b + s * cmath.sqrt(b * b - 4 * a * c)) / (2 * a) for s in (1, -1)]
r_bdf2 = max(abs(r) for r in raices)
print(round(r_trap, 4), round(r_euler, 4), round(r_bdf2, 4))  # => -0.9802 0.005 0.0498
print([math.ceil(math.log(1e-3) / math.log(abs(r))) for r in (r_trap, r_euler, r_bdf2)])  # => [346, 2, 3]
```

Con el trapecio, el modo de 5 ns tarda 346 pasos (346 µs) en bajar a la milésima, cambiando de signo en cada uno: un zigzag en la corriente del condensador durante un tercio de milisegundo, donde físicamente se apaga en 35 ns. Euler implícito lo mata en 2 pasos y BDF2 en 3. Es el *ringing* que ngspice combate con `XMU` o con `method=gear`.
</details>
