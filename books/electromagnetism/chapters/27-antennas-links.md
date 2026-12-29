# Antenas y enlaces

El capítulo 26 terminó con una mala noticia para quien quiera radiar a propósito: un hilo corto frente a λ tiene una resistencia de radiación diminuta y, cerca, guarda mucha más energía de la que suelta. Una antena útil tiene que ser grande en comparación con la longitud de onda, al menos un cuarto o media λ, y entonces la corriente ya no es la misma a lo largo del hilo y el dipolo elemental deja de valer tal cual. Este capítulo da el paso: el **dipolo de media onda**, el **monopolo** sobre un plano de masa y la **espira pequeña**; las magnitudes con las que se describe una antena (**directividad**, **ganancia**, **eficiencia**, **área efectiva**, **polarización**); y la **fórmula de Friis**, que con todo eso calcula cuánta potencia llega de una antena a otra. Al final harás el balance de un enlace wifi y de uno LoRa con las potencias que permite la normativa europea y las sensibilidades de dos chips reales, y verás por qué el espacio libre de Friis es solo el punto de partida.

## El dipolo de media onda

Una línea de transmisión abierta en su extremo tiene una onda estacionaria de corriente, con un nulo en el extremo y un máximo a un cuarto de onda de él (capítulo 23). Si abres los dos conductores de la línea, cada uno hacia un lado, la corriente sigue más o menos con esa forma, pero los dos hilos ya no se anulan: radian. Es la idea del **dipolo**: dos hilos de longitud h, alimentados en el centro, con una corriente que, para un hilo delgado, es aproximadamente senoidal y nula en las puntas,

I(z) = Im·sen(k·(h − |z|))

donde Im es el máximo de la onda estacionaria. Con h = λ/4 (longitud total L = λ/2), el máximo cae justo en el centro, en los bornes de alimentación: es el **dipolo de media onda**.

Para calcular su campo lejano no hace falta nada nuevo: es una fila de dipolos elementales (capítulo 26), cada uno de longitud dz con su corriente I(z), y en el campo lejano basta con sumar sus campos. Lo único que hay que tener en cuenta es que cada trocito está a una distancia algo distinta del punto lejano: el que está a una altura z queda z·cos θ más cerca, y su contribución llega adelantada en fase e^(jkz·cos θ). La amplitud (el 1/r) es prácticamente la misma para todos, pero la fase no, y es la fase la que da forma al diagrama. Sumando:

```python
import cmath
import math

C0 = 299_792_458.0
MU0 = 1.25663706127e-6
EPS0 = 8.8541878188e-12
ETA0 = math.sqrt(MU0 / EPS0)
K = 2 * math.pi                    # distancias en longitudes de onda: k = 2π


def campo_suma(largo, theta, n=200):
    """|Eθ|·r del dipolo con corriente senoidal (Im = 1 A), sumando dipolos elementales."""
    h, dz = largo / 2, largo / n
    suma = sum(math.sin(K * (h - abs(z))) * cmath.exp(1j * K * z * math.cos(theta)) * dz
               for z in (-h + (m + 0.5) * dz for m in range(n)))
    return ETA0 * K * math.sin(theta) / (4 * math.pi) * abs(suma)


def campo_dipolo(largo, theta):
    """La misma suma hecha a mano: la fórmula del campo lejano del dipolo de longitud L."""
    kh = K * largo / 2
    return ETA0 / (2 * math.pi) * abs((math.cos(kh * math.cos(theta)) - math.cos(kh)) / math.sin(theta))


for grados in (30, 60, 90):
    t = math.radians(grados)
    print(grados, round(campo_suma(0.5, t), 3), round(campo_dipolo(0.5, t), 3))
print(abs(campo_suma(0.5, math.pi / 2) / campo_dipolo(0.5, math.pi / 2) - 1) < 1e-4)  # => True
```

```text
30 25.05 25.05
60 48.956 48.956
90 59.959 59.958
```

La suma numérica coincide con la fórmula del campo lejano del dipolo, que para L = λ/2 se queda en Eθ = (η0·Im/(2π·r))·cos((π/2)·cos θ)/sen θ. Como el dipolo elemental, no radia nada a lo largo de su eje (θ = 0) y radia el máximo en el plano perpendicular, pero su diagrama es algo más estrecho: el sen²θ del elemental se convierte en un lóbulo más apretado, porque en las direcciones oblicuas las contribuciones de los trocitos ya no llegan en fase.

## Directividad, resistencia de radiación y dipolos más largos

La **intensidad de radiación** U(θ, φ) es la potencia por unidad de ángulo sólido, U = r²·S. Si la antena radiara lo mismo en todas direcciones (una antena **isótropa**, que no existe pero sirve de referencia), U valdría P/(4π) en todas partes. La **directividad** es cuánto más concentra la antena la potencia en su dirección mejor que esa referencia:

D = 4π·Umax/P

y se da muchas veces en **dBi** (decibelios respecto a la isótropa). La potencia total P es la integral de U sobre la esfera, que se hace sumando anillos como en el capítulo 26, y la resistencia de radiación referida a Im es Rrad = 2P/Im². Para varias longitudes:

```python
def potencia(largo, n=720):
    """Potencia radiada con Im = 1 A: integral de |Eθ|²/(2η0) sobre la esfera (r = 1)."""
    paso = math.pi / n
    return sum(campo_dipolo(largo, t) ** 2 / (2 * ETA0) * 2 * math.pi * math.sin(t) * paso
               for t in ((m + 0.5) * paso for m in range(n)))


def directividad(largo, n=2000):
    u_max = max(campo_dipolo(largo, (m + 0.5) * math.pi / n) ** 2 / (2 * ETA0) for m in range(n))
    return 4 * math.pi * u_max / potencia(largo)


for largo in (0.1, 0.5, 1.0, 1.25, 1.5):
    d = directividad(largo)
    print(f"L = {largo:4} λ: Rrad = {2 * potencia(largo):6.2f} Ω, D = {d:.3f} = {10 * math.log10(d):.2f} dBi")
print(round(2 * potencia(0.5), 2), round(10 * math.log10(directividad(0.5)), 2))  # => 73.08 2.15
```

```text
L =  0.1 λ: Rrad =   0.19 Ω, D = 1.505 = 1.78 dBi
L =  0.5 λ: Rrad =  73.08 Ω, D = 1.641 = 2.15 dBi
L =  1.0 λ: Rrad = 198.95 Ω, D = 2.411 = 3.82 dBi
L = 1.25 λ: Rrad = 106.46 Ω, D = 3.282 = 5.16 dBi
L =  1.5 λ: Rrad = 105.42 Ω, D = 2.226 = 3.48 dBi
```

Las cifras del dipolo de media onda son de las más citadas de la radio: **73 Ω** de resistencia de radiación y una directividad de **1,64**, **2,15 dBi**. El dipolo corto (0,1 λ) tiene la directividad del elemental, 1,5 (1,76 dBi): concentrar la potencia no depende de ser grande, pero sí radiarla con una resistencia razonable. Con 0,1 λ, Rrad sale 0,19 Ω referida al máximo de la onda estacionaria, que en un hilo tan corto ni siquiera está en el hilo: referida a la corriente del centro, sen(π·0,1) = 0,309 veces el máximo, son 0,19/0,309² ≈ 2 Ω, los 20π²·(L/λ)² del capítulo 26.

Al alargar el dipolo, el lóbulo se estrecha y la directividad sube hasta 1,25 λ (5,2 dBi). Con 1,5 λ, la corriente cambia de sentido en un tramo de cada brazo, sus contribuciones se restan en el plano perpendicular y el diagrama se parte en lóbulos oblicuos: la directividad baja. Y fíjate en el de onda completa: 199 Ω referidos al máximo, pero el máximo está a λ/4 del centro, y en el centro la corriente es nula: su impedancia de entrada es altísima. Que la resistencia de radiación sea un número cómodo depende de dónde se mida la corriente.

![Cuatro diagramas de radiación polares, en el plano que contiene al dipolo, con el eje del dipolo en vertical y el campo normalizado a su máximo. En gris, el dipolo corto: dos lóbulos redondos en forma de ocho tumbado, con el máximo en horizontal y nulos arriba y abajo. En azul, el de media onda: casi igual pero algo más estrecho. En amarillo, el de una longitud de onda: dos lóbulos todavía más estrechos en horizontal. En azul discontinuo, el de 1,5 longitudes de onda: un lóbulo pequeño en horizontal y cuatro lóbulos grandes oblicuos, a unos 45 grados por encima y por debajo de la horizontal a cada lado.](figures/27-dipole-patterns.svg "Diagramas de campo de dipolos de varias longitudes: al alargarlo, el lóbulo se estrecha hasta que se parte")

El cálculo da la parte resistiva de la impedancia de entrada, pero no la reactiva: para ella hay que saber qué pasa en el campo cercano, en la superficie del propio hilo. Con la corriente senoidal supuesta, el **método de la fem inducida** da para el dipolo de media onda Zin = 73,1 + j42,5 Ω (Balanis, *Antenna Theory*, 4.ª ed., sección 4.6): algo inductivo. Por eso los dipolos reales se cortan un poco más cortos que λ/2, unos pocos por ciento según el grosor del hilo, hasta que la reactancia se anula. El capítulo 28 calcula la corriente de verdad, sin suponerla, con el método de los momentos, y obtiene la impedancia y el acortamiento.

