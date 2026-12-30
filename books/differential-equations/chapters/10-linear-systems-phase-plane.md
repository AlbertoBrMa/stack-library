# Sistemas lineales y el plano de fases

En el capítulo 23 de *Álgebra lineal* resolviste **x**′ = A·**x** de dos formas: como suma de modos, cᵢ·e^(λᵢt)·**p**ᵢ, cuando A es diagonalizable, y con la exponencial de una matriz, e^(At)·**x**(0), cuando no lo es. Con eso tienes la fórmula de cualquier solución. Lo que no tienes todavía es la **imagen**: mirar una matriz de 2 × 2 y saber, sin calcular nada más que dos números, qué hacen todas las soluciones a la vez. ¿Se van todas a cero en línea recta o girando? ¿Hay direcciones por las que se escapan? ¿Dan vueltas para siempre?

Esa imagen es el **retrato de fase**, y es la herramienta de toda la Parte III. En los sistemas no lineales del capítulo 11 no habrá fórmula, pero sí retrato, y cerca de cada equilibrio será el de un sistema lineal como los de este capítulo. Aquí vas a ver los tipos de equilibrio de un sistema lineal en el plano (nodos, sillas, focos, centros y los casos frontera), el **plano traza-determinante**, que los ordena todos en un mapa, una fórmula cerrada de e^(At) para 2 × 2 que vale en todos los casos sin buscar autovectores, y lo que pasa con la clasificación en coma flotante justo en las fronteras. El ejemplo de siempre es el RLC de referencia (L = 10 mH, C = 1 µF), con su estado (i, v).

## Del tiempo al plano de fases

El RLC serie sin fuente, con R = 20 Ω, parte de i = 0 y v = −1 V: es la desviación respecto al equilibrio cuando se aplica un escalón de 1 V a un condensador descargado (capítulo 23 de *Álgebra lineal*). Kirchhoff da L·i′ = −R·i − v y C·v′ = i. En lugar de dibujar i(t) y v(t) por separado, apunta los pares (i, v) a lo largo del tiempo. La integración es la de RK4 de paso fijo del capítulo 5, copiada aquí en pocas líneas:

```python
import cmath
import math
from fractions import Fraction

L, C = 10e-3, 1e-6


def rlc(r):
    """Lado derecho del RLC serie sin fuente; estado (i, v) en A y V."""
    def f(t, x):
        i, v = x
        return [(-r * i - v) / L, i / C]
    return f


def paso_rk4(f, t, x, h):
    k1 = f(t, x)
    k2 = f(t + h / 2, [a + h / 2 * b for a, b in zip(x, k1)])
    k3 = f(t + h / 2, [a + h / 2 * b for a, b in zip(x, k2)])
    k4 = f(t + h, [a + h * b for a, b in zip(x, k3)])
    return [a + h / 6 * (b1 + 2 * b2 + 2 * b3 + b4)
            for a, b1, b2, b3, b4 in zip(x, k1, k2, k3, k4)]


def trayectoria(f, x0, h, pasos):
    puntos, x = [list(x0)], list(x0)
    for k in range(pasos):
        x = paso_rk4(f, k * h, x, h)
        puntos.append(x)
    return puntos


camino = trayectoria(rlc(20), [0.0, -1.0], 1e-6, 400)
for k in range(0, 401, 80):
    i, v = camino[k]
    print(f"{k:4d} µs  i = {1e3 * i:7.3f} mA  v = {v:7.4f} V  ángulo = {math.degrees(math.atan2(1e2 * i, v)):7.1f}°")
```

```text
   0 µs  i =   0.000 mA  v = -1.0000 V  ángulo =   180.0°
  80 µs  i =   6.629 mA  v = -0.7121 V  ángulo =   137.0°
 160 µs  i =   8.562 mA  v = -0.0676 V  ángulo =    94.5°
 240 µs  i =   5.410 mA  v =  0.5195 V  ángulo =    46.2°
 320 µs  i =  -0.309 mA  v =  0.7286 V  ángulo =    -2.4°
 400 µs  i =  -5.009 mA  v =  0.4983 V  ángulo =   -45.1°
```

El ángulo (medido con la corriente escalada por 100 Ω, para que los dos ejes sean comparables) baja sin parar: el punto (v, i) gira en el sentido de las agujas del reloj alrededor del origen, y cada vuelta más cerca. El tiempo ha desaparecido del dibujo; lo que queda es una curva, la **trayectoria** u **órbita**, y su sentido de recorrido.

Tres hechos hacen que el plano de fases funcione:

- **El campo de direcciones no depende del tiempo.** En un sistema autónomo (capítulo 1), la velocidad en el punto **x** es A·**x**, a cualquier hora: se dibuja una flecha en cada punto, una vez, y las trayectorias son curvas tangentes a ellas (el campo de pendientes del capítulo 2, en dos dimensiones).
- **Las trayectorias no se cruzan.** Dos trayectorias por el mismo punto serían dos soluciones con la misma condición inicial, y el teorema de existencia y unicidad (capítulo 2) lo prohíbe: A·**x** es lipschitziana con constante ‖A‖. Por eso una trayectoria que va a un equilibrio solo lo alcanza cuando t → ∞.
- **El equilibrio es el origen**, y es el único si det A ≠ 0. Todo el retrato se organiza alrededor de él.

## Autovalores reales: nodos y sillas

En el capítulo 23 de *Álgebra lineal* viste que, si **x**(0) es un autovector **p** de autovalor λ real, la solución es e^(λt)·**p**: el punto se mueve **en línea recta** por la recta de **p**, acercándose al origen si λ < 0 y alejándose si λ > 0. Esas rectas son el esqueleto del retrato: las demás trayectorias son combinaciones c₁·e^(λ₁t)·**p**₁ + c₂·e^(λ₂t)·**p**₂, y lo que hacen depende de los signos.

Con los dos autovalores negativos, todo va al origen: es un **nodo estable**. La matriz A = [[−3, 1], [1, −3]] tiene λ₁ = −2 con **p**₁ = (1, 1) y λ₂ = −4 con **p**₂ = (1, −1). Las dos exponenciales se apagan, pero e^(−4t) mucho antes que e^(−2t), así que al final solo queda el modo lento: **las trayectorias llegan al origen tangentes a la dirección lenta**. Hacia atrás en el tiempo pasa lo contrario y domina el modo rápido, de modo que las trayectorias vienen de lejos paralelas a la dirección rápida. Míralo con la pendiente de la trayectoria que sale de (1, 0,2):

```python
def lineal(a):
    def f(t, x):
        return [a[0][0] * x[0] + a[0][1] * x[1], a[1][0] * x[0] + a[1][1] * x[1]]
    return f


nodo = [[-3.0, 1.0], [1.0, -3.0]]
camino = trayectoria(lineal(nodo), [1.0, 0.2], 1e-3, 3000)
for k in (0, 500, 1000, 2000, 3000):
    x, y = camino[k]
    print(k / 1000, round(y / x, 4), f"{math.hypot(x, y):.2e}")
```

```text
0.0 0.2 1.02e+00
0.5 0.6061 3.21e-01
1.0 0.8345 1.15e-01
2.0 0.9759 1.55e-02
3.0 0.9967 2.10e-03
```

En tres segundos la pendiente y/x pasa de 0,2 a 0,997 (y la distancia al origen ha caído a la quinta parte de una centésima): la trayectoria se ha alineado con **p**₁ = (1, 1). Es lo que en el capítulo 23 de *Álgebra lineal* se veía con el RLC sobreamortiguado, que resbalaba por su autovector lento; y es la razón de que un modelo de un solo polo describa bien la planta térmica de referencia después de los primeros segundos (lo comprobarás al final del capítulo).

Con los dos autovalores positivos, el retrato es el mismo con las flechas al revés: un **nodo inestable**. Cambiar A por −A invierte el sentido del tiempo, y con él todas las flechas.

Con autovalores de signos opuestos, λ₁ < 0 < λ₂, hay una recta por la que se llega al origen (la de **p**₁) y otra por la que se sale (la de **p**₂). Cualquier otra trayectoria se acerca primero, siguiendo de lejos la recta de entrada, y después se aparta pegada a la de salida: es una **silla**, como la de un puerto de montaña, donde hay un camino que sube hasta el collado y otros que bajan a los dos valles. La matriz A = [[1, 2], [2, 1]] tiene λ = 3 con (1, 1) y λ = −1 con (1, −1). La silla es inestable, aunque haya trayectorias que llegan: basta un error minúsculo fuera de la recta de entrada para que el término e^(3t) acabe mandando.

```python
silla = [[1.0, 2.0], [2.0, 1.0]]
for eps in (0.0, 1e-9):
    x, y = trayectoria(lineal(silla), [1.0, -1.0 + eps], 1e-3, 8000)[-1]
    print(eps, f"{x:.3e} {y:.3e}")
```

```text
0.0 3.355e-04 -3.355e-04
1e-09 1.324e+01 1.324e+01
```

Sin perturbación, la trayectoria baja por la recta de entrada y en 8 s está a 3,4·10⁻⁴ del origen (e^(−8) ≈ 3,4·10⁻⁴). Con un error de una milmillonésima, a los mismos 8 s está en (13, 13): el error ha crecido como e^(3t), un factor 2,6·10¹⁰, y la trayectoria sale por la recta de (1, 1). En el péndulo del capítulo 11 y en el generador de *Sistemas eléctricos de potencia*, la recta de entrada de una silla será la frontera entre lo que vuelve y lo que se escapa: la **separatriz**.

