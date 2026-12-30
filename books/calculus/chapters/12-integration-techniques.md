# Técnicas de integración

La regla de Barrow (capítulo 11) convierte una integral en una resta, G(b) − G(a), con una condición: tener una primitiva G. Y aquí aparece una asimetría que sorprende la primera vez. **Derivar es mecánico**: con las reglas del capítulo 6 (suma, producto, cociente, cadena) se deriva cualquier fórmula, por complicada que sea, sin pensar. **Integrar no lo es**: no hay una regla del producto ni de la cadena para primitivas que funcione siempre, y funciones de aspecto inocente, como e^(−x²), no tienen ninguna primitiva que se pueda escribir con las funciones de siempre.

Lo que hay es un puñado de técnicas, cada una la lectura al revés de una regla de derivación, que resuelven las integrales que aparecen una y otra vez en ingeniería. Al terminar este capítulo sabrás usar la tabla de primitivas, el cambio de variable, la integración por partes, las fracciones simples y las identidades trigonométricas; sabrás reconocer cuál pide cada integral; y, sobre todo, sabrás **cuándo no merece la pena** buscar una primitiva y conviene pasar a los métodos numéricos del capítulo 13. Cada resultado se comprueba con números: la primitiva derivada tiene que devolver la función, y la regla de Barrow tiene que coincidir con una suma.

## La tabla de primitivas

Todo empieza por leer al revés la tabla de derivadas de los capítulos 3 y 6. Si la derivada de G es f, entonces G es una primitiva de f:

| f(x) | Una primitiva G(x) | Dónde vale |
|---|---|---|
| xⁿ | xⁿ⁺¹/(n + 1) | n ≠ −1 (si n no es entero, x > 0) |
| 1/x | ln\|x\| | en x > 0 y en x < 0, por separado |
| eˣ | eˣ | siempre |
| e^(a·x) | e^(a·x)/a | a ≠ 0 |
| aˣ | aˣ/ln a | a > 0, a ≠ 1 |
| sin x | −cos x | siempre |
| cos x | sin x | siempre |
| 1/cos² x | tan x | donde cos x ≠ 0 |
| 1/(1 + x²) | arctan x | siempre |
| 1/√(1 − x²) | arcsin x | −1 < x < 1 |

Dos casillas merecen un comentario. La primera fila falla justo en n = −1, porque saldría x⁰/0; ese hueco lo llena la segunda, con un logaritmo, y por eso el logaritmo natural aparece en tantos sitios (la capacidad de un coaxial del capítulo 8 de *Electromagnetismo y ondas* es una integral de 1/ρ). Y el valor absoluto de ln|x| no es un adorno: para x < 0, ln(−x) tiene derivada (1/(−x))·(−1) = 1/x por la regla de la cadena, así que ln|x| es primitiva de 1/x a los dos lados del cero (con una constante distinta en cada lado, como avisaba el capítulo 11).

La tabla entera se comprueba con un bucle: derivar cada primitiva con la diferencia centrada del capítulo 5 y compararla con la función en unos cuantos puntos de su dominio.

```python
import math


def derivada(g, x, h=1e-6):
    return (g(x + h) - g(x - h)) / (2 * h)


tabla = [
    (lambda x: x ** 3, lambda x: x ** 4 / 4),
    (lambda x: x ** -0.5, lambda x: 2 * x ** 0.5),
    (lambda x: 1 / x, lambda x: math.log(abs(x))),
    (lambda x: math.exp(-2 * x), lambda x: math.exp(-2 * x) / -2),
    (lambda x: 2 ** x, lambda x: 2 ** x / math.log(2)),
    (math.sin, lambda x: -math.cos(x)),
    (lambda x: 1 / math.cos(x) ** 2, math.tan),
    (lambda x: 1 / (1 + x * x), math.atan),
    (lambda x: 1 / math.sqrt(1 - x * x), math.asin),
]
puntos = (0.3, 0.7)
print(all(abs(derivada(g, x) - f(x)) < 1e-6 for f, g in tabla for x in puntos))  # => True
print(abs(derivada(lambda x: math.log(abs(x)), -0.5) - 1 / -0.5) < 1e-6)  # => True
```

Con la tabla y la linealidad del capítulo 10 (las constantes salen fuera y la integral de una suma es la suma de las integrales) se integra ya cualquier polinomio y cualquier combinación de estas funciones: ∫ (3x² − 4 cos x + 2/x) dx = x³ − 4 sin x + 2 ln|x| + C. Lo que no sale de la tabla son los productos, las composiciones y los cocientes, que es donde entran las técnicas.

