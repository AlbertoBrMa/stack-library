# Problemas de contorno

Todos los problemas de la parte I a la IV empezaban igual: se conoce el estado en un instante y se pregunta por el futuro. La aleta del capítulo 20, en régimen estacionario, no encaja en ese molde. Su ecuación, θ″ = m²·θ, es una EDO de segundo orden en x, pero lo que se sabe no está en un mismo punto: la temperatura de la **base** y lo que pasa en la **punta**, al otro extremo. Para empezar a integrar desde la base haría falta la pendiente θ′(0), que es justo el calor que entra, la incógnita del problema. Es un **problema de contorno**, y aparece cada vez que la variable independiente es una posición: una viga apoyada en sus dos extremos, una pared entre dos ambientes, el potencial entre dos electrodos.

Este capítulo resuelve problemas de contorno de dos maneras. El **método de disparo** los convierte en problemas de valor inicial: se adivina lo que falta en un extremo, se integra con RK4 y se corrige con la secante o con Newton hasta acertar en el otro. Las **diferencias finitas** los convierten en un sistema de ecuaciones, tridiagonal como los del capítulo 21. Después vienen los **problemas de valores propios**, en los que la ecuación solo tiene solución para ciertos valores de un parámetro: los modos de una cuerda, los niveles de energía de un electrón en un pozo cuántico y la carga a la que pandea una columna, que calcularás al final para una barra con un rebaje.

## Condiciones en los dos extremos

La diferencia no es solo práctica. El teorema de Picard (capítulo 2) garantiza que un problema de valor inicial con un lado derecho lipschitziano tiene una y solo una solución; para un problema de contorno no hay garantía parecida, ni con la ecuación más sencilla. Mira u″ + u = 0 con u(0) = 0. Sus soluciones con esa condición son u = A·sin(x), para cualquier A. Ahora pide algo en el otro extremo:

- u(π/2) = 1: sale A = 1, una sola solución.
- u(π) = 1: sin(π) = 0, así que ninguna A sirve. **No hay solución**.
- u(π) = 0: todas las A sirven. **Hay infinitas**.

```python
import math

for extremo, valor in ((math.pi / 2, 1.0), (math.pi, 1.0), (math.pi, 0.0)):
    seno = math.sin(extremo)
    if abs(seno) > 1e-12:
        print(f"u({extremo:.4f}) = {valor}: A = {valor / seno:.4f}, una solución")
    else:
        print(f"u({extremo:.4f}) = {valor}:", "infinitas soluciones" if valor == 0 else "ninguna solución")
```

```text
u(1.5708) = 1.0: A = 1.0000, una solución
u(3.1416) = 1.0: ninguna solución
u(3.1416) = 0.0: infinitas soluciones
```

Es lo que pasaba en la separación de variables del capítulo 20, donde X″ = −λ·X con X(0) = X(L) = 0 solo tenía soluciones no nulas para ciertos λ. Cuando el problema homogéneo (con todo a cero) tiene soluciones no nulas, el problema con datos puede no tener ninguna o tener infinitas; cuando no las tiene, la solución existe y es única. Es la **alternativa de Fredholm**, la versión para ecuaciones diferenciales de lo que pasa con un sistema lineal A·**x** = **b** cuando A es singular (capítulo 11 de *Álgebra lineal*). Las ecuaciones de la ingeniería suelen estar del lado bueno, y las del lado malo son las interesantes: los modos y las inestabilidades del final del capítulo.

## El método de disparo

La aleta de referencia del capítulo 20 (aluminio 6063, 100 mm, sección de 20 × 2 mm), con la base a 60 K sobre el aire y ahora sin suponer la punta aislada: la punta pierde calor por convección como los lados, −k·θ′(L) = h·θ(L), con h = 10 W/(m²·K). Si conocieras la pendiente en la base, s = θ′(0), sería un problema de valor inicial: integrar θ″ = m²·θ desde θ(0) = 60 y θ′(0) = s. El **disparo** trata s como un ángulo de tiro: probar uno, ver dónde cae la «bala» en la punta y corregir. Lo que mide el fallo es el **residuo** de la condición de la punta, g(s) = k·θ′(L) + h·θ(L), que tiene que valer cero.

