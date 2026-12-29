# La ecuación de onda

El capítulo 18 dejó las cuatro ecuaciones de Maxwell completas, con la corriente de desplazamiento que añadió el propio Maxwell. Con ella pasa algo que no estaba previsto en ninguna de las leyes por separado: un campo magnético que cambia crea un campo eléctrico (Faraday, capítulo 16), y un campo eléctrico que cambia crea un campo magnético (el término de Maxwell). Cada uno alimenta al otro, y la pareja puede separarse de las cargas y las corrientes que la crearon y viajar sola por el espacio vacío. Eso es una **onda electromagnética**: la luz, la radio, el wifi y los rayos X son lo mismo a distintas frecuencias.

Este capítulo deduce la **ecuación de onda** a partir de Maxwell, paso a paso y comprobando cada paso con números; calcula de dónde sale la velocidad de la luz y qué es la **impedancia del vacío**; describe la **onda plana**, la más sencilla de todas, con los fasores de *Circuitos* extendidos al espacio; explica la **polarización** y recorre el **espectro**. Al terminar sabrás por qué la teoría de circuitos funciona solo cuando el circuito es mucho más pequeño que la longitud de onda (capítulo 1) y tendrás las herramientas que usan los capítulos 21 a 24 para las ondas en materiales, la reflexión, las líneas y las guías.

## Maxwell sin cargas ni corrientes

Recuerda las cuatro ecuaciones en forma diferencial (capítulo 18), en el vacío y lejos de cualquier carga y corriente, donde ρ = 0 y **J** = 0:

- ∇·**E** = 0 (Gauss): no hay cargas de donde salgan líneas de **E**.
- ∇·**B** = 0: tampoco hay fuentes de **B**, ni aquí ni en ningún sitio.
- ∇×**E** = −∂**B**/∂t (Faraday): un **B** que cambia crea un **E** que gira a su alrededor.
- ∇×**B** = μ0ε0·∂**E**/∂t (Ampère con el término de Maxwell): un **E** que cambia crea un **B** que gira a su alrededor.

Las dos últimas son las que importan aquí. Sin el término de Maxwell, la cuarta diría ∇×**B** = 0 en el vacío, y un campo magnético que se apaga en un sitio crearía un campo eléctrico (por Faraday) que no tendría forma de regenerar el campo magnético en el sitio de al lado: el efecto se quedaría donde está. Con el término, la cadena se cierra: **B** cambia, aparece **E**; **E** cambia, aparece **B** un poco más allá; y así sucesivamente. La pregunta es a qué velocidad avanza esa cadena, y la respuesta la da el producto μ0ε0.

Recuerda también lo que mide cada operador (capítulo 3): el **rotacional** ∇× mide cuánto gira un campo alrededor de un punto, la **divergencia** ∇· cuánto sale de él, y una **derivada parcial** ∂/∂t es la derivada respecto a una variable con las demás quietas (aquí, el tiempo en un punto fijo del espacio).

## Una dimensión: de dos ecuaciones a una

Para ver el mecanismo sin pelearse con tres dimensiones, supón el caso más sencillo: el campo eléctrico solo tiene componente x y solo depende de z y de t, **E** = Ex(z, t)·**x̂**. Es lo que verías lejos de una antena, en una región pequeña comparada con la distancia: los campos parecen iguales en todo un plano perpendicular a la dirección en que viajan.

Calcula el rotacional de ese **E** con su definición en cartesianas (capítulo 3). De sus tres componentes, solo sobrevive la y, porque Ex no depende ni de x ni de y:

(∇×**E**)y = ∂Ex/∂z − ∂Ez/∂x = ∂Ex/∂z

Faraday dice entonces que **B** tiene que cambiar en la dirección y: ∂By/∂t = −∂Ex/∂z. Y Ampère-Maxwell, con un **B** = By(z, t)·**ŷ**, cuyo rotacional solo tiene componente x, (∇×**B**)x = −∂By/∂z, dice que −∂By/∂z = μ0ε0·∂Ex/∂t. Quedan dos ecuaciones acopladas:

- ∂Ex/∂z = −∂By/∂t
- ∂By/∂z = −μ0ε0·∂Ex/∂t

La primera dice que, si el campo eléctrico cambia de un punto al siguiente, el magnético cambia con el tiempo; la segunda, lo mismo al revés. Para quedarte con una sola incógnita, deriva la primera respecto a z y la segunda respecto a t, y sustituye. Una **segunda derivada** es la derivada de la derivada: cuánto cambia la pendiente, o, con números, (f(z + h) − 2·f(z) + f(z − h))/h², la diferencia finita que el capítulo 3 usó para el laplaciano. Las derivadas respecto a z y a t se pueden hacer en cualquier orden (∂²By/∂z∂t = ∂²By/∂t∂z), así que:

**∂²Ex/∂z² = μ0ε0·∂²Ex/∂t²**

Esa es la **ecuación de onda** en una dimensión. By cumple exactamente la misma. Antes de ver por qué tiene ese nombre, mira el número que lleva delante: μ0ε0 tiene unidades de s²/m², el inverso de una velocidad al cuadrado. Con las constantes del SI de 2019 (CODATA 2022, capítulo 1):

