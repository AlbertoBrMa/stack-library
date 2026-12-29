# La fuerza de Lorentz y la ley de Biot-Savart

En la parte II las cargas estaban quietas y bastaba un campo, **E**. En cuanto se mueven aparece una fuerza nueva, que no depende solo de dónde está la carga sino de **cómo se mueve**: empuja de lado, perpendicular a la velocidad, y desaparece si la carga se para. Esa fuerza es la que hace girar un motor, la que curva el haz de electrones de un tubo de rayos catódicos y la que crea la tensión de un sensor Hall. El campo que la produce es la **densidad de flujo magnético B**, y lo crean otras cargas en movimiento: corrientes.

En *Circuitos* (capítulo 15) viste que una corriente crea un campo magnético, y en *Máquinas eléctricas* (capítulos 2 y 3) lo usaste a través de la ley de Ampère y de F = B·I·l, con el campo como dato. Aquí vas a ver de dónde salen esas dos cosas: la fuerza sobre una carga (Lorentz), el campo que crea un trozo de corriente (Biot-Savart), sumado con números para un hilo, una espira y un solenoide, y el efecto Hall, que convierte **B** en una tensión y que usarás para medirlo en el proyecto del capítulo 15. De paso, verás qué es exactamente un amperio desde 2019 y por qué μ0 dejó de valer 4π·10⁻⁷ exacto.

## La fuerza de Lorentz

Una carga q que se mueve con velocidad **v** en un sitio donde hay un campo eléctrico **E** y una densidad de flujo magnético **B** siente la fuerza

**F** = q·(**E** + **v** × **B**)

La primera parte es la de la electrostática (capítulo 5). La segunda es nueva y tiene tres propiedades que salen directamente del **producto vectorial** (capítulo 2: **a** × **b** es perpendicular a los dos, de módulo a·b·sen θ, y su sentido lo da la regla de la mano derecha):

- Es **perpendicular a v**: no acelera ni frena la carga, solo la desvía. Como el trabajo es fuerza por desplazamiento en la dirección de la fuerza, **la fuerza magnética no hace trabajo**: no cambia la energía cinética.
- Es **perpendicular a B**: una carga que se mueve a lo largo de las líneas de **B** no siente nada.
- Es proporcional a la velocidad: una carga quieta no nota **B**.

Esta ecuación, más que una consecuencia, es la **definición** operativa de **B**: el tesla es el campo que ejerce 1 N sobre una carga de 1 C que lo cruza perpendicularmente a 1 m/s. Es una unidad enorme. El campo de la Tierra es de unos 45 µT; un imán de neodimio pegado a su superficie, unos cientos de mT; las bobinas de Helmholtz del capítulo 15 dan 1,8 mT con 1 A.

### Una órbita calculada paso a paso

Si **B** es uniforme y **v** es perpendicular a él, la fuerza tiene siempre el mismo módulo y siempre apunta de lado: la carga describe un círculo. Igualando la fuerza magnética q·v·B a la que hace falta para girar, m·v²/r, sale el **radio de Larmor** o ciclotrón, r = m·v/(|q|·B), y el periodo T = 2π·m/(|q|·B), que no depende de la velocidad. Compruébalo integrando la ecuación del movimiento, sin dar el círculo por supuesto. Un electrón acelerado con 100 V en el campo de las bobinas del capítulo 15 a 1 A:

```python
import math

MU0 = 1.25663706127e-6
E_CHARGE = 1.602176634e-19
M_E = 9.1093837139e-31                       # kg, masa del electrón (CODATA 2022)

def cruz(a, b):
    """Producto vectorial de dos vectores de tres componentes."""
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])

B = (0.0, 0.0, 1.8e-3)                       # T, a lo largo de z
Q = -E_CHARGE
v0 = math.sqrt(2 * 100 * E_CHARGE / M_E)     # 100 eV de energía cinética
r_teoria = M_E * v0 / (E_CHARGE * B[2])
t_vuelta = 2 * math.pi * M_E / (E_CHARGE * B[2])
print(f"{v0 / 1e6:.2f} km/ms, r = {r_teoria * 1e3:.2f} mm, T = {t_vuelta * 1e9:.2f} ns")  # => 5.93 km/ms, r = 18.73 mm, T = 19.85 ns
```

Seis mil kilómetros por segundo, un 2 % de la velocidad de la luz, así que la mecánica de Newton aún vale. Para integrar se usa el **método de Boris**, el que emplean los simuladores de plasmas: divide el giro de cada paso en dos medias rotaciones y conserva exactamente el módulo de la velocidad, igual que la física (un Euler ingenuo haría crecer la energía en cada vuelta, en espiral hacia fuera):