## Autovalores complejos: focos y centros

Con λ = α ± j·ω (ω > 0), los modos son e^(αt)·(cos ωt, sin ωt) mezclados por los autovectores complejos (capítulo 23 de *Álgebra lineal*): la trayectoria gira alrededor del origen con velocidad angular ω, mientras el radio se multiplica por e^(αt). Con α < 0 es una espiral hacia dentro, un **foco estable** (también se llama espiral estable); con α > 0, hacia fuera, un **foco inestable**. No hay ninguna recta invariante: un autovector complejo no es una dirección del plano real.

El **sentido de giro** se lee sin calcular nada. En el punto (1, 0), la velocidad es la primera columna de A, (a₁₁, a₂₁); con autovalores complejos, la trayectoria no puede cruzar el eje x en los dos sentidos, así que el signo de a₂₁ decide para todo el plano: si a₂₁ > 0, la segunda coordenada crece al pasar por el semieje positivo, y el giro es **antihorario**; si a₂₁ < 0, horario. En el RLC, con (i, v) en ese orden, a₂₁ = 1/C > 0: el giro es antihorario en el plano (i, v). La tabla de antes giraba en sentido horario porque ponía v en horizontal; cambiar los ejes de orden es mirar el plano en un espejo.

Con α = 0, los autovalores son imaginarios puros y las trayectorias se cierran: es un **centro**. El LC sin resistencia (R = 0) es así: la energía ½·L·i² + ½·C·v² se conserva y cada trayectoria es una elipse de energía constante. Para A = [[0, −4], [1, 0]], la cantidad conservada es x² + 4y² (derívala: 2x·(−4y) + 8y·x = 0). Compruébala tras muchas vueltas:

```python
centro = [[0.0, -4.0], [1.0, 0.0]]
camino = trayectoria(lineal(centro), [1.0, 0.0], 1e-3, 31416)       # 10 vueltas de periodo π
energia = [x * x + 4 * y * y for x, y in camino]
print(round(min(energia), 9), round(max(energia), 9), [round(c, 4) for c in camino[-1]])
```

```text
1.0 1.0 [1.0, 0.0001]
```

Diez vueltas después (el periodo es 2π/ω = π s), x² + 4y² sigue valiendo 1 hasta la novena cifra decimal en todos los pasos, y el punto ha vuelto al de partida (la diezmilésima de y es la diferencia entre 31,416 s y 10π). RK4 no conserva exactamente esa cantidad, pero con este paso la deriva es invisible; con Euler no lo sería (capítulo 17).

Un centro es un caso frontera: el más mínimo amortiguamiento, positivo o negativo, lo convierte en un foco. Es la primera señal de un problema que volverá en los capítulos 11 y 13: **un centro lineal no dice nada fiable** sobre un sistema real, porque cualquier término pequeño que el modelo haya despreciado decide si las vueltas se cierran hacia dentro o hacia fuera.

## Los casos frontera

Los nodos, sillas y focos son **robustos**: si cambias un poco los elementos de A, los autovalores se mueven un poco (son raíces de un polinomio cuyos coeficientes son continuos en A) y no cambian de signo ni dejan de ser reales o complejos. Hay cuatro situaciones en las que eso falla, y todas tienen algo en común: algún autovalor está sobre una frontera.

- **Un autovalor doble con dos autovectores**: A = λ·I. Toda dirección es propia, todas las trayectorias son rectas que entran (λ < 0) o salen (λ > 0) del origen: un **nodo estrella**. Pasa con dos condensadores iguales descargándose cada uno por su resistencia, sin acoplarse.
- **Un autovalor doble con un solo autovector**, un bloque de Jordan como [[−2, 1], [0, −2]]: un **nodo degenerado**. La solución lleva el término t·e^(λt) del capítulo 23 de *Álgebra lineal*; todas las trayectorias llegan al origen tangentes a la única recta propia, pero desde los dos lados, después de dar media vuelta. Es el RLC con amortiguamiento crítico.
- **Un autovalor nulo** (det A = 0): la recta del autovector de λ = 0 está hecha de equilibrios (A·**x** = **0** tiene una recta de soluciones), y las demás trayectorias son rectas paralelas al otro autovector que llegan a ella o salen de ella. Es un sistema con una cantidad que se conserva sin más, como dos condensadores conectados por una resistencia: la carga total no cambia, y cualquier reparto con la misma tensión en los dos es un equilibrio.
- **Autovalores imaginarios puros**: el centro de la sección anterior.

Lo frágil se ve con un ε. El bloque de Jordan perturbado, [[−2, 1], [ε, −2]], tiene autovalores −2 ± √ε: nodo si ε > 0 y foco si ε < 0, por pequeño que sea ε; cambia el tipo, no la estabilidad. En el centro es peor: [[ε, −4], [1, ε]] es un foco estable si ε < 0 e inestable si ε > 0.

