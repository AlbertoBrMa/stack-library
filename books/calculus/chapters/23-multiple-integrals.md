# Integrales múltiples

La integral de la parte III sumaba trocitos a lo largo de una recta: la carga como suma de corriente por tiempo, la energía como suma de potencia por tiempo. Muchas magnitudes se acumulan sobre una **superficie** o un **volumen**. La masa de un rotor es la suma de densidad por volumen de cada trocito; la temperatura media de la placa del capítulo 21 es la suma de temperatura por área dividida entre el área; la probabilidad de que un circuito cumpla sus especificaciones, cuando cada componente se desvía a su aire, es una suma sobre todas las combinaciones posibles de desviaciones, una integral con tantas variables como componentes.

Este capítulo extiende la integral a dos, tres y n variables. Verás que una integral doble es una suma de Riemann sobre una rejilla, que se calcula como dos integrales de una variable una dentro de otra (el **teorema de Fubini**, con sus hipótesis y un contraejemplo), cómo se integra sobre regiones que no son rectángulos, qué es el **jacobiano** y por qué en coordenadas polares aparece un factor r (y con él, por fin, el valor exacto de la integral de Gauss), y cómo se hacen las integrales triples en coordenadas cilíndricas y esféricas. Al final, el método de **Monte Carlo**: sortear puntos al azar, que parece una chapuza y es la única forma razonable de integrar en diez o cien dimensiones.

## Integrales dobles como sumas

En el capítulo 10, el área bajo una curva se aproximaba con rectángulos: partir [a, b] en trocitos de anchura Δx, multiplicar la altura f(x) en cada trocito por Δx y sumar. Con una función de dos variables sobre un rectángulo R = [a, b] × [c, d], la idea es la misma un piso más arriba: partir el rectángulo en celdas de área ΔA = Δx·Δy, tomar el valor de f en el centro de cada celda y sumar f·ΔA. Si f es positiva, cada término es el volumen de un prisma con la celda como base y f como altura, y la suma aproxima el **volumen bajo la superficie**.

![Treinta y dos prismas rectangulares dibujados en perspectiva sobre el rectángulo de x entre 0 y 2 y y entre 0 y 1, partido en ocho columnas en x y cuatro filas en y. Cada prisma tiene como base una celda y como altura el valor de x² + x·y en el centro de la celda, con la tapa en azul claro. Los prismas son bajos junto a x = 0 y crecen hacia x = 2, donde son más altos en la fila de y cercana a 1, porque la función crece con x y, más despacio, con y. Los ejes x, y y z salen del origen.](figures/23-riemann-prisms.svg "La suma de Riemann doble: un prisma por celda, con la altura de la función en su centro")

La **integral doble** es el límite de esas sumas cuando las celdas se hacen cada vez más pequeñas:

∫∫_R f(x, y) dA = lim Σ f(xᵢ, yⱼ)·Δx·Δy

Si f es continua en el rectángulo, el límite existe y no depende de cómo se elijan los puntos dentro de cada celda (como en el capítulo 10). Con números, para f(x, y) = x² + x·y en [0, 2] × [0, 1]:

```python
import math


def doble(f, ax, bx, ay, by, n):
    """Suma de Riemann con n × n celdas y el valor en el centro de cada una."""
    hx, hy = (bx - ax) / n, (by - ay) / n
    return sum(f(ax + (i + 0.5) * hx, ay + (j + 0.5) * hy) for i in range(n) for j in range(n)) * hx * hy


f = lambda x, y: x ** 2 + x * y
for n in (10, 20, 40, 80):
    aproximada = doble(f, 0, 2, 0, 1, n)
    print(n, round(aproximada, 6), f"{aproximada - 11 / 3:.2e}")
```

```text
10 3.66 -6.67e-03
20 3.665 -1.67e-03
40 3.66625 -4.17e-04
80 3.666563 -1.04e-04
```

La suma se acerca a 11/3 ≈ 3,6667 (de dónde sale, en la sección siguiente), y el error se divide entre cuatro cada vez que n se duplica: es del orden de h², como el del punto medio en una variable (capítulo 13). Pero fíjate en el coste: con n = 80 son 6400 evaluaciones. En una variable, 80 bastaban. Volverás a esto al final del capítulo.

Las propiedades son las del capítulo 10: la integral de una suma es la suma de las integrales, las constantes salen fuera, y si partes la región en dos trozos, la integral es la suma de las de cada trozo. Con f = 1, la integral doble es el **área** de la región; dividida entre el área, la integral de f es el **valor medio** de f, como en el capítulo 14.

## El teorema de Fubini