```python
import math

C0 = 299_792_458.0            # m/s, exacta por definición
MU0 = 1.25663706127e-6        # N/A², medida (CODATA 2022)
EPS0 = 8.8541878188e-12       # F/m, medida (CODATA 2022)

v = 1 / math.sqrt(MU0 * EPS0)
print(round(v))  # => 299792458
print(abs(v - C0) / C0 < 1e-9)  # => True
```

Es la velocidad de la luz. Maxwell hizo esta misma cuenta en 1864 con los valores de ε0 y μ0 que salían de medir fuerzas entre cargas y entre corrientes en un laboratorio, sin nada que ver con la óptica, y obtuvo una cifra muy cercana a la velocidad de la luz medida por Fizeau y Foucault. La conclusión fue que la luz es una onda electromagnética. Hoy la relación se usa al revés: desde 2019, c es exacta por definición del metro, μ0 se mide (capítulo 12) y ε0 = 1/(μ0·c²) sale de ella; por eso las dos últimas cifras de las constantes cuadran entre sí y con c.

## Cualquier forma viaja: la solución de d'Alembert

¿Por qué «de onda»? Porque cualquier función de la forma f(z − c·t) la cumple, sea cual sea la forma de f. Piénsalo así: f(z − c·t) en el instante t es la misma curva que f(z) en t = 0, pero corrida c·t hacia las z positivas. Una forma que se desplaza sin deformarse a velocidad c. Del mismo modo, g(z + c·t) es una forma que viaja hacia las z negativas. Jean le Rond d'Alembert demostró en 1747 (para una cuerda vibrante) que la solución general es la suma de las dos.

No hace falta creerlo: compruébalo con diferencias finitas para un pulso gaussiano de 1 m de ancho, en un punto cualquiera y un instante cualquiera. Si la ecuación se cumple, ∂²f/∂z² y (1/c²)·∂²f/∂t² tienen que salir iguales:

```python
def segunda_z(f, z, t, h=1e-3):
    return (f(z + h, t) - 2 * f(z, t) + f(z - h, t)) / h**2

def segunda_t(f, z, t, h=1e-12):
    return (f(z, t + h) - 2 * f(z, t) + f(z, t - h)) / h**2

def pulso(u):
    return math.exp(-u**2)

hacia_mas = lambda z, t: pulso(z - C0 * t)
hacia_menos = lambda z, t: pulso(z + C0 * t)
demasiado_lento = lambda z, t: pulso(z - 0.5 * C0 * t)

z, t = 0.7, 2e-9            # un punto a 0,7 m, a los 2 ns
for onda in (hacia_mas, hacia_menos, demasiado_lento):
    print(round(segunda_t(onda, z, t) / C0**2 / segunda_z(onda, z, t), 4))
# 1.0 · 1.0 · 0.25
print(round(segunda_t(hacia_mas, z, t) / C0**2 / segunda_z(hacia_mas, z, t), 4))  # => 1.0
```

Las dos que viajan a c dan un cociente de 1: cumplen la ecuación. La que viaja a la mitad de velocidad da 0,25 (el cuadrado de 1/2): no es una solución, por mucho que su forma sea la misma. La ecuación de onda no impone una forma, impone una **velocidad**.

La consecuencia es enorme. Un pulso de cualquier forma (un flanco digital, una ráfaga de radar, una nota de una emisora) viaja por el vacío sin deformarse, a c, porque todas las frecuencias van a la misma velocidad. En un material no será así (capítulo 21): cada frecuencia irá a una velocidad distinta y el pulso se deformará, la **dispersión**.

!!! nota "Ley y aproximación"
    La ecuación de onda en el vacío es una consecuencia exacta de las ecuaciones de Maxwell, que son leyes: no hay ninguna aproximación en lo que llevas de capítulo. Lo que sí es una idealización es la **onda plana** que viene ahora: una onda cuyos campos son iguales en planos infinitos. Ninguna antena real la crea, pero lejos de ella (a muchas longitudes de onda, capítulo 26), en una región pequeña, la onda esférica que sale de la antena es indistinguible de una plana.

## La onda plana y la impedancia del vacío

Vuelve a las dos ecuaciones acopladas con una onda que viaja hacia +z: Ex = f(z − c·t). ¿Cuánto vale By? La primera ecuación, ∂By/∂t = −∂Ex/∂z, se cumple con By = f(z − c·t)/c (compruébalo: la derivada respecto a t de f(z − c·t) es −c·f′, y respecto a z es f′). Así que en una onda plana:

- **E** y **B** son **perpendiculares** entre sí y a la dirección de propagación: **E** según **x̂**, **B** según **ŷ**, la onda hacia **ẑ**. Una onda así se llama **transversal**; las ecuaciones de la divergencia impiden que tenga componentes en la dirección en que viaja.
- Van **en fase**: donde **E** es máximo, **B** también.
- Sus módulos guardan una proporción fija: **E = c·B**.
- El sentido de **E**×**B** es el de la propagación (**x̂**×**ŷ** = **ẑ**). Si la onda viajara hacia −z, By cambiaría de signo.

