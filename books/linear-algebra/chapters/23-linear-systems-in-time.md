# Sistemas lineales en el tiempo

En el capítulo 16 de *Circuitos* resolviste el RLC serie con una ecuación de segundo orden, L·C·v″ + R·C·v′ + v = V, buscando raíces de una ecuación característica y separando tres casos (sub, crítico y sobreamortiguado), cada uno con su fórmula. Funciona con un circuito de dos elementos que almacenan energía. ¿Y con diez? ¿Y con un modelo térmico de cinco nudos, un motor con su carga elástica o una red eléctrica con sus generadores? Reducir todo a una sola ecuación de orden alto es un camino largo y frágil.

El camino del álgebra lineal es otro: escribir el sistema como **x**′ = A·**x**, una ecuación de **primer orden** para un **vector**, y leer todo su comportamiento en la matriz A. Los autovalores dicen si el sistema se apaga, oscila o se dispara, y a qué ritmo; los autovectores dicen en qué direcciones lo hace; y la **exponencial de una matriz** da la solución exacta en una línea. Es la forma en que se escriben los modelos de *Señales y control* (capítulo 26), la que integran los simuladores de circuitos y la que verás con detalle en *Ecuaciones diferenciales*. En este capítulo vas a usar siempre el mismo ejemplo, el RLC del capítulo 16 de *Circuitos*, con sus mismos valores, para que cada resultado se pueda comparar con lo que ya sabes.

## Del circuito a x′ = A·x

El RLC serie del capítulo 16 de *Circuitos*: una fuente V, R, L = 10 mH y C = 1 µF en serie. Su estado, lo mínimo que hace falta para predecir el futuro (capítulo 26 de *Señales y control*), es la energía almacenada: la corriente i de la bobina y la tensión v del condensador. Kirchhoff da dos ecuaciones de primer orden:

L·di/dt = V − R·i − v        C·dv/dt = i

Con el vector de estado **x** = (i, v), son **x**′ = A·**x** + **b**·V, con

```text
A = | −R/L   −1/L |        b = | 1/L |
    |  1/C     0  |            |  0  |
```

Con la fuente apagada (V = 0) el sistema es **x**′ = A·**x**, la respuesta libre. Con una fuente constante, el **equilibrio** es el **x*** que hace **x**′ = **0**: A·**x*** = −**b**·V, que da i = 0 y v = V (el condensador cargado, sin corriente). Y la desviación **y** = **x** − **x*** cumple **y**′ = A·**y**: la respuesta a un escalón es el equilibrio más una respuesta libre que parte de **x**(0) − **x***. Por eso todo el capítulo trata de **x**′ = A·**x**.

```python
import cmath
import math

L, C = 10e-3, 1e-6


def matriz_rlc(r):
    return [[-r / L, -1 / L], [1 / C, 0.0]]


def autovalores(a):
    """Raíces de λ² − traza·λ + det = 0, para una matriz de 2×2 (capítulo 15)."""
    traza, det = a[0][0] + a[1][1], a[0][0] * a[1][1] - a[0][1] * a[1][0]
    raiz = cmath.sqrt(traza * traza / 4 - det)
    return traza / 2 + raiz, traza / 2 - raiz


for r in (20, 200, 1000):
    l1, l2 = autovalores(matriz_rlc(r))
    print(r, [complex(round(z.real, 1), round(z.imag, 1) + 0.0) for z in (l1, l2)])
```

```text
20 [(-1000+9949.9j), (-1000-9949.9j)]
200 [(-10000+0j), (-10000+0j)]
1000 [(-1010.2+0j), (-98989.8+0j)]
```

Los tres casos del capítulo 16 de *Circuitos* aparecen solos: con 20 Ω, dos autovalores complejos conjugados; con 200 Ω (la resistencia crítica), uno doble, −10.000 s⁻¹; con 1000 Ω, dos reales. La traza de A es −R/L y el determinante 1/(L·C), así que el polinomio característico es λ² + (R/L)·λ + 1/(LC) = 0: la misma ecuación característica que el capítulo 16 de *Circuitos* sacó de la ecuación de segundo orden, con α = R/(2L) y ω₀ = 1/√(LC) = 10.000 rad/s. No es casualidad: los autovalores de A son los **polos** del sistema (capítulo 8 de *Señales y control*).

## Una variable, y luego muchas desacopladas

