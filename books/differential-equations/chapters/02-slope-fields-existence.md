# Campos de pendientes, existencia y unicidad

Cuando simulas un circuito, das por hecho dos cosas que nadie te ha prometido: que la ecuación **tiene** solución y que tiene **una sola**. Si tuviera dos, el simulador escogería una sin avisar (lo viste con Euler en el capítulo 25 de *Cálculo*), y tu resultado dependería de un detalle del método, no del circuito. Si no tuviera ninguna a partir de cierto instante, el simulador seguiría dando números, cada vez más grandes, sin decirte que ya no significan nada. Este capítulo responde a las dos preguntas.

Empieza por leer una ecuación sin resolverla, con el **campo de pendientes** y sus **isoclinas**, que en *Cálculo* viste solo para el RC con fuente constante. Después llega el resultado central de la teoría, el **teorema de Picard**: si la derecha de la ecuación no cambia demasiado deprisa con el estado (la condición de **Lipschitz**), la solución existe y es única, al menos durante un tiempo. Vas a programar la demostración, porque la demostración es un algoritmo: la **iteración de Picard**. Y vas a ver qué pasa cuando las hipótesis fallan: y′ = √|y| tiene infinitas soluciones desde el mismo punto, y y′ = y² explota en un tiempo finito. Al final, la **dependencia continua** de las condiciones iniciales, con la desigualdad de Grönwall, dice cuánto puede crecer un error en el estado inicial, y con ella cuánto te puedes fiar de una simulación.

## El campo de pendientes de una ecuación que depende del tiempo

En el capítulo 25 de *Cálculo* dibujaste el campo de pendientes del RC con una fuente de 5 V: como la ecuación es autónoma, las pendientes solo dependían de v, y el campo era el mismo en cada columna. Ahora alimenta el RC de referencia (τ = 1 s) con una **rampa**, una fuente que sube a 1 V/s desde 0, como el barrido de un generador o la tensión de un convertidor que arranca suave:

```text
dv/dt = (t − v)/τ
```

Ya no es autónoma: la pendiente en un punto depende de dónde estés (v) y de cuándo (t). El campo sigue siendo lo mismo, una pendiente por cada punto del plano, y las soluciones siguen siendo las curvas que lo siguen, pero ahora cada columna es distinta. Una tabla de pendientes ya enseña lo esencial:

```python
import math

TAU = 1.0                                  # s: el RC de referencia


def rampa(t, v):
    """dv/dt del RC alimentado con una rampa de 1 V/s, en V/s."""
    return (t - v) / TAU


for v in (3.0, 2.0, 1.0, 0.0):
    print(f"v = {v:3}:", [round(rampa(t, v), 1) for t in (0.0, 1.0, 2.0, 3.0)])
```

```text
v = 3.0: [-3.0, -2.0, -1.0, 0.0]
v = 2.0: [-2.0, -1.0, 0.0, 1.0]
v = 1.0: [-1.0, 0.0, 1.0, 2.0]
v = 0.0: [0.0, 1.0, 2.0, 3.0]
```

Las pendientes iguales están en diagonal. Es lo que dice la fórmula: la pendiente vale m donde t − v = m·τ, es decir, sobre la recta v = t − m·τ. Esas curvas, donde todas las soluciones que las cruzan tienen la misma pendiente, se llaman **isoclinas**, y son la forma rápida de dibujar un campo a mano: en vez de calcular una pendiente en cada punto, dibujas unas cuantas isoclinas y les pones encima segmentitos con su pendiente.

- La isoclina de pendiente 0, v = t, es donde las soluciones son horizontales: donde la tensión del condensador alcanza a la de la fuente y deja de subir un instante. Por debajo de ella las soluciones suben; por encima, bajan.
- La isoclina de pendiente 1, v = t − τ, tiene algo especial: es una recta de pendiente 1 con segmentitos de pendiente 1 encima. Una solución que esté sobre ella se queda sobre ella. Es una **solución**, y lo es de verdad: si v(t) = t − τ, v′ = 1 y (t − v)/τ = τ/τ = 1.

```python
def isoclina(m, t):
    """Tensión en la que la pendiente vale m en el instante t."""
    return t - m * TAU


print(all(rampa(t, isoclina(0.5, t)) == 0.5 for t in (0.0, 1.0, 2.5)))  # => True
retrasada = lambda t: t - TAU
print(all(abs(rampa(t, retrasada(t)) - 1.0) < 1e-15 for t in (0.0, 1.0, 7.3)))  # => True
```

