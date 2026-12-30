# Las reglas de derivación

En el capítulo 5 sacaste la derivada de x², x³ y 1/x desde la definición, con un límite cada vez. Funciona, pero no escala: la tensión de un RC es 5·(1 − e^(−t/τ)), la potencia en una carga es V²·R/(R + r)², un modelo de aprendizaje automático encadena miles de operaciones, y hacer el límite a mano en cada caso sería interminable. La salida es la misma que en programación: casi todas las funciones que usas se construyen **combinando unas pocas piezas** (sumas, productos, cocientes y funciones dentro de funciones) a partir de unas pocas funciones básicas (potencias, exponencial, logaritmo, seno y coseno). Si sabes derivar cada pieza y cada forma de combinarlas, sabes derivar cualquier cosa construida con ellas.

Este capítulo deduce esas reglas, una por una, desde la definición del capítulo 5, y las comprueba con la derivada numérica centrada. Al terminar sabrás derivar las funciones del capítulo 3, la inversa de una función, una curva dada por una ecuación (derivación implícita) y la derivada de la derivada. En la sección práctica programarás un derivador simbólico de cuarenta líneas que aplica las reglas de forma mecánica, que es lo que hace un programa de álgebra por ordenador.

## Linealidad: constantes, múltiplos y sumas

Tres reglas casi evidentes, pero que conviene ver salir de la definición, porque así se demuestran todas las demás:

- **Una constante no cambia**: si f(x) = c, el cociente (c − c)/h vale 0 para cualquier h, así que c′ = 0.
- **Un factor constante sale fuera**: (k·f)′ = k·f′. El cociente es (k·f(x + h) − k·f(x))/h = k·(f(x + h) − f(x))/h, y el límite de k por algo es k por el límite. Si duplicas una tensión, duplicas su ritmo de cambio.
- **La derivada de una suma es la suma de las derivadas**: (f + g)′ = f′ + g′. El cociente de f + g se separa en el de f más el de g, y el límite de una suma es la suma de los límites (capítulo 4), siempre que los dos existan.

Juntas dicen que la derivada es una operación **lineal**: respeta las sumas y los factores constantes. Con (x²)′ = 2x y x′ = 1 (el cociente de x vale h/h = 1), ya puedes derivar cualquier polinomio de grado 2: (3x² − 5x + 7)′ = 6x − 5. Comprobarlo con la derivada centrada del capítulo 5 es inmediato, y lo vas a hacer con cada regla:

```python
import math


def centrada(f, x, h=1e-5):
    return (f(x + h) - f(x - h)) / (2 * h)


def p(x):
    return 3 * x ** 2 - 5 * x + 7


print(round(centrada(p, 2.0), 6), 6 * 2.0 - 5)  # => 7.0 7.0
```

## Potencias

En el capítulo 5 viste (x²)′ = 2x y (x³)′ = 3x². El patrón es **(xⁿ)′ = n·xⁿ⁻¹**, y para n entero positivo sale de desarrollar (x + h)ⁿ. Al multiplicar n paréntesis (x + h)·(x + h)···(x + h), el término sin h es xⁿ; los términos con una sola h salen de elegir h en uno de los n paréntesis y x en los demás, n veces xⁿ⁻¹·h; y todos los demás llevan h², h³… Así que

(x + h)ⁿ − xⁿ = n·xⁿ⁻¹·h + (términos con h² o más)

Al dividir entre h queda n·xⁿ⁻¹ más términos con h, h²…, que se van a 0. La regla vale también para exponentes negativos y fraccionarios, (x⁻¹)′ = −x⁻² (el 1/x del capítulo 5) y (x^(1/2))′ = ½·x^(−1/2) (el √x del ejercicio 2 del capítulo 5); lo demostrarás en la sección de derivación implícita. Para cualquier exponente real, con x > 0, sale de la exponencial (ejercicio 1).

## La regla del producto

La potencia que disipa un condensador mientras se carga es el producto de su tensión por su corriente, p(t) = v(t)·i(t). ¿A qué ritmo cambia? La tentación es multiplicar las derivadas, y es un error. Míralo con un rectángulo de lados f y g: su área es f·g. Si f crece Δf y g crece Δg, el área nueva tiene tres trozos añadidos:

![Rectángulo de lados f (horizontal) y g (vertical), con el área f·g en el centro, al que se le añade una franja azul a la derecha de ancho Δf y alto g (área g·Δf), una franja azul arriba de ancho f y alto Δg (área f·Δg) y un cuadradito amarillo en la esquina de arriba a la derecha de lados Δf y Δg (área Δf·Δg). Debajo, la fórmula Δ(f·g) = g·Δf + f·Δg + Δf·Δg.](figures/06-product-rectangle.svg "El área crece en dos franjas y una esquina; la esquina es tan pequeña que no cuenta en el límite")

