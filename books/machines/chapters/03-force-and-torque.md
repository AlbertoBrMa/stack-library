# Fuerza y par

Un electroimán levanta una pieza de hierro; un relé cierra sus contactos; un motor empuja un coche. En todos los casos, algo eléctrico acaba haciendo una fuerza mecánica. En el capítulo 9 de *Electrónica de potencia* lo resumiste en una constante, T = k·i, y en el capítulo 1 viste que la energía pasa por el campo magnético antes de llegar al eje. Falta la pieza que une las dos ideas: **de dónde sale la fuerza**.

Hay dos caminos, y este capítulo los recorre los dos. El primero es la fuerza sobre un conductor con corriente dentro de un campo, F = B·I·l, y su pareja, la tensión que aparece en un conductor que se mueve, e = B·l·v: explican el motor de continua y por qué su constante de par es la misma que la de tensión. El segundo es más general y más potente: calcular la fuerza a partir de la **energía** guardada en el campo, por **trabajos virtuales**. Funciona aunque no haya ningún conductor en el campo (un electroimán atrayendo hierro, un rotor de hierro alineándose con un campo) y aunque el material se sature. Lo usarás para calcular la fuerza del electroimán del capítulo 5, y en la mesa medirás su inductancia para predecir esa fuerza antes de medirla.

## La fuerza sobre una corriente: F = B·I·l

Un conductor recto de longitud l, por el que pasa una corriente I, dentro de un campo uniforme B perpendicular a él, sufre una fuerza

**F = B·I·l**

perpendicular a la vez al conductor y al campo. Es la **fuerza de Lorentz** sobre las cargas que se mueven por el cable, sumada a lo largo de todo él. Si el conductor forma un ángulo con el campo, solo cuenta la parte de B perpendicular al conductor.

La forma compacta de escribir «perpendicular a los dos, con el tamaño del producto de las partes perpendiculares» es el **producto vectorial**: F = I·l × B, donde l es un vector a lo largo del conductor en el sentido de la corriente. Su sentido lo da la regla de la mano derecha (o el cálculo: en el plano xy con B en z, (lx, ly, 0) × (0, 0, Bz) = (ly·Bz, −lx·Bz, 0)).

```python
import math

def cruz(a, b):
    """Producto vectorial de dos vectores de tres componentes."""
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])

# Conductor de 0,1 m hacia arriba (+y) con 10 A, en 0,8 T que sale del papel (+z)
i, l, b = 10.0, (0.0, 0.1, 0.0), (0.0, 0.0, 0.8)
f = cruz(tuple(i * c for c in l), b)
print(tuple(round(c, 6) + 0.0 for c in f))  # => (0.8, 0.0, 0.0)
```

0,8 N hacia la derecha. Es una fuerza pequeña para 10 A, y esa es la razón de que un motor tenga cientos de conductores en el entrehierro, a la mayor distancia del eje que permita su tamaño: cada uno aporta su F·r al par.

![Arriba, un conductor vertical dentro de una zona con el campo B saliendo del papel, dibujado como una rejilla de puntos; la corriente I sube por el conductor y una flecha horizontal hacia la derecha es la fuerza F igual a B por I por l, perpendicular al cable y al campo. Abajo, dos raíles horizontales unidos a la izquierda por una resistencia R, dentro del mismo campo; una barra vertical se desliza hacia la derecha con velocidad v; en la barra se induce la tensión e igual a B por l por v, la corriente i baja por la barra y la fuerza sobre la barra apunta hacia la izquierda, frenándola, como dice la ley de Lenz.](figures/03-force-emf.svg "F = B·I·l y e = B·l·v: el motor y el generador elementales")

## La tensión de movimiento: e = B·l·v

Ahora mueve un conductor a velocidad v, perpendicular a sí mismo y al campo. Las cargas que lleva dentro se mueven con él a través de B, y la misma fuerza de Lorentz las empuja a lo largo del conductor: aparece una tensión

**e = B·l·v**

Es la ley de Faraday vista desde el conductor: la barra de la figura barre un área l·v por segundo, el flujo del circuito formado por los raíles cambia a un ritmo B·l·v, y esa es la tensión inducida. Si los raíles se cierran por una resistencia, circula una corriente, y esa corriente, dentro del campo, sufre una fuerza B·i·l que se opone al movimiento (Lenz). Para mantener la barra a velocidad constante hay que empujarla con esa misma fuerza: el trabajo mecánico se convierte en energía eléctrica. Es un **generador** elemental. El balance cuadra exactamente:

```python
B, L, V, R = 0.8, 0.1, 10.0, 0.5
e = B * L * V                 # tensión inducida
i = e / R                     # corriente por la resistencia
f = B * i * L                 # fuerza que frena la barra
print(round(e, 6), round(i, 3), round(f, 4))  # => 0.8 1.6 0.128
print(round(f * V, 4), round(e * i, 4))  # => 1.28 1.28
```

La potencia mecánica (F·v) y la eléctrica (e·i) son la misma, 1,28 W, porque las dos ecuaciones comparten el mismo producto B·l. En una máquina de continua real, sumando todos los conductores del inducido a su radio, ese producto se convierte en la constante k: el par es k·i y la fuerza contraelectromotriz, k·ω, con **la misma k** en unidades del SI. Lo viste como una consecuencia del balance de potencias en el capítulo 9 de *Electrónica de potencia*; ahora ves de dónde sale físicamente: F = B·I·l y e = B·l·v son dos caras de la misma fuerza de Lorentz.

## Energía y coenergía

F = B·I·l no sirve para el electroimán: allí no hay ningún conductor en el campo que tira de la armadura (la bobina está quieta y la armadura es hierro sin corriente). Hace falta un método que no dependa de dónde estén los conductores, y lo da el balance de energía del capítulo 1.

Empieza por la energía guardada en el campo de una bobina con la armadura quieta. Si la corriente sube desde cero, la fuente tiene que vencer la tensión inducida e = dλ/dt, y la energía que entrega (sin contar la resistencia, que solo calienta) es

**W = ∫ e·i dt = ∫ i dλ**

En el plano λ-i, donde la bobina describe su curva de magnetización (lineal, λ = L·i, si no hay saturación), W es el área entre la curva y el eje de λ. El área complementaria, entre la curva y el eje de i, se llama **coenergía**:

**W′ = ∫ λ di**

Las dos suman el rectángulo λ·i. Si la bobina es lineal, son iguales: W = W′ = ½·L·i², la energía de una bobina de siempre. Si se satura, no: la curva se tumba y la coenergía crece más que la energía.

![Dos gráficas en el plano λ-i, una encima de otra. Arriba, una curva de magnetización con saturación que sale del origen; en el punto de trabajo, con corriente i0 y flujo concatenado λ0, el área entre la curva y el eje vertical, sombreada en amarillo, es la energía W, y el área entre la curva y el eje horizontal hasta i0, sombreada en azul, es la coenergía W′. Abajo, dos curvas: la de la posición x y, por encima, la de la posición x menos dx, con la armadura más cerca; con la corriente fija en i0, la franja sombreada entre las dos curvas es el aumento de coenergía dW′, igual a F por dx.](figures/03-coenergy.svg "Energía y coenergía de un sistema magnético, y el trabajo virtual: con la corriente fija, la fuerza es lo que crece la coenergía por metro de desplazamiento")

## La fuerza por trabajos virtuales

Ahora deja que la armadura se mueva una distancia dx en el sentido de la fuerza. Tres energías cambian a la vez: la que entrega la fuente (i·dλ), la que se guarda en el campo (dW) y el trabajo mecánico (F·dx). La conservación de la energía obliga a que

**i·dλ = dW + F·dx**

Ese desplazamiento no hace falta que ocurra: basta con imaginarlo, y de ahí el nombre de **trabajo virtual**. Hay dos casos fáciles:

- **Flujo constante** (dλ = 0, como si el movimiento fuera tan rápido que la corriente no tiene tiempo de cambiar el flujo): la fuente no entrega nada, y el trabajo mecánico sale de la energía del campo, F = −∂W/∂x.
- **Corriente constante** (como con una fuente de continua y un movimiento lento): se demuestra con el mismo balance que **F = ∂W′/∂x**, la derivada de la coenergía con la corriente fija.

