# La transformada de Laplace sin miedo

En el capítulo 16 de *Circuitos* resolviste el RLC probando con una exponencial, e^(st), y en el 22 cambiaste las derivadas por jω para trabajar con senoides. Los dos trucos funcionan, pero cada uno a medias: el primero obliga a plantear y resolver una ecuación diferencial cada vez, con sus condiciones iniciales; el segundo solo vale cuando todo se ha asentado y las señales son senoides eternas. Y la transformada de Fourier del capítulo 5 tampoco ayuda con lo que más interesa en control: qué pasa **al encender**, cuando una tensión salta de 0 a 12 V y un motor arranca desde parado.

La **transformada de Laplace** junta los dos trucos en uno. Convierte una señal que empieza en t = 0 en una función de una variable compleja s, y con ella las derivadas se vuelven multiplicaciones, las ecuaciones diferenciales se vuelven álgebra y las condiciones iniciales entran solas. Al terminar este capítulo sabrás de dónde sale, calcularás transformadas con Python (integrando a la vista), resolverás circuitos y el motor de referencia con **fracciones simples** y comprobarás que el resultado coincide con lo que ngspice calcula paso a paso. Es la herramienta de toda esta parte: la función de transferencia (capítulo 8), la respuesta temporal (capítulo 9) y el Bode (capítulo 10) salen de aquí.

## El problema: Fourier no ve el arranque

La transformada de Fourier del capítulo 5 descompone una señal en senoides que existen desde siempre y para siempre. Para un espectro es justo lo que se quiere, pero tiene dos pegas cuando se trata de un circuito que se enciende:

- **No converge para las señales más sencillas.** Un escalón, una tensión que pasa de 0 a 1 V en t = 0 y se queda ahí, tiene un área infinita: la integral de Fourier, ∫ f(t)·e^(−jωt) dt, no llega a ningún número (hay que inventarse una delta en ω = 0 para salvarla). Una rampa o una exponencial que crece, ni con trucos.
- **No sabe nada del estado inicial.** Un condensador que empieza cargado a 3 V y uno descargado responden distinto al mismo escalón. Fourier mira la señal entera, de −∞ a +∞, y no tiene un sitio donde poner «en t = 0 el condensador valía 3 V».

En control, los dos casos son la norma: el escalón es la prueba básica de cualquier planta (capítulo 19) y el estado inicial es el del motor girando cuando cambias la consigna. Hace falta una transformada que empiece en t = 0 y que no se asuste de las señales que no decaen.

## De jω a s: un factor que lo apaga todo

La idea es sencilla: si la integral no converge porque la señal no decae, se le obliga a decaer. Multiplica f(t) por una exponencial e^(−σt) con σ > 0 antes de calcular su Fourier, y empieza a integrar en t = 0:

```text
∫₀^∞ f(t)·e^(−σt)·e^(−jωt) dt  =  ∫₀^∞ f(t)·e^(−st) dt,   con s = σ + jω
```

Esa es la **transformada de Laplace**, F(s). La variable s es un número complejo: su parte imaginaria, ω, es la frecuencia de Fourier de siempre; su parte real, σ, es la rapidez con que el factor e^(−σt) apaga la señal. Con σ suficientemente grande, casi cualquier señal de un circuito real queda domesticada:

![Gráfica con el tiempo de 0 a 5 s en el eje horizontal y el valor de 0 a 1 en el vertical. Una línea horizontal en 1 es el escalón f(t) = 1, cuya área hasta el infinito no es finita. Debajo, tres curvas que empiezan en 1 y bajan: el escalón multiplicado por e^(−σt) con σ = 0,5, σ = 1 y σ = 2; cuanto mayor es σ, antes llegan a casi cero. El área bajo cada una es 1/σ: 2, 1 y 0,5.](figures/07-laplace-weight.svg "El factor e^(−σt) convierte un escalón, de área infinita, en una curva de área 1/σ")

Para el escalón, la cuenta se hace de cabeza: ∫₀^∞ e^(−st) dt = 1/s, siempre que la parte real de s sea positiva (si no, la exponencial crece y la integral no converge). El conjunto de valores de s donde la integral converge se llama **región de convergencia**; para las señales de este libro, que empiezan en t = 0, es siempre un semiplano «a la derecha de algo», y casi nunca hace falta pensar en ella. Lo que importa es que, en esa región, F(s) es una función normal y corriente, y luego se usa en todo el plano.

No hace falta fiarse de la integral simbólica: se puede calcular numéricamente, como cualquier otra. Una regla de Simpson sobre un intervalo largo, para un valor complejo de s:

```python
import cmath
import math

def laplace(f, s, t_fin=60.0, n=60000):
    """F(s) = ∫₀^t_fin f(t)·e^(−st) dt por la regla de Simpson (n par)."""
    h = t_fin / n
    total = f(0.0) + f(t_fin) * cmath.exp(-s * t_fin)
    for k in range(1, n):
        peso = 4 if k % 2 else 2
        t = k * h
        total += peso * f(t) * cmath.exp(-s * t)
    return total * h / 3

def redondea(z, cifras=4):
    return complex(round(z.real, cifras), round(z.imag, cifras))

escalon = lambda t: 1.0
s = 0.5 + 2j
print(redondea(laplace(escalon, s)), redondea(1 / s))  # => (0.1176-0.4706j) (0.1176-0.4706j)
```

El resultado numérico y 1/s coinciden en las cuatro cifras. Con t_fin = 60 s y σ = 0,5, el trozo que se queda fuera de la integral es e^(−30): nada.

!!! nota "Una convención: todo empieza en t = 0"
    La transformada que usa este libro es la **unilateral**: integra desde 0, así que no le importa lo que la señal haga antes. Cuando se escribe «el escalón», se entiende una señal que vale 0 antes de t = 0 y 1 después; cuando se escribe e^(−at), se entiende e^(−at) solo para t ≥ 0. Los libros de matemáticas lo marcan multiplicando por u(t), la función escalón; aquí se da por hecho.

## La tabla: cinco transformadas que bastan

Con la misma integral salen las transformadas de las señales que aparecen una y otra vez en circuitos y control. No hace falta memorizarlas, pero conviene saber de dónde vienen:

| Señal f(t), para t ≥ 0 | Transformada F(s) | De dónde sale |
|---|---|---|
| escalón: 1 | 1/s | la integral de e^(−st) |
| exponencial: e^(−at) | 1/(s + a) | la misma, con s + a en lugar de s |
| rampa: t | 1/s² | por partes, o derivando la del escalón respecto a s |
| seno: sen(ωt) | ω/(s² + ω²) | Euler: sen = (e^(jωt) − e^(−jωt))/2j y dos exponenciales |
| coseno: cos(ωt) | s/(s² + ω²) | lo mismo con el coseno |
| exponencial por seno: e^(−at)·sen(ωt) | ω/((s + a)² + ω²) | el seno con s + a en lugar de s |
| impulso: δ(t) | 1 | toda el área en t = 0, donde e^(−st) = 1 |

La fila de la exponencial es la clave de todo lo que sigue. Una señal e^(pt), con p un número cualquiera (real o complejo), se transforma en **1/(s − p)**: una función que se hace infinita justo en s = p. Ese punto se llama **polo**, y el capítulo 8 entero trata de lo que dicen los polos. Fíjate en la penúltima fila: una oscilación amortiguada, la del RLC del capítulo 16 de *Circuitos*, tiene polos en s = −a ± jω. Su parte real es el amortiguamiento; su parte imaginaria, la frecuencia. Lo mismo que allí salía de la ecuación característica.

La comprobación numérica de tres filas, con el integrador de antes:

```python
s = 1 + 1j
print(redondea(laplace(lambda t: math.exp(-2 * t), s)), redondea(1 / (s + 2)))  # => (0.3-0.1j) (0.3-0.1j)
print(redondea(laplace(lambda t: math.sin(3 * t), s)), redondea(3 / (s**2 + 9)))  # => (0.3176-0.0706j) (0.3176-0.0706j)
print(round(laplace(lambda t: t, s).imag, 4), (1 / s**2).imag)  # => -0.5 -0.5
```

Dos propiedades completan la tabla sin necesidad de más integrales:

- **Linealidad.** La transformada de a·f + b·g es a·F + b·G. Una señal hecha de piezas se transforma pieza a pieza.
- **Retardo.** Si f(t) se retrasa T segundos (y vale 0 antes), su transformada se multiplica por e^(−sT). Un retardo puro, como el de una cinta transportadora o el del sensor térmico que tarda en enterarse (capítulo 19), no es un cociente de polinomios: es una exponencial en s, y por eso da tanto trabajo en control (capítulo 21).

## Derivar es multiplicar por s

Aquí está la razón de que Laplace se use en todas partes. La transformada de la derivada de una señal, integrando por partes:

```text
L{f′(t)} = ∫₀^∞ f′(t)·e^(−st) dt = [f(t)·e^(−st)]₀^∞ + s·∫₀^∞ f(t)·e^(−st) dt = s·F(s) − f(0)
```

**Derivar en el tiempo es multiplicar por s en Laplace, y restar el valor inicial.** El término −f(0) es justo lo que le faltaba a Fourier: el estado inicial entra en la cuenta sin pedir permiso. Para la segunda derivada, aplicando la regla dos veces: s²·F(s) − s·f(0) − f′(0). Y al revés, **integrar es dividir por s**: la transformada de ∫₀^t f(τ) dτ es F(s)/s.

Es el mismo truco del capítulo 22 de *Circuitos*, donde derivar una senoide era multiplicar su fasor por jω. Allí servía solo en régimen senoidal permanente; aquí sirve para cualquier señal que empiece en t = 0, con su arranque incluido. Si en una F(s) cambias s por jω (cuando se puede: cuando la región de convergencia incluye el eje imaginario), obtienes la transformada de Fourier y, para un circuito, la respuesta en frecuencia de siempre. **Fasores, Fourier y Laplace son la misma idea con distinta letra pequeña.**

