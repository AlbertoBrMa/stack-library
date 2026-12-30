# Depredadores, presas y epidemias

Los capítulos 10 a 12 trataban de circuitos y máquinas, donde las ecuaciones salen de leyes físicas bien medidas: Kirchhoff, Newton, la ley de Faraday. Este trata de dos modelos de poblaciones que se escriben con una idea sencilla y mucha simplificación: **Lotka-Volterra**, el de las presas y sus depredadores, y **SIR**, el de una epidemia. Son famosos por dos razones. La primera, que explican de forma cualitativa cosas que se observan: oscilaciones de poblaciones desfasadas, un umbral por debajo del cual una epidemia no arranca, un pico y un final antes de que se contagie todo el mundo. La segunda, que sus conclusiones dependen del modelo de una forma que conviene haber visto con números antes de creerse una predicción.

En este capítulo vas a encontrar la cantidad que Lotka-Volterra conserva y comprobarla, ver por qué Euler la rompe, calcular el número reproductivo R0, el pico de infectados y el tamaño final de una epidemia (este último, resolviendo una ecuación con Newton), y comprobar cómo cambian las conclusiones al cambiar el modelo: una presa que no puede crecer sin límite, o una enfermedad con periodo de incubación. Las herramientas son las de los capítulos 10 y 11: equilibrios, jacobianos, retratos de fase y cantidades conservadas.

## Lotka-Volterra

Alfred Lotka y Vito Volterra propusieron el modelo, por separado, a mediados de los años veinte: Volterra, para explicar por qué durante la Primera Guerra Mundial, con menos pesca en el Adriático, habían aumentado los peces depredadores en las capturas. Con x las presas e y los depredadores:

```text
x′ = a·x − b·x·y        (las presas crecen solas y se las comen)
y′ = −c·y + d·x·y       (los depredadores mueren solos y crecen comiendo)
```

Las hipótesis son fuertes y conviene decirlas: sin depredadores, las presas crecen exponencialmente sin límite (comida infinita); sin presas, los depredadores se extinguen exponencialmente; los encuentros son proporcionales al producto x·y (mezcla homogénea, como las moléculas de una reacción), y no hay retardos, edades ni azar. Los valores de referencia del libro son a = 1, b = 0,1, c = 1,5, d = 0,075, desde (10, 5), en unidades de población y tiempo arbitrarias.

Los equilibrios salen de anular las dos derivadas: x·(a − b·y) = 0 e y·(−c + d·x) = 0. Hay dos: (0, 0), la extinción, y (c/d, a/b) = (20, 10), la coexistencia. El jacobiano es

```text
J = | a − b·y    −b·x     |
    |  d·y      −c + d·x  |
```

En (0, 0) es diag(a, −c) = diag(1, −1,5): una **silla** (capítulo 10). En (20, 10), J = [[0, −2], [0,75, 0]]: traza 0 y determinante 1,5, un **centro** del jacobiano, con ω = √(a·c) = 1,22 y un periodo de pequeñas oscilaciones de 2π/√(a·c) = 5,13. Un centro no es hiperbólico, y el capítulo 11 avisó: la linealización no decide si las órbitas se cierran.

Esta vez la respuesta la da una **cantidad conservada**, como la energía del péndulo. Dividiendo las dos ecuaciones, dy/dx = y·(−c + d·x)/(x·(a − b·y)), que es separable (capítulo 3): (a − b·y)/y·dy = (−c + d·x)/x·dx. Integrando los dos lados:

V(x, y) = d·x − c·ln x + b·y − a·ln y = constante

Compruébalo derivando: V′ = (d − c/x)·x′ + (b − a/y)·y′ = (d·x − c)·(a − b·y) + (b·y − a)·(−c + d·x) = 0. V tiene un mínimo en (20, 10) y sus curvas de nivel alrededor son cerradas, así que **todas las órbitas con x, y > 0 son cerradas**: el centro es un centro de verdad. Las poblaciones oscilan para siempre, con una amplitud que depende de la condición inicial. Compruébalo con RK4, midiendo el periodo entre dos máximos de x:

```python
import math
import random

A, B, C, D = 1.0, 0.1, 1.5, 0.075


def lotka_volterra(x):
    return [A * x[0] - B * x[0] * x[1], -C * x[1] + D * x[0] * x[1]]


def V(x):
    return D * x[0] - C * math.log(x[0]) + B * x[1] - A * math.log(x[1])


def paso_rk4(f, x, h):
    k1 = f(x)
    k2 = f([a + h / 2 * b for a, b in zip(x, k1)])
    k3 = f([a + h / 2 * b for a, b in zip(x, k2)])
    k4 = f([a + h * b for a, b in zip(x, k3)])
    return [a + h / 6 * (b1 + 2 * b2 + 2 * b3 + b4) for a, b1, b2, b3, b4 in zip(x, k1, k2, k3, k4)]


x, t, h, maximos = [10.0, 5.0], 0.0, 1e-3, []
v0 = V(x)
deriva = 0.0
while t < 30:
    y = paso_rk4(lotka_volterra, x, h)
    if lotka_volterra(x)[0] > 0 >= lotka_volterra(y)[0]:
        maximos.append((t, x[0]))
    x, t = y, t + h
    deriva = max(deriva, abs(V(x) - v0))
print(round(v0, 4), deriva < 1e-12, [round(m, 2) for _, m in maximos[:3]])  # => -3.8133 True [40.6, 40.6, 40.6]
print(round(maximos[1][0] - maximos[0][0], 2), round(2 * math.pi / math.sqrt(A * C), 2))  # => 5.48 5.13
```

V cambia menos de 10⁻¹² durante 30 unidades de tiempo y las presas llegan una y otra vez a 40,6. El periodo de esta órbita es 5,48, más largo que los 5,13 de las oscilaciones pequeñas: como en el péndulo (capítulo 11), el periodo depende de la amplitud, la marca de un centro no lineal.

### El principio de Volterra

Las medias sobre un ciclo tienen una propiedad que no depende de la amplitud. Como x′/x = a − b·y, la derivada de ln x es a − b·y; integrando sobre un periodo T, ln x vuelve a su valor y queda 0 = a·T − b·∫y dt. La **media de los depredadores es a/b** y, de la otra ecuación, la de las presas es c/d: las coordenadas del equilibrio, sea cual sea la órbita.

Ahora añade una pesca que se lleva una fracción e de cada especie por unidad de tiempo: a pasa a a − e y c pasa a c + e. Las medias se mueven a ((c + e)/d, (a − e)/b): **la pesca aumenta la media de presas y reduce la de depredadores**. Es lo que Volterra quería explicar: menos pesca durante la guerra, más depredadores en las capturas. Y tiene una consecuencia práctica incómoda, la de un insecticida que mata por igual a una plaga y a sus depredadores: a la larga, más plaga.

```python
def medias(e, h=1e-3):
    f = lambda x: [(A - e) * x[0] - B * x[0] * x[1], -(C + e) * x[1] + D * x[0] * x[1]]
    x, t, tiempos = [10.0, 5.0], 0.0, []
    sx = sy = 0.0
    while len(tiempos) < 3:
        y = paso_rk4(f, x, h)
        if f(x)[0] > 0 >= f(y)[0]:
            tiempos.append(t)
        if len(tiempos) == 1:                       # integra solo entre el primer y el segundo máximo
            sx, sy = sx + h * x[0], sy + h * x[1]
        if len(tiempos) == 2:
            break
        x, t = y, t + h
    periodo = tiempos[1] - tiempos[0]
    return round(sx / periodo, 2), round(sy / periodo, 2)


print(medias(0.0), medias(0.2))  # => (20.0, 10.0) (22.67, 8.0)
```

## Por qué Euler rompe la órbita

Con RK4, V se conserva casi exactamente. Con Euler hacia delante (capítulo 25 de *Cálculo*), no:

```python
def deriva_euler(h, t_fin=50.0):
    x = [10.0, 5.0]
    for _ in range(round(t_fin / h)):
        f = lotka_volterra(x)
        x = [a + h * b for a, b in zip(x, f)]
    return V(x) - v0


def deriva_rk4(h, t_fin=50.0):
    x = [10.0, 5.0]
    for _ in range(round(t_fin / h)):
        x = paso_rk4(lotka_volterra, x, h)
    return V(x) - v0


for h in (0.02, 0.01, 0.005):
    print(h, round(deriva_euler(h), 3), f"{deriva_rk4(h):.1e}")
```

```text
0.02 1.429 1.5e-08
0.01 0.511 1.0e-09
0.005 0.21 6.5e-11
```

Con Euler, V crece en cada vuelta: la trayectoria es una espiral hacia fuera, cada vez con picos más altos y valles más cerca de la extinción. Y crece siempre, no oscila alrededor del valor bueno: el error no es ruido, es un **sesgo**. La razón es geométrica. Cerca del equilibrio, el sistema es un centro, y el paso de Euler, **x** + h·A·**x**, tiene autovalores 1 + h·λ = 1 ± j·h·ω, de módulo √(1 + h²ω²) > 1: cada paso multiplica la distancia al centro por algo mayor que 1. Lejos del equilibrio la cuenta es más complicada, pero el efecto es el mismo: Euler va por la tangente a la órbita, y la tangente de una curva convexa siempre queda **fuera**. Al dividir h por dos, la deriva se divide por algo más de dos (1,43, 0,51, 0,21; no exactamente dos, porque con h = 0,02 la órbita ya se ha abierto tanto que pasa por zonas donde el error por paso es mayor): un método de orden 1. RK4 la divide por unas dieciséis (2⁴): orden 4.

Una deriva así cambia la conclusión: con Euler y h = 0,02, el modelo dice que las oscilaciones crecen y que en algún momento las presas caerán tan bajo que se extinguirán por azar, cuando el modelo, de verdad, oscila para siempre. Los métodos **simplécticos** del capítulo 17 no conservan V exactamente, pero mantienen su error acotado durante tiempos muy largos; para Lotka-Volterra, en las variables (ln x, ln y) el sistema tiene la estructura que esos métodos aprovechan.

![Arriba, presas y depredadores frente al tiempo, de 0 a 20: la curva azul de las presas oscila entre unos 8 y 40,6, y la amarilla de los depredadores entre unos 3 y 23, con sus máximos un poco después de los de las presas; tres ciclos y medio de periodo 5,48. Abajo, el plano de fases con las presas x en horizontal, de 0 a 50, y los depredadores y en vertical, de 0 a 25: tres órbitas cerradas azules, curvas de nivel de V, alrededor del equilibrio (20, 10), un punto lleno, recorridas en sentido antihorario; la más pequeña pasa por (17, 10), la mediana por (14, 10) y la grande por el punto inicial (10, 5), con las presas hasta 40,6 y los depredadores hasta 23. Una trayectoria amarilla discontinua, la de Euler con paso 0,02 desde el mismo punto, da cuatro vueltas abriéndose en espiral hacia fuera, cada vez más lejos de las órbitas.](figures/13-ode-lotka-volterra.svg "Lotka-Volterra: oscilaciones desfasadas, órbitas cerradas de V constante y la espiral hacia fuera de Euler")

## Una presa que no crece sin límite

El modelo supone que, sin depredadores, las presas crecerían como e^(a·t) para siempre. Si en lugar de eso tienen una capacidad máxima K (la logística del capítulo 4), la primera ecuación pasa a ser x′ = a·x·(1 − x/K) − b·x·y. Con K = 100, el equilibrio de coexistencia se mueve a x = c/d = 20, y = (a/b)·(1 − 20/K) = 8, y su jacobiano deja de tener traza nula:

```python
K = 100.0


def con_capacidad(x):
    return [A * x[0] * (1 - x[0] / K) - B * x[0] * x[1], -C * x[1] + D * x[0] * x[1]]


eq = [C / D, A / B * (1 - C / D / K)]
j = [[A * (1 - 2 * eq[0] / K) - B * eq[1], -B * eq[0]], [D * eq[1], -C + D * eq[0]]]
tr, det = j[0][0] + j[1][1], j[0][0] * j[1][1] - j[0][1] * j[1][0]
print([round(v, 3) for v in eq], round(tr, 3), round(det, 3), round(tr * tr / 4 - det, 3))  # => [20.0, 8.0] -0.2 1.2 -1.19
x = [10.0, 5.0]
for _ in range(10000):
    x = paso_rk4(con_capacidad, x, 0.01)
print([round(v, 2) for v in x])  # => [20.0, 8.0]
```

Traza −0,2 y discriminante negativo: un **foco estable**, hiperbólico. Las oscilaciones se amortiguan, con una envolvente e^(−0,1·t), y en 100 unidades de tiempo las poblaciones se han quedado quietas en (20, 8). Un término que con K = 100 parecía una corrección pequeña ha cambiado la conclusión cualitativa: de oscilaciones eternas a un equilibrio estable. Es lo que el capítulo 10 llamaba la fragilidad del centro: cualquier perturbación del modelo lo convierte en un foco, y el signo de la perturbación decide si estable o inestable. Las oscilaciones persistentes que se observan en algunas poblaciones reales (el ejemplo clásico son las pieles de liebres y linces que compraba la Compañía de la Bahía de Hudson) se explican mejor con un **ciclo límite**, que no depende de la condición inicial, que con el centro de Lotka-Volterra: un modelo con una respuesta de los depredadores que se satura con muchas presas puede tenerlo, por una bifurcación de Hopf como la del capítulo 12.

## El modelo SIR

En el modelo de Kermack y McKendrick (1927), la población se divide en tres fracciones: susceptibles S, infectados I y recuperados R, con S + I + R = 1. Cada infectado contagia a un ritmo β a los susceptibles con los que se encuentra (proporcional a S·I, la misma mezcla homogénea que antes) y se recupera a un ritmo γ, con lo que pasa de media 1/γ días contagiando:

```text
S′ = −β·S·I
I′ = β·S·I − γ·I
R′ = γ·I
```

Las hipótesis, otra vez, explícitas: población cerrada (sin nacimientos, muertes ni viajes), mezcla homogénea (todo el mundo se cruza con todo el mundo por igual), inmunidad permanente y contagio inmediato, sin incubación. Con los valores de referencia, β = 0,3 por día y γ = 0,1 por día: diez días contagiando de media.

El número que lo decide casi todo es el **número reproductivo básico**, R0 = β/γ = 3: cuántos contagios produce un infectado durante toda su enfermedad en una población enteramente susceptible. De la segunda ecuación, I′ = γ·I·(R0·S − 1): los infectados **crecen si y solo si R0·S > 1**. Con R0 < 1 la epidemia no arranca. Con R0 > 1 crece mientras S > 1/R0 y alcanza su **pico** justo cuando S = 1/R0. El umbral 1 − 1/R0 (aquí, dos tercios) es la fracción inmune a partir de la cual una nueva introducción ya no crece: la **inmunidad de grupo**.

El pico tiene fórmula. Dividiendo las dos primeras ecuaciones, dI/dS = −1 + 1/(R0·S), separable: I + S − ln S/R0 se conserva (la cantidad conservada de este sistema, como V la de Lotka-Volterra). Igualándola entre el inicio y el pico, donde S = 1/R0:

```text
I_máx = I0 + S0 − 1/R0 − ln(R0·S0)/R0
```

