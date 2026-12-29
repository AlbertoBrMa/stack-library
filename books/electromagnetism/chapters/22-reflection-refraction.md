# Reflexión y refracción

Una onda que llega a la frontera entre dos medios no puede seguir como si nada: a un lado la relación entre **E** y **H** es η1 y al otro, η2, y los campos tienen que empalmar en la frontera. La única forma de conseguirlo es que una parte de la onda rebote. Es lo que pasa cuando la luz llega a un vidrio, cuando el radar llega a un avión, cuando el wifi llega a una pared, y lo mismo que pasa con la tensión al final de una pista mal terminada (capítulo 13 de *Diseño de placas*): la fórmula del coeficiente de reflexión es la misma, porque la física es la misma.

Este capítulo deduce los **coeficientes de reflexión y de transmisión**, Γ y τ, a partir de las condiciones de contorno; estudia la **onda estacionaria** que se forma delante de un reflector y la **relación de onda estacionaria** (ROE); resuelve una capa entre dos medios, que es el **antirreflejo** de las gafas y el **transformador de cuarto de onda** de las líneas; pasa a la incidencia oblicua, con la **ley de Snell**, las **fórmulas de Fresnel**, el **ángulo de Brewster** y la **reflexión total**, que es la base de la fibra óptica (capítulo 24). En la mesa medirás el ángulo de Brewster de un vidrio con la luz polarizada de una pantalla. El simulador del capítulo 25 comprobará con FDTD los coeficientes de este capítulo.

## Las condiciones de contorno con ondas

Las condiciones de contorno son las de los capítulos 8 y 14, ahora con campos que cambian. En la superficie entre dos medios sin cargas ni corrientes superficiales:

- La **componente tangencial de E** es la misma a los dos lados: Faraday en un rectángulo muy estrecho que cruza la frontera, cuyo flujo de **B** es nulo porque no tiene área.
- La **componente tangencial de H** es la misma a los dos lados: Ampère-Maxwell en el mismo rectángulo, que no encierra corriente (salvo la superficial de un conductor perfecto) ni flujo de **D**.
- Las componentes normales de **D** y de **B** también son continuas, pero en una onda se cumplen solas si se cumplen las dos primeras.

Con un conductor perfecto (σ infinita), dentro no hay campo, y las condiciones dicen que la componente tangencial de **E** es cero en su superficie y que la de **H** salta lo que valga la corriente superficial. El cobre no es perfecto, pero a efectos de reflexión casi (capítulo 21: su impedancia es de miliohmios).

## Incidencia normal

Una onda plana que viaja hacia +z por el medio 1 (impedancia η1) llega perpendicularmente a la frontera, en z = 0, con el medio 2 (impedancia η2). En el medio 1 hay dos ondas, la que llega (Ei) y la reflejada (Er), que viaja hacia −z; en el medio 2, solo la transmitida (Et). Las tres tienen el campo eléctrico según **x̂** y el magnético según **ŷ**. Para la que viaja hacia −z, el campo magnético tiene el signo cambiado (capítulo 20: **E**×**H** apunta en el sentido de propagación), así que en z = 0:

- **E** tangencial continuo: Ei + Er = Et
- **H** tangencial continuo: Ei/η1 − Er/η1 = Et/η2

Dos ecuaciones lineales con dos incógnitas. Su solución define los dos coeficientes que usa el resto del libro, cocientes de **campos eléctricos**:

**Γ = Er/Ei = (η2 − η1)/(η2 + η1)**  y  **τ = Et/Ei = 2·η2/(η2 + η1) = 1 + Γ**

En dieléctricos sin pérdidas y no magnéticos, η = η0/n, y los mismos coeficientes se escriben con los índices de refracción: Γ = (n1 − n2)/(n1 + n2) y τ = 2·n1/(n1 + n2). Si los medios tienen pérdidas, las η son complejas (capítulo 21) y los coeficientes también: tienen módulo y fase.

```python
import cmath
import math

C0 = 299_792_458.0
MU0 = 1.25663706127e-6
EPS0 = 8.8541878188e-12
ETA0 = math.sqrt(MU0 / EPS0)

def coeficientes(eta1, eta2):
    """Γ y τ de campo eléctrico en incidencia normal, del medio 1 al medio 2."""
    return (eta2 - eta1) / (eta2 + eta1), 2 * eta2 / (eta2 + eta1)

def eta_dielectrico(er):
    return ETA0 / math.sqrt(er)

g, t = coeficientes(ETA0, eta_dielectrico(4.0))
print(round(g, 4), round(t, 4))  # => -0.3333 0.6667
g, t = coeficientes(ETA0, eta_dielectrico(1.5**2))
print(round(g, 4), round(t, 4))  # => -0.2 0.8
```

Del aire a un dieléctrico con εr = 4 (n = 2), Γ = −1/3 y τ = 2/3: es el caso que el capítulo 25 simulará con FDTD. Del aire al vidrio (n = 1,5), Γ = −0,2. El signo negativo dice que el campo eléctrico reflejado está en oposición con el incidente: pasa siempre que la onda llega a un medio de menor impedancia (más denso), igual que la tensión reflejada en una línea que termina en una resistencia menor que Z0. Y τ = 0,8 no quiere decir que se pierda el 20 % del campo: hay que mirar las potencias.

### Las potencias

