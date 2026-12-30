# Gradiente y optimización

Entrenar un modelo, ajustar una curva a unas medidas, elegir los componentes de un diseño o repartir la carga entre varias fuentes: todo eso es buscar el **mínimo** (o el máximo) de una función de varias variables. En el capítulo 7 lo hacías con una variable: derivar, igualar a cero, mirar la segunda derivada. Con dos o con un millón de variables la idea es la misma, pero aparecen tres preguntas nuevas: hacia dónde cambia más deprisa la función, cómo distinguir un mínimo de un **punto de silla**, y qué hacer cuando igualar a cero da un sistema de ecuaciones que nadie sabe resolver.

El **gradiente** junta las derivadas parciales del capítulo 21 en un vector que apunta cuesta arriba; la **hessiana** clasifica los puntos donde se anula; el **descenso de gradiente** baja paso a paso hacia un mínimo sin resolver ninguna ecuación (con él se entrenan casi todos los modelos de aprendizaje automático, y lo usarás en el proyecto del capítulo 26); y los **multiplicadores de Lagrange** resuelven problemas con restricciones.

## La derivada direccional

Vuelve a la placa del capítulo 21, con T(x, y) = 25 + 40·e^(−(x² + 2y²)/4) °C y el punto (1,2; −0,6). Las parciales dan el ritmo de cambio a lo largo de x y a lo largo de y. ¿Y en otra dirección, por ejemplo a 45°? Una dirección se da con un **vector unitario** **u** = (cos θ, sin θ), de longitud 1, y el ritmo de cambio en esa dirección es la **derivada direccional**:

D_**u** T = lim (T(x₀ + h·cos θ, y₀ + h·sin θ) − T(x₀, y₀))/h cuando h → 0

Con números, como siempre: un paso pequeño en esa dirección, a un lado y a otro.

```python
import math


def temperatura(x, y):
    return 25 + 40 * math.exp(-(x ** 2 + 2 * y ** 2) / 4)


def direccional(f, x, y, angulo, paso=1e-5):
    ux, uy = math.cos(angulo), math.sin(angulo)
    return (f(x + paso * ux, y + paso * uy) - f(x - paso * ux, y - paso * uy)) / (2 * paso)


x0, y0 = 1.2, -0.6
for grados in (0, 45, 90, 135, 180, 270):
    print(grados, round(direccional(temperatura, x0, y0, math.radians(grados)), 3) + 0.0)
```

```text
0 -13.986
45 0.0
90 13.986
135 19.779
180 13.986
270 -13.986
```

A 0° (a lo largo de x) es la parcial ∂T/∂x = −13,986 °C/cm; a 90°, ∂T/∂y. A 45° no cambia nada: esa dirección va a lo largo de una isoterma. A 135° sube casi 20 °C/cm, más que en cualquiera de los ejes.

No hace falta medir cada dirección por separado. Moverse una distancia h en la dirección **u** es mover x en h·cos θ e y en h·sin θ, y la regla de la cadena del capítulo 21 dice que el cambio es la suma de lo que aporta cada coordenada:

D_**u** T = ∂T/∂x·cos θ + ∂T/∂y·sin θ

A 135°, −13,986·cos 135° + 13,986·sin 135° = 13,986·(0,7071 + 0,7071) = 19,779 °C/cm, lo mismo que la tabla. Basta con las dos parciales para conocer el ritmo de cambio en **todas** las direcciones (si la función es diferenciable, capítulo 21).

## El gradiente

La fórmula anterior es una suma de productos de dos listas de números: (∂T/∂x, ∂T/∂y) y (cos θ, sin θ). Esa operación es el **producto escalar** de dos vectores, **a**·**b** = a_x·b_x + a_y·b_y (con n componentes, la suma de los n productos). El vector de las parciales tiene nombre propio, el **gradiente**:

∇f = (∂f/∂x, ∂f/∂y)     y entonces     D_**u** f = ∇f·**u**

El símbolo ∇ se lee «nabla». Con n variables, ∇f = (∂f/∂x₁, …, ∂f/∂xₙ), y el plano tangente del capítulo 21 se escribe f(**x** + Δ**x**) ≈ f(**x**) + ∇f·Δ**x**, igual que la recta tangente del capítulo 8 con la derivada cambiada por el gradiente y el producto por un producto escalar.

El producto escalar tiene una segunda forma, geométrica: **a**·**b** = |**a**|·|**b**|·cos α, donde |**a**| = √(a_x² + a_y²) es la longitud y α el ángulo entre los dos vectores (el capítulo 2 de *Electromagnetismo y ondas* lo deduce). Con **u** unitario queda D_**u** f = |∇f|·cos α, y de ahí salen las tres propiedades del gradiente:

- **Apunta hacia donde f sube más deprisa**: el máximo de cos α es 1, con α = 0. Y ese ritmo máximo es |∇f|.
- **En sentido contrario, −∇f, f baja más deprisa**, al ritmo −|∇f|. Es la dirección del descenso de gradiente.
- **Es perpendicular a las curvas de nivel**: en las direcciones con α = 90°, f no cambia, y moverse a lo largo de una curva de nivel es justo eso.

Compruébalo buscando a lo bruto la dirección de máxima subida entre 3600 ángulos:

```python
gx, gy = -20 * x0 * math.exp(-(x0 ** 2 + 2 * y0 ** 2) / 4), -40 * y0 * math.exp(-(x0 ** 2 + 2 * y0 ** 2) / 4)
mejor = max(range(3600), key=lambda d: direccional(temperatura, x0, y0, math.radians(d / 10)))
print(mejor / 10, round(math.degrees(math.atan2(gy, gx)), 1))  # => 135.0 135.0
print(round(direccional(temperatura, x0, y0, math.radians(135)), 3), round(math.hypot(gx, gy), 3))  # => 19.779 19.779
```

La búsqueda y el gradiente coinciden: la máxima subida es hacia 135°, hacia el centro de la placa, y vale |∇T| = 19,779 °C/cm.

![Mapa de isotermas de la placa, elipses azules finas cada 5 °C alrededor del centro, más anchas en x que en y, sobre una rejilla de flechas negras que representan el gradiente de la temperatura. Cada flecha apunta hacia el interior, hacia el centro caliente, y corta las isotermas en ángulo recto. Las flechas son más largas a media ladera, donde las isotermas están más juntas, y muy cortas cerca del centro y lejos de él, donde la temperatura casi no cambia; las más cortas no se dibujan. Una flecha más gruesa, en amarillo, sale del punto (1,2; −0,6) hacia arriba a la izquierda, a 135°.](figures/22-gradient-arrows.svg "El gradiente de la temperatura apunta hacia el centro caliente, perpendicular a las isotermas")

En física, el gradiente más habitual es el del potencial: **E** = −∇V, perpendicular a las equipotenciales (capítulo 3 de *Electromagnetismo y ondas*).

Con diferencias centradas, el gradiente de una función de n variables cuesta 2n evaluaciones. Con el millón de parámetros de un modelo pequeño serían dos millones de pasadas: por eso existe el modo inverso de la diferenciación automática (capítulo 9), que lo calcula entero por el coste de unas pocas evaluaciones.

## Máximos, mínimos y puntos de silla

Si f tiene un mínimo en un punto interior (a, b) y es diferenciable allí, el corte con y = b tiene un mínimo en x = a, así que ∂f/∂x(a, b) = 0 (capítulo 7); lo mismo con y. En un máximo o un mínimo interior, **el gradiente es cero**: el plano tangente es horizontal. Los puntos con ∇f = **0** se llaman **puntos críticos**.

Lo contrario no es cierto, y con dos variables aparece algo que no existía con una. La función f(x, y) = x² − y² tiene gradiente (2x, −2y), nulo en el origen, y sin embargo el origen no es ni máximo ni mínimo: a lo largo de x es un mínimo (x² sube a los dos lados) y a lo largo de y es un máximo (−y² baja). Es un **punto de silla**, como el centro de una silla de montar o un collado entre dos montañas.

![Superficie en perspectiva, dibujada con una malla, de la función x al cuadrado menos y al cuadrado sobre el cuadrado de −1,5 a 1,5, con forma de silla de montar. Sobre ella hay dos curvas que se cruzan en el origen: en azul, el corte con y igual a 0, una parábola que sube hacia los dos lados del eje x, de modo que el origen es su punto más bajo; en amarillo, el corte con x igual a 0, una parábola que baja hacia los dos lados del eje y, de modo que el origen es su punto más alto. Un punto negro marca el origen, donde el plano tangente es horizontal.](figures/22-saddle.svg "Un punto de silla: el gradiente es cero, pero es un mínimo a lo largo de x y un máximo a lo largo de y")

### La hessiana

Para clasificar un punto crítico hace falta el equivalente de la segunda derivada. Con una variable, la aproximación de Taylor de orden dos (capítulo 18) en un punto crítico es f(a + h) ≈ f(a) + ½·f″(a)·h², y el signo de f″ decide. Con dos variables, la aproximación de orden dos alrededor de un punto crítico es

f(a + h, b + k) ≈ f(a, b) + ½·(A·h² + 2B·h·k + C·k²),   con A = ∂²f/∂x², B = ∂²f/∂x∂y, C = ∂²f/∂y²

(sale de aplicar la de una variable a g(t) = f(a + t·h, b + t·k) y derivar g dos veces con la regla de la cadena). Las tres segundas derivadas se ordenan en una tabla, la **matriz hessiana**:

```text
H = | A  B |
    | B  C |
```

Todo depende del signo de la expresión Q(h, k) = A·h² + 2B·h·k + C·k². Si A ≠ 0, completando el cuadrado:

Q = A·(h + (B/A)·k)² + ((A·C − B²)/A)·k²

Llama D = A·C − B² (el **determinante** de H). Si D > 0 y A > 0, los dos términos son positivos para cualquier dirección (h, k) ≠ (0, 0): f sube en todas las direcciones y el punto es un **mínimo**. Si D > 0 y A < 0, los dos son negativos: un **máximo**. Si D < 0, los dos términos tienen signos opuestos y hay direcciones en que Q es positiva y otras en que es negativa: un **punto de silla**. Si D = 0, la aproximación de orden dos no decide: x⁴ + y⁴ (un mínimo) y x⁴ − y⁴ (una silla) tienen las dos A = B = C = 0 en el origen.

Un ejemplo: f(x, y) = x³ − 3x + y² − 2y. Su gradiente es (3x² − 3, 2y − 2), que se anula en x = ±1, y = 1. Las segundas derivadas son A = 6x, B = 0, C = 2:

```python
f = lambda x, y: x ** 3 - 3 * x + y ** 2 - 2 * y


def hessiana(f, x, y, h=1e-4):
    a = (f(x + h, y) - 2 * f(x, y) + f(x - h, y)) / h ** 2
    c = (f(x, y + h) - 2 * f(x, y) + f(x, y - h)) / h ** 2
    b = (f(x + h, y + h) - f(x + h, y - h) - f(x - h, y + h) + f(x - h, y - h)) / (4 * h * h)
    return a, b, c


for punto in ((1, 1), (-1, 1)):
    a, b, c = hessiana(f, *punto)
    print(punto, round(a, 3), round(b, 3) + 0.0, round(c, 3), round(a * c - b * b, 2))
```

```text
(1, 1) 6.0 0.0 2.0 12.0
(-1, 1) -6.0 0.0 2.0 -12.0
```

En (1, 1), D = 12 > 0 y A = 6 > 0: un mínimo, con f = −3. En (−1, 1), D = −12 < 0: una silla. Las segundas derivadas numéricas usan la diferencia de segundo orden del capítulo 6 en cada eje, y la cruzada usa las cuatro esquinas de un cuadradito, la combinación del teorema de Schwarz del capítulo 21.

Dos avisos. Un mínimo **local** no tiene por qué ser **global**: esta f no tiene mínimo global, porque x³ baja sin límite cuando x → −∞. Si la función es continua y la región es cerrada y acotada, el **teorema de Weierstrass** asegura que hay máximo y mínimo globales, en un punto crítico **o en el borde**, como en el capítulo 7. Y con n variables la hessiana es una tabla de n × n que se clasifica con sus **valores propios**, las curvaturas en las direcciones principales (todos positivos, mínimo; de signos mezclados, silla), que verás en *Álgebra lineal*. En (x² + 10y²)/2, las curvaturas son 1 en x y 10 en y.

### Mínimos cuadrados

La aplicación más importante de igualar el gradiente a cero es el **ajuste por mínimos cuadrados**. Calibras un sensor de temperatura: mides su tensión a 0, 10, …, 100 °C, y quieres la recta v = a + b·T que mejor se ajusta. «Mejor» se define como la que hace mínima la suma de los cuadrados de los errores:

E(a, b) = Σ (vᵢ − a − b·Tᵢ)²

Es una función de dos variables, a y b. Sus parciales (la cadena, con la derivada de un cuadrado) son ∂E/∂a = −2·Σ(vᵢ − a − b·Tᵢ) y ∂E/∂b = −2·Σ Tᵢ·(vᵢ − a − b·Tᵢ). Igualarlas a cero da dos ecuaciones lineales, las **ecuaciones normales**:

n·a + (ΣTᵢ)·b = Σvᵢ
(ΣTᵢ)·a + (ΣTᵢ²)·b = ΣTᵢvᵢ

```python
import random

azar = random.Random(2026)
temps = [10.0 * k for k in range(11)]
tensiones = [0.5 + 0.01 * t + azar.gauss(0, 0.005) for t in temps]      # 0,5 V + 10 mV/°C, con ruido

n, st, sv = len(temps), sum(temps), sum(tensiones)
stt = sum(t * t for t in temps)
stv = sum(t * v for t, v in zip(temps, tensiones))
det = n * stt - st * st
a = (sv * stt - st * stv) / det
b = (n * stv - st * sv) / det
print(round(a, 4), round(b * 1000, 3))  # => 0.5011 9.956
error = lambda a, b: sum((v - a - b * t) ** 2 for t, v in zip(temps, tensiones))
print(all(error(a, b) < error(a + da, b + db) for da in (-1e-3, 0, 1e-3) for db in (-1e-5, 0, 1e-5) if da or db))  # => True
```

