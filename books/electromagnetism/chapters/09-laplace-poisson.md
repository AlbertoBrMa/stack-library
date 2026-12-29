# Las ecuaciones de Laplace y Poisson

Hasta aquí, cada campo se ha calculado con un truco que solo vale en casos con simetría: la ley de Gauss con una superficie elegida a medida (capítulo 6), o la suma de los campos de todas las cargas cuando sabes dónde están (capítulo 5). Pero en los problemas de verdad casi nunca sabes dónde está la carga. En una pista sobre un plano de masa, lo que fijas es la **tensión** de la pista y la del plano; la carga se reparte sola por sus superficies, de la forma que haga falta para que cada conductor quede a su tensión. Esa carga es la incógnita, y con ella la capacidad, la impedancia y el campo máximo.

Este capítulo junta la ley de Gauss y el potencial en una sola ecuación, la de **Poisson** (y su caso sin carga, la de **Laplace**), y enseña tres formas de resolverla: integrándola cuando el problema es de una dimensión, **adivinando** la solución con el método de las imágenes (y sabiendo que, si cumple las condiciones, es la única), y **relajando** una rejilla de números hasta que cumple la ecuación en cada punto. Al terminar entenderás por qué el potencial de una región sin carga no tiene máximos ni mínimos, de dónde sale la corriente de retorno que se ensancha bajo una pista en el capítulo 9 de *Diseño de placas*, y cómo funcionan por dentro los resolvedores de campo que usan las calculadoras de impedancia. El capítulo 10 convierte la última técnica en una calculadora de capacidades completa.

## De Gauss y el potencial a una sola ecuación

La ley de Gauss en forma diferencial (capítulo 6) dice cuánto «brota» el campo en cada punto: ∇·**E** = ρ/ε0, con ρ la densidad de carga en C/m³. Y como el campo electrostático deriva de un potencial (capítulo 7), **E** = −∇V. Sustituye la segunda en la primera:

∇·(−∇V) = ρ/ε0  →  **∇²V = −ρ/ε0**

Es la **ecuación de Poisson**. El símbolo ∇² es el **laplaciano** del capítulo 3: la divergencia del gradiente, que en cartesianas es la suma de las segundas derivadas, ∂²V/∂x² + ∂²V/∂y² + ∂²V/∂z². Donde no hay carga, ρ = 0 y queda la **ecuación de Laplace**, ∇²V = 0, que es la que cumple el potencial en el aire entre los conductores de casi cualquier circuito.

En lugar de tres incógnitas por punto (las componentes de **E**) hay una sola, V. Qué es ley y qué es modelo en esta cuenta:

- En el vacío, ∇²V = −ρ/ε0 es exacta mientras los campos no cambien con el tiempo. Cuando cambian, **E** deja de ser −∇V (aparece la inducción, capítulo 16) y la ecuación de Poisson solo vale como aproximación **cuasiestática**: muy buena si el problema es mucho más pequeño que la longitud de onda (capítulo 1).
- Dentro de un dieléctrico, la ley de Gauss se escribe con **D** y la carga libre (capítulo 8). Si el material es **lineal**, **D** = ε**E**, y queda ∇·(ε∇V) = −ρ_libre. Con ε uniforme, ε sale fuera: ∇²V = −ρ_libre/ε. Lo de «lineal» y «uniforme» es el modelo, no la ley; el capítulo 10 resuelve el caso en que ε cambia de una región a otra, como en una placa con aire encima.

La palabra «Laplace» ya salió en *Señales y control* (capítulo 7), con la transformada. Es el mismo Pierre-Simon Laplace, pero otra cosa: allí una herramienta para resolver ecuaciones en el tiempo; aquí una ecuación en el espacio.

## Poisson en una dimensión: la zona de agotamiento

Cuando el problema solo depende de una coordenada, la ecuación de Poisson se resuelve integrando dos veces: d²V/dx² = −ρ/ε. La primera integral da el campo (dE/dx = ρ/ε, la ley de Gauss en una dimensión) y la segunda, el potencial (dV/dx = −E). Lo has visto sin nombrarlo en la unión PN del capítulo 2 de *Electrónica analógica*: a un lado de la unión quedan iones negativos fijos, de densidad −q·N_A, y al otro positivos, q·N_D, y la tensión de contacto V_bi cae entera en esa franja. ¿Cuánto mide la franja y qué campo hay dentro?

Con la aproximación de agotamiento (la carga es uniforme dentro de la franja y nula fuera, que es el modelo de libro de texto), integrar dos veces la carga da una caída igual a V_bi para una anchura W = √(2ε·V_bi·(N_A + N_D)/(q·N_A·N_D)). Compruébalo sumando trocitos, como en el capítulo 2 de este libro: el campo se acumula con la carga de cada tramo, y la tensión con el campo.