Si en lugar de **B** usas la intensidad de campo magnético **H** = **B**/μ0, el cociente entre los dos campos tiene unidades de V/m entre A/m, es decir, de ohmios:

E/H = μ0·c = √(μ0/ε0) = η0

Es la **impedancia del vacío**, η0:

```python
ETA0 = math.sqrt(MU0 / EPS0)
print(round(ETA0, 3))  # => 376.73
print(round(120 * math.pi, 2))  # => 376.99
```

Unos 376,73 Ω. Durante décadas se escribió como 120π Ω, porque con μ0 = 4π·10⁻⁷ exacto y c ≈ 3·10⁸ m/s sale justo eso; hoy la diferencia (0,07 %) es la de redondear c a 3·10⁸. No es una resistencia: en el vacío no se disipa nada. Es la relación entre **E** y **H** en una onda que viaja, igual que la impedancia característica Z0 de una línea es la relación entre la tensión y la corriente de la onda que la recorre (capítulo 12 de *Diseño de placas*). La analogía es exacta, no solo una imagen: el capítulo 22 la usará para las reflexiones y el 23 la deducirá desde los campos.

Comprueba con diferencias finitas que la pareja Ex = E0·cos(ω·t − k·z), By = (E0/c)·cos(ω·t − k·z) cumple las dos ecuaciones de Faraday y Ampère-Maxwell, y que con otra proporción no:

```python
F = 100e6                     # 100 MHz, la radio FM
W = 2 * math.pi * F
K = W / C0                    # número de onda: radianes por metro
E0 = 1.0                      # 1 V/m

def ex(z, t):
    return E0 * math.cos(W * t - K * z)

def by(z, t, proporcion=1 / C0):
    return E0 * proporcion * math.cos(W * t - K * z)

def d_dz(f, z, t, h=1e-4):
    return (f(z + h, t) - f(z - h, t)) / (2 * h)

def d_dt(f, z, t, h=1e-13):
    return (f(z, t + h) - f(z, t - h)) / (2 * h)

z, t = 0.4, 3.1e-9
faraday = d_dz(ex, z, t) / -d_dt(by, z, t)
ampere = d_dz(by, z, t) / (-MU0 * EPS0 * d_dt(ex, z, t))
print(round(faraday, 6), round(ampere, 6))  # => 1.0 1.0
mal = lambda z, t: by(z, t, proporcion=2 / C0)
print(round(d_dz(mal, z, t) / (-MU0 * EPS0 * d_dt(ex, z, t)), 3))  # => 2.0
```

Con B = E/c las dos leyes se cumplen a la vez; con el doble de campo magnético, Faraday no se cumpliría y Ampère tampoco (sale 2, no 1). En una onda plana en el vacío, la proporción entre los dos campos no es libre.

![Dibujo en perspectiva de una onda plana senoidal que viaja hacia la derecha, a lo largo del eje z. El campo eléctrico E, en azul, oscila en el plano vertical (dirección x): una senoide con flechas verticales que salen del eje z cada pocos milímetros de dibujo. El campo magnético B, en amarillo, oscila en el plano horizontal (dirección y, dibujada en perspectiva hacia atrás): otra senoide en fase con la primera, con sus flechas. La flecha del eje z marca la dirección de propagación, que es la de E por B. Una llave entre dos crestas de E marca la longitud de onda λ.](figures/20-plane-wave.svg "Una onda plana en un instante: E y B perpendiculares, en fase y perpendiculares a la dirección en que viaja")

## La energía viaja con la onda

El teorema de Poynting (capítulo 18) dice que la energía electromagnética fluye con la densidad **S** = **E**×**H**, en W/m². En la onda plana, **E**×**H** apunta en la dirección de propagación: la onda lleva energía consigo. Y la energía guardada en cada metro cúbico se reparte a partes iguales entre el campo eléctrico (ε0·E²/2) y el magnético (B²/(2μ0)), porque con B = E/c las dos expresiones coinciden.

Para una onda senoidal de amplitud E0, el valor medio de S a lo largo de un ciclo es E0²/(2·η0): el factor 1/2 es el valor medio de un coseno al cuadrado, el mismo que hace que la potencia media en una resistencia sea V²/(2R) con la tensión de pico (capítulo 24 de *Circuitos*). Con un dato conocido, la luz del Sol fuera de la atmósfera, unos 1361 W/m² (la irradiancia solar total nominal que fijó la Unión Astronómica Internacional en su resolución B3 de 2015), puedes calcular los campos de la luz solar como si fuera una onda senoidal de una sola frecuencia, que no lo es, pero da el orden de magnitud:

```python
S_SOL = 1361                  # W/m², irradiancia solar total nominal (UAI, 2015)
e_pico = math.sqrt(2 * ETA0 * S_SOL)
h_pico = e_pico / ETA0
b_pico = MU0 * h_pico
print(round(e_pico), "V/m")  # => 1013 V/m
print(round(h_pico, 2), "A/m;", round(b_pico * 1e6, 2), "µT")  # => 2.69 A/m; 3.38 µT
u_e = EPS0 * e_pico**2 / 2
u_b = b_pico**2 / (2 * MU0)
print(round(u_e / u_b, 9))  # => 1.0
print(round((u_e + u_b) / 2 * C0, 1), "W/m²")  # => 1361.0 W/m²
```

Unos 1000 V/m y unos 3 µT de pico. La última línea cierra el círculo: la energía media por metro cúbico (la mitad de la de pico, porque el coseno al cuadrado vale 1/2 de media) por la velocidad a la que avanza es la potencia por metro cuadrado. La energía de la onda viaja a c.

## Ondas senoidales: fasores en el espacio

La solución de d'Alembert vale para cualquier forma, pero casi siempre interesa una senoide, porque Fourier (capítulos 4 y 5 de *Señales y control*) permite escribir cualquier señal como suma de senoides, y en un medio lineal cada una viaja a su aire. Una onda senoidal que viaja hacia +z es:

Ex(z, t) = E0·cos(ω·t − k·z)

En un punto fijo, oscila con la pulsación ω = 2π·f. En un instante fijo, es una senoide en el espacio que se repite cada **longitud de onda** λ, la distancia en que el argumento k·z avanza 2π: k·λ = 2π. El **número de onda** k = 2π/λ es a la distancia lo que ω es al tiempo: cuántos radianes de fase acumula la onda por metro. Y como la forma avanza a c, la relación entre las dos es k = ω/c, es decir, λ = c/f:

```python
for nombre, f in [("red eléctrica", 50), ("buck de Potencia", 100e3), ("cristal del ATmega", 16e6),
                  ("radio FM", 100e6), ("wifi", 2.45e9)]:
    lam = C0 / f
    print(f"{nombre:>20}: λ = {lam:.4g} m, k = {2 * math.pi / lam:.3g} rad/m")
print(round(C0 / 50 / 1e3), "km a 50 Hz")  # => 5996 km a 50 Hz
print(round(C0 / 2.45e9 * 100, 2), "cm a 2,45 GHz")  # => 12.24 cm a 2,45 GHz
```

```text
       red eléctrica: λ = 5.996e+06 m, k = 1.05e-06 rad/m
    buck de Potencia: λ = 2998 m, k = 0.0021 rad/m
  cristal del ATmega: λ = 18.74 m, k = 0.335 rad/m
            radio FM: λ = 2.998 m, k = 2.1 rad/m
                wifi: λ = 0.1224 m, k = 51.3 rad/m
```

En *Circuitos* (capítulo 21) un **fasor** era un número complejo que guardaba la amplitud y la fase de una senoide en el tiempo: v(t) = Re{V·e^(jωt)}. Con una onda, la fase depende además del sitio, y el fasor pasa a ser una función de la posición: Ex(z) = E0·e^(−jkz), de modo que Ex(z, t) = Re{E0·e^(−jkz)·e^(jωt)}. El factor e^(−jkz) es un giro: cada metro que avanzas hacia +z, el fasor se retrasa k radianes. A un cuarto de longitud de onda, 90°; a media, 180°:

```python
import cmath

def fasor(z, e0=1.0, k=K):
    return e0 * cmath.exp(-1j * k * z)

lam = C0 / F
for frac in (0, 0.25, 0.5, 1):
    print(frac, round(math.degrees(cmath.phase(fasor(frac * lam)))))
# 0 0 · 0.25 −90 · 0.5 −180 · 1 0
print(round(math.degrees(cmath.phase(fasor(lam / 4)))))  # => -90
```

Con fasores, las derivadas se vuelven multiplicaciones (capítulo 21 de *Circuitos*): ∂/∂t es multiplicar por jω, y ∂/∂z, en una onda que viaja hacia +z, multiplicar por −jk. La ecuación de onda se convierte entonces en una ecuación algebraica, la **ecuación de Helmholtz**: (−jk)²·Ex = μ0ε0·(jω)²·Ex, es decir, k² = ω²·μ0ε0. Es la misma información, k = ω/c, pero en el formato que se usará en los capítulos siguientes: cuando el medio tenga pérdidas (capítulo 21), k saldrá complejo y la onda se atenuará al avanzar.

La velocidad c con la que avanza un punto de fase constante (una cresta, por ejemplo) se llama **velocidad de fase**, vf = ω/k. En el vacío coincide con la velocidad a la que viaja la energía o un pulso, pero no siempre es así: en una guía de onda (capítulo 24) la velocidad de fase supera a c, sin que nada físico vaya más rápido que la luz.

## Polarización

Una onda que viaja hacia +z puede llevar su campo eléctrico en cualquier dirección del plano xy, y en general lleva las dos componentes a la vez, cada una con su amplitud y su fase. En fasores, **E** = (Ex·**x̂** + Ey·**ŷ**)·e^(−jkz), con Ex y Ey complejos. La **polarización** describe qué dibuja la punta de **E** en un plano fijo a lo largo de un ciclo:

- **Lineal**: Ex y Ey están en fase (o en oposición). La punta va y viene por un segmento. Una antena de hilo vertical radia en polarización lineal vertical.
- **Circular**: las dos componentes tienen el mismo módulo y están desfasadas 90°. La punta recorre un círculo, una vuelta por ciclo, con **E** de módulo constante que gira.
- **Elíptica**: el caso general. La punta recorre una elipse; las otras dos son casos particulares.

El sentido de giro hay que fijarlo con un convenio, porque depende de desde dónde se mire. Este libro usa el del IEEE (norma 145): la onda es **circular a derechas** si, con el pulgar derecho en la dirección de propagación, los dedos se curvan en el sentido en que gira **E**. Con la onda hacia +z y el convenio e^(jωt), **E** = E0·(**x̂** − j·**ŷ**) es circular a derechas: en t = 0 apunta según **x̂** y un cuarto de periodo después, según **ŷ**. Las señales de GPS van en circular a derechas (lo fija su especificación de interfaz, IS-GPS-200), y por eso una antena de GPS es casi siempre un parche o una hélice que la recibe así. En óptica se usa a menudo el convenio contrario: comprueba siempre cuál usa cada texto.

Para clasificar una polarización basta con muestrear la punta a lo largo de un periodo y mirar dos cosas: la **relación axial** (eje mayor entre eje menor de la elipse; 1 si es circular, infinita si es lineal) y el signo de Ex·dEy/dt − Ey·dEx/dt (la componente z del producto vectorial entre **E** y su derivada, positiva si gira de x hacia y, que con la onda hacia +z es a derechas):

```python
def polarizacion(ex, ey, muestras=720):
    """Relación axial y sentido de la onda (Ex x̂ + Ey ŷ) e^(jωt) que viaja hacia +z."""
    puntas = []
    for n in range(muestras):
        giro = cmath.exp(1j * 2 * math.pi * n / muestras)
        puntas.append(((ex * giro).real, (ey * giro).real))
    radios = [math.hypot(x, y) for x, y in puntas]
    axial = max(radios) / min(radios) if min(radios) > 1e-12 else math.inf
    (x0, y0), (x1, y1) = puntas[0], puntas[1]
    giro_z = x0 * y1 - y0 * x1
    sentido = "lineal" if axial > 1e6 else ("derechas" if giro_z > 0 else "izquierdas")
    return round(axial, 2), sentido

print(polarizacion(1, 0))  # => (inf, 'lineal')
print(polarizacion(1, 1))  # => (inf, 'lineal')
print(polarizacion(1, -1j))  # => (1.0, 'derechas')
print(polarizacion(1, 1j))  # => (1.0, 'izquierdas')
print(polarizacion(1, 0.5 * cmath.exp(-1j * math.pi / 4)))  # => (3.23, 'derechas')
```

La lineal a 45° (Ex = Ey) es lineal aunque tenga dos componentes: lo que importa es la fase entre ellas. Y cualquier polarización se puede escribir como suma de dos circulares de sentidos opuestos, o de dos lineales perpendiculares: son dos bases distintas para la misma cosa, como las coordenadas cartesianas y las polares.

![Tres viñetas, una al lado de otra, con la trayectoria que dibuja la punta del campo eléctrico en un plano perpendicular a la propagación, que sale del papel hacia el lector. En las tres, en amarillo, el vector E en instantes separados un cuarto de periodo. A la izquierda, polarización lineal a 45 grados: la punta va y viene por un segmento inclinado, y E apunta hacia arriba a la derecha, se anula y apunta hacia abajo a la izquierda. En el centro, polarización circular a derechas: un círculo recorrido en sentido antihorario visto desde el lector que recibe la onda, con E apuntando sucesivamente según x, y, −x y −y. A la derecha, polarización elíptica con relación axial 3,23: una elipse inclinada unos 20 grados, recorrida en el mismo sentido que la circular. Debajo de cada viñeta, los fasores Ex y Ey que la producen: 1 y 1, 1 y −j, 1 y 0,5 con un retraso de 45 grados.](figures/20-polarization.svg "Lo que dibuja la punta de E en un plano fijo: lineal, circular y elíptica")

¿Para qué sirve saberlo? Una antena recibe solo la parte de la onda que coincide con su propia polarización (capítulo 27). Una antena lineal vertical no ve nada de una onda lineal horizontal, y recibe la mitad de la potencia de una circular, sea cual sea su orientación. Por eso los satélites usan polarización circular: la orientación del satélite respecto al receptor cambia sin parar, y la circular no sufre por ello. El capítulo 22 verá otra consecuencia: al reflejarse en un vidrio o en el agua, las dos polarizaciones lineales se reflejan de forma distinta, y por eso unas gafas polarizadas quitan los reflejos.

## El espectro