Las dos dan la misma fuerza (es la misma fuerza física en el mismo punto, calculada de dos formas), y la segunda es la cómoda, porque la corriente es lo que fija el circuito. Si la bobina es lineal, W′ = ½·L(x)·i², y la fuerza queda en una fórmula que vas a usar todo el capítulo:

**F = ½·i²·dL/dx**

La fuerza empuja siempre hacia donde **aumenta la inductancia**: hacia donde la reluctancia baja. Un electroimán atrae la armadura porque al cerrarse el entrehierro L sube; un núcleo de hierro se mete dentro de una bobina (el solenoide de una cerradura) porque así la inductancia crece. La armadura no «sabe» nada de imanes: se mueve hacia la posición en que el circuito magnético conduce mejor el flujo.

## La fuerza del electroimán

El electroimán del capítulo 5 es el juego de dos núcleos U 25/20/13 de ferrita N27 del capítulo 2: una U fija con la bobina de 1000 espiras y la otra U como armadura, separadas un entrehierro g en cada pata. Del capítulo 2:

**L(g) = N² / (1/AL + 2g/(µ0·A))**

Su derivada respecto a g, metida en F = ½·i²·dL/dg, se simplifica en una fórmula que no depende de la bobina sino del campo en el entrehierro:

**F = B²·A/µ0**

(B²·A/(2µ0) por cada cara del polo, y hay dos). Es la **presión magnética**: el campo tira de cada superficie de hierro con B²/(2µ0) newton por metro cuadrado. Con 1 T son 398 kPa, unas cuatro atmósferas: por eso un electroimán pequeño sujeta tanto.

La corriente la fija la bobina: con 12 V y sus 58,1 Ω (capítulo 5), 206 mA. Calcula la fuerza de las dos formas, con la derivada numérica de L y con B²·A/µ0:

```python
MU0 = 4e-7 * math.pi
N, AE, AL = 1000, 105e-6, 2500e-9
I = 12 / 58.15                                  # A: bobina del capítulo 5 a 12 V

def inductancia(g, a=AE):
    return N ** 2 / (1 / AL + 2 * g / (MU0 * a))

def fuerza(g, i=I, h=1e-8):
    """½·i²·|dL/dg|, con la derivada numérica centrada."""
    return 0.5 * i ** 2 * (inductancia(g - h) - inductancia(g + h)) / (2 * h)

g = 1e-3
b = N * I / (1 / AL + 2 * g / (MU0 * AE)) / AE
print(round(b, 4), round(fuerza(g), 4), round(b ** 2 * AE / MU0, 4))  # => 0.1263 1.3335 1.3335
for g_mm in (0.5, 1, 2, 3):
    f = fuerza(g_mm * 1e-3)
    print(g_mm, "mm:", round(f, 3), "N =", round(f / 9.81 * 1000), "g")
```

```text
0.5 mm: 5.07 N = 517 g
1 mm: 1.333 N = 136 g
2 mm: 0.342 N = 35 g
3 mm: 0.153 N = 16 g
```

Las dos formas coinciden. La fuerza cae casi con el **cuadrado del entrehierro**: al doblar g, la reluctancia casi se dobla, B baja a la mitad y B² a la cuarta parte. De 0,5 a 3 mm, la fuerza pasa de medio kilo a 16 gramos.

Esa dependencia explica el comportamiento de cualquier relé o solenoide. Para que la armadura empiece a moverse (desde su posición abierta, con mucho entrehierro), la corriente tiene que ser grande; una vez cerrada, la misma corriente da una fuerza enorme. Por eso un relé conmuta de golpe y con un clic, por eso su tensión de liberación es mucho menor que la de operación (el capítulo 15 de *Circuitos* daba un 75 % y un 10 % de la nominal para el Omron G5LE), y por eso los drivers de solenoides de las válvulas industriales o de los inyectores dan un pico de corriente para cerrar y luego bajan a una corriente de mantenimiento mucho menor (*peak and hold*).

![Dos gráficas frente al entrehierro g en cada pata, de 0,4 a 3 mm. Arriba, la fuerza de atracción con 12 V y 206 mA, en escala logarítmica de 0,1 a 20 N: baja desde unos 8 N a 0,4 mm hasta 0,15 N a 3 mm; la curva ideal, B al cuadrado por A entre µ0, y la de la corrección del borde casi coinciden. Abajo, la inductancia de la bobina, de 0 a 0,16 H: la ideal baja desde unos 0,16 H hasta 22 mH a 3 mm; la corregida queda por encima a partir de 0,6 mm, con 77 mH a 1 mm y 37 mH a 3 mm.](figures/03-force-gap.svg "Fuerza e inductancia del electroimán frente al entrehierro: la corrección del borde cambia mucho la inductancia y poco la fuerza")

