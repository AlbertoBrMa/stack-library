# Funciones de varias variables

Hasta aquí, cada función del libro tenía una sola entrada: la tensión del condensador dependía del tiempo, la potencia en la carga dependía de su resistencia. Casi nada en ingeniería es tan sencillo. La potencia que disipa una resistencia depende de la tensión **y** de la resistencia; la temperatura de una placa depende de la posición en dos direcciones; el retardo de un circuito RC depende de R, de C, de la tensión de alimentación y del umbral del comparador que lo lee; y el error de un modelo de aprendizaje automático depende de todos sus parámetros a la vez, que pueden ser millones.

Este capítulo lleva las ideas de las partes I y II a funciones con varias entradas: cómo se dibujan, por qué un límite en el plano es más delicado que en la recta, qué son las **derivadas parciales** y el **plano tangente**, y cómo la **diferencial total** responde a una pregunta muy práctica: si cada componente tiene su tolerancia, ¿cuánto se puede desviar el resultado? El capítulo 22 usará todo esto para buscar mínimos, que es lo que hace un algoritmo que entrena un modelo.

## Funciones de dos o más variables

La potencia que disipa una resistencia R con una tensión V es P = V²/R. Para saber cuánto vale hay que dar **dos** números. Con una tabla, como en el capítulo 2:

```python
def potencia(v, r):
    return v ** 2 / r


print("V\\R " + "".join(f"{r:>8}" for r in (10, 22, 47, 100)))
for v in (3.3, 5.0, 12.0):
    print(f"{v:4} " + "".join(f"{potencia(v, r):8.3f}" for r in (10, 22, 47, 100)))
```

```text
V\R       10      22      47     100
 3.3    1.089   0.495   0.232   0.109
 5.0    2.500   1.136   0.532   0.250
12.0   14.400   6.545   3.064   1.440
```

Una **función de dos variables** es una regla que asigna un número f(x, y) a cada pareja (x, y) de un conjunto del plano, su **dominio**. Aquí, el dominio son las parejas con R > 0 (con R = 0 la fórmula divide entre cero, y una resistencia negativa no tiene sentido físico). Con tres variables se escribe f(x, y, z), y con muchas, f(x₁, x₂, …, xₙ), o f(**x**), donde **x** = (x₁, …, xₙ) es un vector: una lista ordenada de n números. En Python, una función de varias variables es una función con varios argumentos, o con uno que es una tupla.

Cada pareja es un punto de un plano, aunque sea abstracto (el plano V–R). Cuando el plano es físico, la pareja es una posición, como en el ejemplo de casi todo el capítulo: un regulador lineal que disipa calor en el centro de una placa de circuito impreso, con la temperatura (en °C) en el punto (x, y) en centímetros dada por

T(x, y) = 25 + 40·e^(−(x² + 2y²)/4)

Es un modelo inventado para el libro, con la forma típica: 65 °C en el centro, 25 °C (el ambiente) lejos, y una caída más rápida a lo largo de y, por el factor 2 de y².

```python
import math


def temperatura(x, y):
    return 25 + 40 * math.exp(-(x ** 2 + 2 * y ** 2) / 4)


print(temperatura(0, 0))  # => 65.0
print(round(temperatura(2, 0), 2), round(temperatura(0, 2), 2))  # => 39.72 30.41
```

A 2 cm del centro hacia x quedan casi 40 °C; a 2 cm hacia y, 30 °C.

## Superficies y curvas de nivel

La gráfica de una función de una variable es una curva: los puntos (x, f(x)). La de una función de dos variables son los puntos (x, y, f(x, y)) del espacio: una **superficie**, con la altura sobre cada punto del plano igual al valor de la función. Para la placa es una colina con la cima en el centro:

![Superficie en perspectiva, dibujada como una malla de cuadriláteros, de la temperatura de la placa sobre el cuadrado de x y y entre −3 y 3 cm, con el eje x hacia delante a la derecha, el eje y hacia el fondo a la derecha y el eje T hacia arriba. La superficie es una colina con la cima en el centro, alargada a lo largo de x. Sobre ella hay dos curvas: en azul, el corte con y fija en −0,6 cm, que recorre la colina en la dirección de x; en amarillo, el corte con x fija en 1,2 cm, que la recorre en la dirección de y. Las dos se cruzan en un punto negro, en el flanco de la colina, sobre el que se apoya un trozo de plano azul translúcido: el plano tangente, que contiene las dos rectas tangentes a los cortes, dibujadas a trazos en azul y amarillo.](figures/21-plate-surface.svg "La temperatura de la placa como superficie, con dos cortes por el punto (1,2; −0,6) y su plano tangente")