La comprobación con una señal concreta, f(t) = e^(−2t)·cos(3t), cuyo valor inicial es 1:

```python
def f(t):
    return math.exp(-2 * t) * math.cos(3 * t)

def derivada(t):
    return math.exp(-2 * t) * (-2 * math.cos(3 * t) - 3 * math.sin(3 * t))

s = 0.5 + 1j
izquierda = laplace(derivada, s)
derecha = s * laplace(f, s) - f(0)
print(redondea(izquierda), redondea(derecha))  # => (-0.9186+0.182j) (-0.9186+0.182j)
```

## Resolver un circuito con álgebra

El método completo, con el ejemplo más sencillo: el RC del capítulo 14 de *Circuitos*, con R = 10 kΩ y C = 100 nF (τ = RC = 1 ms), alimentado con un escalón de 5 V cuando el condensador ya tenía 1 V. La ecuación del nudo del condensador es:

```text
RC·dv/dt + v = vin(t)
```

Se transforma término a término. La derivada se vuelve s·V(s) − v(0); el escalón de 5 V, 5/s:

```text
RC·(s·V(s) − 1) + V(s) = 5/s     →     V(s) = (5/s + RC) / (RC·s + 1)
```

La ecuación diferencial se ha convertido en una ecuación de primer grado en V(s), que se despeja sin más. Para volver al tiempo, se parte V(s) en piezas de la tabla:

```text
V(s) = 5 / (s·(τs + 1)) + τ / (τs + 1) = 5/s − 5/(s + 1/τ) + 1/(s + 1/τ)
```

y cada pieza se lee en la tabla: 5 es el escalón; −4·e^(−t/τ), la exponencial. Así que v(t) = 5 − 4·e^(−t/τ): empieza en 1 V, como debía, y tiende a 5 V con la constante de tiempo de siempre. Nada nuevo para el RC, pero el método es el mismo para un circuito de diez componentes: **transformar, despejar, partir en fracciones y leer la tabla**.

Hay un atajo que evita incluso escribir la ecuación diferencial: transformar cada componente. Con todo a cero en t = 0, una resistencia es R; una bobina, cuya tensión es L·di/dt, es **sL**; y un condensador, cuya corriente es C·dv/dt, es **1/(sC)**. Son las impedancias del capítulo 22 de *Circuitos* con s en lugar de jω, y con ellas se analiza el circuito con divisores y análisis nodal, como en alterna. Si un condensador empieza cargado a v0, se le añade en serie una fuente de tensión de v0/s (un escalón de v0); si una bobina lleva corriente i0, una fuente de corriente de i0/s en paralelo. Con eso, el RC de antes es un divisor entre R y 1/(sC) más la fuente del estado inicial, y sale la misma V(s) sin escribir derivadas.

## Fracciones simples: el método de Heaviside

El paso que de verdad trabaja es partir V(s) en fracciones. Cuando el denominador tiene raíces distintas p1, p2, …, pn (los polos), toda función racional con el numerador de menor grado que el denominador se puede escribir como:

```text
N(s)/D(s) = r1/(s − p1) + r2/(s − p2) + … + rn/(s − pn)
```

y su señal es r1·e^(p1·t) + r2·e^(p2·t) + … : una suma de exponenciales, una por polo. Los coeficientes rk se llaman **residuos** y hay una forma rápida de calcularlos, la de **Heaviside**: multiplica los dos lados por (s − pk) y haz s = pk. Todos los términos menos el k-ésimo se anulan, y queda:

```text
rk = N(pk) / D′(pk)      (D′ es la derivada del denominador)
```

Si dos polos son complejos conjugados, sus residuos también lo son, y la pareja de exponenciales complejas se suma en una oscilación real amortiguada. Si un polo se repite, aparecen términos t·e^(pt), que la sección de ejercicios trata. En Python, con los polinomios como listas de coeficientes de mayor a menor grado, todo cabe en unas pocas funciones:

```python
def evalua(coef, s):
    """Polinomio con coeficientes de mayor a menor grado, evaluado por Horner."""
    acc = 0
    for a in coef:
        acc = acc * s + a
    return acc

def deriva(coef):
    n = len(coef) - 1
    return [a * (n - k) for k, a in enumerate(coef[:-1])]

def residuos(num, den, polos):
    """Heaviside: r = N(p)/D′(p) para cada polo simple."""
    dden = deriva(den)
    return [evalua(num, p) / evalua(dden, p) for p in polos]

def senal(res, polos, t):
    """La suma de exponenciales r·e^(p·t); la parte imaginaria se cancela entre conjugados."""
    return sum(r * cmath.exp(p * t) for r, p in zip(res, polos)).real

# El RC de antes: V(s) = (τs + 5)/(s·(τs + 1)) = (τs + 5)/(τs² + s)
tau = 1e-3
num, den = [tau, 5.0], [tau, 1.0, 0.0]
polos = [0.0, -1 / tau]
res = residuos(num, den, polos)
print([round(r.real, 6) for r in res])  # => [5.0, -4.0]
print(round(senal(res, polos, tau), 4))  # => 3.5285
```

