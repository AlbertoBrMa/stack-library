# Líneas de transmisión desde los campos

*Diseño de placas* trató las líneas de transmisión desde fuera (capítulos 12 y 13): una pista o un cable tienen una inductancia y una capacidad por metro, L′ y C′, la señal avanza a 1/√(L′C′), Z0 = √(L′/C′), y lo que llega a una carga distinta de Z0 rebota con Γ = (ZL − Z0)/(ZL + Z0). Todo eso se tomó como modelo. Este capítulo lo deduce de los campos y contesta lo que allí quedó sin explicar: ¿por qué una línea de dos conductores lleva una onda que se comporta como una tensión y una corriente? ¿De dónde salen L′ y C′ para una geometría dada? ¿Por qué pierde más a frecuencias altas?

Verás que la onda de una línea es el modo **TEM**, cuyos campos en cada corte son los de la electrostática y la magnetostática; calcularás L′ y C′ del coaxial, de una línea bifilar y de la microstrip; deducirás las **ecuaciones del telegrafista** desde Faraday; compararás las pérdidas con la hoja del RG-58 y llegarás a la **carta de Smith** y a la **adaptación**. En la mesa medirás la velocidad y la impedancia de un rollo de coaxial con un multímetro y un generador.

## El modo TEM: electrostática en cada corte

Toma una línea uniforme de dos conductores a lo largo de z, con un dieléctrico homogéneo (ε, μ), y busca una onda con **E** y **H** transversales, sin componente según z: un modo **TEM** (transversal electromagnético), como la onda plana del capítulo 20. En fasores, los campos tienen la forma **E**(x, y)·e^(−jβz).

Faraday, ∇×**E** = −jωμ**H**: la componente z del rotacional solo contiene derivadas transversales de las componentes transversales de **E**, y tiene que valer −jωμ·Hz = 0. Así que en cada corte, **E** es un campo plano sin rotacional: deriva de un potencial, **E**t = −∇tΦ (capítulo 7). Gauss, ∇·**E** = 0 en el dieléctrico: como Ez = 0, la divergencia transversal de **E**t es nula, y Φ cumple la ecuación de Laplace en dos dimensiones, ∇t²Φ = 0 (capítulo 9). Lo mismo para **H**.

La consecuencia es la que hace útil todo lo demás: **en cada corte de la línea, el campo eléctrico de la onda es exactamente el campo electrostático entre los dos conductores, y el magnético, el magnetostático**. Su forma no depende de la frecuencia; solo su amplitud y su fase cambian a lo largo de z. Por eso tiene sentido hablar de una tensión entre los conductores en cada z (la integral de **E** de uno a otro no depende del camino dentro del corte, porque **E**t no tiene rotacional) y de una corriente en cada conductor (la circulación de **H** a su alrededor, por Ampère). 
Dos consecuencias más:

- Hace falta **más de un conductor**. Si dentro de un tubo metálico cerrado solo hay un conductor, la solución de Laplace con un único potencial en toda la frontera es una constante, y el campo es nulo: no hay modo TEM. Es la razón por la que una guía hueca solo tiene modos TE y TM con frecuencia de corte (capítulo 24).
- La onda avanza como una onda plana en el dieléctrico. Combinando las dos ecuaciones transversales sale β = ω·√(μ·ε), la misma que en un medio infinito (capítulo 21). Como en la línea β = ω·√(L′C′), en cualquier línea TEM con un dieléctrico homogéneo **L′·C′ = μ·ε**, sea cual sea la forma de los conductores. Basta con calcular C′ (un problema de electrostática); L′ sale de ahí.

## El coaxial de referencia

El capítulo 8 calculó la capacidad por metro del coaxial con Gauss, y los capítulos 13 y 17 su inductancia por metro con Ampère. Recuérdalas: con a el radio del conductor interior y b el interior del exterior, C′ = 2π·ε/ln(b/a) y L′ = (μ0/2π)·ln(b/a) (esta, sin contar el campo dentro del cobre, que a alta frecuencia no hay: capítulo 21). Para el RG-58 Belden 8240 del libro, con los diámetros de su hoja de datos (0,8382 y 2,95 mm) y εr = 2,25 (la hoja no da εr; es el valor de los textos para el polietileno macizo):

```python
import cmath
import math

C0 = 299_792_458.0
MU0 = 1.25663706127e-6
EPS0 = 8.8541878188e-12
ETA0 = math.sqrt(MU0 / EPS0)
NP_A_DB = 20 * math.log10(math.e)

D_INT, D_EXT, ER_PE = 0.8382e-3, 2.95e-3, 2.25
LN = math.log(D_EXT / D_INT)
C_COAX = 2 * math.pi * EPS0 * ER_PE / LN
L_COAX = MU0 / (2 * math.pi) * LN
print(round(C_COAX * 1e12, 2), "pF/m;", round(L_COAX * 1e9, 1), "nH/m")  # => 99.48 pF/m; 251.7 nH/m
print(round(L_COAX * C_COAX / (MU0 * EPS0 * ER_PE), 12))  # => 1.0
Z0_COAX = math.sqrt(L_COAX / C_COAX)
print(round(Z0_COAX, 2), "Ω;", round(1 / math.sqrt(L_COAX * C_COAX) / C0, 3), "c")  # => 50.3 Ω; 0.667 c
print(round(ETA0 / (2 * math.pi * math.sqrt(ER_PE)) * LN, 2), "Ω")  # => 50.3 Ω
```

