# Ciclos límite y osciladores

El ejercicio 3 del capítulo 10 terminaba con un problema: un LC con una resistencia negativa que compense justo sus pérdidas oscila, pero la amplitud depende de cómo empezó, y la menor tolerancia la hace crecer sin límite o apagarse. Un sistema lineal no puede hacer otra cosa. Y, sin embargo, el oscilador de cuarzo del ATmega, el puente de Wien del capítulo 20 de *Electrónica analógica* o el corazón de un mamífero oscilan siempre con la misma amplitud y la misma forma, arranquen como arranquen, y vuelven a ella después de cualquier perturbación.

Eso es un **ciclo límite**: una órbita cerrada **aislada**, a la que las trayectorias vecinas se acercan (o de la que se alejan, si es inestable). No existe en los sistemas lineales, donde las órbitas cerradas de un centro vienen en familias continuas, y es la forma matemática de cualquier oscilador autónomo. En este capítulo vas a ver el ejemplo clásico, la ecuación de **Van der Pol**, por qué su amplitud vale 2, qué teorema garantiza que un ciclo existe (**Poincaré-Bendixson**), qué pasa cuando la no linealidad es fuerte (las oscilaciones de **relajación**, que adelantan la rigidez del capítulo 16) y cómo nace un ciclo al cambiar un parámetro (la **bifurcación de Hopf**). El caso práctico es el puente de Wien, que, con un amplificador que satura suavemente, resulta ser exactamente una ecuación de Van der Pol.

## La ecuación de Van der Pol

Balthasar van der Pol, ingeniero de Philips, la estudió en los años veinte para un oscilador de válvulas, pero describe cualquier circuito LC con un elemento que **inyecta energía cuando la señal es pequeña y la absorbe cuando es grande**:

```text
x″ − μ·(1 − x²)·x′ + x = 0
```

Compárala con un oscilador amortiguado, x″ + b·x′ + x = 0: aquí el «amortiguamiento» es b = −μ·(1 − x²), negativo mientras |x| < 1 (una resistencia negativa, que añade energía) y positivo cuando |x| > 1 (una resistencia normal, que la quita). Las oscilaciones pequeñas crecen y las grandes se apagan; algo tiene que pasar en medio.

Como sistema (capítulo 6), con v = x′: x′ = v, v′ = μ·(1 − x²)·v − x. El único equilibrio es el origen, con jacobiano [[0, 1], [−1, μ]]: traza μ y determinante 1. Con μ = 1 (el valor de referencia del capítulo), τ²/4 = 0,25 < 1: un **foco inestable** (capítulo 10). Hiperbólico, así que Hartman-Grobman (capítulo 11) garantiza que las trayectorias cercanas salen en espiral. Y lejos, donde el rozamiento es positivo, entran. Simula desde dentro y desde fuera, y mide la amplitud y el periodo en los máximos de x (donde v cruza cero de positivo a negativo), interpolando entre pasos como en los eventos del capítulo 5:

```python
import cmath
import math


def van_der_pol(mu):
    def f(x):
        return [x[1], mu * (1 - x[0] ** 2) * x[1] - x[0]]
    return f


def paso_rk4(f, x, h):
    k1 = f(x)
    k2 = f([a + h / 2 * b for a, b in zip(x, k1)])
    k3 = f([a + h / 2 * b for a, b in zip(x, k2)])
    k4 = f([a + h * b for a, b in zip(x, k3)])
    return [a + h / 6 * (b1 + 2 * b2 + 2 * b3 + b4) for a, b1, b2, b3, b4 in zip(x, k1, k2, k3, k4)]


def maximos(f, x, h, t_fin):
    """Instantes y valores de los máximos de x (v pasa de + a −), interpolados."""
    t, salida = 0.0, []
    while t < t_fin:
        y = paso_rk4(f, x, h)
        if x[1] > 0 >= y[1]:
            s = x[1] / (x[1] - y[1])
            salida.append((t + s * h, x[0] + s * (y[0] - x[0])))
        x, t = y, t + h
    return salida


for inicio in ([0.1, 0.0], [3.0, 0.0]):
    m = maximos(van_der_pol(1.0), inicio, 1e-3, 60.0)
    print(inicio, [round(a, 4) for _, a in m[:4]], round(m[-1][1], 4), round(m[-1][0] - m[-2][0], 4))
```

```text
[0.1, 0.0] [1.4784, 2.0069, 2.0086, 2.0086] 2.0086 6.6633
[3.0, 0.0] [2.0087, 2.0086, 2.0086, 2.0086] 2.0086 6.6633
```

