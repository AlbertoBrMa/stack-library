# Convolución y respuesta al impulso

El capítulo 8 terminó con una idea: un impulso es una condición inicial. Este capítulo la lleva hasta el final. Si sabes cómo responde un sistema lineal a un solo golpe, sabes cómo responde a **cualquier** entrada, porque cualquier entrada es una sucesión de golpes pequeños y la respuesta es la suma de sus respuestas. Esa suma es la **convolución**, y en el mundo de las ecuaciones diferenciales tiene otro nombre, la **integral de Duhamel**, que da la solución de una ecuación lineal sin resolverla otra vez para cada entrada.

El capítulo 3 de *Señales y control* construyó la convolución con sumas y con el RC, vio por qué se mide el escalón y no el impulso, y dibujó la convolución como «invertir y deslizar». No se repite. Aquí vas a ver la convolución desde la ecuación: la respuesta al impulso de un segundo orden, la **demostración** de que la integral de Duhamel resuelve la ecuación (y cómo se añaden las condiciones iniciales), qué cambia cuando el sistema varía con el tiempo (la **función de Green**), cuánto cuesta convolucionar frente a integrar la ecuación, contando operaciones, y cómo se **identifica** la respuesta al impulso de un sistema desconocido a partir de una medida con ruido, sin darle un golpe.

## La respuesta al impulso de una ecuación

Para la ecuación normalizada del capítulo 6,

```text
y″ + 2ζω0·y′ + ω0²·y = ω0²·x(t)
```

la **respuesta al impulso** h(t) es la solución con x = δ(t) y todo en reposo antes. Por el capítulo 8, es la respuesta libre con y(0⁺) = 0 e y′(0⁺) = ω0²: el impulso, multiplicado por ω0², hace saltar la derivada. Con la fórmula general del capítulo 6 salen los tres casos:

```text
ζ < 1:   h(t) = (ω0²/ωd)·e^(−σt)·sin(ωd·t)         σ = ζω0,  ωd = ω0·√(1 − ζ²)
ζ = 1:   h(t) = ω0²·t·e^(−ω0·t)
ζ > 1:   h(t) = (ω0²/(r₁ − r₂))·(e^(r₁t) − e^(r₂t))
```

Y como el escalón es la integral del impulso, h es la derivada de la respuesta al escalón (capítulo 3 de *Señales y control*). Las dos cosas, con la `libre` del capítulo 6:

```python
import cmath
import math
import random

L, C = 10e-3, 1e-6
W0 = 1 / math.sqrt(L * C)


def libre(zeta, w0, y0, dy0, t):
    """Solución de y″ + 2ζω0·y′ + ω0²·y = 0 con y(0) = y0 e y′(0) = dy0 (capítulo 6)."""
    sigma = zeta * w0
    if abs(zeta - 1) < 1e-12:
        return (y0 + (dy0 + sigma * y0) * t) * math.exp(-sigma * t)
    raiz = cmath.sqrt(sigma * sigma - w0 * w0)
    r1, r2 = -sigma + raiz, -sigma - raiz
    a = (dy0 - r2 * y0) / (r1 - r2)
    return (a * cmath.exp(r1 * t) + (y0 - a) * cmath.exp(r2 * t)).real


def h_rlc(zeta, t):
    """Respuesta al impulso del RLC normalizado: la libre con y(0) = 0 e y′(0) = ω0²."""
    return libre(zeta, W0, 0.0, W0 * W0, t) if t >= 0 else 0.0


def escalon(zeta, t):
    return 1 + libre(zeta, W0, -1.0, 0.0, t) if t >= 0 else 0.0


for zeta in (0.1, 1.0, 5.0):
    t, d = 0.2e-3, 1e-9
    print(zeta, round(h_rlc(zeta, t)), round((escalon(zeta, t + d) - escalon(zeta, t - d)) / (2 * d)))
```

```text
0.1 7516 7516
1.0 2707 2707
5.0 834 834
```

