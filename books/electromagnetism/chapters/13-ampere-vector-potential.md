# La ley de Ampère y el potencial vector

La ley de Biot-Savart (capítulo 12) da el campo de cualquier circuito, pero a cambio de una suma sobre todos sus trozos. En electrostática pasaba lo mismo con Coulomb, y la ley de Gauss (capítulo 6) resolvía en una línea los problemas con simetría. El magnetismo tiene dos leyes equivalentes a esa: la **ley de Ampère**, que relaciona la circulación de **B** con la corriente que atraviesa un camino, y **∇·B = 0**, que dice que no hay cargas magnéticas. Con ellas, el campo de un cable grueso, de un coaxial, de un toroide o de un solenoide largo sale casi sin cuentas, y se entiende de golpe por qué un coaxial o un toroide no dejan campo fuera.

*Máquinas eléctricas* (capítulo 2) ya usó la ley de Ampère en su forma de circuito magnético, comprobada con un cuadrado alrededor de un cable. Aquí vas a ver su forma diferencial, ∇×**B** = μ0·**J**, por qué vale para cualquier corriente cerrada y no solo con simetría, dónde deja de valer (en un condensador que se carga) y la herramienta que la complementa: el **potencial vector A**, el equivalente magnético del potencial V, que convierte la magnetostática en el mismo problema de Poisson del capítulo 9 y que el capítulo 17 usará para calcular inductancias.

## La circulación de B

Elige un camino cerrado C y suma **B**·d**l** a lo largo de él (una integral de línea, capítulo 2). La ley de Ampère dice que, en el vacío y con corrientes estacionarias:

∮C **B**·d**l** = μ0·Ienc

donde Ienc es la corriente que atraviesa cualquier superficie que tenga a C por borde, con el signo de la regla de la mano derecha (los dedos siguen el camino; el pulgar marca qué corriente cuenta como positiva). En *Máquinas* la viste escrita con **H** = **B**/μ0, que en el vacío es lo mismo; el capítulo 14 explica por qué con materiales magnéticos conviene **H**.

Alrededor de un hilo recto la comprobación es inmediata, y *Máquinas* la hizo con un cuadrado descentrado. Más interesante es ver que vale también sin simetría ninguna. El campo de una espira circular no es tangente a ningún círculo sencillo, pero la circulación a lo largo de un camino que se enrosca en el hilo es μ0·I, y la de uno que no lo abraza es cero. La función de Biot-Savart del capítulo 12, otra vez:

```python
import math

MU0 = 1.25663706127e-6

def cruz(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])

def biot_savart(camino, i, p):
    bx = by = bz = 0.0
    for a, b in zip(camino, camino[1:]):
        dl = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        medio = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2)
        r = (p[0] - medio[0], p[1] - medio[1], p[2] - medio[2])
        r3 = math.dist(p, medio) ** 3
        cx, cy, cz = cruz(dl, r)
        bx, by, bz = bx + cx / r3, by + cy / r3, bz + cz / r3
    k = MU0 * i / (4 * math.pi)
    return k * bx, k * by, k * bz

R = 0.075
anillo = [(R * math.cos(2 * math.pi * k / 720), R * math.sin(2 * math.pi * k / 720), 0.0) for k in range(721)]
```

El camino es un círculo de radio 2 cm en el plano xz, centrado en el punto (cx, 0, 0). Si cx = R, rodea el hilo de la espira (que pasa por ese punto en dirección +y); si cx = 0, está en el centro de la espira y no lo abraza:

```python
def circulacion(campo, centro_x, radio, tramos=200):
    total = 0.0
    for k in range(tramos):
        a0, a1 = 2 * math.pi * k / tramos, 2 * math.pi * (k + 1) / tramos
        p0 = (centro_x + radio * math.cos(a0), 0.0, radio * math.sin(a0))
        p1 = (centro_x + radio * math.cos(a1), 0.0, radio * math.sin(a1))
        medio = ((p0[0] + p1[0]) / 2, 0.0, (p0[2] + p1[2]) / 2)
        b = campo(medio)
        total += sum(bk * (q1 - q0) for bk, q0, q1 in zip(b, p0, p1))
    return total

campo_espira = lambda p: biot_savart(anillo, 1.0, p)
print(round(circulacion(campo_espira, R, 0.02) / MU0, 3))  # => -1.0
print(abs(circulacion(campo_espira, 0.0, 0.02) / MU0) < 1e-9)  # => True
```

