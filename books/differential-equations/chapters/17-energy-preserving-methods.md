# Métodos que conservan la energía

Hasta ahora la pregunta era cuánto se equivoca un método al final de un intervalo. Hay problemas en los que esa pregunta no es la importante: un simulador del sistema solar que integra millones de órbitas, una dinámica molecular que da diez millones de pasos de femtosegundos, un videojuego que corre durante horas a 60 pasos por segundo. Ninguno puede permitirse un paso tan corto que el error sea despreciable. Lo que necesitan es que el error **no se acumule en la misma dirección**: que un planeta no caiga poco a poco al Sol, que la temperatura de un gas simulado no suba sola, que un muelle de un juego no empiece a vibrar cada vez más hasta salir disparado.

En este capítulo vas a ver que los métodos de siempre, Euler y RK4, hacen exactamente eso con un sistema sin pérdidas: Euler le inyecta energía y RK4 se la quita, despacio pero sin parar. Y vas a conocer los métodos que no: el **Euler simpléctico** y el de **Störmer-Verlet**, de orden 1 y 2, con los que la energía oscila sin derivar durante tiempos enormes. La explicación es geométrica, la **conservación del área en el plano de fases**, y la medirás. Al final, la órbita de Kepler durante mil vueltas, la dinámica molecular y los motores de física de los videojuegos.

## El oscilador sin pérdidas: un LC

El RLC de referencia sin resistencia, L = 10 mH y C = 1 µF, es un oscilador ideal: la energía pasa del condensador a la bobina y vuelve, a ω0 = 1/√(LC) = 10⁴ rad/s, sin perderse nunca (capítulo 6). Con la corriente i de la bobina y la tensión v del condensador, sin fuente,

L·i′ = −v,   C·v′ = i,   E = L·i²/2 + C·v²/2 = constante

Integra con un paso de 50 µs (h·ω0 = 0,5, unos trece pasos por periodo: grueso a propósito, para que los efectos se vean en pocas vueltas) y mira la energía, relativa a la inicial, después de 10, 100, 1000 y 10.000 pasos:

```python
import math
from fractions import Fraction

L, C = 10e-3, 1e-6
W0 = 1 / math.sqrt(L * C)
H = 50e-6


def energia(i, v):
    return L * i * i / 2 + C * v * v / 2


def euler(i, v, h):
    return i - h * v / L, v + h * i / C


def rk4(i, v, h):
    def f(i, v):
        return -v / L, i / C

    k1 = f(i, v)
    k2 = f(i + h / 2 * k1[0], v + h / 2 * k1[1])
    k3 = f(i + h / 2 * k2[0], v + h / 2 * k2[1])
    k4 = f(i + h * k3[0], v + h * k3[1])
    return (i + h / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]),
            v + h / 6 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]))


def evolucion(metodo, h, controles, inicio=(0.0, 1.0)):
    """Energía relativa a la inicial tras cada número de pasos de `controles`."""
    i, v = inicio
    e0, salida = energia(i, v), []
    for n in range(1, max(controles) + 1):
        i, v = metodo(i, v, h)
        if n in controles:
            salida.append(energia(i, v) / e0)
    return salida


print(round(H * W0, 6))  # => 0.5
for metodo in (euler, rk4):
    print(metodo.__name__, [f"{e:.4g}" for e in evolucion(metodo, H, (10, 100, 1000))])
print([f"{e:.3g}" for e in evolucion(rk4, H, (10000,))])  # => ['0.122']
```

```text
euler ['9.313', '4.909e+09', '8.129e+96']
rk4 ['0.9979', '0.9792', '0.8104']
```

Euler multiplica la energía por 9 en diez pasos y por 10⁹⁶ en mil: el condensador «se carga solo». RK4 es incomparablemente mejor, pero tras 10.000 pasos (unos 800 periodos) le queda el 12 % de la energía: el circuito parece tener una resistencia que no existe. Los dos efectos tienen la misma raíz, la que viste con la ecuación de prueba en el capítulo 16. El LC tiene autovalores ±i·ω0, sobre el eje imaginario, y cada método multiplica su modo por R(±i·h·ω0) en cada paso. Para Euler, |1 + i·0,5|² = 1,25: la energía crece un 25 % por paso. Para RK4, |R(0,5·i)|² = 1 − (hω)⁶/72 + (hω)⁸/576 ≈ 0,99979: pierde un 0,02 % por paso, que en diez mil pasos es casi todo. Un método cuya región de estabilidad no contiene el eje imaginario (Euler) amplifica las oscilaciones; uno que lo contiene por dentro (RK4, hasta ±2,83) las amortigua. Ninguno las deja como están.

