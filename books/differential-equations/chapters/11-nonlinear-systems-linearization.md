# Sistemas no lineales y linealización

Un péndulo de 1 m que oscila con 10° de amplitud tarda 2,01 s en ir y volver, casi lo que dice la fórmula 2π·√(L/g) de los libros de bachillerato. Con 170°, tarda 4,89 s. Y si lo lanzas desde abajo con 6,26 rad/s, sube casi hasta arriba y vuelve; con 6,27 rad/s, pasa por encima y sigue girando. Nada de eso cabe en un sistema lineal: en x′ = A·x el periodo no depende de la amplitud, hay un solo equilibrio y una solución el doble de grande es otra solución. El péndulo tiene infinitos equilibrios (colgando y de pie, una vez por vuelta), un periodo que crece con la amplitud y una frontera nítida entre oscilar y dar vueltas.

Casi ningún sistema no lineal tiene fórmula, pero su retrato de fase se puede leer igual. La receta tiene tres pasos: encontrar los **equilibrios**, mirar cada uno con lupa (de cerca, todo sistema suave parece lineal, y su **jacobiano** dice qué tipo de equilibrio es) y unir las piezas con algo global, como una **energía** que se conserva o que solo puede bajar. En este capítulo vas a aplicarla al péndulo y a un generador conectado a la red, que es un péndulo con otro nombre (capítulo 20 de *Sistemas eléctricos de potencia*). También verás cuándo la lupa engaña, con un ejemplo en el que el jacobiano dice «centro» y el sistema es un foco, y qué teorema dice cuándo te puedes fiar.

## Equilibrios de un sistema no lineal

El péndulo con rozamiento viscoso, de longitud L = 1 m, con g = 9,81 m/s² y un coeficiente de rozamiento b = 0,5 s⁻¹ (el que usa todo el capítulo), cumple θ″ = −(g/L)·sin θ − b·θ′. Como sistema de primer orden (capítulo 6), con el estado (θ, ω):

```text
θ′ = ω
ω′ = −(g/L)·sin θ − b·ω
```

Un **equilibrio** es un punto donde las dos derivadas son cero: ω = 0 y sin θ = 0, es decir, θ = k·π. Los de k par son el péndulo colgando; los de k impar, el péndulo de pie. Aquí se ven a ojo, pero en general hay que resolver **f**(**x**) = **0**, un sistema de ecuaciones no lineales, y la herramienta es Newton en varias variables (capítulo 9 de *Sistemas eléctricos de potencia*): en cada paso se aproxima **f** por su parte lineal y se resuelve J·Δ**x** = −**f**(**x**), donde J es la **matriz jacobiana**, la de las derivadas parciales ∂fᵢ/∂xⱼ. Es la aproximación lineal del capítulo 21 de *Cálculo* con una fila por cada componente de **f** (su determinante es el jacobiano del capítulo 23 de *Cálculo*). Para no tener que derivar a mano, se aproxima con diferencias centradas:

```python
import cmath
import math

G, LONG, B = 9.81, 1.0, 0.5


def pendulo(x):
    th, w = x
    return [w, -G / LONG * math.sin(th) - B * w]


def jacobiano(f, x, h=1e-6):
    """Columna j: (f(x + h·eⱼ) − f(x − h·eⱼ)) / 2h."""
    cols = []
    for j in range(2):
        mas = [xi + (h if i == j else 0.0) for i, xi in enumerate(x)]
        menos = [xi - (h if i == j else 0.0) for i, xi in enumerate(x)]
        cols.append([(a - b) / (2 * h) for a, b in zip(f(mas), f(menos))])
    return [[cols[0][0], cols[1][0]], [cols[0][1], cols[1][1]]]


def newton(f, x, tol=1e-12, max_iter=50):
    for _ in range(max_iter):
        fx, j = f(x), jacobiano(f, x)
        det = j[0][0] * j[1][1] - j[0][1] * j[1][0]
        dx = [(-fx[0] * j[1][1] + fx[1] * j[0][1]) / det,      # Cramer para J·Δx = −f
              (-fx[1] * j[0][0] + fx[0] * j[1][0]) / det]
        x = [a + b for a, b in zip(x, dx)]
        if math.hypot(*dx) < tol:
            return x
    raise ArithmeticError("Newton no converge")


def autovalores(j):
    tr, det = j[0][0] + j[1][1], j[0][0] * j[1][1] - j[0][1] * j[1][0]
    raiz = cmath.sqrt(tr * tr / 4 - det)
    return tr / 2 + raiz, tr / 2 - raiz


for semilla in ([0.5, 0.3], [2.5, -1.0], [-3.5, 0.5]):
    eq = newton(pendulo, semilla)
    lam = autovalores(jacobiano(pendulo, eq))
    print([round(v, 6) + 0.0 for v in eq], [complex(round(z.real, 4), round(z.imag, 4) + 0.0) for z in lam])
```

