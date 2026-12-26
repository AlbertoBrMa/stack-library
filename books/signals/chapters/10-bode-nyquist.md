# Bode y Nyquist

El capítulo 23 de *Circuitos* dibujó el Bode de un RC midiendo y calculando punto a punto, y el 18 de *Electrónica analógica* leyó en él los márgenes de un operacional. Este capítulo va por debajo: de dónde sale la forma de un Bode, cómo se **dibuja a mano** a partir de los polos y ceros (en un minuto y con un error de pocos decibelios), qué tienen de especial los ceros en el semiplano derecho y los **retardos**, que añaden fase sin tocar el módulo, y qué es el **diagrama de Nyquist**, la otra forma de dibujar la respuesta en frecuencia, que es la que contesta de verdad a la pregunta de si un lazo será estable.

Al terminar sabrás construir el Bode del motor de referencia por piezas y compararlo con el análisis AC de ngspice, dibujar su Nyquist, entender el criterio de Nyquist con un ejemplo que se comprueba contando raíces, y medir un punto de la respuesta en frecuencia con el osciloscopio en modo XY. Los márgenes de estabilidad de un lazo de control, que se leen en estas mismas gráficas, son el tema del capítulo 21.

## De H(s) a la respuesta en frecuencia

Si a un sistema estable se le aplica una senoide de pulsación ω, cuando el transitorio se apaga la salida es otra senoide de la misma pulsación, con la amplitud multiplicada por |H(jω)| y desplazada un ángulo arg H(jω). Es la razón por la que se evalúa H(s) en el eje imaginario: e^(jωt) es una de las exponenciales e^(st) que el sistema solo escala (capítulo 8), con s = jω. El par de funciones |H(jω)| y arg H(jω) es la **respuesta en frecuencia**, y el **diagrama de Bode** la dibuja en dos gráficas con la frecuencia en escala logarítmica: el módulo en decibelios (20·log10|H|) y la fase en grados.

Hay una condición escondida: el sistema tiene que ser **estable**. Si tiene un polo en el semiplano derecho, el transitorio no se apaga nunca, y H(jω) sigue siendo un número que se puede calcular pero que no se puede medir: no hay régimen permanente que medir. Para un lazo inestable, el Bode de la planta en lazo abierto sigue siendo útil (es justo lo que usa el criterio de Nyquist), pero el del lazo cerrado no describe nada que ocurra en la mesa.

Las dos escalas logarítmicas no son un capricho. La frecuencia en décadas permite ver en la misma gráfica 1 Hz y 100 kHz. Y el módulo en decibelios convierte productos en sumas: si H = H1·H2, entonces 20·log|H| = 20·log|H1| + 20·log|H2|, y la fase es la suma de las fases. Como H(s) factorizada es un producto de factores sencillos (una constante, polos, ceros), **el Bode de cualquier sistema es la suma de los Bode de sus factores**. Esa es la idea que permite dibujarlo a mano.

## Los ladrillos: un polo, un cero, un integrador

Cuatro factores bastan para construir casi cualquier Bode. Escritos con la frecuencia de corte ωc a la vista:

- **Una constante K**: una recta horizontal en 20·log|K| dB; fase 0° (o −180° si K es negativa).
- **Un polo real**, 1/(1 + s/ωc): por debajo de ωc, módulo 0 dB y fase 0°; por encima, una recta que baja **20 dB por década** y fase −90°. En ωc, −3 dB y −45°.
- **Un cero real**, (1 + s/ωc): lo mismo, al revés: sube 20 dB por década y la fase llega a +90°.
- **Un integrador**, 1/s: una recta que baja 20 dB por década en todo el rango y cruza 0 dB en ω = 1 rad/s, con fase constante de −90°. (Un derivador, s, lo mismo hacia arriba con +90°).

Las rectas se llaman **asíntotas**, y el Bode asintótico (las rectas en vez de las curvas) se equivoca muy poco: el error del módulo es máximo en la propia ωc, 3 dB, y a una octava (el doble o la mitad de ωc) ya es de 1 dB. La fase se reparte a lo largo de dos décadas: es de unos 5,7° una década antes de ωc, −45° en ωc y unos 84° de su valor final una década después.

