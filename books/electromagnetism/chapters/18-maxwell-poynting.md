# Las ecuaciones de Maxwell y el teorema de Poynting

Ya tienes tres de las cuatro piezas. La ley de Gauss dice cómo las cargas crean campo eléctrico (capítulo 6); la ausencia de cargas magnéticas, que **B** no tiene fuentes (capítulo 13); la ley de Faraday, que un **B** que cambia crea un **E** que da vueltas (capítulo 16). La cuarta, la ley de Ampère, decía que las corrientes crean un **B** que da vueltas a su alrededor (capítulo 13). Pero tal como la viste, la ley de Ampère tiene un fallo, y se ve con el más sencillo de los circuitos: un condensador que se carga.

En 1865 James Clerk Maxwell arregló ese fallo con un término nuevo, la **corriente de desplazamiento**, y con él las cuatro ecuaciones dejaron de ser cuatro leyes sueltas para formar una teoría completa, de la que salen la conservación de la carga, las ondas electromagnéticas y la luz. Este capítulo presenta ese término, reúne las cuatro ecuaciones en sus dos formas (integral y diferencial) y separa lo que es ley de lo que es modelo. Después responde a una pregunta que parece trivial y no lo es: cuando una pila enciende una bombilla, **¿por dónde viaja la energía?** La respuesta, el **teorema de Poynting**, dice que no va por dentro del cobre, sino por el espacio que rodea a los cables.

## El condensador que rompe la ley de Ampère

Toma un condensador de placas circulares que se carga con una corriente constante I, y aplica la ley de Ampère a una circunferencia que rodea el cable que llega a una placa: ∮**B**·d**l** = µ0·I_encerrada. La corriente «encerrada» es la que atraviesa una superficie cualquiera que tenga la circunferencia por borde. Si eliges el disco plano que corta el cable, la corriente es I. Si eliges una superficie en forma de bolsa que pasa entre las placas del condensador, sin tocar el cable, la corriente que la atraviesa es **cero**: entre las placas no circula ninguna carga.

![Corte lateral de un condensador de placas circulares que se carga. Un cable llega por la izquierda a la placa izquierda con una corriente I y otro sale de la placa derecha por la derecha. Entre las placas, flechas del campo eléctrico E van de la placa izquierda a la derecha y crecen con el tiempo. Una circunferencia C rodea el cable de la izquierda. Dos superficies tienen esa circunferencia por borde: S1, un disco plano que corta el cable, atravesado por la corriente I; y S2, una bolsa que se mete entre las placas sin tocar el cable, atravesada solo por el campo eléctrico que cambia. Entre las placas, unas marcas de campo magnético B dan vueltas alrededor del eje del condensador.](figures/18-charging-capacitor.svg "Dos superficies con el mismo borde: por una pasa la corriente del cable; por la otra, solo un campo eléctrico que crece")

Las dos superficies tienen el mismo borde, así que la circulación de **B** es la misma, y la ley no puede dar I con una y cero con la otra. Algo falta. Lo que sí atraviesa la bolsa es el campo eléctrico entre las placas, que crece mientras el condensador se carga. Maxwell propuso que ese campo que cambia cuenta como una corriente:

```text
J_d = ∂D/∂t           (en el vacío, D = ε0·E)
```

Es la **corriente de desplazamiento** (el nombre es histórico: Maxwell pensaba en el desplazamiento de algo dentro del «éter»). No es un movimiento de cargas, pero en la ley de Ampère hace exactamente lo mismo que una corriente. Compruébalo con números: con placas de 50 mm de radio a 1 mm, cargadas con 1 A, la corriente de desplazamiento total entre las placas, ε0·(área)·dE/dt, tiene que ser 1 A:

