# El teorema fundamental del cálculo

En el capítulo 10, la carga que entra en el condensador del RC de referencia durante el primer segundo salió de sumar mil rectángulos: 0,316218 mC, con tres cifras buenas. Pero para saber hacia dónde iban las sumas hiciste trampa: usaste que la carga es q = C·v y que la tensión es 5·(1 − e^(−t)). Es decir, ya conocías una función, la carga, **cuya derivada es la corriente** (i = dq/dt, capítulo 5). Con ella, la integral salía restando dos números, sin sumar nada.

Eso no es una casualidad del condensador. Es el resultado más importante del cálculo: integrar y derivar son operaciones **inversas**, y para calcular la integral de f basta con encontrar una función cuya derivada sea f. Al terminar este capítulo sabrás qué dice exactamente el **teorema fundamental del cálculo** en sus dos partes, por qué es cierto (con la demostración entera, que es corta), qué hipótesis necesita y qué pasa cuando no se cumplen, y qué es la famosa «constante de integración». El capítulo 12 enseña a encontrar esas funciones; el 13, qué hacer cuando no se puede.

## La versión discreta: sumas acumuladas

Antes de la versión continua, mira la que ya usas como programador. Un servidor guarda cuántos megabytes envía en cada minuto. Si quieres poder responder deprisa a «¿cuánto se envió entre el minuto 1 y el 4?», precalculas las **sumas acumuladas** (o prefijas): el total enviado hasta cada minuto.

```python
from itertools import accumulate

por_minuto = [3, 5, 2, 8, 6]                       # MB enviados en cada minuto
acumulado = list(accumulate(por_minuto, initial=0))
print(acumulado)  # => [0, 3, 8, 10, 18, 24]
print(acumulado[4] - acumulado[1], sum(por_minuto[1:4]))  # => 15 15
print([b - a for a, b in zip(acumulado, acumulado[1:])])  # => [3, 5, 2, 8, 6]
```

Las tres líneas son las tres ideas de este capítulo:

1. El **acumulado** es una función nueva construida sumando la original desde el principio.
2. La suma de un tramo es la **diferencia del acumulado** en sus extremos: acumulado[4] − acumulado[1]. No hace falta volver a sumar.
3. Las **diferencias** del acumulado devuelven la lista original: «diferenciar» deshace «acumular».

La segunda sale de que, en la resta, todo lo de antes del minuto 1 se cancela. Y la tercera, al revés, de que la suma de las diferencias de cualquier lista **se telescopa**: (a₁ − a₀) + (a₂ − a₁) + … + (aₙ − aₙ₋₁) = aₙ − a₀, porque cada término intermedio aparece una vez sumando y otra restando. El teorema fundamental es esto mismo con trozos infinitamente pequeños, donde «acumular» es integrar y «diferenciar» es derivar.

## La función acumulada

Vuelve al condensador. En vez de preguntar por la carga del primer segundo, pregunta por la carga que ha entrado **hasta un instante x cualquiera**:

Q(x) = ∫₀ˣ i(t) dt

Ahora el límite de arriba es la variable, y Q(x) es una función de x: para cada x, un número (el área bajo la corriente entre 0 y x). Es la **función acumulada** (o integral con límite variable). Fíjate en que la variable de dentro, t, y la de fuera, x, son distintas: t recorre el intervalo que se está sumando y x dice hasta dónde se suma, como `k` y `n` en `sum(f(k) for k in range(n))`.

Calcula Q en algunos puntos con sumas del punto medio y mide su pendiente con la derivada centrada del capítulo 5:

```python
import math


def integral(f, a, b, n=10_000):
    """Suma de Riemann del punto medio con n trozos iguales."""
    dx = (b - a) / n
    return sum(f(a + (k + 0.5) * dx) for k in range(n)) * dx


def i(t):
    return 0.5 * math.exp(-t)                       # mA


def carga(x):
    return integral(i, 0.0, x)                      # mC


h = 1e-3
for x in (0.5, 1.0, 2.0):
    pendiente = (carga(x + h) - carga(x - h)) / (2 * h)
    print(x, round(carga(x), 6), round(pendiente, 6), round(i(x), 6))
```