```python
import cmath
import math

def db(h):
    return 20 * math.log10(abs(h))

def fase(h):
    return math.degrees(cmath.phase(h))

polo = lambda w, wc: 1 / (1 + 1j * w / wc)
for k in (0.1, 0.5, 1, 2, 10):
    h = polo(k, 1.0)
    print(k, round(db(h), 2), round(fase(h), 1))
```

```text
0.1 -0.04 -5.7
0.5 -0.97 -26.6
1 -3.01 -45.0
2 -6.99 -63.4
10 -20.04 -84.3
```

La regla para dibujar la fase a mano: 0° hasta una década antes de ωc, una recta hasta −90° una década después, pasando por −45° en ωc. Se equivoca como mucho unos 6°.

## El segundo orden: la resonancia

Una pareja de polos complejos no se puede separar en dos factores reales. Su factor, ωn²/(s² + 2ζωn·s + ωn²), tiene asíntotas sencillas (0 dB por debajo de ωn, −40 dB por década por encima, fase de 0° a −180°), pero cerca de ωn su forma depende de ζ: con poco amortiguamiento hay un **pico de resonancia**, y la fase cae de golpe:

- En ω = ωn, el módulo vale 1/(2ζ) = Q (el resultado del capítulo 8: a la frecuencia natural la ganancia es Q) y la fase, exactamente −90°.
- Si ζ < 0,707, hay un máximo algo por debajo de ωn, en ωr = ωn·√(1 − 2ζ²), de valor Mr = 1/(2ζ·√(1 − ζ²)).
- La caída de fase de 0 a −180° ocupa, más o menos, desde ωn·10^(−ζ) hasta ωn·10^(ζ): cuanto menos amortiguado, más brusca.

![Diagrama de Bode de un segundo orden con ωn = 1 rad/s para ζ = 0,1, 0,3, 0,5, 0,707 y 1, con la frecuencia de 0,1 a 10 rad/s. Arriba, el módulo en dB de −40 a 20: todas las curvas valen 0 dB a baja frecuencia y caen a 40 dB por década por encima de ωn; con ζ = 0,1 hay un pico de unos 14 dB en ωn, con 0,3 de unos 4,8 dB, con 0,5 de 1,25 dB, y con 0,707 y 1 no hay pico. Las asíntotas, en discontinuo, se cortan en ωn. Abajo, la fase de 0 a −180°: todas pasan por −90° en ωn; con ζ = 0,1 el salto es casi vertical, con ζ = 1 se reparte en dos décadas.](figures/10-second-order-bode.svg "El segundo orden en Bode: la asíntota no ve el pico, y el pico depende de ζ")

```python
def mr(z):
    return 1 / (2 * z * math.sqrt(1 - z * z))

for z in (0.1, 0.3, 0.5):
    print(z, round(20 * math.log10(mr(z)), 2), round(math.sqrt(1 - 2 * z * z), 3))
```

```text
0.1 14.02 0.99
0.3 4.85 0.906
0.5 1.25 0.707
```

Para un segundo orden, la asíntota no avisa del pico: con ζ = 0,1, el Bode asintótico se equivoca en 14 dB justo en la frecuencia donde más importa. Por eso, cuando un sistema tiene polos complejos, se dibuja la asíntota y luego se marca a mano el pico de 20·log Q en ωn.

## El Bode del motor, por piezas

La planta del motor de referencia, del ciclo de trabajo a la velocidad, es 12·G(s) con G = k/((Ls + R)(Js + B) + k²) (capítulo 8). Factorizada con sus dos polos reales, en −72,3 y −1779 rad/s (11,5 y 283,1 Hz):

```text
12·G(s) = 543,5 / ((1 + s/72,3)·(1 + s/1779))       [rad/s por unidad de ciclo de trabajo]
```

Las tres piezas: una constante de 20·log 543,5 = 54,7 dB; un polo en 11,5 Hz; otro en 283 Hz. El Bode asintótico se dibuja en un minuto: plano a 54,7 dB hasta 11,5 Hz, bajando a −20 dB por década hasta 283 Hz (allí ha bajado 20·log(283/11,5) = 27,8 dB, hasta 26,9 dB), y a −40 dB por década desde ahí. La fase: −45° en 11,5 Hz, −90° hacia la media geométrica de los dos polos (√(11,5 · 283) = 57 Hz, porque cada polo aporta allí −45° más o menos), −135° en 283 Hz y −180° muy arriba.