```python
import math

EPS0 = 8.8541878188e-12
MU0 = 1.25663706127e-6

R_PLACA, D_PLACAS, I_CARGA = 0.05, 1e-3, 1.0
area = math.pi * R_PLACA ** 2
c = EPS0 * area / D_PLACAS                 # capacidad del condensador plano (capítulo 8)
dv_dt = I_CARGA / c                        # V/s
de_dt = dv_dt / D_PLACAS                   # V/(m·s): E = V/d
print(round(c * 1e12, 2), "pF", f"{dv_dt:.3e} V/s")  # => 69.54 pF 1.438e+10 V/s
print(round(EPS0 * area * de_dt, 6), "A")  # => 1.0 A
```

1 A exactamente, sin ningún ajuste: la corriente de desplazamiento entre las placas es igual a la corriente de conducción en el cable. Con ella, la ley de Ampère completa, la **ley de Ampère-Maxwell**, da lo mismo con cualquier superficie:

```text
∮_C H·dl = ∫∫_S (J + ∂D/∂t)·dA          ∇×H = J + ∂D/∂t
```

Y predice algo que se puede medir: **entre las placas hay campo magnético**, aunque por ellas no pase ninguna corriente. Por simetría, da vueltas alrededor del eje, y con la ley de Ampère-Maxwell en una circunferencia de radio ρ entre las placas:

```python
def b_entre_placas(rho):
    """B (T) a una distancia rho del eje, en el hueco del condensador que se carga con I_CARGA."""
    i_encerrada = I_CARGA * min(rho, R_PLACA) ** 2 / R_PLACA ** 2   # J_d uniforme en el disco
    return MU0 * i_encerrada / (2 * math.pi * rho)

for rho_mm in (10, 25, 50, 100):
    print(rho_mm, "mm:", round(b_entre_placas(rho_mm * 1e-3) * 1e6, 2), "µT")
```

```text
10 mm: 0.8 µT
25 mm: 2.0 µT
50 mm: 4.0 µT
100 mm: 2.0 µT
```

Unos 4 µT en el borde de las placas: la décima parte del campo de la Tierra, y crece en línea recta desde el eje hasta el borde, como dentro de un cable grueso (capítulo 13). Fuera de las placas, el campo es el mismo que daría el cable, µ0·I/(2πρ): a 10 cm del eje, 2 µT tanto si hay cable como si hay condensador. Es un campo pequeño y difícil de separar del de los cables, pero se ha medido, y es una comprobación directa de que el término de Maxwell existe; la indirecta, mucho más contundente, son las ondas electromagnéticas del capítulo 20, que sin él no existirían.

## La conservación de la carga, dentro de las ecuaciones

El término de Maxwell no es un parche: sin él, las ecuaciones serían incompatibles con la conservación de la carga. Lo ves con la forma diferencial. Una identidad del capítulo 3 dice que la divergencia de un rotacional es siempre cero: ∇·(∇×**F**) = 0 para cualquier campo **F**. Tomando la divergencia de la ley de Ampère sin el término nuevo, ∇×**H** = **J**, saldría ∇·**J** = 0: la corriente no podría acumular carga en ningún sitio, y un condensador no podría cargarse. Con el término de Maxwell:

```text
0 = ∇·(∇×H) = ∇·J + ∂(∇·D)/∂t = ∇·J + ∂ρ/∂t
```

donde el último paso usa la ley de Gauss, ∇·**D** = ρ. Lo que queda es la **ecuación de continuidad** del capítulo 11: lo que sale de corriente de un punto es lo que pierde de carga. Las cuatro ecuaciones de Maxwell **contienen** la conservación de la carga; no hay que añadirla aparte. Por eso es una ley tan sólida: si alguna vez fallara, fallarían las ecuaciones de Maxwell.

La identidad en la que se apoya todo esto se comprueba con diferencias finitas, en cualquier campo que te inventes (el capítulo 3, en «Identidades que se usarán», explicaba por qué: en las segundas derivadas el orden no importa):