La recta ajustada tiene 0,5011 V a 0 °C y 9,956 mV/°C, cerca de los 0,5 V y 10 mV/°C con los que se generaron los datos (el ruido no deja acertar exactamente). Y es un mínimo de verdad: la hessiana de E es 2·[[n, ΣT], [ΣT, ΣT²]], con A = 2n > 0 y D = 4·(n·ΣT² − (ΣT)²), que es positivo siempre que las temperaturas no sean todas iguales; la última línea lo comprueba moviéndose un poco en ocho direcciones.

Con un modelo **lineal en sus parámetros** (una recta, un polinomio), las ecuaciones normales son lineales. Con uno no lineal, como la carga v(t) = V·(1 − e^(−t/τ)), ∇E = 0 no tiene fórmula, y entra el descenso de gradiente (capítulo 26).

## El descenso de gradiente

La idea es la de una bola en una ladera, o la de alguien que baja una montaña con niebla: mira hacia dónde baja más deprisa el terreno bajo sus pies, da un paso en esa dirección y repite. Como −∇f es la dirección de máximo descenso:

**x**ₖ₊₁ = **x**ₖ − η·∇f(**x**ₖ)

El número η > 0 es el **paso** (en aprendizaje automático, la **tasa de aprendizaje**, *learning rate*). Se para cuando el gradiente es casi cero, |∇f| < tolerancia, o tras un número máximo de iteraciones. Pruébalo con un cuenco alargado, f(x, y) = (x² + 10y²)/2, cuyo mínimo está en el origen y cuyo gradiente es (x, 10y), empezando en (10, 1):

```python
def descenso(grad, x, paso, tolerancia=1e-6, max_iter=100_000):
    """Devuelve el punto final y las iteraciones, o None si se dispara."""
    for k in range(max_iter):
        g = grad(x)
        if math.hypot(*g) < tolerancia:
            return x, k
        x = [xi - paso * gi for xi, gi in zip(x, g)]
        if math.hypot(*x) > 1e6:
            return x, None
    return x, max_iter


cuenco = lambda p: [p[0], 10 * p[1]]
for paso in (0.02, 0.1, 0.18, 0.19, 0.21):
    print(paso, descenso(cuenco, [10.0, 1.0], paso)[1])
```

```text
0.02 798
0.1 153
0.18 82
0.19 153
0.21 None
```

Con un paso pequeño, 798 iteraciones; al subirlo, menos; pero a partir de cierto punto empeora otra vez, y con 0,21 se dispara. Para entender por qué, mira una coordenada cada vez. En x, un paso hace x ← x − η·x = (1 − η)·x; en y, y ← (1 − 10η)·y. Cada coordenada se multiplica en cada paso por un factor fijo, y converge a cero solo si ese factor está entre −1 y 1. En y eso exige |1 − 10η| < 1, es decir, η < 0,2. Con η = 0,19, el factor de y es −0,9: y cambia de signo en cada paso y se encoge despacio, en zigzag de una pared a otra del cuenco. Con η = 0,21 es −1,1, y el zigzag crece sin límite.

![Mapa de curvas de nivel del cuenco alargado, elipses grises concéntricas, con x de −1 a 11 en horizontal y y de −1,5 a 1,5 en vertical, y las 60 primeras iteraciones de tres descensos que empiezan en el punto (10, 1), con un punto en cada iteración. En azul, el descenso con paso 0,02: una curva suave que baja casi en vertical hasta el eje x y luego avanza muy despacio por el fondo del valle, con los puntos cada vez más juntos, y a las 60 iteraciones solo ha llegado a x ≈ 3. En amarillo, el descenso con paso 0,19: un zigzag que salta de un lado a otro del valle, por encima y por debajo del eje x, con saltos que se encogen poco a poco mientras avanza hasta el origen. En negro, el descenso con paso 0,1 y momento 0,5: una curva que oscila suavemente alrededor del eje x y llega al origen antes que las otras dos. Una leyenda arriba a la izquierda identifica los tres colores.](figures/22-descent-paths.svg "Tres descensos desde (10, 1): paso pequeño (azul), paso cerca del límite (amarillo) y con momento (negro, de la sección siguiente)")

La coordenada x, con curvatura 1, quiere un paso grande (con η = 0,02 solo se reduce un 2 % por iteración); la y, con curvatura 10, no tolera más de 0,2. El mejor compromiso iguala los dos factores en valor absoluto, 1 − η = −(1 − 10η): η = 2/11 ≈ 0,18, con un factor 9/11 ≈ 0,82 en las dos coordenadas (las 82 iteraciones de la tabla).

