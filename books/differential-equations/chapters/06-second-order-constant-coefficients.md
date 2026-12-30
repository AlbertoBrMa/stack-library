# Ecuaciones de segundo orden con coeficientes constantes

Un condensador que se carga a través de una resistencia nunca se pasa de la tensión de la fuente: se acerca cada vez más despacio, como todas las ecuaciones de primer orden de la parte I. Pon una bobina en serie y la tensión sube por encima de la fuente, vuelve a bajar y oscila. Golpea con el dedo un electrolítico alto sujeto solo por sus patillas y vibra cientos de veces por segundo. La suspensión de un coche, el brazo de un disco duro, la aguja de un galvanómetro: todos se pasan y vuelven, o no, según cuánto rozamiento tengan. Ninguna ecuación de primer orden con coeficientes constantes puede oscilar. Hace falta una de **segundo orden**.

El capítulo 16 de *Circuitos* resolvió el RLC probando con una exponencial y separando tres casos, y el 23 de *Álgebra lineal* lo escribió como **x**′ = A·**x** y lo resolvió con autovalores y con la exponencial de una matriz. Aquí vas a ver por qué aquel truco de la exponencial no es un truco: de dónde sale, por qué da **todas** las soluciones y de dónde sale el término t·e^(rt) del caso crítico, que allí apareció sin explicación. Después medirás la energía que se pierde en cada caso (con un resultado que sorprende), aprenderás a medir ω0 y ζ en un sistema que vibra y verás que cualquier ecuación de orden n se convierte en un sistema de primer orden, que es lo único que saben integrar los métodos de la parte I y todos los de la parte IV.

## Dos leyes de primer orden, una ecuación de segundo

El RLC de referencia: una fuente V, R, L = 10 mH y C = 1 µF en serie. Sus dos leyes son de primer orden, una por cada elemento que guarda energía (capítulo 16 de *Circuitos*):

```text
L·di/dt = V − R·i − v        (Kirchhoff de tensiones)
C·dv/dt = i                  (el condensador)
```

Sustituyendo i = C·v′ en la primera aparece una sola ecuación para v, con la derivada de la derivada:

```text
L·C·v″ + R·C·v′ + v = V
```

Un muelle hace lo mismo con otras letras. Una masa m colgada de un muelle de rigidez k, con un amortiguador viscoso que frena con una fuerza b·x′, cumple Newton, m·x″ = F − k·x − b·x′:

```text
m·x″ + b·x′ + k·x = F
```

Es la misma ecuación: L hace de masa (la inercia de la corriente), R de amortiguador, 1/C de rigidez del muelle y la carga del condensador, q = C·v, de posición. La analogía no es un adorno: todo lo de este capítulo vale para los dos, y para el motor con su eje elástico, el edificio con su terremoto o la planta térmica con dos capacidades.

Las dos se escriben de la misma forma dividiendo por el primer coeficiente y poniendo nombre a los dos números que quedan:

```text
y″ + 2ζ·ω0·y′ + ω0²·y = ω0²·u(t)        ω0 = √(a0/a2)     ζ = a1/(2·√(a0·a2))
```

para a2·y″ + a1·y′ + a0·y. La **pulsación natural** ω0 es la de la oscilación sin rozamiento; el **factor de amortiguamiento** ζ, adimensional, compara el rozamiento con el que hace falta para no oscilar. En el RLC, ω0 = 1/√(LC) y ζ = (R/2)·√(C/L); en el muelle, ω0 = √(k/m) y ζ = b/(2·√(k·m)). Con números:

```python
import cmath
import math

L, C = 10e-3, 1e-6


def parametros(a2, a1, a0):
    """ω0 y ζ de a2·y″ + a1·y′ + a0·y = (lo que sea)."""
    return math.sqrt(a0 / a2), a1 / (2 * math.sqrt(a0 * a2))


for r in (20, 200, 1000):
    w0, zeta = parametros(L * C, r * C, 1.0)
    print(r, round(w0), round(zeta, 3))
```

```text
20 10000 0.1
200 10000 1.0
1000 10000 5.0
```

Los tres RLC de referencia tienen la misma ω0 = 10⁴ rad/s (1,59 kHz) y ζ de 0,1, 1 y 5. El segundo sistema de este capítulo es el **electrolítico sobre sus patillas** del capítulo 4 de *Fiabilidad y reparación*: un condensador alto es una masa sujeta por dos alambres que se doblan, un muelle. Para tener números, supón una masa de 10 g, una rigidez de 9 kN/m (9 N por milímetro de desplazamiento de la cabeza) y un amortiguamiento de 0,38 N·s/m; son valores de ejemplo del orden de los de un electrolítico grande, no medidos (al final del capítulo aprenderás a medirlos). Y el tercero, la **planta térmica de referencia** con sus dos constantes de tiempo, G(s) = 5/((300·s + 1)(15·s + 1)) K/W: multiplicando los dos factores, su ecuación es 4500·T″ + 315·T′ + T = 5·P, con T la subida de temperatura en kelvin y P la potencia en vatios.

