# Los parámetros de una línea

En la red de referencia, cada línea de 220 kV es una fila de una tabla: 0,06 Ω/km de resistencia, 0,40 Ω/km de reactancia y 9,0 nF/km de capacidad. Con esos tres números se arma la matriz de admitancias (capítulo 4) y sale el flujo de cargas. Pero nadie los mide en un laboratorio: salen de la geometría de la torre y del catálogo del conductor. Si un estudio usa una reactancia mal calculada, todas las tensiones y todos los flujos que salgan después están mal, y ningún solver lo va a avisar.

Este capítulo abre esa fila. Vas a calcular la resistencia de un conductor de aluminio-acero a partir de sus hilos, ver cuánto la cambian la temperatura y el efecto pelicular, deducir la inductancia y la capacidad de la geometría (radio medio geométrico, distancia media geométrica, imágenes en el suelo), entender por qué las líneas se transponen y por qué las de 400 kV llevan varios conductores por fase, y estimar cuándo aparece el efecto corona. Al final tendrás una torre de 220 kV **de ejemplo** que reproduce los valores por kilómetro de la red de referencia, y sabrás cuánto se separa cada uno. Necesitas la impedancia y los fasores de *Circuitos* (capítulos 21 y 22), el campo magnético de *Máquinas eléctricas y accionamientos* (capítulo 2) y su introducción a las componentes simétricas (capítulo 4).

## Lo que el modelo necesita de una línea

Una línea trifásica son tres conductores (más uno o dos cables de tierra en lo alto de la torre) colgados a lo largo de decenas o cientos de kilómetros. Lo que pasa en ella se describe con cuatro efectos repartidos por toda su longitud:

- la **resistencia** `r` de cada conductor, que convierte en calor parte de la potencia que pasa;
- la **inductancia** `l`: la corriente crea un campo magnético alrededor de los conductores y ese campo almacena energía; en alterna aparece como una reactancia `x = ωl` en serie;
- la **capacidad** `c`: los conductores están a una tensión respecto a los demás y al suelo, y el aire entre ellos es un dieléctrico; en alterna, una susceptancia `b = ωc` en paralelo;
- la **conductancia** `g` en paralelo: las fugas por los aisladores y el efecto corona. Es tan pequeña que casi siempre se toma como cero, y la red de referencia lo hace.

Todo se da **por kilómetro y por fase**, en el equivalente monofásico de la secuencia directa (*Máquinas*, capítulo 4). Que eso valga, con tres conductores que se influyen entre sí, lo explica la sección de la transposición.

La resistencia depende solo del conductor; la inductancia y la capacidad dependen sobre todo de **la torre**: de las distancias entre fases y del grosor del conductor, a través de un logaritmo. Como el logaritmo varía despacio, las líneas aéreas de todo el mundo tienen reactancias muy parecidas, entre 0,25 y 0,45 Ω/km, y capacidades de 8 a 14 nF/km. Un cable subterráneo, con los conductores a centímetros, tiene mucha menos inductancia y muchas veces más capacidad (capítulo 6).

## La resistencia: hilos de aluminio alrededor de un alma de acero

Las líneas aéreas de alta tensión usan casi siempre conductores de **aluminio con alma de acero** (ACSR en inglés, «LA» en la designación española de la UNE 21018): unos hilos de acero en el centro aguantan la tracción del vano y varias capas de hilos de aluminio, alrededor, llevan la corriente. El aluminio conduce peor que el cobre, pero pesa la tercera parte, y en un vano de 400 m el peso manda.

Para la torre de ejemplo tomo el conductor **Cardinal** (LA-545 en la designación española): 54 hilos de aluminio y 7 de acero, todos de 3,38 mm de diámetro, en tres capas de aluminio de 12, 18 y 24 hilos sobre el alma. Los catálogos de fabricantes dan unos 30,4 mm de diámetro exterior (30,38 mm en uno, 30,42 en las tablas que siguen la geometría ideal) y 0,0597 Ω/km en continua a 20 °C. Esos son los únicos datos de catálogo del capítulo; todo lo demás se calcula.

La resistencia en continua sale de la resistividad del aluminio de los conductores (0,028264 Ω·mm²/m a 20 °C, el 61 % IACS del aluminio estirado en frío de la norma IEC 60889, hoy sustituida por la IEC 62641, que citan los catálogos) y de la sección de los 54 hilos. El acero conduce unas siete veces peor y apenas cuenta. Hay un detalle: los hilos van **cableados**, enrollados en hélice, así que cada hilo es un poco más largo que el conductor, del orden de un 2 %.