Eso vale en general, porque cerca de un mínimo cualquier función suave se parece a su aproximación de orden dos, un cuenco con las curvaturas de la hessiana (sus valores propios). Si la mayor curvatura es L y la menor μ:

- El descenso converge cerca del mínimo si **η < 2/L**. La curvatura más fuerte limita el paso.
- Con el mejor paso, el error se multiplica en cada iteración por (κ − 1)/(κ + 1), donde **κ = L/μ** es el **número de condición**. Con κ = 10 es 0,82; con κ = 1000, 0,998: harían falta miles de iteraciones.

Un valle estrecho y alargado es lento por naturaleza. Un remedio barato es **cambiar las unidades**: con w = √10·y, el cuenco es f = (x² + w²)/2, redondo (κ = 1), y con η = 1 se llega al mínimo en un paso. En un ajuste con parámetros de unidades distintas (una tensión en voltios y un tiempo en segundos, como en el capítulo 26), la escala de cada uno cambia la forma del valle: medir τ en milisegundos o en segundos no da igual para el descenso, aunque el mínimo sea el mismo.

### Elegir el paso sin conocer las curvaturas

En un problema real no se conoce L. Una solución robusta es la **búsqueda con retroceso** (*backtracking*, o condición de Armijo): en cada iteración se prueba η = 1 y se divide entre dos hasta que el paso baje f «lo suficiente», f(**x** − η∇f) ≤ f(**x**) − ½·η·|∇f|². El ½ es una elección habitual: exige que el descenso real sea al menos la mitad del que predice el plano tangente. Pruébalo con la **función de Rosenbrock**, f(x, y) = (1 − x)² + 100·(y − x²)², un banco de pruebas clásico con el mínimo en (1, 1) al fondo de un valle curvo y muy estrecho:

```python
rosenbrock = lambda p: (1 - p[0]) ** 2 + 100 * (p[1] - p[0] ** 2) ** 2
grad_rosenbrock = lambda p: [-2 * (1 - p[0]) - 400 * p[0] * (p[1] - p[0] ** 2), 200 * (p[1] - p[0] ** 2)]


def descenso_con_retroceso(f, grad, x, tolerancia=1e-6, max_iter=100_000):
    for k in range(max_iter):
        g = grad(x)
        g2 = sum(gi * gi for gi in g)
        if math.sqrt(g2) < tolerancia:
            return x, k
        paso = 1.0
        while f([xi - paso * gi for xi, gi in zip(x, g)]) > f(x) - 0.5 * paso * g2:
            paso /= 2
        x = [xi - paso * gi for xi, gi in zip(x, g)]
    return x, max_iter


final, iteraciones = descenso_con_retroceso(rosenbrock, grad_rosenbrock, [-1.2, 1.0])
print([round(c, 4) for c in final], iteraciones)  # => [1.0, 1.0] 1533
```

Llega a (1, 1) sin que nadie le diga el paso, pero tarda 1533 iteraciones: el valle es estrecho de través y casi llano a lo largo, y el descenso avanza en zigzag. Los métodos que usan también las segundas derivadas (Newton en varias variables, o Gauss-Newton para mínimos cuadrados, en el capítulo 26) lo cruzan en muy pocas.

### El momento

Una bola de verdad no se para en seco al cambiar la pendiente: tiene inercia. El **método del momento** (o de la bola pesada) le da memoria al descenso: cada paso suma una fracción β del paso anterior.

**v**ₖ₊₁ = β·**v**ₖ − η·∇f(**x**ₖ),   **x**ₖ₊₁ = **x**ₖ + **v**ₖ₊₁

En el zigzag, los pasos de través cambian de signo y se cancelan con su memoria; los de a lo largo del valle apuntan siempre igual y se acumulan. En un cuenco con curvaturas μ y L, los valores η = 4/(√L + √μ)² y β = ((√κ − 1)/(√κ + 1))² son los mejores (es un resultado conocido del análisis de este método, que no se demuestra aquí), y el factor por iteración baja a (√κ − 1)/(√κ + 1): con κ = 100, 0,82 en lugar de 0,98.

```python
def con_momento(grad, x, paso, beta, tolerancia=1e-6, max_iter=100_000):
    v = [0.0] * len(x)
    for k in range(max_iter):
        g = grad(x)
        if math.hypot(*g) < tolerancia:
            return x, k
        v = [beta * vi - paso * gi for vi, gi in zip(v, g)]
        x = [xi + vi for xi, vi in zip(x, v)]
    return x, max_iter


for kappa in (10, 100, 1000):
    grad = lambda p, kappa=kappa: [p[0], kappa * p[1]]
    sin_inercia = descenso(grad, [10.0, 1.0], 2 / (kappa + 1))[1]
    raiz = math.sqrt(kappa)
    inercia = con_momento(grad, [10.0, 1.0], 4 / (raiz + 1) ** 2, ((raiz - 1) / (raiz + 1)) ** 2)[1]
    print(kappa, sin_inercia, inercia)
```