```python
def paso_boris(x, v, dt):
    t = tuple(Q * b / M_E * dt / 2 for b in B)
    s = tuple(2 * c / (1 + sum(k * k for k in t)) for c in t)
    v_media = tuple(a + b for a, b in zip(v, cruz(v, t)))
    v_nueva = tuple(a + b for a, b in zip(v, cruz(v_media, s)))
    return tuple(a + b * dt for a, b in zip(x, v_nueva)), v_nueva

x, v = (0.0, 0.0, 0.0), (v0, 0.0, 0.0)
ys = []
for _ in range(2000):                        # una vuelta en 2000 pasos
    x, v = paso_boris(x, v, t_vuelta / 2000)
    ys.append(x[1])
print(round((max(ys) - min(ys)) / 2 * 1e3, 2))  # => 18.73
print(abs(math.hypot(*v) / v0 - 1) < 1e-12)  # => True
print(abs(x[0]) < 1e-6 and abs(x[1]) < 1e-6)  # => True
```

El radio sale de la trayectoria, no de la fórmula, y coincide; la velocidad no ha cambiado ni en la duodécima cifra (la fuerza no hace trabajo) y al cabo de un periodo el electrón ha vuelto al origen. Es el experimento clásico de la **relación carga/masa**: midiendo r, la tensión de aceleración y B se despeja e/m. Si la velocidad tiene además una componente a lo largo de **B**, la órbita se convierte en una hélice: así siguen los electrones del viento solar las líneas del campo terrestre hasta los polos, donde forman las auroras.

## La fuerza sobre un hilo

Un hilo con corriente es un río de electrones que se mueven despacio. Si hay n portadores por metro cúbico, cada uno con carga q y velocidad de deriva **v**d, la densidad de corriente es **J** = n·q·**v**d (capítulo 11). En un trozo de hilo de sección A y longitud dl hay n·A·dl portadores, y cada uno siente q·**v**d × **B**; sumando, la fuerza sobre el trozo es (n·q·**v**d·A·dl) × **B** = I·d**l** × **B**, con d**l** apuntando en el sentido de la corriente. Para un tramo recto de longitud l en un campo uniforme:

**F** = I·**l** × **B**, de módulo F = B·I·l·sen θ

Es la F = B·I·l que *Máquinas* (capítulo 3) usó para calcular el par de un motor. La fuerza la sienten los electrones, pero llega a la red de átomos del cobre, porque los electrones no pueden salir del hilo: en cuanto se desvían un poco hacia un lado, la carga que se acumula en el borde crea un campo eléctrico que los retiene y que empuja a los iones. Ese campo eléctrico es, de hecho, el del efecto Hall de más abajo.

```python
N_A = 6.02214076e23                          # 1/mol, exacta
n_cu = 8960 / 0.063546 * N_A                 # un electrón libre por átomo de cobre
v_deriva = 1.0 / (n_cu * E_CHARGE * 1e-6)    # 1 A en 1 mm²
print(f"{n_cu:.3g} electrones/m³, {v_deriva * 1e3:.3f} mm/s")  # => 8.49e+28 electrones/m³, 0.074 mm/s
print(round(10 * 1.0 * 45e-6 * 1e3, 2), "mN")  # => 0.45 mN
```

Los electrones avanzan menos de una décima de milímetro por segundo, y aun así la fuerza total es considerable porque son muchísimos. La segunda línea es la fuerza del campo terrestre (45 µT, en el peor caso, perpendicular) sobre 1 m de cable con 10 A: medio milinewton, el peso de medio gramo. Con los 0,5 a 1 T de un motor, la misma corriente daría 10 N por metro de conductor.

## La ley de Biot-Savart

Falta saber cuánto **B** crea una corriente. La respuesta, que Biot y Savart midieron en 1820 con agujas imantadas, se escribe para un trozo de corriente I·d**l** situado en **r**′, visto desde un punto **r** a una distancia R = |**r** − **r**′|, en la dirección del vector unitario **R̂** que va del trozo al punto:

d**B** = (μ0/4π)·I·d**l** × **R̂** / R²

Se parece a la ley de Coulomb (capítulo 5): un factor constante, la fuente, y un 1/R². La diferencia está en el producto vectorial: el campo de un trozo de corriente es perpendicular a la vez al trozo y a la línea que va al punto, así que **rodea** la corriente en vez de salir de ella. La constante μ0 es la **permeabilidad del vacío**, que hace con el magnetismo lo que ε0 con la electricidad.

![Geometría de la ley de Biot-Savart, dibujada en el plano del papel. Un hilo curvo lleva la corriente I, con una flecha que indica su sentido. Sobre el hilo se destaca un trozo d l, una flecha corta tangente al hilo. Desde ese trozo sale un vector R, discontinuo, hasta un punto P a la derecha. En P, el campo d B del trozo se dibuja como un símbolo de punto en un círculo, es decir, saliendo del papel, perpendicular a la vez a d l y a R. Un rótulo recuerda que el módulo de d B es μ0 por I por d l por el seno del ángulo alfa entre d l y R, dividido entre cuatro pi por R al cuadrado.](figures/12-biot-savart-element.svg "Biot-Savart: cada trozo de corriente crea un campo perpendicular al trozo y a la línea que lo une con el punto")