```python
import cmath
import math

MU0 = 4e-7 * math.pi
EPS0 = 8.854187813e-12
F = 50
W = 2 * math.pi * F

D_HILO = 3.38e-3                     # m, diámetro de cada hilo del Cardinal
CAPAS = [(12, 6.76e-3), (18, 10.14e-3), (24, 13.52e-3)]   # (hilos, radio de sus centros)
RADIO = 13.52e-3 + D_HILO / 2        # m, radio exterior
RHO_AL = 2.8264e-8                   # ohmios·m a 20 °C
CABLEADO = 1.02                      # los hilos en hélice son un 2 % más largos

seccion = sum(n for n, _ in CAPAS) * math.pi * (D_HILO / 2) ** 2
r_cc = RHO_AL / seccion * CABLEADO * 1000          # ohmios por km
print(round(seccion * 1e6, 1), "mm2 de aluminio;", round(2 * RADIO * 1000, 2), "mm")  # => 484.5 mm2 de aluminio; 30.42 mm
print(round(r_cc, 4), "ohmios/km")  # => 0.0595 ohmios/km
```

0,0595 frente a los 0,0597 del catálogo: un 0,3 % de diferencia, que es lo que se puede pedir a un factor de cableado redondeado. La red de referencia usa 0,06 Ω/km, que es este valor redondeado **a 20 °C**.

### La temperatura

Un conductor que lleva su corriente máxima en un día de verano no está a 20 °C. Las líneas aéreas se diseñan para temperaturas de servicio de 50 a 85 °C, según el proyecto, y la resistencia del aluminio crece con un coeficiente de 0,00403 por kelvin (el mismo que trae pandapower en sus tipos de línea normalizados, en la columna `alpha`):

```python
ALFA = 0.00403

def r_a(temperatura, r20=0.0597):
    return r20 * (1 + ALFA * (temperatura - 20))

for t in (20, 50, 75, 85):
    print(t, round(r_a(t), 4))
```

```text
20 0.0597
50 0.0669
75 0.0729
85 0.0753
```

A 75 °C la resistencia es un 22 % mayor que a 20 °C. Para un flujo de cargas no es grave, porque en una línea de transporte `r` es la séptima parte de `x` y casi no mueve las tensiones; para las **pérdidas** sí lo es, porque son proporcionales a `r`. Además, el aluminio caliente se dilata, la catenaria baja y la distancia al suelo se reduce: el **límite térmico** de una línea (el 1,0 kA de la red de referencia) no lo fija que el aluminio se funda, sino la flecha máxima que permite el reglamento de líneas de alta tensión. Por eso los operadores calculan la capacidad de las líneas con la temperatura ambiente y el viento (*dynamic line rating*): la misma línea lleva más en invierno que en una tarde de agosto sin viento.

## El efecto pelicular

En alterna, la corriente no se reparte igual por toda la sección. La parte central del conductor está rodeada por más flujo magnético que la exterior, así que tiene más inductancia, y la corriente prefiere ir por fuera. La resistencia efectiva sube. La escala del efecto es la **profundidad de penetración** `δ = √(ρ/(π·f·μ0))`, la distancia a la que la densidad de corriente cae a 1/e:

```python
delta = math.sqrt(RHO_AL / (math.pi * F * MU0))
print(round(delta * 1000, 2), "mm en aluminio a 50 Hz")  # => 11.97 mm en aluminio a 50 Hz
```

Doce milímetros, del orden del radio del conductor: el efecto existe, pero es pequeño. Para un conductor macizo y cilíndrico, la solución de las ecuaciones de Maxwell en su interior es una **función de Bessel**. La impedancia interna por metro es `Z = (k·ρ / (2π·a)) · J0(k·a) / J1(k·a)`, con `k = (1 − j)/δ` y `a` el radio. Las funciones de Bessel de argumento complejo no están en la biblioteca estándar, pero su serie de potencias converge enseguida para argumentos de este tamaño:

```python
def bessel_j(orden, z, terminos=60):
    """J_orden(z) por su serie de potencias (vale para |z| de unas pocas unidades)."""
    termino = (z / 2) ** orden / math.factorial(orden)
    total = 0
    for k in range(terminos):
        total += termino
        termino *= -((z / 2) ** 2) / ((k + 1) * (k + 1 + orden))
    return total

def rac_rcc(radio, rho=RHO_AL, f=F):
    k = (1 - 1j) / math.sqrt(rho / (math.pi * f * MU0))
    z = k * rho / (2 * math.pi * radio) * bessel_j(0, k * radio) / bessel_j(1, k * radio)
    return z.real / (rho / (math.pi * radio**2))

print(round(rac_rcc(0.005), 4), round(rac_rcc(RADIO), 3), round(rac_rcc(0.03), 3))  # => 1.0006 1.052 1.509
```

Un hilo de aluminio de 1 cm de diámetro no nota el efecto (0,06 %); un conductor macizo del tamaño del Cardinal tendría un 5 % más de resistencia en alterna; uno de 6 cm, un 51 %. El Cardinal real está mejor que el macizo: su centro es acero, que lleva muy poca corriente, y el aluminio ocupa justo la corona exterior, donde la corriente quiere ir. La resistencia que se pone en un estudio es la de **alterna a la temperatura de servicio**, la que dan los catálogos; la red de referencia simplifica y usa la de continua a 20 °C.