```text
10 83 31
100 922 119
1000 10362 435
```

Con κ = 1000, el mejor paso sin inercia necesita más de diez mil iteraciones, y con momento, 435: crecen como κ sin momento y como √κ con él. Los algoritmos con los que se entrenan las redes neuronales (el descenso **estocástico**, que calcula el gradiente con una parte de los datos en cada paso, y variantes como Adam, que adapta el paso de cada parámetro) parten de estas dos ideas.

Lo que el descenso no arregla: con varios mínimos locales, acaba en el del valle donde empezó, y cerca de una silla el gradiente es pequeño y avanza muy despacio. En un ajuste importa empezar cerca, con una estimación inicial sacada de los propios datos.

## Multiplicadores de Lagrange

Muchas optimizaciones tienen una **restricción**. Una corriente de I = 1 A se reparte entre dos resistencias en paralelo, R₁ = 2 Ω y R₂ = 3 Ω. Imagina que pudieras elegir cómo se reparte: I₁ por una e I₂ por otra, con I₁ + I₂ = 1 A. ¿Qué reparto hace mínimas las pérdidas P = R₁·I₁² + R₂·I₂²?

Aquí se puede despejar I₂ = 1 − I₁ y derivar P(I₁) = 2·I₁² + 3·(1 − I₁)², que da I₁ = 0,6 A. Pero despejar no siempre es posible, y hay una forma de verlo que funciona con cualquier número de variables y restricciones.

Dibuja en el plano I₁–I₂ las curvas de nivel de P (elipses alrededor del origen) y la recta I₁ + I₂ = 1. Recorre la recta: mientras corta las elipses, puedes pasar a una elipse más pequeña siguiendo la recta, así que no estás en el mínimo. El mínimo está donde la recta **toca** una elipse sin cortarla: donde es tangente a la curva de nivel. Allí, las dos curvas tienen la misma perpendicular, y el gradiente de P (perpendicular a su curva de nivel) es paralelo al gradiente de g(I₁, I₂) = I₁ + I₂ (perpendicular a la recta, que es una curva de nivel de g):

∇P = λ·∇g

El número λ es el **multiplicador de Lagrange**. Esta condición, junto con la restricción, da tantas ecuaciones como incógnitas.

![Plano con la corriente I1 en horizontal y la corriente I2 en vertical, las dos de 0 a 1 A. Varias elipses grises centradas en el origen son curvas de nivel de las pérdidas, más anchas en I1 que en I2 porque R1 es menor que R2. La recta azul I1 + I2 = 1 A va del punto (1, 0) al punto (0, 1). Una elipse más marcada, la de 1,2 W, toca la recta en un solo punto, (0,6; 0,4), marcado con un punto negro. Desde ese punto salen dos flechas en la misma dirección, hacia arriba a la derecha: la del gradiente de las pérdidas, en negro, y la del gradiente de la restricción, en azul, más corta. Las dos son perpendiculares a la recta.](figures/22-lagrange.svg "El mínimo con restricción está donde la recta toca una curva de nivel: allí los dos gradientes son paralelos")

Aquí ∇P = (2R₁·I₁, 2R₂·I₂) y ∇g = (1, 1), así que 2R₁·I₁ = λ y 2R₂·I₂ = λ. Las dos ecuaciones dicen R₁·I₁ = R₂·I₂: **la misma tensión en las dos resistencias**. Con la restricción, I₁ = R₂/(R₁ + R₂)·I = 0,6 A e I₂ = 0,4 A, que es la regla del divisor de corriente. El reparto de mínimas pérdidas es exactamente el que imponen las leyes de Kirchhoff: en un circuito de resistencias, la corriente se reparte sola de la forma que disipa menos potencia (un resultado general para redes de resistencias lineales).

El multiplicador también significa algo. Aquí λ = 2·R₁·I₁ = 2·1,2 V = 2,4: el doble de la tensión común. Y es lo que suben las pérdidas mínimas por cada amperio más de corriente total:

```python
def perdidas_minimas(corriente, r1=2.0, r2=3.0):
    i1 = corriente * r2 / (r1 + r2)
    return r1 * i1 ** 2 + r2 * (corriente - i1) ** 2


print(round(perdidas_minimas(1.0), 6))  # => 1.2
paso = 1e-6
print(round((perdidas_minimas(1 + paso) - perdidas_minimas(1 - paso)) / (2 * paso), 6))  # => 2.4
```

