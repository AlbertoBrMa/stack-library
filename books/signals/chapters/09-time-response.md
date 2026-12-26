# Respuesta temporal

Cuando alguien pide «que el motor llegue a la velocidad nueva en menos de 50 ms sin pasarse más de un 5 %», está hablando el idioma de este capítulo. Las especificaciones de un sistema de control casi nunca se dan en polos y ceros, sino en lo que se ve en el osciloscopio cuando la consigna cambia de golpe: cuánto tarda en subir, cuánto se pasa, cuándo deja de moverse. El escalón es la prueba universal, porque es fácil de generar, contiene todas las frecuencias y enseña de un vistazo si un sistema es lento, rápido, nervioso o perezoso.

En este capítulo traducirás en las dos direcciones entre esos números (**tiempo de subida**, **sobreoscilación**, **tiempo de establecimiento**, **error en régimen**) y la posición de los polos del capítulo 8. Lo harás primero con los sistemas de primer y segundo orden, que tienen fórmulas cerradas; después verás cuándo un sistema más complicado se puede tratar como uno de ellos (los **polos dominantes**), y cómo simular cualquier cosa paso a paso sin que el integrador numérico te engañe. Los ejemplos son el motor de referencia, que es casi de primer orden, y el Sallen-Key, que es un segundo orden de libro.

## Lo que se mide en un escalón

Ante un escalón de la entrada, la salida de un sistema estable va de su valor inicial a su valor final, y en el camino se describe con unos pocos números:

![Gráfica de una respuesta típica a un escalón unidad, con el tiempo en horizontal y la salida en vertical. La curva sube desde 0, cruza 0,1 y 0,9 (el intervalo entre esos dos cruces es el tiempo de subida), llega a un máximo de 1,16 en el tiempo de pico (la diferencia con 1 es la sobreoscilación, un 16 %), oscila con amplitud decreciente y entra definitivamente en una banda de ±2 % alrededor de 1, dibujada como dos líneas discontinuas en 0,98 y 1,02, en el tiempo de establecimiento.](figures/09-step-specs.svg "Los números de un escalón: subida, pico, sobreoscilación y establecimiento")

- **Tiempo de subida** (*rise time*), tr: lo que tarda en ir del 10 % al 90 % del salto. Mide la rapidez.
- **Sobreoscilación** (*overshoot*), Mp: cuánto se pasa el máximo por encima del valor final, en porcentaje del salto. Mide lo nervioso que es.
- **Tiempo de pico**, tp: cuándo llega a ese máximo.
- **Tiempo de establecimiento** (*settling time*), ts: a partir de cuándo se queda para siempre dentro de una banda alrededor del valor final, normalmente del ±2 % (a veces del 5 % o del 1 %; hay que decir cuál).
- **Error en régimen**: la diferencia entre el valor final y el que se pedía. En una planta sola no tiene sentido (no se le pide nada); en un lazo de control es lo primero que se mira.

Todos se miden sobre el salto, no sobre valores absolutos: si la salida va de 3,92 a 4,87 V, como el buck del capítulo 18 de *Electrónica de potencia*, el 10 % es 3,92 + 0,1·0,95 V. Un programa que los calcule a partir de una lista de muestras (t, y) se escribe en un momento y servirá para todo el capítulo:

```python
import cmath
import math

def especificaciones(t, y, banda=0.02):
    """tr (10-90 %), Mp (%), tp y ts (banda dada) de una respuesta al escalón muestreada."""
    y0, yf = y[0], y[-1]
    salto = yf - y0
    norm = [(v - y0) / salto for v in y]
    t10 = next(ti for ti, v in zip(t, norm) if v >= 0.1)
    t90 = next(ti for ti, v in zip(t, norm) if v >= 0.9)
    k_pico = max(range(len(norm)), key=lambda k: norm[k])
    mp = max(0.0, norm[k_pico] - 1) * 100
    fuera = [ti for ti, v in zip(t, norm) if abs(v - 1) > banda]
    ts = fuera[-1] if fuera else t[0]
    return t90 - t10, mp, t[k_pico], ts
```

La función recorre las muestras: el primer instante que pasa del 10 % y del 90 %, el máximo y el último instante que está fuera de la banda. Con un muestreo fino da los mismos números que los cursores del osciloscopio.

## Primer orden: todo lo decide τ

El sistema más sencillo tiene un solo polo, en −1/τ: H(s) = K/(τs + 1). Su respuesta a un escalón unidad es K·(1 − e^(−t/τ)), la del RC del capítulo 14 de *Circuitos*, y todas sus especificaciones son múltiplos de τ:

- Al 63,2 % en t = τ (1 − 1/e). Es la forma de **medir τ** en un escalón.
- Subida del 10 al 90 %: τ·ln 9 ≈ **2,2·τ**.
- Establecimiento al 2 %: τ·ln 50 ≈ **3,9·τ** (al 5 %, 3τ; al 1 %, 4,6τ).
- Nunca se pasa: Mp = 0.