```python
import math

EPS0 = 8.8541878188e-12
E_CHARGE = 1.602176634e-19
EPS_SI = 11.7 * EPS0        # silicio
NA, ND = 1e24, 1e22         # m^-3: los 1e18 y 1e16 cm^-3 de Analógica
VBI = 0.83                  # V, la tensión de contacto que sale allí

w = math.sqrt(2 * EPS_SI * VBI * (NA + ND) / (E_CHARGE * NA * ND))
xn = w * NA / (NA + ND)     # la franja se mete sobre todo en el lado menos dopado
xp = w - xn
print(round(w * 1e6, 3), "µm;", round(xp * 1e9, 2), "nm en el lado P")  # => 0.329 µm; 3.26 nm en el lado P


def tramo(a, b, n):
    return [a + (b - a) * k / n for k in range(n)]


def rho(x):
    return -E_CHARGE * NA if x < 0 else E_CHARGE * ND


xs = tramo(-xp, 0.0, 50) + tramo(0.0, xn, 500) + [xn]
e, v = [0.0], [0.0]
for x0, x1 in zip(xs, xs[1:]):
    e.append(e[-1] + rho((x0 + x1) / 2) / EPS_SI * (x1 - x0))   # dE/dx = rho/eps
    v.append(v[-1] - (e[-2] + e[-1]) / 2 * (x1 - x0))           # dV/dx = -E
print(round(v[-1], 4), abs(e[-1]) < 1e-9 * max(map(abs, e)))  # => 0.83 True
print(round(max(map(abs, e)) / 1e6, 2), "MV/m")  # => 5.04 MV/m
```

La suma recupera los 0,83 V, y el campo vuelve a cero al salir de la franja porque las cargas negativa y positiva son iguales. La franja mide un tercio de micra, casi toda en el lado N, y el campo dentro llega a 5 MV/m, casi el doble de la rigidez dieléctrica del aire (capítulo 8), con solo 0,83 V. En inversa, V_bi + V_R sustituye a V_bi, la franja se ensancha con la raíz de la tensión y su capacidad, ε/W por unidad de área, baja: el exponente M = 0,5 del modelo de diodo de *Analógica*.

En dos o tres dimensiones ya no se puede integrar «hacia delante», porque el potencial de cada punto depende de lo que pase a todos sus lados. Hace falta entender qué dice la ecuación.

## Qué dice la ecuación de Laplace: la media de los vecinos

Recuerda la segunda derivada en diferencias finitas del capítulo 3: con un paso h, d²V/dx² ≈ (V(x − h) − 2V(x) + V(x + h))/h². En dos dimensiones, sobre una rejilla de paso h, el laplaciano es la suma de la de x y la de y:

∇²V ≈ (V_oeste + V_este + V_sur + V_norte − 4·V_centro)/h²

Si ∇²V = 0, el paréntesis vale cero, y despejando: **el potencial de cada punto es la media de sus cuatro vecinos**. No es una casualidad de la rejilla. En el continuo pasa lo mismo, con más precisión: en una región sin carga, el potencial en el centro de cualquier esfera es la media del potencial sobre su superficie (el **teorema del valor medio**; en dos dimensiones, sobre un círculo).

![Rejilla cuadrada de nodos vista desde arriba, con un paso h entre nodos. El nodo central, V(i, j), está destacado en azul; sus cuatro vecinos, V(i−1, j) a la izquierda, V(i+1, j) a la derecha, V(i, j−1) abajo y V(i, j+1) arriba, están marcados en amarillo y unidos a él por trazos. Una nota dice que, donde no hay carga, el valor del centro es la media de los cuatro: V(i, j) = (suma de los cuatro vecinos)/4. Los demás nodos de la rejilla salen en gris.](figures/09-five-point-stencil.svg "La ecuación de Laplace en una rejilla: cada nodo vale la media de sus cuatro vecinos")

Compruébalo con el potencial de dos cargas puntuales, que cumple la ecuación de Laplace en todo el espacio salvo en las propias cargas. Repartiendo 2000 puntos por igual sobre una esfera (con la espiral de Fibonacci, que los espacia casi uniformemente) y promediando:

```python
K = 1 / (4 * math.pi * EPS0)
cargas = [(1e-9, (0.0, 0.0, 0.0)), (-2e-9, (0.03, 0.01, 0.0))]   # culombios y metros


def potencial(p):
    return sum(K * q / math.dist(p, r) for q, r in cargas)


def esfera(centro, radio, n=2000):
    """n puntos repartidos casi por igual sobre una esfera (espiral de Fibonacci)."""
    oro = math.pi * (3 - math.sqrt(5))
    for k in range(n):
        z = 1 - 2 * (k + 0.5) / n
        r = math.sqrt(1 - z * z)
        yield (centro[0] + radio * r * math.cos(oro * k),
               centro[1] + radio * r * math.sin(oro * k), centro[2] + radio * z)


fuera = (0.015, -0.01, 0.0)       # esfera de 8 mm que no encierra ninguna carga
media = sum(potencial(p) for p in esfera(fuera, 0.008)) / 2000
print(round(potencial(fuera), 2), round(media, 2))  # => -220.46 -220.46
dentro = (0.005, 0.0, 0.0)        # esta sí encierra la carga de 1 nC
media = sum(potencial(p) for p in esfera(dentro, 0.008)) / 2000
print(round(potencial(dentro), 2), round(media, 2))  # => 1129.93 455.87
```