## El borde y la saturación

El modelo tiene los dos límites del capítulo 2.

**El flujo se abre en el entrehierro.** Con 2 mm de aire y una cara de 8,3 mm de ancho, el flujo no cruza en un tubo recto: se abomba hacia los lados. La corrección aproximada habitual es agrandar la cara g por cada lado, (a + g)·(b + g) en lugar de a·b:

```python
A_ANCHO = 8.3e-3
B_FONDO = AE / A_ANCHO                           # fondo efectivo: los 105 mm² entre 8,3 mm

def inductancia_borde(g):
    return inductancia(g, (A_ANCHO + g) * (B_FONDO + g))

def fuerza_borde(g, i=I, h=1e-8):
    return 0.5 * i ** 2 * (inductancia_borde(g - h) - inductancia_borde(g + h)) / (2 * h)

for g_mm in (1, 2, 3):
    g = g_mm * 1e-3
    print(g_mm, round(inductancia(g) * 1e3, 1), round(inductancia_borde(g) * 1e3, 1),
          round(fuerza(g), 3), round(fuerza_borde(g), 3))
```

```text
1 64.3 77.3 1.333 1.307
2 32.6 46.5 0.342 0.325
3 21.8 36.5 0.153 0.139
```

La inductancia corregida es un 20 % mayor con 1 mm y un 67 % con 3 mm, pero la fuerza **casi no cambia** (un 2 % a 1 mm, un 9 % a 3 mm, y hacia abajo). La razón: el borde aumenta el flujo, pero lo reparte en más superficie y con menos variación al mover la armadura. Es una buena noticia para el proyecto del capítulo 5: la fuerza es menos sensible al modelo que la inductancia. Además, parte del flujo de la bobina se cierra por el aire entre las patas sin cruzar el entrehierro (la **dispersión**); suma inductancia, pero como apenas cambia con g, apenas suma fuerza.

**El hierro se satura.** Con el entrehierro cerrándose, B crece sin límite en el modelo lineal, y la fuerza con él. En la realidad, B no pasa de la saturación de la ferrita. La coenergía no necesita ningún modelo lineal: se calcula con la curva B-H real, rebanada a rebanada, y su derivada da la fuerza. Con la curva de la N27 a 25 °C del capítulo 2 (y sin la junta, para no complicar):

```python
LE = 86e-3
H_PTS = [0, 30, 60, 93, 152, 239, 449, 1200]
B_PTS = [0, 0.075, 0.25, 0.35, 0.40, 0.45, 0.48, 0.49]

def h_de_b(b):
    """H en la ferrita para una B dada; por encima de 0,49 T crece como en el aire."""
    if b >= B_PTS[-1]:
        return H_PTS[-1] + (b - B_PTS[-1]) / MU0
    for k in range(1, len(B_PTS)):
        if b <= B_PTS[k]:
            frac = (b - B_PTS[k - 1]) / (B_PTS[k] - B_PTS[k - 1])
            return H_PTS[k - 1] + frac * (H_PTS[k] - H_PTS[k - 1])
    return H_PTS[-1]

def corriente(b, g):
    """Ampère: N·i = H·le + (B/µ0)·2g."""
    return (h_de_b(b) * LE + b * 2 * g / MU0) / N

def b_de_i(i, g):
    lo, hi = 0.0, 2.0                           # bisección: corriente(b) crece con b
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if corriente(mid, g) < i else (lo, mid)
    return (lo + hi) / 2

def coenergia(i, g, rebanadas=2000):
    """W′ = λ·i − W, con W = suma de i·dλ desde cero hasta el punto de trabajo."""
    b_op = b_de_i(i, g)
    db = b_op / rebanadas
    w = sum(corriente((k + 0.5) * db, g) * N * AE * db for k in range(rebanadas))
    return N * AE * b_op * i - w

def fuerza_saturada(g, i=I, dg=1e-6):
    return (coenergia(i, g - dg) - coenergia(i, g + dg)) / (2 * dg)

for g_mm in (1.0, 0.3, 0.1):
    g = g_mm * 1e-3
    b = b_de_i(I, g)
    print(g_mm, round(b, 3), round(fuerza_saturada(g), 2), round(b ** 2 * AE / MU0, 2),
          round(fuerza(g), 1))
```