```python
K_AL = 209.0                                  # W/(m·K)
L = 0.100                                     # m
AREA, PERIMETRO = 20e-3 * 2e-3, 2 * (20e-3 + 2e-3)
H = 10.0                                      # W/(m²·K)
M = math.sqrt(H * PERIMETRO / (K_AL * AREA))  # 1/m, el del capítulo 20
TH_B = 60.0                                   # K de la base sobre el aire


def rk4(f, x0, y0, h, pasos):
    """RK4 de paso fijo para un sistema; devuelve el estado final (capítulo 5)."""
    x, y = x0, list(y0)
    for _ in range(pasos):
        k1 = f(x, y)
        k2 = f(x + h / 2, [a + h / 2 * b for a, b in zip(y, k1)])
        k3 = f(x + h / 2, [a + h / 2 * b for a, b in zip(y, k2)])
        k4 = f(x + h, [a + h * b for a, b in zip(y, k3)])
        y = [a + h / 6 * (b1 + 2 * b2 + 2 * b3 + b4) for a, b1, b2, b3, b4 in zip(y, k1, k2, k3, k4)]
        x += h
    return y


def aleta(x, y):
    return [y[1], M**2 * y[0]]


def residuo_punta(s, pasos=100):
    theta, pendiente = rk4(aleta, 0.0, [TH_B, s], L / pasos, pasos)
    return K_AL * pendiente + H * theta


for s in (0.0, -100.0, -300.0):
    print(s, round(residuo_punta(s), 2))
```

```text
0.0 72708.69
-100.0 45954.19
-300.0 -7554.82
```

Con pendiente cero en la base, la aleta se calienta hacia la punta (θ″ = m²θ > 0 y θ′ arranca en cero) y el residuo es muy positivo; con −300 K/m, el residuo cambia de signo: la solución está entre −100 y −300. Una bisección la encontraría, pero hay algo mejor. La ecuación es **lineal**, así que la solución con pendiente s es una combinación lineal de dos soluciones fijas, y el residuo g(s) es una función **lineal** de s: una recta. La secante, que traza la recta por dos disparos y toma su corte con el cero, acierta a la primera:

```python
s0, s1 = 0.0, -100.0
g0, g1 = residuo_punta(s0), residuo_punta(s1)
s2 = s1 - g1 * (s1 - s0) / (g1 - g0)
print(round(s2, 4), abs(residuo_punta(s2)) < 1e-9)  # => -271.7624 True
```

Tres integraciones en total. La solución exacta tiene forma cerrada (la del capítulo 20 con la convección en la punta), y el disparo coincide con ella en las cifras que permite RK4 con 100 pasos; el calor que entra por la base, −k·A·θ′(0), es 2,27 W, frente a los 2,26 W con la punta aislada del capítulo 20: la punta, con 40 mm² de área, aporta poco.

```python
bi = H / (M * K_AL)                           # la convección de la punta, sin dimensiones
exacta = -TH_B * M * (math.sinh(M * L) + bi * math.cosh(M * L)) / (math.cosh(M * L) + bi * math.sinh(M * L))
print(f"{abs(s2 - exacta):.1e}", round(-K_AL * AREA * s2, 3), "W")  # => 4.4e-09 2.272 W
```

![Gráfica de la temperatura de la aleta sobre el aire, de 0 a 80 K, frente a la posición, de 0 a 100 mm. Las tres curvas salen de la base a 60 K con pendientes distintas. La gris de trazos, con pendiente cero, sube hasta unos 76 K en la punta. La amarilla de trazos, con −100 K/m, baja un poco al principio y luego sube hasta unos 66 K. La azul continua, con la pendiente que da la secante, −271,8 K/m, baja hasta unos 47 K en la punta, donde llega casi plana, con la pendiente justa que pide la convección. Una nota indica que el residuo es lineal en s y la secante acierta a la primera.](figures/23-ode-shooting.svg "El método de disparo en la aleta: dos tiros de prueba y la secante, que con una ecuación lineal acierta a la primera")

## Disparo no lineal: la aleta que radia

El coeficiente h = 10 W/(m²·K) junta la convección (unos 5) con la radiación linealizada a 50 °C, como hacía el capítulo 19 de *Diseño de placas*. A 85 °C en la base, la radiación es mayor que esa linealización, y la cuenta honrada usa la ley de Stefan-Boltzmann tal cual: cada metro cuadrado de superficie a temperatura absoluta T radia ε·σ·(T⁴ − T_a⁴). Para una aleta anodizada en negro, ε es del orden de 0,9 (una hipótesis; el aluminio desnudo y brillante tiene una emisividad diez veces menor y apenas radia). La ecuación de la aleta deja de ser lineal:

```text
θ″ = [h_c·P·θ + ε·σ·P·((θ + T_a)⁴ − T_a⁴)] / (k·A)
```

El disparo funciona igual, pero el residuo ya no es una recta y la secante necesita varias vueltas:

```python
SIGMA = 5.670374419e-8                        # W/(m²·K⁴)
EPS, H_CONV, T_AIRE = 0.9, 5.0, 298.15        # emisividad, convección (W/(m²·K)), 25 °C en K


def radia(theta):
    """Calor por metro cuadrado que se lleva el aire, con la radiación sin linealizar."""
    return H_CONV * theta + EPS * SIGMA * ((theta + T_AIRE) ** 4 - T_AIRE**4)


def aleta_radia(x, y):
    return [y[1], PERIMETRO * radia(y[0]) / (K_AL * AREA)]


def residuo_radia(s, pasos=100):
    theta, pendiente = rk4(aleta_radia, 0.0, [TH_B, s], L / pasos, pasos)
    return K_AL * pendiente + radia(theta)


def secante(g, s0, s1, tol=1e-10, max_iter=50):
    g0, g1 = g(s0), g(s1)
    for vuelta in range(1, max_iter + 1):
        s0, s1 = s1, s1 - g1 * (s1 - s0) / (g1 - g0)
        g0, g1 = g1, g(s1)
        if abs(s1 - s0) < tol:
            return s1, vuelta
    raise ArithmeticError("la secante no converge")


s_rad, vueltas = secante(residuo_radia, 0.0, -100.0)
punta = rk4(aleta_radia, 0.0, [TH_B, s_rad], L / 100, 100)[0]
print(vueltas, round(s_rad, 2), round(-K_AL * AREA * s_rad, 3), "W;", round(punta, 2), "K en la punta")  # => 5 -316.13 2.643 W; 44.96 K en la punta
```

Cinco vueltas de la secante (convergencia superlineal, como en el capítulo 8 de *Cálculo*), y un resultado que cambia la cuenta: la aleta saca 2,64 W en lugar de 2,27, un 16 % más. A 85 °C, la radiación de una superficie negra ya no es una corrección pequeña, y linealizarla a 50 °C la subestima. Por eso se anodizan en negro los disipadores que trabajan calientes en aire quieto; con ventilador, la radiación pasa a ser una fracción pequeña.

!!! nota "Cuándo el disparo falla"
    El disparo hereda los problemas de los problemas de valor inicial. Si la ecuación tiene soluciones que crecen deprisa, como e^(m·x) en la aleta, un error minúsculo en s se amplifica por e^(m·L) al llegar al otro extremo. En la aleta de aluminio, m·L ≈ 0,73 y no pasa nada. En una lámina de cobre de 35 µm de 200 mm de largo (la del capítulo 19 de *Diseño de placas*, con λ = 1/m ≈ 26 mm), m·L ≈ 7,7 y la amplificación es de unas 1000 veces: se pierden tres cifras de las dieciséis. Con m·L = 40 se perderían todas. La solución es el **disparo múltiple** (partir el intervalo en tramos, disparar en cada uno y exigir que empalmen) o, más sencillo, las diferencias finitas, que resuelven el problema de una vez sin integrar hacia ningún lado.

## Diferencias finitas para el contorno

La otra forma de atacar el problema es la del capítulo 21: nodos x_i = i·Δx, i = 0…N, la segunda derivada por la diferencia centrada, y una ecuación por nodo. Para la aleta con convección en la punta, el nodo 0 es la base (θ₀ = 60, conocido), los nodos 1 a N − 1 cumplen

```text
θ_{i−1} − (2 + m²·Δx²)·θ_i + θ_{i+1} = 0
```

y la punta, la condición de convección con el nodo fantasma del capítulo 21: la derivada centrada en la punta, (θ_{N+1} − θ_{N−1})/(2Δx), tiene que valer −(h/k)·θ_N, lo que da θ_{N+1} = θ_{N−1} − 2Δx·(h/k)·θ_N, y sustituido en la ecuación del nodo N queda una fila más de la matriz tridiagonal. El algoritmo de Thomas del capítulo 21 la resuelve:

```python
def thomas(abajo, diagonal, arriba, d):
    """Sistema tridiagonal (capítulo 21); abajo[0] y arriba[-1] no se usan."""
    n = len(d)
    c, e = [0.0] * n, [0.0] * n
    for i in range(n):
        pivote = diagonal[i] - (abajo[i] * c[i - 1] if i else 0.0)
        c[i] = arriba[i] / pivote if i < n - 1 else 0.0
        e[i] = (d[i] - (abajo[i] * e[i - 1] if i else 0.0)) / pivote
    x = [0.0] * n
    x[-1] = e[-1]
    for i in range(n - 2, -1, -1):
        x[i] = e[i] - c[i] * x[i + 1]
    return x


def aleta_diferencias(n):
    """Temperaturas de los nodos 1…n (la punta es el n) de la aleta con convección en la punta."""
    dx = L / n
    diag = [-(2 + (M * dx) ** 2)] * n
    diag[-1] -= 2 * dx * H / K_AL             # la convección de la punta, por el nodo fantasma
    abajo = [1.0] * (n - 1) + [2.0]           # la punta ve dos veces a su vecino
    d = [-TH_B] + [0.0] * (n - 1)             # la base, conocida, pasa al lado derecho
    return thomas(abajo, diag, [1.0] * n, d)


exacta_punta = TH_B / (math.cosh(M * L) + bi * math.sinh(M * L))
anterior = None
for n in (10, 20, 40, 80):
    error = aleta_diferencias(n)[-1] - exacta_punta
    print(n, f"{error:.3e}", "" if anterior is None else round(anterior / error, 2))
    anterior = error
```

```text
10 4.778e-03 
20 1.195e-03 4.0
40 2.988e-04 4.0
80 7.471e-05 4.0
```