## Euler simpléctico y Störmer-Verlet

Un cambio mínimo en Euler lo arregla: actualizar primero la corriente con la tensión vieja, y luego la tensión **con la corriente nueva**:

i_(n+1) = i_n − h·v_n/L,   v_(n+1) = v_n + h·i_(n+1)/C

Es el **Euler simpléctico** (o semiimplícito, o de Euler-Cromer): sigue siendo explícito, cuesta lo mismo y es de orden 1. Su versión simétrica es el método de **Störmer-Verlet**, también llamado *leapfrog* (salto de rana): medio paso de una variable, un paso entero de la otra y otro medio paso de la primera. Carl Størmer lo usó a principios del siglo XX para calcular las trayectorias de las partículas que producen las auroras, y Loup Verlet lo popularizó en 1967 en sus simulaciones de dinámica molecular del argón. Es de orden 2 y necesita una evaluación de la fuerza por paso (la del final de un paso sirve para el principio del siguiente).

```python
def euler_simplectico(i, v, h):
    i = i - h * v / L
    return i, v + h * i / C


def verlet(i, v, h):
    i = i - h / 2 * v / L
    v = v + h * i / C
    return i - h / 2 * v / L, v


for metodo in (euler_simplectico, verlet):
    print(metodo.__name__, [f"{e:.4g}" for e in evolucion(metodo, H, (10, 100, 1000, 10000))])
```

```text
euler_simplectico ['1.281', '0.8765', '1.221', '1.285']
verlet ['0.9445', '0.9955', '0.9889', '0.945']
```

La energía no está bien en ningún instante concreto (con el Euler simpléctico, un 28 % por encima a los 10 pasos), pero **no deriva**: tras 10.000 pasos está donde estaba tras 10. Con Verlet oscila unos pocos por ciento por debajo del valor correcto. Con pasos finos, mucho menos (ejercicio 1).

![Plano de fases del oscilador en variables normalizadas, con la corriente en horizontal y la tensión en vertical, de −2,2 a 2,2 en los dos ejes, y la circunferencia de radio 1 de la solución exacta en gris discontinuo. Cuatro trayectorias desde (0, 1), con el h·ω0 = 0,5 del texto: la de Euler, en amarillo, una espiral que se abre y sale del dibujo en unos diez pasos; la de RK4, en gris, una espiral que se cierra muy despacio y en 3000 pasos llena un anillo gris entre el radio 1 y el 0,73; la del Euler simpléctico, en azul, una elipse inclinada cuyo radio va de 0,89 a 1,15, recorrida una y otra vez sin abrirse ni cerrarse; y la de Verlet, en negro, otra curva cerrada casi encima de la circunferencia, con el radio entre 0,97 y 1.](figures/17-ode-oscillator-phase.svg "En el plano de fases, Euler se escapa en espiral, RK4 cae al centro y los métodos simplécticos dan vueltas a una curva cerrada")

## Por qué: el área en el plano de fases

Para un sistema lineal, un paso de cualquiera de estos métodos es multiplicar el estado por una matriz M de 2×2, y |det M| es el factor por el que el paso multiplica las **áreas** del plano de fases (capítulo 7 de *Álgebra lineal*). Un círculo de condiciones iniciales se convierte, paso a paso, en una elipse de área det M veces mayor. Calcula M aplicando cada método a los dos vectores de la base, con las variables normalizadas para que la matriz no mezcle amperios y voltios:

```python
def det_paso(metodo, h):
    """det de la matriz de un paso, en las variables (√L·i, √C·v)."""
    columnas = [metodo(*inicio, h) for inicio in ((1 / math.sqrt(L), 0.0), (0.0, 1 / math.sqrt(C)))]
    (a, c), (b, d) = [(math.sqrt(L) * i, math.sqrt(C) * v) for i, v in columnas]
    return a * d - b * c


print([round(det_paso(m, H), 6) for m in (euler, rk4, euler_simplectico, verlet)])  # => [1.25, 0.99979, 1.0, 1.0]
```

