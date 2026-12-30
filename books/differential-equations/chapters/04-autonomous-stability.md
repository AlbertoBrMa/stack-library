# Ecuaciones autónomas y estabilidad

Muchas veces no hace falta la solución entera, sino la respuesta a una pregunta más corta: ¿adónde va el sistema? ¿Se queda quieto en algún sitio? Si lo empujas un poco, ¿vuelve o se escapa? Un disipador con una potencia fija acaba a una temperatura; un MOSFET demasiado cargado no acaba en ninguna, porque cada grado de más le hace disipar más y se calienta sin límite. La diferencia entre los dos casos no está en una fórmula de la solución, que en el segundo no existe, sino en el **signo** de una derivada.

Este capítulo trata de las ecuaciones **autónomas** de primer orden, y′ = f(y), en las que la ley no depende de la hora. Para ellas basta con dibujar f para saberlo casi todo: dónde están los **equilibrios**, cuáles son **estables** (el criterio es el signo de f′) y cómo se mueven las soluciones entre ellos (la **línea de fases**). Lo aplicarás a la ecuación **logística**, que corrige el crecimiento exponencial del capítulo 1, y al **desbocamiento térmico** de un MOSFET cuya resistencia sube con la temperatura, el ejemplo del capítulo 2 de *Electrónica de potencia*. Ese segundo caso enseña la primera **bifurcación**: al subir la corriente, el equilibrio estable y otro inestable se acercan, chocan y desaparecen. El capítulo 11 extiende estas ideas a los sistemas de varias ecuaciones, y el 12, a las oscilaciones que nacen en otra bifurcación.

## Equilibrios

**Definición.** Un **equilibrio** (o punto fijo) de y′ = f(y) es un valor y* con f(y*) = 0. La función constante y(t) = y* es entonces una solución: su derivada es 0, igual que f(y*).

El RC con una fuente de 5 V tiene un equilibrio, 5 V; el disipador con 10 W, 75 °C; la población exponencial, N = 0. Encontrarlos es resolver una ecuación sin derivadas, f(y) = 0, con las herramientas de siempre: a mano si se puede, o con bisección o Newton (capítulos 4 y 8 de *Cálculo*).

En una ecuación autónoma, los equilibrios organizan todo lo demás. Entre dos equilibrios consecutivos, f no se anula, así que tiene signo constante (si es continua: el teorema de Bolzano), y cualquier solución que empiece allí se mueve siempre en el mismo sentido: sube si f > 0, baja si f < 0. Además, por la unicidad del capítulo 2 (si f es lipschitziana), una solución no puede **llegar** a un equilibrio en un tiempo finito ni cruzarlo: si lo alcanzara en el instante t1, en t1 coincidiría con la solución constante y, por unicidad, sería esa solución desde siempre. Juntando las dos cosas:

**Teorema.** Si f es lipschitziana, toda solución de y′ = f(y) es monótona. Si está acotada, tiende a un equilibrio cuando t → ∞.

La primera parte es lo que acabas de ver. Para la segunda: una función monótona y acotada tiene límite L. Si f(L) ≠ 0, por ejemplo f(L) = c > 0, cerca de L la derivada sería mayor que c/2, y la solución crecería sin cota, contra lo supuesto. Así que f(L) = 0. ∎

La consecuencia es fuerte: **una ecuación autónoma de primer orden no puede oscilar**. Ninguna solución sube y luego baja. Para que haya oscilaciones hace falta segundo orden (el RLC del capítulo 6), dos ecuaciones (Lotka-Volterra en el capítulo 13) o una entrada que dependa del tiempo (el RC con una senoide del capítulo 3).

## Estabilidad: el signo de f′

Un equilibrio es **estable** si las soluciones que empiezan cerca se quedan cerca, y **asintóticamente estable** si además vuelven a él. Es **inestable** si alguna solución que empieza tan cerca como quieras se aleja. El criterio sale de mirar una perturbación pequeña: si y = y* + e, con e pequeño, Taylor (capítulo 18 de *Cálculo*) da

