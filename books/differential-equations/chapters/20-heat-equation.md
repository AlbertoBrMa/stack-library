# La ecuación del calor

Hasta aquí, el estado de un sistema era una lista corta de números: la tensión de un condensador, la corriente de una bobina, el ángulo de un péndulo. El disipador del capítulo 1 tenía **una** temperatura, como si todo su aluminio estuviera igual de caliente. Para muchas preguntas basta, pero no para otras: ¿cuánto más fría está la punta de una aleta que su base?, ¿cuánto tarda el calor de un transistor en llegar al otro extremo de la pletina sobre la que va atornillado?, ¿sirve de algo una aleta el doble de larga? Para responderlas, la temperatura tiene que depender del sitio además del tiempo, T(x, t), y la ley que la gobierna relaciona derivadas respecto a las dos variables: es una **ecuación en derivadas parciales** (EDP).

Este capítulo deduce la ecuación del calor de un balance de energía y la resuelve a mano con **separación de variables** y **series de Fourier**: la temperatura inicial se reparte entre **modos** que se apagan cada uno a su ritmo. Sabrás por qué el calor alisa cualquier perfil, por qué no se puede ir hacia atrás en el tiempo y cuánto calor saca una aleta de disipador. El capítulo 21 resolverá la misma barra con el ordenador.

## Del balance de energía a la ecuación

La barra de referencia de esta parte es una **aleta de aluminio 6063-T5**, la aleación con la que se extruyen casi todos los disipadores: 100 mm de largo y una sección de 20 × 2 mm. Las propiedades del material son las típicas que publica la Aluminum Association (recogidas en la base de datos MatWeb): conductividad térmica k = 209 W/(m·K), densidad ρ = 2,7 g/cm³ y calor específico c = 0,9 J/(g·K). Son típicos, no garantizados: otra colada da unos pocos por ciento de diferencia.

El calor fluye de lo caliente a lo frío. La **ley de Fourier** (Joseph Fourier, *Théorie analytique de la chaleur*, 1822) dice cuánto: el flujo de calor por unidad de área, q en W/m², es proporcional a lo deprisa que cae la temperatura a lo largo de la barra,

```text
q = −k · ∂T/∂x
```

Es una ley empírica, como la de Ohm, con la temperatura en el papel de la tensión; el signo menos dice que el calor va hacia donde la temperatura baja. Si en la aleta la temperatura baja 10 K en 10 mm, por su sección de 40 mm² pasan

```python
import math

K_AL = 209.0                   # W/(m·K), 6063-T5, valor típico
RHO_AL = 2700.0                # kg/m³
C_AL = 900.0                   # J/(kg·K)
L = 0.100                      # m, largo de la aleta
ANCHO, GROSOR = 20e-3, 2e-3    # m
AREA = ANCHO * GROSOR          # m², sección

q = -K_AL * (-10 / 0.010)      # la temperatura baja 10 K en 10 mm
print(round(q * AREA, 2), "W")  # => 8.36 W
```

Ahora el balance. Corta la barra en rodajas de grosor Δx. La energía de una rodaja es ρ·c·A·Δx·T (masa por calor específico por temperatura, medida desde cualquier origen), y solo cambia por el calor que entra por una cara y sale por la otra:

```text
ρ·c·A·Δx · dT/dt = A·q(x) − A·q(x + Δx)
```

Con la ley de Fourier en cada cara, cada rodaja recibe calor de sus dos vecinas en proporción a la diferencia de temperatura: una cadena de resistencias y condensadores térmicos, el circuito del capítulo 2 de *Electrónica de potencia* repetido muchas veces. Mira qué da con un perfil concreto, T(x) = 25 + 60·sin(πx/L) °C, una barra caliente en el centro con los extremos a 25 °C:

```python
def perfil(x):
    return 25 + 60 * math.sin(math.pi * x / L)


def ritmo_rodaja(x, dx):
    """dT/dt de la rodaja centrada en x según el balance de energía, en K/s."""
    flujo_izq = -K_AL * (perfil(x) - perfil(x - dx)) / dx      # q en la cara izquierda
    flujo_der = -K_AL * (perfil(x + dx) - perfil(x)) / dx      # q en la cara derecha
    return AREA * (flujo_izq - flujo_der) / (RHO_AL * C_AL * AREA * dx)


ALFA = K_AL / (RHO_AL * C_AL)                  # difusividad térmica, m²/s
x = 0.03
limite = ALFA * (-(math.pi / L) ** 2 * 60 * math.sin(math.pi * x / L))   # α·T″(x)
for dx in (10e-3, 5e-3, 1e-3):
    print(f"{dx * 1e3:4.0f} mm  {ritmo_rodaja(x, dx):.5f} K/s")
print(f"límite   {limite:.5f} K/s")
```

