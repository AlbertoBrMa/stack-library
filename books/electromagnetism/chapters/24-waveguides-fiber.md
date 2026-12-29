# Guías de onda y fibra óptica

El coaxial del capítulo 23 lleva una señal desde la continua hasta varios gigahercios, pero cada vez peor: sus pérdidas crecen con la raíz de la frecuencia por el cobre y proporcionalmente por el dieléctrico, y por encima de cierta frecuencia aparecen dentro de él otras formas de propagarse, otros **modos**, que viajan a otra velocidad y estropean la señal. A 10 GHz, un radar ya no usa coaxial para llevar la potencia del transmisor a la antena, sino un tubo metálico hueco: una **guía de onda**. Y a 200 THz, la luz de las comunicaciones ópticas no viaja por ningún metal, sino por un hilo de vidrio más fino que un pelo.

Este capítulo explica cómo puede viajar una onda por dentro de un tubo sin un segundo conductor, por qué solo lo hace por encima de una **frecuencia de corte**, qué son los **modos TE y TM**, cuánto pierde una guía rectangular frente a un coaxial, y por qué un coaxial tiene también su frecuencia máxima (la que fija el tamaño de los conectores de los instrumentos de microondas). La segunda mitad pasa a la **fibra óptica**, guiada por la reflexión total del capítulo 22, con sus modos y su **dispersión**. Al final resolverás los modos de una guía dieléctrica plana por bisección.

## Una onda que rebota entre dos placas

Empieza por el caso más sencillo: dos placas metálicas paralelas, perfectamente conductoras e infinitas, separadas una distancia a, con aire entre ellas. Por ese hueco puede viajar una onda plana con **E** perpendicular a las placas y paralela a ellas en dirección: es la línea de placas paralelas, un modo **TEM** (transversal electromagnético: **E** y **H** perpendiculares a la dirección de propagación) que existe a cualquier frecuencia, como el del coaxial (capítulo 23).

Pero hay otras soluciones. Lanza una onda plana inclinada un ángulo θ respecto al eje de la guía, con **E** paralelo a las placas. Al llegar a una placa se refleja con Γ = −1 (capítulo 22) y sale con el mismo ángulo hacia la otra, y así sucesivamente: dos ondas planas que se cruzan en zigzag. Su suma tiene que cumplir la condición de contorno en las dos placas, **E** tangencial nulo. En la dirección transversal x, las dos ondas forman una onda estacionaria (capítulo 22), sen(kx·x), y para que sea nula también en x = a, la componente transversal del número de onda tiene que ser un múltiplo de π/a:

kx = m·π/a, con m = 1, 2, 3…

La componente a lo largo de la guía es la que queda: el número de onda total es k = ω/c (el de una onda plana en el aire), y por Pitágoras con sus dos componentes, k² = kx² + β², así que

β = √(k² − (m·π/a)²)

Mientras k sea mayor que m·π/a, β es real y la onda viaja a lo largo de la guía. Cuando k = m·π/a, β = 0: las dos ondas planas rebotan perpendiculares a las placas, de una a otra, sin avanzar. Por debajo, β sale imaginario, y lo que hay es un campo que se atenúa exponencialmente a lo largo de la guía sin transportar potencia, como la onda evanescente de la reflexión total (capítulo 22). La frecuencia en que pasa es la **frecuencia de corte** del modo m:

fc = m·c/(2a)

Es la frecuencia a la que media longitud de onda cabe justo entre las placas (o m medias longitudes de onda). Para una separación de 22,86 mm, la de la guía WR-90 que viene después:

```python
import cmath
import math

C0 = 299_792_458.0
MU0 = 1.25663706127e-6
EPS0 = 8.8541878188e-12
ETA0 = math.sqrt(MU0 / EPS0)
NP_A_DB = 20 * math.log10(math.e)

def beta(f, fc, v=C0):
    """Constante de fase de un modo con frecuencia de corte fc (imaginaria por debajo)."""
    k = 2 * math.pi * f / v
    kc = 2 * math.pi * fc / v
    return cmath.sqrt(k**2 - kc**2)

A = 22.86e-3
FC1 = C0 / (2 * A)
print(round(FC1 / 1e9, 3), "GHz")  # => 6.557 GHz
for f in (10e9, 6e9):
    b = beta(f, FC1)
    print(f"{f / 1e9:.0f} GHz: β = {b.real:.1f} rad/m, atenuación {abs(b.imag) * NP_A_DB:.1f} dB/m")
print(round(abs(beta(6e9, FC1).imag) * NP_A_DB), "dB/m")  # => 482 dB/m
```

```text
10 GHz: β = 158.2 rad/m, atenuación 0.0 dB/m
6 GHz: β = 0.0 rad/m, atenuación 481.5 dB/m
```