Desde 0,1, el primer máximo ya es 1,48 y el segundo 2,007; desde 3, el primero es 2,0087. En unos pocos ciclos los dos llegan a la **misma** oscilación: amplitud 2,0086 y periodo 6,6633. La condición inicial se ha olvidado. Eso no lo puede hacer ningún sistema lineal.

![Arriba, el plano de fases de la ecuación de Van der Pol con mu igual a 1, con x en horizontal, de menos 3 a 3, y v en vertical, de menos 3,5 a 3,5, con un campo de direcciones gris. El ciclo límite, una curva cerrada amarilla gruesa, cruza el eje x en más y menos 2 y llega a unos más y menos 2,7 en v; tiene forma de rombo redondeado, inclinado. Una trayectoria azul sale cerca del origen, en (0,1, 0), y se abre en espiral, en sentido horario, hasta pegarse al ciclo desde dentro; otra sale de (3, 0), fuera, y cae sobre él desde fuera. El origen es un punto hueco: un foco inestable. Abajo, x frente al tiempo, de 0 a 40, para la trayectoria que empieza en 0,1: oscilaciones que crecen en los primeros 12 segundos y luego se repiten iguales, con amplitud 2 y periodo 6,66.](figures/12-ode-van-der-pol-cycle.svg "Van der Pol con μ = 1: desde dentro y desde fuera, todas las trayectorias acaban en el mismo ciclo límite")

## Por qué la amplitud es 2

La energía del oscilador sin la no linealidad, E = (x² + v²)/2, cambia a lo largo de una trayectoria como

E′ = x·x′ + v·v′ = x·v + v·(μ·(1 − x²)·v − x) = μ·(1 − x²)·v²

positiva mientras |x| < 1 y negativa fuera. Sobre un ciclo límite, la energía vuelve a su valor después de una vuelta, así que lo ganado en |x| < 1 tiene que compensar exactamente lo perdido fuera: ∮ (1 − x²)·v² dt = 0. Si μ es pequeño, la no linealidad apenas deforma la oscilación del LC y el ciclo es casi x = A·cos t, v = −A·sin t. Sustituyendo:

```text
∫₀^2π (1 − A²·cos² t)·A²·sin² t dt = A²·(π − A²·π/4) = π·A²·(1 − A²/4) = 0   ⟹   A = 2
```

(las dos integrales, ∫ sin² = π y ∫ cos²·sin² = π/4 en un periodo, salen de las identidades del ángulo doble; capítulo 12 de *Cálculo*). Es el **método del promedio**: la amplitud se ajusta donde la energía media inyectada es nula. Para μ pequeño es una aproximación, y mejora cuando μ → 0; lo sorprendente es lo bien que aguanta con μ grande:

```python
for mu, h, t_fin in ((0.1, 0.01, 300.0), (1.0, 1e-3, 60.0), (10.0, 5e-4, 200.0)):
    m = maximos(van_der_pol(mu), [0.1, 0.0], h, t_fin)
    print(mu, round(m[-1][1], 4), round(m[-1][0] - m[-2][0], 3))
```

```text
0.1 2.0001 6.287
1.0 2.0086 6.663
10.0 2.0143 19.078
```

La amplitud apenas se mueve de 2; lo que cambia con μ es la **forma** y el **periodo**: con μ = 0,1, casi una senoide de periodo 2π; con μ = 10, tres veces más largo y, como verás, nada senoidal.

## Poincaré-Bendixson y la sección de Poincaré

¿Cómo se sabe que hay un ciclo límite sin simular? En el plano hay un teorema que lo garantiza con hipótesis que se pueden comprobar:

**Teorema (Poincaré-Bendixson).** Sea **x**′ = **f**(**x**) un sistema en el **plano**, con **f** de clase C¹, y R una región cerrada y acotada que **no contiene ningún equilibrio** y de la que ninguna trayectoria sale (una región atrapante). Entonces R contiene al menos una órbita cerrada.

La idea: una trayectoria encerrada en R para siempre tiene que acumularse en algún sitio, y en el plano, sin equilibrios a los que ir, las únicas formas de acumularse son una órbita cerrada o acercarse a una. Para Van der Pol, la región es un anillo: el borde interior es una curva pequeña alrededor del origen (el foco inestable empuja hacia fuera) y el exterior, una curva grande por la que el campo apunta hacia dentro. Construir esa curva exterior a mano es laborioso, y no se hace aquí. Que el ciclo sea **único** y atraiga a todas las trayectorias salvo el origen lo da otro teorema, el de Liénard, para ecuaciones de la forma x″ + f(x)·x′ + g(x) = 0 con condiciones sobre f y g que Van der Pol cumple (se enuncia en cualquier texto de dinámica no lineal; no lo demostraremos).