```text
  10 mm  -4.08671 K/s
   5 mm  -4.11202 K/s
   1 mm  -4.12015 K/s
límite   -4.12049 K/s
```

Cuando las rodajas se adelgazan, el ritmo de cada una se acerca a una cantidad que solo depende del perfil: la **segunda derivada** de la temperatura multiplicada por un número del material. Dividiendo el balance entre ρ·c·A·Δx y haciendo Δx → 0, la diferencia de flujos entre Δx es −∂q/∂x = k·∂²T/∂x², y queda la **ecuación del calor**:

```text
∂T/∂t = α · ∂²T/∂x²,      α = k/(ρ·c)
```

α es la **difusividad térmica**, en m²/s: conducir bien (k grande) acelera el reparto del calor, y tener mucha capacidad térmica (ρ·c grande) lo frena.

La ecuación se lee sin resolverla: donde el perfil es una «colina» (más caliente que la media de sus vecinos), T″ < 0 y el punto se enfría; en un «valle», se calienta; donde es recto, no cambia aunque haya calor pasando. Es la misma regla de la media de los vecinos del capítulo 9 de *Electromagnetismo y ondas*: allí el potencial **es** la media de los vecinos; aquí la temperatura **tiende** a ella, a un ritmo α.

Las unidades dan además una regla de tiempos: α tiene unidades de longitud al cuadrado entre tiempo, así que el tiempo que tarda el calor en recorrer una distancia ℓ es del orden de ℓ²/α. Doble de distancia, cuatro veces más tiempo:

```python
print(f"{ALFA:.3e} m²/s")  # => 8.601e-05 m²/s
for l in (1e-3, 10e-3, 100e-3, 1.0):
    print(f"{l * 1e3:6.0f} mm  {l**2 / ALFA:10.1f} s")
```

```text
     1 mm         0.0 s
    10 mm         1.2 s
   100 mm       116.3 s
  1000 mm     11626.8 s
```

Un milímetro de aluminio se iguala en una centésima de segundo; la aleta, en un par de minutos; un metro, en más de tres horas. La difusión no tiene velocidad: la distancia crece como la **raíz** del tiempo.

## Condiciones de contorno e iniciales

Una EDO de primer orden arranca con un número (capítulo 2); la ecuación del calor, con una **función**, la temperatura inicial T(x, 0), y además con una **condición de contorno** en cada extremo, porque la segunda derivada mira a los dos lados. Hay tres tipos:

- **Temperatura fija** (condición de Dirichlet): T(0, t) = T₀. El extremo está apretado contra algo tan grande que no cambia de temperatura.
- **Extremo aislado** (condición de Neumann): ∂T/∂x = 0 en el extremo. Flujo cero: una punta cuya área es mucho menor que la de los lados.
- **Convección** (condición de Robin): −k·∂T/∂x = h·(T − T_aire) en el extremo derecho. Lo que llega por conducción se lo lleva el aire, con el h del capítulo 19 de *Diseño de placas* (unos 10 W/(m²·K) en aire quieto, con la radiación).

Los lados de la barra también pierden calor si están al aire. Si la barra es delgada y su temperatura casi no varía a lo ancho, esa pérdida entra en el balance de cada rodaja como un término más: el aire se lleva h·(T − T_aire) por cada metro cuadrado de superficie lateral, P·Δx, con P el perímetro de la sección. Dividiendo otra vez entre ρ·c·A·Δx:

```text
∂T/∂t = α·∂²T/∂x² − α·m²·(T − T_aire),      m² = h·P/(k·A)
```

Es la **ecuación de la aleta**. El número m tiene unidades de 1/longitud, y 1/m es la longitud característica del capítulo 19 de *Diseño de placas*, que allí se escribió √(k·t/(2·h)) para una lámina ancha de grosor t (en la que P/A ≈ 2/t). Para la aleta de referencia:

```python
H_AIRE = 10.0                                 # W/(m²·K), aire quieto con radiación
PERIMETRO = 2 * (ANCHO + GROSOR)
M = math.sqrt(H_AIRE * PERIMETRO / (K_AL * AREA))
print(round(M, 3), "1/m;", round(1e3 / M), "mm")  # => 7.255 1/m; 138 mm
print(round(1e3 * math.sqrt(K_AL * GROSOR / (2 * H_AIRE))), "mm como lámina ancha")  # => 145 mm como lámina ancha
```

138 mm de longitud característica, más que la propia aleta: el aluminio de 2 mm reparte el calor mucho mejor de lo que el aire lo recoge, y la aleta entera trabaja. Los 26 mm del cobre de 35 µm del capítulo 19 de *Diseño de placas* salen de la misma fórmula con un material cuarenta veces más fino.

