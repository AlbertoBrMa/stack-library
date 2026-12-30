# Caos

En 1961, Edward Lorenz quiso repetir un trozo de una simulación meteorológica que hacía con un modelo de doce variables. Para no esperar desde el principio, tecleó los valores de un instante intermedio copiándolos del listado impreso, que mostraba tres decimales (0,506 en vez de 0,506127). La nueva simulación siguió a la antigua unos días simulados y después se separó hasta no parecerse en nada. No había ningún error en el ordenador: la ecuación amplificaba una diferencia de una parte en diez mil hasta el tamaño de la propia señal. Dos años después publicó un sistema de tres ecuaciones que hace lo mismo, el **sistema de Lorenz**, y el fenómeno acabó llamándose **caos**: un sistema determinista, sin ningún azar, cuyo futuro no se puede predecir más allá de un horizonte porque los errores crecen exponencialmente.

En este capítulo vas a medir ese crecimiento: dos trayectorias que se separan, el **exponente de Lyapunov** que da su ritmo, el **horizonte de predicción** que se deduce de él y por qué la coma flotante, que redondea en cada operación, es una perturbación más. Después verás el caos en su versión más simple, el **mapa logístico**, y en un sistema mecánico, el **péndulo forzado**. Al final, la respuesta práctica de la meteorología: no predecir una trayectoria, sino cincuenta y una.

## El sistema de Lorenz

Lorenz recortó un modelo de convección (una capa de fluido calentada por debajo) hasta dejarlo en tres variables: x mide la intensidad de la circulación, y la diferencia de temperatura entre la corriente que sube y la que baja, y z cuánto se aparta el perfil vertical de temperatura del lineal. Lo publicó en 1963, en el artículo *Deterministic Nonperiodic Flow*:

x′ = σ·(y − x),   y′ = x·(ρ − z) − y,   z′ = x·y − β·z

con los valores de referencia del libro, σ = 10, ρ = 28 y β = 8/3, y el estado inicial (1, 1, 1). El lado derecho son sumas y productos, sin una sola función de la libm: una trayectoria calculada con RK4 de paso fijo es la misma, bit a bit, en cualquier máquina que cumpla IEEE 754 y haga las operaciones en el mismo orden. Eso permite estudiar el caos sin que la plataforma meta ruido propio, y verás que la coma flotante sí lo mete en cuanto cambias el orden.

Antes de integrar, lo que se puede saber sin integrar (capítulo 11). Los equilibrios salen de anular el lado derecho: el origen y dos puntos simétricos C± = (±√(β(ρ − 1)), ±√(β(ρ − 1)), ρ − 1). En C+, el polinomio característico del jacobiano es λ³ + (σ + β + 1)·λ² + β·(σ + ρ)·λ + 2σβ·(ρ − 1); su raíz real se encuentra por bisección y las otras dos con la fórmula de la ecuación de segundo grado:

```python
import math
import random

SIGMA, RHO, BETA = 10.0, 28.0, 8 / 3
H = 0.01


def lorenz(p):
    x, y, z = p
    return SIGMA * (y - x), x * (RHO - z) - y, x * y - BETA * z


def rk4(f, p, h):
    k1 = f(p)
    k2 = f(tuple(a + h / 2 * k for a, k in zip(p, k1)))
    k3 = f(tuple(a + h / 2 * k for a, k in zip(p, k2)))
    k4 = f(tuple(a + h * k for a, k in zip(p, k3)))
    return tuple(a + h / 6 * (b1 + 2 * b2 + 2 * b3 + b4)
                 for a, b1, b2, b3, b4 in zip(p, k1, k2, k3, k4))


c = math.sqrt(BETA * (RHO - 1))
print(round(c, 4), RHO - 1)  # => 8.4853 27.0

a2, a1, a0 = SIGMA + BETA + 1, BETA * (SIGMA + RHO), 2 * SIGMA * BETA * (RHO - 1)
lo, hi = -20.0, 0.0
for _ in range(100):
    medio = (lo + hi) / 2
    lo, hi = (lo, medio) if ((medio + a2) * medio + a1) * medio + a0 > 0 else (medio, hi)
real = lo
b = a2 + real                                # el resto: λ² + b·λ + (a1 + real·b)
parte_real, parte_imag = -b / 2, math.sqrt(a1 + real * b - b * b / 4)
print(round(real, 2), round(parte_real, 3), round(parte_imag, 2))  # => -13.85 0.094 10.19
```