Sin carga dentro, la media coincide con el centro. Con la carga de 1 nC dentro, no: la media vale K·q/R = 1124 V por esa carga, como si estuviera en el centro, más la contribución de la de fuera, que sigue cumpliendo la regla.

De la propiedad de la media salen dos consecuencias que se usan sin decirlo:

- **En una región sin carga, el potencial no tiene máximos ni mínimos**: un máximo sería mayor que todos sus vecinos y no podría ser su media. Los extremos están en el borde, en los conductores: entre una pista a 5 V y un plano a 0 V, ningún punto del aire pasa de 5 V.
- **No se puede atrapar una carga con campos estáticos** (el **teorema de Earnshaw**, de 1842): el equilibrio estable de una carga positiva pediría un mínimo del potencial en el vacío. Por eso las trampas de iones usan campos alternos (la trampa de Paul) y por eso no hay levitación estable solo con imanes permanentes, por la misma ecuación aplicada al potencial magnético (salvo con materiales diamagnéticos, capítulo 14).

## Condiciones de contorno

La ecuación de Laplace tiene infinitas soluciones: V = 0, V = x, V = x² − y²… Lo que elige la solución de un problema son las **condiciones de contorno**, lo que se sabe en el borde de la región que se calcula. Hay tres tipos que salen en electrónica:

- **Dirichlet**: el potencial está fijado. Es lo que hace un conductor conectado a una fuente o a masa: toda su superficie está a la misma tensión (capítulo 6), y esa tensión la conoces.
- **Neumann**: está fijada la derivada del potencial en la dirección perpendicular al borde, ∂V/∂n, es decir, la componente normal del campo. El caso más útil es ∂V/∂n = 0: ninguna línea de campo atraviesa el borde. Pasa en un **plano de simetría** (en una microstrip, el plano vertical que pasa por el centro de la pista: el campo de un lado es el espejo del otro y no lo cruza), y en el borde de una lámina conductora rodeada de aislante, donde la corriente no puede salir (capítulo 11).
- **De interfaz**: donde se tocan dos dieléctricos, el potencial es continuo, la componente tangencial de **E** también y la normal de **D** salta según la carga libre de la superficie (capítulo 8): ε1·E1n = ε2·E2n si no hay carga libre.

Un cuarto caso es el **conductor flotante**, sin conectar a nada (un disipador sin unir a masa): está todo a la misma tensión, pero no sabes cuál; lo que sabes es su carga total, cero, y se queda a la tensión que la anule, acoplando de paso ruido de un sitio a otro.

## Unicidad: por qué basta con adivinar

El resultado que hace útil todo lo anterior es el **teorema de unicidad**: si la región está rodeada de bordes en los que conoces el potencial (o en parte el potencial y en parte ∂V/∂n), y dentro conoces la carga, **solo hay una** solución de la ecuación de Poisson que cumple todo eso. Con bordes solo de Neumann, la solución es única salvo una constante, que no cambia el campo.

La demostración, para Dirichlet, cabe en tres líneas con la propiedad de la media. Supón que V1 y V2 son dos soluciones. Su diferencia W = V1 − V2 cumple la ecuación de Laplace (las cargas se restan y se cancelan) y vale cero en todo el borde (allí V1 y V2 valen lo mismo). Como W no tiene máximos ni mínimos dentro, su máximo y su mínimo están en el borde, y los dos son cero. Así que W = 0 en todas partes: V1 = V2.

Tiene dos consecuencias prácticas: **si adivinas una solución que cumple la ecuación y los contornos, es la solución**, la hayas sacado de una tabla, de una simetría o de cargas ficticias (la base del método de las imágenes); y **el resultado de un resolvedor numérico es «el» resultado**: si dos programas dan cosas distintas con el mismo problema, alguno tiene un error numérico. La **jaula de Faraday** del capítulo 6 es un ejemplo directo: dentro de un conductor hueco sin cargas, V constante cumple la ecuación y los contornos, así que es la única solución y dentro no hay campo, pase lo que pase fuera.

## El método de las imágenes: una carga frente a un plano

Pon una carga puntual q a una altura d sobre un plano conductor infinito a masa. La carga atrae carga negativa hacia el plano, que se reparte de una forma que no conoces.

