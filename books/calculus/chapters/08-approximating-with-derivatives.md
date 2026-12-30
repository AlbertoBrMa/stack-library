# Aproximar con derivadas

Los ingenieros sustituyen curvas por rectas a todas horas, muchas veces sin decirlo. El modelo de pequeña señal de un transistor es una recta tangente a su exponencial. La regla «±5 % en la resistencia son ±5 % en la corriente» es una derivada. El simulador de circuitos que resuelve un diodo, la función `math.sqrt` de tu ordenador y el ajuste de un modelo a unas medidas usan, por dentro, el mismo truco: aproximar la función por su tangente, resolver el problema con la recta (que es fácil) y repetir.

En el capítulo 5 viste que, con lupa, una curva suave se parece a su tangente. Este capítulo saca partido de esa idea de cuatro formas: la **aproximación lineal** y su error; la **pequeña señal** de los componentes no lineales, de donde salen la g_m y la r_e de un transistor; la **propagación de errores**, que dice cuánto afecta la tolerancia de un componente al resultado; y el **método de Newton**, que resuelve ecuaciones duplicando las cifras correctas en cada paso, cuando funciona. Termina con la regla de L'Hôpital, que usa las tangentes para calcular límites de la forma 0/0.

## La recta tangente como aproximación

La tangente a f en el punto a pasa por (a, f(a)) con pendiente f′(a). Su ecuación es

L(x) = f(a) + f′(a)·(x − a)

y se llama **aproximación lineal** (o linealización) de f en a. La idea es usar L(x) en lugar de f(x) para x cerca de a: es una recta, y con rectas todo es fácil (sumar, despejar, combinar).

Con números. ¿Cuánto vale √4,1? La raíz es fácil en 4: √4 = 2, y su derivada, 1/(2√x), vale 1/4 en x = 4. La aproximación lineal es L(x) = 2 + (x − 4)/4, y L(4,1) = 2,025. La raíz de verdad es 2,02485, así que el error es 0,00015. Alrededor de 0, la exponencial se aproxima por e^x ≈ 1 + x (con f(0) = 1 y f′(0) = 1) y el seno por sin x ≈ x (con f(0) = 0 y f′(0) = cos 0 = 1). Mira cómo se comporta el error:

```python
import math

for x in (0.4, 0.2, 0.1, 0.05):
    print(x, f"{math.exp(x) - (1 + x):.2e}", f"{x - math.sin(x):.2e}",
          f"{math.sqrt(4 + x) - (2 + x / 4):.2e}")
print(round(2 + 0.1 / 4, 6), round(math.sqrt(4.1), 6))  # => 2.025 2.024846
```

```text
0.4 9.18e-02 1.06e-02 -2.38e-03
0.2 2.14e-02 1.33e-03 -6.10e-04
0.1 5.17e-03 1.67e-04 -1.54e-04
0.05 1.27e-03 2.08e-05 -3.88e-05
```

Al dividir la distancia a a entre 2, el error de e^x y el de √x se dividen entre 4: el error es proporcional a (x − a)². El del seno se divide entre 8, (x − a)³, porque el seno no tiene término de grado 2 alrededor de 0 (es una función impar: sin(−x) = −sin x). El resultado general, que el capítulo 18 demuestra con el **resto de Lagrange**, es

f(x) − L(x) = f″(c)·(x − a)²/2   para algún c entre a y x

si f tiene segunda derivada. De ahí sale una cota práctica: si |f″| ≤ M cerca de a, el error es como mucho M·(x − a)²/2. Con e^x en x = 0,1: f″ = e^x, que en [0; 0,1] es como mucho e^0,1 ≈ 1,105, así que el error es como mucho 1,105·0,01/2 = 0,0055, y el real es 0,0052. Y el signo de f″ dice hacia dónde se equivoca la recta: con f″ > 0 (curva convexa, como e^x) la tangente queda por debajo de la curva; con f″ < 0 (como √x), por encima. Es lo que dicen los signos de la tabla.