Para separar lo robusto de lo frágil se usa una palabra que va a aparecer mucho: un equilibrio es **hiperbólico** si ningún autovalor de A tiene parte real nula. Nodos (también el degenerado y la estrella, cuyo tipo es frágil pero su **estabilidad** no), focos y sillas son hiperbólicos; centros y rectas de equilibrios, no.

![Seis retratos de fase en una cuadrícula de dos filas y tres columnas, cada uno con su campo de direcciones en gris (flechas cortas iguales), varias trayectorias azules con una punta de flecha que marca el sentido y el equilibrio en el origen. Arriba a la izquierda, nodo estable de la matriz menos 3, 1; 1, menos 3: rectas discontinuas por los autovectores (1, 1), la dirección lenta, y (1, menos 1), la rápida; las trayectorias llegan al origen tangentes a la recta de (1, 1). Arriba en el centro, silla de la matriz 1, 2; 2, 1: la recta de (1, menos 1) entra en el origen y la de (1, 1) sale, y las trayectorias son ramas de hipérbola que se acercan por la primera y se van por la segunda; el equilibrio es un círculo hueco. Arriba a la derecha, foco estable de la matriz menos 1, menos 4; 1, menos 1: espirales que se cierran hacia el origen girando en sentido antihorario. Abajo a la izquierda, centro de la matriz 0, menos 4; 1, 0: elipses cerradas alrededor del origen, más anchas que altas, recorridas en sentido antihorario; el equilibrio es hueco. Abajo en el centro, nodo degenerado de la matriz menos 2, 1; 0, menos 2: una sola recta propia, el eje horizontal, y trayectorias que dan media vuelta y entran en el origen tangentes a él por los dos lados. Abajo a la derecha, nodo estrella de menos 2 por la identidad: rectas que entran en el origen desde todas las direcciones.](figures/10-ode-linear-gallery.svg "Los tipos de equilibrio de x′ = A·x en el plano: nodo, silla, foco, centro, nodo degenerado y nodo estrella")

## El plano traza-determinante

Los autovalores de una matriz de 2 × 2 son las raíces de λ² − τ·λ + Δ = 0, con τ = traza de A y Δ = det A (capítulo 15 de *Álgebra lineal*):

```text
λ = τ/2 ± √(τ²/4 − Δ)
```

Así que el tipo de equilibrio depende solo de **dos números**, y se puede dibujar un mapa con τ en horizontal y Δ en vertical:

- **Δ < 0**: la raíz es mayor que |τ/2|, un autovalor es positivo y otro negativo. **Silla**, sea cual sea τ.
- **Δ > 0 y τ² > 4Δ** (por debajo de la parábola Δ = τ²/4): dos reales del mismo signo que τ. **Nodo**, estable si τ < 0.
- **Δ > 0 y τ² < 4Δ** (por encima de la parábola): complejos con parte real τ/2. **Foco**, estable si τ < 0.
- Las fronteras: **sobre la parábola**, autovalor doble (estrella o nodo degenerado, según A sea o no λ·I); **sobre el semieje τ = 0, Δ > 0**, centro; **sobre Δ = 0**, un autovalor nulo.

La regla de estabilidad del capítulo 23 de *Álgebra lineal*, τ < 0 y Δ > 0, es el cuadrante de arriba a la izquierda. Escríbela como función, que es lo que hará el proyecto del capítulo 14 con el jacobiano de cada equilibrio:

```python
def clasificar(a):
    tr = a[0][0] + a[1][1]
    det = a[0][0] * a[1][1] - a[0][1] * a[1][0]
    disc = tr * tr / 4 - det
    if det < 0:
        return "silla"
    if det == 0:
        return "autovalor nulo"
    if tr == 0:
        return "centro"
    sentido = "estable" if tr < 0 else "inestable"
    if disc > 0:
        return "nodo " + sentido
    if disc < 0:
        return "foco " + sentido
    es_estrella = a[0][1] == 0 and a[1][0] == 0
    return ("estrella " if es_estrella else "nodo degenerado ") + sentido


for nombre, a in (("nodo", nodo), ("silla", silla), ("centro", centro),
                  ("foco", [[-1, -4], [1, -1]]), ("Jordan", [[-2, 1], [0, -2]]),
                  ("estrella", [[-2, 0], [0, -2]])):
    print(nombre, "->", clasificar(a))
```

```text
nodo -> nodo estable
silla -> silla
centro -> centro
foco -> foco estable
Jordan -> nodo degenerado estable
estrella -> estrella estable
```