Error ∝ Δx², segundo orden, con el nodo fantasma incluido (una condición de contorno discretizada con una diferencia hacia atrás, de primer orden, habría estropeado el orden de todo). Con 10 nodos, la punta sale con cinco milésimas de kelvin de error, sin iterar.

Para la aleta que radia, el sistema de ecuaciones es **no lineal**: cada nodo tiene la radiación con θ⁴. Se resuelve con Newton (capítulo 8 de *Cálculo*; en varias variables, capítulo 9 de *Sistemas eléctricos de potencia*): se linealiza alrededor de una estimación, se resuelve el sistema lineal y se repite. El jacobiano es tridiagonal (cada nodo solo depende de sus vecinos), y cada vuelta de Newton cuesta un Thomas. Es la versión con nodos de lo que hacía el capítulo 21 de *Electrónica analógica* con la red de un circuito no lineal:

```python
def aleta_radia_newton(n, tol=1e-10):
    dx = L / n
    coef = PERIMETRO * dx**2 / (K_AL * AREA)
    theta = [TH_B] * n                           # estimación inicial: toda la aleta como la base
    for vuelta in range(1, 30):
        vecinos = [(TH_B if i == 0 else theta[i - 1]) + (theta[i - 1] if i == n - 1 else theta[i + 1])
                   for i in range(n)]
        f = [vecinos[i] - 2 * theta[i] - coef * radia(theta[i]) for i in range(n)]
        f[-1] -= 2 * dx * radia(theta[-1]) / K_AL           # la punta también radia
        derivada = [H_CONV + 4 * EPS * SIGMA * (t + T_AIRE) ** 3 for t in theta]
        diag = [-2 - coef * derivada[i] for i in range(n)]
        diag[-1] -= 2 * dx * derivada[-1] / K_AL
        delta = thomas([1.0] * (n - 1) + [2.0], diag, [1.0] * n, [-v for v in f])
        theta = [t + d for t, d in zip(theta, delta)]
        if max(abs(d) for d in delta) < tol:
            return theta, vuelta
    raise ArithmeticError("Newton no converge")


theta, vueltas = aleta_radia_newton(80)
print(vueltas, round(theta[-1], 2))  # => 4 44.96
```

Cuatro vueltas de Newton (convergencia cuadrática) y la misma punta que el disparo, 44,96 K. Dos métodos independientes que coinciden.

## Problemas de valores propios

Volvamos al caso malo de la primera sección: u″ + λ·u = 0 con u(0) = u(L) = 0. Para casi todos los λ, la única solución es u = 0; para los **valores propios** λ_k = (kπ/L)², hay soluciones no nulas, los modos sin(kπx/L). Es un problema de contorno en el que, además de la función, hay que encontrar el parámetro. Aparece en los modos de la cuerda y de la aleta (capítulos 20 y 22), en los niveles de energía cuánticos y en las cargas de pandeo. Las dos técnicas de antes sirven, con una vuelta de tuerca.

**Disparo**: se fija u(0) = 0 y u′(0) = 1 (la escala no importa: si u es solución, también lo es 2u), se integra hasta L y se ajusta λ hasta que u(L) = 0. Ahora g(λ) = u(L; λ) tiene **infinitos** ceros, uno por modo, y se sabe cuál has encontrado contando los ceros de u en el interior: el modo k tiene k − 1. Es una propiedad general que viene en la sección siguiente, y convierte la búsqueda en algo seguro: si quieres el tercer modo, busca un λ con exactamente dos ceros interiores.

**Diferencias finitas**: la ecuación en los nodos se convierte en un problema de autovalores de una matriz, −(u_{i−1} − 2u_i + u_{i+1})/Δx² = λ·u_i, la matriz tridiagonal del capítulo 21 (dividida entre −α). Sus autovalores son los de aquel capítulo, (4/Δx²)·sin²(kπ/(2(N + 1))), y el error relativo de cada uno respecto al exacto crece con k:

```python
L_C = 1.0                                     # una cuerda de longitud 1
n = 49
dx = L_C / (n + 1)
print(" k   exacto     rejilla   error relativo")
for k in (1, 2, 5, 10, 25):
    exacto = (k * math.pi / L_C) ** 2
    rejilla = 4 / dx**2 * math.sin(k * math.pi / (2 * (n + 1))) ** 2
    print(f"{k:2} {exacto:9.2f} {rejilla:10.2f}   {(rejilla - exacto) / exacto:+.2e}")
```

```text
 k   exacto     rejilla   error relativo
 1      9.87       9.87   -3.29e-04
 2     39.48      39.43   -1.32e-03
 5    246.74     244.72   -8.20e-03
10    986.96     954.92   -3.25e-02
25   6168.50    5000.00   -1.89e-01
```