![Gráfica de eˣ (negro) y de su tangente en x = 0, la recta 1 + x (azul), para x entre −1,5 y 1,5. Las dos pasan por el punto (0, 1), marcado en azul, y casi coinciden cerca de él. La curva queda siempre por encima de la recta y se separa cada vez más al alejarse de 0. En x = 0,5, un segmento amarillo vertical entre la recta (1,5) y la curva (1,649) marca el error, 0,149. Un rótulo explica que el error crece como x²/2.](figures/08-linear-approx.svg "La tangente aproxima muy bien cerca del punto y cada vez peor lejos: el error crece con el cuadrado de la distancia")

### Δy y dy

La aproximación lineal se suele escribir con incrementos. Si x pasa de a a a + Δx, la función cambia Δy = f(a + Δx) − f(a), y la aproximación dice

Δy ≈ f′(a)·Δx

El lado derecho tiene nombre: es la **diferencial**, dy = f′(a)·dx, el cambio que tendría la función si siguiera su tangente. La notación de Leibniz encaja: dy/dx = f′ se convierte en dy = f′·dx. Δy es el cambio de verdad; dy, el de la recta; su diferencia es el error de la aproximación, proporcional a Δx². El resto del capítulo es esta línea aplicada a problemas concretos.

## Pequeña señal: la r_e de un transistor

La corriente de colector de un transistor bipolar en zona activa sigue la ley del diodo (capítulo 5 de *Electrónica analógica*):

I_C = I_S·e^(V_BE/V_T)

con V_T = kT/q ≈ 25,86 mV a 27 °C. Es una exponencial muy empinada: cada 60 mV más de V_BE multiplican la corriente por 10. Un amplificador polariza el transistor en un **punto de trabajo**, por ejemplo I_C = 1 mA, y le suma una señal pequeña v_be. ¿Cuánto cambia la corriente?

La aproximación lineal en el punto de trabajo dice Δi_C ≈ (dI_C/dV_BE)·v_be. La derivada de la exponencial, por la cadena, es

dI_C/dV_BE = I_S·e^(V_BE/V_T)·(1/V_T) = I_C/V_T

Esa pendiente es la **transconductancia**, g_m = I_C/V_T: con 1 mA, 1/25,86 mV = 38,7 mS. Fíjate en que no depende de I_S, que varía muchísimo de un transistor a otro, sino solo de la corriente de reposo y de la temperatura. Su inversa es una resistencia, 1/g_m = V_T/I_C = 25,9 Ω con 1 mA, que vista desde el emisor (con I_E ≈ I_C) se llama **r_e = V_T/I_E**: la resistencia dinámica del diodo base-emisor, la que aparece en todas las fórmulas de ganancia del capítulo 9 de *Electrónica analógica*. Un diodo tiene la suya, r_d = V_T/I_D, que salió por derivación implícita en el capítulo 6.

![Gráfica de la corriente de colector I_C, de 0 a 3 mA, frente a la tensión base-emisor V_BE, de 0,58 a 0,70 V: una exponencial que sube cada vez más deprisa. En el punto de trabajo, V_BE = 0,65 V e I_C = 1 mA, marcado en azul, hay una recta tangente azul de pendiente g_m = I_C/V_T = 38,7 mS. Dos líneas amarillas discontinuas en 0,64 V y 0,66 V (una señal de ±10 mV) llegan a la curva en 0,68 mA y 1,47 mA, mientras que la tangente da 0,61 mA y 1,39 mA: la curva se aparta de la recta más hacia arriba que hacia abajo.](figures/08-small-signal.svg "La pequeña señal es la tangente a la exponencial en el punto de trabajo; con ±10 mV ya se nota la curvatura")

¿Cuánto es «pequeña»? La aproximación tiene un error proporcional a v_be², y la exponencial permite medirlo exactamente: la corriente de verdad es I_C·e^(v_be/V_T) y la lineal, I_C·(1 + v_be/V_T).