```python
def campo(x, y, z):
    return (math.sin(y * z) + x * x, math.exp(0.3 * x) * z, x * y * y - math.cos(z))

def rotacional(f, x, y, z, h=1e-4):
    def d(i, j):    # derivada de la componente i respecto de la coordenada j
        p, m = [x, y, z], [x, y, z]
        p[j] += h
        m[j] -= h
        return (f(*p)[i] - f(*m)[i]) / (2 * h)
    return (d(2, 1) - d(1, 2), d(0, 2) - d(2, 0), d(1, 0) - d(0, 1))

def divergencia(f, x, y, z, h=1e-3):
    total = 0.0
    for j in range(3):
        p, m = [x, y, z], [x, y, z]
        p[j] += h
        m[j] -= h
        total += (f(*p)[j] - f(*m)[j]) / (2 * h)
    return total

rot = lambda x, y, z: rotacional(campo, x, y, z)
print(abs(divergencia(rot, 0.4, -0.7, 1.1)) < 1e-5)  # => True
```

## Las cuatro ecuaciones

Con la corriente de desplazamiento, el conjunto completo es este. En forma **integral**, cada una habla de una superficie o de un camino; en forma **diferencial**, de lo que pasa en un punto. Se pasa de una a otra con los teoremas de Gauss y de Stokes del capítulo 3.

| Ley | Forma integral | Forma diferencial | Qué dice |
|---|---|---|---|
| Gauss | ∯ **D**·d**A** = Q_encerrada | ∇·**D** = ρ | las cargas son fuentes y sumideros de **D** |
| Gauss del magnetismo | ∯ **B**·d**A** = 0 | ∇·**B** = 0 | no hay cargas magnéticas: las líneas de **B** se cierran |
| Faraday | ∮ **E**·d**l** = −d/dt ∫∫ **B**·d**A** | ∇×**E** = −∂**B**/∂t | un **B** que cambia crea un **E** que da vueltas |
| Ampère-Maxwell | ∮ **H**·d**l** = I + d/dt ∫∫ **D**·d**A** | ∇×**H** = **J** + ∂**D**/∂t | corrientes y **D** que cambia crean un **H** que da vueltas |

Junto con la **fuerza de Lorentz**, **F** = q·(**E** + **v**×**B**) (capítulo 12), que dice qué hacen los campos con las cargas, es toda la física clásica de la electricidad y el magnetismo. Fíjate en la simetría entre las dos últimas: un campo magnético que cambia crea uno eléctrico, y uno eléctrico que cambia crea uno magnético. En el vacío, sin cargas ni corrientes, se alimentan uno a otro y se propagan: es la onda electromagnética del capítulo 20.

Lo que **no** está en la tabla son las relaciones entre **D** y **E**, y entre **B** y **H**, que dependen del material:

```text
D = ε·E          B = µ·H          J = σ·E
```

Estas tres **no son leyes**: son **modelos** de cómo responde un material, y fallan en cuanto los aprietas. ε depende de la frecuencia y de la tensión (el MLCC que pierde capacidad del capítulo 8); µ depende de **H** y de su historia (la saturación y la histéresis del capítulo 14); σ depende de la temperatura y, en un semiconductor, de casi todo. Las cuatro ecuaciones de la tabla valen siempre; estas tres, solo dentro de su rango. Es la distinción que hace este libro en cada capítulo: **ley** frente a **modelo** o **aproximación**.

## ¿Cuándo se puede olvidar el término de Maxwell?

En casi toda la electrónica de este libro y de los anteriores, el término ∂**D**/∂t se ha ignorado sin problemas. ¿Cuándo es eso legítimo? Hay dos preguntas distintas.

**Dentro de un conductor**, compara la corriente de conducción, σ·E, con la de desplazamiento, que para un campo senoidal de frecuencia f vale ω·ε·E (la derivada de un seno multiplica por ω, capítulo 21 de *Circuitos*). Su cociente es σ/(ω·ε):

