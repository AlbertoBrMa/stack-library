# La transformada de Laplace para resolver ecuaciones

En los capítulos 6 y 7 resolviste las ecuaciones lineales en tres tiempos: la homogénea con las raíces del polinomio característico, una particular con coeficientes indeterminados y, al final, dos constantes ajustadas a las condiciones iniciales. Funciona, pero cada pieza se hace aparte, y con entradas que se encienden y se apagan (un pulso, una rampa que se detiene, un escalón partido en dos) hay que repetir el ajuste en cada tramo. La transformada de Laplace hace las tres cosas de una vez: convierte la ecuación diferencial en una ecuación algebraica en la que las condiciones iniciales y las entradas a trozos entran solas.

El capítulo 7 de *Señales y control* presentó la transformada, su tabla, la regla de la derivada, las fracciones simples con el método de Heaviside y el arranque del motor; el 8, la función de transferencia. No se repite aquí. Este capítulo es el de las ecuaciones: vas a ver **con qué hipótesis** vale la regla de la derivada (y qué pasa cuando la señal salta), cómo entran unas condiciones iniciales cualesquiera en una ecuación de segundo orden, cómo se programan las fracciones simples **exactas** con `fractions`, también con polos repetidos, cómo se tratan las entradas que se encienden con u(t − a), los retardos y los impulsos, y cuándo Laplace no sirve. Al final usarás todo para mover el RLC sin que oscile, partiendo el escalón en dos.

## Por qué derivar es multiplicar por s, con sus hipótesis

La transformada de f es F(s) = ∫₀^∞ f(t)·e^(−st) dt. La regla de la derivada sale integrando por partes (capítulo 12 de *Cálculo*), como en el capítulo 7 de *Señales y control*:

```text
∫₀^∞ f′(t)·e^(−st) dt = [f(t)·e^(−st)]₀^∞ + s·∫₀^∞ f(t)·e^(−st) dt = s·F(s) − f(0)
```

La cuenta tiene tres hipótesis escondidas, y las tres importan:

1. **La integral de F(s) existe.** Basta que f sea de **orden exponencial**: |f(t)| ≤ M·e^(at) a partir de algún t, para unos M y a. Entonces la integral converge para Re s > a. Las soluciones de una ecuación lineal con coeficientes constantes siempre lo son (son sumas de t^k·e^(rt)); e^(t²), no: crece más que cualquier exponencial y no tiene transformada.
2. **El término de frontera en ∞ se anula.** Es la misma condición: con Re s > a, f(t)·e^(−st) → 0.
3. **f es continua.** La integración por partes necesita que f no salte. Si f tiene un salto J en t0 (pasa de f(t0⁻) a f(t0⁺) = f(t0⁻) + J), hay que partir la integral en t0, y cada trozo aporta su término de frontera. Sobra uno: **L{f′} = s·F(s) − f(0) − J·e^(−s·t0)**, con f′ la derivada ordinaria a cada lado del salto.

La tercera se comprueba con números. Una exponencial que se corta de golpe en t = 1, f(t) = e^(−t) hasta 1 y 0 después: salta J = −e^(−1). Su derivada es −e^(−t) hasta 1 y 0 después. Con una regla de Simpson que integra cada tramo por separado (un salto dentro de un tramo arruinaría su precisión):

```python
import cmath
import math
from fractions import Fraction


def laplace(f, s, a=0.0, b=40.0, n=20000):
    """∫ₐᵇ f(t)·e^(−st) dt por la regla de Simpson (n par)."""
    h = (b - a) / n
    total = f(a) * cmath.exp(-s * a) + f(b) * cmath.exp(-s * b)
    for k in range(1, n):
        t = a + k * h
        total += (4 if k % 2 else 2) * f(t) * cmath.exp(-s * t)
    return total * h / 3


def redondea(z, cifras=4):
    return complex(round(z.real, cifras), round(z.imag, cifras) + 0.0)


s = 1 + 2j
F_f = laplace(lambda t: math.exp(-t), s, 0.0, 1.0)        # después de t = 1, f vale 0
F_df = laplace(lambda t: -math.exp(-t), s, 0.0, 1.0)
salto = -math.exp(-1)
print(redondea(F_df), redondea(s * F_f - 1.0))  # => (-0.2948+0.2333j) (-0.2385+0.3564j)
print(redondea(s * F_f - 1.0 - salto * cmath.exp(-s)))  # => (-0.2948+0.2333j)
```

La regla sin corregir falla; con el término del salto, acierta en las cuatro cifras. En los circuitos esto no es una curiosidad: la tensión de un condensador y la corriente de una bobina no saltan nunca (harían falta corriente o tensión infinitas), y por eso se eligen como estado y sus valores iniciales entran sin sorpresas. Lo que sí salta son las **entradas**, y para ellas está la sección de u(t − a).