```python
BETA, GAMMA = 0.3, 0.1
R0 = BETA / GAMMA
S0, I0 = 0.999, 0.001


def sir(x):
    s, i, _ = x
    return [-BETA * s * i, BETA * s * i - GAMMA * i, GAMMA * i]


x, t, h, pico = [S0, I0, 0.0], 0.0, 0.01, (0.0, 0.0)
while t < 300:
    x, t = paso_rk4(sir, x, h), t + h
    if x[1] > pico[1]:
        pico = (t, x[1])
formula = I0 + S0 - 1 / R0 - math.log(R0 * S0) / R0
print(round(pico[0], 1), round(pico[1], 4), round(formula, 4))  # => 38.4 0.3008 0.3008
print([round(v, 4) for v in x])  # => [0.0594, 0.0, 0.9406]
```

El pico llega el día 38,4 con un 30,1 % de la población infectada a la vez, el número de la fórmula. Y al final, con los infectados ya en cero, queda un **5,9 % de susceptibles** que nunca se contagiaron. La epidemia se apaga antes de que se contagie todo el mundo, porque cuando S baja de 1/R0 cada infectado contagia a menos de uno.

## El tamaño final, con Newton

Ese 5,9 % también se puede calcular sin simular. De la primera y la tercera ecuación, dS/dR = −R0·S, así que S = S0·e^(−R0·R). Al final, I = 0 y R∞ = 1 − S∞:

```text
S∞ = S0·e^(−R0·(1 − S∞))
```

Una ecuación en S∞ sin solución con funciones elementales (se puede escribir con la función W de Lambert, que no está en `math`). Se resuelve con Newton (capítulo 8 de *Cálculo*) sobre g(s) = s − S0·e^(−R0·(1 − s)), con g′(s) = 1 − R0·S0·e^(−R0·(1 − s)). Cuidado con el punto de partida: g tiene dos raíces cerca de [0, 1] (con S0 = 1 la otra sería s = 1 exactamente, la epidemia que no empieza; con S0 = 0,999 está muy cerca de 1), y Newton desde s = 1 se iría a la equivocada. Desde s = 0, g es creciente y convexa hasta la raíz buena, y Newton converge a ella:

```python
def tamano_final(r0, s0=S0, tol=1e-14):
    s = 0.0
    for paso in range(1, 50):
        g = s - s0 * math.exp(-r0 * (1 - s))
        dg = 1 - r0 * s0 * math.exp(-r0 * (1 - s))
        s -= g / dg
        if abs(g / dg) < tol:
            return 1 - s, paso
    raise ArithmeticError("Newton no converge")


z, pasos = tamano_final(R0)
print(round(z, 4), pasos)  # => 0.9406 5
for r0 in (1.5, 2.0, 2.5, 3.0, 4.0):
    print(r0, round(tamano_final(r0)[0], 3), round(1 - 1 / r0, 3))
```

```text
1.5 0.584 0.333
2.0 0.797 0.5
2.5 0.893 0.6
3.0 0.941 0.667
4.0 0.98 0.75
```

En cinco pasos, el 94,06 % de la simulación. La tabla compara el tamaño final con el umbral de inmunidad de grupo: la epidemia libre siempre **se pasa** del umbral, porque en el pico, cuando S cruza 1/R0, todavía hay un 30 % de infectados que siguen contagiando mientras se recuperan. Es la diferencia entre llegar a la inmunidad de grupo sin control (un 94 % de contagiados con R0 = 3) y llegar con vacunación (un 67 %). Una consecuencia de la ecuación que no se ve en la simulación: el tamaño final no depende de β y γ por separado, solo de su cociente R0, y no depende del ritmo de la epidemia, solo de su número reproductivo.

## Cómo cambian las conclusiones con el modelo

SIR supone que se contagia desde el primer día. Muchas enfermedades tienen un periodo de **latencia**, infectado pero todavía sin contagiar. El modelo **SEIR** añade los expuestos E: S′ = −β·S·I, E′ = β·S·I − σ·E, I′ = σ·E − γ·I, R′ = γ·I, con 1/σ días de latencia. Con σ = 0,2 por día (cinco días, un valor elegido para el ejemplo), ¿qué cambia?