Sumar las 6400 celdas en cualquier orden da lo mismo. Puedes sumar primero cada columna (todas las celdas con el mismo x, recorriendo y) y luego sumar las columnas. La suma de una columna, dividida entre Δx, es una suma de Riemann en y: en el límite, la integral de f(x, y) respecto de y con x fija. Eso convierte una integral doble en dos integrales sencillas, una dentro de otra:

∫∫_R f dA = ∫ₐᵇ ( ∫_c^d f(x, y) dy ) dx = ∫_c^d ( ∫ₐᵇ f(x, y) dx ) dy

Es el **teorema de Fubini**. La integral de dentro se calcula con x fija, como una constante: es lo mismo que una derivada parcial, pero al revés. Para f = x² + x·y:

- Por dentro, en y: ∫₀¹ (x² + x·y) dy = x²·y + x·y²/2, evaluado entre 0 y 1, = x² + x/2.
- Por fuera, en x: ∫₀² (x² + x/2) dx = x³/3 + x²/4, entre 0 y 2, = 8/3 + 1 = 11/3.

Y en el otro orden: ∫₀² (x² + x·y) dx = 8/3 + 2y, y ∫₀¹ (8/3 + 2y) dy = 8/3 + 1 = 11/3. El mismo resultado, como promete el teorema. Cada integral de dentro es el **área de un corte** de la región bajo la superficie, y la de fuera suma esas áreas: es la idea del volumen por rebanadas del capítulo 14.

Cuando f es un producto de una función de x por otra de y, y la región es un rectángulo, la integral doble es el producto de dos integrales simples, porque g(x) sale de la integral en y como una constante. La placa del capítulo 21 tiene esa forma: e^(−(x² + 2y²)/4) = e^(−x²/4)·e^(−y²/2). Su temperatura media en el rectángulo [−3, 3] × [−2, 2] es

T_media = 25 + (40/área)·(∫₋₃³ e^(−x²/4) dx)·(∫₋₂² e^(−y²/2) dy)

y cada factor es una función error (capítulo 15): ∫₋ₐᵃ e^(−x²/(2s²)) dx = s·√(2π)·erf(a/(s·√2)).

```python
temperatura = lambda x, y: 25 + 40 * math.exp(-(x ** 2 + 2 * y ** 2) / 4)
area = 6 * 4
factor_x = math.sqrt(2) * math.sqrt(2 * math.pi) * math.erf(3 / 2)       # s = √2
factor_y = math.sqrt(2 * math.pi) * math.erf(2 / math.sqrt(2))           # s = 1
exacta = 25 + 40 * factor_x * factor_y / area
print(round(exacta, 3), round(doble(temperatura, -3, 3, -2, 2, 200) / area, 3))  # => 38.657 38.657
```

La placa está de media a 38,7 °C, aunque el centro llegue a 65 °C.

### Cuándo falla

Fubini necesita una hipótesis. Basta con que f sea continua en el rectángulo; en general, basta con que la integral de |f| sea finita. Sin ella, los dos órdenes pueden dar resultados distintos. El ejemplo clásico es f(x, y) = (x² − y²)/(x² + y²)² en [0, 1] × [0, 1]. Con x fija, una primitiva en y es y/(x² + y²) (derívala para comprobarlo), así que la integral de dentro vale 1/(1 + x²), y la de fuera, ∫₀¹ dx/(1 + x²) = arctan 1 = π/4. Pero f cambia de signo al cambiar x por y, así que en el otro orden sale −π/4.

```python
f = lambda x, y: (x ** 2 - y ** 2) / (x ** 2 + y ** 2) ** 2


def simple(g, a, b, n=20_000):
    h = (b - a) / n
    return sum(g(a + (k + 0.5) * h) for k in range(n)) * h


x = 0.5
print(round(simple(lambda y: f(x, y), 0, 1), 6), round(1 / (1 + x ** 2), 6))  # => 0.8 0.8
print(round(math.atan(1), 6), round(-math.atan(1), 6))  # => 0.785398 -0.785398
```

El problema está en el origen: allí f se dispara como 1/r², con signos distintos en direcciones distintas, y la suma de los valores absolutos no converge (en coordenadas polares, que verás enseguida, sería la integral de (1/r²)·r = 1/r, que diverge como el logaritmo del capítulo 15). La integral doble no existe, y cada orden de integración «cancela» los infinitos de una forma distinta. Es el mismo fenómeno que reordenar una serie condicionalmente convergente (capítulo 17).

## Regiones que no son rectángulos

Para integrar sobre un círculo, un triángulo o la silueta de una pieza, Fubini sigue valiendo, pero los límites de la integral de dentro dependen de la variable de fuera. Toma el triángulo con vértices (0, 0), (1, 0) y (0, 1). Para cada x entre 0 y 1, y va de 0 hasta la hipotenusa, y = 1 − x:

∫∫_triángulo f dA = ∫₀¹ ( ∫₀^(1−x) f(x, y) dy ) dx

Con f = 1 sale el área: ∫₀¹ (1 − x) dx = 1/2. Con f = x, el **momento** respecto del eje y: ∫₀¹ x·(1 − x) dx = 1/2 − 1/3 = 1/6. El **centro de masas** de una placa homogénea con esa forma está en x̄ = momento/área = (1/6)/(1/2) = 1/3, y por simetría ȳ = 1/3: el centro del triángulo está a un tercio de cada cateto. En el capítulo 14 lo hacías con rebanadas; la integral doble es lo mismo con la rebanada escrita como integral.

Otra forma, más bruta, de integrar sobre una región D cualquiera es meterla en un rectángulo y multiplicar f por la **función indicadora** de D (1 dentro, 0 fuera). Funciona con cualquier forma, pero converge peor: las celdas que cortan el borde cuentan entera o no cuentan, y el error pasa a ser del orden de h, no de h².

```python
def centro_x(n):
    """Centro de masas en x del triángulo, con la indicadora sobre el cuadrado [0, 1]²."""
    dentro = lambda x, y: 1.0 if x + y <= 1 else 0.0
    area = doble(dentro, 0, 1, 0, 1, n)
    momento = doble(lambda x, y: x * dentro(x, y), 0, 1, 0, 1, n)
    return area, momento / area


for n in (10, 100, 1000):
    area, cx = centro_x(n)
    print(n, round(area, 6), round(cx, 6))
```

```text
10 0.55 0.35
100 0.505 0.335
1000 0.5005 0.3335
```

Con un millón de celdas, el área sale 0,5005, con un error de 5·10⁻⁴ que solo se divide entre 10 cuando n se multiplica por 10. Cuando la región tiene una forma con fórmula, mejor poner los límites bien; y cuando la forma es redonda, mejor cambiar de coordenadas.

## El cambio de variable y el jacobiano

En una variable, el cambio de variable (capítulo 12) dice que si x = g(u), entonces dx = g′(u)·du: un trocito du del eje u se convierte en un trocito de longitud |g′(u)|·du del eje x. La derivada es el **factor de escala** de las longitudes. Con dos variables, el cambio es un par de funciones, x = x(u, v), y = y(u, v), que llevan cada punto del plano u–v a uno del plano x–y. Una celda rectangular de lados du y dv se convierte en una figura curvada que, si es pequeña, es casi un paralelogramo. Hace falta saber su área.

Empieza por un cambio **lineal**: x = a·u + b·v, y = c·u + d·v. El cuadrado unidad del plano u–v se convierte en el paralelogramo de lados (a, c) y (b, d), cuya área es |a·d − b·c| (es el **determinante**: puedes comprobarlo restando al rectángulo que lo envuelve los triángulos y rectángulos de las esquinas). Todas las áreas se multiplican por ese factor. Si el cambio no es lineal, de cerca lo parece (es la aproximación lineal del capítulo 21), y los coeficientes son las derivadas parciales: a = ∂x/∂u, b = ∂x/∂v, c = ∂y/∂u, d = ∂y/∂v. El factor de escala de las áreas en cada punto es el **jacobiano**:

J = |∂x/∂u·∂y/∂v − ∂x/∂v·∂y/∂u|,     y     ∫∫ f dx dy = ∫∫ f(x(u, v), y(u, v))·J du dv

### Coordenadas polares

El cambio más útil es a coordenadas polares (capítulo 19 para los complejos; capítulo 2 de *Electromagnetismo y ondas* para los campos): x = r·cos θ, y = r·sin θ. Las derivadas son ∂x/∂r = cos θ, ∂x/∂θ = −r·sin θ, ∂y/∂r = sin θ, ∂y/∂θ = r·cos θ, y el jacobiano:

J = cos θ·r·cos θ − (−r·sin θ)·sin θ = r·(cos² θ + sin² θ) = r

Así que dA = r·dr·dθ. La figura enseña de dónde sale sin derivadas: la celda entre r y r + Δr y entre θ y θ + Δθ es casi un rectángulo de lados Δr (en la dirección radial) y r·Δθ (un arco de radio r). Las celdas lejos del centro son más grandes, aunque Δr y Δθ sean los mismos.