## Cambio de variable

**El problema.** ¿Cuánto vale ∫ 2x·cos(x²) dx? No está en la tabla. Pero fíjate en la estructura: hay un cos de algo (x²) multiplicado por la derivada de ese algo (2x). Y la regla de la cadena dice que la derivada de sin(x²) es cos(x²)·2x. Así que la primitiva es sin(x²) + C.

**La regla.** En general, si F es una primitiva de f, la regla de la cadena da (F(g(x)))′ = f(g(x))·g′(x). Leída al revés:

∫ f(g(x))·g′(x) dx = F(g(x)) + C

La forma práctica de aplicarla es **cambiar de variable**: llama u = g(x). Entonces du/dx = g′(x) y, con la notación de Leibniz, du = g′(x)·dx. Sustituye:

∫ f(g(x))·g′(x) dx = ∫ f(u) du

Si la integral de la derecha está en la tabla, has terminado: integras en u y deshaces el cambio. Escribir du = g′(x)·dx parece una manipulación ilegal (dividir y multiplicar por un dx que no es un número), y en rigor lo es: es una **abreviatura** de la regla de la cadena, no una cuenta con infinitésimos. Pero es una abreviatura que nunca falla en estos casos, y por eso Leibniz eligió esa notación: hace que las reglas parezcan álgebra con fracciones. Este es el sitio donde más se agradece.

**Con límites.** En una integral definida hay dos opciones: deshacer el cambio al final y evaluar en x, o **cambiar también los límites**: cuando x va de a a b, u = g(x) va de g(a) a g(b).

∫ₐᵇ f(g(x))·g′(x) dx = ∫ f(u) du, con la integral de la derecha entre u = g(a) y u = g(b)

**Demostración.** Si F es primitiva de f, por la regla de Barrow y la de la cadena, el lado izquierdo es F(g(b)) − F(g(a)), y el derecho también. ∎ (Las hipótesis: g con derivada continua en [a, b] y f continua en los valores que toma g.)

Tres ejemplos que vas a ver mucho:

**1. La carga de cualquier RC.** Con una resistencia R, una capacidad C y una fuente V, la corriente de carga es (V/R)·e^(−t/τ) con τ = R·C. Cambia u = t/τ, du = dt/τ, o sea, dt = τ·du; los límites 0 y t pasan a 0 y t/τ:

∫₀ᵗ (V/R)·e^(−s/τ) ds = (V/R)·τ·∫₀^(t/τ) e^(−u) du = (V/R)·R·C·(1 − e^(−t/τ)) = C·V·(1 − e^(−t/τ))

De ahí sale la fórmula de la carga de *Circuitos*: el cambio de variable es lo que pone el factor τ delante. Un cambio **lineal** (u = a·x + b) es el más frecuente de todos, y conviene tenerlo como regla: ∫ f(a·x + b) dx = F(a·x + b)/a + C.

**2. Una campana.** ∫₀¹ x·e^(−x²) dx. Con u = x², du = 2x·dx, así que x·dx = du/2; los límites quedan iguales (0² = 0, 1² = 1):

∫₀¹ x·e^(−x²) dx = (1/2)·∫₀¹ e^(−u) du = (1 − e^(−1))/2 ≈ 0,316060

Es el mismo número que la carga del primer segundo del RC de referencia. No es una casualidad: con el cambio u = x², las dos integrales son la misma.

**3. La tangente.** ∫ tan x dx = ∫ sin x/cos x dx. Con u = cos x, du = −sin x·dx: ∫ −du/u = −ln|u| + C = −ln|cos x| + C.

```python
def integral(f, a, b, n=10_000):
    """Suma de Riemann del punto medio (capítulo 10)."""
    dx = (b - a) / n
    return sum(f(a + (k + 0.5) * dx) for k in range(n)) * dx


print(abs(integral(lambda x: x * math.exp(-x * x), 0, 1) - (1 - math.exp(-1)) / 2) < 1e-9)  # => True
print(abs(integral(math.tan, 0, 1) - (-math.log(math.cos(1)))) < 1e-8)  # => True
print(abs(integral(lambda x: 2 * x * math.cos(x * x), 0, 2) - math.sin(4)) < 1e-7)  # => True
```