```python
VT = 1.380649e-23 * 300.15 / 1.602176634e-19     # kT/q a 27 °C
IC = 1e-3
gm = IC / VT
print(round(gm * 1e3, 1), "mS;", round(1 / gm, 1), "Ω")  # => 38.7 mS; 25.9 Ω

for vbe in (0.001, 0.005, 0.010, 0.020):
    real = IC * (math.exp(vbe / VT) - 1)
    lineal = gm * vbe
    print(f"{vbe * 1e3:4.0f} mV: real {real * 1e3:.4f} mA, lineal {lineal * 1e3:.4f} mA, "
          f"error {100 * (real - lineal) / lineal:.1f} %")
print(round(100 * (math.exp(0.005 / VT) - 1 - 0.005 / VT) / (0.005 / VT), 1))  # => 10.3
```

```text
   1 mV: real 0.0394 mA, lineal 0.0387 mA, error 2.0 %
   5 mV: real 0.2133 mA, lineal 0.1933 mA, error 10.3 %
  10 mV: real 0.4720 mA, lineal 0.3866 mA, error 22.1 %
  20 mV: real 1.1668 mA, lineal 0.7732 mA, error 50.9 %
```

Con 1 mV el error es del 2 %, y crece casi en proporción a v_be: es sobre todo el término x²/2 de la exponencial dividido entre el término x, es decir, x/2 = v_be/(2V_T), un 1,9 % por milivoltio (los términos de grado 3 y siguientes añaden el resto, y con 20 mV ya pesan). Con una senoidal, ese término cuadrático produce el segundo armónico, la distorsión que el capítulo 9 de *Electrónica analógica* mide en ngspice (allí, la mitad: un 1 % por milivoltio, porque la amplitud del armónico es la mitad del término cuadrático de pico). Por eso «pequeña señal» en un bipolar sin realimentación significa unos pocos milivoltios, y por eso se usa la realimentación (la resistencia de emisor sin desacoplar, el operacional) para que el amplificador sea lineal con señales mayores.

## Propagación de errores y tolerancias

Una resistencia del ±5 %, un sensor con ±1 % de error, un ADC con un LSB de 4,9 mV. ¿Cómo afecta cada incertidumbre a lo que calculas con ella? La aproximación lineal responde: si y = f(x) y x tiene un error Δx, el resultado tiene un error

Δy ≈ f′(x)·Δx

La pendiente es el factor de amplificación del error. Muchas veces interesa el error **relativo**: dividiendo entre y = f(x),

Δy/y ≈ (x·f′(x)/f(x))·(Δx/x)

El factor x·f′/f es la **sensibilidad relativa** (los economistas la llaman elasticidad): cuántos «por ciento» cambia y por cada 1 % de cambio de x. Para una potencia, y = k·xⁿ, vale exactamente n: x·n·k·xⁿ⁻¹/(k·xⁿ) = n. De ahí salen reglas de taller:

- **P = V²/R**: un 1 % de error en la tensión es un 2 % en la potencia (n = 2), y un 1 % en R, un −1 % (n = −1).
- **f = 1/(2π·R·C)**: un 10 % en C es un −10 % en la frecuencia de corte (n = −1).
- **El área de un cable**, π·d²/4: un 3 % en el diámetro, un 6 % en la sección y en la resistencia por metro.

Cuando la función no es una potencia, la sensibilidad depende del punto. El termistor NTC del capítulo 12 de *Circuitos* (Vishay NTCLE100E3103JB0, R25 = 10 kΩ ± 5 %, B = 3977 K) se lee con la ecuación beta, T = 1/(1/T25 + ln(R/R25)/B), con las temperaturas en kelvin. ¿Qué error de temperatura produce el ±5 % de R25, en torno a 25 °C? Por la cadena, dT/dR = −T²/(B·R), así que ΔT ≈ −(T²/B)·(ΔR/R):

```python
T25, B = 298.15, 3977


def temperatura(r):
    return 1 / (1 / T25 + math.log(r / 10e3) / B)


lineal = -T25 ** 2 / B * 0.05
print(round(lineal, 3), "K")  # => -1.118 K
print(round(temperatura(10.5e3) - T25, 3), round(temperatura(9.5e3) - T25, 3))  # => -1.087 1.151
```