```text
e′ = y′ = f(y* + e) ≈ f(y*) + f′(y*)·e = f′(y*)·e
```

La perturbación cumple, en primera aproximación, una lineal con coeficiente constante λ = f′(y*): e(t) ≈ e(0)·e^(λ·t). Si λ < 0 se apaga, y el equilibrio es estable; si λ > 0 crece, y es inestable. Y lo hace con una **constante de tiempo local** τ = 1/|λ|: es la constante de tiempo de la linealización.

**Teorema.** Sea f derivable con continuidad y f(y*) = 0. Si f′(y*) < 0, y* es asintóticamente estable; si f′(y*) > 0, es inestable.

*Demostración.* Si f′(y*) < 0, por continuidad de f′ hay un intervalo (y* − δ, y* + δ) donde f′ < 0, así que f es decreciente en él: f > 0 a la izquierda de y* y f < 0 a la derecha. Una solución que empieza a la izquierda sube, pero no puede cruzar y* (unicidad): es monótona y acotada, tiende a un equilibrio del intervalo, y el único es y*. A la derecha, igual bajando. Si f′(y*) > 0 los signos se invierten y las soluciones se alejan hasta salir del intervalo. ∎

Con números, la derivada se aproxima con una diferencia centrada, y la estabilidad se lee en su signo. Para el disipador con 10 W:

```python
import math

C_TERMICA, RTH, T_AMB = 60.0, 5.0, 25.0        # la planta térmica de referencia


def disipador(temperatura, potencia=10.0):
    return (potencia - (temperatura - T_AMB) / RTH) / C_TERMICA


def derivada(f, y, h=1e-5):
    return (f(y + h) - f(y - h)) / (2 * h)


lam = derivada(disipador, 75.0)
print(disipador(75.0), round(lam, 6), round(-1 / lam))  # => 0.0 -0.003333 300
```

λ = −1/300 s⁻¹: estable, con una constante de tiempo local de 300 s, que es la τ = Rth·C de siempre. En una ecuación lineal la linealización es exacta; lo interesante empieza cuando no lo es.

### Cuando f′ = 0

Si f′(y*) = 0, la linealización no decide, y hay que mirar el término siguiente. Tres ecuaciones con el equilibrio y* = 0 y f′(0) = 0 lo enseñan:

- y′ = −y³: f es positiva a la izquierda y negativa a la derecha. Estable, pero las soluciones se acercan muy despacio: separando, y = y0/√(1 + 2·y0²·t), que tiende a 0 como 1/√t, no exponencialmente.
- y′ = y³: inestable (y explota en tiempo finito, como y′ = y² del capítulo 2).
- y′ = y²: f es positiva a los dos lados. Las soluciones que empiezan a la izquierda se acercan a 0; las de la derecha se alejan. Es **semiestable**: estable por un lado e inestable por el otro.

```python
for nombre, f in (("-y³", lambda y: -y ** 3), ("y³", lambda y: y ** 3), ("y²", lambda y: y * y)):
    print(f"{nombre:4} f′(0) = {derivada(f, 0.0):.0e}   signo a la izquierda {f(-0.1):+.3f}, a la derecha {f(0.1):+.3f}")
```

```text
-y³  f′(0) = -1e-10   signo a la izquierda +0.001, a la derecha -0.001
y³   f′(0) = 1e-10   signo a la izquierda -0.001, a la derecha +0.001
y²   f′(0) = 0e+00   signo a la izquierda +0.010, a la derecha +0.010
```

(Las «derivadas» de 10⁻¹⁰ son el resultado de la diferencia centrada, h² = 10⁻¹⁰; el valor exacto es 0.) Un sistema real casi nunca cae justo en f′ = 0, pero cuando un parámetro lo lleva allí es porque está en una **bifurcación**, y lo que pasa cerca de ese punto es lo que decide si el diseño es seguro, como verás con el MOSFET.

## La línea de fases