```python
def conduccion_entre_desplazamiento(sigma, eps_r, f):
    return sigma / (2 * math.pi * f * eps_r * EPS0)

print(f"{conduccion_entre_desplazamiento(5.8e7, 1, 50):.1e}")  # => 2.1e+16
print(f"{conduccion_entre_desplazamiento(5.8e7, 1, 1e9):.1e}")  # => 1.0e+09
f_cruce_mar = 4.0 / (2 * math.pi * 81 * EPS0)        # agua de mar: σ ≈ 4 S/m, εr ≈ 81
print(round(f_cruce_mar / 1e6), "MHz")  # => 888 MHz
```

En el cobre, incluso a 1 GHz, la corriente de conducción es mil millones de veces mayor: dentro de un metal, el término de Maxwell no pinta nada (y por eso el efecto pelicular del capítulo 21 se calcula sin él). En el agua de mar (valores típicos: σ unos 4 S/m, εr unos 81), las dos se igualan hacia los 900 MHz: por debajo se comporta como un conductor, y por encima, como un dieléctrico con pérdidas. En un dieléctrico, el cociente es casi cero y la corriente de desplazamiento es la única que hay: es la corriente que pasa «a través» de un condensador.

**En el espacio que rodea un circuito**, la pregunta es otra: si el término ∂**D**/∂t, que en el aire es lo único que acopla los campos, tiene tiempo de hacer algo mientras la señal recorre el circuito. El campo que crea una corriente tarda en llegar a un punto a distancia d el tiempo d/c (capítulo 20). Si el circuito es mucho más pequeño que la longitud de onda, λ = c/f, ese retraso es despreciable frente a un periodo, y los campos en cada instante son los de la estática con las corrientes y cargas de ese instante: la aproximación **cuasiestática**, en la que valen la teoría de circuitos y lo que hemos hecho hasta aquí. A 100 MHz, λ vale 3 m: una placa de 10 cm cumple, por poco, y un cable de 1 m ya no (es una línea de transmisión, capítulo 23, o una antena, capítulo 26).

```python
C0 = 299_792_458.0
for f in (50, 1e6, 100e6, 2.4e9):
    print(f"{f:g} Hz: λ = {C0 / f:.3g} m")
```

```text
50 Hz: λ = 6e+06 m
1e+06 Hz: λ = 300 m
1e+08 Hz: λ = 3 m
2.4e+09 Hz: λ = 0.125 m
```

A 50 Hz, la longitud de onda es de seis mil kilómetros, y cualquier circuito de la casa es cuasiestático (no así una línea de transporte de 600 km, que es una fracción apreciable de λ: el capítulo 6 de *Sistemas eléctricos de potencia* lo trata con el modelo de línea larga). A 2,4 GHz, la del wifi, 12,5 cm: una pista de 3 cm ya es un cuarto de onda.

## La energía y el teorema de Poynting

En el capítulo 7 la energía de un sistema de cargas estaba guardada en el campo eléctrico, con una densidad ε0·E²/2, y en el capítulo 17 la de una bobina, en el magnético, con B²/(2µ0). Con las ecuaciones de Maxwell completas se puede hacer el balance de energía en una región cualquiera, y sale algo nuevo: un **flujo** de energía.

Parte de dos ecuaciones de Maxwell, Faraday y Ampère-Maxwell, multiplica la primera escalarmente por **H** y la segunda por **E**, réstalas y usa la identidad vectorial ∇·(**E**×**H**) = **H**·(∇×**E**) − **E**·(∇×**H**), que se comprueba como la de antes. Lo que queda, en un medio lineal, es:

```text
−∂u/∂t = ∇·S + J·E          u = ½(ε·E² + µ·H²)          S = E × H
```

Es el **teorema de Poynting** (John Henry Poynting, 1884), y se lee como el balance de una cuenta: lo que **pierde** de energía de campo un punto (−∂u/∂t) es lo que **sale** de él (∇·**S**) más lo que el campo **entrega a las cargas** (**J**·**E**, que en un conductor óhmico es σ·E², el calor de Joule del capítulo 11). El vector **S** = **E**×**H**, en vatios por metro cuadrado, es el **vector de Poynting**: la densidad de flujo de energía, que apunta hacia donde va la energía. En forma integral, para un volumen cerrado: la potencia que entra por su superficie, −∯**S**·d**A**, es la que se queda dentro como energía de campo más la que se disipa.