Aplicando la regla dos veces sale la de la segunda derivada, y en general la de orden n:

```text
L{y″} = s²·Y − s·y(0) − y′(0)
L{y⁽ⁿ⁾} = sⁿ·Y − sⁿ⁻¹·y(0) − sⁿ⁻²·y′(0) − … − y⁽ⁿ⁻¹⁾(0)
```

Todas las condiciones iniciales aparecen, cada una multiplicada por una potencia de s. Es la versión algebraica de lo que el capítulo 6 dedujo con Picard: una ecuación de orden n necesita n datos.

## Condiciones iniciales cualesquiera

Con la regla de la segunda derivada, la ecuación a2·y″ + a1·y′ + a0·y = u(t) se transforma en

```text
(a2·s² + a1·s + a0)·Y(s) = U(s) + a2·(s·y0 + dy0) + a1·y0
```

y despejar es dividir:

```text
Y(s) = U(s)/p(s)  +  (a2·(s·y0 + dy0) + a1·y0)/p(s)
       ────────      ─────────────────────────────
       respuesta     respuesta a las condiciones
       a la entrada  iniciales, sin entrada
```

Las dos partes tienen el mismo denominador, p(s), el polinomio característico del capítulo 6: los mismos polos y, por tanto, los mismos modos. La primera es la que da la función de transferencia, U(s)·H(s) con todo a cero (capítulo 8 de *Señales y control*); la segunda es la respuesta libre del capítulo 6. Se llaman **respuesta de estado cero** y **respuesta de entrada cero**, y la solución es su suma por linealidad.

Un caso con números: el RLC crítico (200 Ω) con el condensador **precargado a 3 V** y sin corriente, al que se aplica un escalón de 1 V. Con v0 = 3 y v0′ = i(0)/C = 0, multiplicando todo por 1/(LC) = 10⁸:

```text
V(s) = (10⁸/s + 3·s + 3·2·10⁴) / (s + 10⁴)²  =  (3·s² + 6·10⁴·s + 10⁸) / (s·(s + 10⁴)²)
```

Hay un polo simple en 0 (el escalón) y uno **doble** en −10⁴ (el RLC crítico). El método de Heaviside del capítulo 7 de *Señales y control*, r = N(p)/D′(p), no sirve para el polo doble: D′ se anula en él. Hace falta la regla general.

## Fracciones simples exactas

**Teorema (descomposición en fracciones simples).** Si N/D es un cociente de polinomios con grado de N menor que el de D, y D = c·(s − p₁)^m₁·…·(s − p_k)^m_k, entonces existen números únicos c_(p,j) tales que

```text
N(s)/D(s) = Σ_p Σ_(j=1..m_p) c_(p,j) / (s − p)^j
```

La demostración (por inducción sobre el grado de D) es de álgebra y no la necesitas; lo útil es cómo se calculan los coeficientes. Multiplicando por (s − p)^m, todos los términos de los otros polos quedan multiplicados por (s − p)^m y se anulan en s = p, y los del propio p dan un polinomio en (s − p):

```text
g(s) = (s − p)^m·N(s)/D(s) = c_(p,m) + c_(p,m−1)·(s − p) + … + c_(p,1)·(s − p)^(m−1) + (términos que se anulan en p)
```

Es un desarrollo de Taylor alrededor de p (capítulo 18 de *Cálculo*): **c_(p,m−k) = g⁽ᵏ⁾(p)/k!**. Con k = 0 y m = 1 es Heaviside. Y cada término se lee en la tabla: c/(s − p)^j es la transformada de c·t^(j−1)·e^(pt)/(j − 1)!. El factor t·e^(pt) del caso crítico del capítulo 6 es la marca de un polo doble.

Si los polos son racionales (enteros, en el ejemplo), todo se puede hacer **sin redondeo** con `Fraction`: g es un cociente de polinomios y su derivada sale con la regla del cociente, (n′·d − n·d′)/d², que solo multiplica y resta coeficientes. Los polinomios, como listas de coeficientes de mayor a menor grado:

```python
def multiplica(p, q):
    r = [0] * (len(p) + len(q) - 1)
    for i, a in enumerate(p):
        for j, b in enumerate(q):
            r[i + j] += a * b
    return r


def resta(p, q):
    n = max(len(p), len(q))
    p, q = [0] * (n - len(p)) + list(p), [0] * (n - len(q)) + list(q)
    return [a - b for a, b in zip(p, q)]


def evalua(p, x):
    acc = 0
    for a in p:
        acc = acc * x + a
    return acc


def deriva(p):
    n = len(p) - 1
    return [a * (n - k) for k, a in enumerate(p[:-1])] or [0]


def fracciones_simples(num, polos):
    """c[(p, j)] de num(s)/∏(s − p)^m = Σ c/(s − p)^j, con polos = {p: m} y grado de num menor."""
    coef = {}
    for p, m in polos.items():
        resto = [1]
        for q, mq in polos.items():
            if q != p:
                for _ in range(mq):
                    resto = multiplica(resto, [1, -q])
        g_num, g_den, factorial = list(num), resto, 1          # g = (s − p)^m · num/den
        for k in range(m):
            coef[(p, m - k)] = evalua(g_num, p) / evalua(g_den, p) / factorial
            g_num = resta(multiplica(deriva(g_num), g_den), multiplica(g_num, deriva(g_den)))
            g_den = multiplica(g_den, g_den)
            factorial *= k + 1
    return coef


def senal(coef, t):
    """La señal: Σ c·t^(j−1)·e^(pt)/(j − 1)!."""
    return sum(c * t ** (j - 1) / math.factorial(j - 1) * cmath.exp(p * t)
               for (p, j), c in coef.items()).real
```

El RLC precargado, con L = 1/100 H, C = 1/10⁶ F y R = 200 Ω exactos:

```python
L, C, R = Fraction(1, 100), Fraction(1, 10**6), Fraction(200)
v0 = Fraction(3)
num = [v0, R * C / (L * C) * v0, 1 / (L * C)]          # 3·s² + 6·10⁴·s + 10⁸
coef = fracciones_simples(num, {Fraction(0): 1, Fraction(-10**4): 2})
print({clave: str(c) for clave, c in coef.items()})
w0, t = 1e4, 0.2e-3
print(round(senal(coef, t), 6), round(1 + 2 * (1 + w0 * t) * math.exp(-w0 * t), 6))  # => 1.812012 1.812012
```

```text
{(Fraction(0, 1), 1): '1', (Fraction(-10000, 1), 2): '20000', (Fraction(-10000, 1), 1): '2'}
```

Los coeficientes son exactos: V(s) = 1/s + 2/(s + 10⁴) + 20000/(s + 10⁴)², así que v(t) = 1 + 2·e^(−ω0t) + 2·10⁴·t·e^(−ω0t) = 1 + 2·(1 + ω0t)·e^(−ω0t). Empieza en 3 V, como debía, y baja a 1 V sin pasarse: es la respuesta crítica del capítulo 6 con una desviación inicial de +2 V. Separando, la parte de estado cero es la de num = [0, 0, 10⁸] (la respuesta al escalón desde 0 V) y la de entrada cero, la de num = [3, 6·10⁴, 0]:

```python
cero = fracciones_simples([0, 0, 1 / (L * C)], {Fraction(0): 1, Fraction(-10**4): 2})
libre = fracciones_simples([v0, R / L * v0, 0], {Fraction(0): 1, Fraction(-10**4): 2})
print(abs(senal(cero, t) + senal(libre, t) - senal(coef, t)) < 1e-12, str(libre[(Fraction(0), 1)]))  # => True 0
```

La respuesta libre no tiene término en 1/s (su coeficiente es 0): sin entrada no hay valor final distinto de cero. Con polos complejos (el RLC de 20 Ω) el mismo código funciona con `complex` en lugar de `Fraction`, ya sin exactitud, como en el capítulo 7 de *Señales y control*.

## Entradas que se encienden y se apagan: u(t − a)

El escalón unitario retrasado, u(t − a), vale 0 antes de a y 1 después. Con él se escribe cualquier entrada a trozos: un pulso de amplitud 1 entre 0 y T es u(t) − u(t − T); una rampa que sube hasta T y se queda plana es (t − (t − T)·u(t − T))/T. Y su transformada sale cambiando de variable τ = t − a en la integral:

```text
L{f(t − a)·u(t − a)} = ∫ₐ^∞ f(t − a)·e^(−st) dt = e^(−as)·∫₀^∞ f(τ)·e^(−sτ) dτ = e^(−as)·F(s)
```

**Retrasar a segundos es multiplicar por e^(−as).** Así, el pulso de 1 V y 0,2 ms al RLC de 20 Ω, con todo a cero, da V(s) = H(s)·(1 − e^(−sT))/s: la respuesta al escalón menos la misma retrasada T. En el tiempo, v(t) = s_e(t) − s_e(t − T)·u(t − T), con s_e la respuesta al escalón del capítulo 6. Sin ajustar constantes en cada tramo: la linealidad y el retardo lo hacen todo.

Comprobado integrando la ecuación **a trozos**: RK4 con la entrada a 1 V hasta T y, desde el estado al que se llega, con la entrada a 0. (Integrar de un tirón con una entrada discontinua obligaría a RK4 a evaluar la entrada a los dos lados del salto dentro de un mismo paso, y el error sería del orden del paso; lo correcto es parar en la discontinuidad.)