```python
def primer_orden(tau, t):
    return 1 - math.exp(-t / tau)

tau = 1e-3
t = [k * 1e-6 for k in range(20001)]
y = [primer_orden(tau, ti) for ti in t]
tr, mp, tp, ts = especificaciones(t, y)
print(round(tr / tau, 3), mp, round(ts / tau, 3))  # => 2.197 0.0 3.912
print(round(math.log(9), 3), round(math.log(50), 3))  # => 2.197 3.912
```

Hay otra lectura útil de τ: la tangente a la curva en t = 0 corta el valor final justo en t = τ. Y una consecuencia que no es obvia: un primer orden no tiene un «tiempo de respuesta» intrínseco más allá de τ; si un sistema necesita llegar al 99 % en 10 ms, su τ no puede pasar de 2,2 ms. Mover el polo hacia la izquierda es la única forma de acelerarlo.

## Segundo orden: ωn y ζ

Con una pareja de polos complejos, la forma normalizada del capítulo 8 es:

```text
           ωn²
H(s) = ───────────────────
       s² + 2ζωn·s + ωn²
```

con polos en −ζωn ± jωn·√(1 − ζ²) cuando ζ < 1. La respuesta al escalón unidad sale con las fracciones simples del capítulo 7; agrupando la pareja de exponenciales complejas:

```text
y(t) = 1 − e^(−ζωn·t) · sen(ωd·t + φ) / √(1 − ζ²),    ωd = ωn·√(1 − ζ²),   φ = arccos ζ
```

Una oscilación de pulsación ωd (la parte imaginaria de los polos) dentro de una envolvente que decae como e^(−ζωn·t) (la parte real). De ella salen fórmulas cerradas para casi todo:

- **Tiempo de pico**: el primer máximo, donde la derivada se anula, en **tp = π/ωd**: medio periodo de la oscilación amortiguada.
- **Sobreoscilación**: el valor en ese pico, **Mp = e^(−πζ/√(1 − ζ²))**. Solo depende de ζ: es la fórmula que el capítulo 18 de *Electrónica analógica* usó para relacionar margen de fase y sobreoscilación.
- **Establecimiento al 2 %**: la envolvente baja del 2 % cuando e^(−ζωn·t)/√(1 − ζ²) = 0,02; la aproximación de siempre es **ts ≈ 4/(ζωn)**, que es 4 dividido por la parte real del polo. Es una cota de la envolvente, no del valor exacto: la salida puede entrar en la banda antes.
- **Subida**: no tiene fórmula cerrada sencilla; para ζ entre 0,3 y 0,8, tr·ωn ≈ 1,8 es una aproximación razonable.

Las fórmulas, contra la simulación numérica de la misma respuesta:

```python
def segundo_orden(zeta, wn, t):
    wd = wn * math.sqrt(1 - zeta**2)
    fi = math.acos(zeta)
    return 1 - math.exp(-zeta * wn * t) * math.sin(wd * t + fi) / math.sqrt(1 - zeta**2)

def formulas(zeta, wn):
    wd = wn * math.sqrt(1 - zeta**2)
    return math.pi / wd, 100 * math.exp(-math.pi * zeta / math.sqrt(1 - zeta**2)), 4 / (zeta * wn)

wn = 1.0
t = [k * 0.001 for k in range(60001)]
for zeta in (0.2, 0.4, 0.7071, 0.9):
    y = [segundo_orden(zeta, wn, ti) for ti in t]
    tr, mp, tp, ts = especificaciones(t, y)
    tp_f, mp_f, ts_f = formulas(zeta, wn)
    print(zeta, round(tr, 2), round(mp, 1), round(mp_f, 1), round(tp, 2), round(tp_f, 2), round(ts, 1), round(ts_f, 1))
```

```text
0.2 1.2 52.7 52.7 3.21 3.21 19.6 20.0
0.4 1.46 25.4 25.4 3.43 3.43 8.4 10.0
0.7071 2.15 4.3 4.3 4.44 4.44 6.0 5.7
0.9 2.88 0.2 0.2 7.21 7.21 4.7 4.4
```

Las columnas son ζ, la subida medida, la sobreoscilación medida y por fórmula, el pico medido y por fórmula y el establecimiento medido y aproximado, con ωn = 1 rad/s (para otro ωn, los tiempos se dividen por él). La sobreoscilación y el pico coinciden exactamente; el establecimiento aproximado acierta en un 20 % (con ζ bajo es pesimista, porque la salida entra en la banda antes que la envolvente), y con ζ alto la regla 4/(ζωn) se queda algo corta, porque la envolvente deja de ser lo que manda. Con ζ = 0,707 (Butterworth, Q = 0,707), un 4,3 % de sobreoscilación: el valor que ya conocías del capítulo 18 de *Analógica*.