Como con Coulomb, el campo de un circuito entero es la **suma** (la superposición) de los campos de todos sus trozos: una integral de línea a lo largo del hilo (capítulo 2). Y como en el capítulo 5, la integral se puede hacer con números, partiendo el hilo en muchos tramos cortos y sumando. Esta función vale para cualquier circuito dado como una lista de puntos:

```python
def menos(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])

def biot_savart(camino, i, p):
    """B en el punto p de una corriente i que recorre el camino (lista de puntos), tramo a tramo."""
    bx = by = bz = 0.0
    for a, b in zip(camino, camino[1:]):
        dl = menos(b, a)
        medio = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2)
        r = menos(p, medio)
        r3 = math.dist(p, medio) ** 3
        cx, cy, cz = cruz(dl, r)
        bx, by, bz = bx + cx / r3, by + cy / r3, bz + cz / r3
    k = MU0 * i / (4 * math.pi)
    return k * bx, k * by, k * bz
```

Cada tramo d**l** se evalúa en su punto medio, y d**l** × **R** / R³ es lo mismo que d**l** × **R̂** / R². Es la regla del punto medio del capítulo 2, que con tramos mucho más cortos que la distancia al punto es muy exacta.

### El hilo recto

Un hilo recto de longitud L a lo largo de z, visto desde un punto a una distancia ρ de su centro. Sumando la integral a mano (es una de las pocas que salen con papel) da B = μ0·I/(4π·ρ)·(sen α2 − sen α1), donde α1 y α2 son los ángulos con que se ven los extremos desde la perpendicular; para un hilo centrado, 2·sen α = L/√((L/2)² + ρ²). Con 1 A, un metro de hilo y un punto a 1 cm:

```python
def hilo(longitud, tramos):
    return [(0.0, 0.0, -longitud / 2 + longitud * k / tramos) for k in range(tramos + 1)]

rho = 0.01
b = biot_savart(hilo(1.0, 2000), 1.0, (rho, 0.0, 0.0))
formula = MU0 * 1.0 / (4 * math.pi * rho) * 1.0 / math.sqrt(0.25 + rho**2)
infinito = MU0 * 1.0 / (2 * math.pi * rho)
print([round(c * 1e6, 4) for c in b])  # => [0.0, 19.996, 0.0]
print(round(formula * 1e6, 4), round(infinito * 1e6, 4))  # => 19.996 20.0
```

El campo solo tiene componente y: en el punto (ρ, 0, 0), dando la vuelta al hilo en el sentido de la mano derecha (pulgar con la corriente, hacia +z; los dedos se cierran de +x hacia +y). La suma y la fórmula coinciden en todas las cifras impresas, y como el hilo es mucho más largo que la distancia, el resultado está a dos diezmilésimas del **hilo infinito**, B = μ0·I/(2π·ρ): **2 µT por amperio a 10 cm**, una regla útil para estimar cuánto campo deja un cable cerca de un sensor. El capítulo 13 lo sacará en una línea con la ley de Ampère.

### La espira

Una espira circular de radio R en el plano z = 0. En su eje, por simetría, las componentes laterales de los trozos opuestos se cancelan y queda solo la axial: B = μ0·I·R²/(2·(R² + z²)^{3/2}), que en el centro vale μ0·I/(2R). Fuera del eje no hay una fórmula elemental (sale con integrales elípticas), pero la suma numérica no distingue un punto de otro:

```python
def espira(radio, tramos, z=0.0):
    return [(radio * math.cos(2 * math.pi * k / tramos), radio * math.sin(2 * math.pi * k / tramos), z)
            for k in range(tramos + 1)]

R = 0.075
anillo = espira(R, 720)
for z in (0.0, R / 2, R):
    bz = biot_savart(anillo, 1.0, (0.0, 0.0, z))[2]
    teoria = MU0 * R**2 / (2 * (R**2 + z**2) ** 1.5)
    print(f"z = {z * 1e3:4.1f} mm: {bz * 1e6:.4f} µT, fórmula {teoria * 1e6:.4f} µT")
```

```text
z =  0.0 mm: 8.3777 µT, fórmula 8.3776 µT
z = 37.5 mm: 5.9946 µT, fórmula 5.9945 µT
z = 75.0 mm: 2.9619 µT, fórmula 2.9619 µT
```