```python
LF, CF = 10e-3, 1e-6
W0 = 1 / math.sqrt(LF * CF)


def rk4(f, t0, y0, h, pasos):
    """Puntos (t, y) de RK4 con paso fijo h para un sistema y′ = f(t, y) con y una tupla."""
    t, y, puntos = t0, tuple(y0), [(t0, tuple(y0))]
    for k in range(pasos):
        k1 = f(t, y)
        k2 = f(t + h / 2, tuple(a + h / 2 * b for a, b in zip(y, k1)))
        k3 = f(t + h / 2, tuple(a + h / 2 * b for a, b in zip(y, k2)))
        k4 = f(t + h, tuple(a + h * b for a, b in zip(y, k3)))
        y = tuple(a + h / 6 * (p + 2 * q + 2 * s + w) for a, p, q, s, w in zip(y, k1, k2, k3, k4))
        t = t0 + (k + 1) * h
        puntos.append((t, y))
    return puntos


def rlc(r, fuente):
    def f(t, estado):
        i, v = estado
        return ((fuente - r * i - v) / LF, i / CF)
    return f


def escalon(zeta, t, w0=W0):
    """Respuesta al escalón unidad de un segundo orden con ζ < 1; 0 antes de t = 0."""
    if t < 0:
        return 0.0
    sigma, wd = zeta * w0, w0 * math.sqrt(1 - zeta * zeta)
    return 1 - math.exp(-sigma * t) * (math.cos(wd * t) + sigma / wd * math.sin(wd * t))


T = 0.2e-3
encendido = rk4(rlc(20, 1.0), 0.0, (0.0, 0.0), 1e-6, 200)
apagado = rk4(rlc(20, 0.0), T, encendido[-1][1], 1e-6, 1300)
trayectoria = encendido + apagado[1:]
print(max(abs(v - (escalon(0.1, t) - escalon(0.1, t - T))) for t, (i, v) in trayectoria) < 1e-8)  # => True
t_max, (i_max, v_max) = max(trayectoria, key=lambda p: p[1][1])
print(round(t_max * 1e6), round(v_max, 4))  # => 251 1.4521
```

![Gráfica de tensión en voltios frente al tiempo, de 0 a 1,5 milisegundos, para el RLC de 20 ohmios. En gris, la entrada: un pulso rectangular de 1 voltio entre 0 y 0,2 milisegundos. En azul discontinuo, la respuesta al escalón en t igual a 0, que sube a 1,73 voltios y oscila alrededor de 1. En amarillo discontinuo, menos la respuesta al escalón retrasada 0,2 milisegundos: vale cero hasta 0,2, baja a menos 1,73 y oscila alrededor de menos 1. En negro, la suma de las dos, que es la salida: sube a 1,45 voltios a los 0,25 milisegundos, baja a menos 1,05, sube a 0,78 y sigue oscilando alrededor de cero con amplitud decreciente.](figures/08-ode-pulse-response.svg "Un pulso es un escalón menos otro retrasado, y la respuesta también: e^(−sT) en Laplace")

La salida llega a 1,45 V a los 251 µs, aunque el pulso ya se apagó a los 200: la corriente de la bobina sigue cargando el condensador. Después oscila alrededor de 0 con la ωd del circuito, porque la energía que metió el pulso tiene que salir por la resistencia.

## Impulsos: un golpe es una condición inicial

Un pulso muy corto y muy alto, de área A, es lo que el capítulo 3 de *Señales y control* llamó un impulso, A·δ(t). Su transformada es A (el límite de A·(1 − e^(−sT))/(sT) cuando T → 0). En la ecuación del RLC, L·C·v″ + R·C·v′ + v = A·δ(t) con todo a cero da

```text
V(s) = A / (L·C·s² + R·C·s + 1)
```

que es **exactamente** la respuesta libre con v(0) = 0 y v′(0) = A/(L·C): comparada con la fórmula de la sección de condiciones iniciales, el numerador a2·dy0 = L·C·v′(0) vale A. El impulso no es más que una forma de imponer una condición inicial. La razón física se ve integrando la ecuación de la bobina entre 0⁻ y 0⁺: L·(i(0⁺) − i(0⁻)) = ∫ (V − R·i − v) dt = A, porque i y v están acotadas y su integral en un intervalo de anchura cero es cero, mientras que la del impulso es A. **El golpe hace saltar la corriente en A/L** y deja la tensión donde estaba. Igual que un martillo, que cambia de golpe la velocidad de lo que golpea sin tiempo de moverlo.

Con A = 1 µV·s (1 V durante 1 µs), la corriente salta 100 µA. Pulsos de la misma área cada vez más cortos, integrados a trozos, contra la respuesta libre con v′(0) = A/(LC) = 100 V/s, a los 150 µs:

```python
T_OBS = 0.15e-3
sigma, wd = 0.1 * W0, W0 * math.sqrt(1 - 0.01)
formula = 100 / wd * math.exp(-sigma * T_OBS) * math.sin(wd * T_OBS)
for ancho in (10e-6, 1e-6, 0.1e-6):
    golpe = rk4(rlc(20, 1e-6 / ancho), 0.0, (0.0, 0.0), ancho / 10, 10)
    t1, estado = golpe[-1]
    resto = rk4(rlc(20, 0.0), t1, estado, (T_OBS - t1) / 1500, 1500)
    print(f"{ancho:.0e}", round(estado[0] * 1e6, 2), round(resto[-1][1][1] * 1e3, 4))
print(round(formula * 1e3, 4))  # => 8.6239
```

```text
1e-05 98.84 8.619
1e-06 99.9 8.6247
1e-07 99.99 8.624
```

Al acortar el pulso, la corriente al final del golpe se acerca a los 100 µA y la tensión a los 150 µs, a 8,6239 mV. Con 10 µs, un 1,6 % del periodo de 631 µs, el error ya se ve en la cuarta cifra: la respuesta es la del impulso retrasada unos 5 µs, la mitad del pulso. La regla práctica: un pulso se comporta como un impulso cuando dura mucho menos que la escala de tiempo más rápida del sistema. Es lo que justifica dar un golpe con un martillo de impacto para medir la respuesta de una estructura (capítulo 9).

## Retardos: cuando e^(−sT) multiplica al estado

Un retardo en la **entrada** es inofensivo: e^(−sT) multiplica a U(s) y la respuesta se retrasa. Distinto es un retardo **dentro** de la ecuación, cuando el sistema reacciona a su propio estado de hace un tiempo T. Un termostato cuyo sensor está lejos del calefactor, o un control a través de una red, cumplen algo como

```text
y′(t) = −k·y(t − T)
```

El sistema intenta corregir y, pero con información vieja. Transformando (con y = 0 antes de 0 para simplificar), s·Y − y(0) = −k·e^(−sT)·Y, y el «polinomio característico» es s + k·e^(−sT): **no es un polinomio**. Tiene infinitas raíces complejas, y ni las fracciones simples ni la tabla sirven. Laplace sigue diciendo algo importante, porque la estabilidad la deciden esas raíces. Con T = 1 se buscan con Newton (capítulo 8 de *Cálculo*) en el plano complejo:

```python
def raiz_con_retardo(k, s, iteraciones=50):
    """Newton para s + k·e^(−s) = 0 desde s."""
    for _ in range(iteraciones):
        s -= (s + k * cmath.exp(-s)) / (1 - k * cmath.exp(-s))
    return s


for k in (1.0, 1.5, 2.0):
    r = raiz_con_retardo(k, 0.5 + 1.5j)
    print(k, redondea(r), abs(r + k * cmath.exp(-r)) < 1e-12)
```

```text
1.0 (-0.3181+1.3372j) True
1.5 (-0.0328+1.5496j) True
2.0 (0.1728+1.6737j) True
```

Con k = 1 la raíz dominante tiene parte real negativa; con k = 2, positiva: el sistema oscila y crece. La frontera es una raíz en el eje imaginario, s = jω: entonces jω + k·e^(−jω) = 0 exige cos ω = 0 y k = ω, así que **k·T = π/2** ≈ 1,571. Sin retardo, y′ = −k·y es estable con cualquier k > 0; con retardo, una ganancia alta lo vuelve inestable. Es la razón de que el tiempo muerto θ de la planta térmica limite tanto la ganancia de su PID (capítulo 22 de *Señales y control*).

La ecuación con retardo se integra con el **método de los pasos**: Euler con un paso h que divida a T, guardando la historia para leer y(t − T). Necesita como dato inicial una función entera en [−T, 0] (aquí, y = 1), no un número: es un sistema de dimensión infinita.

```python
def con_retardo(k, T=1.0, h=1e-3, t_fin=20.0):
    """y′(t) = −k·y(t − T) con y = 1 en [−T, 0], por Euler."""
    n_ret = round(T / h)
    y = [1.0] * (n_ret + 1)                     # y en −T, …, 0
    for _ in range(round(t_fin / h)):
        y.append(y[-1] - h * k * y[-1 - n_ret])
    return y[n_ret:]


for k in (1.0, 1.5, 2.0):
    print(k, round(max(abs(v) for v in con_retardo(k)[-5000:]), 3))
```

```text
1.0 0.006
1.5 0.634
2.0 34.409
```