La ecuación de onda no tiene ninguna frecuencia preferida: todas las ondas electromagnéticas son la misma física a distinta escala. Lo que cambia con la frecuencia es cómo interactúan con la materia, porque la energía de un **fotón**, el cuanto de energía de la onda, es E = h·f, con la constante de Planck h = 6,62607015·10⁻³⁴ J·s (exacta desde 2019). Una molécula o un átomo solo absorbe un fotón si su energía coincide con alguna de las transiciones que tiene disponibles; por debajo de unos 10 eV (el orden de la energía de ionización de átomos y moléculas: 13,6 eV la del hidrógeno), un fotón no puede arrancar electrones, por intensa que sea la onda:

```python
H = 6.62607015e-34            # J·s, exacta
E_CHARGE = 1.602176634e-19    # C, exacta

def foton_ev(f):
    return H * f / E_CHARGE

for nombre, f in [("50 Hz", 50), ("wifi", 2.45e9), ("verde, 550 nm", C0 / 550e-9),
                  ("ultravioleta, 100 nm", C0 / 100e-9)]:
    print(f"{nombre:>22}: {foton_ev(f):.3g} eV")
print(round(foton_ev(C0 / 550e-9), 2))  # => 2.25
```

```text
                 50 Hz: 2.07e-13 eV
                  wifi: 1.01e-05 eV
         verde, 550 nm: 2.25 eV
  ultravioleta, 100 nm: 12.4 eV
```

Un fotón de wifi tiene unas cien mil veces menos energía de la que hace falta para romper un enlace químico; la radiación de radiofrecuencia calienta (agita moléculas, como en un microondas), pero no ioniza. A partir del ultravioleta lejano, cada fotón puede ionizar, y eso es lo que separa la radiación **ionizante** (ultravioleta lejano, rayos X, gamma) de la que no lo es.

Por debajo del infrarrojo, la Unión Internacional de Telecomunicaciones (UIT, en su recomendación UIT-R V.431) divide el espectro de radio en bandas por décadas: VLF de 3 a 30 kHz, LF de 30 a 300 kHz, MF de 300 kHz a 3 MHz, HF de 3 a 30 MHz, VHF de 30 a 300 MHz, UHF de 300 MHz a 3 GHz, SHF de 3 a 30 GHz y EHF de 30 a 300 GHz. La luz visible ocupa una franja estrecha, de unos 380 a 780 nm (unos 385 a 790 THz).

![Espectro electromagnético en una escala logarítmica de frecuencia, de 1 Hz a 10²⁰ Hz, con la longitud de onda correspondiente debajo, de 300.000 km a 3 pm. Encima del eje, franjas con nombre: radio, que llega hasta 300 GHz y se divide en las bandas de la UIT de VLF a EHF; infrarrojo, de 300 GHz a 385 THz; visible, una franja estrecha hasta unos 790 THz; ultravioleta; rayos X, y rayos gamma. Debajo del eje, marcas de ejemplos: la red de 50 Hz, el buck de 100 kHz, la radio FM a 100 MHz, el wifi a 2,45 GHz, la luz verde de 550 nm y los rayos X médicos. Una línea vertical discontinua hacia 2,4·10¹⁵ Hz, en el ultravioleta, marca dónde un fotón alcanza los 10 eV y empieza a ionizar.](figures/20-spectrum.svg "El espectro electromagnético: la misma ecuación de onda a frecuencias que cubren veinte décadas")

## Cuándo un circuito deja de ser un circuito

Ahora puedes precisar lo que el capítulo 1 dejó dicho en palabras. La teoría de circuitos supone que la tensión y la corriente cambian a la vez en todo el circuito, es decir, que la señal tarda un tiempo despreciable en recorrerlo. Con una onda que avanza k radianes por metro, un circuito de tamaño ℓ tiene entre sus extremos un desfase de k·ℓ = 2π·ℓ/λ. Si ese desfase es pequeño, todo el circuito oscila «a la vez»; si no lo es, unos puntos van adelantados respecto a otros y las leyes de Kirchhoff dejan de cumplirse. La regla práctica habitual pone la frontera en ℓ < λ/10, que es un desfase de 36°:

```python
def desfase_grados(longitud, f, v=C0):
    return math.degrees(2 * math.pi * longitud * f / v)

print(round(desfase_grados(0.10, 16e6), 2), "grados en 10 cm a 16 MHz")  # => 1.92 grados en 10 cm a 16 MHz
print(round(desfase_grados(0.10, 1e9), 1), "grados en 10 cm a 1 GHz")  # => 120.1 grados en 10 cm a 1 GHz
print(round(desfase_grados(300e3, 50), 1), "grados en 300 km a 50 Hz")  # => 18.0 grados en 300 km a 50 Hz
```

Una placa de 10 cm es un circuito perfecto a 16 MHz y no lo es en absoluto a 1 GHz. Y una línea eléctrica de 300 km ya acumula 18° a 50 Hz, por eso los sistemas eléctricos de potencia modelan las líneas largas como líneas de transmisión (capítulo 6 de *Sistemas eléctricos de potencia*). Con señales digitales, la frecuencia de reloj engaña: lo que cuenta es el espectro de los flancos, y por eso *Diseño de placas* (capítulo 12) plantea la misma frontera con el tiempo de subida en lugar de con la frecuencia. Las dos reglas son la misma: λ/10 a la frecuencia más alta que importa es, más o menos, el retardo de tr/6 de allí.