**El error típico** es cambiar la variable sin que esté la derivada. ∫ cos(x²) dx (sin el 2x) **no** es sin(x²)/(2x) + C, aunque «parezca» que basta con dividir entre la derivada de dentro. Se ve enseguida al derivar:

```python
falsa = lambda x: math.sin(x * x) / (2 * x)
print(round(derivada(falsa, 1.0), 6), round(math.cos(1.0), 6))  # => 0.119567 0.540302
```

La derivada de la supuesta primitiva no es cos(x²): la regla del cociente añade un término. El cambio de variable solo funciona cuando el factor g′(x) está en la integral (o se puede conseguir multiplicando por una **constante**, como el 1/2 del ejemplo 2). De hecho, cos(x²) no tiene primitiva elemental; lo verás al final del capítulo.

## Integración por partes

**El problema.** ∫ x·eˣ dx. Es un producto, y no tiene la forma f(g(x))·g′(x). La regla que hace falta es la lectura al revés de la regla del producto.

**La regla.** La regla del producto (capítulo 6) dice que (u·v)′ = u′·v + u·v′. Integra los dos lados y despeja:

∫ u·v′ dx = u·v − ∫ u′·v dx

o, con la notación de Leibniz (dv = v′·dx, du = u′·dx), ∫ u dv = u·v − ∫ v du. Con límites, ∫ₐᵇ u·v′ dx = [u·v]ₐᵇ − ∫ₐᵇ u′·v dx. La demostración es la línea de arriba: integrar la regla del producto con la regla de Barrow.

La regla no calcula la integral: la **cambia por otra**. Funciona cuando la nueva, ∫ u′·v, es más fácil que la original. El arte está en elegir qué factor es u (el que se deriva) y cuál es v′ (el que se integra): conviene que u se simplifique al derivar y que v′ se sepa integrar.

![Gráfica de una curva creciente en unos ejes con v en horizontal y u en vertical, que va del punto (v(a), u(a)) al punto (v(b), u(b)). El rectángulo grande con esquina en el origen y en (v(b), u(b)) está dividido en tres zonas: el rectángulo pequeño gris de esquina (v(a), u(a)); la zona azul bajo la curva, entre v(a) y v(b), que es la integral de u dv; y la zona amarilla a la izquierda de la curva, entre u(a) y u(b), que es la integral de v du. Las tres zonas juntas llenan el rectángulo grande: u(b)·v(b) = u(a)·v(a) + ∫u dv + ∫v du.](figures/12-by-parts-area.svg "Integración por partes en una figura: el área bajo la curva más el área a su izquierda es la diferencia de dos rectángulos")

La figura da una lectura geométrica: si dibujas la curva de puntos (v, u), la integral de u dv es el área bajo ella y la de v du, el área a su izquierda; las dos juntas son la diferencia entre el rectángulo grande y el pequeño, [u·v]ₐᵇ.

**Ejemplo 1.** ∫ x·eˣ dx. Si u = x (al derivar queda 1, más sencillo) y v′ = eˣ (v = eˣ):

∫ x·eˣ dx = x·eˣ − ∫ 1·eˣ dx = x·eˣ − eˣ + C = (x − 1)·eˣ + C

Con la elección contraria, u = eˣ y v′ = x, la nueva integral sería ∫ eˣ·x²/2 dx: peor que la original.

**Ejemplo 2.** ∫ ln x dx. Parece que no hay producto, pero ln x = ln x · 1. Con u = ln x (u′ = 1/x) y v′ = 1 (v = x):

∫ ln x dx = x·ln x − ∫ (1/x)·x dx = x·ln x − x + C

**Ejemplo 3.** ∫ eˣ·sin x dx. Por partes dos veces (u = sin x y luego u = cos x, con v′ = eˣ siempre) se vuelve a la integral original, con un signo menos: I = eˣ·sin x − eˣ·cos x − I. La integral aparece a los dos lados, y se despeja como una incógnita: I = eˣ·(sin x − cos x)/2 + C. Es el truco de todas las integrales de exponencial por senoidal, que aparecen en cualquier circuito con una fuente alterna y una constante de tiempo.

```python
casos = [
    (lambda x: x * math.exp(x), lambda x: (x - 1) * math.exp(x)),
    (math.log, lambda x: x * math.log(x) - x),
    (lambda x: math.exp(x) * math.sin(x), lambda x: math.exp(x) * (math.sin(x) - math.cos(x)) / 2),
]
for f, g in casos:
    print(abs(integral(f, 0.5, 2.0) - (g(2.0) - g(0.5))) < 1e-7, abs(derivada(g, 1.3) - f(1.3)) < 1e-6)
```