El error relativo es aproximadamente −(kπΔx)²/12: segundo orden en Δx, pero cuadrático en k. Con 49 nodos, los primeros cinco modos tienen menos del 1 % de error, y el modo 25 (con dos nodos por media onda) un 19 %. La regla práctica: una rejilla de N nodos solo da bien los primeros N/10 modos, más o menos. Los programas de elementos finitos que calculan modos de vibración tienen la misma limitación.

## Sturm-Liouville, la idea

Las ecuaciones de esta sección, la de la aleta, la cuerda, la columna y el pozo cuántico, son todas casos de una misma forma, la de un problema de **Sturm-Liouville**:

```text
−(p(x)·u′)′ + q(x)·u = λ·w(x)·u,      con condiciones de contorno en los dos extremos
```

con p > 0 (una rigidez o una conductividad), q (un término de pérdidas o un potencial) y w > 0 (un peso: una masa, una capacidad térmica). Jacques Charles François Sturm y Joseph Liouville estudiaron estas ecuaciones en la década de 1830, y lo que demostraron para el caso **regular** (intervalo finito, p, q y w continuas, p y w positivas, una condición de Dirichlet, Neumann o Robin en cada extremo) es la razón de que todo lo de esta parte funcione. No lo demuestro aquí; los resultados son:

- Los valores propios son **reales**, simples, y forman una sucesión creciente λ₁ < λ₂ < λ₃ < … que tiende a infinito.
- La función propia del k-ésimo valor propio tiene exactamente **k − 1 ceros** en el interior (el teorema de oscilación de Sturm, el que permite contar ceros en el disparo).
- Las funciones propias de valores propios distintos son **ortogonales** con el peso w: ∫ uⱼ·uₖ·w dx = 0. Es la propiedad que daba los coeficientes de las series del capítulo 20.
- Cualquier función razonable se puede escribir como una serie de funciones propias, que converge en media cuadrática.

Es el teorema espectral de las matrices simétricas (capítulo 17 de *Álgebra lineal*) para operadores diferenciales, y no por casualidad: la matriz de las diferencias finitas de un problema de Sturm-Liouville es simétrica (con el producto escalar pesado por w), y sus autovectores son la versión discreta de las funciones propias.

## El pozo cuántico

En un semiconductor, una capa muy fina de un material entre dos de otro puede atrapar a los electrones en una dirección: es un **pozo cuántico**, el corazón de los LED y los láseres de semiconductor modernos. El estado de un electrón con energía E en un potencial V(x) cumple la **ecuación de Schrödinger** independiente del tiempo,

```text
−(ħ²/(2m))·ψ″ + V(x)·ψ = E·ψ
```

que es un problema de Sturm-Liouville con p = ħ²/(2m), q = V y w = 1: los valores propios son las energías permitidas. El modelo de juguete: un pozo de 1 nm (de −0,5 a 0,5 nm), V = 0 dentro, una barrera de V₀ = 1 eV fuera y la masa del electrón libre (en un semiconductor real se usa una masa efectiva, más pequeña). Fuera, con E < V₀, la ecuación es ψ″ = κ²·ψ con κ = √(2m·(V₀ − E))/ħ, y la única solución que no explota es la que decae, ψ ∝ e^(−κ·|x|): la condición de contorno es ψ′/ψ = −κ en x = 0,5 nm.

El potencial es simétrico, así que los estados son pares (ψ′(0) = 0) o impares (ψ(0) = 0), y basta con disparar desde el centro hasta el borde. En nanómetros y electronvoltios, ħ²/(2m) vale 0,0381 eV·nm²:

```python
HBAR = 6.62607015e-34 / (2 * math.pi)         # J·s, exacta (h fija desde 2019)
M_E = 9.1093837139e-31                        # kg, CODATA 2022
Q_E = 1.602176634e-19                         # C, exacta
C_Q = HBAR**2 / (2 * M_E) / Q_E * 1e18        # ħ²/(2m) en eV·nm²
A_POZO, V0 = 0.5, 1.0                         # nm (medio ancho) y eV
print(round(C_Q, 5), "eV·nm²")  # => 0.0381 eV·nm²


def residuo_pozo(energia, par, pasos=200):
    """ψ′ + κψ en el borde del pozo, disparando desde el centro con un estado par o impar."""
    schrodinger = lambda x, y: [y[1], -energia / C_Q * y[0]]
    psi, dpsi = rk4(schrodinger, 0.0, [1.0, 0.0] if par else [0.0, 1.0], A_POZO / pasos, pasos)
    return dpsi + math.sqrt((V0 - energia) / C_Q) * psi


def biseccion(g, a, b, vueltas=60):
    ga = g(a)
    for _ in range(vueltas):
        c = (a + b) / 2
        a, b, ga = (c, b, g(c)) if (g(c) > 0) == (ga > 0) else (a, c, ga)
    return (a + b) / 2


niveles = []
for par in (True, False):
    malla = [k / 1000 for k in range(1, 1000)]
    valores = [residuo_pozo(e, par) for e in malla]
    for e0, e1, g0, g1 in zip(malla, malla[1:], valores, valores[1:]):
        if (g0 > 0) != (g1 > 0):
            niveles.append(biseccion(lambda e: residuo_pozo(e, par), e0, e1))
print([round(e, 4) for e in niveles])  # => [0.1908, 0.7028]
```