```python
P1, P2 = 72.2596, 1779.0428            # rad/s, los polos del motor cambiados de signo
K0 = 12 * 45.2938                      # rad/s por unidad de ciclo de trabajo

def planta(f):
    s = 2j * math.pi * f
    return K0 / ((1 + s / P1) * (1 + s / P2))

def asintota_db(f):
    w = 2 * math.pi * f
    return 20 * math.log10(K0) - 20 * math.log10(max(1, w / P1)) - 20 * math.log10(max(1, w / P2))

for f in (1, 11.5, 57.07, 283.1, 1000):
    print(f, round(db(planta(f)), 1), round(asintota_db(f), 1), round(fase(planta(f)), 1))
```

```text
1 54.7 54.7 -5.2
11.5 51.7 54.7 -47.3
57.07 40.4 40.8 -90.0
283.1 23.9 26.9 -132.7
1000 4.6 5.0 -163.5
```

![Diagrama de Bode de la planta del motor, del ciclo de trabajo a la velocidad, de 0,1 Hz a 10 kHz. Arriba, el módulo de −40 a 60 dB: la curva exacta vale 54,7 dB en continua, baja 3 dB en 11,5 Hz, cae a 20 dB por década hasta los 283 Hz y a 40 dB por década desde ahí; las asíntotas en discontinuo, con codos en 11,5 y 283 Hz, la siguen con un error máximo de 3 dB en los codos. Abajo, la fase de 0 a −180°: −47° en 11,5 Hz, −90° en 57 Hz, −133° en 283 Hz y casi −180° a 10 kHz.](figures/10-motor-bode.svg "El motor en Bode: dos polos reales, dos codos, y la fase llega a −180° muy arriba")

En los codos, el error de la asíntota es de 3 dB, como debía; en 57 Hz, donde la fase cruza −90°, la asíntota y la curva casi coinciden. Ese cruce de −90° es una buena marca para comprobar una medida: está entre los dos polos y no depende de la ganancia.

El mismo Bode con el análisis AC de ngspice, sobre el subcircuito del motor del capítulo 9 de *Electrónica de potencia*. El análisis linealiza el motor en su punto de trabajo (6 V, girando a 249 rad/s), donde la fricción seca, con su tanh ya saturada, no aporta nada a las variaciones pequeñas. La entrada es la tensión, así que la ganancia es la de G, sin el 12:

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
Bode del motor de referencia alrededor de 6 V
.include motor.inc
V1 a 0 dc 6 ac 1
X1 a 0 w MOTOR
.control
op
print v(w)  $ => 249,3
ac dec 100 0.1 10k
let g = vdb(w)
let fase = 180/pi*cph(w)
meas ac g0 find g at=0.1
meas ac g11 find g at=11.5
meas ac f90 when fase=-90
meas ac f135 when fase=-135
meas ac g1k find g at=1k
print g0  $ => 33,12
print g11  $ => 30,10
print f90  $ => 57,07 Hz
print f135  $ => 305 Hz
print g1k  $ => -16,96
.endc
.end
```

33,12 dB son los 45,3 rad/s por voltio (más 21,6 dB del factor 12, los 54,7 de antes), y la fase cruza −90° en 57,07 Hz, como la cuenta. El cruce de −135° cae en 305 Hz y no en 283: en 283 Hz, el polo rápido aporta sus −45°, pero el lento, a solo 25 veces de distancia, todavía no ha llegado a −90° (aporta −87,7°), y la suma se queda en −132,7°. Es el tipo de detalle que el Bode asintótico no ve y que una medida sí.

## Retardos y ceros en el semiplano derecho

Hay factores cuyo módulo es 1 a todas las frecuencias y que, sin embargo, cambian la fase. El más importante en control es el **retardo puro**, e^(−sθ) (capítulo 7): en s = jω, |e^(−jωθ)| = 1 y su fase es −ωθ radianes. No hay asíntota que lo dibuje: en escala logarítmica, la fase cae cada vez más deprisa, sin límite. Un sistema con retardo θ pierde 360° de fase cada 1/θ hercios.

Los retardos aparecen en cuanto hay un microcontrolador en el lazo: el tiempo que pasa desde que se mide hasta que se actualiza el PWM, la mitad del periodo de muestreo que añade el muestreador (capítulo 12), un filtro digital, o el sensor de temperatura que tarda en enterarse (el retardo de la planta térmica, capítulo 19). El retraso de fase de 1 ms de retardo:

```python
for f in (10, 50, 100, 500):
    print(f, round(-360 * f * 1e-3, 1))