## Con el ordenador

Todo lo del capítulo se ha hecho en una dimensión. Vamos a comprobar con el cálculo vectorial completo, en tres dimensiones, que una onda plana que viaja en una dirección cualquiera **n̂** cumple las cuatro ecuaciones de Maxwell. La onda es **E** = E0·**ê**·cos(ω·t − k·**n̂**·**r**) y **B** = (1/c)·**n̂**×**E**, con **ê** perpendicular a **n̂**. Cada operador se calcula con diferencias centradas, como en el capítulo 3 (allí está el porqué de cada fórmula):

```python
def suma(a, b, s=1.0):
    return tuple(x + s * y for x, y in zip(a, b))

def escala(a, s):
    return tuple(s * x for x in a)

def punto(a, b):
    return sum(x * y for x, y in zip(a, b))

def cruz(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])

def parcial(campo, r, t, eje, h=1e-4):
    """Derivada parcial de un campo vectorial respecto a x, y o z (eje 0, 1 o 2)."""
    paso = tuple(h if i == eje else 0.0 for i in range(3))
    return escala(suma(campo(suma(r, paso), t), campo(suma(r, paso, -1), t), -1), 1 / (2 * h))

def rotacional(campo, r, t):
    d = [parcial(campo, r, t, eje) for eje in range(3)]   # d[j][i] = ∂Fi/∂xj
    return (d[1][2] - d[2][1], d[2][0] - d[0][2], d[0][1] - d[1][0])

def divergencia(campo, r, t):
    return sum(parcial(campo, r, t, eje)[eje] for eje in range(3))

def d_dt_vec(campo, r, t, h=1e-13):
    return escala(suma(campo(r, t + h), campo(r, t - h), -1), 1 / (2 * h))
```

Ahora, una onda de 100 MHz que viaja en diagonal, con **n̂** = (1, 1, 0)/√2 y el campo eléctrico según **ẑ**:

```python
N = (1 / math.sqrt(2), 1 / math.sqrt(2), 0.0)
E_DIR = (0.0, 0.0, 1.0)

def campo_e(r, t):
    return escala(E_DIR, E0 * math.cos(W * t - K * punto(N, r)))

def campo_b(r, t):
    return escala(cruz(N, campo_e(r, t)), 1 / C0)

def maxwell(r, t):
    """Residuo relativo de Faraday y de Ampère-Maxwell, y las dos divergencias."""
    rot_e, db_dt = rotacional(campo_e, r, t), d_dt_vec(campo_b, r, t)
    rot_b, de_dt = rotacional(campo_b, r, t), d_dt_vec(campo_e, r, t)
    faraday = math.dist(rot_e, escala(db_dt, -1)) / math.hypot(*rot_e)
    ampere = math.dist(rot_b, escala(de_dt, MU0 * EPS0)) / math.hypot(*rot_b)
    return faraday, ampere, divergencia(campo_e, r, t), divergencia(campo_b, r, t)

r, t = (0.3, -0.2, 0.5), 1.7e-9
faraday, ampere, div_e, div_b = maxwell(r, t)
print(faraday < 1e-5, ampere < 1e-5)  # => True True
print(abs(div_e) < 1e-6, abs(div_b) < 1e-14)  # => True True
```

Las cuatro ecuaciones se cumplen hasta el error de las diferencias finitas. Prueba a cambiar **E_DIR** por (1, 0, 0), que ya no es perpendicular a **n̂**: la divergencia de **E** deja de ser cero, y ese campo necesitaría cargas donde no las hay. Es la forma numérica de ver que una onda en el vacío es transversal.

```python
E_DIR = (1.0, 0.0, 0.0)
print(abs(maxwell(r, t)[2]) > 1)  # => True
E_DIR = (0.0, 0.0, 1.0)
```

El capítulo 25 da el paso siguiente: en lugar de comprobar una solución conocida, resolver las ecuaciones de Faraday y de Ampère-Maxwell paso a paso en una rejilla, con el método FDTD, y ver nacer, viajar y rebotar la onda.

## Resumen