El truco: olvida el plano y pon una carga ficticia −q a la misma distancia **por debajo**, como la imagen de q en un espejo. El potencial de las dos es cero en todo el plano (cada punto está a la misma distancia de ambas), y encima la única carga es la de verdad. Así que, arriba, q más su imagen cumplen la ecuación de Poisson y los contornos: por unicidad, **es** la solución. Debajo no hay nada que calcular (es el interior del conductor): la imagen solo sirve para el semiespacio de arriba.

![Corte vertical de una carga puntual positiva +q a una altura d sobre un plano conductor a masa, dibujado como una línea horizontal con rayado debajo. De la carga salen líneas de campo con flechas que se curvan hacia abajo y llegan al plano en perpendicular; las que salen hacia arriba dan la vuelta y también acaban en el plano, lejos. Alrededor de la carga hay curvas equipotenciales cerradas, a trazos, que se aplastan cerca del plano. Debajo del plano, en gris y a trazos, la carga imagen −q a la misma distancia d, con una nota que dice que solo sirve para calcular lo de arriba.](figures/09-image-charge.svg "El método de las imágenes: el plano conductor se sustituye por una carga −q en espejo")

Con la solución se calcula todo. El campo justo encima del plano es perpendicular a él (las componentes horizontales de q y −q se anulan), y por lo que viste en el capítulo 6, la carga superficial del conductor es σ = ε0·E_n. Las dos cargas dan, a una distancia r del pie de la carga, σ(r) = −q·d/(2π·(r² + d²)^(3/2)). Sumando anillos de anchura dr y área 2πr·dr se comprueba que la carga inducida total es −q, como exige la ley de Gauss, aunque una parte importante está lejos:

```python
q, d = 1e-9, 0.01            # 1 nC a 1 cm del plano


def sigma(r):
    return -q * d / (2 * math.pi * (r * r + d * d) ** 1.5)


def carga_hasta(radio, n=20000):
    dr = radio / n
    return sum(sigma((k + 0.5) * dr) * 2 * math.pi * (k + 0.5) * dr * dr for k in range(n))


for radio in (d, 10 * d, 100 * d):
    print(round(carga_hasta(radio) / -q, 3))
print(round(carga_hasta(100 * d) / -q, 3), round(1 - d / math.hypot(100 * d, d), 3))  # => 0.99 0.99
print(round(sigma(0) * 1e6, 3), "µC/m² bajo la carga")  # => -1.592 µC/m² bajo la carga
print(round(K * q * q / (2 * d) ** 2 * 1e6, 2), "µN")  # => 22.47 µN
```

```text
0.293
0.9
0.99
```

Dentro de un radio igual a la altura solo está el 29 % de la carga inducida; dentro de diez veces la altura, el 90 %. La fuerza con que el plano atrae a la carga es la de Coulomb entre q y su imagen a 2d: 22,5 µN, lo que pesan 2,3 mg. Es lo que hace que el polvo cargado se pegue a cualquier superficie metálica.

### Un hilo sobre un plano: la corriente de retorno

Si en lugar de una carga puntual pones un hilo largo con carga λ por metro a una altura d (el modelo de una pista estrecha o de un cable sobre un chasis), la imagen es un hilo con −λ a d por debajo, y la carga inducida en el plano a una distancia x del pie del hilo es σ(x) = −λ·d/(π·(x² + d²)). Integrando, la fracción de la carga que queda entre −x y x es (2/π)·atan(x/d): **la mitad** dentro de ±d, y el 87 % dentro de ±5d.

Esa forma, 1/(1 + (x/d)²), es la de la corriente de retorno bajo una pista del capítulo 9 de *Diseño de placas*, y no por casualidad: a frecuencias altas, la corriente de retorno es la que acompaña a la carga inducida por la pista. Es el porqué de que la vuelta se concentre bajo la pista. Allí se usa también la inductancia de un hilo sobre un plano, (µ0/2π)·acosh(h/r), que sale del mismo espejo; su pareja eléctrica es la capacidad por metro, C′ = 2πε/acosh(h/r).

### La esfera conductora

Con una esfera de radio R a masa y una carga q a una distancia D de su centro, la imagen es q′ = −q·R/D, dentro de la esfera, a R²/D del centro. No hace falta creerlo: basta con comprobar que el potencial de las dos es cero en toda la esfera.

```python
R, D = 0.01, 0.03                       # esfera de 1 cm, carga a 3 cm del centro
q_img, x_img = -q * R / D, R * R / D    # imagen: -q/3 a 3,33 mm del centro
peor = 0.0
for p in esfera((0.0, 0.0, 0.0), R, 500):
    v = K * q / math.dist(p, (D, 0, 0)) + K * q_img / math.dist(p, (x_img, 0, 0))
    peor = max(peor, abs(v))
print(peor < 1e-9 * K * q / (D - R))  # => True
```

Si la esfera está aislada y descargada, se añade +q·R/D en el centro, que devuelve la carga total a cero sin romper la equipotencial. Como la carga inducida de signo contrario queda más cerca, una carga atrae siempre a un conductor neutro: es la fuerza con que un globo frotado se pega a una puerta metálica.