La identidad vectorial que lo sostiene, comprobada en un punto con dos campos inventados:

```python
def campo_e(x, y, z):
    return (y * z, math.sin(x) + z, x * x * y)

def campo_h(x, y, z):
    return (math.cos(y), x * z * z, math.exp(0.5 * z) * y)

def producto_vectorial(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])

def escalar(a, b):
    return sum(p * q for p, q in zip(a, b))

punto = (0.3, -0.5, 0.8)
poynting = lambda x, y, z: producto_vectorial(campo_e(x, y, z), campo_h(x, y, z))
izquierda = divergencia(poynting, *punto)
derecha = (escalar(campo_h(*punto), rotacional(campo_e, *punto))
           - escalar(campo_e(*punto), rotacional(campo_h, *punto)))
print(abs(izquierda - derecha) < 1e-6)  # => True
```

## Por dónde viaja la energía en un cable

Ahora la pregunta del principio. Una fuente de continua alimenta una resistencia de carga a través de un coaxial: el **coaxial de referencia** (RG-58, conductor interior de 0,8382 mm y dieléctrico de 2,95 mm de diámetro), con 10 V y 0,2 A (una carga de 50 Ω). Supón de momento los conductores perfectos.

Entre los dos conductores hay un campo eléctrico **radial**, el del condensador cilíndrico del capítulo 8, E = V/(ρ·ln(b/a)), y un campo magnético **azimutal**, el de Ampère del capítulo 13, H = I/(2πρ). Los dos son perpendiculares entre sí y al eje, así que **S** = **E**×**H** apunta **a lo largo del cable**, de la fuente a la carga, y vale E·H. Dentro de los conductores (perfectos) **E** es cero, y **S** también: **la energía no viaja por el cobre, sino por el dieléctrico**. Si es cierto, el flujo de **S** a través de la corona entre los conductores tiene que ser la potencia, V·I = 2 W:

![Corte longitudinal de un coaxial que va de una fuente, a la izquierda, a una resistencia de carga, a la derecha. El conductor interior está en el centro y la malla, arriba y abajo. En el dieléctrico, flechas del campo eléctrico E apuntan radialmente del conductor interior hacia la malla, y marcas de campo magnético H salen del papel arriba (puntos) y entran abajo (cruces), dando vueltas alrededor del conductor. Unas flechas gruesas del vector de Poynting S, en el dieléctrico, apuntan de la fuente hacia la carga, paralelas al eje y más largas cerca del conductor interior. Dentro de los conductores no hay flechas de S.](figures/18-coax-poynting.svg "En un coaxial, la energía viaja por el dieléctrico, de la fuente a la carga; por dentro del cobre no pasa nada")

```python
A_COAX, B_COAX = 0.8382e-3 / 2, 2.95e-3 / 2
V_FUENTE, I_CARGA_COAX = 10.0, 0.2

def s_axial(rho):
    e = V_FUENTE / (rho * math.log(B_COAX / A_COAX))
    h = I_CARGA_COAX / (2 * math.pi * rho)
    return e * h

def potencia_por_el_dielectrico(capas=20000):
    paso = (B_COAX - A_COAX) / capas
    return sum(s_axial(A_COAX + (k + 0.5) * paso) * 2 * math.pi * (A_COAX + (k + 0.5) * paso) * paso
               for k in range(capas))

print(round(potencia_por_el_dielectrico(), 4), "W")  # => 2.0 W
print(round(s_axial(A_COAX) / 1e6, 2), round(s_axial(B_COAX) / 1e6, 3), "MW/m²")  # => 1.44 0.116 MW/m²
```