Con 720 tramos, la diferencia es de una parte en cien mil. El campo en el eje cae a la mitad hacia z = 0,77·R y, lejos, como 1/z³: la espira se ve desde lejos como un **dipolo magnético**, igual que dos cargas opuestas se ven como un dipolo eléctrico (capítulo 5). El capítulo 14 sacará partido de esa equivalencia. Fuera del eje la espira dibuja el patrón de la figura: las líneas de **B** pasan por dentro de la espira, salen por una cara y se cierran por fuera alrededor del hilo, sin empezar ni acabar en ningún sitio.

![Líneas de campo de una espira circular, en un corte por un plano que contiene su eje. El eje z es vertical. El hilo de la espira corta el plano en dos puntos, a la izquierda y a la derecha del eje, a una distancia R: en el de la izquierda la corriente sale del papel (un punto) y en el de la derecha entra (una cruz). Las líneas de B, en azul y con flechas, suben por el centro de la espira, casi rectas y paralelas cerca del eje, se abren por arriba, bajan por fuera y se cierran por debajo, rodeando cada uno de los dos puntos del hilo como círculos deformados, más apretados cuanto más cerca del hilo.](figures/12-loop-field-lines.svg "Las líneas de B de una espira: atraviesan la espira, se cierran por fuera y rodean el hilo")

### El solenoide

Un solenoide son muchas espiras seguidas. Su campo es la suma de los de todas ellas, y en el eje se puede sumar con la fórmula de la espira; el resultado para un solenoide de longitud L con n = N/L espiras por metro, en su centro, es B = μ0·n·I·L/√(L² + 4R²), que para un solenoide largo tiende a **μ0·n·I** (el capítulo 13 lo deduce con Ampère). En la boca vale justo la mitad:

```python
def solenoide_eje(radio, largo, espiras, i, z):
    total = 0.0
    for k in range(espiras):
        zk = -largo / 2 + largo * (k + 0.5) / espiras
        total += MU0 * i * radio**2 / (2 * (radio**2 + (z - zk) ** 2) ** 1.5)
    return total

N_SOL, L_SOL, R_SOL = 500, 0.20, 0.01
n_sol = N_SOL / L_SOL
centro = solenoide_eje(R_SOL, L_SOL, N_SOL, 1.0, 0.0)
boca = solenoide_eje(R_SOL, L_SOL, N_SOL, 1.0, L_SOL / 2)
print(round(centro / (MU0 * n_sol), 4), round(boca / centro, 4))  # => 0.995 0.5019
```

Con un solenoide de 20 cm y 1 cm de radio, el centro está a un 0,5 % de μ0·n·I y la boca, a la mitad (algo más, porque el centro tampoco llega a μ0·n·I). La mitad es superposición: dos solenoides iguales puestos uno a continuación del otro dan en la junta el campo de uno infinito, y cada uno aporta la mitad.

## Dos hilos paralelos y la definición del amperio

Juntando las dos leyes, la fuerza entre dos hilos paralelos e infinitos separados una distancia d es inmediata: el primero crea B = μ0·I1/(2π·d) en el segundo, que siente I2·l·B. Por metro:

F/l = μ0·I1·I2/(2π·d)

Se atraen si las corrientes van en el mismo sentido y se repelen si van en sentidos opuestos (al revés que las cargas). Hasta 2019, esta era la **definición del amperio**: la corriente que, en dos hilos paralelos e infinitos separados 1 m en el vacío, produce una fuerza de 2·10⁻⁷ N por metro. Eso fijaba μ0 = 4π·10⁻⁷ N/A² exactamente, por definición.

Desde la redefinición del SI de 2019, el amperio se define con la carga elemental y μ0 es una magnitud **medida**: el capítulo 1 cuenta el cambio y por qué no afecta a la ingeniería. Lo que no contaba es de dónde sale la medida: μ0 = 2·α·h/(e²·c), donde h, e y c son exactas y α, la constante de estructura fina, se mide en experimentos de física atómica.

```python
H_PLANCK = 6.62607015e-34                    # J·s, exacta
ALFA = 7.2973525643e-3                       # constante de estructura fina, CODATA 2022
C0 = 299_792_458.0
mu0_medida = 2 * ALFA * H_PLANCK / (E_CHARGE**2 * C0)
print(f"{mu0_medida:.10e}", f"{MU0:.10e}")  # => 1.2566370613e-06 1.2566370613e-06
print(f"{MU0 / (4e-7 * math.pi) - 1:.1e}")  # => -1.3e-10
print(f"{MU0 * 1 * 1 / (2 * math.pi * 1.0):.10e}")  # => 1.9999999997e-07
```

Con la α de CODATA 2022 sale el mismo μ0 que usa el libro, −1,3·10⁻¹⁰ por debajo de 4π·10⁻⁷ (capítulo 1), y la fuerza de la antigua definición vale ahora 1,9999999997·10⁻⁷ N por metro.