```text
0.5 0.196735 0.303265 0.303265
1.0 0.31606 0.18394 0.18394
2.0 0.432332 0.067668 0.067668
```

La pendiente de la carga acumulada en cada instante es, cifra a cifra, la corriente en ese instante. Q se construyó sumando i, y al derivarla sale i otra vez.

![Dos gráficas, una encima de otra, con el mismo eje de tiempo de 0 a 3 s. Arriba, la corriente de carga i(t) = 0,5·e^(−t) mA, una curva que baja desde 0,5 mA; el área bajo ella entre 0 y x = 1 s está sombreada en azul y rotulada como Q(1). Abajo, la carga acumulada Q(x), una curva que sube desde 0 y se aplana hacia 0,5 mC; en x = 1 s hay un punto a la altura de 0,316 mC, igual al área sombreada de arriba, con una recta tangente cuya pendiente, 0,184 mA, es la altura de la corriente de arriba en ese mismo instante. Una línea discontinua vertical marca el instante x = 1 s en las dos gráficas.](figures/11-accumulation.svg "La función acumulada: su valor en x es el área de arriba hasta x, y su pendiente en x es la altura de la curva de arriba en x")

La figura es la idea entera. La altura de la curva de abajo en x es el área de la de arriba hasta x. Cuando la corriente es grande, el área crece deprisa y la curva de abajo sube empinada; cuando la corriente es pequeña, el área casi no crece y la curva de abajo se aplana. La **velocidad a la que crece el área es la altura** de la curva: eso dice el teorema.

## Primera parte: derivar la acumulada devuelve la función

**Teorema fundamental del cálculo (primera parte).** Sea f continua en [a, b] y sea F(x) = ∫ₐˣ f(t) dt para cada x de [a, b]. Entonces F es derivable y

F′(x) = f(x)

La demostración es la de la figura de abajo, con un trozo de área muy estrecho.

![Gráfica de una función positiva y creciente f. El área bajo la curva desde a hasta un punto x está sombreada en azul claro y rotulada como F(x). A su derecha, la franja entre x y x + h está sombreada en azul más intenso y rotulada como F(x + h) − F(x). Dentro de la franja hay dos líneas horizontales: la de abajo, a la altura del mínimo de f en la franja, que aquí es f(x), y la de arriba, a la altura del máximo, que aquí es f(x + h): el área de la franja queda entre la del rectángulo bajo, m·h, y la del alto, M·h.](figures/11-ftc-strip.svg "Lo que crece el área al avanzar h es una franja casi rectangular, de altura casi f(x)")

**Demostración.** Toma un h > 0 pequeño. Por la aditividad respecto del intervalo (capítulo 10), lo que crece el área al pasar de x a x + h es el área de la franja:

F(x + h) − F(x) = ∫ₓˣ⁺ʰ f(t) dt

Sea mₕ el valor más bajo de f en [x, x + h] y Mₕ el más alto. Existen porque f es continua en un intervalo cerrado: es el **teorema de Weierstrass**, que garantiza que una función continua en un intervalo cerrado alcanza su máximo y su mínimo (sin la palabra «cerrado» falla: 1/x en (0, 1] no tiene máximo). Por la cota del capítulo 10, la franja tiene un área entre la del rectángulo bajo y la del alto:

mₕ·h ≤ F(x + h) − F(x) ≤ Mₕ·h

Divide entre h, que es positivo y no cambia el sentido de las desigualdades:

mₕ ≤ (F(x + h) − F(x)) / h ≤ Mₕ

