# Radiación

Hasta el capítulo 18, los campos estaban pegados a sus fuentes: el campo de una carga quieta (capítulo 5) o de una corriente constante (capítulo 12) existe allí donde están la carga o la corriente, y si estas desaparecen, el campo desaparece con ellas. Con las ecuaciones de Maxwell completas apareció otra cosa: un campo eléctrico que cambia crea uno magnético y viceversa, y la pareja se sostiene sola y viaja a la velocidad de la luz (capítulo 20). La pregunta de este capítulo es **cómo se suelta** esa onda de la corriente que la crea: qué tiene que hacer una corriente para radiar, cuánto radia y por qué un trozo de cable o una pista de placa, que nadie diseñó como antena, también radia.

Vas a ver que el ingrediente nuevo es el **retardo**: el campo en un punto no depende de lo que hace la corriente ahora, sino de lo que hacía hace un tiempo R/c. De ahí salen los campos del **dipolo elemental**, la antena más pequeña posible, con sus tres zonas (la cuasiestática, la de inducción y la de radiación), la **impedancia de onda** que el capítulo 21 usó para los blindajes, la **resistencia de radiación** y, al final, las dos fórmulas de Henry Ott que el capítulo 17 de *Diseño de placas* usó para estimar las emisiones de una placa, deducidas aquí desde los campos.

## Los potenciales retardados

En electrostática, el potencial de una distribución de carga es la suma del de cada trocito (capítulo 7): V = (1/(4πε0))·∫ρ dV′/R, con R la distancia del trocito al punto donde miras. En magnetostática, el potencial vector es la suma equivalente con la corriente (capítulo 13): **A** = (μ0/(4π))·∫**J** dV′/R. Las dos fórmulas suponen que, si la carga o la corriente cambian, el potencial se entera **en el mismo instante** en cualquier punto del espacio. No puede ser: nada viaja más deprisa que la luz.

Las ecuaciones de Maxwell dicen cuál es la corrección. Si eliges los potenciales de forma que cumplan la condición de Lorenz, ∇·**A** + μ0ε0·∂V/∂t = 0 (una de las elecciones de potencial posibles, que no cambia los campos), V y **A** cumplen las dos una ecuación de onda con la carga y la corriente como fuentes, y su solución es la de la estática con un único cambio: cada trocito contribuye con el valor que tenía cuando salió la señal que llega ahora,

V(**r**, t) = (1/(4πε0))·∫ ρ(**r**′, t − R/c) dV′/R,  **A**(**r**, t) = (μ0/(4π))·∫ **J**(**r**′, t − R/c) dV′/R

Son los **potenciales retardados**, y no son una aproximación: en el vacío son una consecuencia exacta de las ecuaciones de Maxwell. (La ecuación de onda tiene otra solución, con t + R/c, que haría depender el campo de lo que la corriente hará en el futuro; se descarta por causalidad.) Los campos salen después como siempre: **B** = ∇×**A** y **E** = −∇V − ∂**A**/∂t (capítulo 16).

Con corrientes senoidales y fasores (capítulo 21 de *Circuitos*), el retardo t − R/c se convierte en un factor de fase: una señal cos(ωt) que llega con retraso R/c es cos(ωt − kR), con **k = ω/c = 2π/λ**, el número de onda del capítulo 20. En fasores, el retardo es multiplicar por e^(−jkR):

**A** = (μ0/(4π))·∫ **J**·e^(−jkR) dV′/R

¿Cuándo importa? Cuando kR no es pequeño, es decir, cuando la distancia es una fracción apreciable de la longitud de onda:

```python
import math

C0 = 299_792_458.0

def desfase_grados(distancia, f):
    return 360 * distancia * f / C0

for f in (50, 1e6, 100e6, 2.45e9):
    print(f"{f:>12.0f} Hz: {desfase_grados(0.1, f):10.4f}° en 10 cm, λ = {C0 / f:.3g} m")
print(round(desfase_grados(0.1, 2.45e9)))  # => 294
```

```text
          50 Hz:     0.0000° en 10 cm, λ = 6e+06 m
     1000000 Hz:     0.1201° en 10 cm, λ = 300 m
   100000000 Hz:    12.0083° en 10 cm, λ = 3 m
  2450000000 Hz:   294.2035° en 10 cm, λ = 0.122 m
```

A 50 Hz o a 1 MHz, en 10 cm el retardo es despreciable y los potenciales de la estática valen tal cual: es la aproximación cuasiestática de la teoría de circuitos (capítulo 1). A 2,45 GHz, en 10 cm la onda da casi una vuelta entera: ya no hay forma de decir que «la corriente vale lo mismo en todo el circuito».

## El dipolo elemental

