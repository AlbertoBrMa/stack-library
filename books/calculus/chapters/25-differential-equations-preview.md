# Ecuaciones diferenciales: un primer vistazo

Todo el libro ha ido en una dirección: te dan una función y calculas su derivada o su integral. Las leyes de la física y de la ingeniería suelen venir al revés. Nadie te da la tensión de un condensador como fórmula; lo que se sabe es **cómo cambia**: la corriente que lo carga es proporcional a lo que le falta para llegar a la tensión de la fuente, así que se carga deprisa al principio y cada vez más despacio. Una ley así relaciona una función desconocida con su propia derivada, y se llama **ecuación diferencial**. Resolverla es encontrar la función.

Este capítulo es un adelanto del libro *Ecuaciones diferenciales*, que vendrá detrás de este. Vas a ver qué es una ecuación diferencial con el RC de referencia, cómo se lee sin resolverla (el **campo de pendientes**), cómo se resuelve a mano la familia más sencilla (**separación de variables**), cuándo una ecuación puede tener más de una solución, y cómo se resuelve con el ordenador cualquier ecuación con el **método de Euler**, cuyo error medirás. También verás por qué Euler no basta: es lento para conseguir precisión y, con un paso demasiado grande, da soluciones que explotan. Al final simularás un RLC y comprobarás su sobreoscilación.

## Una ecuación con derivadas: el RC

El RC de referencia (R = 10 kΩ, C = 100 µF, τ = RC = 1 s) se carga desde 0 V con una fuente de 5 V. Dos leyes que ya conoces (capítulo 14 de *Circuitos*): la corriente por la resistencia es i = (5 − v)/R, por la ley de Ohm, y la del condensador es i = C·dv/dt (capítulo 5). Es la misma corriente, así que:

C·dv/dt = (5 − v)/R   ⟹   dv/dt = (5 − v)/τ

Esta es la ecuación. Se lee con números sin resolver nada: con el condensador descargado, v = 0, la tensión sube a 5 V/s; cuando va por 4 V, a 1 V/s; a 5 V deja de subir. Y si alguien te da una candidata, comprobarla es fácil: deriva y compara. La carga del capítulo 1, v(t) = 5·(1 − e^(−t)), cumple la ecuación en todos los instantes:

```python
import math

TAU, VS = 1.0, 5.0                     # s, V: el RC de referencia


def pendiente_rc(t, v):
    """dv/dt según la ecuación del RC, en V/s."""
    return (VS - v) / TAU


def carga(t):
    return VS * (1 - math.exp(-t / TAU))


h = 1e-6
for t in (0.0, 0.5, 2.0):
    derivada = (carga(t + h) - carga(t - h)) / (2 * h)
    print(t, round(derivada, 6), round(pendiente_rc(t, carga(t)), 6))
```

```text
0.0 5.0 5.0
0.5 3.032653 3.032653
2.0 0.676676 0.676676
```

Algo de vocabulario. Una **ecuación diferencial ordinaria** (EDO) relaciona una función de **una** variable con sus derivadas; si aparecen derivadas parciales de una función de varias variables, es una ecuación **en derivadas parciales**, como las de Laplace y de onda de *Electromagnetismo y ondas* (capítulos 9 y 20). El **orden** es el de la derivada más alta: la del RC es de primer orden. Su **solución** no es un número, sino una función, y no hay una sola: v(t) = 5 − A·e^(−t/τ) la cumple para **cualquier** constante A (compruébalo: su derivada es A·e^(−t/τ)/τ, y (5 − v)/τ da lo mismo). La ecuación dice cómo cambia la tensión; para saber cuánto vale hace falta además dónde empieza, la **condición inicial** v(0) = 0, que fija A = 5. Es lo mismo que pasaba con la constante de integración del capítulo 11, y no por casualidad: la ecuación más sencilla, dy/dt = f(t), se resuelve integrando.

## Campos de pendientes: leer la ecuación sin resolverla

La ecuación da, en cada punto (t, v) del plano, la pendiente que tendría una solución que pasara por ahí. Si dibujas un segmentito con esa pendiente en muchos puntos, tienes un **campo de pendientes**, y las soluciones son las curvas que siguen los segmentitos, como las virutas de hierro siguen el campo de un imán.