```

```text
10 -3.6
50 -18.0
100 -36.0
500 -180.0
```

A 50 Hz, 1 ms cuesta 18°; a 500 Hz, 180°: la fase de un polo entero y otro medio. Un lazo de control que quiera cruzar 0 dB a 100 Hz con 1 ms de retardo pierde 36° de margen de fase sin que el módulo lo delate. Para tratar un retardo con las herramientas de los cocientes de polinomios, se aproxima con la **aproximación de Padé** de primer orden, e^(−sθ) ≈ (1 − sθ/2)/(1 + sθ/2): un polo en −2/θ y un cero en +2/θ, simétricos. Su módulo es exactamente 1, y su fase coincide con la del retardo hasta que ωθ se acerca a 1 rad:

```python
def pade(w, theta):
    return (1 - 1j * w * theta / 2) / (1 + 1j * w * theta / 2)

theta = 1e-3
for f in (10, 50, 100, 200):
    w = 2 * math.pi * f
    print(f, round(abs(pade(w, theta)), 6), round(fase(pade(w, theta)), 1), round(-math.degrees(w * theta), 1))
```

```text
10 1.0 -3.6 -3.6
50 1.0 -17.9 -18.0
100 1.0 -34.9 -36.0
200 1.0 -64.3 -72.0
```

El cero en +2/θ es un cero en el semiplano derecho: el retardo, aproximado, es de fase no mínima. Lo mismo que el boost o el sistema del capítulo 8 que arrancaba al revés: todos tienen un módulo que no avisa y una fase que se cae. En un sistema **de fase mínima** (sin ceros en el semiplano derecho ni retardos), el módulo y la fase no son independientes: una pendiente de −20 dB por década sostenida va con −90°, una de −40 con −180°, y conociendo el módulo se conoce la fase (es la relación de **Bode** entre ganancia y fase). Un sistema de fase no mínima tiene más retraso de fase del que su módulo justifica, y ese retraso extra es el que limita lo rápido que puede ser su lazo de control.

## Nyquist: la misma información en una curva

El Bode separa el módulo y la fase en dos gráficas con la frecuencia como eje. El **diagrama de Nyquist** dibuja lo mismo en una sola: para cada ω, el número complejo H(jω) como un punto del plano complejo (parte real en horizontal, imaginaria en vertical). Al barrer ω de 0 a infinito, el punto describe una curva, y la frecuencia queda como un parámetro a lo largo de ella. La distancia al origen es el módulo; el ángulo, la fase.

Los ladrillos del Bode tienen Nyquist sencillos:

- **Un polo**, 1/(1 + jω/ωc): una **semicircunferencia** de diámetro 1, desde el punto 1 (en ω = 0) hasta el origen (en ω infinito), por debajo del eje real; en ω = ωc pasa por 0,5 − 0,5j.
- **Dos polos**: una curva que sale de K en el eje real, cruza el eje imaginario negativo (fase −90°) y llega al origen tangente al eje real negativo (fase −180°).
- **Un retardo**: una circunferencia de radio 1 recorrida una y otra vez. Multiplicado por cualquier otra cosa, una **espiral** que se enrolla hacia el origen.

![Diagrama de Nyquist de la planta del motor con un retardo y sin él, normalizada para que valga 1 en continua. Eje real de −1,1 a 1,1 e imaginario de −0,8 a 0,4. Sin retardo, la curva parte de 1 en el eje real, baja por el cuarto cuadrante, cruza el eje imaginario en −0,19j a 57 Hz y se acerca al origen por la izquierda, tangente al eje real negativo. Con un retardo de 2 ms, la curva empieza igual pero gira más deprisa: cruza el eje real negativo y se enrolla en espiral hacia el origen. El punto −1 está marcado con una cruz.](figures/10-motor-nyquist.svg "El Nyquist del motor sin retardo nunca pasa del semiplano de la izquierda; con un retardo de 2 ms, da vueltas alrededor del origen")

## El criterio de Nyquist, en una idea

¿Para qué una curva más? Para la pregunta central del control. Un lazo con ganancia de lazo L(s) (el producto de todo lo que hay en el camino de la vuelta: controlador, planta, sensor) tiene en lazo cerrado el denominador 1 + L(s) (capítulo 8). El lazo cerrado es inestable si 1 + L(s) tiene alguna raíz en el semiplano derecho, y para saberlo no hace falta calcular las raíces: basta mirar cómo rodea la curva de L(jω) al punto **−1**.

La justificación es el **principio del argumento**, un resultado de las funciones de variable compleja. La versión intuitiva: si recorres con s una curva cerrada del plano complejo, el valor de una función como 1 + L(s) da una vuelta alrededor del origen por cada cero que hay dentro de la curva (y una en sentido contrario por cada polo). Si la curva de s rodea todo el semiplano derecho (sube por el eje imaginario y vuelve por un semicírculo enorme), las vueltas de 1 + L alrededor del origen cuentan los ceros del lazo cerrado en el semiplano derecho, menos los polos de L que haya allí. Y 1 + L rodea el origen exactamente cuando L rodea el punto −1. El criterio de **Nyquist**, para una L(s) estable en lazo abierto, queda así:

**El lazo cerrado es estable si y solo si el diagrama de Nyquist de L(jω), recorrido de ω = −∞ a +∞, no rodea el punto −1.**

(La mitad de ω negativos es la imagen simétrica de la de positivos respecto al eje real, así que en la práctica se dibuja la de ω positivos y se razona con su reflejo). Si L tiene polos inestables, el criterio pide tantas vueltas en sentido contrario como polos haya, pero ese caso queda para el capítulo 21.

Un ejemplo que se puede comprobar de dos maneras. L(s) = K/(s + 1)³, tres polos iguales en −1: un lazo con tres retrasos idénticos. La fase de L llega a −180° cuando cada polo aporta −60°, es decir, en ω = tan 60° = √3 rad/s, y ahí |L| = K/(1 + 3)^(3/2) = K/8. La curva cruza el eje real negativo en −K/8: con K < 8 el cruce cae a la derecha de −1 y no lo rodea; con K > 8, sí. El criterio dice que el lazo se vuelve inestable en **K = 8**. Contando vueltas numéricamente (sumando los saltos de fase de 1 + L a lo largo de ω) y comprobándolo con las raíces del denominador del lazo cerrado, (s + 1)³ + K, con el buscador del capítulo 8:

```python
def vueltas_alrededor_de_menos_uno(L, w_max=1e3, n=20000):
    """Vueltas netas de 1 + L(jω) alrededor del origen, con ω de −w_max a +w_max."""
    ws = [w_max * (2 * k / n - 1) for k in range(n + 1)]
    total = 0.0
    anterior = cmath.phase(1 + L(1j * ws[0]))
    for w in ws[1:]:
        actual = cmath.phase(1 + L(1j * w))
        salto = actual - anterior
        salto -= 2 * math.pi * round(salto / (2 * math.pi))     # el salto más corto
        total += salto
        anterior = actual
    return round(total / (2 * math.pi))