Z0 = 50,3 Ω, que también se escribe Z0 = (η/2π)·ln(b/a), con η = η0/√εr la impedancia del polietileno: la impedancia de una línea es la del medio multiplicada por un factor de forma. La hoja de datos da 52 Ω nominales (51,5 ± 1,5 Ω), 93,5 pF/m y un factor de velocidad del 66 %. La fórmula da un 6 % más de capacidad, y la razón está en el capítulo 8: la malla no es un cilindro liso, sus hilos quedan por fuera del dieléctrico y el radio efectivo del conductor exterior es algo mayor que el del polietileno. Las cifras nominales de la hoja tampoco cuadran del todo entre sí: 1/(52 Ω × 93,5 pF/m) da un factor de velocidad de 0,686, no 0,66.

¿Por dónde viaja la potencia? Por el dieléctrico, no por el cobre: el capítulo 18 integró el vector de Poynting de este mismo cable en continua y obtuvo exactamente V·I. En la onda pasa lo mismo, con E = V/(ρ·ln(b/a)) radial y H = I/(2π·ρ) azimutal en fase, y la integral da V²/Z0: la línea no disipa esa potencia, la lleva por el polietileno hasta la carga.

![Corte transversal del coaxial de referencia. Un círculo pequeño, el conductor interior, de 0,84 mm de diámetro, rodeado por una corona de polietileno hasta 2,95 mm, y un anillo exterior, la malla. En la corona, flechas azules radiales del campo eléctrico, que salen del conductor interior y son más largas cerca de él, porque E cae como 1/ρ. Círculos amarillos concéntricos, las líneas del campo magnético, con flechas que giran en sentido antihorario: la corriente del conductor interior sale del papel, marcada con un punto, y la de la malla entra. Una nota dice que E por H apunta hacia fuera del papel, en el sentido en que viaja la energía.](figures/23-coax-fields.svg "El modo TEM del coaxial: E radial, H azimutal, y la energía a lo largo del cable, por el dieléctrico")

## La línea bifilar

Dos hilos paralelos de radio a, separados d entre centros, en el aire: el cable plano de dos conductores, o la línea de 300 Ω de las antenas de televisión antiguas. Su capacidad sale del método de las imágenes del capítulo 9 (las equipotenciales de dos hilos son círculos no concéntricos), y es exacta para hilos de cualquier grosor: C′ = π·ε/arccosh(d/(2a)). La inductancia, por L′·C′ = μ·ε, es L′ = (μ/π)·arccosh(d/(2a)). Con los hilos de 1 mm a 3 mm entre centros del capítulo 13:

```python
def bifilar(d, radio, er=1.0):
    x = math.acosh(d / (2 * radio))
    c = math.pi * EPS0 * er / x
    l = MU0 / math.pi * x
    return c, l, math.sqrt(l / c)

c_bif, l_bif, z_bif = bifilar(3e-3, 0.5e-3)
print(round(c_bif * 1e12, 2), "pF/m;", round(l_bif * 1e9, 1), "nH/m;", round(z_bif, 1), "Ω")  # => 15.78 pF/m; 705.1 nH/m; 211.4 Ω
print(round(MU0 / math.pi * math.log((3e-3 - 0.5e-3) / 0.5e-3) * 1e9, 1), "nH/m con hilos finos")  # => 643.8 nH/m con hilos finos
```

Unos 211 Ω. El capítulo 13 calculó 644 nH/m con la aproximación de hilos finos: la corriente de cada hilo en su eje y el potencial vector medido en las caras que se miran. Con hilos de 1 mm separados 3 mm (d/a = 6) eso se queda corto. La fórmula exacta trata la superficie de cada hilo como lo que es en alta frecuencia, una superficie con el mismo Az en todos sus puntos, con la corriente repartida por ella de forma no uniforme (más densa en la cara que mira al otro hilo: el efecto de proximidad), y da 705 nH/m, un 9 % más. Las dos coinciden cuando d ≫ a, porque arccosh(x) se acerca a ln(2x). Una bifilar no está apantallada: su campo rodea los hilos, y capta y radia más que un coaxial. Por eso solo funciona bien con corrientes iguales y opuestas (modo diferencial, capítulo 14 de *Diseño de placas*), y por eso los pares de un cable Ethernet van trenzados.

## La microstrip: casi TEM

En una microstrip, el campo está parte en el FR-4 y parte en el aire: el dieléctrico no es homogéneo, y una onda TEM pura no puede cumplir las condiciones de contorno en la superficie del FR-4 (en el aire iría a c y en el FR-4 a c/√εr). La onda real tiene pequeñas componentes según z, pero mientras la sección sea mucho menor que la longitud de onda se comporta casi como TEM, con una velocidad intermedia: la **cuasi-TEM** de la permitividad efectiva εeff (capítulo 13 de *Diseño de placas*).

La calculadora de campos del capítulo 10 resuelve justo esto. Con la microstrip de referencia (el apilado de dos capas de *Diseño de placas*: 1,53 mm de FR-4 con εr = 4,5, pista de 2,84 mm y 35 µm), da Z0 ≈ 50,0 Ω y εeff ≈ 3,37, es decir, C′ ≈ 122 pF/m. Para L′ usa el truco que ahora puedes justificar: el campo magnético no ve el dieléctrico, así que L′ es la misma que si la línea estuviera llena de aire, y entonces sí es TEM, con L′·C′aire = μ0·ε0:

```python
Z0_MS, E_EFF = 50.0, 3.37
c_ms = math.sqrt(E_EFF) / (C0 * Z0_MS)
c_aire = c_ms / E_EFF
l_ms = 1 / (C0**2 * c_aire)
print(round(c_ms * 1e12), "pF/m;", round(c_aire * 1e12, 1), "pF/m en aire;", round(l_ms * 1e9), "nH/m")  # => 122 pF/m; 36.3 pF/m en aire; 306 nH/m
print(round(1 / math.sqrt(E_EFF), 3), "c;", round(math.sqrt(E_EFF) / C0 * 1e12 / 1e3, 2), "ps/mm")  # => 0.545 c; 6.12 ps/mm
```

La permitividad efectiva es el cociente entre la capacidad real y la que tendría la misma línea en el aire. A varios gigahercios, el campo se concentra en el FR-4 y εeff sube (la dispersión que menciona el capítulo 10); para flancos de nanosegundos, la aproximación sobra.

## Las ecuaciones del telegrafista desde los campos

*Diseño de placas* partió de una escalera de bobinas y condensadores. Ahora puedes deducirla de las leyes. Toma un trozo de línea de longitud dz.

**Faraday.** Dibuja un rectángulo en el plano que contiene a los dos conductores: baja por el corte z de un conductor al otro, avanza dz por el segundo conductor, sube por el corte z + dz y vuelve por el primero. La circulación de **E** a su alrededor es V(z) − V(z + dz) en los tramos transversales, más la caída a lo largo de los conductores, R′·dz·I si tienen resistencia. Por Faraday, vale −dΦ/dt del flujo magnético que atraviesa el rectángulo, que es L′·dz·I por la definición de inductancia (capítulo 17). En fasores:

dV/dz = −(R′ + jωL′)·I

**Conservación de la carga.** Toma la rebanada de dz del conductor de arriba. La corriente que entra por un lado menos la que sale por el otro, I(z) − I(z + dz), tiene que ir a algún sitio: a cargar la capacidad de la rebanada, C′·dz·dV/dt, o a escaparse por el dieléctrico si conduce algo, G′·dz·V (capítulo 11). En fasores:

dI/dz = −(G′ + jωC′)·V

Son las **ecuaciones del telegrafista**, que Oliver Heaviside escribió en la década de 1880 para entender los cables de telégrafo. Derivando la primera y sustituyendo la segunda sale una ecuación de onda para V, d²V/dz² = γ²·V, con la misma estructura que la del capítulo 21:

- **γ = α + jβ = √((R′ + jωL′)·(G′ + jωC′))**
- **Z0 = √((R′ + jωL′)/(G′ + jωC′))**

Sin pérdidas (R′ = G′ = 0), γ = jω·√(L′C′) y Z0 = √(L′/C′): los resultados de *Diseño de placas*. Con pérdidas pequeñas, Z0 es casi real y α ≈ R′/(2Z0) + G′·Z0/2: la primera parte es la del cobre y la segunda, la del dieléctrico.

## Las pérdidas de un coaxial real

**El cobre.** A alta frecuencia, la corriente de cada conductor va por una piel de espesor δ en la cara que mira al dieléctrico (capítulo 21). La densidad de corriente superficial en el conductor interior es I/(2π·a) y en el exterior, I/(2π·b), y cada metro cuadrado de superficie disipa |Js|²·Rs/2, con la resistencia superficial Rs = 1/(σ·δ). Sumando las dos superficies:

R′ = (Rs/2π)·(1/a + 1/b)

Crece con √f, por Rs, y la mayor parte la pone el conductor interior, el de menor radio.

**El dieléctrico.** G′ = ω·C′·tan δ, con la tangente de pérdidas del capítulo 21. La del polietileno es muy pequeña; este capítulo usa 3·10⁻⁴ como **hipótesis** de orden de magnitud (la hoja de datos del cable no la da, y varía con el material y la frecuencia). G′ crece con f, y su atenuación, G′·Z0/2 = (π·√εr/λ0)·tan δ, también.

```python
SIGMA_CU = 5.80e7
TAND_PE = 3e-4                                  # hipótesis

def rlgc_coax(f):
    rs = math.sqrt(math.pi * f * MU0 / SIGMA_CU)
    r = rs / (2 * math.pi) * (2 / D_INT + 2 / D_EXT)
    return r, L_COAX, 2 * math.pi * f * C_COAX * TAND_PE, C_COAX

def gamma_z0(f, r, l, g, c):
    w = 2 * math.pi * f
    serie, paralelo = r + 1j * w * l, g + 1j * w * c
    return cmath.sqrt(serie * paralelo), cmath.sqrt(serie / paralelo)

HOJA = {1e6: 0.3, 10e6: 1.1, 100e6: 3.8, 1000e6: 14.5}   # dB/100 ft, Belden 8240
for f, db_100ft in HOJA.items():
    r, l, g, c = rlgc_coax(f)
    gamma, z0 = gamma_z0(f, r, l, g, c)
    cobre = r / (2 * Z0_COAX) * NP_A_DB * 100
    total = gamma.real * NP_A_DB * 100
    print(f"{f / 1e6:6.0f} MHz: cobre {cobre:5.2f}, total {total:5.2f}, hoja {db_100ft / 30.48 * 100:5.2f} dB/100 m")
r, l, g, c = rlgc_coax(100e6)
gamma, z0 = gamma_z0(100e6, r, l, g, c)
print(round(gamma.real * NP_A_DB * 100, 1), round(abs(z0), 2), round(math.degrees(cmath.phase(z0)), 2))  # => 11.4 50.3 -0.22
```

```text
     1 MHz: cobre  1.10, total  1.10, hoja  0.98 dB/100 m
    10 MHz: cobre  3.47, total  3.51, hoja  3.61 dB/100 m
   100 MHz: cobre 10.99, total 11.39, hoja 12.47 dB/100 m
  1000 MHz: cobre 34.74, total 38.84, hoja 47.57 dB/100 m
```