La antena más sencilla que se puede analizar es un trocito de hilo de longitud L, muy corto frente a λ, con una corriente senoidal de amplitud I0 igual en todo él. Se llama **dipolo elemental** o **dipolo de Hertz**: Heinrich Hertz lo usó en 1887 para demostrar que las ondas de Maxwell existían. Por la conservación de la carga (capítulo 11), si la corriente sube por el hilo, en sus extremos se acumulan cargas ±q que oscilan con I0 = jω·q: visto de lejos, es un dipolo eléctrico (capítulo 5) cuyo momento p = q·L oscila.

Con el hilo en el origen y a lo largo del eje z, como L ≪ λ, todos los trocitos están prácticamente a la misma distancia r del punto donde miras, y la integral del potencial retardado se queda en un solo término:

**A** = **ẑ**·(μ0·I0·L/(4π))·e^(−jkr)/r

Es el potencial vector del capítulo 13 de un elemento de corriente, con el factor de retardo. De aquí salen todos los campos. **H** = (1/μ0)∇×**A** es un cálculo de derivadas en esféricas (el rotacional del capítulo 3) que da una sola componente, la azimutal, la que da vueltas al hilo; **E** sale de la ley de Ampère-Maxwell sin corrientes fuera del hilo, **E** = ∇×**H**/(jωε0), y tiene una componente radial y otra en θ. El resultado, que está en cualquier texto de antenas (por ejemplo, Balanis, *Antenna Theory*, 4.ª ed., 2016, sección 4.2), escrito con u = 1/(jkr):

- Hφ = (jk·I0·L·sen θ/(4π·r))·(1 + u)·e^(−jkr)
- Er = (η0·I0·L·cos θ/(2π·r²))·(1 + u)·e^(−jkr)
- Eθ = (jk·η0·I0·L·sen θ/(4π·r))·(1 + u + u²)·e^(−jkr)

No te las aprendas: lo importante es que puedes comprobarlas. La primera es el rotacional de **A**, y el capítulo 3 te enseñó a calcular rotacionales con diferencias finitas. En el plano y = 0, la dirección **φ̂** es **ŷ**, y como **A** solo tiene componente z, (∇×**A**)y = −∂Az/∂x:

```python
import cmath

MU0 = 1.25663706127e-6
EPS0 = 8.8541878188e-12
ETA0 = math.sqrt(MU0 / EPS0)


def campos_dipolo(i0, largo, f, r, theta):
    """Fasores (Er, Eθ, Hφ) del dipolo elemental en el punto (r, θ)."""
    k = 2 * math.pi * f / C0
    fase, u = cmath.exp(-1j * k * r), 1 / (1j * k * r)
    h_phi = 1j * k * i0 * largo * math.sin(theta) / (4 * math.pi * r) * (1 + u) * fase
    e_r = ETA0 * i0 * largo * math.cos(theta) / (2 * math.pi * r**2) * (1 + u) * fase
    e_theta = 1j * k * ETA0 * i0 * largo * math.sin(theta) / (4 * math.pi * r) * (1 + u + u * u) * fase
    return e_r, e_theta, h_phi


def a_z(i0, largo, f, x, z):
    r = math.hypot(x, z)
    return MU0 * i0 * largo * cmath.exp(-2j * math.pi * f / C0 * r) / (4 * math.pi * r)


f, i0, largo, theta, h = 100e6, 1.0, 0.01, math.radians(60), 1e-6
for r in (0.1, 0.5, 3.0):
    x, z = r * math.sin(theta), r * math.cos(theta)
    rotacional = -(a_z(i0, largo, f, x + h, z) - a_z(i0, largo, f, x - h, z)) / (2 * h) / MU0
    exacto = campos_dipolo(i0, largo, f, r, theta)[2]
    print(r, abs(rotacional - exacto) / abs(exacto) < 1e-8)
```

```text
0.1 True
0.5 True
3.0 True
```

A tres distancias distintas (λ = 3 m a 100 MHz), el rotacional numérico del potencial retardado coincide con la fórmula de Hφ en ocho cifras.

## Las tres zonas del campo

Las fórmulas tienen términos con 1/r, 1/r² y 1/r³, y cada uno cuenta una historia:

- **El término en 1/r³** (el u² de Eθ y el de Er con u): con I0 = jωq, queda Eθ ≈ q·L·sen θ/(4πε0·r³) y Er ≈ 2q·L·cos θ/(4πε0·r³). Es exactamente el campo del **dipolo eléctrico** del capítulo 5, que sigue a las cargas al momento. Es el campo **cuasiestático**.
- **El término en 1/r²** de Hφ: Hφ ≈ I0·L·sen θ/(4π·r²). Es la ley de **Biot-Savart** del capítulo 12 para un elemento de corriente. Se llama a veces campo de **inducción**.
- **El término en 1/r** de Eθ y de Hφ: es el campo de **radiación**. Eθ y Hφ van en fase, son perpendiculares entre sí y a la dirección radial, y su cociente es Eθ/Hφ = η0: localmente, una onda plana del capítulo 20.