Todo lo anterior se resume en un dibujo. Pinta f(y) frente a y; marca sus ceros, los equilibrios; y en cada tramo entre dos ceros pon una flecha hacia la derecha si f > 0 y hacia la izquierda si f < 0. Esa recta con flechas es la **línea de fases**: el retrato completo del comportamiento cualitativo. Un equilibrio al que llegan flechas desde los dos lados es estable (un **sumidero**); uno del que salen, inestable (una **fuente**); uno con una flecha que llega y otra que sale, semiestable.

La línea de fases es la versión en una dimensión del **retrato de fase** de los capítulos 10 a 14: allí el estado es un punto del plano y el campo, una flecha en cada punto; aquí el estado es un punto de una recta, y la única información es hacia qué lado se mueve.

## La logística

El crecimiento exponencial del capítulo 1, N′ = r·N, supone que cada individuo se reproduce al mismo ritmo haya los que haya. En un medio con recursos limitados, el ritmo por individuo baja a medida que la población se acerca a la **capacidad** K del medio. El modelo más sencillo hace que baje linealmente, de r con la población a cero, hasta 0 con N = K:

```text
N′ = r·N·(1 − N/K)
```

Es la **ecuación logística**, que Pierre-François Verhulst propuso en el siglo XIX para la población humana. Con y = N/K (la fracción de la capacidad) y el tiempo medido en unidades de 1/r, queda sin parámetros, y′ = y·(1 − y). Tiene dos equilibrios, y = 0 y y = 1, y f′(y) = 1 − 2y:

- en y = 0, f′ = 1 > 0: inestable. Una población pequeña crece, al principio exponencialmente (y² es despreciable).
- en y = 1, f′ = −1 < 0: estable, con constante de tiempo local 1/r. Si la población supera la capacidad, baja hacia ella.

![Dos dibujos, uno encima de otro, de la ecuación logística y′ = y·(1 − y). Arriba, la gráfica de f(y) = y·(1 − y) frente a y, de −0,25 a 1,25: una parábola invertida que corta el eje horizontal en 0 y en 1, con su máximo de 0,25 en y = 0,5. Debajo, la línea de fases: una recta horizontal con un círculo hueco en y = 0 (equilibrio inestable) y un círculo lleno en y = 1 (estable); las flechas apuntan hacia la izquierda por debajo de 0, hacia la derecha entre 0 y 1 y hacia la izquierda por encima de 1, de modo que las de los dos lados de 1 llegan a él y las de 0 salen.](figures/04-ode-phase-line.svg "La línea de fases se lee en el signo de f: el equilibrio en 1 atrae y el de 0 repele")

La logística es separable, y por fracciones simples (1/(y(1 − y)) = 1/y + 1/(1 − y), capítulo 12 de *Cálculo*) sale

```text
y(t) = y0·e^t / (1 − y0 + y0·e^t)
```

que empieza como y0·e^t (exponencial) y tiende a 1. Su punto de crecimiento más rápido está donde f es máxima, en y = 1/2: la curva en forma de S tiene ahí su punto de inflexión. El tiempo para pasar de una fracción p a 1 − p es simétrico respecto a ese punto, 2·ln((1 − p)/p) en unidades de 1/r: del 1 % al 99 % hacen falta 2·ln 99 ≈ 9,2 constantes de tiempo. Euler y la fórmula coinciden, y la curva tiene la forma que se ve en el campo:

```python
def euler(f, y0, h, pasos):
    y = y0
    for _ in range(pasos):
        y = y + h * f(y)
    return y


logistica = lambda y: y * (1 - y)
formula = lambda t, y0: y0 * math.exp(t) / (1 - y0 + y0 * math.exp(t))
print(round(euler(logistica, 0.01, 0.001, 5000), 4), round(formula(5.0, 0.01), 4))  # => 0.5995 0.5999
print(round(2 * math.log(99), 2), round(formula(2 * math.log(99), 0.01), 6))  # => 9.19 0.99
```