```text
1.0 0.128 1.36 1.36 1.3
0.3 0.404 13.62 13.62 13.2
0.1 0.49 20.09 20.09 87.9
```

Con 1 mm y con 0,3 mm, las tres cuentas casi coinciden (la pequeña diferencia con el modelo lineal es que la curva de la hoja tiene más permeabilidad que la µe del juego). Con 0,1 mm, el modelo lineal promete 88 N, casi 9 kg; la coenergía con saturación da **20 N**. Y fíjate en la segunda y la tercera columna: incluso saturado, la fuerza sigue siendo exactamente B²·A/µ0 con la B real del entrehierro. La fuerza la decide el campo en la superficie del polo, y la saturación lo único que hace es limitar ese campo. La fuerza máxima de un electroimán de ferrita de 105 mm² por polo es del orden de B_sat²·A/µ0 ≈ 20 N, por mucha corriente que le metas; con acero eléctrico, que se satura al triple de B, sería casi diez veces más con la misma sección.

## Par de reluctancia

En una máquina rotativa, el desplazamiento es un ángulo θ y la fuerza es un par. El mismo razonamiento da

**T = ∂W′/∂θ = ½·i²·dL/dθ**

(la segunda forma, si el sistema es lineal). Un rotor de hierro alargado, sin bobina ni imán, entre dos polos con una bobina, tiene una inductancia que depende del ángulo: máxima cuando el rotor está alineado con los polos (poco aire en el camino del flujo), mínima a 90°. Como la geometría se repite cada media vuelta, la forma más sencilla es L(θ) = L0 + L2·cos 2θ, y el par sale

**T = −i²·L2·sin 2θ**

![Un estátor con dos polos de hierro, arriba y abajo, cada uno con su bobina, y entre ellos un rotor alargado de hierro, sin bobina ni imán, girado un ángulo θ respecto al eje vertical de los polos. Una flecha curva marca el par T, que lo empuja a volver al eje de los polos. A la derecha, el texto: la inductancia es máxima con θ igual a 0 y 180 grados y mínima con 90 grados; T igual a un medio de i al cuadrado por la derivada de L respecto a θ empuja hacia la posición de mínima reluctancia.](figures/03-reluctance-rotor.svg "Par de reluctancia: el rotor de hierro se alinea con los polos porque así la inductancia es máxima")

```python
L_D, L_Q = 0.20, 0.05                            # H: rotor alineado y cruzado
L0, L2 = (L_D + L_Q) / 2, (L_D - L_Q) / 2

def l_theta(theta):
    return L0 + L2 * math.cos(2 * theta)

def par(theta, i=1.0, h=1e-6):
    return 0.5 * i ** 2 * (l_theta(theta + h) - l_theta(theta - h)) / (2 * h)

for grados in (0, 20, 45, 70, 90):
    print(grados, round(par(math.radians(grados)), 4))
```

```text
0 0.0
20 -0.0482
45 -0.075
70 -0.0482
90 0.0
```

El par es nulo alineado y cruzado, máximo a 45° (½·i²·(L_d − L_q) = 75 mN·m con 1 A) y siempre devuelve el rotor hacia la posición alineada: con el rotor a 20°, el par es negativo (hacia 0°). Fíjate en que no depende del signo de la corriente (va al cuadrado): un rotor de reluctancia se alinea igual con corriente continua que con alterna.

Si el rotor gira a velocidad constante y la corriente no cambia, el par medio en una vuelta es cero: tira hacia delante la mitad del tiempo y hacia atrás la otra mitad. Para obtener par neto hay que **cambiar la corriente al ritmo del rotor**: dar corriente solo mientras dL/dθ es positivo (la máquina de reluctancia conmutada) o hacer girar el campo a la velocidad del rotor (la síncrona de reluctancia). Los dos están en el capítulo 19, y el motor paso a paso del capítulo 25 de *Electrónica de potencia* usa este mismo par para quedarse quieto en cada paso.