```python
M, K, B = 0.010, 9000.0, 0.38
w0, zeta = parametros(M, B, K)
print(round(w0 / (2 * math.pi), 1), round(zeta, 4))  # => 151.0 0.02
w0, zeta = parametros(4500.0, 315.0, 1.0)
print(round(1 / w0, 2), round(zeta, 3))  # => 67.08 2.348
```

El electrolítico vibra a 151 Hz con ζ = 0,02, muy poco amortiguado; la planta térmica tiene ζ = 2,35: un sistema de segundo orden que nunca oscila. Que una ecuación sea de segundo orden no significa que oscile; significa que puede hacerlo.

## Dos condiciones iniciales

Una ecuación de primer orden necesita un dato para arrancar, y(0); con la de segundo orden no basta. Un condensador a 1 V puede estar quieto o con la corriente de la bobina empujándolo: el futuro es distinto. Hacen falta **dos** datos, y(0) e y′(0), que en el RLC son v(0) e i(0) = C·v′(0), y en el muelle la posición y la velocidad iniciales.

La razón es la de la sección anterior leída al revés. La ecuación de segundo orden es un sistema de dos ecuaciones de primer orden para el estado (i, v), y el teorema de Picard (capítulo 2) garantiza para ese sistema una solución, y solo una, por cada estado inicial. Las hipótesis se cumplen sin esfuerzo: el lado derecho es lineal, y una función lineal es lipschitziana con la constante de su matriz. Así que dos condiciones iniciales determinan la solución, y menos no.

Para integrar sistemas hace falta un método. El RK4 de paso fijo del capítulo 5, en la versión más corta, con tuplas:

```python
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


def rlc(r, fuente=1.0):
    def f(t, estado):
        i, v = estado
        return ((fuente - r * i - v) / L, i / C)
    return f


quieto = rk4(rlc(20, 0.0), 0.0, (0.0, 1.0), 1e-6, 1000)
empujado = rk4(rlc(20, 0.0), 0.0, (10e-3, 1.0), 1e-6, 1000)
print(round(quieto[300][1][1], 4), round(empujado[300][1][1], 4))  # => -0.7201 -0.604
```

El mismo condensador a 1 V, sin fuente: si la corriente empieza en cero, a los 300 µs está a −0,72 V; si empieza con 10 mA, a −0,60 V.

La ecuación sin fuente (V = 0) es **lineal y homogénea**, y eso tiene una consecuencia que se usa en todo el capítulo: si y₁ e y₂ son soluciones, cualquier combinación c₁·y₁ + c₂·y₂ también lo es, porque las derivadas de una suma son la suma de las derivadas. Comprobado con las dos soluciones de antes: 3·`quieto` + 2·(`empujado` − `quieto`) tiene que ser la solución que parte de v = 3 V e i = 20 mA.

```python
combinado = rk4(rlc(20, 0.0), 0.0, (20e-3, 3.0), 1e-6, 1000)
desvio = max(abs(3 * p[1][1] + 2 * (q[1][1] - p[1][1]) - s[1][1])
             for p, q, s in zip(quieto, empujado, combinado))
print(desvio < 1e-9)  # => True
```

Juntando las dos ideas: las soluciones de la homogénea forman un **espacio vectorial de dimensión 2** (capítulo 10 de *Álgebra lineal*). Cada solución queda fijada por su estado inicial (y(0), y′(0)), que es un vector de dos componentes, y el estado inicial de una combinación es la combinación de los estados iniciales. Basta encontrar **dos** soluciones independientes; todas las demás son combinaciones suyas.

## Por qué probar con una exponencial

¿Qué funciones conservan su forma al derivarlas? Las exponenciales: (e^(rt))′ = r·e^(rt). Si y = e^(rt), los tres términos de la ecuación homogénea son múltiplos de la misma función, y

```text
y″ + 2ζω0·y′ + ω0²·y = (r² + 2ζω0·r + ω0²)·e^(rt) = p(r)·e^(rt)
```

Como e^(rt) nunca se anula, e^(rt) es solución si y solo si r es raíz del **polinomio característico** p(r) = r² + 2ζω0·r + ω0². Es lo que hizo el capítulo 16 de *Circuitos*. Pero de ahí no se deduce que no haya otras soluciones, ni qué hacer cuando la raíz es doble. Hay un argumento que responde a las dos cosas sin adivinar nada.