!!! nota "Un problema bien planteado"
    Jacques Hadamard llamó **bien planteado** a un problema con solución única que depende de forma continua de los datos, lo que el capítulo 2 garantizaba para las EDO (Picard y Grönwall). La ecuación del calor hacia delante, con la temperatura inicial y una condición en cada extremo, lo es (la unicidad, más abajo); hacia atrás en el tiempo deja de serlo, como verás.

## Separación de variables

El caso más limpio: la aleta, sacada de un horno a 85 °C, se aprieta por los dos extremos contra dos bloques a 25 °C; los lados, de momento, aislados (m = 0). Trabaja con la temperatura sobre la de los bloques, u = T − 25: la ecuación es la misma, ∂u/∂t = α·∂²u/∂x², los extremos valen u(0, t) = u(L, t) = 0 y al principio u(x, 0) = 60 en toda la barra.

La idea de Fourier fue buscar soluciones de la forma más sencilla posible: un perfil fijo que solo cambia de escala con el tiempo, u(x, t) = X(x)·G(t). Sustituyendo, X·G′ = α·X″·G, y separando lo que depende de t de lo que depende de x:

```text
G′(t) / (α·G(t)) = X″(x) / X(x)
```

El lado izquierdo no depende de x y el derecho no depende de t. Si los dos son iguales para todo x y todo t, ninguno puede depender de nada: los dos valen la misma **constante**, que se escribe −λ (el signo menos, porque enseguida verás que es negativa). Una EDP se ha convertido en dos EDO:

- G′ = −α·λ·G, la del RC de siempre: G(t) = e^(−α·λ·t).
- X″ = −λ·X, con X(0) = X(L) = 0.

La segunda no es un problema de valor inicial, sino de **contorno**: tiene condiciones en los dos extremos, y eso cambia mucho las cosas (el capítulo 23 se dedica a ellas). Con λ < 0, sus soluciones son combinaciones de e^(√(−λ)·x) y e^(−√(−λ)·x), y la única que vale cero en los dos extremos es la nula; con λ = 0, rectas, y la única que vale cero en dos puntos es la nula también. Con λ > 0 son senos y cosenos: X(0) = 0 elimina el coseno y deja X = sin(√λ·x), y X(L) = 0 pide sin(√λ·L) = 0. Solo hay solución si √λ·L es un múltiplo de π:

```text
λ_k = (k·π/L)²,      X_k(x) = sin(k·π·x/L),      k = 1, 2, 3…
```

Valores de λ para los que hay solución no nula: son **autovalores**, y las X_k, sus **autofunciones**, igual que los autovectores de una matriz del capítulo 15 de *Álgebra lineal*. Cada pareja da una solución, un **modo**: un perfil de seno con k medias ondas que se apaga sin cambiar de forma, con su propia constante de tiempo τ_k = 1/(α·λ_k) = L²/(α·k²·π²):

```python
def tau_modo(k):
    return L**2 / (ALFA * (k * math.pi) ** 2)


print([round(tau_modo(k), 3) for k in (1, 2, 3, 5, 10)])  # => [11.78, 2.945, 1.309, 0.471, 0.118]
```

El modo fundamental tarda casi 12 s; el de tres medias ondas, nueve veces menos; el de diez, cien veces menos. Los modos finos tienen más curvatura y mueren antes.

## La serie de Fourier de la temperatura inicial

Un modo solo no cumple la condición inicial, u(x, 0) = 60. Pero la ecuación es **lineal**: la suma de soluciones es solución (es la superposición del capítulo 3). Así que se busca la temperatura inicial como una suma de senos,

```text
u(x, t) = Σ b_k · sin(k·π·x/L) · e^(−t/τ_k),      con Σ b_k · sin(k·π·x/L) = u(x, 0)
```

y eso es una **serie de Fourier** (capítulo 4 de *Señales y control*), con la función extendida de forma impar y periodo 2L para que solo salgan senos. Los coeficientes salen de la misma ortogonalidad: la integral de sin(jπx/L)·sin(kπx/L) entre 0 y L vale L/2 si j = k y cero si no, así que

```text
b_k = (2/L) · ∫₀ᴸ u(x, 0) · sin(k·π·x/L) dx
```

Para u(x, 0) = 60, la integral se hace a mano: b_k = 120·(1 − cos(kπ))/(kπ), que vale 240/(kπ) para k impar y 0 para k par. Compruébalo contra la integral numérica (regla del punto medio):

```python
U0 = 60.0                                   # K sobre los bloques


def coeficiente(k, u_inicial, n=2000):
    """b_k de la serie de senos en [0, L], por la regla del punto medio."""
    dx = L / n
    xs = ((j + 0.5) * dx for j in range(n))
    return 2 / L * sum(u_inicial(x) * math.sin(k * math.pi * x / L) for x in xs) * dx


print([round(coeficiente(k, lambda x: U0), 4) + 0.0 for k in (1, 2, 3)])  # => [76.3944, 0.0, 25.4648]
print(round(240 / math.pi, 4), round(240 / (3 * math.pi), 4))  # => 76.3944 25.4648
```

