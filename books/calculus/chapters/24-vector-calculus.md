# Cálculo vectorial

Hasta ahora, las funciones de varias variables devolvían un número: la temperatura de una placa, el coste de un modelo (capítulos 21 y 22). Muchas magnitudes, en cambio, son **flechas** en cada punto: la velocidad del agua en un río, la fuerza sobre una carga, el gradiente de una función. Con ellas aparecen preguntas nuevas: ¿cuánto trabajo hace una fuerza que cambia de un sitio a otro sobre un objeto que sigue un camino curvo?, ¿cuánta agua atraviesa una red sumergida?, ¿cuánto «gira» un campo alrededor de un punto?

Este capítulo responde con dos integrales nuevas, la **de línea** (a lo largo de una curva) y la **de superficie**, y con tres teoremas, **Green**, **Stokes** y **la divergencia**, que son el teorema fundamental del capítulo 11 contado en dos y tres dimensiones. *Electromagnetismo y ondas* los usa en física (sus capítulos 2 y 3, con cubitos y ruedas de paletas); aquí se ve la matemática por dentro: cómo se reduce cada integral a una de una variable, qué hipótesis necesita cada teorema y qué pasa cuando no se cumplen. Al terminar sabrás calcular el área de un polígono a partir de sus vértices con una fórmula de una línea, y por qué funciona.

## Campos vectoriales y curvas

Un **campo vectorial** en el plano es una función que a cada punto (x, y) le asigna un vector **F**(x, y) = (P(x, y), Q(x, y)): dos funciones de dos variables, una por componente. En el espacio son tres, (P, Q, R). Ya conoces uno: el gradiente ∇f del capítulo 22. En Python, un campo es una función que devuelve una tupla. Hará falta también el **producto escalar** de dos vectores, **a**·**b** = a₁·b₁ + a₂·b₂ (+ a₃·b₃ en el espacio), que mide cuánto apunta uno en la dirección del otro: es cero si son perpendiculares.

```python
import math


def punto(a, b):
    """Producto escalar de dos vectores dados como tuplas."""
    return sum(x * y for x, y in zip(a, b))


def remolino(x, y):
    return (-y, x)


print(remolino(1.0, 0.0), remolino(0.0, 2.0))  # => (-0.0, 1.0) (-2.0, 0.0)
print(punto(remolino(3.0, 4.0), (3.0, 4.0)))  # => 0.0
```

El remolino gira alrededor del origen en sentido antihorario: cada flecha es perpendicular al radio (producto escalar cero) y tan larga como la distancia al centro. (El `-0.0` es el cero con signo de la coma flotante.)

Para sumar a lo largo de un camino hace falta describirlo con números. Una **curva parametrizada** es una función **r**(t) = (x(t), y(t)) que da un punto para cada valor de un parámetro t, como la posición de un móvil en cada instante. La circunferencia de radio 1 es **r**(t) = (cos t, sin t), con t de 0 a 2π. Su **velocidad** es el vector de las derivadas de cada componente, **r**′(t) = (x′(t), y′(t)), aquí (−sin t, cos t): tangente a la curva, con un módulo que dice lo deprisa que se recorre (1, en este caso). La misma curva admite muchos parámetros: (cos 2t, sin 2t), con t de 0 a π, es la misma circunferencia a doble velocidad. Las integrales de este capítulo no dependen de esa elección, como vas a comprobar.

```python
def circulo(cx, cy, radio):
    """La circunferencia de centro (cx, cy) y ese radio, con t de 0 a 2π en sentido antihorario."""
    return lambda t: (cx + radio * math.cos(t), cy + radio * math.sin(t))
```

## Integrales de línea: el trabajo a lo largo de un camino

Arrastras una caja por un camino curvo y en cada punto actúa sobre ella una fuerza **F** distinta. Con fuerza constante y camino recto, el trabajo sería **F**·**d**, el producto escalar con el desplazamiento: solo cuenta la parte de la fuerza a lo largo del movimiento. Si no, se hace lo de siempre (capítulo 10): partir el camino en trocitos casi rectos, calcular **F**·Δ**r** en cada uno con la fuerza de su punto medio y sumar. El límite de esas sumas, cuando los trocitos se hacen pequeños, es la **integral de línea** de **F** a lo largo de la curva C:

W = ∫_C **F**·d**r**

Para calcularla con la parametrización, cada trocito es Δ**r** ≈ **r**′(t)·Δt, así que la suma se convierte en una integral normal en t:

∫_C **F**·d**r** = ∫ de a a b de **F**(**r**(t))·**r**′(t) dt

Todo este capítulo funciona así: se reduce a integrales de una variable.