Las imágenes solo funcionan con espejos sencillos: planos, esquinas de 90°, esferas y cilindros. Para una pista de anchura finita sobre un dieléctrico, no hay imagen que valga.

## Cuando no hay imagen: relajar una rejilla

La propiedad de la media da directamente un algoritmo. Cubre la región con una rejilla, fija los nodos de los conductores a su tensión, pon cualquier valor en los demás (cero, por ejemplo) y repite: **sustituye cada nodo por la media de sus cuatro vecinos**. Al principio la regla no se cumple en ningún sitio; con cada pasada, los valores de los conductores se van filtrando hacia dentro y la rejilla se «relaja» hacia la solución. Es el **método de Jacobi** (Carl Gustav Jacobi lo describió en 1845 para sistemas de ecuaciones lineales).

El problema de prueba es una caja cuadrada con la tapa de arriba a 1 V y los otros tres lados a 0 V. Tiene una solución que se puede razonar sin cuentas: si giras el problema 90°, 180° y 270° y sumas las cuatro soluciones (la ecuación de Laplace es lineal, así que la suma también es solución), tienes una caja con los cuatro lados a 1 V, cuya solución es V = 1 en todas partes. En el centro, las cuatro soluciones giradas valen lo mismo, así que cada una vale exactamente **1/4**. Y lo bueno es que el argumento vale también para la rejilla, porque las esquinas no son vecinas de ningún nodo interior: la solución discreta en el centro es 0,25 exacto, y cualquier diferencia es error de las iteraciones.

```python
def caja(n):
    """Rejilla de (n+1) x (n+1) nodos: v[i][j], con i en x y j en y. Tapa (j = n) a 1 V."""
    v = [[0.0] * (n + 1) for _ in range(n + 1)]
    for i in range(1, n):
        v[i][n] = 1.0
    return v


def jacobi(v, tol, max_iter=100_000):
    """Media de los vecinos con los valores de la pasada anterior, hasta que nada cambie más de tol."""
    n = len(v) - 1
    for it in range(1, max_iter + 1):
        nuevo = [fila[:] for fila in v]
        cambio = 0.0
        for i in range(1, n):
            for j in range(1, n):
                m = (v[i - 1][j] + v[i + 1][j] + v[i][j - 1] + v[i][j + 1]) / 4
                cambio = max(cambio, abs(m - v[i][j]))
                nuevo[i][j] = m
        v[:] = nuevo
        if cambio < tol:
            return it
    raise RuntimeError("no converge")


v = caja(16)
print(jacobi(v, 1e-6), round(v[8][8], 6))  # => 462 0.249948
```

Funciona, pero despacio: 462 pasadas por una rejilla de 17 × 17 nodos, y aun así el centro se ha quedado cincuenta veces más lejos de 0,25 que el 10⁻⁶ que pediste.

![Mapa de potencial de una caja cuadrada vista de frente. La tapa de arriba está a 1 V y los lados izquierdo, derecho y de abajo a 0 V. Dentro hay nueve curvas equipotenciales, de 0,1 a 0,9 V: las de valor alto se pegan a la tapa y casi la siguen, y las de valor bajo se curvan en forma de U hacia el fondo. La de 0,25 V, a trazos, pasa por el centro de la caja, marcado con un punto; las de 0,1, 0,5 y 0,9 V llevan su valor. Unas flechas cortas en una rejilla muestran el campo eléctrico, que baja desde la tapa hacia los lados y el fondo, perpendicular a las equipotenciales. Todas las equipotenciales nacen en las dos esquinas de arriba, donde la tapa a 1 V toca los lados a 0 V: allí se aprietan y el campo es mucho más intenso.](figures/09-box-potential.svg "La caja con la tapa a 1 V: equipotenciales y campo, calculados por relajación")

## Gauss-Seidel y la sobrerrelajación

La primera mejora es obvia cuando lo piensas: Jacobi calcula toda la pasada con los valores viejos, aunque la mitad de los vecinos de cada nodo ya tengan su valor nuevo. Si usas cada valor en cuanto lo calculas, sobre la misma rejilla, la información corre más rápido. Es el método de **Gauss-Seidel**, y además ahorra la copia de la rejilla.

La segunda es más sutil. Cada pasada mueve cada nodo **hacia** la media de sus vecinos, pero, como los vecinos todavía no están en su sitio, se queda corto, y casi siempre en la misma dirección. Así que se le puede pedir que se pase: en lugar de mover el nodo hasta la media, moverlo ω veces esa distancia, con ω entre 1 y 2. Es la **sobrerrelajación sucesiva** (SOR, de *successive over-relaxation*), que propusieron David Young y Stanley Frankel en 1950. Con ω = 1 es Gauss-Seidel; con ω ≥ 2 diverge. Para la caja cuadrada con n intervalos por lado, Young demostró que el ω óptimo es 2/(1 + sin(π/n)): 1,67 para n = 16 y 1,91 para n = 64, cada vez más cerca de 2.