A 10 GHz, el modo viaja con β = 158 rad/m. A 6 GHz, por debajo del corte, el campo cae 482 dB por metro: en 2 cm, más de 9 dB. Una guía por debajo de su corte no es una guía mala: es un **atenuador** casi perfecto, y se usa así. La rejilla de la puerta de un horno de microondas son agujeros de pocos milímetros, guías cortas muy por debajo del corte de 2,45 GHz, y el mismo principio hace que un agujero de ventilación largo atenúe más que uno en una chapa fina (el capítulo 21 da la regla para el tamaño de las aberturas).

## Velocidad de fase y velocidad de grupo

Con β < k, la longitud de onda a lo largo de la guía, λg = 2π/β, es **mayor** que la del aire, y la velocidad de fase ω/β es mayor que c. No es una contradicción: las crestas del zigzag se cortan con el eje de la guía más deprisa que lo que avanza cada onda plana, igual que el punto donde una ola corta un espigón corre más que la ola si llega casi paralela a él. Lo que transporta energía e información es la **velocidad de grupo**, vg = dω/dβ, la velocidad de la envolvente de un pulso, y esa es menor que c: es la componente a lo largo del eje de la velocidad de las ondas planas, c·cos θ. Las dos cumplen vf·vg = c²:

```python
def velocidades(f, fc, v=C0):
    b = beta(f, fc, v).real
    w = 2 * math.pi * f
    dw = 2 * math.pi * 1e3                      # 1 kHz para la derivada numérica
    vg = dw / (beta(f + 1e3, fc, v).real - b)
    return w / b, vg

vf, vg = velocidades(10e9, FC1)
print(round(vf / C0, 3), round(vg / C0, 3))  # => 1.324 0.755
print(round(vf * vg / C0**2, 5))  # => 1.0
print(round(math.sqrt(1 - (FC1 / 10e9) ** 2), 3))  # => 0.755
lam_g = 2 * math.pi / beta(10e9, FC1).real
print(round(lam_g * 1e3, 2), "mm frente a", round(C0 / 10e9 * 1e3, 2), "en el aire")  # => 39.71 mm frente a 29.98 en el aire
```

Un pulso a 10 GHz viaja por la guía a 0,75·c, y la velocidad de grupo coincide con la fórmula cerrada c·√(1 − (fc/f)²). Que la velocidad dependa de la frecuencia es una **dispersión** que no tiene nada que ver con el material: la crea la geometría, y deforma los pulsos cortos cuando se trabaja cerca del corte. Es una de las razones de que la banda recomendada de una guía empiece bastante por encima de su corte.

## La guía rectangular

Una guía real es un tubo de sección rectangular, a × b, con a > b. ¿Por qué no hay en ella un modo TEM, como en el coaxial? El capítulo 23 lo deduce: un modo TEM tiene, en la sección transversal, un campo eléctrico que deriva de un potencial que cumple la ecuación de Laplace (capítulo 9), y para que ese campo no sea nulo hacen falta dos conductores a potenciales distintos. Dentro de un tubo de un solo conductor, la única solución de Laplace es un potencial constante: no hay TEM. Solo hay modos con alguna componente de campo a lo largo del eje:

- **TE** (transversales eléctricos): **E** es transversal; **H** tiene componente según el eje. Se escriben TEmn.
- **TM** (transversales magnéticos): **H** es transversal; **E** tiene componente según el eje. Se escriben TMmn.

Cada modo es la generalización a dos dimensiones del zigzag entre placas: m medias ondas en la dirección del lado a y n en la del lado b. Su frecuencia de corte:

fc,mn = (c/2)·√((m/a)² + (n/b)²)

Los TE admiten un índice nulo (TE10, TE01), los TM no (TM11 es el primero), porque su **E** según el eje tiene que anularse en las cuatro paredes. El modo de corte más bajo es el **TE10**, el **modo fundamental**: media onda a lo ancho, nada a lo alto. Su campo eléctrico va de la pared de arriba a la de abajo, máximo en el centro y nulo en las paredes laterales, y su frecuencia de corte es la de las dos placas separadas a: c/(2a). Una guía se usa casi siempre entre el corte del TE10 y el del modo siguiente, de modo que solo se propaga un modo y la señal no se reparte entre varios que viajan a velocidades distintas.

La guía estándar de la banda X es la **WR-90** («WR» por *waveguide rectangular* y 90 por su anchura interior en centésimas de pulgada): 22,86 × 10,16 mm por dentro, con una banda recomendada de 8,2 a 12,4 GHz, según la designación de la EIA que recogen los fabricantes. Sus primeros modos:

```python
B = 10.16e-3

def corte(m, n, a=A, b=B, v=C0):
    return v / 2 * math.sqrt((m / a) ** 2 + (n / b) ** 2)

modos = sorted((corte(m, n), m, n) for m in range(4) for n in range(3) if m or n)
for fc, m, n in modos[:5]:
    tipos = "TE" if m == 0 or n == 0 else "TE y TM"
    print(f"{tipos} {m}{n}: {fc / 1e9:6.3f} GHz")
print(round(8.2e9 / FC1, 2), round(12.4e9 / corte(2, 0), 2))  # => 1.25 0.95
```

```text
TE 10:  6.557 GHz
TE 20: 13.114 GHz
TE 01: 14.754 GHz
TE y TM 11: 16.145 GHz
TE 30: 19.671 GHz
```

La banda recomendada empieza 1,25 veces por encima del corte del TE10 (para alejarse de la zona donde la dispersión y las pérdidas se disparan) y termina al 95 % del corte del TE20 (para no acercarse al segundo modo). La altura b es menos de la mitad de a para que el TE01 quede por encima del TE20 y no estreche la banda; hacerla mucho más baja aumentaría las pérdidas y reduciría la potencia que aguanta la guía antes de que salte un arco.

![Dos vistas de la guía rectangular WR-90 con el modo TE10 a 10 GHz. Arriba, la sección transversal: un rectángulo de 22,86 por 10,16 mm, con flechas verticales del campo eléctrico que van de la pared de abajo a la de arriba, más largas en el centro y que se acortan hasta desaparecer junto a las paredes laterales, siguiendo media senoide. Abajo, la vista desde arriba, a lo largo de dos longitudes de onda de guía (unos 80 mm): el campo magnético forma lazos cerrados, dibujados como curvas, que se repiten cada media longitud de onda de guía y giran alternativamente en un sentido y en otro; en el eje de la guía, cruces y puntos de tamaño variable indican el campo eléctrico que entra o sale del papel: máximo entre dos lazos, donde el campo magnético es transversal, y mínimo en el centro de cada lazo, cambiando de sentido cada media longitud de onda de guía. Una llave marca la longitud de onda de guía, 39,7 mm, frente a los 30 mm del aire.](figures/24-te10-fields.svg "El modo TE10 de una guía WR-90 a 10 GHz: E de pared a pared, H en lazos")

### La impedancia de onda y la dispersión

Igual que una onda plana tiene su η, cada modo tiene su **impedancia de onda**, el cociente entre las componentes transversales de **E** y de **H**. Para un modo TE, Z_TE = η0/√(1 − (fc/f)²), mayor que η0, y para un TM, menor. Esa impedancia es la que hay que adaptar cuando una guía pasa a otra o a una antena de bocina, con las mismas reglas del capítulo 22.

![Gráfica de la constante de fase β, de 0 a 450 rad/m, frente a la frecuencia, de 0 a 20 GHz, en la guía WR-90. Una recta discontinua gris, la línea de la luz, β = 2πf/c, sale del origen. Tres curvas por debajo de ella: el modo TE10, azul, que nace en el eje horizontal a 6,56 GHz con pendiente vertical y se acerca a la línea de la luz al crecer la frecuencia; el TE20, amarillo, que nace a 13,11 GHz, y el TE01, negro, que nace a 14,75 GHz. Una franja sombreada marca la banda recomendada, de 8,2 a 12,4 GHz, donde solo se propaga el TE10.](figures/24-waveguide-dispersion.svg "Constante de fase de los primeros modos de la WR-90: entre 8,2 y 12,4 GHz solo viaja el TE10")

## Lo que pierde una guía

Una guía de paredes perfectas no perdería nada. En una real, las corrientes que el campo induce en las paredes recorren una piel de espesor δ (capítulo 21) y disipan potencia según la resistencia superficial Rs. Integrando esa pérdida en las paredes para el TE10 sale una fórmula clásica (David M. Pozar, *Microwave Engineering*, 4.ª ed., Wiley, 2012, sección 3.3):

αc = Rs·(2b·π² + a³·k²)/(a³·b·β·k·η0)  Np/m

```python
SIGMA_CU = 5.80e7

def perdida_te10_db_m(f, a=A, b=B, sigma=SIGMA_CU):
    k = 2 * math.pi * f / C0
    bt = beta(f, C0 / (2 * a)).real
    rs = math.sqrt(math.pi * f * MU0 / sigma)
    return rs * (2 * b * math.pi**2 + a**3 * k**2) / (a**3 * b * bt * k * ETA0) * NP_A_DB

for f in (7e9, 8.2e9, 10e9, 12.4e9):
    print(f"{f / 1e9:5.1f} GHz: {perdida_te10_db_m(f):.3f} dB/m")
print(round(perdida_te10_db_m(10e9), 3))  # => 0.108
```

```text
  7.0 GHz: 0.252 dB/m
  8.2 GHz: 0.140 dB/m
 10.0 GHz: 0.108 dB/m
 12.4 GHz: 0.097 dB/m
```