## Ganancia y eficiencia

La directividad cuenta cómo reparte la antena la potencia que radia, no cuánta de la que recibe radia. Parte se calienta en la resistencia del hilo. Con la potencia que entra en la antena, Pin, y la radiada, P, la **eficiencia de radiación** es ηr = P/Pin = Rrad/(Rrad + Rpérd), y la **ganancia** es G = ηr·D: la directividad descontando las pérdidas. Lo que anuncian las hojas de datos de las antenas es la ganancia.

La resistencia de pérdidas sale del efecto pelicular del capítulo 21: a alta frecuencia, la corriente va por una capa de espesor δ en la superficie del hilo, y un hilo de radio a y longitud L tiene una resistencia L·Rs/(2π·a), con Rs = 1/(σ·δ) = √(π·f·μ0/σ). Como la corriente no es uniforme, la potencia perdida es la de la corriente media cuadrática: un tercio de la de pico en un hilo corto con corriente en triángulo. Compara un hilo corto con una espira pequeña de 1 cm², los dos de cobre de 1 mm de diámetro, a 100 MHz:

```python
SIGMA_CU = 5.80e7                                   # S/m, el cobre del capítulo 21


def rs(f):
    return math.sqrt(math.pi * f * MU0 / SIGMA_CU)


f, a = 100e6, 0.5e-3
lam = C0 / f
r_rad_hilo = 20 * math.pi**2 * (0.1 / lam) ** 2     # hilo de 10 cm, corriente en triángulo
r_perd_hilo = 0.1 * rs(f) / (2 * math.pi * a) / 3
area = 1e-4                                         # espira de 1 cm², corriente uniforme
r_rad_espira = 8 * math.pi**3 / 3 * ETA0 * (area / lam**2) ** 2
r_perd_espira = 2 * math.pi * math.sqrt(area / math.pi) * rs(f) / (2 * math.pi * a)
for nombre, rr, rp in (("hilo", r_rad_hilo, r_perd_hilo), ("espira", r_rad_espira, r_perd_espira)):
    print(f"{nombre}: Rrad = {rr:.2e} Ω, Rpérd = {rp:.2e} Ω, eficiencia = {rr / (rr + rp):.2%}")
print(round(r_rad_hilo / (r_rad_hilo + r_perd_hilo), 2), f"{r_rad_espira / (r_rad_espira + r_perd_espira):.1e}")  # => 0.89 1.3e-04
```

```text
hilo: Rrad = 2.20e-01 Ω, Rpérd = 2.77e-02 Ω, eficiencia = 88.81%
espira: Rrad = 3.86e-06 Ω, Rpérd = 2.94e-02 Ω, eficiencia = 0.01%
```

El hilo de 10 cm (un trigésimo de λ) radia el 89 % de lo que recibe: su resistencia de radiación es pequeña, pero la de pérdidas lo es más. La espira de 1 cm² radia el 0,013 %: −39 dB. En la práctica, el problema del hilo corto no es su eficiencia, sino la **adaptación**: hay que meterle potencia a una resistencia de 0,2 Ω en serie con una reactancia capacitiva de cientos de ohmios (capítulo 26), y la bobina de adaptación, con sus propias pérdidas, se come buena parte. Por eso las antenas se hacen resonantes siempre que se puede, y por eso conviene mirar la ganancia que anuncia la hoja de datos de una antena pequeña antes de dar por buena la directividad.

## El monopolo y el plano de masa

Un dipolo necesita dos brazos y una alimentación equilibrada. Muchas antenas, en cambio, son un solo hilo vertical sobre un plano metálico: la antena de látigo de un *walkie*, la de un coche sobre el techo o un monopolo de un cuarto de onda sobre el plano de masa de una placa. El método de las imágenes del capítulo 9 explica cómo funciona: un plano conductor perfecto obliga a que el campo eléctrico tangencial sea nulo en él, y la forma de cumplirlo es sustituir el plano por la imagen del monopolo, que con las cargas cambiadas de signo y reflejadas lleva la corriente **en el mismo sentido**. Por encima del plano, un monopolo de altura h sobre el plano produce el mismo campo que un dipolo de longitud 2h sin plano.