## La inductancia: el flujo dentro y fuera del conductor

La corriente `I` de un conductor recto y largo crea alrededor un campo `B = μ0·I/(2π·x)` a la distancia `x`. El flujo que abraza al conductor entre su superficie y una distancia `D` es la integral de ese campo, `μ0·I/(2π)·ln(D/r)`; dentro del conductor, el campo crece linealmente desde el centro y suma un flujo interno que equivale a `μ0/(8π)` por metro. Juntando los dos, la inductancia queda como si todo el flujo fuese externo pero empezase en un radio algo menor que el real:

```text
l = (μ0 / 2π) · ln(D / r')        con r' = e^(−1/4) · r = 0,7788 · r   (conductor macizo)
```

Ese `r'` es el **radio medio geométrico** (RMG, o GMR en inglés) del conductor. No es una distancia que se pueda señalar: es la media geométrica de las distancias entre todos los pares de puntos de la sección, y es lo que hace que un conductor de forma rara se comporte, magnéticamente, como un tubo infinitamente delgado de ese radio. Con 54 hilos de aluminio, se calcula con la misma definición, sobre los hilos: la media geométrica de las 54 × 54 distancias entre centros, poniendo en la diagonal el RMG de cada hilo, `0,7788 · r_hilo`. El acero se ignora, porque no lleva corriente apreciable.

```python
def hilos():
    """Centros de los 54 hilos de aluminio; la capa de 18 va girada medio hilo."""
    puntos = []
    for n, radio in CAPAS:
        giro = math.pi / n if n == 18 else 0.0
        puntos += [cmath.rect(radio, 2 * math.pi * k / n + giro) for k in range(n)]
    return puntos

def rmg(puntos, radio_hilo):
    suma = 0.0
    for p in puntos:
        for q in puntos:
            suma += math.log(0.7788 * radio_hilo if p == q else abs(p - q))
    return math.exp(suma / len(puntos) ** 2)

RMG = rmg(hilos(), D_HILO / 2)
print(round(RMG * 1000, 2), "mm;", round(RMG / RADIO, 3), "veces el radio")  # => 12.32 mm; 0.81 veces el radio
```

12,32 mm, 0,81 veces el radio exterior: el valor que dan las tablas de conductores para un ACSR de tres capas de aluminio, aquí deducido de la geometría. Fíjate en que está por encima del 0,7788 del conductor macizo: los hilos están en la corona, lejos del centro, y su flujo interno pesa menos.

![Sección transversal del conductor Cardinal, de 30,42 mm de diámetro. En el centro, siete hilos de acero de 3,38 mm (uno central y seis alrededor), en gris. Alrededor, tres capas de hilos de aluminio del mismo diámetro: 12 hilos con sus centros a 6,76 mm del eje, 18 a 10,14 mm y 24 a 13,52 mm, en azul. Una circunferencia discontinua de 12,32 mm de radio marca el radio medio geométrico, dentro de la capa exterior, y otra continua el radio exterior de 15,21 mm.](figures/05-cardinal-strands.svg "El conductor Cardinal: 54 hilos de aluminio sobre un alma de 7 de acero, y su radio medio geométrico")

## Tres fases: distancia media geométrica y transposición

En una línea trifásica, el flujo que abraza a la fase a lo crean las tres corrientes. Si los tres conductores estuvieran en los vértices de un triángulo equilátero de lado `D`, la simetría haría que cada fase viese lo mismo, y como las tres corrientes suman cero, la inductancia por fase sería exactamente `(μ0/2π)·ln(D/RMG)`. Las torres reales rara vez son así: la de 220 kV de ejemplo lleva las tres fases **en horizontal**, a 6 m entre fases contiguas y 12 m entre las de los extremos, a una altura media de 18 m sobre el suelo, y un cable de tierra por encima de la fase central.

![Silueta de una torre de 220 kV de un circuito, de ejemplo. Tres conductores, las fases a, b y c, en horizontal sobre una cruceta, a 6 m entre fases contiguas, a una altura media de 18 m sobre el suelo. Encima de la fase central, un cable de tierra. Debajo del suelo, como círculos grises huecos, las imágenes a, b y c prima de los tres conductores, a 18 m bajo la superficie, que se usan para calcular la capacidad. Una cota marca los 6 m entre fases, otra los 18 m de altura y otra los 36 m entre un conductor y su imagen.](figures/05-tower-geometry.svg "La torre de ejemplo: fases en horizontal a 6 m, a 18 m del suelo, con las imágenes del método de las cargas imagen")