![Gráfica de la respuesta al impulso dividida entre omega cero, de menos 0,8 a 1, frente al tiempo de 0 a 2 milisegundos, para los tres RLC de referencia. En azul, R de 20 ohmios con zeta 0,1: empieza en cero, sube a 0,86 a los 0,15 milisegundos, baja a menos 0,62 y sigue oscilando con amplitud decreciente, cruzando el cero cada 0,32 milisegundos. En negro, R de 200 ohmios con zeta 1: una joroba que sube a 0,37 a los 0,1 milisegundos y baja a casi cero hacia los 0,6. En amarillo, R de 1000 ohmios con zeta 5: sube muy deprisa a 0,1 y luego baja lentamente, sin haber llegado a cero a los 2 milisegundos.](figures/09-ode-impulse-responses.svg "Respuesta al impulso de los tres RLC de referencia: oscila, una joroba o una cola larga")

Las unidades merecen un momento. h tiene unidades de 1/s: el impulso de entrada tiene unidades de voltio por segundo (V·s de área), y la salida, voltios. El área bajo h es la ganancia en continua, aquí 1 para los tres (en continua, el condensador acaba con la tensión de la fuente), aunque las formas sean tan distintas. Y h(0) = 0 en los tres: un segundo orden no puede saltar ni en la salida ni en su derivada sin un impulso de por medio; solo salta la derivada. Ese detalle es lo que hace funcionar la demostración de la sección siguiente.

## La integral de Duhamel

La idea del capítulo 3 de *Señales y control*, escrita para una ecuación: la entrada entre τ y τ + dτ es un impulso de área x(τ)·dτ, que produce en t la respuesta h(t − τ)·x(τ)·dτ, y la salida es la suma de todas:

```text
y(t) = ∫₀ᵗ h(t − τ)·x(τ) dτ
```

Allí se llegó a esta fórmula troceando la entrada. Ahora se puede **demostrar** que es la solución de la ecuación, con todo en reposo en t = 0, sin trocear nada. Hace falta la regla de Leibniz para derivar una integral cuyo límite y cuyo integrando dependen de t: d/dt ∫₀ᵗ g(t, τ) dτ = g(t, t) + ∫₀ᵗ ∂g/∂t dτ. El primer término es el teorema fundamental (el límite de arriba se mueve) y el segundo, la derivada parcial del integrando sumada a lo largo del intervalo (las derivadas parciales, en el capítulo 21 de *Cálculo*).

**Teorema (Duhamel).** Si h resuelve la homogénea con h(0) = 0 y h′(0) = ω0², y x es continua, entonces y(t) = ∫₀ᵗ h(t − τ)·x(τ) dτ cumple y″ + 2ζω0·y′ + ω0²·y = ω0²·x con y(0) = 0 e y′(0) = 0.

*Demostración.* Derivando con Leibniz,

```text
y′(t) = h(0)·x(t) + ∫₀ᵗ h′(t − τ)·x(τ) dτ = ∫₀ᵗ h′(t − τ)·x(τ) dτ          (h(0) = 0)
y″(t) = h′(0)·x(t) + ∫₀ᵗ h″(t − τ)·x(τ) dτ = ω0²·x(t) + ∫₀ᵗ h″(t − τ)·x(τ) dτ
```

Sumando y″ + 2ζω0·y′ + ω0²·y, las tres integrales se juntan en una sola, ∫₀ᵗ (h″ + 2ζω0·h′ + ω0²·h)(t − τ)·x(τ) dτ, que es cero porque h resuelve la homogénea. Queda ω0²·x(t). Las condiciones iniciales salen de las fórmulas de y e y′ en t = 0: integrales en un intervalo de anchura cero. ∎

La demostración enseña por qué h tiene que ser exactamente la respuesta al impulso: h(0) = 0 hace que la primera derivada no tenga término suelto, y h′(0) = ω0² hace que la segunda deje justo el ω0²·x que pide la ecuación. Para un sistema de orden n la cuenta es la misma, con h y sus n − 2 primeras derivadas nulas en 0.

¿Y si el sistema no parte del reposo? Por linealidad, la solución es la respuesta libre a las condiciones iniciales (capítulo 6) más la integral de Duhamel: la descomposición en entrada cero y estado cero del capítulo 8, ahora en el tiempo.

```text
y(t) = y_libre(t; y0, dy0) + ∫₀ᵗ h(t − τ)·x(τ) dτ
```

### Con números, y su orden

La integral se calcula con la regla del trapecio sobre una rejilla de paso Δt: y_n = Δt·(Σ_(k=0..n) h_(n−k)·x_k − (h_n·x_0 + h_0·x_n)/2). Con el RLC de 20 Ω, una entrada que mezcla dos senoides, el condensador cargado a 0,5 V al empezar y la corriente a cero, comparado con RK4 con un paso diminuto:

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