Con 1 A, la circulación alrededor del hilo es μ0 por un amperio (el signo menos dice que este camino, recorrido de +x hacia +z, ve la corriente entrando; dado al revés, saldría +1). Dentro de la espira, cero: aunque **B** es allí más intenso, lo que sube por un lado del camino baja por el otro. La ley no dice que **B** sea pequeño donde no hay corriente; dice que su **circulación** lo es.

!!! nota "Ampère no sustituye a Biot-Savart"
    La ley de Ampère es siempre cierta (para corrientes estacionarias), pero solo sirve para **calcular** B cuando la simetría permite sacarlo de la integral: cuando se sabe de antemano que B es tangente al camino y constante a lo largo de él. Con la espira, la circulación sale μ0·I en cualquier camino que la abrace, y no por eso sabes cuánto vale B en ningún punto. Es lo mismo que pasaba con la ley de Gauss en el capítulo 6.

## La forma diferencial: ∇×B = μ0·J

El teorema de Stokes (capítulo 3) dice que la circulación de un campo alrededor de un camino es el flujo de su **rotacional** a través de la superficie que encierra: ∮**B**·d**l** = ∫(∇×**B**)·d**S**. La corriente que atraviesa esa superficie es el flujo de la densidad de corriente: Ienc = ∫**J**·d**S** (capítulo 11). Como la ley vale para **cualquier** superficie, por pequeña que sea, los integrandos tienen que ser iguales punto a punto:

∇×**B** = μ0·**J**

El rotacional mide cuánto «gira» un campo alrededor de un punto (capítulo 3): la circulación por unidad de área en un camino muy pequeño. Esta ecuación dice que **B** solo gira donde hay corriente. Fuera de los conductores, ∇×**B** = 0 aunque las líneas de campo sean círculos: el campo de un hilo, μ0·I/(2π·ρ), da vueltas, pero su intensidad cae justo lo necesario para que la circulación por un camino que no abrace el hilo se anule.

Compruébalo con diferencias finitas en un cable grueso de radio a con corriente uniforme. Ampère con un círculo de radio ρ dentro del cable encierra la fracción ρ²/a² de la corriente, así que B·2πρ = μ0·I·ρ²/a² y **B crece linealmente** dentro (B = μ0·I·ρ/(2π·a²)); fuera es el del hilo. La componente z del rotacional en el plano es ∂By/∂x − ∂Bx/∂y:

```python
def b_cable(i, a, x, y):
    """(Bx, By) de un cable recto de radio a con corriente i uniforme saliendo del papel."""
    rho2 = x * x + y * y
    f = MU0 * i / (2 * math.pi) * (1 / a**2 if rho2 < a * a else 1 / rho2)
    return -f * y, f * x

def rot_z(campo, x, y, h=1e-6):
    dby_dx = (campo(x + h, y)[1] - campo(x - h, y)[1]) / (2 * h)
    dbx_dy = (campo(x, y + h)[0] - campo(x, y - h)[0]) / (2 * h)
    return dby_dx - dbx_dy

A_CABLE, I_CABLE = 1e-3, 10.0
j = I_CABLE / (math.pi * A_CABLE**2)
campo = lambda x, y: b_cable(I_CABLE, A_CABLE, x, y)
print(round(rot_z(campo, 0.3e-3, 0.2e-3) / (MU0 * j), 6))  # => 1.0
print(abs(rot_z(campo, 3e-3, 1e-3) / (MU0 * j)) < 1e-6)  # => True
```

Dentro del cobre, el rotacional es exactamente μ0·J; fuera, cero. La forma integral sirve para calcular con simetría; la diferencial es la que se programa en un simulador (en el capítulo 25, el FDTD), porque es local: relaciona el campo en un punto con la corriente en ese mismo punto.

## Cuatro geometrías con simetría

### Cable grueso

Dentro, B = μ0·I·ρ/(2π·a²), que sube desde cero en el eje hasta μ0·I/(2π·a) en la superficie; fuera, μ0·I/(2π·ρ). El máximo está en la superficie: un hilo de 2 mm de diámetro con 10 A tiene allí 2 mT. Ese campo dentro del cobre es el que, con corriente alterna, empuja la corriente hacia fuera (el efecto pelicular, capítulo 21).

### El coaxial