![Rejilla polar: circunferencias concéntricas grises de radios 1, 2, 3 y 4 y rayos grises desde el centro cada 15 grados, en el primer cuadrante. Una celda está rellena de azul claro: la comprendida entre los radios 3 y 3,5 y entre los ángulos 30 y 45 grados. Junto a su lado radial, recto, va el rótulo Δr; junto a su lado curvo exterior, un arco, el rótulo r·Δθ. Un arco pequeño cerca del centro marca el ángulo Δθ entre los dos rayos que la limitan. Otra celda con los mismos Δr y Δθ, pero entre los radios 1 y 1,5, está rellena de amarillo claro y es visiblemente más pequeña.](figures/23-polar-cell.svg "Una celda polar mide casi Δr por r·Δθ: por eso dA = r·dr·dθ")

Con números: el área exacta de la celda es la diferencia de dos sectores circulares, (r₂² − r₁²)·Δθ/2, y r·Δr·Δθ la aproxima tanto mejor cuanto más pequeña es (con r en el centro de la celda, la coincidencia es exacta, porque (r₂² − r₁²)/2 = r_medio·Δr):

```python
r1, dr, dtheta = 3.0, 0.5, math.radians(15)
exacta = ((r1 + dr) ** 2 - r1 ** 2) * dtheta / 2
print(round(exacta, 6), round(r1 * dr * dtheta, 6), round((r1 + dr / 2) * dr * dtheta, 6))  # => 0.425424 0.392699 0.425424
```

### La integral de Gauss, por fin

El capítulo 15 contó la idea de Poisson para demostrar que ∫ e^(−x²) dx = √π sobre toda la recta, aunque e^(−x²) no tenga primitiva elemental, y dejó los detalles para aquí. Ya tienes las dos piezas que faltaban. Primero, Fubini al revés: el producto de dos integrales, una en x y otra en y, es la integral doble del producto, así que G² = ∫∫ e^(−(x² + y²)) dx dy, con G la integral buscada. Segundo, el jacobiano: en polares, dA = r·dr·dθ, y

G² = ∫₀^(2π) ∫₀^∞ e^(−r²)·r dr dθ = 2π·[−e^(−r²)/2]₀^∞ = π

El factor r es lo que hace que exista primitiva. (Con rigor, Fubini se aplica sobre todo el plano porque el integrando es positivo y la integral es finita: es la versión de la hipótesis «la integral de |f| es finita».) Con números, las dos integrales dobles, la cartesiana sobre un cuadrado grande (fuera de él, e^(−36) ya es despreciable) y la polar, dan π:

```python
gauss = lambda x, y: math.exp(-(x ** 2 + y ** 2))
cartesiana = doble(gauss, -6, 6, -6, 6, 200)
polar = doble(lambda r, theta: math.exp(-r ** 2) * r, 0, 6, 0, 2 * math.pi, 200)
print(round(cartesiana, 10), round(polar, 6), round(math.pi, 10))  # => 3.1415926536 3.141828 3.1415926536
```

La cartesiana acierta los diez decimales: cuando la función y todas sus derivadas son prácticamente cero en los bordes, como aquí, el punto medio converge muchísimo más deprisa que h². La polar, con la misma rejilla, da tres: en r = 0 la derivada de e^(−r²)·r vale 1, no cero, y el error vuelve a ser el normal, de orden h². Las dos dan π.

## Integrales triples

Con tres variables, las celdas son cubitos de volumen ΔV = Δx·Δy·Δz, y la integral triple es el límite de Σ f·ΔV. Con f = 1 da el volumen; con f = densidad, la masa; con f = densidad por distancia al eje al cuadrado, el **momento de inercia**. Fubini sigue valiendo: tres integrales simples, una dentro de otra.

Las coordenadas que mejor se adaptan a cilindros y esferas son las del capítulo 2 de *Electromagnetismo y ondas*, que las explica con figuras y elementos de volumen:

- **Cilíndricas** (ρ, φ, z): las polares en el plano xy y la altura z. Jacobiano ρ: dV = ρ·dρ·dφ·dz.
- **Esféricas** (r, θ, φ): la distancia al origen r, el ángulo θ con el eje z (de 0 a π) y el ángulo φ alrededor del eje z. Jacobiano r²·sin θ: dV = r²·sin θ·dr·dθ·dφ. La celda es casi un ladrillo de aristas dr, r·dθ y r·sin θ·dφ (el radio del paralelo a la altura θ es r·sin θ).

Con esféricas, el volumen de una esfera de radio a es ∫₀^(2π) ∫₀^π ∫₀^a r²·sin θ dr dθ dφ = (a³/3)·2·2π = (4/3)·π·a³. Por Fubini, cada factor sale por separado: a³/3 de r, 2 de sin θ (su integral de 0 a π) y 2π de φ.

### El momento de inercia de un rotor

