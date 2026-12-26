# La placa como disipador

En el capítulo 2 de *Electrónica de potencia*, el calor salía de la unión a la cápsula de un TO-220, de la cápsula a un disipador de aluminio atornillado y del disipador al aire. En una placa de montaje superficial casi nunca hay disipador: un regulador en SOT-223, un convertidor en QFN o un MOSFET en DPAK sueltan su calor **en el cobre** sobre el que están soldados, y es la placa la que lo reparte y lo entrega al aire. El disipador es la placa, y su resistencia térmica depende de decisiones de layout: cuánto cobre hay bajo el componente, de qué grosor, si está en una cara o en las dos y cómo se unen.

Este capítulo usa el circuito térmico del capítulo 2 de *Electrónica de potencia* (los vatios como corriente, las temperaturas como tensiones) y lo aplica a la placa: por qué el cobre extiende el calor y el FR-4 no, cuánto cobre sirve y a partir de dónde ya no, cuánto ayudan las vías térmicas y las almohadillas expuestas, y por qué una «térmica» de soldadura puede ser la resistencia más grande de todo el camino. Con un ejemplo real: el regulador LM1117 de Texas Instruments en SOT-223, cuya hoja de datos publica una tabla de resistencia térmica frente al área de cobre.

## Lo que dicen las cifras térmicas de una hoja de datos

El capítulo 2 de *Electrónica de potencia* ya avisó de que una `RθJA` solo vale en las condiciones en que se midió. La hoja del LM1117 (SNOS412Q, de enero de 2023) da, para el encapsulado SOT-223, estas cifras según los métodos de JEDEC:

| Métrica | SOT-223 | Qué es |
|---|---|---|
| `RθJA` | 61,6 °C/W | de la unión al aire, en la placa de prueba normalizada |
| `RθJC(top)` | 42,5 °C/W | de la unión a la cara de arriba de la cápsula |
| `RθJB` | 10,4 °C/W | de la unión a la placa, junto al componente |
| `ψJT` | 2,9 °C/W | parámetro de caracterización: unión frente a la cara de arriba |
| `ψJB` | 10,3 °C/W | parámetro de caracterización: unión frente a la placa |

La comparación que importa es la segunda fila con la tercera: de la unión a la cara de arriba hay 42,5 °C/W; de la unión a la placa, 10,4. El calor sale cuatro veces mejor hacia abajo, por la lengüeta soldada, que hacia arriba. Y desde la cara de arriba, el aire se lo lleva todavía peor, porque la superficie de la cápsula es de pocos milímetros cuadrados:

```python
h = 10.0                                   # W/(m²·K): aire en calma, hipótesis (ver más abajo)
area_capsula = 6.5e-3 * 7e-3               # la cara de arriba de un SOT-223, unos 6,5 × 7 mm
print(round(1 / (h * area_capsula)), "°C/W")  # => 2198 °C/W
```

Más de 2000 °C/W desde la cara de arriba de la cápsula al aire: ese camino no existe en la práctica. Todo el calor de un componente de montaje superficial sale por la placa, y la `RθJA` es, sobre todo, una medida de **la placa**.

Los dos parámetros ψ no son resistencias (no todo el calor pasa por el punto que miden), sino coeficientes medidos para estimar la temperatura de la unión desde fuera: `Tj ≈ Ttop + ψJT·P`. Son los que sirven en la mesa, con un termopar pegado a la cápsula. La `RθJA` de la placa normalizada (una placa de cuatro capas con planos, según JEDEC) no es la de tu placa: para eso está la tabla de la sección siguiente.

## El cobre reparte, el FR-4 aísla

El calor se extiende por la placa como la corriente por una lámina: lo que importa es la **conductividad térmica** del material por su espesor, la conductancia «por cuadro». El cobre conduce el calor del orden de mil veces mejor que el FR-4 (unos 390 W/(m·K) frente a 0,4, la cifra que da Isola en la hoja de datos de su laminado 370HR), y aunque una capa de 35 µm es cuarenta y tantas veces más fina que el núcleo de 1,53 mm de la placa de referencia, gana de largo:

```python
K_CU, K_FR4 = 390.0, 0.4                   # W/(m·K)
T_CU, T_FR4 = 35e-6, 1.6e-3                # m: cobre de 1 oz y placa entera

def r_cuadro(k, t):
    """Resistencia térmica de un cuadrado de lámina, de un lado al opuesto, en °C/W."""
    return 1 / (k * t)

print(round(r_cuadro(K_CU, T_CU)), round(r_cuadro(K_FR4, T_FR4)))  # => 73 1562
print(round(r_cuadro(K_FR4, T_FR4) / r_cuadro(K_CU, T_CU), 1))  # => 21.3
```

Un cuadrado de cobre de 1 oz, de cualquier tamaño, tiene 73 °C/W de un borde al opuesto; uno de la placa entera de FR-4, sin cobre, 1562. Es la misma cuenta que la resistencia eléctrica por cuadro del capítulo 7, con la conductividad térmica en lugar de la eléctrica. La consecuencia práctica: **el calor viaja por el cobre**, y una zona sin cobre es casi un aislante en horizontal. Con 2 oz (70 µm), la resistencia por cuadro se divide por dos.

A través del espesor la historia cambia: el calor que baja de una cara a la otra recorre solo 1,5 mm, y lo hace sobre toda el área. Bajo la lengüeta de un SOT-223, unos 3,3 × 6,5 mm, el FR-4 es todavía una barrera; bajo una placa de cobre de 25 cm², ya no:

```python
def r_espesor(area, t=1.53e-3, k=K_FR4):
    return t / (k * area)

print(round(r_espesor(3.3e-3 * 6.5e-3)), round(r_espesor(25e-4), 1))  # => 178 1.5
```

178 °C/W para cruzar la placa bajo la lengüeta, frente a 1,5 °C/W bajo 25 cm²: por eso el cobre de la cara de abajo solo sirve si el calor llega a él extendido por el de arriba, o a través de **vías térmicas** (más abajo).

## El aire se lleva el calor

Del cobre, el calor pasa al aire por convección natural (el aire caliente sube y deja sitio al frío) y por radiación. Las dos se resumen en un **coeficiente de transmisión** `h`, en W/(m²·K): cuántos vatios se van por metro cuadrado y por grado de diferencia. La parte de radiación se calcula con la ley de Stefan-Boltzmann linealizada, `h_r ≈ 4·ε·σ·T³`, con la emisividad `ε` de la máscara de soldadura (del orden de 0,9, una hipótesis; el cobre desnudo y brillante emite mucho menos). La de convección depende de la geometría, la orientación y la diferencia de temperatura: para una placa pequeña en aire en calma y unas decenas de grados de subida, los libros de transmisión de calor dan del orden de 5 W/(m²·K) o algo más.

```python
SIGMA = 5.670374419e-8                     # constante de Stefan-Boltzmann, W/(m²·K⁴)

def h_radiacion(t_media_c, emisividad=0.9):
    t = t_media_c + 273.15
    return 4 * emisividad * SIGMA * t**3

print(round(h_radiacion(50), 1))  # => 6.9
```

Unos 7 W/(m²·K) de radiación y unos 5 de convección: tomo **h = 10 W/(m²·K) por cara** como hipótesis de trabajo para una placa horizontal en aire quieto, sin caja. Con eso, la resistencia de una superficie de cobre de área `A` que entrega calor por las dos caras es `1/(2·h·A)`, si estuviera toda a la misma temperatura:

```python
def r_aire(area, h=10.0):
    return 1 / (2 * h * area)

IN2 = 645.16e-6                            # una pulgada cuadrada, en m²
print([round(r_aire(a * IN2)) for a in (0.3, 1, 4)])  # => [258, 78, 19]
```

Si cuatro pulgadas cuadradas de cobre (26 cm²) estuvieran a la misma temperatura, entregarían el calor con 19 °C/W. No lo están: el borde está más frío que el centro, y cuanto más lejos del componente, menos trabaja el cobre.

## Cuánto cobre sirve