Δ(f·g) = g·Δf + f·Δg + Δf·Δg

Divide entre Δx y haz que tienda a 0. Los dos primeros términos dan g·f′ + f·g′. El tercero es Δf·Δg/Δx = Δf·(Δg/Δx): un factor tiende a g′ y el otro, Δf, tiende a 0 (porque f es derivable y, por el teorema del capítulo 5, continua). La esquina desaparece. **Regla del producto**:

(f·g)′ = f′·g + f·g′

Con la definición, sin dibujos: suma y resta f(x + h)·g(x) en el numerador,

f(x + h)·g(x + h) − f(x)·g(x) = f(x + h)·(g(x + h) − g(x)) + g(x)·(f(x + h) − f(x))

Divide entre h: el primer sumando tiende a f(x)·g′(x) (con f(x + h) → f(x) por continuidad) y el segundo a g(x)·f′(x). Es la misma cuenta que el rectángulo, escrita con letras.

En el condensador del RC de referencia, v = 5·(1 − e^(−t)) V e i = 0,5·e^(−t) mA. Por la regla del producto (con la derivada de e^(−t), que es −e^(−t) y verás enseguida), p′ = v′·i + v·i′. Compruébalo con números, junto con el error de multiplicar las derivadas:

```python
def v(t):
    return 5 * (1 - math.exp(-t))


def i(t):
    return 0.5e-3 * math.exp(-t)


def dv(t):
    return 5 * math.exp(-t)


def di(t):
    return -0.5e-3 * math.exp(-t)


t = 0.3
print(round(centrada(lambda s: v(s) * i(s), t) * 1e3, 6))  # => 0.892013
print(round((dv(t) * i(t) + v(t) * di(t)) * 1e3, 6))  # => 0.892013
print(round(dv(t) * di(t) * 1e3, 6))  # => -1.372029
```

La potencia sube a 0,89 mW/s en t = 0,3 s, mientras que el producto de las derivadas dice que baja: ni siquiera acierta el signo. La potencia en el condensador sube al principio (la tensión crece más deprisa de lo que baja la corriente) y baja después; en el capítulo 7 encontrarás el instante en que es máxima.

## La regla del cociente

Para f/g, con g ≠ 0, la misma estrategia de sumar y restar da

(f/g)′ = (f′·g − f·g′)/g²

La deducción: el numerador del cociente incremental es f(x + h)/g(x + h) − f(x)/g(x) = (f(x + h)·g(x) − f(x)·g(x + h))/(g(x + h)·g(x)). Suma y resta f(x)·g(x) en el numerador, divide entre h y pasa al límite: arriba queda f′·g − f·g′ y abajo g·g = g². Una forma de recordar el orden de la resta: si g es constante, tiene que quedar f′/g, así que el término con f′ va primero y en positivo.

Un caso de ingeniería: la **sensibilidad** de un divisor de tensión. Con R1 = 10 kΩ arriba y R2 abajo, la salida es V = 5·R2/(R1 + R2). ¿Cuánto cambia V por cada ohmio que cambie R2? Con f = 5·R2 (f′ = 5) y g = R1 + R2 (g′ = 1):

dV/dR2 = (5·(R1 + R2) − 5·R2·1)/(R1 + R2)² = 5·R1/(R1 + R2)²

```python
R1 = 10e3


def divisor(r2):
    return 5 * r2 / (R1 + r2)


for r2 in (1e3, 10e3, 100e3):
    print(r2, round(centrada(divisor, r2, 1e-2) * 1e3, 5), round(5 * R1 / (R1 + r2) ** 2 * 1e3, 5))
print(round(5 * R1 / (R1 + 10e3) ** 2 * 1e3, 5))  # => 0.125
```

```text
1000.0 0.41322 0.41322
10000.0 0.125 0.125
100000.0 0.00413 0.00413
```

Con R2 = 10 kΩ, cada ohmio mueve la salida 0,125 mV; con R2 = 100 kΩ, cien veces menos, porque el divisor ya está casi saturado en 5 V. Es la cuenta que hay detrás de elegir la resistencia fija de un divisor con un sensor resistivo (capítulo 12 de *Circuitos*): se elige para que la sensibilidad sea máxima en el punto de trabajo, un problema de máximos del capítulo 7.

## La regla de la cadena