Los tres tienen el mismo tamaño cuando kr = 1, es decir, a r = λ/(2π) ≈ 0,16·λ. Más cerca, mandan los términos de la estática y el campo es lo que dirían los capítulos 5 y 12, solo que oscilando; es el **campo cercano**. Más lejos, manda el de 1/r: el **campo lejano**. A 100 MHz la frontera está a 48 cm; a 50 Hz, a casi mil kilómetros.

![Gráfica en escala logarítmica en los dos ejes. El eje horizontal es kr, de 0,05 a 20; el vertical, el tamaño relativo de cada término del campo Eθ del dipolo elemental, de 10⁻³ a 10⁴. Tres rectas: el término cuasiestático, proporcional a 1/(kr)³, baja con pendiente de tres décadas por década; el de inducción, 1/(kr)², con dos; el de radiación, 1/(kr), con una. Las tres se cruzan en kr = 1, marcado con una línea vertical discontinua y el rótulo r = λ/2π. A la izquierda, sombreada, la zona del campo cercano, donde manda el término cuasiestático; a la derecha, la del campo lejano, donde manda el de radiación.](figures/26-dipole-terms.svg "Los tres términos del campo del dipolo elemental: se cruzan en kr = 1")

¿Por qué el de 1/r es el que importa a distancia? Por la energía. La densidad de potencia es el vector de Poynting (capítulo 18), producto de **E** y **H**. Con los términos en 1/r, la potencia por metro cuadrado baja como 1/r², y la que atraviesa una esfera de radio r, con área 4πr², no depende de r: es energía que se va y no vuelve. Con los términos en 1/r² o 1/r³, la potencia que atraviesa la esfera bajaría con r: no puede ser un flujo de energía que se aleja, sino energía que va y vuelve en cada ciclo, guardada alrededor del hilo como en un condensador o una bobina. Lo comprobarás en «Con el ordenador».

La imagen clásica de la radiación es la de las líneas de campo eléctrico del dipolo en un instante. Cerca, salen de una carga y acaban en la otra, como en el capítulo 5; cada medio ciclo las cargas se cambian de signo, y las líneas que estaban más lejos ya no pueden volver: se cierran sobre sí mismas y se alejan a la velocidad de la luz. Esas líneas cerradas, sin carga en la que acabar, son la onda.

![Líneas de campo eléctrico de un dipolo elemental vertical en el plano que contiene al hilo, en el instante en que las cargas de sus puntas son máximas, sobre un cuadrado de 1,5 longitudes de onda a cada lado del dipolo, que está en el centro. Las líneas azules y las amarillas tienen sentidos opuestos. Cerca del centro, dentro y alrededor de un círculo discontinuo de radio λ/2π, las líneas azules salen de la punta de arriba y vuelven a la de abajo formando dos lóbulos, a izquierda y derecha, como las de un dipolo estático. Más lejos hay lazos cerrados en forma de riñón, sin carga en la que acabar, a izquierda y derecha del hilo, amarillos y azules alternados cada media longitud de onda hacia fuera. Sobre el eje del hilo, arriba y abajo, no hay lazos: el dipolo no radia en la dirección de su propio eje.](figures/26-dipole-field-lines.svg "Líneas de campo eléctrico de un dipolo elemental en un instante: los lazos que se sueltan son la onda")

## La impedancia de onda: campos cercanos eléctricos y magnéticos

El cociente entre el campo eléctrico y el magnético transversales, **Zw = Eθ/Hφ**, se llama **impedancia de onda**. Lejos, vale η0 ≈ 376,73 Ω. Cerca, depende de qué tipo de fuente haya. Del dipolo elemental, dividiendo las dos fórmulas, sale Zw = η0·(1 + u + u²)/(1 + u): cuando kr ≪ 1, manda el u² del numerador y |Zw| ≈ η0/(kr), **mucho mayor** que η0. Es un campo cercano **eléctrico**: el de un hilo con tensión y poca corriente, como el extremo de un cable abierto o un nodo de alta impedancia.

La fuente dual es una **espira pequeña** de área A con una corriente I. Sus campos tienen la misma forma con los papeles de **E** y **H** cambiados: el campo magnético es el de un **dipolo magnético** (capítulo 14) de momento m = I·A, y el eléctrico es el inducido por el flujo que cambia (capítulo 16). Su impedancia de onda es la inversa: Zw = η0·(1 + u)/(1 + u + u²), que cerca vale |Zw| ≈ η0·kr = η0·2π·r/λ, **mucho menor** que η0. Es un campo cercano **magnético**: el de una bobina, un transformador o el lazo de corriente de un convertidor.