Los pares se anulan por simetría: un perfil inicial simétrico respecto al centro no puede tener modos con un número par de medias ondas, que son antisimétricos. Con los coeficientes, la temperatura en cualquier punto e instante es una suma:

```python
def u_serie(x, t, terminos=200):
    """Temperatura sobre la de los bloques: barra a 60 K con los extremos a 0 K."""
    total = 0.0
    for k in range(1, 2 * terminos, 2):
        total += 240 / (k * math.pi) * math.sin(k * math.pi * x / L) * math.exp(-t / tau_modo(k))
    return total


centro = L / 2
print(" t (s)   1 término  3 términos  200 términos")
for t in (0.1, 1.0, 5.0, 20.0):
    print(f"{t:5}  {u_serie(centro, t, 1):10.4f} {u_serie(centro, t, 3):11.4f} {u_serie(centro, t):13.4f}")
```

```text
 t (s)   1 término  3 términos  200 términos
  0.1     75.7486     64.5142       60.0000
  1.0     70.1771     60.1454       59.9835
  5.0     49.9726     49.4146       49.4146
 20.0     13.9876     13.9876       13.9876
```

En el primer segundo, el centro sigue casi a 60 K: el frío de los extremos aún no ha llegado. Lo interesante es la columna de un solo término: al principio es un desastre, porque un seno no se parece a un escalón; a los 5 s se equivoca en medio kelvin, y a los 20 s acierta en todas sus cifras. Los modos altos se han apagado y queda el fundamental. Es lo que hace la ecuación con **cualquier** perfil: a la larga, todo es el modo más lento, una media onda de seno que se encoge con la constante de tiempo de 11,8 s.

![Gráfica de la temperatura de la aleta sobre la de los bloques, de 0 a 60 K en vertical, frente a la posición, de 0 a 100 mm en horizontal. La curva de t = 0 es una meseta a 60 K que cae en vertical en los dos extremos. Las de 0,5 s y 2 s siguen casi planas en el centro y se redondean cerca de los extremos. Las de 5 s, 10 s y 20 s son ya medias ondas de seno cada vez más bajas: el centro baja a unos 49 K a los 5 s, unos 33 K a los 10 s y unos 14 K a los 20 s. Todas valen cero en los extremos.](figures/20-ode-heat-profiles.svg "La aleta que se enfría por los extremos: el escalón se redondea y a los pocos segundos ya es una media onda de seno")

Falta comprobar que la serie cumple la ecuación, no solo las condiciones. Con diferencias finitas en un punto cualquiera, como en el capítulo 25 de *Cálculo*:

```python
x, t, dx, dt = 0.031, 3.0, 1e-4, 1e-3
du_dt = (u_serie(x, t + dt) - u_serie(x, t - dt)) / (2 * dt)
d2u_dx2 = (u_serie(x + dx, t) - 2 * u_serie(x, t) + u_serie(x - dx, t)) / dx**2
print(round(du_dt, 4), round(ALFA * d2u_dx2, 4))  # => -4.5317 -4.5317
```

!!! nota "Por qué la serie converge"
    Para t > 0, el término k lleva el factor e^(−t/τ_k), que cae como e^(−c·k²): la serie converge enseguida, con todas sus derivadas, aunque la temperatura inicial tuviera saltos. En t = 0 converge despacio y con el sobrepico de Gibbs junto a los saltos (capítulo 4 de *Señales y control*). Que la suma sea solución y tienda a la temperatura inicial cuando t → 0 son teoremas que no demuestro: el factor exponencial es lo que permite derivar término a término.

## Lo que dicen los modos

Tres consecuencias de la serie que no son evidentes en la ecuación.

**El calor alisa.** Cualquier esquina, salto o ruido de la temperatura inicial está en los modos altos, y esos mueren primero. Para t > 0 la solución es suave aunque al principio no lo fuera. Por eso la temperatura no tiene picos finos.

**Velocidad infinita.** Si u(x, 0) es cero salvo en un tramo pequeño, para t > 0 la serie da u > 0 en toda la barra, por poco que sea: el modelo de Fourier transmite al instante. Físicamente no es así, pero el efecto es tan pequeño que no se ve; es un límite del modelo, no del cálculo.

**No se puede volver atrás.** Si quisieras saber la temperatura de hace un segundo a partir de la de ahora, tendrías que multiplicar cada modo por e^(+t/τ_k) en lugar de dividir. Un error de medida de una millonésima de kelvin en el modo 20, al echarlo atrás un segundo, se convierte en