![Gráfica de y frente al tiempo, de 0 a 20, con y de menos 3 a 3, para la ecuación y prima de t igual a menos k por y de t menos 1, partiendo de y igual a 1. En azul, k igual a 1: baja, cruza el cero, oscila poco y se apaga hacia los 10. En negro, k igual a 1,5: oscila con un periodo de unas 4 unidades y una amplitud que baja muy despacio, de 1 a 0,6 a los 20. En amarillo, k igual a 2: oscila con amplitud creciente, 1,5, 2 y 2,9, y se sale de la gráfica a partir de t igual a 6.](figures/08-ode-delay-equation.svg "Con información retrasada, una ganancia alta convierte una corrección en una oscilación que crece: el límite es k·T = π/2")

En los últimos 5 segundos, con k = 1 queda un 0,6 % de la desviación inicial; con k = 1,5, más de la mitad (la raíz tiene parte real −0,033: se apaga con constante de tiempo de 30 s); con k = 2, la oscilación ya va por 34. El periodo de las oscilaciones es el de la raíz, 2π/1,55 ≈ 4 unidades para k = 1,5: unas cuatro veces el retardo, como era de esperar en la frontera (ω = π/(2T)).

## Cuándo Laplace no sirve

El método se apoya en dos propiedades: la transformada de una suma es la suma (**linealidad**) y la de y′ se expresa con la de y (**coeficientes constantes**). Cuando falla cualquiera de las dos, falla el método:

- **Ecuaciones no lineales.** El péndulo, θ″ + (g/L)·sin θ = 0, no se puede transformar: la transformada de sin θ(t) no se escribe con la de θ(t). Lo mismo un diodo en un circuito, o la logística del capítulo 4. Lo que se hace es linealizar alrededor de un equilibrio (capítulo 11) y aplicar Laplace al sistema lineal que sale, sabiendo que solo vale cerca del equilibrio.
- **Coeficientes que dependen del tiempo.** La transformada de t·y(t) es −Y′(s) (derivando F(s) respecto a s bajo la integral), así que y″ + t·y = 0 se convierte en una ecuación **diferencial** en s, no algebraica. Un circuito con una resistencia que cambia con el tiempo, un cohete que pierde masa o una capacidad que varía (un micrófono de condensador) caen aquí. Para ellos queda la función de Green del capítulo 9 o, casi siempre, la simulación.
- **Entradas o condiciones que no son de orden exponencial**, como e^(t²): no existe la transformada. En ingeniería no aparecen.

La primera comprobación, por si alguna vez necesitas convencerte de que t·y transforma en −Y′(s): con y = e^(−2t), Y = 1/(s + 2) y −Y′ = 1/(s + 2)².

```python
s = 0.5 + 1j
print(redondea(laplace(lambda t: t * math.exp(-2 * t), s)), redondea(1 / (s + 2) ** 2))  # => (0.0999-0.0951j) (0.0999-0.0951j)
```

## Con el ordenador: mover sin que vibre

Un brazo de un robot que coloca componentes, una grúa o el cabezal de una impresora tienen un modo de vibración poco amortiguado, como el RLC de 20 Ω. Si se les manda ir a la nueva posición con un escalón, llegan oscilando y hay que esperar a que se calmen antes de soltar la pieza. Una idea de los años noventa, el **conformado de la entrada** (*input shaping*, Singer y Seering, 1990), resuelve el problema sin tocar el mecanismo ni el control: en lugar de un escalón de 1, se mandan dos, de amplitudes A1 y A2 = 1 − A1, el segundo retrasado T2. Laplace dice cómo elegirlos.

La entrada conformada es (A1 + A2·e^(−sT2))/s, y la salida, H(s)·(A1 + A2·e^(−sT2))/s. La oscilación de la salida viene de los polos de H, p = −σ ± jωd. Si el factor A1 + A2·e^(−sT2) **se anula en esos polos**, sus residuos son cero y la oscilación desaparece. Con e^(−pT2) = e^(σT2)·e^(−jωd·T2), basta que e^(−jωd·T2) = −1 (T2 = π/ωd, medio periodo) y A1 = A2·e^(σT2). Con K = e^(−σπ/ωd) = e^(−πζ/√(1 − ζ²)), sale **A1 = 1/(1 + K), A2 = K/(1 + K), T2 = π/ωd**: el conformador ZV (*zero vibration*). Es la sobreoscilación del capítulo 9 de *Señales y control* reutilizada: K es justo lo que se pasa el escalón.