La lámina de cobre es una aleta: el calor avanza hacia fuera mientras se escapa al aire por las dos caras. Una aleta tiene una **longitud característica** `λ = √(k·t / (2·h))`, la distancia a la que la diferencia de temperatura con el aire ha caído a un tercio aproximadamente (un factor `e`). El cobre que está a más de dos o tres `λ` del componente apenas está más caliente que el aire, y apenas ayuda:

```python
import math

def longitud_aleta(k, t, h=10.0):
    return math.sqrt(k * t / (2 * h))

print([round(longitud_aleta(K_CU, t) * 1e3, 1) for t in (35e-6, 70e-6)])  # => [26.1, 36.9]
print(round(longitud_aleta(K_FR4, T_FR4) * 1e3, 1))  # => 5.7
```

Unos 26 mm para el cobre de 1 oz y 37 mm para el de 2 oz; el FR-4 solo, menos de 6 mm. En la práctica: **más allá de unos 5 cm alrededor del componente, más cobre de 35 µm apenas baja la temperatura**; doblar el grosor del cobre hace útil más superficie.

La tabla 9-2 de la hoja del LM1117 lo confirma con medidas. Es la `RθJA` del SOT-223 sobre un cobre de 1 oz de área creciente en la cara de arriba, con la lengüeta soldada a él:

| Cobre en la cara de arriba (in²) | 0,0123 | 0,066 | 0,3 | 0,53 | 0,76 | 1 |
|---|---|---|---|---|---|---|
| `RθJA` del SOT-223 (°C/W) | 136 | 123 | 84 | 75 | 69 | 66 |

Las primeras 0,3 in² (2 cm²) bajan de 136 a 84 °C/W; las 0,7 in² siguientes, solo de 84 a 66. Un modelo de la placa como una lámina circular (cobre de radio `√(A/π)` alrededor de una lengüeta de 2,6 mm de radio equivalente, FR-4 hasta 40 mm, y `h` = 10 por cara) da la misma tendencia. Cada anillo es un nudo del circuito térmico: una resistencia hasta el anillo siguiente, `ln(r₂/r₁)/(2π·k·t)`, y una hasta el aire, `1/(h·área de sus dos caras)`; el sistema se resuelve como una escalera, de fuera hacia dentro, igual que una red de resistencias:

```python
def theta_ja(area_cu, t_cu=35e-6, h=10.0, r0=2.6e-3, r_placa=40e-3, r_jb=10.4, n=200):
    """RθJA de un componente sobre un círculo de cobre de área area_cu, en una placa de FR-4."""
    r_cu = max(r0, math.sqrt(area_cu / math.pi))
    radios = [r0 * (r_placa / r0) ** (j / n) for j in range(n + 1)]
    g_aire, g_lado = [], []
    for j, r in enumerate(radios):
        dentro = (radios[j - 1] + r) / 2 if j else 0.0
        fuera = (r + radios[j + 1]) / 2 if j < n else r
        g_aire.append(h * 2 * math.pi * (fuera**2 - dentro**2))
    for a, b in zip(radios, radios[1:]):
        kt = K_FR4 * T_FR4 + (K_CU * t_cu if math.sqrt(a * b) < r_cu else 0.0)
        g_lado.append(2 * math.pi * kt / math.log(b / a))
    # De fuera hacia dentro: cada anillo ve el aire en paralelo con lo que hay más allá.
    g = g_aire[n]
    for j in range(n - 1, -1, -1):
        g = g_aire[j] + 1 / (1 / g_lado[j] + 1 / g)
    return r_jb + 1 / g

print([round(theta_ja(a * IN2)) for a in (0.3, 0.53, 1)])  # => [108, 84, 64]
print([round(theta_ja(a * IN2)) for a in (1, 2, 4, 8)])  # => [64, 51, 43, 41]
print([round(theta_ja(a * IN2, t_cu=70e-6)) for a in (1, 2, 4, 8)])  # => [58, 43, 34, 31]
```

La resistencia de la lengüeta a la placa (`r_jb`) es la `RθJB` de la hoja. Con 1 in², el modelo da 64 °C/W frente a los 66 medidos; con áreas pequeñas da más que la tabla (108 frente a 84 con 0,3 in²), porque no incluye el cobre de las otras patillas ni las pistas de la placa de prueba de TI, cuyos detalles la hoja no da. Lo útil es la forma de la curva: de 4 a 8 in² de cobre de 1 oz, el modelo solo gana 2 °C/W; con 2 oz, 3. El cobre lejano no trabaja.