## Dos devanados: el par mutuo

Casi todas las máquinas tienen dos fuentes de campo: un devanado en el estátor y otro (o unos imanes) en el rotor. Con dos bobinas, la coenergía de un sistema lineal es

**W′ = ½·L1·i1² + ½·L2·i2² + M(θ)·i1·i2**

donde M es la **inductancia mutua**, el flujo de una bobina que atraviesa la otra por amperio. Derivando con las dos corrientes fijas, el par tiene tres términos: los dos de reluctancia (si L1 o L2 dependen de θ) y el **par mutuo**, i1·i2·dM/dθ. Si las bobinas son ortogonales a 90° y alineadas a 0°, M(θ) = M·cos θ y el par mutuo es −i1·i2·M·sin θ: el rotor busca alinear su campo con el del estátor, como una brújula con el norte. Es el par principal de la máquina de continua, la de inducción, la síncrona y la de imanes. El capítulo 11 hace girar el campo del estátor, y a partir de ahí todas las máquinas de alterna son variaciones de esta idea: un campo que gira y un rotor que lo persigue.

## En la mesa: la inductancia predice la fuerza

En el capítulo 5 medirás la fuerza del electroimán con una báscula. Antes, con el generador y el osciloscopio, puedes **predecir** esa fuerza midiendo cómo cambia la inductancia con el entrehierro, y comprobar F = ½·i²·dL/dg con medidas eléctricas. La ventaja: la inductancia medida incluye todo lo que el modelo aproxima (el borde, la dispersión, la permeabilidad real de tu ferrita).

Monta las dos U con la bobina de 1000 espiras del capítulo 5, separadas por láminas de plástico del grosor de cada entrehierro (una en cada pata, o una sola que cubra las dos), y sujétalas con una goma. Del generador, una senoide de **1 kHz y 5 V de pico**, a través de una resistencia de **1 kΩ** en serie con la bobina. Canal 1 del osciloscopio en la salida del generador; canal 2, en la bobina; los dos con la masa en el extremo común de la bobina y el generador. La corriente es la tensión en la resistencia (la función matemática del osciloscopio, canal 1 menos canal 2) dividida por 1 kΩ, y |Z| = V_bobina/I. Como el hilo tiene 58 Ω, la reactancia es X = √(|Z|² − R²) y L = X/(2π·f). Para cada entrehierro, lo que deberías ver con el modelo corregido por el borde:

```python
F_ENSAYO, R_SERIE, R_BOBINA, V_GEN = 1000.0, 1000.0, 58.15, 5.0

for g_mm in (0.5, 0.75, 1.0, 1.5, 2.0, 3.0):
    l_mod = inductancia_borde(g_mm * 1e-3)
    z_bob = complex(R_BOBINA, 2 * math.pi * F_ENSAYO * l_mod)
    i_pico = V_GEN / abs(R_SERIE + z_bob)
    print(f"{g_mm} mm: L = {l_mod * 1e3:.1f} mH, bobina {abs(z_bob) * i_pico:.2f} V,"
          f" resistencia {R_SERIE * i_pico:.2f} V")
```

```text
0.5 mm: L = 137.4 mH, bobina 3.17 V, resistencia 3.66 V
0.75 mm: L = 97.6 mH, bobina 2.52 V, resistencia 4.09 V
1.0 mm: L = 77.3 mH, bobina 2.10 V, resistencia 4.29 V
1.5 mm: L = 56.8 mH, bobina 1.62 V, resistencia 4.48 V
2.0 mm: L = 46.5 mH, bobina 1.36 V, resistencia 4.55 V
3.0 mm: L = 36.5 mH, bobina 1.09 V, resistencia 4.62 V
```

(Las dos tensiones no suman los 5 V porque están desfasadas: se suman como fasores, capítulo 21 de *Circuitos*). Con unos pocos miliamperios, el núcleo trabaja muy lejos de la saturación, así que la L medida es la de pequeña señal, la misma que con los 206 mA del electroimán siempre que B no pase de unos 0,3 T (con 0,5 mm o más, no pasa). Los valores son del modelo corregido; espera un ±25 % sobre ellos, y probablemente por encima, por la dispersión que el modelo no tiene.