El modelo, sin ningún ajuste, acierta en un 3 % a 10 MHz y se queda un 9 % corto a 100 MHz y un 18 % a 1 GHz. Arriba pesa lo que el modelo no tiene: la malla es de cobre **estañado** (el estaño conduce unas seis veces peor, y con una piel de pocas micras la corriente de la malla va en buena parte por él), su corriente sigue el zigzag de los hilos trenzados, el cobre no es liso y la tangente de pérdidas real puede ser mayor que la supuesta. A 1 MHz, la hoja redondea a una cifra (0,3 dB/100 ft). Y Z0 sale casi real, con −0,22° de fase.

![Gráfica de la atenuación del coaxial de referencia, en dB por cada 100 m, frente a la frecuencia, de 1 MHz a 1 GHz, con los dos ejes logarítmicos. En azul, la atenuación calculada del cobre, una recta que sube con la raíz de la frecuencia, de 1,1 a 35 dB/100 m. En gris discontinuo, la del dieléctrico con la tangente de pérdidas supuesta, proporcional a la frecuencia, despreciable abajo y unos 4 dB/100 m a 1 GHz. En negro, la suma. Puntos amarillos, los valores nominales de la hoja de datos del Belden 8240: coinciden con el modelo hasta unos 50 MHz y quedan por encima a partir de ahí, hasta 48 dB/100 m a 1 GHz.](figures/23-line-loss.svg "Atenuación del RG-58: el modelo de los campos frente a la hoja de datos")

## La impedancia vista desde la entrada

Una línea de longitud l terminada en ZL no se ve, desde su entrada, como ZL, sino como la carga transformada por la línea. Midiendo d desde la carga hacia el generador, V(d) = V⁺·(e^(γd) + ΓL·e^(−γd)) e I(d) = (V⁺/Z0)·(e^(γd) − ΓL·e^(−γd)), y su cociente en d = l da:

Zin = Z0·(ZL + Z0·tanh(γl))/(Z0 + ZL·tanh(γl))

Sin pérdidas, tanh(γl) = j·tan(βl), y aparecen los casos que el capítulo 22 vio con las capas:

- **Línea adaptada** (ZL = Z0): Zin = Z0 a cualquier longitud.
- **Media onda** (βl = π): Zin = ZL. La línea «no existe».
- **Cuarto de onda** (βl = π/2): Zin = Z0²/ZL. Invierte la impedancia: un circuito abierto se ve como un cortocircuito y al revés. Es el **transformador de λ/4**, el antirreflejo del capítulo 22.
- **Línea abierta corta** (βl ≪ 1): Zin ≈ Z0/(j·βl) = 1/(jω·C′·l), un condensador con la capacidad total del cable. **Cortocircuitada y corta**: Zin ≈ jω·L′·l, una bobina.

```python
def z_entrada(zl, z0, gamma, longitud):
    t = cmath.tanh(gamma * longitud)
    if zl == math.inf:
        return z0 / t
    return z0 * (zl + z0 * t) / (z0 + zl * t)

def gamma_sin_perdidas(f, v):
    return 1j * 2 * math.pi * f / v

V_COAX = 1 / math.sqrt(L_COAX * C_COAX)
LARGO = 10.0
f_cuarto = V_COAX / (4 * LARGO)
print(round(f_cuarto / 1e6, 3), "MHz")  # => 4.997 MHz
zin = z_entrada(math.inf, Z0_COAX, gamma_sin_perdidas(1e5, V_COAX), LARGO)
print(round(-1 / (2 * math.pi * 1e5 * zin.imag) * 1e12), "pF")  # => 995 pF
print(round(abs(z_entrada(100.0, Z0_COAX, gamma_sin_perdidas(f_cuarto, V_COAX), LARGO)), 2), "Ω")  # => 25.3 Ω
```

Diez metros de coaxial abiertos, a 100 kHz, son un condensador de 995 pF (los 99,5 pF/m por 10 m). A 5 MHz miden un cuarto de onda, y una carga de 100 Ω se ve desde la entrada como 50,3²/100 = 25,3 Ω. La práctica de este capítulo mide exactamente eso.

## La carta de Smith

Calcular Zin con números complejos es fácil con un ordenador; en 1939, cuando Phillip Smith publicó su carta, no lo era. Su idea fue dibujar el coeficiente de reflexión en lugar de la impedancia. A lo largo de una línea sin pérdidas, Γ solo gira: a una distancia d de la carga, Γ(d) = ΓL·e^(−2jβd), un giro de 2βd en sentido horario, una vuelta completa cada media longitud de onda. Si el plano de Γ lleva dibujadas las curvas de impedancia constante, mover un punto por la línea es girarlo alrededor del centro, y la impedancia se lee en las curvas.

Con la impedancia normalizada z = Z/Z0 = r + jx, la relación es Γ = (z − 1)/(z + 1). Toda la mitad derecha del plano z (las impedancias con resistencia positiva) cabe dentro del círculo de radio 1. Las curvas de resistencia constante r son círculos con centro en (r/(1 + r), 0) y radio 1/(1 + r); las de reactancia constante x, arcos de círculos con centro en (1, 1/x) y radio 1/|x|. Compruébalo con números:

```python
def gamma_de(z):
    return (z - 1) / (z + 1)

r, x = 2.0, 1.0
en_circulo_r = [abs(gamma_de(complex(r, xx)) - r / (1 + r)) for xx in (-5, -1, 0, 0.3, 4)]
en_circulo_x = [abs(gamma_de(complex(rr, x)) - complex(1, 1 / x)) for rr in (0, 0.5, 2, 10)]
print(max(abs(d - 1 / (1 + r)) for d in en_circulo_r) < 1e-12)  # => True
print(max(abs(d - 1 / abs(x)) for d in en_circulo_x) < 1e-12)  # => True
```