```python
print(f"{1e-6 * math.exp(1.0 / tau_modo(20)):.1e} K")  # => 5.6e+08 K
```

Quinientos millones de grados. La ecuación del calor hacia atrás es un problema **mal planteado**: no depende de forma continua de los datos. Cualquier programa que intente «desenfocar» al revés (reconstruir una imagen borrosa, deducir dónde estaba una fuente de calor) tiene que **regularizar**: renunciar a los modos altos.

La unicidad, en cambio, se demuestra con una cuenta corta. Supón dos soluciones con la misma temperatura inicial y los mismos extremos a cero; su diferencia w cumple la ecuación, vale cero en los extremos y cero al principio. Mira la «energía» E(t) = ∫₀ᴸ w² dx. Derivando bajo la integral y usando la ecuación,

```text
E′(t) = 2·∫ w·∂w/∂t dx = 2α·∫ w·∂²w/∂x² dx = −2α·∫ (∂w/∂x)² dx ≤ 0
```

donde el último paso es integración por partes: el término de borde, w·∂w/∂x en 0 y en L, es cero porque w lo es. E nunca crece, empieza en cero y no puede ser negativa: es cero siempre, y w = 0. Las dos soluciones eran la misma. La cuenta vale también con un extremo aislado o con convección.

Un resultado parecido, que no demuestro, es el **principio del máximo**: sin fuentes de calor, la temperatura máxima está en el instante inicial o en los extremos, nunca en un punto interior más tarde (un máximo interior tendría T″ ≤ 0 y no podría estar subiendo). Es lo que el capítulo 9 de *Electromagnetismo y ondas* decía del potencial, con tiempo.

![Gráfica en escala logarítmica de la amplitud de los modos 1, 3 y 5 de la aleta, de 100 a 0,1 K, frente al tiempo, de 0 a 10 s. Las tres son rectas que bajan: la del modo 1 empieza en 76,4 K y baja despacio, hasta unos 33 K a los 10 s; la del modo 3 empieza en 25,5 K y cae nueve veces más deprisa, por debajo de 0,1 K hacia los 7 s; la del modo 5 empieza en 15,3 K y cae veinticinco veces más deprisa, por debajo de 0,1 K antes de los 2,5 s.](figures/20-ode-heat-modes.svg "Cada modo se apaga con su constante de tiempo: el modo k, k² veces más deprisa que el fundamental")

## El régimen estacionario

Si los extremos se mantienen a temperaturas distintas, la barra no se enfría hasta cero: llega a un **régimen estacionario**, el perfil que ya no cambia. Con ∂T/∂t = 0 la ecuación se queda en T″ = 0, sin tiempo: el perfil es una **recta** entre las dos temperaturas de los extremos. Y la recta tiene una lectura de circuito: el calor que pasa es

```python
r_barra = L / (K_AL * AREA)                  # resistencia térmica, K/W
print(round(r_barra, 2), "K/W;", round(60 / r_barra, 2), "W con 85 °C y 25 °C")  # => 11.96 K/W; 5.02 W con 85 °C y 25 °C
```

R = L/(k·A), la resistencia térmica de una barra, igual que R = L/(σ·A) es la eléctrica de un hilo. Los modelos de una sola temperatura (los circuitos térmicos del capítulo 2 de *Electrónica de potencia*) son lo que queda de la ecuación del calor cuando cada pieza está en régimen estacionario o es tan pequeña que su temperatura es uniforme.

El estacionario es además la mitad de cualquier transitorio: la solución es u_s(x) + w(x, t), donde w cumple la ecuación con los extremos a cero y empieza en u(x, 0) − u_s(x), una serie de modos que se apaga. Lo verás con la aleta al final del capítulo.

## La aleta de un disipador

Con los lados al aire, el estacionario de la ecuación de la aleta cumple, con θ = T − T_aire,

```text
θ″(x) = m²·θ(x),      θ(0) = θ_b (la base),      θ′(L) = 0 (punta aislada)
```

Sus soluciones son combinaciones de e^(m·x) y e^(−m·x) o, mejor, de cosh y sinh. La que cumple las dos condiciones es

```text
θ(x) = θ_b · cosh(m·(L − x)) / cosh(m·L)
```

y el calor que entra por la base, −k·A·θ′(0), es Q = k·A·m·θ_b·tanh(m·L). Comprueba las tres cosas con números, con la base a 60 K sobre el aire (85 °C con 25 °C de ambiente):

```python
TH_B = 60.0                                   # K de la base sobre el aire


def theta_aleta(x, largo=L, m=M):
    return TH_B * math.cosh(m * (largo - x)) / math.cosh(m * largo)


h = 1e-5
x = 0.042
segunda = (theta_aleta(x + h) - 2 * theta_aleta(x) + theta_aleta(x - h)) / h**2
print(round(segunda / theta_aleta(x), 3), round(M**2, 3))  # => 52.632 52.632
print(round(theta_aleta(0.0), 6), round((theta_aleta(L + h) - theta_aleta(L - h)) / (2 * h), 6))  # => 60.0 0.0
print(round(theta_aleta(L), 2), "K en la punta")  # => 47.06 K en la punta
```