![Gráfica de la respuesta a un escalón unidad de un segundo orden con ωn = 1 rad/s para cinco valores de ζ, con el tiempo de 0 a 15 s. Con ζ = 0,1, la curva sube hasta 1,73 y oscila mucho tiempo. Con ζ = 0,3, sube hasta 1,37 y oscila unas pocas veces. Con ζ = 0,5, se pasa hasta 1,16. Con ζ = 0,707, apenas se pasa, un 4 %. Con ζ = 1, el amortiguamiento crítico, llega a 1 sin pasarse, y es la más lenta de las cinco en llegar al 90 %, aunque se asienta antes que las muy oscilantes.](figures/09-second-order-steps.svg "Un segundo orden con distintos amortiguamientos: menos ζ, más rápido y más nervioso")

La familia de curvas enseña el compromiso de siempre: menos amortiguamiento sube antes, pero se pasa más y tarda más en asentarse. Entre 0,5 y 0,8 está casi todo lo que se diseña: un 16 % de sobreoscilación con ζ = 0,5 es aceptable en un lazo de velocidad, e inaceptable en uno de posición que choca contra un tope.

## Las especificaciones como regiones del plano s

Las fórmulas se pueden leer al revés: cada especificación es una región del plano s donde tienen que estar los polos.

- **Sobreoscilación máxima** → ζ mínimo → los polos dentro de un **cono** alrededor del eje real negativo, de semiángulo arccos ζ. Para Mp ≤ 5 %, ζ ≥ 0,69 y el ángulo no pasa de 46°.
- **Establecimiento máximo** → parte real mínima → los polos a la izquierda de la recta vertical σ = −4/ts.
- **Tiempo de pico máximo** → parte imaginaria mínima: por encima de la recta horizontal ωd = π/tp.

![Plano s con la parte real de −12 a 2 y la imaginaria de −8 a 8. Dos rectas que salen del origen hacia la izquierda, con un ángulo de 46 grados respecto al eje real negativo, marcan el límite de ζ = 0,69, es decir, un 5 % de sobreoscilación. Una recta vertical en σ = −4 marca un establecimiento de 1 s al 2 %. La región que cumple las dos especificaciones, a la izquierda de la vertical y dentro del cono, está sombreada. Dos parejas de polos de ejemplo: una en −5 ± 4j, dentro de la región, y otra en −2 ± 6j, fuera por las dos razones.](figures/09-spec-region.svg "Una sobreoscilación máxima es un cono; un establecimiento máximo, un semiplano")

Esta es la forma de pensar del diseño por **lugar de las raíces** (capítulo 21): se dibuja la región permitida y se busca la ganancia del controlador que lleva los polos dentro. Con el lazo proporcional del motor del capítulo 8, la parte real de los polos complejos se quedaba fija en −926 rad/s, así que el establecimiento no podía bajar de unos 4/926 s = 4,3 ms por mucho que se subiera Kp; lo único que cambiaba con Kp era el ángulo, es decir, la sobreoscilación.

Una cuenta de traducción, en las dos direcciones:

```python
def zeta_de_mp(mp_pct):
    """El ζ que da una sobreoscilación dada: la fórmula de Mp despejada."""
    a = math.log(mp_pct / 100)
    return -a / math.sqrt(math.pi**2 + a**2)

z = zeta_de_mp(5)
print(round(z, 4), round(math.degrees(math.acos(z)), 1))  # => 0.6901 46.4
print(round(formulas(z, 1)[1], 3))  # => 5.0
```

## Polos dominantes

Casi ningún sistema real es exactamente de primer o de segundo orden, pero muchos se comportan como si lo fueran. Si un polo (o una pareja) está mucho más cerca del eje imaginario que los demás, su modo es el que tarda en apagarse, y los otros desaparecen enseguida: es el **polo dominante**. La regla práctica: si los demás polos están al menos cinco veces más a la izquierda, el sistema se puede aproximar por el dominante, ajustando la ganancia para que la de continua no cambie.

El motor de referencia es el ejemplo perfecto. Sus polos, en −72,3 y −1779 rad/s, están separados por un factor de 25: la respuesta de la velocidad a un escalón de tensión es casi la de un primer orden de τ = 1/72,3 = 13,8 ms. Las dos versiones, para un escalón de 6 a 9 V (el motor ya girando, así que la fricción seca solo desplaza el punto de partida):

```python
P1, P2 = -72.2596, -1779.0428              # polos del motor (capítulo 8)
G0 = 45.294                                # rad/s por voltio

def motor_dos_polos(t):
    return 1 + (P2 * math.exp(P1 * t) - P1 * math.exp(P2 * t)) / (P1 - P2)

def motor_un_polo(t):
    return 1 - math.exp(P1 * t)

def cruce(nivel, f, t_max=1.0):
    lo, hi = 0.0, t_max
    for _ in range(60):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if f(m) < nivel else (lo, m)
    return lo

print(round(3 * G0, 1))  # => 135.9
for f in (motor_dos_polos, motor_un_polo):
    print([round(cruce(n, f) * 1e3, 2) for n in (0.1, 0.632, 0.9, 0.98)])
```

```text
[2.01, 14.41, 32.44, 54.71]
[1.46, 13.83, 31.87, 54.14]
```