Un autovalor muy negativo y un par complejo con parte real **positiva**, 0,094: C+ es un foco inestable dentro de un plano, al que las trayectorias llegan deprisa por la dirección estable y del que salen girando cada vez más abiertas. C− es igual por simetría, y el origen también es inestable (un punto de silla). Ningún equilibrio atrae. Por otro lado, la divergencia del campo vale −(σ + 1 + β) = −13,67 en todas partes: un volumen de condiciones iniciales se multiplica por e^(−13,67) ≈ 10⁻⁶ en cada unidad de tiempo. Las trayectorias acaban en un conjunto de volumen cero, acotado, que no es un punto ni una órbita cerrada: el **atractor de Lorenz**.

![El atractor de Lorenz proyectado sobre el plano (x, z), con x de −22 a 22 en horizontal y z de 0 a 50 en vertical. La trayectoria, en azul y trazo fino, sale de (1, 1, 1), cerca del origen, sube por la derecha, cruza y da muchas vueltas en espiral cada vez más abiertas alrededor del equilibrio C−, en (−8,49, 27), hasta que salta al otro lado y da vueltas alrededor de C+, en (8,49, 27); desde allí vuelve a saltar, y el dibujo de 50 unidades de tiempo forma dos lóbulos como alas de mariposa. Los tres equilibrios, el origen y C±, van marcados con círculos huecos y rotulados.](figures/18-ode-lorenz-attractor.svg "El atractor de Lorenz: la trayectoria salta de un lóbulo a otro sin repetirse nunca")

Un sistema autónomo en el plano no puede hacer esto: por el teorema de Poincaré-Bendixson (capítulo 12), una trayectoria acotada que no tiende a un equilibrio acaba en una órbita cerrada. Con tres variables hay sitio para que la trayectoria pase por encima de sí misma sin cortarse y vague para siempre. El número de vueltas que da en cada lóbulo antes de saltar no sigue ningún patrón. La existencia del atractor, por cierto, no se demostró hasta 1999, cuando Warwick Tucker la probó con ayuda del ordenador usando aritmética de intervalos: cada operación devuelve un intervalo que contiene con seguridad el resultado exacto, la forma rigurosa de esquivar el problema de redondeo que verás más abajo.

## Sensibilidad a las condiciones iniciales

Dos trayectorias, una desde (1, 1, 1) y otra desde (1 + 10⁻⁹, 1, 1), integradas con el mismo método y el mismo paso. Su distancia cada cinco unidades de tiempo:

```python
def trayectoria(inicio, pasos, h=H, f=lorenz):
    puntos = [inicio]
    for _ in range(pasos):
        puntos.append(rk4(f, puntos[-1], h))
    return puntos


a = trayectoria((1.0, 1.0, 1.0), 4000)
b = trayectoria((1.0 + 1e-9, 1.0, 1.0), 4000)
distancia = [math.dist(p, q) for p, q in zip(a, b)]
print([f"{distancia[k]:.1e}" for k in range(500, 4001, 500)])
print(distancia[1000] < 1e-8, distancia[4000] > 1)  # => True True
```

```text
['1.2e-09', '1.8e-09', '2.4e-08', '1.1e-06', '3.3e-04', '2.3e-02', '4.1e+00', '1.0e+01']
```

Durante las primeras diez unidades de tiempo la diferencia apenas cambia: la trayectoria está girando alrededor de C−, y en ese giro la perturbación se estira y se encoge a ratos. Después crece unas veinte veces cada cinco unidades, hasta que hacia t ≈ 33 la distancia es del tamaño del atractor. A partir de ahí no crece más, porque las dos trayectorias están en el mismo atractor acotado, pero ya no tienen nada que ver: una puede estar en el lóbulo izquierdo cuando la otra está en el derecho.

![Dos gráficas, una encima de otra, de 0 a 40 unidades de tiempo. Arriba, la coordenada x de las dos trayectorias, entre −20 y 20: la que sale de (1, 1, 1), en azul fino, y la que sale de (1 + 10⁻⁹, 1, 1), en amarillo; las dos oscilan juntas, primero alrededor de −8 con oscilaciones crecientes y luego saltando entre valores positivos y negativos, y son indistinguibles hasta t ≈ 35, donde la amarilla se separa y cada una sigue su camino. Abajo, la distancia entre las dos en escala logarítmica, de 10⁻¹⁰ a 10²: plana en torno a 10⁻⁹ hasta t ≈ 12, después una subida con dientes que sigue de cerca una recta discontinua gris de pendiente λ = 0,906 (en logaritmo natural), y a partir de t ≈ 35 se queda entre 1 y 50, el tamaño del atractor.](figures/18-ode-lorenz-separation.svg "Una diferencia de 10⁻⁹ crece exponencialmente hasta el tamaño del atractor")

Esa es la definición práctica de caos: un sistema determinista, acotado y con **dependencia sensible de las condiciones iniciales**, en el que errores pequeños crecen como e^(λ·t). En 1972, una conferencia de Lorenz se tituló con la pregunta de si el aleteo de una mariposa en Brasil puede desencadenar un tornado en Texas; de ahí el nombre de **efecto mariposa**.