Unos 0,11 dB/m a 10 GHz en una guía de cobre. Cerca del corte las pérdidas se disparan, porque la onda rebota casi perpendicular a las paredes y necesita muchos rebotes para avanzar: otra razón para no usar la guía por debajo de 1,25·fc. Compara con el coaxial de referencia del libro, el RG-58 Belden 8240: su hoja de datos da 14,5 dB cada 100 pies a 1 GHz, es decir, unos 0,48 dB/m, y a 10 GHz (fuera de lo que especifica la hoja) serían varios decibelios por metro. En un radar que lleva kilovatios de pico por unos metros de guía, la diferencia entre 0,1 y 3 dB/m es la diferencia entre que llegue a la antena la potencia o que se quede calentando el cable. Y una guía aguanta mucha más potencia: no tiene dieléctrico que perforar ni un conductor central fino donde se concentra el campo.

El precio es que una guía es rígida, voluminosa, cara y solo sirve en una octava escasa. Por eso las guías se usan donde hacen falta potencia o pocas pérdidas a frecuencias altas (radares, enlaces de microondas, aceleradores, satélites) y el coaxial en todo lo demás.

## Por qué el coaxial deja de servir arriba

Un coaxial no es solo una línea TEM: también es un tubo, y dentro del espacio entre sus dos conductores caben modos TE y TM, como en una guía. El primero es el **TE11**, cuyo campo da una vuelta completa alrededor del eje (dos medias ondas a lo largo de la circunferencia media). Su longitud de onda de corte es, aproximadamente, la circunferencia media del espacio entre conductores, λc ≈ π·(a + b)·√εr, con a y b los radios del conductor interior y del exterior: con un error de unos pocos por ciento mientras b/a sea moderado (Pozar, obra citada, sección 3.5). Por encima de esa frecuencia, el coaxial lleva dos modos a la vez, con velocidades distintas, y una discontinuidad (un conector, una curva) convierte parte de la potencia de uno en el otro: la respuesta en frecuencia se llena de picos y caídas imposibles de calibrar.

Para el coaxial de referencia del libro (capítulo 8: conductor interior de 0,8382 mm, dieléctrico de 2,95 mm, εr = 2,25):

```python
def corte_te11(radio_int, radio_ext, er=1.0):
    return C0 / (math.pi * (radio_int + radio_ext) * math.sqrt(er))

print(round(corte_te11(0.8382e-3 / 2, 2.95e-3 / 2, 2.25) / 1e9, 1), "GHz")  # => 33.6 GHz
```

Unos 34 GHz: el RG-58 deja de ser útil mucho antes por sus pérdidas. Pero en un instrumento de microondas, donde los cables son cortos y de calidad, el corte del TE11 es el límite real, y por eso los conectores de precisión se nombran por su diámetro: cuanto más alta la frecuencia, más pequeño tiene que ser el coaxial. Los conectores de precisión con dieléctrico de aire se identifican por el diámetro interior del conductor exterior, y para 50 Ω el interior sale de Z0 = (η0/2π)·ln(b/a) (capítulo 23). Con esos dos datos se calcula su TE11 y se compara con la frecuencia máxima que les asigna la guía de cuidado de conectores de Keysight:

```python
def coaxial_de_aire(diametro_ext, z0=50.0):
    radio_ext = diametro_ext / 2
    return radio_ext / math.exp(2 * math.pi * z0 / ETA0), radio_ext

for nombre, d, f_max in [("3,5 mm", 3.5e-3, 34), ("2,4 mm", 2.4e-3, 50),
                         ("1,85 mm", 1.85e-3, 70), ("1,0 mm", 1.0e-3, 110)]:
    fc = corte_te11(*coaxial_de_aire(d)) / 1e9
    print(f"{nombre:>8}: TE11 a {fc:5.1f} GHz, se usa hasta {f_max} GHz")
radio_int, _ = coaxial_de_aire(3.5e-3)
print(round(2 * radio_int * 1e3, 2), "mm de conductor interior")  # => 1.52 mm de conductor interior
```

```text
  3,5 mm: TE11 a  38.0 GHz, se usa hasta 34 GHz
  2,4 mm: TE11 a  55.4 GHz, se usa hasta 50 GHz
 1,85 mm: TE11 a  71.9 GHz, se usa hasta 70 GHz
  1,0 mm: TE11 a 133.1 GHz, se usa hasta 110 GHz
```

Cada conector se usa hasta algo por debajo del corte del TE11 de su coaxial de aire: el modo superior es lo que fija su límite. (El margen real depende también de los detalles mecánicos del conector, que la aproximación no ve.) Si un día ves un analizador de redes con conectores de 1 mm, ya sabes por qué no puede llevar un conector BNC.

## La fibra óptica