2 W exactos, que llegan por la corona de dieléctrico, con una densidad doce veces mayor junto al conductor interior (1,4 MW/m²) que junto a la malla. Los conductores no transportan la energía: la **guían**. Su papel es sostener las cargas que crean **E** y las corrientes que crean **H**, y el producto de los dos campos, en el espacio entre ellos, es lo que lleva la energía. Por eso un coaxial en alterna o una línea de transmisión (capítulo 23) se analizan como una onda que viaja por el dieléctrico, y por eso la velocidad de la señal la fija el dieléctrico (c/√εr), no el cobre.

La comparación con lo que hacen los electrones es reveladora. Con 0,2 A en un hilo de 0,55 mm² de cobre, los electrones avanzan a una velocidad media (la velocidad de arrastre del capítulo 11) de:

```python
N_CU = 8.5e28            # electrones libres por m³ en el cobre
E_CHARGE = 1.602176634e-19
seccion = math.pi * A_COAX ** 2
v_arrastre = I_CARGA_COAX / (N_CU * E_CHARGE * seccion)
print(round(v_arrastre * 1e6, 1), "µm/s")  # => 26.6 µm/s
```

27 micrómetros por segundo: menos de diez centímetros por hora. La energía llega a la carga a dos tercios de la velocidad de la luz; los electrones, en una hora, no han salido del conector.

## La energía entra por los lados

Ahora deja que el conductor tenga resistencia: un hilo de cobre de 1 mm² y 1 m con 10 A. Dentro del hilo hay un campo eléctrico **a lo largo** de él, E = J/σ, que empuja la corriente (es la ley de Ohm puntual del capítulo 11), y en su superficie el campo magnético es azimutal, H = I/(2πa). El componente tangencial de **E** es continuo al cruzar la superficie del hilo (capítulo 8), así que justo fuera del hilo también hay un E axial, y **S** = **E**×**H** tiene una componente que apunta **hacia dentro del hilo**, radialmente. Si la cuenta es buena, la potencia que entra por la superficie lateral del hilo debe ser exactamente el calor que disipa, I²·R:

![Tramo de un hilo con resistencia, visto de lado, con una corriente I hacia la derecha. Dentro del hilo y en su superficie, flechas pequeñas del campo eléctrico E apuntan también hacia la derecha. Alrededor del hilo, marcas del campo magnético H salen del papel por encima (puntos) y entran por debajo (cruces). Por encima y por debajo del hilo, flechas del vector de Poynting S apuntan hacia el hilo, perpendiculares a su superficie: la energía entra en el hilo por los lados y se convierte en calor.](figures/18-wire-poynting.svg "En un hilo con resistencia, la energía que se convierte en calor entra por su superficie, desde el campo de alrededor")

```python
SIGMA_CU = 58e6
I_HILO, S_HILO, LARGO = 10.0, 1e-6, 1.0
a_hilo = math.sqrt(S_HILO / math.pi)
e_dentro = I_HILO / S_HILO / SIGMA_CU                  # V/m, E = J/σ
h_superficie = I_HILO / (2 * math.pi * a_hilo)
entra = e_dentro * h_superficie * 2 * math.pi * a_hilo * LARGO
r_hilo = LARGO / (SIGMA_CU * S_HILO)
print(round(e_dentro * 1e3, 1), "mV/m", round(entra, 3), "W", round(I_HILO ** 2 * r_hilo, 3), "W")  # => 172.4 mV/m 1.724 W 1.724 W
```

1,72 W entran por la superficie y 1,72 W se disipan: el calor de Joule no lo traen los electrones por dentro del hilo, sino el campo, que entra por los lados. Juntando las dos secciones, el cuadro completo de un circuito de continua es este: la energía sale de la pila por los lados (allí **S** apunta hacia fuera), viaja por el espacio entre los cables guiada por ellos, y entra en la resistencia por su superficie. En los cables reales una parte pequeña se va desviando hacia el cobre por el camino, que es la pérdida del cable. Si te parece una forma rara de contar algo que la teoría de circuitos hace con V·I, tiene la ventaja de que sigue funcionando cuando la teoría de circuitos ya no vale: en una línea de transmisión, en una antena, en una onda que se refleja en una pared. El ejercicio 2 hace la misma cuenta con el condensador que se carga.