El término del centro es el cociente incremental de F (capítulo 5). Ahora haz que h tienda a cero. La franja se estrecha hacia el punto x y, como f es **continua** en x, sus valores en la franja se acercan todos a f(x): tanto mₕ como Mₕ tienden a f(x). El cociente incremental está encajonado entre dos cosas que van a f(x), así que también tiende a f(x) (es el «teorema del sándwich» de los límites, capítulo 4). Con h < 0 el argumento es el mismo con la franja a la izquierda. Por tanto, F′(x) = f(x). ∎

La continuidad se usa dos veces: para que existan el máximo y el mínimo de la franja y, sobre todo, para que se acerquen a f(x). Si f tiene un salto, la segunda falla, y el teorema también. Toma el escalón que vale 0 hasta t = 1 y 1 a partir de ahí. Su acumulada desde 0 es F(x) = 0 si x ≤ 1 y F(x) = x − 1 si x > 1: una rampa que arranca en x = 1 con una esquina.

```python
F = lambda x: max(0.0, x - 1)                  # área bajo el escalón entre 0 y x
for h in (0.1, 0.01, 0.001):
    print(h, round((F(1 + h) - F(1)) / h, 6), round((F(1) - F(1 - h)) / h, 6))
```

```text
0.1 1.0 0.0
0.01 1.0 0.0
0.001 1.0 0.0
```

Por la derecha la pendiente es 1 y por la izquierda, 0: la acumulada no es derivable en el salto, como |x| no lo era en 0 (capítulo 5). En los demás puntos sí lo es, y allí F′ = f. La acumulada de una función con saltos es **continua** pero con esquinas: integrar suaviza. Es lo que hace un condensador con una corriente que se conmuta: la corriente salta, pero la tensión, su integral, solo cambia de pendiente.

## Primitivas

La primera parte dice que, si f es continua, existe al menos una función cuya derivada es f: su acumulada. Esas funciones tienen nombre.

**Definición.** Una **primitiva** (o **antiderivada**) de f en un intervalo es una función G cuya derivada es f en todo el intervalo: G′(x) = f(x).

Encontrar primitivas es leer al revés la tabla de derivadas del capítulo 6. Como la derivada de x³ es 3x², una primitiva de x² es x³/3. Como la derivada de e^(−t) es −e^(−t), una primitiva de la corriente del RC, 0,5·e^(−t), es G(t) = −0,5·e^(−t). Comprobar una primitiva es fácil: derivarla y ver si sale la función. Con números:

```python
def derivada(g, x, h=1e-6):
    return (g(x + h) - g(x - h)) / (2 * h)


G = lambda t: -0.5 * math.exp(-t)
print(all(abs(derivada(G, t) - i(t)) < 1e-9 for t in (0.0, 0.3, 1.0, 2.5)))  # => True
```

Pero una función tiene **muchas** primitivas: −0,5·e^(−t) + 7 también vale, porque la derivada de una constante es cero. La pregunta importante es si hay otras, de alguna forma distinta. La respuesta es que no.

**Teorema.** Si G y H son primitivas de la misma f en un **intervalo**, entonces se diferencian en una constante: H(x) = G(x) + C.

**Demostración.** La diferencia D = H − G tiene derivada H′ − G′ = f − f = 0 en todo el intervalo. Toma dos puntos cualesquiera x < y del intervalo. Por el teorema del valor medio (capítulo 7), existe un c entre ellos con D(y) − D(x) = D′(c)·(y − x) = 0. Así que D vale lo mismo en cualesquiera dos puntos: es constante. ∎

La palabra «intervalo» importa, porque el teorema del valor medio necesita que la función esté definida en todo el tramo entre x e y. La función que vale 0 para x < 0 y 1 para x > 0 (y no está definida en 0) tiene derivada cero en todos los puntos donde existe, y no es constante: es constante **en cada trozo**. Por eso las primitivas de 1/x, que no existe en 0, son ln|x| + C₁ para x < 0 y ln|x| + C₂ para x > 0, con dos constantes que no tienen nada que ver.