![Dos esquemas en corte. A la izquierda, un monopolo vertical de altura h, alimentado en su base por una fuente conectada entre el hilo y un plano de masa horizontal, dibujado como una franja rayada; una flecha hacia arriba en el hilo indica la corriente. A la derecha, el problema equivalente: el plano desaparece y en su lugar hay una imagen del monopolo, discontinua, de la misma altura h por debajo, con la corriente también hacia arriba, formando un dipolo de longitud 2h alimentado en el centro. Una línea discontinua marca dónde estaba el plano. Unas líneas de campo en el semiespacio de arriba son iguales en los dos dibujos.](figures/27-monopole-image.svg "Un monopolo sobre un plano de masa equivale, por encima del plano, a un dipolo con su imagen")

Las consecuencias son inmediatas. La tensión de la fuente del monopolo es la mitad de la del dipolo equivalente con la misma corriente (solo alimenta un brazo), así que su impedancia es la mitad: **36,5 Ω** de resistencia para el de un cuarto de onda. Radia la misma intensidad que el dipolo, pero solo en el semiespacio de arriba, con la mitad de la potencia, así que su directividad es el doble: 3,28, **5,15 dBi**. Esto vale con un plano infinito; con uno finito, como el de una placa de unos centímetros, el diagrama se inclina hacia arriba, aparece corriente por el borde del plano y el cable de alimentación pasa a formar parte de la antena: es el modo común del capítulo 26 trabajando a favor, y la razón de que muchas antenas de placa den resultados distintos según cómo estén colocadas.

## Recibir: área efectiva y polarización

Una antena funciona igual en los dos sentidos: por **reciprocidad**, que es una propiedad de las ecuaciones de Maxwell en medios lineales, su diagrama de recepción es el mismo que el de emisión, y su impedancia también. Para recibir, lo que interesa es cuánta potencia extrae de una onda que le llega con una densidad S (en W/m²): la antena se comporta como una ventana de área **Ae**, el **área efectiva**, tal que la potencia entregada a una carga adaptada es P = S·Ae. Y Ae está atada a la ganancia por una relación universal:

Ae = λ²·G/(4π)

Se puede comprobar con el dipolo elemental del capítulo 26. Una onda con campo E paralelo al hilo induce en él una tensión en circuito abierto V = E·L (para una corriente uniforme, la longitud efectiva es la longitud física). La potencia máxima que puede entregar a una carga adaptada, con su resistencia de radiación como resistencia interna, es |V|²/(8·Rrad), con V de pico:

```python
def area_efectiva_dipolo_elemental(largo, lam, e_campo=1.0):
    r_rad = 2 * math.pi / 3 * ETA0 * (largo / lam) ** 2
    potencia_carga = (e_campo * largo) ** 2 / (8 * r_rad)
    densidad = e_campo**2 / (2 * ETA0)
    return potencia_carga / densidad


lam = 1.0
print(round(area_efectiva_dipolo_elemental(0.01, lam), 6), round(lam**2 * 1.5 / (4 * math.pi), 6))  # => 0.119366 0.119366
print(round(area_efectiva_dipolo_elemental(0.001, lam), 6))  # => 0.119366
```

Sale λ²·1,5/(4π) = 0,119·λ², la fórmula con D = 1,5, y **no depende de la longitud del hilo**: un dipolo de 1 mm recoge, en teoría, la misma potencia que uno de 1 cm, si está adaptado y no tiene pérdidas. En la práctica, la resistencia de radiación de un hilo diminuto es tan pequeña que las pérdidas y la adaptación se lo comen todo, como en la sección anterior. Y fíjate en el λ²: a 2,4 GHz, un dipolo de media onda tiene un área efectiva de 0,13·λ² ≈ 20 cm²; a 100 MHz, de 1,2 m². A igual ganancia, las antenas de frecuencias bajas recogen mucha más potencia.

La otra condición para recibir es la **polarización** (capítulo 20). Una antena lineal solo recoge la componente del campo paralela a ella: si la onda llega con su campo eléctrico girado un ángulo ψ respecto a la antena, recoge cos²ψ de la potencia. A 90°, nada (en la práctica, muy poco, porque ninguna antena es perfectamente lineal). Una antena lineal frente a una onda circular recoge la mitad, −3 dB, en cualquier orientación: por eso los satélites de posicionamiento usan polarización circular, y por eso el móvil, que se mueve sin parar, tiene antenas que no son puramente lineales.

## La fórmula de Friis

Ya puedes calcular un enlace. Un transmisor entrega Pt a una antena de ganancia Gt. A una distancia d, en la dirección de su máximo y en el espacio libre, la densidad de potencia es la de una esfera de radio d multiplicada por la ganancia, S = Pt·Gt/(4π·d²). La antena receptora, con ganancia Gr, la recoge con su área efectiva λ²·Gr/(4π):

Pr = Pt·Gt·Gr·(λ/(4π·d))²