Los residuos son 5 y −4, como en la cuenta a mano, y a t = τ el condensador está en 5 − 4/e = 3,53 V.

Ahora un caso que a mano ya cansa: el RLC serie del capítulo 16 de *Circuitos*, con R = 20 Ω, L = 10 mH y C = 1 µF, y un escalón de 1 V con todo descargado. Con impedancias, la tensión del condensador es un divisor entre R + sL y 1/(sC), y por el escalón se multiplica por 1/s:

```text
Vc(s) = (1/s) · 1/(LC·s² + RC·s + 1)
```

Tres polos: el del escalón, en 0, y los dos del RLC, que son las raíces de la ecuación característica de aquel capítulo:

```python
R, L, C = 20.0, 10e-3, 1e-6
den = [L * C, R * C, 1.0, 0.0]               # (LC·s² + RC·s + 1)·s
disc = cmath.sqrt((R * C) ** 2 - 4 * L * C)
polos = [0.0, (-R * C + disc) / (2 * L * C), (-R * C - disc) / (2 * L * C)]
print(redondea(polos[1], 1))  # => (-1000+9949.9j)
res = residuos([1.0], den, polos)
print([redondea(r) for r in res])  # => [(1+0j), (-0.5+0.0503j), (-0.5-0.0503j)]

wd = polos[1].imag
t_pico = math.pi / wd
print(round(t_pico * 1e6, 1), round(senal(res, polos, t_pico), 4))  # => 315.7 1.7292
```

Los polos complejos, −1000 ± 9950j, son los de *Circuitos*, y el pico, 1,7292 V a los 315,7 µs, el mismo número que allí dio la fórmula del caso subamortiguado y la simulación. La diferencia es que aquí no ha hecho falta saber de antemano qué forma tenía la solución: el método la ha construido sola. Los dos residuos complejos son conjugados, y la parte imaginaria de su suma se cancela: `senal` se queda con la parte real, que es lo único que queda.

!!! nota "Por qué no se hace la integral inversa"
    Existe una fórmula para volver del plano s al tiempo, una integral a lo largo de una recta vertical del plano complejo. Casi nadie la usa a mano: para las funciones racionales, que son las de los circuitos de componentes concentrados, las fracciones simples dan el mismo resultado con álgebra. Para lo que no es racional (un retardo, una línea de transmisión) se aproxima o se simula.

## El motor de referencia arrancando, en una fórmula

El motor de referencia (el Pittman GM8224S026 del capítulo 9 de *Electrónica de potencia*) es un sistema de verdad, con dos ecuaciones acopladas, la eléctrica y la mecánica:

```text
V = R·i + L·di/dt + k·ω
J·dω/dt = k·i − T_F − B·ω
```

La fricción seca T_F no es lineal (cambia de signo con el sentido de giro), pero mientras el motor gire hacia delante es un par constante que frena: un escalón de par, T_F/s, que Laplace maneja sin problemas. Con todo parado en t = 0 y un escalón de V = 12 V, las dos ecuaciones transformadas son:

```text
V/s = (Ls + R)·I(s) + k·Ω(s)
(Js + B)·Ω(s) = k·I(s) − T_F/s
```

Dos ecuaciones lineales con dos incógnitas, I(s) y Ω(s). Despejando la corriente (sustituye Ω de la segunda en la primera):

```text
I(s) = (V·(Js + B) + k·T_F) / (s · ((Ls + R)(Js + B) + k²))
```

El denominador entre paréntesis es un polinomio de segundo grado en s, el mismo para la corriente y para la velocidad: el **polinomio característico** del motor. Sus raíces son los dos polos del motor:

```python
R_M, L_M, K, J = 4.33, 2.34e-3, 0.0218, 1.6e-6
T_F, B = 2.5e-3, 1.4e-6
V = 12.0

car = [L_M * J, R_M * J + L_M * B, R_M * B + K**2]     # (Ls + R)(Js + B) + k²
d = math.sqrt(car[1] ** 2 - 4 * car[0] * car[2])
p1, p2 = (-car[1] + d) / (2 * car[0]), (-car[1] - d) / (2 * car[0])
print(round(p1, 1), round(p2, 1))  # => -72.3 -1779.0
print(round(-1000 / p1, 1), round(-1000 / p2, 3))  # => 13.8 0.562
```

Dos polos reales: uno lento, en −72,3 rad/s, que corresponde a una constante de tiempo de 13,8 ms, y uno rápido, en −1779 rad/s, de 0,56 ms. Son primos hermanos de las dos constantes del capítulo 9 de *Potencia*, τm = 14,6 ms y τe = 0,54 ms, pero no exactamente ellas: aquellas se calculaban por separado, como si la parte eléctrica y la mecánica no se influyeran, y los polos son las constantes de tiempo **del sistema acoplado**. Cuanto más separadas están, más se parecen; aquí, con un factor de treinta entre ellas, la diferencia es de un 5 %.