Llama D al operador «derivar»: D·y = y′. La ecuación es (D² + 2ζω0·D + ω0²)·y = 0, y el polinomio en D se factoriza como el polinomio en r, (D − r₁)(D − r₂)·y = 0, porque D conmuta consigo mismo y con los números (con coeficientes que dependieran de t, no). Una ecuación de segundo orden es entonces **dos de primer orden en cadena**. Llama w = (D − r₂)·y = y′ − r₂·y. Entonces:

1. (D − r₁)·w = 0, es decir, w′ = r₁·w: es lineal de primer orden y sus soluciones son w = A·e^(r₁t), todas (capítulo 3).
2. y′ − r₂·y = A·e^(r₁t): otra lineal de primer orden, que se resuelve con el factor integrante e^(−r₂t) (capítulo 3): (y·e^(−r₂t))′ = A·e^((r₁ − r₂)t).

Integrando el paso 2 aparecen los dos casos, sin adivinar ninguno:

- Si r₁ ≠ r₂, la integral es A·e^((r₁ − r₂)t)/(r₁ − r₂) + B, y y = A′·e^(r₁t) + B·e^(r₂t), con A′ = A/(r₁ − r₂).
- Si r₁ = r₂ = r, la integral de A·e⁰ = A es A·t + B, y **y = (A·t + B)·e^(rt)**. El factor t sale de integrar una constante.

Como los dos pasos dan todas las soluciones de cada ecuación de primer orden, esto son **todas** las soluciones de la de segundo, con dos constantes libres, como pedía la sección anterior. Las raíces son r = −ζω0 ± ω0·√(ζ² − 1): reales y distintas si ζ > 1, dobles si ζ = 1 y complejas conjugadas, −σ ± j·ωd con σ = ζω0 y ωd = ω0·√(1 − ζ²), si ζ < 1. En el caso complejo, la fórmula de Euler (capítulo 19 de *Cálculo*) convierte la combinación de e^((−σ ± jωd)t) en e^(−σt)·(c₁·cos ωd·t + c₂·sin ωd·t): una oscilación que se apaga.

Con y(0) = y0 e y′(0) = dy0, las constantes salen de dos ecuaciones lineales. Para raíces distintas, A + B = y0 y r₁·A + r₂·B = dy0, de donde A = (dy0 − r₂·y0)/(r₁ − r₂); con raíz doble, B = y0 y A = dy0 + σ·y0. Con `cmath`, la fórmula de raíces distintas vale también para las complejas: la parte imaginaria se cancela entre conjugadas.

```python
def libre(zeta, w0, y0, dy0, t):
    """Solución de y″ + 2ζω0·y′ + ω0²·y = 0 con y(0) = y0 e y′(0) = dy0."""
    sigma = zeta * w0
    if abs(zeta - 1) < 1e-12:
        return (y0 + (dy0 + sigma * y0) * t) * math.exp(-sigma * t)
    raiz = cmath.sqrt(sigma * sigma - w0 * w0)
    r1, r2 = -sigma + raiz, -sigma - raiz
    a = (dy0 - r2 * y0) / (r1 - r2)
    return (a * cmath.exp(r1 * t) + (y0 - a) * cmath.exp(r2 * t)).real
```

¿Es el caso crítico de verdad el límite de los otros dos? Con ζ = 1 ± ε, las dos raíces son distintas y muy próximas, y (e^(r₁t) − e^(r₂t))/(r₁ − r₂) es un cociente incremental que tiende a la derivada de e^(rt) respecto a r, que es t·e^(rt). La respuesta al escalón del RLC en t = 0,5 ms, acercándose a ζ = 1 por los dos lados:

```python
W0 = 1 / math.sqrt(L * C)
for eps in (1e-2, 1e-4, 1e-6):
    print(eps, round(1 + libre(1 + eps, W0, -1.0, 0.0, 0.5e-3), 7), round(1 + libre(1 - eps, W0, -1.0, 0.0, 0.5e-3), 7))
print(round(1 + libre(1.0, W0, -1.0, 0.0, 0.5e-3), 7))  # => 0.9595723
```

```text
0.01 0.9567649 0.9623797
0.0001 0.9595442 0.9596004
1e-06 0.959572 0.9595726
```

Por encima y por debajo, la respuesta se acerca a 0,9595723, la del término t·e^(rt). La solución depende de forma continua de ζ, como predice la dependencia continua del capítulo 2; lo único que cambia de golpe en ζ = 1 es la **fórmula**. Ese 1 + libre(…, −1, 0, t) es la respuesta al escalón: con la fuente constante, v = V más una solución de la homogénea que parte de v(0) − V = −1 V y v′(0) = i(0)/C = 0, la misma descomposición del capítulo 23 de *Álgebra lineal*.

## Los tres casos, medidos