![Gráfica de y frente a t, de 0 a 10 en unidades de 1/r, con el eje vertical de 0 a 1,5, para la ecuación logística. Una línea discontinua marca el equilibrio estable y = 1. Cuatro soluciones: en azul, la que empieza en 0,01, que se queda casi pegada al eje hasta t ≈ 3, sube en forma de S con su máximo crecimiento en y = 0,5 hacia t = 4,6 y llega a casi 1 hacia t = 9; en negro, la que empieza en 0,2, que hace lo mismo desplazada a la izquierda; en amarillo, la que empieza en 1,5, que baja hacia 1; y la recta y = 0, el equilibrio inestable, también en negro.](figures/04-ode-logistic.svg "Las soluciones de la logística: crecimiento casi exponencial al principio, en S, y llegada al equilibrio de la capacidad")

La misma ecuación describe cosas que no son poblaciones: la fracción de usuarios que ha adoptado un producto que se difunde por recomendación (cada adoptante convence a no adoptantes, y el ritmo es proporcional a y·(1 − y)), la reacción química autocatalítica, o el número de máquinas infectadas por un gusano cuando quedan pocas vulnerables. El SIR del capítulo 13 es su hermano mayor, con dos ecuaciones.

## El MOSFET que se calienta solo

En el capítulo 2 de *Electrónica de potencia* viste que la resistencia en conducción de un MOSFET de potencia sube con la temperatura de la unión: la del IRLZ44N, de 25 mΩ a 25 °C, se multiplica por unas 2,2 a 175 °C, y se aproxima bien por R(T) = 25 mΩ·e^(K·(T − 25)) con K = ln(2,2)/150 ≈ 0,0053 K⁻¹. Allí iterabas la ecuación de equilibrio, Tj = Ta + I²·R(Tj)·Rθ, y veías que con 5 A sin disipador (Rθ = 62 °C/W) la unión se estabilizaba en 76 °C, y con 7 A, no: «no hay equilibrio». Con la línea de fases se entiende qué pasa.

La ecuación de la temperatura es el balance de energía del disipador del capítulo 1: el calor que entra (I²·R(T)) menos el que sale ((T − Ta)/Rθ) calienta la capacidad térmica C. Con ΔT = T − Ta, la subida sobre el ambiente:

```text
C·dΔT/dt = I²·R25·e^(K·ΔT) − ΔT/Rθ
```

Para C, una capacidad térmica de 2 J/K es un orden de magnitud razonable para un TO-220 sin disipador (unos 2 g, la mayor parte cobre): da una constante de tiempo Rθ·C de unos dos minutos, los «pocos minutos» del capítulo 2 de *Electrónica de potencia*. Es una estimación, no un dato de la hoja, y solo cambia la escala de tiempos: los equilibrios y su estabilidad no dependen de C.

Los equilibrios son los cortes de dos curvas: la **exponencial** del calor generado y la **recta** del calor evacuado, ΔT/Rθ. Una exponencial creciente y una recta se cortan en dos puntos, en uno o en ninguno:

- Con poca corriente, dos cortes. En el primero, la recta va por encima de la exponencial a la derecha (sale más calor del que entra si sube la temperatura): f′ < 0, estable. En el segundo, la exponencial, más empinada, ha alcanzado a la recta, y a la derecha entra más calor del que sale: f′ > 0, inestable. Por encima de ese segundo equilibrio, el transistor se desboca.
- Con mucha corriente, ningún corte: la exponencial va siempre por encima, f > 0 para todo ΔT, y la temperatura crece sin límite desde cualquier punto de partida.

![Dos dibujos, uno encima de otro, del IRLZ44N sin disipador. Arriba, la potencia en vatios, de 0 a 8 W, frente a la subida de temperatura de la unión sobre el ambiente, de 0 a 400 K. Una recta gris sale del origen: el calor evacuado, ΔT/Rθ con Rθ = 62 °C/W, que llega a 6,45 W en 400 K. Tres exponenciales crecientes son el calor generado: en azul, con 5 A, empieza en 0,63 W, corta la recta cerca de 50 K y vuelve a cortarla mucho más arriba, fuera de la gráfica; en negro, con 6,72 A, toca la recta en un solo punto, hacia 190 K, sin cruzarla; en amarillo, con 7 A, va siempre por encima de la recta. Abajo, la línea de fases con 6 A: un círculo lleno en 89,2 K, al que apuntan las flechas de los dos lados, y un círculo hueco en 348,5 K, del que salen.](figures/04-ode-runaway-curves.svg "Los equilibrios son los cortes de la exponencial del calor generado con la recta del evacuado; con la corriente crítica, se tocan")