Una superficie en perspectiva se entiende bien pero se mide mal. Los mapas topográficos dibujan en su lugar las **curvas de nivel**, los puntos de igual altura. Una curva de nivel de f es el conjunto de puntos con f(x, y) = c, para un valor c fijo. En la placa son **isotermas**:

![Mapa de curvas de nivel de la temperatura de la placa, con x de −3 a 3 cm en horizontal y y de −2,4 a 2,4 cm en vertical. Las isotermas de 30, 35, 40, 45, 50, 55 y 60 °C son elipses concéntricas alrededor del centro, más anchas en x que en y; la de 60 °C es la más pequeña, y la de 30 °C, la más grande, llega hasta x = ±2,9 cm y y = ±2 cm. Cada una lleva su valor en lo alto. Las elipses están más juntas a lo largo del eje y que del eje x, y más juntas a media ladera que cerca de la cima o del borde: ahí la temperatura cambia más deprisa con la distancia. Un punto negro marca el punto (1,2; −0,6).](figures/21-plate-contours.svg "Isotermas de la placa cada 5 °C: donde están más juntas, la temperatura cambia más deprisa")

Las curvas de nivel se leen así: moverse **a lo largo** de una no cambia la temperatura; moverse **de una a la siguiente** la cambia 5 °C. Donde están juntas, ese cambio se produce en poca distancia: la pendiente es grande. Aquí están más juntas a lo largo de y, como pedía el factor 2, y a media ladera más que en la cima, que es casi plana.

Para esta función se pueden despejar. T = c significa e^(−(x² + 2y²)/4) = (c − 25)/40, y tomando logaritmos (capítulo 3), x² + 2y² = −4·ln((c − 25)/40): una elipse con semiejes a = √(−4·ln((c − 25)/40)) en x y a/√2 en y. Casi nunca se pueden despejar, y entonces se buscan con números: a lo largo del eje x, T(x, 0) − c cambia de signo entre 0 y 3, y la bisección del capítulo 4 encuentra dónde.

```python
def biseccion(g, a, b, tolerancia=1e-12):
    """Raíz de g entre a y b, si g(a) y g(b) tienen signos opuestos (teorema de Bolzano)."""
    while b - a > tolerancia:
        m = (a + b) / 2
        if (g(a) < 0) == (g(m) < 0):
            a = m
        else:
            b = m
    return (a + b) / 2


for c in (30, 45, 60):
    semieje = biseccion(lambda x: temperatura(x, 0) - c, 0, 4)
    print(c, round(semieje, 6), round(math.sqrt(-4 * math.log((c - 25) / 40)), 6))
```

```text
30 2.884054 2.884054
45 1.665109 1.665109
60 0.730839 0.730839
```

Con tres variables, f(x, y, z) = c es una **superficie de nivel**, como las equipotenciales de una carga (capítulo 7 de *Electromagnetismo y ondas*). Con cuatro o más ya no se puede dibujar nada entero: se dibujan cortes, fijando todas las variables menos dos.

## Límites y continuidad en el plano

En la recta, a un punto se llega por dos lados, y el límite existe si los dos límites laterales coinciden (capítulo 4). En el plano se llega a un punto por **infinitos caminos**: rectas con cualquier inclinación, parábolas, espirales. El límite de f(x, y) cuando (x, y) tiende a (a, b) es L si f se acerca a L **por todos**.

La definición precisa es la del capítulo 4 cambiando el intervalo por un disco: lim f(x, y) = L cuando (x, y) → (a, b) si, para cada ε > 0, hay un δ > 0 tal que, siempre que la distancia de (x, y) a (a, b), √((x − a)² + (y − b)²), sea menor que δ y mayor que cero, se cumple |f(x, y) − L| < ε. El juego es el mismo: tú pides una precisión ε, yo te doy un radio δ, y dentro de ese disco (sin contar el centro) la función no se aparta de L más de ε, se llegue como se llegue.

Un caso donde todo va bien: g(x, y) = sin(x² + y²)/(x² + y²). Solo depende de la distancia al origen, r² = x² + y², y sin(u)/u → 1 cuando u → 0 (capítulo 4). Cualquier camino hacia el origen hace que r² → 0, así que el límite es 1. Un caso donde no: h(x, y) = x·y/(x² + y²). Acércate por la recta y = m·x:

```python
def h(x, y):
    return x * y / (x ** 2 + y ** 2)


for m in (0, 0.5, 1, -1, 3):
    print(m, [round(h(t, m * t), 6) for t in (0.1, 0.001, 1e-6)])
```