El centro de la carta es z = 1 (adaptado, Γ = 0); el borde izquierdo, el cortocircuito (Γ = −1); el derecho, el circuito abierto (Γ = +1); la mitad de arriba, las cargas inductivas, y la de abajo, las capacitivas. El círculo centrado en el origen que pasa por la carga es el de **ROE constante** (capítulo 22): al girar por la línea, el punto se queda en él.

## Adaptar con un tramo de línea

Adaptar es conseguir que la línea vea Z0 en su extremo, para que no haya reflexión. Las terminaciones del capítulo 13 de *Diseño de placas* lo consiguen disipando en una resistencia, lo que vale para señales digitales pero no para una antena, donde se quiere que la potencia llegue a la carga. Con elementos que no disipan (tramos de línea, bobinas, condensadores) se adapta sin perder nada, a una frecuencia o en una banda estrecha.

**Transformador de λ/4.** Una carga resistiva RL se adapta a Z0 con un tramo de λ/4 de impedancia Z1 = √(Z0·RL). Una antena de 100 Ω a una línea de 50 Ω necesita un tramo de 70,7 Ω.

**Adaptación con un stub.** Para una carga cualquiera, se recorre la línea desde la carga hasta el punto d donde la admitancia normalizada vale 1 + jb (en la carta, donde el giro corta el círculo de conductancia 1), y allí se pone en paralelo un tramo de línea cortocircuitado, el **stub**, de la longitud que da una admitancia −jb, que cancela la parte imaginaria. Con una carga de 100 + j50 Ω en la línea de 50 Ω, a 100 MHz:

```python
def admitancia_normalizada(zl, z0, beta, d):
    return z0 / z_entrada(zl, z0, 1j * beta, d)

def raiz(f, lo, hi, iteraciones=80):
    for _ in range(iteraciones):
        mitad = (lo + hi) / 2
        if (f(lo) > 0) == (f(mitad) > 0):
            lo = mitad
        else:
            hi = mitad
    return (lo + hi) / 2

ZL, Z0, F = complex(100, 50), 50.0, 100e6
lam = V_COAX / F
beta = 2 * math.pi / lam
d = raiz(lambda dd: admitancia_normalizada(ZL, Z0, beta, dd).real - 1, 0.0, 0.24 * lam)
b = admitancia_normalizada(ZL, Z0, beta, d).imag
largo_stub = math.atan2(1, b) / beta                 # stub en corto: y = −j·cot(βl) = −jb
y_stub = -1j / math.tan(beta * largo_stub)
y_total = admitancia_normalizada(ZL, Z0, beta, d) + y_stub
print(round(d / lam, 4), round(b, 3), round(largo_stub / lam, 4))  # => 0.1988 1.0 0.125
print(round(abs(y_total - 1), 9))  # => 0.0
print(round(d * 100, 1), "cm y", round(largo_stub * 100, 1), "cm")  # => 39.7 cm y 25.0 cm
```

A 0,199 λ de la carga (39,7 cm de este coaxial a 100 MHz, donde λ mide 2,0 m), la admitancia normalizada vale 1 + j1: la parte real ya es la buena, y sobra una susceptancia capacitiva de +j1. Un stub en cortocircuito de λ/8 (25 cm) se ve como una bobina, de admitancia −j·cot(π/4) = −j1, que la cancela: la admitancia total es exactamente 1, y desde ese punto hacia el generador la línea ve Z0. En la carta de Smith, la búsqueda es el giro por el círculo de ROE constante, 2βd = 143° hacia el generador, hasta cortar el círculo de conductancia 1 (el reflejo del círculo r = 1 respecto al centro, porque pasar de impedancia a admitancia es girar Γ media vuelta): allí la impedancia es 0,5 − j0,5, que es la admitancia 1 + j1. El stub mueve el punto por ese círculo hasta el centro. Hay una segunda solución, a 0,375 λ, con admitancia 1 − j1 y un stub de 3λ/8. Las dos solo adaptan a 100 MHz: a otra frecuencia cambian las longitudes eléctricas.

![Carta de Smith dibujada con los círculos de resistencia normalizada constante r = 0, 0,2, 0,5, 1, 2 y 5, que se tocan todos en el punto del circuito abierto, a la derecha, y los arcos de reactancia constante x = ±0,2, ±0,5, ±1, ±2 y ±5, que salen del mismo punto hacia arriba (inductivos) y hacia abajo (capacitivos). El eje horizontal es el de las resistencias puras: cortocircuito a la izquierda, z = 1 en el centro, abierto a la derecha. Un punto amarillo marca la carga z = 2 + j1 (100 + j50 Ω en 50 Ω). Un círculo discontinuo centrado en el origen que pasa por ella es el de ROE constante, 2,62. Un arco azul con flecha recorre ese círculo en sentido horario, hacia el generador, desde la carga hasta el punto donde corta el círculo de conductancia 1, dibujado en gris discontinuo como reflejo del círculo r = 1: z = 0,5 − j0,5, marcado con un punto azul.](figures/23-smith-chart.svg "Carta de Smith: la carga 2 + j1 gira hacia el generador por su círculo de ROE constante")

## Con el ordenador