![Campo de pendientes de la ecuación dv/dt = 5 − v, con t de 0 a 5 s en horizontal y v de 0 a 8 V en vertical: una rejilla de segmentos grises cortos, inclinados hacia arriba por debajo de 5 V (muy empinados cerca de 0 V), horizontales sobre la línea v = 5 V e inclinados hacia abajo por encima. Sobre él, cuatro soluciones: en azul, la carga desde 0 V, que sube y se acerca a 5 V sin llegar; en gris, la que empieza en 2 V, que hace lo mismo desde más arriba; en amarillo, la que empieza en 8 V, que baja hacia 5 V; y la recta horizontal discontinua v = 5 V, la solución de equilibrio. Ninguna curva cruza a otra.](figures/25-slope-field.svg "Campo de pendientes del RC: todas las soluciones siguen los segmentos y se acercan al equilibrio de 5 V")

Sin resolver nada, el dibujo dice mucho:

- **Equilibrio**: en v = 5 V la pendiente es cero, y la recta horizontal v = 5 es una solución. Por debajo, las pendientes son positivas y empujan hacia arriba; por encima, negativas. Las soluciones se **acercan** a 5 V desde los dos lados: es un equilibrio **estable**.
- **No se cruzan**: si dos soluciones pasaran por el mismo punto, tendrían allí la misma pendiente y, a partir de ahí, seguirían el mismo camino. Un condensador que empieza a 8 V (porque se cargó antes con otra fuente) baja hacia 5 V sin cruzar nunca la línea.
- **Invariante en el tiempo**: la pendiente solo depende de v, no de t (la ecuación es **autónoma**). Las soluciones son copias desplazadas en horizontal unas de otras: la que empieza en 2 V es la de 0 V a partir del instante en que esta pasa por 2 V.

Una tabla de pendientes basta para ver la estabilidad: el signo de dv/dt a cada lado del equilibrio.

```python
print([pendiente_rc(0, v) for v in (0, 2.5, 4.5, 5, 5.5, 8)])  # => [5.0, 2.5, 0.5, 0.0, -0.5, -3.0]
```

## Separación de variables

Algunas ecuaciones se resuelven a mano con un truco que parece hacer trampa con la notación de Leibniz. En dv/dt = (5 − v)/τ, «pasa» lo que tiene v a un lado y lo que tiene t al otro:

dv/(5 − v) = dt/τ

e integra cada lado con respecto a su variable: −ln|5 − v| = t/τ + C. Despejando, |5 − v| = e^(−C)·e^(−t/τ), es decir, v = 5 − A·e^(−t/τ), con A una constante (positiva, negativa o cero). La familia de antes, sin haberla adivinado.

¿Por qué se puede «pasar dt multiplicando», si dv/dt no es una fracción? Porque es la regla de la cadena escrita en corto. Si v(t) es una solución, entonces v′(t)/(5 − v(t)) = 1/τ en cada instante. Integra los dos lados en t: a la derecha sale t/τ + C; a la izquierda, la integral de v′(t)/(5 − v(t)) dt se convierte, con el cambio de variable u = v(t), du = v′(t)·dt (capítulo 12), en la integral de du/(5 − u). Lo de «separar dv y dt» es un atajo para hacer exactamente ese cambio. Funciona siempre que la ecuación tenga la forma dy/dt = g(t)·h(y): una parte que solo depende de t por otra que solo depende de y.

Dos detalles que el atajo esconde:

- Al dividir entre 5 − v se pierde la solución en la que 5 − v = 0, el equilibrio v = 5. Aquí reaparece con A = 0, pero no siempre pasa: conviene buscar aparte las soluciones constantes (las que anulan h(y)).
- La constante C de las dos integrales se junta en una sola: con dos constantes, una sobra.

Con la condición inicial v(0) = 0: 0 = 5 − A, A = 5, y sale la carga de siempre. La descarga desde 5 V, dv/dt = −v/τ, se separa igual: dv/v = −dt/τ, ln|v| = −t/τ + C, v = 5·e^(−t/τ). Es la ecuación del crecimiento (o la caída) proporcional a lo que hay del capítulo 3: la exponencial **es** la solución de dy/dt = k·y.