![Gráfica de la resistencia térmica unión-ambiente del SOT-223 frente al área de cobre, de 0 a 8 pulgadas cuadradas. Los puntos amarillos son la tabla 9-2 de la hoja del LM1117: 136 °C/W con el mínimo de cobre, 123 con 0,066 in², 84 con 0,3, 75 con 0,53, 69 con 0,76 y 66 con 1 in². La curva azul continua es el modelo de lámina con cobre de 1 oz: 108 con 0,3 in², 64 con 1, 51 con 2, 43 con 4 y 41 con 8. La curva azul discontinua, con cobre de 2 oz: 58 con 1 in², 43 con 2, 34 con 4 y 31 con 8. Las dos curvas se aplanan a partir de unas 3 in².](figures/19-theta-vs-area.svg "Cuánto baja la resistencia térmica con el cobre: mucho al principio y casi nada a partir de unos centímetros")

!!! nota "El cobre del disipador es un nudo del circuito"
    En el LM1117, la lengüeta del SOT-223 es la **salida** (VOUT), según la tabla de patillas de su hoja. El cobre que hace de disipador tiene que ser el de la red de salida, no el de masa: si lo unes a masa, cortocircuitas el regulador. En un MOSFET en DPAK la lengüeta es el drenador, y en muchos convertidores en QFN la almohadilla expuesta es la masa. Mira siempre la tabla de patillas antes de dibujar el «disipador».

## Vías térmicas

Para que el cobre de la otra cara (o un plano interior) ayude, el calor tiene que cruzar el FR-4, y lo hace mucho mejor por el cobre de las paredes de unas **vías**. Una vía es un tubo de cobre: su resistencia térmica es la de un cilindro hueco de la longitud del grosor de la placa. Con un taladro acabado de 0,3 mm y 25 µm de cobre en la pared (una hipótesis: el espesor lo fija el fabricante, que lo publica en sus especificaciones):

```python
def r_via(diametro=0.3e-3, pared=25e-6, largo=1.6e-3, relleno_k=0.0):
    """Resistencia térmica de una vía: la pared de cobre y, si la hay, el relleno."""
    r_ext = diametro / 2
    r_int = r_ext - pared
    area_pared = math.pi * (r_ext**2 - r_int**2)
    g = K_CU * area_pared / largo + relleno_k * math.pi * r_int**2 / largo
    return 1 / g

print(round(r_via()), "°C/W una vía")  # => 190 °C/W una vía
print(round(r_via() / 9, 1), "°C/W nueve")  # => 21.1 °C/W nueve
print(round(r_via(relleno_k=50.0)), "°C/W rellena de estaño")  # => 147 °C/W rellena de estaño
```

Una vía sola tiene unos 190 °C/W, del orden de la del FR-4 bajo toda la lengüeta (178): por sí sola no hace casi nada. Nueve vías en paralelo, 21 °C/W: ya es un camino. Las vías van **bajo** el componente, o pegadas a él, donde el cobre está más caliente; vías a 2 cm del componente unen cobre que ya está casi frío. Y la cara de abajo tiene que tener cobre al que llegar: un plano o una zona de cobre de la misma red.

Si una vía queda dentro de una almohadilla que se suelda (*via-in-pad*), el estaño fundido se cuela por ella durante el horno y deja la soldadura con huecos o falta de estaño. Hay tres soluciones, de menos a más cara: dejar las vías justo fuera de la almohadilla; taparlas por la cara de abajo con máscara de soldadura (*tenting*), lo que frena el estaño pero no siempre del todo; o pedir al fabricante vías **rellenas y tapadas** con cobre, que se pueden soldar encima sin problema. Las tres se piden y se cotizan de forma distinta: la parte V del libro las trata en la fabricación.

## Almohadillas expuestas