def rlc(r, entrada):
    def f(t, estado):
        i, v = estado
        return ((entrada(t) - r * i - v) / L, i / C)
    return f


def duhamel(h, x, dt, n):
    """y_k para k = 0…n por la regla del trapecio; devuelve también las multiplicaciones."""
    hs = [h(k * dt) for k in range(n + 1)]
    xs = [x(k * dt) for k in range(n + 1)]
    y, productos = [], 0
    for m in range(n + 1):
        suma = sum(hs[m - k] * xs[k] for k in range(m + 1)) - (hs[m] * xs[0] + hs[0] * xs[m]) / 2
        productos += m + 1
        y.append(suma * dt)
    return y, productos


entrada = lambda t: math.sin(2000 * t) + 0.3 * math.sin(17000 * t)
T_FIN = 2e-3
referencia = rk4(rlc(20, entrada), 0.0, (0.0, 0.5), 0.25e-6, 8000)[-1][1][1]
libre_05 = libre(0.1, W0, 0.5, 0.0, T_FIN)              # v(0) = 0,5 V y v′(0) = i(0)/C = 0
errores = []
for dt in (4e-6, 2e-6, 1e-6):
    y, productos = duhamel(lambda t: h_rlc(0.1, t), entrada, dt, round(T_FIN / dt))
    errores.append(abs(libre_05 + y[-1] - referencia))
    print(dt, f"{errores[-1]:.2e}", productos)
print(round(referencia, 5), [round(a / b, 2) for a, b in zip(errores, errores[1:])])  # => -0.76505 [4.0, 4.0]
```

```text
4e-06 6.86e-05 125751
2e-06 1.71e-05 501501
1e-06 4.29e-06 2003001
```

La respuesta libre más la integral de Duhamel dan la misma tensión que la ecuación integrada, −0,76505 V a los 2 ms, con un error que se divide por cuatro al dividir el paso por dos: **orden 2**, el de la regla del trapecio (capítulo 13 de *Cálculo*). Pero fíjate en la última columna.

## Convolucionar frente a integrar: el coste

La convolución directa calcula cada y_n con n + 1 productos, así que N muestras cuestan unos N²/2 productos: con N = 2000, dos millones. **Dividir el paso por dos multiplica el coste por cuatro.** Integrar la ecuación con RK4 cuesta 4 evaluaciones de f por paso, cada una con un puñado de operaciones: el coste crece como N. Con N = 2000, 8000 evaluaciones. Y una recursión exacta, la discretización con A_d = e^(A·Δt) del capítulo 23 de *Álgebra lineal*, cuesta 4 productos por paso para un sistema de dos estados.

| Método | Coste para N muestras | Para N = 2000 |
|---|---|---|
| Convolución directa | N²/2 productos | 2.003.001 productos |
| RK4 sobre la ecuación | 4N evaluaciones de f | 8000 evaluaciones (unas 40.000 operaciones) |
| Recursión exacta (A_d) | n²·N productos (n estados) | 8000 productos |
| Convolución con FFT | del orden de N·log N | unas decenas de miles de operaciones |

La última fila es la convolución rápida: por el teorema de la convolución, el producto de las transformadas de Fourier discretas de h y x, con la FFT del capítulo 6 de *Señales y control*, cuesta del orden de N·log₂ N operaciones en lugar de N². Es como se aplican en la práctica las convoluciones largas.

¿Entonces para qué convolucionar, si integrar la ecuación es mucho más barato? Porque muchas veces **no hay ecuación**:

- La respuesta al impulso se ha **medido**: la de una sala de conciertos, la de un altavoz, la de un canal de comunicaciones. Son miles de muestras de una h que no viene de ninguna ecuación de orden bajo (una sala tiene millones de modos), y la convolución (rápida) es la única forma de simularla. Es lo que hace la reverberación por convolución de un programa de audio.
- El sistema es lineal pero de **orden enorme** o con un retardo (capítulo 8): una línea de transmisión, el calor en una pieza (la parte V). Una h calculada o medida una vez sustituye a la ecuación.
- Se quiere **entender**: la convolución dice qué parte del pasado pesa cuánto en el presente. Es la «memoria» del sistema.

## La función de Green: cuando el sistema cambia con el tiempo

La convolución usa h(t − τ): la respuesta a un golpe en τ es la misma que a un golpe en 0, desplazada. Es la **invariancia en el tiempo**, y depende de que los coeficientes sean constantes. Un sistema lineal cuyos coeficientes cambian con el tiempo (un circuito con una resistencia que se calienta, un condensador variable, una carga que cambia) sigue siendo lineal y sigue cumpliendo la superposición, pero la respuesta a un golpe depende de **cuándo** se da. Se escribe G(t, τ), la respuesta en t a un impulso en τ, y se llama **función de Green**:

```text
y(t) = ∫₀ᵗ G(t, τ)·x(τ) dτ
```

Con coeficientes constantes, G(t, τ) = h(t − τ) y se vuelve a la convolución. Un ejemplo que se calcula a mano: y′ = −a(t)·y + x(t) con a(t) = 1 + 0,5·sin t, un RC cuya constante de tiempo oscila entre 2/3 y 2. Un impulso en τ deja y(τ⁺) = 1, y después y decae resolviendo la homogénea con el factor integrante del capítulo 3:

```text
G(t, τ) = exp(−∫_τ^t a(s) ds) = exp(−(t − τ) + 0,5·(cos t − cos τ))        para t ≥ τ
```

```python
def a_var(t):
    return 1 + 0.5 * math.sin(t)