Es la **fórmula de Friis** (Harald Friis la publicó en 1946 en *Proceedings of the IRE*). En decibelios, las ganancias y las pérdidas se suman: Pr(dBm) = Pt(dBm) + Gt(dBi) + Gr(dBi) − Lfs, con la **pérdida de espacio libre**

Lfs = 20·log10(4π·d/λ)

```python
def lfs_db(d, f):
    return 20 * math.log10(4 * math.pi * d * f / C0)


for f, d in ((868e6, 1000), (2.4e9, 1000), (2.4e9, 10)):
    print(f"{f / 1e6:6.0f} MHz, {d:5} m: {lfs_db(d, f):.1f} dB")
print(round(lfs_db(1000, 2.4e9) - lfs_db(1000, 868e6), 1))  # => 8.8
```

```text
   868 MHz,  1000 m: 91.2 dB
  2400 MHz,  1000 m: 100.1 dB
  2400 MHz,    10 m: 60.1 dB
```

Dos lecturas importantes. La pérdida crece 20 dB por década de distancia: diez veces más lejos, cien veces menos potencia. Y crece con la frecuencia: a 2,4 GHz se pierden 8,8 dB más que a 868 MHz a la misma distancia. Pero no porque «las ondas de frecuencia alta se atenúen más» en el espacio libre (no se atenúan nada: la energía solo se reparte por una esfera más grande); es porque el área efectiva de una antena de la misma ganancia es menor a frecuencia más alta. Con antenas del mismo **tamaño** en lugar de la misma ganancia, la frecuencia alta gana.

Friis tiene sus condiciones, y conviene no olvidarlas:

- **Campo lejano.** Las dos antenas tienen que estar en el campo lejano la una de la otra: d ≫ λ y, para antenas que no son pequeñas, d mayor que la **distancia de Fraunhofer**, 2D²/λ, con D la dimensión mayor de la antena. Más cerca, la onda no es todavía localmente plana sobre toda la antena.
- **Espacio libre.** Nada entre las antenas ni cerca de la línea que las une. En la práctica, lo que hay que mantener despejado es la **primera zona de Fresnel**, un elipsoide alrededor de esa línea con un radio máximo, en el centro del enlace, de √(λ·d/4). Si el suelo, un edificio o un árbol se meten en ella, aparecen reflexiones y difracción que cambian el resultado en muchos decibelios.
- **Adaptación y polarización.** La fórmula supone antenas adaptadas a sus líneas y con la misma polarización; si no, hay que restar las pérdidas correspondientes.

## Balance de un enlace: wifi y LoRa

Un **balance de enlace** es Friis con números reales: la potencia que permite la normativa, las ganancias de las antenas y la **sensibilidad** del receptor (la potencia mínima con la que descodifica bien). La diferencia entre lo que llega y la sensibilidad es el **margen**, que tiene que cubrir lo que Friis no ve: paredes, cuerpos, desvanecimientos por reflexiones.

**Los límites europeos.** La recomendación ERC 70-03 de la CEPT (edición de marzo de 2024), que recogen los planes nacionales de frecuencias (en España, el CNAF), fija para la banda de 2400–2483,5 MHz con modulaciones de banda ancha, como wifi, **100 mW de PIRE** (anexo 3, banda b), y para la subbanda de 868,0–868,6 MHz, donde trabaja LoRa en Europa, **25 mW de PRA** con un ciclo de trabajo de como mucho el **1 %** (anexo 1, banda h1.5). La **PIRE** (potencia isótropa radiada equivalente, *EIRP*) es la potencia entregada a la antena multiplicada por su ganancia en dBi; la **PRA** (potencia radiada aparente, *ERP*) es lo mismo respecto a un dipolo de media onda, así que PIRE = PRA + 2,15 dB. El límite es de lo que sale por la antena, no de lo que da el chip: un transmisor potente con una antena de ganancia alta tiene que bajar su potencia.

**Los receptores.** La hoja de datos del ESP32 (versión 5.3, tabla 5-6) da una potencia de transmisión típica de 19,5 dBm en 802.11b y una sensibilidad típica de −98 dBm a 1 Mbit/s (802.11b) y de −73 dBm a la velocidad más alta de 802.11n en 20 MHz (MCS7). La del SX1276 de Semtech (revisión 7, 2020) da, en la banda de 868 MHz con 125 kHz de ancho de banda, −123 dBm con factor de ensanchamiento SF7 y −136 dBm con SF12. Con todo eso, la **pérdida máxima admisible** y la distancia a la que se llegaría en el espacio libre, dejando un margen de 10 dB:

```python
def dbm(mw):
    return 10 * math.log10(mw)


def distancia_libre(perdida_db, f):
    return C0 / (4 * math.pi * f) * 10 ** (perdida_db / 20)


G_DIPOLO = 10 * math.log10(1.641)                   # 2,15 dBi
MARGEN = 10.0
enlaces = {
    "wifi 1 Mbit/s": (dbm(100), -98, 2.442e9),      # PIRE máxima, sensibilidad, frecuencia
    "wifi MCS7": (dbm(100), -73, 2.442e9),
    "LoRa SF7": (dbm(25) + G_DIPOLO, -123, 868.3e6),
    "LoRa SF12": (dbm(25) + G_DIPOLO, -136, 868.3e6),
}
for nombre, (pire, sensibilidad, f) in enlaces.items():
    perdida = pire + G_DIPOLO - sensibilidad - MARGEN
    print(f"{nombre:14}: PIRE {pire:5.2f} dBm, pérdida admisible {perdida:5.1f} dB, "
          f"espacio libre {distancia_libre(perdida, f) / 1e3:8.1f} km")
lora12 = dbm(25) + 2 * G_DIPOLO + 136 - MARGEN
print(round(lora12, 1), round(distancia_libre(lora12, 868.3e6) / 1e3))  # => 144.3 450
```

```text
wifi 1 Mbit/s : PIRE 20.00 dBm, pérdida admisible 110.2 dB, espacio libre      3.1 km
wifi MCS7     : PIRE 20.00 dBm, pérdida admisible  85.2 dB, espacio libre      0.2 km
LoRa SF7      : PIRE 16.13 dBm, pérdida admisible 131.3 dB, espacio libre    100.7 km
LoRa SF12     : PIRE 16.13 dBm, pérdida admisible 144.3 dB, espacio libre    449.8 km
```

![Gráfica en escalera del nivel de potencia a lo largo del enlace LoRa con SF12, en dBm, de −150 a +30. De izquierda a derecha: el transmisor entrega 14 dBm a la antena; la antena de dipolo suma 2,15 dB y la PIRE queda en 16,1 dBm, el límite de 25 mW de PRA; la pérdida de espacio libre a 10 km, de 111,2 dB, baja el nivel a −95,1 dBm; la antena receptora suma otros 2,15 dB y llegan −92,9 dBm a la entrada del receptor. Una línea horizontal discontinua marca la sensibilidad del SX1276, −136 dBm, y una flecha vertical entre el nivel recibido y esa línea indica un margen de 43,1 dB.](figures/27-link-budget.svg "Balance del enlace LoRa (SF12, 868 MHz) a 10 km en espacio libre: sobran 43 dB")

Los números de wifi se parecen a la experiencia: a la velocidad más alta, unos 200 m en espacio libre, que en un piso con paredes se quedan en unas pocas habitaciones. Lo que cambia entre 1 Mbit/s y MCS7 es la **sensibilidad**, 25 dB, porque una modulación más densa necesita más relación señal-ruido: la velocidad se paga en alcance. LoRa con SF12 llega a −136 dBm porque ensancha cada símbolo mucho más (y transmite muy despacio: con SF12 y 125 kHz, unos 290 bit/s según la misma hoja de datos), y con la misma lógica da cientos de kilómetros… en el espacio libre.

Esa última cifra no es realista, y ver por qué es lo útil del cálculo:

```python
def radio_fresnel(d, f):
    return math.sqrt(C0 / f * d / 4)


def horizonte_km(altura_m):
    return 3.57 * math.sqrt(altura_m)                # horizonte geométrico, Tierra de radio 6371 km


print(round(radio_fresnel(10e3, 868.3e6), 1), round(radio_fresnel(450e3, 868.3e6)))  # => 29.4 197
print(round(2 * horizonte_km(2.0), 1))  # => 10.1
```

A 868 MHz y 10 km, la primera zona de Fresnel tiene casi 30 m de radio en el centro del enlace: con las dos antenas a 2 m del suelo, el terreno se mete de lleno en ella. Y la curvatura de la Tierra corta la visión directa entre dos antenas a 2 m de altura a unos 10 km. Los récords de distancia de LoRa se consiguen con globos, montañas o satélites, con la zona de Fresnel despejada; en una ciudad, con edificios en medio, el alcance real se mide en unos pocos kilómetros, y lo que lo decide son la difracción, las reflexiones y los muros, que Friis no contiene. Para eso existen modelos de propagación empíricos (los de la UIT-R, por ejemplo) y, sobre todo, la medida en el sitio. Friis es el **techo**: si el balance en espacio libre no cierra, ningún entorno real lo va a arreglar.