Euler agranda las áreas un 25 % por paso, RK4 las encoge un 0,02 % (su |R|², el mismo factor que la energía), y los dos métodos simplécticos las conservan **exactamente**. No es casualidad: la solución exacta las conserva. En un sistema hamiltoniano sin rozamiento (el LC, el péndulo, un planeta), el flujo de la ecuación conserva el área del plano de fases: es el **teorema de Liouville**, la versión geométrica de que la energía no se va a ningún sitio. Un método que conserva el área (en más dimensiones, la forma simpléctica: el nombre viene de ahí) es **simpléctico**.

La demostración, para el Euler simpléctico en cualquier sistema de la forma q′ = p, p′ = F(q) (el péndulo, el LC, un muelle no lineal), es corta. El paso es la composición de dos transformaciones: primero p ← p + h·F(q), que mueve cada punto en vertical una cantidad que solo depende de su q; después q ← q + h·p, que lo mueve en horizontal una cantidad que solo depende de su p. Las dos son **cizallas**: su jacobiano es triangular con unos en la diagonal, de determinante 1, y el determinante de la composición es el producto. Verlet son tres cizallas, y conserva el área por lo mismo. Euler y RK4, no: mueven q y p a la vez con información del mismo instante.

El área se conserva también en un sistema no lineal. Toma un círculo de 400 condiciones iniciales del péndulo de referencia (L = 1 m, g = 9,81 m/s²) alrededor de θ = 1 rad, aplícale 60 pasos de 50 ms de cada método a cada punto y mide el área del polígono con la fórmula del cordón (*shoelace*):

```python
G = 9.81                                     # m/s², con L = 1 m


def aceleracion(theta):
    return -G * math.sin(theta)


def pendulo_euler(th, w, h):
    return th + h * w, w + h * aceleracion(th)


def pendulo_simplectico(th, w, h):
    w = w + h * aceleracion(th)
    return th + h * w, w


def pendulo_verlet(th, w, h):
    w = w + h / 2 * aceleracion(th)
    th = th + h * w
    return th, w + h / 2 * aceleracion(th)


def pendulo_rk4(th, w, h):
    def f(a, b):
        return b, aceleracion(a)

    k1 = f(th, w)
    k2 = f(th + h / 2 * k1[0], w + h / 2 * k1[1])
    k3 = f(th + h / 2 * k2[0], w + h / 2 * k2[1])
    k4 = f(th + h * k3[0], w + h * k3[1])
    return (th + h / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]),
            w + h / 6 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]))


def area(puntos):
    pares = zip(puntos, puntos[1:] + puntos[:1])
    return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in pares)) / 2


N = 400
mancha = [(1 + 0.2 * math.cos(2 * math.pi * k / N), 0.6 * math.sin(2 * math.pi * k / N))
          for k in range(N)]
for metodo in (pendulo_euler, pendulo_rk4, pendulo_simplectico):
    puntos = mancha
    for _ in range(60):
        puntos = [metodo(th, w, 0.05) for th, w in puntos]
    print(metodo.__name__, round(area(puntos) / area(mancha), 5))
```

```text
pendulo_euler 2.29186
pendulo_rk4 0.99999
pendulo_simplectico 1.0
```

En tres segundos simulados, Euler ha agrandado la mancha un 129 %; el método simpléctico la ha deformado (el péndulo va más deprisa abajo que arriba) sin cambiar su área. RK4 apenas la toca en este tiempo, pero la toca, siempre hacia abajo.

![Plano de fases del péndulo, con el ángulo θ de −1,5 a 1,5 rad en horizontal y la velocidad angular de −6 a 1 rad/s en vertical. En gris, arriba a la derecha, la mancha inicial: una elipse de condiciones iniciales centrada en θ = 1 rad, ω = 0, de semiejes 0,2 rad y 0,6 rad/s. Después de 60 pasos de 50 ms, en azul, la mancha transformada por el Euler simpléctico: una gota alargada en vertical entre θ = −1 y −0,74 rad y ω = −2,7 y −0,75 rad/s, con la misma área (factor 1,00). En amarillo, la que da Euler: una media luna mucho más grande y más abajo, entre ω = −5,6 y −3 rad/s, porque el péndulo ha ganado energía, con un área 2,29 veces la inicial.](figures/17-ode-pendulum-area.svg "La misma mancha de condiciones iniciales tras 3 s: el método simpléctico la deforma sin cambiar su área; Euler la hincha")