Con los polos, los residuos de la corriente y de la velocidad (el numerador de la velocidad sale despejando de la misma forma: k·V − T_F·(Ls + R)):

```python
polos = [0.0, p1, p2]
den = car + [0.0]                                     # multiplicado por s
num_i = [V * J, V * B + K * T_F]
num_w = [-T_F * L_M, K * V - T_F * R_M]
res_i = residuos(num_i, den, polos)
res_w = residuos(num_w, den, polos)
print([round(r.real, 3) for r in res_i])  # => [0.148, 2.85, -2.998]
print([round(r.real, 1) for r in res_w])  # => [521.0, -544.0, 23.0]

corriente = lambda t: senal(res_i, polos, t)
i_max, t_max = max((corriente(k * 1e-6), k * 1e-6) for k in range(5000))
print(round(i_max, 3), round(t_max * 1e3, 2))  # => 2.531 1.91
```

Toda la historia del arranque está en esos números. La corriente es 0,148 − 2,998·e^(−1779t) + 2,85·e^(−72,3t): el término rápido la sube con la constante eléctrica, el lento la baja a medida que el motor coge velocidad y la fuerza contraelectromotriz crece, y en régimen se queda en 0,148 A, lo justo para vencer las fricciones. El máximo, **2,53 A a los 1,91 ms**, es exactamente el que dio la simulación del capítulo 9 de *Potencia* con ngspice. La velocidad acaba en **521 rad/s**, también la de aquel capítulo. Lo que el simulador calculó a pasos de 10 µs, Laplace lo da en una fórmula que se puede mirar: cada polo es una manera de moverse del motor y cada residuo dice cuánto pesa en esta respuesta concreta.

## Valor inicial y valor final, sin volver al tiempo

A veces no hace falta la señal entera, sino solo dónde empieza o dónde acaba. Dos teoremas lo leen directamente en F(s):

- **Valor final**: lim(t→∞) f(t) = lim(s→0) s·F(s), siempre que la señal se asiente (todos los polos de s·F(s) con parte real negativa).
- **Valor inicial**: f(0⁺) = lim(s→∞) s·F(s).

La condición del primero no es un tecnicismo: si un polo está en el semiplano derecho o en el eje imaginario (una oscilación que no se apaga), el teorema da un número igualmente, pero falso. Con el motor, s·Ω(s) en s = 0 es el residuo del polo en el origen, y s·I(s) cuando s crece tiende a V·J/(L·J·s) → 0: la corriente empieza en cero, porque la bobina no deja que salte.

```python
def valor_final(num, den_sin_s):
    """s·F(s) en s = 0, con F(s) = num/(s·den): el residuo del polo en el origen."""
    return evalua(num, 0) / evalua(den_sin_s, 0)

print(round(valor_final(num_w, car), 1), round(valor_final(num_i, car), 4))  # => 521.0 0.1481
print(round((K * V - T_F * R_M) / (R_M * B + K**2), 1))  # => 521.0
```

La última línea es la fórmula del valor final escrita a mano: (k·V − T_F·R)/(R·B + k²). Sin la fricción seca, saldrían 543,5 rad/s; con ella, 521. El teorema también sirve para la trampa contraria: H(s) = 1/(s − 2) tiene un polo en +2 y su señal, e^(2t), crece sin límite, pero s·H(s)/s en s = 0 vale −0,5. Antes de aplicarlo, mira los polos.

## Comprobarlo en ngspice

El capítulo 9 de *Potencia* ya simuló el arranque del motor y dio 2,53 A a 1,91 ms y 521 rad/s. Una comprobación independiente para el RLC, el otro ejemplo de este capítulo, con el análisis transitorio:

```spice
Escalon de 1 V en el RLC serie: 20 ohm, 10 mH y 1 uF
V1 in 0 PULSE(0 1 0 1n 1n 1 2)
R1 in a 20
L1 a b 10m IC=0
C1 b 0 1u IC=0
.control
tran 0.1u 2m uic
meas tran vpico max v(b) from=0 to=0.5m
meas tran tpico max_at v(b) from=0 to=0.5m
meas tran v1m find v(b) at=1m
print vpico  $ => 1,7292 V
print tpico  $ => 315,7 us
print v1m  $ => 1,3369 V
.endc
.end
```

Y Laplace para el mismo instante de 1 ms:

```python
R, L, C = 20.0, 10e-3, 1e-6
den = [L * C, R * C, 1.0, 0.0]
disc = cmath.sqrt((R * C) ** 2 - 4 * L * C)
polos = [0.0, (-R * C + disc) / (2 * L * C), (-R * C - disc) / (2 * L * C)]
res = residuos([1.0], den, polos)
print(round(senal(res, polos, 1e-3), 4))  # => 1.3369
```