Los encapsulados QFN, DFN, WSON o los «PowerPAD» llevan una **almohadilla expuesta** (*exposed pad*) en la cara de abajo: la plaquita metálica sobre la que va pegado el silicio, al aire para soldarla a la placa. La hoja del LM1117 da, para su versión en WSON de 8 patillas, una `RθJC(bot)` (de la unión a esa almohadilla) de 5,6 °C/W, frente a una `RθJA` de 39,3 °C/W en la placa normalizada: casi toda la resistencia está en la placa, no en el encapsulado. Si la almohadilla no está bien soldada, ese camino desaparece y el chip queda colgando de sus patillas, que son finas y largas:

```python
r_jc_bot, r_ja_jedec = 5.6, 39.3
print(round((r_ja_jedec - r_jc_bot) / r_ja_jedec * 100), "% en la placa")  # => 86 % en la placa
```

El 86 % de la resistencia está en la placa. Las reglas para una almohadilla expuesta:

- La almohadilla de la huella, del tamaño de la del encapsulado, con su red (normalmente masa; mira la hoja) y unida con cobre macizo al plano o a una zona grande.
- Una matriz de vías térmicas dentro de ella, con el paso y el diámetro que recomiende la hoja de datos o la nota de aplicación del fabricante, rellenas o tapadas si el fabricante de la placa lo permite.
- La ventana de pasta de soldadura de la almohadilla, dividida en varios cuadros en lugar de una sola abertura: con demasiada pasta, el componente «flota» sobre el estaño y las patillas no sueldan; con una ventana entera, los gases del fundente quedan atrapados y forman huecos. La hoja de datos o la nota de aplicación del encapsulado suelen dar el diseño de la plantilla (la parte V del libro trata la soldadura).

![Corte de una placa de dos capas de 1,6 mm bajo un encapsulado QFN con almohadilla expuesta. Arriba, el chip con su silicio pegado a la almohadilla expuesta, soldada a una almohadilla de cobre de la cara de arriba, que se prolonga a los lados como una zona de cobre. Debajo, el FR-4, atravesado por cinco vías térmicas cuyas paredes de cobre unen la almohadilla con el plano de cobre de la cara de abajo. Las flechas del calor bajan del silicio a la almohadilla, se reparten a los lados por el cobre de arriba y bajan por las paredes de las vías hasta el cobre de abajo, que lo extiende; de las dos caras salen flechas onduladas hacia el aire. Una flecha fina y discontinua atraviesa el FR-4 sin vías, para indicar que por ahí pasa poco calor.](figures/19-thermal-vias.svg "Bajo una almohadilla expuesta, el calor baja por las paredes de las vías y se extiende por el cobre de las dos caras")

## Las térmicas de soldadura

Cuando una almohadilla se une a un plano de cobre, KiCad y las demás herramientas la conectan por defecto con una **térmica** (*thermal relief*): en lugar de cobre macizo, unos pocos radios finos que la unen al plano. Sirve para soldar a mano: sin ella, el plano se lleva el calor del soldador y el estaño no llega a fundir bien. Pero esos radios son estrechos y cortos, y su resistencia térmica es grande. Con cuatro radios de 0,3 mm de ancho y 0,5 mm de largo, en cobre de 1 oz:

```python
def r_tira(largo, ancho, t=T_CU, k=K_CU):
    return largo / (k * ancho * t)

r_radio = r_tira(0.5e-3, 0.3e-3)
print(round(r_radio), round(r_radio / 4, 1))  # => 122 30.5
```

Treinta grados por vatio solo en la térmica: la mitad de lo que da una pulgada cuadrada entera de cobre. Para un componente que tiene que disipar por esa almohadilla (la lengüeta de un regulador, la almohadilla expuesta de un convertidor, el drenador de un MOSFET), la conexión al cobre tiene que ser **maciza**. Para soldarlo a mano habrá que precalentar la placa o usar aire caliente; en el montaje de la parte V con plantilla y horno, no es problema.

## El tiempo: la placa tarda minutos