```python
def sor(v, tol, omega=1.0, max_iter=100_000):
    """Gauss-Seidel (omega = 1) o sobrerrelajación (1 < omega < 2), sobre la misma rejilla."""
    n = len(v) - 1
    for it in range(1, max_iter + 1):
        cambio = 0.0
        for i in range(1, n):
            for j in range(1, n):
                m = (v[i - 1][j] + v[i + 1][j] + v[i][j - 1] + v[i][j + 1]) / 4
                paso = omega * (m - v[i][j])
                v[i][j] += paso
                cambio = max(cambio, abs(paso))
        if cambio < tol:
            return it
    raise RuntimeError("no converge")


def omega_optimo(n):
    return 2 / (1 + math.sin(math.pi / n))


print("  n  Jacobi  Gauss-Seidel  SOR")
for n in (8, 16, 32):
    pasadas = [jacobi(caja(n), 1e-6), sor(caja(n), 1e-6), sor(caja(n), 1e-6, omega_optimo(n))]
    print(f"{n:3} {pasadas[0]:7} {pasadas[1]:13} {pasadas[2]:4}")
v = caja(64)
print(sor(v, 1e-6, omega_optimo(64)), round(v[32][32], 6))  # => 162 0.249995
```

```text
  n  Jacobi  Gauss-Seidel  SOR
  8     132            73   23
 16     462           254   45
 32    1570           865   87
```

Gauss-Seidel necesita algo más de la mitad de pasadas que Jacobi, pero las dos crecen con el **cuadrado** de n: al duplicar la resolución, unas 3,5 veces más pasadas, cada una con cuatro veces más nodos. SOR crece solo **linealmente**: con n = 64 le bastan 162 pasadas, menos de las que Jacobi necesitaba con n = 16. En Jacobi la información de los bordes avanza un nodo por pasada y tiene que cruzar la rejilla muchas veces; la sobrerrelajación la empuja más lejos.

![Gráfica en escala logarítmica del error en el centro de la caja de 32 intervalos frente al número de pasadas, de 0 a 1600. Las tres curvas empiezan en 0,25 (el centro arranca a 0 V). Las de Jacobi y Gauss-Seidel se quedan casi planas en las primeras pasadas, mientras la información de la tapa llega al centro. Luego la de Jacobi, en gris, baja como una recta muy tendida y en la pasada 1600 aún va por 2·10⁻⁴. La de Gauss-Seidel, en negro, también es una recta, con el doble de pendiente: cruza 10⁻⁶ hacia la pasada 1350. La de SOR con el ω óptimo de 1,82, en azul, cae casi en vertical: tras un tramo irregular en las primeras pasadas, está por debajo de 10⁻⁶ antes de la pasada 90 y llega al suelo de la gráfica, 10⁻⁸, hacia la pasada 110.](figures/09-relaxation-convergence.svg "El error en el centro de la caja: Jacobi y Gauss-Seidel bajan en línea recta; SOR, en picado")

Con Jacobi y Gauss-Seidel, el error baja el mismo **factor** ρ en cada pasada (una recta en escala logarítmica), y ese factor está muy cerca de 1: para Jacobi en una caja de n intervalos, cos(π/n), 0,9952 con n = 32. Cada pasada quita solo un 0,5 % del error que queda.

## La convergencia: cuándo parar y cuánto te equivocas

Ese factor explica el centro que se quedó en 0,249948 cuando pediste 10⁻⁶. El criterio de parada mira cuánto cambia la rejilla en una pasada, no cuánto le falta para llegar. Si el error baja un factor ρ por pasada, el cambio en una pasada es (1 − ρ) veces el error que queda, así que **error ≈ cambio/(1 − ρ)**. Con Jacobi y n = 16, 1 − cos(π/16) ≈ 0,019, y un cambio de 10⁻⁶ deja un error de unas 50 veces más: justo lo que salió. Con n = 32, unas 200 veces:

```python
v = caja(32)
print(jacobi(v, 1e-4), round(0.25 - v[16][16], 4))  # => 617 0.0206
```

Pedir que nada cambie más de 10⁻⁴ deja el centro a 0,02 V de su valor: un 8 % de error. Es el fallo más típico al programar un resolvedor por relajación: un criterio de parada que parece exigente y no lo es. Tres formas de protegerse, de más a menos sencilla: usar SOR, cuyo ρ está mucho más lejos de 1 (para n = 64, ω − 1 ≈ 0,9, así que el error es unas diez veces el cambio, no cientos); pedir un cambio mucho más pequeño que el error que aceptas; o vigilar una magnitud que te importe (la carga de un conductor, la capacidad) y parar cuando deje de moverse en la cifra que necesitas. El capítulo 10 hace lo último.