La potencia media que lleva una onda por metro cuadrado es |E|²/(2η) (capítulo 20). La reflejada es entonces |Γ|² veces la incidente y la transmitida, (η1/η2)·|τ|², porque está en otro medio, con otra impedancia. Las dos tienen que sumar 1, porque la frontera no guarda ni disipa nada:

```python
def potencias(eta1, eta2):
    """Fracciones de potencia reflejada y transmitida (medios sin pérdidas)."""
    g, t = coeficientes(eta1, eta2)
    return abs(g) ** 2, eta1 / eta2 * abs(t) ** 2

for er in (4.0, 2.25, 80):
    r, tr = potencias(ETA0, eta_dielectrico(er))
    print(f"εr = {er:5}: R = {r:.4f}, T = {tr:.4f}, suma = {r + tr:.12f}")
print(round(sum(potencias(ETA0, eta_dielectrico(2.25))), 12))  # => 1.0
```

```text
εr =   4.0: R = 0.1111, T = 0.8889, suma = 1.000000000000
εr =  2.25: R = 0.0400, T = 0.9600, suma = 1.000000000000
εr =    80: R = 0.6382, T = 0.3618, suma = 1.000000000000
```

Un vidrio refleja el 4 % de la luz que le llega de frente (una ventana, con dos superficies, algo menos del 8 %), y el agua, a una onda de radio de baja frecuencia (εr ≈ 80), el 64 %. Comprobar que R + T = 1 es la forma de cazar un error de signo en Γ o de factor en τ.

### Contra un metal

Del aire al cobre a 1 GHz, con la impedancia compleja del capítulo 21, η = (1 + j)/(σ·δ):

```python
SIGMA_CU = 5.80e7

def eta_conductor(f, sigma):
    return cmath.sqrt(1j * 2 * math.pi * f * MU0 / sigma)

g, t = coeficientes(ETA0, eta_conductor(1e9, SIGMA_CU))
print(round(abs(g), 6), round(math.degrees(cmath.phase(g)), 3))  # => 0.999956 179.997
print(round((1 - abs(g) ** 2) * 1e6, 1), "ppm absorbidos")  # => 87.6 ppm absorbidos
rs = 1 / (SIGMA_CU * math.sqrt(1 / (math.pi * 1e9 * MU0 * SIGMA_CU)))
print(round(4 * rs / ETA0 * 1e6, 1), "ppm con 4·Rs/η0")  # => 87.6 ppm con 4·Rs/η0
```

El metal refleja el 99,99 % de la potencia con Γ ≈ −1: el campo reflejado anula al incidente en la superficie, como exige un conductor perfecto. Lo poco que entra (88 partes por millón) se disipa en las primeras profundidades de penetración; la tercera línea comprueba la aproximación habitual, 4·Rs/η0, con la resistencia superficial del capítulo 21.

## La onda estacionaria

Delante del reflector, en el medio 1, conviven la onda que llega y la que vuelve. En fasores, con la frontera en z = 0 y z negativa delante de ella:

E(z) = Ei·(e^(−jkz) + Γ·e^(+jkz))

El módulo de E en cada punto depende de si las dos ondas llegan en fase o en oposición, y eso cambia con z porque una viaja hacia un lado y la otra hacia el otro. Saca factor común e^(−jkz) y queda |E(z)| = |Ei|·|1 + Γ·e^(2jkz)|: el segundo término gira dos veces más deprisa que la fase de cada onda, así que el patrón se repite cada **media** longitud de onda. Los máximos valen |Ei|·(1 + |Γ|) y los mínimos, |Ei|·(1 − |Γ|), separados λ/4. Su cociente es la **relación de onda estacionaria**, ROE (en inglés, *VSWR*):

ROE = (1 + |Γ|)/(1 − |Γ|)

```python
def envolvente(z, gamma, k=2 * math.pi):
    """|E(z)|/|Ei| delante de un reflector en z = 0 (z en longitudes de onda si k = 2π)."""
    return abs(1 + gamma * cmath.exp(2j * k * z))

def roe(gamma):
    return math.inf if abs(gamma) >= 1 else (1 + abs(gamma)) / (1 - abs(gamma))

zs = [-n / 400 for n in range(401)]          # un λ delante de la frontera
for nombre, gamma in [("metal", -1.0), ("vidrio", -0.2), ("adaptado", 0.0)]:
    valores = [envolvente(z, gamma) for z in zs]
    print(f"{nombre:>8}: máx {max(valores):.2f}, mín {min(valores):.2f}, ROE {roe(gamma):.2f}")
minimos = [z for z in zs if envolvente(z, -1.0) < 1e-9]
print(minimos)  # => [0.0, -0.5, -1.0]
```

```text
   metal: máx 2.00, mín 0.00, ROE inf
  vidrio: máx 1.20, mín 0.80, ROE 1.50
adaptado: máx 1.00, mín 1.00, ROE 1.00
```

Delante de un metal, el campo eléctrico es nulo en la superficie y cada media longitud de onda, y vale el doble a λ/4 de cada nulo: una **onda estacionaria pura**, cuya energía va y viene entre los nudos sin avanzar. Delante del vidrio, el campo oscila entre 0,8 y 1,2: una onda que viaja con algo de estacionaria encima.

La ROE es la magnitud que mide un medidor de ROE en una emisora o un analizador de redes: dice cuánto refleja una carga sin necesidad de saber dónde está. Con una ROE de 1,5, se refleja el 4 % de la potencia; con 2, el 11 %. La misma información se da a menudo como **pérdida de retorno**, −20·log10|Γ| en decibelios: 14 dB para una ROE de 1,5. El capítulo 23 la usará con las líneas, donde la tensión hace el papel de E.