La fórmula, contra RK4 con paso de 1 µs, para los tres RLC con el escalón de 1 V desde el reposo:

```python
for r in (20, 200, 1000):
    zeta = r / 2 * math.sqrt(C / L)
    tray = rk4(rlc(r), 0.0, (0.0, 0.0), 1e-6, 2000)
    error = max(abs(v - (1 + libre(zeta, W0, -1.0, 0.0, t))) for t, (i, v) in tray)
    print(r, error < 1e-8, round(1 + libre(zeta, W0, -1.0, 0.0, 0.5e-3), 4))
```

```text
20 True 0.9014
200 True 0.9596
1000 True 0.3903
```

Coinciden en 8 cifras durante 2 ms. Los 0,9596 V del crítico y los 0,3903 V del sobreamortiguado son los del capítulo 16 de *Circuitos* y del 23 de *Álgebra lineal*; el pico del subamortiguado, 1,7292 V a los 315,7 µs, también sale (ejercicio 2).

![Gráfica de la tensión del condensador en voltios, de 0 a 1,8, frente al tiempo, de 0 a 2 milisegundos, para un escalón de 1 voltio en los tres RLC de referencia. En azul, R de 20 ohmios con zeta 0,1: sube hasta 1,73 voltios a los 0,32 milisegundos, baja hasta 0,47 y sigue oscilando alrededor de 1 con picos cada vez menores, 1,39 y 1,2; una línea discontinua gris, la envolvente 1 más e elevado a menos sigma t, toca cada pico. En negro, R de 200 ohmios con zeta 1: sube sin pasarse y está prácticamente en 1 voltio a los 0,6 milisegundos. En amarillo, R de 1000 ohmios con zeta 5: sube despacio, como una exponencial de primer orden, y a los 2 milisegundos va por 0,87 voltios.](figures/06-ode-rlc-cases.svg "El escalón de 1 V en los tres RLC de referencia: subamortiguado, crítico y sobreamortiguado")

¿Cuál llega antes? Depende de qué signifique «llegar». Un criterio habitual es el **tiempo de establecimiento**: el último instante en que la salida está fuera de una banda del 2 % alrededor del valor final.

```python
def establecimiento(zeta, banda=0.02, h=1e-6, t_fin=10e-3):
    ultimo = 0.0
    for k in range(round(t_fin / h) + 1):
        if abs(libre(zeta, W0, -1.0, 0.0, k * h)) > banda:
            ultimo = k * h
    return ultimo


print([round(establecimiento(r / 2 * math.sqrt(C / L)) * 1e3, 2) for r in (20, 200, 1000)])  # => [3.84, 0.58, 3.88]
```

El crítico se establece en 0,58 ms, seis veces antes que los otros dos. El subamortiguado, que sube más deprisa, tarda 3,84 ms en dejar de oscilar fuera de la banda, porque su envolvente se apaga con σ = ζω0 = 1000 s⁻¹; el sobreamortiguado, 3,88 ms, porque su raíz lenta, −1010 s⁻¹, le da una constante de tiempo de 0,99 ms. Esa raíz lenta merece una mirada: con ζ grande, r = −ζω0 + ω0·√(ζ² − 1) ≈ −ω0/(2ζ), y la constante de tiempo es 2ζ/ω0 = R·C = 1 ms. **Un segundo orden muy amortiguado se comporta como un RC**: la bobina apenas importa, salvo en los primeros microsegundos, donde la raíz rápida (−99.000 s⁻¹) impone que la corriente no salte. La planta térmica, con ζ = 2,35, es un caso intermedio, como verás en la última sección.

## La energía que se disipa

En el RLC sin fuente, la energía almacenada es E = ½·L·i² + ½·C·v². Su derivada, usando las dos leyes de la primera sección:

```text
dE/dt = L·i·i′ + C·v·v′ = i·(−R·i − v) + v·i = −R·i²
```

La energía nunca crece (R·i² ≥ 0) y baja exactamente al ritmo que la resistencia la convierte en calor. Es la versión de un circuito de la ley de conservación de la energía, y es la herramienta de las **funciones de Lyapunov** del capítulo 11: una cantidad que solo puede bajar demuestra que el sistema se para sin resolver la ecuación. Con R = 0, dE/dt = 0: el LC conserva su energía y oscila para siempre, la propiedad que el capítulo 17 exigirá a los métodos numéricos que integran mucho tiempo.