```text
[0.0, 0.0] [(-0.25+3.1221j), (-0.25-3.1221j)]
[3.141593, 0.0] [(2.8921+0j), (-3.3921+0j)]
[-3.141593, 0.0] [(2.8921+0j), (-3.3921+0j)]
```

Newton encuentra el equilibrio más cercano a cada semilla (no siempre: lejos de las raíces puede saltar a otra o no converger, y por eso el proyecto del capítulo 14 lo lanzará desde una rejilla de semillas). Los autovalores del jacobiano cuentan el resto: abajo, −0,25 ± 3,12j, un **foco estable** que da vueltas a 3,12 rad/s y se apaga como e^(−0,25t); arriba, 2,892 y −3,392 (−b/2 ± √(b²/4 + g/L)), una **silla**.

## La linealización y lo que promete

¿Por qué el jacobiano tiene algo que decir del sistema? Cerca de un equilibrio **x***, Taylor (capítulo 18 de *Cálculo*, en varias variables en el 21) da **f**(**x**) = **f**(**x***) + J·(**x** − **x***) + (términos de orden ‖**x** − **x***‖²). El primer término es cero, así que la desviación **y** = **x** − **x*** cumple

**y**′ = J·**y** + (algo del orden de ‖**y**‖²)

Si **y** es pequeña, el resto es mucho más pequeño que J·**y**, y es razonable esperar que el sistema haga lo mismo que **y**′ = J·**y**, cuyo retrato ya conoces (capítulo 10). Para el péndulo, J en (0, 0) es [[0, 1], [−g/L, −b]]: el oscilador amortiguado θ″ + b·θ′ + (g/L)·θ = 0, que es lo que queda de la ecuación al cambiar sin θ por θ. En (π, 0), sin θ ≈ −(θ − π) y el signo de la fuerza se invierte: J = [[0, 1], [g/L, −b]], determinante −g/L < 0, una silla. El péndulo de pie es inestable porque la gravedad, en vez de devolverlo, lo empuja más lejos cuanto más se separa.

«Es razonable esperar» no es un teorema, y aquí hay uno que dice exactamente cuándo se cumple:

**Teorema (Hartman-Grobman).** Sea **f** de clase C¹ y **x*** un equilibrio **hiperbólico**: ningún autovalor de J = D**f**(**x***) tiene parte real nula. Entonces hay un entorno de **x*** en el que el retrato de fase de **x**′ = **f**(**x**) es **topológicamente equivalente** al de **y**′ = J·**y**: hay una deformación continua, con inversa continua, que lleva trayectorias en trayectorias respetando el sentido.

La demostración es larga y no se hace aquí; la idea es que, si ningún autovalor está en el eje imaginario, la parte lineal manda con un margen fijo (todo crece o decrece al menos como e^(c·t) con c > 0), y un término de orden ‖**y**‖² no puede compensarlo cerca del equilibrio. Lo que el teorema da y lo que no:

- **Da**: estabilidad (un foco o nodo estable del jacobiano es asintóticamente estable en el sistema), el tipo cualitativo (silla, nodo o foco se conservan) y, para las sillas, que existen dos curvas que entran y dos que salen, tangentes a los autovectores (es el teorema de la variedad estable, compañero de este).
- **No da**: el tamaño del entorno. Puede ser enorme o minúsculo, y el teorema no lo dice. Tampoco distingue un nodo de un foco cuando el jacobiano tiene un autovalor doble (topológicamente son lo mismo).
- **No dice nada** si el equilibrio no es hiperbólico: un centro del jacobiano, o un autovalor nulo.

## Cuando la linealización engaña

El último punto no es una formalidad. Mira este sistema, con un parámetro a:

```text
x′ = −y + a·x·(x² + y²)
y′ =  x + a·y·(x² + y²)
```