```python
zeta = 0.1
sigma, wd = zeta * W0, W0 * math.sqrt(1 - zeta ** 2)
K = math.exp(-zeta * math.pi / math.sqrt(1 - zeta ** 2))
A1, A2, T2 = 1 / (1 + K), K / (1 + K), math.pi / wd
print(round(A1, 4), round(A2, 4), round(T2 * 1e6, 2))  # => 0.5783 0.4217 315.74
polo = complex(-sigma, wd)
print(abs(A1 + A2 * cmath.exp(-polo * T2)) < 1e-12)  # => True


def conformada(t, w0=W0):
    return A1 * escalon(zeta, t, w0) + A2 * escalon(zeta, t - T2, w0)


instantes = [k * 1e-6 for k in range(3001)]
print(round(max(abs(escalon(zeta, t) - 1) for t in instantes if t > T2), 4), max(abs(conformada(t) - 1) for t in instantes if t > T2) < 1e-12)  # => 0.7292 True
```

![Gráfica de la tensión del condensador del RLC de 20 ohmios frente al tiempo, de 0 a 2 milisegundos. En gris, la respuesta a un escalón de 1 voltio: sube a 1,73 voltios y oscila alrededor de 1 con amplitud decreciente. En amarillo, la entrada conformada: un escalón de 0,578 voltios en t igual a 0 y otro de 0,422 voltios a los 0,316 milisegundos, que la lleva a 1 voltio. En azul, la respuesta a la entrada conformada: sube suavemente y llega a 1 voltio justo a los 0,316 milisegundos, y a partir de ahí se queda en 1 sin ninguna oscilación.](figures/08-ode-input-shaping.svg "El escalón partido en dos (conformador ZV): el segundo escalón cancela la oscilación del primero")

Sin conformar, la salida se sigue desviando hasta un 73 % después de los 316 µs; conformada, nada (por debajo del redondeo). El precio es medio periodo de retraso: el movimiento termina en T2 en lugar de empezar a oscilar en 0. ¿Y si el modelo no es exacto? Con una frecuencia propia real un 10 % distinta de la usada para diseñar:

```python
for factor in (0.9, 1.1):
    residuo = max(abs(conformada(t, factor * W0) - 1) for t in instantes if t > T2)
    print(factor, round(residuo, 4))
```

```text
0.9 0.1144
1.1 0.1144
```

Un 11 % de oscilación residual frente al 73 %: seis veces menos aun con el modelo equivocado un 10 %. Los conformadores más robustos usan tres o más escalones para tener un cero doble en cada polo, lo que aplana el residuo alrededor de la frecuencia nominal, a cambio de más retraso. Fíjate en el razonamiento: no ha hecho falta simular nada para diseñarlo, solo pedir que un factor de la transformada se anule en los polos. Es el tipo de diseño que Laplace hace natural y que en el tiempo sería un ajuste a tientas.

## Resumen

- L{f′} = s·F(s) − f(0) exige que f sea de **orden exponencial** y continua; si salta J en t0, aparece el término −J·e^(−s·t0). Las variables de estado de un circuito (tensiones de condensadores, corrientes de bobinas) no saltan.
- Con la regla de orden n, todas las condiciones iniciales entran en la ecuación algebraica. Y(s) = U(s)/p(s) + (condiciones iniciales)/p(s): **estado cero** más **entrada cero**, con los mismos polos.
- **Fracciones simples** con polos repetidos: c_(p,m−k) = g⁽ᵏ⁾(p)/k! con g = (s − p)^m·N/D, y c/(s − p)^j ↔ c·t^(j−1)·e^(pt)/(j − 1)!. Con polos racionales y `Fraction`, el resultado es exacto.
- **Retrasar a es multiplicar por e^(−as)**: un pulso es un escalón menos otro retrasado, y la respuesta también. Al integrar numéricamente, se para en cada discontinuidad de la entrada.
- Un **impulso** de área A en una ecuación de segundo orden equivale a la condición inicial y′(0⁺) = A/a2: el golpe hace saltar la corriente de la bobina (la velocidad), no la tensión.
- Un retardo **en el estado** convierte el polinomio característico en s + k·e^(−sT), con infinitas raíces; y′ = −k·y(t − T) es estable solo si k·T < π/2.
- Laplace no sirve para ecuaciones no lineales ni con coeficientes que dependen del tiempo.
- Pedir que un factor de la entrada se anule en los polos de un sistema elimina su oscilación: el **conformador ZV**, dos escalones separados medio periodo.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Resuelve con Laplace y fracciones exactas y″ + 3·y′ + 2·y = 4·e^(−t) con y(0) = 1 e y′(0) = 0. ¿Por qué aparece un término t·e^(−t) si las raíces del polinomio característico son distintas?</summary>

Transformando, (s² + 3s + 2)·Y − s − 3 = 4/(s + 1), y con s² + 3s + 2 = (s + 1)(s + 2):

Y = (s + 3)/((s + 1)(s + 2)) + 4/((s + 1)²(s + 2)) = (s² + 4s + 7)/((s + 1)²(s + 2))