```text
0 [0.0, 0.0, 0.0]
0.5 [0.4, 0.4, 0.4]
1 [0.5, 0.5, 0.5]
-1 [-0.5, -0.5, -0.5]
3 [0.3, 0.3, 0.3]
```

Por cada recta, h es constante: h(t, m·t) = m·t²/(t² + m²·t²) = m/(1 + m²), que no depende de t. Por el eje x vale 0; por la diagonal, 0,5. En cualquier disco alrededor del origen, por pequeño que sea, h toma todos los valores entre −0,5 y 0,5, y no hay ningún L al que se acerque. Las curvas de nivel lo enseñan de un vistazo: son rectas que pasan por el origen, todas ellas.

![Curvas de nivel de la función h igual a x por y entre x al cuadrado más y al cuadrado, en el cuadrado de −1 a 1. Son rectas que pasan por el origen, sin llegar a tocarlo: el eje x y el eje y son la curva de valor 0; la diagonal que sube hacia la derecha es la de 0,5, y la que baja, la de −0,5; entre ellas, en azul, las de 0,4 y 0,3 a cada lado de la diagonal que sube, y en amarillo, las de −0,4 y −0,3 alrededor de la que baja. Cada recta lleva su valor en el extremo de la derecha o de arriba; todas menos las de ±0,5 salen por parejas simétricas respecto de una diagonal, porque m y 1/m dan el mismo valor. Un círculo hueco marca el origen, donde todas se juntan.](figures/21-no-limit.svg "Las curvas de nivel de x·y/(x² + y²) son rectas que se juntan en el origen: allí no hay límite")

Comprobar rectas no basta. La función k(x, y) = x²·y/(x⁴ + y²) tiende a 0 por **todas** las rectas que pasan por el origen, pero por la parábola y = x² vale x⁴/(2x⁴) = 1/2 siempre:

```python
def k(x, y):
    return x ** 2 * y / (x ** 4 + y ** 2)


t = 1e-4
print([round(k(t, m * t), 6) for m in (0.5, 1, 10)], round(k(t, t ** 2), 6))  # => [0.0002, 0.0001, 1e-05] 0.5
```

Por las rectas el valor baja hacia 0 (aquí ya va por 10⁻⁴ o menos); por la parábola se queda en 0,5. Para **demostrar** que un límite existe hay que acotar la función en todo un disco, no probar caminos. El truco más útil es pasar a la distancia r: para f(x, y) = x²·y/(x² + y²), como x² ≤ x² + y², el cociente x²/(x² + y²) es como mucho 1, y |f(x, y)| ≤ |y| ≤ r. Si r < ε, |f| < ε: con δ = ε basta, y el límite es 0. Es el teorema del sándwich del capítulo 4 con la distancia al punto como guía.

Una función es **continua** en (a, b) si existe el límite allí y coincide con f(a, b). Sumas, productos, cocientes (sin anular el denominador) y composiciones de funciones continuas son continuas: los polinomios en x e y, la temperatura de la placa y V²/R (con R > 0) lo son en todo su dominio. Los problemas están en las divisiones por cero: ningún valor de h(0, 0) hace continua a h.

## Derivadas parciales

¿Cuánto cambia la temperatura de la placa al moverte un poco desde el punto (1,2; −0,6)? Depende de hacia dónde. La pregunta más sencilla es moverse solo a lo largo de x, con y fija: eso convierte T en una función de una sola variable, T(x, −0,6), cuya gráfica es el corte azul de la superficie. Su derivada es la **derivada parcial de T respecto de x**:

∂T/∂x (a, b) = lim (T(a + Δx, b) − T(a, b))/Δx cuando Δx → 0

Igual con y fija la otra. La ∂ («de» redonda, o «parcial») avisa de que la función tiene más variables y de que las demás se quedan quietas. También se escribe T_x o ∂ₓT. Con números, es la diferencia centrada del capítulo 5 moviendo una sola coordenada:

```python
def parcial_x(f, x, y, paso=1e-5):
    return (f(x + paso, y) - f(x - paso, y)) / (2 * paso)


def parcial_y(f, x, y, paso=1e-5):
    return (f(x, y + paso) - f(x, y - paso)) / (2 * paso)


x0, y0 = 1.2, -0.6
print(round(temperatura(x0, y0), 4))  # => 48.3099
print(round(parcial_x(temperatura, x0, y0), 4), round(parcial_y(temperatura, x0, y0), 4))  # => -13.986 13.986
```