Su jacobiano en el origen es [[0, −1], [1, 0]] para cualquier a: un centro, órbitas cerradas de periodo 2π. Pero en coordenadas polares (r² = x² + y², así que r·r′ = x·x′ + y·y′) los términos de rotación se cancelan y queda **r′ = a·r³**. Con a < 0 el radio disminuye siempre: el origen es un **foco estable**. Con a > 0 aumenta siempre: un **foco inestable**. Y la ecuación de r es separable (capítulo 3): r(t) = r₀/√(1 − 2·a·r₀²·t). Comprueba la fórmula contra la simulación:

```python
def foco_escondido(a):
    def f(x):
        r2 = x[0] ** 2 + x[1] ** 2
        return [-x[1] + a * x[0] * r2, x[0] + a * x[1] * r2]
    return f


def paso_rk4(f, x, h):
    k1 = f(x)
    k2 = f([a + h / 2 * b for a, b in zip(x, k1)])
    k3 = f([a + h / 2 * b for a, b in zip(x, k2)])
    k4 = f([a + h * b for a, b in zip(x, k3)])
    return [a + h / 6 * (b1 + 2 * b2 + 2 * b3 + b4) for a, b1, b2, b3, b4 in zip(x, k1, k2, k3, k4)]


def avanzar(f, x, h, pasos):
    for _ in range(pasos):
        x = paso_rk4(f, x, h)
    return x


for a, t in ((-1.0, 10.0), (1.0, 1.5)):
    x = avanzar(foco_escondido(a), [0.5, 0.0], 1e-3, round(t / 1e-3))
    print(a, round(math.hypot(*x), 6), round(0.5 / math.sqrt(1 - 2 * a * 0.25 * t), 6))
```

```text
-1.0 0.204124 0.204124
1.0 1.0 1.0
```

Con a = −1, en 10 s (más de una vuelta y media) el radio ha bajado de 0,5 a 0,204, como dice la fórmula. Con a = +1, en 1,5 s ha subido a 1, y a los 2 s llegaría a infinito: la fórmula explota en t = 1/(2·a·r₀²). Dos sistemas con el mismo jacobiano y comportamientos opuestos: el término cúbico, que la linealización tira por pequeño, es justo el que decide, porque la parte lineal no empuja ni hacia dentro ni hacia fuera.

Fíjate también en la **velocidad**: con a = −1 el radio no cae como una exponencial, sino como 1/√t. Un foco estable hiperbólico, con Re λ = −c, reduce la amplitud a la mitad cada ln 2/c segundos, siempre igual; este tarda cada vez más. Esa lentitud es una señal típica de un equilibrio no hiperbólico en una simulación o una medida: si una oscilación se apaga más despacio que cualquier exponencial, sospecha que el sistema está en una frontera.

## El péndulo entero: energía y separatriz

Sin rozamiento (b = 0), el jacobiano en (0, 0) es un centro, [[0, 1], [−g/L, 0]], y Hartman-Grobman se calla. Esta vez la respuesta la da la física: la energía por unidad de masa y de L²,

E(θ, ω) = ½·ω² − (g/L)·cos θ

se conserva, porque dE/dt = ω·ω′ + (g/L)·sin θ·θ′ = ω·(−(g/L)·sin θ) + (g/L)·sin θ·ω = 0. Cada trayectoria está entera dentro de una curva de nivel E = constante, y eso basta para dibujar el retrato completo sin integrar nada:

- **E < −g/L** es imposible (el coseno no pasa de 1); **E = −g/L** es el equilibrio de abajo.
- **−g/L < E < g/L**: curvas cerradas alrededor de (0, 0). El péndulo **oscila** (libración). Como las curvas de nivel alrededor de un mínimo de E son cerradas, el centro del jacobiano es un centro de verdad: aquí la energía decide lo que el término no lineal dejaba en el aire en el foco escondido.
- **E = g/L**: el nivel de las sillas. Son las curvas ω = ±2·√(g/L)·cos(θ/2), que van de una silla a la siguiente sin llegar nunca (tardan un tiempo infinito). Es la **separatriz**: separa las dos formas de moverse.
- **E > g/L**: ω nunca se anula y el péndulo **gira**, siempre en el mismo sentido (rotación).

La separatriz da el umbral de la introducción: desde abajo (θ = 0), el péndulo pasa por encima si ½·ω₀² − g/L > g/L, es decir, si ω₀ > 2·√(g/L) = 6,264 rad/s.