El salto de velocidad es de 135,9 rad/s. Las dos aproximaciones difieren en medio milisegundo en todos los puntos: el polo rápido solo **retrasa** el arranque (la corriente tiene que subir antes de que haya par), y ese retraso es casi exactamente 1/1779 s = 0,56 ms. Por eso la identificación de plantas del capítulo 19 modela muchos sistemas como «primer orden con retardo»: el polo dominante da la forma, y los polos rápidos que se desprecian se resumen en un pequeño retardo.

La simulación del mismo escalón con el subcircuito del motor del capítulo 9 de *Potencia*, que incluye la fricción seca con su tanh y no sabe nada de polos:

```spice
* archivo: motor.inc
* Motor de continua de referencia (Pittman GM8224S026): bornes a y b, velocidad en w (1 V = 1 rad/s).
.subckt MOTOR a b w params: tl=0
R1 a x 4.33
L1 x y 2.34m
Vi y z 0
Be z b V=0.0218*v(w)
Bt 0 w I=0.0218*i(Vi) - (2.5m + {tl})*tanh(v(w)/2) - 1.4u*v(w)
Cj w 0 1.6u
.ends MOTOR
```

```spice
Motor de referencia: escalon de 6 a 9 V con el motor girando
.include motor.inc
V1 a 0 PWL(0 6 10m 6 10.001m 9)
X1 a 0 w MOTOR
.control
tran 10u 200m
meas tran w0 find v(w) at=9m
meas tran wf find v(w) at=199m
let salto = wf - w0
let w63 = w0 + 0.632*salto
let w98 = w0 + 0.98*salto
meas tran t63 when v(w)=w63
meas tran t98 when v(w)=w98
let d63 = t63 - 10.001m
let d98 = t98 - 10.001m
print w0  $ => 249,3
print salto  $ => 135,9
print d63  $ => 14,41 ms
print d98  $ => 54,71 ms
.endc
.end
```

El simulador da los números del modelo de dos polos con cuatro cifras: 14,41 ms al 63,2 % y 54,71 ms al 98 %. En la mesa, con la reductora y su rozamiento, el motor será algo distinto; el proyecto del capítulo 11 lo mide en frecuencia.

Un polo que no es dominante también puede pesar si su residuo es grande, y un **cero** cerca del polo dominante cambia la respuesta aunque los polos no se muevan: el cero en el semiplano izquierdo del capítulo 8 aceleraba la subida y podía provocar sobreoscilación en un sistema de polos reales. La regla de los polos dominantes es una herramienta para pensar deprisa, no una ley: cuando hay ceros cerca, se calcula la respuesta entera.

## Simular paso a paso sin que el integrador mienta

Para lo que no tiene fórmula (un sistema de orden alto, una saturación, el lazo del capítulo 23), la respuesta se calcula integrando las ecuaciones paso a paso. Las del motor, escritas como derivadas de su estado (corriente y velocidad):

```text
di/dt = (V − R·i − k·ω) / L
dω/dt = (k·i − B·ω) / J
```

El método más sencillo, el de **Euler**, avanza cada variable su derivada por el paso: x(t + h) = x(t) + h·x′(t). Es exacto cuando h tiende a cero, pero con un paso finito tiene una trampa: para un modo e^(pt), cada paso multiplica por (1 + p·h) en lugar de por e^(ph), y si |1 + p·h| > 1 el modo **crece** aunque el sistema real sea estable. Con el polo rápido del motor, en −1779, eso pasa en cuanto h > 2/1779 = 1,12 ms. El polo lento, el que interesa, permitiría pasos de 27 ms; el rápido, que apenas pesa en la respuesta, obliga a pasos treinta veces más cortos. Un sistema con constantes de tiempo muy dispares se llama **rígido** (*stiff*), y el motor lo es.

```python
R_M, L_M, K, J, B = 4.33, 2.34e-3, 0.0218, 1.6e-6, 1.4e-6

def derivadas(estado, v):
    i, w = estado
    return [(v - R_M * i - K * w) / L_M, (K * i - B * w) / J]

def euler(h, t_fin, v=3.0):
    x = [0.0, 0.0]
    for _ in range(round(t_fin / h)):
        d = derivadas(x, v)
        x = [xi + h * di for xi, di in zip(x, d)]
    return x[1]

def rk4(h, t_fin, v=3.0):
    """Runge-Kutta de orden 4: cuatro evaluaciones de la derivada por paso."""
    x = [0.0, 0.0]
    for _ in range(round(t_fin / h)):
        k1 = derivadas(x, v)
        k2 = derivadas([a + h / 2 * b for a, b in zip(x, k1)], v)
        k3 = derivadas([a + h / 2 * b for a, b in zip(x, k2)], v)
        k4 = derivadas([a + h * b for a, b in zip(x, k3)], v)
        x = [a + h / 6 * (p + 2 * q + 2 * r + s) for a, p, q, r, s in zip(x, k1, k2, k3, k4)]
    return x[1]

exacta = 3 * G0 * motor_dos_polos(0.03)
print(round(exacta, 2))  # => 119.67
print(round(euler(0.1e-3, 0.03), 2), round(euler(1e-3, 0.03), 2))  # => 119.8 120.96
print(f"{euler(1.2e-3, 0.03):.3g}", f"{euler(1.2e-3, 0.3):.3g}")  # => -14.7 3.12e+14
print(round(rk4(1e-3, 0.03), 2))  # => 119.67
```