Un ejemplo con las dos formas. El campo **F** = (y², x) empuja una partícula de (0, 0) a (1, 1) por dos caminos: la recta **r**(t) = (t, t) y la parábola **r**(t) = (t, t²), con t de 0 a 1. A mano, en la recta, **r**′ = (1, 1) y **F**(**r**(t)) = (t², t): el integrando es t² + t, cuya integral entre 0 y 1 es 1/3 + 1/2 = 5/6. En la parábola, **r**′ = (1, 2t) y **F** = (t⁴, t): el integrando es t⁴ + 2t², que da 1/5 + 2/3 = 13/15. Con números:

```python
def trabajo_trocitos(F, r, a, b, n=2000):
    """Suma de F(punto medio)·Δr sobre n trocitos de la curva r(t), t de a a b."""
    total = 0.0
    p = r(a)
    for k in range(1, n + 1):
        q = r(a + (b - a) * k / n)
        medio = tuple((u + w) / 2 for u, w in zip(p, q))
        total += punto(F(*medio), tuple(w - u for u, w in zip(p, q)))
        p = q
    return total


def trabajo_formula(F, r, dr, a, b, n=2000):
    """La integral de F(r(t))·r′(t) dt por el punto medio, con r′ dada como función."""
    h = (b - a) / n
    return sum(punto(F(*r(a + (k + 0.5) * h)), dr(a + (k + 0.5) * h)) for k in range(n)) * h


F = lambda x, y: (y * y, x)
recta = lambda t: (t, t)
parabola = lambda t: (t, t * t)
print(round(trabajo_trocitos(F, recta, 0, 1), 6), round(5 / 6, 6))  # => 0.833333 0.833333
print(round(trabajo_trocitos(F, parabola, 0, 1), 6), round(13 / 15, 6))  # => 0.866667 0.866667
print(round(trabajo_formula(F, parabola, lambda t: (1.0, 2 * t), 0, 1), 6))  # => 0.866667
```

![Rejilla de flechas azules del campo F = (y², x) en el cuadrado de 0 a 1,2: cerca del eje vertical apuntan casi en horizontal hacia la derecha; cerca del horizontal, casi en vertical hacia arriba; y crecen al alejarse del origen. Dos caminos van del origen, A, al punto (1, 1), B: la recta diagonal, en gris, con el rótulo W = 5/6, y la parábola y = x², en amarillo, por debajo de la recta, con el rótulo W = 13/15. Sobre la parábola, en tres puntos, hay flechas negras tangentes a la curva, los vectores velocidad r′(t), cada vez más inclinadas.](figures/24-line-integral-paths.svg "El trabajo del campo F = (y², x) de A a B depende del camino: 5/6 por la recta y 13/15 por la parábola")

El trabajo **depende del camino**. Dos propiedades que se usan sin pensar y conviene comprobar:

- **No depende de la parametrización**: recorrer la misma parábola con **r**(s) = (s², s⁴), que va despacio al principio y deprisa al final, da lo mismo. La suma de trocitos solo ve los puntos de la curva, no lo deprisa que se pasa por ellos.
- **Cambia de signo al invertir el sentido**: de B a A, cada Δ**r** apunta al revés.

```python
otra = lambda s: (s * s, s ** 4)
vuelta = lambda t: (1 - t, (1 - t) ** 2)
print(round(trabajo_trocitos(F, otra, 0, 1), 6), round(trabajo_trocitos(F, vuelta, 0, 1), 6))  # => 0.866667 -0.866667
```

## Campos conservativos y el potencial

En algunos campos el trabajo **no** depende del camino, solo de los extremos: los gradientes. Si **F** = ∇φ para alguna función φ, entonces:

∫_C ∇φ·d**r** = φ(B) − φ(A)

Es el **teorema fundamental de las integrales de línea**, y la demostración es corta. A lo largo de la curva, φ(**r**(t)) es una función normal de t, y su derivada, por la regla de la cadena con varias variables (capítulo 21), es ∂φ/∂x·x′(t) + ∂φ/∂y·y′(t) = ∇φ(**r**(t))·**r**′(t), justo el integrando de la integral de línea. La integral de una derivada es la diferencia de los valores de la función en los extremos (teorema fundamental, capítulo 11): φ(**r**(b)) − φ(**r**(a)) = φ(B) − φ(A). El camino no aparece por ningún sitio.

Con φ = x²·y + x + y³, el campo es **F** = ∇φ = (2xy + 1, x² + 3y²). De (0, 0) a (1, 2), el trabajo tiene que ser φ(1, 2) − φ(0, 0) = 2 + 1 + 8 = 11 por cualquier camino, también por uno con curvas:

```python
phi = lambda x, y: x * x * y + x + y ** 3
G = lambda x, y: (2 * x * y + 1, x * x + 3 * y * y)
caminos = {
    "recta": lambda t: (t, 2 * t),
    "parábola": lambda t: (t, 2 * t * t),
    "ondulado": lambda t: (t, 2 * t + 0.5 * math.sin(3 * math.pi * t)),
}
print([round(trabajo_trocitos(G, c, 0, 1), 5) for c in caminos.values()], phi(1, 2) - phi(0, 0))  # => [11.0, 11.0, 11.0] 11
```