### La energía que sí se conserva

Conservar el área no es conservar la energía: con el Euler simpléctico, la energía del LC oscilaba casi un 30 %. Pero conserva **otra** cantidad muy parecida. Para el oscilador escrito como q′ = p, p′ = −q (ω = 1), el Euler simpléctico p ← p − h·q, q ← q + h·p conserva exactamente K = p² + q² − h·q·p, una energía modificada que se diferencia de la verdadera en un término de orden h. Se comprueba sin una sola aproximación, con fracciones:

```python
def oscilador_simplectico(q, p, h):
    p = p - h * q
    return q + h * p, p


q, p, h = Fraction(1), Fraction(0), Fraction(1, 2)


def k_modificada(q, p):
    return p * p + q * q - h * q * p


inicial = k_modificada(q, p)
for _ in range(40):
    q, p = oscilador_simplectico(q, p, h)
print(k_modificada(q, p) == inicial, float(p * p + q * q))  # => True 1.0243967993760605
```

Tras 40 pasos, K vale exactamente lo mismo que al principio, mientras que la energía verdadera (p² + q², que empezó en 1) vale 1,024, y en otros pasos se aleja más. Como K es constante y es una elipse en el plano (q, p), la trayectoria numérica se queda para siempre sobre esa elipse: la de la figura de antes. El resultado general es un teorema (del análisis de errores hacia atrás, de Benettin y Giorgilli, Hairer y Lubich, a mediados de los años 90) que aquí solo se enuncia: un método simpléctico de orden p, aplicado con **paso fijo** a un sistema hamiltoniano con H suficientemente regular, conserva una energía modificada H̃ = H + O(h^p) durante un tiempo que crece exponencialmente al reducir h. Por eso la energía verdadera oscila con una amplitud O(h^p) y no deriva.

## El péndulo durante mucho tiempo

Con el péndulo no lineal, desde 2 rad (115°, una oscilación muy amplia), pasos de 50 ms y 10⁵ pasos, más de una hora simulada:

```python
def energia_pendulo(th, w):
    return w * w / 2 - G * math.cos(th)


def deriva(metodo, h, controles, inicio=(2.0, 0.0)):
    th, w = inicio
    e0, salida, peor = energia_pendulo(th, w), [], 0.0
    for n in range(1, max(controles) + 1):
        th, w = metodo(th, w, h)
        relativa = (energia_pendulo(th, w) - e0) / abs(e0)
        peor = max(peor, abs(relativa))
        if n in controles:
            salida.append(f"{relativa:.1e}")
    return salida, f"{peor:.1e}"


for metodo in (pendulo_rk4, pendulo_verlet):
    print(metodo.__name__, *deriva(metodo, 0.05, (1000, 10000, 100000)))
```

```text
pendulo_rk4 ['-3.5e-04', '-3.6e-03', '-3.6e-02'] 3.6e-02
pendulo_verlet ['-1.5e-02', '-1.8e-03', '1.4e-05'] 1.6e-02
```

El error de energía de RK4 crece **proporcionalmente al tiempo**: diez veces más pasos, diez veces más error, siempre hacia abajo. El de Verlet es mayor al principio (un método de orden 2 frente a uno de orden 4), pero en 10⁵ pasos nunca pasa de un 1,6 %, y el valor en un instante concreto depende de en qué punto de su oscilación lo pilles. Con suficiente tiempo, el método de orden más bajo gana, y con cuatro veces menos evaluaciones de la fuerza.

![Gráfica del error relativo de la energía del péndulo desde 2 rad frente al tiempo, de 0 a 5000 s, con pasos de 50 ms, en tanto por ciento de −4 % a 1 %. El de RK4, en gris, es una recta que baja desde 0 hasta −3,6 % a los 5000 s. El de Verlet, en azul, es una banda (el mínimo y el máximo de cada tramo de 25 s) que va de −1,6 % a +0,08 % durante todo el tiempo, sin tendencia: hacia los 2200 s la recta de RK4 sale de la banda por debajo y ya no vuelve.](figures/17-ode-pendulum-energy.svg "La energía con RK4 deriva sin parar; con Verlet oscila dentro de una banda fija")