!!! nota "Ley o modelo"
    La fuerza de Lorentz y la superposición son leyes, con precisiones de muchas cifras. La ley de Biot-Savart, tal como está escrita, es exacta solo para **corrientes estacionarias** (que no cambian con el tiempo): para corrientes que varían, el campo de cada trozo llega con retraso (capítulo 26). Mientras el circuito sea mucho más pequeño que la longitud de onda, el retraso no se nota y Biot-Savart vale: es la misma aproximación cuasiestática que hace funcionar la teoría de circuitos (capítulo 1).

## El efecto Hall

Haz pasar una corriente I a lo largo de una tira de un conductor de grosor t, con un campo **B** perpendicular a la cara grande. Los portadores, que se mueven a lo largo de la tira, sienten q·**v**d × **B**, que los empuja hacia uno de los bordes. Se acumulan allí (y falta carga en el borde contrario) hasta que el campo eléctrico de esa acumulación, **E**H, empuja con la misma fuerza en sentido opuesto: q·EH = q·vd·B. A partir de ahí los portadores siguen recto, y entre los dos bordes, separados una anchura w, queda una tensión VH = EH·w. Con vd = I/(n·q·w·t):

VH = I·B/(n·q·t)

![Esquema del efecto Hall, con una tira rectangular de un material conductor vista desde arriba. La corriente I entra por el lado izquierdo y sale por el derecho. La densidad de flujo B sale del papel en toda la tira, dibujada como una rejilla de puntos en círculos. Una flecha azul muestra el camino de los electrones, que se mueven contra la corriente, de derecha a izquierda, y se curvan hacia el borde de abajo, que queda cargado negativamente (signos menos); el borde de arriba se queda con carga positiva (signos más). Un voltímetro conectado entre los dos bordes mide la tensión Hall VH. Un rótulo indica que VH es igual a I por B entre n, q y t, donde t es el grosor de la tira, perpendicular al papel.](figures/12-hall-bar.svg "El efecto Hall: los portadores se apilan en un borde hasta que su campo eléctrico compensa la fuerza magnética")

La fórmula dice tres cosas útiles:

- **VH es proporcional a B**: con I fija, la tira es un medidor de campo. Es el principio de todos los sensores Hall.
- **Es inversamente proporcional a n**: en un metal, con sus 10²⁹ portadores por metro cúbico, la tensión es ridícula; en un semiconductor, con muchos menos, es miles o millones de veces mayor. Por eso los sensores Hall son de silicio, arseniuro de galio o antimoniuro de indio.
- **Su signo depende del de q**: Hall lo descubrió en 1879 y su medida fue la primera prueba de que en algunos materiales (los semiconductores de tipo p) la corriente la llevan cargas positivas, los huecos.

```python
def v_hall(i, b, n, t, q=E_CHARGE):
    return i * b / (n * q * t)

print(f"{v_hall(1.0, 1.0, n_cu, 0.1e-3) * 1e6:.3f} µV")  # => 0.735 µV
print(f"{v_hall(1e-3, 0.01, 1e22, 10e-6) * 1e3:.2f} mV")  # => 0.62 mV
print(f"{n_cu / 1e22:.2g}")  # => 8.5e+06
```

Una tira de cobre de 0,1 mm, con 1 A y nada menos que 1 T, da 0,7 µV: inmedible al lado de las tensiones termoeléctricas de las conexiones. Una placa de silicio dopado con 10¹⁶ átomos por centímetro cúbico (10²² m⁻³, un dopado corriente), de 10 µm de grosor, con 1 mA y 10 mT, da 0,62 mV, ocho millones y medio de veces lo que daría el cobre en las mismas condiciones (el cociente de las densidades de portadores). Sigue siendo poco: por eso un sensor Hall integrado lleva un amplificador junto a la placa. (Es el modelo más sencillo, de portadores libres con la misma velocidad; en algunos metales el signo medido ni siquiera es el que da esta fórmula.)

Un sensor Hall integrado como el **DRV5055** de Texas Instruments, el que usarás en el proyecto del capítulo 15, lleva junto a la placa Hall un amplificador, un circuito de compensación de temperatura y otro de **cancelación del offset** (hoja de datos SBAS640C, sección 6.1): la placa nunca es perfectamente simétrica, y con B = 0 ya da una pequeña tensión que, sin corregir, se confundiría con un campo. Mide la componente de **B** perpendicular a la cara marcada del encapsulado. La versión A1 alimentada a 5 V da 2,5 V sin campo y 100 mV por cada mT (±5 %), hasta ±21 mT; como es **ratiométrico**, el reposo y la sensibilidad escalan con la alimentación, así que un ADC que use la misma tensión como referencia lee lo mismo aunque el USB dé 4,8 V (capítulo 16 de *Electrónica digital*).