Los mismos números con dos métodos que no comparten nada: el simulador integra la ecuación paso a paso, sin saber qué es un polo; Laplace la resuelve en fórmula cerrada. Cuando los dos coinciden, el modelo está bien planteado y la cuenta, bien hecha.

## Un segundo orden sin bobina: la escalera RC

Para la práctica hace falta un circuito de segundo orden que se monte en un momento y no dependa de una bobina con su resistencia y su tolerancia. Dos RC en cascada, cada uno de 10 kΩ y 100 nF:

![Esquema de la escalera RC de dos secciones. La entrada vin, respecto a masa, va por R1 de 10 kΩ al nudo v1; de v1 a masa, C1 de 100 nF. De v1 sale R2 de 10 kΩ al nudo de salida v2, y de v2 a masa, C2 de 100 nF. La salida v2 se mide sin carga.](figures/07-rc-ladder.svg "Dos RC en cascada: la segunda sección carga a la primera")

Si cada sección fuese independiente, la transferencia sería 1/(τs + 1)² con τ = 1 ms: dos polos iguales en −1000 rad/s. Pero la segunda sección **carga** a la primera (el efecto de carga del capítulo 23 de *Circuitos*): R2 toma corriente de C1. Con impedancias y análisis nodal en el nudo v1, sale:

```text
V2(s)/Vin(s) = 1 / (τ²·s² + 3τ·s + 1)
```

El 3 del término central (en vez del 2 de dos secciones aisladas) es la huella de la carga. Sus polos y la respuesta a un escalón de 1 V:

```python
tau = 10e3 * 100e-9
den = [tau**2, 3 * tau, 1.0, 0.0]                   # con el 1/s del escalón
raiz = math.sqrt(5)
polos = [0.0, (-3 + raiz) / (2 * tau), (-3 - raiz) / (2 * tau)]
print([round(p, 1) for p in polos])  # => [0.0, -382.0, -2618.0]
res = residuos([1.0], den, polos)
print([round(r.real, 4) for r in res])  # => [1.0, -1.1708, 0.1708]

escalera = lambda t: senal(res, polos, t)
print(round(escalera(1e-3), 4), round(escalera(3e-3), 4))  # => 0.2134 0.6278

def cruce(nivel, f, t_max=0.02):
    """Primer instante en que f(t), que sube, llega al nivel: bisección."""
    lo, hi = 0.0, t_max
    for _ in range(60):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if f(m) < nivel else (lo, m)
    return lo

print(round(cruce(0.5, escalera) * 1e3, 3), round(cruce(0.9, escalera) * 1e3, 3))  # => 2.225 6.441
```

Dos polos reales, en −382 y −2618 rad/s: uno más lento y otro más rápido que los −1000 de las secciones aisladas. La respuesta es 1 − 1,1708·e^(−382t) + 0,1708·e^(−2618t), y en ella se ve el papel de cada polo: el rápido apenas pesa (residuo 0,17) y se extingue enseguida; el lento, con casi todo el peso, decide cuánto tarda la salida en llegar:

![Gráfica de la respuesta de la escalera RC a un escalón de 1 V, con el tiempo de 0 a 10 ms en horizontal y la tensión de −1,2 a 1,2 V en vertical. La curva gruesa, v2(t), empieza en 0 con pendiente nula, pasa por 0,21 V a 1 ms y por 0,5 V a 2,2 ms y tiende a 1 V. Las otras tres curvas son sus piezas: la constante 1 (el polo en el origen, por el escalón), el término lento −1,1708·e^(−382t), que empieza en −1,17 y sube despacio hacia 0, y el rápido 0,1708·e^(−2618t), que empieza en 0,17 y cae a cero en unos 2 ms. La suma de las tres en cada instante es la curva gruesa.](figures/07-ladder-step.svg "La respuesta es la suma de una exponencial por polo: el polo lento manda")

Fíjate en t = 0: 1 − 1,1708 + 0,1708 = 0. Y la pendiente inicial también es cero (el valor inicial de s·(s·V2) es nulo): la salida arranca tumbada, en forma de S, como cualquier sistema de segundo orden sin ceros, mientras que un RC solo arranca con pendiente. Esa diferencia se ve en el osciloscopio.

## En la mesa

Monta la escalera RC con dos resistencias de 10 kΩ al 1 % y dos condensadores de 100 nF (de film o cerámicos C0G; los X7R cambian con la tensión, capítulo 22 de *Electrónica analógica*). Del generador, una cuadrada de 0 a 1 V (1 V de pico a pico con 0,5 V de *offset*) a 25 Hz: 20 ms en alto, lo bastante para que la salida se asiente (a los 20 ms le falta menos de un milivoltio), y 20 ms en bajo para que se descargue. El canal 1 del osciloscopio en la entrada, el 2 en v2, los dos en continua y con la sonda en x10, que con 10 MΩ no carga el nudo (con x1, la sonda pone 1 MΩ y unos 100 pF en paralelo con C2: compruébalo en su hoja).