El rotor de un motor pequeño es un cilindro macizo de acero: radio R = 2 cm, longitud L = 5 cm, densidad 7850 kg/m³. Su momento de inercia respecto del eje, la J de la ecuación mecánica de los motores (capítulo 9 de *Electrónica de potencia*), es la suma de cada trocito de masa por su distancia al eje al cuadrado: J = ∫∫∫ densidad·ρ² dV. En cilíndricas, con dV = ρ·dρ·dφ·dz, el integrando no depende de φ ni de z:

J = densidad·∫₀^L ∫₀^(2π) ∫₀^R ρ³ dρ dφ dz = densidad·(R⁴/4)·2π·L = (1/2)·m·R²

porque la masa es m = densidad·π·R²·L. Con números, la suma triple en cilíndricas y en cartesianas (con la indicadora del círculo):

```python
DENSIDAD, R_ROTOR, L_ROTOR = 7850.0, 0.02, 0.05
masa = DENSIDAD * math.pi * R_ROTOR ** 2 * L_ROTOR
J_formula = masa * R_ROTOR ** 2 / 2


def triple(f, limites, n):
    (ax, bx), (ay, by), (az, bz) = limites
    hx, hy, hz = (bx - ax) / n, (by - ay) / n, (bz - az) / n
    centros = lambda a, h: [a + (k + 0.5) * h for k in range(n)]
    return sum(f(x, y, z) for x in centros(ax, hx) for y in centros(ay, hy) for z in centros(az, hz)) * hx * hy * hz


cilindricas = triple(lambda rho, phi, z: DENSIDAD * rho ** 2 * rho,
                     ((0, R_ROTOR), (0, 2 * math.pi), (0, L_ROTOR)), 40)
dentro = lambda x, y: x * x + y * y <= R_ROTOR ** 2
cartesianas = triple(lambda x, y, z: DENSIDAD * (x * x + y * y) if dentro(x, y) else 0.0,
                     ((-R_ROTOR, R_ROTOR), (-R_ROTOR, R_ROTOR), (0, L_ROTOR)), 40)
print(round(masa, 4), f"{J_formula:.4e}", f"{cilindricas:.4e}", f"{cartesianas:.4e}")  # => 0.4932 9.8646e-05 9.8615e-05 9.9799e-05
```

Medio kilo de acero con J ≈ 9,86·10⁻⁵ kg·m². Las dos sumas tienen 64 000 celdas; la cilíndrica se aparta de la fórmula un 0,03 % y la cartesiana, un 1,2 %, por los cubitos que cortan el borde del cilindro (que, además, es donde más pesa ρ²). Las coordenadas adaptadas a la forma hacen el borde exacto.

## Monte Carlo: integrar sorteando

Todos los métodos anteriores usan una rejilla, y una rejilla tiene un problema grave: con n puntos por eje en d dimensiones hacen falta **nᵈ** puntos. En dos dimensiones, 100 por eje son 10⁴; en diez dimensiones, 10²⁰, que ningún ordenador puede evaluar. Y las integrales en muchas dimensiones aparecen en cuanto hay muchas variables inciertas: el rendimiento de una producción con diez componentes con tolerancia, el valor esperado de una cartera, la luz que llega a un píxel en un trazador de rayos, o los cálculos de la física estadística.

El método de **Monte Carlo** cambia la rejilla por puntos al azar. La integral de f sobre una región D de volumen V es V por el **valor medio** de f en D. Si sorteas N puntos uniformes en D, la media de f en esos puntos es una estimación de ese valor medio:

∫_D f dV ≈ V·(1/N)·Σ f(**x**ᵢ)

El ejemplo clásico estima π: sortea puntos en el cuadrado [0, 1]², cuenta qué fracción cae dentro del cuarto de círculo x² + y² ≤ 1 (cuya área es π/4) y multiplica por 4. Es la integral de la indicadora del círculo.

![Cuadrado de lado 1 con un cuarto de circunferencia de radio 1 centrado en la esquina de abajo a la izquierda. Dentro hay mil puntos sorteados al azar, repartidos de manera uniforme: los que caen dentro del cuarto de círculo están en azul y los que caen fuera, en la esquina de arriba a la derecha, en amarillo. Un rótulo encima dice que han caído dentro 796 de los 1000 y que la estimación de π, cuatro veces esa fracción, es 3,184.](figures/23-monte-carlo.svg "Mil puntos al azar: la fracción que cae dentro del cuarto de círculo estima π/4")

```python
import random
import statistics

azar = random.Random(23)
for n in (100, 10_000, 1_000_000):
    dentro_circulo = sum(1 for _ in range(n) if azar.random() ** 2 + azar.random() ** 2 <= 1)
    print(n, 4 * dentro_circulo / n)
```

```text
100 3.28
10000 3.1328
1000000 3.140628
```