El polo en −1 es doble aunque el polinomio característico tenga raíces simples, porque la **entrada** e^(−t) tiene su polo justo en una raíz: es el caso en que los coeficientes indeterminados del capítulo 7 obligaban a multiplicar la prueba por t. Laplace lo resuelve sin regla especial.

```python
c = fracciones_simples([1, 4, 7], {Fraction(-1): 2, Fraction(-2): 1})
print({(int(p), j): str(v) for (p, j), v in c.items()})  # => {(-1, 2): '4', (-1, 1): '-2', (-2, 1): '3'}
```

y(t) = 4·t·e^(−t) − 2·e^(−t) + 3·e^(−2t). Comprobación: y(0) = −2 + 3 = 1 e y′(0) = 4 + 2 − 6 = 0.
</details>

<details class="ej" markdown="1">
<summary>2. Al RLC crítico (200 Ω), descargado, se le aplica una rampa de 1 V/ms que se para al llegar a 1 V (en t = 1 ms). Escribe la entrada con u(t − a) y calcula la tensión a los 2 ms.</summary>

La entrada es k·t − k·(t − T)·u(t − T), con k = 1000 V/s y T = 1 ms. Su transformada, k·(1 − e^(−sT))/s². Así que la salida es la respuesta a la rampa, r(t), menos la misma retrasada T. La respuesta a la rampa sale con fracciones simples de 10⁸·k/(s²·(s + 10⁴)²): un polo doble en 0 y otro en −10⁴.

```python
k_r, T_r = 1000.0, 1e-3
rampa = fracciones_simples([10**8 * 1000], {Fraction(0): 2, Fraction(-10**4): 2})
print({(int(p), j): str(v) for (p, j), v in rampa.items()})  # => {(0, 2): '1000', (0, 1): '-1/5', (-10000, 2): '1000', (-10000, 1): '1/5'}
r = lambda t: senal(rampa, t) if t > 0 else 0.0
print(round(r(2e-3) - r(2e-3 - T_r), 6))  # => 0.999946
```

La respuesta a la rampa es 1000·t − 0,2 + (1000·t + 0,2)·e^(−10⁴t): la rampa retrasada 0,2 ms (el R·C del capítulo 7) más un transitorio. A los 2 ms, la salida está a 0,99995 V: ha llegado a 1 V un poco más tarde que la entrada y sin pasarse, porque el circuito es crítico.
</details>

<details class="ej" markdown="1">
<summary>3. Un control de temperatura corrige con y′ = −k·y(t − θ), donde θ = 15 s es el tiempo que tarda el sensor en enterarse. ¿Cuál es la ganancia máxima k antes de que oscile sin control? Si alguien propone «subir k para que corrija más deprisa», ¿qué le contestas?</summary>

La frontera es k·θ = π/2: k = π/(2·15) ≈ 0,105 s⁻¹. Por encima, la raíz dominante de s + k·e^(−sθ) pasa al semiplano derecho y la temperatura oscila con amplitud creciente, con un periodo de unas 4θ = 60 s en la frontera. Por debajo, cuanto más cerca del límite, más oscilante y lenta en apagarse es la respuesta: con k·θ = 1,5 se apaga con una constante de tiempo de unos 30·θ = 450 s. ¿Qué ganancia corrige antes? Midiéndolo con la simulación de la sección de retardos (con θ = 1, el tiempo contado en unidades de θ, y un paso de 0,01), lo que queda de la desviación entre 10θ y 20θ:

```python
resto = {k / 100: max(abs(v) for v in con_retardo(k / 100, h=1e-2)[1000:]) for k in range(5, 157)}
mejor = min(resto, key=resto.get)
print(round(math.pi / 30, 4), mejor, round(1 / math.e, 3), f"{resto[mejor]:.1e}", f"{resto[1.0]:.1e}", f"{resto[1.5]:.1e}")  # => 0.1047 0.38 0.368 1.4e-05 2.6e-02 7.6e-01
```

La mejor ganancia es k·θ ≈ 0,38, muy cerca de 1/e = 0,368, que es donde s + k·e^(−s) tiene una raíz real doble en s = −1 (las dos condiciones, s + k·e^(−s) = 0 y su derivada 1 − k·e^(−s) = 0, dan s = −1 y k = e^(−1)). Con esa ganancia queda una parte en cien mil; con k·θ = 1, un 2,6 %; con 1,5, el 76 %. Subir k más allá de 1/(e·θ) no corrige más deprisa: oscila más. Con θ = 15 s, la mejor ganancia es unos 0,025 s⁻¹, la cuarta parte del límite. La respuesta a «subir k» es reducir θ (acercar el sensor) o compensar el retardo en el control, como hace la sintonía de la planta con tiempo muerto del capítulo 22 de *Señales y control*.
</details>