```python
def pendulo_libre(x):
    return [x[1], -G / LONG * math.sin(x[0])]


umbral = 2 * math.sqrt(G / LONG)
for w0 in (6.26, 6.27):
    x = avanzar(pendulo_libre, [0.0, w0], 1e-3, 5000)
    print(w0, round(umbral, 4), "gira" if abs(x[0]) > math.pi else "oscila")
```

```text
6.26 6.2642 oscila
6.27 6.2642 gira
```

![Retrato de fase del péndulo sin rozamiento, con el ángulo theta en horizontal, de menos 2 pi a 2 pi, y la velocidad angular omega en vertical, de menos 8 a 8 radianes por segundo, con un campo de direcciones gris de fondo. Hay centros, puntos llenos, en theta igual a menos 2 pi, 0 y 2 pi, y sillas, puntos huecos, en menos pi y pi. Alrededor del centro de 0, tres curvas cerradas azules (libraciones) recorridas en sentido horario; de las de menos 2 pi y 2 pi se ve la mitad, en los bordes. Las separatrices, en amarillo, unen cada silla con la siguiente por arriba y por abajo, formando ojos alrededor de los centros, con un máximo de 6,26 radianes por segundo. Por encima y por debajo de los ojos, dos curvas onduladas azules de cada lado, que no se cierran, son las rotaciones: las de arriba avanzan hacia la derecha y las de abajo hacia la izquierda.](figures/11-ode-pendulum-portrait.svg "El péndulo sin rozamiento: libraciones dentro de los ojos, rotaciones fuera y la separatriz entre las dos")

El **periodo** también sale de la energía, y deja ver por qué crece con la amplitud. Despejando ω de la conservación de la energía e integrando dt = dθ/ω sobre un cuarto de oscilación se llega a una integral elíptica, que tiene una forma de cálculo muy rápida con la **media aritmético-geométrica** de Gauss: T = 2π·√(L/g)/M(1, cos(θ₀/2)), donde M(a, b) se obtiene repitiendo a, b ← (a + b)/2, √(a·b) hasta que coinciden (converge cuadráticamente: cada paso dobla las cifras correctas). La deducción de esa fórmula no cabe aquí; lo que sí cabe es comprobarla contra la simulación, midiendo el tiempo entre dos pasos de ω por cero con interpolación lineal (como los eventos del capítulo 5):

```python
def media_ag(a, b):
    while abs(a - b) > 1e-15:
        a, b = (a + b) / 2, math.sqrt(a * b)
    return a


def periodo_simulado(th0, h=1e-4):
    x, t = [th0, 0.0], 0.0
    while True:
        y = paso_rk4(pendulo_libre, x, h)
        if x[1] < 0 <= y[1]:                    # ω pasa de negativa a positiva: medio periodo
            return 2 * (t + h * -x[1] / (y[1] - x[1]))
        x, t = y, t + h


T0 = 2 * math.pi * math.sqrt(LONG / G)
for grados in (10, 90, 170):
    th0 = math.radians(grados)
    print(grados, round(periodo_simulado(th0), 4), round(T0 / media_ag(1, math.cos(th0 / 2)), 4))
print(round(T0, 4))  # => 2.0061
```

```text
10 2.0099 2.0099
90 2.3678 2.3678
170 4.8935 4.8935
```

Con 10° el periodo solo es un 0,2 % mayor que el de pequeñas oscilaciones (2,0061 s); con 90°, un 18 %; con 170°, más del doble. Cuanto más cerca de la separatriz empieza el péndulo, más tiempo pasa arrastrándose junto a la silla de arriba, donde casi no se mueve, y en la separatriz el periodo es infinito. Es la diferencia fundamental con un oscilador lineal, cuyo periodo no depende de la amplitud: la base de un reloj de péndulo es que oscile poco.

## Funciones de Lyapunov

Con rozamiento (b > 0), la energía ya no se conserva: dE/dt = ω·ω′ + (g/L)·sin θ·ω = −b·ω² ≤ 0. Solo puede bajar, y eso basta para concluir cosas sin resolver nada. La idea es de Aleksandr Lyapunov y se aplica a cualquier sistema, tenga o no una energía física:

**Teorema (Lyapunov).** Sea **x*** un equilibrio de **x**′ = **f**(**x**) y V una función de clase C¹ en un entorno U de **x***, con V(**x***) = 0 y V > 0 en el resto de U (**definida positiva**). Llama V′ = ∇V·**f** a su derivada a lo largo de las trayectorias. Si V′ ≤ 0 en U, **x*** es estable; si V′ < 0 en U salvo en **x***, es asintóticamente estable.