### Cuando hay más de una solución

La ecuación dy/dt = 3·y^(2/3) con y(0) = 0 tiene una solución evidente: y(t) = 0 para todo t (la derivada es cero y 3·0 = 0). Separando variables sale otra: y^(−2/3)·dy = 3·dt, 3·y^(1/3) = 3t, y = t³. Y las dos son buenas:

```python
y = lambda t: t ** 3
dy = lambda t: 3 * t ** 2
print(all(abs(dy(t) - 3 * y(t) ** (2 / 3)) < 1e-12 for t in (0.0, 0.5, 1.0, 1.7)))  # => True
```

Dos soluciones distintas con la misma condición inicial: el futuro no queda determinado. El **teorema de existencia y unicidad** (de Picard-Lindelöf) dice cuándo no pasa esto: si f(t, y) en dy/dt = f(t, y) es continua y su derivada parcial ∂f/∂y también lo es cerca del punto inicial, hay **una y solo una** solución, al menos durante un tiempo. Aquí ∂f/∂y = 2·y^(−1/3), que explota en y = 0: la hipótesis falla justo en el punto de partida. En el RC, f = (5 − v)/τ y ∂f/∂v = −1/τ es continua en todas partes, y la solución es única. Es la garantía de que simular un circuito tiene sentido. Lo que hará un programa con la ecuación de dos soluciones lo verás enseguida: Euler, empezando en y = 0, se queda en 0 para siempre, y escoge una de las dos sin avisar.

## El método de Euler

La mayoría de las ecuaciones no se pueden separar ni resolver con fórmulas. Pero el campo de pendientes sugiere cómo seguir una solución con el ordenador: desde el punto inicial, avanza un paso h siguiendo la pendiente de ese punto (la recta tangente, capítulo 8), calcula la pendiente en el punto al que has llegado, y repite:

t_(k+1) = t_k + h,   y_(k+1) = y_k + h·f(t_k, y_k)

Es el **método de Euler**: sustituir la curva por una poligonal de tangentes.

```python
def euler(f, t0, y0, h, pasos):
    """Lista de puntos (t, y) del método de Euler para dy/dt = f(t, y)."""
    puntos = [(t0, y0)]
    t, y = t0, y0
    for _ in range(pasos):
        y = y + h * f(t, y)
        t = t + h
        puntos.append((t, y))
    return puntos


for t, v in euler(pendiente_rc, 0.0, 0.0, 0.5, 6):
    print(t, round(v, 4), round(carga(t), 4))
```

```text
0.0 0.0 0.0
0.5 2.5 1.9673
1.0 3.75 3.1606
1.5 4.375 3.8843
2.0 4.6875 4.3233
2.5 4.8438 4.5896
3.0 4.9219 4.7511
```

Con h = 0,5 s, el primer paso usa la pendiente inicial de 5 V/s durante medio segundo y llega a 2,5 V, cuando la tensión real es 1,97 V: la pendiente real va bajando durante el paso, y Euler sigue con la del principio. Por eso, en una carga, Euler siempre va **por delante** de la solución verdadera. Aun así, llega al mismo sitio, 5 V, porque el equilibrio es el mismo.

![Gráfica de la tensión frente al tiempo, de 0 a 5 s, con la línea discontinua de 5 V. La curva negra continua es la carga exacta v = 5·(1 − e^(−t)), que sube de 0 a casi 5 V. Por encima de ella, dos poligonales con un punto en cada paso del método de Euler: la amarilla, con paso h = 0,75 s, pasa por 3,75 V en t = 0,75 s y por 4,69 V en t = 1,5 s, muy separada de la curva al principio; la azul, con h = 0,25 s, más pegada a ella. Las dos van por encima de la curva exacta y se acercan a 5 V al final.](figures/25-euler-steps.svg "El método de Euler sigue la tangente de cada punto: con pasos grandes se adelanta más a la carga real")

La ecuación de las dos soluciones, con Euler desde y = 0:

```python
print(euler(lambda t, y: 3 * y ** (2 / 3), 0.0, 0.0, 0.1, 20)[-1])  # => (2.0000000000000004, 0.0)
```

En cada paso, la pendiente en y = 0 es cero, así que y no se mueve. Euler ha elegido la solución y = 0 sin decir nada. (El `2.0000000000000004` es el redondeo de sumar 0,1 veinte veces: 0,1 no se puede representar exactamente en binario, capítulo 3 de *Cómo funciona un ordenador*.)

## El error de Euler

¿Cuánto se equivoca Euler, y cómo baja el error al reducir el paso? Mídelo en t = 1 s, donde la tensión exacta es 5·(1 − e^(−1)) = 3,1606 V:

```python
def error_euler(h, t_final=1.0):
    pasos = round(t_final / h)
    return abs(euler(pendiente_rc, 0.0, 0.0, h, pasos)[-1][1] - carga(t_final))


errores = [error_euler(h) for h in (0.1, 0.05, 0.025, 0.0125)]
print([f"{e:.2e}" for e in errores])  # => ['9.60e-02', '4.70e-02', '2.32e-02', '1.16e-02']
print([round(a / b, 2) for a, b in zip(errores, errores[1:])])  # => [2.04, 2.02, 2.01]
```

Al dividir el paso entre dos, el error se divide entre dos (los cocientes se acercan a 2 al bajar h): es proporcional a h. Euler es un método de **orden 1**. El porqué sale de Taylor (capítulo 18). En un paso, la solución exacta cumple y(t + h) = y(t) + h·y′(t) + h²·y″(ξ)/2 para algún ξ del paso; Euler se queda con los dos primeros términos, así que en cada paso comete un **error local** del orden de h². Para llegar a t = 1 hacen falta 1/h pasos, y los errores se acumulan: 1/h pasos por h² cada uno da un **error global** del orden de h. (Se acumulan y además se propagan: un error en un paso cambia el punto de partida de los siguientes. En el RC, como las soluciones se acercan entre sí, los errores viejos se van amortiguando; en una ecuación inestable crecerían.)

Orden 1 es poco. Los errores medidos son algo menos que h (en voltios, con h en segundos). Para un error de un microvoltio en t = 1 s haría falta un paso de 10⁻⁶ s: un millón de evaluaciones de f. Para un nanovoltio, mil millones, y para entonces el redondeo de la coma flotante, que se acumula en cada suma, empezaría a notarse más que el truncamiento: el compromiso entre truncamiento y redondeo de la derivada numérica del capítulo 5, otra vez.

## Estabilidad: cuando el paso es demasiado grande

Hay un problema peor que la lentitud. Toma la descarga, dv/dt = −v/τ, desde 5 V. Un paso de Euler hace v_(k+1) = v_k − h·v_k/τ = (1 − h/τ)·v_k: en cada paso, la tensión se multiplica por el mismo factor 1 − h/τ.

- Con h < τ, el factor está entre 0 y 1: la tensión baja sin oscilar, como la real.
- Con τ < h < 2τ, el factor está entre −1 y 0: la tensión cambia de signo en cada paso, aunque su tamaño baja. Un condensador que se descarga a través de una resistencia nunca se carga al revés: es un artefacto del método.
- Con h > 2τ, el factor es menor que −1: la «solución» oscila y **crece** sin límite. El método es **inestable**.

```python
descarga = lambda t, v: -v / TAU
for h in (0.5, 1.5, 2.5):
    print(h, [round(v, 2) for _, v in euler(descarga, 0.0, 5.0, h, 6)])
```

```text
0.5 [5.0, 2.5, 1.25, 0.62, 0.31, 0.16, 0.08]
1.5 [5.0, -2.5, 1.25, -0.62, 0.31, -0.16, 0.08]
2.5 [5.0, -7.5, 11.25, -16.88, 25.31, -37.97, 56.95]
```