Con una sola variable, x′ = a·x tiene la solución x(t) = e^(a·t)·x(0) (capítulo 25 de *Cálculo*): se apaga si a < 0 y crece si a > 0, con constante de tiempo 1/|a|. Con una matriz **diagonal**, cada componente es una ecuación de esas, independiente de las demás:

x₁′ = λ₁·x₁, x₂′ = λ₂·x₂   ⇒   x₁(t) = e^(λ₁t)·x₁(0), x₂(t) = e^(λ₂t)·x₂(0)

La matriz del RLC no es diagonal: la corriente cambia la tensión y la tensión cambia la corriente. Pero si es **diagonalizable**, A = P·D·P⁻¹ (capítulo 16), basta cambiar de coordenadas. Con **z** = P⁻¹·**x**,

**z**′ = P⁻¹·**x**′ = P⁻¹·A·**x** = P⁻¹·A·P·**z** = D·**z**

y en las coordenadas de los autovectores el sistema está desacoplado. Deshaciendo el cambio, la solución es una suma de **modos**:

**x**(t) = c₁·e^(λ₁t)·**p**₁ + c₂·e^(λ₂t)·**p**₂ + … + cₙ·e^(λₙt)·**p**ₙ

donde **p**ᵢ son los autovectores y los cᵢ, las coordenadas de **x**(0) en esa base (**c** = P⁻¹·**x**(0)). Cada modo es un autovector que no cambia de dirección y solo crece o se encoge con su exponencial.

Con R = 1000 Ω (sobreamortiguado), el escalón de 1 V con el condensador descargado parte de **x**(0) = (0, 0), así que la desviación inicial es **y**(0) = (0, −1). Los autovectores salen de la segunda fila de A·**p** = λ·**p**: p_i/C = λ·p_v, así que **p** = (λ·C, 1).

```python
def escalon_sobreamortiguado(r, t, escalon=1.0):
    l1, l2 = (z.real for z in autovalores(matriz_rlc(r)))
    p1, p2 = (l1 * C, 1.0), (l2 * C, 1.0)
    det = p1[0] * p2[1] - p2[0] * p1[1]                  # P = [p1 p2]; c = P⁻¹·y(0)
    y0 = (0.0, -escalon)
    c1 = (y0[0] * p2[1] - p2[0] * y0[1]) / det
    c2 = (p1[0] * y0[1] - y0[0] * p1[1]) / det
    i = c1 * math.exp(l1 * t) * p1[0] + c2 * math.exp(l2 * t) * p2[0]
    v = escalon + c1 * math.exp(l1 * t) * p1[1] + c2 * math.exp(l2 * t) * p2[1]
    return i, v


l1, l2 = (z.real for z in autovalores(matriz_rlc(1000)))
print(round(l1, 1), round(l2, 1), round(-1e3 / l1, 4), round(-1e6 / l2, 2))  # => -1010.2 -98989.8 0.9899 10.1
i, v = escalon_sobreamortiguado(1000, 0.5e-3)
print(round(v, 4), round(i * 1e3, 4))  # => 0.3903 0.6159
```

A los 0,5 ms, el condensador está a 0,3903 V, lo mismo que el capítulo 16 de *Circuitos* sacó de su fórmula del caso sobreamortiguado y comprobó con ngspice. Los dos modos tienen escalas de tiempo muy distintas: uno se apaga en 0,99 ms y el otro en 10,1 µs. El modo rápido desaparece casi enseguida y el sistema se queda resbalando a lo largo del autovector lento, la recta de los estados (λ₁·C, 1) en la que la corriente es justo la que hace falta para seguir cargando al ritmo lento. La figura lo enseña en el **plano de fases**, con la corriente en un eje y la tensión en el otro.