![Gráfica de energía en microjulios, de 0 a 0,5, frente al tiempo, de 0 a 2 milisegundos, para el RLC de 20 ohmios con el condensador cargado a 1 voltio y sin corriente al principio. En azul, la energía del condensador: empieza en 0,5, cae a cero, sube a 0,27, cae a cero, y así con picos cada vez menores. En amarillo, la de la bobina: empieza en cero y sube a 0,37 cuando la del condensador es nula, alternándose con ella. En negro, la suma: baja en escalones redondeados, con tramos casi planos cuando la corriente pasa por cero y la resistencia no disipa, y tramos de bajada cuando la corriente es máxima; pasa por 0,27 a los 0,3 milisegundos y por 0,14 a los 0,6.](figures/06-ode-rlc-energy.svg "La energía del RLC de 20 Ω va y viene entre el condensador y la bobina, y la resistencia se queda una parte en cada vuelta")

Ahora con fuente: el escalón de 1 V carga el condensador desde 0. Al final hay ½·C·V² = 0,5 µJ almacenados. ¿Cuánto ha entregado la fuente y cuánto se ha quedado la resistencia? Para medirlo, añade al estado dos variables más, la energía entregada (su derivada es V·i) y la disipada (R·i²), y deja que RK4 las integre junto con el circuito:

```python
def rlc_energias(r, fuente=1.0):
    def f(t, estado):
        i, v, entregada, disipada = estado
        return ((fuente - r * i - v) / L, i / C, fuente * i, r * i * i)
    return f


for r in (20, 200, 1000):
    i, v, entregada, disipada = rk4(rlc_energias(r), 0.0, (0.0,) * 4, 1e-6, 20000)[-1][1]
    print(r, round(entregada * 1e6, 4), round((C * v * v + L * i * i) / 2 * 1e6, 4), round(disipada * 1e6, 4))
```

```text
20 1.0 0.5 0.5
200 1.0 0.5 0.5
1000 1.0 0.5 0.5
```

La fuente entrega 1 µJ y la resistencia se queda 0,5 µJ, **la mitad, sea cual sea R**. No es casualidad y no hace falta resolver la ecuación para saberlo. La fuente es constante, así que la energía que entrega es V·∫i·dt = V·q, con q la carga que ha pasado, que al final es C·V: entrega C·V². El condensador se queda ½·C·V² y la bobina, con la corriente otra vez en cero, nada. El resto, ½·C·V², tiene que haberse disipado. R solo decide **cómo**: con 20 Ω, en muchas oscilaciones; con 1000 Ω, de una vez. La única condición es R > 0, porque con R = 0 no habría forma de llegar al equilibrio.

Este resultado tiene consecuencias prácticas. Cargar el condensador de entrada de una fuente o el bus de un variador desde una tensión fija desperdicia siempre la mitad de la energía, y la resistencia de precarga que limita la corriente de arranque no lo evita: solo reparte el calor en más tiempo (ejercicio 3).

## Cualquier orden es un sistema de primer orden

El camino de la primera sección se puede recorrer al revés con cualquier ecuación. Una de orden n,

```text
y⁽ⁿ⁾ = g(t, y, y′, …, y⁽ⁿ⁻¹⁾)
```

se convierte en un sistema de n ecuaciones de primer orden tomando como estado el vector **x** = (y, y′, …, y⁽ⁿ⁻¹⁾). Cada componente es la derivada de la anterior, y la última la da la ecuación: x₁′ = x₂, x₂′ = x₃, …, xₙ′ = g(t, x₁, …, xₙ). Es una receta mecánica, y con ella los integradores de primer orden de la parte I, y los de la parte IV, sirven para todo. En Python, una función que fabrica el sistema a partir de g:

```python
def de_orden_n(g):
    """El sistema de primer orden equivalente a y⁽ⁿ⁾ = g(t, y, y′, …, y⁽ⁿ⁻¹⁾)."""
    def f(t, estado):
        return tuple(estado[1:]) + (g(t, *estado),)
    return f


def termica(t, temp, dtemp, potencia=1.0):
    """4500·T″ + 315·T′ + T = 5·P, despejada la derivada más alta."""
    return (5.0 * potencia - temp - 315.0 * dtemp) / 4500.0


def termica_exacta(t):
    return 5 * (1 - (300 * math.exp(-t / 300) - 15 * math.exp(-t / 15)) / 285)


tray = rk4(de_orden_n(termica), 0.0, (0.0, 0.0), 1.0, 1800)
print(max(abs(y[0] - termica_exacta(t)) for t, y in tray) < 1e-6)  # => True
t63 = next(t for t, y in tray if y[0] >= 5 * (1 - math.exp(-1)))
print(round(tray[300][1][0], 3), round(5 * (1 - math.exp(-1)), 3), t63)  # => 3.064 3.161 316.0
```