![Gráfica de cinco curvas con la misma forma, la de G(x) = x³/3 − x más una constante C que vale −1, 0, 1, 2 y 3, desplazadas en vertical una sobre otra, de x = −2 a x = 2. En x = 1,5 cada curva lleva un segmento corto de su recta tangente, y los cinco segmentos son paralelos, con la misma pendiente, 1,25, que es el valor de la función f(x) = x² − 1 en ese punto. La curva con C = 0 está en azul y las demás en gris.](figures/11-antiderivative-family.svg "Las primitivas de una función son una familia de curvas desplazadas en vertical: en cada x, todas tienen la misma pendiente")

La familia de todas las primitivas se escribe con la notación de la **integral indefinida**:

∫ f(x) dx = G(x) + C

Sin límites, ∫ f(x) dx no es un número sino «cualquier primitiva de f», y la C (la **constante de integración**) recuerda que hay una para cada valor de C. Por ejemplo, ∫ x² dx = x³/3 + C e ∫ 0,5·e^(−t) dt = −0,5·e^(−t) + C. La notación es abusiva (el mismo signo ∫ para un número y para una familia de funciones), pero es la universal.

## Segunda parte: la regla de Barrow

Ahora el atajo que prometía la introducción.

**Teorema fundamental del cálculo (segunda parte), o regla de Barrow.** Sea f continua en [a, b] y sea G cualquier primitiva de f en [a, b]. Entonces

∫ₐᵇ f(x) dx = G(b) − G(a)

La resta se abrevia [G(x)]ₐᵇ (o G(x)|ₐᵇ). Para la carga del condensador, con G(t) = −0,5·e^(−t):

∫₀¹ 0,5·e^(−t) dt = [−0,5·e^(−t)]₀¹ = −0,5·e^(−1) − (−0,5) = 0,5·(1 − e^(−1)) ≈ 0,316060 mC

Es el número al que iban las sumas del capítulo 10, sin sumar nada. Y la constante de integración no estorba: con G + C, la C aparece en G(b) y en G(a), y se va en la resta.

Hay dos demostraciones, y las dos merecen la pena.

**Demostración 1 (con la primera parte).** La acumulada F(x) = ∫ₐˣ f es una primitiva de f, por la primera parte. G es otra. En un intervalo, dos primitivas se diferencian en una constante: G = F + C. Así que G(b) − G(a) = F(b) − F(a) = ∫ₐᵇ f − 0. ∎

**Demostración 2 (con las sumas).** Parte [a, b] en trozos con los puntos x₀ = a, x₁, …, xₙ = b. La diferencia G(b) − G(a) se telescopa, como las diferencias de las sumas acumuladas:

G(b) − G(a) = (G(x₁) − G(x₀)) + (G(x₂) − G(x₁)) + … + (G(xₙ) − G(xₙ₋₁))

En cada trozo, el teorema del valor medio da un punto cₖ dentro del trozo con G(xₖ) − G(xₖ₋₁) = G′(cₖ)·Δxₖ = f(cₖ)·Δxₖ. Por tanto

G(b) − G(a) = Σₖ f(cₖ)·Δxₖ

¡Una suma de Riemann! Para **cualquier** partición, eligiendo bien los puntos, la suma de Riemann vale exactamente G(b) − G(a). Como f es integrable, al estrechar los trozos las sumas se acercan a la integral; pero esta en concreto vale siempre lo mismo, así que la integral es G(b) − G(a). ∎

La segunda demostración se puede ver con números. Para la corriente del RC, el punto cₖ del teorema del valor medio de cada trozo se despeja de 0,5·e^(−c) = pendiente media de G en el trozo:

```python
n = 5
bordes = [k / n for k in range(n + 1)]
puntos = []
for x0, x1 in zip(bordes, bordes[1:]):
    pendiente_media = (G(x1) - G(x0)) / (x1 - x0)
    puntos.append(-math.log(pendiente_media / 0.5))
print([round(c, 4) for c in puntos])  # => [0.0983, 0.2983, 0.4983, 0.6983, 0.8983]
suma = sum(i(c) * (x1 - x0) for c, x0, x1 in zip(puntos, bordes, bordes[1:]))
print(abs(suma - (G(1) - G(0))) < 1e-15)  # => True
```