Para la luz, una guía metálica sería absurda: el metal perdería muchísimo (a frecuencias ópticas ya no es un buen conductor) y el tubo tendría que medir menos de una micra. La solución es otra: guiar la luz por **reflexión total** (capítulo 22). Una **fibra óptica** es un núcleo de vidrio de sílice de índice n1 rodeado por un revestimiento de índice n2 algo menor (la diferencia suele ser de décimas de por ciento, conseguida dopando el núcleo con germanio). Un rayo que viaja por el núcleo y llega a la frontera con un ángulo mayor que el crítico, sen θc = n2/n1, se refleja entero, y sigue rebotando kilómetros.

![Corte longitudinal de una fibra óptica de salto de índice: un núcleo central, sombreado en azul claro, de índice n1, entre dos franjas de revestimiento de índice n2 algo menor. A la izquierda, el extremo de la fibra, cortado en recto, y fuera de él, el aire. Un rayo azul entra desde el aire con un ángulo pequeño respecto al eje, dentro del cono de aceptación dibujado con líneas discontinuas, se refracta al entrar y rebota en zigzag entre las dos fronteras del núcleo por reflexión total. Un segundo rayo, amarillo, entra con un ángulo mayor que el de aceptación: al llegar a la frontera se refracta hacia el revestimiento y se pierde. Un rótulo indica el ángulo de aceptación θa, con sen θa = NA = √(n1² − n2²). La diferencia de índices está exagerada para que se vea el zigzag.](figures/24-fiber.svg "Una fibra de salto de índice: lo que entra dentro del cono de aceptación queda atrapado por reflexión total")

### Apertura numérica y modos

No todo rayo que entra por el extremo queda atrapado. Al entrar desde el aire, el rayo se refracta (Snell, capítulo 22) y se acerca al eje; para que luego llegue a la frontera núcleo-revestimiento por encima del ángulo crítico, el ángulo de entrada tiene que ser menor que el de **aceptación** θa. Combinando Snell en la entrada con la condición de reflexión total:

sen θa = √(n1² − n2²) = NA

La **apertura numérica** NA dice cuánta luz recoge la fibra. Pero la imagen de los rayos, como la del zigzag entre placas, solo es medio verdad: igual que en la guía metálica, solo sobreviven los ángulos para los que la onda que rebota se suma consigo misma en fase, y cada uno de esos ángulos es un **modo**. El número de modos lo decide la **frecuencia normalizada**:

V = (2π·a/λ)·NA

con a el radio del núcleo. Si V < 2,405, solo se propaga un modo y la fibra es **monomodo**. El número 2,405 es el primer cero de la función de Bessel J0, la misma del efecto pelicular (capítulo 21), que aparece porque la sección de la fibra es circular. Con V grande, el número de modos de una fibra de salto de índice es, aproximadamente, V²/2.

```python
def v_normalizada(radio, na, lam):
    return 2 * math.pi * radio / lam * na

def corte_monomodo(radio, na):
    return 2 * math.pi * radio * na / 2.405

print(round(corte_monomodo(4.1e-6, 0.12) * 1e9), "nm")  # => 1285 nm
print(round(v_normalizada(4.1e-6, 0.12, 1550e-9), 2))  # => 1.99
v_mm = v_normalizada(25e-6, 0.20, 850e-9)
print(round(v_mm, 1), round(v_mm**2 / 2), "modos")  # => 37.0 683 modos
```

Una fibra de salto de índice de libro de texto con un núcleo de 4,1 µm de radio y NA = 0,12 es monomodo por encima de 1285 nm: a 1310 y a 1550 nm, las dos ventanas de las comunicaciones ópticas, solo lleva un modo. Las fibras reales no son exactamente de salto de índice, y sus hojas de datos no dan el radio del núcleo y la NA para hacer esta cuenta, sino directamente el resultado. La Corning SMF-28 Ultra, una monomodo estándar que cumple la recomendación UIT-T G.652.D, especifica en su hoja de datos (PI1424, julio de 2025) una longitud de onda de corte, cableada, de 1260 nm como máximo y un diámetro del campo del modo de 9,2 ± 0,4 µm a 1310 nm: del mismo orden que el modelo. Una fibra multimodo con un núcleo de 50 µm y NA = 0,2, a 850 nm, lleva cientos de modos.

### La dispersión

Lo que limita cuánta información cabe en una fibra no es solo la atenuación: es cuánto se ensancha un pulso de luz al viajar, la **dispersión**. Si los pulsos se ensanchan hasta solaparse, el receptor no distingue un 1 de un 0.