Un campo con esta propiedad se llama **conservativo**, y φ es su **potencial** (en física se usa −φ, para que la fuerza apunte cuesta abajo: es la tensión, capítulo 7 de *Electromagnetismo y ondas*). Decir que el trabajo no depende del camino es lo mismo que decir que la integral alrededor de **cualquier** camino cerrado es cero: ir de A a B por un camino y volver por otro.

### Cómo saber si un campo es conservativo

Probar todos los caminos es imposible, pero hay una prueba local: si **F** = (P, Q) = ∇φ, entonces P = ∂φ/∂x y Q = ∂φ/∂y, y

∂P/∂y = ∂²φ/∂y∂x = ∂²φ/∂x∂y = ∂Q/∂x

porque las derivadas parciales cruzadas son iguales cuando son continuas (el teorema de Schwarz, capítulo 21). Así que si ∂P/∂y ≠ ∂Q/∂x en algún punto, el campo **no** es conservativo. Para (y², x), ∂P/∂y = 2y y ∂Q/∂x = 1: distintos, y por eso los dos caminos daban trabajos distintos. Para (2xy + 1, x² + 3y²), los dos dan 2x.

La condición al revés, que si las cruzadas coinciden el campo es conservativo, también es cierta, con una hipótesis: que la región **no tenga agujeros**. El potencial se construye integrando desde un punto fijo, por ejemplo por un camino en L (primero en horizontal, luego en vertical):

```python
def potencial(F, x, y, n=2000):
    """φ(x, y): trabajo de F desde (0, 0) por un camino en L, primero en x y luego en y."""
    horizontal = trabajo_trocitos(F, lambda t: (t * x, 0.0), 0, 1, n)
    vertical = trabajo_trocitos(F, lambda t: (x, t * y), 0, 1, n)
    return horizontal + vertical


print(round(potencial(G, 0.7, -1.3), 6), round(phi(0.7, -1.3), 6))  # => -2.134 -2.134
```

El potencial numérico coincide con φ. A mano se hace igual: integra P en x (x²y + x, más algo que solo depende de y) y deriva el resultado en y para encontrar ese algo comparando con Q (y³).

### El contraejemplo: un campo con un agujero

El campo **H** = (−y, x)/(x² + y²) es el remolino dividido entre el cuadrado de la distancia: las flechas giran alrededor del origen y se acortan como 1/r. No está definido en el origen. Sus cruzadas coinciden en todos los demás puntos: las dos valen (y² − x²)/(x² + y²)². Y sin embargo:

```python
H = lambda x, y: (-y / (x * x + y * y), x / (x * x + y * y))
alrededor, apartado = circulo(0, 0, 1), circulo(1.7, -1.2, 0.5)
print(round(trabajo_trocitos(H, alrededor, 0, 2 * math.pi), 5), round(2 * math.pi, 5))  # => 6.28319 6.28319
print(round(trabajo_trocitos(H, apartado, 0, 2 * math.pi), 9) + 0.0)  # => 0.0
```

![Rejilla de flechas azules del campo H = (−y, x)/(x² + y²) en el cuadrado de −2,5 a 2,5, que giran en sentido antihorario alrededor del origen (marcado con un círculo hueco: allí no está definido) y son más largas cerca de él. Una circunferencia amarilla de radio 1 rodea el origen, recorrida en sentido antihorario, con el rótulo circulación 2π. Otra circunferencia, gris y más pequeña, de radio 0,5 y centrada en (1,7; −1,2), no rodea el origen y lleva el rótulo circulación 0.](figures/24-hole-field.svg "Las cruzadas de H coinciden, pero su circulación alrededor del agujero es 2π")

Alrededor del origen, la integral es 2π: **H** no es conservativo, aunque pase la prueba local; por un camino que no rodea el origen, da cero. Lo que falla es la hipótesis: el plano sin el origen tiene un agujero. Localmente, **H** es el gradiente del ángulo polar θ = atan2(y, x), pero ese ángulo no se puede definir de forma continua en toda la vuelta: al completarla ha crecido 2π. Cada vuelta suma 2π, sea cual sea la forma del camino.

**H**, multiplicado por μ0·I/(2π), es el campo magnético de un cable recto con corriente I (capítulo 12 de *Electromagnetismo y ondas*), y que su circulación alrededor del cable sea siempre la misma es la ley de Ampère: el agujero es el cable.

## Divergencia y rotacional en el plano

Si la curva es cerrada, además de lo que empuja **a lo largo** se puede medir lo que la **atraviesa**. Recorriéndola en sentido antihorario, la normal hacia fuera de cada trocito (Δx, Δy) es (Δy, −Δx), el trocito girado 90° a la derecha. Salen dos números:

- la **circulación**, ∮ **F**·d**r** = ∮ (P dx + Q dy): cuánto empuja el campo a lo largo del borde;
- el **flujo hacia fuera**, ∮ (P dy − Q dx): cuánto campo sale de la región por el borde.

Si se encoge la curva alrededor de un punto y se divide entre el área que encierra, quedan dos magnitudes **locales**: el **rotacional** (circulación por unidad de área: cuánto gira el campo en ese punto) y la **divergencia** (flujo por unidad de área: cuánto campo nace en ese punto). En un cuadradito de lado 2h, por los lados de arriba y abajo cuenta P y por los de los lados cuenta Q, y las diferencias entre lados opuestos son diferencias centradas. Las fórmulas quedan:

rot **F** = ∂Q/∂x − ∂P/∂y        div **F** = ∂P/∂x + ∂Q/∂y

(El capítulo 3 de *Electromagnetismo y ondas* la hace en tres dimensiones.) Compruébalo con un campo cualquiera, **K** = (x²·y, x − y³), cuyas fórmulas dan rot = 1 − x² y div = 2xy − 3y², encogiendo una circunferencia alrededor del punto (0,5; 0,3):

```python
def contorno(F, r, a, b, n=2000):
    """Circulación y flujo hacia fuera de F por la curva cerrada r(t), recorrida en sentido antihorario."""
    circulacion = flujo = 0.0
    p = r(a)
    for k in range(1, n + 1):
        q = r(a + (b - a) * k / n)
        fx, fy = F((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        dx, dy = q[0] - p[0], q[1] - p[1]
        circulacion += fx * dx + fy * dy
        flujo += fx * dy - fy * dx
        p = q
    return circulacion, flujo


K = lambda x, y: (x * x * y, x - y ** 3)
radio = 1e-3
circ, flujo = contorno(K, circulo(0.5, 0.3, radio), 0, 2 * math.pi, n=400)
area = math.pi * radio ** 2
print(round(circ / area, 4), 1 - 0.5 ** 2)  # => 0.75 0.75
print(round(flujo / area, 4), round(2 * 0.5 * 0.3 - 3 * 0.3 ** 2, 4))  # => 0.03 0.03
```

En el punto (0,5; 0,3) el campo gira en sentido antihorario a razón de 0,75 por unidad de área, y nace un poco de campo: una fuente débil. El rotacional de un gradiente siempre es cero, porque es justo ∂Q/∂x − ∂P/∂y con las cruzadas iguales: la prueba de la sección anterior dice, con otras palabras, «un campo conservativo no gira».

## El teorema de Green

Ahora, al revés: de lo local a lo global. Parte una región D en una cuadrícula de cuadraditos y suma las circulaciones de todos, cada uno recorrido en sentido antihorario. Cada lado interior lo recorren dos cuadraditos vecinos, uno en cada sentido, y sus contribuciones se anulan; solo sobreviven los lados que están en el borde de D. Como la circulación de cada cuadradito es su rotacional por su área, al hacer los cuadraditos pequeños:

∮_C (P dx + Q dy) = ∬_D (∂Q/∂x − ∂P/∂y) dA

Es el **teorema de Green**: la circulación por el borde es la suma de todo el giro de dentro. La misma cuenta con los flujos da su forma de **flujo**, ∮_C (P dy − Q dx) = ∬_D (∂P/∂x + ∂Q/∂y) dA: lo que sale por el borde es lo que nace dentro.

![Un cuadrado dividido en una cuadrícula de 3 por 3 cuadraditos. Dentro de cada cuadradito hay una flecha circular pequeña que gira en sentido antihorario. En cada lado interior, compartido por dos cuadraditos, se dibujan dos flechas finas grises en sentidos opuestos, que se anulan. Por el borde exterior del cuadrado grande corre una línea azul gruesa con flechas en sentido antihorario: es lo único que queda al sumar las circulaciones de los nueve cuadraditos.](figures/24-green-cells.svg "Al sumar las circulaciones de los cuadraditos, los lados interiores se anulan por parejas y solo queda el borde")

Hipótesis: C es una curva cerrada **simple** (no se corta a sí misma), recorrida en sentido antihorario, que encierra D, y P y Q tienen derivadas parciales continuas **en todo D**. Con **H** y el disco de radio 1 falla la última: el rotacional es cero en todo el disco menos en el origen, donde **H** no existe, y la circulación es 2π. Aplicado sin mirar, Green diría «cero»: todo el giro está en el punto que la fórmula no ve.

Comprobación con el campo **K** = (x²·y, x − y³) en el disco de radio 1. La integral doble del rotacional, 1 − x², se hace en polares (capítulo 23), con dA = ρ·dρ·dθ, y vale π − π/4 = 3π/4; la de la divergencia, 2xy − 3y², vale −3π/4:

```python
def doble_disco(f, n=300):
    """∬ f dA en el disco de radio 1, por el punto medio en polares."""
    d_rho, d_theta = 1 / n, 2 * math.pi / n
    total = 0.0
    for i in range(n):
        rho = (i + 0.5) * d_rho
        for j in range(n):
            theta = (j + 0.5) * d_theta
            total += f(rho * math.cos(theta), rho * math.sin(theta)) * rho
    return total * d_rho * d_theta


circ, flujo = contorno(K, alrededor, 0, 2 * math.pi)
print(round(circ, 4), round(doble_disco(lambda x, y: 1 - x * x), 4), round(3 * math.pi / 4, 4))  # => 2.3562 2.3562 2.3562
print(round(flujo, 4), round(doble_disco(lambda x, y: 2 * x * y - 3 * y * y), 4))  # => -2.3562 -2.3562
```

Una cuenta mira solo el borde, y la otra, solo el interior.

### El área desde el borde

Con un campo de rotacional 1 en todas partes, la integral doble de Green es el **área** de la región, y se calcula recorriendo solo el borde. Con P = −y/2 y Q = x/2, ∂Q/∂x − ∂P/∂y = 1/2 + 1/2 = 1:

Área = ½·∮ (x dy − y dx)

Si el borde es un polígono, en cada lado recto el campo cambia linealmente y la suma por el punto medio es **exacta**: un lado de (x₁, y₁) a (x₂, y₂) aporta ½·(x₁·y₂ − x₂·y₁). Sumando todos los lados sale la **fórmula del área de Gauss**, o de la lazada (*shoelace*), la que usan los programas de dibujo, de CAD y de mapas:

```python
def area_poligono(vertices):
    """Área con signo de un polígono: positiva si los vértices van en sentido antihorario."""
    n = len(vertices)
    return 0.5 * sum(vertices[k][0] * vertices[(k + 1) % n][1] - vertices[(k + 1) % n][0] * vertices[k][1]
                     for k in range(n))


triangulo = [(0, 0), (4, 0), (0, 3)]
print(area_poligono(triangulo), area_poligono(triangulo[::-1]))  # => 6.0 -6.0
```

El triángulo de catetos 4 y 3 tiene área 6; recorrido al revés, −6. El signo dice la **orientación** del polígono, y también se usa: GeoJSON (RFC 7946) pide el contorno exterior de un polígono en sentido antihorario y sus agujeros en sentido horario, y el área con signo es la forma de comprobarlo.

## Integrales de superficie: el flujo

En el espacio, «cuánto atraviesa» se pregunta sobre una superficie. Una red plana de área S en una corriente de velocidad **v** deja pasar un caudal **v**·**n̂**·S, con **n̂** la **normal**, el vector unitario perpendicular a la red (capítulo 2 de *Electromagnetismo y ondas*). Con una superficie curva y un campo que cambia, se trocea y se suma: es el **flujo**,

Φ = ∬_S **F**·d**S**,  con d**S** = **n̂**·dS

Para calcularlo, la superficie se parametriza con **dos** parámetros: **r**(u, v) da un punto para cada pareja (u, v). La esfera de radio R es **r**(θ, φ) = R·(sin θ·cos φ, sin θ·sin φ, cos θ), con θ de 0 a π (de polo a polo) y φ de 0 a 2π. Un rectangulito Δu × Δv de parámetros se convierte en un paralelogramo casi plano de lados **r**_u·Δu y **r**_v·Δv, con **r**_u y **r**_v las derivadas parciales de **r**. Su área y su normal salen a la vez del **producto vectorial** (capítulo 2 de *Electromagnetismo y ondas*), cuyo módulo es el área del paralelogramo y cuya dirección es perpendicular a los dos lados:

d**S** = (**r**_u × **r**_v)·du·dv

y el flujo es una integral doble normal en u y v. Con números, el área de la esfera (la suma de |d**S**|) y el flujo del campo radial **F** = (x, y, z), que en la superficie mide R:

```python
def cruz(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def esfera(R):
    return lambda u, v: (R * math.sin(u) * math.cos(v), R * math.sin(u) * math.sin(v), R * math.cos(u))


def superficie(F, r, u_max, v_max, n=200, h=1e-6):
    """Flujo de F y área de la superficie r(u, v), con u de 0 a u_max y v de 0 a v_max."""
    du, dv = u_max / n, v_max / n
    flujo = area = 0.0
    for i in range(n):
        u = (i + 0.5) * du
        for j in range(n):
            v = (j + 0.5) * dv
            ru = [(a - b) / (2 * h) for a, b in zip(r(u + h, v), r(u - h, v))]
            rv = [(a - b) / (2 * h) for a, b in zip(r(u, v + h), r(u, v - h))]
            dS = cruz(ru, rv)
            flujo += punto(F(*r(u, v)), dS) * du * dv
            area += math.sqrt(punto(dS, dS)) * du * dv
    return flujo, area


radial = lambda x, y, z: (x, y, z)
flujo, area = superficie(radial, esfera(2.0), math.pi, 2 * math.pi)
print(round(area / (4 * math.pi * 2.0 ** 2), 4), round(flujo / (4 * math.pi * 2.0 ** 3), 4))  # => 1.0 1.0
```