La idea de la demostración: las curvas de nivel pequeñas de V rodean a **x*** como las capas de una cebolla, y una trayectoria que no puede subir de V no puede salir de la capa en la que empezó. No hace falta ninguna linealización, ni que el equilibrio sea hiperbólico: el teorema funciona justo donde Hartman-Grobman se calla. El precio es que no dice cómo encontrar V. En los sistemas físicos, la energía es la primera candidata; en los demás, hay que probar (formas cuadráticas, sumas de términos con la forma de las no linealidades…).

Para el péndulo con rozamiento, V = E + g/L (para que valga 0 abajo) tiene V′ = −b·ω², que es cero en todo el eje ω = 0, no solo en el equilibrio: el teorema solo da estabilidad, no estabilidad asintótica. El hueco lo tapa el **principio de invariancia de LaSalle**: las trayectorias acaban en el mayor conjunto invariante dentro de {V′ = 0}. Una trayectoria que se quedara en ω = 0 tendría ω′ = 0, y por la ecuación sin θ = 0: dentro de la región de libración, solo el propio equilibrio. Así que el péndulo con rozamiento acaba colgando quieto. La simulación lo confirma, y además deja ver que E baja en escalones (bajadas rápidas cuando ω es grande, mesetas cuando el péndulo se para en los extremos):

```python
def energia(x):
    return 0.5 * x[1] ** 2 - G / LONG * math.cos(x[0])


x, energias = [2.5, 0.0], []
for _ in range(20000):
    energias.append(energia(x))
    x = paso_rk4(pendulo, x, 1e-3)
baja = all(b <= a + 1e-12 for a, b in zip(energias, energias[1:]))
print(baja, round(energias[0], 4), round(energias[-1], 4))  # => True 7.8592 -9.8089
```

La energía de partida, 7,86 (por debajo del nivel de las sillas, 9,81), baja sin subir nunca, y a los 20 s está en −9,809, a dos milésimas del fondo (−9,81). Y la función de Lyapunov da algo más que estabilidad: una **región de atracción garantizada**. Todo punto con V < 2·g/L y |θ| < π (dentro del ojo de la separatriz sin rozamiento) acaba en (0, 0), porque V no puede subir hasta el nivel de las sillas, y solo por encima de ese nivel se puede escapar. Es una estimación **conservadora**: con rozamiento, puntos con algo más de energía también acaban abajo, porque pierden lo que les sobra antes de llegar arriba.

## El generador contra la red es un péndulo

La ecuación de oscilación de un alternador conectado a una red muy grande (el nudo infinito) es, en por unidad (capítulo 20 de *Sistemas eléctricos de potencia*),

```text
(2H/ωs)·δ″ = Pm − Pmáx·sin δ − (D/ωs)·δ′
```

con δ el ángulo del rotor respecto a la red, H la constante de inercia, Pm la potencia de la turbina, Pmáx·sin δ la potencia eléctrica y D el amortiguamiento. Es un péndulo con un par constante aplicado: Pm hace el papel de una fuerza que lo empuja siempre hacia un lado, y el péndulo se queda colgando inclinado. Con los números de la máquina de ese capítulo antes de la falta (H = 4 s, 50 Hz, Pm = 0,8 p.u., Pmáx = 1,0668/0,70 = 1,524 p.u., D = 3), hay dos equilibrios por vuelta: δ₀ = arcsen(Pm/Pmáx) = 31,66° y δᵤ = 180° − δ₀ = 148,34°.

```python
WS, H, PM, PMAX, D = 2 * math.pi * 50, 4.0, 0.8, 1.0668 / 0.70, 3.0


def generador(d_amort):
    def f(x):
        delta, dw = x
        return [dw, (WS * (PM - PMAX * math.sin(delta)) - d_amort * dw) / (2 * H)]
    return f


d0 = math.asin(PM / PMAX)
du = math.pi - d0
for delta in (d0, du):
    lam = autovalores(jacobiano(generador(D), [delta, 0.0]))
    print(round(math.degrees(delta), 2), [complex(round(z.real, 4), round(z.imag, 4) + 0.0) for z in lam])
```

```text
31.66 [(-0.1875+7.1347j), (-0.1875-7.1347j)]
148.34 [(6.9521+0j), (-7.3271+0j)]
```