Un coaxial lleva la corriente de ida por el conductor interior y la de vuelta por la malla. Un círculo entre los dos conductores encierra solo la ida: B = μ0·I/(2π·ρ), como si la malla no existiera. Un círculo **por fuera de la malla** encierra la ida y la vuelta, y la suma es cero: por simetría, B·2πρ = 0, así que **fuera de un coaxial no hay campo magnético**. Con el coaxial de referencia del libro, un Belden 8240 (RG-58) de 0,838 mm de conductor interior y 2,95 mm de dieléctrico (capítulo 8):

```python
A_COAX, B_COAX = 0.8382e-3 / 2, 2.95e-3 / 2      # m, radios del interior y de la malla
def b_coax(i, rho):
    if rho < A_COAX:
        return MU0 * i * rho / (2 * math.pi * A_COAX**2)
    return MU0 * i / (2 * math.pi * rho) if rho < B_COAX else 0.0

print([round(b_coax(1.0, r) * 1e6) for r in (A_COAX / 2, A_COAX, B_COAX * 0.999, 3e-3)])  # => [239, 477, 136, 0]
flujo_por_metro = MU0 * 1.0 / (2 * math.pi) * math.log(B_COAX / A_COAX)
print(round(flujo_por_metro * 1e9, 1), "nWb por metro y por amperio")  # => 251.7 nWb por metro y por amperio
```

Con 1 A, 477 µT en la superficie del conductor interior, 136 µT junto a la malla y nada fuera. El flujo que atraviesa por metro el espacio entre los dos conductores es μ0·I/(2π)·ln(b/a): por amperio, 251,7 nWb, que es la **inductancia por metro** del coaxial a alta frecuencia, 251,7 nH/m. El capítulo 17 explicará por qué la inductancia es flujo entre corriente (y qué añade el campo dentro del cobre), y el 23 la combinará con los 99,5 pF/m del capítulo 8 para dar la impedancia característica.

![Gráfica del módulo de B frente a la distancia ρ al eje en el coaxial de referencia con 1 A, de 0 a 2 mm. Dentro del conductor interior, hasta 0,42 mm, B sube en línea recta desde cero hasta 477 µT. Entre el conductor interior y la malla, de 0,42 a 1,475 mm, baja como 1/ρ hasta 136 µT. En la malla, dibujada como un tubo delgado, cae de golpe a cero, y fuera del cable vale cero. Unas bandas sombreadas marcan el conductor interior y la malla, y un rótulo recuerda que fuera B vale cero.](figures/13-coax-b-profile.svg "El campo de un coaxial: crece dentro del conductor, cae como 1/ρ en el dieléctrico y se anula fuera de la malla")

La consecuencia práctica es enorme: un coaxial no induce tensiones en lo que tiene al lado ni se las dejan inducir (dentro de ciertos límites: la malla real tiene huecos y su corriente se reparte de forma desigual a baja frecuencia). La misma idea, en una placa, es la de llevar el retorno justo debajo de la pista (*Diseño de placas*, capítulo 9): no es un coaxial perfecto, pero se le parece.

(La malla se ha tomado como un tubo de grosor nulo, con la corriente en su superficie. En una malla de verdad, de algunas décimas de milímetro, B cae a cero dentro de ella de forma gradual; fuera da igual.)

### El toroide

Un toroide es un solenoide doblado en forma de rosquilla, con N espiras repartidas por igual. Por simetría, B es tangente a los círculos concéntricos con el eje del toroide. Un círculo de radio ρ **dentro** del núcleo encierra N veces la corriente: B·2πρ = μ0·N·I, B = μ0·N·I/(2π·ρ). Uno por dentro del agujero no encierra nada, y uno por fuera del toroide encierra N corrientes subiendo y N bajando: en los dos, B = 0.

```python
N_TOR, I_TOR = 100, 1.0
for rho_mm in (10, 12.5, 15):
    print(rho_mm, "mm:", round(MU0 * N_TOR * I_TOR / (2 * math.pi * rho_mm * 1e-3) * 1e3, 3), "mT")
```

```text
10 mm: 2.0 mT
12.5 mm: 1.6 mT
15 mm: 1.333 mT
```

El campo no es uniforme en el núcleo: con 10 mm por dentro y 15 por fuera, varía un 50 % de un borde a otro, y el material se satura primero en el borde interior. Por eso las hojas de datos de los núcleos toroidales dan una **longitud magnética efectiva** le que no es la circunferencia media sino una media ponderada (el circuito magnético de *Máquinas*, capítulo 2, la usaba como dato). Y como fuera de un toroide ideal no hay campo, una bobina toroidal casi no capta ni emite: por eso se usan en filtros de red y en convertidores (las bobinas blindadas del capítulo 26 de *Electrónica de potencia* buscan lo mismo). Casi, porque el hilo avanza al dar la vuelta, y el toroide entero se comporta como **una espira** de su radio medio: un toroide real tiene el campo de una espira, muy pequeño comparado con el del interior, pero no nulo.