def raices(coef, iteraciones=300):
    """Durand-Kerner, como en el capítulo 8."""
    c = [a / coef[0] for a in coef]
    n = len(c) - 1
    z = [(0.4 + 0.9j) ** k for k in range(n)]
    for _ in range(iteraciones):
        nuevas = []
        for i, zi in enumerate(z):
            prod = 1
            for j, zj in enumerate(z):
                if j != i:
                    prod *= zi - zj
            valor = 0
            for a in c:
                valor = valor * zi + a
            nuevas.append(zi - valor / prod)
        z = nuevas
    return z

for K in (4, 7.9, 8.1, 20):
    L = lambda s, K=K: K / (s + 1) ** 3
    mas_a_la_derecha = max(r.real for r in raices([1, 3, 3, 1 + K]))
    print(K, vueltas_alrededor_de_menos_uno(L), round(mas_a_la_derecha, 3))
```

```text
4 0 -0.206
7.9 0 -0.004
8.1 -2 0.004
20 -2 0.357
```

Con K = 7,9, ninguna vuelta y la raíz más a la derecha en −0,004: estable por los pelos. Con K = 8,1, dos vueltas (en sentido horario, por eso el signo; corresponden a una pareja de raíces complejas) y la raíz pasa a +0,004: inestable. Los dos métodos dicen lo mismo, y el de Nyquist no ha necesitado factorizar nada: solo evaluar L en el eje imaginario. Eso es lo que lo hace tan útil: funciona con un **retardo** (que no tiene raíces que calcular), con un modelo que es una tabla de medidas en lugar de una fórmula, o con el Bode que acabas de medir en la mesa. Y la **distancia** de la curva al punto −1 dice cuánto margen queda: es el margen de fase y de ganancia del capítulo 18 de *Analógica*, leído en otra gráfica. El capítulo 21 lo desarrolla.

## En la mesa: Nyquist con el osciloscopio en modo XY

El modo XY del osciloscopio dibuja el canal 2 frente al canal 1, sin base de tiempos: con una senoide en la entrada de un sistema y su salida, aparece una **elipse** (una figura de Lissajous) cuya forma codifica el módulo y la fase. Es la forma más directa de ver un punto del Nyquist.

Monta la escalera RC del capítulo 7 (10 kΩ y 100 nF por sección). Su respuesta en frecuencia es 1/(1 − ω²τ² + 3jωτ), con τ = 1 ms y polos en 60,8 y 416,7 Hz. Del generador, una senoide de 2 V de pico a pico sin *offset*. Canal 1 (X) en la entrada, canal 2 (Y) en v2, los dos en continua, a la misma escala. En una senoide de entrada x = A·sen(ωt), la salida es y = |H|·A·sen(ωt + φ):

- La **anchura** de la elipse es la de la entrada, 2A, y su **altura**, la de la salida, 2|H|A: el cociente es |H|.
- La elipse corta el eje Y (donde x = 0) en ±|H|·A·sen φ. El cociente entre ese corte y la semialtura es **|sen φ|**.
- Si la elipse se inclina hacia la derecha (de abajo a la izquierda a arriba a la derecha), |φ| < 90°; si está **derecha**, con sus ejes alineados con los de la pantalla, φ = ±90°; si se inclina hacia la izquierda, |φ| > 90°.

```python
tau = 1e-3