Con tus L medidas, la fuerza entre dos entrehierros vecinos es ½·I²·ΔL/Δg. Por ejemplo, entre 1 y 1,5 mm, con los valores del modelo:

```python
dl = inductancia_borde(1.0e-3) - inductancia_borde(1.5e-3)
f_pred = 0.5 * I ** 2 * dl / 0.5e-3
print(round(f_pred, 3), round(fuerza_borde(1.25e-3), 3))  # => 0.874 0.84
```

La diferencia finita entre 1 y 1,5 mm da 0,87 N, algo más que la fuerza en el punto medio (0,84 N): con una curva tan empinada como 1/g², la pendiente media de un tramo no es exactamente la del centro. Usa pasos pequeños (0,25 mm) o, mejor, ajusta una curva a tus medidas de L(g) y derívala. La dispersión suma inductancia casi constante y no cambia ΔL, así que la fuerza predicha es mejor que la inductancia predicha. Apunta la predicción: el capítulo 5 la pondrá a prueba.

## Avería

Un compañero hace esta práctica con unas galgas de taller para fijar el entrehierro. Mide 1,32 H con «0,5 mm», 1,25 H con «1 mm» y 1,19 H con «2 mm», casi diez veces lo esperado y sin apenas cambio. La bobina mide 58 Ω, y con las dos U juntas, sin nada en medio, mide 2,4 H.

<details class="ej" markdown="1">
<summary>¿Qué pasa con su montaje?</summary>

Las galgas de taller son de **acero**: un material magnético, con una permeabilidad de cientos. En lugar de aire, ha llenado el entrehierro de hierro. El flujo cruza la galga casi tan bien como la ferrita, y la reluctancia que ve es la de las finísimas capas de aire entre la galga y las caras de la ferrita. Con la inductancia medida se calcula el entrehierro de aire equivalente:

```python
for l_med in (1.32, 1.25, 1.19):
    g_eq = (N ** 2 / l_med - 1 / AL) * MU0 * AE / 2
    print(l_med, round(g_eq * 1e6, 1), "µm de aire por pata")
```

```text
1.32 23.6 µm de aire por pata
1.25 26.4 µm de aire por pata
1.19 29.1 µm de aire por pata
```

Unas 25 micras, casi lo mismo con cualquier galga: lo que mide es el contacto imperfecto, no el grosor de la galga. El dato de las dos U juntas (2,4 H, dentro de la tolerancia de 2,5 H de la hoja) confirma que la bobina y el núcleo están bien. La solución es usar separadores **no magnéticos**: plástico (láminas de poliéster o de PVC medidas con el calibre), papel medido o galgas de latón. Una prueba rápida antes de usar un separador: acércale un imán; si se pega, no sirve.

Es la misma lección que la del capítulo 2 al revés: el entrehierro manda porque el aire tiene una permeabilidad dos mil veces menor que la ferrita. Si lo que pones en el hueco no es «aire» magnéticamente, no hay entrehierro.
</details>

## Resumen

- **F = B·I·l** sobre un conductor con corriente en un campo, y **e = B·l·v** en un conductor que se mueve: las dos caras de la fuerza de Lorentz. Por eso la constante de par y la de tensión de una máquina de continua son la misma k.
- Energía W = ∫i·dλ y coenergía W′ = ∫λ·di; iguales (½·L·i²) si no hay saturación.
- **Trabajo virtual**: con la corriente fija, F = ∂W′/∂x; en un sistema lineal, **F = ½·i²·dL/dx**. La fuerza va hacia donde aumenta la inductancia.
- En un electroimán, **F = B²·A/µ0** (presión magnética B²/(2µ0) en cada cara): cae casi como 1/g². Con 12 V, el del libro da unos 517 g con 0,5 mm y 16 g con 3 mm.
- El borde cambia mucho la inductancia y poco la fuerza; la saturación limita la fuerza a B_sat²·A/µ0 (unos 20 N en el núcleo del libro).
- **Par de reluctancia**: T = ½·i²·dL/dθ, independiente del signo de la corriente; necesita conmutar la corriente al ritmo del rotor para dar par medio. El **par mutuo** i1·i2·dM/dθ es el de casi todas las máquinas.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué un relé necesita más corriente para cerrar que para mantenerse cerrado? Calcula con el electroimán del libro qué corriente da la misma fuerza (0,34 N, la de 2 mm con 206 mA) con solo 0,2 mm de entrehierro.</summary>