![Dos planos de fases, uno al lado del otro, con la tensión del condensador en horizontal, de menos 1,2 a 1,2 voltios, y la corriente de la bobina en vertical. A la izquierda, el RLC sobreamortiguado con 1000 ohmios, con la corriente de menos 120 a 120 miliamperios: dos rectas discontinuas grises por el origen marcan los dos autovectores, una casi horizontal, el modo lento, y otra muy inclinada que baja hacia la derecha, el modo rápido. Seis trayectorias azules salen de puntos de arriba a la izquierda y de abajo a la derecha, bajan o suben paralelas al autovector rápido hasta la recta lenta y después se deslizan por ella hasta el origen. Una trayectoria amarilla sale del punto de tensión menos 1 y corriente 0, la desviación inicial del escalón, que ya está casi sobre la recta lenta, y va por ella hasta el origen. A la derecha, el RLC subamortiguado con 20 ohmios, con la corriente de menos 12 a 12 miliamperios: la trayectoria amarilla desde el mismo punto es una espiral que gira alrededor del origen en el sentido de las agujas del reloj, con cada vuelta más cerrada que la anterior.](figures/23-phase-portraits.svg "Plano de fases del RLC: sobreamortiguado, los modos son dos rectas; subamortiguado, una espiral")

## Autovalores complejos: oscilar

Con R = 20 Ω, los autovalores son λ = −α ± j·ω_d, con α = 1000 s⁻¹ y ω_d = √(ω₀² − α²) = 9949,9 rad/s. La fórmula de los modos sigue valiendo, con números complejos: autovectores complejos conjugados **p** y **p̄**, coeficientes c y c̄ conjugados (porque **x**(0) es real), y la suma de los dos modos es real:

c·e^(λt)·**p** + c̄·e^(λ̄t)·**p̄** = 2·Re(c·e^(λt)·**p**)

Por la fórmula de Euler (capítulo 19 de *Cálculo*), e^(λt) = e^(−αt)·(cos ω_d·t + j·sin ω_d·t): una exponencial que se apaga multiplicada por un giro. Es la espiral de la figura. La parte real del autovalor dice cuánto se apaga cada vuelta y la imaginaria, a qué velocidad gira. Con cmath, el mismo código de antes funciona tal cual en complejo:

```python
def escalon(r, t, escalon=1.0):
    """Respuesta a un escalón por los modos; vale para autovalores reales o complejos distintos."""
    l1, l2 = autovalores(matriz_rlc(r))
    p1, p2 = (l1 * C, 1.0), (l2 * C, 1.0)
    det = p1[0] * p2[1] - p2[0] * p1[1]
    c1, c2 = (p2[0] * escalon) / det, (-p1[0] * escalon) / det
    modos = [ci * cmath.exp(li * t) for ci, li in ((c1, l1), (c2, l2))]
    i = modos[0] * p1[0] + modos[1] * p2[0]
    v = escalon + modos[0] * p1[1] + modos[1] * p2[1]
    return i.real, v.real, abs(v.imag) < 1e-12


wd = autovalores(matriz_rlc(20))[0].imag
t_pico = math.pi / wd
i, v, real = escalon(20, t_pico)
print(round(wd, 1), round(t_pico * 1e6, 1), round(v, 4), real)  # => 9949.9 315.7 1.7292 True
print(round(escalon(1000, 0.5e-3)[1], 4))  # => 0.3903
```

El pico, a medio periodo de la oscilación amortiguada, llega a 1,7292 V a los 315,7 µs: los números del capítulo 16 de *Circuitos*. La parte imaginaria de la tensión sale 0 (hasta el redondeo), como tenía que ser. Y la misma función, con 1000 Ω, repite el 0,3903 V del caso sobreamortiguado: con autovalores distintos, la fórmula de los modos no necesita separar casos.

¿Y el caso crítico, R = 200 Ω? Ahí `det` es cero: los dos autovalores coinciden, los dos «autovectores» (λC, 1) son el mismo y P no es invertible. A **no es diagonalizable** (capítulo 16): tiene un autovalor doble y una sola dirección propia. La fórmula de los modos no sirve, y la solución del capítulo 16 de *Circuitos*, 1 − (1 + ω₀t)·e^(−ω₀t), tiene un término t·e^(λt) que ninguna suma de exponenciales puras puede dar. Hace falta algo que funcione siempre.

## La exponencial de una matriz

Con una variable, x(t) = e^(at)·x(0). La idea es que con una matriz valga lo mismo, **x**(t) = e^(At)·**x**(0), definiendo la exponencial con la misma serie de Taylor (capítulo 18 de *Cálculo*):

e^M = I + M + M²/2! + M³/3! + …

La serie converge para cualquier matriz cuadrada (cada término está acotado en norma por ‖M‖ᵏ/k!, como la serie de e^‖M‖). Derivando término a término, d/dt e^(At) = A·e^(At), así que **x**(t) = e^(At)·**x**(0) cumple **x**′ = A·**x** con el valor inicial correcto, y por la unicidad de las soluciones (que verás en *Ecuaciones diferenciales*) es **la** solución. Sin hipótesis: vale para cualquier A, diagonalizable o no.