En ese punto, 48,3 °C. Al avanzar en x la temperatura baja a razón de 14,0 °C por centímetro (te alejas del centro); al avanzar en y, **sube** al mismo ritmo, porque y = −0,6 está por debajo del centro y avanzar en y te acerca a él. Que salgan iguales es casualidad de este punto (más abajo verás por qué).

Con fórmulas, se deriva con las reglas del capítulo 6 tratando las otras variables como constantes. En T = 25 + 40·e^(u), con u = −(x² + 2y²)/4, la regla de la cadena da ∂T/∂x = 40·e^(u)·∂u/∂x, y ∂u/∂x = −2x/4 = −x/2 (el término 2y² no depende de x: es una constante, y su derivada es cero). Igual con y:

- ∂T/∂x = −20·x·e^(−(x² + 2y²)/4)
- ∂T/∂y = −40·y·e^(−(x² + 2y²)/4)

En (1,2; −0,6), −20·1,2 = −24 y −40·(−0,6) = 24, multiplicados por el mismo factor e^(u): de ahí que las dos parciales tengan el mismo tamaño. Las unidades son las de la función entre las de la variable, °C/cm.

```python
factor = math.exp(-(x0 ** 2 + 2 * y0 ** 2) / 4)
print(round(-20 * x0 * factor, 4), round(-40 * y0 * factor, 4))  # => -13.986 13.986
```

Con la potencia: ∂P/∂V = 2V/R es cuánto sube P por cada voltio más con R fija, y ∂P/∂R = −V²/R², cuánto baja por cada ohmio más con V fija (con 5 V sobre 10 Ω, 1 W/V y −0,25 W/Ω). Son ritmos de cambio con todo lo demás congelado, lo que mide un experimento que cambia una cosa cada vez.

### Derivadas de orden superior

Cada parcial es otra función de x y de y, y se puede volver a derivar. Hay cuatro de segundo orden: ∂²T/∂x², ∂²T/∂y², y dos **cruzadas**, ∂²T/∂y∂x (derivar primero respecto de x y luego respecto de y) y ∂²T/∂x∂y (al revés). Miden cómo cambia la pendiente en x al moverte en y, y viceversa. En casi todas las funciones que vas a ver, las dos cruzadas son iguales:

**Teorema de Schwarz** (o de Clairaut). Si las derivadas cruzadas existen y son continuas alrededor de un punto, son iguales en él: ∂²f/∂x∂y = ∂²f/∂y∂x.

La demostración (que se omite) aplica dos veces el teorema del valor medio del capítulo 7 a la combinación f(a + h, b + k) − f(a + h, b) − f(a, b + k) + f(a, b), que es simétrica en x e y. La hipótesis de continuidad importa; el contraejemplo clásico es f(x, y) = x·y·(x² − y²)/(x² + y²) con f(0, 0) = 0, una función continua y con parciales en todas partes cuyas cruzadas en el origen salen −1 y +1:

```python
def peano(x, y):
    return 0.0 if x == y == 0 else x * y * (x ** 2 - y ** 2) / (x ** 2 + y ** 2)


fina, gruesa = 1e-7, 1e-3      # el paso de dentro tiene que ser mucho menor que el de fuera
fx = lambda x, y: (peano(x + fina, y) - peano(x - fina, y)) / (2 * fina)
fy = lambda x, y: (peano(x, y + fina) - peano(x, y - fina)) / (2 * fina)
print(round((fx(0, gruesa) - fx(0, -gruesa)) / (2 * gruesa), 4))  # => -1.0
print(round((fy(gruesa, 0) - fy(-gruesa, 0)) / (2 * gruesa), 4))  # => 1.0
```

La primera cuenta deriva ∂f/∂x respecto de y; la segunda, ∂f/∂y respecto de x. Aquí las segundas derivadas saltan en el origen y el teorema no se aplica. Con las funciones construidas con las piezas de siempre, lejos de las divisiones por cero, el orden no importa.

## El plano tangente y la diferenciabilidad

En el capítulo 8, la recta tangente era la mejor aproximación lineal de una función: si haces zoom en una curva derivable, acaba pareciendo recta. Con una superficie, el zoom la hace parecer **plana**, y el plano al que se parece es el **plano tangente**. Contiene las dos rectas tangentes a los cortes (las líneas a trazos de la primera figura), con pendiente ∂T/∂x en la dirección de x y ∂T/∂y en la de y, así que su ecuación es

z = f(a, b) + ∂f/∂x(a, b)·(x − a) + ∂f/∂y(a, b)·(y − b)