def escalera(f):
    w = 2 * math.pi * f
    return 1 / (1 - (w * tau) ** 2 + 3j * w * tau)

for f in (20, 50, 159.15, 500):
    h = escalera(f)
    corte = abs(h) * abs(math.sin(cmath.phase(h)))       # corte con el eje Y, por voltio de pico
    print(f, round(abs(h), 3), round(fase(h), 1), round(2 * abs(h), 3), round(2 * corte, 3))
```

```text
20 0.949 -21.0 1.898 0.679
50 0.767 -46.3 1.534 1.108
159.15 0.333 -90.0 0.667 0.667
500 0.077 -133.3 0.155 0.113
```

| Frecuencia | Altura de la elipse (pico a pico) | Cortes con el eje Y (pico a pico) | Lo que se ve |
|---|---|---|---|
| 20 Hz | 1,90 V | 0,68 V | elipse estrecha inclinada hacia la derecha: φ = −21° |
| 50 Hz | 1,53 V | 1,11 V | elipse gorda inclinada hacia la derecha: φ = −46° |
| 159,15 Hz | 0,667 V | 0,667 V | elipse **derecha**: φ = −90°, \|H\| = 1/3 |
| 500 Hz | 0,155 V | 0,113 V | elipse pequeña inclinada hacia la izquierda: φ = −133° |

La frecuencia de 159,15 Hz es especial: ω = 1/τ, y la escalera da exactamente 1/(3j): un tercio con −90°. Busca con el mando del generador la frecuencia en la que la elipse queda derecha y apunta su valor: con componentes al 1 % y al 5 %, caerá entre unos 150 y 168 Hz, y es una medida de τ más precisa que la de los cursores en un escalón. Cuando subas la escala vertical para ver la elipse de 500 Hz, recuerda que el cociente de alturas exige la misma escala en los dos canales, o hacer la cuenta con la que uses.

El signo de la fase no se ve en la elipse (una de −46° y una de +46° son iguales): el sentido en que el punto la recorre lo dice, y en el modo XY no se ve. Para saber si la salida va adelantada o retrasada, vuelve un momento al modo normal (YT).

## Avería

Repites la medida en otro osciloscopio y, a 20 Hz, la elipse sale bastante más estrecha de lo esperado: los cortes con el eje Y son de 0,23 V en vez de 0,68 V, y la altura es de 1,84 V. A 50 Hz, los cortes son de 1,0 V (esperabas 1,11). A 159 Hz, la elipse ya está casi derecha. En modo YT, las dos senoides parecen normales.

<details class="ej" markdown="1">
<summary>¿Qué está añadiendo fase y cómo lo compruebas?</summary>

A 20 Hz, 0,23/1,84 da |sen φ| = 0,125: |φ| = 7°, no 21°. A 50 Hz, 1,0/1,53 da unos 41°, no 46°. Algo **adelanta** la salida unos 14° a 20 Hz, unos 6° a 50 Hz y casi nada a 159 Hz: el efecto crece al bajar la frecuencia, como el de un **paso alto**. Es el acoplamiento en alterna (AC) del canal 2, que intercala un condensador en serie con la entrada del osciloscopio: con su resistencia de entrada forma un paso alto de unos pocos hercios, que añade una fase de arctan(fc/f) y, cerca de fc, también atenúa. Si fc = 5 Hz:

```python
fc = 5.0
for f in (20, 50, 159.15):
    h = escalera(f) * (1j * f / fc) / (1 + 1j * f / fc)         # la escalera y el paso alto del canal
    corte = abs(h) * abs(math.sin(cmath.phase(h)))
    print(f, round(fase(h), 1), round(2 * abs(h), 2), round(2 * corte, 2))