!!! nota "Lo que es ley y lo que es modelo"
    La reciprocidad y la relación Ae = λ²G/(4π) son consecuencias de las ecuaciones de Maxwell en medios lineales y valen para cualquier antena. La corriente senoidal del dipolo es una aproximación (buena para hilos delgados: el capítulo 28 mide cuánto). La fórmula de Friis es exacta para dos antenas adaptadas, en campo lejano y en el espacio libre; en un enlace real es la cota superior. Las cifras de normativa y de las hojas de datos son las de las ediciones citadas: compruébalas en la vigente antes de diseñar.

## Con el ordenador

¿Cuánto pierde un enlace por tener las antenas mal orientadas? Dos dipolos de media onda, el receptor girado un ángulo α respecto al transmisor en el plano perpendicular a la línea que los une (un desajuste de polarización) o inclinado un ángulo β hacia la línea que los une (la onda le llega fuera de su máximo). En el primer caso la pérdida es cos²α; en el segundo, el diagrama del propio dipolo:

```python
def perdida_polarizacion_db(alfa_grados):
    c = math.cos(math.radians(alfa_grados))
    return -10 * math.log10(max(c * c, 1e-12)) + 0.0


def perdida_diagrama_db(beta_grados):
    theta = math.radians(90 - beta_grados)          # ángulo desde el eje del dipolo
    return -20 * math.log10(campo_dipolo(0.5, theta) / campo_dipolo(0.5, math.pi / 2)) + 0.0


for grados in (0, 30, 45, 60, 80):
    print(f"{grados:2}°: polarización {perdida_polarizacion_db(grados):5.2f} dB, diagrama {perdida_diagrama_db(grados):5.2f} dB")
print(round(perdida_polarizacion_db(45), 2), round(perdida_diagrama_db(45), 2))  # => 3.01 4.04
```

```text
 0°: polarización  0.00 dB, diagrama  0.00 dB
30°: polarización  1.25 dB, diagrama  1.76 dB
45°: polarización  3.01 dB, diagrama  4.04 dB
60°: polarización  6.02 dB, diagrama  7.58 dB
80°: polarización 15.21 dB, diagrama 17.24 dB
```

Un dipolo girado 45° pierde 3 dB por polarización; inclinado 45° hacia el otro, 4 dB porque el otro le queda fuera del máximo. Con los dos efectos a 60°, se van 13,6 dB: más que el margen de 10 dB del balance anterior. Es lo que pasa con un sensor LoRa montado de lado o una placa wifi con la antena paralela a la línea que la une al punto de acceso.

## Resumen

- Un **dipolo** delgado tiene una corriente casi senoidal, nula en las puntas. Su campo lejano es la suma de dipolos elementales con su desfase: no radia a lo largo de su eje y su lóbulo se estrecha al alargarlo, hasta que, pasado 1,25 λ, se parte.
- El **dipolo de media onda** tiene 73 Ω de resistencia de radiación, una directividad de 1,64 (2,15 dBi) y, con la corriente senoidal, Zin ≈ 73 + j42,5 Ω: se corta algo más corto que λ/2 para que resuene.
- **Directividad** = 4π·Umax/P; **ganancia** = eficiencia × directividad. Las pérdidas salen del efecto pelicular. Un hilo corto puede ser eficiente pero difícil de adaptar; una espira pequeña radia muy poco de lo que recibe.
- Un **monopolo** sobre un plano de masa equivale a un dipolo con su imagen: el de λ/4 tiene 36,5 Ω y 5,15 dBi con un plano infinito. Con un plano pequeño, el cable y el borde del plano forman parte de la antena.
- Por reciprocidad, una antena recibe con su diagrama de emisión y un **área efectiva** Ae = λ²G/(4π). La **polarización** cruzada cuesta cos²ψ.
- **Friis**: Pr = Pt·Gt·Gr·(λ/(4πd))². En dB, la pérdida de espacio libre crece 20 dB por década de distancia. Vale en campo lejano, con antenas adaptadas y con la zona de Fresnel despejada; en un enlace real es el techo.
- En Europa (ERC 70-03, 2024): wifi a 2,4 GHz hasta 100 mW de PIRE; LoRa en 868,0–868,6 MHz hasta 25 mW de PRA con un 1 % de ciclo de trabajo. El balance compara lo que llega con la sensibilidad del receptor y deja un margen para lo que Friis no ve.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué la pérdida de espacio libre aumenta con la frecuencia, si el vacío no absorbe nada? ¿Qué pasa con un enlace entre dos antenas parabólicas del mismo diámetro al subir de frecuencia?</summary>

La densidad de potencia a una distancia d no depende de la frecuencia: S = Pt·Gt/(4π·d²). Lo que depende es cuánto recoge la antena receptora: su área efectiva es λ²·G/(4π), y con la misma ganancia, a frecuencia más alta la antena es más pequeña y recoge menos. La «pérdida» de Friis mezcla la dispersión geométrica, que no depende de f, con el tamaño de la antena de referencia, que sí.