La regla más importante de todas, y la que hace funcionar el entrenamiento de las redes neuronales. Casi ninguna función interesante es una suma o un producto de funciones básicas: es una función **dentro de** otra. e^(−t/τ) es la exponencial aplicada a −t/τ; sin(2π·50·t) es el seno aplicado a 2π·50·t. Se llama **composición**: y = f(g(x)), primero se calcula u = g(x) y luego y = f(u).

La idea es una cadena de ritmos. Si x cambia un poco, Δx, la caja g cambia su salida unas g′(x) veces más: Δu ≈ g′(x)·Δx. Ese cambio entra en la caja f, que lo multiplica por f′(u): Δy ≈ f′(u)·Δu. Juntos, Δy ≈ f′(u)·g′(x)·Δx. Si una rueda dentada gira el triple de rápido que la primera y una tercera gira el doble de rápido que la segunda, la tercera gira seis veces más rápido que la primera.

![Diagrama de bloques con dos cajas en serie. La variable x entra en la primera caja, azul, u = g(x), que multiplica los cambios por g′(x): Δu ≈ g′(x)·Δx. Su salida u entra en la segunda caja, amarilla, y = f(u), que multiplica los cambios por f′(u): Δy ≈ f′(u)·Δu. Sale y. Debajo, el resultado: Δy ≈ f′(u)·g′(x)·Δx, y en notación de Leibniz, dy/dx = dy/du · du/dx.](figures/06-chain-rates.svg "En una composición, los ritmos de cambio se multiplican")

**Regla de la cadena**:

(f(g(x)))′ = f′(g(x))·g′(x),  o, con Leibniz,  dy/dx = dy/du · du/dx

La notación de Leibniz brilla aquí: parece que las du se simplifican como en una fracción. No es una fracción, pero la regla está diseñada para que se comporte como si lo fuera, y eso hace que sea difícil equivocarse.

La demostración sigue la idea del dibujo: Δy/Δx = (Δy/Δu)·(Δu/Δx); cuando Δx → 0, también Δu → 0 (g es continua), el primer factor tiende a f′(u) y el segundo a g′(x). Hay un detalle que la hace incompleta: si Δu vale exactamente 0 para algunos Δx pequeños (g constante a trozos, o que oscile), no se puede dividir entre Δu. La demostración rigurosa evita esa división con una función auxiliar que vale el cociente de f cuando Δu ≠ 0 y f′(u) cuando Δu = 0; la idea es la misma y no la repito aquí. El enunciado sí necesita sus hipótesis: g derivable en x y f derivable en g(x).

Dos ejemplos que vas a usar mucho. Con la senoidal de referencia, 325 V de pico y 50 Hz, v(t) = 325·sin(2π·50·t). La caja de dentro es u = 2π·50·t, con du/dt = 2π·50 = 314,16 rad/s; la de fuera, 325·sin u, con derivada 325·cos u (lo deducirás en la sección siguiente). Así que dv/dt = 325·314,16·cos(2π·50·t), y su máximo, en los pasos por cero, es 102.102 V/s, unos 0,1 V por microsegundo:

```python
w = 2 * math.pi * 50


def red(t):
    return 325 * math.sin(w * t)


print(round(centrada(red, 0.0, 1e-7)), round(325 * w))  # => 102102 102102
```

Un amplificador operacional que deba seguir esa forma de onda necesita una velocidad de subida (*slew rate*) de al menos 0,1 V/µs, y uno que trabaje a 20 kHz con 10 V de pico, 400 veces la frecuencia relativa… la misma cuenta, con la cadena, para otra frecuencia (ejercicio 3).

El segundo ejemplo es la carga del RC con un τ cualquiera: v(t) = 5·(1 − e^(−t/τ)). La caja de dentro es u = −t/τ, con du/dt = −1/τ; la de fuera, 5·(1 − e^u), con derivada −5·e^u. Por la cadena, dv/dt = −5·e^(−t/τ)·(−1/τ) = (5/τ)·e^(−t/τ). La pendiente inicial es 5/τ: con un τ el doble de largo, la carga empieza la mitad de deprisa, como dice cualquier libro de circuitos.

## Las derivadas de las funciones del capítulo 3

### La exponencial

El capítulo 3 presentó la exponencial como el crecimiento proporcional a lo que hay. Con la definición, la derivada de aˣ es

(a^(x + h) − aˣ)/h = aˣ·(aʰ − 1)/h

El factor aˣ sale fuera y queda un límite que no depende de x: (aʰ − 1)/h cuando h → 0. Es la pendiente de aˣ en x = 0, y su valor depende de la base:

```python
for h in (0.1, 0.01, 0.001, 0.00001):
    print(h, round((2 ** h - 1) / h, 6), round((math.e ** h - 1) / h, 6), round((10 ** h - 1) / h, 6))
print(round((math.e ** 1e-8 - 1) / 1e-8, 6), round(math.log(2), 6))  # => 1.0 0.693147
```

```text
0.1 0.717735 1.051709 2.589254
0.01 0.695555 1.005017 2.329299
0.001 0.693387 1.0005 2.305238
1e-05 0.69315 1.000005 2.302612
```

Para la base 2 el límite es 0,6931…; para la base 10, 2,3026…; y para e = 2,71828…, exactamente 1. Esa es la propiedad que hace especial al número e: **es la base para la que la pendiente de la exponencial en 0 vale 1**, y por tanto

(eˣ)′ = eˣ

La exponencial natural es su propia derivada: en cada punto, su pendiente es igual a su altura. Por eso aparece en todo sistema cuyo ritmo de cambio es proporcional a lo que hay, como la carga de un condensador o el crecimiento de una población. Los otros límites tampoco son números cualesquiera: 0,6931 = ln 2 y 2,3026 = ln 10. Como aˣ = e^(x·ln a), la cadena da (aˣ)′ = e^(x·ln a)·ln a = aˣ·ln a. Lo que se ha visto con números (que ese límite es 1 para e) es en realidad la forma de **definir** e en muchos libros; otros lo definen con una serie (capítulo 18) o con el límite (1 + 1/n)ⁿ del capítulo 3, y se demuestra que las tres definiciones dan el mismo número.

### El seno y el coseno

Hacen falta dos límites, los dos con el ángulo en **radianes** (capítulo 3): sin h/h → 1 y (cos h − 1)/h → 0. El primero dice que, para ángulos pequeños, el seno es casi igual al ángulo; la geometría lo explica: en una circunferencia de radio 1, un arco de h radianes mide h, y la semicuerda vertical que lo subtiende, sin h, es casi igual de larga cuando el arco es pequeño. El segundo dice que el coseno es plano en 0 (está en su máximo):

```python
for h in (0.1, 0.01, 0.001):
    print(h, round(math.sin(h) / h, 8), round((math.cos(h) - 1) / h, 8))
print(round(math.sin(1e-4) / 1e-4, 8))  # => 1.0
```

```text
0.1 0.99833417 -0.04995835
0.01 0.99998333 -0.00499996
0.001 0.99999983 -0.0005
```

Con la identidad sin(x + h) = sin x·cos h + cos x·sin h (capítulo 3), el cociente del seno es

(sin(x + h) − sin x)/h = sin x·(cos h − 1)/h + cos x·(sin h/h)

que tiende a sin x·0 + cos x·1. Así que (sin x)′ = cos x. Con la identidad del coseno sale (cos x)′ = −sin x. Si mides los ángulos en grados, los límites ya no son 1: sin(h°)/h → π/180, y todas las derivadas arrastran ese factor. Esta es la razón de fondo por la que el cálculo trabaja siempre en radianes.

Con la regla del cociente, tan x = sin x/cos x da (tan x)′ = (cos x·cos x + sin x·sin x)/cos²x = 1/cos²x.

### La tabla

| Función | Derivada | Condición |
|---|---|---|
| c | 0 | |
| xⁿ | n·xⁿ⁻¹ | n entero; cualquier n real con x > 0 |
| eˣ | eˣ | |
| aˣ | aˣ·ln a | a > 0 |
| ln x | 1/x | x > 0 |
| sin x | cos x | x en radianes |
| cos x | −sin x | x en radianes |
| tan x | 1/cos²x | cos x ≠ 0 |
| arcsin x | 1/√(1 − x²) | −1 < x < 1 |
| arctan x | 1/(1 + x²) | |

Las tres que faltan por demostrar (ln, arcsin y arctan) son inversas de otras, y salen de la regla de la sección siguiente.

## La derivada de la función inversa

El logaritmo deshace la exponencial: si y = eˣ, entonces x = ln y (capítulo 3). Sus gráficas son simétricas respecto de la diagonal y = x, porque intercambiar los ejes convierte una en la otra. Y al intercambiar los ejes, la pendiente de una recta, «lo que sube entre lo que avanza», se invierte:

![Gráfica con la misma escala en los dos ejes, de −1,5 a 4,5, con la diagonal y = x discontinua. En azul, la curva eˣ, que pasa por (0, 1) y sube muy deprisa; en el punto (1, e) tiene una tangente azul de pendiente e. En amarillo, la curva ln x, reflejo de la anterior respecto de la diagonal, que pasa por (1, 0) y crece cada vez más despacio; en el punto (e, 1) tiene una tangente amarilla de pendiente 1/e. Las dos tangentes también son simétricas respecto de la diagonal.](figures/06-inverse-slopes.svg "Al reflejar la curva en la diagonal, la pendiente se invierte: e en un lado, 1/e en el otro")

**Teorema**: si f es derivable y tiene inversa, y f′(x) ≠ 0, la inversa es derivable en y = f(x) y

(f⁻¹)′(y) = 1/f′(x)

Con Leibniz es casi una tautología: dx/dy = 1/(dy/dx). La deducción con la cadena: f⁻¹(f(x)) = x para todo x; derivando los dos lados, (f⁻¹)′(f(x))·f′(x) = 1. (Esa cuenta da la fórmula suponiendo que la inversa es derivable; que lo sea cuando f′ ≠ 0 es parte del teorema, y su demostración, con límites, la omito.) La condición f′(x) ≠ 0 importa: x³ tiene inversa, ∛x, pero (x³)′ = 0 en x = 0, y por eso ∛x tiene la tangente vertical en 0 que viste en el capítulo 5.

Aplicada al logaritmo: si y = eˣ, (ln y)′ = 1/eˣ = 1/y. Es decir, **(ln x)′ = 1/x**. Para el arcoseno, si y = sin x con x entre −π/2 y π/2, (arcsin y)′ = 1/cos x = 1/√(1 − sin²x) = 1/√(1 − y²). El arcotangente sale igual (ejercicio 2).

```python
for f, df, x in ((math.log, lambda x: 1 / x, 2.0),
                 (math.asin, lambda x: 1 / math.sqrt(1 - x * x), 0.5),
                 (math.atan, lambda x: 1 / (1 + x * x), 1.0)):
    print(f.__name__, round(centrada(f, x), 8), round(df(x), 8))
print(round(centrada(math.log, 2.0), 8))  # => 0.5
```

```text
log 0.5 0.5
asin 1.15470054 1.15470054
atan 0.5 0.5
```

## Derivación implícita

A veces y no está despejada: viene dada por una ecuación. La circunferencia de radio 5, x² + y² = 25, no es la gráfica de una función (para cada x hay dos y), pero cerca del punto (3, 4) sí lo es: la mitad de arriba, y = √(25 − x²). ¿Qué pendiente tiene allí? Puedes despejar y derivar, o derivar **la ecuación tal cual**, tratando y como una función de x y usando la cadena en y²:

2x + 2y·y′ = 0  ⟹  y′ = −x/y

En (3, 4), y′ = −3/4. Esta es la **derivación implícita**: no hace falta despejar. La recta de pendiente −3/4 por (3, 4) es perpendicular al radio, que tiene pendiente 4/3, como debe ser una tangente a la circunferencia.

```python
arriba = lambda x: math.sqrt(25 - x * x)
print(round(centrada(arriba, 3.0), 8), -3 / 4)  # => -0.75 -0.75
```

Con ella se completa la regla de las potencias para exponentes fraccionarios. Si y = x^(p/q), entonces y^q = x^p; derivando los dos lados, q·y^(q−1)·y′ = p·x^(p−1), y despejando y sustituyendo y = x^(p/q), queda y′ = (p/q)·x^(p/q − 1). La regla n·xⁿ⁻¹ vale también para n = p/q. (Con la misma cautela que con la inversa: la cuenta da la fórmula suponiendo que y es derivable.)

La derivación implícita es muy útil en electrónica, donde las ecuaciones de los componentes no lineales no se pueden despejar. Un diodo en serie con una resistencia R cumple V = R·I + V_T·ln(I/I_S), donde V es la tensión total, V_T ≈ 25,9 mV y I_S la corriente de saturación (capítulo 2 de *Electrónica analógica*). No hay forma de despejar I con funciones elementales, pero derivando respecto de V:

1 = R·I′ + V_T·I′/I  ⟹  dI/dV = 1/(R + V_T/I)

Es decir, la variación de corriente es la de una resistencia R + V_T/I: la de fuera más una **resistencia dinámica** del diodo, r_d = V_T/I, que depende del punto de trabajo. Es la idea de pequeña señal del capítulo 8.

## Derivadas de orden superior