Dos hipótesis importan de verdad. La primera, que R **no tenga equilibrios**: por eso el anillo, y no un disco con el origen dentro. La segunda, el **plano**: en tres dimensiones una trayectoria acotada puede vagar para siempre sin cerrarse ni acercarse a nada que se cierre, y eso es el caos de Lorenz (capítulo 18).

Para estudiar un ciclo concreto con números, Poincaré propuso cortarlo con una semirrecta, la **sección de Poincaré**, y mirar solo dónde cruza la trayectoria cada vez. Aquí, el semieje positivo de x, cruzado con v pasando de positivo a negativo: el máximo de x. La función P(A) = «amplitud del siguiente máximo si este es A» convierte la ecuación diferencial en una iteración de una variable. El ciclo es su **punto fijo**, P(A*) = A*, y es estable si |P′(A*)| < 1: un error en un cruce se multiplica por P′ en el siguiente.

```python
def siguiente(f, a, h=1e-3):
    """P(a): desde el máximo (a, 0), el valor del siguiente máximo y el tiempo que tarda."""
    t, m = maximos(f, [a, 0.0], h, 20.0)[0]
    return m, t


f1 = van_der_pol(1.0)
for a in (1.0, 1.5, 2.0, 2.5, 3.0):
    print(a, round(siguiente(f1, a)[0], 4))
```

```text
1.0 1.9985
1.5 2.0071
2.0 2.0086
2.5 2.0087
3.0 2.0087
```

Con μ = 1 el mapa es casi una recta horizontal: desde 1 llega a 1,9985 y desde 3, a 2,0087. Su pendiente en el punto fijo, el **multiplicador** del ciclo, es tan pequeña que la diferencia finita (P(A* + d) − P(A* − d))/2d se pierde en el error de interpolación de los cruces. Para medirla, mira un ciclo que atraiga menos: el de μ = 0,2, que es el del oscilador de Wien de más abajo. Y para sistemas en el plano hay una fórmula que no necesita derivar el mapa: el multiplicador es e elevado a la integral de la traza del jacobiano a lo largo del ciclo. Es el teorema de Liouville del ejercicio 2 del capítulo 10 aplicado a una franja estrecha alrededor del ciclo, cuya área se multiplica por ese factor en cada vuelta. La traza es μ·(1 − x²):

```python
def integral_traza(f, mu, a, h=1e-4):
    x, t, total, periodo = [a, 0.0], 0.0, 0.0, siguiente(f, a)[1]
    while t < periodo:
        total += h * mu * (1 - x[0] ** 2)          # rectángulos: basta para comprobarlo
        x, t = paso_rk4(f, x, h), t + h
    return total


f02 = van_der_pol(0.2)
a02 = maximos(f02, [2.0, 0.0], 1e-3, 200.0)[-1][1]
d = 1e-3
por_mapa = (siguiente(f02, a02 + d)[0] - siguiente(f02, a02 - d)[0]) / (2 * d)
print(round(a02, 4), round(por_mapa, 3), round(math.exp(integral_traza(f02, 0.2, a02)), 3))  # => 2.0004 0.283 0.283
print(f"{math.exp(integral_traza(f1, 1.0, 2.0086198)):.1e}")  # => 8.6e-04
```

Las dos cuentas coinciden: con μ = 0,2, un error en la amplitud se multiplica por 0,283 en cada vuelta. Con μ = 1, por 8,6·10⁻⁴: el ciclo atrae en una sola vuelta, y por eso la tabla de la primera sección pasaba de 1,48 a 2,007 en un ciclo. La integral de la traza es negativa porque el ciclo pasa más tiempo con |x| > 1, donde el rozamiento es positivo, que dentro.

## Oscilaciones de relajación: μ grande

Con μ = 10, x(t) deja de parecerse a una senoide: se arrastra despacio un buen rato y salta de golpe al otro lado. Es una **oscilación de relajación**, como la del 555 o el oscilador con un Schmitt del capítulo 20 de *Electrónica analógica*: un condensador que se carga despacio hasta un umbral y se descarga de golpe. Para verla, escribe la ecuación con otra variable (las **variables de Liénard**). Con F(x) = x³/3 − x, la ecuación se puede escribir d/dt (x′ + μ·F(x)) = −x (derívalo y compruébalo), así que con w = (x′ + μ·F(x))/μ:

```text
x′ = μ·(w − F(x))
w′ = −x/μ
```

Con μ grande, x cambia μ veces más deprisa que w, salvo cerca de la curva w = F(x). Así que el estado salta casi en horizontal (w quieto) hasta esa curva, la **variedad lenta**, y luego resbala por ella. En la rama derecha, de x = 2 a x = 1, w′ = F′(x)·x′ = (x² − 1)·x′ tiene que valer −x/μ, de donde dt = −μ·(x² − 1)/x·dx, y el tiempo en recorrerla es

```text
μ·∫₁² (x² − 1)/x dx = μ·[x²/2 − ln x]₁² = μ·(3/2 − ln 2)
```

En x = 1 la curva tiene un mínimo y el estado se cae: salta a la otra rama, en x = −2 (donde F vuelve a valer −2/3), resbala por ella y salta otra vez. Con dos ramas iguales y saltos instantáneos, el periodo tiende a **(3 − 2·ln 2)·μ ≈ 1,614·μ** cuando μ → ∞. Con μ = 10, la fórmula da 16,1 y la simulación 19,1: la diferencia es el tiempo de los saltos y de doblar las esquinas, una corrección que solo decrece como μ^(−1/3), muy despacio.

Lo interesante para el capítulo 16 es lo que cuesta simularlo. Sobre la variedad lenta, el jacobiano de (x, w) tiene un autovalor de unos −μ·(x² − 1), entre 0 y −3μ: una escala de tiempo de 1/(3μ) en un movimiento que dura μ. RK4 con un autovalor real negativo solo es estable si h·|λ| < 2,785 (su región de estabilidad corta el eje real en −2,785; la verás entera en el capítulo 16):

```python
for mu in (10, 1000):
    h_max = 2.785 / (3 * mu)
    periodo = (3 - 2 * math.log(2)) * mu
    print(mu, f"{h_max:.1e}", f"{periodo / h_max:.0f}")
```

```text
10 9.3e-02 174
1000 9.3e-04 1738283
```

Con μ = 1000 (el valor rígido de referencia), un paso fijo de RK4 necesita del orden de 1,7 millones de pasos por periodo, cuando la forma de la onda se dibuja bien con unos cientos de puntos: casi todo el periodo es un resbalar lento por la variedad, y el paso está limitado por una estabilidad que no tiene nada que ver con la precisión. Eso es la **rigidez**, y es el tema del capítulo 16.

![Arriba, x frente al tiempo para la ecuación de Van der Pol con mu igual a 10, de 0 a 60, con x de menos 2,5 a 2,5: una onda casi cuadrada que baja despacio de 2 a 1, salta de golpe a menos 2, sube despacio hasta menos 1 y salta a 2, con un periodo de 19,1. Abajo, el plano de Liénard, con x en horizontal y w en vertical, de menos 1 a 1: la curva cúbica w igual a x al cubo entre tres menos x en gris discontinuo, con un máximo en x igual a menos 1 y un mínimo en x igual a 1, y el ciclo límite en azul, que recorre la rama derecha de la cúbica desde x igual a 2 hasta el mínimo, salta en horizontal hacia la izquierda hasta x igual a menos 2, recorre la rama izquierda hasta el máximo y salta en horizontal a la derecha. Flechas dobles marcan los saltos rápidos y flechas simples los tramos lentos.](figures/12-ode-relaxation.svg "Van der Pol con μ = 10: tramos lentos por la variedad lenta y saltos rápidos entre sus ramas")

## El puente de Wien es un Van der Pol

El oscilador de puente de Wien del capítulo 20 de *Electrónica analógica* tiene una red RC serie (Rs, Cs) desde la salida del amplificador hasta su entrada +, y una RC paralelo (Rp, Cp) de esa entrada a masa, con R = 10 kΩ y C = 15 nF en las dos. Con un amplificador de ganancia K, la salida es K·vp. Llama vs a la tensión de Cs y vp a la de Cp. La corriente de la rama serie es (K·vp − vp − vs)/R, que carga Cs, y llega al nodo de la entrada +, donde una parte se va por Rp:

```text
R·C·vs′ = (K − 1)·vp − vs
R·C·vp′ = (K − 1)·vp − vs − vp = (K − 2)·vp − vs
```