En el RLC, τ = −R/L y Δ = 1/(L·C). El determinante no depende de R: al cambiar la resistencia, el punto (τ, Δ) se mueve por una **recta horizontal**, a la altura Δ = ω₀² = 10⁸ s⁻². Con R = 0 está sobre el eje vertical (centro); al subir R entra en la región de los focos estables; con R = 200 Ω, la resistencia crítica, toca la parábola (τ²/4 = 10⁸ justo cuando R/(2L) = ω₀), y por encima es un nodo. Y con R **negativa**, el punto pasa a la derecha: foco inestable. Una resistencia negativa no es una rareza de pizarra: es lo que presenta un diodo túnel en el tramo descendente de su curva, o un amplificador con realimentación positiva, y es el principio de los osciladores del capítulo 12.

```python
for r in (-20, 0, 20, 200, 1000):
    a = [[-r / L, -1 / L], [1 / C, 0.0]]
    print(r, clasificar(a))
```

```text
-20 foco inestable
0 centro
20 foco estable
200 nodo degenerado estable
1000 nodo estable
```

![Plano traza-determinante, con la traza tau en horizontal, de menos 3,2 a 3,2 en unidades de 10⁴ por segundo, y el determinante delta en vertical, de menos 1,2 a 3 en unidades de 10⁸ por segundo al cuadrado. La parábola delta igual a tau al cuadrado entre cuatro, en negro, separa los focos, por encima, de los nodos, por debajo; el semieje vertical positivo es la línea de los centros, y toda la mitad de abajo, sombreada en amarillo claro, es la de las sillas. El cuadrante de arriba a la izquierda, el de los sistemas estables, está sombreado en azul claro. Rótulos en cada región: foco estable, foco inestable, nodo estable, nodo inestable, silla y centros. Una recta horizontal discontinua azul a la altura delta igual a 1 es el RLC de referencia al variar R, con puntos para R igual a menos 20 ohmios (hueco y amarillo, foco inestable, a la derecha del eje), 0 (hueco, centro, sobre el eje), 20 ohmios (foco estable, muy cerca del eje) y 200 ohmios (sobre la parábola, en tau igual a menos 2); una flecha hacia la izquierda indica que R igual a 1000 ohmios cae fuera de la ventana, en tau igual a menos 10, en la región de los nodos estables.](figures/10-ode-trace-determinant.svg "El plano traza-determinante: cada región es un tipo de equilibrio; el RLC se mueve por una horizontal al cambiar R")

### Las fronteras en coma flotante

La función `clasificar` compara con cero tres números calculados: Δ, τ y el discriminante. Con los valores de referencia, el caso crítico ha salido «nodo degenerado» porque τ²/4 y Δ han dado exactamente el mismo número en coma flotante, y eso es suerte. Prueba con otra bobina y otro condensador, calculando la resistencia crítica con su fórmula, R = 2·√(L/C):

```python
for l, c in ((22e-3, 4.7e-6), (15e-3, 2.2e-6), (10e-3, 1e-6)):
    r = 2 * math.sqrt(l / c)
    a = [[-r / l, -1 / l], [1 / c, 0.0]]
    tr, det = a[0][0], -a[0][1] * a[1][0]
    print(round(r, 3), f"{tr * tr / 4 - det:+.1e}", clasificar(a))
```

```text
136.833 -3.7e-09 foco estable
165.145 +3.7e-09 nodo estable
200.0 +0.0e+00 nodo degenerado estable
```

Tres circuitos críticamente amortiguados, por construcción, y tres respuestas distintas. El discriminante es una resta de dos números de unos 10⁷ que deberían ser iguales: el resultado es el ruido de redondeo de esos números, uno o dos ulp (el ulp de un número de 10⁷ es 1,9·10⁻⁹; capítulo 3 de *Cómo funciona un ordenador*), con el signo que le toque. No es un fallo del programa: **la pregunta «¿es exactamente crítico?» no tiene respuesta estable en coma flotante**, igual que «¿es singular esta matriz?» (capítulo 8 de *Álgebra lineal*). Hay dos salidas honradas:

- Si los datos son exactos (fracciones, enteros), calcula con `Fraction` y la frontera sale exacta.
- Si son medidas o resultados de otros cálculos, compara con una **tolerancia relativa** a la escala de los números que se restan, y llama «frontera» a lo que quede dentro: el ingeniero quiere saber que el circuito está *prácticamente* en el crítico, no de qué lado del ulp cae.

```python
def clasificar_tol(a, tol=1e-9):
    tr = a[0][0] + a[1][1]
    det = a[0][0] * a[1][1] - a[0][1] * a[1][0]
    escala = max(tr * tr / 4, abs(det), abs(a[0][1] * a[1][0]))
    if abs(det) <= tol * escala:
        return "autovalor nulo"
    if abs(tr * tr / 4 - det) <= tol * escala:
        return "frontera nodo-foco"
    if det > 0 and tr * tr / 4 <= tol * escala:
        return "centro"
    return clasificar(a)


r, l, c = Fraction(200), Fraction(1, 100), Fraction(1, 10**6)    # 200 Ω, 10 mH y 1 µF exactos
print(clasificar([[-r / l, -1 / l], [1 / c, 0]]))
for l, c in ((22e-3, 4.7e-6), (15e-3, 2.2e-6)):
    r = 2 * math.sqrt(l / c)
    print(clasificar_tol([[-r / l, -1 / l], [1 / c, 0.0]]))
```