La derivada de f′ es la **segunda derivada**, f″, o d²y/dx² con Leibniz (léelo «de dos y de x dos»: dos veces d/dx). La de f″ es f‴, y en general f⁽ⁿ⁾. Para la piedra del capítulo 5, la posición es s = 4,9·t², la velocidad s′ = 9,8·t y la aceleración s″ = 9,8 m/s², constante: la gravedad. La tercera derivada, el ritmo de cambio de la aceleración, se llama **tirón** (*jerk*): es lo que notas en un ascensor que arranca de golpe, y los perfiles de movimiento de los motores paso a paso y de los robots industriales lo limitan para no sacudir la mecánica.

En el RC de referencia, v = 5 − 5·e^(−t), v′ = 5·e^(−t), v″ = −5·e^(−t), v‴ = 5·e^(−t)… La exponencial reaparece en cada derivada con el signo alternando. La segunda derivada negativa dice que la pendiente **baja**: la curva se dobla hacia abajo, es cóncava. El capítulo 7 usa f″ para distinguir máximos de mínimos, y el capítulo 18 construye con todas las derivadas de un punto el polinomio de Taylor.

Numéricamente, la segunda derivada es la diferencia centrada de dos diferencias: la pendiente en x + h/2 menos la pendiente en x − h/2, dividido entre h:

f″(x) ≈ (f(x + h) − 2·f(x) + f(x − h))/h²

Su error de truncamiento es de orden 2 (h²·f⁗/12), pero su error de redondeo es peor que el de la primera derivada: el numerador lleva un error de unos 4ε·|f| y se divide entre h², así que crece como ε/h². El equilibrio está en h ≈ ε^(1/4) ≈ 10⁻⁴, y el mejor error es del orden de √ε ≈ 10⁻⁸: con una diferencia finita, la segunda derivada solo tiene unas 8 cifras buenas. Con la misma función de solo divisiones del capítulo 5, f(x) = 1/x en x = 3, cuya segunda derivada exacta es 2/x³ = 2/27:

```python
def segunda(f, x, h):
    return (f(x + h) - 2 * f(x) + f(x - h)) / h ** 2


exacta = 2 / 27
for k in range(1, 8):
    h = 10.0 ** -k
    print(f"h = 1e-{k}   error relativo {abs(segunda(lambda x: 1 / x, 3, h) - exacta) / exacta:.1e}")
print(f"{abs(segunda(lambda x: 1 / x, 3, 1e-4) - exacta) / exacta:.0e}")  # => 8e-09
```

```text
h = 1e-1   error relativo 1.1e-03
h = 1e-2   error relativo 1.1e-05
h = 1e-3   error relativo 1.1e-07
h = 1e-4   error relativo 7.8e-09
h = 1e-5   error relativo 7.6e-06
h = 1e-6   error relativo 4.5e-04
h = 1e-7   error relativo 4.9e-02
```

## Con el ordenador

Las reglas de este capítulo son mecánicas: cada una dice cómo derivar una forma de combinar piezas en función de las derivadas de las piezas. Eso es un algoritmo recursivo, y un derivador **simbólico**, el núcleo de programas como SymPy o Mathematica, no es más que eso. Representa una expresión como un árbol de tuplas: `("*", 5, "t")` es 5·t, `("exp", ("-", 0, "t"))` es e^(−t). La función `d` recorre el árbol y aplica la regla que toque en cada nodo; `simp` quita los ceros y unos que dejan las reglas, para que el resultado se pueda leer:

```python
def d(e, x):
    """Derivada de la expresión e respecto de la variable x, aplicando las reglas."""
    if isinstance(e, (int, float)):
        return 0                                      # constante
    if isinstance(e, str):
        return 1 if e == x else 0                     # la variable, u otra (constante)
    op, a, *resto = e
    da = d(a, x)
    if op in ("+", "-"):
        return simp((op, da, d(resto[0], x)))         # linealidad
    if op == "*":
        b = resto[0]
        return simp(("+", simp(("*", da, b)), simp(("*", a, d(b, x)))))    # producto
    if op == "/":
        b = resto[0]
        arriba = simp(("-", simp(("*", da, b)), simp(("*", a, d(b, x)))))
        return simp(("/", arriba, ("^", b, 2)))      # cociente
    if op == "^":
        n = resto[0]                                  # exponente numérico
        return simp(("*", simp(("*", n, ("^", a, n - 1))), da))
    externa = {"exp": e, "log": ("/", 1, a), "sin": ("cos", a), "cos": ("-", 0, ("sin", a))}[op]
    return simp(("*", externa, da))                   # cadena: f′(g(x))·g′(x)


def simp(e):
    op, a, b = e
    if op == "*" and 0 in (a, b):
        return 0
    if op == "*" and 1 in (a, b):
        return b if a == 1 else a
    if op == "+" and 0 in (a, b):
        return b if a == 0 else a
    if op == "-" and b == 0:
        return a
    if op == "/" and a == 0:
        return 0
    if all(isinstance(z, (int, float)) for z in (a, b)) and op in ("+", "-", "*"):
        return {"+": a + b, "-": a - b, "*": a * b}[op]
    return e


def texto(e):
    if not isinstance(e, tuple):
        return str(e)
    op, *args = e
    if len(args) == 1:
        return f"{op}({texto(args[0])})"
    return f"({texto(args[0])} {op} {texto(args[1])})"
```