### El solenoide largo

Dentro de un solenoide muy largo, B es paralelo al eje y uniforme; fuera, casi nulo (el flujo que vuelve por fuera se reparte en un espacio infinito). Un rectángulo con un lado de longitud l dentro y otro fuera encierra n·l espiras: B·l = μ0·n·l·I, así que **B = μ0·n·I**, sin depender del radio ni de la posición dentro. El capítulo 12 lo comprobó sumando espiras: un 0,5 % por debajo en el centro de un solenoide de 20 cm con 1 cm de radio, y la mitad en la boca. La figura muestra la diferencia con el ideal: dentro, las líneas van paralelas y apretadas, pero en las bocas se abren y vuelven por fuera, muy separadas (B pequeño).

![Líneas de campo de un solenoide de longitud cuatro veces su radio, en un corte por un plano que contiene su eje, horizontal. Las dieciséis espiras cortan el plano en dos filas de marcas, arriba y abajo: en la fila de arriba la corriente sale del papel y en la de abajo entra. Las líneas más cercanas a las espiras se cierran alrededor de cada fila sin salir apenas del solenoide. Dentro del solenoide, las líneas de B son rectas, paralelas al eje y apretadas, y van de izquierda a derecha. En las bocas se abren en abanico, salen por la derecha, dan la vuelta por fuera muy separadas y vuelven a entrar por la izquierda.](figures/13-solenoid-field-lines.svg "Un solenoide finito: campo casi uniforme dentro, abanico en las bocas y un retorno débil por fuera")

## ∇·B = 0: no hay cargas magnéticas

La otra ley de la magnetostática dice que **el flujo de B a través de cualquier superficie cerrada es cero**:

∮ **B**·d**S** = 0, o, con el teorema de la divergencia (capítulo 3), ∇·**B** = 0

Es la ley de Gauss del magnetismo, con el segundo miembro a cero porque nunca se ha encontrado un **monopolo magnético** (un polo norte sin su sur). Las líneas de **B** no empiezan ni acaban: se cierran sobre sí mismas, como las de la espira del capítulo 12. Si partes un imán por la mitad, tienes dos imanes, cada uno con su norte y su sur: cada átomo es ya un pequeño imán (capítulo 14).

Compruébalo con la espira. Una lata cilíndrica cerrada, de radio 1,5·R, que va de z = −0,3·R a z = 0,9·R, con la espira dentro y descentrada a propósito (centrada, la simetría haría el trabajo por ti): el flujo que entra por la tapa de abajo, el que sale por la de arriba y el del lateral tienen que sumar cero. Por la simetría de revolución, cada tapa es una suma de anillos de área 2πρ·dρ y el lateral, de bandas de área 2π·ρlata·dz:

```python
def flujo_lata(radio_lata, z_abajo, z_arriba, pasos=60):
    arriba = abajo = lateral = 0.0
    alto = z_arriba - z_abajo
    for k in range(pasos):
        rho = radio_lata * (k + 0.5) / pasos
        d_area = 2 * math.pi * rho * radio_lata / pasos
        arriba += biot_savart(anillo, 1.0, (rho, 0.0, z_arriba))[2] * d_area     # normal +z
        abajo -= biot_savart(anillo, 1.0, (rho, 0.0, z_abajo))[2] * d_area       # normal −z
        z = z_abajo + alto * (k + 0.5) / pasos
        b_rho = biot_savart(anillo, 1.0, (radio_lata, 0.0, z))[0]
        lateral += b_rho * 2 * math.pi * radio_lata * alto / pasos
    return arriba, abajo, lateral

arriba, abajo, lateral = flujo_lata(1.5 * R, -0.3 * R, 0.9 * R)
print(f"{arriba * 1e9:.2f} {abajo * 1e9:.2f} {lateral * 1e9:.2f} nWb")
print(abs(arriba + abajo + lateral) / arriba < 1e-3)  # => True
```

```text
57.63 -106.89 49.27 nWb
```