Cada cₖ cae dentro de su trozo, un poco a la izquierda del centro (la exponencial es curva, y el punto donde la pendiente de G iguala la media no está justo en medio). Con esos cinco puntos, una suma de Riemann de solo cinco trozos da el valor exacto de la integral. Las demás sumas de Riemann eligen sus puntos «a ciegas» y por eso necesitan muchos trozos; pero todas rodean a esta.

Con la regla de Barrow, la promesa del capítulo 10 sobre la senoidal de la red se cumple en una línea. Una primitiva de 325·sin(2π·50·t) es −325·cos(2π·50·t)/(2π·50) (derívala con la regla de la cadena, capítulo 6), y en el primer semiperiodo:

∫₀^0,01 325·sin(2π·50·t) dt = (325/(2π·50))·(−cos(π) + cos(0)) = 2·325/(2π·50) ≈ 2,069 V·s

```python
print(round(2 * 325 / (2 * math.pi * 50), 6))  # => 2.069014
```

**Cuando no se cumplen las hipótesis.** La regla de Barrow pide f continua en todo [a, b]. Mira qué pasa si se aplica a ciegas a ∫₋₁¹ 1/x² dx. Una primitiva de 1/x² es −1/x, así que «sale» [−1/x]₋₁¹ = −1 − 1 = −2. Pero 1/x² es positiva en todas partes: su integral no puede ser negativa (monotonía, capítulo 10). El error está en que 1/x² no es continua en 0 (ni siquiera está definida, y explota), y −1/x no es una primitiva en todo el intervalo, sino en cada mitad por separado. De hecho, el área bajo 1/x² entre −1 y 1 es infinita: el capítulo 15 explica cómo se decide eso. Es el tipo de error que una tabla de primitivas, una calculadora simbólica descuidada o una IA cometen sin avisar, y por eso merece la pena **comprobar las hipótesis** antes de restar.

## Por qué derivar e integrar son inversas

Juntas, las dos partes dicen:

- **Integrar y luego derivar devuelve la función**: d/dx ∫ₐˣ f(t) dt = f(x).
- **Derivar y luego integrar devuelve la función, salvo una constante**: ∫ₐᵇ F′(x) dx = F(b) − F(a), o sea, F(x) = F(a) + ∫ₐˣ F′(t) dt.

La asimetría es la constante. Derivar **pierde información**: la derivada de F y la de F + 7 son la misma, así que a partir de la derivada no se puede saber cuál de las dos era. Para recuperar F hay que conocer su valor en un punto, F(a). En física eso es la **condición inicial**: la velocidad te dice cuánto avanzas, pero no dónde empezaste.

Con números se puede hacer la ida y la vuelta entera. Toma las muestras de una función, acumúlalas con trapecios (el trapecio, capítulo 13, es la media de la suma por la izquierda y la de la derecha) y deriva el resultado con diferencias: sale la función otra vez, con un error que depende del paso. Y al revés.

```python
dt = 0.001
ts = [k * dt for k in range(2001)]                       # de 0 a 2 s
muestras = [i(t) for t in ts]
acumulada = [0.0]
for a, b in zip(muestras, muestras[1:]):
    acumulada.append(acumulada[-1] + (a + b) / 2 * dt)   # integra
recuperada = [(acumulada[k + 1] - acumulada[k - 1]) / (2 * dt) for k in range(1, 2000)]
print(max(abs(r - m) for r, m in zip(recuperada, muestras[1:2000])) < 1e-6)  # => True
print(round(acumulada[1000], 6), round(0.5 * (1 - math.exp(-1)), 6))  # => 0.31606 0.31606
```

Es lo que hace un osciloscopio digital cuando le pides que integre o derive un canal, y lo que hace cualquier simulador de circuitos con la tensión y la corriente de cada condensador.