```text
True True
True True
True True
```

Una regla práctica para elegir u, que no es un teorema sino una costumbre que suele acertar: toma como u el factor que aparezca antes en la lista **logaritmo, función trigonométrica inversa (arctan…), polinomio, trigonométrica (sin, cos), exponencial**. Los primeros se simplifican al derivar; los últimos no empeoran al integrar.

**Por partes en señales.** La serie de Fourier (capítulo 4 de *Señales y control*) de una onda en diente de sierra, f(t) = t en (−π, π), tiene coeficientes bₙ = (1/π)·∫₋π^π t·sin(n·t) dt. Por partes, con u = t y v′ = sin(n·t) (v = −cos(n·t)/n):

∫₋π^π t·sin(n·t) dt = [−t·cos(n·t)/n]₋π^π + (1/n)·∫₋π^π cos(n·t) dt = −2π·cos(n·π)/n + 0

Como cos(n·π) = (−1)ⁿ, queda bₙ = 2·(−1)^(n+1)/n: 2, −1, 2/3, −1/2…

```python
for n in range(1, 5):
    b_n = integral(lambda t: t * math.sin(n * t), -math.pi, math.pi) / math.pi
    print(n, round(b_n, 6), round(2 * (-1) ** (n + 1) / n, 6))
```

```text
1 2.0 2.0
2 -1.0 -1.0
3 0.666667 0.666667
4 -0.5 -0.5
```

Los coeficientes bajan como 1/n: los armónicos de un diente de sierra se apagan despacio porque la señal tiene un salto. Lo retomarás en el ejercicio 3.

## Fracciones simples

**El problema.** Los cocientes de polinomios (las **funciones racionales**) aparecen en las funciones de transferencia de cualquier circuito o sistema lineal, y en la ecuación logística de crecimiento. Por ejemplo, ∫ 1/(x·(x + 1)) dx. No está en la tabla, y no es un cambio de variable ni un producto evidente.

**La idea.** Escribe el cociente como una suma de cocientes con denominadores de grado 1, que sí están en la tabla (su primitiva es un logaritmo):

1/(x·(x + 1)) = A/x + B/(x + 1)

Para encontrar A, multiplica los dos lados por x y haz x = 0: el término de B desaparece y queda A = 1/(0 + 1) = 1. Para B, multiplica por (x + 1) y haz x = −1: B = 1/(−1) = −1. (Es la regla de «tapar» el factor: el coeficiente de 1/(x − r) es el resto de la fracción evaluado en r.) Así que

∫ 1/(x·(x + 1)) dx = ln|x| − ln|x + 1| + C = ln|x/(x + 1)| + C

Con raíces distintas r₁, …, rₙ en el denominador, el coeficiente de cada 1/(x − rₖ) en 1/((x − r₁)·…·(x − rₙ)) es 1 dividido entre el producto de (rₖ − rⱼ) para las demás raíces. En código, con una comprobación en puntos sueltos:

```python
def fracciones_simples(raices):
    """Coeficientes A_k de 1/((x - r1)·...·(x - rn)) = Σ A_k/(x - r_k), con raíces distintas."""
    coeficientes = []
    for k, r in enumerate(raices):
        producto = 1.0
        for j, otra in enumerate(raices):
            if j != k:
                producto *= r - otra
        coeficientes.append(1 / producto)
    return coeficientes


raices = [0.0, -1.0, 2.0]
A = fracciones_simples(raices)
original = lambda x: 1 / ((x - 0) * (x + 1) * (x - 2))
suma = lambda x: sum(a / (x - r) for a, r in zip(A, raices))
print([round(a, 6) for a in A], all(abs(original(x) - suma(x)) < 1e-12 for x in (0.5, 3.0, -2.5)))  # => [-0.5, 0.333333, 0.166667] True
primitiva = lambda x: sum(a * math.log(abs(x - r)) for a, r in zip(A, raices))
print(abs(integral(original, 3.0, 5.0) - (primitiva(5.0) - primitiva(3.0))) < 1e-9)  # => True
```

Es exactamente el álgebra que se usa para volver del dominio de Laplace al del tiempo (capítulo 7 de *Señales y control*): allí la variable se llama s, y cada 1/(s − rₖ) corresponde a una exponencial e^(rₖ·t).