Por la tapa de abajo entran 107 nWb (casi todo el flujo que sube por dentro de la espira); por la de arriba salen 58, porque una parte ya se ha abierto hacia fuera, y esa parte, 49 nWb, sale por el lateral. La suma es cero dentro de la precisión de los 60 tramos (menos de una parte en mil). Si la espira estuviera fuera de la lata, también saldría cero: lo que entra, sale.

La consecuencia que más usarás está en el capítulo 14: en la frontera entre dos materiales, la componente de **B** perpendicular a la frontera es continua, porque lo que entra en una lata plana pegada a la frontera tiene que salir por el otro lado. Por eso el flujo de un circuito magnético atraviesa un entrehierro sin perderse, y por eso tiene sentido hablar de «el flujo» de un núcleo (*Máquinas*, capítulo 2).

## Dónde se rompe Ampère

La ley de Ampère, tal como está, tiene un fallo. Piensa en un condensador que se carga a través de un cable. Toma un camino alrededor del cable: la superficie plana que lo tiene por borde la atraviesa la corriente, y la circulación es μ0·I. Ahora deforma la superficie, manteniendo el borde, hasta que pase entre las placas del condensador, sin tocar el cable: ninguna corriente la atraviesa, y la circulación sería cero. El mismo camino no puede tener dos circulaciones.

Visto con ∇×**B** = μ0·**J**: la divergencia de un rotacional es siempre cero (capítulo 3), así que la ecuación obliga a que ∇·**J** = 0. Y la ecuación de continuidad (capítulo 11) dice que ∇·**J** = −∂ρ/∂t, que no es cero en las placas, donde la carga se acumula. La ley solo es coherente con corrientes estacionarias, que no acumulan carga en ningún sitio. Maxwell lo arregló en 1865 añadiendo un término, la **corriente de desplazamiento**, y con él salieron las ondas electromagnéticas: es el capítulo 18. Mientras el circuito sea pequeño frente a la longitud de onda, ese término es despreciable fuera de los condensadores y todo lo de este capítulo vale.

## El potencial vector A

En electrostática, ∇×**E** = 0 permitía escribir **E** = −∇V (capítulo 7), y con un potencial escalar los problemas se volvían más fáciles: sumas de números en vez de sumas de flechas, y la ecuación de Poisson ∇²V = −ρ/ε0 (capítulo 9). En magnetostática el rotacional no es cero, pero la divergencia sí, y hay una identidad del capítulo 3 que encaja: **la divergencia de un rotacional es siempre cero**. Lo contrario también es cierto: todo campo con divergencia nula es el rotacional de otro. Así que existe un campo **A**, el **potencial vector**, tal que:

**B** = ∇×**A**

Sus unidades son T·m, o Wb/m. **A** no es único: si le sumas el gradiente de cualquier función, ∇×(∇f) = 0 y **B** no cambia (igual que a V se le puede sumar una constante). Esa libertad se llama **gauge**; en magnetostática se suele elegir ∇·**A** = 0 (el *gauge* de Coulomb), y con esa elección, metiendo **B** = ∇×**A** en ∇×**B** = μ0·**J** y usando ∇×(∇×**A**) = ∇(∇·**A**) − ∇²**A** (otra identidad del capítulo 3):

∇²**A** = −μ0·**J**

Son tres ecuaciones de Poisson, una por componente, idénticas a la de la electrostática con μ0·**J** en el papel de ρ/ε0. Y la solución tiene la misma forma que la del potencial de una distribución de carga (capítulo 7):

**A**(**r**) = (μ0/4π) ∫ **J**(**r**′) / |**r** − **r**′| dV′

Cada componente de **A** sale de la misma componente de **J**, sin productos vectoriales: **A** apunta como las corrientes que lo crean. Para qué sirve, en concreto:

- **El flujo es la circulación de A.** Por Stokes, el flujo de **B** a través de una superficie es Φ = ∫(∇×**A**)·d**S** = ∮**A**·d**l**, a lo largo de su borde. Para saber el flujo que atraviesa un bucle de una placa basta con sumar **A** a lo largo del bucle, sin dibujar ninguna superficie. El capítulo 17 calcula así la inductancia mutua (la fórmula de Neumann).
- **En problemas planos, A es un número.** Si todas las corrientes van en la dirección z (cables paralelos, pistas largas, el corte de un motor), **A** solo tiene componente z, Az(x, y), y **B** = (∂Az/∂y, −∂Az/∂x). Las líneas de **B** son las curvas de Az constante, y el flujo por metro entre dos puntos es la diferencia de Az entre ellos. Es lo que resuelven los simuladores de elementos finitos de motores y transformadores.
- **Se puede resolver con el mismo programa que V.** ∇²Az = −μ0·Jz se relaja en una rejilla exactamente como ∇²V = −ρ/ε0 en el capítulo 9.
- En el capítulo 26, con las corrientes que cambian, **A** retardado es la forma más directa de calcular lo que radia una antena.