## Verlet: orden 2 y reversible

El orden de los dos métodos simplécticos, medido en el ángulo del péndulo en t = 2 s frente a una solución de referencia con RK4 y pasos de 0,1 ms:

```python
def angulo(metodo, h, t_fin=2.0):
    th, w = 2.0, 0.0
    for _ in range(round(t_fin / h)):
        th, w = metodo(th, w, h)
    return th


referencia = angulo(pendulo_rk4, 1e-4)
for metodo in (pendulo_simplectico, pendulo_verlet):
    errores = [abs(angulo(metodo, h) - referencia) for h in (0.01, 0.005, 0.0025)]
    print(metodo.__name__, [round(a / b, 2) for a, b in zip(errores, errores[1:])])
```

```text
pendulo_simplectico [1.99, 2.0]
pendulo_verlet [4.0, 4.0]
```

Verlet tiene otra propiedad que comparte con la física: es **reversible en el tiempo**. Si das N pasos, cambias el signo de la velocidad y das otros N, vuelves exactamente al principio, salvo el redondeo. La razón es la simetría de la fórmula: un paso con −h deshace un paso con h. RK4 no la tiene:

```python
for metodo in (pendulo_rk4, pendulo_verlet):
    th, w = 2.0, 0.0
    for _ in range(1000):
        th, w = metodo(th, w, 0.05)
    w = -w
    for _ in range(1000):
        th, w = metodo(th, w, 0.05)
    print(metodo.__name__, f"{abs(th - 2.0):.0e}")
```

```text
pendulo_rk4 4e-04
pendulo_verlet 2e-14
```

## Una órbita de Kepler, mil vueltas

La órbita del capítulo 15, ahora con excentricidad 0,5 (con 0,9 un paso fijo no tiene sentido) y 200 pasos por vuelta, durante mil vueltas. Además de la energía, mira el **momento angular** L = x·vy − y·vx, que en una fuerza central también se conserva (es la segunda ley de Kepler: el radio barre áreas iguales en tiempos iguales):

```python
EXC = 0.5


def gravedad(x, y):
    r = math.sqrt(x * x + y * y)
    return -x / (r * r * r), -y / (r * r * r)


def kepler_verlet(s, h):
    x, y, vx, vy = s
    ax, ay = gravedad(x, y)
    vx, vy = vx + h / 2 * ax, vy + h / 2 * ay
    x, y = x + h * vx, y + h * vy
    ax, ay = gravedad(x, y)
    return x, y, vx + h / 2 * ax, vy + h / 2 * ay


def kepler_rk4(s, h):
    def f(s):
        return (s[2], s[3], *gravedad(s[0], s[1]))

    k1 = f(s)
    k2 = f(tuple(a + h / 2 * b for a, b in zip(s, k1)))
    k3 = f(tuple(a + h / 2 * b for a, b in zip(s, k2)))
    k4 = f(tuple(a + h * b for a, b in zip(s, k3)))
    return tuple(a + h / 6 * (b1 + 2 * b2 + 2 * b3 + b4) for a, b1, b2, b3, b4 in zip(s, k1, k2, k3, k4))


def energia_orbita(x, y, vx, vy):
    return (vx * vx + vy * vy) / 2 - 1 / math.sqrt(x * x + y * y)


def momento(x, y, vx, vy):
    return x * vy - y * vx


S0 = (1 - EXC, 0.0, 0.0, math.sqrt((1 + EXC) / (1 - EXC)))
PASOS = 200
for metodo in (kepler_rk4, kepler_verlet):
    s, peor = S0, 0.0
    for vuelta in range(1, 1001):
        for _ in range(PASOS):
            s = metodo(s, 2 * math.pi / PASOS)
        peor = max(peor, abs(energia_orbita(*s) / energia_orbita(*S0) - 1))
        if vuelta in (10, 100, 1000):
            print(metodo.__name__, vuelta, f"{energia_orbita(*s) / energia_orbita(*S0) - 1:.1e}",
                  f"{momento(*s) / momento(*S0) - 1:.0e}")
    print(f"{peor:.1e}")
```