Tres complicaciones, para saber que existen:

- Si el grado del numerador es **mayor o igual** que el del denominador, primero se divide (como con números: 7/3 = 2 + 1/3) y luego se descompone el resto.
- Una raíz **repetida**, como en 1/(x − 1)², da términos con potencias: su primitiva es −1/(x − 1), de la primera fila de la tabla con n = −2.
- Un factor de grado 2 **sin raíces reales**, como x² + 2x + 5, se escribe completando el cuadrado, (x + 1)² + 4, y da un arcotangente: ∫ dx/((x + 1)² + 4) = (1/2)·arctan((x + 1)/2) + C (con el cambio u = (x + 1)/2). Con números complejos (capítulo 19) ese factor sí tiene raíces, y el arcotangente resulta ser la combinación de dos logaritmos complejos.

## Integrales trigonométricas

**Potencias pares.** ∫ sin² x dx no es un cambio de variable (falta el cos x). Se resuelve con la identidad del ángulo doble del capítulo 3, sin² x = (1 − cos 2x)/2, que lo convierte en dos términos de la tabla:

∫ sin² x dx = x/2 − sin(2x)/4 + C

y, de la misma forma, ∫ cos² x dx = x/2 + sin(2x)/4 + C. En un periodo entero, ∫₀^(2π) sin² x dx = π: la mitad del intervalo. El capítulo 14 usa esta cuenta para el valor eficaz de una senoidal.

**Potencias impares.** ∫ sin³ x dx: separa un factor, sin³ x = (1 − cos² x)·sin x, y cambia u = cos x, du = −sin x·dx: ∫ −(1 − u²) du = −u + u³/3 = −cos x + cos³ x/3 + C.

**Productos de senos y cosenos.** Con las fórmulas que convierten productos en sumas, sin(m·x)·sin(n·x) = (cos((m − n)·x) − cos((m + n)·x))/2, y su integral en un periodo da un resultado que es la base del análisis de Fourier: para enteros m y n positivos,

∫₀^(2π) sin(m·x)·sin(n·x) dx = 0 si m ≠ n, y π si m = n

Se dice que las senoidales de frecuencias distintas son **ortogonales**: en un periodo, su producto se anula en media. Por eso, para sacar de una señal la amplitud de su armónico n basta con multiplicarla por sin(n·x) e integrar: todos los demás armónicos desaparecen (es la cuenta del capítulo 4 de *Señales y control*).

```python
for m in (1, 2, 3):
    print(m, [round(integral(lambda x: math.sin(m * x) * math.sin(n * x), 0, 2 * math.pi, 1000), 9) + 0.0 for n in (1, 2, 3)])
print(abs(integral(lambda x: math.sin(x) ** 3, 0, 2) - ((-math.cos(2) + math.cos(2) ** 3 / 3) - (-1 + 1 / 3))) < 1e-8)  # => True
```

```text
1 [3.141592654, 0.0, 0.0]
2 [0.0, 3.141592654, 0.0]
3 [0.0, 0.0, 3.141592654]
```

La tabla es la matriz identidad multiplicada por π, con nueve cifras y solo 1000 trozos. Esa precisión no es normal para el punto medio; el capítulo 13 explica por qué las funciones periódicas integradas en un periodo entero son un caso especial.

## Cuándo merece la pena y cuándo no

**Funciones sin primitiva elemental.** Prueba a integrar e^(−x²), la campana de Gauss que está detrás de la distribución normal y del ruido térmico. Ninguna técnica de este capítulo funciona, y no es por falta de ingenio: Joseph Liouville demostró en el siglo XIX que **no existe** ninguna primitiva de e^(−x²) que se pueda escribir combinando un número finito de polinomios, exponenciales, logaritmos, raíces y funciones trigonométricas y sus inversas (lo que se llama una **función elemental**). Lo mismo pasa con sin(x)/x, cos(x²), 1/ln x, eˣ/x o √(1 − k²·sin² x) (la que da el periodo exacto de un péndulo y el perímetro de una elipse). La demostración está muy lejos del alcance de este libro.

Ojo con lo que dice y lo que no dice ese resultado. La primitiva **existe**: e^(−x²) es continua, así que su función acumulada es una primitiva (primera parte del teorema fundamental, capítulo 11). Lo que no existe es una **fórmula** con las funciones de siempre. Cuando una de esas primitivas es importante, se le pone nombre y se calcula numéricamente, como se hace con sin o con ln. La de la campana se llama **función error**:

erf(x) = (2/√π)·∫₀ˣ e^(−t²) dt

y está en la biblioteca estándar de Python, igual que `math.sin`:

```python
for x in (0.5, 1.0, 2.0):
    acumulada = 2 / math.sqrt(math.pi) * integral(lambda t: math.exp(-t * t), 0, x)
    print(x, round(acumulada, 9), round(math.erf(x), 9))
```

```text
0.5 0.520499878 0.520499878
1.0 0.842700793 0.842700793
2.0 0.995322265 0.995322265
```

El factor 2/√π hace que erf(x) tienda a 1 al crecer x; que el área entera bajo la campana sea √π es la integral de Gauss del capítulo 15.

![Dos curvas sobre el mismo eje x, de −3 a 3. La campana de Gauss, e^(−x²), en negro, con su máximo de altura 1 en x = 0 y casi nula a partir de |x| = 2. Su función acumulada desde 0, (√π/2)·erf(x), en azul: pasa por el origen, sube con su máxima pendiente (1) en x = 0, donde la campana es más alta, y se aplana hacia ±0,886 (√π/2) a los lados, donde la campana ya casi no aporta área. Unas líneas discontinuas marcan los niveles ±√π/2.](figures/12-gauss-primitive.svg "e^(−x²) no tiene primitiva elemental, pero sí primitiva: su función acumulada, que con un factor es erf")

**Entonces, ¿cuándo buscar una primitiva?** La respuesta práctica:

- **Merece la pena** cuando quieres una **fórmula** en la que aparezcan los parámetros del problema: la carga C·V·(1 − e^(−t/τ)) dice cómo cambia todo al cambiar R, C o V, y se puede derivar para optimizar (capítulo 7). Un número no dice nada de eso.
- **También** cuando la integral es la pieza de un razonamiento: la ortogonalidad de las senoidales, la ley de un circuito, la deducción de un algoritmo.
- **No merece la pena** cuando solo necesitas un número, la función viene de **medidas** (no hay fórmula que integrar) o la primitiva no es elemental. Entonces se integra numéricamente, y el capítulo 13 enseña a hacerlo con muy pocas evaluaciones y con el error controlado.

Hay un término medio: los **sistemas de álgebra computacional** (SymPy en Python, Mathematica, Maxima) aplican estas técnicas y algoritmos mucho más generales (el de Risch, que decide si una primitiva elemental existe para una clase amplia de funciones) de forma mecánica. Son muy útiles, pero sus resultados se comprueban como los de este capítulo: **derivando** la primitiva que dan y **comparando** la regla de Barrow con una suma numérica. Un resultado simbólico puede ser correcto y venir escrito de una forma irreconocible, o puede ser correcto solo en una parte del dominio (como el −1/x del capítulo 11, que no vale a través del cero). Lo mismo, con más motivo, para una primitiva que te dé una IA. Este libro solo usa la biblioteca estándar, y por eso todo lo comprueba con sumas.

## Con el ordenador: un RC que sigue una rampa

Un DAC genera una rampa de tensión que sube a 1 V/s y la pasa por un filtro RC con τ = 1 s (el RC de referencia del libro, como filtro de alisado). ¿Cómo sigue la tensión del condensador a la rampa?

El capítulo 3 de *Señales y control* explica que la salida de un sistema lineal es la **convolución** de la entrada con la respuesta al impulso. Para el RC, la respuesta al impulso es e^(−t/τ)/τ, y la entrada es u(s) = s (la rampa, en voltios). La idea de la convolución es la de las sumas de Riemann: parte la entrada en trocitos u(s)·ds; cada uno, por sí solo, deja en el condensador una tensión que se descarga como e^(−(t−s)/τ)/τ; la salida en t es la suma de lo que queda de todos los trocitos anteriores:

v(t) = (1/τ)·∫₀ᵗ e^(−(t−s)/τ)·s ds

Es un producto de un polinomio por una exponencial: integración por partes, con u = s (se simplifica al derivar) y v′ = e^(−(t−s)/τ), cuya primitiva en s es τ·e^(−(t−s)/τ) (un cambio lineal de variable, con el signo que pone el −s):

∫₀ᵗ s·e^(−(t−s)/τ) ds = [s·τ·e^(−(t−s)/τ)]₀ᵗ − τ·∫₀ᵗ e^(−(t−s)/τ) ds = t·τ − τ²·(1 − e^(−t/τ))