Con esa disposición, la fase central está más cerca de las otras dos que cualquiera de los extremos, y las tres inductancias salen distintas. Para verlo hay que escribir la línea completa como una matriz: cada fase tiene una **impedancia propia** `Zii` y una **mutua** `Zij` con cada una de las otras. La tierra hace de conductor de retorno, y su efecto se calcula con las ecuaciones de **Carson** (1926); su forma simplificada, la de los libros de texto de sistemas de potencia, sustituye el suelo por un conductor ficticio a una profundidad `De = 658,5·√(ρ/f)` metros, con una resistencia de `π²·f·10⁻⁴` Ω/km:

```python
RHO_SUELO = 100                         # ohmios·m, un terreno corriente
DE = 658.5 * math.sqrt(RHO_SUELO / F)   # m
R_TIERRA = math.pi**2 * F * 1e-4        # ohmios/km
X = [-6.0, 0.0, 6.0]                    # m, posición horizontal de las fases a, b y c
R_CONDUCTOR = 0.0597

def z_fases(posiciones, r=R_CONDUCTOR, rmg_=RMG):
    """Matriz 3x3 de impedancias por km, con el retorno por tierra de Carson simplificado."""
    k = W * 2e-7 * 1000                 # ohmios/km por neperio
    z = [[0j] * 3 for _ in range(3)]
    for i in range(3):
        for j in range(3):
            if i == j:
                z[i][j] = r + R_TIERRA + 1j * k * math.log(DE / rmg_)
            else:
                z[i][j] = R_TIERRA + 1j * k * math.log(DE / abs(posiciones[i] - posiciones[j]))
    return z

ZF = z_fases(X)
print(round(DE), round(R_TIERRA, 4))  # => 931 0.0493
print([round(ZF[0][j].imag, 3) for j in range(3)])  # => [0.706, 0.317, 0.273]
```

La reactancia propia (0,706 Ω/km) y las mutuas son grandes; a la red equilibrada le importa su combinación, y para separarla están las componentes simétricas de *Máquinas* (capítulo 4): `Zs = A⁻¹·Z·A`, con la matriz `A` de Fortescue. Si la línea fuese perfectamente simétrica, la matriz de secuencias sería diagonal: directa, inversa y homopolar, cada una por su lado.

```python
A_ = cmath.rect(1, 2 * math.pi / 3)
A = [[1, 1, 1], [1, A_**2, A_], [1, A_, A_**2]]
A_INV = [[x / 3 for x in fila] for fila in [[1, 1, 1], [1, A_, A_**2], [1, A_**2, A_]]]

def producto(m, n):
    return [[sum(m[i][k] * n[k][j] for k in range(3)) for j in range(3)] for i in range(3)]

def secuencias(z):
    return producto(producto(A_INV, z), A)

ZS = secuencias(ZF)
print(round(ZS[1][1].imag, 4), round(abs(ZS[2][1]), 4))  # => 0.4033 0.029
```

La reactancia de secuencia directa es 0,4033 Ω/km, pero la matriz no es diagonal: el término `Z21`, de 0,029 Ω/km, dice que una corriente de secuencia directa induce una tensión de secuencia **inversa**. Con corrientes equilibradas, la línea desequilibra las tensiones del final, y eso calienta los motores (*Máquinas*, capítulo 4).

La solución es la **transposición**: cada fase ocupa cada una de las tres posiciones durante un tercio del recorrido, cambiando de sitio en torres especiales. La matriz de la línea completa es la media de las tres:

```python
def media(*matrices):
    return [[sum(m[i][j] for m in matrices) / len(matrices) for j in range(3)] for i in range(3)]

rotaciones = [[X[(i + k) % 3] for i in range(3)] for k in range(3)]
ZT = media(*(z_fases(p) for p in rotaciones))
ZST = secuencias(ZT)
print(round(abs(ZST[2][1]), 6), round(ZST[1][1].real, 4), round(ZST[1][1].imag, 4))  # => 0.0 0.0597 0.4033
print(round(ZST[0][0].real, 4), round(ZST[0][0].imag, 4))  # => 0.2077 1.3107
```

Con la línea transpuesta, la matriz de secuencias es diagonal y la impedancia directa queda en `0,0597 + j0,4033` Ω/km. Observa que la tierra ha desaparecido de la directa: las tres corrientes de secuencia directa suman cero y no vuelven por el suelo. La fórmula que queda es la del triángulo equilátero con un lado igual a la **distancia media geométrica** (DMG) de las tres distancias entre fases:

```python
DMG = (6 * 6 * 12) ** (1 / 3)
x_directa = W * 2e-7 * 1000 * math.log(DMG / RMG)
print(round(DMG, 3), "m;", round(x_directa, 4), "ohmios/km")  # => 7.56 m; 0.4033 ohmios/km
```

La red de referencia usa x = 0,40 Ω/km: la torre de ejemplo reproduce la reactancia con un 0,8 % de diferencia.

La **homopolar**, en cambio, sí ve la tierra: las tres corrientes van en fase, vuelven por el suelo, y el resultado es `0,208 + j1,311` Ω/km. La red de referencia usa r0 = 0,18 y x0 = 1,20. La diferencia (un 9 % en la reactancia) se explica: el cálculo ignora el **cable de tierra**, que da a la corriente homopolar un retorno más cercano que el suelo, y `De` depende de una resistividad del terreno que varía mucho a lo largo de una línea. Los capítulos 14 y 15 la usarán para las faltas a tierra.