```text
kepler_rk4 10 9.3e-06 -1e-06
kepler_rk4 100 9.3e-05 -1e-05
kepler_rk4 1000 9.3e-04 -1e-04
9.3e-04
kepler_verlet 10 -1.5e-03 -3e-15
kepler_verlet 100 -2.6e-03 3e-14
kepler_verlet 1000 -2.7e-03 -1e-13
2.7e-03
```

Otra vez RK4 empieza mucho mejor y deriva proporcionalmente al tiempo (la energía relativa crece porque la energía de la órbita es negativa: el planeta se aleja poco a poco, la órbita se agranda); con diez veces más vueltas, a los 10.000 años del planeta habría superado a Verlet. Verlet se queda en una banda de unas milésimas. Y el momento angular se conserva **hasta el redondeo**: 10⁻¹³ tras 200.000 pasos. Se ve por qué con la estructura del paso: en el «salto» (x ← x + h·v), el desplazamiento es paralelo a **v** y x·vy − y·vx no cambia; en la «patada» (v ← v + h·a), la aceleración es paralela a **r** y tampoco cambia. Verlet conserva exactamente cualquier invariante cuadrático de este tipo que respete cada subpaso. RK4 no conserva ni eso.

Lo que Verlet no hace bien es la **fase**: la órbita numérica tiene un periodo un poco distinto y su eje gira despacio (una precesión que no existe). La forma de la órbita está bien; dónde está el planeta en ella, cada vez menos. Y un aviso: todas estas propiedades exigen **paso fijo**. Si cambias h según el error, como en el capítulo 15, el método deja de ser simpléctico y la deriva vuelve (ejercicio 2). Para las órbitas muy excéntricas, donde el paso fijo es un desperdicio, hay técnicas que cambian la variable del tiempo para que un paso fijo en la nueva variable sea corto en el perihelio, pero quedan fuera de este libro.

## Dinámica molecular y motores de física

La **dinámica molecular** simula un fluido, una proteína o un cristal integrando las ecuaciones de Newton de miles o millones de átomos, con fuerzas entre pares (Lennard-Jones, electrostática). El paso está limitado por la vibración más rápida (un enlace con hidrógeno vibra con periodos de unos 10 fs, así que el paso típico es de 1 a 2 fs), y una simulación de un microsegundo son cientos de millones de pasos. La energía total del sistema es la temperatura: un integrador que la derive calienta o enfría el sistema solo. Por eso el integrador estándar es el **velocity Verlet**, el de este capítulo: una evaluación de las fuerzas (lo caro) por paso, orden 2, simpléctico y reversible.

Los **motores de física de los videojuegos** tienen el problema al revés: el paso lo fija el juego (1/60 s, o un submúltiplo), no la precisión. La regla es que nada explote durante horas de partida, aunque el error sea grande. El integrador habitual es el Euler simpléctico (que en ese mundo se llama Euler semiimplícito): primero la velocidad con las fuerzas, luego la posición con la velocidad nueva. Glenn Fiedler lo explicaba así en su conocida serie *Integration Basics* (Gaffer On Games), y señalaba que es lo que usa la mayoría de los motores comerciales. Thomas Jakobsen popularizó en 2001 (*Advanced Character Physics*, presentado en la GDC, sobre la física de los personajes de *Hitman*) la variante de Verlet que guarda posiciones en lugar de velocidades, con la que las restricciones de distancia (telas, cuerdas, esqueletos) se imponen moviendo puntos.

## Con el ordenador: un muelle a 60 Hz

Un objeto de 1 kg colgado de un muelle en un juego que integra a 60 pasos por segundo. ¿Qué rigidez aguanta cada método? En la ecuación de prueba con λ = ±i·ω, el Euler simpléctico tiene como matriz de un paso [[1, h], [−h·ω², 1 − h²·ω²]], de determinante 1 y traza 2 − h²·ω². Sus autovalores tienen módulo 1 mientras la traza esté entre −2 y 2, es decir, mientras **h·ω < 2**. Por encima, uno de ellos es real y mayor que 1 en valor absoluto: el muelle explota. Euler explícito, con su factor 1 + h²·ω² en la energía por paso, explota con cualquier rigidez.