```python
R25, K, RTH_J, C_J = 0.025, math.log(2.2) / 150, 62.0, 2.0


def mosfet(subida, corriente):
    return (corriente ** 2 * R25 * math.exp(K * subida) - subida / RTH_J) / C_J


def equilibrios(f, a, b, n=2000):
    """Ceros de f en [a, b]: cambios de signo en una rejilla, refinados por bisección."""
    ceros, xs = [], [a + (b - a) * k / n for k in range(n + 1)]
    for x0, x1 in zip(xs, xs[1:]):
        if f(x0) * f(x1) < 0:
            for _ in range(60):
                m = (x0 + x1) / 2
                x0, x1 = (x0, m) if f(x0) * f(m) <= 0 else (m, x1)
            ceros.append((x0 + x1) / 2)
    return ceros


for corriente in (5.0, 6.0, 6.5, 7.0):
    f = lambda d, i=corriente: mosfet(d, i)
    eq = equilibrios(f, 0.0, 1000.0)
    print(corriente, [(round(d, 1), "estable" if derivada(f, d) < 0 else "inestable") for d in eq])
```

```text
5.0 [(50.5, 'estable'), (478.0, 'inestable')]
6.0 [(89.2, 'estable'), (348.5, 'inestable')]
6.5 [(129.0, 'estable'), (268.3, 'inestable')]
7.0 []
```

Con 5 A, el equilibrio estable está a 50,5 °C sobre el ambiente: los 75,5 °C del capítulo 2 de *Electrónica de potencia*. El inestable, a 478 °C de subida, no tiene sentido físico (el silicio no llega ahí), pero dice algo: el sistema aguanta una perturbación enorme antes de desbocarse. Al subir la corriente, los dos equilibrios se acercan: con 6,5 A están a 129 y 268 °C de subida. Con 7 A han desaparecido.

¿Cuánto tarda en destruirse con 7 A? Arrancando del ambiente, el tiempo para que la unión llegue a 175 °C (150 °C de subida) sale de una simulación, porque la ecuación no tiene fórmula. Con C = 2 J/K:

```python
def tiempo_hasta(f, inicio, limite, h=0.01):
    t, y = 0.0, inicio
    while y < limite:
        y, t = y + h * f(y), t + h
    return t


print(round(tiempo_hasta(lambda d: mosfet(d, 7.0), 0.0, 150.0)))  # => 558
print(round(tiempo_hasta(lambda d: mosfet(d, 6.8), 0.0, 150.0)))  # => 811
```

Más de nueve minutos con 7 A, y más de trece con 6,8 A. El desbocamiento no es una explosión instantánea: cerca de la bifurcación, las curvas casi se tocan y la temperatura pasa mucho tiempo subiendo despacio por la zona donde «casi» había equilibrio, el **cuello de botella** de la silla-nodo. Es una trampa en una prueba de laboratorio: con 6,8 A, a los cinco minutos la unión va por 122 °C y sube cada vez más despacio (30 °C en el primer minuto, 12 en el quinto), y parece que se va a estabilizar.

## Bifurcaciones: la silla-nodo

Lo que le pasa al MOSFET al subir la corriente es una **bifurcación**: un cambio en el número o la estabilidad de los equilibrios cuando un parámetro cruza un valor crítico. Esta en concreto, en la que un equilibrio estable y uno inestable se acercan, se juntan en uno solo y desaparecen, se llama **silla-nodo** (el nombre viene de cómo se ve en dos dimensiones, donde una silla y un nodo, que verás en el capítulo 11, chocan y desaparecen).