Dividiendo entre τ:

v(t) = t − τ·(1 − e^(−t/τ))

Compruébalo con la integral de convolución hecha con sumas y con una simulación paso a paso del circuito (el método de Euler del capítulo 25, que con un paso pequeño basta para comprobar):

```python
TAU = 1.0


def v_formula(t):
    return t - TAU * (1 - math.exp(-t / TAU))


def v_convolucion(t):
    return integral(lambda s: math.exp(-(t - s) / TAU) * s, 0.0, t) / TAU


def v_simulada(t, pasos=100_000):
    dt, v = t / pasos, 0.0
    for k in range(pasos):
        v += (k * dt - v) / TAU * dt          # dv/dt = (entrada - v)/τ
    return v


for t in (0.5, 2.0, 5.0):
    print(t, round(v_formula(t), 6), round(v_convolucion(t), 6), round(v_simulada(t), 4))
print(round(5.0 - v_formula(5.0), 4))  # => 0.9933
```

```text
0.5 0.106531 0.106531 0.1065
2.0 1.135335 1.135335 1.1353
5.0 4.006738 4.006738 4.0067
```

Las tres cuentas coinciden. La fórmula dice algo que la simulación no dice a simple vista: para t mucho mayor que τ, la exponencial desaparece y v(t) ≈ t − τ. El condensador sigue a la rampa con su misma pendiente, pero **τ segundos por detrás** (o, lo que es lo mismo, τ voltios por debajo con una rampa de 1 V/s). Es el mismo retraso que el del motor del ejercicio 3 del capítulo 11, y por la misma razón: los dos son sistemas de primer orden. Si el DAC tiene que generar una rampa precisa, el filtro introduce un error de seguimiento igual a pendiente × τ, y la fórmula dice cuánto hay que reducir τ para que quepa en la tolerancia.

## Resumen

- Derivar es mecánico; integrar no. Las técnicas de integración son las reglas de derivación leídas al revés.
- La **tabla de primitivas** sale de la de derivadas. 1/x tiene primitiva ln|x|, que llena el hueco de xⁿ con n = −1.
- **Cambio de variable** (regla de la cadena al revés): ∫ f(g(x))·g′(x) dx = ∫ f(u) du con u = g(x) y du = g′(x)·dx; en una integral definida, se cambian también los límites. Necesita que el factor g′(x) esté en la integral.
- **Por partes** (regla del producto al revés): ∫ u·v′ = u·v − ∫ u′·v. Cambia una integral por otra; conviene que u se simplifique al derivar.
- **Fracciones simples**: un cociente de polinomios se parte en términos A/(x − r), con primitiva logarítmica; los factores cuadráticos sin raíces reales dan arcotangentes. Es el álgebra de la transformada inversa de Laplace.
- Las potencias de seno y coseno se integran con las identidades del ángulo doble o con un cambio de variable. Las senoidales de frecuencias distintas son **ortogonales** en un periodo.
- Algunas funciones continuas, como e^(−x²), **no tienen primitiva elemental** (Liouville), aunque sí tienen primitiva. Se les pone nombre (erf) y se calculan numéricamente.
- Busca una primitiva cuando quieras una fórmula con los parámetros; integra numéricamente cuando solo necesites un número o tengas medidas. Comprueba siempre cualquier primitiva derivándola.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Di qué técnica pide cada integral, y cuál no tiene primitiva elemental: a) ∫ x·cos x dx; b) ∫ cos x·e^(sin x) dx; c) ∫ (3x + 5)/(x² + 3x + 2) dx; d) ∫ e^(x²) dx; e) ∫ sin²(3x) dx. Resuelve las que se puedan y comprueba cada primitiva derivándola.</summary>

- a) Producto de polinomio por trigonométrica: **por partes**, con u = x y v′ = cos x: x·sin x − ∫ sin x dx = x·sin x + cos x + C.
- b) Hay una función de sin x multiplicada por su derivada, cos x: **cambio de variable** u = sin x, que deja ∫ eᵘ du = e^(sin x) + C.
- c) Cociente de polinomios, con x² + 3x + 2 = (x + 1)·(x + 2): **fracciones simples**. Tapando: A = (3·(−1) + 5)/(−1 + 2) = 2 para 1/(x + 1), B = (3·(−2) + 5)/(−2 + 1) = 1 para 1/(x + 2). Primitiva: 2·ln|x + 1| + ln|x + 2| + C.
- d) **Sin primitiva elemental**, como e^(−x²) (con el signo cambiado tampoco la tiene). Se integra numéricamente.
- e) **Identidad del ángulo doble** y cambio lineal: sin²(3x) = (1 − cos 6x)/2, primitiva x/2 − sin(6x)/12 + C.