Un sistema lineal **x**′ = A·**x** con A = (1/RC)·[[−1, K − 1], [−1, K − 2]]. Su traza es (K − 3)/RC y su determinante, (−(K − 2) + (K − 1))/(RC)² = 1/(RC)². En el plano traza-determinante del capítulo 10, el punto se mueve por una horizontal al cambiar K, y cruza el eje de los centros **exactamente en K = 3**, con ω = √Δ = 1/(RC): la condición de Barkhausen (ganancia 3) y la frecuencia f₀ = 1/(2π·R·C) = 1061 Hz del capítulo 20 de *Electrónica analógica*, sacadas del plano de fases. Con K < 3, foco estable: se apaga. Con K > 3, foco inestable: crece hasta los raíles.

El remedio es que la ganancia baje con la amplitud. Un amplificador que satura suavemente se puede modelar con g(vp) = K₀·vp − K₃·vp³. Para ver qué ecuación sale, deriva la segunda ecuación (con la g en lugar de K·vp) y elimina vs con las dos: en el tiempo adimensional s = t/(R·C) queda

```text
vp″ − (g′(vp) − 3)·vp′ + vp = 0,   con g′(vp) − 3 = (K₀ − 3) − 3·K₃·vp²
```

Es Van der Pol: con μ = K₀ − 3 y el cambio de escala x = vp·√(3·K₃/μ), la ecuación queda x″ − μ·(1 − x²)·x′ + x = 0 exactamente. De ahí sale todo el diseño: la amplitud de x es casi 2, así que la de vp es **2·√(μ/(3·K₃)) = √(4·(K₀ − 3)/(3·K₃))**, y como μ es pequeño, la onda es casi senoidal. Con K₀ = 3,2 (la ganancia de arranque del capítulo 20 de *Electrónica analógica*) y K₃ = 0,8/3 V⁻², la amplitud prevista es 1 V. Compruébalo integrando el circuito tal cual, en voltios y segundos:

```python
R, C, K0, K3 = 10e3, 15e-9, 3.2, 0.8 / 3
RC = R * C


def wien(x):
    vs, vp = x
    salida = K0 * vp - K3 * vp**3
    return [(salida - vp - vs) / RC, (salida - 2 * vp - vs) / RC]


h = RC / 200                                  # 200 pasos por cada RC: unos 1300 por periodo
x, t, picos = [0.1, 0.0], 0.0, []
previa = wien(x)[1]
while t < 0.06:
    x, t = paso_rk4(wien, x, h), t + h
    derivada = wien(x)[1]                     # vp′: un máximo de vp cuando pasa de + a −
    if previa > 0 >= derivada:
        picos.append((t, x[1]))
    previa = derivada
periodo = (picos[-1][0] - picos[-11][0]) / 10
print(round(picos[-1][1], 3), round(1 / periodo, 1), round(1 / (2 * math.pi * RC), 1))  # => 1.0 1058.4 1061.0
print(round(math.sqrt(4 * (K0 - 3) / (3 * K3)), 3))  # => 1.0
```

La amplitud sale 1,000 V y la frecuencia 1058,4 Hz, un 0,25 % por debajo de f₀: es la corrección del periodo de Van der Pol para μ pequeño, T ≈ 2π·(1 + μ²/16), que con μ = 0,2 da justo ese 0,25 %. La misma cuenta con ngspice, con el amplificador como una fuente de comportamiento ideal (sin raíles ni ancho de banda, para comparar con el modelo):

```spice
Puente de Wien con amplificador cúbico ideal
Rs out a 10k
Cs a p 15n IC=0.1
Rp p 0 10k
Cp p 0 15n
Bamp out 0 V=3.2*V(p)-0.26666667*V(p)*V(p)*V(p)
.control
tran 0.5u 60m uic
meas tran pp pp v(p) from=50m to=60m
meas tran t1 when v(p)=0 rise=2 from=50m
meas tran t2 when v(p)=0 rise=7 from=50m
let f = 5/(t2-t1)
fourier $&f v(p)
print pp  $ => 2,0004 V
print f  $ => 1058,4 Hz
print thd11  $ => 2,497 ±0,01
.endc
.end
```

2,0004 V de pico a pico (1,0002 V de amplitud) y 1058,4 Hz: lo mismo que el Python. Y una distorsión armónica total del 2,5 %, que vas a explicar en la sección «Con el ordenador». En el capítulo 20 de *Electrónica analógica*, los diodos recortaban la ganancia de golpe y daban un 4,3 %; un limitador suave, cuya ganancia baja poco a poco con la amplitud, distorsiona menos.