```python
SIGMA = 0.2


def seir(x):
    s, e, i, _ = x
    return [-BETA * s * i, BETA * s * i - SIGMA * e, SIGMA * e - GAMMA * i, GAMMA * i]


x, t, pico = [S0, 0.0, I0, 0.0], 0.0, (0.0, 0.0)
while t < 400:
    x, t = paso_rk4(seir, x, h), t + h
    if x[2] > pico[1]:
        pico = (t, x[2])
print(round(pico[0], 1), round(pico[1], 4), round(x[3], 4))  # => 74.3 0.1967 0.9406
```

El **tamaño final es el mismo**, 94,06 %: la ecuación del tamaño final sale igual (R0 sigue siendo β/γ, porque todo expuesto acaba infectado), y la latencia no cambia cuánta gente se contagia. Pero el pico llega el día 74 en lugar del 38 y es de un 19,7 % en lugar de un 30,1 %: la misma epidemia, el doble de lenta y con un pico un tercio más bajo. Para dimensionar camas de hospital, la elección del modelo es la diferencia entre un 20 y un 30 % de la población enferma a la vez, con los mismos R0 y γ.

Y hay un cambio más peligroso, que aparece cuando los parámetros no se conocen y hay que **estimarlos** de los datos, como en la sección siguiente. Otros cambios del modelo dan otras sorpresas: con inmunidad que se pierde (SIRS), la enfermedad no desaparece y el sistema tiene un equilibrio endémico, un foco estable con oscilaciones amortiguadas; con estructura de edades o de contactos (no todo el mundo se cruza con todo el mundo), el umbral de inmunidad de grupo puede ser menor que 1 − 1/R0, porque los primeros en contagiarse son los que más contactos tienen. Lo verás con azar y redes en *Probabilidad y procesos aleatorios*.

![Fracción de la población frente al tiempo en días, de 0 a 160. En azul, el modelo SIR: los susceptibles bajan de 1 a 0,059 en forma de escalón suave, los infectados forman una campana con el pico de 0,301 el día 38,4, y los recuperados suben de 0 a 0,941. En amarillo, discontinuo, el modelo SEIR con cinco días de latencia: los infectados forman una campana más baja y más ancha, con el pico de 0,197 el día 74,3, y los recuperados suben más despacio hasta el mismo 0,941. Una recta horizontal gris marca un tercio, la fracción de susceptibles en la que se alcanza el pico, uno entre R0.](figures/13-ode-sir.svg "SIR y SEIR con R0 = 3: el mismo tamaño final, pero con latencia el pico llega el doble de tarde y es un tercio más bajo")

## Con el ordenador: estimar R0 con el modelo equivocado

Al principio de una epidemia, lo único que se mide bien es el **ritmo de crecimiento** de los casos: con S ≈ 1, el sistema es lineal y los infectados crecen como e^(r·t). Con SIR, I′ = (β − γ)·I, así que r = γ·(R0 − 1) y R0 = 1 + r/γ. Con SEIR, r es el autovalor positivo del jacobiano de (E, I) en S = 1, que cumple (r + σ)·(r + γ) = σ·β, y de ahí R0 = (1 + r/σ)·(1 + r/γ). Si la enfermedad tiene latencia pero se analiza con SIR, ¿qué R0 sale?

Genera datos sintéticos de la epidemia SEIR (los casos activos diarios de una población de un millón que empieza con diez infectados, con un 10 % de ruido multiplicativo), ajusta una recta a su logaritmo entre los días 20 y 50 (mínimos cuadrados, capítulo 22 de *Cálculo*) e interpreta la pendiente con cada modelo:

```python
azar = random.Random(2026)
I0_DATOS = 1e-5                                   # diez casos en un millón
x, dias = [1 - I0_DATOS, 0.0, I0_DATOS, 0.0], []
for dia in range(51):
    dias.append((dia, 1e6 * x[2] * (1 + 0.1 * azar.gauss(0, 1))))
    for _ in range(100):
        x = paso_rk4(seir, x, 0.01)

ts = [d for d, _ in dias[20:]]
ys = [math.log(c) for _, c in dias[20:]]
tm, ym = sum(ts) / len(ts), sum(ys) / len(ys)
r = sum((t - tm) * (y - ym) for t, y in zip(ts, ys)) / sum((t - tm) ** 2 for t in ts)
r0_sir = 1 + r / GAMMA
r0_seir = (1 + r / SIGMA) * (1 + r / GAMMA)
print(round(r, 3), round(r0_sir, 2), round(r0_seir, 2))
print(round(tamano_final(r0_sir, 1 - I0_DATOS)[0], 3), round(tamano_final(r0_seir, 1 - I0_DATOS)[0], 3))
print(round(1 - 1 / r0_sir, 2), round(1 - 1 / r0_seir, 2))
```

```text
0.099 1.99 2.97
0.794 0.938
0.5 0.66
```

El ritmo medido es r = 0,099 por día (la teoría da exactamente 0,1: (r + 0,2)·(r + 0,1) = 0,06 tiene esa raíz; el ruido y el pequeño descenso de S en el día 50 lo desvían un 1 %). Con el modelo correcto, R0 = 2,97, muy cerca del 3 de verdad. Con SIR, el mismo dato da **R0 = 1,99**, y con él un tamaño final del 79 % en lugar del 94 % y un umbral de vacunación del 50 % en lugar del 66 %. El ajuste es igual de bueno en los dos casos, porque los dos modelos explican la misma recta: la diferencia no está en los datos, sino en lo que el modelo supone sobre el tiempo que pasa entre un contagio y el siguiente. Es la lección del capítulo: un ajuste perfecto no valida un modelo, y una cifra que depende de un parámetro estimado hereda todas las hipótesis del modelo con el que se estimó.

## Resumen

- **Lotka-Volterra**: equilibrios en (0, 0), una silla, y en (c/d, a/b) = (20, 10), un centro del jacobiano. La cantidad V = d·x − c·ln x + b·y − a·ln y se conserva, y por eso las órbitas son cerradas. El periodo crece con la amplitud: 5,48 desde (10, 5) frente a 5,13 en pequeñas oscilaciones.
- Las **medias** sobre un ciclo son las del equilibrio; una pesca que afecta a las dos especies aumenta la media de presas y reduce la de depredadores (principio de Volterra).
- **Euler** hace crecer V en cada vuelta (espiral hacia fuera, deriva de orden 1); RK4 la mantiene con un error de orden 4. Un método que no respeta la cantidad conservada cambia la conclusión.
- Con presas **logísticas**, el centro se convierte en un foco estable: el centro de Lotka-Volterra es frágil, y las oscilaciones persistentes reales se explican mejor con ciclos límite.
- **SIR**: R0 = β/γ; los infectados crecen si R0·S > 1; el **pico** llega cuando S = 1/R0, con I_máx = I0 + S0 − 1/R0 − ln(R0·S0)/R0 (30,1 % con R0 = 3); el **tamaño final** resuelve S∞ = S0·e^(−R0(1 − S∞)) con Newton desde s = 0 (94,1 %), por encima del umbral 1 − 1/R0.
- **SEIR**: con latencia, el mismo tamaño final pero el pico más tarde y más bajo. Y el mismo ritmo de crecimiento implica R0 distintos según el modelo: 1,99 con SIR y 2,97 con SEIR.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En el modelo SIR con R0 = 3, ¿qué fracción de la población hay que vacunar antes de que llegue la enfermedad para que no haya epidemia? ¿Y si la vacuna solo protege al 80 % de los vacunados?</summary>