Con dos parabólicas del mismo diámetro, el área efectiva es fija (una fracción de su área física, típicamente entre el 50 y el 70 %), así que la ganancia de cada una crece con 1/λ²: G = 4π·Ae/λ². Con dos, Pr = Pt·Ae,t·Ae,r/(λ²·d²): al doblar la frecuencia, la potencia recibida se **multiplica por 4**, +6 dB. Por eso los radioenlaces de larga distancia usan frecuencias altas y antenas grandes: ganan directividad.

```python
def friis_parabolicas(pt, area_t, area_r, d, f):
    lam = C0 / f
    return pt * area_t * area_r / (lam * d) ** 2


p1 = friis_parabolicas(1.0, 0.3, 0.3, 10e3, 6e9)
p2 = friis_parabolicas(1.0, 0.3, 0.3, 10e3, 12e9)
print(round(10 * math.log10(p2 / p1), 2))  # => 6.02
```
</details>

<details class="ej" markdown="1">
<summary>2. Un módulo LoRa con un SX1276 puede dar hasta +20 dBm por su salida PA_BOOST. Lo conectas a una antena de 868 MHz que anuncia 3 dBi. ¿A qué potencia tienes que configurar el chip para cumplir el límite de 25 mW de PRA de la subbanda h1.5? ¿Y cuántos segundos por hora puedes transmitir?</summary>

El límite en PRA es 10·log10(25) = 13,98 dBm, es decir, 16,13 dBm de PIRE. Con 3 dBi de antena (y despreciando las pérdidas del cable, que en la práctica restan algo y juegan a tu favor), el chip puede entregar como mucho 16,13 − 3 = 13,1 dBm: hay que bajarlo casi 7 dB por debajo de lo que puede dar.

```python
pra_max = 10 * math.log10(25)
pire_max = pra_max + G_DIPOLO
print(round(pire_max - 3.0, 1), "dBm en el conector;", 0.01 * 3600, "s por hora")  # => 13.1 dBm en el conector; 36.0 s por hora
```

El 1 % de ciclo de trabajo son 36 s de transmisión por hora (la ERC 70-03 permite, como alternativa, técnicas de acceso como escuchar antes de transmitir). Con SF12 y 125 kHz, un paquete corto tarda del orden de un segundo en el aire, así que el ciclo de trabajo limita a unas pocas decenas de paquetes por hora: por eso los sensores LoRa envían pocos datos y espaciados, y por eso el factor de ensanchamiento se baja siempre que el enlace lo permite.
</details>

<details class="ej" markdown="1">
<summary>3. Tu placa con un ESP32 se conecta bien al router desde el salón (8 m, una pared), pero en la terraza (15 m, dos paredes y una ventana con vidrio bajo emisivo) pierde paquetes a la velocidad más alta y sigue conectada a 1 Mbit/s. Explícalo con el balance de enlace. ¿Qué cambiarías primero?</summary>

En el espacio libre, a 15 m y 2,44 GHz, se pierden 63,7 dB; con 20 dBm de PIRE y 2 dBi en la placa, llegarían unos −42 dBm, muy por encima de los −73 dBm que necesita MCS7. Así que lo que falla no es Friis, sino lo que Friis no ve: las paredes y, sobre todo, el vidrio bajo emisivo, que lleva una capa metálica muy fina para reflejar el infrarrojo y refleja también las microondas (es un conductor delgado; el capítulo 21 explica por qué basta una lámina fina para reflejar una onda plana). Entre las dos paredes y la ventana se pueden perder muchos decibelios (cuántos depende del vidrio y de la pared: hay que medirlo), y con más de unos 30 dB de pérdidas añadidas MCS7 se queda sin margen, mientras que 1 Mbit/s, con 25 dB más de sensibilidad, sigue funcionando. El router y la placa bajan solos de velocidad para mantener el enlace.

```python
llega = 20 + 2 - lfs_db(15, 2.442e9)
print(round(lfs_db(15, 2.442e9), 1), round(llega, 1), round(llega - (-73), 1))  # => 63.7 -41.7 31.3
```

Lo primero, antes de subir potencias (que no puedes: ya estás en el límite de PIRE), es mirar la antena y su entorno: que la antena de la placa no quede tapada por la caja, por un plano de masa o por la mano; que su polarización coincida con la del router (la sección «Con el ordenador»: 60° de desorientación ya cuestan 6 dB); y buscar un camino sin el vidrio metalizado, por ejemplo un repetidor o un punto de acceso en el lado de la terraza. Un buen indicador para hacerlo con datos es el RSSI que da el propio ESP32: medir antes y después de cada cambio.
</details>