Con 1 W, el disipador acaba 5 K por encima del ambiente. La fórmula exacta sale de las dos raíces, −1/300 y −1/15 s⁻¹, con las constantes ajustadas a T(0) = 0 y T′(0) = 0 (ejercicio 2). El modelo de dos polos llega al 63 % del valor final a los 316 s, no a los 300 del modelo de un solo polo de la parte I: el polo rápido de 15 s, la capacidad térmica de la propia cápsula, añade unos 15 s de retraso aparente. Es la forma de S de la respuesta al escalón que el capítulo 19 de *Señales y control* aproxima con un primer orden más un tiempo muerto θ = 15 s.

Dos detalles de la receta que importan en la práctica:

- **El estado no es único.** Para el RLC, (v, v′) y (i, v) son igual de válidos, porque i = C·v′. Los del circuito, (i, v), son mejores: son las magnitudes que no pueden saltar (la corriente de una bobina y la tensión de un condensador), y tienen escalas parecidas. En (v, v′), con v del orden de 1 V y v′ del orden de 10⁴ V/s, un control de error que trate igual las dos componentes (capítulo 15) se equivocaría por un factor diez mil.
- **La condición inicial pasa a ser un vector.** El estado inicial (y(0), y′(0), …) es lo que pide cualquier integrador. Una ecuación de orden 3 necesita tres datos.

!!! nota "Lo mismo con scipy"
    `scipy.integrate.solve_ivp`, el integrador estándar de Python, solo acepta sistemas de primer orden: hay que darle la función del estado, como aquí. Con el RLC de 20 Ω y el método `RK45` (Dormand-Prince, capítulo 15), con tolerancias estrictas:

    ```py
    from scipy.integrate import solve_ivp

    L, C, R = 10e-3, 1e-6, 20.0


    def rlc(t, estado):
        i, v = estado
        return [(1.0 - R * i - v) / L, i / C]


    sol = solve_ivp(rlc, (0.0, 2e-3), [0.0, 0.0], method="RK45", rtol=1e-8, atol=1e-10,
                    dense_output=True)
    print(sol.status, sol.nfev, len(sol.t))
    print(round(float(sol.sol(315.7e-6)[1]), 4))
    ```

    ```text
    0 1028 169
    1.7292
    ```

    Con scipy 1.18.1: 168 pasos de tamaño variable y 1028 evaluaciones de la función, frente a las 8000 del RK4 de paso fijo de este capítulo para los mismos 2 ms, y el pico de 1,7292 V. Cómo elige el paso es el tema del capítulo 15.

## Con el ordenador: medir ω0 y ζ de un golpe

Los números del electrolítico eran supuestos. En un aparato real se miden: se golpea el componente y se registra su vibración con un acelerómetro o un vibrómetro láser. Lo que se ve es la respuesta libre, una oscilación que se apaga como e^(−σt), y de ella se sacan σ y ωd y, con ellos, ζ y ω0.

La herramienta clásica es el **decremento logarítmico**. Dos picos seguidos están separados un periodo Td = 2π/ωd, y la envolvente cae en ese tiempo un factor e^(−σ·Td). Su logaritmo, δ = ln(x_k/x_(k+1)) = σ·Td = 2πζ/√(1 − ζ²), depende solo de ζ, que se despeja: ζ = δ/√(4π² + δ²). Con dos picos se puede hacer; con ruido, mejor usar todos: el logaritmo de los picos frente a su número es una recta de pendiente −δ, y su ajuste por mínimos cuadrados (capítulo 13 de *Álgebra lineal*) promedia el ruido de cada uno.

La medida sintética: el golpe deja la cabeza del condensador en reposo con una velocidad de 0,05 m/s, se muestrea el desplazamiento a 10 kHz durante 0,2 s y se le suma ruido gaussiano de 0,5 µm.

```python
import random

w0_real, zeta_real = parametros(M, B, K)
gen = random.Random(2026)
FS = 10_000
medida = [libre(zeta_real, w0_real, 0.0, 0.05, n / FS) * 1e6 + gen.gauss(0, 0.5) for n in range(2000)]


def picos(x, umbral, ventana=15):
    """Máximos locales en ±ventana muestras que pasan del umbral."""
    return [n for n in range(ventana, len(x) - ventana)
            if x[n] > umbral and x[n] == max(x[n - ventana:n + ventana + 1])]


def recta(xs, ys):
    """Pendiente y ordenada de la recta de mínimos cuadrados."""
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    pendiente = (sum((x - mx) * (y - my) for x, y in zip(xs, ys))
                 / sum((x - mx) ** 2 for x in xs))
    return pendiente, my - pendiente * mx


p = picos(medida, 5.0)
k = list(range(len(p)))
periodo, _ = recta(k, [n / FS for n in p])
delta = -recta(k, [math.log(medida[n]) for n in p])[0]
zeta_est = delta / math.sqrt(4 * math.pi ** 2 + delta ** 2)
w0_est = 2 * math.pi / periodo / math.sqrt(1 - zeta_est ** 2)
print(len(p), round(w0_est / (2 * math.pi), 1), round(zeta_est, 4))  # => 20 151.1 0.019
d2 = math.log(medida[p[0]] / medida[p[1]])
print(round(d2 / math.sqrt(4 * math.pi ** 2 + d2 ** 2), 4))  # => 0.0218
```