```python
H_JUEGO, MASA = 1 / 60, 1.0
K_MAX = MASA * (2 / H_JUEGO) ** 2
print(round(K_MAX), "N/m")  # => 14400 N/m


def muelle(k, metodo, segundos):
    """Amplitud máxima de la posición, partiendo de 10 cm, tras `segundos` de juego."""
    x, v, w2, peor = 0.1, 0.0, k / MASA, 0.0
    for _ in range(round(segundos / H_JUEGO)):
        if metodo == "euler":
            x, v = x + H_JUEGO * v, v - H_JUEGO * w2 * x
        else:
            v = v - H_JUEGO * w2 * x
            x = x + H_JUEGO * v
        peor = max(peor, abs(x))
    return peor


for k in (100.0, 14000.0, 14500.0):
    print(k, [f"{muelle(k, m, 60.0):.3g}" for m in ("euler", "simplectico")])
```

```text
100.0 ['2.47e+20', '0.1']
14000.0 ['inf', '0.6']
14500.0 ['inf', '1.23e+260']
```

Con un muelle blando de 100 N/m (una oscilación de 1,6 Hz, unos 38 pasos por periodo), Euler explícito convierte los 10 cm iniciales en 2,5·10²⁰ m en un minuto de juego (con 14.000 N/m, en infinito: se desborda la coma flotante); el simpléctico se queda en 10 cm. Con 14.000 N/m (h·ω = 1,97, justo por debajo del límite) el simpléctico sigue estable, aunque la oscilación numérica ya no se parece a la real: llega a 60 cm, porque cerca del límite la energía modificada está muy lejos de la verdadera. Con 14.500 N/m explota: 10²⁶⁰ m. Por eso los motores no simulan los muelles muy rígidos como muelles, sino como **restricciones** que se resuelven en cada paso, o dividen el paso (subpasos) cuando un objeto lo necesita: es el mismo límite de estabilidad del capítulo 16, ahora en el eje imaginario.

## Resumen

- En un sistema **sin pérdidas**, Euler añade energía (|R(i·hω)| > 1) y RK4 la quita (|R| < 1): el error crece en la misma dirección en cada paso y la energía **deriva** proporcionalmente al tiempo.
- El **Euler simpléctico** (la velocidad primero, la posición con la velocidad nueva) y **Störmer-Verlet** (medio paso, paso, medio paso) son explícitos, de orden 1 y 2, con una evaluación de la fuerza por paso, y su energía **oscila sin derivar**.
- El flujo de un sistema hamiltoniano **conserva el área** del plano de fases (Liouville). Los métodos **simplécticos** también: su paso es una composición de cizallas de determinante 1. Euler multiplica el área por 1 + (hω)² en el oscilador; RK4, por algo menor que 1.
- Un método simpléctico con paso fijo conserva exactamente una **energía modificada** H̃ = H + O(h^p) (en el oscilador, K = p² + q² − h·q·p, comprobada con fracciones), y por eso la energía verdadera queda acotada durante tiempos enormes.
- **Verlet** es de orden 2, **reversible** y conserva exactamente el **momento angular** en una fuerza central. RK4 es más preciso a corto plazo; con suficiente tiempo, Verlet gana. Todo exige **paso fijo**.
- Es el integrador de la **dinámica molecular** (velocity Verlet) y, como Euler semiimplícito, de los **motores de física** de los videojuegos, donde el límite de estabilidad h·ω < 2 decide qué muelles se pueden simular.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Con el LC y Verlet, ¿cómo cambia la amplitud de la oscilación de la energía si divides el paso entre 10? ¿Y con el Euler simpléctico? Explica la diferencia con el orden de cada método.</summary>

La amplitud de la oscilación de la energía es la diferencia entre la energía modificada que el método conserva y la verdadera, de orden h^p. Con Verlet (p = 2), dividir el paso entre 10 debería dividirla entre 100; con el Euler simpléctico (p = 1), entre 10:

```python
def amplitud(metodo, h, pasos):
    i, v, e0, peor = 0.0, 1.0, energia(0.0, 1.0), 0.0
    for _ in range(pasos):
        i, v = metodo(i, v, h)
        peor = max(peor, abs(energia(i, v) / e0 - 1))
    return peor


for metodo in (euler_simplectico, verlet):
    a, b = amplitud(metodo, H, 2000), amplitud(metodo, H / 10, 20000)
    print(metodo.__name__, f"{a:.3g}", f"{b:.3g}", round(a / b))
```

```text
euler_simplectico 0.333 0.0256 13
verlet 0.0625 0.000625 100
```