Y hay un segundo error, que no depende de las iteraciones: el de la **rejilla**. Aunque iteres hasta el final, la solución discreta no es la del continuo, porque la media de cuatro vecinos es solo una aproximación del laplaciano. En el centro de la caja este error no se ve (los dos valen 0,25 por simetría), pero en cualquier otro punto sí. Para medirlo hace falta la solución exacta, y la caja la tiene.

## Con el ordenador: la solución exacta de la caja y el error de la rejilla

La caja cuadrada se puede resolver a mano por **separación de variables**, el método clásico: se buscan soluciones de la forma X(x)·Y(y), que en este caso son sin(kπx)·sinh(kπy) (cumplen la ecuación de Laplace porque la segunda derivada del seno es −(kπ)² veces él y la del seno hiperbólico, +(kπ)²), y se suman con los pesos que hacen que en la tapa den 1 V. Esos pesos son los de la serie de Fourier de una onda cuadrada (capítulo 4 de *Señales y control*): 4/(kπ) para k impar. Con la caja de lado 1:

V(x, y) = Σ (4/(kπ))·sin(kπx)·sinh(kπy)/sinh(kπ),  k = 1, 3, 5…

Para k grande, sinh(kπ) desborda la coma flotante; el cociente de los dos senos hiperbólicos se calcula con exponenciales negativas, que no desbordan nunca. Compara con la rejilla en el punto (0,25; 0,75), iterando con SOR hasta que el error de iteración sea despreciable:

```python
def serie(x, y, terminos=200):
    total = 0.0
    for k in range(1, 2 * terminos, 2):
        cociente = ((math.exp(k * math.pi * (y - 1)) - math.exp(-k * math.pi * (y + 1)))
                    / (1 - math.exp(-2 * k * math.pi)))      # sinh(k·pi·y)/sinh(k·pi)
        total += 4 / (k * math.pi) * math.sin(k * math.pi * x) * cociente
    return total


exacto = serie(0.25, 0.75)
print(round(exacto, 6), round(serie(0.5, 0.5), 6))  # => 0.432028 0.25
anterior = None
for n in (8, 16, 32, 64):
    v = caja(n)
    sor(v, 1e-9, omega_optimo(n))
    error = v[n // 4][3 * n // 4] - exacto
    print(n, f"{error:.2e}", "" if anterior is None else round(anterior / error, 2))
    anterior = error
```

```text
0.432028 0.25
8 -9.75e-04
16 -2.49e-04 3.91
32 -6.26e-05 3.98
64 -1.57e-05 4.0
```

La serie confirma el 0,25 del centro. Y el error de la rejilla se divide por **cuatro** cada vez que el paso se divide por dos: es proporcional a h², porque la diferencia entre la media de los vecinos y el laplaciano verdadero empieza en términos de cuarta derivada multiplicados por h². Con 8 intervalos el error ya es solo de 1 mV sobre 1 V, y con 64, de 16 µV.

Ese «error ∝ h²» es lo esperable cuando la geometría encaja con la rejilla y la solución es suave. El capítulo 10 enseña dos casos en que no pasa: un borde curvo dibujado con escalones (el coaxial) y la arista afilada de una pista, donde el error baja solo como h. Y si sabes cómo baja el error, puedes **extrapolarlo**: con errores ∝ h², el valor exacto está a un tercio de la diferencia entre los dos últimos más allá del último (la **extrapolación de Richardson**).

## Resumen

- Con **E** = −∇V, la ley de Gauss se convierte en la **ecuación de Poisson**, ∇²V = −ρ/ε (en un dieléctrico lineal y uniforme), y donde no hay carga, en la de **Laplace**, ∇²V = 0. Exactas en electrostática; aproximaciones cuasiestáticas si los campos cambian.
- En una dimensión se integra dos veces: la zona de agotamiento de una unión PN de 10¹⁸ y 10¹⁶ cm⁻³ mide 0,33 µm y tiene 5 MV/m dentro.
- En una región sin carga, el potencial de cada punto es la **media** de sus vecinos (y de cualquier esfera centrada en él): no hay máximos ni mínimos dentro, los extremos están en los conductores y no se puede atrapar una carga con campos estáticos (Earnshaw).
- Las **condiciones de contorno** eligen la solución: Dirichlet (conductores a una tensión), Neumann (planos de simetría, bordes aislados), interfaces entre dieléctricos y conductores flotantes.
- **Unicidad**: con la carga y los contornos dados, la solución es única. Si adivinas una que los cumple, es la buena; y un resolvedor bien hecho da «la» solución.
- **Imágenes**: una carga frente a un plano a masa equivale a ella más −q en espejo; la carga inducida total es −q y se reparte con una forma 1/(r² + d²)^(3/2). Para un hilo sobre un plano, 1/(x² + d²), la misma forma que la corriente de retorno bajo una pista. Una esfera a masa se sustituye por −q·R/D a R²/D del centro.
- **Relajación**: Jacobi (media con los valores viejos), Gauss-Seidel (con los nuevos) y SOR (pasándose un factor ω). Jacobi y Gauss-Seidel necesitan del orden de n² pasadas; SOR con el ω óptimo, del orden de n.
- Hay dos errores: el de **iteración** (el cambio por pasada lo subestima en un factor 1/(1 − ρ), que puede ser de cientos) y el de la **rejilla** (∝ h² cuando la geometría encaja y la solución es suave).

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una bolita de poliestireno cargada flota entre dos placas: la de abajo a 0 V y la de arriba a 1000 V, que la empuja hacia arriba lo justo para compensar su peso. ¿Está en equilibrio estable frente a un empujoncito lateral? ¿Y frente a uno vertical?</summary>