## La capacidad

La capacidad sale de la misma geometría, con un cambio: ahora la magnitud que importa es la **carga** del conductor, que se reparte por su superficie. Por eso en la capacidad se usa el radio exterior `r` (15,21 mm) y no el RMG. Para las tres fases transpuestas sin tener en cuenta el suelo:

```text
c = 2π·ε0 / ln(DMG / r)
```

El suelo es un conductor, y un conductor cargado frente a un plano conductor se comporta como si hubiera una **carga imagen** de signo contrario a la misma distancia por debajo del plano (la figura de la torre las dibuja). Con las imágenes, cada conductor tiene un **coeficiente de potencial** propio `ln(2h/r)` y uno mutuo `ln(D'ij/Dij)` con los demás, donde `D'ij` es la distancia a la imagen del otro. La matriz de coeficientes de potencial es a la capacidad lo que la de impedancias es a la inductancia, y se trata igual: se transpone haciendo la media y se pasa a secuencias.

```python
ALTURA = 18.0

def coeficientes(posiciones, h=ALTURA, r=RADIO):
    p = [[0.0] * 3 for _ in range(3)]
    for i in range(3):
        for j in range(3):
            d = abs(posiciones[i] - posiciones[j])
            p[i][j] = math.log(2 * h / r) if i == j else math.log(math.hypot(d, 2 * h) / d)
    return p

PT = media(*(coeficientes(p) for p in rotaciones))
c_imagenes = 2 * math.pi * EPS0 / (PT[0][0] - PT[0][1]) * 1e12     # nF/km
c_sin_suelo = 2 * math.pi * EPS0 / math.log(DMG / RADIO) * 1e12
print(round(c_sin_suelo, 3), round(c_imagenes, 3), "nF/km")  # => 8.961 8.999 nF/km
```

Sin suelo, 8,96 nF/km; con el suelo a 18 m, 9,00. La red de referencia usa 9,0 nF/km: la torre de ejemplo la reproduce. El suelo sube la capacidad menos de un 0,5 % porque los conductores están mucho más lejos de él (36 m a su imagen) que entre sí (6 m). En la homopolar no es así: las tres fases suben y bajan a la vez, el campo va del haz de conductores al suelo y la capacidad homopolar es mucho menor que la directa (5,0 nF/km en la red de referencia).

| Parámetro por km | Torre de ejemplo | Red de referencia | Diferencia |
|---|---|---|---|
| r (20 °C) | 0,0597 Ω | 0,06 Ω | −0,5 % |
| x | 0,4033 Ω | 0,40 Ω | +0,8 % |
| c | 9,00 nF | 9,0 nF | 0 % |
| r0 | 0,208 Ω | 0,18 Ω | +15 % (sin cable de tierra) |
| x0 | 1,311 Ω | 1,20 Ω | +9 % (sin cable de tierra) |

## Varios conductores por fase

Las líneas de 400 kV de la red de transporte española no llevan un conductor por fase, sino un **haz** de dos, tres o cuatro, separados unos 40 cm por espaciadores. El haz cambia las dos magnitudes geométricas a la vez. Para la inductancia, el haz de `n` conductores en una circunferencia de radio `R` equivale a un conductor con un RMG de `(n · RMG · R^(n−1))^(1/n)`; para la capacidad, la misma fórmula con el radio exterior. Los dos son mucho mayores que los de un conductor suelto. Con una torre de 400 kV de ejemplo, de 11 m entre fases contiguas, y Cardinal:

```python
def haz(n, radio_o_rmg, separacion=0.4):
    if n == 1:
        return radio_o_rmg
    r_circ = separacion / (2 * math.sin(math.pi / n))
    return (n * radio_o_rmg * r_circ ** (n - 1)) ** (1 / n)

DMG_400 = 11 * 2 ** (1 / 3)
U_400 = 400e3
for n in (1, 2, 3, 4):
    x = W * 2e-7 * 1000 * math.log(DMG_400 / haz(n, RMG))
    c = 2 * math.pi * EPS0 / math.log(DMG_400 / haz(n, RADIO))
    zc = math.sqrt(x / (W * c * 1000))
    print(n, round(x, 3), round(c * 1e12, 2), round(U_400**2 / zc / 1e6))
```

```text
1 0.441 8.16 386
2 0.332 10.74 510
3 0.296 12.0 571
4 0.272 13.01 620
```

La última columna es la **potencia natural** (SIL) de la línea en MW, que el capítulo 6 explicará: la potencia con la que una línea ni consume ni genera reactiva. Pasar de uno a tres conductores baja la reactancia un tercio y sube la potencia natural casi un 50 %: con la misma torre, la línea transporta mucho más antes de que la caída de tensión o la estabilidad la limiten. Los tipos normalizados de líneas de 220 y 380 kV de pandapower tienen reactancias de 0,25 a 0,29 Ω/km, valores de haces.