```text
nodo degenerado estable
frontera nodo-foco
frontera nodo-foco
```

La tolerancia de 10⁻⁹ es una decisión: varios órdenes por encima del error del cálculo (unos 10⁻¹⁶ por operación) y muy por debajo de cualquier tolerancia de componentes. Con ella, los dos circuitos que antes salían distintos son lo que son: críticos.

## La exponencial de 2 × 2 sin autovectores

El capítulo 23 de *Álgebra lineal* calculó e^(At) escalando y elevando al cuadrado la serie de Taylor, que vale para cualquier tamaño. Para 2 × 2 hay una fórmula cerrada que no necesita autovectores, no separa casos y deja ver de dónde sale el término t·e^(λt) del caso crítico. Se apoya en un hecho de las matrices de 2 × 2: **toda matriz cumple su propio polinomio característico** (es el teorema de Cayley-Hamilton; en 2 × 2 se comprueba multiplicando),

A² − τ·A + Δ·I = 0

Llama s = τ/2 y N = A − s·I. Desarrollando N² = A² − τ·A + s²·I y usando la igualdad anterior, N² = (s² − Δ)·I = q²·I, con q² = τ²/4 − Δ, el discriminante de siempre. Como s·I conmuta con todo, e^(At) = e^(st)·e^(Nt), y en la serie de e^(Nt) las potencias pares de N son múltiplos de I y las impares, múltiplos de N:

```text
e^(Nt) = I·(1 + q²t²/2! + q⁴t⁴/4! + …) + N·(t + q²t³/3! + q⁴t⁵/5! + …)
       = cosh(q·t)·I + (sinh(q·t)/q)·N
```

Y así queda, para cualquier matriz de 2 × 2:

```text
e^(At) = e^(s·t) · [ c(t)·I + d(t)·(A − s·I) ]

  q² > 0 (nodos, sillas):  c = cosh(q·t),  d = sinh(q·t)/q
  q² < 0 (focos, centros): c = cos(ω·t),   d = sin(ω·t)/ω,   con ω = √(−q²)
  q² = 0 (autovalor doble): c = 1,          d = t
```

Los tres renglones son la misma serie, y el tercero es su límite cuando q → 0: sinh(qt)/q → t. Ahí está el t·e^(λt) del nodo degenerado, sin bloques de Jordan. La función que sigue la evalúa y responde al escalón de 1 V del RLC, cuyo equilibrio es **x*** = (0, 1):

```python
def expm_2x2(a, t):
    s = (a[0][0] + a[1][1]) / 2
    q2 = s * s - (a[0][0] * a[1][1] - a[0][1] * a[1][0])
    if q2 > 0:
        q = math.sqrt(q2)
        c, d = math.cosh(q * t), math.sinh(q * t) / q
    elif q2 < 0:
        w = math.sqrt(-q2)
        c, d = math.cos(w * t), math.sin(w * t) / w
    else:
        c, d = 1.0, t
    e = math.exp(s * t)
    return [[e * (c * (i == j) + d * (a[i][j] - s * (i == j))) for j in range(2)] for i in range(2)]


def escalon_rlc(r, t):
    m = expm_2x2([[-r / L, -1 / L], [1 / C, 0.0]], t)
    return m[0][1] * -1.0, 1.0 + m[1][1] * -1.0        # x* + e^(At)·(x(0) − x*), x(0) − x* = (0, −1)


t_pico = math.pi / math.sqrt(1 / (L * C) - (20 / (2 * L)) ** 2)
tres = [escalon_rlc(20, t_pico)[1], escalon_rlc(200, 0.5e-3)[1], escalon_rlc(1000, 0.5e-3)[1]]
print([round(v, 4) for v in tres])  # => [1.7292, 0.9596, 0.3903]
print([round(escalon_rlc(r, 0.5e-3)[1], 9) for r in (200 - 1e-7, 200, 200 + 1e-7)])  # => [0.959572318, 0.959572318, 0.959572318]
```

Los tres números del capítulo 23 de *Álgebra lineal* (el pico de 1,7292 V con 20 Ω, 0,9596 V en el crítico y 0,3903 V con 1000 Ω) con una sola fórmula de seis líneas, sin series ni potencias. La última línea comprueba que la fórmula es continua a través de la frontera: con 200 − 10⁻⁷ Ω se usa el coseno, con 200 + 10⁻⁷ Ω el coseno hiperbólico y en 200 Ω justos la rama de t, y las tres tensiones coinciden en nueve cifras. La clasificación salta en la frontera; la solución, no. Por eso un integrador numérico no necesita saber de qué tipo es el equilibrio.