![Campo de pendientes del RC alimentado con una rampa, dv/dt = (t − v)/τ con τ = 1 s, con t de 0 a 5 s en horizontal y v de −1 a 5 V en vertical: una rejilla de segmentos grises cortos. Tres rectas de pendiente 1 son isoclinas: dos discontinuas grises, rotuladas m = 0 (v = t, donde los segmentos son horizontales) y m = 0,5 (v = t − 0,5, donde tienen pendiente 0,5), y una negra continua, v = t − 1, rotulada m = 1, donde los segmentos tienen pendiente 1, la misma que la recta, que es por eso una solución. Encima, en azul, la solución que empieza descargada en v = 0, que arranca horizontal, se curva hacia arriba y se pega a la recta v = t − 1; en amarillo, la que empieza en 4 V, que baja, cruza la isoclina de pendiente cero (donde es horizontal) y también se pega a v = t − 1 por arriba.](figures/02-ode-ramp-isoclines.svg "Isoclinas del RC con rampa: la de pendiente 1 es una solución, y todas las demás se pegan a ella")

La figura enseña el campo, tres isoclinas y dos soluciones, y se lee sin resolver nada: todas las soluciones se acercan a la recta v = t − τ. En régimen, el condensador **sigue a la rampa con un retraso de τ**, un segundo, y con un error de 1 V. Es el error de seguimiento de una rampa de un sistema de primer orden que viste en el capítulo 9 de *Señales y control*, leído aquí directamente en el dibujo. El capítulo 3 dará la fórmula de todas las soluciones, v(t) = t − τ + (v0 + τ)·e^(−t/τ), que confirma lo que se ve: la diferencia con la recta se apaga con la constante de tiempo.

Las isoclinas no tienen por qué ser rectas. En y′ = t² + y², la ecuación del final del capítulo 1, son las circunferencias t² + y² = m centradas en el origen: cuanto más lejos del origen, más empinadas las soluciones. Es la pista de que algo raro le pasa a esa ecuación, y al final de este capítulo verás qué.

## La pregunta de la unicidad

En el capítulo 25 de *Cálculo*, la ecuación y′ = 3·y^(2/3) tenía dos soluciones desde y(0) = 0. La que se suele poner de ejemplo es aún más sencilla:

```text
y′ = √|y|,   y(0) = 0
```

La función y = 0 es solución. Pero también lo es y = t²/4 para t ≥ 0: su derivada es t/2, y √(t²/4) = t/2. Y no solo esas dos: para cualquier c ≥ 0, la función que vale 0 hasta t = c y (t − c)²/4 después es solución, porque las dos piezas encajan en t = c con valor 0 y derivada 0, así que la función pegada es derivable. Hay **infinitas** soluciones desde el mismo punto: la solución puede quedarse en cero todo el tiempo que quiera y despegar cuando le apetezca.

```python
def residuo(g, f, instantes, h=1e-5):
    """Máximo de |g′(t) − f(t, g(t))| con la derivada centrada: casi cero si g es solución."""
    return max(abs((g(t + h) - g(t - h)) / (2 * h) - f(t, g(t))) for t in instantes)


raiz = lambda t, y: math.sqrt(abs(y))


def despega(c):
    return lambda t: 0.0 if t <= c else (t - c) ** 2 / 4


instantes = [0.3, 1.1, 2.0, 3.7]
print([residuo(despega(c), raiz, instantes) < 1e-9 for c in (0.0, 0.5, 1.0, 10.0)])  # => [True, True, True, True]
```

![Gráfica de y frente a t, de 0 a 4, con el eje vertical de 0 a 4, con cinco soluciones de y′ = √|y| que empiezan todas en y(0) = 0. La recta negra y = 0 se queda en cero todo el tiempo. Las otras cuatro siguen esa recta hasta un instante c y despegan como parábolas (t − c)²/4: en azul, la que despega en c = 0 y llega a 4 en t = 4; en gris, las que despegan en c = 1, 2 y 3, que llegan a 2,25, 1 y 0,25. Cada una está rotulada con su c a la derecha.](figures/02-ode-sqrt-family.svg "Desde y(0) = 0, la ecuación y′ = √|y| tiene una solución por cada instante de despegue c")

No es una curiosidad de matemáticos. Al revés en el tiempo, es el **depósito que se vacía** por un agujero en el fondo: por la ley de Torricelli, el caudal es proporcional a √h, así que la altura cumple h′ = −k·√h. Si encuentras el depósito vacío, h = 0, la ecuación no puede decirte cuándo se vació: «vacío desde siempre» y «se vació hace diez minutos» son las dos soluciones que llegan al mismo estado. El futuro del depósito está determinado (vaciarse, y después seguir vacío), pero su pasado no. Y para un simulador es peor que para el depósito: Euler, desde y = 0, se queda en 0 para siempre porque la pendiente allí es cero; desde y = 10⁻¹², despega enseguida:

```python
def euler(f, t0, y0, h, pasos):
    t, y = t0, y0
    for k in range(pasos):
        y = y + h * f(t, y)
        t = t0 + (k + 1) * h
    return y


print(euler(raiz, 0.0, 0.0, 0.01, 400), round(euler(raiz, 0.0, 1e-12, 0.01, 400), 2))  # => 0.0 3.89
```

Una diferencia inicial de 10⁻¹², menor que el redondeo de casi cualquier cálculo, da una diferencia de casi 4 a los 4 s. (La solución que despega en c = 0 vale 4 en t = 4; Euler llega a 3,89 porque tarda unos pasos en despegar de un valor tan pequeño, y es como si despegara un poco más tarde.) La solución no depende con continuidad del punto de partida, y un simulador que te dé una de las dos no te está dando la respuesta del modelo, sino la de su redondeo.

## La condición de Lipschitz

¿Qué tiene √|y| que no tenga (5 − v)/τ? Que cerca de y = 0 cambia **infinitamente deprisa** con y: su derivada, 1/(2√y), se va a infinito. Dos soluciones muy cercanas pueden tener pendientes muy distintas, y separarse desde una distancia cero. La propiedad que lo impide es esta:

**Definición.** f(t, y) es **lipschitziana en y** en una región si existe una constante L tal que

```text
|f(t, y1) − f(t, y2)| ≤ L·|y1 − y2|
```

para todos los (t, y1) y (t, y2) de la región. L es la **constante de Lipschitz**: el mayor cociente entre lo que cambia la pendiente y lo que cambia el estado.

Si ∂f/∂y existe y está acotada por L en una región convexa en y (un rectángulo, por ejemplo), f es lipschitziana con esa L: por el teorema del valor medio (capítulo 7 de *Cálculo*), f(t, y1) − f(t, y2) = ∂f/∂y(t, ξ)·(y1 − y2) para algún ξ entre y1 e y2. El RC tiene ∂f/∂v = −1/τ, así que L = 1/τ en todo el plano. La recíproca no es cierta: |y| es lipschitziana con L = 1 y no es derivable en 0. Lo que importa no es la derivada, sino que el cociente esté acotado. Con números se ve enseguida quién lo cumple: basta con calcular el cociente para pares de puntos cada vez más cerca de 0.

```python
def cociente(f, y1, y2, t=0.0):
    return abs(f(t, y1) - f(t, y2)) / abs(y1 - y2)


rc = lambda t, v: (5 - v) / TAU
for delta in (1e-2, 1e-4, 1e-6):
    print(delta, round(cociente(rc, 0.0, delta), 6), round(cociente(raiz, 0.0, delta)))
```

```text
0.01 1.0 10
0.0001 1.0 100
1e-06 1.0 1000
```

El cociente del RC vale 1/τ = 1 siempre. El de √|y| es 1/√δ y crece sin límite al acercarse a 0: no hay ninguna L que valga cerca del origen. Lejos de 0, en cambio, √|y| sí es lipschitziana (en y ≥ 1, su derivada es como mucho 1/2), y el problema y′ = √|y| con y(0) = 1 tiene una sola solución.

## El teorema de Picard

**Teorema (Picard-Lindelöf).** Sea f continua en el rectángulo R = [t0 − a, t0 + a] × [y0 − b, y0 + b] y lipschitziana en y en R con constante L. Sean M = máx |f| en R y h = mín(a, b/M). Entonces el problema y′ = f(t, y), y(t0) = y0, tiene una solución en [t0 − h, t0 + h], y es única.

El intervalo h tiene una lectura geométrica sencilla: una solución tiene pendiente como mucho M en valor absoluto mientras esté en R, así que tarda al menos b/M en salir por arriba o por abajo del rectángulo. Durante ese tiempo, f está controlada y todo funciona. El teorema es **local**: no dice que la solución exista para siempre, y el ejemplo de y′ = y² del final del capítulo enseña que no tiene por qué.

La demostración es constructiva, y por eso merece la pena entera.

**Paso 1: la ecuación integral.** Por el teorema fundamental del cálculo (capítulo 11 de *Cálculo*), una función continua y(t) es solución del problema si y solo si cumple

```text
y(t) = y0 + ∫ de t0 a t de f(s, y(s)) ds
```

Si y es solución, integra y′ = f(s, y(s)) entre t0 y t. Al revés, si cumple la ecuación integral, la derecha es derivable con derivada f(t, y(t)), y en t0 vale y0. La ventaja es que la integral no necesita que y sea derivable, y es más fácil de manejar.

**Paso 2: la iteración.** Empieza con la función constante y_0(t) = y0 y define