Converge, pero despacio: con un millón de puntos, el error todavía es de una milésima. La razón la explicará *Probabilidad y procesos aleatorios*, y es el mismo resultado que daba la suma cuadrática del capítulo 21: la media de N valores aleatorios independientes con desviación típica σ tiene una desviación típica σ/√N. El error de Monte Carlo baja como **1/√N**: para ganar un decimal hay que multiplicar los puntos por cien. Es muy lento comparado con el h² de la rejilla en dos dimensiones. Pero tiene dos virtudes enormes:

- **No depende de la dimensión.** El 1/√N sale del sorteo, no de la geometría. En cambio, una rejilla con N puntos en d dimensiones tiene n = N^(1/d) por eje, y el error del punto medio, del orden de h² = 1/n², es del orden de **N^(−2/d)**. En d = 2 es 1/N, mucho mejor que 1/√N; en d = 4 empatan; en d > 4 gana Monte Carlo, y cuanto más grande es d, más.
- **Da su propio error.** La desviación típica de los valores sorteados, dividida entre √N, estima cuánto se equivoca la media. Una rejilla no avisa.

Compruébalo con una función suave en el cubo [0, 1]ᵈ, f = e^(−(x₁² + … + x_d²)), cuya integral exacta es (∫₀¹ e^(−x²) dx)ᵈ = ((√π/2)·erf 1)ᵈ. Primero en dos dimensiones y luego en diez, con la rejilla y con Monte Carlo:

```python
import itertools

f = lambda p: math.exp(-sum(c * c for c in p))
exacta = lambda d: (math.sqrt(math.pi) / 2 * math.erf(1)) ** d


def rejilla(d, n):
    centros = [(k + 0.5) / n for k in range(n)]
    return sum(f(p) for p in itertools.product(centros, repeat=d)) / n ** d


def monte_carlo(d, n, azar):
    valores = [f([azar.random() for _ in range(d)]) for _ in range(n)]
    return statistics.fmean(valores), statistics.stdev(valores) / math.sqrt(n)


azar = random.Random(23)
for d, n_eje in ((2, 128), (10, 4)):
    puntos = n_eje ** d
    error_rejilla = abs(rejilla(d, n_eje) / exacta(d) - 1)
    media, error_estimado = monte_carlo(d, 100_000, azar)
    error_mc = abs(media / exacta(d) - 1)
    print(d, puntos, f"{error_rejilla:.1e}", f"{error_mc:.1e}", f"{error_estimado / exacta(d):.1e}")
```

```text
2 16384 5.0e-06 1.0e-03 1.2e-03
10 1048576 2.6e-02 2.7e-03 3.2e-03
```

En dos dimensiones, 16 384 puntos de rejilla dan un error relativo de 5·10⁻⁶, y 100 000 puntos al azar, de 10⁻³: la rejilla gana por goleada. En diez dimensiones, la rejilla más fina que cabe en un segundo (4 puntos por eje, más de un millón de puntos) se equivoca un 2,6 %, y Monte Carlo con diez veces menos puntos, un 0,27 %, con una estimación de su propio error (0,32 %) del tamaño correcto. Con 4 puntos por eje, la rejilla ni siquiera ve la forma de la función.

Hay mejoras que no cambian la idea: sortear con más cuidado donde f es grande (*muestreo por importancia*), o usar secuencias de puntos «más uniformes que el azar» (cuasi Monte Carlo), que en dimensiones moderadas consiguen errores cercanos a 1/N (salvo factores logarítmicos). Las verás en libros de métodos numéricos; lo esencial es que en muchas dimensiones la rejilla deja de ser una opción.

## Con el ordenador: el rendimiento de una producción

El retardo RC del capítulo 21, t = R·C·ln(Vs/(Vs − Vu)), tiene que quedar dentro de ±15 % de su valor nominal, ln 2 ≈ 0,693 s. Cada placa que se fabrica lleva una R, un C, una alimentación y un umbral distintos, cada uno uniforme dentro de su tolerancia (R ±1 %, C ±20 %, Vs ±5 %, Vu ±2 %). ¿Qué fracción de las placas cumplirá? Es el **rendimiento** (*yield*) de la producción, y es una integral: el volumen de la región de las cuatro variables donde se cumple la especificación, dividido entre el volumen de la caja de tolerancias. Una integral de la indicadora en cuatro dimensiones.

Empieza por el caso de dos variables, con Vs y Vu exactos: hay que calcular qué fracción del rectángulo de desviaciones relativas (r, c) ∈ [−0,01; 0,01] × [−0,2; 0,2] cumple 0,85 ≤ (1 + r)·(1 + c) ≤ 1,15. Por Fubini, con r fija, c tiene que estar entre 0,85/(1 + r) − 1 y 1,15/(1 + r) − 1, un intervalo de longitud 0,3/(1 + r) que cabe entero dentro de [−0,2; 0,2] (sus extremos, con r = ±0,01, no pasan de ±0,162). Así que