Verlet pasa de un 6,25 % a un 0,0625 %, cien veces menos. El Euler simpléctico, de un 33 % a un 2,6 %, trece veces menos y no diez. Con la energía modificada de la sección anterior se explica exactamente: en variables normalizadas (ω·h = x), el método conserva K = p² + q² − x·q·p, una elipse sobre la que p² + q² varía entre K/(1 + x/2) y K/(1 − x/2). Desde E = K = 1, el exceso máximo es (x/2)/(1 − x/2): 1/3 con x = 0,5 y 0,0256 con x = 0,05. Para pasos pequeños es casi x/2, proporcional a h, y el cociente tiende a 10. En los dos métodos la amplitud no crece con el tiempo: tras 2000 o 20.000 pasos es la misma.
</details>

<details class="ej" markdown="1">
<summary>2. Rompe la simplecticidad: integra el péndulo desde 2 rad con Verlet, pero alternando el paso entre 0,04 y 0,06 s según el signo de la velocidad (más corto cuando baja, más largo cuando sube). Compara la energía tras 10⁵ pasos con la de Verlet con paso fijo de 0,05 s.</summary>

Cada paso de Verlet, con el h que sea, es simpléctico; lo que deja de serlo es la elección de h según el estado, porque la composición de pasos con h dependiente del punto ya no es una composición de cizallas (el h cambia de un punto a otro de la mancha).

```python
def verlet_paso_variable(th, w, h):
    return pendulo_verlet(th, w, 0.04 if w < 0 else 0.06)


for metodo in (pendulo_verlet, verlet_paso_variable):
    print(metodo.__name__, *deriva(metodo, 0.05, (1000, 10000, 100000)))
```

```text
pendulo_verlet ['-1.5e-02', '-1.8e-03', '1.4e-05'] 1.6e-02
verlet_paso_variable ['6.6e-04', '5.3e-03', '2.2e-02'] 2.4e-02
```

Con el paso variable, la energía **deriva**: 6,6·10⁻⁴ a los mil pasos, 5,3·10⁻³ a los diez mil y 2,2·10⁻² a los cien mil, creciendo casi en proporción al tiempo, como con RK4, y siempre hacia arriba. Al principio es incluso más precisa que la de paso fijo (los pasos son de media iguales y el error de cada uno es menor en la mitad del recorrido), pero ya no está acotada. Un control de paso adaptativo como el del capítulo 15 hace lo mismo: elige h según el estado.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: ngspice simula un LC con el trapecio (su método por defecto). Comprueba con el mismo paso de 50 µs que el trapecio conserva la energía del LC exactamente, salvo el redondeo, durante 10.000 pasos. ¿Es simpléctico? ¿Qué error comete entonces?</summary>

El trapecio sobre un sistema lineal x′ = A·x es x_(n+1) = (I − hA/2)⁻¹(I + hA/2)·x_n, el mismo paso que la **regla del punto medio implícita**, que es simpléctica y conserva exactamente cualquier invariante cuadrático (y la energía del LC lo es). En la ecuación de prueba, |R(i·y)| = |1 + iy/2|/|1 − iy/2| = 1 exactamente, como viste en el capítulo 17 de *Circuitos*.

```python
def trapecio(i, v, h):
    a, b = h / (2 * L), h / (2 * C)          # (I − hA/2)·x_n+1 = (I + hA/2)·x_n
    ri, rv = i - a * v, v + b * i
    det = 1 + a * b
    return (ri - a * rv) / det, (rv + b * ri) / det


print(abs(evolucion(trapecio, H, (10000,))[0] - 1) < 1e-12)  # => True
i, v = 0.0, 1.0
for _ in range(round(2 * math.pi / W0 / H * 25)):           # 25 periodos
    i, v = trapecio(i, v, H)
print(round(v, 3))  # => -0.996
```

La energía se conserva hasta el redondeo. El error está en la **fase**: tras 25 periodos de la solución real, la tensión debería volver a 1 V y vale casi −1 V, media oscilación de retraso, porque la frecuencia numérica es un 2 % menor (el capítulo 17 de *Circuitos* midió ese retraso de fase por paso). Para un oscilador en SPICE, la amplitud es fiable con el trapecio aunque el paso sea grueso; la frecuencia, no: hay que darle un `tmax` corto frente al periodo.
</details>