Dispara en el flanco de subida del canal 1 y mide con los cursores:

| Medida en v2 | Esperado (Laplace) | Margen razonable |
|---|---|---|
| Tensión a 1 ms del flanco | 0,213 V | ±0,03 V |
| Tensión a 3 ms | 0,628 V | ±0,03 V |
| Instante en que pasa por 0,5 V | 2,23 ms | ±0,15 ms |
| Instante en que pasa por 0,9 V | 6,44 ms | ±0,4 ms |
| Pendiente justo después del flanco | nula: arranque en S | — |

Los márgenes salen de las tolerancias: con resistencias al 1 % y condensadores al 5 %, τ puede moverse un 6 % en el peor caso, y los tiempos con él. Si tienes un segundo par de condensadores de otro valor, mide también la escalera con C2 diez veces menor (10 nF): la carga sobre la primera sección casi desaparece y los polos se acercan a −1000 y −10 000 rad/s. Compruébalo antes con el código de arriba cambiando el denominador (el general, para R1C1 y R2C2 distintos, es R1C1R2C2·s² + (R1C1 + R2C2 + R1C2)·s + 1).

Por último, cambia a una cuadrada de 500 Hz: la salida ya no tiene tiempo de asentarse y se queda en una onda casi triangular de poca amplitud alrededor de 0,5 V. Es la misma escalera vista como filtro; el capítulo 10 la mira en frecuencia.

## Avería

Montas la escalera y la salida pasa por 0,5 V a los 14,7 ms, no a los 2,2 ms, y cuando llega el flanco de bajada de la cuadrada de 25 Hz, a los 20 ms, solo ha subido hasta unos 0,61 V. La forma sigue siendo de S, sin pico ni oscilación. Las dos resistencias miden 10 kΩ con el óhmetro.

<details class="ej" markdown="1">
<summary>¿Qué ha pasado y cómo se confirma sin desmontar?</summary>

La respuesta es más de seis veces más lenta, así que alguna constante de tiempo es mucho mayor. Sin oscilación, sigue siendo una cascada de polos reales. La sospecha natural es un condensador con un valor distinto: el código 104 es 100 nF, pero el 105 es 1 µF, y en un cerámico pequeño se confunden. Con el polinomio general, se prueba qué condensador explica la medida:

```python
def escalera_general(r1, c1, r2, c2):
    a, b = r1 * c1 * r2 * c2, r1 * c1 + r2 * c2 + r1 * c2
    disc = math.sqrt(b * b - 4 * a)
    polos = [0.0, (-b + disc) / (2 * a), (-b - disc) / (2 * a)]
    res = residuos([1.0], [a, b, 1.0, 0.0], polos)
    return lambda t: senal(res, polos, t)

for nombre, c1, c2 in (("bien", 100e-9, 100e-9), ("C1 de 1 µF", 1e-6, 100e-9), ("C2 de 1 µF", 100e-9, 1e-6)):
    f = escalera_general(10e3, c1, 10e3, c2)
    print(nombre, round(cruce(0.5, f, 0.1) * 1e3, 2), round(cruce(0.9, f, 0.1) * 1e3, 1))
```

```text
bien 2.22 6.4
C1 de 1 µF 8.63 26.5
C2 de 1 µF 14.71 47.7
```

Es **C2**: con 1 µF en la salida, el polinomio es 10⁻⁵·s² + 0,021·s + 1 y el polo lento baja a −48,8 rad/s. Si el de 1 µF fuese C1, el polo lento quedaría en −90 rad/s y la salida pasaría por 0,5 V a los 8,6 ms: también lenta, pero no tanto. Para confirmarlo sin desmontar, mide la tensión de v1 con el canal 2: con C2 grande, v1 también es lento, porque R2 y C2 se llevan la corriente que debería cargar C1. O simplemente lee el código de los dos condensadores con una lupa. La lección: la posición de los polos, y con ella toda la respuesta, depende de **todos** los componentes a la vez cuando las secciones se cargan entre sí.
</details>

## Resumen

- La **transformada de Laplace**, F(s) = ∫₀^∞ f(t)·e^(−st) dt, es la de Fourier con un factor e^(−σt) que obliga a la señal a decaer, y empieza en t = 0. La variable s = σ + jω es compleja.
- Las transformadas básicas: escalón 1/s, exponencial 1/(s + a), rampa 1/s², senoides ω/(s² + ω²) y s/(s² + ω²), impulso 1. Una señal e^(pt) se transforma en 1/(s − p): un **polo** en s = p.
- **Derivar es multiplicar por s y restar el valor inicial**; integrar es dividir por s; retrasar T es multiplicar por e^(−sT). Con eso, una ecuación diferencial lineal se convierte en una ecuación algebraica, con las condiciones iniciales dentro.
- Los componentes se transforman directamente: R, **sL** y **1/(sC)**, con fuentes para el estado inicial. Cambiar s por jω devuelve la respuesta en frecuencia de *Circuitos*.
- Para volver al tiempo, **fracciones simples**: una exponencial por polo, con su residuo r = N(p)/D′(p) (Heaviside). Los polos complejos conjugados dan oscilaciones amortiguadas.
- El motor de referencia tiene dos polos, en −72,3 y −1779 rad/s; con ellos, Laplace predice el pico de arranque de **2,53 A a 1,91 ms** que dio ngspice.
- Los teoremas del **valor inicial y final** leen el principio y el final en F(s); el del final solo vale si la señal se asienta.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una señal tiene F(s) = 10/(s² + 4s + 13). Sin integrar nada, ¿cómo es en el tiempo? ¿Oscila? ¿Con qué frecuencia y con qué rapidez se apaga?</summary>