### Dos hilos paralelos

Un hilo infinito con corriente I tiene Az = −μ0·I/(2π)·ln ρ más una constante (la derivada de −ln ρ es −1/ρ, y el rotacional da el μ0·I/(2π·ρ) de siempre). Dos hilos con corrientes opuestas, a ±d/2, suman sus potenciales y las constantes se cancelan: Az = μ0·I/(2π)·ln(ρ2/ρ1), con ρ1 y ρ2 las distancias a cada hilo.

![Corte de dos hilos paralelos separados una distancia d, perpendiculares al papel: el de la izquierda con la corriente saliendo del papel y el de la derecha entrando. Alrededor de cada hilo, una familia de círculos no concéntricos, que son a la vez las curvas de potencial vector Az constante y las líneas de campo B: pequeños y casi centrados en cada hilo cerca de él, más grandes y desplazados hacia fuera al alejarse. La línea vertical a medio camino entre los dos hilos es la curva Az igual a cero. Unas flechas sobre los círculos marcan el sentido de B, antihorario alrededor del hilo de la izquierda y horario alrededor del de la derecha, de modo que entre los dos hilos B apunta hacia arriba.](figures/13-wire-pair-potential.svg "Dos hilos con corrientes opuestas: las curvas de Az constante son las líneas de B")

El flujo por metro que pasa entre los dos hilos es la diferencia de Az entre la superficie de uno y la del otro. Con hilos de radio a, eso da μ0·I/π·ln((d − a)/a), y dividido entre I, la inductancia por metro de una línea bifilar (la del cable plano de dos conductores):

```python
def a_par(i, d, x, y):
    rho1, rho2 = math.hypot(x + d / 2, y), math.hypot(x - d / 2, y)
    return MU0 * i / (2 * math.pi) * math.log(rho2 / rho1)

D_PAR, A_HILO = 3e-3, 0.5e-3                     # 3 mm entre centros, hilos de 1 mm
flujo = a_par(1.0, D_PAR, -D_PAR / 2 + A_HILO, 0.0) - a_par(1.0, D_PAR, D_PAR / 2 - A_HILO, 0.0)
print(round(flujo * 1e9, 1), round(MU0 / math.pi * math.log((D_PAR - A_HILO) / A_HILO) * 1e9, 1))  # => 643.8 643.8
```

644 nH por metro: un cable de dos conductores de un metro con 1 A abraza 0,64 µWb. Ningún producto vectorial ni ninguna superficie: dos restas de un potencial. (Es el valor de alta frecuencia, sin el campo dentro del cobre. Y es una aproximación de **hilos finos**: pone la corriente de cada hilo en su eje y mide la resta de Az en las caras que se miran, lo que vale si los hilos son mucho más finos que su separación. Estos no lo son tanto (d/a = 6): el capítulo 23, con la fórmula exacta, que tiene en cuenta cómo se reparte la corriente por la superficie de cada hilo, da 705 nH/m, un 9 % más.)

## Con el ordenador

Para ver que el potencial vector se resuelve igual que el escalar, relaja ∇²Az = −μ0·Jz en el corte del coaxial de referencia con el método SOR del capítulo 9: una rejilla cuadrada que cubre la malla, Az = 0 en la malla (es una superficie de flujo: una línea de B) y una corriente de 1 A repartida en las celdas del conductor interior. En cada punto de dentro, el valor nuevo es la media de sus cuatro vecinos más el término de la fuente, μ0·J·h²/4:

```python
N_REJ = 101
H = 2 * B_COAX / (N_REJ - 1)
J_COAX = 1.0 / (math.pi * A_COAX**2)
coord = [-B_COAX + k * H for k in range(N_REJ)]
dentro = [[math.hypot(x, y) < B_COAX for y in coord] for x in coord]
fuente = [[MU0 * J_COAX * H * H if math.hypot(x, y) <= A_COAX else 0.0 for y in coord] for x in coord]
az = [[0.0] * N_REJ for _ in range(N_REJ)]

def barrido(omega=1.9):
    cambio = 0.0
    for i in range(1, N_REJ - 1):
        fila, antes, despues = az[i], az[i - 1], az[i + 1]
        for k in range(1, N_REJ - 1):
            if dentro[i][k]:
                d = (antes[k] + despues[k] + fila[k - 1] + fila[k + 1] + fuente[i][k]) / 4 - fila[k]
                fila[k] += omega * d
                cambio = max(cambio, abs(d))
    return cambio

pasadas = 1
while barrido() > 1e-15:
    pasadas += 1
print(pasadas < 800)  # => True
```