Es la interpretación general: **λ es la sensibilidad del óptimo a la restricción**, dP_mín/dI = λ. En economía se llama precio sombra; en el despacho de una red eléctrica, el coste del último megavatio (capítulo 27 de *Sistemas eléctricos de potencia*, que usa este mismo método para repartir la demanda entre centrales).

Con más restricciones, g₁ = c₁, …, gₘ = cₘ, se busca ∇f = λ₁·∇g₁ + … + λₘ·∇gₘ, con un multiplicador por restricción. La condición es necesaria, no suficiente: hay que comprobar que el punto es un mínimo (aquí, P crece sin límite al alejarse por la recta). Las restricciones de desigualdad (una corriente no puede ser negativa) tienen su propia versión, las condiciones de Karush-Kuhn-Tucker.

## Con el ordenador: repartir la carga entre tres convertidores

Tres convertidores CC-CC en paralelo alimentan una carga de 10 A. Sus pérdidas crecen con la corriente de cada uno como P_k = a_k·I_k + b_k·I_k²: un término lineal (las caídas de los diodos y las pérdidas de conmutación, que crecen con la corriente) y uno cuadrático (las de conducción en resistencias, capítulo 2 de *Electrónica de potencia*). Con un control de reparto de corriente, ¿cuánto debe dar cada uno para que las pérdidas totales sean mínimas?

Lagrange: ∂P/∂I_k = a_k + 2b_k·I_k = λ para los tres. Todos tienen que trabajar con las mismas **pérdidas incrementales** (lo que cuesta, en vatios, un amperio más). Despejando, I_k = (λ − a_k)/(2b_k), y la suma tiene que dar 10 A, de donde sale λ:

```python
a = [0.10, 0.05, 0.20]          # W/A
b = [0.020, 0.030, 0.015]       # Ω
I_TOTAL = 10.0

lam = (I_TOTAL + sum(ak / (2 * bk) for ak, bk in zip(a, b))) / sum(1 / (2 * bk) for bk in b)
corrientes = [(lam - ak) / (2 * bk) for ak, bk in zip(a, b)]
perdidas = lambda i: sum(ak * ik + bk * ik ** 2 for ak, bk, ik in zip(a, b, i))
print(round(lam, 4), [round(ik, 3) for ik in corrientes], round(perdidas(corrientes), 4))  # => 0.2667 [4.167, 3.611, 2.222] 1.8542
print(round(perdidas([10 / 3] * 3), 4))  # => 1.8889
```

Repartir a partes iguales costaría 1,889 W; el reparto óptimo, 1,854 W: 35 mW menos, casi un 2 %, que en una fuente que trabaja todo el día es calor que no hay que sacar. El tercer convertidor, el de menor resistencia pero mayor término lineal, lleva menos corriente. Las tres corrientes salen positivas, así que la restricción I_k ≥ 0 no hace falta (si alguna saliera negativa, ese convertidor se apagaría y se repetiría la cuenta con los otros dos).

Ahora, sin fórmulas: **descenso de gradiente proyectado**. El gradiente de las pérdidas apunta fuera de la restricción (cambiaría la corriente total), así que en cada paso se le quita su media: un vector con componentes de media cero no cambia la suma de las corrientes. Es la proyección del gradiente sobre el plano I₁ + I₂ + I₃ = 10, y es el ∇P − λ·∇g de Lagrange con λ igual a la media:

```python
i = [10 / 3] * 3
for iteracion in range(10_000):
    g = [ak + 2 * bk * ik for ak, bk, ik in zip(a, b, i)]
    media = sum(g) / len(g)
    g_proy = [gk - media for gk in g]
    if max(abs(gk) for gk in g_proy) < 1e-10:
        break
    i = [ik - 10 * gk for ik, gk in zip(i, g_proy)]
print(iteracion, [round(ik, 3) for ik in i], round(sum(i), 12), round(media, 4))  # => 47 [4.167, 3.611, 2.222] 10.0 0.2667
```

En 47 iteraciones llega al mismo reparto, sin salirse nunca de los 10 A, y la media final de las pérdidas incrementales es λ. Cada convertidor ajusta su corriente según la diferencia entre su coste incremental y la media, hasta que todos cuestan lo mismo en el margen.

## Resumen