La derivada da ±1,12 °C; el cálculo exacto, −1,09 °C y +1,15 °C. Con un 5 %, la aproximación lineal acierta en las dos primeras cifras y además deja ver la estructura: el error en kelvin es T²/B veces el error relativo de la resistencia, unos 22 K por unidad (0,22 °C por cada 1 %). Por eso la tolerancia de R25 se elimina con una calibración (el capítulo 12 de *Circuitos* lo hace con dos puntos), mientras que la de B, que entra de otra forma, se nota más lejos de 25 °C.

Dos avisos. El primero: Δy ≈ f′·Δx es una aproximación de primer orden, buena mientras Δx sea pequeño **comparado con lo que tarda la curva en doblarse**; con errores grandes, o cerca de un punto donde f′ = 0 (donde el término de segundo orden manda), hay que calcular de verdad, como en la sección práctica del capítulo 6. El segundo: con **varias** fuentes de error a la vez (la resistencia, el condensador, la tensión), cada una aporta su término, y la pregunta es cómo se combinan: sumando los valores absolutos (el peor caso) o, si son independientes, con la raíz de la suma de los cuadrados. Es propagación con derivadas parciales, y está en el capítulo 21.

## El método de Newton

Para resolver f(x) = 0, la bisección del capítulo 4 parte un intervalo por la mitad en cada paso: gana un bit de precisión por vuelta, unas 50 vueltas para llegar a la precisión de un `float`. Newton usa la tangente. Desde una aproximación x₀, sustituye f por su recta tangente y resuelve la recta, que es fácil: f(x₀) + f′(x₀)·(x − x₀) = 0 da

x₁ = x₀ − f(x₀)/f′(x₀)

y repite desde x₁. Cada paso es «ir por la tangente hasta el eje».

![Gráfica de f(x) = x² − 2 para x entre 0 y 3,4, una parábola que corta el eje horizontal en √2 ≈ 1,414. Desde x₀ = 3, donde f vale 7, una tangente azul baja hasta cortar el eje en x₁ = 1,8333; desde el punto de la curva sobre x₁, otra tangente corta el eje en x₂ = 1,4621; la tercera, en x₃ = 1,414998, ya casi encima de √2 = 1,414214. Líneas grises discontinuas suben verticalmente de cada xₙ a la curva.](figures/08-newton-steps.svg "Newton: de cada punto, por la tangente hasta el eje")

Con f(x) = x² − 2, cuyo cero positivo es √2, f′(x) = 2x y el paso queda x₁ = x₀ − (x₀² − 2)/(2x₀) = (x₀ + 2/x₀)/2: la media entre x₀ y 2/x₀. Es el método de Herón para la raíz cuadrada, que ya se usaba en la Antigüedad, y una variante de lo que hacen muchas bibliotecas para calcular raíces (con una buena estimación inicial, unas pocas vueltas bastan). Desde x₀ = 1:

```python
x = 1.0
for n in range(1, 6):
    x = (x + 2 / x) / 2
    print(n, repr(x), f"{abs(x - math.sqrt(2)):.1e}")
print(abs(x - math.sqrt(2)) <= 2.3e-16)  # => True
```

```text
1 1.5 8.6e-02
2 1.4166666666666665 2.5e-03
3 1.4142156862745097 2.1e-06
4 1.4142135623746899 1.6e-12
5 1.414213562373095 2.2e-16
```

El error pasa de 10⁻² a 10⁻³, 10⁻⁶, 10⁻¹² y 10⁻¹⁶ (el último, el redondeo de la coma flotante: la última cifra difiere de `math.sqrt(2)` en una ulp). **El número de cifras correctas se duplica en cada paso**. Se llama **convergencia cuadrática**: el error nuevo es proporcional al cuadrado del anterior.