Una placa tiene **capacidad térmica**: el cobre y el FR-4 almacenan calor antes de calentarse (capítulo 2 de *Electrónica de potencia*). Con el circuito térmico de ese capítulo, el LM1117 sobre 1 in² de cobre (`RθJB` = 10,4 °C/W y 55,6 °C/W de la placa al aire, para sumar los 66 de la tabla) y la capacidad de la placa bajo esa pulgada cuadrada. Para el FR-4 tomo una capacidad térmica de unos 2 J/(cm³·K), un orden de magnitud (densidad de unos 1,9 g/cm³ y calor específico de algo más de 1 J/(g·K)), y para el cobre, la del cobre puro, 3,45 J/(cm³·K):

```python
c_placa = IN2 * 1e4 * (0.16 * 2.0 + 0.0035 * 3.45)    # cm² × (espesores en cm × J/(cm³·K))
print(round(c_placa, 2), "J/K")  # => 2.14 J/K
print(round(55.6 * c_placa), "s")  # => 119 s
```

Una constante de tiempo de dos minutos: la placa tarda unos diez en llegar al equilibrio. Y en realidad más, porque el FR-4 de alrededor también se calienta. La simulación con 0,28 W (el regulador de la sección de la mesa):

```spice
Circuito termico: LM1117 en SOT-223 sobre 1 in2 de cobre, con 0,28 W
Ip 0 tj 0.28
Rjb tj tb 10.4
Cb tb ta 2.14 IC=0
Rba tb ta 55.6
Vamb ta 0 25
.control
tran 1 1200 0 1 uic
meas tran t_1min find v(tj) at=60
meas tran t_10min find v(tj) at=600
meas tran t_final find v(tj) at=1200
print t_1min  $ => 34,1 V ±2 %
print t_10min  $ => 43,4 V ±1 %
print t_final  $ => 43,5 V ±1 %
.endc
.end
```

Como en el capítulo 2 de *Electrónica de potencia*, los «voltios» son grados. La unión pasa de 25 a 34 °C en el primer minuto (casi 3 °C de golpe, los de `RθJB`) y llega a 43,5 °C a los diez. Mide la temperatura de una placa después de esperar, no a los treinta segundos de encenderla: el primer minuto engaña.

## En la mesa

Necesitas un regulador **LM1117-3.3** en SOT-223 (o un equivalente con la misma huella y la lengüeta en la salida), dos placas de prueba: una placa perforada sin cobre donde lo sueldes al aire con hilos, y un trozo de placa de cobre virgen de 1 oz de unos 25 × 25 mm (casi exactamente 1 in²) al que sueldes la lengüeta, aislado del resto; una resistencia de carga de 22 Ω y 2 W; condensadores de 10 µF en la entrada y en la salida (mira el mínimo que pide la hoja de datos), una fuente de 5 V y un termopar fino.

!!! nota "Superficies calientes"
    La resistencia de carga disipa medio vatio y el regulador sin cobre llega a más de 60 °C: no los toques con el dedo para «ver si calientan». Un dedo no es un termómetro, y una resistencia de potencia puede quemar. Mide con el termopar pegado con cinta de poliimida, y deja enfriar antes de desmontar.

1. Monta el regulador en la placa perforada, con la carga de 22 Ω (unos 150 mA a 3,3 V). Pega el termopar en el centro de la cara de arriba de la cápsula. Espera diez minutos y anota la temperatura, y la del aire a unos centímetros.
2. Repite con el regulador soldado a la placa de 1 in² de cobre.
3. Calcula la temperatura de la unión con `ψJT` y compárala con la que da la tabla.

```python
p = (5.0 - 3.3) * 0.15 + 5.0 * 0.005          # caída por corriente, más la corriente de reposo (5 mA típicos)
print(round(p, 3), "W")  # => 0.28 W
for nombre, theta in (("mínimo de cobre", 136), ("1 in² de cobre", 66)):
    tj = 25 + theta * p
    print(f"{nombre}: unión a {tj:.1f} °C, cápsula a {tj - 2.9 * p:.1f} °C")
```

```text
mínimo de cobre: unión a 63.1 °C, cápsula a 62.3 °C
1 in² de cobre: unión a 43.5 °C, cápsula a 42.7 °C
```