```python
def drv5055_a1(b_mT, vcc=5.0):
    """Salida típica de un DRV5055A1: VCC/2 más 100 mV/mT escalados con VCC (hoja, ecuación 1)."""
    return vcc / 2 + b_mT * 0.100 * vcc / 5.0

print(round(drv5055_a1(1.798), 4), round(drv5055_a1(0.045), 4))  # => 2.6798 2.5045
```

Las bobinas del capítulo 15 a 1 A (1,8 mT) mueven la salida 180 mV; el campo de la Tierra, 4,5 mV, menos de un escalón del ADC del ATmega (4,9 mV). Medir el primero será fácil; el segundo pedirá ingenio.

## Con el ordenador

La misma función da el campo fuera del eje. Esta tabla da (Bρ, Bz), en µT, a 0,5·R, 0,8·R y 1,5·R del eje, en el plano de la espira de 75 mm con 1 A y a media altura de radio por encima: en el plano no hay componente radial y Bz crece hacia el hilo; fuera de él aparece Bρ, que se abre hacia fuera como las líneas de la figura.

```python
for z in (0.0, R / 2):
    fila = []
    for rho in (R / 2, 0.8 * R, 1.5 * R):
        bx, _, bz = biot_savart(anillo, 1.0, (rho, 0.0, z))
        fila.append(f"({bx * 1e6:5.2f}, {bz * 1e6:6.2f})")
    print(f"z = {z / R:.1f} R:", " ".join(fila))
```

```text
z = 0.0 R: ( 0.00,  10.44) ( 0.00,  18.91) ( 0.00,  -2.39)
z = 0.5 R: ( 2.16,   5.79) ( 3.96,   4.40) ( 1.71,  -0.58)
```

En el plano de la espira, a 1,5·R (fuera del hilo), Bz es **negativo**: las líneas que se cierran por fuera bajan. Ese cambio de signo es el que hace que dos espiras separadas puedan compensarse en el centro, según a qué distancia estén. Si colocas dos espiras iguales en el mismo eje, a ±d/2, la segunda derivada del campo en el centro se anula justo cuando d = R: es la **condición de Helmholtz**, que da el campo más uniforme posible con dos espiras. Pruébalo sumando las dos con la fórmula del eje:

```python
def eje_espira(radio, z):
    return MU0 * radio**2 / (2 * (radio**2 + z**2) ** 1.5)

def par(radio, separacion, z):
    return eje_espira(radio, z - separacion / 2) + eje_espira(radio, z + separacion / 2)

for d in (0.8 * R, R, 1.2 * R):
    cambio = par(R, d, R / 5) / par(R, d, 0.0) - 1
    print(f"d = {d / R:.1f} R: a R/5 del centro, {cambio:+.3%}")
```

```text
d = 0.8 R: a R/5 del centro, -1.715%
d = 1.0 R: a R/5 del centro, -0.176%
d = 1.2 R: a R/5 del centro, +1.232%
```

Con las espiras demasiado juntas, el campo cae al alejarse del centro; demasiado separadas, sube (hay un hueco en medio). Con d = R, a 15 mm del centro el campo solo cambia un 0,18 %: como se anulan en el centro las tres primeras derivadas (la primera y la tercera, por simetría), la desviación crece con la cuarta potencia de la distancia. El capítulo 15 construye ese par de bobinas y comprueba la uniformidad con un sensor.

## En la mesa: la brújula de Ørsted

En 1820 Ørsted vio que una brújula se desviaba junto a un hilo con corriente. Repetirlo con números es la forma más barata de comprobar μ0·I/(2π·ρ), porque la referencia es el propio campo de la Tierra.

Necesitas una brújula pequeña de aguja (o de las de buceo, que estabilizan mejor), una fuente de laboratorio con limitación de corriente, una resistencia de potencia de 2,2 Ω y 10 W (para que la fuente no trabaje en cortocircuito), un amperímetro y un metro de cable rígido de 1,5 mm². Lejos de la mesa cualquier cosa de hierro (tornillos, flexos, la carcasa de la fuente) y de imanes.

1. Deja la brújula sobre la mesa y espera a que apunte al norte. Pasa el cable **recto y en la dirección norte-sur**, justo por debajo de la brújula, pegado con cinta: que el centro del cable quede a unos 10 mm del eje de la aguja (mide el grosor de la caja y suma el radio del cable). El cable de vuelta, a más de 50 cm.
2. Pon la fuente en modo de corriente: 0,5 A, 1 A, 1,5 A y 2 A, con la tensión limitada a 6 V. Anota el ángulo en cada caso, y vuelve a anotar con la corriente invertida.

El hilo crea un campo horizontal y perpendicular a él, es decir, hacia el este o el oeste, y la aguja se orienta según la suma de ese campo y la componente horizontal del terrestre, que en Madrid es de unos 25,8 µT (modelo WMM2025 de la NOAA y el BGS para 2027, calculado para 40,4° N y 3,7° O; en el resto de la Península va de 24 a 27 µT). El ángulo es θ = arctan(Bhilo/BH):