Frente a ninguno de los dos, aunque el vertical engañe. Entre dos placas grandes el campo es uniforme: E = V/d en todas partes. Si la bolita sube un poco, la fuerza eléctrica sigue siendo la misma y el peso también, así que no hay nada que la devuelva: el equilibrio es **indiferente**, no estable. Y de lado tampoco hay fuerza de vuelta. Cerca de los bordes de las placas el campo se debilita (capítulo 8), y la bolita que se acerque a ellos caerá.

¿Y con placas de otra forma, que hicieran un «hoyo» de energía? Tampoco: la energía de la bolita es su carga por el potencial más su peso (una pendiente constante), y un mínimo exigiría un mínimo o un máximo del potencial en una región sin carga. Es el teorema de Earnshaw. Los experimentos que levitan gotas cargadas, como el de Millikan, ajustan la tensión mientras miran la gota: con realimentación (capítulo 18 de *Señales y control*).
</details>

<details class="ej" markdown="1">
<summary>2. Un hilo de 1 mm de diámetro va paralelo a un chasis metálico, a 5 mm de su superficie (medidos hasta el eje del hilo). Calcula su capacidad por metro respecto al chasis por el método de las imágenes y compárala con la de dos hilos iguales separados 10 mm sin chasis.</summary>

El hilo con carga λ y su imagen con −λ a 2h = 10 mm forman una línea bifilar; el potencial del hilo respecto al plano es la mitad de la diferencia entre los dos hilos de la bifilar. La fórmula exacta de un cilindro de radio r con el eje a una altura h sobre un plano es C′ = 2πε0/acosh(h/r), y la de la bifilar de dos hilos de radio r separados s, C′ = πε0/acosh(s/(2r)):

```python
h, r = 5e-3, 0.5e-3
c_plano = 2 * math.pi * EPS0 / math.acosh(h / r)
c_bifilar = math.pi * EPS0 / math.acosh(2 * h / (2 * r))
print(round(c_plano * 1e12, 2), "pF/m;", round(c_bifilar * 1e12, 2), "pF/m")  # => 18.59 pF/m; 9.29 pF/m
print(round(c_plano / c_bifilar, 6))  # => 2.0
```

Unos 18,6 pF por metro respecto al chasis: un cable de 30 cm junto a la carcasa de un equipo son unos 5,6 pF. La bifilar tiene exactamente la mitad, y tiene sentido: el sistema hilo-imagen tiene el doble de tensión entre sus hilos (de +V a −V) para la misma carga, porque el plano está en el medio, a 0 V. La aproximación de hilo delgado, C′ ≈ 2πε0/ln(2h/r), da 18,57 pF/m; con h/r = 10 el error es de un 0,1 %, pero crece rápido cuando el hilo se acerca al plano (con h/r = 2, ya es de un 5 %).
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero ha escrito un resolvedor por Jacobi para una caja de 100 × 100 nodos. Para con un cambio máximo de 10⁻⁵ V, y la capacidad que le sale cambia un 5 % si en lugar de empezar con todo a 0 V empieza con todo a 1 V. ¿Qué está pasando y cómo lo arreglarías?</summary>

Con 100 intervalos, el factor de convergencia de Jacobi es cos(π/100) = 0,99951: cada pasada quita un 0,05 % del error, y el error que queda es unas 1/(1 − 0,99951) ≈ 2000 veces el cambio por pasada. Un cambio de 10⁻⁵ V deja un error de hasta unos 0,02 V en una caja de 1 V: la solución no ha convergido, y por eso depende del punto de partida (empezando desde abajo se queda corta y desde arriba, larga). La carga, que se calcula con diferencias de potencial junto al conductor, hereda el error.

Arreglos, combinables: cambiar a SOR con ω ≈ 2/(1 + sin(π/100)) ≈ 1,94, que necesita del orden de un par de cientos de pasadas en lugar de decenas de miles; parar cuando la **capacidad** deje de cambiar en la cuarta cifra entre pasadas, no cuando lo haga el potencial; y, como prueba de que ha convergido, hacer justo lo que hizo él: empezar desde abajo y desde arriba, y comprobar que las dos llegan al mismo valor. Si no llegan, no ha terminado.
</details>