![Gráfica con dos curvas frente al número de conductores por fase, de 1 a 4, para la torre de 400 kV de ejemplo con conductores Cardinal separados 40 cm. En azul, la reactancia por km, que baja de 0,441 a 0,332, 0,296 y 0,272 ohmios por km. En amarillo, el campo eléctrico en la superficie de cada conductor, en kilovoltios eficaces por centímetro, que baja de 22,3 a 14,7, 10,9 y 8,9. Dos líneas horizontales discontinuas marcan el campo de inicio del corona visible según la fórmula de Peek: 22,4 kV/cm al nivel del mar y 19,4 kV/cm con el aire al 85 % de su densidad, como a unos 1500 m de altitud.](figures/05-bundle-effect.svg "Haces de conductores en 400 kV: menos reactancia y menos campo en la superficie")

## El efecto corona

La otra razón de los haces es el **efecto corona**. Junto a la superficie de un conductor, el campo eléctrico es mucho más intenso que en el resto del aire. Si supera la rigidez del aire, unos 30 kV/cm de pico en condiciones normales, el aire de esa capa fina se ioniza: aparece un zumbido, un resplandor violeta visible de noche, interferencias de radio y, sobre todo, **pérdidas** de potencia que crecen muy deprisa con la tensión y con la lluvia. Es la conductancia `g` que el modelo desprecia, mientras no la despierte la tensión.

Peek midió en la década de 1910 el campo al que empieza el corona visible en conductores cilíndricos paralelos y dejó una fórmula empírica que sigue en los textos de alta tensión: `ev = 30 · m · δr · (1 + 0,301/√(δr·r))` kV/cm de pico, con el radio `r` en centímetros, `δr` la densidad relativa del aire (1 a nivel del mar y 25 °C) y `m` un factor de superficie (1 para un tubo pulido, de 0,83 a 0,87 para un conductor cableado; los valores son los del libro de Peek, *Dielectric phenomena in high voltage engineering*). El campo en la superficie de un conductor de una línea transpuesta es, aproximadamente, `U_fase / (r · ln(DMG/r))`:

```python
def campo_superficie(u_linea, dmg, r):
    """kV/cm eficaces en la superficie de un conductor (sin haz, sin suelo)."""
    return u_linea / math.sqrt(3) / (r * 100 * math.log(dmg / r)) / 1000

def peek(r, m=0.85, densidad=1.0):
    """Campo de inicio del corona visible, de Peek, en kV/cm eficaces."""
    r_cm = r * 100
    return 30 * m * densidad * (1 + 0.301 / math.sqrt(densidad * r_cm)) / math.sqrt(2)

print(round(campo_superficie(220e3, DMG, RADIO), 1), round(campo_superficie(400e3, DMG_400, RADIO), 1))  # => 13.5 22.3
print(round(peek(RADIO), 1), round(peek(RADIO, densidad=0.85), 1))  # => 22.4 19.4
```

En la torre de 220 kV, el campo en la superficie es de 13,5 kV/cm eficaces, lejos de los 22,4 de Peek. Con un solo Cardinal a 400 kV, el campo llega a 22,3: justo en el umbral al nivel del mar, y por encima en una línea que cruce una sierra a 1500 m, donde el aire es menos denso. Con tres conductores por fase, el campo baja a 10,9 kV/cm. El haz no es un lujo: a 400 kV, sin él, la línea viviría en corona.

Son órdenes de magnitud: el umbral de Peek es el del aire seco y limpio, con lluvia el corona empieza antes, y los proyectos reales dimensionan con márgenes y medidas de ruido audible y radiointerferencia. La tendencia sí es segura: las tensiones más altas llevan siempre haces más grandes.

## Con el ordenador

El experimento: meter en el flujo de cargas de la red de referencia los parámetros de la torre de este capítulo, con la temperatura de servicio, y ver qué cambia. Primero, la red tal cual:

```python
import warnings

warnings.filterwarnings("ignore")
import pandapower as pp

def red_referencia():
    net = pp.create_empty_network(sn_mva=100, f_hz=50)
    n = [pp.create_bus(net, 220, name=f"N{i}") for i in range(1, 6)]
    g1 = pp.create_bus(net, 20, name="G1")
    g3 = pp.create_bus(net, 20, name="G3")
    linea = dict(r_ohm_per_km=0.06, x_ohm_per_km=0.40, c_nf_per_km=9.0, max_i_ka=1.0,
                 r0_ohm_per_km=0.18, x0_ohm_per_km=1.20, c0_nf_per_km=5.0)
    for i, j, km in [(1, 2, 60), (1, 3, 80), (2, 4, 50), (3, 4, 40), (3, 5, 70), (4, 5, 30)]:
        pp.create_line_from_parameters(net, n[i - 1], n[j - 1], km, **linea, name=f"L{i}{j}")
    for lado_bt, lado_at, s in [(g1, n[0], 500), (g3, n[2], 250)]:
        pp.create_transformer_from_parameters(
            net, lado_at, lado_bt, sn_mva=s, vn_hv_kv=220, vn_lv_kv=20, vk_percent=12, vkr_percent=0.3,
            pfe_kw=0, i0_percent=0, shift_degree=0, vector_group="YNd", vk0_percent=12, vkr0_percent=0.3,
            mag0_percent=100, mag0_rx=0, si0_hv_partial=0.9)
    pp.create_gen(net, g1, p_mw=0, vm_pu=1.05, slack=True, sn_mva=500, vn_kv=20, xdss_pu=0.20,
                  rdss_ohm=0.011, cos_phi=0.85, name="G1")
    pp.create_gen(net, g3, p_mw=150, vm_pu=1.04, sn_mva=250, vn_kv=20, xdss_pu=0.20,
                  rdss_ohm=0.022, cos_phi=0.85, name="G3")
    for k, p, q in [(2, 200, 80), (4, 150, 50), (5, 100, 40)]:
        pp.create_load(net, n[k - 1], p_mw=p, q_mvar=q, name=f"C{k}")
    return net

def estudio(r, x, c):
    net = red_referencia()
    net.line["r_ohm_per_km"], net.line["x_ohm_per_km"], net.line["c_nf_per_km"] = r, x, c
    pp.runpp(net, numba=False)
    perdidas = net.res_line.pl_mw.sum() + net.res_trafo.pl_mw.sum()
    return net.res_bus.vm_pu[1], perdidas

base = estudio(0.06, 0.40, 9.0)
print(round(base[0], 4), round(base[1], 2))  # => 0.9696 7.78
```

N2 a 0,9696 p.u. y 7,78 MW de pérdidas, los valores de la red de referencia. Ahora, con la torre de este capítulo: la reactancia y la capacidad calculadas, y la resistencia de catálogo, primero a 20 °C y después a 75 °C con el 2 % del efecto pelicular (un valor de orden, entre el 0 % de la continua y el 5 % del conductor macizo):

```python
torre_20 = estudio(0.0597, round(x_directa, 4), round(c_imagenes, 2))
torre_75 = estudio(r_a(75) * 1.02, round(x_directa, 4), round(c_imagenes, 2))
print(round(torre_20[0], 4), round(torre_20[1], 2))  # => 0.9693 7.75
print(round(torre_75[0], 4), round(torre_75[1], 2))  # => 0.9659 9.5
```

La reactancia calculada mueve la tensión de N2 tres diezmilésimas. La temperatura, en cambio, sube las pérdidas de 7,8 a 9,5 MW: un 22 % más. Si un estudio de pérdidas, o el cálculo de una tarifa de acceso, usa la resistencia a 20 °C, se queda corto por esa cantidad. La tensión lo nota poco (cuatro milésimas en N2), porque en una línea de transporte la caída la manda `x`: es la regla del capítulo 2, la reactiva y la tensión van con la reactancia.

## Avería

Un compañero ha pedido a un asistente de IA un script que calcule los parámetros de la torre de 220 kV de ejemplo «para meterlos en pandapower». El script devuelve x = 0,3888 Ω/km y c = 9,307 nF/km. Los dos se separan de lo calculado aquí (0,403 y 9,00) en sentidos opuestos, y el RMG y el radio que usa son los buenos (12,32 y 15,21 mm). El script es corto y está bien comentado. ¿Qué ha hecho mal?

<details class="ej" markdown="1">
<summary>Solución</summary>

Si el RMG y el radio están bien, el error tiene que estar en la otra mitad del logaritmo: la distancia. Una reactancia **menor** y una capacidad **mayor** que las buenas, a la vez, apuntan a una distancia demasiado **pequeña**. Basta despejarla de cualquiera de los dos valores:

```python
d_x = RMG * math.exp(0.3888 / (W * 2e-7 * 1000))
d_c = RADIO * math.exp(2 * math.pi * EPS0 / 9.307e-12)
print(round(d_x, 2), round(d_c, 2))  # => 6.0 6.0
```

Las dos dan 6 m: el script usa la distancia entre fases **contiguas** en lugar de la distancia media geométrica, como si la torre fuese un triángulo equilátero de 6 m de lado. En una torre con las fases en horizontal, la distancia entre los extremos es de 12 m y la DMG es 7,56 m.

Un error así no da ningún aviso: el flujo converge y los números tienen el orden de siempre. Se pilla despejando la distancia equivalente y comparándola con la torre. La lección para revisar código generado: en una fórmula con un logaritmo de un cociente de distancias, comprueba qué distancia es cada una.
</details>

## Resumen