## Con el ordenador

Una forma de ver que el teorema de Poynting es un balance completo: en el coaxial con el conductor interior de cobre de verdad, **S** tiene dos componentes. La axial lleva la energía hacia la carga; la radial, que aparece por la caída de tensión a lo largo del conductor, la mete en él. La potencia que pasa por una sección del cable tiene que ir bajando a lo largo del cable justo lo que se disipa en el cobre. Con el coaxial de referencia, 10 m de cable, 2 A en continua (una carga de 4,9 Ω para 10 V) y solo la resistencia del conductor interior (la de la malla se sumaría igual):

```python
R_INTERIOR = 1 / (SIGMA_CU * math.pi * A_COAX ** 2)    # Ω/m del conductor interior
print(round(R_INTERIOR * 1e3, 2), "mΩ/m")  # => 31.25 mΩ/m

def potencia_en(z, v0=10.0, i=2.0):
    """Potencia que viaja por el dieléctrico a la distancia z de la fuente (flujo de S axial)."""
    v = v0 - i * R_INTERIOR * z          # la tensión entre conductores baja por la caída en el interior
    return v * i                          # flujo de S por la corona: la cuenta de antes con este v

def potencia_que_entra_en_el_cobre(z0, z1, i=2.0):
    """Flujo de S radial hacia el conductor interior entre z0 y z1."""
    e_axial = i * R_INTERIOR                    # V/m, J/σ en la superficie del conductor
    h = i / (2 * math.pi * A_COAX)
    return e_axial * h * 2 * math.pi * A_COAX * (z1 - z0)

perdida = potencia_en(0.0) - potencia_en(10.0)
print(round(perdida, 4), round(potencia_que_entra_en_el_cobre(0.0, 10.0), 4), round(2.0 ** 2 * R_INTERIOR * 10, 4), "W")  # => 1.2498 1.2498 1.2498 W
```

1,25 W que pierde el flujo axial entre el principio y el final del cable, 1,25 W que entran por la superficie del conductor interior y 1,25 W de I²R: las tres cuentas cuadran. El mismo cuadro se mantiene en alterna, con la corriente apretada en la superficie del conductor por el efecto pelicular (capítulo 21), que es por qué la atenuación de un coaxial sube con la frecuencia: el campo tiene que meter su energía en una capa de cobre cada vez más fina, con más resistencia.

## Resumen

- La ley de Ampère sin más falla con un condensador que se carga: dos superficies con el mismo borde darían corrientes distintas.
- Maxwell añadió la **corriente de desplazamiento** ∂**D**/∂t, que entre las placas de un condensador es igual a la corriente de los cables y crea campo magnético entre ellas.
- Con ella, las cuatro ecuaciones (Gauss, Gauss del magnetismo, Faraday y Ampère-Maxwell), en forma integral o diferencial, más la fuerza de Lorentz, son toda la electrodinámica clásica. Contienen la **conservación de la carga** (∇·**J** + ∂ρ/∂t = 0).
- Las relaciones **D** = ε**E**, **B** = µ**H** y **J** = σ**E** no son leyes, sino modelos de los materiales, con su rango de validez.
- En un conductor, el término de Maxwell es despreciable (σ/ωε enorme); en el espacio que rodea un circuito, se puede olvidar mientras el circuito sea mucho menor que la longitud de onda (aproximación cuasiestática).
- El **teorema de Poynting** es el balance de energía: lo que pierde el campo es lo que sale (∇·**S**) más lo que se entrega a las cargas (**J**·**E**), con **S** = **E**×**H** como densidad de flujo de energía.
- En un cable, la energía viaja **por el espacio entre los conductores**, no por el cobre, y entra en las resistencias por su superficie. Los electrones avanzan a micrómetros por segundo.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un condensador de 100 nF tiene entre sus terminales una senoide de 1 V de pico y 1 MHz. ¿Cuánto vale la corriente de desplazamiento de pico entre sus placas? ¿Y la corriente de los cables?</summary>