Un escalón de 3 V desde parado (sin fricción seca, para comparar con la fórmula): a los 30 ms, la velocidad exacta es 119,67 rad/s. Euler con 0,1 ms se equivoca en una décima; con 1 ms, en más de un radián por segundo; con 1,2 ms, pasado el límite, a los 30 ms da −14,7 rad/s (el motor girando al revés con 3 V aplicados) y a los 300 ms ha explotado a 3·10¹⁴. Lo traicionero es que el modo que explota es el rápido, el que en la respuesta real casi no se ve. Runge-Kutta de orden 4 (RK4), con el mismo paso de 1 ms, acierta en cuatro cifras: evalúa la derivada en cuatro puntos del paso y los combina para que el error baje con h⁴ en vez de con h. También tiene un límite de estabilidad (para un polo real, |p·h| < 2,79), algo más holgado que el de Euler.

!!! nota "Lo que hace ngspice por dentro"
    ngspice no usa Euler ni RK4, sino métodos **implícitos** (trapezoidal por defecto, o Gear), que calculan el paso siguiente resolviendo una ecuación en lugar de extrapolar. Son estables para cualquier paso con polos en el semiplano izquierdo, y por eso un simulador de circuitos maneja sin problemas un nanosegundo y un segundo en el mismo circuito; además ajusta el paso según el error estimado. El precio es resolver un sistema de ecuaciones en cada paso. El simulador del capítulo 23 usará RK4 con paso fijo, y tendrás que elegir el paso mirando el polo más rápido.

## Error en régimen y tipo del sistema

El último número de la lista, el error en régimen, depende de cuántos **polos en el origen** (integradores) tiene la ganancia del lazo, lo que se llama el **tipo** del sistema. El teorema del valor final del capítulo 7 lo calcula sin simular: con un lazo de realimentación unitaria y ganancia de lazo L(s), el error E(s) = R(s)/(1 + L(s)), y su valor final es lim s·E(s) cuando s → 0.

- **Tipo 0** (sin integradores): ante un escalón queda un error 1/(1 + L(0)). Es el 18 % del lazo proporcional del motor con Kp = 0,1 del capítulo 8: L(0) = 0,1·45,29 = 4,53, y 1/5,53 = 0,18. Ante una rampa, el error crece sin límite.
- **Tipo 1** (un integrador): error nulo ante un escalón; ante una rampa, un error constante. Un lazo de **posición** del motor es de tipo 1 sin hacer nada, porque la posición es la integral de la velocidad.
- **Tipo 2**: error nulo también ante una rampa.

```python
def error_final_escalon(L0):
    return 1 / (1 + L0)

print(round(error_final_escalon(0.1 * G0), 3))  # => 0.181
# Lazo de posición con Kp = 0,1 V/rad: L(s) = 0,1·G(s)/s, de tipo 1.
# Ante una rampa de 10 rad/s, el error final es 10 / lim(s·L(s)) = 10 / (0,1·G0).
print(round(10 / (0.1 * G0), 3))  # => 2.208
```

Un lazo de posición con un controlador proporcional sigue un escalón de posición sin error, pero una consigna que avanza a 10 rad/s la sigue 2,2 rad por detrás. Ese retraso es el que obliga a añadir un integrador o una prealimentación de velocidad cuando se mueve un eje a velocidad constante (capítulo 25).

## El Sallen-Key en el tiempo

El filtro de referencia es un segundo orden con ζ = 0,715 y ωn = 6356 rad/s (capítulo 8). Las fórmulas predicen:

```python
zeta, wn = 0.7151, 6356.0
tp, mp, ts = formulas(zeta, wn)
wd = wn * math.sqrt(1 - zeta**2)
print(round(tp * 1e3, 3), round(mp, 2), round(ts * 1e3, 2))  # => 0.707 4.02 0.88
print(round(1.8 / wn * 1e3, 3))  # => 0.283
```

Un pico a los 0,71 ms con un 4,0 % de sobreoscilación, y el establecimiento al 2 % hacia los 0,9 ms. La simulación con el MCP6002, con un escalón de 0,5 V alrededor de la masa virtual de 2,5 V (el bloque `modelos.lib` es el del capítulo 8, idéntico al de *Electrónica analógica*):