El instante de la bifurcación es aquel en que la recta es **tangente** a la exponencial: f = 0 y f′ = 0 a la vez. Con a = I²·R25:

```text
a·e^(K·ΔT) = ΔT/Rθ        (se cortan)
a·K·e^(K·ΔT) = 1/Rθ        (son tangentes)
```

Dividiendo la primera entre la segunda, ΔT = 1/K: en la bifurcación, la subida es 1/K ≈ 190 °C, independiente de Rθ. Sustituyendo, a = 1/(Rθ·K·e), y la corriente crítica es

```text
I_c = 1 / √(Rθ·K·e·R25)
```

```python
corriente_critica = 1 / math.sqrt(RTH_J * K * math.e * R25)
print(round(corriente_critica, 3), round(1 / K, 1))  # => 6.72 190.2
```

6,72 A, entre los 5 A que se estabilizaban y los 7 A que no. Pero ojo con la lectura de ingeniería: en la bifurcación la unión estaría a 25 + 190 = 215 °C, muy por encima de los 175 °C máximos de la hoja. El límite real de corriente sin disipador lo pone antes la temperatura máxima, no la bifurcación: el equilibrio estable llega a 150 °C de unión (125 de subida, con margen) con unos 6,47 A. La bifurcación dice que más allá no hay remedio; el límite de la hoja, que mucho antes ya no es seguro.

![Diagrama de bifurcación del MOSFET IRLZ44N sin disipador: la subida de temperatura de equilibrio de la unión sobre el ambiente, de 0 a 600 K, frente a la corriente, de 0 a 8 A. La rama azul continua, de equilibrios estables, sale de 0 y sube cada vez más deprisa; la rama gris discontinua, de equilibrios inestables, baja desde arriba. Las dos se juntan en un punto, marcado y rotulado, en 6,72 A y 190 K de subida: la silla-nodo. A la derecha de 6,72 A no hay ningún equilibrio, y la zona está rotulada «desbocamiento». Una línea horizontal discontinua, rotulada «Tj = 175 °C», marca los 150 K de subida, la temperatura máxima de la unión, que la rama estable cruza antes de llegar a la bifurcación. Las dos ramas están rotuladas «estable» e «inestable».](figures/04-ode-runaway-bifurcation.svg "La silla-nodo del MOSFET: el equilibrio estable y el inestable se juntan en 6,72 A y desaparecen")

La silla-nodo es la bifurcación más común en una dimensión, y siempre tiene el mismo aspecto cerca del punto crítico: f se parece a μ − y² (o a μ + y²), con μ la distancia del parámetro a su valor crítico. Con μ > 0 hay dos equilibrios en ±√μ; con μ = 0, uno; con μ < 0, ninguno. La logística con **cosecha** es otro ejemplo: si se pescan H toneladas al año de una población que crece logísticamente, y′ = y·(1 − y) − H, los equilibrios son (1 ± √(1 − 4H))/2, y existen mientras H ≤ 1/4. Una pesca un poco por encima de r·K/4, el máximo que la población puede reponer, no reduce la población a un nivel más bajo: la lleva a la extinción, por muy despacio que sea. El capítulo 12 presenta otra bifurcación, la de Hopf, en la que de un equilibrio que pierde la estabilidad nace una oscilación, y el 18, la cascada de bifurcaciones que lleva al caos.

## Con el ordenador: la corriente crítica sin fórmula

La fórmula de I_c salió porque el modelo exponencial deja despejar. Con una curva de R(T) medida, una tabla, no hay fórmula, pero sí un algoritmo: la corriente crítica es la mayor para la que existe un equilibrio, y existir o no es una pregunta de sí o no que se puede **bisecar**. Si con la corriente I hay un cambio de signo de f, I está por debajo de la crítica; si no, por encima. Esta función hace eso para cualquier f(ΔT, I), y la comprueba con el modelo exponencial y con una tabla interpolada a trozos con los puntos de la curva de la hoja (1 a 25 °C, unos 1,5 a 100 °C y 2,2 a 175 °C, los del capítulo 2 de *Electrónica de potencia*), prolongada en recta por encima:

```python
def corriente_critica_numerica(f, i_lo, i_hi, subida_max=1000.0, rondas=40):
    """Mayor corriente con algún equilibrio, por bisección sobre la corriente."""
    for _ in range(rondas):
        i = (i_lo + i_hi) / 2
        if equilibrios(lambda d: f(d, i), 0.0, subida_max):
            i_lo = i
        else:
            i_hi = i
    return (i_lo + i_hi) / 2


print(round(corriente_critica_numerica(mosfet, 1.0, 20.0), 3))  # => 6.72

TABLA = ((0.0, 1.0), (75.0, 1.5), (150.0, 2.2))       # (subida en K, R/R25)


def factor_tabla(subida):
    for (d0, r0), (d1, r1) in zip(TABLA, TABLA[1:]):
        if subida <= d1 or d1 == TABLA[-1][0]:
            return r0 + (r1 - r0) * (subida - d0) / (d1 - d0)


def mosfet_tabla(subida, corriente):
    return (corriente ** 2 * R25 * factor_tabla(subida) - subida / RTH_J) / C_J


print(round(corriente_critica_numerica(mosfet_tabla, 1.0, 20.0), 2))  # => 7.98
```

La bisección encuentra los 6,72 A de la fórmula sin conocerla. Con la tabla da 7,98 A, un 19 % más, y la razón es una lección de modelado: la bifurcación está en 190 °C de subida, 215 °C de unión, **fuera** de la curva de la hoja, que termina en 175 °C. Allí la tabla se ha prolongado con una recta, que crece más despacio que la exponencial, y el calor generado sale menor. Ninguno de los dos números es fiable, porque los dos dependen de cómo se extrapola una curva medida más allá de donde se midió; el límite de diseño de verdad, el de la temperatura máxima de la unión, cae dentro del rango medido y no tiene ese problema. Cuarenta rondas de bisección, cada una con una búsqueda de ceros de dos mil puntos, son menos de cien mil evaluaciones de f: una fracción de segundo. Con el mismo programa se estudia cualquier otro modelo de calentamiento: un regulador lineal, una resistencia NTC que se calienta y baja su resistencia, una batería cuya química produce calor que acelera la propia química. En cada caso, la pregunta de seguridad es la misma: dónde está la silla-nodo, y si el modelo es de fiar allí.

## Resumen

- En una autónoma y′ = f(y), los **equilibrios** son los ceros de f. Las soluciones son monótonas, no cruzan ningún equilibrio y, si están acotadas, tienden a uno. Una autónoma de primer orden **no puede oscilar**.
- Un equilibrio es **asintóticamente estable** si f′(y*) < 0 e **inestable** si f′(y*) > 0; la constante de tiempo local es 1/|f′(y*)|. Con f′(y*) = 0 decide el término siguiente (y′ = −y³ estable pero lento, y′ = y² semiestable).
- La **línea de fases**, el signo de f entre los equilibrios dibujado con flechas, resume el comportamiento cualitativo.
- La **logística**, y′ = y·(1 − y), tiene un equilibrio inestable en 0 y uno estable en la capacidad; su solución en S crece más deprisa en y = 1/2 y tarda 2·ln 99 ≈ 9,2/r en ir del 1 % al 99 %.
- El MOSFET cuya resistencia crece con la temperatura tiene un equilibrio estable y uno inestable que se juntan en una **silla-nodo** con I_c = 1/√(Rθ·K·e·R25) = 6,72 A (sin disipador) y ΔT = 1/K. Por encima no hay equilibrio y la temperatura se desboca, despacio cerca del punto crítico.
- La corriente crítica se puede calcular sin fórmula, bisecando la existencia de equilibrios. Pero el límite de diseño suele llegar antes, por la temperatura máxima.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Dibuja la línea de fases de y′ = y·(1 − y)·(y − 0,3) y clasifica sus equilibrios. ¿Qué le pasa a una población con este modelo si empieza en 0,25? ¿Y en 0,35?</summary>