- **Dispersión modal**: en una fibra multimodo, cada modo recorre un camino distinto (los que rebotan más inclinados recorren más vidrio) y llega en otro momento. En una de salto de índice, entre el modo axial y el más inclinado hay una diferencia de tiempo de unos L·n1·(n1 − n2)/(c·n2) por cada longitud L. Las fibras multimodo modernas son de **índice gradual**: el índice baja poco a poco del centro al borde, y los rayos que se alejan del eje van más deprisa por las zonas de índice bajo, compensando su camino más largo.
- **Dispersión cromática**: en una fibra monomodo no hay modos que compitan, pero el índice de la sílice depende de la longitud de onda (la permitividad depende de la frecuencia, como se vio en el capítulo 21 con el FR-4) y un láser real emite un pequeño margen de longitudes de onda. Se mide con el coeficiente D, en ps/(nm·km): picosegundos de ensanchamiento por cada nanómetro de anchura espectral y cada kilómetro. La SMF-28 Ultra tiene su dispersión nula entre 1304 y 1324 nm y como mucho 18 ps/(nm·km) a 1550 nm.

```python
def ensanchamiento_modal_ns(longitud_km, n1, n2):
    return longitud_km * 1e3 * n1 * (n1 - n2) / (C0 * n2) * 1e9

print(round(ensanchamiento_modal_ns(1, 1.48, 1.46), 1), "ns por km")  # => 67.6 ns por km

def ensanchamiento_cromatico_ps(d, longitud_km, anchura_nm):
    return d * longitud_km * anchura_nm

anchura = 1550e-9**2 * 10e9 / C0 * 1e9        # 10 GHz de modulación, en nm
print(round(anchura, 3), "nm")  # => 0.08 nm
print(round(ensanchamiento_cromatico_ps(18, 80, anchura)), "ps en 80 km")  # => 115 ps en 80 km
```

Una multimodo de salto de índice ensancharía un pulso 68 ns por kilómetro: no podría llevar ni unas decenas de megabits por segundo un kilómetro. En la monomodo, un láser modulado a 10 Gb/s ocupa unos 0,08 nm de espectro (es la cuenta Δλ = λ²·Δf/c), y en 80 km a 1550 nm el pulso se ensancha unos 115 ps, más que los 100 ps que dura un bit. Por eso los enlaces largos de alta velocidad compensan la dispersión (con tramos de fibra de dispersión negativa o con procesado digital en el receptor), o trabajan cerca de 1310 nm, donde la dispersión es casi nula, a costa de más atenuación.

### La atenuación: por qué 1550 nm

La sílice es asombrosamente transparente. La hoja de datos de la SMF-28 Ultra da como máximo 0,32 dB/km a 1310 nm y 0,18 dB/km a 1550 nm. En el infrarrojo cercano, la pérdida la domina la **dispersión de Rayleigh**, el esparcimiento de la luz por las fluctuaciones microscópicas de densidad del vidrio, que crece como 1/λ⁴ (la misma razón por la que el cielo es azul). Si la atenuación fuera solo Rayleigh, el cociente entre las dos ventanas sería (1550/1310)⁴; por encima de 1600 nm, la absorción infrarroja de los enlaces Si-O empieza a subir y la curva tiene su mínimo cerca de 1550 nm:

```python
print(round(0.32 * (1310 / 1550) ** 4, 2), "dB/km esperados a 1550 nm si solo fuera Rayleigh")  # => 0.16 dB/km esperados a 1550 nm si solo fuera Rayleigh
print(round(0.18 * 100), "dB en 100 km de fibra;", round(14.5 / 30.48 * 100), "dB en 100 m de RG-58 a 1 GHz")  # => 18 dB en 100 km de fibra; 48 dB en 100 m de RG-58 a 1 GHz
```

Rayleigh explica casi todo: 0,16 frente a los 0,18 especificados. Y la comparación final es la que justifica la fibra: 100 km de fibra pierden 18 dB; 100 m de RG-58 a 1 GHz, 48. Con el índice de grupo que da la hoja de datos (1,4682 a 1550 nm), la luz tarda unos 4,9 µs en recorrer cada kilómetro, y esa es la latencia mínima de cualquier enlace óptico, que ningún equipo puede reducir.

## Con el ordenador

La fibra de verdad necesita funciones de Bessel en dos dimensiones. Su prima plana, la **guía dieléctrica de lámina**, tiene la misma física con funciones trigonométricas: una lámina de espesor d e índice n1 entre dos medios de índice n2. Es lo que hay dentro de muchos dispositivos ópticos integrados, y el mismo cálculo explica por qué hay un número finito de modos y por qué el índice efectivo de cada modo queda entre n2 y n1.

Dentro de la lámina, el campo de un modo TE es una onda estacionaria transversal, coseno (modos pares) o seno (impares); fuera, una onda evanescente que decae (capítulo 22). Con las variables sin dimensiones u = (d/2)·√(k0²·n1² − β²) y w = (d/2)·√(β² − k0²·n2²), las condiciones de contorno (**E** y su derivada continuas en las dos caras) dan:

- Modos pares: w = u·tan u.
- Modos impares: w = −u/tan u.
- Y siempre u² + w² = Vl², con Vl = k0·(d/2)·√(n1² − n2²), la frecuencia normalizada de la lámina.

Cada modo es una raíz de una ecuación de una sola incógnita, que se encuentra por bisección (partir el intervalo por la mitad y quedarse con la mitad donde la función cambia de signo) en cada tramo donde la tangente no salta:

```python
def raiz(f, lo, hi, iteraciones=80):
    """Bisección: f(lo) y f(hi) tienen que tener signos distintos."""
    for _ in range(iteraciones):
        mitad = (lo + hi) / 2
        if (f(lo) > 0) == (f(mitad) > 0):
            lo = mitad
        else:
            hi = mitad
    return (lo + hi) / 2

def modos_lamina(espesor, n1, n2, lam):
    """Índices efectivos de los modos TE de una lámina, del fundamental hacia arriba."""
    k0 = 2 * math.pi / lam
    vl = k0 * espesor / 2 * math.sqrt(n1**2 - n2**2)
    indices, m, eps = [], 0, 1e-12
    while m * math.pi / 2 < vl:
        lo, hi = m * math.pi / 2 + eps, min((m + 1) * math.pi / 2, vl) - eps
        if m % 2 == 0:
            ecuacion = lambda u: u * math.tan(u) - math.sqrt(vl**2 - u**2)
        else:
            ecuacion = lambda u: -u / math.tan(u) - math.sqrt(vl**2 - u**2)
        u = raiz(ecuacion, lo, hi)
        beta_modo = math.sqrt((k0 * n1) ** 2 - (2 * u / espesor) ** 2)
        indices.append(beta_modo / k0)
        m += 1
    return vl, indices

vl, n_ef = modos_lamina(10e-6, 1.48, 1.46, 1.55e-6)
print(round(vl, 3), len(n_ef), "modos")  # => 4.915 4 modos
print([round(n, 5) for n in n_ef])  # => [1.4786, 1.47448, 1.46794, 1.46044]
print(all(1.46 < n < 1.48 for n in n_ef))  # => True
```

Una lámina de 10 µm con n1 = 1,48 y n2 = 1,46, a 1550 nm, tiene Vl = 4,9 y guía cuatro modos: uno nuevo cada vez que Vl cruza un múltiplo de π/2. El fundamental, con el índice efectivo más alto (1,4786), lleva casi todo su campo dentro de la lámina; el último (1,4604) apenas está guiado, con un índice efectivo muy cerca del del revestimiento y una cola evanescente larga. La lámina simétrica siempre guía al menos un modo, por fina que sea (el modo par no tiene corte); para que sea monomodo basta con que Vl < π/2:

```python
espesor_monomodo = math.pi / 2 / (2 * math.pi / 1.55e-6 / 2 * math.sqrt(1.48**2 - 1.46**2))
print(round(espesor_monomodo * 1e6, 2), "µm")  # => 3.2 µm
print(len(modos_lamina(3.0e-6, 1.48, 1.46, 1.55e-6)[1]), len(modos_lamina(3.4e-6, 1.48, 1.46, 1.55e-6)[1]))  # => 1 2
```

Con menos de 3,2 µm, un solo modo. La misma cuenta en una fibra circular cambia π/2 por 2,405, y por eso un núcleo monomodo de fibra mide unos 8 a 9 µm de diámetro en lugar de unos 3.

## Resumen

- Entre dos placas conductoras, además del modo TEM, viajan modos que son dos ondas planas en zigzag. Solo se propagan por encima de su **frecuencia de corte**, fc = m·c/(2a); por debajo, el campo decae exponencialmente: la guía se convierte en atenuador.
- La constante de fase es β = √(k² − kc²). La velocidad de fase supera a c y la de grupo, la que lleva energía, es c·√(1 − (fc/f)²) < c; su producto es c². La geometría crea dispersión.
- Una guía hueca no tiene modo TEM: solo **TE** y **TM**, con fc,mn = (c/2)·√((m/a)² + (n/b)²). El fundamental es el **TE10**. La WR-90 (22,86 × 10,16 mm) tiene su TE10 a 6,557 GHz y se usa entre 8,2 y 12,4 GHz, con un solo modo.
- Una guía de cobre pierde unos 0,11 dB/m a 10 GHz, mucho menos que un coaxial, y aguanta mucha más potencia, a cambio de ser rígida y de banda estrecha.
- Un coaxial tiene modos superiores; el **TE11** aparece hacia λc ≈ π·(a + b)·√εr. Por eso los conectores de microondas son más pequeños cuanto más alta es su frecuencia máxima.
- La **fibra óptica** guía la luz por reflexión total. La **apertura numérica** NA = √(n1² − n2²) fija el cono de aceptación y la **frecuencia normalizada** V = (2π·a/λ)·NA el número de modos: monomodo si V < 2,405.
- La **dispersión modal** (multimodo) y la **cromática** (monomodo, unos 18 ps/(nm·km) a 1550 nm en una G.652) ensanchan los pulsos. La atenuación de la sílice (0,18 dB/km a 1550 nm en una fibra estándar actual) la domina la dispersión de Rayleigh.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero dice que, como la velocidad de fase en una guía es mayor que c, se podrían enviar señales más rápido que la luz. ¿Dónde está el error?</summary>