Sus propiedades se parecen a las de la exponencial de un número, con una excepción:

- e^(A·0) = I, y e^(A(s+t)) = e^(As)·e^(At): avanzar s y luego t es avanzar s + t.
- Si A = P·D·P⁻¹, e^(At) = P·e^(Dt)·P⁻¹, y e^(Dt) es diagonal con los e^(λᵢt): es la fórmula de los modos, escrita como matriz.
- Pero e^(A+B) = e^A·e^B **solo si A y B conmutan**. Con matrices que no conmutan es falso, y es un error que se comete.

Calcularla con la serie tal cual es la forma más directa, y también la más frágil. La serie de e^(−20), por ejemplo, tiene términos de hasta 4·10⁷ que se cancelan para dar 2·10⁻⁹: el redondeo de los términos grandes (unos 10⁻⁸) se come el resultado. El remedio clásico es **escalar y elevar al cuadrado**: como e^M = (e^(M/2ˢ))^(2ˢ), se divide M por 2ˢ hasta que su norma sea menor que 1/2, se suma la serie (que ahora converge en pocos términos y sin cancelaciones) y se eleva al cuadrado s veces. Es la base de `scipy.linalg.expm`, que en lugar de la serie de Taylor usa un aproximante de Padé de orden variable (el algoritmo de Al-Mohy y Higham, 2009).

```python
def producto(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(len(b))) for j in range(len(b[0]))]
            for i in range(len(a))]


def suma_serie(m, terminos):
    n = len(m)
    total = [[float(i == j) for j in range(n)] for i in range(n)]
    termino = [fila[:] for fila in total]
    for k in range(1, terminos):
        termino = [[x / k for x in fila] for fila in producto(termino, m)]
        total = [[a + b for a, b in zip(fa, fb)] for fa, fb in zip(total, termino)]
    return total


def expm(m, terminos=18):
    """e^M escalando y elevando al cuadrado."""
    norma = max(sum(abs(x) for x in fila) for fila in m)       # norma ∞ (capítulo 8)
    s = max(0, math.ceil(math.log2(norma / 0.5))) if norma > 0 else 0
    e = suma_serie([[x / 2 ** s for x in fila] for fila in m], terminos)
    for _ in range(s):
        e = producto(e, e)
    return e, s


M = [[-20.0]]
print(f"{suma_serie(M, 120)[0][0]:.4g} {expm(M)[0][0][0]:.4g} {math.exp(-20):.4g}")  # => 5.622e-09 2.061e-09 2.061e-09
```

La serie directa, con 120 términos, da 5,6·10⁻⁹, casi el triple del valor de verdad: el resultado es el ruido de redondeo de los términos grandes. Escalando, con 18 términos, sale bien. Con la matriz del RLC el problema es peor, porque las entradas de A·t mezclan escalas: 1/C = 10⁶ y 1/L = 100.

Ahora el caso crítico, R = 200 Ω, donde los modos fallaban:

```python
def escalon_expm(r, t, escalon=1.0):
    e, s = expm([[x * t for x in fila] for fila in matriz_rlc(r)])
    y0 = (0.0, -escalon)
    return [sum(e[i][j] * y0[j] for j in range(2)) + (0.0, escalon)[i] for i in range(2)], s


(i, v), s = escalon_expm(200, 0.5e-3)
w0 = 1 / math.sqrt(L * C)
print(round(v, 4), round(1 - (1 + w0 * 0.5e-3) * math.exp(-w0 * 0.5e-3), 4), s)  # => 0.9596 0.9596 10
print(round(escalon_expm(20, t_pico)[0][1], 4), round(escalon_expm(1000, 0.5e-3)[0][1], 4))  # => 1.7292 0.3903
```

Una sola función para los tres casos: 0,9596 V en el crítico, como la fórmula del capítulo 16 de *Circuitos*, y 1,7292 y 0,3903 V en los otros dos, como los modos. El precio es el coste: unos s productos de matrices de n × n además de la serie, del orden de (s + 18)·2n³ operaciones (aquí, s = 10). Para sistemas grandes y muchos instantes, esto se hace una sola vez (capítulo 26 de *Señales y control*: Ad = e^(A·Ts)) y luego se avanza paso a paso, como verás en la última sección.