El área es 4πR², y el flujo, R·4πR² = 4πR³. Aquí **r**_θ × **r**_φ apunta hacia fuera; con los parámetros en el otro orden apuntaría hacia dentro y el flujo saldría negativo. Hay que decir por qué cara se cuenta: en una superficie cerrada, por convenio, la normal va hacia fuera.

## Los teoremas en el espacio: divergencia y Stokes

En tres dimensiones, divergencia y rotacional se definen igual, con cubitos y lazos pequeños (capítulo 3 de *Electromagnetismo y ondas*, que deduce sus fórmulas):

div **F** = ∇·**F** = ∂P/∂x + ∂Q/∂y + ∂R/∂z
rot **F** = ∇×**F** = (∂R/∂y − ∂Q/∂z, ∂P/∂z − ∂R/∂x, ∂Q/∂x − ∂P/∂y)

La tercera componente del rotacional es la del plano. La forma de flujo de Green, subida una dimensión, es el **teorema de la divergencia**: el flujo hacia fuera de una superficie cerrada es la integral de la divergencia en el volumen que encierra,

∯_S **F**·d**S** = ∭_V ∇·**F** dV

Con el campo radial, ∇·**F** = 3 y 3·(4/3)πR³ = 4πR³, lo medido en la superficie. Con **F** = (x·z, y², z), sin simetría, la divergencia es z + 2y + 1; en la bola de radio 1, z e y se anulan por simetría y queda el volumen, 4π/3:

```python
flujo, _ = superficie(lambda x, y, z: (x * z, y * y, z), esfera(1.0), math.pi, 2 * math.pi)
print(round(flujo, 3), round(4 * math.pi / 3, 3))  # => 4.189 4.189
```

La forma de circulación de Green, subida una dimensión, es el **teorema de Stokes**: la circulación alrededor de una curva cerrada C es el flujo del rotacional a través de **cualquier** superficie S que tenga a C por borde,

∮_C **F**·d**r** = ∬_S (∇×**F**)·d**S**

con la orientación de la regla de la mano derecha: si los dedos siguen el sentido del borde, el pulgar señala la cara por la que se cuenta el flujo. Con **F** = (−y, x, x·z), de rotacional (0, −z, 2), y la circunferencia de radio 1 en z = 0 en sentido antihorario, la circulación es 2π (en z = 0, el campo es el remolino); el flujo del rotacional por el disco que la cierra es 2·π; y por la semiesfera de arriba, con el mismo borde, también:

```python
def rotacional(F, h=1e-5):
    """El campo rot F, con las derivadas parciales por diferencias centradas."""
    def rot(x, y, z):
        def d(i, eje):
            a, b = [x, y, z], [x, y, z]
            a[eje] += h
            b[eje] -= h
            return (F(*a)[i] - F(*b)[i]) / (2 * h)
        return (d(2, 1) - d(1, 2), d(0, 2) - d(2, 0), d(1, 0) - d(0, 1))
    return rot


M = lambda x, y, z: (-y, x, x * z)
borde = lambda t: (math.cos(t), math.sin(t), 0.0)
circ = trabajo_trocitos(M, borde, 0, 2 * math.pi)
semiesfera, _ = superficie(rotacional(M), esfera(1.0), math.pi / 2, 2 * math.pi, n=150)
disco = lambda u, v: (u * math.cos(v), u * math.sin(v), 0.0)
plano, _ = superficie(rotacional(M), disco, 1.0, 2 * math.pi, n=150)
print(round(circ, 3), round(semiesfera, 3), round(plano, 3), round(2 * math.pi, 3))  # => 6.283 6.283 6.283 6.283
```

El flujo de un rotacional solo depende del borde, como el trabajo de un gradiente solo dependía de los extremos. Detrás está la identidad ∇·(∇×**F**) = 0: disco y semiesfera forman juntos una superficie cerrada, y por el teorema de la divergencia el flujo neto de un campo sin divergencia por ella es cero.

### Una sola idea, cinco veces

Pon los teoremas en fila:

| Teorema | Lo de dentro | Lo del borde |
|---|---|---|
| Fundamental del cálculo (capítulo 11) | ∫ de a a b de f′(x) dx | f(b) − f(a) |
| De las integrales de línea | ∫_C ∇φ·d**r** | φ(B) − φ(A) |
| Green | ∬_D (∂Q/∂x − ∂P/∂y) dA | ∮_C (P dx + Q dy) |
| Stokes | ∬_S (∇×**F**)·d**S** | ∮_C **F**·d**r** |
| Divergencia | ∭_V ∇·**F** dV | ∯_S **F**·d**S** |