Aproximar la función por ese plano es la versión con dos variables de la aproximación lineal del capítulo 8. ¿Cómo de buena es? Aléjate una distancia d del punto en una dirección cualquiera (aquí, a 30° del eje x) y mide el error:

```python
tx, ty = parcial_x(temperatura, x0, y0), parcial_y(temperatura, x0, y0)
plano = lambda x, y: temperatura(x0, y0) + tx * (x - x0) + ty * (y - y0)
c30, s30 = math.cos(math.radians(30)), math.sin(math.radians(30))
for d in (0.4, 0.2, 0.1, 0.05):
    x, y = x0 + d * c30, y0 + d * s30
    error = temperatura(x, y) - plano(x, y)
    print(d, round(error, 5), round(error / d ** 2, 3))
```

```text
0.4 -0.95387 -5.962
0.2 -0.25496 -6.374
0.1 -0.06557 -6.557
0.05 -0.0166 -6.642
```

Cada vez que d se divide entre dos, el error se divide aproximadamente entre cuatro, y error/d² se acerca a un número fijo (que sale de las segundas derivadas: el capítulo 22 lo usa). El error es del orden de d²: mucho menor que d cuando d es pequeña. Eso tiene nombre.

**Definición.** f es **diferenciable** en (a, b) si existen números A y B tales que el error de aproximarla por el plano z = f(a, b) + A·(x − a) + B·(y − b), dividido entre la distancia d al punto, tiende a cero cuando d → 0, llegues por donde llegues. Entonces A y B son por fuerza las parciales, y el plano es el tangente.

En una variable, tener derivada y ser diferenciable es lo mismo. En dos, **no**: que existan las parciales no basta. La función h de antes (con h(0, 0) = 0) vale 0 en todo el eje x y en todo el eje y, así que sus dos parciales en el origen existen y valen 0; el candidato a plano tangente sería z = 0. Pero por la diagonal h vale 0,5 a cualquier distancia: el error no baja, ni siquiera es continua. Las parciales solo miran a lo largo de dos rectas, y la función puede hacer cualquier cosa entre ellas.

**Teorema.** Si las parciales de f existen alrededor de (a, b) y son **continuas** en (a, b), f es diferenciable allí.

La idea de la demostración: para ir de (a, b) a (a + Δx, b + Δy), muévete primero en x y luego en y. En cada tramo, el teorema del valor medio (capítulo 7) dice que el cambio es la parcial en algún punto intermedio por lo recorrido, y la continuidad asegura que esas parciales intermedias se parecen a las de (a, b) tanto como quieras. La placa, la potencia y todo lo construido con exponenciales, potencias y senos cumple la hipótesis donde está definido.

## La diferencial total

El plano tangente dice cuánto cambia f cuando las dos variables cambian a la vez un poco. Llamando Δf al cambio de la función y Δx, Δy a los de las variables,

Δf ≈ ∂f/∂x·Δx + ∂f/∂y·Δy

Con cambios tan pequeños como se quiera se escribe con d, la **diferencial total**: df = ∂f/∂x·dx + ∂f/∂y·dy (con n variables, n términos). **El cambio total es la suma de lo que aporta cada variable**; las interacciones (el término Δx·Δy de un producto) son de segundo orden y se pierden, como en el capítulo 8.

### La regla de la cadena con varias variables

Un sensor recorre la placa: su posición en el instante t es (x(t), y(t)), y lee T(x(t), y(t)). ¿A qué ritmo cambia la lectura? Dividiendo la diferencial entre dt:

dT/dt = ∂T/∂x·dx/dt + ∂T/∂y·dy/dt

Es la regla de la cadena del capítulo 6 con dos caminos por los que t llega a T: a través de x y a través de y. Si el sensor pasa por (1,2; −0,6) moviéndose a 2 cm/s en x y a 1 cm/s en y:

```python
ruta = lambda t: (x0 + 2 * t, y0 + 1 * t)       # en t = 0 está en (x0, y0)
paso = 1e-5
lectura = lambda t: temperatura(*ruta(t))
directa = (lectura(paso) - lectura(-paso)) / (2 * paso)
print(round(directa, 4), round(tx * 2 + ty * 1, 4))  # => -13.986 -13.986
```

Al moverse en x baja 28,0 °C/s (dos centímetros por segundo a 14,0 °C/cm) y al moverse en y sube 14,0 °C/s: en total baja 14,0 °C/s, lo mismo que la derivada calculada «a lo bruto» sobre la lectura. Esta regla es la que hace funcionar la retropropagación del capítulo 9 en redes con varios caminos, y la que llevará al gradiente en el capítulo 22.