```python
def zw_dipolo(kr):
    u = 1 / (1j * kr)
    return ETA0 * (1 + u + u * u) / (1 + u)


def zw_espira(kr):
    return ETA0**2 / zw_dipolo(kr)


for kr in (0.01, 0.1, 1.0, 10.0):
    print(kr, round(abs(zw_dipolo(kr))), round(abs(zw_espira(kr)), 2))
print(round(abs(zw_espira(0.01)), 2), round(ETA0 * 0.01, 2))  # => 3.77 3.77
```

```text
0.01 37669 3.77
0.1 3730 38.05
1.0 266 532.78
10.0 373 380.5
```

A una centésima de la frontera (kr = 0,01), el campo de un hilo tiene una impedancia de 37,7 kΩ y el de una espira, de 3,8 Ω. Es lo que el capítulo 21 usó para explicar los blindajes: la reflexión en una lámina metálica depende del salto de impedancia entre la onda y el metal, que es enorme para un campo eléctrico cercano (se apantalla con cualquier chapa) y pequeño para uno magnético cercano (que una caja de aluminio casi no para).

![Gráfica en escala logarítmica en los dos ejes. El eje horizontal es la distancia a la fuente en longitudes de onda, de 0,001 a 10; el vertical, el módulo de la impedancia de onda en ohmios, de 1 a 100.000. Una curva azul, la del dipolo eléctrico, baja desde unos 60.000 Ω a 0,001 λ con pendiente de una década por década, y una amarilla, la de la espira, sube desde unos 2,4 Ω con la misma pendiente. Las dos se acercan a una línea horizontal en 377 Ω, la impedancia del vacío, a partir de unas 0,16 longitudes de onda (r = λ/2π, marcada con una línea discontinua vertical); la del dipolo pasa un poco por debajo y la de la espira un poco por encima antes de quedarse en 377 Ω.](figures/26-wave-impedance.svg "Impedancia de onda: alta junto a un hilo, baja junto a una espira, η0 lejos de los dos")

## Potencia radiada y resistencia de radiación

En el campo lejano, la potencia media que se aleja por metro cuadrado es la del vector de Poynting de una onda senoidal (capítulo 20): S = |Eθ|²/(2η0). Para saber cuánto radia el dipolo hay que sumarla sobre una esfera: es una integral de superficie del capítulo 2, que se hace con números sumando anillos. Cada anillo de ancho angular Δθ tiene un área 2π·r·sen θ·r·Δθ:

```python
def potencia_radiada(i0, largo, f, n=360):
    r = 1000 * C0 / f                                      # mil longitudes de onda: campo lejano
    total = 0.0
    for m in range(n):
        theta = (m + 0.5) * math.pi / n
        e_theta = campos_dipolo(i0, largo, f, r, theta)[1]
        total += abs(e_theta) ** 2 / (2 * ETA0) * 2 * math.pi * r * r * math.sin(theta) * math.pi / n
    return total


lam = C0 / f
p = potencia_radiada(1.0, 0.01, f)
print(f"{p * 1e3:.4f} mW")  # => 4.3895 mW
print(round(2 * p / 1.0**2, 5), round(2 * math.pi / 3 * ETA0 * (0.01 / lam) ** 2, 5))  # => 0.00878 0.00878
```

Un amperio de pico en un hilo de 1 cm a 100 MHz radia 4,4 mW. La integral se puede hacer a mano (la de sen³θ da 4/3) y sale P = (π·η0/3)·I0²·(L/λ)². Como la potencia es proporcional a I0², se puede describir con una resistencia: la **resistencia de radiación** es la que, con la misma corriente, disiparía la misma potencia, P = I0²·Rrad/2 (con I0 de pico):

Rrad = (2π/3)·η0·(L/λ)² ≈ 789·(L/λ)² Ω

En muchos textos aparece como 80π²·(L/λ)², que es lo mismo con η0 ≈ 120π Ω; la diferencia es del 0,08 %. Desde el circuito que alimenta la antena, la potencia que se va al espacio es indistinguible de la que se calienta en una resistencia: por eso una antena adaptada se mide como una carga de 50 Ω en un analizador de redes.

Dos correcciones de realismo. Primera: un hilo corto real no tiene la corriente uniforme, porque en sus extremos libres la corriente tiene que ser cero; sube linealmente desde cero en cada punta hasta su valor en el centro. La corriente media es la mitad, el campo lejano también, y Rrad se divide entre cuatro: Rrad ≈ 20π²·(L/λ)². Segunda: el cuadrado de L/λ hace que las antenas cortas radien **muy** poco:

```python
def r_rad_corto(largo, f):
    """Hilo corto con la corriente en triángulo (cero en las puntas)."""
    return 20 * math.pi**2 * (largo * f / C0) ** 2


print(f"{r_rad_corto(0.05, 100e6):.3f} Ω")  # => 0.055 Ω
print(f"{r_rad_corto(1.0, 30e6):.2f} Ω")  # => 1.98 Ω
```

Una pista de 5 cm a 100 MHz tiene 0,055 Ω de resistencia de radiación: con 10 mA, radia unos 3 µW. Muy poco para un transmisor, y muchísimo para una norma de emisiones, como verás en la sección siguiente. Un hilo de 1 m a 30 MHz (una décima de longitud de onda) ya llega a 2 Ω.

La espira pequeña, por el mismo camino con su campo lejano Eφ = η0·π·I·A·sen θ/(λ²·r), tiene

Rrad = (8π³/3)·η0·(A/λ²)² ≈ 31.150·(A/λ²)² Ω

(los textos de antenas, como el de Balanis, dan 31.171, porque toman η0 = 120π), que con N vueltas se multiplica por N². Ahora va con la cuarta potencia del tamaño frente a λ: una espira pequeña radia todavía peor que un hilo corto del mismo tamaño.

## Por qué radia una pista o un cable

El capítulo 17 de *Diseño de placas* estimó las emisiones de una placa con dos fórmulas de Henry Ott (*Electromagnetic Compatibility Engineering*, 2009) para el campo máximo a una distancia r: E = 263·10⁻¹⁶·f²·A·I/r para un lazo de área A con corriente diferencial I, y E = 12,6·10⁻⁷·f·L·I/r para un cable de longitud L con corriente de modo común I. Allí se usaron como dato. Ahora puedes deducirlas.

El campo lejano máximo (en θ = 90°) de un hilo corto con corriente uniforme es |Eθ| = η0·k·I·L/(4π·r) = η0·f·L·I/(2c·r); el de una espira pequeña, |Eφ| = η0·k²·I·A/(4π·r) = η0·π·f²·A·I/(c²·r). En un laboratorio de ensayos de emisiones, el aparato está sobre un suelo metálico y la antena receptora recibe la onda directa y la reflejada en el suelo, que en el peor caso llegan en fase y doblan el campo. Con ese factor 2:

```python
k_lazo = 2 * ETA0 * math.pi / C0**2
k_cable = 2 * ETA0 / (2 * C0)
print(f"{k_lazo:.3e} {k_cable:.3e}")  # => 2.634e-14 1.257e-06
```

Salen los 263·10⁻¹⁶ y los 12,6·10⁻⁷ de Ott. Las fórmulas de *Diseño de placas* son, por tanto, el campo lejano del dipolo elemental y de la espira pequeña con la reflexión del suelo, y de ahí sus dos dependencias: el lazo radia con f² porque es un dipolo magnético (la espira) y el cable con f porque es un dipolo eléctrico (el hilo). También explica sus límites: suponen que el aparato es mucho más pequeño que λ (si no, la corriente cambia a lo largo del cable y el hilo deja de ser «elemental») y que la antena receptora está en el campo lejano. A 30 MHz y a 3 m, kr = 1,9: el ensayo está en la zona de transición, y la fórmula es una estimación.

¿Por qué el modo común manda? Un cable con la corriente de ida y la de vuelta iguales y opuestas es **dos** hilos con corrientes opuestas, muy juntos: sus campos lejanos se cancelan casi del todo, y lo que queda es el de la espira estrecha que forman entre los dos, que va con f² y con un área minúscula. La corriente de modo común, en cambio, va en el mismo sentido por los dos hilos: es un hilo elemental de verdad, sin cancelación. La comparación del capítulo 17 de *Diseño de placas* (diez mil veces menos corriente de modo común para el mismo campo) es la comparación entre la radiación de un dipolo magnético y la de uno eléctrico.

!!! nota "Ley, modelo y aproximación"
    Los potenciales retardados y los campos del dipolo elemental son consecuencias exactas de las ecuaciones de Maxwell para una corriente uniforme en un hilo de longitud L → 0. Son aproximaciones: el «hilo corto» (vale con un error pequeño mientras L < λ/10), la corriente en triángulo de un hilo real (que supone que la corriente no se pierde por el aire a lo largo del hilo) y el campo lejano (que exige kr ≫ 1 y, para una antena que no sea pequeña, además r mucho mayor que 2D²/λ, con D su tamaño, capítulo 27).

## Con el ordenador