El equilibrio de funcionamiento es un foco estable que oscila a 7,13 rad/s (1,14 Hz, el modo electromecánico del capítulo 23 de *Sistemas eléctricos de potencia*) y se amortigua despacio; el otro, una silla. El retrato de fase es el del péndulo con rozamiento, inclinado: las ramas estables de la silla son la frontera de la **región de atracción** del punto de funcionamiento. Si una falta deja el rotor fuera de esa región, la máquina pierde el sincronismo.

La energía sirve otra vez. Sin amortiguamiento, W(δ, Δω) = (H/ωs)·Δω² − Pm·δ − Pmáx·cos δ se conserva (es la del capítulo 20 de *Sistemas eléctricos de potencia*, que allí servía para validar el integrador). La separatriz es la curva de nivel de la silla, W = W(δᵤ, 0), y el rotor vuelve si su energía queda por debajo. Y W(δᵤ, 0) − W(δ₀, 0) = ∫ de δ₀ a δᵤ de (Pmáx·sin δ − Pm) dδ es el área entre la curva de potencia y la recta de Pm: el **criterio de las áreas iguales** de ese capítulo es exactamente esta cuenta de energía, el método directo de Lyapunov aplicado a un péndulo inclinado.

## Con el ordenador: la región de atracción del generador

Imagina que una perturbación deja el rotor en su ángulo de funcionamiento, δ₀, pero con una velocidad de más, Δω₀ (es, en primera aproximación, lo que hace una falta corta: acelerar el rotor antes de que se mueva mucho). ¿Cuál es la Δω₀ más grande de la que vuelve? Hay tres formas de calcularla:

1. **Con la energía**: (H/ωs)·Δω₀² = W(δᵤ, 0) − W(δ₀, 0). Exacta sin amortiguamiento y conservadora con él.
2. **Con la separatriz**: integrar hacia atrás en el tiempo desde un punto muy cercano a la silla, en la dirección de su autovector estable, hasta cruzar δ = δ₀. Ese tramo es la frontera de la región de atracción.
3. **A lo bruto**: simular hacia delante y buscar el umbral por bisección.

```python
def separatriz_en(f, silla, delta_corte, eps=1e-6, h=1e-4):
    j = jacobiano(f, silla)
    lam = min(z.real for z in autovalores(j))                  # autovalor estable
    v = [j[0][1], lam - j[0][0]]                               # (A − λI)·v = 0, primera fila
    norma = math.hypot(*v)
    x = [silla[0] - eps * v[0] / norma, silla[1] - eps * v[1] / norma]
    if x[1] < 0:                                               # la rama que llega desde arriba
        x = [silla[0] + eps * v[0] / norma, silla[1] + eps * v[1] / norma]
    while x[0] > delta_corte:
        y = paso_rk4(f, x, -h)                                 # hacia atrás en el tiempo
        if y[0] <= delta_corte:
            s = (x[0] - delta_corte) / (x[0] - y[0])
            return x[1] + s * (y[1] - x[1])
        x = y
    return x[1]


def vuelve(f, dw0, t_fin=5.0, h=1e-3):
    x = [d0, dw0]
    for _ in range(round(t_fin / h)):
        x = paso_rk4(f, x, h)
        if x[0] > math.pi + 0.5:
            return False
    return True


def umbral_bisección(f, lo=0.0, hi=20.0, veces=30):
    for _ in range(veces):
        medio = (lo + hi) / 2
        lo, hi = (medio, hi) if vuelve(f, medio) else (lo, medio)
    return lo


def w_energia(delta, dw):
    return H / WS * dw**2 - PM * delta - PMAX * math.cos(delta)


por_energia = math.sqrt((w_energia(du, 0.0) - w_energia(d0, 0.0)) * WS / H)
for d_amort in (0.0, D):
    f = generador(d_amort)
    sep = separatriz_en(f, [du, 0.0], d0)
    print(d_amort, round(por_energia, 3), round(sep, 3), round(umbral_bisección(f), 3))
```

```text
0.0 8.707 8.707 8.707
3.0 8.707 9.199 9.199
```