| Medida | Lo esperado (aire a 25 °C) | De dónde sale |
|---|---|---|
| Subida de la cápsula sobre el aire, sin cobre | unos 37 °C | tabla 9-2 del LM1117 (136 °C/W) y `ψJT` |
| Subida de la cápsula sobre el aire, con 1 in² | unos 18 °C | ídem (66 °C/W) |
| Diferencia entre la cápsula y la unión | menos de 1 °C | `ψJT` = 2,9 °C/W |
| Tiempo hasta estabilizarse | más de 5 minutos | constante de tiempo de unos 2 minutos |

Tus placas no son las de Texas Instruments: la «placa perforada sin cobre» tiene algo de cobre en las islas de los agujeros, y tus hilos se llevan calor. Espera diferencias de unos grados; lo que tiene que salir claro es que la de cobre se queda en la mitad de subida.

## Avería

Un regulador lineal de 5 V a 3,3 V en SOT-223 alimenta un módulo de radio que consume 300 mA en ráfagas. Funciona en la mesa, pero dentro de su caja de plástico se apaga a los pocos minutos y vuelve a arrancar al rato. En la placa:

- La lengüeta está soldada a una almohadilla que se une a una zona de cobre de unos 6 cm² de la red de 3,3 V, por una térmica de cuatro radios de 0,25 mm de ancho y 0,5 mm de largo.
- No hay vías en la almohadilla ni cobre de 3,3 V en la cara de abajo.
- Con el termopar en la cápsula, dentro de la caja cerrada: el aire interior llega a 45 °C y la cápsula, a 118 °C justo antes de apagarse.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La potencia con 300 mA es de medio vatio largo. El regulador entra en su protección térmica (el LM1117 la tiene; la hoja de datos pide que la unión no pase de 125 °C en funcionamiento) y se recupera al enfriarse: el ciclo de apagado y arranque es el síntoma clásico. La térmica es la culpable principal:

```python
p_rafagas = (5.0 - 3.3) * 0.3 + 5.0 * 0.005
r_term = r_tira(0.5e-3, 0.25e-3) / 4
print(round(p_rafagas, 3), "W")  # => 0.535 W
print(round(r_term, 1), "°C/W en la térmica")  # => 36.6 °C/W en la térmica
print(round(r_term * p_rafagas, 1), "°C de subida solo en ella")  # => 19.6 °C de subida solo en ella
```

Casi 20 °C de subida solo en los cuatro radios, que no aportan nada: los 6 cm² de cobre que tiene detrás quedan separados del regulador. A eso se suma la caja: 45 °C de aire en lugar de 25, veinte grados menos de margen. La temperatura medida en la cápsula, 118 °C, ya indica una unión por encima de 119 °C, en el borde de la protección.

La solución, en este orden: conexión **maciza** de la lengüeta a la zona de cobre (sin térmica); una matriz de vías bajo la lengüeta hasta una zona de 3,3 V en la cara de abajo, del mismo tamaño o mayor; y, si aun así no basta, un regulador conmutado (el buck del capítulo 12 de *Electrónica de potencia* a escala pequeña), que con un 85 % de rendimiento disiparía una fracción de lo que disipa el lineal. La caja también cuenta: unos agujeros arriba y abajo para que el aire circule bajan mucho la temperatura interior.
</details>

## Resumen

- En montaje superficial, el disipador es la placa: el calor de un SOT-223, un DPAK o un QFN sale casi todo por la lengüeta o la almohadilla soldada. La `RθJA` de una hoja de datos es, sobre todo, la de la placa de prueba.
- El cobre reparte el calor y el FR-4 aísla: 73 °C/W por cuadro con 1 oz de cobre frente a más de 1500 °C/W en la placa de FR-4 sola. A través del espesor, el FR-4 bajo un componente pequeño también es una barrera.
- El aire se lleva el calor con un coeficiente del orden de 10 W/(m²·K) por cara en aire quieto (convección y radiación). El cobre es una aleta con una longitud característica de unos 26 mm con 1 oz: el cobre lejano apenas trabaja, y doblar el grosor hace útil más superficie.
- Tabla del LM1117: de 136 °C/W con el mínimo de cobre a 84 con 0,3 in² y 66 con 1 in²; el modelo de lámina reproduce la tendencia y el aplanamiento.
- Una vía térmica sola tiene unos 190 °C/W: hacen falta varias, bajo el componente, y cobre en la otra cara al que llegar. Cuidado con el estaño que se cuela por las vías de una almohadilla.
- Una almohadilla expuesta deja casi toda la resistencia en la placa: cobre macizo, vías y una ventana de pasta dividida.
- Una térmica de soldadura puede sumar 30 °C/W: las almohadillas que disipan se unen con cobre macizo.
- La placa tarda minutos en calentarse: mide después de esperar.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué una RθJA de la hoja de datos medida en la placa normalizada de JEDEC suele ser mejor que la de tu placa de dos capas?</summary>