¿Por qué? Llama r al cero y eₙ = xₙ − r al error. Por la aproximación lineal con su resto (la fórmula de la primera sección, desarrollada alrededor de xₙ y evaluada en r), 0 = f(r) = f(xₙ) − f′(xₙ)·eₙ + f″(c)·eₙ²/2. Dividiendo entre f′(xₙ) y reordenando, xₙ − f(xₙ)/f′(xₙ) − r = f″(c)·eₙ²/(2f′(xₙ)), es decir:

eₙ₊₁ = (f″(c)/(2f′(xₙ)))·eₙ²

El error de la tangente es cuadrático, y Newton lo hereda. Con √2, f″/(2f′) = 2/(2·2√2) ≈ 0,354: comprueba en la tabla que 2,1·10⁻⁶ ≈ 0,354·(2,5·10⁻³)². La fórmula dice también **cuándo** es cuadrática: si f′(r) ≠ 0 y x₀ está suficientemente cerca de r. Fuera de esas condiciones, Newton puede fallar de varias formas.

### Cuándo falla Newton

- **Tangente horizontal**. Si f′(xₙ) = 0, la tangente no corta el eje y el paso divide entre cero. Si f′ es casi cero, el paso es enorme y salta lejos.
- **Ciclos**. Con f(x) = x³ − 2x + 2 desde x₀ = 0: x₁ = 0 − 2/(−2) = 1, y desde 1, x₂ = 1 − 1/1 = 0. Vuelve al principio y oscila para siempre entre 0 y 1, aunque hay un cero en x ≈ −1,77.
- **Divergencia**. arctan x tiene un único cero, en 0, pero desde x₀ = 1,5 cada tangente lanza el punto más lejos, con el signo cambiado: −1,69, 2,32, −5,11, 32,3… Desde x₀ = 1,3, en cambio, converge. La frontera está en x₀ ≈ 1,39: Newton solo garantiza la convergencia «suficientemente cerca».
- **Raíces múltiples**. Si f′(r) = 0 en el propio cero (como x² en 0), la fórmula del error no vale y la convergencia pasa a ser lenta, lineal: con f(x) = x², cada paso solo divide el error entre 2, como la bisección.

```python
def newton(f, df, x, pasos):
    trayectoria = []
    for _ in range(pasos):
        x = x - f(x) / df(x)
        trayectoria.append(round(x, 2))
    return trayectoria


print(newton(lambda x: x ** 3 - 2 * x + 2, lambda x: 3 * x * x - 2, 0.0, 6))  # => [1.0, 0.0, 1.0, 0.0, 1.0, 0.0]
print(newton(math.atan, lambda x: 1 / (1 + x * x), 1.5, 4))  # => [-1.69, 2.32, -5.11, 32.3]
print(newton(math.atan, lambda x: 1 / (1 + x * x), 1.3, 5))  # => [-1.16, 0.86, -0.37, 0.03, -0.0]
print(newton(lambda x: x * x, lambda x: 2 * x, 1.0, 5))  # => [0.5, 0.25, 0.12, 0.06, 0.03]
```

En la práctica, los programas robustos combinan los dos métodos: Newton cuando el paso cae dentro del intervalo que la bisección garantiza que contiene el cero, y bisección cuando no (el método de Brent, de las bibliotecas numéricas, es una versión refinada de esa idea). Así se tiene la velocidad de Newton cerca del cero y la seguridad de la bisección lejos.

## La regla de L'Hôpital

En el capítulo 4 viste límites de la forma 0/0, como sin x/x en x = 0, calculados con tablas. La aproximación lineal da una forma de calcularlos. Si f(a) = g(a) = 0, cerca de a las dos funciones se parecen a sus tangentes, f(x) ≈ f′(a)·(x − a) y g(x) ≈ g′(a)·(x − a), así que

f(x)/g(x) ≈ f′(a)·(x − a)/(g′(a)·(x − a)) = f′(a)/g′(a)

si g′(a) ≠ 0. El cociente de dos funciones que se anulan a la vez es el cociente de sus pendientes. Por ejemplo, sin x/x en 0 tiende a cos 0/1 = 1, y (e^x − 1)/x tiende a e⁰/1 = 1.