Sin amortiguamiento, los tres métodos dan 8,707 rad/s: la separatriz es una curva de nivel de la energía. Con D = 3, la separatriz y la bisección coinciden en 9,199 rad/s, y la energía se queda en 8,707: un 5 % por debajo, del lado seguro. Es el compromiso de siempre con las funciones de Lyapunov: una cuenta de dos líneas, sin simular, que garantiza la estabilidad pero no da la frontera exacta. Los costes son muy distintos: la energía son unas pocas operaciones; la separatriz, unas 92.000 evaluaciones de **f** (una integración hacia atrás de 23.000 pasos de RK4 con h = 0,1 ms, porque arranca a 10⁻⁶ de la silla y tarda en despegarse); la bisección, unas 400.000 (treinta simulaciones, que se cortan en cuanto el rotor se escapa). Contadas, no medidas: es lo que importa cuando cada evaluación es un modelo de red entero. Con varias máquinas (capítulo 21 de *Sistemas eléctricos de potencia*), la región de atracción vive en un espacio de muchas dimensiones, y las funciones de energía son una de las pocas herramientas que escalan.

![Plano de fases del generador contra el nudo infinito con D igual a 3, con el ángulo delta en horizontal, de 0 a 200 grados, y la desviación de velocidad delta omega en vertical, de menos 12 a 12 radianes por segundo, con un campo de direcciones gris de fondo. El equilibrio de funcionamiento, un punto lleno en 31,7 grados, es un foco estable: dos trayectorias azules, una que sale de 60 grados con 8 radianes por segundo y otra de 120 grados con menos 7, giran a su alrededor en sentido horario y se acercan a él en espiral. La silla, un punto hueco en 148,3 grados, tiene sus dos ramas estables en amarillo: una llega desde arriba a la izquierda, pasa por encima del foco a unos 9,2 radianes por segundo y baja hasta la silla; la otra llega desde abajo a la derecha. Más atrás en el tiempo, la rama de arriba reaparece abajo a la izquierda, a unos menos 9 radianes por segundo: la frontera de la región de atracción es una banda en espiral. Las ramas inestables de la silla, grises y discontinuas, salen una hacia la izquierda, donde cae en espiral al foco, y otra hacia arriba a la derecha. Una trayectoria amarilla discontinua que sale del ángulo de funcionamiento con 9,4 radianes por segundo, justo por encima de la frontera, pasa por encima de la silla y se escapa hacia la derecha. Sobre el foco, una línea vertical discontinua sube hasta un punto negro con el rótulo «energía: 8,7»: la cota de la función de energía, por debajo del cruce de la separatriz.](figures/11-ode-generator-basin.svg "El generador contra la red con D = 3: las ramas estables de la silla limitan la región de atracción del punto de funcionamiento")

## Resumen

- Los **equilibrios** de **x**′ = **f**(**x**) son las raíces de **f**(**x**) = **0**; se buscan con Newton en varias variables y la **matriz jacobiana**, que se puede aproximar con diferencias centradas.
- Cerca de un equilibrio, **y**′ ≈ J·**y**. **Hartman-Grobman**: si el equilibrio es **hiperbólico** (ningún autovalor con parte real nula) y **f** es C¹, el retrato local es topológicamente el del jacobiano. No dice el tamaño del entorno ni nada de los equilibrios no hiperbólicos.
- Un **centro lineal** puede ser un foco estable o inestable del sistema no lineal (r′ = a·r³), y se nota porque la amplitud cambia más despacio que cualquier exponencial.
- El **péndulo** tiene centros abajo y sillas arriba; sin rozamiento la energía se conserva, las trayectorias son sus curvas de nivel y la **separatriz** (el nivel de las sillas) separa libraciones de rotaciones. El periodo crece con la amplitud y es infinito en la separatriz.
- **Lyapunov**: una V definida positiva con V′ ≤ 0 da estabilidad, y con V′ < 0, estabilidad asintótica, sin linealizar; **LaSalle** cubre el caso V′ = 0 en un conjunto que no es invariante. Además da una región de atracción garantizada, conservadora.
- El **generador** contra la red es un péndulo inclinado: un foco estable en δ₀ y una silla en 180° − δ₀, cuyas ramas estables limitan la región de atracción. El criterio de las áreas iguales es la energía en la silla.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. El sistema x′ = y, y′ = −x³ tiene un único equilibrio. ¿Qué dice su jacobiano? ¿Qué dice la función V = x⁴/4 + y²/2? ¿Es estable el origen? ¿Es asintóticamente estable?</summary>