Todos dicen lo mismo: **la integral de una derivada sobre una región es lo que vale la función en su borde**, y la demostración es siempre la de los cuadraditos: trocear y ver que lo interior se cancela por parejas. El borde de un intervalo son dos puntos; el de una superficie, una curva; el de un volumen, una superficie. Las hipótesis también se repiten: derivadas continuas en toda la región, sin agujeros ni puntos raros dentro.

## Con el ordenador: área y centro de una zona de cobre

En una placa, una zona de cobre (un plano de masa, una isla de potencia) se describe por los vértices de su contorno. Interesan su área, que decide cuánto calor disipa y su capacidad con el plano de al lado, y su **centroide**, el centro geométrico. Las dos cosas salen de Green sin dividir la zona en trozos.

El centroide es x̄ = (1/A)·∬ x dA, ȳ = (1/A)·∬ y dA (capítulo 14). Para pasar ∬ x dA al borde hace falta un campo de rotacional x: Q = x²/2, P = 0. Para ∬ y dA, P = −y²/2, Q = 0. Integrando a mano cada lado recto (polinomios de segundo grado en su parámetro) sale la fórmula clásica:

```python
def centroide(vertices):
    """Área y centroide de un polígono simple, por el teorema de Green aplicado lado a lado."""
    n = len(vertices)
    area = cx = cy = 0.0
    for k in range(n):
        (x1, y1), (x2, y2) = vertices[k], vertices[(k + 1) % n]
        cruce = x1 * y2 - x2 * y1
        area += cruce / 2
        cx += (x1 + x2) * cruce / 6
        cy += (y1 + y2) * cruce / 6
    return area, cx / area, cy / area


zona_L = [(0, 0), (40, 0), (40, 10), (15, 10), (15, 30), (0, 30)]          # en mm
area, cx, cy = centroide(zona_L)
print(area, round(cx, 4), round(cy, 4))  # => 700.0 14.6429 11.4286
print(round((400 * 20 + 300 * 7.5) / 700, 4), round((400 * 5 + 300 * 20) / 700, 4))  # => 14.6429 11.4286
```

La zona en L tiene 700 mm² y su centroide está en (14,64; 11,43) mm, lo mismo que sale partiéndola en dos rectángulos (40 × 10 con centro en (20, 5) y 15 × 20 con centro en (7,5; 20)) y haciendo la media ponderada. Cae dentro del cobre, pero a 0,36 mm del borde interior; en un anillo cae en el hueco: «el centro» de una zona no siempre es cobre.

Un contorno curvo, como el de un plano recortado alrededor de un agujero de montaje, se aproxima por muchos vértices. Con un disco de radio 10 mm aproximado por polígonos regulares, el área se acerca a π·100 mm² y se puede medir el error:

```python
def regular(lados, radio=10.0):
    return [(radio * math.cos(2 * math.pi * k / lados), radio * math.sin(2 * math.pi * k / lados)) for k in range(lados)]


areas = [centroide(regular(n))[0] for n in (8, 64, 512)]
print([round(a, 3) for a in areas])  # => [282.843, 313.655, 314.151]
print([f"{(math.pi * 100 - a) / (math.pi * 100):.1e}" for a in areas])  # => ['1.0e-01', '1.6e-03', '2.5e-05']
print(all(abs(c) < 1e-9 for c in centroide(regular(64))[1:]))  # => True
```

El error relativo baja unas 64 veces cada vez que los lados se multiplican por 8: es de orden 1/n², como el de la regla del trapecio (capítulo 13), y por la misma razón: cada lado es una cuerda que se queda por dentro del arco. El centroide sale en el centro, (0, 0).

## Resumen

- Un **campo vectorial** asigna un vector a cada punto; una **curva parametrizada** **r**(t), un punto a cada t, y **r**′(t) es tangente a ella.
- La **integral de línea** ∫_C **F**·d**r** = ∫ **F**(**r**(t))·**r**′(t) dt no depende de la parametrización y cambia de signo al invertir el sentido.
- Un campo es **conservativo** si el trabajo solo depende de los extremos; entonces es el gradiente de un **potencial** φ y ∫_C ∇φ·d**r** = φ(B) − φ(A).
- **Prueba local**: si ∂P/∂y ≠ ∂Q/∂x, no es conservativo; si coinciden y la región **no tiene agujeros**, sí. (−y, x)/(x² + y²) pasa la prueba y tiene circulación 2π alrededor del origen.
- **Rotacional** y **divergencia** son la circulación y el flujo hacia fuera por unidad de área: el giro y las fuentes en cada punto.
- **Green**: la circulación por el borde de una región plana es la integral del rotacional dentro; su forma de flujo, la de la divergencia. De ahí la **fórmula de la lazada** para el área de un polígono, con signo según su orientación.
- El **flujo** por una superficie parametrizada **r**(u, v) usa d**S** = (**r**_u × **r**_v)·du·dv.
- Los teoremas de la **divergencia** y de **Stokes** son Green en tres dimensiones, y todos los de la tabla son el teorema fundamental: lo de dentro es lo del borde.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Cuáles de estos campos son conservativos en todo el plano? a) (2x·y, x²); b) (y, −x); c) (y·cos(x·y), x·cos(x·y)). Para los que lo sean, encuentra un potencial y compruébalo con `potencial`.</summary>