### Propagación de errores

La diferencial total contesta una pregunta de todos los días: si cada componente tiene su tolerancia, ¿cuánto se desvía el resultado? El capítulo 8 la respondía con una sola fuente de error; con varias, cada una aporta su parcial por su desviación. Toma la constante de tiempo del RC de referencia, τ = R·C, con R = 10 kΩ y C = 100 µF (τ = 1 s). Sus parciales son ∂τ/∂R = C y ∂τ/∂C = R, así que

dτ = C·dR + R·dC, y dividiendo entre τ = R·C: dτ/τ = dR/R + dC/C

En un producto, **los errores relativos se suman**. Con una resistencia del 1 % y un electrolítico del 20 %, τ se puede desviar hasta un 21 % en el peor caso, y el condensador manda. La cuenta exacta en la esquina peor da 1,01·1,20 = 1,212, un 21,2 %: el 0,2 % que falta es el producto de los dos errores, el término de segundo orden que la diferencial desprecia.

Con potencias, el truco es tomar logaritmos antes de derivar (la **derivada logarítmica**): de P = V²/R sale ln P = 2·ln V − ln R, y diferenciando, dP/P = 2·dV/V − dR/R. El exponente multiplica el error relativo: un 1 % de error en la tensión es un 2 % en la potencia.

Sumar los valores absolutos de cada contribución da el **peor caso**: todas las desviaciones a la vez y en el sentido malo. Es una cota segura y pesimista. Si los errores son aleatorios e independientes (cada resistencia de la caja se desvía a su aire), lo habitual es que unas desviaciones compensen otras, y la dispersión del resultado se calcula sumando **cuadrados**: si cada variable tiene una desviación típica σᵢ, la del resultado es aproximadamente

σ_f ≈ √((∂f/∂x₁·σ₁)² + (∂f/∂x₂·σ₂)² + …)

Es la «suma cuadrática» (RSS, *root sum of squares*). Por qué son cuadrados lo explicará *Probabilidad y procesos aleatorios*; aquí basta comprobarlo con números, sorteando muchas resistencias y condensadores con `random.gauss` y mirando cuánto se dispersa τ:

```python
import random
import statistics

azar = random.Random(2026)
R, C = 10e3, 100e-6
sigma_r, sigma_c = 0.01, 0.10            # desviaciones típicas relativas: 1 % y 10 %
taus = [R * (1 + azar.gauss(0, sigma_r)) * C * (1 + azar.gauss(0, sigma_c)) for _ in range(100_000)]
print(round(statistics.stdev(taus) / (R * C), 3), round(math.hypot(sigma_r, sigma_c), 3))  # => 0.1 0.1
print(round(sigma_r + sigma_c, 3))  # => 0.11
```

La simulación da el 10 % que predice la suma cuadrática (√(1² + 10²) ≈ 10,05 %), no el 11 % de sumar sin más. Con muchos componentes la diferencia crece: diez errores independientes del 1 % dan un 3,2 % (√10 %), no un 10 %. El peor caso se usa cuando un fallo no es admisible (un circuito de seguridad); la suma cuadrática, para saber cuántas unidades de una producción saldrán bien.

## Con el ordenador: la tolerancia de un retardo RC

Un circuito de arranque retrasa una señal con el RC de referencia: el condensador se carga hacia la alimentación Vs, y un comparador dispara cuando la tensión cruza un umbral Vu. Como v(t) = Vs·(1 − e^(−t/τ)), el disparo llega en

t = R·C·ln(Vs/(Vs − Vu))

Con Vs = 5 V y Vu = 2,5 V, t = ln 2 ≈ 0,693 s. Las tolerancias: R ±1 %, C ±20 %, la alimentación USB ±5 % y la referencia del umbral ±2 %. ¿Entre qué valores puede salir el retardo? Primero, las cuatro parciales con números (relativas: cuánto cambia t, en tanto por uno, por cada tanto por uno de cada variable), y la estimación del peor caso:

```python
def retardo(r, c, vs, vu):
    return r * c * math.log(vs / (vs - vu))


nominal = {"r": 10e3, "c": 100e-6, "vs": 5.0, "vu": 2.5}
tolerancia = {"r": 0.01, "c": 0.20, "vs": 0.05, "vu": 0.02}
t0 = retardo(**nominal)


def sensibilidad(nombre, relativo=1e-6):
    """(∂t/∂x)·(x/t): el tanto por uno que cambia t por cada tanto por uno que cambia x."""
    arriba, abajo = dict(nominal), dict(nominal)
    arriba[nombre] *= 1 + relativo
    abajo[nombre] *= 1 - relativo
    return (retardo(**arriba) - retardo(**abajo)) / (2 * relativo * t0)


sens = {nombre: sensibilidad(nombre) for nombre in nominal}
print(round(t0, 4), {n: round(s, 3) for n, s in sens.items()})  # => 0.6931 {'r': 1.0, 'c': 1.0, 'vs': -1.443, 'vu': 1.443}
peor = sum(abs(sens[n]) * tolerancia[n] for n in nominal)
print(round(peor, 4))  # => 0.311
```

R y C entran con sensibilidad 1, como en τ. La alimentación y el umbral entran con ±1,443 (es 1/ln 2: deriva el logaritmo para comprobarlo), y con signos opuestos: subir la alimentación adelanta el disparo, subir el umbral lo retrasa. La diferencial predice como mucho un ±31 % en el peor caso. Comprobémoslo evaluando el retardo de verdad en las 16 esquinas (cada variable en su mínimo o su máximo), y con la suma cuadrática frente a un sorteo uniforme dentro de las tolerancias (una variable uniforme entre −a y a tiene desviación típica a/√3):

```python
import itertools

esquinas = []
for signos in itertools.product((-1, 1), repeat=4):
    valores = {n: nominal[n] * (1 + s * tolerancia[n]) for n, s in zip(nominal, signos)}
    esquinas.append(retardo(**valores) / t0 - 1)
print(round(min(esquinas), 4), round(max(esquinas), 4))  # => -0.2817 0.3458

rss = math.sqrt(sum((sens[n] * tolerancia[n] / math.sqrt(3)) ** 2 for n in nominal))
azar = random.Random(2026)
muestras = [retardo(**{n: nominal[n] * (1 + azar.uniform(-1, 1) * tolerancia[n]) for n in nominal}) / t0
            for _ in range(100_000)]
print(round(rss, 4), round(statistics.stdev(muestras), 4))  # => 0.124 0.1247
```

Las esquinas dan entre −28 % y +35 %: la diferencial (±31 %) acierta el tamaño pero no la asimetría, porque con tolerancias tan grandes los términos de segundo orden ya pesan. La dispersión típica la predice muy bien: un 12,4 % frente al 12,5 % del sorteo.

¿Qué se puede mejorar? La sensibilidad dice dónde mirar. El condensador aporta un 20 % de los 31 %; la alimentación y el umbral, un 7,2 % y un 2,9 %, y la resistencia, el 1 % que queda. Pero hay un arreglo mejor que comprar componentes caros: sacar el umbral de la propia alimentación con un divisor, Vu = k·Vs. Entonces t = R·C·ln(1/(1 − k)) y **Vs desaparece de la fórmula**: su parcial es cero.

```python
k = 0.5
con_divisor = lambda vs: retardo(10e3, 100e-6, vs, k * vs)
print(round((con_divisor(5.25) - con_divisor(4.75)) / t0, 12))  # => 0.0
```

Es la idea de las medidas ratiométricas (capítulo 26 de *Electrónica analógica*): que la fuente de error afecte por igual a la señal y a la referencia para que se cancele en el cociente. La parcial nula es su versión matemática.

## Resumen

- Una función de varias variables asigna un número a cada punto de su dominio, f(x, y) o f(**x**). Su gráfica con dos variables es una superficie, y sus **curvas de nivel**, f(x, y) = c, la describen en el plano: donde están juntas, la función cambia deprisa.
- Un **límite** en el plano tiene que ser el mismo por todos los caminos. Probar rectas no basta (x²·y/(x⁴ + y²)); para demostrarlo, se acota la función en un disco usando la distancia al punto. Las funciones construidas con las piezas de siempre son **continuas** donde están definidas.
- La **derivada parcial** ∂f/∂x es la derivada ordinaria con las demás variables fijas: la pendiente de un corte. Se calcula con las reglas de siempre o con diferencias centradas en una sola coordenada. Las cruzadas son iguales si son continuas (**Schwarz**), y hay contraejemplos cuando no.
- El **plano tangente**, z = f(a, b) + f_x·(x − a) + f_y·(y − b), aproxima la función con un error del orden de d². Una función es **diferenciable** si ese error dividido entre d tiende a cero; tener parciales no basta, tenerlas continuas sí.
- La **diferencial total**, df = f_x·dx + f_y·dy, suma lo que aporta cada variable. Da la **regla de la cadena** con varias variables y la **propagación de errores**: en productos y potencias se suman los errores relativos multiplicados por los exponentes; el **peor caso** suma valores absolutos y la **suma cuadrática** da la dispersión de errores independientes.
- Las **sensibilidades** (∂f/∂x)·(x/f) dicen qué componente manda en un error, y una parcial nula señala un diseño que cancela una fuente de error.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Tiene límite f(x, y) = (x² − y²)/(x² + y²) en el origen? ¿Y g(x, y) = (x³ − y³)/(x² + y²)?</summary>