## Con el ordenador: por qué un polo basta en la planta térmica

En los capítulos 1, 3 y 4 la planta térmica de referencia (la resistencia de 10 Ω en TO-220 sobre su disipador) se modelaba con un solo polo, τ = 300 s y 5 K/W. El modelo refinado de *Señales y control* tiene dos, G(s) = 5/((300·s + 1)(15·s + 1)) K/W. Una forma de escribirlo como sistema de dos estados es en cascada: z₁′ = (5·P − z₁)/15 y z₂′ = (z₁ − z₂)/300, con P la potencia en vatios y z₂ el aumento de temperatura que se mide, en kelvin. Es una **realización** de G(s), no la única (capítulo 26 de *Señales y control*): z₁ no es la temperatura de ninguna pieza concreta, sino la que el calor «empuja» hacia la parte lenta. La matriz es triangular, con autovalores −1/15 y −1/300 s⁻¹: un nodo estable con una dirección veinte veces más rápida que la otra.

¿Cuánto se equivoca el modelo de un polo? Con un escalón de 7 W desde el reposo (35 K de subida final), compara z₂ con 35·(1 − e^(−t/300)), usando la exponencial de 2 × 2 para el sistema completo, y mide dónde está la trayectoria respecto al autovector lento:

```python
TAU1, TAU2, K, P = 300.0, 15.0, 5.0, 7.0
a = [[-1 / TAU2, 0.0], [1 / TAU1, -1 / TAU1]]
equilibrio = [K * P, K * P]


def termica(t):
    m = expm_2x2(a, t)
    d = [-equilibrio[0], -equilibrio[1]]                 # x(0) − x*: parte de la temperatura ambiente
    return [equilibrio[i] + m[i][0] * d[0] + m[i][1] * d[1] for i in range(2)]


peor = max(range(0, 1801, 5), key=lambda t: abs(termica(t)[1] - K * P * (1 - math.exp(-t / TAU1))))
error = termica(peor)[1] - K * P * (1 - math.exp(-peor / TAU1))
print(peor, round(error, 2))  # => 45 -1.49
for t in (0, 15, 60, 300):
    z1, z2 = termica(t)
    print(t, round(z1, 2), round(z2, 2), round((z1 - equilibrio[0]) / (z2 - equilibrio[1] + 1e-300), 3))
```

```text
0 0.0 0.0 1.0
15 22.12 0.63 0.375
60 34.36 4.87 0.021
300 35.0 21.45 0.0
```

El error máximo del modelo de un polo es de 1,5 K, a los 45 s, sobre una subida de 35 K: un 4 %, y casi todo en el primer minuto (el modelo de un polo se adelanta, porque no tiene el retraso de la parte rápida). La última columna es la pendiente de la desviación respecto al equilibrio, Δz₁/Δz₂: parte de 1 y en un minuto ya es 0,02. La trayectoria se ha pegado a la recta de z₁ = 35 K, la del autovector lento (0, 1), y a partir de ahí todo el sistema se comporta como una sola exponencial de 300 s. Es el nodo de la primera sección con números de un disipador: el modo rápido se apaga en unos 3·15 = 45 s y lo que queda es el polo dominante. Por la misma razón, el capítulo 9 de *Señales y control* podía quedarse con el polo dominante de un sistema, y por la misma razón, cuando la relación entre los dos autovalores es de 10⁶ en lugar de 20, los métodos explícitos sufren: es la **rigidez** del capítulo 16.

## Resumen

- El **plano de fases** dibuja las trayectorias (i(t), v(t)) sin el tiempo. En un sistema autónomo el campo de direcciones es fijo y, por unicidad (capítulo 2), las trayectorias no se cruzan.
- Con autovalores reales, los autovectores son **rectas invariantes**. Mismo signo: **nodo** (estable si negativos), con las trayectorias llegando tangentes a la dirección lenta. Signos opuestos: **silla**, inestable, con una recta de entrada (la separatriz) y otra de salida.
- Con autovalores complejos α ± jω: **foco** (espiral) si α ≠ 0 y **centro** (órbitas cerradas) si α = 0. El signo de a₂₁ da el sentido de giro.
- Casos frontera: **estrella** (A = λI), **nodo degenerado** (un bloque de Jordan, el RLC crítico), **recta de equilibrios** (det A = 0) y **centro**. Un equilibrio es **hiperbólico** si ningún autovalor tiene parte real nula; los centros no lo son y su retrato cambia con cualquier perturbación.
- El **plano traza-determinante** clasifica todo con τ y Δ: silla si Δ < 0; nodo o foco según el lado de la parábola Δ = τ²/4; estable si τ < 0 y Δ > 0. El RLC se mueve por una horizontal al variar R, y con R negativa cruza a los focos inestables.
- La frontera exacta no es estable en coma flotante: con datos exactos, `Fraction`; con medidas, una tolerancia relativa.
- Para 2 × 2, **e^(At) = e^(st)·[c(t)·I + d(t)·(A − sI)]** (Cayley-Hamilton), con cosh, cos o 1 según el signo de q²: una sola fórmula, continua a través de las fronteras.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Sin calcular autovalores, clasifica el origen de x′ = A·x para A = [[2, −5], [1, −2]], A = [[−1, 3], [2, −2]] y A = [[−4, −1], [3, 0]], y di el sentido de giro cuando lo haya.</summary>

