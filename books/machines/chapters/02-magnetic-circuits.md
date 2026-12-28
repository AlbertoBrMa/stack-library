# Circuitos magnéticos

En el capítulo 15 de *Circuitos* viste que una corriente crea un campo magnético y que un campo que cambia induce una tensión, y en el capítulo 4 de *Electrónica de potencia* que una bobina de potencia guarda su energía en un entrehierro y se satura si le pides demasiada corriente. Allí bastaba con L y con una corriente de saturación de la hoja. Para diseñar o entender una máquina hace falta ir un paso más abajo: calcular cuánto flujo crea un devanado en un núcleo con una forma dada, dónde se guarda la energía, cuándo se satura el hierro y cuánto se calienta.

La herramienta es el **circuito magnético**: una analogía con la ley de Ohm que convierte un problema de campos en tres dimensiones en una cuenta de resistencias en serie. Al terminar el capítulo sabrás de dónde sale (la ley de Ampère), calcularás la inductancia del electroimán que construirás en el capítulo 5, entenderás por qué el entrehierro manda, leerás una curva B-H y sabrás de dónde salen las pérdidas en el hierro. En la mesa trazarás la curva B-H del núcleo con el osciloscopio.

## H, B y el flujo

Un campo magnético se describe con dos vectores, y conviene no confundirlos:

- La **intensidad de campo magnético H**, en amperios por metro (A/m), es lo que «empujan» las corrientes. Depende solo de las corrientes y de la geometría, no del material.
- La **densidad de flujo magnético B**, en teslas (T), es lo que se mide: la que hace fuerza sobre una corriente y la que induce tensión cuando cambia.

En el vacío (y, con muy buena aproximación, en el aire, el cobre o el plástico) los dos son proporcionales: B = µ0·H, con la **permeabilidad del vacío** µ0 = 4π·10⁻⁷ H/m. En un material magnético, B = µ·H = µr·µ0·H, donde la **permeabilidad relativa** µr vale 1 en el aire, unos 2000 en una ferrita de potencia y varios miles en un acero eléctrico… mientras no se sature, porque µ no es una constante del material, sino la pendiente de su curva B-H, que se tumba al saturarse.

El **flujo magnético** Φ, en webers (Wb), es la cantidad de B que atraviesa una superficie. Si B es uniforme y perpendicular a una sección A, Φ = B·A. Si una bobina de N espiras abraza todo ese flujo, su **flujo concatenado** es λ = N·Φ, y es la magnitud que aparece en la ley de Faraday: la tensión inducida en la bobina es e = dλ/dt.

Una matemática que vas a usar: un **vector** es una flecha con tamaño y dirección, que en el plano se escribe con dos componentes (Hx, Hy). El **producto escalar** de dos vectores, H·dl = Hx·dlx + Hy·dly, es el tamaño de uno por la parte del otro que va en su misma dirección: si H es paralelo al tramo dl, vale |H|·|dl|; si es perpendicular, cero.

## La ley de Ampère

La ley de Ampère dice cuánto H crean unas corrientes. Elige un camino cerrado cualquiera; pártelo en tramos pequeños dl; en cada tramo, multiplica escalarmente H por dl, y súmalo todo alrededor del camino. El resultado es la corriente total que atraviesa el camino:

**∮ H·dl = I_encerrada**

El símbolo ∮ es solo eso: «suma de los productos a lo largo de un camino cerrado», cuando los tramos se hacen infinitamente pequeños (una integral de línea). Si el camino abraza una bobina de N espiras con corriente i, la corriente encerrada es N·i: por eso el campo depende de «amperios-vuelta».

![Dos caminos cerrados alrededor de un cable recto, visto de frente, por el que la corriente I sale del papel. A la izquierda, un círculo de radio r centrado en el cable: el campo H es tangente al círculo en todos sus puntos, con el mismo tamaño, y gira en sentido antihorario; H por 2πr es igual a I. A la derecha, un cuadrado descentrado que también encierra el cable: en el punto medio de cada lado hay una flecha de H, perpendicular a la línea que va al cable y más larga en los lados más cercanos; la suma de H por dl a lo largo del cuadrado también da I.](figures/02-ampere-loop.svg "La ley de Ampère: el camino da igual; la suma de H·dl a su alrededor es la corriente que encierra")

Alrededor de un cable recto, por simetría, H es tangente a los círculos centrados en el cable y vale lo mismo en todo el círculo: la suma es H·2πr = I, y H = I/(2πr). Lo interesante es que **la forma del camino no importa**. Compruébalo sumando a mano, en un cuadrado descentrado, con el campo del cable en cada punto:

```python
import math

def h_cable(i, x, y, x0=0.0, y0=0.0):
    """Campo H (Hx, Hy) de un cable recto en (x0, y0) con corriente i saliendo del papel."""
    dx, dy = x - x0, y - y0
    d2 = dx * dx + dy * dy
    return -i * dy / (2 * math.pi * d2), i * dx / (2 * math.pi * d2)

def circulacion(i, vertices, x0, y0, tramos=4000):
    """Suma de H·dl a lo largo del polígono cerrado de vértices dados (sentido antihorario)."""
    total = 0.0
    for (xa, ya), (xb, yb) in zip(vertices, vertices[1:] + vertices[:1]):
        dlx, dly = (xb - xa) / tramos, (yb - ya) / tramos
        for k in range(tramos):
            x, y = xa + (k + 0.5) * dlx, ya + (k + 0.5) * dly    # centro de cada tramo
            hx, hy = h_cable(i, x, y, x0, y0)
            total += hx * dlx + hy * dly
    return total

cuadrado = [(0.0, 0.0), (0.24, 0.0), (0.24, 0.24), (0.0, 0.24)]     # 24 cm de lado
print(round(circulacion(5.0, cuadrado, 0.07, 0.09), 6))  # => 5.0
print(round(circulacion(5.0, cuadrado, 0.40, 0.09), 6) + 0.0)  # => 0.0
```

Con el cable dentro del cuadrado (en un punto cualquiera), la suma da los 5 A de la corriente; con el cable fuera, da cero: lo que se suma en un lado se resta en el otro. Esta independencia del camino es lo que hace útil la ley: en un núcleo eliges el camino por el centro del hierro, donde H es casi uniforme, y el cálculo se vuelve aritmética.

La otra ley que necesitas es la **conservación del flujo**: las líneas de B no empiezan ni acaban en ninguna parte, así que el flujo que entra en una pieza sale por algún sitio. En un núcleo sin ramificaciones, el mismo Φ recorre todo el camino, como la corriente en un circuito en serie.

## El circuito magnético

Toma un núcleo de sección A y longitud media l, con una bobina de N espiras, y un entrehierro de longitud g en el camino. Aplica Ampère por el camino medio: H es casi uniforme en el hierro (H_fe) y en el aire (H_g), así que la suma es

**N·i = H_fe·l + H_g·g**

Como el flujo es el mismo en todo el camino, B = Φ/A en los dos sitios (si el entrehierro es corto, el flujo no se abre mucho). Con H = B/µ en cada material:

**N·i = Φ·(l/(µ·A) + g/(µ0·A))**

Tiene la forma de la ley de Ohm, y de ahí la analogía: la **fuerza magnetomotriz** (fmm) F = N·i, en amperios-vuelta, hace el papel de la tensión; el flujo Φ, el de la corriente; y cada tramo tiene una **reluctancia** R = l/(µ·A), en amperios-vuelta por weber (A/Wb, o H⁻¹), que hace el de la resistencia. Las reluctancias en serie se suman y las que están en paralelo se combinan como las resistencias.

![A la izquierda, un núcleo en U con las patas hacia abajo y, debajo, una barra separada de las patas por un entrehierro g; una bobina de N espiras abraza la pata izquierda, dibujada en corte, con la corriente entrando en el papel por fuera y saliendo por dentro. Una línea discontinua con flechas marca el camino medio del flujo por el centro de las patas, el yugo y la barra, de longitud l y sección A. A la derecha, el circuito magnético equivalente: una fuente de fuerza magnetomotriz N·i en serie con la reluctancia del hierro y la reluctancia del entrehierro; la flecha del flujo Φ recorre el circuito. Debajo, la ecuación: fmm igual a Φ por la suma de las dos reluctancias.](figures/02-gapped-core.svg "Un núcleo con entrehierro y su circuito magnético: la fmm se reparte entre las reluctancias como la tensión entre resistencias")

La inductancia sale directamente: L = λ/i = N·Φ/i, y con Φ = N·i/R_total,

**L = N²/R_total**

Es lo que las hojas de los núcleos llaman **AL**, la inductancia por espira al cuadrado: AL = 1/R. Pasa a números con el núcleo del electroimán del capítulo 5: un juego de dos núcleos de ferrita **U 25/20/13** de material N27 de TDK (antes EPCOS), referencia B67352A0001X127. Según su hoja, el juego tiene una longitud magnética efectiva le = 86 mm, una sección efectiva Ae = 105 mm² y, con las dos U juntas y sin entrehierro, AL = 2500 nH (+30/−20 %), que equivale a una permeabilidad efectiva µe = 1630. Con una bobina de 1000 espiras:

```python
MU0 = 4e-7 * math.pi
N = 1000
AE, LE, AL = 105e-6, 86e-3, 2500e-9      # hoja de la U 25/20/13 de N27

r_hierro = 1 / AL                         # reluctancia del juego cerrado, A/Wb
print(round(r_hierro))  # => 400000
print(round(LE / (1630 * MU0 * AE)))  # => 399863

def r_entrehierro(g):
    """Dos entrehierros de g (uno en cada pata) con la sección de la cara del polo."""
    return 2 * g / (MU0 * AE)

def inductancia(g):
    return N ** 2 / (r_hierro + r_entrehierro(g))

print(round(inductancia(0.0), 3), "H")  # => 2.5 H
print(round(inductancia(0.5e-3), 4), "H")  # => 0.1253 H
```