En que la velocidad de fase no es la de nada que lleve información: es la velocidad a la que avanza un punto de fase constante de una onda senoidal infinita, que no tiene principio ni fin y no puede transportar ningún mensaje. Para mandar información hay que modular la onda (encenderla, cambiar su amplitud), y eso crea una envolvente que viaja a la **velocidad de grupo**, menor que c. En la imagen del zigzag, cada onda plana viaja a c en diagonal; la energía avanza a lo largo de la guía a c·cos θ, y el punto donde las crestas cortan el eje corre a c/cos θ, como la intersección de unas tijeras que se cierran, que puede ir más deprisa que las hojas sin que ninguna pieza lo haga. El producto de las dos velocidades es c² en cualquier caso:

```python
for f in (7e9, 10e9, 20e9):
    vf, vg = velocidades(f, FC1)
    print(f"{f / 1e9:.0f} GHz: vf = {vf / C0:.3f} c, vg = {vg / C0:.3f} c")
print(round(velocidades(7e9, FC1)[1] / C0, 3))  # => 0.35
```

Cerca del corte (7 GHz), la energía avanza a solo 0,35·c, y la fase, a casi 3·c.
</details>

<details class="ej" markdown="1">
<summary>2. Quieres una guía rectangular llena de aire para la banda de 2,45 GHz (la del wifi y los hornos de microondas), con la misma proporción que la WR-90. ¿Qué tamaño tiene? ¿Y si la llenas de un plástico con εr = 2,25?</summary>

Con la regla de la WR-90, la frecuencia de trabajo tiene que estar a unas 1,25 veces o más el corte del TE10 y por debajo del corte del TE20. Si se centra 2,45 GHz en la banda (entre 1,25·fc y 1,9·fc, como en la WR-90), fc ≈ 2,45/1,55 GHz:

```python
fc_objetivo = 2.45e9 / 1.55
a_aire = C0 / (2 * fc_objetivo)
a_plastico = a_aire / math.sqrt(2.25)
print(round(a_aire * 1e3, 1), "mm;", round(a_plastico * 1e3, 1), "mm")  # => 94.8 mm; 63.2 mm
```

Unos 95 × 42 mm en aire: un tubo considerable, y por eso la guía de un horno de microondas, que lleva casi un kilovatio de un magnetrón a la cavidad, mide del orden de 9 cm de ancho. Rellenándola de un dieléctrico, todas las dimensiones se reducen en √εr (la longitud de onda dentro del material es λ0/n), pero el dieléctrico añade sus pérdidas (capítulo 21) y su precio. A 2,45 GHz, salvo para potencias grandes, el coaxial gana.
</details>

<details class="ej" markdown="1">
<summary>3. En la red de una empresa hay un tramo de 2 km de fibra multimodo antigua de salto de índice (n1 = 1,48, n2 = 1,46). ¿Hasta qué velocidad de transmisión sirve, con el criterio de que el ensanchamiento no supere la mitad de un bit? ¿Qué cambiaría con una fibra monomodo?</summary>

```python
ensanche_ns = ensanchamiento_modal_ns(2, 1.48, 1.46)
bits_por_segundo = 1 / (2 * ensanche_ns * 1e-9)
print(round(ensanche_ns), "ns;", round(bits_por_segundo / 1e6, 1), "Mb/s como mucho")  # => 135 ns; 3.7 Mb/s como mucho
```

El ensanchamiento modal en 2 km es de unos 135 ns, y con el criterio de medio bit la fibra solo sirve hasta unos 3,7 Mb/s: inútil para una red actual. Es una cota pesimista (no todos los modos llevan la misma potencia, y la mezcla entre modos a lo largo de la fibra reduce algo el ensanchamiento), pero el orden de magnitud explica por qué las multimodo de salto de índice desaparecieron de las redes de datos. Una multimodo de índice gradual reduce el ensanchamiento en un factor de cientos, y una monomodo lo elimina: solo queda la dispersión cromática, que en 2 km con un láser es despreciable (18 ps/(nm·km) × 2 km × 0,1 nm = 3,6 ps). Al revisar una instalación, el tipo de fibra (impreso en la cubierta: OM1 a OM5 para multimodo, OS1 u OS2 para monomodo) dice más de su capacidad que su longitud.
</details>