```text
y_(n+1)(t) = y0 + ∫ de t0 a t de f(s, y_n(s)) ds
```

Cada iterada se queda en el rectángulo: si y_n está en R, |y_(n+1)(t) − y0| ≤ M·|t − t0| ≤ M·h ≤ b.

**Paso 3: las iteradas se acercan cada vez más.** Por inducción, para |t − t0| ≤ h:

```text
|y_(n+1)(t) − y_n(t)| ≤ M·Lⁿ·|t − t0|^(n+1) / (n + 1)!
```

Para n = 0 es |y_1(t) − y0| = |∫ f(s, y0) ds| ≤ M·|t − t0|. Si vale para n, la condición de Lipschitz da, para t ≥ t0 (el otro lado es igual),

```text
|y_(n+2)(t) − y_(n+1)(t)| ≤ ∫ de t0 a t de L·|y_(n+1)(s) − y_n(s)| ds
                         ≤ L·M·Lⁿ ∫ de t0 a t de (s − t0)^(n+1)/(n + 1)! ds = M·L^(n+1)·(t − t0)^(n+2)/(n + 2)!
```

**Paso 4: el límite es la solución.** Las cotas del paso 3 son los términos de la serie de M·(e^(L·h) − 1)/L, que converge (capítulo 18 de *Cálculo*). Así que y_n(t) = y0 + Σ (y_(k+1) − y_k) converge, y lo hace **uniformemente** (la misma cota vale para todos los t), a una función continua y(t). Pasar al límite dentro de la integral es legítimo: |∫ f(s, y_n) ds − ∫ f(s, y) ds| ≤ L·h·máx |y_n − y|, que tiende a 0. El límite cumple la ecuación integral, y es solución.

**Paso 5: es la única.** Si z es otra solución, u = |y − z| cumple u(t) ≤ ∫ L·u(s) ds. La desigualdad de Grönwall de la última sección, con constante cero, da u = 0.

Dos observaciones. Sin la condición de Lipschitz, solo con f continua, sigue habiendo solución (es el **teorema de Peano**, cuya demostración se omite porque necesita un argumento de compacidad que no enseña nada sobre las ecuaciones), pero puede haber muchas: es el caso de √|y|. Y la condición se usa en un solo sitio, el paso 3, para convertir una diferencia de funciones en una diferencia de pendientes.

## La iteración de Picard, programada

La demostración es un algoritmo, y se puede ejecutar. Con y′ = y, y(0) = 1, las iteradas son polinomios, y con `Fraction` se calculan exactas: un polinomio es la lista de sus coeficientes, integrar es dividir el coeficiente de tᵏ entre k + 1 y correrlo una posición.

```python
from fractions import Fraction


def integrar(coeficientes):
    """Primitiva que se anula en 0 del polinomio Σ c_k·t^k."""
    return [Fraction(0)] + [c / (k + 1) for k, c in enumerate(coeficientes)]


def picard_exponencial(n):
    """n iteraciones de Picard para y′ = y, y(0) = 1: y_(n+1) = 1 + ∫ y_n."""
    y = [Fraction(1)]
    for _ in range(n):
        y = integrar(y)
        y[0] += 1
    return y


print([str(c) for c in picard_exponencial(5)])  # => ['1', '1', '1/2', '1/6', '1/24', '1/120']
```

Las iteradas son las sumas parciales de la serie de Taylor de e^t (capítulo 18 de *Cálculo*): cada iteración añade un término, 1/n!. Es una forma de ver por qué la exponencial es la solución de y′ = y que no pasa por adivinarla.

![Gráfica de y frente a t, de 0 a 2, con el eje vertical de 0 a 8. La curva negra gruesa es la solución exacta e^t, que sube de 1 a 7,39. Debajo, con un rótulo a la derecha de cada una, las iteradas de Picard: en gris, y0 = 1, una recta horizontal; y1 = 1 + t, una recta que llega a 3; y2 = 1 + t + t²/2, que llega a 5, e y3, que llega a 6,33; en azul, y4, que llega a 7 y casi se confunde con la exponencial. Todas coinciden con e^t cerca de t = 0 y se separan más cuanto más lejos.](figures/02-ode-picard-iterates.svg "Las iteradas de Picard de y′ = y son las sumas parciales de la serie de e^t")

Con una ecuación cualquiera, las integrales no se pueden hacer a mano, pero sí con números: se guarda cada iterada en una rejilla de instantes y se integra con la regla del trapecio (capítulo 13 de *Cálculo*). Para y′ = t² + y² con y(0) = 0, en el rectángulo |t| ≤ 1, |y| ≤ 1: M = 2 (el máximo de t² + y²), así que h = mín(1, 1/2) = 0,5, y L = 2 (el máximo de |∂f/∂y| = 2|y|). La tabla compara lo que cambia cada iterada con la cota del paso 3:

```python
def picard_rejilla(f, y0, t_final, iteraciones, puntos=500):
    """Iteradas de Picard en una rejilla, con integrales por trapecios; devuelve la lista."""
    ts = [t_final * k / puntos for k in range(puntos + 1)]
    iteradas = [[y0] * (puntos + 1)]
    for _ in range(iteraciones):
        ys, nueva, acumulado = iteradas[-1], [y0], y0
        for k in range(puntos):
            acumulado += (ts[k + 1] - ts[k]) * (f(ts[k], ys[k]) + f(ts[k + 1], ys[k + 1])) / 2
            nueva.append(acumulado)
        iteradas.append(nueva)
    return iteradas


f_riccati = lambda t, y: t * t + y * y
M, L, H = 2.0, 2.0, 0.5
iteradas = picard_rejilla(f_riccati, 0.0, H, 6)
for n in range(5):
    cambio = max(abs(a - b) for a, b in zip(iteradas[n + 1], iteradas[n]))
    cota = M * L ** n * H ** (n + 1) / math.factorial(n + 1)
    print(n, f"{cambio:.1e}", f"{cota:.1e}")
print(round(iteradas[-1][-1], 6))  # => 0.041791
```

```text
0 4.2e-02 1.0e+00
1 1.2e-04 5.0e-01
2 4.7e-07 1.7e-01
3 1.3e-09 4.2e-02
4 2.9e-12 8.3e-03
```

Cada iteración gana unas tres cifras, y la cota se cumple con mucho margen: es una cota del peor caso, calculada con el máximo de |f| en todo el rectángulo, cuando la solución se queda muy cerca de cero, donde f es pequeña. Que la cota sea pesimista es lo normal; lo que garantiza es que el proceso converge, y que lo hace al ritmo de un factorial.

¿Por qué no se resuelven así las ecuaciones en la práctica? Porque cada iteración recorre todo el intervalo, y para llegar lejos hace falta un rectángulo detrás de otro. Los métodos de paso a paso (Euler, Runge-Kutta) avanzan una sola vez y aprovechan cada evaluación de f. Pero la idea de Picard, convertir una ecuación en un punto fijo e iterar, vuelve en los métodos implícitos del capítulo 16.

## Cuando la solución explota

La ecuación y′ = y² es un polinomio en y: continua, derivable, sin nada raro. Su ∂f/∂y = 2y está acotada en cualquier rectángulo, así que el teorema de Picard se aplica en cualquier punto. Y sin embargo, desde y(0) = y0 > 0 la solución, que se obtiene separando variables, es

```text
y(t) = 1 / (1/y0 − t)
```

y se va a infinito en t = 1/y0: con y0 = 2, en medio segundo. No hay contradicción: Picard garantiza un intervalo, no todo el tiempo. Con y0 = 1, el rectángulo de semialtura b tiene M = (1 + b)², y h = b/(1 + b)², que es como mucho 1/4 (con b = 1). El teorema garantiza la solución hasta t = 0,25; existe hasta t = 1. La garantía es pesimista, pero no puede ser infinita: hay una pared.

```python
mejor = max((b / (1 + b) ** 2, b) for b in (k / 100 for k in range(1, 500)))
print(mejor)  # => (0.25, 1.0)
for h in (0.01, 0.001):
    print(h, f"{euler(lambda t, y: y * y, 0.0, 1.0, h, round(1.2 / h)):.3g}")
```

```text
0.01 inf
0.001 inf
```

Euler no avisa de la pared: pasa por ella y, al cabo de unos pasos más, el número crece tanto que se desborda y se convierte en `inf` (el infinito de la coma flotante, capítulo 3 de *Cómo funciona un ordenador*). Con otra ecuación, o con un paso más grande, se habría quedado en un número enorme pero finito, y nada en la salida te diría que la solución dejó de existir en t = 1.

La explosión es una propiedad de las ecuaciones **no lineales** que crecen más deprisa que y. Para dos familias está garantizado que no pasa:

- Si f es lipschitziana en y en todo [t0, T] × ℝ (con la misma L para todos los y), la solución existe en todo [t0, T]. Es el caso de las **lineales**, y′ = a(t)·y + b(t) con a y b continuas: L = máx |a(t)|. Un circuito lineal no puede explotar en un tiempo finito (puede crecer exponencialmente si es inestable, pero eso tarda un tiempo infinito en llegar a infinito).
- Más en general, si f es continua y lipschitziana en cada rectángulo (aunque L cambie de uno a otro, como en y²), la solución se puede continuar mientras se quede acotada: si deja de existir en un instante finito, es porque |y| se va a infinito. No puede «pararse» sin más.