Cerrado, el juego da 2,5 H con 1000 espiras. Separando las dos U medio milímetro (con un plástico de 0,5 mm entre las caras de cada pata), la inductancia cae a 0,125 H: **veinte veces menos**, por un hueco que es el 1,2 % del camino magnético. Fíjate en que el flujo cruza el aire dos veces, una por pata: el entrehierro total son 2g.

## El entrehierro manda

Con medio milímetro, ¿qué parte de la fmm se gasta en cada tramo? Como en un divisor de tensión, en proporción a las reluctancias:

```python
r_g = r_entrehierro(0.5e-3)
print(round(r_g))  # => 7578807
print(f"{r_g / (r_hierro + r_g):.1%}")  # => 95.0%

# La permeabilidad de la ferrita tiene una tolerancia de ±25 %. ¿Cuánto cambia L?
for factor in (0.75, 1.0, 1.25):
    print(factor, round(N ** 2 / (r_hierro / factor + r_g), 4))
```

```text
0.75 0.1233
1.0 0.1253
1.25 0.1266
```

El 95 % de la fmm se gasta en empujar el flujo a través de un milímetro de aire, y solo el 5 % en los 86 mm de ferrita. Dos consecuencias que verás una y otra vez:

- **El entrehierro fija la inductancia.** Un ±25 % en la permeabilidad de la ferrita (que cambia de un lote a otro y con la temperatura) mueve L menos de un 2 %. Por eso las bobinas de potencia y los transformadores de los convertidores *flyback* llevan entrehierro aunque eso les baje la inductancia: la hacen predecible.
- **La energía se guarda en el aire.** La energía magnética es ½·Φ²·R en cada tramo (como ½·I²·R sería la potencia en una resistencia, aquí es energía), así que se reparte como las reluctancias: el 95 % está en el entrehierro. Es la idea del capítulo 1, ahora con números, y la base del cálculo de fuerzas del capítulo 3.

En una máquina rotativa el entrehierro es inevitable (el rotor tiene que girar) y se hace tan pequeño como se pueda: cada décima de milímetro de más pide más corriente magnetizante, y en un motor de inducción eso empeora el factor de potencia (capítulo 13).

El modelo tiene dos límites que conviene tener presentes. Con entrehierros grandes, el flujo se **abre** al cruzar el aire (el *fringing*): ocupa más sección que la cara del polo, la reluctancia del entrehierro es menor que g/(µ0·A) y la inductancia, mayor. Una corrección habitual y aproximada es agrandar la cara del polo g por cada lado. Y parte del flujo de la bobina se cierra por el aire sin pasar por el entrehierro (el **flujo de dispersión**). El capítulo 3 los cuantifica para el electroimán.

## La curva B-H y la saturación

¿Por qué el hierro, la ferrita o el níquel concentran el flujo? Porque están formados por **dominios magnéticos**: regiones de micras donde los momentos magnéticos de los átomos están alineados. Sin campo exterior, los dominios apuntan en todas direcciones y se anulan. Un H pequeño hace crecer los dominios orientados a favor a costa de los demás, y el material aporta muchísimo más B del que daría el aire: µr de miles. Cuando casi todos los dominios están alineados, ya no queda nada que alinear: el material está **saturado**, y a partir de ahí B solo crece al ritmo del aire, µ0·H.

![Gráfica de B en teslas frente a H en amperios por metro, de 0 a 1200 A/m, con dos curvas de magnetización de la ferrita N27. La de 25 °C sube casi en vertical hasta unos 0,35 T con menos de 100 A/m, se dobla hacia 0,45 T a unos 240 A/m y sigue casi plana hasta 0,49 T a 1200 A/m. La de 100 °C sube igual al principio, pero se dobla antes y se queda en unos 0,41 T. Una línea discontinua casi pegada al eje horizontal es la del aire, B igual a µ0 por H, que solo llega a 1,5 mT a 1200 A/m. Un rótulo indica que la pendiente de la curva es µ.](figures/02-bh-n27.svg "Curvas de magnetización de la ferrita N27, leídas de la hoja: a partir de 0,4 T la pendiente se hunde")

La hoja del material N27 de EPCOS (hoy TDK) da los números de la figura: permeabilidad inicial µi = 2000 (±25 %), densidad de flujo con 1200 A/m de **500 mT a 25 °C** y **410 mT a 100 °C**, y un campo coercitivo de 23 A/m. Las curvas de la figura son una lectura aproximada de las de la hoja, a 10 kHz. Dos cosas que llaman la atención:

- La ferrita se satura pronto: hacia 0,4–0,5 T. Un acero eléctrico, mucho más tarde. El acero de chapa magnética **M400-50A** (0,50 mm de grosor, el «400» son 4,00 W/kg de pérdidas máximas a 1,5 T y 50 Hz), según la norma EN 10106 garantiza al menos 1,53 T con 2500 A/m, 1,63 T con 5000 A/m y 1,73 T con 10.000 A/m. Por eso las máquinas y los transformadores de 50 Hz son de acero, que admite el triple de B (y, con él, el triple de flujo por la misma sección), y las bobinas de los convertidores de 100 kHz son de ferrita, que pierde muchísimo menos a alta frecuencia.
- La saturación de la ferrita **baja con la temperatura**. Una bobina que funciona en frío puede saturarse al calentarse: es una avería clásica de las fuentes conmutadas.

En un circuito magnético con entrehierro, la saturación la decide B en el hierro: como Φ = N·i/R_total y la reluctancia del entrehierro domina, B crece casi en proporción a la corriente hasta llegar al codo de la curva, y a partir de ahí la inductancia se hunde. El simulador lo enseña con el modelo `core` de XSPICE, que ngspice trae: un elemento magnético cuya «tensión» es la fmm y cuya «corriente» es el flujo, con una curva B-H por tramos. El devanado lo pone el elemento `lcouple`, que convierte la corriente de la bobina en fmm (N·i) y la variación del flujo en tensión (N·dΦ/dt): exactamente las leyes de Ampère y Faraday. Las reluctancias, como el entrehierro, son resistencias del lado magnético.

El ensayo es el de la práctica de este capítulo: el generador de funciones, con 10 V de pico y su resistencia interna de 50 Ω, alimenta la bobina de 1000 espiras (58 Ω, como calcularás en el capítulo 5) en serie con una resistencia de 10 Ω para medir la corriente, sobre el juego de dos U cerrado. La curva es la de la figura a 25 °C; la junta entre las dos U, que nunca es perfecta, se modela con una reluctancia de 72.000 A/Wb (la que falta para pasar de la permeabilidad del material, 2000, a la efectiva del juego, 1630: unas micras de aire). Con 50 Hz y con 20 Hz:

```spice
Saturacion del juego de dos U 25/20/13 a 20 Hz y a 50 Hz
.model bob lcouple(num_turns=1000)
.model n27 core(mode=1 area=105e-6 length=0.086
+ H_array=[-1200 -449 -239 -152 -93 -60 -30 0 30 60 93 152 239 449 1200]
+ B_array=[-0.49 -0.48 -0.45 -0.40 -0.35 -0.25 -0.075 0 0.075 0.25 0.35 0.40 0.45 0.48 0.49])
* 20 Hz: generador de 50 ohmios, bobina de 58 y resistencia de medida de 10
V1 g1 0 SIN(0 10 20)
Rgen g1 b1 50
Rcu b1 s1 58
Rsh s1 x1 10
a1 (x1 0) (m1 0) bob
Vf1 m1 m2 0
Rj1 m2 m3 72k
a2 m3 0 n27
* 50 Hz, el mismo circuito
V2 g2 0 SIN(0 10 50)
Rgen2 g2 b2 50
Rcu2 b2 s2 58
Rsh2 s2 x2 10
a3 (x2 0) (n1 0) bob
Vf2 n1 n2 0
Rj2 n2 n3 72k
a4 n3 0 n27
.control
tran 20u 200m
meas tran i20 max i(V1) from=100m to=200m
meas tran i50 max i(V2) from=100m to=200m
meas tran f20 max i(Vf1) from=100m to=200m
meas tran f50 max i(Vf2) from=100m to=200m
let b20 = f20 / 105e-6
let b50 = f50 / 105e-6
print i20  $ => 81,5 mA
print i50  $ => 8,89 mA
print b20  $ => 0,486 T
print b50  $ => 0,306 T
.endc
.end
```

La fuente de 0 V `Vf1` del lado magnético está para medir el flujo: la «corriente» que la atraviesa es Φ. A 50 Hz, el núcleo llega a 0,31 T, por debajo del codo, y la corriente de pico es de **8,9 mA**. A 20 Hz, el flujo tiene que crecer 2,5 veces más para inducir la misma tensión (e = N·dΦ/dt, y con menos frecuencia, dΦ/dt es menor para la misma amplitud): el núcleo llega a 0,49 T, en plena saturación, y la corriente se dispara a **81,5 mA**, nueve veces más con solo 2,5 veces menos frecuencia. La corriente ya no es senoidal: es casi nula durante la mayor parte del ciclo y tiene un pico agudo cuando el núcleo se satura. Es lo que le pasa a un transformador de red alimentado con más tensión de la nominal, o con 50 Hz cuando se diseñó para 60.