## El exponente de Lyapunov

El ritmo de ese crecimiento es el **exponente de Lyapunov máximo** λ: la media, a lo largo de la trayectoria, de la tasa a la que se separan dos trayectorias infinitamente próximas. Medirlo dejando que se separen, como antes, no funciona: la distancia se satura en el tamaño del atractor y el crecimiento exponencial solo se ve durante un tramo. El truco de Giancarlo Benettin y sus colaboradores (1980) es **renormalizar**: cada cierto tiempo se mide cuánto ha crecido la separación, se anota su logaritmo y se devuelve la segunda trayectoria a la distancia inicial, en la misma dirección en la que se había separado. La perturbación siempre es pequeña, y la dirección se alinea sola con la de máximo crecimiento:

```python
def lyapunov(tiempo, cada=100, d0=1e-8, h=H):
    p = trayectoria((1.0, 1.0, 1.0), 1000, h)[-1]   # primero, llegar al atractor
    q = (p[0] + d0, p[1], p[2])
    suma, bloques = 0.0, 0
    for n in range(1, round(tiempo / h) + 1):
        p, q = rk4(lorenz, p, h), rk4(lorenz, q, h)
        if n % cada == 0:
            d = math.dist(p, q)
            suma += math.log(d / d0)
            bloques += 1
            q = tuple(a + (b - a) * d0 / d for a, b in zip(p, q))
    return suma / (bloques * cada * h)


lam = lyapunov(1000)
print(f"{lam:.2f}")
print(0.85 < lam < 0.95)  # => True
```

```text
0.90
```

El valor publicado ronda 0,906: una perturbación se multiplica por e^0,906 ≈ 2,5 en cada unidad de tiempo, por diez cada 2,5 unidades. Los dientes de la figura son la variación local de esa tasa; λ es su promedio, y por eso hace falta integrar mil unidades para fijar dos cifras. Un sistema con λ > 0 es caótico; uno con todos los exponentes negativos tiende a un equilibrio, y uno con el máximo igual a cero, a un ciclo límite o a una órbita quasiperiódica (perturbar a lo largo del ciclo ni crece ni decrece). En un sistema de n variables hay n exponentes, y la renormalización de Benettin, aplicada a varias perturbaciones a la vez y ortogonalizándolas en cada paso (con Gram-Schmidt, el QR del capítulo 14 de *Álgebra lineal*), los da todos.

## El horizonte de predicción

Si el error inicial es δ y la predicción deja de servir cuando el error llega a Δ, el tiempo útil es

T ≈ ln(Δ/δ) / λ

Con δ = 10⁻⁹ y Δ = 1, ln(10⁹)/0,906 ≈ 23 unidades. Lo importante es la forma de la fórmula: el horizonte crece con el **logaritmo** de la precisión. Medir el estado mil veces mejor solo añade ln(1000)/λ ≈ 7,6 unidades de tiempo. Con las trayectorias de verdad:

```python
def horizonte(delta, umbral=1.0):
    p, q, n = (1.0, 1.0, 1.0), (1.0 + delta, 1.0, 1.0), 0
    while math.dist(p, q) <= umbral:
        p, q, n = rk4(lorenz, p, H), rk4(lorenz, q, H), n + 1
    return n * H


horizontes = [horizonte(10.0 ** -e) for e in (3, 6, 9, 12, 15)]
print([round(t, 1) for t in horizontes])
print(all(t1 < t2 for t1, t2 in zip(horizontes, horizontes[1:])))  # => True
```

```text
[18.3, 24.6, 33.5, 39.7, 44.3]
```

Doce órdenes de magnitud de precisión compran 26 unidades de tiempo: algo más de 6 por cada factor mil, del orden de lo que predice λ, con mucha variación entre saltos. Con 10⁻⁹ la estimación (23) se queda corta frente al 33,5 medido, porque al principio la perturbación no está alineada con la dirección de crecimiento y la trayectoria pasa diez unidades girando alrededor de C− casi sin amplificarla.

La meteorología vive dentro de esa fórmula. Las observaciones nunca son perfectas, y mejorar los datos de entrada alarga el pronóstico útil muy despacio; el límite que se suele citar para el tiempo atmosférico ronda las dos semanas, y no es un problema de ordenadores más grandes.

El método numérico también es una perturbación. Integra lo mismo con h = 0,01 y con h = 0,005, desde el mismo punto:

```python
p, q, n = (1.0, 1.0, 1.0), (1.0, 1.0, 1.0), 0
while math.dist(p, q) <= 1.0:
    p, q, n = rk4(lorenz, p, H), rk4(lorenz, rk4(lorenz, q, H / 2), H / 2), n + 1
print(round(n * H, 1))
print(15 < n * H < 25)  # => True
```