rendimiento = (1/(0,02·0,4))·∫_(−0,01)^(0,01) 0,3/(1 + r) dr = (0,3/0,008)·ln(1,01/0,99)

```python
exacto_2d = 0.3 / 0.008 * math.log(1.01 / 0.99)
indicadora = lambda r, c: 1.0 if 0.85 <= (1 + r) * (1 + c) <= 1.15 else 0.0
por_rejilla = doble(indicadora, -0.01, 0.01, -0.2, 0.2, 400) / (0.02 * 0.4)
azar = random.Random(23)
sorteo = [indicadora(azar.uniform(-0.01, 0.01), azar.uniform(-0.2, 0.2)) for _ in range(100_000)]
print(round(exacto_2d, 5), round(por_rejilla, 5), round(statistics.fmean(sorteo), 5))  # => 0.75003 0.75004 0.74885
```

Un 75 % de las placas cumple: con un condensador del ±20 %, una de cada cuatro sale fuera de ±15 %. La rejilla de 160 000 celdas acierta casi todo (le falta lo que se come en el borde) y el sorteo de 100 000 puntos se queda a una milésima, dentro de lo que predice su error (√(0,75·0,25/100 000) ≈ 0,0014).

Ahora las cuatro variables. Sin fórmula, Monte Carlo con su barra de error, y una rejilla en cuatro dimensiones como contraste:

```python
def cumple(desviaciones):
    r, c, vs, vu = (1 + d for d in desviaciones)
    t = 10e3 * r * 100e-6 * c * math.log(5 * vs / (5 * vs - 2.5 * vu))
    return 1.0 if abs(t / math.log(2) - 1) <= 0.15 else 0.0


tolerancias = (0.01, 0.20, 0.05, 0.02)
azar = random.Random(23)
muestras = [cumple([azar.uniform(-a, a) for a in tolerancias]) for _ in range(200_000)]
p = statistics.fmean(muestras)
error = math.sqrt(p * (1 - p) / len(muestras))
print(round(p, 4), round(error, 4))  # => 0.7333 0.001

n = 24
centros = lambda a: [a * (2 * (k + 0.5) / n - 1) for k in range(n)]
rejilla_4d = statistics.fmean(cumple(d) for d in itertools.product(*(centros(a) for a in tolerancias)))
print(n ** 4, round(rejilla_4d, 4))  # => 331776 0.7358
```

Con la alimentación y el umbral sueltos, el rendimiento baja al 73 %. La rejilla de 24 puntos por eje (331 776 evaluaciones) y el sorteo de 200 000 difieren en 2,5 milésimas, algo más de dos veces el error típico del sorteo: no es raro (pasa en uno de cada veinte sorteos, más o menos), y la rejilla tiene además su error de borde. Con más puntos, los dos métodos se acercan a 0,735 (un sorteo de dos millones da 0,7354, y la rejilla de 48 puntos por eje, 0,7355). Con cuatro variables las dos sirven; si el modelo tuviera veinte componentes, solo quedaría Monte Carlo, que costaría lo mismo. Y el arreglo del capítulo 21 (sacar el umbral de la alimentación con un divisor) se puede evaluar igual: basta cambiar la función `cumple`, y es la forma en que se analiza de verdad el rendimiento de un diseño antes de fabricarlo.

## Resumen

- La **integral doble** es el límite de las sumas de Riemann Σ f·ΔA sobre una rejilla de celdas; con f positiva es el volumen bajo la superficie, con f = 1 el área, y dividida entre el área, el valor medio. Las triples, igual con ΔV.
- **Fubini**: una integral múltiple se calcula como integrales simples una dentro de otra, en cualquier orden, si f es continua o, en general, si la integral de |f| es finita. Sin esa hipótesis, (x² − y²)/(x² + y²)² da π/4 en un orden y −π/4 en el otro. Si f es un producto y la región un rectángulo, la integral es el producto de integrales simples.
- En regiones generales, los límites de dentro dependen de la variable de fuera. La función indicadora funciona con cualquier forma, pero con error del orden de h.
- En un **cambio de variable**, las áreas se multiplican por el **jacobiano**, |∂x/∂u·∂y/∂v − ∂x/∂v·∂y/∂u|. En **polares**, dA = r·dr·dθ; en **cilíndricas**, dV = ρ·dρ·dφ·dz; en **esféricas**, dV = r²·sin θ·dr·dθ·dφ. El factor r permite calcular la **integral de Gauss**: √π.
- Una rejilla en d dimensiones necesita nᵈ puntos y su error va como N^(−2/d). **Monte Carlo** estima la integral con la media en puntos al azar; su error va como 1/√N en cualquier dimensión y se estima con los propios datos. Gana a partir de unas cuatro dimensiones.
- El **rendimiento** de una producción es una integral de la indicadora sobre la caja de tolerancias, y Monte Carlo es la forma natural de calcularlo.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Calcula ∫∫ x·y dA sobre la región entre la parábola y = x² y la recta y = x, con los dos órdenes de integración.</summary>