ngspice tiene un modelo de línea con pérdidas, LTRA, que recibe R′, L′, G′ y C′ por metro y la longitud. Sus parámetros son constantes: no sabe que R′ crece con √f, así que, para comparar con las fórmulas, se le da la R′ de la frecuencia que interesa. Y en las versiones actuales solo acepta G′ ≠ 0 si R′ = 0 (con las dos da un error, «Nonzero G (except RG) line not supported yet»): aquí G′ va a cero, que a 10 MHz quita apenas un 1 % de la atenuación (la tabla anterior). Cien pies de RG-58 (30,48 m) terminados en Z0, a 10 MHz:

```python
r10, l10, _, c10 = rlgc_coax(10e6)
print(f"r={r10:.4f} l={l10:.4e} c={c10:.4e}")
gamma10, z010 = gamma_z0(10e6, r10, l10, 0.0, c10)
print(round(gamma10.real * NP_A_DB * 30.48, 3), "dB en 100 pies")  # => 1.059 dB en 100 pies
```

```text
r=0.4023 l=2.5166e-07 c=9.9478e-11
```

```spice
Cien pies de RG-58 adaptados, con el modelo LTRA a 10 MHz
V1 ent 0 ac 1
Rg ent a 50.3
O1 a 0 b 0 rg58
Rl b 0 50.3
.model rg58 ltra r=0.4023 l=2.5166e-7 g=0 c=9.9478e-11 len=30.48
.control
ac lin 1 10meg 10meg
let perdida = db(v(a)) - db(v(b))
print perdida  $ => 1,07 ±0,01
.endc
.end
```

ngspice da 1,07 dB, la fórmula de γ 1,06 y la hoja de datos 1,1. La diferencia entre las dos primeras, un 1 %, no es de la terminación (con la fase de −0,7° de Z0, la carga de 50,3 Ω refleja menos de una diezmilésima de la potencia): es de las aproximaciones con que LTRA resuelve la línea. En un transitorio, LTRA atenúa todas las frecuencias con la misma R′, así que no reproduce el redondeo de un flanco por el efecto pelicular.

## En la mesa

Vas a medir la capacidad, la velocidad y la impedancia característica de un rollo de 10 m de RG-58 con un multímetro y un generador. Nada radia: la onda va dentro del coaxial y el generador da una tensión de un voltio.

Necesitas un RG-58 de 10 m con conectores BNC (de polietileno macizo; si es de espuma, su velocidad será mayor), un multímetro con escala de capacidad, el generador de funciones (con salida de 50 Ω y al menos 20 MHz), una resistencia de 1 kΩ, una T de BNC y un osciloscopio con una sonda ×10.

1. Con el multímetro en capacidad, mide entre el vivo y la malla de un extremo, con el otro extremo abierto.
2. Monta el generador, la resistencia de 1 kΩ en serie y el cable a continuación; mide con la sonda la tensión a la entrada del cable (después de la resistencia). El extremo lejano, abierto.
3. Ajusta el generador a 1 V sobre 50 Ω (2 V en vacío, como en el capítulo 12 de *Diseño de placas*) y barre desde 1 hasta 20 MHz. Busca el primer mínimo de tensión, el máximo que le sigue y el segundo mínimo.

Con los nominales de la hoja (93,5 pF/m y el 66 % de velocidad):

```python
C_HOJA, VEL_HOJA = 93.5e-12, 0.66
v = VEL_HOJA * C0
print(round(C_HOJA * LARGO * 1e12), "pF")  # => 935 pF
print(round(v / (4 * LARGO) / 1e6, 2), round(v / (2 * LARGO) / 1e6, 2), round(3 * v / (4 * LARGO) / 1e6, 2), "MHz")  # => 4.95 9.89 14.84 MHz
print(round(1 / (v**2 * C_HOJA) * 1e9, 1), "nH/m;", round(1 / (v * C_HOJA), 1), "Ω")  # => 273.2 nH/m; 54.1 Ω
```

Y la simulación del montaje, con la R′ que dan los campos a 5 MHz, la sonda como 10 MΩ y 12 pF y la línea con los nominales de la hoja:

```python
r5 = rlgc_coax(5e6)[0]
l_hoja = 1 / (v**2 * C_HOJA)
print(f"r={r5:.4f} l={l_hoja:.4e}")
```

```text
r=0.2845 l=2.7319e-07
```

```spice
Diez metros de RG-58 abiertos, alimentados a través de 1 kiloohmio
Vg g 0 ac 2
Rgen g s 50
Rs s a 1k
Csonda a 0 12p
Rsonda a 0 10meg
O1 a 0 b 0 rg58
.model rg58 ltra r=0.2845 l=2.7319e-7 g=0 c=93.5e-12 len=10
.control
ac lin 4001 1meg 20meg
meas ac f_min1 min_at vm(a) from=2meg to=7meg
meas ac v_min1 min vm(a) from=2meg to=7meg
meas ac v_max max vm(a) from=7meg to=12meg
meas ac f_min2 min_at vm(a) from=12meg to=18meg
print f_min1  $ => 4,95 MHz ±0,5 %
print v_min1  $ => 2,71 mV ±5 %
print v_max  $ => 1,32 V ±3 %
print f_min2  $ => 14,8 MHz ±0,5 %
.endc
.end
```

| Medida | Lo esperado | De dónde sale |
|---|---|---|
| Capacidad, extremo abierto | unos 935 pF (995 con la fórmula ideal) | C′ de la hoja × 10 m |
| Primer mínimo | unos 4,95 MHz; unos 3 mV | λ/4: la línea abierta se ve como un corto |
| Máximo | unos 9,9 MHz; unos 1,3 V | λ/2: la línea se ve abierta |
| Segundo mínimo | unos 14,8 MHz | 3λ/4 |
| Velocidad deducida | v = 4·l·f_min | primer mínimo |
| Z0 deducida | 1/(v·C′) ≈ 54 Ω con los nominales (no 52: la hoja no cuadra del todo consigo misma, como se vio en «El coaxial de referencia») | capacidad y velocidad |