## La bifurcación de Hopf

Al subir K₀ por encima de 3, el oscilador de Wien pasa de no oscilar a oscilar con una amplitud que crece desde cero. En el plano de fases, el par de autovalores complejos del origen cruza el eje imaginario, el origen pasa de foco estable a inestable y, a la vez, **nace** un ciclo límite estable a su alrededor, de tamaño proporcional a √(K₀ − 3). Es una **bifurcación de Hopf supercrítica**, y la ley de la raíz cuadrada es su firma:

```python
def amplitud_wien(k0, s_fin=800.0, h=0.05):
    """Amplitud final de vp con el modelo adimensional vp″ − ((K0 − 3) − 3·K3·vp²)·vp′ + vp = 0."""
    mu = k0 - 3
    f = lambda x: [x[1], (mu - 3 * K3 * x[0] ** 2) * x[1] - x[0]]
    m = maximos(f, [0.1, 0.0], h, s_fin)
    return m[-1][1] if m and m[-1][1] > 1e-3 else 0.0


for k0 in (2.9, 3.05, 3.2, 3.4, 3.8):
    prevista = math.sqrt(4 * (k0 - 3) / (3 * K3)) if k0 > 3 else 0.0
    print(k0, round(amplitud_wien(k0), 3), round(prevista, 3))
```

```text
2.9 0.0 0.0
3.05 0.5 0.5
3.2 1.0 1.0
3.4 1.415 1.414
3.8 2.006 2.0
```

Por debajo de 3 no hay ciclo (la oscilación de 0,1 V inicial se apaga); por encima, la amplitud sigue √(5·(K₀ − 3)) muy de cerca, y se separa un poco cuando μ = K₀ − 3 deja de ser pequeño, como en la tabla de amplitudes de Van der Pol. La versión precisa del teorema de Hopf (con sus hipótesis: el par de autovalores cruza el eje con velocidad no nula, y un coeficiente de la parte cúbica que decide el tipo) está en los textos de bifurcaciones; aquí basta la idea y su consecuencia práctica.

Hay una segunda variante, la **subcrítica**, en la que el ciclo que nace es inestable y está por debajo del umbral. El sistema no empieza a oscilar suavemente: salta de golpe a una oscilación grande, y para pararlo hay que bajar el parámetro bastante por debajo del umbral de arranque. Es una histéresis: el aleteo de algunas estructuras y ciertos osciladores que arrancan «a patadas» funcionan así. Si un oscilador se niega a arrancar con amplitud pequeña y, cuando arranca, lo hace a lo grande, sospecha de una bifurcación subcrítica.

![Amplitud del oscilador de Wien en la entrada positiva, de 0 a 2,4 voltios, frente a la ganancia de pequeña señal K0, de 2,8 a 4. Hasta K0 igual a 3 la amplitud es cero, sobre el eje, con una recta azul gruesa; en K0 igual a 3, con un punto hueco y el rótulo Hopf, nace la curva amarilla de la raíz cuadrada de 5 por K0 menos 3, que sube rápido al principio y luego más despacio, hasta 2,24 en K0 igual a 4. Puntos azules sobre la curva son las amplitudes simuladas en 3,05, 3,1, 3,2, 3,4, 3,6 y 3,8, que coinciden con ella salvo una pequeña separación por encima en las ganancias altas. Una recta discontinua horizontal en el valor 0 desde K0 igual a 3 hacia la derecha marca el equilibrio, que sigue existiendo pero es inestable.](figures/12-ode-hopf.svg "La bifurcación de Hopf del puente de Wien: el ciclo nace en K0 = 3 con una amplitud que crece como √(K0 − 3)")

## Con el ordenador: distorsión frente a arranque

¿Por qué no bajar K₀ hasta 3,01 y tener una senoide casi perfecta? Porque μ = K₀ − 3 controla dos cosas a la vez. La distorsión: la teoría de perturbaciones de Van der Pol da, para μ pequeño, un tercer armónico de amplitud relativa μ/8 respecto al fundamental (el siguiente término de la serie en μ; la deducción es larga y no se hace aquí). Y el **tiempo de arranque**: cerca del origen, la amplitud crece como e^(μ·s/2) (la parte real de los autovalores), así que la constante de tiempo de la envolvente es 2·R·C/μ. Menos distorsión significa un oscilador más lento en arrancar y en corregir una perturbación, y más sensible a las tolerancias, porque una ganancia que se quede por debajo de 3 por un error de componentes ya no arranca.