## Estabilidad: el signo de la parte real

La fórmula de los modos dice que cada término es e^(λt) = e^(Re λ·t)·(giro), de módulo e^(Re λ·t). Si todas las partes reales son negativas, todo se apaga; si alguna es positiva, ese modo crece sin límite. Esto vale también para las matrices no diagonalizables, donde los bloques de Jordan añaden factores polinómicos, t·e^(λt), t²·e^(λt)…, que la exponencial con Re λ < 0 acaba venciendo.

**Teorema (estabilidad de x′ = A·x).** Todas las soluciones tienden a **0** cuando t → ∞, para cualquier estado inicial, si y solo si todos los autovalores de A tienen parte real negativa. El sistema se llama entonces **asintóticamente estable**.

Para una matriz de 2 × 2 hay un atajo sin calcular autovalores. El producto de los dos autovalores es el determinante y su suma la traza, así que las dos partes reales son negativas si y solo si **traza < 0 y det > 0**. El RLC tiene traza −R/L < 0 y det 1/(LC) > 0: es estable con cualquier R > 0, como dice la física (la resistencia disipa la energía).

El caso frontera, Re λ = 0, merece cuidado, porque ahí las hipótesis importan:

- **LC sin resistencia** (R = 0): λ = ±j·ω₀, oscila para siempre sin crecer ni apagarse. Es **marginalmente estable**: acotado, pero no tiende a cero.
- **Un bloque de Jordan en el cero**, A = [[0, 1], [0, 0]]: los dos autovalores son 0, y sin embargo **x**(t) = (x₁ + t·x₂, x₂) crece sin límite. Un doble integrador (una masa sin rozamiento empujada por una fuerza: la posición integra la velocidad) es así. Con Re λ = 0, los autovalores no bastan: hay que mirar si la matriz es diagonalizable.

```python
for nombre, a in (("LC", matriz_rlc(0)), ("Jordan", [[0.0, 1.0], [0.0, 0.0]])):
    e, _ = expm([[x * 1e-2 for x in fila] for fila in a])     # 10 ms después
    x = [sum(e[i][j] * x0 for j, x0 in enumerate((0.0, 1.0))) for i in range(2)]
    print(nombre, [round(t, 4) + 0.0 for t in x], [round(abs(l), 1) for l in autovalores(a)])
```

```text
LC [0.0051, 0.8623] [10000.0, 10000.0]
Jordan [0.01, 1.0] [0.0, 0.0]
```

El LC, después de 10 ms (casi 16 periodos), sigue en la misma elipse en la que empezó: 0,8623² + (5,1 mA/10 mA)² ≈ 1, con 10 mA = C·ω₀·1 V la amplitud de la corriente; el bloque de Jordan ya ha recorrido 0,01 unidades con velocidad constante, y seguirá alejándose. La figura muestra dónde caen los autovalores del RLC al subir R desde 0: sobre el eje imaginario con R = 0, sobre una semicircunferencia de radio ω₀ mientras son complejos y, a partir de la resistencia crítica, separándose por el eje real.

![Plano complejo de los autovalores del RLC serie, en unidades de 10 000 por segundo, con la parte real de menos 10,5 a 0,5 en horizontal y la imaginaria de menos 1,5 a 1,5 en vertical, a la misma escala. La mitad izquierda, la de los sistemas estables, está sombreada en azul claro. Al subir la resistencia desde 0, los dos autovalores salen de más y menos j en el eje imaginario y recorren en azul una semicircunferencia de radio 1 hacia la izquierda hasta encontrarse en menos 1, con 200 ohmios; a partir de ahí se separan en amarillo por el eje real, uno hacia el origen y otro hacia la izquierda. Puntos marcados: con 20 ohmios, cerca del eje imaginario, en menos 0,1 más y menos 0,995 j; con 200 ohmios, el punto doble en menos 1; con 1000 ohmios, en menos 0,1 y menos 9,9 sobre el eje real.](figures/23-eigenvalue-locus.svg "Los autovalores del RLC al subir R: una semicircunferencia hasta la resistencia crítica y después el eje real")

## El caso discreto: x_{k+1} = A_d·x_k

Un simulador o un microcontrolador no resuelven x′ = A·x en continuo: avanzan a pasos de duración T. Si la entrada es constante en cada paso, la solución exacta de paso a paso es