def green(t, tau):
    return math.exp(-((t - tau) - 0.5 * (math.cos(t) - math.cos(tau)))) if t >= tau else 0.0


print(round(green(1, 0), 4), round(green(3, 2), 4), round(green(5, 4), 4))  # => 0.2923 0.2761 0.5878

escalonada = lambda t: 1.0 if t < 2 else 0.5
tramo1 = rk4(lambda t, y: (-a_var(t) * y[0] + 1.0,), 0.0, (0.0,), 1e-3, 2000)
tramo2 = rk4(lambda t, y: (-a_var(t) * y[0] + 0.5,), 2.0, tramo1[-1][1], 1e-3, 3000)
n = 5000
dt = 5.0 / n
integral = dt * (sum(green(5.0, k * dt) * escalonada(k * dt) for k in range(n + 1))
                 - (green(5.0, 0.0) * escalonada(0.0) + green(5.0, 5.0) * escalonada(5.0)) / 2)
print(round(tramo2[-1][1][0], 5), round(integral, 5))  # => 0.71834 0.71832
```

Un segundo después del golpe queda 0,29 si el golpe fue en τ = 0, 0,28 si fue en τ = 2 y 0,59 si fue en τ = 4, cuando a(t) pasa por su mínimo: el mismo golpe, tres respuestas. Aun así, la superposición con G da la salida correcta para una entrada que cambia de 1 a 0,5 en t = 2 (la diferencia en la quinta cifra es la regla del trapecio cruzando el salto de la entrada). Lo que ya no se puede hacer es medir la respuesta una vez y desplazarla, ni usar Laplace (capítulo 8) ni la FFT.

![Gráfica de la función de Green G de t y tau, de 0 a 1, frente a t, de 0 a 8, para el sistema y prima igual a menos 1 más 0,5 por seno de t por y más x. Tres curvas continuas empiezan en 1 en el instante del impulso y decaen: en azul, el impulso en tau igual a 0, que cae a 0,29 en t igual a 1; en negro, el impulso en tau igual a 2, que cae deprisa al principio y luego más despacio; en amarillo, el impulso en tau igual a 4, que cae más despacio que las otras. En gris discontinuo, la curva azul desplazada a tau igual a 2 y a tau igual a 4: no coincide con la negra ni con la amarilla, porque el sistema cambia con el tiempo.](figures/09-ode-green-varying.svg "En un sistema que cambia con el tiempo, la respuesta a un golpe depende de cuándo se da: G(t, τ) no es h(t − τ)")

La función de Green tiene una segunda vida en los problemas de contorno (capítulo 23), donde las condiciones no están todas en t = 0 sino repartidas entre los dos extremos de una barra o una viga: allí G(x, ξ) es la deformación en x de una carga puntual en ξ, y la solución para cualquier carga es, otra vez, la integral de G por la carga.

## Con el ordenador: identificar h sin dar un golpe

Para un sistema desconocido, h es la descripción completa, pero medirla dando un impulso tiene los problemas del capítulo 3 de *Señales y control*: un impulso de verdad necesita amplitudes enormes, y un pulso de amplitud razonable mete muy poca energía, así que la medida se hunde en el ruido. El escalón mete más energía, pero obliga a derivar, que amplifica el ruido. La solución de los equipos de medida (de acústica de salas, de comunicaciones, de control) es excitar con una señal que parece **ruido** y recuperar h correlacionando.

La idea: si la entrada x es blanca (cada muestra independiente de las demás, de media cero y valor cuadrático medio 1), la salida es y_n = Σ_k g_k·x_(n−k), con g_k = h_k·Δt, y al multiplicar por x_(n−j) y promediar, todos los términos con k ≠ j se cancelan en media y queda g_j. La correlación entre entrada y salida **es** la respuesta al impulso. (Por qué se cancelan en media y con qué error lo verás con detalle en *Probabilidad y procesos aleatorios*.) Con una entrada aleatoria de verdad, se cancelan solo en media, y el error baja como 1/√N, despacio. Con una **secuencia de longitud máxima** (MLS) se cancelan exactamente.

Una MLS sale de un registro de desplazamiento de m bits que realimenta el XOR de dos de ellos: con las tomas adecuadas, recorre los 2^m − 1 estados no nulos antes de repetirse, y la secuencia de ±1 que produce tiene una autocorrelación circular casi perfecta: 2^m − 1 en el desplazamiento 0 y **−1 en todos los demás**. Con 10 bits y las tomas 10 y 7, 1023 muestras. El programa comprueba las dos propiedades en lugar de fiarse de una tabla:

```python
def mls(bits=10, tomas=(10, 7)):
    """Secuencia de ±1 de un registro de desplazamiento con realimentación XOR."""
    estado = [1] * bits
    salida = []
    for _ in range(2 ** bits - 1):
        salida.append(1.0 if estado[-1] else -1.0)
        estado = [estado[tomas[0] - 1] ^ estado[tomas[1] - 1]] + estado[:-1]
    return salida, estado == [1] * bits