**El límite de arriba también puede ser una función.** A veces la acumulada se evalúa en algo que depende de x, como G(x) = ∫₀^(x²) cos t dt. Es una composición: la acumulada F(u) = ∫₀ᵘ cos t dt evaluada en u = x². Con la regla de la cadena (capítulo 6) y la primera parte del teorema, G′(x) = F′(x²)·2x = cos(x²)·2x. Con números:

```python
Gx = lambda x: integral(math.cos, 0.0, x * x)
x = 1.3
print(round(derivada(Gx, x, 1e-4), 6), round(math.cos(x * x) * 2 * x, 6))  # => -0.309196 -0.309196
```

## La constante de integración y las condiciones iniciales

La constante C no es un tecnicismo: es la parte de la respuesta que la derivada no sabe y hay que poner desde fuera. En un condensador, la corriente es i = C_cap·dv/dt (el subíndice evita confundir la capacidad con la constante de integración). Despejando e integrando entre 0 y t:

v(t) = v(0) + (1/C_cap)·∫₀ᵗ i(s) ds

La integral da cuánto **ha cambiado** la tensión; la tensión inicial, v(0), dice desde dónde. Con la misma corriente de carga, un condensador que empezaba descargado y otro que empezaba a 2 V llegan a sitios distintos. En la bobina pasa lo mismo con la corriente: v = L·di/dt, así que i(t) = i(0) + (1/L)·∫₀ᵗ v(s) ds. Y en un motor, el ángulo es la integral de la velocidad más el ángulo de partida: por eso un encoder incremental (que solo cuenta pasos) necesita una referencia de «cero» al arrancar y uno absoluto no.

Un fallo típico de quien empieza a integrar señales en un programa es olvidar el valor inicial o poner uno que no es: el resultado tiene la forma correcta y está desplazado en vertical. Si la cuenta se hace sobre medidas, el error de la constante es todavía más traicionero: un pequeño error constante en la magnitud que se integra (un *offset* del sensor) no desplaza el resultado sino que lo hace **crecer con el tiempo**, porque ∫₀ᵗ (f + ε) = ∫₀ᵗ f + ε·t. Es la deriva de los integradores, que obliga a reiniciarlos o a corregirlos con otra medida.

## Con el ordenador: la corriente al conectar una bobina

Conecta una bobina ideal de L = 10 mH a una tensión senoidal de 5 V de pico y 1 kHz, v(t) = 5·sin(ω·t) con ω = 2π·1000 rad/s, con la corriente a cero en t = 0. ¿Cómo es la corriente? La tentación es pensar «una senoidal centrada en cero, desfasada 90°» (la impedancia de la bobina, capítulo 22 de *Circuitos*). Pero eso es el régimen permanente, y aquí hay una condición inicial. Con el teorema fundamental:

i(t) = (1/L)·∫₀ᵗ 5·sin(ω·s) ds = (5/(ω·L))·[−cos(ω·s)]₀ᵗ = (5/(ω·L))·(1 − cos(ω·t))

La corriente **nunca es negativa**: oscila entre 0 y 2·5/(ω·L), alrededor de un valor medio de 5/(ω·L). Lo que la condición inicial ha hecho es añadir una componente continua. Compruébalo integrando numéricamente, paso a paso, como haría un simulador:

```python
L_BOBINA = 0.01                    # H
W = 2 * math.pi * 1000             # rad/s
AMPLITUD = 5.0                     # V


def corriente(v, t_final, pasos=20_000):
    """i(t) = (1/L)·∫ v, acumulando trocitos del punto medio desde i(0) = 0."""
    dt = t_final / pasos
    i_l, picos = 0.0, [0.0, 0.0]
    for k in range(pasos):
        i_l += v((k + 0.5) * dt) * dt / L_BOBINA
        picos = [min(picos[0], i_l), max(picos[1], i_l)]
    return picos


en_el_cero = lambda t: AMPLITUD * math.sin(W * t)
en_el_pico = lambda t: AMPLITUD * math.cos(W * t)
print([round(x * 1e3, 2) + 0.0 for x in corriente(en_el_cero, 0.005)])  # => [0.0, 159.15]
print([round(x * 1e3, 2) + 0.0 for x in corriente(en_el_pico, 0.005)])  # => [-79.58, 79.58]
print(round(AMPLITUD / (W * L_BOBINA) * 1e3, 2))  # => 79.58
```