```python
primitivas = [
    (lambda x: x * math.cos(x), lambda x: x * math.sin(x) + math.cos(x)),
    (lambda x: math.cos(x) * math.exp(math.sin(x)), lambda x: math.exp(math.sin(x))),
    (lambda x: (3 * x + 5) / (x * x + 3 * x + 2), lambda x: 2 * math.log(abs(x + 1)) + math.log(abs(x + 2))),
    (lambda x: math.sin(3 * x) ** 2, lambda x: x / 2 - math.sin(6 * x) / 12),
]
print([all(abs(derivada(g, x) - f(x)) < 1e-6 for x in (0.2, 1.1, 2.7)) for f, g in primitivas])  # => [True, True, True, True]
```
</details>

<details class="ej" markdown="1">
<summary>2. Calcula ∫₀¹ x²·eˣ dx integrando por partes dos veces. Comprueba el resultado con la suma del punto medio.</summary>

Con u = x² y v′ = eˣ: ∫ x²·eˣ dx = x²·eˣ − ∫ 2x·eˣ dx. La que queda es el ejemplo 1 multiplicado por 2: ∫ 2x·eˣ dx = 2·(x − 1)·eˣ. Así que

∫ x²·eˣ dx = x²·eˣ − 2·(x − 1)·eˣ + C = (x² − 2x + 2)·eˣ + C

Con Barrow, entre 0 y 1: (1 − 2 + 2)·e − (0 − 0 + 2)·1 = e − 2 ≈ 0,718282.

```python
G2 = lambda x: (x * x - 2 * x + 2) * math.exp(x)
print(round(G2(1) - G2(0), 6), round(integral(lambda x: x * x * math.exp(x), 0, 1), 6))  # => 0.718282 0.718282
```

Cada pasada por partes baja en uno el grado del polinomio, así que xⁿ·eˣ necesita n pasadas y la primitiva es siempre un polinomio de grado n por eˣ. Saber la forma de la respuesta permite otro camino: proponer (a·x² + b·x + c)·eˣ, derivar e igualar coeficientes con x²·eˣ.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: la onda triangular f(t) = |t| en (−π, π), repetida con periodo 2π, tiene una serie de Fourier solo con cosenos, de coeficientes aₙ = (2/π)·∫₀^π t·cos(n·t) dt para n ≥ 1. Calcúlalos por partes y compara cómo bajan con los del diente de sierra del capítulo. ¿Por qué bajan más deprisa?</summary>

Por partes, con u = t y v′ = cos(n·t), v = sin(n·t)/n:

∫₀^π t·cos(n·t) dt = [t·sin(n·t)/n]₀^π − (1/n)·∫₀^π sin(n·t) dt = 0 + [cos(n·t)/n²]₀^π = ((−1)ⁿ − 1)/n²

(el primer término es cero porque sin(n·π) = 0). Así que aₙ = (2/π)·((−1)ⁿ − 1)/n²: cero para n par y −4/(π·n²) para n impar.

```python
for n in range(1, 6):
    a_n = 2 / math.pi * integral(lambda t: t * math.cos(n * t), 0, math.pi)
    print(n, round(a_n, 6) + 0.0, round(2 / math.pi * ((-1) ** n - 1) / n ** 2, 6) + 0.0)
```

```text
1 -1.27324 -1.27324
2 0.0 0.0
3 -0.141471 -0.141471
4 0.0 0.0
5 -0.05093 -0.05093
```

Los coeficientes del triangular bajan como 1/n², y los del diente de sierra, como 1/n. La diferencia está en la integración por partes: en el diente de sierra, el término de borde [u·v] no se anulaba y dejaba un 1/n; aquí se anula, y la siguiente integración añade otro 1/n. Detrás está la forma de la señal: el diente de sierra **salta**, y el triangular es continuo y solo tiene esquinas. Cuanto más suave es una señal, más deprisa se apagan sus armónicos, y por eso una onda triangular suena más «redonda» que un diente de sierra y radia menos interferencias que una cuadrada. El capítulo 4 de *Señales y control* lo desarrolla.
</details>