La versión general es un **teorema**: **si f(a) = g(a) = 0, f y g son derivables cerca de a, g′ ≠ 0 cerca de a (salvo quizá en a) y existe el límite de f′(x)/g′(x) cuando x → a, entonces el límite de f(x)/g(x) existe y es el mismo**. Vale también si f y g tienden las dos a ±∞ y cuando x → ±∞. La demostración usa una generalización del teorema del valor medio (la de Cauchy) que no he contado; el argumento de las tangentes es su idea. Lo que da el teorema sobre el argumento es que se puede aplicar varias veces: si f′/g′ vuelve a ser 0/0, se deriva otra vez. Con (1 − cos x)/x², el primer paso da sin x/(2x), otra vez 0/0, y el segundo, cos x/2, que en 0 vale 1/2.

```python
for x in (0.1, 0.01, 0.001):
    print(x, round(math.sin(x) / x, 8), round((1 - math.cos(x)) / x ** 2, 8))
print(round((1 - math.cos(1e-3)) / 1e-6, 6))  # => 0.5
```

```text
0.1 0.99833417 0.49958347
0.01 0.99998333 0.49999583
0.001 0.99999983 0.49999996
```

Dos errores frecuentes. El primero, aplicarla sin comprobar que es 0/0 (o ∞/∞): (x + 1)/(x + 2) en 0 vale 1/2, y derivando sale 1/1 = 1, que está mal. El segundo, olvidar que el teorema pide que exista el límite de f′/g′: si no existe, no dice nada sobre el de f/g.

Otras formas indeterminadas se reescriben como cociente. x·ln x en 0⁺ es 0·(−∞): escrito como ln x/(1/x), es −∞/∞, y la regla da (1/x)/(−1/x²) = −x, que tiende a 0. Así se demuestra que x·ln x → 0, el límite que hace que la entropía de la teoría de la información esté bien definida con probabilidades nulas.

### El límite en coma flotante

Que un límite exista no significa que el ordenador lo calcule bien. (e^x − 1)/x tiende a 1, pero con x = 10⁻¹⁵ la resta e^x − 1 es la cancelación del capítulo 4: e^x se redondea a un `float` cercano a 1 y la resta solo conserva sus últimas cifras, que llevan el error. Por eso existe `math.expm1(x)`, que calcula e^x − 1 sin restar, y `math.log1p(x)` para ln(1 + x):

```python
x = 1e-15
print(f"{(math.exp(x) - 1) / x:.6f}", f"{math.expm1(x) / x:.6f}")  # => 1.110223 1.000000
```

Con la resta, un 11 % de error; con `expm1`, exacto. Si escribes código que evalúa una función cerca de un punto donde es 0/0 (el sinc de *Señales y control* en 0, una fórmula de un filtro cuando dos constantes de tiempo coinciden), trata el punto aparte con el límite y vigila los alrededores con funciones como estas.

## Con el ordenador

El problema más clásico de Newton en electrónica: el punto de trabajo de un diodo con una resistencia. Un 1N4148 en serie con 1 kΩ, alimentado con 5 V: el circuito que el capítulo 4 resolvió con bisección en 32 pasos, ahora sin despreciar la resistencia interna. Con el modelo del diodo de *Electrónica analógica* (I_S = 1,2 nA, n = 1,75, R_s = 0,6 Ω) y V la tensión en la unión, la corriente que entrega la resistencia tiene que ser la que acepta el diodo:

f(V) = (5 − V)/(1000 + 0,6) − I_S·(e^(V/(n·V_T)) − 1) = 0

No se puede despejar V, pero f′(V) = −1/1000,6 − (I_S/(n·V_T))·e^(V/(n·V_T)) se calcula sin problema. Así resuelven los simuladores como ngspice todos los componentes no lineales: Newton sobre el sistema entero.