```text
18.4
```

Hacia t ≈ 18 las dos soluciones numéricas ya no se parecen. ¿Cuál es la buena? Ninguna: el error local de RK4 con h = 0,01 es de orden 10⁻⁹ por paso (capítulo 15), y crece como cualquier otro. Más allá de unas veinte unidades, ninguna integración de paso razonable sigue la trayectoria exacta que sale de (1, 1, 1). Lo que sí es fiable es el **atractor**: la forma de la mariposa, los promedios a lo largo del tiempo, el propio λ. Para algunos sistemas caóticos se demuestra además que cada trayectoria numérica tiene cerca una trayectoria exacta, que sale de un punto ligeramente distinto (los teoremas de *shadowing*), lo que da sentido a las simulaciones largas: describen una trayectoria posible, aunque no la que pediste.

## La coma flotante también perturba

En coma flotante, x·(ρ − z) y ρ·x − x·z no son lo mismo: el primero redondea una resta y un producto, el segundo dos productos y una resta, y los resultados difieren a veces en el último bit. La suma tampoco es asociativa:

```python
print(0.1 + 0.2 + 0.3 == 0.1 + (0.2 + 0.3))  # => False
```

En un cálculo normal, una diferencia de 10⁻¹⁶ no importa. En un sistema caótico es una perturbación inicial como cualquier otra, y crece. Escribe el sistema con la segunda ecuación desarrollada, integra las dos versiones desde el mismo punto y busca cuándo difieren por primera vez y cuándo se separan del todo:

```python
def lorenz_desarrollado(p):
    x, y, z = p
    return SIGMA * y - SIGMA * x, RHO * x - x * z - y, x * y - BETA * z


p = q = (1.0, 1.0, 1.0)
primera, n = None, 0
while math.dist(p, q) <= 1.0:
    p, q, n = rk4(lorenz, p, H), rk4(lorenz_desarrollado, q, H), n + 1
    if primera is None and p != q:
        primera = n * H
print(primera < 5, n * H > 30)  # => True True
```

En las primeras unidades de tiempo las dos versiones ya difieren en el último bit, y unas decenas de unidades después cada una está en un lóbulo distinto. Ninguna está mal: son dos aproximaciones igual de buenas de una trayectoria que ninguna de las dos puede seguir tanto tiempo.

Lo mismo ocurre sin tocar el código. Un compilador que fusiona un producto y una suma en una instrucción FMA (un redondeo en vez de dos), `-ffast-math`, que le deja reordenar sumas, una suma en paralelo o una libm cuyo seno difiere en el último bit dan trayectorias distintas con el mismo programa fuente. Para el código caótico que revisas o escribes, eso tiene dos consecuencias prácticas:

- Un test que compara una simulación larga bit a bit con un resultado guardado fallará en cuanto cambie el compilador, la versión de numpy o la máquina, sin que haya ningún error. Los tests deben comparar lo que es estable: tramos cortos dentro del horizonte (con tolerancia) y estadísticas del atractor (ejercicio 3).
- Si necesitas reproducir una simulación exactamente (para depurar, o en un juego en red donde todas las máquinas simulan lo mismo), tienes que fijar el orden de cada operación, prohibir las optimizaciones que reordenan y evitar las funciones de la libm o usar una propia: es lo que hacen las figuras de este capítulo, con un seno polinómico propio en el péndulo forzado.

## El mapa logístico

El caos no necesita tres ecuaciones diferenciales. Basta una ecuación en diferencias de una variable, la versión discreta de la logística del capítulo 4:

x_(n+1) = r·x_n·(1 − x_n),   0 ≤ x ≤ 1,   0 ≤ r ≤ 4

Robert May la popularizó en 1976 en un artículo de *Nature* cuyo mensaje era que un modelo tan sencillo de una población con generaciones separadas tiene una dinámica «muy complicada». Itera desde 0,2, descarta los primeros mil valores y mira a qué valores vuelve x:

```python
def logistico(r, x=0.2, transitorio=1000, guardar=8):
    for _ in range(transitorio):
        x = r * x * (1 - x)
    valores = []
    for _ in range(guardar):
        x = r * x * (1 - x)
        valores.append(x)
    return valores


print(sorted({round(v, 4) for v in logistico(2.8)}))  # => [0.6429]
print(sorted({round(v, 4) for v in logistico(3.2)}))  # => [0.513, 0.7995]
print(sorted({round(v, 4) for v in logistico(3.5)}))  # => [0.3828, 0.5009, 0.8269, 0.875]
print(len({round(v, 4) for v in logistico(3.9, guardar=1000)}) > 900)  # => True
```