La segunda derivada entre el valor es m² (la ecuación se cumple), la base vale 60 y la pendiente en la punta es cero (la fórmula se puede evaluar un poco más allá de L, así que la diferencia centrada vale). La punta se queda a 47 K sobre el aire: 13 K menos que la base.

¿Cuánto calor saca la aleta, y cuánto más sacaría si fuera más larga? La comparación natural es con una aleta ideal toda a la temperatura de la base, que sacaría h·P·L·θ_b. El cociente es la **eficiencia de la aleta**, η = tanh(m·L)/(m·L):

```python
def calor_aleta(largo, h_aire=H_AIRE):
    m = math.sqrt(h_aire * PERIMETRO / (K_AL * AREA))
    return K_AL * AREA * m * TH_B * math.tanh(m * largo), math.tanh(m * largo) / (m * largo)


print(" largo   Q (W)   η     con h = 50: Q (W)   η")
for largo in (0.025, 0.05, 0.1, 0.2, 0.4):
    (q10, e10), (q50, e50) = calor_aleta(largo), calor_aleta(largo, 50.0)
    print(f"{largo * 1e3:4.0f} mm  {q10:5.2f}  {e10:.3f}  {q50:13.2f}  {e50:.3f}")
```

```text
 largo   Q (W)   η     con h = 50: Q (W)   η
  25 mm   0.65  0.989           3.13  0.949
  50 mm   1.26  0.958           5.45  0.826
 100 mm   2.26  0.855           7.53  0.570
 200 mm   3.26  0.617           8.11  0.307
 400 mm   3.62  0.343           8.14  0.154
```

En aire quieto, la aleta de 100 mm saca 2,26 W con la base a 60 K: 26,6 K/W por aleta. Doblarla a 200 mm no dobla el calor, solo lo sube un 45 %, y pasar de 200 a 400 mm apenas gana nada: el aluminio lejano está casi a la temperatura del aire. Con un ventilador (h del orden de 50 W/(m²·K), un valor ilustrativo que depende mucho del caudal y la geometría), la longitud característica baja y el punto en que no compensa alargar llega antes: de 100 a 200 mm solo se gana un 8 %. Es la misma conclusión que el capítulo 19 de *Diseño de placas* sacó para el cobre de una placa, con la misma ecuación. Los fabricantes de disipadores ajustan altura, grosor y separación de las aletas con esta cuenta (y con otra para el aire que pasa entre ellas, que aquí no entra).

## Con el ordenador: cuánto tarda en calentarse la aleta

Ahora el transitorio completo. La aleta está a 25 °C, como el aire. En t = 0 su base se pone a 85 °C (el componente atornillado a ella llega a su temperatura en mucho menos tiempo que la aleta, una hipótesis), la punta está aislada y los lados pierden calor al aire con h = 10. ¿Cómo sube la temperatura de la punta y cuánto tarda en llegar al 63 % de su subida final, la «constante de tiempo» que daría un modelo de un solo polo?

La solución es θ = θ_s(x) + w(x, t): el estacionario de la sección anterior más un transitorio que se apaga. Con la base fija y la punta aislada, los modos ya no son los de antes. X″ = −λ·X con X(0) = 0 y X′(L) = 0 da X_k = sin(μ_k·x), con cos(μ_k·L) = 0, es decir, μ_k = (k − ½)·π/L: un cuarto de onda, tres cuartos, cinco cuartos… El término de los lados suma m² a cada autovalor, así que el modo k se apaga como e^(−α·(μ_k² + m²)·t). Los coeficientes son los de −θ_s en esa base de senos. La integral tiene forma cerrada (sale integrando por partes dos veces y usando que θ_s″ = m²·θ_s), ∫₀ᴸ θ_s·sin(μ_k·x) dx = θ_b·μ_k/(μ_k² + m²); compruébala contra la integral numérica antes de fiarte de ella:

```python
def mu(k):
    return (k - 0.5) * math.pi / L


def integral_numerica(k, n=4000):
    dx = L / n
    return sum(theta_aleta((j + 0.5) * dx) * math.sin(mu(k) * (j + 0.5) * dx) for j in range(n)) * dx


print(all(abs(integral_numerica(k) - TH_B * mu(k) / (mu(k) ** 2 + M**2)) < 1e-6 for k in (1, 2, 5)))  # => True
```

Con la base de senos ortogonal (la integral de sin²(μ_k·x) en [0, L] vale L/2), el coeficiente del modo k es −(2/L) por esa integral, y la temperatura de la aleta queda como una suma que se programa en cinco líneas:

```python
def theta_transitorio(x, t, terminos=200):
    """Aleta a la temperatura del aire con la base a TH_B desde t = 0 y la punta aislada."""
    total = theta_aleta(x)
    for k in range(1, terminos + 1):
        c_k = -2 / L * TH_B * mu(k) / (mu(k) ** 2 + M**2)
        total += c_k * math.sin(mu(k) * x) * math.exp(-ALFA * (mu(k) ** 2 + M**2) * t)
    return total


print(round(theta_transitorio(L, 1.0), 6), round(theta_transitorio(0.06, 1.0), 3))  # => 0.0 0.0
tau_1 = 1 / (ALFA * (mu(1) ** 2 + M**2))
print(round(tau_1, 1), "s del modo lento")  # => 38.8 s del modo lento
for t in (10, 30, 60, 120, 300):
    print(t, "s:", round(theta_transitorio(L, t), 2), "K en la punta")
```

```text
10 s: 1.84 K en la punta
30 s: 18.05 K en la punta
60 s: 33.63 K en la punta
120 s: 44.2 K en la punta
300 s: 47.03 K en la punta
```

Al segundo de empezar, la punta y el punto a 60 mm siguen a la temperatura del aire, como deben (en t = 0 exacto la serie converge despacio, como toda serie de Fourier de una función con un salto). La punta se queda casi quieta los primeros diez segundos: el calor aún no ha llegado. Después sube hacia los 47,06 K del estacionario con el modo lento, de 38,8 s. El instante en que llega al 63 % de su subida final se encuentra con bisección, como el cruce del 555 en el capítulo 5:

```python
def instante_63(x=L):
    objetivo = 0.632 * theta_aleta(x)
    a, b = 0.0, 600.0
    for _ in range(50):
        c = (a + b) / 2
        a, b = (c, b) if theta_transitorio(x, c) < objetivo else (a, c)
    return (a + b) / 2


print(round(instante_63(), 1), "s en la punta;", round(instante_63(0.02), 1), "s a 20 mm de la base")  # => 50.1 s en la punta; 8.0 s a 20 mm de la base
```

Unos 50 s en la punta, más que los 38,8 s del modo lento, porque el retraso mientras el calor recorre la aleta se suma; a 20 mm de la base bastan 8 s, porque allí pesan los modos rápidos. Cada punto tiene su propio «τ», y un modelo de un solo polo no puede tener los dos: la ecuación del calor tiene infinitos polos, uno por modo, y la planta térmica de *Señales y control* necesitaba por eso un segundo polo (15 s) además del principal (300 s). El capítulo 21 resolverá este transitorio con diferencias finitas.

![Gráfica de la temperatura de la aleta sobre la del aire, de 0 a 60 K, frente a la posición, de 0 a 100 mm. En línea discontinua, el perfil estacionario: 60 K en la base y una curva que baja suave hasta 47,1 K en la punta. Debajo, en azul, cinco perfiles del transitorio después de 5, 15, 30, 60 y 120 s: todos valen 60 K en la base y llegan a la punta con pendiente cero; el de 5 s cae casi a cero hacia los 70 mm, el de 15 s llega a la punta con unos 6 K, el de 30 s con unos 18 K, el de 60 s con unos 34 K y el de 120 s con unos 44 K, ya cerca del estacionario.](figures/20-ode-fin-transient.svg "La aleta con la base a 85 °C desde t = 0: el calor avanza desde la base y la punta llega al 63 % de su subida en unos 50 s")

## Resumen

- La ecuación del calor, ∂T/∂t = α·∂²T/∂x² con α = k/(ρ·c), sale de un balance de energía en rodajas y de la ley de Fourier. La temperatura sube donde el perfil es cóncavo y baja donde es convexo; el tiempo para recorrer una distancia ℓ es del orden de ℓ²/α (en aluminio 6063, 8,6·10⁻⁵ m²/s: 1,2 s para un centímetro y dos minutos para diez).
- Hace falta la temperatura inicial en toda la barra y una condición en cada extremo: temperatura fija, extremo aislado o convección. Los lados al aire añaden −α·m²·(T − T_aire), con 1/m la longitud característica de la aleta.
- La separación de variables convierte la EDP en un problema de autovalores en x y una EDO de primer orden en t. Con los extremos fijos, los modos son sin(kπx/L) y se apagan con τ_k = L²/(α·k²·π²); los coeficientes son los de la serie de Fourier de senos de la temperatura inicial.
- Los modos altos mueren primero: el calor alisa cualquier perfil y, a la larga, solo queda el fundamental. Hacia atrás en el tiempo, los modos crecen sin límite: el problema está mal planteado.
- La unicidad se demuestra con la energía ∫w², que nunca crece. El régimen estacionario es una recta (R = L/(k·A)) sin pérdidas laterales y un coseno hiperbólico en la aleta, cuya eficiencia tanh(mL)/(mL) dice cuándo deja de compensar alargarla.
- Un punto de la aleta tiene su propia «constante de tiempo»: la punta tarda unos 50 s en llegar al 63 %, aunque el modo más lento sea de 38,8 s. Los modelos de pocos polos se quedan con los modos lentos.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. La aleta de referencia tiene los dos extremos aislados (no entra ni sale calor) y empieza con un perfil lineal, de 85 °C en un extremo a 25 °C en el otro. ¿A qué temperatura llega? ¿Cuáles son los modos y cuál es el más lento?</summary>