Los polos son las raíces de s² + 4s + 13: s = −2 ± 3j. Completando el cuadrado, el denominador es (s + 2)² + 9, y la fila de la tabla «exponencial por seno» da ω/((s + a)² + ω²) con a = 2 y ω = 3. Como el numerador es 10 = (10/3)·3, la señal es (10/3)·e^(−2t)·sen(3t): una oscilación de 3 rad/s (0,48 Hz, un periodo de 2,1 s) cuya envolvente se divide por e cada 0,5 s. La parte real del polo es el amortiguamiento y la imaginaria la frecuencia. Con Heaviside sale lo mismo: los residuos son ∓(5/3)j, y la suma de las dos exponenciales conjugadas es (10/3)·e^(−2t)·sen(3t).

```python
p = -2 + 3j
r = 10 / (2 * p + 4)                       # N(p)/D′(p) con D′(s) = 2s + 4
print(redondea(r))  # => -1.6667j
t = 0.3
print(round(2 * (r * cmath.exp(p * t)).real, 5), round(10 / 3 * math.exp(-2 * t) * math.sin(3 * t), 5))  # => 1.433 1.433
```
</details>

<details class="ej" markdown="1">
<summary>2. Calcula con fracciones simples la respuesta de la escalera RC a una rampa de 1 V/ms (entrada t·1000 V, transformada 1000/s²). ¿Qué retraso acaba teniendo la salida respecto a la entrada?</summary>

La salida es V2(s) = 1000/(s²·(τ²s² + 3τs + 1)): hay un **polo doble** en el origen, y Heaviside tal cual no sirve para él (D′ se anula). Hay dos salidas. La primera: un polo doble en el origen da los términos a·t + b, y los otros dos polos sus exponenciales, que se extinguen; el término lineal es el de la entrada y b es el desfase. Con el teorema del valor final aplicado a la diferencia entre entrada y salida, o desarrollando 1/(τ²s² + 3τs + 1) ≈ 1 − 3τs para s pequeño, sale V2 ≈ 1000/s² − 3000τ/s: la salida acaba siendo la rampa de entrada retrasada **3τ = 3 ms**. La segunda salida, más general: separar el polo doble en dos polos muy próximos, s = 0 y s = ε, y usar Heaviside con los dos (para comprobarlo numéricamente basta):

```python
eps = 1e-3
den_eps = [tau**2, 3 * tau - eps * tau**2, 1 - 3 * tau * eps, -eps, 0.0]   # s·(s − ε)·(τ²s² + 3τs + 1)
polos = [0.0, eps, (-3 + raiz) / (2 * tau), (-3 - raiz) / (2 * tau)]
res = residuos([1000.0], den_eps, polos)
t = 0.02
print(round(senal(res, polos, t), 2), round(1000 * (t - 3 * tau), 2))  # => 17.0 17.0
```

A los 20 ms, la entrada vale 20 V y la salida 17 V: la misma rampa con 3 ms de retraso. Ese retraso fijo ante una rampa es el **error de seguimiento** que el capítulo 9 relaciona con el número de polos en el origen.
</details>

<details class="ej" markdown="1">
<summary>3. Le pides a una IA el valor final de la velocidad de un sistema con Ω(s) = 50/(s·(s² − s + 4)) y te contesta «12,5 rad/s, por el teorema del valor final». ¿Te lo crees?</summary>

No. El teorema da s·Ω(s) en s = 0, que efectivamente vale 50/4 = 12,5, pero solo vale si la señal se asienta, y para eso todos los polos de s·Ω(s) tienen que tener parte real negativa. Los de s² − s + 4 son s = 0,5 ± 1,94j: parte real positiva. La señal es una oscilación de 1,94 rad/s que **crece** como e^(0,5t), y no tiene valor final. Lo primero, siempre, es mirar los polos:

```python
d = cmath.sqrt(1 - 16)
print(redondea((1 + d) / 2, 3))  # => (0.5+1.936j)
```

En un sistema físico, una respuesta así es un lazo de control inestable (capítulo 21) o un modelo con un signo cambiado. Una IA que aplica el teorema sin mirar los polos te está dando una respuesta formalmente correcta y físicamente falsa.
</details>