Porque la placa de prueba de alta conductividad de JEDEC tiene cuatro capas, dos de ellas planos de cobre enteros, y unas dimensiones fijas: es un disipador mucho mejor que una placa de dos capas con unos pocos centímetros de cobre alrededor del componente. En el LM1117, la `RθJA` de la placa normalizada es de 61,6 °C/W, pero en la tabla de cobre de la misma hoja hace falta casi una pulgada cuadrada de cobre en una cara para llegar a 66.

La regla práctica: la `RθJA` de la primera tabla es una cifra para comparar encapsulados entre sí, no para calcular tu placa. Para tu placa, una tabla o gráfica de `RθJA` frente al área de cobre como la del LM1117, una nota de aplicación del fabricante, o un modelo como el del capítulo, y la medida en la mesa.
</details>

<details class="ej" markdown="1">
<summary>2. Tienes que disipar 0,8 W en un SOT-223 con el aire a 40 °C y la unión a 110 °C como mucho. ¿Basta 1 in² de cobre de 1 oz? ¿Y de 2 oz?</summary>

La resistencia térmica máxima admisible y las que da el modelo:

```python
theta_max = (110 - 40) / 0.8
print(round(theta_max, 1))  # => 87.5
print(round(theta_ja(IN2)), round(theta_ja(IN2, t_cu=70e-6)))  # => 64 58
```

Hacen falta 87,5 °C/W como mucho. El modelo da unos 64 °C/W con 1 in² de 1 oz, y la tabla de la hoja, 66: los dos con margen. Con 2 oz, el modelo baja a 58. La unión quedaría a unos `40 + 0,8 × 66` = 93 °C, por debajo de los 110 que te has puesto de objetivo.

Dos avisos. El ambiente de 40 °C ya incluye que va dentro de una caja; si la caja está cerrada y sin agujeros, el aire de dentro sube con la propia potencia del regulador y habrá que medirlo. Y el cobre tiene que estar conectado con cobre macizo: una térmica de soldadura se comería el margen.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas una placa con un convertidor en QFN cuya almohadilla expuesta es la masa. El autorrutador ha puesto la almohadilla con una térmica de cuatro radios hacia el plano de masa y ninguna vía dentro de ella. ¿Qué cambias?</summary>

Las dos cosas, porque las dos cortan el camino principal del calor:

1. **La térmica, fuera**: la almohadilla expuesta se une al cobre de masa de la cara de arriba de forma maciza. En KiCad, eso se configura en las propiedades de la zona de cobre o, para una almohadilla concreta, en las de esa almohadilla de la huella; compruébalo en la documentación de tu versión, porque los nombres de los menús cambian.
2. **Vías dentro de la almohadilla** hasta el plano de masa de la cara de abajo (o de las capas interiores en una placa de cuatro), en la matriz que recomiende la hoja del convertidor. Si el fabricante de la placa no ofrece vías rellenas, tápalas por abajo o colócalas con el paso que la nota de aplicación indique para que el estaño no las vacíe.

Y una tercera, que el autorrutador tampoco sabe: la ventana de pasta de la almohadilla, dividida en varios cuadros, según la hoja del encapsulado. En una placa de un convertidor, la masa de la almohadilla expuesta es además la masa del lazo caliente (capítulo 26 de *Electrónica de potencia*): las vías que la unen al plano sirven a la vez para el calor y para que la corriente de alta frecuencia vuelva por el camino más corto.
</details>