El argumento de la energía de «Las tres zonas del campo» se puede comprobar sin hacer ninguna integral a mano. La **potencia compleja** que atraviesa una esfera de radio r es la integral de ½·**E**×**H**\* (el vector de Poynting complejo, como la potencia compleja S = V·I\* del capítulo 24 de *Circuitos*, que allí usa fasores eficaces; con fasores de pico, como aquí, lleva delante un ½): su parte real es la potencia media que se aleja y su parte imaginaria, la que va y vuelve. Con los campos completos, en una esfera cerca y en otra lejos:

```python
def potencia_compleja(i0, largo, f, r, n=360):
    total = 0j
    for m in range(n):
        theta = (m + 0.5) * math.pi / n
        _, e_theta, h_phi = campos_dipolo(i0, largo, f, r, theta)
        total += 0.5 * e_theta * h_phi.conjugate() * 2 * math.pi * r * r * math.sin(theta) * math.pi / n
    return total


k = 2 * math.pi * f / C0
for kr in (0.5, 1, 2, 10):
    s = potencia_compleja(1.0, 0.01, f, kr / k)
    print(kr, f"{s.real * 1e3:.4f} mW", f"{s.imag * 1e3:+.4f} mvar")
s1, s2 = potencia_compleja(1.0, 0.01, f, 0.5 / k), potencia_compleja(1.0, 0.01, f, 10 / k)
print(abs(s1.real / s2.real - 1) < 1e-9, round(s1.imag / s1.real, 3))  # => True -8.0
```

```text
0.5 4.3895 mW -35.1162 mvar
1 4.3895 mW -4.3895 mvar
2 4.3895 mW -0.5487 mvar
10 4.3895 mW -0.0044 mvar
```

La parte real es la misma en las cuatro esferas: los 4,39 mW que se van. La imaginaria crece muy deprisa al acercarse, como −1/(kr)³ veces la real (−8 en kr = 0,5, −1 en kr = 1): es la energía que el campo cercano guarda y devuelve en cada ciclo. Es negativa, **capacitiva**, porque cerca de un hilo corto manda el campo eléctrico de sus cargas: la impedancia de entrada de un dipolo corto es una resistencia de radiación pequeña en serie con una capacidad, y el capítulo 27 tendrá que compensarla para que la antena acepte potencia. Fíjate en que esta cuenta no sabía nada de «zonas»: la frontera en kr = 1 aparece sola donde la parte reactiva iguala a la real.

## En la mesa

Vas a comprobar que el campo cercano de una bobina cae como 1/r³ y que es eso, y no radiación, lo que acopla dos bobinas juntas. No se emite radio: a 100 kHz, λ = 3 km, y una bobina de 3 cm es una antena pésima, como vas a calcular.

Material: dos bobinas iguales de 20 vueltas de hilo esmaltado de 0,3 a 0,5 mm sobre un tubo de 3 cm de diámetro (radio 1,5 cm), con el bobinado estrecho (menos de 1 cm de largo), un generador de funciones, una resistencia de 47 Ω, un osciloscopio de dos canales y una regla. Monta en serie el generador, la resistencia y la bobina emisora; con el canal 1 mides la tensión en la resistencia, que da la corriente. Ajusta el generador a 100 kHz senoidal y la amplitud hasta tener 50 mA de pico (2,35 V de pico en la resistencia). La bobina receptora, coaxial con la emisora y a una distancia z medida entre sus planos, va directa al canal 2, con sus dos cables trenzados.

La tensión inducida en la receptora es ω·M·I, con M la inductancia mutua. El capítulo 17 calculó M entre dos espiras con la fórmula de Neumann; para dos espiras coaxiales de radios a y b a distancia z, la doble integral se reduce a una sola, M = (μ0·N1·N2·a·b/2)·∫cos ψ dψ/R, con R = √(a² + b² − 2ab·cos ψ + z²), y para z ≫ a tiende a la del dipolo magnético, μ0·N1·N2·π·a²·b²/(2z³):

```python
def mutua(a, b, z, n1=20, n2=20, pasos=2000):
    d = 2 * math.pi / pasos
    suma = sum(math.cos((m + 0.5) * d) / math.sqrt(a * a + b * b - 2 * a * b * math.cos((m + 0.5) * d) + z * z)
               for m in range(pasos))
    return MU0 * n1 * n2 * a * b / 2 * suma * d


def mutua_dipolo(a, b, z, n1=20, n2=20):
    return MU0 * n1 * n2 * math.pi * a * a * b * b / (2 * z**3)


radio, f_mesa, i_pico = 0.015, 100e3, 0.05
for z in (0.03, 0.05, 0.1, 0.2, 0.3):
    m = mutua(radio, radio, z)
    print(f"{z * 100:3.0f} cm: {2 * math.pi * f_mesa * m * i_pico * 1e3:7.3f} mV, dipolo/Neumann = {mutua_dipolo(radio, radio, z) / m:.3f}")
print(round(2 * math.pi * f_mesa * mutua(radio, radio, 0.05) * i_pico * 1e3, 1))  # => 7.9
```