Conectada en el cero de tensión, la corriente va de 0 a 159 mA: **el doble de pico** que en régimen. Conectada en el pico de tensión, v(t) = 5·cos(ω·t), la primitiva es sin(ω·t)/ω, que empieza en cero sin desplazamiento, y la corriente sale centrada desde el primer instante: ±79,6 mA. Misma bobina, misma tensión; lo único que cambia es **en qué instante empieza la integral**.

En una bobina real, la resistencia del hilo va amortiguando esa componente continua y la corriente acaba centrada (con resistencia, el problema es una ecuación diferencial como las del capítulo 25). Pero mientras dura, el núcleo de un transformador necesita el doble de flujo del que está diseñado para aguantar, se satura, y la corriente se dispara mucho más que el doble: es la **corriente de conexión** que explica el capítulo 6 de *Máquinas eléctricas y accionamientos*, y que a veces hace saltar el magnetotérmico al encender un aparato con transformador. Su origen está en esta constante de integración.

## Resumen

- La **función acumulada** F(x) = ∫ₐˣ f(t) dt da el área hasta x. Es la versión continua de las sumas acumuladas de una lista.
- **Primera parte del teorema fundamental**: si f es continua, F′(x) = f(x). La demostración encajona la franja de área entre x y x + h entre dos rectángulos y usa la continuidad para que los dos tiendan a f(x)·h. En un salto de f, F tiene una esquina.
- Una **primitiva** de f es una función G con G′ = f. En un intervalo, dos primitivas se diferencian en una constante (por el teorema del valor medio). La familia se escribe ∫ f(x) dx = G(x) + C.
- **Regla de Barrow** (segunda parte): ∫ₐᵇ f(x) dx = G(b) − G(a) para cualquier primitiva G, si f es continua en [a, b]. Con el teorema del valor medio, G(b) − G(a) es exactamente una suma de Riemann.
- Aplicarla sin comprobar las hipótesis da disparates: ∫₋₁¹ 1/x² dx no es −2.
- Derivar e integrar son inversas salvo una constante: derivar pierde el valor inicial, e integrar necesita que se lo den (la **condición inicial**). Un *offset* integrado crece con el tiempo.
- La constante de integración tiene consecuencias físicas: una bobina conectada en el cero de tensión lleva una componente continua que dobla su corriente de pico.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Sin calcular ninguna integral, di cuánto valen las derivadas de A(x) = ∫₀ˣ e^(−t²) dt y de B(x) = ∫ₓ² e^(−t²) dt. ¿Por qué B lleva un signo menos? Compruébalo con números en x = 0,7.</summary>

A es la acumulada de la función continua e^(−t²), así que por la primera parte A′(x) = e^(−x²). Para B, cambia el orden de los límites: ∫ₓ² = −∫₂ˣ, que es menos la acumulada desde 2. Por tanto B′(x) = −e^(−x²). Con palabras: al mover x hacia la derecha, el intervalo [x, 2] **se acorta** por la izquierda y el área disminuye al ritmo de la altura de la curva en x.

```python
campana = lambda t: math.exp(-t * t)
A = lambda x: integral(campana, 0.0, x)
B = lambda x: integral(campana, x, 2.0)
x = 0.7
print(round(derivada(A, x, 1e-4), 6), round(derivada(B, x, 1e-4), 6), round(campana(x), 6))  # => 0.612626 -0.612626 0.612626
```

Fíjate en que no ha hecho falta saber calcular ∫ e^(−t²) dt, que de hecho no tiene una primitiva escrita con funciones elementales (capítulo 12): la primera parte del teorema da la derivada de la acumulada sin conocerla.
</details>