```spice
* archivo: modelos.lib
* Modelos del libro: aproximados, ajustados a valores típicos de las hojas de datos.
.model D1N4148 D(IS=1.2n N=1.75 RS=0.6 CJO=4p VJ=0.6 M=0.4 TT=6n BV=100 IBV=100n)
.model DZ5V1 D(IS=1n N=1.8 RS=1 CJO=200p VJ=0.75 M=0.33 BV=5.1 IBV=5m NBV=1.5)
.model DLEDR D(IS=1e-19 N=1.9 RS=8 CJO=20p)
.model Q2N3904 NPN(IS=10f BF=250 VAF=100 IKF=80m ISE=20f NE=1.5 BR=1 RB=10 RC=1 RE=0.2
+ CJE=4.5p CJC=3.5p TF=300p TR=200n)
.model Q2N3906 PNP(IS=10f BF=200 VAF=60 IKF=80m ISE=20f NE=1.5 BR=1 RB=10 RC=1 RE=0.2
+ CJE=6p CJC=4.5p TF=400p TR=200n)
.model MBS170 NMOS(LEVEL=1 VTO=2.1 KP=0.07 LAMBDA=0.01 RD=0.1 RS=0.1 CGSO=200n CGDO=40n CBD=20p)
.model DCLAMP D(IS=1e-15 N=0.01)
* Operacional genérico: entradas inp inn, alimentación vcc vee, salida out.
.subckt OPAMP inp inn vcc vee out params: avol=100k gbw=1meg sr=0.5meg fp2=2meg vos=0 ib=0
+ rin=10meg rout=50 vhi=0.05 vlo=0.05 iq=0.5m
.param cc=1n gm={6.283185307*gbw*cc} imax={sr*cc} ro1={avol/gm}
Rin inp inn {rin}
Iinp inp 0 {ib}
Iinn inn 0 {ib}
Iq vcc vee {iq}
Bmid mid 0 V=(v(vcc)+v(vee))/2
Bg mid n1 I={imax}*tanh({gm}*(v(inp)-v(inn)+{vos})/{imax})
C1 n1 mid {cc}
R1 n1 mid {ro1}
Bhi rh 0 V=v(vcc)-{vhi}
Blo rl 0 V=v(vee)+{vlo}
Dh n1 rh DCLAMP
Dl rl n1 DCLAMP
E2 n2a 0 n1 0 1
R2 n2a n2 1k
C2 n2 0 {1/(6.283185307*1k*fp2)}
Eo no 0 n2 0 1
Ro no out {rout}
.ends OPAMP
* Valores típicos de las hojas de datos (un amplificador del encapsulado doble).
.subckt LM358 inp inn vcc vee out
X1 inp inn vcc vee out OPAMP avol=100k gbw=0.7meg sr=0.3meg fp2=1.4meg vos=3m ib=-20n
+ vhi=1.5 vlo=0.005 iq=0.35m
.ends LM358
.subckt MCP6002 inp inn vcc vee out
X1 inp inn vcc vee out OPAMP avol=400k gbw=1meg sr=0.6meg fp2=2meg vos=0 ib=1p
+ vhi=0.025 vlo=0.025 iq=0.1m
.ends MCP6002
```

```spice
Sallen-Key de 1 kHz: escalon de 2,25 a 2,75 V
.include modelos.lib
Vcc vcc 0 5
Vmid mid 0 2.5
Vin in 0 PULSE(2.25 2.75 1m 1u 1u 10m 20m)
R1 in x 7.5k
R2 x p 15k
C1 x out 22n
C2 p mid 10n
X1 p out vcc 0 out MCP6002
.control
tran 1u 6m
meas tran vmax max v(out) from=1m to=4m
meas tran tmax max_at v(out) from=1m to=4m
let sobre = (vmax - 2.75)/0.5*100
let tp = tmax - 1m
print sobre  $ => 4,03
print tp  $ => 0,708 ms
.endc
.end
```

4,03 % y 0,708 ms: el operacional apenas se nota a estas frecuencias. Con un escalón de 0,5 V, el MCP6002 tampoco llega a su límite de *slew rate* (0,6 V/µs en el modelo): la salida sube a menos de 1 V/ms.

## En la mesa

Monta el Sallen-Key de 1 kHz del capítulo 22 de *Electrónica analógica* con el MCP6002 a 5 V (R1 = 7,5 kΩ, R2 = 15 kΩ al 1 %, C1 = 22 nF, C2 = 10 nF C0G o de film, masa virtual con dos 10 kΩ y 10 µF). Del generador, una cuadrada de 50 Hz entre 2,25 y 2,75 V (0,5 V de pico a pico con 2,5 V de *offset*): cada semiperiodo, de 10 ms, es un escalón largo comparado con el milisegundo que tarda el filtro. Canal 1 en la entrada, canal 2 en la salida, los dos en continua con 2,5 V de desplazamiento vertical o en alterna (a 50 Hz, el acoplamiento en alterna del osciloscopio apenas deforma una cuadrada de 10 ms; si ves los techos inclinados, pasa a continua). Escala vertical de 50 mV por división para ver la sobreoscilación.

| Medida en la salida | Esperado | Margen razonable |
|---|---|---|
| Sobreoscilación | 4,0 % (20 mV sobre el salto de 0,5 V) | de 2 a 6 %: la Q se mueve con las tolerancias |
| Tiempo de pico, desde el flanco | 0,71 ms | ±0,05 ms |
| Subida del 10 al 90 % | 0,34 ms | ±0,04 ms |
| Establecimiento al 2 % (±10 mV) | 0,93 ms | ±0,15 ms: el ruido estorba |