Con r = 2,8, x se queda en el punto fijo 1 − 1/r = 0,643. Con 3,2, alterna entre dos valores (periodo 2); con 3,5, entre cuatro. Con 3,9 no se repite nunca. El punto fijo deja de ser estable en r = 3, cuando la derivada del mapa en él, 2 − r, pasa de −1 (el criterio discreto del capítulo 12, con el multiplicador de la sección de Poincaré: estable si su valor absoluto es menor que 1). El periodo 2 se desestabiliza en r = 1 + √6 ≈ 3,449 y da un periodo 4, y así sucesivamente: es la **cascada de duplicaciones de periodo**. Los valores de r donde se duplica se acumulan cada vez más juntos (cada intervalo es unas 4,669 veces más corto que el anterior: la constante de Feigenbaum, que Mitchell Feigenbaum encontró en 1978 y que es la misma para cualquier mapa con un máximo cuadrático), hasta r ≈ 3,5699, donde empieza el caos.

![Diagrama de bifurcación del mapa logístico: en horizontal el parámetro r, de 2,5 a 4, y en vertical los valores a los que vuelve x tras mil iteraciones, de 0 a 1, en azul. Hasta r = 3 hay una sola curva que sube de 0,6 a 0,67; en r = 3, marcado abajo como periodo 2, se abre en dos ramas; en r ≈ 3,449, marcado como 4, cada rama se divide en dos; las divisiones se suceden cada vez más juntas hasta r ≈ 3,57, marcado como caos, a partir del cual las columnas se llenan de puntos que cubren bandas cada vez más anchas hasta ocupar de 0 a 1 en r = 4. Dentro de la zona caótica hay franjas verticales casi vacías con pocos valores, las ventanas periódicas; la más ancha, cerca de r = 3,83, tiene tres ramas.](figures/18-ode-logistic-bifurcation.svg "Diagrama de bifurcación del mapa logístico: duplicaciones de periodo hasta el caos, con ventanas periódicas dentro")

El exponente de Lyapunov de un mapa de una variable es la media de ln|f′(x_n)| a lo largo de la órbita, con f′(x) = r·(1 − 2x): el logaritmo de cuánto se estira, en promedio, una perturbación en cada iteración.

```python
def lyapunov_mapa(r, n=100_000):
    x = logistico(r, guardar=1)[0]
    suma = 0.0
    for _ in range(n):
        x = r * x * (1 - x)
        suma += math.log(abs(r * (1 - 2 * x)))
    return suma / n


print(lyapunov_mapa(3.5) < 0, lyapunov_mapa(3.9) > 0.3)  # => True True
print(abs(lyapunov_mapa(4.0) - math.log(2)) < 0.01)  # => True
```

Negativo en la zona periódica, positivo en la caótica. Con r = 4 vale exactamente ln 2: con el cambio x = sen²(πu/2), el mapa se convierte en u ← 2u (módulo 1), que duplica cualquier diferencia en cada iteración, es decir, desplaza los bits de u un lugar a la izquierda. Esa es la imagen más clara del caos y de su relación con la coma flotante: cada iteración consume un bit de la condición inicial, y un `float` tiene 53. Tras unas 50 iteraciones, el resultado ya solo depende de los redondeos.

Un mapa de una variable puede ser caótico; una ecuación diferencial autónoma de una variable (capítulo 4) nunca: x(t) es monótona. La diferencia es que el mapa salta, y puede cruzar por encima de los valores que ya ha visitado. Por eso una sección de Poincaré de un flujo de tres variables, que lo convierte en un mapa de dos, puede ser caótica.

## El péndulo forzado

Un sistema mecánico de la vida real: el péndulo de referencia con rozamiento y movido por un par periódico. En tiempo adimensional (la unidad es 1/ω0 = √(L/g) ≈ 0,32 s para L = 1 m),

θ″ + θ′/Q + sen θ = A·cos(ωd·t)

Con dos variables y el tiempo en el lado derecho es un sistema de tres dimensiones (θ, ω y la fase de la fuerza), y Poincaré-Bendixson ya no se aplica. Los valores clásicos para estudiarlo, los del libro de Baker y Gollub *Chaotic Dynamics*, son Q = 2 y ωd = 2/3. La misma ecuación aparece fuera de la mecánica: describe una unión Josephson alimentada con corriente alterna (el modelo RCSJ) y, con un término de forzado distinto, la dinámica del error de fase de un PLL con detector de fase senoidal.

Para ver si el movimiento es periódico, la herramienta es la sección de Poincaré del capítulo 12, aquí todavía más natural: se mira el estado (θ, ω) una vez por cada periodo de la fuerza, siempre en la misma fase. Un movimiento con el periodo de la fuerza deja un solo punto; uno de periodo doble, dos; uno caótico, una nube que no se repite.