Las dos afirmaciones son teoremas clásicos de la teoría de las EDO cuya demostración se omite: repiten el argumento de Picard rectángulo a rectángulo. En el capítulo 4 verás un caso físico de esta pared: un transistor que se calienta, y cuyo calentamiento crece con la temperatura, no tiene equilibrio a partir de cierta corriente, y su modelo se dispara.

![Gráfica de y frente a t, de 0 a 2,5, con el eje vertical de 0 a 10, para la ecuación y′ = y². Tres soluciones, cada una con su asíntota vertical discontinua rotulada arriba: en amarillo, la que empieza en y = 2, que sube casi en vertical y se va a infinito en t = 0,5; en azul, la que empieza en y = 1, que explota en t = 1; en negro, la que empieza en y = 0,5, que sube despacio al principio y explota en t = 2. Cuanto más alto empieza, antes explota.](figures/02-ode-blowup.svg "Las soluciones de y′ = y² se van a infinito en t = 1/y0: la ecuación es lisa, pero la solución no existe para siempre")

## Dependencia continua de las condiciones iniciales

Ningún estado inicial se conoce exactamente: el sensor de temperatura tiene medio grado de error y la tensión del condensador no es exactamente cero. Si una diferencia pequeña al principio pudiera dar una diferencia enorme al cabo de poco tiempo, la predicción no valdría nada. La misma herramienta de la unicidad acota cuánto pueden separarse dos soluciones.

**Lema (Grönwall).** Si u ≥ 0 es continua en [t0, T] y u(t) ≤ C + L·∫ de t0 a t de u(s) ds, con C ≥ 0 y L ≥ 0, entonces u(t) ≤ C·e^(L·(t − t0)).

*Demostración.* Llama U(t) a la derecha, C + L·∫ u. Es derivable, con U′ = L·u ≤ L·U. Entonces (U·e^(−L·(t − t0)))′ = (U′ − L·U)·e^(−L·(t − t0)) ≤ 0: el producto no crece, así que U(t)·e^(−L·(t − t0)) ≤ U(t0) = C. Y u ≤ U. ∎

Para dos soluciones y, z con estados iniciales y0, z0, restar sus ecuaciones integrales y usar la condición de Lipschitz da |y(t) − z(t)| ≤ |y0 − z0| + L·∫ |y − z|, y Grönwall dice:

```text
|y(t) − z(t)| ≤ |y0 − z0|·e^(L·(t − t0))
```

Con y0 = z0 sale y = z: es el paso 5 de Picard. Con y0 ≠ z0, la diferencia crece como mucho exponencialmente, con la constante de Lipschitz como ritmo. Es una cota del peor caso, y se alcanza en y′ = y, donde dos soluciones se separan exactamente como e^t. En el RC, en cambio, la diferencia se **apaga** como e^(−t/τ), aunque la cota de Grönwall (con L = 1/τ) permita que crezca como e^(t/τ): Grönwall solo mira el tamaño de ∂f/∂y, no su signo. El signo, que decide si las soluciones se juntan o se separan, es el tema del capítulo 4. Medido en una ecuación no lineal, y′ = sen y + cos t (con |∂f/∂y| = |cos y| ≤ 1, así que L = 1):

```python
def euler_lista(f, t0, y0, h, pasos):
    ys = [y0]
    for k in range(pasos):
        ys.append(ys[-1] + h * f(t0 + k * h, ys[-1]))
    return ys


onda = lambda t, y: math.sin(y) + math.cos(t)
y = euler_lista(onda, 0.0, 1.0, 0.001, 4000)
z = euler_lista(onda, 0.0, 1.001, 0.001, 4000)
for k in (1000, 2000, 4000):
    print(k / 1000, round(abs(y[k] - z[k]) / 0.001, 3), round(math.exp(k / 1000), 1))
```

```text
1.0 0.741 2.7
2.0 0.28 7.4
4.0 0.053 54.6
```

La diferencia, que Grönwall deja crecer hasta 2,7 veces en el primer segundo y 55 veces en cuatro, en realidad se apaga: al segundo es el 74 % de la inicial y a los cuatro segundos, el 5 %. Las dos soluciones se van juntando, porque cerca de donde están, cos y es casi siempre negativo. La cota se cumple, con muchísimo margen. Para lo que más importa en la práctica, la cota dice que en un intervalo **acotado** la solución depende con continuidad del estado inicial: un error de 10⁻⁶ no puede convertirse en un error de 1 antes de que pase un tiempo de ln(10⁶)/L. Para una ecuación caótica (capítulo 18), ese tiempo es el **horizonte de predicción**, y la cota de Grönwall, con L sustituida por el ritmo real de separación, deja de ser pesimista.