Para f, prueba rectas y = m·x: f(t, m·t) = (1 − m²)/(1 + m²), que depende de m. Por el eje x vale 1; por el eje y, −1; por la diagonal, 0. Distintos caminos dan distintos valores: **no hay límite**. Sus curvas de nivel, como las de h, son rectas por el origen.

Para g, las rectas dan g(t, m·t) = t·(1 − m³)/(1 + m²) → 0, pero eso no demuestra nada (recuerda k). Hay que acotar. Como |x| ≤ r y |y| ≤ r, con r = √(x² + y²), |x³ − y³| ≤ |x|³ + |y|³ ≤ 2r³, y |g| ≤ 2r³/r² = 2r. Si r < ε/2, |g| < ε: el límite es 0, con δ = ε/2.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula las parciales de P = V²/R en V = 12 V, R = 47 Ω y usa el plano tangente para estimar P en V = 12,3 V, R = 46 Ω. ¿Cuánto se equivoca?</summary>

∂P/∂V = 2V/R = 24/47 ≈ 0,5106 W/V, y ∂P/∂R = −V²/R² = −144/2209 ≈ −0,06519 W/Ω. Con ΔV = 0,3 V y ΔR = −1 Ω:

P ≈ 144/47 + 0,5106·0,3 + (−0,06519)·(−1) ≈ 3,0638 + 0,1532 + 0,0652 = 3,2822 W

```python
p0 = 12 ** 2 / 47
estimada = p0 + 2 * 12 / 47 * 0.3 + (-(12 ** 2) / 47 ** 2) * (-1)
exacta = 12.3 ** 2 / 46
print(round(estimada, 4), round(exacta, 4), round(exacta - estimada, 4))  # => 3.2822 3.2889 0.0067
```

El valor exacto es 3,2889 W: el plano se queda corto en 6,7 mW, un 0,2 %. Las dos variables suben la potencia (más tensión y menos resistencia), y el término cruzado y las curvaturas, que el plano ignora, aportan ese poco que falta.
</details>

<details class="ej" markdown="1">
<summary>3. El circuito resonante de la transferencia inalámbrica de *Electromagnetismo y ondas* tiene L = 43,7 µH y C = 27 nF, y resuena a f₀ = 1/(2π·√(L·C)). Si la bobina, hecha a mano, tiene una tolerancia de ±10 % y el condensador de ±5 %, ¿cuánto se puede mover f₀? ¿Importa, con un factor de calidad Q ≈ 115?</summary>

Con la derivada logarítmica: ln f₀ = −ln(2π) − ½·ln L − ½·ln C, así que df₀/f₀ = −½·dL/L − ½·dC/C. La raíz cuadrada divide los errores relativos entre dos: el peor caso es ½·10 % + ½·5 % = 7,5 %, y la suma cuadrática con distribuciones uniformes, √(5² + 2,5²)/√3 ≈ 3,2 %.

```python
f0 = lambda l, c: 1 / (2 * math.pi * math.sqrt(l * c))
nominal = f0(43.7e-6, 27e-9)
esquinas = [f0(43.7e-6 * (1 + a * 0.10), 27e-9 * (1 + b * 0.05)) / nominal - 1 for a in (-1, 1) for b in (-1, 1)]
print(round(nominal / 1e3, 1), round(min(esquinas), 4), round(max(esquinas), 4))  # => 146.5 -0.0695 0.0815
print(round(nominal / 115 / 1e3, 2))  # => 1.27
```

f₀ nominal es 146,5 kHz y las esquinas dan entre −7,0 % y +8,1 %, unos ±11 kHz. Con Q ≈ 115, el ancho de banda de la resonancia es f₀/Q ≈ 1,3 kHz: la tolerancia mueve la resonancia unas ocho veces su anchura. Si el emisor trabaja a una frecuencia fija, una bobina un poco distinta lo deja fuera de la resonancia. Por eso esos circuitos se ajustan a mano (con un condensador en paralelo) o hacen que el emisor busque la frecuencia, en lugar de confiar en los valores nominales.
</details>