```python
Q, WD = 2.0, 2 / 3
PERIODO = 2 * math.pi / WD


def pendulo(t, th, w, a):
    return w, -w / Q - math.sin(th) + a * math.cos(WD * t)


def paso_pendulo(t, th, w, h, a):
    k1 = pendulo(t, th, w, a)
    k2 = pendulo(t + h / 2, th + h / 2 * k1[0], w + h / 2 * k1[1], a)
    k3 = pendulo(t + h / 2, th + h / 2 * k2[0], w + h / 2 * k2[1], a)
    k4 = pendulo(t + h, th + h * k3[0], w + h * k3[1], a)
    return (th + h / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]),
            w + h / 6 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]))


def seccion(a, periodos=50, descartar=100, n=100, inicio=(0.2, 0.0)):
    th, w = inicio
    h, puntos = PERIODO / n, []
    for k in range(descartar + periodos):
        for j in range(n):
            th, w = paso_pendulo((k * n + j) * h, th, w, h, a)
        if k >= descartar:
            puntos.append(((th + math.pi) % (2 * math.pi) - math.pi, w))
    return puntos


for a in (1.07, 1.35, 1.5):
    print(a, len({(round(th, 3), round(w, 3)) for th, w in seccion(a)}))
```

```text
1.07 2
1.35 1
1.5 50
```

Con A = 1,07 el péndulo se mueve con el doble del periodo de la fuerza; con 1,35, con el mismo periodo; con 1,5, los cincuenta puntos de la sección son distintos. Subir la fuerza no lleva del orden al caos de forma monótona: como en las ventanas del mapa logístico, hay zonas periódicas dentro de las caóticas. La sensibilidad se comprueba como con Lorenz, con dos péndulos que empiezan a 10⁻⁸ rad:

```python
def separacion(a, periodos=60, n=100):
    h, p, q = PERIODO / n, (0.2, 0.0), (0.2 + 1e-8, 0.0)
    for k in range(periodos * n):
        p, q = paso_pendulo(k * h, *p, h, a), paso_pendulo(k * h, *q, h, a)
    return abs(p[0] - q[0]) + abs(p[1] - q[1])


print(separacion(1.35) < 1e-6, separacion(1.5) > 1e-3)  # => True True
```

En el régimen periódico la diferencia desaparece (los dos péndulos caen en la misma órbita: el exponente máximo es negativo); en el caótico crece hasta el tamaño del movimiento. Con muchos periodos, la sección de Poincaré del régimen caótico dibuja el atractor:

![Sección de Poincaré del péndulo forzado y amortiguado con A = 1,5, Q = 2 y ωd = 2/3: 3000 puntos azules, uno por periodo de la fuerza, con el ángulo θ de −π a π en horizontal y la velocidad angular ω de −1 a 3 en vertical. Los puntos no se reparten por el plano, sino sobre una curva fina y plegada: entra por la izquierda en θ = −π con ω ≈ 0,9, sube hasta ω ≈ 2,3 cerca de θ = 0, se dobla en un gancho que baja casi vertical por θ ≈ 0, sigue bajando hasta ω ≈ 0 entre θ ≈ 1 y π/2 y vuelve a subir hacia θ = π con ω ≈ 0,9, donde enlaza con la entrada por la izquierda; otra rama sale de la parte alta hacia la derecha y acaba en θ ≈ 1,8, ω ≈ 1,6. Varias bandas paralelas muy juntas recorren cada tramo.](figures/18-ode-forced-pendulum.svg "La sección de Poincaré del péndulo caótico no es una nube: es una curva plegada con estructura fina")

Los puntos no llenan el plano: caen sobre una curva plegada sobre sí misma, que de cerca resulta estar hecha de muchas capas paralelas. Es un **atractor extraño**, con estructura a cualquier escala, como el de Lorenz. El estiramiento (los puntos próximos se separan) y el plegado (el atractor está acotado y se dobla sobre sí mismo) son los dos ingredientes de cualquier caos.

## Con el ordenador: un pronóstico por conjuntos

Si la trayectoria no se puede predecir más allá del horizonte, ¿qué hace un servicio meteorológico? Predecir muchas. El Centro Europeo de Predicción a Plazo Medio (ECMWF) lanza cada día un **conjunto** (*ensemble*) de 51 simulaciones: una de control con el mejor estado inicial y 50 con perturbaciones del tamaño de la incertidumbre de las observaciones. Mientras los miembros van juntos, el pronóstico es fiable; cuando se dispersan, la dispersión dice cuánto fiarse, y la proporción de miembros que dan lluvia es la probabilidad de lluvia.

Con Lorenz: 51 miembros alrededor de un punto del atractor, con perturbaciones uniformes de ±10⁻³ en cada coordenada (con `random.uniform`, que solo hace sumas y productos y da los mismos números en cualquier máquina). Cada 2,5 unidades de tiempo, la dispersión de x entre los miembros y cuántos tienen x > 0, es decir, cuántos «pronostican» el lóbulo derecho:

```python
rng = random.Random(2026)
base = trayectoria((1.0, 1.0, 1.0), 500)[-1]
miembros = [base] + [tuple(v + rng.uniform(-1e-3, 1e-3) for v in base) for _ in range(50)]
dispersion = {}
for n in range(1, 2501):
    miembros = [rk4(lorenz, m, H) for m in miembros]
    if n % 250 == 0:
        xs = [m[0] for m in miembros]
        media = sum(xs) / len(xs)
        dispersion[n // 100] = math.sqrt(sum((x - media) ** 2 for x in xs) / len(xs))
        print(n * H, f"{dispersion[n // 100]:.3f}", sum(x > 0 for x in xs))
print(dispersion[5] < 0.01, dispersion[20] > 2)  # => True True
```

```text
2.5 0.000 0
5.0 0.000 0
7.5 0.011 0
10.0 0.045 0
12.5 0.157 51
15.0 11.384 36
17.5 7.633 25
20.0 6.497 28
22.5 8.413 21
25.0 7.338 32
```

Hasta t = 12,5 el conjunto va unido: los 51 miembros están en el mismo lóbulo y su dispersión es pequeña frente al tamaño del atractor (unas 20 unidades). Un pronóstico para t = 12,5 sería «lóbulo derecho, con seguridad». Entre 12,5 y 15 el conjunto se rompe: en 15, 36 de los 51 miembros están a la derecha, un 71 %. A partir de 17,5 la proporción ronda la mitad y la dispersión es la del propio atractor: el pronóstico no dice más que la climatología (la estadística a largo plazo). El horizonte no es un número fijo: depende del estado de partida, y el conjunto lo mide en cada pronóstico.

## Resumen

- El **caos** es dinámica determinista, acotada y con **dependencia sensible de las condiciones iniciales**: los errores crecen como e^(λ·t) hasta el tamaño del atractor. En flujos autónomos hacen falta al menos tres variables (Poincaré-Bendixson lo impide en el plano); en mapas basta una.
- El **sistema de Lorenz** (σ = 10, ρ = 28, β = 8/3) tiene tres equilibrios inestables (C± son focos con parte real 0,094) y contrae volúmenes por e^(−13,67) por unidad de tiempo: las trayectorias acaban en un atractor de volumen cero con forma de mariposa.
- Dos trayectorias a 10⁻⁹ se separan del todo hacia t ≈ 33. El **exponente de Lyapunov máximo**, medido con la **renormalización de Benettin**, vale unos 0,906.
- El **horizonte de predicción** es T ≈ ln(Δ/δ)/λ: crece con el logaritmo de la precisión. Mil veces más precisión da unas 7 unidades de tiempo más.
- El error de truncamiento del método y el **redondeo de la coma flotante** son perturbaciones: dos pasos distintos, dos fórmulas equivalentes, otro compilador u otra libm dan trayectorias distintas más allá del horizonte. Fiables son el atractor y sus estadísticas, no la trayectoria concreta.
- El **mapa logístico** pasa por una cascada de **duplicaciones de periodo** (r = 3, 3,449…, con la constante de Feigenbaum 4,669) hasta el caos en r ≈ 3,57, con ventanas periódicas dentro. Con r = 4, λ = ln 2: consume un bit de la condición inicial por iteración.
- El **péndulo forzado** (Q = 2, ωd = 2/3) alterna regímenes periódicos y caóticos al subir la fuerza; su **sección de Poincaré** caótica es un **atractor extraño**, una curva plegada con estructura fina.
- Contra el caos, los **conjuntos**: muchas simulaciones con perturbaciones iniciales, cuya dispersión mide la fiabilidad del pronóstico.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. El péndulo forzado tiene solo dos variables, θ y ω, y aun así es caótico. El péndulo sin forzar, con las mismas dos variables, no lo es nunca. ¿Por qué? ¿Y por qué el mapa logístico, con una sola variable, sí puede serlo?</summary>

La clave es la dimensión del espacio donde vive el estado, no el número de incógnitas. El péndulo sin forzar es autónomo: su estado es (θ, ω), un punto del plano, y por cada punto pasa una sola trayectoria. Dos trayectorias no se pueden cortar (si se cortaran, el estado en el punto de corte tendría dos futuros, contra la unicidad del capítulo 2), y en el plano eso deja muy pocas posibilidades: el teorema de Poincaré-Bendixson (capítulo 12) dice que una trayectoria acotada tiende a un equilibrio o a una órbita cerrada, o es una órbita cerrada. No hay sitio para vagar sin repetirse.