La relación entre tensión y flujo de pico, para una tensión senoidal, se usa tanto que tiene nombre: es la **ecuación del transformador**. Si λ = N·A·B_p·sin(ωt), su derivada tiene un pico de N·A·B_p·ω, y su valor eficaz es

**V_ef = 4,44·f·N·A·B_p**

(4,44 es 2π/√2). Sirve para saber, antes de conectar nada, si un núcleo se saturará:

```python
def b_pico(v_ef, f, n=1000, area=AE):
    return v_ef / (4.44 * f * n * area)

print(round(b_pico(4.6, 20), 3), round(b_pico(4.6, 50), 3))  # => 0.493 0.197
```

## Histéresis

Al bajar el campo, los dominios no vuelven exactamente por donde vinieron: parte de las paredes entre dominios se quedan enganchadas en las imperfecciones del material. La curva de bajada va por encima de la de subida, y el material describe un **ciclo de histéresis**.

![Gráfica de B frente a H con la forma típica de un ciclo de histéresis, en unidades arbitrarias. Dos ramas en forma de S: la de subida, a la derecha, y la de bajada, a la izquierda; arriba y abajo se juntan en la saturación. La rama de bajada corta el eje vertical en la remanencia Br, por encima de cero, y el eje horizontal en menos Hc; la de subida lo corta en Hc. Una curva discontinua que sale del origen entre las dos ramas es la curva de primera imanación. Debajo, una nota: el área del ciclo es la energía perdida por ciclo y por metro cúbico.](figures/02-hysteresis-loop.svg "Forma típica de un ciclo de histéresis: la remanencia, el campo coercitivo y la energía perdida, que es el área")

Dos puntos del ciclo tienen nombre: la **remanencia** Br, la B que queda con H = 0, y el **campo coercitivo** Hc, el H que hace falta para devolver B a cero. Según esos dos valores, los materiales se dividen en dos familias:

- **Blandos**: Hc pequeño, ciclo estrecho. Se imanan y desiman con poco esfuerzo y pierden poco en cada ciclo: aceros eléctricos, ferritas de potencia (los 23 A/m de la N27), aleaciones de níquel. Son los núcleos de bobinas, transformadores y máquinas.
- **Duros**: Hc enorme, de cientos de miles de A/m. Una vez imanados, mantienen su B aunque se les oponga un campo: son los **imanes permanentes** de neodimio o ferrita de los motores brushless (capítulo 18).

El área del ciclo tiene un significado físico preciso: es la **energía que se pierde en calor por ciclo y por metro cúbico** de material (el trabajo de mover las paredes de los dominios). Por eso las pérdidas por histéresis crecen en proporción a la frecuencia: cada ciclo cuesta la misma energía, y a 100 kHz hay dos mil veces más ciclos por segundo que a 50 Hz.

## Corrientes de Foucault y chapas

El hierro conduce la electricidad. Un flujo que varía dentro de una pieza de hierro induce tensiones en ella (Faraday no distingue entre un devanado y un trozo de metal), y esas tensiones hacen circular corrientes en lazos cerrados dentro del propio hierro: las **corrientes de Foucault**. Calientan el núcleo sin hacer nada útil y, por Lenz, se oponen al flujo que las crea.

La solución es cortarles el camino: el núcleo se hace con **chapas** finas aisladas entre sí, paralelas al flujo. Cada chapa solo deja circular lazos estrechos, de poca tensión y mucha resistencia. Para una chapa de grosor d, en un flujo senoidal de pico B_p y frecuencia f, la potencia por unidad de volumen que se lleva el modelo clásico de corrientes de Foucault es

**P_F = π²·f²·d²·B_p² / (6·ρ)**

donde ρ es la resistividad del material. Crece con el **cuadrado** del grosor y de la frecuencia. La SIWATT M400-50A HP de SIJ Acroni, una chapa comercial de ese grado, da en su hoja una resistividad típica de 33,4·10⁻⁸ Ω·m, una densidad de 7,76 kg/dm³ y unas pérdidas típicas a 50 Hz de 1,61 W/kg a 1,0 T y 3,65 W/kg a 1,5 T (con 4,00 W/kg garantizados como máximo):

```python
def foucault_w_kg(f, b_p, d, rho=33.4e-8, densidad=7760):
    """Pérdidas clásicas por corrientes de Foucault en una chapa, W/kg."""
    return math.pi ** 2 * f ** 2 * d ** 2 * b_p ** 2 / (6 * rho) / densidad

print(round(foucault_w_kg(50, 1.5, 0.50e-3), 2))  # => 0.89
print(round(foucault_w_kg(50, 1.5, 0.35e-3), 2))  # => 0.44
print(round(foucault_w_kg(50, 1.5, 10e-3)))  # => 357
print(round(foucault_w_kg(400, 1.5, 0.50e-3), 1))  # => 57.1
```