```

```text
20 -6.9 1.84 0.22
50 -40.6 1.53 0.99
159.15 -88.2 0.67 0.67
```

Las tres medidas cuadran con un corte de unos 5 Hz. La comprobación directa: pon el canal 2 en continua (DC) y repite. La frecuencia exacta del corte depende del osciloscopio y de la sonda (mira su manual): por eso las medidas de fase a baja frecuencia se hacen siempre con acoplamiento en continua, y si la señal lleva una componente continua grande, se le quita con el desplazamiento vertical, no con el acoplamiento. La lección general: **el instrumento forma parte del sistema que mides**, con su propia función de transferencia. En el capítulo 11 lo tendrás en cuenta con el contador del encoder.
</details>

## Resumen

- La **respuesta en frecuencia** es H(jω): módulo y fase de la senoide de salida en régimen permanente. Solo se puede medir si el sistema es estable.
- En el **Bode**, los decibelios y la escala logarítmica convierten el producto de factores en una suma: cada polo real baja 20 dB por década desde su frecuencia de corte y aporta hasta −90° (−45° en el codo); cada cero, lo contrario; un integrador, −20 dB por década y −90° siempre. La asíntota se equivoca como mucho 3 dB.
- Un **segundo orden** tiene en ωn un módulo Q = 1/(2ζ) y una fase de −90°; con ζ < 0,707, un pico de 1/(2ζ√(1 − ζ²)) que la asíntota no ve.
- El motor de referencia, del ciclo de trabajo a la velocidad: **54,7 dB** en continua, codos en **11,5 y 283 Hz**, fase de −90° en **57 Hz**; ngspice da lo mismo.
- Un **retardo** θ no cambia el módulo y resta 360°·f·θ de fase; se aproxima con Padé, que es un cero en el semiplano derecho. Los sistemas de **fase no mínima** tienen más retraso del que su módulo justifica.
- El **Nyquist** dibuja H(jω) en el plano complejo; el **criterio de Nyquist**: un lazo con L(s) estable es estable en lazo cerrado si la curva de L no rodea el punto −1. Funciona con retardos y con medidas.
- En el osciloscopio en modo **XY**, la elipse da |H| (cociente de alturas) y |sen φ| (cortes con el eje Y entre semialtura). El acoplamiento en alterna añade fase a baja frecuencia.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Dibuja a mano el Bode asintótico de H(s) = 100·(1 + s/10)/((1 + s)(1 + s/1000)) y comprueba tres puntos con Python.</summary>

Constante de 40 dB. Un polo en 1 rad/s: a partir de ahí baja 20 dB por década. Un cero en 10 rad/s: compensa al polo y la pendiente vuelve a cero, a 40 − 20 = 20 dB. Un polo en 1000 rad/s: vuelve a bajar 20 dB por década. La fase: baja hacia −90° por el polo de 1 rad/s, pero el cero de 10 rad/s la devuelve hacia 0 antes de llegar (el mínimo, unos −55°, cerca de √10 ≈ 3,2 rad/s), sube hacia 0 en la meseta sin llegar del todo y baja otra vez hacia −90° por el polo de 1000 rad/s.

```python
H = lambda w: 100 * (1 + 1j * w / 10) / ((1 + 1j * w) * (1 + 1j * w / 1000))
for w in (3.16, 100, 1000):
    print(w, round(db(H(w)), 1), round(fase(H(w)), 1))