Para comparar: la corriente que «ve» la rejilla (las celdas cuyo centro cae dentro del conductor interior no cubren exactamente su círculo), el potencial en el eje frente al teórico, μ0·I/(2π)·(ln(b/a) + 1/2), y **B** sacado de Az con una diferencia finita, frente a Ampère:

```python
c = N_REJ // 2
celdas = sum(1 for fila in fuente for f in fila if f > 0)
print(round(celdas * H * H * J_COAX, 3))  # => 0.998
print(round(az[c][c] / (MU0 / (2 * math.pi) * (math.log(B_COAX / A_COAX) + 0.5)), 3))  # => 1.002
for paso in (10, 20, 40):
    rho = paso * H
    b_rejilla = -(az[c + paso + 1][c] - az[c + paso - 1][c]) / (2 * H)
    print(f"ρ = {rho * 1e3:.3f} mm: {b_rejilla * 1e6:.0f} µT (Ampère {b_coax(1.0, rho) * 1e6:.0f} µT)")
```

```text
ρ = 0.295 mm: 333 µT (Ampère 336 µT)
ρ = 0.590 mm: 340 µT (Ampère 339 µT)
ρ = 1.180 mm: 170 µT (Ampère 169 µT)
```

Con una rejilla de 101 × 101, en un segundo y pico, el campo sale a menos de un 1 % del exacto. Los errores vienen de que el círculo del conductor y el de la malla se aproximan con escalones de 30 µm: la corriente de la rejilla es un 0,2 % menor y el borde exterior es un polígono dentado. Este mismo programa, con un material magnético (una permeabilidad distinta en cada celda, capítulo 14) y otras corrientes, es el corazón de un simulador de motores.

## Resumen

- **Ley de Ampère**: ∮**B**·d**l** = μ0·Ienc para corrientes estacionarias. Vale para cualquier camino y cualquier circuito cerrado, pero solo sirve para calcular B si la simetría lo saca de la integral.
- **Forma diferencial**: ∇×**B** = μ0·**J**, por Stokes. B solo gira donde hay corriente; fuera de los conductores su rotacional es cero aunque sus líneas sean círculos.
- Con simetría: cable grueso (B lineal dentro y μ0·I/(2πρ) fuera), **coaxial** (campo solo entre los conductores; nada fuera), **toroide** (μ0·N·I/(2πρ) en el núcleo, nada fuera ni en el agujero) y **solenoide largo** (μ0·n·I uniforme).
- **∇·B = 0**: no hay monopolos, las líneas de B se cierran y el flujo por una superficie cerrada es cero. De ahí que la componente normal de B sea continua en una frontera.
- La ley de Ampère es incompatible con la carga que se acumula: falla en un condensador que se carga, y Maxwell la corrige con la corriente de desplazamiento (capítulo 18).
- El **potencial vector** **A**, con **B** = ∇×**A**, cumple ∇²**A** = −μ0·**J**: la misma ecuación de Poisson que V. El flujo por un bucle es la circulación de **A** por su borde; en problemas planos, Az es un escalar cuyas curvas de nivel son las líneas de B.
- El coaxial de referencia tiene 477 µT en la superficie del conductor interior con 1 A y una inductancia de alta frecuencia de 251,7 nH/m; un par de hilos de 1 mm a 3 mm, 644 nH/m.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un tubo de cobre de radio interior 4 mm y exterior 5 mm lleva 20 A a lo largo, repartidos de manera uniforme en su sección. ¿Cuánto vale B en el eje, a 4,5 mm y a 10 mm?</summary>

Por simetría, B es tangente a los círculos centrados en el eje y constante en cada uno, así que Ampère da B·2πρ = μ0·Ienc(ρ). Dentro del hueco, ningún círculo encierra corriente: **B = 0 en todo el hueco**, no solo en el eje. A 4,5 mm se encierra la fracción (ρ² − ri²)/(re² − ri²) de la corriente; a 10 mm, toda.