![Gráfica del módulo del campo eléctrico, relativo al incidente, frente a la distancia a la frontera, de −1,5 longitudes de onda a 0, con la frontera a la derecha dibujada como una pared. En azul, delante de un metal (Γ = −1): una sucesión de arcos que valen 0 en la pared y cada media longitud de onda, y 2 en los puntos intermedios, a −0,25, −0,75 y −1,25 λ. En amarillo, delante de un vidrio (Γ = −0,2): una ondulación suave entre 0,8 y 1,2, con los mínimos en los mismos sitios que los nulos del metal. En gris discontinuo, una línea horizontal en 1: la onda que viaja sin reflejarse.](figures/22-standing-wave.svg "La onda estacionaria delante de un metal y de un vidrio: los mínimos se repiten cada media longitud de onda")

## Una capa entre dos medios

Una lámina de espesor d entre dos medios tiene dos fronteras, y lo que refleja cada una se suma con la fase que le toque. La forma limpia de calcularlo es la de las líneas de transmisión (capítulo 23): la lámina, vista desde el medio 1, se comporta como una impedancia equivalente η_entrada, que sale de transformar la impedancia del medio 3 a través de un tramo de longitud d con impedancia η2:

η_entrada = η2·(η3 + j·η2·tan(β2·d))/(η2 + j·η3·tan(β2·d))

y el coeficiente de reflexión de todo el conjunto es el de la primera frontera con η_entrada en lugar de η2. Dos casos particulares tienen nombre propio:

- Con **d = λ2/2** (media longitud de onda dentro de la lámina), tan(β2·d) = 0 y η_entrada = η3: la lámina no existe. Es el principio del **radomo**, la cúpula que protege una antena de radar: si su espesor es media longitud de onda en su material, es transparente a esa frecuencia.
- Con **d = λ2/4**, tan(β2·d) es infinita y η_entrada = η2²/η3. Si además η2 = √(η1·η3), η_entrada = η1 y no se refleja nada: es el **antirreflejo** de cuarto de onda.

```python
def eta_entrada(eta2, eta3, beta_d):
    t = math.tan(beta_d)
    return eta2 * (eta3 + 1j * eta2 * t) / (eta2 + 1j * eta3 * t)

def reflectancia_capa(n1, n2, n3, d, lam):
    """Fracción de potencia reflejada por una capa de índice n2 y espesor d entre n1 y n3."""
    beta_d = 2 * math.pi * n2 / lam * d
    g, _ = coeficientes(ETA0 / n1, eta_entrada(ETA0 / n2, ETA0 / n3, beta_d))
    return abs(g) ** 2

N_VIDRIO, N_MGF2, LAM0 = 1.52, 1.38, 550e-9
d_cuarto = LAM0 / (4 * N_MGF2)
print(round(d_cuarto * 1e9, 1), "nm de MgF2")  # => 99.6 nm de MgF2
for lam in (450e-9, 550e-9, 650e-9):
    sin_capa = reflectancia_capa(1.0, N_VIDRIO, N_VIDRIO, 0.0, lam)
    con_capa = reflectancia_capa(1.0, N_MGF2, N_VIDRIO, d_cuarto, lam)
    print(f"{lam * 1e9:.0f} nm: {sin_capa * 100:.2f} % sin capa, {con_capa * 100:.2f} % con capa")
print(round(reflectancia_capa(1.0, N_MGF2, N_VIDRIO, d_cuarto, LAM0) * 100, 2))  # => 1.26
```

```text
450 nm: 4.26 % sin capa, 1.62 % con capa
550 nm: 4.26 % sin capa, 1.26 % con capa
650 nm: 4.26 % sin capa, 1.44 % con capa
```

Una capa de fluoruro de magnesio (n ≈ 1,38) de unos 100 nm baja la reflexión de un vidrio óptico típico (n ≈ 1,52) del 4,3 % al 1,3 % en el centro del visible. No llega a cero porque el MgF2 no tiene el índice ideal, √1,52 ≈ 1,23, y fuera de 550 nm la capa ya no mide λ/4: el reflejo violáceo o verdoso de unas gafas es la luz de los extremos del espectro. En una línea, el mismo tramo de λ/4 adapta una carga a otra impedancia (capítulo 23).

## Incidencia oblicua: la ley de Snell

Cuando la onda llega inclinada, con un ángulo θi respecto a la normal, las condiciones de contorno tienen que cumplirse en **todos** los puntos de la frontera a la vez. A lo largo de la frontera, la fase de la onda incidente avanza a razón de k1·sen θi radianes por metro; la de la reflejada, k1·sen θr; la de la transmitida, k2·sen θt. Si no avanzaran igual, los campos empalmarían en un punto y no en el de al lado. De ahí salen las dos leyes de la óptica geométrica:

- **Reflexión**: θr = θi.
- **Refracción** (ley de Snell): k1·sen θi = k2·sen θt, es decir, **n1·sen θi = n2·sen θt**.

Willebrord Snell la encontró midiendo en 1621; aquí sale de una sola idea, que la fase tiene que casar a lo largo de la frontera. Al pasar a un medio más denso (n2 > n1), la onda se acerca a la normal; al salir a uno menos denso, se aleja.