```text
  3 cm:  26.740 mV, dipolo/Neumann = 1.739
  5 cm:   7.924 mV, dipolo/Neumann = 1.268
 10 cm:   1.177 mV, dipolo/Neumann = 1.067
 20 cm:   0.154 mV, dipolo/Neumann = 1.017
 30 cm:   0.046 mV, dipolo/Neumann = 1.007
```

Esperas unos 27 mV de pico a 3 cm, 7,9 mV a 5 cm, 1,2 mV a 10 cm y 0,15 mV a 20 cm (para leer este último, usa el modo de promediado del osciloscopio y el disparo por el canal 1). Al pasar de 10 a 20 cm, la tensión se divide entre 7,6, y de 20 a 30 cm entre 3,3: casi el 8 y el 3,4 de 1/z³, porque lejos de la bobina su campo es el del dipolo magnético. A 3 cm, el dipolo exageraría un 74 %: allí la bobina ya no parece un punto. Las tolerancias del montaje (el radio real de cada vuelta, el largo del bobinado, la distancia entre planos) dan fácilmente un ±20 % a 3 cm; la pendiente entre 10 y 30 cm es más robusta.

¿Y lo que radia? La resistencia de radiación de la bobina emisora, con N = 20 vueltas:

```python
area, lam_mesa = math.pi * radio**2, C0 / f_mesa
r_rad = 8 * math.pi**3 / 3 * ETA0 * (20 * area / lam_mesa**2) ** 2
print(f"{r_rad:.1e} Ω, {0.5 * i_pico**2 * r_rad:.0e} W")  # => 7.7e-14 Ω, 1e-16 W
```

Una diezmilbillonésima de vatio. El acoplamiento que mides es campo cercano puro, el de los capítulos 16 y 17: a 10 cm, kr = 0,0002.

## Avería

Un compañero repite la práctica y apunta: 1,6 mV a 10 cm, 0,9 mV a 20 cm, 0,8 mV a 30 cm y 0,8 mV con la bobina receptora a 1 m, con 50 mA de pico. Si quita la bobina receptora y junta los dos cables de la sonda en la punta, sigue leyendo unos 0,7 mV.

<details class="ej" markdown="1">
<summary>¿Qué pasa y cómo lo compruebas?</summary>

Lejos, la tensión ya no depende de la bobina receptora: con ella a 1 m, o sin ella, el osciloscopio lee lo mismo. Hay un acoplamiento que no pasa por la bobina, y lo más probable es que sean los cables. Si los dos cables de la receptora van separados hasta el osciloscopio, forman una espira de decenas de centímetros cuadrados, y si pasan cerca de los cables del generador, que llevan los mismos 50 mA, esa espira recoge su campo cercano: el lazo que de verdad estás midiendo es el de los cables. Con la punta de la sonda y su pinza de masa pasa lo mismo: la pinza larga forma una espira. Compruébalo trenzando los cables de la receptora hasta el osciloscopio, trenzando también los del generador, alejando unos de otros y usando el muelle de masa corto de la sonda: la lectura con la receptora a 1 m tiene que bajar por debajo de lo que el osciloscopio resuelve (el cálculo da poco más de 1 µV) y la de 30 cm, acercarse a 0,05 mV. Es la misma lección del capítulo 9 de *Diseño de placas*: el área del lazo manda, y un cable sin trenzar es un lazo.
</details>

## Resumen

- Los campos de corrientes que cambian salen de los **potenciales retardados**: cada trocito de carga o de corriente contribuye con el valor que tenía un tiempo R/c antes. En fasores, el retardo es el factor e^(−jkR), con k = 2π/λ. Es exacto en el vacío.
- El **dipolo elemental** (un hilo de L ≪ λ con corriente uniforme) tiene tres términos: en 1/r³, el dipolo eléctrico del capítulo 5; en 1/r², Biot-Savart; en 1/r, la radiación. Se igualan en r = λ/(2π).
- En el **campo lejano**, Eθ y Hφ van en fase, son transversales y Eθ/Hφ = η0: localmente, una onda plana. La potencia que cruza una esfera no depende de su radio.
- La **impedancia de onda** cerca de un hilo es alta (≈ η0/(kr)) y cerca de una espira es baja (≈ η0·kr); lejos, las dos valen η0. Es el porqué de que un blindaje pare bien los campos eléctricos cercanos y mal los magnéticos.
- La potencia radiada se describe con la **resistencia de radiación**: 789·(L/λ)² Ω para un hilo corto con corriente uniforme, la cuarta parte con la corriente en triángulo de un hilo real, y 31.150·(N·A/λ²)² Ω para una espira pequeña. Las antenas pequeñas radian muy poco.
- La parte reactiva de la potencia que cruza una esfera crece como 1/(kr)³ al acercarse: el campo cercano guarda energía. Un dipolo corto es capacitivo.
- Las fórmulas de Ott para las emisiones de una placa son el campo lejano de una espira (con f²) y de un hilo corto (con f), multiplicados por 2 por la reflexión en el suelo del ensayo.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. A 1 MHz, ¿a qué distancia de una antena empieza el campo lejano? ¿Y a 2,45 GHz? ¿Qué significa para un medidor de campo que se usa a 1 m de una emisora de onda media?</summary>