## Con el ordenador: cuándo explota y′ = t² + y²

El capítulo 1 citó y′ = t² + y² como ejemplo de ecuación sin primitiva elemental. Desde y(0) = 0, su solución sale despacio (y ≈ t³/3 al principio, porque y² es despreciable) y después, cuando y² empieza a pesar, crece más deprisa que la de y′ = y², porque además t² empuja. Tiene que explotar, y la pregunta es cuándo. Integrar hasta que el número sea enorme no sirve: cerca de la pared los pasos de cualquier método son demasiado grandes para una función que se va a infinito, y el error es incontrolable.

El truco es cambiar de variable cuando y se hace grande. Con u = 1/y, la regla de la cadena da u′ = −y′/y² = −(t² + y²)/y² = −1 − t²·u². La nueva ecuación es tan inocente como la vieja, pero su solución, en lugar de irse a infinito, **cruza el cero** justo en el instante de la explosión, y lo hace con pendiente −1: una función lisa que cualquier método sigue sin problema. Se integra y′ = t² + y² con Heun (capítulo 25 de *Cálculo*) mientras y ≤ 1, se cambia a u y se busca el cruce por cero interpolando el último paso.

```python
def heun_paso(f, t, y, h):
    k1 = f(t, y)
    k2 = f(t + h, y + h * k1)
    return y + h * (k1 + k2) / 2


def instante_explosion(h):
    t, y = 0.0, 0.0
    while y <= 1.0:
        y, t = heun_paso(f_riccati, t, y, h), t + h
    u, f_inversa = 1 / y, lambda t, u: -1 - t * t * u * u
    while True:
        u_nueva = heun_paso(f_inversa, t, u, h)
        if u_nueva <= 0:
            return t + h * u / (u - u_nueva)
        u, t = u_nueva, t + h


for h in (1e-2, 1e-3, 1e-4):
    print(h, round(instante_explosion(h), 7))
```

```text
0.01 2.0031639
0.001 2.0031475
0.0001 2.0031474
```

Al dividir el paso entre diez, la respuesta gana unas dos cifras, como corresponde a un método de orden 2, y se queda en t ≈ 2,003147 s. Es el valor que dan las tablas para esta ecuación (que se puede escribir con funciones de Bessel), y se ha obtenido sin saber nada de Bessel: con el teorema de Picard para saber que la solución existe y es única hasta la pared, con la continuación para saber que la pared es una explosión y no otra cosa, y con un cambio de variable para mirar a infinito desde el otro lado.

```python
print(abs(instante_explosion(1e-4) - 2.003147) < 1e-6)  # => True
```

## Resumen

- El **campo de pendientes** da la pendiente de la solución en cada punto (t, y); en una ecuación no autónoma cambia de columna a columna. Las **isoclinas**, f(t, y) = m, son las curvas de pendiente constante: una forma rápida de dibujarlo, y a veces son soluciones (la recta v = t − τ del RC con rampa).
- f es **lipschitziana** en y si |f(t, y1) − f(t, y2)| ≤ L·|y1 − y2|. Basta con que ∂f/∂y esté acotada. √|y| no lo es cerca de 0.
- **Teorema de Picard**: con f continua y lipschitziana en un rectángulo, hay una única solución durante un tiempo h = mín(a, b/M). Sin Lipschitz, solo con continuidad, hay solución (Peano) pero puede no ser única.
- La **iteración de Picard**, y_(n+1) = y0 + ∫ f(s, y_n), es la demostración y un algoritmo: para y′ = y da las sumas de Taylor de e^t; su error baja como Lⁿ·hⁿ⁺¹/(n + 1)!.
- y′ = √|y| desde 0 tiene infinitas soluciones; un simulador escoge una según el redondeo. Al revés en el tiempo es el depósito de Torricelli: su pasado no está determinado.
- Una ecuación lisa pero no lineal puede **explotar** en tiempo finito: y′ = y² en t = 1/y0, y′ = t² + y² desde 0 en t ≈ 2,003147. Las lineales nunca explotan; una solución que deja de existir lo hace yéndose a infinito.
- **Grönwall**: dos soluciones se separan como mucho como |y0 − z0|·e^(L·t). Garantiza la dependencia continua en tiempos acotados; el signo de ∂f/∂y, no su tamaño, decide si de verdad se separan.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Garantiza el teorema de Picard solución única para (a) y′ = |y| con y(0) = 0; (b) y′ = y^(1/3) con y(0) = 0; (c) y′ = y^(1/3) con y(0) = 1; (d) y′ = t·sen y con y(0) = 3?</summary>