![Gráfica del desplazamiento de la cabeza del electrolítico en micrómetros, de menos 60 a 60, frente al tiempo, de 0 a 200 milisegundos. En azul, la medida sintética con ruido: una oscilación de unos 151 hercios que empieza en 52 micrómetros y se apaga hasta quedar enterrada en el ruido hacia los 180 milisegundos. Veinte puntos negros marcan los picos positivos que pasan del umbral de 5 micrómetros, el último hacia los 128 milisegundos. Dos curvas amarillas discontinuas, simétricas, son la envolvente exponencial ajustada a esos picos, que baja de 52 micrómetros a unos 2 al final.](figures/06-ode-ring-down.svg "La respuesta libre del electrolítico medida con ruido: el logaritmo de los picos es una recta de pendiente −δ")

Con los 20 picos que pasan del umbral (diez veces el ruido), la frecuencia sale 151,1 Hz y el amortiguamiento 0,019, frente a los 151,0 Hz y 0,020 de verdad; con solo los dos primeros picos, 0,0218: un 9 % de error. El umbral importa: por debajo de unos pocos micrómetros, el ruido mueve los picos tanto como la envolvente y el logaritmo amplifica ese error (el logaritmo de un número pequeño y ruidoso es muy ruidoso). La frecuencia, en cambio, se mide muy bien: los picos están igual de separados aunque su altura tenga ruido, y la recta del tiempo de los picos promedia el error de cuantificar cada uno a la muestra más cercana (0,1 ms sobre un periodo de 6,6 ms).

Con ω0 y ζ medidos, el modelo m·x″ + b·x′ + k·x = F queda completo con una sola medida más, la masa (una balanza): k = m·ω0² y b = 2ζ·√(k·m). Es la forma en que se caracteriza cualquier cosa que vibra, del cristal de cuarzo de un reloj a la estructura de un edificio. El capítulo 7 usará estos números para ver qué le pasa al condensador cuando la placa vibra justo a 151 Hz.

## Resumen

- Dos elementos que guardan energía dan una ecuación de segundo orden: el RLC (L·C·v″ + R·C·v′ + v = V) y la masa con muelle y amortiguador (m·x″ + b·x′ + k·x = F) son la misma, con L ↔ m, R ↔ b, 1/C ↔ k. La forma normalizada y″ + 2ζω0·y′ + ω0²·y = ω0²·u resume cada sistema en ω0 y ζ.
- Hacen falta **dos condiciones iniciales**, y(0) e y′(0): Picard aplicado al sistema de primer orden equivalente. Las soluciones de la homogénea forman un espacio vectorial de dimensión 2.
- Factorizando el operador, (D − r₁)(D − r₂)·y = 0, la ecuación de segundo orden son dos de primer orden en cadena. De ahí salen todas las soluciones: A·e^(r₁t) + B·e^(r₂t) con raíces distintas (complejas: una oscilación que se apaga) y (A·t + B)·e^(rt) con raíz doble, sin adivinar nada. El caso crítico es el límite continuo de los otros dos.
- El crítico se establece antes (0,58 ms frente a 3,84 y 3,88 ms en el RLC de referencia); un segundo orden muy amortiguado se comporta como un primer orden de constante 2ζ/ω0.
- La energía del RLC cumple dE/dt = −R·i² ≤ 0. Cargar un condensador desde una fuente constante disipa siempre ½·C·V², sea cual sea R (con R > 0).
- Cualquier ecuación de orden n es un sistema de n ecuaciones de primer orden con el estado (y, y′, …, y⁽ⁿ⁻¹⁾); conviene elegir variables físicas de escalas parecidas. Es lo que piden todos los integradores.
- ω0 y ζ se miden en la respuesta libre: el decremento logarítmico δ = 2πζ/√(1 − ζ²), ajustado a muchos picos, y la separación entre picos.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un sistema cumple 2·y″ + 8·y′ + 26·y = 0. Sin calcular la solución, ¿oscila? ¿Con qué frecuencia y en cuánto tiempo cae su amplitud a la mitad? ¿Qué cambiaría si el 8 fuera un 20?</summary>