La carga del RC con R y C como parámetros simbólicos, derivada respecto del tiempo, tiene que dar la corriente dividida entre C:

```python
carga = ("*", 5, ("-", 1, ("exp", ("/", ("-", 0, "t"), ("*", "R", "C")))))
dcarga = d(carga, "t")
print(texto(dcarga))
```

```text
(5 * (0 - (exp(((0 - t) / (R * C))) * ((-1 * (R * C)) / ((R * C) ^ 2)))))
```

Es correcto, aunque feo: 5·e^(−t/RC)·RC/(RC)² = (5/RC)·e^(−t/RC). Simplificar de verdad (ver que RC/(RC)² es 1/RC) es la parte difícil de un sistema de álgebra por ordenador, no derivar. Para comprobarlo con números, una función que evalúa el árbol:

```python
FUNCIONES = {"exp": math.exp, "log": math.log, "sin": math.sin, "cos": math.cos}
OPERADORES = {"+": lambda a, b: a + b, "-": lambda a, b: a - b, "*": lambda a, b: a * b,
              "/": lambda a, b: a / b, "^": lambda a, b: a ** b}


def valor(e, variables):
    if isinstance(e, (int, float)):
        return e
    if isinstance(e, str):
        return variables[e]
    op, *args = e
    if op in FUNCIONES:
        return FUNCIONES[op](valor(args[0], variables))
    return OPERADORES[op](valor(args[0], variables), valor(args[1], variables))


punto = {"t": 0.5, "R": 10e3, "C": 100e-6}
print(round(valor(dcarga, punto) * 100e-6 * 1e3, 6))  # => 0.303265
print(round(0.5 * math.exp(-0.5), 6))  # => 0.303265
```

Derivada por C y multiplicada por la capacidad, la pendiente en t = 0,5 s da 0,303 mA, la corriente de la ley de Ohm. Y el mismo árbol se puede derivar respecto de **otra** variable. Supón que el condensador tiene una tolerancia del ±10 %. ¿Cuánto cambia la tensión a los 0,5 s si C es un 10 % mayor? La derivada respecto de C es la **sensibilidad** de v a C:

```python
dv_dC = d(carga, "C")
sens = valor(dv_dC, punto)                       # V por faradio
print(round(sens * 10e-6, 4))  # => -0.1516
exacto = valor(carga, {**punto, "C": 110e-6}) - valor(carga, punto)
print(round(exacto, 4))  # => -0.141
```

La derivada estima −0,152 V por los 10 µF de más; el cálculo exacto, −0,141 V. La diferencia, un 7,5 %, es la de tratar la curva como su tangente en un intervalo que no es tan pequeño (un 10 % de C). El capítulo 8 convierte esta idea, ΔV ≈ (dV/dC)·ΔC, en el método de propagación de errores y tolerancias, y dice cuándo es buena.

Un derivador simbólico tiene un problema que este ejemplo apenas deja ver: las expresiones **se hinchan**. Cada producto se convierte en una suma de dos productos, cada cociente en una resta de productos dividida por un cuadrado, y en una expresión con decenas de operaciones anidadas el resultado puede tener miles de nodos con subexpresiones repetidas. Para calcular derivadas de un programa (un simulador, una red neuronal), no hace falta la fórmula, solo su **valor** en un punto, y hay una forma de aplicar las mismas reglas número a número, sin construir ninguna expresión: la diferenciación automática del capítulo 9.

## Resumen