(a) Sí: |y| no es derivable en 0, pero es lipschitziana con L = 1 (||y1| − |y2|| ≤ |y1 − y2|, la desigualdad triangular). La única solución es y = 0. (b) No: el cociente |y^(1/3) − 0|/|y − 0| = |y|^(−2/3) crece sin límite cerca de 0. Y de hecho hay más de una solución: y = 0 e y = (2t/3)^(3/2), cuya derivada es (2t/3)^(1/2) = y^(1/3). (c) Sí: cerca de y = 1 la derivada (1/3)·y^(−2/3) está acotada, y el teorema da solución única durante un tiempo; como la solución crece y se aleja de 0, de hecho es única para todo t ≥ 0. (d) Sí, y en todo el eje: |∂f/∂y| = |t·cos y| ≤ |t|, acotada en cada intervalo [−T, T], con la misma L para todos los y. Las rectas y = k·π son soluciones (sen y = 0), así que la solución que empieza en 3 queda atrapada entre 0 y π: no puede cruzar esas rectas sin violar la unicidad.

```python
alternativa = lambda t: (2 * t / 3) ** 1.5
print(residuo(alternativa, lambda t, y: y ** (1 / 3), [0.5, 1.0, 2.0]) < 1e-8)  # => True
print(0 < euler(lambda t, y: t * math.sin(y), 0.0, 3.0, 0.001, 5000) < math.pi)  # => True
```
</details>

<details class="ej" markdown="1">
<summary>2. Programa la iteración de Picard exacta para y′ = 2·t·y con y(0) = 1. ¿Qué polinomios salen? ¿De qué función son las sumas parciales?</summary>

Ahora hay que multiplicar por 2t antes de integrar: multiplicar un polinomio por t es correr sus coeficientes una posición, y luego se multiplica por 2.

```python
def picard_gauss(n):
    y = [Fraction(1)]
    for _ in range(n):
        y = integrar([Fraction(0)] + [2 * c for c in y])
        y[0] += 1
    return y


print([str(c) for c in picard_gauss(3)])  # => ['1', '0', '1', '0', '1/2', '0', '1/6']
```

Los coeficientes no nulos son 1, 1, 1/2, 1/6 en las potencias t⁰, t², t⁴, t⁶: es 1 + t² + t⁴/2! + t⁶/3!, la serie de e^(t²), que es la solución (sepárala: dy/y = 2t·dt, ln y = t²). Cada iteración añade un término de la serie de Taylor, como en y′ = y.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: un integrador de una simulación de circuitos te devuelve 10³⁰⁰ voltios en un nudo al cabo de 2 ms. ¿Cómo distingues entre un circuito que de verdad es inestable (crece exponencialmente), un modelo que explota en tiempo finito y un método numérico inestable?</summary>

Las tres cosas dejan huellas distintas, y se distinguen cambiando el paso y mirando la forma del crecimiento:

- **Método inestable** (como Euler con h > 2τ en el capítulo 25 de *Cálculo*): el resultado cambia mucho al cambiar el paso, y suele oscilar de signo de un paso al siguiente. Con un paso diez veces menor, desaparece.
- **Circuito inestable** (un polo en el semiplano derecho, un oscilador sin limitación): la curva no depende del paso cuando este es pequeño, y crece como e^(λ·t), así que el logaritmo de la tensión crece en línea recta. Tarda un tiempo infinito en llegar a infinito; 10³⁰⁰ significa que llevas simulando muchas constantes de tiempo.
- **Explosión en tiempo finito** (un modelo no lineal, como y′ = y²): tampoco depende del paso, pero el logaritmo crece cada vez más deprisa, y el instante en que se dispara converge a un valor fijo al afinar el paso, como el 2,003147 de «Con el ordenador». Con 1/y (o 1/|tensión|) se ve una recta que cruza el cero.

```python
def crecimiento(f, y0, h, t_final):
    ys = euler_lista(f, 0.0, y0, h, round(t_final / h))
    return [round(math.log10(abs(ys[round(t / h)])), 2) for t in (0.2, 0.4, 0.6)]


print(crecimiento(lambda t, y: 10 * y, 1.0, 1e-4, 0.6))  # => [0.87, 1.74, 2.6]
print(crecimiento(lambda t, y: y * y, 1.4, 1e-4, 0.6))  # => [0.29, 0.5, 0.94]
```

En el primero, los logaritmos suben lo mismo en cada tramo (0,87 por cada 0,2 s): crecimiento exponencial. En el segundo, cada tramo sube más que el anterior (0,21 y luego 0,44): la pared de 1/1,4 ≈ 0,714 s está cerca. En un caso real, el primer sospechoso es casi siempre el modelo: un diodo o un transistor con una exponencial sin limitar se comporta como el segundo.
</details>