```python
def snell(n1, n2, theta_i):
    """Ángulo de transmisión en radianes, o None si hay reflexión total."""
    s = n1 * math.sin(theta_i) / n2
    return None if s > 1 else math.asin(s)

for grados in (0, 30, 60, 89):
    t = snell(1.0, N_VIDRIO, math.radians(grados))
    print(grados, "->", round(math.degrees(t), 1))
print(round(math.degrees(snell(1.0, N_VIDRIO, math.radians(30))), 1))  # => 19.2
print(snell(N_VIDRIO, 1.0, math.radians(60)))  # => None
```

Del aire al vidrio, por inclinada que llegue la luz, nunca entra con más de 41° (con 89° sale 41,1°). Del vidrio al aire con 60°, Snell pide un seno mayor que 1: no hay onda transmitida. Es la reflexión total, que viene después.

![Esquema de la frontera horizontal entre el aire (n1 = 1, arriba) y un vidrio (n2 = 1,52, abajo, sombreado), con la normal dibujada como línea vertical discontinua. Un rayo azul incidente llega desde arriba a la izquierda con un ángulo θi de 45 grados respecto a la normal. Desde el punto de incidencia salen un rayo reflejado, también azul pero más fino, hacia arriba a la derecha con el mismo ángulo θr = θi, y un rayo transmitido, amarillo, hacia abajo a la derecha, más cerca de la normal, con θt = 27,7 grados. Junto a cada rayo, un arco marca su ángulo. Arriba a la derecha, los valores (θi = θr = 45°, θt = 27,7°) y, abajo, la ley de Snell: n1·sen θi = n2·sen θt.](figures/22-snell.svg "Reflexión y refracción en la frontera entre el aire y un vidrio")

## Las fórmulas de Fresnel

¿Cuánto se refleja con incidencia oblicua? Depende de la polarización, porque las condiciones de contorno tratan distinto a la componente de **E** paralela a la frontera y a la que la cruza. Se separan dos casos, y cualquier onda es una combinación de los dos:

- **Polarización s** (de *senkrecht*, perpendicular en alemán; también TE, transversal eléctrica): **E** perpendicular al plano de incidencia, el que forman el rayo y la normal. **E** es paralelo a la frontera.
- **Polarización p** (paralela; también TM, transversal magnética): **E** dentro del plano de incidencia. Es **H** el que es paralelo a la frontera.

Repitiendo la cuenta de la incidencia normal con las componentes tangenciales, que ahora llevan cosenos, salen las **fórmulas de Fresnel** (Augustin Fresnel, 1823). Este libro usa el convenio en el que los dos coeficientes de reflexión se reducen al Γ de la incidencia normal cuando θi = 0:

- Γs = (η2·cos θi − η1·cos θt)/(η2·cos θi + η1·cos θt),  τs = 2·η2·cos θi/(η2·cos θi + η1·cos θt)
- Γp = (η2·cos θt − η1·cos θi)/(η2·cos θt + η1·cos θi),  τp = 2·η2·cos θi/(η2·cos θt + η1·cos θi)

Con η = η0/n, en función de los índices: Γs = (n1·cos θi − n2·cos θt)/(n1·cos θi + n2·cos θt) y Γp = (n1·cos θt − n2·cos θi)/(n1·cos θt + n2·cos θi). Otros textos (sobre todo de óptica) cambian el signo de Γp; la reflectancia |Γp|² es la misma con cualquier convenio. Hay una forma de recordarlas sin memorizar: es la fórmula de la incidencia normal con una **impedancia de onda** distinta para cada polarización, η/cos θ para s y η·cos θ para p, que es la relación entre las componentes tangenciales de **E** y de **H**.

```python
def fresnel(n1, n2, theta_i):
    """Γs, Γp, τs, τp (campo eléctrico) con el convenio de Γs = Γp en incidencia normal."""
    s = n1 * math.sin(theta_i) / n2
    cos_t = cmath.sqrt(1 - s**2)          # imaginario puro si hay reflexión total
    cos_i = math.cos(theta_i)
    e1, e2 = ETA0 / n1, ETA0 / n2
    gs = (e2 * cos_i - e1 * cos_t) / (e2 * cos_i + e1 * cos_t)
    gp = (e2 * cos_t - e1 * cos_i) / (e2 * cos_t + e1 * cos_i)
    ts = 2 * e2 * cos_i / (e2 * cos_i + e1 * cos_t)
    tp = 2 * e2 * cos_i / (e2 * cos_t + e1 * cos_i)
    return gs, gp, ts, tp

def balance(n1, n2, theta_i):
    """R + T de cada polarización: la potencia transmitida lleva el factor de las áreas."""
    gs, gp, ts, tp = fresnel(n1, n2, theta_i)
    cos_t = math.cos(snell(n1, n2, theta_i))
    factor = (n2 * cos_t) / (n1 * math.cos(theta_i))
    return abs(gs) ** 2 + factor * abs(ts) ** 2, abs(gp) ** 2 + factor * abs(tp) ** 2

gs, gp, _, _ = fresnel(1.0, 1.5, 0.0)
print(round(gs.real, 4), round(gp.real, 4))  # => -0.2 -0.2
print([round(x, 12) for x in balance(1.0, N_VIDRIO, math.radians(50))])  # => [1.0, 1.0]
gs, gp, _, _ = fresnel(1.0, N_VIDRIO, math.radians(45))
print(round(abs(gs) ** 2, 4), round(abs(gp) ** 2, 4))  # => 0.0967 0.0094
```