Los equilibrios son 0, 0,3 y 1. El signo de f: para y < 0, los tres factores son negativo, positivo y negativo, f > 0; entre 0 y 0,3, positivo, positivo, negativo: f < 0; entre 0,3 y 1, todo positivo: f > 0; por encima de 1, f < 0. Así que 0 es estable (las flechas llegan de los dos lados), 0,3 inestable y 1 estable. Con 0,25 la población baja a 0: se extingue. Con 0,35 sube a la capacidad. Es el **efecto Allee**: por debajo de un umbral, la población es demasiado escasa para reproducirse bien (no encuentra pareja, no se defiende en grupo) y desaparece. Es el modelo de por qué una especie puede extinguirse aunque queden individuos, y la misma forma aparece en circuitos biestables.

```python
allee = lambda y: y * (1 - y) * (y - 0.3)
print([(round(e, 3) + 0.0, derivada(allee, e) < 0) for e in equilibrios(allee, -0.5, 1.5, n=2001)])  # => [(0.0, True), (0.3, False), (1.0, True)]
print(round(euler(allee, 0.25, 0.01, 20000), 4), round(euler(allee, 0.35, 0.01, 20000), 4))  # => 0.0 1.0
```
</details>

<details class="ej" markdown="1">
<summary>2. En la logística, ¿cuánto se tarda en pasar del 10 % al 90 % de la capacidad? Calcúlalo con la fórmula y compruébalo con Euler. Si una bacteria con r = ln 2/(20 min) crece logísticamente, ¿cuántos minutos son?</summary>

Despejando t en la fórmula de la solución con y0 = p, el tiempo para llegar a 1 − p es ln(((1 − p)/p)²) = 2·ln((1 − p)/p). Con p = 0,1, 2·ln 9 ≈ 4,39 en unidades de 1/r. Con r = ln 2/20 min⁻¹, 1/r = 28,9 min, y el tiempo es unos 127 minutos: poco más de dos horas, lo que se tarda en hacer seis duplicaciones y pico sin freno.

```python
t_10_90 = 2 * math.log(9)
pasos = round(t_10_90 / 0.0001)
print(round(t_10_90, 3), round(euler(logistica, 0.1, 0.0001, pasos), 4))  # => 4.394 0.9
print(round(t_10_90 * 20 / math.log(2)))  # => 127
```
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: el mismo IRLZ44N, ahora con un disipador que deja la resistencia térmica total en 12 °C/W. ¿Cuál es su corriente crítica? ¿Y la corriente con la que la unión llega a 150 °C en ambiente de 25 °C? ¿Cuál de los dos límites manda?</summary>

Con Rθ = 12 °C/W, la fórmula da I_c = 1/√(12·K·e·0,025) ≈ 15,3 A, y la subida en la bifurcación sigue siendo 1/K = 190 °C. Para la unión a 150 °C (125 de subida), la condición de equilibrio I²·R25·e^(K·125)·Rθ = 125 da I = √(125/(Rθ·R25·e^(K·125))) ≈ 14,7 A.

```python
rth_d = 12.0
print(round(1 / math.sqrt(rth_d * K * math.e * R25), 1))  # => 15.3
print(round(math.sqrt(125 / (rth_d * R25 * math.exp(K * 125))), 1))  # => 14.7
```

Manda la temperatura máxima, 14,7 A, por poco. El disipador ha multiplicado por más de dos la corriente admisible (de 6,5 a 14,7 A), porque la corriente crítica va como 1/√Rθ. Pero fíjate en lo cerca que están los dos límites: a 14,7 A, el equilibrio estable está a 125 °C de subida y el inestable, no muy lejos; un ventilador que se para o un ambiente de 45 °C en verano pueden empujar el sistema por encima de la silla-nodo. Por eso la regla de *derating* del capítulo 2 de *Electrónica de potencia* pide trabajar muy por debajo de los máximos: el margen no es solo de temperatura, también de distancia a la bifurcación.
</details>