La primera tiene τ = 0 y Δ = −4 + 5 = 1 > 0: un **centro**, con ω = √Δ = 1 rad/s. Como a₂₁ = 1 > 0, gira en sentido antihorario. La segunda tiene Δ = 2 − 6 = −4 < 0: una **silla**, sin necesidad de mirar la traza. La tercera tiene τ = −4 y Δ = 0 + 3 = 3 > 0, y τ²/4 = 4 > 3: un **nodo estable** (autovalores −2 ± 1, es decir, −1 y −3), así que no gira. El orden de las preguntas importa: primero el signo de Δ (que decide si es silla), luego el lado de la parábola (nodo o foco) y por último el signo de τ (estable o no).
</details>

<details class="ej" markdown="1">
<summary>2. Usa `expm_2x2` para comprobar que e^(As)·e^(At) = e^(A(s+t)) con el foco [[−1, −4], [1, −1]], s = 0,3 y t = 0,5, y que su determinante vale e^(τ·t) (el teorema de Liouville en 2 × 2).</summary>

```python
foco = [[-1.0, -4.0], [1.0, -1.0]]


def producto(p, q):
    return [[sum(p[i][k] * q[k][j] for k in range(2)) for j in range(2)] for i in range(2)]


izq = producto(expm_2x2(foco, 0.3), expm_2x2(foco, 0.5))
der = expm_2x2(foco, 0.8)
print(max(abs(izq[i][j] - der[i][j]) for i in range(2) for j in range(2)) < 1e-15)  # => True
m = expm_2x2(foco, 0.8)
print(round(m[0][0] * m[1][1] - m[0][1] * m[1][0], 12) == round(math.exp(-2 * 0.8), 12))  # => True
```

La primera igualdad vale porque As y At conmutan (capítulo 23 de *Álgebra lineal*). La segunda dice que el área de cualquier región del plano de fases se multiplica por e^(τ·t) al dejarla evolucionar: con τ = −2, las áreas se encogen, y un foco estable comprime el plano hacia un punto. Con τ = 0 (un centro, o cualquier sistema sin «rozamiento»), las áreas se conservan: es la propiedad que los métodos simplécticos del capítulo 17 respetan y Euler no. Sale de la fórmula: det(e^(At)) = e^(2st)·det(c·I + d·N) = e^(τt)·(c² − d²·q²), y c² − d²q² = cosh² − sinh² = 1 (o cos² + sin² = 1, o 1 − 0).
</details>

<details class="ej" markdown="1">
<summary>3. Un oscilador LC se construye con L = 10 mH, C = 1 µF y un amplificador que presenta una resistencia de −2 Ω en serie, para compensar los 2 Ω de pérdidas de la bobina. Con tolerancias, la resistencia neta acaba entre −0,1 y +0,1 Ω. ¿Qué tipo de equilibrio puede ser? ¿Cuánto crece o se apaga la amplitud en 10 ms en los dos extremos? ¿Qué le falta a este oscilador?</summary>

Con R neta r, τ = −r/L y Δ = 10⁸ fijo: el punto está casi sobre el eje de los centros, a un lado o a otro según el signo de r. Con r = −0,1 Ω es un foco inestable; con r = +0,1 Ω, estable. La amplitud va como e^(τ/2·t) = e^(−r·t/(2L)): con |r| = 0,1 Ω y t = 10 ms, el exponente es ±0,1·0,01/0,02 = ±0,05, un factor 1,051 o 0,951. En diez milisegundos (casi 16 periodos), un 5 % arriba o abajo; en un segundo, e^(±5): 148 veces más o 148 veces menos.

Le falta lo que este capítulo no puede dar: un mecanismo que fije la amplitud. Un sistema lineal solo tiene tres opciones, crecer sin límite, apagarse o (con r = 0 exacto) quedarse en la amplitud que le dio la condición inicial, y ninguna es un oscilador útil. Hace falta que la resistencia efectiva dependa de la amplitud (negativa con señal pequeña, positiva con señal grande): un sistema **no lineal** con un ciclo límite. Es el capítulo 12, y es lo que hacen los diodos del puente de Wien del capítulo 20 de *Electrónica analógica*.
</details>