x, vuelve = mls()
P = len(x)
autocorrelacion = [sum(x[n] * x[(n - k) % P] for n in range(P)) for k in range(5)]
print(P, vuelve, sum(x), autocorrelacion)  # => 1023 True 1.0 [1023.0, -1.0, -1.0, -1.0, -1.0]
```

El registro vuelve a su estado inicial justo al cabo de 1023 pasos (la secuencia es de longitud máxima) y la autocorrelación es la prometida. Con ella, la correlación circular de una salida periódica es c_k = Σ_j g_j·R_(k−j) = (P + 1)·g_k − Σ_j g_j, y sumando todas las c_k se obtiene Σ g_j (porque la suma de R es 1). Despejando, **g_k = (c_k + Σ c)/(P + 1)**, exacto.

La medida sintética: el RLC de 20 Ω excitado con la MLS de ±1 V, una muestra cada 10 µs (cada periodo de la MLS dura 10,23 ms, tiempo de sobra para que h se apague: e^(−10,23) ≈ 0,004 %), la salida medida con ruido gaussiano de 50 mV. Se deja pasar un periodo para que el transitorio del arranque desaparezca y se promedian M periodos. Cada muestra se integra con dos pasos de RK4 con la entrada constante, como la da un convertidor digital-analógico que mantiene cada valor:

```python
DT = 10e-6


def medir(periodos, gen, ruido=0.05):
    """Salida media por periodo de la MLS, descartando el primero."""
    estado, y = (0.0, 0.0), []
    for n in range((periodos + 1) * P):
        estado = rk4(rlc(20, lambda t, u=x[n % P]: u), 0.0, estado, DT / 2, 2)[-1][1]
        y.append(estado[1] + gen.gauss(0, ruido))
    return [sum(y[(m + 1) * P + n] for m in range(periodos)) / periodos for n in range(P)]


def identifica(y):
    c = [sum(y[n] * x[(n - k) % P] for n in range(P)) for k in range(P)]
    return [(ck + sum(c)) / (P + 1) / DT for ck in c]