La profundidad del mínimo depende de las pérdidas (Zin ≈ Z0·α·l) y de la sonda, así que es la medida menos fiable; las frecuencias se miden con la precisión del generador. Con ellas y la capacidad, Z0 = 1/(v·C′) y L′ = 1/(v²·C′) salen sin haber medido una impedancia ni una inductancia: los campos atan las tres magnitudes.

## Avería

Montas la práctica con otro rollo de cable y te encuentras con esto:

- El multímetro, en la escala de capacidad, no da lectura (marca un error o una sobrecarga) entre el vivo y la malla.
- Barriendo, la tensión a la entrada es pequeña a frecuencias bajas, sube hasta un máximo hacia 4,95 MHz y baja a un mínimo hacia 9,9 MHz.
- Con el óhmetro, entre el vivo y la malla del mismo extremo, mides algo menos de medio ohmio.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

El extremo lejano está **en cortocircuito**: un conector mal crimpado, con un hilo de la malla tocando el vivo, o un tapón de cortocircuito olvidado en el otro extremo. El multímetro mide la capacidad cargándola con una corriente, y con un corto la tensión no sube. El óhmetro mide la resistencia del vivo y de la malla en serie: la hoja de datos da 9,4 y 4,1 Ω cada 1000 pies, es decir, 0,44 Ω para los 10 m de ida por el vivo y los 10 de vuelta por la malla. Si midieras bastante menos, el corto estaría antes del final, y la resistencia diría dónde. Con un corto al final, la línea es una bobina a frecuencias bajas (tensión pequeña), se ve abierta a λ/4 (máximo a 4,95 MHz) y vuelve a ser un corto a λ/2 (mínimo a 9,9 MHz): todo desplazado un cuarto de onda respecto al cable abierto. Compruébalo en la simulación cambiando el final del cable por una resistencia de 0,01 Ω:

```spice
El mismo cable con el extremo en cortocircuito
Vg g 0 ac 2
Rgen g s 50
Rs s a 1k
Csonda a 0 12p
Rsonda a 0 10meg
O1 a 0 b 0 rg58
Rcorto b 0 0.01
.model rg58 ltra r=0.2845 l=2.7319e-7 g=0 c=93.5e-12 len=10
.control
ac lin 4001 1meg 20meg
meas ac f_max max_at vm(a) from=2meg to=7meg
meas ac f_min min_at vm(a) from=7meg to=12meg
print f_max  $ => 4,89 MHz ±0,5 %
print f_min  $ => 9,89 MHz ±0,5 %
.endc
.end
```

El máximo y el mínimo se intercambian. El máximo cae algo por debajo de los 4,95 MHz, a 4,89: allí la entrada es de alta impedancia, y los 12 pF de la sonda en paralelo bajan esa resonancia; en el mínimo del cable abierto, de baja impedancia, apenas cuentan. Y hay algo más útil: si el corto no está al final sino a mitad del rollo, los mínimos aparecen al doble de frecuencia, y la frecuencia del primer máximo dice a qué distancia está el corto (v/(4·f)). Es la idea del reflectómetro del capítulo 13 de *Diseño de placas*, contada en frecuencia.
</details>

## Resumen

- En una línea de dos conductores con dieléctrico homogéneo, el modo fundamental es **TEM**: en cada corte, **E** es el campo electrostático y **H** el magnetostático entre los conductores. Por eso existen la tensión y la corriente de la línea, y por eso hace falta más de un conductor.
- En cualquier línea TEM, **L′·C′ = μ·ε**: basta con calcular C′, un problema de electrostática. La velocidad es la de una onda plana en el dieléctrico.
- Coaxial: C′ = 2πε/ln(b/a), L′ = (μ/2π)·ln(b/a), Z0 = (η/2π)·ln(b/a). El RG-58 de referencia da 50,3 Ω y 99,5 pF/m con la fórmula, frente a 52 Ω y 93,5 pF/m de la hoja. La potencia viaja por el dieléctrico: la integral de Poynting da V²/Z0.
- Bifilar: C′ = πε/arccosh(d/2a). La microstrip es **cuasi-TEM**: L′ = 1/(c²·C′aire) y εeff = C′/C′aire (122 pF/m, 306 nH/m y 0,545·c la de referencia).
- Las **ecuaciones del telegrafista** salen de Faraday (dV/dz = −(R′ + jωL′)·I) y de la conservación de la carga (dI/dz = −(G′ + jωC′)·V); γ = √((R′ + jωL′)(G′ + jωC′)) y Z0 = √((R′ + jωL′)/(G′ + jωC′)).
- R′ = (Rs/2π)·(1/a + 1/b) crece con √f; la pérdida del dieléctrico, con f. El modelo acierta con la hoja del RG-58 a frecuencias bajas y se queda corto arriba por la malla estañada y trenzada.
- Zin = Z0·(ZL + Z0·tanh γl)/(Z0 + ZL·tanh γl): λ/2 repite la carga, λ/4 la invierte, una línea abierta corta es un condensador.
- La **carta de Smith** dibuja Γ con las curvas de r y x constantes; recorrer la línea es girar por el círculo de ROE constante. Se adapta sin pérdidas con un transformador de λ/4 o con un stub.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué la impedancia característica de un coaxial no depende de su longitud ni de la frecuencia (sin pérdidas), si L′ y C′ son «inductancia» y «capacidad»?</summary>