Dos estados ligados, recorriendo las energías de milésima en milésima de electronvoltio y afinando cada cambio de signo con bisección: el fundamental, par, a 0,191 eV, y uno impar a 0,703 eV.

Hay una forma cerrada para comprobarlo. Dentro del pozo, el estado par es cos(k·x) con k = √(E/(ħ²/2m)), y la condición del borde, ψ′/ψ = −κ, da k·tan(k·a) = κ; el impar, sin(k·x), da −k·cot(k·a) = κ. Son ecuaciones trascendentes, que se resuelven con la misma bisección:

```python
def par_exacta(e):
    k, kappa = math.sqrt(e / C_Q), math.sqrt((V0 - e) / C_Q)
    return k * math.tan(k * A_POZO) - kappa


def impar_exacta(e):
    k, kappa = math.sqrt(e / C_Q), math.sqrt((V0 - e) / C_Q)
    return -k / math.tan(k * A_POZO) - kappa


exactas = [biseccion(par_exacta, 0.01, 0.5), biseccion(impar_exacta, 0.4, 0.99)]
print(max(abs(a - b) for a, b in zip(niveles, exactas)) < 1e-9)  # => True
print(round(C_Q * (math.pi / (2 * A_POZO)) ** 2, 3), "eV con una barrera infinita")  # => 0.376 eV con una barrera infinita
```

El disparo coincide con la ecuación trascendente en nueve cifras. La última línea es la energía del estado fundamental si la barrera fuera infinita (ψ = 0 en el borde, el problema de la cuerda): 0,376 eV, casi el doble de 0,191. Con una barrera finita, la función de onda se cuela en ella (el **efecto túnel**: ψ decae como e^(−κx), pero no es cero), el electrón «tiene más sitio» y su energía baja. Por eso el color de un LED de pozo cuántico depende del grosor del pozo y de la altura de las barreras.

![Gráfica del pozo cuántico, con la posición de −1 a 1 nm en horizontal y la energía de 0 a 1,2 eV en vertical. El potencial, en negro, vale 0 entre −0,5 y 0,5 nm y 1 eV fuera, con paredes verticales. Dos líneas horizontales de trazos marcan los niveles de energía, 0,191 eV y 0,703 eV. Sobre cada una, la función de onda dibujada a escala arbitraria: el estado fundamental, en azul, es una campana par, un coseno dentro del pozo que se prolonga fuera con colas que decaen; el primer excitado, en amarillo, es impar, con un cero en el centro, un lóbulo positivo a la derecha y uno negativo a la izquierda, también con colas que entran en la barrera, más largas que las del fundamental porque está más cerca del borde.](figures/23-ode-quantum-well.svg "El pozo cuántico de 1 nm y 1 eV: dos estados ligados, con las colas que se cuelan en la barrera")

## Con el ordenador: la columna que pandea

Una columna delgada, articulada en los dos extremos y cargada a compresión con una fuerza P, se mantiene recta mientras la carga es pequeña. A partir de una carga crítica, la posición recta deja de ser estable y la columna se dobla de golpe hacia un lado: **pandea**. Euler calculó esa carga en 1744. Con el desplazamiento lateral w(x), el momento flector es −P·w, y la ecuación de la elástica, E·I·w″ = momento (E, módulo de Young; I, momento de inercia de la sección), da

```text
E·I(x)·w″ + P·w = 0,      w(0) = w(L) = 0
```

Un problema de Sturm-Liouville con p = 1, q = 0, w = 1/(E·I) y λ = P: la columna solo puede estar doblada en equilibrio para ciertas cargas, y la más pequeña es la de pandeo. Con E·I constante, la ecuación es la de la cuerda, y la carga crítica es P = π²·E·I/L², la **fórmula de Euler**.

El caso: una varilla de aluminio 6063 de 6 mm de diámetro y 500 mm, con E = 68,9 GPa (el valor típico de la Aluminum Association, de la misma hoja que las propiedades del capítulo 20). Primero la uniforme, como comprobación; después, con el tercio central rebajado a 4 mm, que no tiene fórmula. El disparo integra w″ = −P·w/(E·I(x)) desde w(0) = 0, w′(0) = 1 y busca la P más pequeña con w(L) = 0. Para no mezclar las dos secciones dentro de un paso, cada paso de RK4 usa la rigidez del centro de su tramo, y el número de pasos es múltiplo de 3 para que los cambios de sección caigan entre pasos:

```python
E_AL = 68.9e9                                 # Pa, 6063-T5, valor típico
L_COL = 0.5                                   # m


def inercia(d):
    return math.pi * d**4 / 64                # m⁴, sección circular


EI_6, EI_4 = E_AL * inercia(6e-3), E_AL * inercia(4e-3)


def escalonada(x):
    return EI_4 if L_COL / 3 < x < 2 * L_COL / 3 else EI_6


def flecha_final(carga, rigidez, pasos=300):
    """w(L) disparando desde w(0) = 0, w′(0) = 1, con la rigidez del centro de cada paso."""
    h = L_COL / pasos
    y = [0.0, 1.0]
    for j in range(pasos):
        ei = rigidez((j + 0.5) * h)
        y = rk4(lambda x, v: [v[1], -carga / ei * v[0]], j * h, y, h, 1)
    return y[0]


euler = math.pi**2 * EI_6 / L_COL**2
uniforme = biseccion(lambda p: flecha_final(p, lambda x: EI_6), 100.0, 250.0)
rebajada = biseccion(lambda p: flecha_final(p, escalonada), 10.0, 170.0)
print(round(euler, 2), round(uniforme, 2), round(rebajada, 2))  # => 173.04 173.04 48.41
```

173 N para la varilla uniforme, la fórmula de Euler (unos 17,6 kg de peso encima). Con el tercio central rebajado a 4 mm, 48,4 N: una reducción del 72 %, aunque solo se ha tocado un tercio de la varilla. El rebaje está donde la columna se dobla más, y la rigidez va con la cuarta potencia del diámetro: el tramo de 4 mm tiene un 20 % de la del de 6. Toda de 4 mm daría 34 N: el rebaje central la deja mucho más cerca de esa que de la de 6 mm.

La misma carga, con diferencias finitas: la ecuación en los nodos es −(w_{i−1} − 2w_i + w_{i+1})/Δx² = P·w_i/(E·I_i), un problema de autovalores **generalizado**, A·**w** = P·D·**w**, con A la tridiagonal de siempre y D diagonal con 1/(E·I). La carga de pandeo es el autovalor más pequeño, y el método de la **potencia inversa** del capítulo 15 de *Álgebra lineal* lo encuentra: resolver A·**z** = D·**w** (un Thomas), normalizar y repetir; el cociente de Rayleigh da P en cada vuelta. En los nodos que caen justo en un cambio de sección, el peso es la media de 1/(E·I) a los dos lados:

```python
def pandeo_diferencias(n, rigidez, vueltas=200):
    dx = L_COL / n
    xs = [i * dx for i in range(1, n)]
    peso = [(1 / rigidez(x - 1e-12) + 1 / rigidez(x + 1e-12)) / 2 for x in xs]
    w = [math.sin(math.pi * x / L_COL) for x in xs]
    for _ in range(vueltas):
        z = thomas([-1 / dx**2] * (n - 1), [2 / dx**2] * (n - 1), [-1 / dx**2] * (n - 1),
                   [p * v for p, v in zip(peso, w)])
        norma = math.sqrt(sum(v * v for v in z))
        w = [v / norma for v in z]
    aw = [(2 * w[i] - (w[i - 1] if i else 0.0) - (w[i + 1] if i < n - 2 else 0.0)) / dx**2 for i in range(n - 1)]
    return sum(a * b for a, b in zip(w, aw)) / sum(p * v * v for p, v in zip(peso, w))


for n in (30, 60, 120):
    print(n, round(pandeo_diferencias(n, escalonada), 3))
```

```text
30 48.431
60 48.415
120 48.411
```

Las diferencias finitas se acercan a los 48,41 N del disparo con un error que se divide por cuatro con cada duplicación. Dos avisos de ingeniería: la carga de Euler es un límite superior (una columna algo torcida o una carga descentrada se doblan antes, y las normas de estructuras la reducen con coeficientes que no son de este libro), y las condiciones de contorno la cambian: con un extremo empotrado y el otro libre, la cuarta parte; con los dos empotrados, el cuádruple.

## Resumen

- Un problema de contorno da condiciones en los dos extremos. No hay teorema de Picard que lo proteja: puede no tener solución o tener infinitas, y eso pasa justo cuando el problema homogéneo tiene soluciones no nulas (la alternativa de Fredholm).
- El disparo convierte el problema en uno de valor inicial con una incógnita en el arranque, que se ajusta con la secante o con Newton. Con una ecuación lineal, el residuo es una recta y la secante acierta a la primera. Falla cuando hay soluciones que crecen deprisa; el remedio es el disparo múltiple o las diferencias finitas.
- Las diferencias finitas convierten el problema en un sistema tridiagonal (Thomas). Las condiciones de derivada se imponen con un nodo fantasma para no perder el segundo orden. Si la ecuación no es lineal, Newton con jacobiano tridiagonal.
- La aleta que radia de verdad saca un 16 % más de calor que con la radiación linealizada a 50 °C: los dos métodos dan 44,96 K en la punta.
- En un problema de valores propios hay que encontrar el parámetro. El disparo lo encuentra contando los ceros de la solución; las diferencias finitas, como autovalores de una matriz, con un error relativo ∝ (kΔx)²: solo los primeros modos son fiables.
- Sturm-Liouville unifica la aleta, la cuerda, el pozo cuántico y la columna: valores propios reales y crecientes, k − 1 ceros en la k-ésima función propia, ortogonalidad con un peso.
- El pozo de 1 nm y 1 eV tiene dos estados, a 0,191 y 0,703 eV; la barrera finita baja la energía respecto a la infinita. La varilla de 6 mm pandea a 173 N y, con el tercio central rebajado a 4 mm, a 48,4 N.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Tiene solución el problema u″ + 4u = 1 con u(0) = 0 y u(π) = 0? ¿Y con u(π/4) = 0 en lugar de u(π) = 0? Razónalo con la alternativa de Fredholm y compruébalo.</summary>