La frontera entre las zonas está en r = λ/(2π). A 1 MHz, λ = 300 m y r ≈ 48 m; a 2,45 GHz, λ = 12,2 cm y r ≈ 2 cm.

```python
for f_ej in (1e6, 2.45e9):
    print(f"{C0 / f_ej / (2 * math.pi):.3g} m")
print(round(C0 / 1e6 / (2 * math.pi)))  # => 48
```

A 1 m de una antena de onda media estás en pleno campo cercano: Eθ y Hφ no van en fase, su cociente no es η0 y no puedes calcular la potencia por metro cuadrado midiendo solo uno de los dos campos y multiplicando o dividiendo por 377 Ω, como hacen los medidores sencillos que suponen una onda plana. Por eso las normas de exposición a campos dan límites por separado para E y para H a frecuencias bajas.
</details>

<details class="ej" markdown="1">
<summary>2. Un hilo de 20 cm conectado a un pin de un microcontrolador lleva 1 mA de pico de un armónico de 75 MHz, con la corriente en triángulo. ¿Cuánta potencia radia? ¿Qué campo da a 3 m con el factor 2 del suelo, comparado con los 100 µV/m (40 dBµV/m) del límite de la FCC de clase B entre 30 y 88 MHz que cita *Diseño de placas*?</summary>

λ = 4 m y L/λ = 0,05: un hilo corto. Rrad = 20π²·0,0025 ≈ 0,49 Ω y P = ½·(10⁻³)²·0,49 ≈ 0,25 µW. El campo de un hilo corto con corriente en triángulo es la mitad del de corriente uniforme (la corriente media es la mitad):

```python
f_ej, l_ej, i_ej = 75e6, 0.2, 1e-3
p_ej = 0.5 * i_ej**2 * r_rad_corto(l_ej, f_ej)
e_ej = 2 * ETA0 * f_ej * l_ej * (i_ej / 2) / (2 * C0 * 3.0)
print(f"{p_ej * 1e6:.2f} µW, {20 * math.log10(e_ej / 1e-6):.1f} dBµV/m")  # => 0.25 µW, 69.9 dBµV/m
```

Un cuarto de microvatio, nada para un transmisor, y unos 70 dBµV/m: 30 dB por encima del límite, unas treinta veces el campo permitido. Un solo hilo de 20 cm con un miliamperio de un armónico basta para suspender un ensayo. Es la razón de las reglas del capítulo 17 de *Diseño de placas*: filtrar en el conector, no dejar hilos colgando de pines rápidos y vigilar la corriente de modo común.
</details>

<details class="ej" markdown="1">
<summary>3. Una sonda de campo cercano para buscar emisiones es una espira de 1 cm de diámetro. ¿Por qué sirve para localizar qué pista radia, si a la distancia a la que la usas (unos milímetros) no hay radiación sino campo cercano? ¿Qué pistas «ve» mejor?</summary>

Porque las corrientes que radian lejos son las mismas que crean el campo cercano: el término de 1/r² (Biot-Savart) y el de 1/r tienen el mismo origen, la corriente de la pista. Cerca de ella manda el de Biot-Savart, que cae deprisa con la distancia, así que la sonda solo recoge la corriente de lo que tiene justo debajo y permite localizarla pista a pista; lo que mide no es el campo que llegará al ensayo, pero sí dónde están las corrientes rápidas. Una espira responde al flujo magnético (capítulo 16), así que ve mejor las pistas con **mucha corriente** y poca tensión: lazos de conmutación, alimentaciones, relojes que cargan mucha capacidad. Para los nodos de alta impedancia con poca corriente, donde manda el campo eléctrico (la impedancia de onda alta de la sección correspondiente), se usa una sonda eléctrica, una pequeña punta o placa que se acopla por capacidad. Y la tensión que da una espira crece con la frecuencia (es ω·M·I), así que las sondas se usan con un preamplificador y se comparan entre sí, no se leen en valor absoluto.
</details>