Las curvas se cortan en x = 0 y x = 1, y entre ellas la recta va por encima (x ≥ x² en [0, 1]).

- Primero y: para cada x, y va de x² a x. ∫ x·y dy = x·y²/2, entre x² y x: x·(x² − x⁴)/2 = (x³ − x⁵)/2. Luego ∫₀¹ (x³ − x⁵)/2 dx = (1/4 − 1/6)/2 = 1/24.
- Primero x: para cada y entre 0 y 1, x va de y (la recta, x = y) a √y (la parábola, x = √y). ∫ x·y dx = y·x²/2, entre y y √y: y·(y − y²)/2 = (y² − y³)/2. Luego ∫₀¹ (y² − y³)/2 dy = (1/3 − 1/4)/2 = 1/24.

```python
region = lambda x, y: x * y if x ** 2 <= y <= x else 0.0
print(round(1 / 24, 5), round(doble(region, 0, 1, 0, 1, 1000), 5))  # => 0.04167 0.04183
```

La suma con la indicadora se queda a 1,6·10⁻⁴, el error de borde de siempre. Lo difícil no es integrar sino poner los límites: dibuja la región y una línea vertical (o horizontal) que la atraviese, y mira dónde entra y dónde sale.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula con coordenadas polares la integral de f(x, y) = 1/(1 + x² + y²) sobre el círculo de radio 2, y compruébala con una suma de Riemann cartesiana.</summary>

En polares, 1 + x² + y² = 1 + r² y dA = r·dr·dθ:

∫₀^(2π) ∫₀² r/(1 + r²) dr dθ = 2π·[ln(1 + r²)/2]₀² = π·ln 5 ≈ 5,0562

El factor r vuelve a hacer el trabajo: r/(1 + r²) es la derivada de ln(1 + r²)/2 (el cambio u = 1 + r² del capítulo 12).

```python
disco = lambda x, y: 1 / (1 + x * x + y * y) if x * x + y * y <= 4 else 0.0
print(round(math.pi * math.log(5), 4), round(doble(disco, -2, 2, -2, 2, 800), 4))  # => 5.0562 5.0562
```

La suma cartesiana, con 640 000 celdas y la indicadora del círculo, coincide en cuatro decimales (aquí el integrando es pequeño en el borde, y el error de borde pesa poco), pero ha necesitado 640 000 evaluaciones. En polares, el círculo es un rectángulo, 0 ≤ r ≤ 2 y 0 ≤ θ ≤ 2π, y la integral sale exacta.
</details>

<details class="ej" markdown="1">
<summary>3. Muchos motores llevan el rotor hueco para reducir su inercia: un cilindro de radio exterior R₂ con un agujero de radio R₁. Demuestra que J = (1/2)·m·(R₁² + R₂²) y calcula cuánto baja la inercia del rotor del capítulo si se le quita un agujero de 1,2 cm de radio, frente a cuánto baja su masa.</summary>

En cilíndricas, la única diferencia con el macizo es el límite de dentro, que empieza en R₁:

J = densidad·2π·L·∫_(R₁)^(R₂) ρ³ dρ = densidad·2π·L·(R₂⁴ − R₁⁴)/4

Como R₂⁴ − R₁⁴ = (R₂² − R₁²)·(R₂² + R₁²) y la masa es m = densidad·π·(R₂² − R₁²)·L, queda J = (1/2)·m·(R₁² + R₂²).

```python
r_agujero = 0.012
masa_hueco = DENSIDAD * math.pi * (R_ROTOR ** 2 - r_agujero ** 2) * L_ROTOR
J_hueco = masa_hueco * (R_ROTOR ** 2 + r_agujero ** 2) / 2
print(round(1 - masa_hueco / masa, 3), round(1 - J_hueco / J_formula, 3))  # => 0.36 0.13
```

El agujero quita un 36 % de la masa pero solo un 13 % de la inercia: la masa que se quita está cerca del eje, donde el factor ρ² pesa poco. Para reducir la inercia de verdad hay que quitar masa de fuera, es decir, hacer el rotor más estrecho y más largo (con el mismo volumen, J va como R²), que es lo que hacen los servomotores de baja inercia.
</details>