Vacunar a una fracción p deja S0 ≈ 1 − p, y la epidemia no crece si R0·S0 < 1, es decir, si p > 1 − 1/R0 = 2/3: hay que vacunar a más del 66,7 %. Si la vacuna solo protege a un 80 %, la fracción realmente inmune es 0,8·p, y hace falta 0,8·p > 2/3, p > 0,833: un 83,3 %. Con R0 = 4, el umbral sería 0,75/0,8 = 0,94, y con una eficacia del 70 % sería imposible (1,07 > 1). Por eso el umbral de inmunidad de grupo depende tanto de R0 como de la eficacia, y por eso un R0 mal estimado (como el de la sección «Con el ordenador») lleva a un objetivo de vacunación equivocado: con R0 = 2 se pediría un 62,5 % con esa vacuna, cuando hace falta un 83,3 %.
</details>

<details class="ej" markdown="1">
<summary>2. Comprueba numéricamente que en SIR la cantidad I + S − ln S/R0 se conserva, y úsala para calcular cuántos infectados hay cuando los susceptibles han bajado al 50 %.</summary>

```python
def invariante(x):
    return x[1] + x[0] - math.log(x[0]) / R0


x, peor, mitad = [S0, I0, 0.0], 0.0, None
w0 = invariante(x)
for _ in range(20000):
    x = paso_rk4(sir, x, 0.01)
    peor = max(peor, abs(invariante(x) - w0))
    if mitad is None and x[0] <= 0.5:
        mitad = x[1]
print(peor < 1e-10, round(mitad, 3), round(w0 - 0.5 + math.log(0.5) / R0, 3))  # => True 0.269 0.269
```

El invariante cambia menos de 10⁻¹⁰ en 200 días. Cuando S = 0,5, I = (I0 + S0 − ln S0/R0) − 0,5 + ln 0,5/R0 = 0,269: un 26,9 % de infectados activos. Todavía no es el pico, que llega cuando S baja a 1/3: los infectados siguen subiendo hasta el 30,1 %. El invariante permite contestar esta clase de preguntas sin tiempo: qué relación hay entre S e I, no cuándo ocurre. Es lo mismo que la energía en el péndulo del capítulo 11: el retrato de fase entero sale de la cantidad conservada, y el tiempo hay que integrarlo aparte.
</details>

<details class="ej" markdown="1">
<summary>3. Un modelo de dos servicios en producción que compiten por la misma caché (x e y, fracción de la caché que ocupa cada uno) se escribe x′ = x·(1 − x − α·y), y′ = y·(1 − y − α·x). Encuentra los equilibrios y clasifícalos para α = 0,5 y α = 2. ¿Qué predice cada caso?</summary>

Los equilibrios son (0, 0), (1, 0), (0, 1) y el de coexistencia, que resuelve 1 − x − α·y = 0 y 1 − y − α·x = 0: x = y = 1/(1 + α). El jacobiano es [[1 − 2x − α·y, −α·x], [−α·y, 1 − 2y − α·x]].

- (0, 0): diag(1, 1), un nodo inestable en los dos casos.
- (1, 0): [[−1, −α], [0, 1 − α]]. Con α = 0,5, autovalores −1 y 0,5: silla. Con α = 2, −1 y −1: nodo estable.
- (0, 1): igual que (1, 0), por simetría.
- Coexistencia, x = y = 1/(1 + α): el jacobiano es (1/(1 + α))·[[−1, −α], [−α, −1]], con autovalores (−1 ± α)/(1 + α). Con α = 0,5: −1 y −1/3, nodo estable. Con α = 2: −1 y 1/3, silla.

Con α < 1, cada servicio se estorba a sí mismo más que al otro y **coexisten**, cada uno con 2/3 de la caché. Con α > 1, cada uno estorba más al otro que a sí mismo y **uno de los dos echa al otro**: quién gana depende de cómo empiecen, y la frontera entre los dos destinos es la separatriz de la silla de coexistencia, que aquí es la diagonal x = y. Es el modelo de competencia de Lotka-Volterra, y su retrato de fase es exactamente lo que dibuja el proyecto del capítulo 14.
</details>