Porque Z0 no es la impedancia de una bobina ni de un condensador, sino el cociente entre la tensión y la corriente de una onda que viaja. En el modo TEM, los campos tienen en cada corte la forma electrostática y magnetostática, que no depende de la frecuencia; la tensión (integral de E) y la corriente (circulación de H) son proporcionales a la amplitud con factores que solo dependen de la geometría y del material: Z0 = (η/2π)·ln(b/a). Con pérdidas, Z0 = √((R′ + jωL′)/(G′ + jωC′)) solo se acerca a √(L′/C′) cuando ωL′ ≫ R′; a frecuencias bajas, el cable deja de ser «de 50 Ω», y por eso los pares telefónicos, a frecuencias de voz, tienen una impedancia de cientos de ohmios y con fase.

```python
R_CC = (9.4 + 4.1) / 304.8                        # Ω/m, vivo y malla, hoja de datos

def z0_con_perdidas(f):
    r, l, g, c = rlgc_coax(f)
    return gamma_z0(f, max(r, R_CC), l, g, c)[1]

for f in (1e3, 10e3, 100e3, 10e6):
    z0 = z0_con_perdidas(f)
    print(f"{f:8.0e} Hz: |Z0| = {abs(z0):6.1f} Ω, fase {math.degrees(cmath.phase(z0)):6.1f}°")
print(round(abs(z0_con_perdidas(1e3))), round(math.degrees(cmath.phase(z0_con_perdidas(1e3)))))  # => 266 -44
```

```text
   1e+03 Hz: |Z0| =  266.3 Ω, fase  -44.0°
   1e+04 Hz: |Z0| =   86.7 Ω, fase  -35.2°
   1e+05 Hz: |Z0| =   51.3 Ω, fase   -7.8°
   1e+07 Hz: |Z0| =   50.3 Ω, fase   -0.7°
```

A 1 kHz domina R′, y Z0 se acerca a √(R′/(jωC′)), con −45° de fase. La cuenta toma como R′ la mayor entre la de continua de la hoja y la del efecto pelicular: la transición real es gradual (capítulo 21), pero el orden de magnitud es bueno.
</details>

<details class="ej" markdown="1">
<summary>2. Diseña un coaxial de aire de 75 Ω (el de las antenas de televisión) con un conductor interior de 1 mm. ¿Qué diámetro interior tiene el exterior? ¿Y si se rellena de polietileno?</summary>

```python
def diametro_exterior(z0, d_int, er=1.0):
    return d_int * math.exp(2 * math.pi * z0 * math.sqrt(er) / ETA0)

print(round(diametro_exterior(75, 1e-3) * 1e3, 2), "mm en aire")  # => 3.49 mm en aire
print(round(diametro_exterior(75, 1e-3, 2.25) * 1e3, 2), "mm con polietileno")  # => 6.53 mm con polietileno
```

En aire, 3,49 mm; con polietileno, 6,53 mm, porque la impedancia del medio baja con √εr y hay que compensarlo con un cociente de diámetros mayor. El cable de antena real usa espuma de polietileno (εr del orden de 1,5) para quedarse en un tamaño cómodo y bajar las pérdidas del dieléctrico. ¿Por qué 75 Ω en televisión y 50 Ω en instrumentación? Con el diámetro exterior fijado, la atenuación del cobre de un coaxial de aire es mínima hacia 77 Ω y la potencia que aguanta, máxima hacia 30 Ω: 50 Ω es un compromiso, y 75 Ω se eligió para recibir, donde solo importan las pérdidas.
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero usa un trozo de 50 cm de RG-58 para llevar el reloj de 16 MHz del ATmega a otra placa, sin terminar. Calcula qué ve el ATmega a 16 MHz y al tercer armónico (48 MHz). ¿Es un problema?</summary>

```python
v = VEL_HOJA * C0
for f in (16e6, 48e6):
    zin = z_entrada(math.inf, 52.0, 1j * 2 * math.pi * f / v, 0.5)
    print(f"{f / 1e6:.0f} MHz: Zin = {zin.imag:7.1f}j Ω, βl = {360 * f * 0.5 / v:5.1f}°")
print(round(z_entrada(math.inf, 52.0, 1j * 2 * math.pi * 48e6 / v, 0.5).imag, 1))  # => -54.5
print(round(-1 / (2 * math.pi * 48e6 * C_HOJA * 0.5), 1), "Ω si fuera un condensador")  # => -70.9 Ω si fuera un condensador
```

```text
16 MHz: Zin =  -200.3j Ω, βl =  14.6°
48 MHz: Zin =   -54.5j Ω, βl =  43.7°
```

A 16 MHz, los 50 cm abiertos miden 14,6° de fase y se ven casi como los 47 pF del cable (−213 Ω si fueran un condensador; la línea da −200 Ω). A 48 MHz ya son 44°, cerca del cuarto de onda (que llegaría a 99 MHz), y la reactancia, −54,5 Ω, se aleja de la de un condensador, −70,9 Ω: el cable ya no es un componente concentrado, y entre el quinto y el séptimo armónico (80 y 112 MHz) pasa por λ/4, donde se ve como un cortocircuito. Lo importante: la salida del ATmega ve cargas muy distintas a cada armónico, y el reloj que llega a la otra placa, sin terminar, rebota (capítulo 12 de *Diseño de placas*). La solución es la del capítulo 13 de ese libro: una resistencia en serie en el lado del ATmega que, sumada a su resistencia de salida, dé unos 50 Ω, o terminar el cable en la otra placa.
</details>