Para medir la distorsión hace falta el espectro de una oscilación ya establecida. Basta una transformada discreta de Fourier de un periodo (capítulo 5 de *Señales y control*; la FFT de su capítulo 6 no hace falta para unos pocos armónicos), muestreando el ciclo en el tiempo adimensional:

```python
def ciclo(mu, puntos=512):
    """Un periodo del ciclo límite de vp, muestreado en `puntos` instantes iguales."""
    f = lambda x: [x[1], (mu - 3 * K3 * x[0] ** 2) * x[1] - x[0]]
    m = maximos(f, [0.1, 0.0], 0.01, 60 / mu + 60)
    (t1, a1), (t2, _) = m[-2], m[-1]
    h = (t2 - t1) / puntos
    x, muestras = [a1, 0.0], []
    for _ in range(puntos):
        muestras.append(x[0])
        x = paso_rk4(f, x, h)
    return muestras


def thd(muestras, armonicos=9):
    n = len(muestras)
    amp = [abs(sum(v * cmath.exp(-2j * math.pi * k * j / n) for j, v in enumerate(muestras))) * 2 / n
           for k in range(1, armonicos + 1)]
    return math.sqrt(sum(a * a for a in amp[1:])) / amp[0]


for k0 in (3.05, 3.2, 3.5):
    mu = k0 - 3
    print(k0, f"{100 * thd(ciclo(mu)):.2f} %", f"{100 * mu / 8:.2f} %", round(2 * RC / mu * 1e3, 1), "ms")
```

```text
3.05 0.62 % 0.62 % 6.0 ms
3.2 2.50 % 2.50 % 1.5 ms
3.5 6.20 % 6.25 % 0.6 ms
```

Con K₀ = 3,2, un 2,50 % de distorsión, la misma que midió ngspice con su `fourier` (2,497 %) y la que predice μ/8. Con 3,05, la distorsión baja a la cuarta parte (0,62 %), pero la envolvente tarda 6 ms en lugar de 1,5 en cada constante de tiempo, y un 1,6 % de error en la ganancia (de las resistencias que la fijan) basta para que el oscilador no arranque. Con 3,5 arranca en un periodo y distorsiona un 6 %, donde la regla μ/8 ya empieza a fallar porque μ no es tan pequeño. Es el compromiso que el capítulo 25 de *Electrónica analógica* resuelve con un control de amplitud lento (una NTC o un JFET): una ganancia que se ajusta despacio, promediada en muchos ciclos, deja la μ instantánea casi en cero y da distorsiones de centésimas de punto.

## Resumen

- Un **ciclo límite** es una órbita cerrada aislada. No existe en sistemas lineales; es el modelo de cualquier oscilador autónomo, con una amplitud y una forma que no dependen de la condición inicial.
- **Van der Pol**, x″ − μ(1 − x²)x′ + x = 0: rozamiento negativo con señal pequeña y positivo con grande. El origen es un foco inestable y todo acaba en un ciclo de amplitud ≈ 2 (método del promedio: ∮ (1 − x²)·v² dt = 0). Con μ = 1, amplitud 2,0086 y periodo 6,6633.
- **Poincaré-Bendixson**: en el **plano**, una región cerrada y acotada, atrapante y **sin equilibrios** contiene una órbita cerrada. En tres dimensiones no vale (caos, capítulo 18).
- La **sección de Poincaré** convierte el ciclo en el punto fijo de un mapa; su **multiplicador** (0,283 con μ = 0,2; 8,6·10⁻⁴ con μ = 1) es e^(∮ traza J dt) en el plano.
- Con **μ grande**, oscilaciones de **relajación**: tramos lentos por la variedad lenta y saltos rápidos; periodo ≈ (3 − 2 ln 2)·μ. Con μ = 1000, RK4 de paso fijo necesitaría millones de pasos por periodo: **rigidez** (capítulo 16).
- El **puente de Wien** es lineal con traza (K − 3)/RC: K = 3 es el eje de los centros. Con una ganancia g(v) = K₀v − K₃v³ es exactamente Van der Pol con μ = K₀ − 3; amplitud √(4(K₀ − 3)/(3K₃)), tercer armónico ≈ μ/8, constante de arranque 2RC/μ.
- **Hopf**: al cruzar un par complejo el eje imaginario nace un ciclo; si es **supercrítica**, con amplitud ∝ √(parámetro − umbral); si es **subcrítica**, el sistema salta a una oscilación grande, con histéresis.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. El sistema r′ = r·(1 − r²), θ′ = 1, en coordenadas polares, ¿tiene ciclos límite? ¿Son estables? Dibuja mentalmente el retrato y explica qué región de Poincaré-Bendixson lo garantizaría.</summary>