Dividiendo por 2: y″ + 4·y′ + 13·y = 0, así que ω0 = √13 ≈ 3,61 rad/s y 2ζω0 = 4, ζ = 2/√13 ≈ 0,555. Como ζ < 1, oscila. Las raíces son −2 ± 3j: la envolvente cae como e^(−2t) y la oscilación tiene ωd = 3 rad/s (un periodo de 2,09 s). La amplitud se reduce a la mitad cuando e^(−2t) = 1/2, en t = ln 2/2 ≈ 0,35 s, es decir, en menos de un sexto de periodo: con ζ = 0,55 apenas se ve una oscilación (cada pico es e^(−2·2,09) ≈ 1,5 % del anterior).

Con 20 en lugar de 8: y″ + 10·y′ + 13·y = 0, ζ = 5/√13 ≈ 1,39 > 1. Raíces reales, −5 ± √12 ≈ −1,54 y −8,46: no oscila, y la constante de tiempo lenta es 1/1,54 ≈ 0,65 s, más lenta que la envolvente del caso anterior (0,5 s). Más rozamiento no siempre es más rápido.

</details>

<details class="ej" markdown="1">
<summary>2. Deduce, con la fórmula general de este capítulo, el tiempo y el valor del pico del RLC de 20 Ω ante el escalón, y la fórmula de la respuesta al escalón de la planta térmica de dos polos.</summary>

El pico es el primer instante, después de 0, en que v′ = 0. En el subamortiguado, la respuesta libre que parte de y(0) = −1 e y′(0) = 0 es y = −e^(−σt)·(cos ωd·t + (σ/ωd)·sin ωd·t), y su derivada, simplificando, y′ = (ω0²/ωd)·e^(−σt)·sin ωd·t: se anula en ωd·t = π. Así que t_pico = π/ωd y v_pico = 1 + e^(−σπ/ωd) = 1 + e^(−πζ/√(1 − ζ²)), la sobreoscilación del capítulo 9 de *Señales y control*.

```python
wd = W0 * math.sqrt(1 - 0.1 ** 2)
print(round(math.pi / wd * 1e6, 1), round(1 + libre(0.1, W0, -1.0, 0.0, math.pi / wd), 4), round(1 + math.exp(-math.pi * 0.1 / math.sqrt(0.99)), 4))  # => 315.7 1.7292 1.7292
```

Para la planta térmica, las raíces de 4500·r² + 315·r + 1 = 0 son r₁ = −1/300 y r₂ = −1/15, porque 4500·r² + 315·r + 1 = (300·r + 1)(15·r + 1). La respuesta a P = 1 W desde el reposo es T = 5 + A·e^(−t/300) + B·e^(−t/15) con T(0) = 0 y T′(0) = 0: A + B = −5 y A/300 + B/15 = 0, de donde B = −A/20, A = −5·20/19 = −5·300/285 y B = 5·15/285. Es la `termica_exacta` del capítulo, 5·(1 − (300·e^(−t/300) − 15·e^(−t/15))/285). El término rápido tiene un coeficiente veinte veces menor: el polo de 15 s solo se nota al principio, donde suaviza el arranque (la derivada inicial es 0, no 5/300 K/s como en el modelo de un polo).
</details>

<details class="ej" markdown="1">
<summary>3. Un variador de frecuencia tiene un bus de continua con 2 mF que se carga a 325 V al conectarlo, a través de una resistencia de precarga de 47 Ω. ¿Cuánta energía disipa esa resistencia? ¿Y si fuera de 4,7 Ω? ¿Por qué se pone, entonces?</summary>

La resistencia disipa ½·C·V² = ½·0,002·325² ≈ 106 J, la misma energía que acaba guardada en el condensador, **con 47 o con 4,7 Ω**: el resultado de la sección de energía no depende de R. Lo que cambia es la potencia: el pico de corriente es V/R (6,9 A con 47 Ω, 69 A con 4,7 Ω) y la potencia inicial, V²/R (2,2 kW frente a 22 kW), repartida en un tiempo del orden de R·C (94 ms frente a 9,4 ms). La precarga no ahorra energía; limita el pico de corriente que soldaría los contactos del relé o fundiría el fusible, y la resistencia se elige para aguantar ese pulso de 106 J (por eso es una resistencia de potencia o un termistor NTC). Después, un relé o un contactor la cortocircuita para que no disipe en régimen.

```python
c_bus, v_bus = 2e-3, 325.0
for r in (47, 4.7):
    print(r, round(c_bus * v_bus ** 2 / 2), round(v_bus / r, 1), round(v_bus ** 2 / r), round(r * c_bus * 1e3, 1))
```

```text
47 106 6.9 2247 94.0
4.7 106 69.1 22473 9.4
```

En un variador real, la bobina del filtro o la inductancia de la red añade un L en serie y el circuito es un RLC: si la precarga es pequeña, la tensión del bus puede pasarse de 325 V al conectar, el caso subamortiguado de este capítulo. La energía disipada seguiría siendo la mitad.
</details>