El jacobiano en el origen es [[0, 1], [−3x², 0]] = [[0, 1], [0, 0]]: un bloque de Jordan con el autovalor 0 doble, nada hiperbólico, así que la linealización no dice nada (el lineal x′ = y, y′ = 0 tiene una recta de equilibrios y trayectorias que se alejan con velocidad constante). La función V es definida positiva y V′ = x³·y + y·(−x³) = 0: se conserva. Las curvas de nivel x⁴/4 + y²/2 = c son cerradas alrededor del origen, así que el origen es **estable** (un centro no lineal: un muelle «duro» cuya fuerza crece como el cubo del desplazamiento) pero **no asintóticamente estable**, porque las trayectorias dan vueltas sin acercarse. Como en el péndulo, el periodo depende de la amplitud: aquí es inversamente proporcional a ella.
</details>

<details class="ej" markdown="1">
<summary>2. Usa `newton` y `jacobiano` para encontrar y clasificar los equilibrios de x′ = x − x³ − y, y′ = x − 2y (un modelo de neurona de FitzHugh-Nagumo simplificado) en la región |x| ≤ 2, |y| ≤ 2.</summary>

Los equilibrios cumplen y = x/2 y x − x³ − x/2 = 0, es decir, x·(1/2 − x²) = 0: x = 0 y x = ±1/√2.

```python
def neurona(x):
    return [x[0] - x[0] ** 3 - x[1], x[0] - 2 * x[1]]


for semilla in ([0.1, 0.1], [0.8, 0.3], [-0.8, -0.3]):
    eq = newton(neurona, semilla)
    j = jacobiano(neurona, eq)
    tr, det = j[0][0] + j[1][1], j[0][0] * j[1][1] - j[0][1] * j[1][0]
    print([round(v, 4) + 0.0 for v in eq], round(tr, 4), round(det, 4))
```

```text
[0.0, 0.0] -1.0 -1.0
[0.7071, 0.3536] -2.5 2.0
[-0.7071, -0.3536] -2.5 2.0
```

En el origen, Δ = −1 < 0: una **silla**. En (±0,7071, ±0,3536), τ = −2,5 y Δ = 2, con τ²/4 = 1,5625 < 2: **focos estables**, con autovalores −1,25 ± 0,66j. Compruébalo a mano en x = 1/√2: ∂f₁/∂x = 1 − 3x² = −0,5, ∂f₁/∂y = −1, ∂f₂/∂x = 1 y ∂f₂/∂y = −2, así que τ = −2,5 y Δ = (−0,5)(−2) − (−1)(1) = 2. Los tres equilibrios son hiperbólicos, así que Hartman-Grobman garantiza que el sistema no lineal es así cerca de cada uno: una silla en medio y dos focos estables a los lados. Es el esqueleto de un sistema **biestable**, con dos estados de reposo separados por las ramas estables de la silla, como un biestable electrónico (capítulo 4 de *Electrónica digital y microcontroladores*).
</details>

<details class="ej" markdown="1">
<summary>3. En el generador del capítulo, la protección despeja una falta cuando el rotor está en δ = 60° con Δω = 5 rad/s, y la red vuelve a ser la de antes de la falta. Sin simular, ¿vuelve al sincronismo? ¿Y si se despeja más tarde, en δ = 90° con Δω = 7 rad/s?</summary>

Basta comparar la energía W(δ, Δω) = (H/ωs)·Δω² − Pm·δ − Pmáx·cos δ con la de la silla, W(δᵤ, 0):

```python
for grados, dw in ((60, 5.0), (90, 7.0)):
    delta = math.radians(grados)
    margen = w_energia(du, 0.0) - w_energia(delta, dw)
    print(grados, dw, round(margen, 4), "vuelve" if margen > 0 else "puede escaparse")
```

```text
60 5.0 0.5074 vuelve
90 7.0 -0.1413 puede escaparse
```

En el primer caso, la energía está 0,51 por debajo de la de la silla: vuelve, y la garantía no necesita el amortiguamiento (con él, con más razón). En el segundo, está 0,14 por encima: sin amortiguamiento se escapa con seguridad, porque la energía se conserva y el rotor llega a la silla con velocidad de sobra. Con D = 3 la estimación ya no decide: el amortiguamiento podría quitarle esa diferencia antes de llegar a δᵤ. Hay que simular:

```python
x = [math.radians(90), 7.0]
for _ in range(5000):
    x = paso_rk4(generador(D), x, 1e-3)
print(x[0] > math.pi)  # => True
```

En 5 s el ángulo ha pasado de 180°: el amortiguamiento no basta y la máquina pierde el sincronismo. Es la forma de trabajar de los estudios de estabilidad reales: primero la función de energía, que despacha rápido los casos claros, y la simulación detallada solo para los dudosos.
</details>