```python
B_H = 25.8e-6                                # T, componente horizontal en Madrid (WMM2025)
for i in (0.5, 1.0, 1.5, 2.0):
    b_hilo = MU0 * i / (2 * math.pi * 0.010)
    print(f"{i} A: {b_hilo * 1e6:4.1f} µT, {math.degrees(math.atan(b_hilo / B_H)):4.1f}°")
```

```text
0.5 A: 10.0 µT, 21.2°
1.0 A: 20.0 µT, 37.8°
1.5 A: 30.0 µT, 49.3°
2.0 A: 40.0 µT, 57.2°
```

Al invertir la corriente, el mismo ángulo hacia el otro lado. La distancia manda: un milímetro de error en los 10 mm es un 10 % de campo, unos 3° a 1 A. Despejando Bhilo = BH·tan θ, la recta frente a la corriente tiene que pasar por el origen con una pendiente de 20 µT/A. (2 A en 2,2 Ω son 8,8 W en la resistencia: que no la toque nada y apaga entre medidas.)

## Avería

Una compañera repite la práctica con un cable de dos conductores (el de una lámpara, con la ida y la vuelta pegadas) y la brújula apenas se mueve: menos de 2° con 2 A. Ha comprobado la corriente con el amperímetro y la distancia con el calibre: 10 mm entre la aguja y el centro del cable.

<details class="ej" markdown="1">
<summary>¿Por qué no se mueve, y cuánto debería moverse?</summary>

Los dos conductores llevan la misma corriente en sentidos opuestos y están a unos 3 mm uno del otro. Sus campos tienen sentidos contrarios y casi el mismo módulo, porque la brújula está casi a la misma distancia de los dos: lo que queda es la diferencia, que cae como 1/ρ² en vez de 1/ρ.

```python
def campo_par(i, d_brujula, separacion):
    """Los dos conductores en un plano horizontal, uno a cada lado de la vertical de la aguja."""
    total = 0.0
    for signo, x in ((1, -separacion / 2), (-1, separacion / 2)):
        dist2 = d_brujula**2 + x**2
        total += signo * MU0 * i / (2 * math.pi * dist2) * d_brujula   # componente horizontal
    return total

print(round(campo_par(2.0, 0.010, 0.003) * 1e6, 6))  # => 0.0
```

Si los dos conductores quedan uno al lado del otro en horizontal, simétricos respecto a la aguja, sus campos horizontales se cancelan exactamente. Si quedan uno encima del otro (el cable apoyado de canto), no se cancelan del todo:

```python
def campo_vertical(i, d_brujula, separacion):
    cerca, lejos = d_brujula - separacion / 2, d_brujula + separacion / 2
    return MU0 * i / (2 * math.pi) * (1 / cerca - 1 / lejos)

b_resto = campo_vertical(2.0, 0.010, 0.003)
print(round(b_resto * 1e6, 1), "µT,", round(math.degrees(math.atan(b_resto / B_H)), 1), "°")  # => 12.3 µT, 25.4 °
```

Con el cable de canto quedarían 12,3 µT y unos 25°; tumbado, nada. Ella mide menos de 2°, así que su cable está casi plano. La moraleja es la de *Diseño de placas* (capítulo 9): **una corriente y su retorno juntos casi no crean campo lejos de ellos**. Por eso los cables llevan los dos conductores juntos o trenzados, y la práctica necesita el retorno lejos, a más de 50 cm, donde su campo es menos de un 2 % del de la ida.
</details>

## Resumen

- La **fuerza de Lorentz**, **F** = q·(**E** + **v** × **B**), define **B**: la parte magnética es perpendicular a la velocidad, no hace trabajo y curva las trayectorias en círculos de radio m·v/(|q|·B) o en hélices.
- Sobre un hilo, la suma de las fuerzas sobre sus portadores es **F** = I·**l** × **B**: la F = B·I·l de los motores. Los electrones derivan a décimas de milímetro por segundo, pero son tantos que la fuerza es grande.
- La **ley de Biot-Savart**, d**B** = (μ0/4π)·I·d**l** × **R̂**/R², da el campo de un trozo de corriente: rodea la corriente en vez de salir de ella. El de un circuito es la suma de todos sus trozos, y se calcula con números para cualquier forma.
- Resultados que conviene recordar: hilo infinito μ0·I/(2π·ρ) (2 µT por amperio a 10 cm); centro de una espira μ0·I/(2R); centro de un solenoide largo μ0·n·I, y la mitad en su boca. Lejos, una espira es un dipolo (1/z³).
- Dos espiras coaxiales separadas un radio (**Helmholtz**) dan un campo muy uniforme en el centro: un 0,18 % de variación a R/5 en el eje.
- Desde 2019, el amperio se define con la carga del electrón y μ0 es una magnitud medida, 1,25663706127·10⁻⁶ N/A², a −1,3·10⁻¹⁰ de 4π·10⁻⁷: no cambia nada en ingeniería.
- El **efecto Hall** da una tensión VH = I·B/(n·q·t), proporcional a B e inversamente proporcional a la densidad de portadores: inmedible en un metal y útil en un semiconductor. Un sensor como el DRV5055 lleva la placa Hall, su amplificador y la cancelación del offset, y da 100 mV/mT sobre 2,5 V.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un electrón y un protón entran con la misma velocidad en el mismo campo B, perpendicular a su velocidad. ¿Cuál describe el círculo más grande, cuánto más, y en qué sentido gira cada uno?</summary>