- La derivada es **lineal**: (k·f + g)′ = k·f′ + g′; c′ = 0 y (xⁿ)′ = n·xⁿ⁻¹, para cualquier exponente real (con x > 0 si no es entero).
- **Producto**: (f·g)′ = f′·g + f·g′ (el rectángulo que crece en dos franjas). Multiplicar las derivadas está mal, y ni siquiera acierta el signo.
- **Cociente**: (f/g)′ = (f′·g − f·g′)/g², con g ≠ 0. Da la sensibilidad de un divisor de tensión.
- **Cadena**: (f(g(x)))′ = f′(g(x))·g′(x), dy/dx = dy/du·du/dx: los ritmos de cambio se multiplican. Necesita g derivable en x y f derivable en g(x).
- (eˣ)′ = eˣ: e es la base cuya exponencial tiene pendiente 1 en 0. (aˣ)′ = aˣ·ln a, (ln x)′ = 1/x, (sin x)′ = cos x, (cos x)′ = −sin x, en radianes.
- **Inversa**: (f⁻¹)′(y) = 1/f′(x) si f′(x) ≠ 0. **Implícita**: se deriva la ecuación tal cual, con la cadena en cada aparición de y; sirve para componentes no lineales que no se pueden despejar.
- **Orden superior**: f″ es la derivada de f′ (aceleración, concavidad). Numéricamente, (f(x + h) − 2f(x) + f(x − h))/h², con el paso óptimo en h ≈ ε^(1/4) y unas 8 cifras buenas.
- Las reglas son un algoritmo: un derivador simbólico las aplica recursivamente sobre el árbol de la expresión, pero las expresiones se hinchan.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Demuestra que (x^r)′ = r·x^(r−1) para cualquier exponente real r y x > 0, escribiendo x^r como una exponencial. Compruébalo con r = π en x = 2.</summary>

Con x > 0, x^r = e^(r·ln x) (capítulo 3). Es una composición: la caja de dentro es u = r·ln x, con du/dx = r/x; la de fuera, e^u, con derivada e^u. Por la cadena:

(x^r)′ = e^(r·ln x)·(r/x) = x^r·r/x = r·x^(r−1)

```python
r = math.pi
print(round(centrada(lambda x: x ** r, 2.0), 6), round(r * 2.0 ** (r - 1), 6))  # => 13.862243 13.862243
```

La condición x > 0 hace falta para que exista ln x. Con exponentes enteros, la regla vale también para x negativo (por el desarrollo del binomio); con exponentes como 1/3 también tiene sentido para x < 0 con la raíz cúbica real, pero no con un exponente irracional como π, porque (−2)^π no es un número real.
</details>

<details class="ej" markdown="1">
<summary>2. Deduce la derivada de arctan x con la regla de la inversa. Pista: si y = tan x, la derivada es 1/cos²x = 1 + tan²x.</summary>

Si y = tan x, con x entre −π/2 y π/2, entonces x = arctan y. La derivada de tan x se puede escribir de dos formas: 1/cos²x o, dividiendo sin²x + cos²x = 1 entre cos²x, 1 + tan²x. La segunda es la que conviene, porque está escrita en función de tan x = y:

(arctan y)′ = 1/(tan x)′ = 1/(1 + tan²x) = 1/(1 + y²)

Ya lo comprobaste con números en la sección de la inversa: en y = 1, la pendiente es 1/2. El truco general con las inversas es el mismo: escribir f′(x) en función de f(x), que es y, para que la fórmula final quede en la variable de la inversa. Lo hiciste también con el arcoseno usando cos x = √(1 − sin²x); allí hay que fijarse en el signo de la raíz, que es positivo porque x está entre −π/2 y π/2, donde el coseno es positivo.

La derivada 1/(1 + y²) es una función suave que no tiene nada de trigonométrico, y es la razón de que arctan aparezca al integrar fracciones (capítulo 12).
</details>

<details class="ej" markdown="1">
<summary>3. Un amplificador de audio debe dar 10 V de pico a 20 kHz. ¿Qué velocidad de subida (slew rate) mínima necesita su operacional? ¿Sirve un LM358, con 0,3 V/µs típicos según su hoja de datos?</summary>

La señal es v(t) = 10·sin(2π·20.000·t). Por la cadena, v′(t) = 10·2π·20.000·cos(2π·20.000·t), y el máximo de |v′| está donde el coseno vale ±1, en los pasos por cero de la tensión: A·ω = 10·2π·20.000 = 1,257·10⁶ V/s = 1,26 V/µs.

```python
print(round(10 * 2 * math.pi * 20e3 / 1e6, 3))  # => 1.257
```

Un LM358, con 0,3 V/µs, solo puede seguir esa senoidal hasta una amplitud de 0,3/(2π·0,02) ≈ 2,4 V de pico a 20 kHz; con 10 V, la salida no puede subir tan deprisa como pide la señal y la convierte en algo parecido a un triángulo (distorsión por *slew rate*). Fíjate en que el requisito crece con la amplitud y con la frecuencia por igual: es A·ω, el factor que la regla de la cadena saca de dentro del seno. El capítulo 17 de *Electrónica analógica* trata este límite del operacional real con más detalle.
</details>