Prueba de las cruzadas. a) ∂P/∂y = ∂Q/∂x = 2x, y el plano no tiene agujeros: conservativo. Integrando P en x sale x²·y + g(y); derivando en y, x² + g′(y) = Q = x², así que g es constante: φ = x²·y. b) ∂P/∂y = 1 y ∂Q/∂x = −1: no lo es; es el remolino en sentido horario. c) Las dos cruzadas valen cos(xy) − x·y·sin(xy): conservativo, con φ = sin(x·y) (por la regla de la cadena, su derivada en x es y·cos(xy)).

```python
a = lambda x, y: (2 * x * y, x * x)
c = lambda x, y: (y * math.cos(x * y), x * math.cos(x * y))
print(round(potencial(a, 1.5, -0.4), 6), round(1.5 ** 2 * -0.4, 6))  # => -0.9 -0.9
print(round(potencial(c, 1.5, -0.4), 6), round(math.sin(1.5 * -0.4), 6))  # => -0.564642 -0.564642
```

Por Green, la circulación de b alrededor del círculo de radio 1 es su rotacional, −1 − 1 = −2, por el área, π: −2π.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula a mano y con números el trabajo del campo F = (−y, x, z) a lo largo de una vuelta de la hélice r(t) = (cos t, sin t, t/(2π)), con t de 0 a 2π. ¿Qué parte del resultado no depende del camino?</summary>

**r**′(t) = (−sin t, cos t, 1/(2π)) y **F**(**r**(t)) = (−sin t, cos t, t/(2π)). El integrando es sin²t + cos²t + t/(4π²) = 1 + t/(4π²), y su integral entre 0 y 2π es 2π + (2π)²/(8π²) = 2π + 1/2.

```python
helice = lambda t: (math.cos(t), math.sin(t), t / (2 * math.pi))
Fh = lambda x, y, z: (-y, x, z)
print(round(trabajo_trocitos(Fh, helice, 0, 2 * math.pi), 4), round(2 * math.pi + 0.5, 4))  # => 6.7832 6.7832
```

El campo es la suma del remolino (−y, x, 0), que no es conservativo, y de (0, 0, z), el gradiente de z²/2. La segunda parte aporta 1/2 por cualquier camino que suba de z = 0 a z = 1; la primera, 2π por cada vuelta alrededor del eje z.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: un cable recto por el eje z lleva 10 A. Su campo magnético es B = (μ0·I/2π)·(−y, x, 0)/(x² + y²) (capítulo 12 de *Electromagnetismo y ondas*). Calcula la circulación de B, en el plano z = 0, alrededor de una circunferencia de 3 cm de radio descentrada, con centro en (1 cm, 0,5 cm), y alrededor de otra de 2 cm de radio con centro en (5 cm, 0). ¿Qué ley estás comprobando?</summary>

Es el campo **H** del agujero multiplicado por μ0·I/(2π): la circulación alrededor de cualquier camino que rodee el cable una vez es (μ0·I/2π)·2π = μ0·I, sea cual sea su forma, y cero si no lo rodea. El centro de la primera está a 1,1 cm del cable, menos que su radio: lo rodea, aunque no esté centrada. La segunda va de 3 a 7 cm en x: no lo rodea.

```python
MU0 = 1.25663706127e-6          # H/m, CODATA 2022
I = 10.0
B = lambda x, y: tuple(MU0 * I / (2 * math.pi) * c for c in H(x, y))
dentro, _ = contorno(B, circulo(0.01, 0.005, 0.03), 0, 2 * math.pi, n=8000)
fuera, _ = contorno(B, circulo(0.05, 0.0, 0.02), 0, 2 * math.pi, n=8000)
print(f"{dentro:.6e}", f"{MU0 * I:.6e}", abs(fuera) < 1e-6 * MU0 * I)  # => 1.256637e-05 1.256637e-05 True
```

Por fuera sale cero salvo un resto de una parte en cien millones del de dentro: el error de la suma por el punto medio con 8000 trocitos. Es la **ley de Ampère**: la circulación del campo magnético alrededor de un camino cerrado es μ0 por la corriente que lo atraviesa. Con Green: fuera del cable el rotacional de **B** es cero, así que el cuadrado que no lo rodea da cero; el que lo rodea encierra el «agujero», donde está todo el giro. En un cable real no hay agujero: dentro del cobre, el rotacional es μ0 por la densidad de corriente (capítulo 13 de *Electromagnetismo y ondas*), Green vale y da lo mismo.
</details>