![Dos gráficas de la tensión frente al tiempo, de 0 a 15 s, para la descarga dv/dt = −v/τ con τ = 1 s desde 5 V calculada con el método de Euler. En la de arriba, con la tensión de −4 a 6 V: con h = 0,5 s, en azul, los puntos bajan suavemente hacia 0; con h = 1,5 s, en gris, saltan de positivo a negativo en cada paso (5; −2,5; 1,25; −0,62 V…) pero se van apagando. En la de abajo, con una escala diez veces mayor, de −40 a 60 V: con h = 2,5 s, en amarillo, los puntos cambian de signo y crecen en cada paso: 5; −7,5; 11,25; −16,9; 25,3; −38 y 57 V.](figures/25-euler-unstable.svg "La descarga con Euler: estable con h = 0,5 s, oscila con h = 1,5 s y explota con h = 2,5 s")

En un RC solo no parece grave: nadie simula con un paso mayor que la constante de tiempo. Pero un circuito real tiene constantes de tiempo muy distintas a la vez: un filtro de 1 µs y un condensador de alimentación que tarda 1 s en cargarse. Para que Euler no explote, el paso tiene que ser menor que 2 µs **durante todo el segundo**, aunque el filtro se haya asentado hace mucho: medio millón de pasos para ver algo que cambia despacio. Estos problemas se llaman **rígidos** (*stiff*), y son la norma en electrónica.

La salida es evaluar la pendiente al **final** del paso en lugar de al principio: v_(k+1) = v_k + h·f(t_(k+1), v_(k+1)). Es el **Euler implícito**: la incógnita aparece a los dos lados y hay que despejarla (en la descarga, v_(k+1) = v_k/(1 + h/τ), un factor entre 0 y 1 para **cualquier** h). Cuesta resolver una ecuación en cada paso, pero no explota nunca. SPICE trabaja así: sus métodos de integración por defecto (el trapecio, o los de Gear) son implícitos.

## Algo mejor: Heun y Runge-Kutta

El defecto de Euler es usar la pendiente del principio para todo el paso. Una mejora obvia es **promediar**: da un paso de Euler de prueba, mira la pendiente en el punto al que llegarías y avanza con la media de las dos pendientes. Es el **método de Heun** (o de Euler mejorado), y recuerda a la regla del trapecio (capítulo 13), que promedia los extremos de cada trozo:

```python
def heun(f, t0, y0, h, pasos):
    t, y = t0, y0
    for _ in range(pasos):
        k1 = f(t, y)
        k2 = f(t + h, y + h * k1)
        y = y + h * (k1 + k2) / 2
        t = t + h
    return y


errores = [abs(heun(pendiente_rc, 0.0, 0.0, h, round(1 / h)) - carga(1.0)) for h in (0.1, 0.05, 0.025)]
print([f"{e:.2e}" for e in errores])  # => ['3.31e-03', '7.96e-04', '1.95e-04']
print([round(a / b, 2) for a, b in zip(errores, errores[1:])])  # => [4.16, 4.08]
```

Al dividir el paso entre dos, el error se divide entre cuatro: Heun es de **orden 2**. Con h = 0,1 s comete un error de 3,3 mV, treinta veces menos que Euler con el mismo paso, por el doble de evaluaciones de f; y la ventaja crece al bajar el paso. La idea se lleva más lejos combinando más pendientes de prueba dentro del paso: el método de **Runge-Kutta** clásico usa cuatro y es de orden 4 (con h = 0,1 s, el error baja a 1,7 µV). Cómo se diseñan, cómo se elige el paso de forma automática controlando el error (como el integrador adaptativo del capítulo 16) y qué hacer con las ecuaciones rígidas es materia de *Ecuaciones diferenciales*.

## Con el ordenador: la sobreoscilación de un RLC

Una ecuación de segundo orden se convierte en un **sistema** de dos de primer orden. En un RLC serie alimentado con un escalón de 5 V (capítulo 16 de *Circuitos*), las incógnitas son la tensión del condensador v y la corriente i:

dv/dt = i/C,   di/dt = (5 − v − R·i)/L