En la chapa de 0,5 mm, las corrientes de Foucault clásicas son 0,89 W/kg de los 3,65 medidos: el resto es histéresis y lo que se llama «pérdidas en exceso» (las corrientes que se concentran alrededor de las paredes de los dominios al moverse, que el modelo clásico no ve). Con chapa de 0,35 mm, la mitad. Con un bloque macizo de 10 mm, cientos de vatios por kilo: un transformador de hierro macizo se pondría al rojo. Y a 400 Hz, la frecuencia de las redes de los aviones o la de un motor que gira a 12.000 rpm con dos pares de polos, la misma chapa de 0,5 mm perdería 57 W/kg solo por Foucault: los motores rápidos de los coches eléctricos usan chapas de 0,2–0,3 mm.

Las ferritas resuelven el problema de otra forma: son cerámicas, con una resistividad enorme (la hoja de la N27 da 3 Ω·m, unos diez millones de veces la del acero eléctrico). Las corrientes de Foucault casi no existen, y por eso trabajan a cientos de kilohercios. A cambio, se saturan con la tercera parte de B.

## Pérdidas en el hierro: Steinmetz

Histéresis, Foucault y exceso juntas son las **pérdidas en el hierro**. Para calcularlas no se usan los modelos físicos de cada mecanismo, sino una fórmula empírica que se ajusta a las medidas del fabricante, la **ecuación de Steinmetz**:

**P = k·f^α·B_p^β**

con α entre 1 (histéresis pura) y 2 (Foucault puro) y β entre 2 y 3. Los exponentes salen de dos puntos de la hoja, porque el cociente de dos pérdidas elimina k:

```python
def exponente(p1, p2, x1, x2):
    """Exponente de una ley potencial P ∝ x^n que pasa por dos puntos."""
    return math.log(p2 / p1) / math.log(x2 / x1)

beta = exponente(1.61, 3.65, 1.0, 1.5)       # M400-50A, a 50 Hz
alfa = exponente(155, 920, 25e3, 100e3)      # N27, 200 mT y 100 °C (kW/m³)
print(round(beta, 2), round(alfa, 2))  # => 2.02 1.28
k = 1.61 / 1.0 ** beta                       # W/kg a 50 Hz y 1 T
print(round(k * 1.2 ** beta, 2))  # => 2.33
```

Para la chapa, β ≈ 2: las pérdidas crecen con el cuadrado de la densidad de flujo, así que trabajar a 1,2 T en lugar de 1,5 T las baja de 3,65 a unos 2,3 W/kg. Para la ferrita entre 25 y 100 kHz, α ≈ 1,3: algo más que proporcional a la frecuencia. Los exponentes valen en el rango donde se ajustaron; fuera de él, la ley se aparta de la realidad, y por eso los fabricantes de ferritas dan curvas para cada frecuencia y temperatura.

En una máquina, las pérdidas en el hierro dependen de la tensión (que fija el flujo, por la ecuación del transformador) y de la frecuencia, y casi nada de la carga. Por eso un transformador consume lo mismo en vacío que cargado, y por eso hay variadores que, con poca carga, reducen el flujo del motor para ahorrar.

## En la mesa: la curva B-H del núcleo

Vas a dibujar en el osciloscopio el ciclo B-H del juego de dos U 25/20/13 de N27, el núcleo del electroimán del capítulo 5. Bobina ya el devanado de 1000 espiras de hilo esmaltado de 0,15 mm en una pata, como explica ese capítulo, y otro de 100 espiras del mismo hilo en la otra pata (el devanado de medida). Junta las dos U con una goma elástica, cara contra cara, limpias y sin nada entre ellas.

!!! nota "Seguridad"
    Todo funciona con el generador de funciones: 10 V de pico como mucho. Ninguna parte del montaje se conecta a la red.

El montaje: el generador alimenta el devanado de 1000 espiras a través de una resistencia de medida de **10 Ω**; la tensión en ella es proporcional a la corriente y, por Ampère, a H. El devanado de 100 espiras da una tensión proporcional a dΦ/dt, que un **integrador RC** (100 kΩ en serie y 1 µF de película a masa; la salida es la tensión del condensador) convierte en una tensión proporcional a Φ y, por tanto, a B. Con el osciloscopio en modo **XY**, la resistencia de 10 Ω en el canal X y el condensador en el canal Y, el punto dibuja el ciclo. Las dos masas del osciloscopio van al extremo de masa de la resistencia de 10 Ω y del condensador, que deben ser el mismo nudo: conecta a masa el extremo de la resistencia que no va al devanado y el extremo del devanado de medida que no va al integrador.

Las escalas salen de Ampère y de Faraday:

```python
R_SH, N1, N2 = 10.0, 1000, 100
R_INT, C_INT = 100e3, 1e-6

h_por_voltio = N1 / (R_SH * LE)                   # H = N1·i/le, con i = v/R_SH
b_por_voltio = R_INT * C_INT / (N2 * AE)          # vC = (1/RC)·∫v2 dt = N2·A·B/(R·C)
print(round(h_por_voltio), "A/m por voltio")  # => 1163 A/m por voltio
print(round(b_por_voltio, 2), "T por voltio")  # => 9.52 T por voltio

# Lo que deberías ver, con los picos de la simulación de arriba:
for f, i_p, b_p in ((20, 81.5e-3, 0.486), (50, 8.89e-3, 0.306)):
    print(f, "Hz:", round(i_p * R_SH * 1000), "mV en X;", round(b_p / b_por_voltio * 1000, 1),
          "mV en Y")
print(round(2 * math.pi * 20 * R_INT * C_INT, 1))  # => 12.6
```

```text
20 Hz: 815 mV en X; 51.0 mV en Y
50 Hz: 89 mV en X; 32.1 mV en Y
```

El último número comprueba que el integrador integra: a 20 Hz, ωRC = 12,6, así que el condensador tiene una reactancia doce veces menor que la resistencia y casi toda la tensión cae en la resistencia, como debe ser. Pon el canal Y en 10 mV/div y el X en 200 mV/div (a 20 Hz) o 20 mV/div (a 50 Hz).

Lo que deberías ver: a **50 Hz**, una figura casi recta y muy estrecha, inclinada: el núcleo trabaja en la zona lineal y el ciclo apenas se abre (con 23 A/m de campo coercitivo, unos 20 mV en X a cada lado). A **20 Hz**, la figura se tumba arriba y abajo en dos «alas» horizontales: es la saturación, hacia ±0,49 T en la escala de B. La corriente, en el canal X en modo normal (no XY), deja de ser senoidal y forma picos. Los valores esperados están simulados con la curva típica de la hoja y la bobina calculada, no medidos; espera un ±20 % en los picos de corriente, que dependen mucho de dónde esté el codo de tu ferrita, y algo menos en B, que lo fija la tensión. Prueba también a calentar el núcleo con un secador de pelo (hasta que queme un poco al tocarlo, no más): las alas bajan, porque la saturación de la N27 baja con la temperatura.

## Avería

Un compañero monta la práctica, pero a 20 Hz ve una **elipse** inclinada con las puntas ligeramente aplastadas, y no las dos alas de la saturación. Al subir la frecuencia a 50 Hz la elipse se estrecha y gira. El pico de Y es de 0,40 V, que con la escala de 9,52 T/V serían 3,8 T: más de lo que aguanta cualquier material magnético. Ha usado el condensador que tenía a mano en el integrador.

<details class="ej" markdown="1">
<summary>¿Qué ha fallado?</summary>

Un ciclo que se abre en una elipse y cambia de forma con la frecuencia es la firma de un **integrador que no integra**: el canal Y no está en fase con B, y la figura mezcla B con dB/dt. El integrador RC solo es un integrador si ωRC ≫ 1. Si el condensador fuera de 100 nF en lugar de 1 µF, RC sería de 10 ms:

```python
for c_int in (1e-6, 100e-9):
    w_rc = 2 * math.pi * 20 * R_INT * c_int
    real = complex(0, w_rc) / complex(1, w_rc)    # salida real entre salida ideal
    print(round(w_rc, 2), round(abs(real), 3), round(math.degrees(math.atan2(real.imag, real.real)), 1))
```

```text
12.57 0.997 4.5
1.26 0.782 38.5
```

Con 1 µF, la salida es el 99,7 % de la ideal y se adelanta 4,5°: un ciclo bien dibujado. Con 100 nF, la salida es la ideal multiplicada por 0,78 con 38,5° de adelanto: la figura se abre en una elipse que no tiene nada que ver con la histéresis. Y la escala de B cambia: con un condensador diez veces menor, la salida es diez veces mayor (vC es la integral dividida por RC). Los 3,8 T imposibles eran la pista. Rehaciendo la cuenta con 100 nF y la ganancia de 0,78, el núcleo llega a lo que predice la simulación:

```python
v_y = 0.40
print(round(v_y * R_INT * 100e-9 / (N2 * AE) / 0.782, 3))  # => 0.487
```

Comprueba el condensador (el código de 104 es 100 nF; 105, 1 µF) y la regla: **antes de interpretar una medida hecha con un circuito auxiliar, comprueba que el circuito auxiliar hace lo que crees** (aquí, que ωRC sea al menos 10 en la frecuencia más baja que uses).
</details>

## Resumen