El péndulo forzado no es autónomo: la fuerza depende del instante. Por un mismo (θ, ω) pasan trayectorias distintas en instantes distintos, según la fase de la fuerza en ese momento. El estado completo es (θ, ω, fase), tres dimensiones, y en tres dimensiones una trayectoria puede pasar por encima de otra sin tocarla. Es lo que hace Lorenz.

El mapa logístico no es un flujo continuo: salta de x_n a x_(n+1) sin pasar por los valores intermedios. La regla de no cortarse no se aplica, porque no hay curvas que corten: el mapa puede devolver a un valor más alto o más bajo que cualquiera de los ya visitados. En cambio, una ecuación diferencial autónoma de una variable, x′ = f(x), da soluciones monótonas (capítulo 4): x no puede volver a pasar por un valor, porque en él tendría que tener la misma derivada con los dos signos. Por eso las secciones de Poincaré de los flujos de tres dimensiones, que son mapas de dos, pueden ser caóticas.
</details>

<details class="ej" markdown="1">
<summary>2. El exponente de Lyapunov es una propiedad del sistema, no del método numérico. Compruébalo: mide λ con pasos de 0,01 y 0,005 y con separaciones iniciales de 10⁻⁸ y 10⁻⁶. ¿Por qué da lo mismo si con pasos distintos las trayectorias se separan en t ≈ 18?</summary>

La función `lyapunov` ya admite el paso y la separación. Se ajusta `cada` para que la renormalización ocurra cada unidad de tiempo en los dos casos:

```python
medidas = [lyapunov(500, cada=100, h=0.01), lyapunov(500, cada=200, h=0.005),
           lyapunov(500, cada=100, d0=1e-6)]
print([f"{m:.2f}" for m in medidas])
print(all(0.85 < m < 0.96 for m in medidas))  # => True
```

```text
['0.91', '0.89', '0.91']
```

Las tres medidas coinciden a ±0,01, que es lo que da de sí un promedio sobre 500 unidades de tiempo. Las trayectorias con h = 0,01 y h = 0,005 son distintas a partir de t ≈ 18, pero las dos recorren el mismo atractor, y λ es un **promedio** sobre el atractor: el ritmo medio de estiramiento de las direcciones tangentes a lo largo de una trayectoria típica. No importa cuál de las trayectorias típicas recorras. Tampoco importa d0 mientras sea pequeño frente al atractor: lo que se mide es la derivada del flujo, no una separación finita (con d0 = 0,1 la separación se saturaría dentro de cada bloque y la medida bajaría).
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero tiene un test que integra Lorenz hasta t = 100 y compara el estado final con uno guardado. Al cambiar de máquina, el test falla. Propón un test que no falle sin motivo pero que siga detectando un error de verdad en la función que calcula la derivada.</summary>

El test original compara algo que no es reproducible: el estado en t = 100 está muy por encima del horizonte, y cualquier cambio en el orden de las operaciones (otro compilador, FMA, otra versión de una biblioteca) lo cambia por completo. No ha fallado porque haya un error, sino porque comprueba una propiedad que el sistema no tiene.

Hay dos cosas estables que se pueden comprobar. La primera, un tramo corto, muy por debajo del horizonte, con tolerancia: en t = 5, las dos formulaciones coinciden en muchas cifras. La segunda, estadísticas del atractor, como la media de z a lo largo de mucho tiempo, que no dependen de la trayectoria concreta. Y para comprobar que el test detecta errores, se rompe a propósito la derivada (un 28 cambiado por un 27, por ejemplo):

```python
def media_z(f, pasos=10_000, descarte=1000):
    puntos = trayectoria((1.0, 1.0, 1.0), pasos + descarte, f=f)[descarte:]
    return sum(p[2] for p in puntos) / len(puntos)


def lorenz_roto(p):
    x, y, z = p
    return SIGMA * (y - x), x * (27.0 - z) - y, x * y - BETA * z


corto_1 = trayectoria((1.0, 1.0, 1.0), 500)[-1]
corto_2 = trayectoria((1.0, 1.0, 1.0), 500, f=lorenz_desarrollado)[-1]
print(math.dist(corto_1, corto_2) < 1e-9)  # => True
m1, m2, roto = media_z(lorenz), media_z(lorenz_desarrollado), media_z(lorenz_roto)
print(abs(m1 - m2) < 0.5, abs(m1 - roto) > 0.5)  # => True True
```

Las dos formulaciones dan trayectorias distintas a partir de t ≈ 40, pero la misma media de z con un margen de 0,5, y el sistema roto se sale de ese margen. Un test así resiste el cambio de máquina y sigue detectando el error. Elegir el margen es la parte delicada: tiene que ser mayor que la variación de la estadística entre trayectorias típicas (que baja como 1/√T al alargar el promedio) y menor que el efecto de los errores que quieres detectar. Con promedios más largos, más estrecho puede ser.
</details>