La primera es la ley del condensador; la segunda, la de Kirchhoff de tensiones con la caída de la bobina, L·di/dt. Euler y Heun funcionan igual con un vector de incógnitas: se aplica la misma fórmula a cada componente. Con L = 10 mH, C = 1 µF y R = 50 Ω, el circuito es subamortiguado: α = R/(2L) = 2500 s⁻¹ es menor que ω0 = 1/√(LC) = 10⁴ rad/s, y la tensión sube, se pasa de 5 V y oscila. Según el capítulo 16 de *Circuitos*, la respuesta oscila con pulsación ωd = √(ω0² − α²) y se amortigua como e^(−α·t): el primer pico llega a media oscilación, en t = π/ωd, y la tensión se pasa de los 5 V en una fracción e^(−α·π/ωd). Compruébalo con Heun:

```python
L, C, R = 10e-3, 1e-6, 50.0


def rlc(t, estado):
    v, i = estado
    return (i / C, (VS - v - R * i) / L)


def heun_sistema(f, t0, y0, h, pasos):
    t, y, puntos = t0, y0, [(t0, y0)]
    for _ in range(pasos):
        k1 = f(t, y)
        prueba = tuple(a + h * b for a, b in zip(y, k1))
        k2 = f(t + h, prueba)
        y = tuple(a + h * (b + c) / 2 for a, b, c in zip(y, k1, k2))
        t += h
        puntos.append((t, y))
    return puntos


trayectoria = heun_sistema(rlc, 0.0, (0.0, 0.0), 1e-6, 1000)
t_pico, (v_pico, _) = max(trayectoria, key=lambda p: p[1][0])
alfa, w0 = R / (2 * L), 1 / math.sqrt(L * C)
wd = math.sqrt(w0 ** 2 - alfa ** 2)
print(round(t_pico * 1e6), round(math.pi / wd * 1e6))  # => 324 324
print(round((v_pico - VS) / VS, 4), round(math.exp(-alfa * math.pi / wd), 4))  # => 0.4443 0.4443
```

El pico llega a los 324 µs y la tensión se pasa un 44,4 % de los 5 V (llega a 7,22 V), como dice la fórmula. El paso de 1 µs es unas cien veces menor que el periodo de la oscilación, 2π/ωd ≈ 649 µs; con pasos mayores, la simulación pierde precisión, y con Euler en lugar de Heun habría que bajarlo mucho más para el mismo resultado (ejercicio 2). Este circuito tiene solución con fórmula; uno con un diodo o un transistor, no, y la simulación es la única forma de saber qué hace. Es lo que hacen SPICE y el simulador de transitorios del capítulo 17 de *Circuitos*.

## Resumen

- Una **ecuación diferencial** relaciona una función desconocida con sus derivadas. La del RC es dv/dt = (5 − v)/τ. Su solución es una familia de funciones; la **condición inicial** escoge una.
- El **campo de pendientes** dibuja la pendiente que impone la ecuación en cada punto. Las soluciones siguen los segmentos, no se cruzan, y se ven los **equilibrios** y si son estables.
- La **separación de variables** resuelve dy/dt = g(t)·h(y): se integra dy/h(y) = g(t)·dt. Es un cambio de variable escrito en corto. Las soluciones constantes (h(y) = 0) se buscan aparte.
- **Existencia y unicidad**: con f y ∂f/∂y continuas, la solución es única. dy/dt = 3·y^(2/3) con y(0) = 0 tiene dos, y un programa elige una sin avisar.
- El **método de Euler**, y_(k+1) = y_k + h·f(t_k, y_k), sigue la tangente de cada punto. Su error global es proporcional a h (**orden 1**): para muchas cifras hacen falta muchísimos pasos.
- Con pasos grandes, Euler puede ser **inestable**: en la descarga, con h > 2τ, la solución oscila y crece. Los problemas **rígidos** obligan a pasos diminutos; los métodos **implícitos** lo evitan.
- **Heun** promedia dos pendientes y es de orden 2; **Runge-Kutta** clásico, de orden 4. Una ecuación de orden 2 se resuelve como un sistema de dos de orden 1.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Sin resolver nada, describe qué hace un condensador del RC de referencia que empieza a 8 V. Después comprueba si v(t) = 5 + 3·e^(−t) es la solución, y calcula cuánto tarda en bajar a 5,1 V.</summary>