verdad = [(escalon(0.1, (k + 1) * DT) - escalon(0.1, k * DT)) / DT for k in range(200)]
gen = random.Random(2026)
for periodos in (1, 4, 16):
    estimada = identifica(medir(periodos, gen))
    error = math.sqrt(sum((e - v) ** 2 for e, v in zip(estimada, verdad)) / 200) / max(verdad)
    print(periodos, round(100 * error, 2), round(sum(estimada[:32]) * DT, 3), round(escalon(0.1, 32 * DT), 3))
```

```text
1 3.44 1.805 1.729
4 0.97 1.723 1.729
16 0.51 1.721 1.729
```

La «verdad» no es h exactamente: con una entrada que se mantiene constante durante cada muestra, lo que se identifica es la respuesta a un pulso de anchura Δt dividida por Δt, (s((k + 1)Δt) − s(kΔt))/Δt, que con Δt = 10 µs difiere de h en menos del 0,02 %. Con un solo periodo, el error cuadrático medio de los primeros 2 ms es un 3,4 % del pico de h; con 4 periodos, un 1 %; con 16, un 0,5 %. El ruido de medida se promedia como 1/√M (la estadística predice 3,4 → 1,7 → 0,9; las cifras exactas dependen de la semilla), y **no queda ningún error propio del método**: sin ruido, la estimación coincide con la verdad en cuatro o cinco cifras (ejercicio 3).

![Gráfica de la respuesta al impulso del RLC de 20 ohmios dividida entre omega cero, de menos 0,8 a 1, frente al tiempo de 0 a 2 milisegundos. En negro, la verdadera: una oscilación amortiguada que sube a 0,86, baja a menos 0,62, sube a 0,46 y sigue decreciendo. En amarillo, la estimada con un solo periodo de la secuencia: sigue a la negra con pequeños dientes de sierra de ruido. En puntos azules, una muestra de cada cuatro de la estimada con 16 periodos, que caen prácticamente sobre la curva negra.](figures/09-ode-identified-impulse.svg "La respuesta al impulso identificada con una MLS: el ruido de medida se promedia con los periodos")

La tercera columna es una prueba de uso: la suma de las 32 primeras muestras por Δt es la respuesta al escalón a los 320 µs **predicha** con la h identificada (la respuesta al escalón es la integral de h). Con 16 periodos, 1,721 frente a 1,729: un error del 0,5 %. Con uno, 1,805: un 4 %, porque la suma acumula el ruido de las 32 muestras; los errores de cada muestra son independientes y su suma crece como √32, mientras que la señal no crece. Es el aviso del capítulo 3 de *Señales y control* sobre derivar una medida, en la dirección contraria: integrar una h medida es más benigno que derivar un escalón medido, pero no gratis. Para predecir con una h ruidosa, lo habitual es ajustarle un modelo (ejercicio 2).

## Resumen

- La **respuesta al impulso** de una ecuación de segundo orden es la respuesta libre con y(0) = 0 e y′(0) = ω0² (capítulo 8); es la derivada de la respuesta al escalón, su área es la ganancia en continua y vale 0 en t = 0.
- **Duhamel**: y(t) = ∫₀ᵗ h(t − τ)·x(τ) dτ resuelve la ecuación con todo en reposo; se demuestra derivando con la regla de Leibniz y usando h(0) = 0 y h′(0) = ω0². Con condiciones iniciales, se suma la respuesta libre.
- La convolución directa por el trapecio es de orden 2, pero cuesta N²/2 productos frente a los 4N pasos de RK4 o la recursión exacta, o N·log N con la FFT. Se usa cuando la h se ha medido o no hay ecuación de orden bajo.
- Si los coeficientes cambian con el tiempo, la superposición sigue valiendo con la **función de Green** G(t, τ), que ya no es h(t − τ): la respuesta a un golpe depende de cuándo se da.
- Con una entrada blanca, la correlación entre entrada y salida es la respuesta al impulso. Una **MLS** hace que la cancelación sea exacta; el ruido de medida se promedia como 1/√M con los periodos.
- Una h medida tiene ruido muestra a muestra: integrarla para predecir el escalón acumula ese ruido; ajustarle un modelo lo filtra.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Usa la integral de Duhamel para calcular la respuesta del RLC de 20 Ω a una entrada x(t) = cos(ω0·t) encendida en t = 0, y comprueba que a la larga coincide con el régimen permanente del capítulo 7.</summary>

El régimen permanente del capítulo 7 en resonancia es |H(jω0)|·cos(ω0·t + φ) con |H| = Q = 5 y φ = −90°: 5·sin(ω0·t). La integral de Duhamel parte del reposo y por tanto incluye el transitorio, que se apaga como e^(−1000·t). A los 8 ms, cuando e^(−8) ≈ 3·10⁻⁴, deberían coincidir en tres cifras:

```python
coseno = lambda t: math.cos(W0 * t)
y, _ = duhamel(lambda t: h_rlc(0.1, t), coseno, 1e-6, 8000)
print(round(y[-1], 3), round(5 * math.sin(W0 * 8e-3), 3))  # => -4.968 -4.969
```

La integral no sabe nada de fasores ni de régimen permanente: suma la respuesta a cada trozo de la entrada. Que el resultado acabe siendo una senoide de amplitud Q es la sección de las senoides del capítulo 3 de *Señales y control*, vista desde la ecuación. La diferencia de una milésima es el transitorio que queda más el error del trapecio.
</details>

<details class="ej" markdown="1">
<summary>2. En lugar de usar la h identificada tal cual, ajústale un modelo: estima σ y ωd con los picos de la h estimada con 16 periodos y compáralos con los verdaderos.</summary>

La h de un segundo orden subamortiguado es (ω0²/ωd)·e^(−σt)·sin(ωd·t): sus picos positivos están separados un periodo 2π/ωd y su altura cae como e^(−σt). Es el método del capítulo 6, aplicado a la h en lugar de a la respuesta a un golpe. Con los picos positivos de los primeros 2 ms:

```python
h16 = identifica(medir(16, random.Random(7)))
picos = [k for k in range(1, 199) if h16[k] > 0 and h16[k] == max(h16[max(k - 10, 0):k + 11])]
tiempos = [k * DT for k in picos]
periodo = (tiempos[-1] - tiempos[0]) / (len(tiempos) - 1)
sigma_est = math.log(h16[picos[0]] / h16[picos[-1]]) / (tiempos[-1] - tiempos[0])
print(len(picos), round(2 * math.pi / periodo), round(sigma_est), round(W0 * math.sqrt(0.99)), round(0.1 * W0))
```

```text
3 10053 997 9950 1000
```

Con los tres picos de los primeros 2 ms, ωd sale 10.053 rad/s (verdadera, 9950: un 1 % de error, porque cada pico solo se sitúa en la muestra más cercana, ±5 µs sobre un periodo de 631 µs) y σ, 997 s⁻¹ (verdadera, 1000): con dos números se tiene un modelo sin ruido, y con él se predice cualquier respuesta, incluido el escalón que la suma cruda estropeaba. Es la forma habitual de trabajar: la h medida sirve para elegir y ajustar un modelo, no para usarla directamente (salvo que sea muy larga y sin modelo posible, como la de una sala).
</details>

<details class="ej" markdown="1">
<summary>3. Repite la identificación sin ruido. ¿Coincide exactamente con la verdad? ¿Qué pasaría si la MLS fuera más corta que la respuesta al impulso, por ejemplo de 5 bits (31 muestras, 0,31 ms)?</summary>

Sin ruido, la estimación coincide con la respuesta al pulso con un error de 4·10⁻⁵ del pico: lo que queda es el error de RK4 con dos pasos por muestra y la cola de h más allá de un periodo (e^(−10,23) ≈ 4·10⁻⁵ de su valor inicial), que se «enrolla» sobre el principio porque la correlación es circular.

```python
limpia = identifica(medir(1, random.Random(1), ruido=0.0))
print(round(max(abs(e - v) for e, v in zip(limpia, verdad)) / max(verdad), 5))  # => 4e-05
```

Con una MLS de 31 muestras, la respuesta no se ha apagado al terminar el periodo (a los 0,31 ms, h aún vale e^(−0,31) ≈ 73 % de su envolvente), y la correlación circular suma h(t) + h(t + 0,31 ms) + h(t + 0,62 ms) + …: es el **solapamiento temporal**, el equivalente en el tiempo del *aliasing* del capítulo 12 de *Señales y control*. La regla es que el periodo de la MLS sea varias veces más largo que el tiempo que tarda h en apagarse. Por eso las salas de conciertos, con reverberaciones de dos segundos, se miden con secuencias de 2¹⁶ − 1 muestras o más.
</details>