```

```text
3.16 30.0 -55.1
100 20.0 -10.8
1000 17.0 -45.5
```

En 3,16 rad/s la asíntota da 40 − 10 = 30 dB y la curva, 30,0; en la meseta, 20 dB clavados, aunque la fase aún no ha vuelto a cero (−11° en 100 rad/s: el cero y los polos reparten su fase en dos décadas); en el último polo, 3 dB por debajo de la asíntota. Es la forma de un compensador de retraso de fase (*lag*), que sube la ganancia a baja frecuencia sin tocar la de alta.
</details>

<details class="ej" markdown="1">
<summary>2. Un lazo tiene L(s) = 50/((1 + s/72,3)(1 + s/1779)) más un retardo de 1 ms. ¿Es estable? Usa el contador de vueltas.</summary>

Sin retardo, la fase de L nunca llega a −180° (dos polos reales) y la curva no puede rodear −1: estable para cualquier ganancia. Con el retardo, la fase sigue cayendo sin límite, y la curva, que en baja frecuencia sale de 50, cruzará el eje real negativo en algún punto. Si en ese cruce |L| > 1, rodea −1. El contador lo resuelve sin pensar más (hace falta una rejilla más fina, porque el retardo hace girar la curva muy deprisa):

```python
def lazo(K, theta):
    return lambda s: K * cmath.exp(-s * theta) / ((1 + s / 72.3) * (1 + s / 1779))

for K in (5, 50):
    print(K, vueltas_alrededor_de_menos_uno(lazo(K, 1e-3), w_max=2e4, n=400000))
```

```text
5 0
50 -2
```

Con K = 50, inestable; con K = 5, estable. Es la situación de un lazo de velocidad del motor con una ganancia excesiva y el retardo de un firmware lento: el modelo de dos polos diría que nunca se vuelve inestable (capítulo 8), y es el retardo el que lo cambia todo. El capítulo 21 calcula la ganancia límite exacta.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te asegura que un sistema «tiene 60° de margen de fase porque su Bode de módulo cae a −20 dB por década en el cruce, y eso siempre da −90° de fase». ¿Cuándo es verdad?</summary>

Solo si el sistema es de **fase mínima**: sin ceros en el semiplano derecho y sin retardos. La relación de Bode entre la pendiente del módulo y la fase vale para esos sistemas (y aun así, la fase depende de la pendiente en un entorno de una o dos décadas, no solo en el punto). Con un retardo, el módulo es el mismo y la fase puede ser cualquier cosa: los 2 ms de retardo de la figura del Nyquist del motor restan 72° a 100 Hz. Con un cero en el semiplano derecho (un boost, un retardo aproximado por Padé), lo mismo. La fase se mide o se calcula, nunca se deduce del módulo sin saber antes que el sistema es de fase mínima; en un lazo con microcontrolador, nunca lo es del todo.
</details>