```python
IS, N, RS, R, E = 1.2e-9, 1.75, 0.6, 1000.0, 5.0
NVT = N * VT


def f(v):
    return (E - v) / (R + RS) - IS * (math.exp(v / NVT) - 1)


def df(v):
    return -1 / (R + RS) - IS / NVT * math.exp(v / NVT)


def resolver(v, paso_max=None):
    for vuelta in range(1, 500):
        paso = -f(v) / df(v)
        if paso_max is not None:
            paso = max(-paso_max, min(paso_max, paso))
        v += paso
        if abs(paso) < 1e-12:
            return v, vuelta
    raise RuntimeError("Newton no converge")


v, vueltas = resolver(0.6)
print(round(v, 6), "V,", round((E - v) / (R + RS) * 1e3, 4), "mA en", vueltas, "vueltas")  # => 0.683258 V, 4.3142 mA en 10 vueltas
```

Desde 0,6 V, una buena estimación, converge en unas pocas vueltas. Prueba ahora desde 0 V, la estimación «sin pensar»:

```python
v, vueltas = resolver(0.0)
print(round(v, 6), vueltas)  # => 0.683258 102
print(round(0.0 - f(0.0) / df(0.0), 3))  # => 5.0
```

El primer paso lanza la tensión a 5 V: en 0 V el diodo no conduce, f′ es casi −1/R y la tangente llega al eje muy lejos. En 5 V, la exponencial vale e^(5/0,045) ≈ 10⁴⁸, y desde ahí cada paso solo baja unos n·V_T ≈ 45 mV, porque la tangente de una exponencial tan empinada corta el eje a una distancia de n·V_T. Hacen falta un centenar de vueltas para volver. Con una tensión de partida algo mayor, la exponencial ni siquiera cabría en un `float` (e^710 ya no cabe) y `math.exp` lanzaría `OverflowError`. Los simuladores lo evitan **limitando el paso** de las tensiones de unión (en SPICE, la función `DEVpnjlim` hace algo más elaborado con la misma idea):

```python
v, vueltas = resolver(0.0, paso_max=0.1)
print(round(v, 6), vueltas)  # => 0.683258 12
```

Con el paso limitado a 100 mV, siete pasos suben hasta la zona de conducción y Newton termina en pocos más. Es el mismo compromiso de siempre: Newton es rapidísimo cerca de la solución y peligroso lejos, y los programas que lo usan añaden una red de seguridad. Si alguna vez ngspice no encuentra el punto de trabajo o se queja de *timestep too small*, lo que ha fallado por dentro es un Newton como este.

## Resumen

- **Aproximación lineal** en a: L(x) = f(a) + f′(a)·(x − a). Su error es f″(c)·(x − a)²/2: cuadrático en la distancia, por debajo de la curva si f″ > 0 y por encima si f″ < 0. Δy ≈ dy = f′·dx.
- **Pequeña señal**: g_m = dI_C/dV_BE = I_C/V_T (38,7 mS con 1 mA), r_e = V_T/I_E ≈ 1/g_m (25,9 Ω) y r_d = V_T/I_D. El error de linealizar la exponencial es v_be/(2V_T), un 1,9 % por milivoltio.
- **Propagación de errores**: Δy ≈ f′(x)·Δx. La sensibilidad relativa x·f′/f vale n para y = k·xⁿ (P = V²/R: el 1 % en V es el 2 % en P). ±5 % en el R25 de un NTC son ±1,1 °C a 25 °C.
- **Newton**: xₙ₊₁ = xₙ − f(xₙ)/f′(xₙ). Convergencia cuadrática (se duplican las cifras) si f′(r) ≠ 0 y x₀ está cerca; puede fallar con tangentes horizontales, ciclos, divergencia y raíces múltiples (lineal). Los programas robustos lo combinan con bisección o limitan el paso.
- **L'Hôpital**: si f(a) = g(a) = 0 (o ∞/∞), el límite de f/g es el de f′/g′, si este existe. Solo para formas indeterminadas. En coma flotante, cerca de un 0/0 hay cancelación: `math.expm1` y `math.log1p`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Usa la aproximación lineal de ∛x en x = 27 para estimar ∛28, y acota el error con la fórmula del resto sabiendo que |f″| ≤ 2/(9·27^(5/3)) en el intervalo.</summary>