Sin flujo por los extremos, la energía no cambia: d/dt ∫T dx = α·(T′(L) − T′(0)) = 0. La media se conserva y la barra termina a (85 + 25)/2 = 55 °C. Los modos salen de X″ = −λ·X con X′(0) = X′(L) = 0: cosenos, cos(kπx/L) con k = 0, 1, 2… El de k = 0 es una constante con λ = 0, que no se apaga: la media. Los demás tienen las constantes de tiempo de los senos, 11,8 s el más lento. Comprobación numérica (los k pares se anulan por simetría):

```python
def coef_coseno(k, f, n=4000):
    dx = L / n
    return 2 / L * sum(f((j + 0.5) * dx) * math.cos(k * math.pi * (j + 0.5) * dx / L) for j in range(n)) * dx


lineal = lambda x: 85 - 60 * x / L
print(round(coef_coseno(0, lineal) / 2, 4), round(coef_coseno(1, lineal), 3), round(coef_coseno(2, lineal), 6))  # => 55.0 24.317 -0.0
```

El término constante de la serie de cosenos es la mitad del coeficiente con k = 0 (por la misma razón que el a₀/2 de *Señales y control*): 55 °C. El primer modo, 24,3·cos(πx/L), lleva la mayor parte de la diferencia entre los extremos (la recta no es un coseno: el resto está en los modos 3, 5…) y se apaga en unos 12 s.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula, con la serie del capítulo, cuánto tarda el centro de la aleta (los dos extremos a 25 °C, empezando a 85 °C) en bajar a 35 °C. ¿Cuántos términos de la serie hacen falta a partir de ese instante?</summary>

El centro tiene que bajar a u = 10 K. Con bisección sobre la serie completa:

```python
a, b = 0.0, 100.0
for _ in range(50):
    c = (a + b) / 2
    a, b = (c, b) if u_serie(L / 2, c) > 10 else (a, c)
print(round((a + b) / 2, 2))  # => 23.95
print(round(tau_modo(1) * math.log(240 / math.pi / 10), 2))  # => 23.95
```

Unos 24 s. La segunda línea despeja el instante con un solo término, 76,4·e^(−t/τ₁) = 10, y coincide en todas las cifras: a los 24 s el modo 3 se ha multiplicado por e^(−24/1,31) ≈ 10⁻⁸. Para tiempos del orden de τ₁ o mayores basta el primer término.
</details>

<details class="ej" markdown="1">
<summary>3. En una placa, el calor de un regulador recorre 10 mm por el cobre o 1,5 mm por el FR-4 hasta la otra cara. Con los datos del capítulo 19 de *Diseño de placas* (cobre: 390 W/(m·K) y 3,45 J/(cm³·K); FR-4: 0,4 W/(m·K) y unos 2 J/(cm³·K)), ¿cuánto tarda en cada caso? ¿Por qué entonces la placa «tarda minutos»?</summary>

Con el tiempo de difusión ℓ²/α, y α = k/(ρ·c) con ρ·c en J/(m³·K):

```python
alfa_cu = 390 / 3.45e6
alfa_fr4 = 0.4 / 2.0e6
print(f"{alfa_cu:.2e} {alfa_fr4:.1e}")  # => 1.13e-04 2.0e-07
print(round(0.010**2 / alfa_cu, 2), "s por el cobre;", round(0.0015**2 / alfa_fr4, 1), "s por el FR-4")  # => 0.88 s por el cobre; 11.2 s por el FR-4
```

Menos de un segundo por el cobre y unos 11 s para cruzar el FR-4: ninguno es «minutos». Los minutos del capítulo 19 de *Diseño de placas* no son de difusión, sino de **capacidad frente a pérdidas**: la placa entera tiene que calentarse y solo el aire se lleva el calor, con un h pequeño, así que la constante de tiempo es la de un RC térmico, C/(2·h·A). En la ecuación de la aleta es el término m², que en una placa ancha y delgada domina sobre μ₁². El proyecto del capítulo 24 lo verá en dos dimensiones.
</details>