El factor de la potencia transmitida, n2·cos θt/(n1·cos θi), tiene dos partes: la de las impedancias (como en la incidencia normal) y la de los cosenos, porque un haz inclinado ilumina un área de la frontera mayor que su sección, y el haz transmitido tiene otra inclinación. Con él, R + T = 1 en las dos polarizaciones. A 45°, el vidrio refleja casi el 10 % de la luz s y menos del 1 % de la p: la reflexión polariza.

![Dos gráficas, una encima de otra, de la reflectancia (fracción de potencia reflejada, de 0 a 1) frente al ángulo de incidencia, de 0 a 90 grados. Arriba, del aire a un vidrio de n = 1,52: la curva s, azul, sube desde 0,043 en incidencia normal hasta 1 a 90 grados; la curva p, amarilla, baja desde 0,043 hasta cero exacto en el ángulo de Brewster, 56,7 grados, marcado con una línea vertical, y luego sube hasta 1. Abajo, del vidrio al aire: las dos curvas parten de 0,043; la p se anula en el ángulo de Brewster interno, 33,3 grados; las dos suben bruscamente hasta 1 en el ángulo crítico, 41,1 grados, y a partir de ahí, en una zona sombreada rotulada reflexión total, valen 1.](figures/22-fresnel.svg "Reflectancia de un vidrio en las dos polarizaciones: el ángulo de Brewster y la reflexión total")

## El ángulo de Brewster

La curva p de la figura toca el cero. Hay un ángulo en el que la luz polarizada p **no se refleja nada**: el **ángulo de Brewster**, θB (David Brewster, 1815). Sale de anular el numerador de Γp: n1·cos θt = n2·cos θi, que junto con Snell da

tan θB = n2/n1

En ese ángulo, el rayo reflejado y el transmitido forman 90°, y eso lo explica: la onda reflejada la radian los dipolos del material, que oscilan según el campo transmitido; en polarización p, esa dirección coincide con la del rayo reflejado, y un dipolo no radia a lo largo de su eje (capítulo 26).

```python
def brewster(n1, n2):
    return math.degrees(math.atan(n2 / n1))

print(round(brewster(1.0, N_VIDRIO), 1), round(brewster(1.0, 1.33), 1))  # => 56.7 53.1
theta_b = math.radians(brewster(1.0, N_VIDRIO))
gs, gp, _, _ = fresnel(1.0, N_VIDRIO, theta_b)
print(abs(gp) < 1e-15, round(abs(gs) ** 2, 4))  # => True 0.1567
print(round(math.degrees(theta_b + snell(1.0, N_VIDRIO, theta_b)), 6))  # => 90.0
```

En el ángulo de Brewster de un vidrio (56,7°), la luz s se refleja en un 15,7 % y la p, nada. La luz reflejada en el agua (53,1°) o en el asfalto mojado llega muy polarizada en s, horizontal, y unas gafas de sol polarizadas, con su filtro vertical, la quitan.

Un metal no tiene ángulo de Brewster: con su impedancia de miliohmios, Γp es casi −1 a cualquier ángulo salvo muy cerca de 90°, y un espejo metálico refleja las dos polarizaciones casi igual.

## La reflexión total

Cuando la onda va de un medio más denso a uno menos denso (n1 > n2), Snell da sen θt > sen θi, y hay un ángulo, el **crítico**, a partir del cual sen θt tendría que ser mayor que 1:

sen θc = n2/n1

Por encima de θc no hay onda transmitida que viaje: toda la potencia se refleja, |Γs| = |Γp| = 1, sea cual sea la polarización. Es la **reflexión total interna**, la que hace que una fibra óptica guíe la luz a lo largo de kilómetros (capítulo 24).

Pero algo pasa al otro lado. En la fórmula de Fresnel, cos θt = √(1 − sen²θt) sale imaginario puro, y el «campo transmitido» deja de ser una onda que viaja: es una **onda evanescente**, que se pega a la frontera y decae exponencialmente al alejarse de ella, con una longitud del orden de la longitud de onda. No lleva potencia hacia fuera (en promedio), pero existe: si acercas otro medio denso a menos de esa distancia, la onda «salta» el hueco (la **reflexión total frustrada**, el equivalente óptico del efecto túnel). La constante de decaimiento sale de la componente normal del número de onda, que ahora es imaginaria:

κ = k0·√(n1²·sen²θi − n2²)

```python
def critico(n1, n2):
    return math.degrees(math.asin(n2 / n1))

print(round(critico(N_VIDRIO, 1.0), 1), round(critico(1.33, 1.0), 1))  # => 41.1 48.8
gs, gp, _, _ = fresnel(N_VIDRIO, 1.0, math.radians(60))
print(round(abs(gs), 12), round(abs(gp), 12))  # => 1.0 1.0
k0 = 2 * math.pi / LAM0
kappa = k0 * math.sqrt((N_VIDRIO * math.sin(math.radians(60))) ** 2 - 1)
print(round(1 / kappa * 1e9), "nm")  # => 102 nm
```

A 60° dentro del vidrio, con luz verde, la onda evanescente cae a 1/e en unos 100 nm, una quinta parte de la longitud de onda; cerca de θc, esa longitud crece sin límite. Los lectores ópticos de huellas usan el efecto: donde el dedo toca el vidrio, la reflexión deja de ser total.

## La analogía con la línea de transmisión

Todo lo que has visto tiene su equivalente exacto en una línea de transmisión, y no por casualidad: el capítulo 23 demostrará que una línea guía una onda plana entre sus conductores. La tabla de equivalencias:

| Onda plana | Línea de transmisión |
|---|---|
| Campo eléctrico tangencial E | Tensión V |
| Campo magnético tangencial H | Corriente I |
| Impedancia del medio η (o η/cos θ, η·cos θ) | Impedancia característica Z0 |
| Frontera entre dos medios | Unión de dos líneas, o línea y carga |
| Γ = (η2 − η1)/(η2 + η1) | Γ = (ZL − Z0)/(ZL + Z0) |
| Capa de λ/4 con η2 = √(η1·η3) | Transformador de λ/4 con Z = √(Z0·ZL) |
| Conductor perfecto | Cortocircuito (Γ = −1) |
| Onda estacionaria y ROE | Onda estacionaria y ROE (lo que mide el medidor) |

El diagrama de rebotes del capítulo 13 de *Diseño de placas* es el cálculo de un pulso de luz que atraviesa una lámina de vidrio, y la terminación de una pista es el antirreflejo de una lente, con otra escala de tiempos y de longitudes.

## Con el ordenador

Una sola capa de λ/4 baja la reflexión; varias capas alternadas de índice alto y bajo, cada una de λ/4, hacen lo contrario: cada frontera refleja un poco, y todas las reflexiones llegan **en fase** a la superficie (cada ida y vuelta por una capa añade media longitud de onda, y el signo de Γ alterna en cada frontera). Es un **espejo de Bragg** (o dieléctrico), que puede reflejar más que cualquier metal en una banda estrecha, sin absorber nada. Lo usan los láseres de semiconductor, los filtros de colores y las fibras con redes de Bragg.

El cálculo se hace con la fórmula de la impedancia de entrada aplicada capa a capa, desde el sustrato hacia fuera: cada capa transforma la impedancia que ve detrás, y la última se compara con la del aire. Con dióxido de titanio (n ≈ 2,4) y sílice (n ≈ 1,46), índices típicos de capas delgadas en el visible, sobre vidrio:

```python
def reflectancia_pila(capas, n_sustrato, lam, n_entrada=1.0):
    """capas: lista de (índice, espesor) desde el aire hacia el sustrato."""
    eta = ETA0 / n_sustrato
    for n, d in reversed(capas):
        eta = eta_entrada(ETA0 / n, eta, 2 * math.pi * n / lam * d)
    g, _ = coeficientes(ETA0 / n_entrada, eta)
    return abs(g) ** 2

N_ALTO, N_BAJO = 2.4, 1.46

def bragg(pares, lam0=LAM0):
    par = [(N_ALTO, lam0 / (4 * N_ALTO)), (N_BAJO, lam0 / (4 * N_BAJO))]
    return par * pares

for pares in (1, 3, 6, 10):
    print(pares, "pares:", round(reflectancia_pila(bragg(pares), N_VIDRIO, LAM0) * 100, 3), "%")
r6 = reflectancia_pila(bragg(6), N_VIDRIO, LAM0)
print(round(r6 * 100, 1))  # => 99.3
```

```text
1 pares: 37.016 %
3 pares: 87.51 %
6 pares: 99.326 %
10 pares: 99.987 %
```

Con seis pares de capas, menos de 1 µm de material transparente reflejan el 99,3 % de la luz de 550 nm, más que el aluminio de un espejo corriente. Hay fórmula cerrada para este caso (los textos de óptica la dan): con N pares sobre un sustrato de índice ns, R = ((1 − q)/(1 + q))², con q = (n0/ns)·(nB/nA)^(2N), donde nA es el índice alto (la capa que da al aire) y nB el bajo. Compruébala contra la recursión:

```python
def bragg_cerrada(pares, n_sustrato=N_VIDRIO, n0=1.0):
    q = n0 / n_sustrato * (N_BAJO / N_ALTO) ** (2 * pares)
    return ((1 - q) / (1 + q)) ** 2

diferencias = [abs(bragg_cerrada(p) - reflectancia_pila(bragg(p), N_VIDRIO, LAM0)) for p in range(1, 12)]
print(max(diferencias) < 1e-12)  # => True
```

Fuera de 550 nm, las capas dejan de medir λ/4 y el espejo deja de serlo: con estos seis pares refleja el 98 % a 500 nm, pero solo el 1 % a 450 nm (compruébalo cambiando `LAM0` por otra longitud de onda en la llamada). La banda útil es tanto más ancha cuanto mayor es el contraste entre los dos índices.

El capítulo 25 hará algo parecido sin fórmulas: lanzará un pulso contra un dieléctrico en una rejilla FDTD y medirá lo que vuelve (y, en «Para ir más allá», contra una capa antirreflejo).

## En la mesa

Vas a medir el ángulo de Brewster de un vidrio con la luz de una pantalla. La luz que sale de una pantalla LCD (un portátil, un monitor o muchos móviles) sale **polarizada linealmente**, porque la última capa de la pantalla es un polarizador. En el ángulo de Brewster, si esa polarización está en el plano de incidencia (p), el reflejo de la pantalla en el vidrio desaparece.

Necesitas:

- Una pantalla LCD con un fondo blanco a todo brillo. Las pantallas OLED de muchos móviles también llevan un polarizador, pero no todas se comportan igual; si la tuya no funciona, prueba con otra.
- Un vidrio plano y limpio: el de un marco de fotos, de unos 2 mm, con una cartulina negra pegada por detrás para que no se vea el reflejo de la segunda cara (si no, verás dos reflejos y el de detrás, más débil, estorba).
- Unas gafas de sol polarizadas o un trozo de filtro polarizador, para saber hacia dónde está polarizada tu pantalla.
- Un transportador de ángulos grande, o un móvil con una aplicación de nivel, y un poco de cinta adhesiva.

1. Mira la pantalla a través de las gafas polarizadas y gíralas: en una orientación la pantalla se oscurece. El eje de transmisión de las gafas es vertical (están hechas para quitar los reflejos horizontales), así que, si la pantalla se oscurece con las gafas rectas, la pantalla está polarizada en horizontal. Anota la dirección.
2. Pon el vidrio horizontal sobre la mesa, con la cartulina debajo. Coloca la pantalla de modo que su luz llegue al vidrio y mira su reflejo desde el otro lado, con el ojo a la altura adecuada para ver la pantalla reflejada.
3. Gira la pantalla (o el móvil) para que su polarización quede **en el plano de incidencia**: el plano vertical que contiene la pantalla, el punto del vidrio donde se refleja y tu ojo.
4. Ve cambiando la altura del ojo (y con ella el ángulo de incidencia, medido desde la vertical) hasta que el reflejo sea mínimo. Mide ese ángulo con el transportador o con el nivel del móvil apoyado en la línea de visión.
5. Gira la pantalla 90°: el reflejo vuelve, con fuerza, en el mismo ángulo.

Lo esperado, con el índice de un vidrio de ventana de sosa y cal (n entre 1,51 y 1,53 en el visible, el valor de los textos):

```python
for n in (1.51, 1.52, 1.53):
    gs, gp, _, _ = fresnel(1.0, n, math.radians(brewster(1.0, n)))
    print(n, round(brewster(1.0, n), 1), "grados; s refleja", round(abs(gs) ** 2 * 100, 1), "%")
print(round(brewster(1.0, 1.51), 1), round(brewster(1.0, 1.53), 1))  # => 56.5 56.8
```

| Medida | Lo esperado | De dónde sale |
|---|---|---|
| Ángulo del mínimo, polarización p | entre 56,5° y 56,8° (más el error del transportador, ±2° con cuidado) | tan θB = n |
| Reflejo en el mínimo, polarización p | prácticamente nulo | Γp = 0 en θB |
| Reflejo en el mismo ángulo, polarización s | entre el 15 y el 16 %: más del triple que de frente | Fresnel, Γs en θB |
| Reflejo de frente (si puedes mirarlo) | 4,3 % en las dos polarizaciones | Γ = (1 − n)/(1 + n) |

La precisión la decide el transportador: 2° de error equivalen a un índice entre 1,45 y 1,60. El mínimo es ancho (la reflectancia p sube despacio a los lados de θB), y lo que mejor se aprecia es el contraste al girar la pantalla 90°.

## Avería

Montas la práctica con otra pantalla, buscas el mínimo y te encuentras con esto:

- El reflejo baja al acercarte a unos 56°, pero no desaparece: en el mínimo sigue viéndose, más o menos con la mitad de brillo que el reflejo de la polarización s en el mismo ángulo.
- Al girar la pantalla 90°, el reflejo en ese ángulo casi no cambia.
- Con las gafas polarizadas rectas, la pantalla no se oscurece del todo en ninguna de las dos orientaciones, horizontal o vertical; sí se oscurece del todo con las gafas giradas 45°.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La pantalla está polarizada **a 45°**: muchas pantallas (sobre todo las LCD de tipo TN) llevan el polarizador de salida inclinado 45°, y es justo lo que dice la tercera observación. Con la polarización a 45°, la luz tiene la mitad de su potencia en p y la otra mitad en s, y girar la pantalla 90° la deja otra vez a 45° (a −45°): por eso no cambia nada. En el ángulo de Brewster, la parte p no se refleja, pero la s sí:

```python
gs, gp, _, _ = fresnel(1.0, N_VIDRIO, theta_b)
mitad_s = 0.5 * abs(gs) ** 2 + 0.5 * abs(gp) ** 2
print(round(mitad_s * 100, 1), "% frente a", round(abs(gs) ** 2 * 100, 1), "% de la s pura")  # => 7.8 % frente a 15.7 % de la s pura
```

El 7,8 %, la mitad del reflejo de una luz s pura en ese ángulo, que es lo que observas. Hay un mínimo (la mitad p desaparece en θB y la mitad s apenas cambia cerca de ese ángulo), pero no un cero. La solución es girar la pantalla 45° para que su polarización quede en el plano de incidencia, o hacer la medida con un filtro polarizador delante de una pantalla cualquiera, orientado en p. Otra posible causa con síntomas parecidos (reflejo que no desaparece en ningún ángulo ni con ninguna orientación) es que el «vidrio» sea un espejo o tenga un recubrimiento metálico, como algunos vidrios de control solar: un metal no tiene ángulo de Brewster.
</details>

## Resumen