La corriente de desplazamiento total entre las placas es ε·A·dE/dt = C·dv/dt, porque la capacidad lleva dentro el área y la separación. Para una senoide, dv/dt tiene de pico ω·V:

```python
i_d = 100e-9 * 2 * math.pi * 1e6 * 1.0
print(round(i_d, 4), "A")  # => 0.6283 A
```

0,63 A, que es la misma corriente que llega por los cables: i = C·dv/dt (capítulo 13 de *Circuitos*). La ecuación del condensador de la teoría de circuitos es la ley de Ampère-Maxwell aplicada a sus placas: la corriente de conducción de los cables continúa como corriente de desplazamiento por el dieléctrico, y el circuito queda cerrado. Sin el término de Maxwell, la corriente «se cortaría» en el condensador y la ley de nudos fallaría en sus placas.
</details>

<details class="ej" markdown="1">
<summary>2. Comprueba con el vector de Poynting que la energía que entra en el condensador de la primera sección (placas de 50 mm de radio a 1 mm, cargado con 1 A) por la superficie lateral del hueco entre las placas es igual al ritmo al que crece su energía, d(½CV²)/dt, cuando tiene 10 V.</summary>

En el borde del hueco, el campo eléctrico es axial (de placa a placa), E = V/d, y el magnético es azimutal, el que calculaste: B(R) = µ0·I/(2πR). **E**×**H** apunta radialmente **hacia dentro**: la energía entra por el borde. Su flujo es E·H por el área lateral del hueco, 2πR·d:

```python
v_cond = 10.0
e_hueco = v_cond / D_PLACAS
h_borde = b_entre_placas(R_PLACA) / MU0
entra_lado = e_hueco * h_borde * 2 * math.pi * R_PLACA * D_PLACAS
crece = c * v_cond * dv_dt                 # d(½·C·V²)/dt = C·V·dV/dt
print(round(entra_lado, 4), round(crece, 4), "W")  # => 10.0 10.0 W
```

10 W por los dos lados: V·I. La energía que acaba guardada en el campo eléctrico del condensador no entra por los cables y las placas, sino por el borde del hueco, desde el campo de alrededor. Parece una forma rebuscada de contarlo, pero es la única coherente con el teorema de Poynting.
</details>

<details class="ej" markdown="1">
<summary>3. En un coaxial que lleva 100 W a 50 Ω (en continua, para simplificar), ¿qué campo eléctrico hay junto al conductor interior del coaxial de referencia? La rigidez del polietileno es de decenas de kV/mm: ¿qué limita entonces la potencia que admite el cable?</summary>

Con 100 W en 50 Ω, V = √(P·R) = 70,7 V. El campo junto al conductor interior es el del condensador cilíndrico, V/(a·ln(b/a)):

```python
v_100 = math.sqrt(100 * 50)
e_max = v_100 / (A_COAX * math.log(B_COAX / A_COAX))
print(round(v_100, 1), "V", round(e_max / 1e6, 3), "kV/mm")  # => 70.7 V 0.134 kV/mm
```

0,13 kV/mm, cientos de veces menos que la rigidez del polietileno: la tensión no es el límite. Lo que limita la potencia de un coaxial pequeño es el **calor**: la energía que el campo mete en el conductor interior por su superficie (I²R, con I = 1,41 A y la resistencia del interior, que en alterna sube con el efecto pelicular) y las pérdidas del dieléctrico tienen que salir por la cubierta, y la hoja del cable de referencia limita la temperatura de trabajo a 75 °C. Por eso las tablas de potencia de los cables bajan con la frecuencia: es la atenuación, que el capítulo 21 explica desde la profundidad de penetración. La tensión manda solo en picos (radar, pulsos) o en cables muy finos con tensiones altas.
</details>