**x**ₖ₊₁ = A_d·**x**ₖ + **b**_d·Vₖ,   con A_d = e^(A·T)

(y **b**_d = A⁻¹·(A_d − I)·**b** cuando A es invertible). Es el sistema discreto del capítulo 16, **x**ₖ₊₁ = A_d·**x**ₖ, y su estabilidad se lee en los autovalores de A_d: se apaga si todos tienen **módulo** menor que 1. Los autovalores de e^(AT) son los e^(λT) (si A = PDP⁻¹, e^(AT) = P·e^(DT)·P⁻¹), y |e^(λT)| = e^(Re λ·T) < 1 justo cuando Re λ < 0: la discretización exacta convierte el semiplano izquierdo en el interior del círculo unidad, y un sistema estable en continuo sigue siéndolo en discreto, con cualquier T.

No pasa lo mismo con los métodos aproximados. **Euler hacia delante**, **x**ₖ₊₁ = **x**ₖ + T·A·**x**ₖ, usa A_d = I + T·A, de autovalores 1 + λT. Con el RLC de 20 Ω:

```python
for T in (10e-6, 50e-6):
    lam = autovalores(matriz_rlc(20))[0]
    euler, exacto = abs(1 + lam * T), abs(cmath.exp(lam * T))
    atras = abs(1 / (1 - lam * T))
    print(T * 1e6, round(euler, 4), round(exacto, 4), round(atras, 4))
```

```text
10.0 0.995 0.99 0.9853
50.0 1.0724 0.9512 0.8607
```

Con T = 10 µs, Euler hacia delante es estable, aunque se apaga menos que el exacto (0,9950 frente a 0,9900): añade energía que el circuito no tiene. Con T = 50 µs, el módulo pasa de 1 y la simulación **explota**, aunque el circuito sea perfectamente estable: 50 µs es menos de una décima del periodo de 631,5 µs, un paso que parece razonable. **Euler hacia atrás**, **x**ₖ₊₁ = **x**ₖ + T·A·**x**ₖ₊₁, es decir, (I − T·A)·**x**ₖ₊₁ = **x**ₖ, tiene autovalores 1/(1 − λT), de módulo menor que 1 siempre que Re λ < 0: es estable con cualquier paso, a cambio de resolver un sistema lineal en cada uno y de apagar las oscilaciones de más. Por eso SPICE usa métodos implícitos (la regla del trapecio y las fórmulas de Gear, de la familia de Euler hacia atrás), que factorizan en cada paso la matriz del circuito (capítulo 6 y capítulo 4 de *Sistemas eléctricos de potencia*).

![Plano complejo, con la parte real en horizontal y la imaginaria en vertical, de menos 1,45 a 1,45, y la circunferencia unidad en negro. Para el RLC de 20 ohmios y dos pasos, 50 y 100 microsegundos, se marcan los autovalores discretos de tres métodos, cada uno con su conjugado: en azul, los de la discretización exacta, e elevado a lambda T, dentro del círculo, en 0,84 más y menos 0,45 j con 50 microsegundos y en 0,49 más y menos 0,76 j con 100; en amarillo, los de Euler hacia delante, 1 más lambda T, fuera del círculo, en 0,95 más y menos 0,50 j y en 0,90 más y menos 0,99 j; en gris, los de Euler hacia atrás, 1 entre 1 menos lambda T, dentro del círculo y más cerca del centro que los exactos, en 0,78 más y menos 0,37 j y en 0,50 más y menos 0,45 j. Una leyenda arriba a la izquierda indica los tres colores.](figures/23-discrete-eigenvalues.svg "Autovalores de A_d con 50 y 100 µs: el exacto y Euler hacia atrás quedan dentro del círculo unidad; Euler hacia delante se sale")

## Con el ordenador: simular el escalón paso a paso

Para ver la diferencia en una simulación entera, avanza el RLC de 20 Ω desde el reposo con un escalón de 1 V durante 2 ms, con la discretización exacta (A_d y **b**_d calculadas una sola vez) y con Euler hacia delante, y mide el pico de tensión y el periodo:

```python
def inversa_2x2(a):
    det = a[0][0] * a[1][1] - a[0][1] * a[1][0]
    return [[a[1][1] / det, -a[0][1] / det], [-a[1][0] / det, a[0][0] / det]]


def simular(r, T, pasos, metodo):
    a, b = matriz_rlc(r), [1 / L, 0.0]
    if metodo == "exacto":
        ad, _ = expm([[x * T for x in fila] for fila in a])
        ad_menos_i = [[ad[i][j] - (i == j) for j in range(2)] for i in range(2)]
        bd = [sum(fila[j] * b[j] for j in range(2)) for fila in producto(inversa_2x2(a), ad_menos_i)]
    else:
        ad = [[(i == j) + T * a[i][j] for j in range(2)] for i in range(2)]
        bd = [T * x for x in b]
    x, tensiones = [0.0, 0.0], [0.0]
    for _ in range(pasos):
        x = [sum(ad[i][j] * x[j] for j in range(2)) + bd[i] for i in range(2)]
        tensiones.append(x[1])
    return tensiones


def pico_y_periodo(v, T):
    k_pico = max(range(len(v)), key=v.__getitem__)
    subidas = [k for k in range(1, len(v)) if v[k - 1] < 1.0 <= v[k]]
    return round(v[k_pico], 4), round(k_pico * T * 1e6, 1), round((subidas[1] - subidas[0]) * T * 1e6, 1)


T = 1e-6
print(pico_y_periodo(simular(20, T, 2000, "exacto"), T))  # => (1.7292, 316.0, 632.0)
print(pico_y_periodo(simular(20, T, 2000, "euler"), T))  # => (1.7409, 316.0, 631.0)
print(round(max(simular(20, 50e-6, 40, "euler")), 1))  # => 11.0
```

La discretización exacta, con pasos de 1 µs, reproduce el pico de 1,7292 V del capítulo 16 de *Circuitos* en la muestra de 316 µs (la más cercana a los 315,7 µs exactos) y un periodo de 632 µs, el de 631,5 µs que midió ngspice redondeado al paso. Euler hacia delante, con el mismo paso, se pasa en 12 mV, porque inyecta un poco de energía en cada paso; con 50 µs, en 2 ms ha llegado a 11 V en un circuito alimentado con 1 V. El coste de la versión exacta es el mismo que el de Euler en cada paso (una matriz de 2 × 2 por un vector), porque la exponencial se calcula una sola vez: es lo que hacen los observadores del capítulo 26 de *Señales y control*, que llevan A_d y **b**_d como constantes en el firmware.

Una última conexión. Si se mide el estado y se realimenta, V = −K·**x** + referencia, el sistema en lazo cerrado es **x**′ = (A − **b**·K)·**x**: elegir K es **mover los autovalores** de la matriz, que es la realimentación del estado del capítulo 26 de *Señales y control*. Todo el control moderno, y buena parte de lo que verás en *Ecuaciones diferenciales*, se apoya en lo de este capítulo: un sistema lineal es su matriz, y la matriz es sus autovalores y autovectores.

## Resumen

- Un sistema lineal con varias variables de estado se escribe **x**′ = A·**x** (+ **b**·u). En un circuito, el estado son las corrientes de las bobinas y las tensiones de los condensadores; con entrada constante, la respuesta es el equilibrio más una respuesta libre.
- Si A = P·D·P⁻¹, la solución es una suma de **modos** cᵢ·e^(λᵢt)·**p**ᵢ: autovectores que solo crecen o se encogen. Autovalores complejos conjugados dan oscilaciones amortiguadas, de ritmo de caída Re λ y frecuencia Im λ.
- La **exponencial de una matriz**, e^(At) = Σ (At)ᵏ/k!, da la solución **x**(t) = e^(At)·**x**(0) para cualquier A, también no diagonalizable (el RLC crítico). Se calcula escalando y elevando al cuadrado, no con la serie tal cual. e^(A+B) = e^A·e^B solo si A y B conmutan.
- **Estabilidad**: todo se apaga si y solo si todos los autovalores tienen parte real negativa; en 2 × 2, traza < 0 y det > 0. Con Re λ = 0, puede ser marginal (LC) o inestable (bloque de Jordan).
- **Discreto**: con A_d = e^(AT), los autovalores son e^(λT), dentro del círculo unidad si el continuo es estable. Euler hacia delante (I + TA) puede volverse inestable con un paso que parece pequeño; Euler hacia atrás ((I − TA)⁻¹) es estable con cualquier paso.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una matriz de 2 × 2 tiene traza −4 y determinante 13. Sin calcular nada más, ¿el sistema x′ = A·x es estable? ¿Oscila? ¿Con qué frecuencia y en cuánto tiempo se reduce la amplitud a la mitad?</summary>