Con v = 8, la pendiente es (5 − 8)/1 = −3 V/s: baja. Al acercarse a 5 V la pendiente se hace pequeña y baja cada vez más despacio, sin cruzar los 5 V (las soluciones no se cruzan y v = 5 es una solución). La candidata cumple v(0) = 8, y su derivada es −3·e^(−t), mientras que (5 − v) = −3·e^(−t): es la solución, y por unicidad, la única. Es la familia 5 − A·e^(−t) con A = −3. Para la tensión de 5,1 V, 3·e^(−t) = 0,1, t = ln 30 ≈ 3,4 s.

```python
v8 = lambda t: 5 + 3 * math.exp(-t)
print(all(abs((v8(t + 1e-6) - v8(t - 1e-6)) / 2e-6 - pendiente_rc(t, v8(t))) < 1e-6 for t in (0, 1, 3)))  # => True
print(round(math.log(30), 3), round(v8(math.log(30)), 6))  # => 3.401 5.1
```
</details>

<details class="ej" markdown="1">
<summary>2. Simula el RLC de «Con el ordenador» con Euler en lugar de Heun, con el mismo paso de 1 µs. ¿Qué sobreoscilación da? ¿Qué paso necesita Euler para acertar a menos de una milésima?</summary>

Euler para sistemas es Heun sin la segunda pendiente:

```python
def euler_sistema(f, t0, y0, h, pasos):
    t, y, puntos = t0, y0, [(t0, y0)]
    for _ in range(pasos):
        y = tuple(a + h * b for a, b in zip(y, f(t, y)))
        t += h
        puntos.append((t, y))
    return puntos


def sobreoscilacion(metodo, h):
    trayectoria = metodo(rlc, 0.0, (0.0, 0.0), h, round(1e-3 / h))
    return (max(v for _, (v, _) in trayectoria) - VS) / VS


print(round(sobreoscilacion(euler_sistema, 1e-6), 4), round(sobreoscilacion(heun_sistema, 1e-6), 4))  # => 0.4516 0.4443
print(round(sobreoscilacion(euler_sistema, 1e-7), 4))  # => 0.4451
```

Con 1 µs, Euler da un 45,2 % frente al 44,4 % real: 0,7 puntos de más. El error de Euler en un oscilador tiene una forma característica: **añade** energía, porque cada paso sigue la tangente y se sale un poco hacia fuera de la órbita, así que la oscilación se amortigua menos de lo que debería. Con 0,1 µs (diez veces más pasos) el error baja a 0,08 puntos, por debajo de la milésima pedida: unas diez veces menos, como corresponde al orden 1. Heun ya acertaba con 1 µs.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: un supercondensador de 10 F cargado a 5 V alimenta, a través de un convertidor, una carga de potencia constante de 1 W. El convertidor deja de funcionar por debajo de 2,5 V. ¿Cuánto tiempo aguanta? Plantea la ecuación, resuélvela separando variables y compruébalo con Euler.</summary>

La energía del condensador es C·v²/2 (capítulo 14) y baja a razón de P: d(C·v²/2)/dt = −P, es decir, C·v·dv/dt = −P, o dv/dt = −P/(C·v). No es lineal (la corriente, P/v, crece al bajar la tensión), pero se separa: v·dv = −(P/C)·dt, v²/2 = −P·t/C + K, y con v(0) = 5, v² = 25 − 2P·t/C. Llega a 2,5 V cuando 6,25 = 25 − 0,2·t: t = 93,75 s. Fíjate en que a 2,5 V queda la cuarta parte de la energía inicial sin usar.

```python
P, C_SUPER = 1.0, 10.0
supercap = lambda t, v: -P / (C_SUPER * v)
t_teoria = C_SUPER * (5 ** 2 - 2.5 ** 2) / (2 * P)
puntos = euler(supercap, 0.0, 5.0, 0.01, 10000)
t_euler = next(t for t, v in puntos if v < 2.5)
print(t_teoria, round(t_euler, 2))  # => 93.75 93.76
```

Euler, con pasos de 10 ms, cruza los 2,5 V en el paso de 93,76 s, una centésima después del valor exacto. En un diseño real la potencia no es constante (el rendimiento del convertidor cambia con la tensión de entrada) y la ecuación ya no se separa: Euler sigue sirviendo igual, cambiando una línea.
</details>