- En el vacío, Faraday y Ampère-Maxwell se alimentan mutuamente: un **B** que cambia crea un **E** y un **E** que cambia crea un **B**. Sin la corriente de desplazamiento no habría ondas.
- De las dos ecuaciones acopladas sale la **ecuación de onda**, ∂²E/∂z² = μ0ε0·∂²E/∂t², exacta en el vacío. Cualquier forma f(z − c·t) la cumple: la ecuación impone la velocidad, c = 1/√(μ0ε0), no la forma.
- Desde 2019, c es exacta y μ0 y ε0 se miden; las tres cuadran entre sí en todas sus cifras.
- En una **onda plana**, **E**, **B** y la dirección de propagación son perpendiculares entre sí, **E** y **B** van en fase, E = c·B y E/H = η0 = √(μ0/ε0) ≈ 376,73 Ω, la **impedancia del vacío**, que no disipa nada.
- La onda lleva energía: S = **E**×**H**, de media E0²/(2·η0) en una senoide, repartida a partes iguales entre el campo eléctrico y el magnético.
- Con fasores, la onda es E0·e^(−jkz), con k = ω/c = 2π/λ; las derivadas se vuelven multiplicaciones por jω y −jk.
- La **polarización** es la figura que dibuja **E** en un plano fijo: lineal, circular o elíptica, según la fase y la amplitud de sus dos componentes. Circular a derechas, con el convenio del IEEE, es **x̂** − j**ŷ** para una onda hacia +z.
- El espectro cubre veinte décadas con la misma física; lo que cambia es la energía del fotón, h·f, que separa la radiación ionizante (por encima de unos 10 eV) de la que no lo es.
- Un circuito sigue siendo un circuito mientras su tamaño sea mucho menor que λ (λ/10, 36° de desfase).

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero dice que, si la luz es una onda de E y de B, en una onda plana el campo magnético «llega un poco después» que el eléctrico, porque lo crea al cambiar. ¿Tiene razón?</summary>

No. En una onda plana que viaja, **E** y **B** van en fase: donde uno es máximo, el otro también. La idea de que uno «crea» al otro con retraso confunde una relación entre derivadas con una secuencia en el tiempo. Faraday dice que el ritmo al que cambia **B** en un punto es la pendiente de **E** en el espacio (∂By/∂t = −∂Ex/∂z), y en una onda que viaja, la pendiente de **E** en el espacio es proporcional al ritmo al que cambia **E** en el tiempo (las dos salen de la misma f(z − c·t)). Así que los dos campos suben y bajan a la vez. Compruébalo con las funciones del capítulo: en el punto y el instante que quieras, Ex·c y By son iguales.

```python
print(round(ex(0.4, 3.1e-9) / (C0 * by(0.4, 3.1e-9)), 9))  # => 1.0
```

Donde sí hay un desfase de 90° entre **E** y **B** es en el **campo cercano** de una antena, a menos de una longitud de onda (capítulo 26): allí los campos guardan energía que va y vuelve, como una bobina o un condensador, y no forman todavía una onda que viaja.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula la longitud de onda y el desfase a lo largo de una antena de wifi de 3 cm a 2,45 GHz y de 5,8 GHz. ¿Puede tratarse la antena como un componente concentrado?</summary>

```python
for f in (2.45e9, 5.8e9):
    print(round(C0 / f * 100, 2), "cm;", round(desfase_grados(0.03, f)), "grados")
# 12.24 cm; 88 grados · 5.17 cm; 209 grados
print(round(desfase_grados(0.03, 5.8e9)))  # => 209
```

Con 3 cm, la antena mide un cuarto de onda a 2,45 GHz: es justo el tamaño de un monopolo resonante (capítulo 27). El desfase entre sus extremos, 88°, es enorme: la corriente no es la misma a lo largo de la antena, y eso es precisamente lo que la hace radiar. Una antena es, por definición, algo que no puede tratarse como un componente concentrado; si lo fuera (mucho más corta que λ/10), radiaría muy mal, que es lo que pasa con las pistas cortas de una placa (capítulo 17 de *Diseño de placas*).
</details>

<details class="ej" markdown="1">
<summary>3. El receptor de GPS de una placa usa una antena de parche circular a derechas. Un técnico la sustituye por una antena lineal vertical «porque tiene la misma ganancia». ¿Cuánta señal se pierde? ¿Y si la sustituyera por una circular a izquierdas?</summary>

Una antena recibe la proyección de la onda sobre su propia polarización (capítulo 27). Una onda circular a derechas, **x̂** − j**ŷ**, tiene la mitad de su potencia en cada una de dos polarizaciones lineales perpendiculares, así que una antena lineal, en cualquier orientación perpendicular a la onda, recibe la mitad:

```python
def acoplo(onda, antena):
    """Fracción de potencia que recibe una antena de polarización dada (vectores de Jones)."""
    num = abs(sum(a.conjugate() * o for a, o in zip(antena, onda))) ** 2
    return num / (sum(abs(o) ** 2 for o in onda) * sum(abs(a) ** 2 for a in antena))

rhcp, lhcp, vertical = (1, -1j), (1, 1j), (1, 0)
print(round(10 * math.log10(acoplo(rhcp, vertical)), 2), "dB")  # => -3.01 dB
print(acoplo(rhcp, lhcp) < 1e-30)  # => True
```

Se pierden 3 dB, la mitad de la potencia, que en un receptor de GPS, que trabaja con señales por debajo del ruido, puede ser la diferencia entre tener posición o no. Con una circular a izquierdas, en teoría no se recibiría nada: las dos circulares de sentido contrario son ortogonales. En la práctica, ninguna antena es perfectamente circular y se reciben unos decibelios de lo que se llama **polarización cruzada**, pero la pérdida es de decenas de decibelios. La misma idea explica un problema clásico: el reflejo de una señal circular en una superficie cambia su sentido de giro, y por eso una antena circular rechaza buena parte de los reflejos que una lineal recibiría.
</details>