<details class="ej" markdown="1">
<summary>2. Con la regla de Barrow, calcula ∫₀² x² dx (el ejercicio 2 del capítulo 10), ∫₁ᵉ (1/x) dx e ∫₀¹ √x dx. Comprueba cada resultado con la suma del punto medio.</summary>

- Una primitiva de x² es x³/3: [x³/3]₀² = 8/3. Es el resultado que en el capítulo 10 costó una fórmula de sumas de cuadrados.
- Una primitiva de 1/x en x > 0 es ln x: [ln x]₁ᵉ = ln e − ln 1 = 1 − 0 = 1. Es otra forma de decir qué es e: el número tal que el área bajo 1/x entre 1 y él vale 1.
- √x = x^(1/2), y una primitiva de x^(1/2) es x^(3/2)/(3/2) = (2/3)·x^(3/2) (derívala para comprobarlo): [(2/3)·x^(3/2)]₀¹ = 2/3.

```python
casos = [(lambda x: x * x, 0.0, 2.0, 8 / 3), (lambda x: 1 / x, 1.0, math.e, 1.0), (math.sqrt, 0.0, 1.0, 2 / 3)]
print([abs(integral(f, a, b) - exacto) < 1e-7 for f, a, b, exacto in casos])  # => [True, True, True]
```

La tercera tiene una sutileza: √x es continua en [0, 1], pero su derivada explota en 0. La regla de Barrow solo pide que **f** sea continua, y lo es, así que vale; la suma del punto medio también converge, aunque más despacio que con las otras dos (el capítulo 13 mide cuánto).
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: el motor de referencia del capítulo 19 de *Señales y control* tiene una constante de tiempo τ = 13,8 ms. Si arranca hacia una velocidad de régimen de 200 rad/s, ω(t) = 200·(1 − e^(−t/τ)), ¿cuántas vueltas ha dado a los 100 ms, y cuántas cuentas habrá registrado su encoder de 2000 cuentas por vuelta? ¿Cuánto «retraso» lleva respecto a un motor que hubiera arrancado ya a 200 rad/s?</summary>

El ángulo es la integral de la velocidad, con ángulo inicial cero. Una primitiva de 200·(1 − e^(−t/τ)) es 200·(t + τ·e^(−t/τ)) (deriva el segundo término con la regla de la cadena: τ·e^(−t/τ)·(−1/τ) = −e^(−t/τ)). Con Barrow:

θ(t) = 200·(t + τ·e^(−t/τ)) − 200·τ = 200·(t − τ·(1 − e^(−t/τ)))

```python
TAU = 0.0138
w_motor = lambda t: 200 * (1 - math.exp(-t / TAU))
theta = lambda t: 200 * (t - TAU * (1 - math.exp(-t / TAU)))
print(round(theta(0.1), 4), round(integral(w_motor, 0.0, 0.1), 4))  # => 17.242 17.242
print(round(theta(0.1) / (2 * math.pi), 3), round(theta(0.1) / (2 * math.pi) * 2000))  # => 2.744 5488
print(round(200 * 0.1 - theta(0.1), 4), round(200 * TAU, 4))  # => 2.758 2.76
```

A los 100 ms ha girado 17,24 rad: 2,74 vueltas, 5488 cuentas. Un motor que hubiera arrancado ya a 200 rad/s habría girado 20 rad; la diferencia, 2,76 rad, es casi exactamente 200·τ, porque para t mucho mayor que τ la exponencial ya es despreciable y θ(t) ≈ 200·(t − τ). El motor real va **τ segundos por detrás** del ideal: el área que «falta» bajo la curva de arranque (el rectángulo de 200 rad/s menos la curva) es la de un rectángulo de altura 200 y anchura τ. Es lo que verías en un control de posición: el error de seguimiento de una rampa de un sistema de primer orden es la pendiente por τ.
</details>