La subida, calculada con la función `especificaciones` sobre la fórmula del segundo orden:

```python
t = [k * 1e-6 for k in range(5001)]
y = [segundo_orden(0.7151, 6356.0, ti) for ti in t]
tr, mp, tp, ts = especificaciones(t, y)
print(round(tr * 1e3, 3), round(mp, 2), round(tp * 1e3, 3), round(ts * 1e3, 3))  # => 0.342 4.02 0.707 0.934
```

Fíjate en el establecimiento: 0,93 ms medido sobre la curva, frente a los 0,88 de la regla 4/(ζωn). Con ζ = 0,7, la sobreoscilación del 4 % se sale de la banda del 2 % y vuelve a entrar cuando ya ha pasado el pico, más tarde de lo que dice la envolvente: la regla se queda un poco corta. Mídelo con los cursores y compara.

Con 20 mV de sobreoscilación, el ruido del osciloscopio y del generador se nota: usa el promediado del osciloscopio (16 o 32 adquisiciones) si lo tiene, que con un disparo estable limpia el ruido sin deformar la señal.

## Avería

Montas la variante con ganancia del capítulo 22 de *Analógica*: R1 = R2 = 16 kΩ, C1 = C2 = 10 nF, y RF y RG para K = 1,68 (Q = 0,76, unos 4,5 dB de ganancia). Esperabas un escalón con poca sobreoscilación, pero en la salida, con la cuadrada de 0,5 V de pico a pico, ves un salto de 1,24 V que se pasa un **42 %** y oscila con un periodo de **1,05 ms** antes de asentarse.

<details class="ej" markdown="1">
<summary>¿Qué Q tiene el filtro montado, qué componente lo explica y cómo lo confirmas?</summary>

Del escalón se sacan ζ y ωn sin saber nada del circuito. La sobreoscilación da ζ (la fórmula despejada de antes) y el periodo de la oscilación, ωd = 2π/1,05 ms; con los dos, ωn = ωd/√(1 − ζ²) y Q = 1/(2ζ). La ganancia en continua es el cociente de los saltos: 1,24/0,5 = 2,47.

```python
z = zeta_de_mp(42.3)
wd = 2 * math.pi / 1.0457e-3
wn_medido = wd / math.sqrt(1 - z**2)
print(round(z, 3), round(1 / (2 * z), 2), round(wn_medido / (2 * math.pi)))  # => 0.264 1.89 992
print(round(1.24 / 0.5, 2), round(1 / (3 - 2.47), 2))  # => 2.48 1.89
```

Q = 1,89 con f0 = 992 Hz: la frecuencia es la esperada (1/(2πRC) con 16 kΩ y 10 nF da 995 Hz), así que R y C están bien, y lo que falla es la Q. En el Sallen-Key de componentes iguales, Q = 1/(3 − K), y K = 2,47 da exactamente 1,89. La ganancia de 2,47 en lugar de 1,68 delata las resistencias de ganancia: K = 1 + RF/RG, y 1 + 10/6,8 = 2,47 frente a 1 + 6,8/10 = 1,68. **RF y RG están intercambiadas**, la misma avería que el capítulo 22 de *Analógica* diagnosticaba en frecuencia. La simulación del montaje equivocado:

```spice
Sallen-Key de componentes iguales con RF y RG intercambiadas: escalon
.include modelos.lib
Vcc vcc 0 5
Vmid mid 0 2.5
Vin in 0 PULSE(2.25 2.75 1m 1u 1u 10m 20m)
R1 in x 16k
R2 x p 16k
C1 x o 10n
C2 p mid 10n
RF o n 10k
RG n mid 6.8k
X1 p n vcc 0 o MCP6002
.control
tran 1u 6m
meas tran vmax max v(o) from=1m to=4m
meas tran vf find v(o) at=5.9m
meas tran v0 find v(o) at=0.9m
let sobre = (vmax - vf)/(vf - v0)*100
let salto = vf - v0
meas tran t1 when v(o)=vf cross=1 from=1m
meas tran t2 when v(o)=vf cross=3 from=1m
let periodo = t2 - t1
print sobre  $ => 42,3
print salto  $ => 1,235 V
print periodo  $ => 1,046 ms
.endc
.end
```

La lección es de método: un escalón en el osciloscopio basta para identificar un segundo orden (ganancia, ζ y ωn) sin tocar el circuito, y con esos tres números se razona hacia atrás qué componente los ha movido.
</details>

## Resumen