- Los parámetros por km de una línea (r, x, c y una g casi nula) salen del conductor y de la geometría de la torre; la inductancia y la capacidad dependen de ella a través de un logaritmo, y por eso todas las líneas aéreas se parecen.
- La resistencia sale de la sección de aluminio y del cableado; crece un 22 % de 20 a 75 °C, y eso pesa en las pérdidas mucho más que en las tensiones. El efecto pelicular a 50 Hz es pequeño en un conductor de 3 cm y grande en uno macizo de 6.
- La inductancia usa el **radio medio geométrico** (12,32 mm en el Cardinal, 0,81 veces su radio) y la capacidad, el radio exterior; las dos usan la **distancia media geométrica** entre fases.
- Una línea sin transponer acopla la secuencia directa con la inversa y desequilibra las tensiones; la **transposición** hace diagonal la matriz de secuencias.
- La homopolar ve el retorno por tierra (Carson) y sale unas tres veces mayor que la directa; el cable de tierra la reduce.
- Los **haces** de conductores bajan la reactancia, suben la potencia natural y bajan el campo en la superficie, que a 400 kV con un conductor por fase rozaría el umbral del **efecto corona**.
- La torre de ejemplo (Cardinal, fases en horizontal a 6 m, 18 m de altura) reproduce la red de referencia: 0,0597 Ω/km, 0,4033 Ω/km y 9,00 nF/km.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué la inductancia se calcula con el radio medio geométrico y la capacidad con el radio exterior? ¿Qué pasaría con la capacidad de un conductor hueco del mismo diámetro exterior?</summary>

La inductancia mide el flujo magnético que abraza la corriente, y la corriente circula por **toda** la sección del conductor: el flujo que hay dentro del propio conductor cuenta, y el RMG es la manera de meterlo en la fórmula como si todo fuese externo. La capacidad mide la carga que hace falta para una tensión, y la carga de un conductor en equilibrio está en su **superficie**: dentro no hay campo eléctrico. Por eso solo importa el radio exterior.

Un conductor hueco del mismo diámetro tendría **la misma capacidad**, porque su superficie es la misma. Su RMG sería mayor (toda la corriente lejos del centro; un tubo infinitamente fino tiene un RMG igual a su radio), así que su inductancia sería un poco menor:

```python
x_macizo = W * 2e-7 * 1000 * math.log(DMG / RMG)
x_tubo = W * 2e-7 * 1000 * math.log(DMG / RADIO)
print(round(x_macizo, 4), round(x_tubo, 4))  # => 0.4033 0.3901
```

Es la idea de los conductores de los cables de alta tensión con el centro hueco (para aceite o refrigeración) y, llevada al extremo, la de los haces: repartir el metal lejos del centro.
</details>

<details class="ej" markdown="1">
<summary>2. ¿Por qué la reactancia homopolar depende de la resistividad del terreno y la directa no?</summary>

Porque solo la homopolar vuelve por el suelo. Las tres corrientes de secuencia directa suman cero en cada instante: lo que sale por una fase vuelve por las otras dos, y el campo magnético queda confinado cerca de los conductores, a distancias del orden de la DMG. Las tres corrientes homopolares van en fase, así que su suma (tres veces la de cada fase) tiene que volver por la tierra y por el cable de tierra. El terreno es un conductor malo y grueso, y la corriente se reparte en profundidad, tanto más cuanto más resistivo es: eso es la profundidad equivalente `De` de Carson, que crece con `√ρ`. Cuanto más hondo vuelve la corriente, mayor es el área de la espira y mayor la inductancia. En la fórmula del capítulo, `De` aparece en la homopolar y se cancela en la directa (`Zs − Zm` resta los dos logaritmos con `De`). Por eso un estudio de faltas a tierra (capítulo 15) necesita datos del terreno que un flujo de cargas no necesita.
</details>

<details class="ej" markdown="1">
<summary>3. Un estudio de pérdidas de una línea de 220 kV de 80 km que lleva 300 A todo el año usa la resistencia de continua a 20 °C. El conductor trabaja a unos 50 °C de media. ¿Cuánta energía al año se queda fuera del estudio?</summary>

Las pérdidas de las tres fases son `3·I²·R`. Con la resistencia a 20 °C y a 50 °C (sin contar el efecto pelicular, que sumaría algo más):

```python
km, corriente, horas = 80, 300, 8760
for t in (20, 50):
    perdidas_mw = 3 * corriente**2 * r_a(t) * km / 1e6
    print(t, round(perdidas_mw, 3), round(perdidas_mw * horas))
```

```text
20 1.29 11296
50 1.445 12662
```

La diferencia es de unos 1370 MWh al año: un 12 % de las pérdidas. Por eso un estudio de pérdidas serio usa la resistencia a la temperatura de servicio, que depende de la corriente, del sol y del viento; ese bucle lo resuelven los modelos térmicos de conductores, y pandapower trae uno opcional para el flujo de cargas (`tdpf`), pero el de la red de referencia no lo usa.
</details>