- En una frontera sin corrientes superficiales, las componentes tangenciales de **E** y de **H** son continuas. Esas dos condiciones obligan a que nazca una onda reflejada.
- En incidencia normal, **Γ = (η2 − η1)/(η2 + η1)** y **τ = 1 + Γ = 2η2/(η2 + η1)** (cocientes de campo eléctrico); con dieléctricos, Γ = (n1 − n2)/(n1 + n2). La potencia reflejada es |Γ|² y la transmitida, (η1/η2)·|τ|², y suman 1. Del aire a εr = 4: Γ = −1/3, τ = 2/3.
- Un vidrio refleja el 4 % de frente; un metal, más del 99,99 % con Γ ≈ −1, y absorbe 4·Rs/η0.
- Delante de un reflector se forma una **onda estacionaria**, con mínimos cada λ/2; **ROE = (1 + |Γ|)/(1 − |Γ|)**.
- Una capa de λ/2 es transparente (radomo); una de λ/4 con η2 = √(η1·η3) anula la reflexión (antirreflejo, transformador de λ/4). Muchas capas alternadas de λ/4 forman un espejo de Bragg.
- Con incidencia oblicua, la fase tiene que casar a lo largo de la frontera: **θr = θi** y **n1·sen θi = n2·sen θt** (Snell).
- Las **fórmulas de Fresnel** separan las polarizaciones s (TE) y p (TM); son la incidencia normal con impedancias de onda η/cos θ y η·cos θ. La p no se refleja en el **ángulo de Brewster**, tan θB = n2/n1 (56,7° en un vidrio).
- Del medio denso al menos denso, por encima del **ángulo crítico**, sen θc = n2/n1, la **reflexión es total**; al otro lado queda una onda evanescente que decae en una fracción de λ.
- Onda plana y línea de transmisión son el mismo problema: E ↔ V, H ↔ I, η ↔ Z0.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Al pasar del aire al vidrio, τ = 0,8: el campo eléctrico transmitido es menor que el incidente. Pero del vidrio al aire, τ = 1,2. ¿Se crea energía al salir del vidrio?</summary>

No. τ es un cociente de campos eléctricos, no de potencias, y la potencia de una onda depende del campo **y** de la impedancia del medio: |E|²/(2η). Al salir al aire, el campo crece, pero el aire tiene una impedancia 1,5 veces mayor que el vidrio, así que la potencia por unidad de área crece menos que el cuadrado del campo:

```python
g, t = coeficientes(eta_dielectrico(1.5**2), ETA0)
print(round(t, 2), round(abs(g) ** 2 + eta_dielectrico(1.5**2) / ETA0 * t**2, 12))  # => 1.2 1.0
```

τ = 1,2, y la potencia transmitida es (ηvidrio/ηaire)·1,2² = 1,44/1,5 = 0,96: el 96 %, lo mismo que en el sentido contrario, más el 4 % reflejado. Es lo mismo que pasa en una línea de 50 Ω que termina en una carga de 100 Ω: la tensión en la carga es mayor que la incidente (τ = 1,33), pero la potencia que recibe es menor que la incidente.
</details>

<details class="ej" markdown="1">
<summary>2. Una antena de radar a 10 GHz está protegida por un radomo de plástico con εr = 3. ¿Qué espesor tiene que tener para ser transparente? ¿Cuánto refleja si por un error de fabricación mide un 20 % más?</summary>

```python
f, er = 10e9, 3.0
lam_material = C0 / f / math.sqrt(er)
d_media = lam_material / 2
n = math.sqrt(er)
print(round(d_media * 1e3, 2), "mm")  # => 8.65 mm
for d in (d_media, 1.2 * d_media):
    print(round(reflectancia_capa(1.0, n, 1.0, d, C0 / f) * 100, 2), "%")
# 0.0 % con el espesor justo · 10.33 % con un 20 % más
print(round(reflectancia_capa(1.0, n, 1.0, 1.2 * d_media, C0 / f) * 100, 2))  # => 10.33
```

Con 8,65 mm (media longitud de onda dentro del plástico), el radomo no refleja nada a 10 GHz. Con un 20 % más, refleja el 10 % de la potencia, que vuelve hacia la antena, cambia la ROE que ve el transmisor y deforma el diagrama de radiación: por eso un radomo se fabrica con tolerancias de espesor estrictas y solo sirve para su banda. Una lámina mucho más fina que λ también es casi transparente, por la razón opuesta: la fase apenas cambia al atravesarla.
</details>

<details class="ej" markdown="1">
<summary>3. Un técnico mide con un analizador de redes una antena de wifi y obtiene una pérdida de retorno de 9,5 dB. ¿Qué ROE tiene? ¿Qué fracción de la potencia del transmisor llega a la antena (sin contar las pérdidas del cable)? ¿Merece la pena mejorarla?</summary>

```python
perdida_retorno = 9.5
modulo_gamma = 10 ** (-perdida_retorno / 20)
print(round(modulo_gamma, 3), round(roe(modulo_gamma), 2))  # => 0.335 2.01
print(round((1 - modulo_gamma**2) * 100, 1), "% entregado")  # => 88.8 % entregado
print(round(-10 * math.log10(1 - modulo_gamma**2), 2), "dB perdidos")  # => 0.52 dB perdidos
```

|Γ| = 0,335 y ROE ≈ 2: se refleja el 11 % de la potencia y llega el 89 %, una pérdida de solo 0,5 dB. Para el alcance del enlace, 0,5 dB son poco (en el espacio libre, el alcance va con la raíz de la potencia, capítulo 27: un 6 % menos). Importa más lo que la reflexión hace al transmisor, porque algunos amplificadores toleran mal una carga desadaptada; un criterio habitual es una ROE menor que 2 en toda la banda, y esta antena está en el límite. La ROE no dice nada de si la antena radia bien: una resistencia de 50 Ω tiene una ROE perfecta y no radia nada.
</details>