```python
def b_tubo(i, ri, re, rho):
    if rho <= ri:
        return 0.0
    frac = min(1.0, (rho**2 - ri**2) / (re**2 - ri**2))
    return MU0 * i * frac / (2 * math.pi * rho)

print([round(b_tubo(20.0, 4e-3, 5e-3, r) * 1e6) for r in (0.0, 4.5e-3, 10e-3)])  # => [0, 420, 400]
```

0, 420 µT y 400 µT. Fuera, el tubo se comporta como un hilo: 400 µT a 10 mm con 20 A, que son los 2 µT por amperio a 10 cm escalados a 1 cm. Dentro, nada: por eso se puede llevar un cable de señal dentro de un tubo con corriente sin que el campo de esa corriente lo moleste. Es la misma idea que el coaxial, al revés.
</details>

<details class="ej" markdown="1">
<summary>2. Usando el potencial vector de dos hilos, ¿cuánto flujo atraviesa una espira rectangular de 1 cm × 1 m paralela a una línea bifilar con 1 A, en el plano de los hilos, con su lado más cercano a 2 cm del hilo más próximo?</summary>

El flujo es la circulación de **A** por el borde de la espira. Los lados de 1 cm son perpendiculares a **A** (que va en z) y no cuentan; los dos lados de 1 m, sí, con signos opuestos porque se recorren en sentidos opuestos. Queda la diferencia de Az entre los dos lados largos, por metro de longitud:

```python
x_cerca = D_PAR / 2 + 0.02                       # 2 cm por fuera del hilo de la derecha
x_lejos = x_cerca + 0.01
flujo_espira = (a_par(1.0, D_PAR, x_cerca, 0.0) - a_par(1.0, D_PAR, x_lejos, 0.0)) * 1.0
print(f"{abs(flujo_espira) * 1e9:.1f} nWb")  # => 8.9 nWb
print(f"{MU0 / (2 * math.pi) * math.log(0.031 / 0.021) * 1e9:.1f} nWb con un solo hilo")  # => 77.9 nWb con un solo hilo
```

8,9 nWb: nueve veces menos de lo que abrazaría si solo estuviera el hilo cercano (77,9 nWb). El hilo de vuelta, 3 mm más allá, crea un flujo casi igual y opuesto. Si esa corriente cambiara 1 A en 1 µs, la espira vería una tensión de 8,9 mV en vez de 78 mV (ley de Faraday, capítulo 16): es la cuenta, con números, de por qué la diafonía entre dos pistas cae tanto cuando cada una lleva su retorno cerca (*Diseño de placas*, capítulo 14).
</details>

<details class="ej" markdown="1">
<summary>3. Una bobina toroidal de un filtro de red tiene un núcleo de 25 mm de diámetro exterior y 15 mm de interior, con 20 espiras por las que pasan 5 A. ¿Qué campo hay dentro, en los dos bordes, y por qué un técnico que mide con una sonda Hall junto al toroide encuentra «algo» de campo fuera?</summary>

Dentro del núcleo, B = μ0·μr·N·I/(2πρ) si el núcleo es magnético; con aire (μr = 1), para ver el efecto de la geometría:

```python
for rho in (7.5e-3, 12.5e-3):
    print(round(MU0 * 20 * 5.0 / (2 * math.pi * rho) * 1e3, 3), "mT")
```

```text
2.667 mT
1.6 mT
```

2,67 mT en el borde interior y 1,6 mT en el exterior (con un núcleo de ferrita, por μr, mientras no se sature: capítulo 14). Fuera, la ley de Ampère con un círculo concéntrico da cero para la componente tangencial que crean las espiras… pero el hilo, al dar la vuelta al toroide, también avanza una vuelta completa alrededor del eje, y eso equivale a una espira de 5 A con el radio medio del núcleo, 10 mm. Su campo en el eje del toroide:

```python
print(round(MU0 * 5.0 / (2 * 0.010) * 1e6), "µT")  # => 314 µT
```

314 µT en el centro del agujero: solo seis veces menos que dentro del toroide si fuera de aire (con ferrita, el de dentro se multiplica por su μr y la diferencia es enorme), y bastante para que la sonda lo vea. Si el devanado no está repartido por igual (las espiras amontonadas en un lado, lo normal en una bobina bobinada a mano), la simetría se rompe y aparece más campo fuera. Los fabricantes cuidadosos devuelven el hilo por el mismo camino (un «retorno» de una vuelta) para cancelar esa espira equivalente.
</details>