- Un escalón se describe con el **tiempo de subida** (10–90 %), la **sobreoscilación**, el **tiempo de pico**, el **tiempo de establecimiento** (banda del 2 %) y el **error en régimen**, siempre medidos sobre el salto.
- **Primer orden**: todo es múltiplo de τ: 63,2 % en τ, subida 2,2τ, establecimiento 3,9τ, sin sobreoscilación.
- **Segundo orden**: tp = π/ωd, **Mp = e^(−πζ/√(1−ζ²))** (solo depende de ζ: 4,3 % con 0,707, 16 % con 0,5) y ts ≈ 4/(ζωn), que se queda algo corta con ζ alto.
- Las especificaciones son **regiones del plano s**: un cono para la sobreoscilación, un semiplano para el establecimiento.
- Si un polo está cinco veces o más cerca del eje imaginario que los demás, **domina**. El motor es casi un primer orden de 13,8 ms con un retraso de 0,56 ms: Laplace y ngspice dan 14,41 ms al 63,2 % para un escalón de 6 a 9 V.
- Integrar paso a paso exige un paso pequeño frente al **polo más rápido**: Euler explota con el motor por encima de 1,12 ms; RK4 es mucho más preciso con el mismo paso.
- El **tipo** (número de integradores del lazo) decide el error en régimen: tipo 0, error ante el escalón; tipo 1, nulo ante el escalón y constante ante la rampa.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Te piden que la velocidad del motor, en lazo cerrado, llegue al 98 % en menos de 20 ms y no se pase más de un 10 %. ¿Dónde tienen que estar los polos dominantes? ¿Lo consigue el lazo proporcional del capítulo 8?</summary>

Un 10 % de sobreoscilación pide ζ ≥ 0,59 (ángulo de 53,8° como mucho), y el establecimiento de 20 ms, una parte real de al menos 4/0,02 = 200 rad/s. Los polos tienen que estar a la izquierda de σ = −200 y dentro del cono de 53,8°. El lazo proporcional del capítulo 8 tiene sus polos complejos en σ = −926, muy a la izquierda, así que el tiempo se cumple con margen; el ángulo depende de Kp: con Kp = 0,2, los polos en −926 ± 660j tienen ζ = 0,81. Así que sí, pero con un error en régimen del 10 % (la ganancia en continua es 0,901): la especificación de tiempos no dice nada del error, y un lazo puede cumplir las dos primeras y fallar en la que más importa. En la práctica, además, los retrasos del firmware (capítulo 24) empeoran el amortiguamiento de un lazo con polos tan rápidos.

```python
z = zeta_de_mp(10)
p = complex(-926, 660)
print(round(z, 3), round(math.degrees(math.acos(z)), 1), round(-p.real / abs(p), 3))  # => 0.591 53.8 0.814
```
</details>

<details class="ej" markdown="1">
<summary>2. Con la función rk4 del capítulo, simula el escalón de 3 V del motor con un paso de 1,5 ms y luego de 0,7 ms. ¿Qué pasa en cada caso y por qué?</summary>

Para un polo real p, RK4 es estable si |p·h| < 2,785 (el límite del polinomio 1 + x + x²/2 + x³/6 + x⁴/24). Con el polo rápido en −1779, eso es h < 1,57 ms. Con 1,5 ms, el factor por paso del modo rápido es 0,84: no explota, pero en cada paso solo pierde un 16 %, cuando en la realidad, en 1,5 ms, se reduciría a e^(−2,67) = 0,07 de lo que era; con 0,7 ms, el factor es 0,31, cerca del real (0,29).

```python
def factor_rk4(x):
    return 1 + x + x**2 / 2 + x**3 / 6 + x**4 / 24

print(round(factor_rk4(-1779 * 1.5e-3), 3), round(factor_rk4(-1779 * 0.7e-3), 3))  # => 0.838 0.308
print(round(rk4(1.5e-3, 0.03), 2), round(rk4(0.7e-3, 0.0301), 2))
```

```text
119.84 119.79
```

El primer valor, con 1,5 ms, se equivoca en 0,17 rad/s respecto a los 119,67 exactos; el segundo no es a 30 ms justos, porque 30 ms no son un número entero de pasos de 0,7 ms (son 43 pasos, 30,1 ms), y ahí la velocidad exacta ya es algo mayor. Con 1,5 ms el modo rápido decae mucho más despacio de lo que debería, pero en esta respuesta pesa tan poco que el resultado sigue pareciendo bueno. Mirar solo el resultado final engaña: hay que comprobar el factor de cada polo o repetir con la mitad de paso y ver que no cambia.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas el código de una IA que mide la sobreoscilación de un lazo en el banco: toma el máximo de las muestras del ADC y lo divide por la consigna. Con una consigna de 2000 rpm, un arranque desde 1000 rpm y un máximo de 2100 rpm, informa de un 5 %. ¿Está bien?</summary>

No, por dos razones. Primero, la sobreoscilación se mide sobre el **salto**, no sobre el valor absoluto: el salto es de 1000 rpm y el exceso de 100 rpm, así que es un 10 %, no un 5 %. Segundo, se mide sobre el **valor final**, no sobre la consigna: si el lazo tiene error en régimen (tipo 0) y se asienta en 1950 rpm, el exceso es de 150 rpm, un 15 % del salto real de 950. La fórmula correcta es (máximo − final)/(final − inicial), con el final medido cuando ya se ha asentado, como hace `especificaciones`. Y un tercer detalle si las muestras son lentas: el máximo de las muestras puede no ser el máximo real si el pico dura menos que el periodo de muestreo (capítulo 12).
</details>