- **H** (A/m) lo crean las corrientes; **B** (T) es lo que hace fuerza e induce tensión; B = µ·H, con µ la pendiente de la curva B-H. Flujo Φ = B·A; flujo concatenado λ = N·Φ; e = dλ/dt.
- **Ampère**: la suma de H·dl alrededor de cualquier camino cerrado es la corriente encerrada (N·i en una bobina). El camino da igual.
- **Circuito magnético**: fmm N·i = Φ·ΣR, con R = l/(µ·A). L = N²/R_total = N²·AL.
- **El entrehierro manda**: con 0,5 mm en cada pata, el núcleo U 25/20/13 pasa de 2,5 H a 0,125 H con 1000 espiras, el 95 % de la fmm y de la energía están en el aire y L casi no depende de la ferrita.
- **Saturación**: la ferrita N27 llega a unos 0,49 T (0,41 T a 100 °C); el acero M400-50A, a más de 1,5 T. Por encima del codo, la corriente se dispara. V_ef = 4,44·f·N·A·B_p dice si un núcleo se saturará.
- **Histéresis**: el área del ciclo es energía perdida por ciclo. Materiales blandos para núcleos, duros para imanes.
- **Foucault**: crecen con d² y f²; se evitan con chapas finas o con ferrita. **Steinmetz**: P = k·f^α·B^β, con los exponentes ajustados a la hoja.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Qué entrehierro (en cada pata) haría falta en el juego U 25/20/13 para que la bobina de 1000 espiras tenga 0,25 H? ¿Cuánto cambiaría L si la ferrita tuviera un 20 % menos de permeabilidad?</summary>

L = N²/(R_hierro + R_entrehierro), así que la reluctancia total tiene que ser N²/L = 4·10⁶ A/Wb, y la del entrehierro, eso menos la del hierro:

```python
r_total = N ** 2 / 0.25
g = (r_total - r_hierro) * MU0 * AE / 2
print(round(g * 1e3, 3), "mm")  # => 0.238 mm
print(round(N ** 2 / (r_hierro / 0.8 + r_entrehierro(g)), 4))  # => 0.2439
```

Unos 0,24 mm en cada pata. Con un 20 % menos de permeabilidad, L baja a 0,244 H, un 2,4 %: el entrehierro sigue mandando, aunque menos que con 0,5 mm, porque ahora el hierro es el 10 % de la reluctancia. Cuanto más entrehierro, más estable es L… y más espiras hacen falta para la misma inductancia.
</details>

<details class="ej" markdown="1">
<summary>2. Con la bobina de 1000 espiras y el juego cerrado, ¿qué corriente continua satura el núcleo (toma 0,4 T como el codo)? ¿Y con 0,5 mm en cada pata?</summary>

El flujo de 0,4 T es Φ = B·A, y la fmm necesaria es Φ por la reluctancia total:

```python
phi = 0.4 * AE
for g in (0.0, 0.5e-3):
    print(g, round(phi * (r_hierro + r_entrehierro(g)) / N * 1000, 1), "mA")
```

```text
0.0 16.8 mA
0.0005 335.1 mA
```

Cerrado, 17 mA bastan para llegar al codo (con la reluctancia lineal; en la realidad, el codo empieza algo antes porque la permeabilidad ya está bajando). Con medio milímetro en cada pata, hacen falta 335 mA. El entrehierro multiplica por veinte la corriente que el núcleo aguanta sin saturarse, al precio de dividir la inductancia por veinte: es el compromiso de cualquier bobina de potencia, y la razón de que la energía que puede guardar (½·L·I² en el límite de saturación) crezca con el entrehierro.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: un transformador de 230 V y 50 Hz tiene el núcleo diseñado para trabajar a 1,5 T. Lo conectas a una red de 230 V y 60 Hz, y otro igual a una de 230 V y 40 Hz (un generador mal regulado). ¿Qué le pasa al flujo y a las pérdidas en el hierro en cada caso?</summary>

Por la ecuación del transformador, con la misma tensión, B_p es inversamente proporcional a la frecuencia. Con Steinmetz (β = 2 y, para una chapa a 50 Hz, α ≈ 1,3 como aproximación) se estima el cambio de pérdidas:

```python
for f in (60, 40):
    b = 1.5 * 50 / f
    print(f, round(b, 3), round((f / 50) ** 1.3 * (b / 1.5) ** 2, 2))
```

```text
60 1.25 0.88
40 1.875 1.17
```

A 60 Hz, el flujo baja a 1,25 T y las pérdidas en el hierro también bajan (un 12 %): el transformador funciona sin problemas. A 40 Hz, el flujo tendría que subir a 1,875 T, por encima del codo del acero (1,73 T necesita ya 10.000 A/m en el M400-50A): el núcleo se satura, la corriente magnetizante se dispara en picos como en la simulación a 20 Hz, y Steinmetz ya no vale (el 17 % que da se queda muy corto). El transformador se calienta, zumba y puede disparar la protección. Por eso la placa de un transformador o un motor da la frecuencia, y por eso un variador de frecuencia que baja la velocidad de un motor baja también la tensión (V/f constante, capítulo 22).
</details>