Con f(x) = x^(1/3), f(27) = 3 y f′(x) = (1/3)·x^(−2/3), que en 27 vale (1/3)·(1/9) = 1/27. La aproximación es L(28) = 3 + 1/27 = 3,037037.

f″(x) = −(2/9)·x^(−5/3), cuyo valor absoluto es máximo en el extremo izquierdo del intervalo [27, 28], donde x es menor: 2/(9·27^(5/3)) = 2/(9·243) = 0,000914. El error es como mucho 0,000914·1²/2 = 0,000457, y por encima (f″ < 0: la tangente queda por encima de la curva).

```python
print(round(3 + 1 / 27, 6), round(28 ** (1 / 3), 6), round(3 + 1 / 27 - 28 ** (1 / 3), 6))  # => 3.037037 3.036589 0.000448
```

El error real, 0,000448, cumple la cota (0,000457) y tiene el signo predicho. La cota es casi exacta porque f″ cambia poco entre 27 y 28.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe el paso de Newton para calcular 1/a sin hacer ninguna división, resolviendo f(x) = 1/x − a = 0. ¿Cuántas vueltas hacen falta para 1/7 desde x₀ = 0,1?</summary>

f′(x) = −1/x², así que

xₙ₊₁ = xₙ − (1/xₙ − a)/(−1/xₙ²) = xₙ + xₙ²·(1/xₙ − a) = xₙ·(2 − a·xₙ)

Solo multiplicaciones y una resta: así dividían procesadores como el Itanium, que no tenía instrucción de división (una instrucción daba una aproximación inicial de tabla y unas pocas vueltas de Newton hacían el resto), y así se divide en muchas bibliotecas de coma fija.

```python
x = 0.1
for n in range(1, 6):
    x = x * (2 - 7 * x)
    print(n, x, f"{abs(x - 1 / 7):.1e}")
print(abs(x - 1 / 7) < 1e-16)  # => True
```

El error de partida es 0,043; luego 0,013, 1,2·10⁻³, 9,4·10⁻⁶, 6·10⁻¹⁰ y la precisión completa: cinco vueltas. La convergencia es cuadrática, pero solo si x₀ está entre 0 y 2/a (aquí, entre 0 y 0,286): con x₀ = 0,3, el primer paso da 0,3·(2 − 2,1) = −0,03 y desde ahí diverge hacia −∞. Es el «suficientemente cerca» de Newton con un intervalo concreto, y la razón de que el valor inicial salga de una tabla.
</details>

<details class="ej" markdown="1">
<summary>3. La frecuencia de corte de un filtro RC es f = 1/(2π·R·C), con R = 10 kΩ ± 1 % y C = 100 nF ± 10 %. Estima el error de f por la tolerancia de C con la sensibilidad relativa, y compáralo con el cálculo exacto en los dos extremos.</summary>

La sensibilidad relativa de f respecto de C es −1 (f es proporcional a C⁻¹), así que un ±10 % en C da aproximadamente ∓10 % en f. Con los valores nominales, f = 159,15 Hz, así que la estimación es ±15,9 Hz.

```python
f = lambda r, c: 1 / (2 * math.pi * r * c)
nominal = f(10e3, 100e-9)
print(round(nominal, 2), round(f(10e3, 110e-9) - nominal, 2), round(f(10e3, 90e-9) - nominal, 2))  # => 159.15 -14.47 17.68
```

El cálculo exacto da −14,5 Hz y +17,7 Hz: la estimación lineal (±15,9) queda en medio, con un error de ±1,8 Hz por la curvatura de 1/C. Con tolerancias del 10 %, el término de segundo orden (C con un 10 %, al cuadrado, un 1 %) ya se nota. Para el diseño suele bastar la estimación: la tolerancia de R (±1 %) es mucho menor y casi no cuenta. Combinar las dos de forma correcta (en el peor caso o estadísticamente) es la propagación con varias variables del capítulo 21.
</details>