Traza negativa y determinante positivo: estable. Los autovalores son las raíces de λ² + 4λ + 13 = 0, λ = −2 ± √(4 − 13) = −2 ± 3j. Son complejos, así que oscila, con frecuencia angular 3 rad/s (un periodo de 2π/3 ≈ 2,09 s), y la amplitud cae como e^(−2t): se reduce a la mitad cuando e^(−2t) = 1/2, t = ln 2/2 ≈ 0,35 s. En un periodo cae a e^(−4π/3) ≈ 0,015: está muy amortiguado, apenas se ve una oscilación. El criterio de la traza y el determinante dice si es estable; el discriminante traza²/4 − det (aquí 4 − 13 < 0) dice si oscila.
</details>

<details class="ej" markdown="1">
<summary>2. Comprueba con números que e^(A+B) ≠ e^A·e^B para A = [[0, 1], [0, 0]] y B = [[0, 0], [1, 0]], y que sí coinciden para A y 2A.</summary>

A y B no conmutan: A·B = [[1, 0], [0, 0]] y B·A = [[0, 0], [0, 1]]. Con la función `expm` del capítulo:

```python
A1, B1 = [[0.0, 1.0], [0.0, 0.0]], [[0.0, 0.0], [1.0, 0.0]]
suma = [[a + b for a, b in zip(fa, fb)] for fa, fb in zip(A1, B1)]
izq = expm(suma)[0]
der = producto(expm(A1)[0], expm(B1)[0])
print([[round(x, 4) for x in f] for f in izq], [[round(x, 4) for x in f] for f in der])  # => [[1.5431, 1.1752], [1.1752, 1.5431]] [[2.0, 1.0], [1.0, 1.0]]
doble = [[2 * x for x in f] for f in A1]
tres = expm([[3 * x for x in f] for f in A1])[0]
print([[round(x, 4) for x in f] for f in producto(expm(A1)[0], expm(doble)[0])] == [[round(x, 4) for x in f] for f in tres])  # => True
```

A + B = [[0, 1], [1, 0]] es simétrica de autovalores ±1, y su exponencial tiene cosh 1 = 1,5431 en la diagonal y sinh 1 = 1,1752 fuera. e^A = I + A (porque A² = 0) y e^B = I + B, cuyo producto es [[2, 1], [1, 1]]: otra matriz. En cambio, A y 2A conmutan (cualquier matriz conmuta con sus múltiplos), y e^A·e^(2A) = e^(3A). Por eso e^(As)·e^(At) = e^(A(s+t)) siempre vale: As y At conmutan.
</details>

<details class="ej" markdown="1">
<summary>3. Un simulador de circuitos usa Euler hacia delante con paso fijo. Para el RLC con R = 20 Ω, L = 10 mH y C = 1 µF, ¿cuál es el paso máximo que no hace explotar la simulación? ¿Y si la resistencia fuera de 2 Ω?</summary>

Euler hacia delante es estable si |1 + λT| < 1 para los dos autovalores, λ = −α ± jω_d. El cuadrado del módulo es (1 − αT)² + (ω_d·T)² < 1, que se simplifica a −2αT + (α² + ω_d²)·T² < 0, es decir, T < 2α/(α² + ω_d²) = 2α/ω₀² (porque α² + ω_d² = ω₀²). Con α = R/(2L):

T_máx = 2·(R/2L)/ω₀² = R·C

Con 20 Ω, T_máx = 20 µs (por eso 10 µs funcionaba y 50 µs no). Con 2 Ω, T_máx = 2 µs: cuanto **menos** amortiguado está el circuito, más pequeño tiene que ser el paso, aunque la frecuencia de oscilación sea la misma, porque Euler añade energía en cada paso y solo la resistencia la compensa. Con R = 0 (el LC ideal), ningún paso es estable: |1 ± jω₀T| > 1 siempre. Es la razón práctica de que los simuladores no usen Euler hacia delante: la regla del trapecio conserva exactamente la amplitud de un LC (sus autovalores discretos tienen módulo 1) y Euler hacia atrás la amortigua, pero ninguno de los dos explota.
</details>