La fuerza crece con i² y cae casi con 1/g². Cerrado, el entrehierro es pequeño y la misma fuerza se consigue con mucha menos corriente. Como F ∝ i², la corriente necesaria escala con la raíz del cociente de fuerzas:

```python
f_objetivo = fuerza(2e-3)
i_mant = I * math.sqrt(f_objetivo / fuerza(0.2e-3))
print(round(f_objetivo, 3), round(i_mant * 1000, 1), "mA")  # => 0.342 23.1 mA
print(round(b_de_i(i_mant, 0.2e-3), 3))  # => 0.065
```

Con 0,2 mm basta con 23 mA, nueve veces menos (y con unos 0,07 T en el núcleo, lejos de la saturación, así que el modelo lineal vale). Es el principio de los drivers *peak and hold*: corriente alta para cerrar la armadura y, una vez cerrada, una corriente de mantenimiento pequeña, que ahorra energía y calor. Un relé o una válvula alimentados siempre a su tensión nominal consumen muchas veces lo que necesitan para mantenerse.
</details>

<details class="ej" markdown="1">
<summary>2. Si alimentas el electroimán a 24 V en lugar de 12, ¿cuánto crece la fuerza con 1 mm? ¿Y con 0,2 mm? ¿Qué pasa con la bobina?</summary>

Con el doble de tensión, el doble de corriente (413 mA). En la zona lineal, la fuerza crece con i²: el cuádruple. Con poco entrehierro, la saturación lo impide:

```python
for g_mm in (1.0, 0.2):
    g = g_mm * 1e-3
    print(g_mm, round(fuerza_saturada(g, I), 2), round(fuerza_saturada(g, 2 * I), 2))
```

```text
1.0 1.36 5.47
0.2 19.43 20.25
```

Con 1 mm, la fuerza se cuadruplica (de 1,36 a 5,47 N; B llega a 0,25 T, todavía por debajo del codo). Con 0,2 mm, el núcleo ya estaba saturado a 12 V y la fuerza solo sube un 4 %. Y la bobina disiparía 24²/58 ≈ 9,9 W en lugar de 2,5 W: cuatro veces más calor, que una bobina de ese tamaño no aguanta mucho tiempo. Doblar la tensión de un electroimán es una mala idea salvo para el pico de cierre de un *peak and hold*.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: revisas el firmware de un cierre electromagnético de una puerta que una IA ha escrito. Para «ahorrar energía», el código reduce la corriente de la bobina un 50 % en cuanto la puerta se cierra. El fabricante del cierre da 2000 N de fuerza de retención a la corriente nominal. ¿Cuánta fuerza queda?</summary>

Depende de si el núcleo está saturado a la corriente nominal. Si el cierre trabaja en la zona lineal, la fuerza cae con i²: la cuarta parte, 500 N, y la puerta se abre con un empujón fuerte. Si está diseñado para trabajar saturado con la armadura pegada (lo habitual en un cierre de retención, que busca la máxima fuerza por superficie), la caída es mucho menor, como en el ejercicio anterior al revés. Con la curva de la N27 y un entrehierro residual de 0,02 mm como ejemplo:

```python
g_res = 0.02e-3
f_100 = fuerza_saturada(g_res, I)
f_50 = fuerza_saturada(g_res, I / 2)
print(round(f_100, 2), round(f_50, 2), f"{f_50 / f_100:.0%}")  # => 20.17 19.87 98%
```

En el núcleo del libro, con la armadura pegada, la mitad de la corriente conserva el 98 % de la fuerza. Pero no puedes saber cuál es el caso de ese cierre sin datos: la reducción es razonable solo si el fabricante la permite (muchos cierres traen un modo de bajo consumo con su fuerza garantizada) o si la mides con la puerta cerrada. Lo que no se debe aceptar es un cambio así sin un número que lo respalde: es una función de seguridad, y la fuerza de un electroimán no es proporcional a la corriente en ningún caso (es i² en lo lineal y casi constante en saturación).
</details>