Las ecuaciones están desacopladas. θ′ = 1 dice que todo gira en sentido antihorario a 1 rad/s. r′ = r·(1 − r²) es una ecuación autónoma de una variable (capítulo 4) con equilibrios r = 0 y r = 1: r′ > 0 entre 0 y 1, y r′ < 0 por encima de 1, así que r = 1 es estable. En el plano, r = 1 es la circunferencia unidad, recorrida con periodo 2π: un **ciclo límite estable**, y el origen es un foco inestable. Una región de Poincaré-Bendixson es el anillo 1/2 ≤ r ≤ 2: en r = 1/2, r′ = 3/8 > 0 (el campo apunta hacia fuera del agujero, es decir, hacia el anillo) y en r = 2, r′ = −6 < 0 (apunta hacia dentro); no contiene equilibrios porque el origen queda fuera. Es el ejemplo más sencillo de ciclo límite, y es la forma normal de la bifurcación de Hopf supercrítica: con r′ = r·(μ − r²), el ciclo tiene radio √μ.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula con `integral_traza` el multiplicador del ciclo de Van der Pol para μ = 0,1, 0,5, 1 y 3, y compáralo con e^(−2πμ). ¿Por qué coinciden con μ pequeño y se separan después?</summary>

```python
for mu in (0.1, 0.5, 1.0, 3.0):
    fm = van_der_pol(mu)
    a = maximos(fm, [2.0, 0.0], 1e-3, 100.0)[-1][1]
    print(mu, f"{math.exp(integral_traza(fm, mu, a)):.2e}", f"{math.exp(-2 * math.pi * mu):.2e}")
```

```text
0.1 5.33e-01 5.33e-01
0.5 3.92e-02 4.32e-02
1.0 8.60e-04 1.87e-03
3.0 6.99e-16 6.51e-09
```

Con μ pequeño, el ciclo es casi x = 2·cos t, v = −2·sin t, con periodo 2π, y la integral de la traza es ∮ μ·(1 − 4·cos² t) dt = μ·(2π − 4π) = −2πμ: el multiplicador es e^(−2πμ), que con μ = 0,1 coincide en tres cifras. Al crecer μ, el ciclo se deforma: pasa cada vez más tiempo en los tramos lentos con |x| entre 1 y 2, donde 1 − x² es negativo, y el periodo se alarga (6,66 con μ = 1, 19,1 con μ = 10). La integral se hace más negativa que −2πμ y el multiplicador cae más deprisa que la exponencial: con μ = 3, a 7·10⁻¹⁶. Un ciclo de relajación atrae casi instantáneamente: tras cualquier perturbación, el oscilador vuelve a su forma en una vuelta. Es la misma conclusión que la sección «Con el ordenador»: con μ pequeño, menos distorsión y una convergencia más lenta.
</details>

<details class="ej" markdown="1">
<summary>3. En un oscilador de Wien con K₀ = 3,2, el operacional se alimenta a ±5 V y la salida máxima es de 4,5 V. ¿Qué K₃ hace falta para que la salida de pico se quede en 3 V? ¿Cuánto vale entonces la amplitud en la entrada +?</summary>

La salida es g(vp) = K₀·vp − K₃·vp³, y en el ciclo la amplitud de vp es A = √(4·(K₀ − 3)/(3·K₃)), así que la salida de pico es aproximadamente g(A) (el tercer armónico es solo un 2,5 %). Con K₀ = 3,2: g(A) = A·(3,2 − K₃·A²) y K₃·A² = 0,8/3, de modo que g(A) = A·(3,2 − 0,2667) = 2,933·A. Para 3 V a la salida, A = 3/2,933 = 1,023 V y K₃ = 0,8/(3·A²) = 0,255 V⁻². Es decir: la ganancia efectiva sobre la amplitud del ciclo es 2,93, por debajo de 3, porque el término cúbico la reduce en los picos y la media sobre un ciclo (3/4 de K₃·A² en el fundamental) tiene que dejarla en 3 justos: 3,2 − (3/4)·0,8/3 = 3. Con la salida a 3 V queda margen hasta los 4,5 V del operacional, y el modelo ideal sigue valiendo; si la no linealidad del amplificador fuera la de los raíles, el recorte sería brusco y la distorsión subiría, como en el capítulo 20 de *Electrónica analógica*.
</details>