- La **derivada direccional** D_**u**f es el ritmo de cambio en la dirección del vector unitario **u**, y vale ∇f·**u**: las dos parciales bastan para todas las direcciones.
- El **gradiente** ∇f = (∂f/∂x, ∂f/∂y, …) apunta hacia donde f sube más deprisa, su módulo es ese ritmo, y es perpendicular a las curvas de nivel. −∇f es la dirección de máximo descenso.
- En un extremo interior, ∇f = **0**. Los puntos críticos se clasifican con la **hessiana**: con D = f_xx·f_yy − f_xy², mínimo si D > 0 y f_xx > 0, máximo si D > 0 y f_xx < 0, silla si D < 0, sin decidir si D = 0. Los extremos globales en una región cerrada y acotada están en los puntos críticos o en el borde.
- Los **mínimos cuadrados** con un modelo lineal en sus parámetros llevan a las ecuaciones normales; con uno no lineal, hace falta un método iterativo.
- El **descenso de gradiente**, **x** ← **x** − η∇f, converge si η < 2/L (L, la mayor curvatura) y tanto más despacio cuanto mayor es el **número de condición** κ = L/μ. Cambiar las unidades de las variables cambia κ. La **búsqueda con retroceso** elige el paso sin conocer L, y el **momento** reduce las iteraciones de proporcionales a κ a proporcionales a √κ.
- Con una restricción g = c, el óptimo cumple ∇f = λ∇g: la curva de nivel de f es tangente a la restricción. El multiplicador λ es la sensibilidad del óptimo a c. Repartir una corriente con mínimas pérdidas iguala las tensiones (Kirchhoff) o, en general, los costes incrementales.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En la placa, ¿en qué direcciones no cambia la temperatura al salir del punto (1,2; −0,6)? ¿Por qué tienen que ser dos, y opuestas?</summary>

La derivada direccional es |∇T|·cos α, que se anula con α = ±90°: las dos direcciones perpendiculares al gradiente. El gradiente apunta a 135°, así que son 45° y 225°, opuestas entre sí. La tabla de la primera sección ya daba 0 a 45°. Son las dos direcciones de la recta tangente a la isoterma que pasa por el punto (la de 48,3 °C): moverse a lo largo de una curva de nivel, en un sentido o en el otro, no cambia la función. Que sean dos y opuestas es general: si D_**u**f = 0, también D₋**u**f = ∇f·(−**u**) = 0.
</details>

<details class="ej" markdown="1">
<summary>2. Clasifica los puntos críticos de f(x, y) = x·y·(3 − x − y) y comprueba la clasificación con números.</summary>

Las parciales son ∂f/∂x = y·(3 − 2x − y) y ∂f/∂y = x·(3 − x − 2y). Se anulan las dos en (0, 0), (3, 0), (0, 3) (donde un factor de cada una es cero) y en (1, 1) (donde se anulan los dos paréntesis: 2x + y = 3 y x + 2y = 3). Las segundas derivadas son A = −2y, C = −2x y B = 3 − 2x − 2y.

- En (0, 0): A = C = 0, B = 3, D = −9 < 0: silla.
- En (3, 0) y (0, 3): A·C = 0, B = −3, D = −9: sillas.
- En (1, 1): A = C = −2, B = −1, D = 4 − 1 = 3 > 0 y A < 0: máximo, con f = 1.

```python
f2 = lambda x, y: x * y * (3 - x - y)
for punto in ((0, 0), (3, 0), (0, 3), (1, 1)):
    a_, b_, c_ = hessiana(f2, *punto)
    print(punto, round(a_ * c_ - b_ * b_, 3), round(a_, 3) + 0.0)
```

```text
(0, 0) -9.0 0.0
(3, 0) -9.0 0.0
(0, 3) -9.0 -6.0
(1, 1) 3.0 -2.0
```

El máximo es local, no global: a lo largo de y = x, f = x²·(3 − 2x) crece sin límite cuando x → −∞.
</details>

<details class="ej" markdown="1">
<summary>3. Un algoritmo de entrenamiento usa descenso de gradiente sobre una función de error cuya hessiana en el mínimo tiene curvaturas entre 0,5 y 50. ¿Qué paso máximo admite? ¿Cuántas iteraciones, aproximadamente, harían falta para reducir el error un millón de veces con el mejor paso, sin momento y con él?</summary>

El paso tiene que cumplir η < 2/L = 2/50 = 0,04. El número de condición es κ = 50/0,5 = 100. Sin momento, con el mejor paso (2/(L + μ)), cada iteración multiplica el error por (κ − 1)/(κ + 1) = 99/101; con momento, por (√κ − 1)/(√κ + 1) = 9/11. Para reducirlo 10⁶ veces hacen falta k iteraciones con factorᵏ = 10⁻⁶, es decir, k = ln(10⁻⁶)/ln(factor):

```python
for nombre, factor in (("sin momento", 99 / 101), ("con momento", 9 / 11)):
    print(nombre, math.ceil(math.log(1e-6) / math.log(factor)))
```

```text
sin momento 691
con momento 69
```

Unas 690 iteraciones sin momento y 69 con él: diez veces menos, que es √κ. En la práctica nadie conoce L y μ exactos: se prueba un paso, se mira si el error baja o se dispara, y se ajusta, o se usa la búsqueda con retroceso.
</details>