El radio es m·v/(|q|·B): las dos cargas tienen el mismo |q| y la misma v, así que el radio va con la masa. El protón (1,67262192595·10⁻²⁷ kg en CODATA 2022) pesa 1836 veces más que el electrón, y su círculo es 1836 veces mayor.

```python
M_P = 1.67262192595e-27
print(round(M_P / M_E, 2))  # => 1836.15
```

Giran en sentidos opuestos: la fuerza q·**v** × **B** cambia de signo con la carga. Con **B** saliendo del papel, el protón gira en el sentido de las agujas del reloj y el electrón al revés. En un espectrómetro de masas se aprovecha justo esto: iones con la misma carga y la misma energía caen en sitios distintos según su masa. Y la fuerza no les cambia la velocidad a ninguno de los dos: en un campo magnético estático, ninguna partícula gana ni pierde energía.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula con biot_savart el campo en el centro de una espira cuadrada de 10 cm de lado con 1 A y compáralo con el de una espira circular del mismo perímetro.</summary>

El cuadrado se da con sus cuatro vértices y cada lado partido en tramos; cada lado es un hilo finito visto desde su perpendicular a media distancia, así que la fórmula del hilo da el resultado exacto: 4 × μ0·I/(4π·a/2)·√2/2 · 2/2, que simplificado es 2√2·μ0·I/(π·a).

```python
def poligono(vertices, tramos_por_lado):
    puntos = []
    for a, b in zip(vertices, vertices[1:] + vertices[:1]):
        for k in range(tramos_por_lado):
            f = k / tramos_por_lado
            puntos.append((a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1]), 0.0))
    return puntos + puntos[:1]

lado = 0.10
cuadrado = poligono([(-lado / 2, -lado / 2), (lado / 2, -lado / 2), (lado / 2, lado / 2), (-lado / 2, lado / 2)], 200)
b_cuadrado = biot_savart(cuadrado, 1.0, (0.0, 0.0, 0.0))[2]
print(round(b_cuadrado * 1e6, 3), round(2 * math.sqrt(2) * MU0 / (math.pi * lado) * 1e6, 3))  # => 11.314 11.314
radio = 4 * lado / (2 * math.pi)
print(round(MU0 / (2 * radio) * 1e6, 3))  # => 9.87
```

11,31 µT el cuadrado frente a 9,87 µT el círculo del mismo perímetro: el cuadrado da un 15 % más. Con el mismo hilo, el cuadrado tiene sus trozos más cerca del centro en promedio (el punto medio de cada lado está a 5 cm, frente a los 6,4 cm del radio del círculo), y el 1/R² premia la cercanía más de lo que castigan las esquinas lejanas. Pero el círculo encierra más área (127 cm² frente a 100), y lejos de la espira lo que cuenta es el área (capítulo 14): a distancia, el círculo gana.
</details>

<details class="ej" markdown="1">
<summary>3. En una placa, una pista lleva 3 A hacia un regulador y pasa a 5 mm por debajo de un magnetómetro (el chip de una brújula electrónica, que mide campos de microteslas). ¿Cuánto error introduce, y qué harías?</summary>

A 5 mm, la pista se comporta casi como un hilo infinito (es mucho más larga que la distancia):

```python
error = MU0 * 3.0 / (2 * math.pi * 0.005)
print(round(error * 1e6), "µT")  # => 120 µT
```

120 µT, casi tres veces el campo de la Tierra: la brújula apuntaría donde le diga la pista, no al norte. Y si la corriente cambia con la carga, el error también. Dos remedios, de mejor a peor: llevar el retorno de esa corriente justo por debajo de la pista, en la capa de masa (como en la avería, el campo de la ida y la vuelta casi se cancela lejos de ellas: *Diseño de placas*, capítulo 9), y alejar el magnetómetro de cualquier corriente grande, porque el campo cae solo como 1/ρ. Calibrar no sirve si la corriente varía. Por eso las hojas de datos de los magnetómetros piden una zona libre de pistas de potencia y de piezas de hierro (los tornillos y los inductores también desvían el campo, capítulo 14).
</details>