El problema homogéneo, u″ + 4u = 0 con u(0) = 0, tiene las soluciones A·sin(2x). En x = π, sin(2π) = 0: el homogéneo tiene soluciones no nulas con las condiciones u(0) = u(π) = 0, y estamos en el caso malo. La solución general de la ecuación completa es 1/4 + A·sin(2x) + B·cos(2x); u(0) = 0 da B = −1/4, y entonces u(π) = 1/4 − 1/4·cos(2π) = 0 para cualquier A. Hay **infinitas** soluciones. No es lo habitual: con otro término independiente, por ejemplo u″ + 4u = sin(2x), no habría ninguna (la fuerza tendría componente sobre el modo sin(2x), y entraría en resonancia).

Con u(π/4) = 0, sin(2·π/4) = 1 ≠ 0: el homogéneo solo tiene la solución nula y hay exactamente una. 1/4 − 1/4·cos(π/2) + A·sin(π/2) = 0 da A = −1/4:

```python
u = lambda x: 0.25 - 0.25 * math.cos(2 * x) - 0.25 * math.sin(2 * x)
h = 1e-4
residuo = max(abs((u(x + h) - 2 * u(x) + u(x - h)) / h**2 + 4 * u(x) - 1) for x in (0.1, 0.4, 0.7))
print(residuo < 1e-6, abs(u(0.0)) < 1e-15, abs(u(math.pi / 4)) < 1e-15)  # => True True True
```
</details>

<details class="ej" markdown="1">
<summary>2. Calcula con disparo y contando ceros el tercer valor propio de u″ + λu = 0 en [0, 1] con u(0) = u(1) = 0. Comprueba que tu solución tiene dos ceros interiores.</summary>

El tercer modo es el que tiene dos ceros en el interior. Se dispara con u(0) = 0, u′(0) = 1 y se busca, en un intervalo de λ donde la solución pasa de tener dos ceros interiores a tener tres, el valor con u(1) = 0:

```python
def disparo_cuerda(lam, pasos=400):
    """Ceros interiores y valor final de la solución con u(0) = 0, u′(0) = 1."""
    h, y, ceros = 1 / pasos, [0.0, 1.0], 0
    for j in range(pasos):
        nuevo = rk4(lambda x, v: [v[1], -lam * v[0]], j * h, y, h, 1)
        if j < pasos - 1 and (nuevo[0] > 0) != (y[0] > 0) and j > 0:
            ceros += 1
        y = nuevo
    return ceros, y[0]


lam3 = biseccion(lambda lam: disparo_cuerda(lam)[1], 80.0, 95.0)
print(round(lam3, 4), round(9 * math.pi**2, 4), disparo_cuerda(lam3 - 0.01)[0])  # => 88.8264 88.8264 2
```

λ₃ = 9π², con dos ceros interiores (en 1/3 y 2/3). En un problema sin fórmula, el recuento es lo que dice qué modo has encontrado y dónde buscar el siguiente.
</details>

<details class="ej" markdown="1">
<summary>3. Un separador de una placa es una varilla de aluminio de 3 mm de diámetro y 80 mm de largo, empotrada en la base y libre arriba, y soporta una carga axial. ¿A qué carga pandea? ¿Y si fuera de 160 mm?</summary>

Empotrada en un extremo y libre en el otro, la columna se dobla como un cuarto de onda (w(0) = 0, w′(L) = 0 en el extremo libre, que no tiene momento): es la mitad de una columna articulada del doble de largo, y la carga crítica es π²·E·I/(4·L²).

```python
for largo in (0.08, 0.16):
    print(round(math.pi**2 * E_AL * inercia(3e-3) / (4 * largo**2), 1), "N")
```

```text
105.6 N
26.4 N
```

Unos 106 N con 80 mm y la cuarta parte, 26 N, con el doble de largo: la carga crítica va con 1/L². Para un separador que solo aguanta una placa, sobra; para uno que recibe la presión de un conector al enchufarlo, conviene hacer la cuenta con margen, porque Euler es un límite superior.
</details>
