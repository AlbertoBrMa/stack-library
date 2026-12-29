# Inductancia y energía magnética

En *Circuitos* la inductancia era un número de la hoja de datos: v = L·di/dt, con L en henrios y una fórmula para el solenoide largo (capítulo 15 de *Circuitos*). En *Máquinas* salía del circuito magnético, N² dividido por la reluctancia (capítulo 2 de *Máquinas*), y en *Diseño de placas*, de unas fórmulas para pistas y lazos (capítulo 9 de *Diseño de placas*). Las tres son casos particulares de una sola idea, que este capítulo explica desde los campos: **la inductancia es el flujo que una corriente hace pasar por un circuito, por amperio**.

Con esa definición vas a calcular la inductancia propia de un solenoide, de un coaxial y de un lazo de hilo, y la **inductancia mutua** entre dos circuitos cualesquiera con la **fórmula de Neumann**, una integral doble que se suma igual que las del capítulo 2. Verás por qué la mutua es la misma en los dos sentidos, por qué el **coeficiente de acoplamiento** no puede pasar de 1 y dónde está guardada la energía ½·L·I²: en el campo, con una densidad B²/(2µ0) en cada punto del espacio. Con el ordenador calcularás las bobinas de la transferencia inalámbrica del capítulo 19, y en la mesa medirás su inductancia propia y su mutua con un condensador y el generador.

## La inductancia como flujo por amperio

En el capítulo 16 la fem de un circuito era −dΦ/dt. Si el flujo lo crea la corriente del propio circuito, y no hay materiales que se saturen, el flujo es proporcional a la corriente: el doble de corriente da el doble de **B** en cada punto (Biot-Savart, capítulo 12, es lineal en I) y el doble de flujo. Esa constante de proporcionalidad es la **inductancia propia**:

```text
λ = L·i          fem = −dλ/dt = −L·di/dt
```

donde λ es el **flujo concatenado**: el flujo que atraviesa el circuito contado tantas veces como vueltas da el circuito alrededor de él. En una bobina de N espiras por las que pasa todo el flujo Φ, λ = N·Φ. En un circuito con forma cualquiera, λ es simplemente el flujo a través de una superficie que tenga el circuito por borde, y si el circuito da N vueltas, esa superficie se enrolla N veces sobre sí misma (como una escalera de caracol) y cuenta el flujo N veces.

La tensión de la bobina en la teoría de circuitos, v = L·di/dt, es esta fem con el signo de los elementos pasivos: la caída de tensión en el sentido de la corriente (capítulo 16, la sección de los dos voltímetros, explica por qué esa tensión está bien definida solo si se mide por fuera de la bobina).

Dos cosas importantes se ven ya en la definición:

- **L depende solo de la geometría y del medio**, no de la corriente: es un número para una forma dada. Si hay hierro o ferrita que se satura, Φ deja de ser proporcional a i y L deja de ser una constante (capítulo 14 y capítulo 2 de *Máquinas*).
- **L va con N²**: N vueltas crean N veces más campo, y ese campo atraviesa N vueltas. Por eso una bobina con el doble de espiras tiene cuatro veces más inductancia.

El caso más sencillo es el solenoide largo del capítulo 13, con B = µ0·N·I/l uniforme dentro y nulo fuera. El flujo de una espira es B·A, el concatenado es N·B·A y la inductancia, µ0·N²·A/l. Una bobina de 100 espiras de 10 mm de diámetro y 50 mm de largo:

```python
import math

MU0 = 1.25663706127e-6

def l_solenoide_largo(n, radio, largo):
    return MU0 * n ** 2 * math.pi * radio ** 2 / largo

print(round(l_solenoide_largo(100, 5e-3, 50e-3) * 1e6, 2), "µH")  # => 19.74 µH
```

Unos 20 µH, que es lo que da la fórmula del capítulo 15 de *Circuitos*. La fórmula supone que el campo es uniforme dentro y nulo fuera, que solo es cierto si la bobina es mucho más larga que ancha; en los extremos, el campo se abre y el flujo de las últimas espiras es menor. Para esta bobina, cinco veces más larga que ancha, el valor real es un 11 % menor (lo comprobarás con la fórmula de Neumann más abajo).

## La inductancia de un coaxial

Un coaxial con corriente I por el conductor interior y −I por la malla tiene, por Ampère (capítulo 13), un campo azimutal B = µ0·I/(2πρ) entre los dos conductores y nada fuera; el capítulo 13 ya sumó su flujo, 251,7 nWb por metro y por amperio. Visto ahora como inductancia, su flujo concatenado por metro de cable es el que atraviesa un rectángulo de un metro de largo tendido entre los dos conductores:

```text
λ′ = ∫ B dρ (de a a b) = (µ0·I/2π)·ln(b/a)        L′ = (µ0/2π)·ln(b/a)
```

Con el **coaxial de referencia** del libro (el RG-58 del capítulo 8: conductor interior de 0,8382 mm de diámetro y dieléctrico de 2,95 mm), y sumando el flujo en trocitos para practicar:

```python
A_COAX, B_COAX = 0.8382e-3 / 2, 2.95e-3 / 2      # radios del conductor y del dieléctrico, m

def l_coax_por_flujo(a, b, tiras=10000):
    paso = (b - a) / tiras
    return sum(MU0 / (2 * math.pi * (a + (k + 0.5) * paso)) * paso for k in range(tiras))

print(round(l_coax_por_flujo(A_COAX, B_COAX) * 1e9, 1), "nH/m")  # => 251.7 nH/m
print(round(MU0 / (2 * math.pi) * math.log(B_COAX / A_COAX) * 1e9, 1), "nH/m")  # => 251.7 nH/m
```

252 nH por metro. Es la L′ que el capítulo 23 combinará con la C′ del capítulo 8 para dar la impedancia característica y la velocidad del cable. Esta cuenta supone que la corriente va por la superficie de los conductores, que es lo que pasa en alta frecuencia por el efecto pelicular (capítulo 21). En continua, la corriente se reparte por toda la sección del conductor interior y hay campo también dentro de él: se suma una **inductancia interna** de µ0/(8π) = 50 nH/m, que va desapareciendo según sube la frecuencia. Por eso la inductancia de un cable baja un poco con la frecuencia, y por eso las tablas de cables dan L′ «a alta frecuencia».

## La inductancia mutua y la fórmula de Neumann

Si hay dos circuitos, la corriente del primero hace pasar flujo por el segundo, y viceversa. La **inductancia mutua** M21 es el flujo concatenado por el circuito 2 por cada amperio del circuito 1:

```text
λ2 = M21·i1 + L2·i2        λ1 = L1·i1 + M12·i2
```

Para calcularla hay un atajo que evita calcular **B**. El flujo a través del circuito 2 es la circulación del **potencial vector A** alrededor de él (capítulo 13: por Stokes, ∫∫**B**·d**A** = ∮**A**·d**l**, porque **B** = ∇×**A**), y el potencial vector que crea el circuito 1 es una suma sencilla de sus trocitos de corriente, cada uno apuntando en su misma dirección: **A**(**r**) = (µ0·I1/4π)·∮ d**l**1/|**r** − **r**1|. Juntando las dos cosas:

```text
M21 = (µ0/4π) · ∮∮ (dl1·dl2) / |r1 − r2|
```

Es la **fórmula de Neumann** (Franz Neumann, 1845). Se lee así: parte los dos circuitos en trocitos; para cada pareja de trocitos, uno de cada circuito, multiplica escalarmente sus vectores (cuánto van en la misma dirección) y divide por la distancia entre ellos; suma todas las parejas y multiplica por µ0/4π. La fórmula tiene dos consecuencias que se ven sin calcular nada:

- **M12 = M21.** La fórmula es simétrica: intercambiar los circuitos no cambia nada. Por eso se habla de «la» mutua M. No es nada obvio: el flujo que una espira pequeña hace pasar por una grande es igual al que la grande hace pasar por la pequeña, con la misma corriente, aunque las dos situaciones se parezcan poco.
- **M solo depende de la geometría**, y su signo, de cómo se recorren los dos circuitos: dar la vuelta a uno cambia el signo. Es el punto de los esquemas de los transformadores (capítulo 15 de *Electrónica de potencia*).

Calcúlala con números para dos espiras circulares coaxiales de 40 mm de radio, separadas 20 mm, partiendo cada una en 400 trocitos:

```python
def espira(radio, z, n):
    """Puntos medios y vectores de los n trocitos de una espira horizontal centrada en el eje z."""
    trozos = []
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        p0 = (radio * math.cos(a0), radio * math.sin(a0), z)
        p1 = (radio * math.cos(a1), radio * math.sin(a1), z)
        medio = tuple((u + v) / 2 for u, v in zip(p0, p1))
        trozos.append((medio, tuple(v - u for u, v in zip(p0, p1))))
    return trozos

def neumann(c1, c2):
    total = 0.0
    for (p, dl1) in c1:
        for (q, dl2) in c2:
            distancia = math.dist(p, q)
            total += (dl1[0] * dl2[0] + dl1[1] * dl2[1] + dl1[2] * dl2[2]) / distancia
    return MU0 / (4 * math.pi) * total

m_num = neumann(espira(0.04, 0.0, 400), espira(0.04, 0.02, 400))
print(round(m_num * 1e9, 3), "nH")  # => 44.504 nH
```

Unos 44,5 nH. Para dos espiras coaxiales, la simetría reduce la integral doble a una sola: todos los trocitos de la primera ven la segunda igual, así que basta con fijar un trocito y recorrer la otra espira. Y esa integral tiene solución exacta con las **integrales elípticas** completas K y E, que Python calcula sin bibliotecas con la **media aritmético-geométrica** (la de Gauss: medias aritmética y geométrica repetidas hasta que coinciden, que converge en cinco o seis pasos):

```python
def elipticas(k):
    """Integrales elípticas completas K(k) y E(k) por la media aritmético-geométrica."""
    a, b, c = 1.0, math.sqrt(1 - k * k), k
    potencia, suma = 0.5, 0.5 * k * k
    while abs(a - b) > 1e-15 * a:
        a, b, c = (a + b) / 2, math.sqrt(a * b), (a - b) / 2
        potencia *= 2
        suma += potencia * c * c
    K = math.pi / (2 * a)
    return K, K * (1 - suma)

def m_espiras(r1, r2, d):
    """Mutua exacta entre dos espiras coaxiales de radios r1 y r2 separadas d (Maxwell)."""
    k = math.sqrt(4 * r1 * r2 / ((r1 + r2) ** 2 + d * d))
    K, E = elipticas(k)
    return MU0 * math.sqrt(r1 * r2) * ((2 / k - k) * K - 2 / k * E)

m_exacta = m_espiras(0.04, 0.04, 0.02)
print(round(m_exacta * 1e9, 3), "nH", abs(m_num / m_exacta - 1) < 1e-4)  # => 44.504 nH True
```

La suma de 160.000 parejas y la fórmula exacta de Maxwell coinciden en las cinco cifras. A partir de aquí usaremos la exacta para las espiras coaxiales, que es instantánea, y la suma de Neumann para formas sin fórmula.

## La inductancia propia, desde Neumann

La inductancia propia es la mutua de un circuito consigo mismo… y ahí la fórmula de Neumann se rompe: cuando los dos trocitos coinciden, la distancia es cero y la suma es infinita. No es un fallo de las matemáticas: un hilo infinitamente fino tendría inductancia infinita, porque el campo cerca de él crece sin límite. El grosor del hilo es lo que la hace finita, y la inductancia de un lazo de hilo depende de su radio (poco: dentro de un logaritmo).

El truco clásico, que viene de que en alta frecuencia la corriente va por la superficie del hilo (capítulo 21): la inductancia propia de un lazo de hilo de radio a es, con muy buena aproximación, la **mutua entre el eje del hilo y una línea dibujada sobre su superficie**, separada a de él. Para una espira circular de radio R, eso es la mutua de dos espiras coplanarias de radios R y R − a, que debe coincidir con la fórmula clásica µ0·R·(ln(8R/a) − 2) mientras el hilo sea fino:

```python
def l_espira(radio, a_hilo):
    return MU0 * radio * (math.log(8 * radio / a_hilo) - 2)

for a_hilo in (0.4e-3, 0.1e-3):
    print(round(m_espiras(0.04, 0.04 - a_hilo, 0.0) * 1e9, 1), round(l_espira(0.04, a_hilo) * 1e9, 1))
```

```text
234.0 235.5
304.7 305.2
```

Unos 235 nH para una espira de 8 cm de diámetro con hilo de 0,8 mm, y 305 nH con hilo de 0,2 mm: cuatro veces menos grosor solo sube la inductancia un 30 %. Las dos columnas se acercan cuanto más fino es el hilo, que es cuando las dos aproximaciones (la de la superficie y la de la fórmula) son mejores. Este truco permite calcular el lazo cuadrado del capítulo 9 de *Diseño de placas* (10 cm de lado, hilo de 0,5 mm de diámetro), que allí salía de una fórmula de Grover: el lazo y una copia suya metida hacia dentro el radio del hilo, partidos en trocitos y sumados con Neumann:

```python
def cuadrado(lado, n_por_lado, desplazamiento=0.0):
    """Trocitos de un lazo cuadrado en el plano z = 0, encogido `desplazamiento` hacia dentro."""
    h = lado / 2 - desplazamiento
    esquinas = [(-h, -h), (h, -h), (h, h), (-h, h)]
    trozos = []
    for j in range(4):
        (x0, y0), (x1, y1) = esquinas[j], esquinas[(j + 1) % 4]
        for k in range(n_por_lado):
            t = (k + 0.5) / n_por_lado
            medio = (x0 + t * (x1 - x0), y0 + t * (y1 - y0), 0.0)
            trozos.append((medio, ((x1 - x0) / n_por_lado, (y1 - y0) / n_por_lado, 0.0)))
    return trozos

l_cuad = neumann(cuadrado(0.10, 250), cuadrado(0.10, 250, 0.25e-3))
grover = 2 * MU0 * 0.10 / math.pi * (math.log(0.10 / 0.25e-3) - 0.774)
print(round(l_cuad * 1e9), round(grover * 1e9), "nH")  # => 416 417 nH
```

416 nH con la suma y 417 con la fórmula de Grover: la fórmula del libro de placas no es magia, es esta integral resuelta a mano para un cuadrado. Y lo que muestra la suma es dónde está la inductancia: casi toda sale de las parejas de trocitos cercanas, del mismo lado del lazo, donde la distancia es pequeña. Cada lado del lazo es como una bobina, y los lados opuestos, que llevan la corriente en sentidos contrarios, **restan** (su producto dl1·dl2 es negativo). Si los acercas, restan más. Eso es, en una frase, por qué una pista con su retorno pegado debajo tiene tan poca inductancia.

La misma idea da la inductancia de un solenoide de verdad, sin suponer que es infinito: la suma de las inductancias propias de sus espiras más todas las mutuas entre parejas de espiras. Para la bobina de 100 espiras de la primera sección:

```python
def bobina(n, radio, paso, z0=0.0):
    return [(radio, z0 + k * paso) for k in range(n)]

def l_bobina(espiras, a_hilo):
    total = 0.0
    for i, (r1, z1) in enumerate(espiras):
        for j, (r2, z2) in enumerate(espiras):
            total += l_espira(r1, a_hilo) if i == j else m_espiras(r1, r2, z2 - z1)
    return total

l_real = l_bobina(bobina(100, 5e-3, 0.5e-3), 0.2e-3)
print(round(l_real * 1e6, 2), "µH", round(l_real / l_solenoide_largo(100, 5e-3, 50e-3), 3))  # => 17.59 µH 0.891
```

17,6 µH: un 11 % menos que la fórmula del solenoide largo, porque en los extremos el campo se abre y las espiras de las puntas abrazan menos flujo. Las fórmulas empíricas de bobinas cortas (como la de Wheeler o la de Nagaoka, que corrige la del solenoide largo con un factor que depende del cociente diámetro/longitud) son resúmenes de esta suma.

## El coeficiente de acoplamiento

El **coeficiente de acoplamiento** compara la mutua con las propias:

```text
k = M / √(L1·L2)        0 ≤ |k| ≤ 1
```

Si todo el flujo de una bobina atraviesa la otra (dos devanados sobre el mismo núcleo de ferrita, un transformador), k vale casi 1; si las bobinas están lejos o cruzadas, casi 0. En un transformador de red k pasa de 0,99; en una carga inalámbrica, entre 0,1 y 0,5. El flujo que no llega al otro circuito es el **flujo de dispersión**, que en el circuito equivalente de *Máquinas* (capítulo 6) aparece como las inductancias de dispersión de primario y secundario.

¿Por qué no puede pasar de 1? Por la energía, que es lo que viene ahora: si k pasara de 1, habría corrientes con las que la energía magnética sería negativa, y eso es imposible.

## La energía en el campo magnético

Para establecer una corriente I en una bobina hay que vencer su fem durante todo el tiempo que la corriente sube: la potencia es v·i = L·i·di/dt, y la energía total, ½·L·I² (capítulo 15 de *Circuitos*). Con dos circuitos, el trabajo para llevarlos a i1 e i2 incluye además el de vencer la fem que cada uno induce en el otro:

```text
W = ½·L1·i1² + M·i1·i2 + ½·L2·i2²
```

Esa energía tiene que ser positiva para cualquier pareja de corrientes, porque es la que el campo devuelve al apagarlas. Elige i2 = −(M/L2)·i1, la que más la reduce: W = ½·i1²·(L1 − M²/L2), que solo es positiva si M² ≤ L1·L2, es decir, si |k| ≤ 1. El límite k = 1 es el acoplamiento perfecto, sin dispersión, que nunca se alcanza del todo.

¿Dónde está guardada esa energía? No en el cobre: en el **espacio** donde hay campo. La densidad de energía magnética, en julios por metro cúbico, es

```text
w = B²/(2·µ0)        (en un material lineal, w = B·H/2)
```

y la energía total es la integral de w en todo el volumen. No se deduce aquí (sale del teorema de Poynting del capítulo 18), pero se puede comprobar: en el coaxial, el campo entre los conductores es µ0·I/(2πρ); su energía por metro de cable, sumando cáscaras cilíndricas de radio ρ y grosor dρ, debe ser ½·L′·I²:

```python
def energia_coax_por_metro(i, a, b, capas=20000):
    paso = (b - a) / capas
    total = 0.0
    for k in range(capas):
        rho = a + (k + 0.5) * paso
        campo = MU0 * i / (2 * math.pi * rho)
        total += campo ** 2 / (2 * MU0) * 2 * math.pi * rho * paso
    return total

l_coax = MU0 / (2 * math.pi) * math.log(B_COAX / A_COAX)
print(round(energia_coax_por_metro(1.0, A_COAX, B_COAX) * 1e9, 2), round(0.5 * l_coax * 1e9, 2), "nJ/m")  # => 125.83 125.83 nJ/m
```

Las dos dan 126 nJ por metro con 1 A: la energía de la bobina es la del campo. Esta forma de verlo da otro camino para calcular inductancias, **por la energía**: integras B²/(2µ0) en el volumen y despejas L = 2W/I². Es el que usan los programas de elementos finitos, y el que usarás para calcular la capacidad con el solver del capítulo 10 en su versión eléctrica.

Y dice algo práctico: B² es lo que cuesta, así que la energía se concentra donde el campo es intenso. En una bobina de potencia con entrehierro, casi toda la energía está en el entrehierro, donde B es el mismo que en la ferrita pero µ es mil veces menor y, por tanto, H y w = B·H/2 son mil veces mayores (capítulo 2 de *Máquinas* y capítulo 4 de *Electrónica de potencia*). En un coaxial, en la zona cercana al conductor interior. En una pista sobre un plano, en el dieléctrico justo debajo de la pista.

## La inductancia de un bucle de la placa

El capítulo 9 de *Diseño de placas* dio la inductancia del lazo pista-plano, (µ0/2π)·acosh(h/r), con r el radio equivalente de la pista y h su altura sobre el plano, y explicó que el plano hace de espejo. Ahora puedes ver de dónde sale. El plano es un conductor: en alta frecuencia, el campo magnético no puede atravesarlo (las corrientes de Foucault del capítulo 16 lo impiden), así que sus líneas de campo se quedan entre la pista y el plano. Eso es exactamente el campo de la pista y de una **pista imagen** con la corriente contraria a una distancia 2h, pero solo por encima del plano: es el método de las imágenes del capítulo 9 aplicado a corrientes. La corriente de retorno del plano se reparte bajo la pista para crear ese campo; es la franja de retorno de *Diseño de placas*.

El flujo por metro entre la pista y el plano es la integral del campo de la pista y su imagen desde la superficie de la pista hasta el plano:

```python
def l_pista_plano(h, r, tiras=20000):
    """Flujo por metro y por amperio entre una pista (cilindro de radio r a altura h) y el plano."""
    paso = (h - r) / tiras
    total = 0.0
    for k in range(tiras):
        y = h - r - (k + 0.5) * paso                  # distancia del trocito al plano
        b_pista = MU0 / (2 * math.pi * (h - y))
        b_imagen = MU0 / (2 * math.pi * (h + y))
        total += (b_pista + b_imagen) * paso
    return total

r_pista = 0.3e-3 / 4          # radio equivalente de una pista de 0,3 mm (un cuarto del ancho)
for h in (1.53e-3, 0.20e-3):
    print(round(l_pista_plano(h, r_pista) * 1e6, 3), round(MU0 / (2 * math.pi) * math.acosh(h / r_pista) * 1e6, 3), "nH/mm")
```

```text
0.737 0.742 nH/mm
0.293 0.327 nH/mm
```

Las dos maneras dan los 0,74 nH/mm de la placa de dos capas. En la de cuatro capas se separan un 10 %, y la que se equivoca es nuestra integral: supone que la corriente de la pista va por su eje, y eso da (µ0/2π)·ln((2h − r)/r). Cuando el plano está tan cerca como el tamaño de la pista, la corriente se apelotona en la cara que mira al plano (el efecto de proximidad, capítulo 21), y la fórmula con acosh, que es la exacta para un cilindro sobre un plano, lo tiene en cuenta. Las dos coinciden cuando h ≫ r; es el «aquí la aproximación ya va justa» que avisaba *Diseño de placas*. La conclusión de diseño sale ahora de la física: L′ crece con el **logaritmo** de h/r, así que lo que de verdad la baja no es ensanchar la pista, sino acercar el retorno. Con el plano pegado, la corriente que vuelve por él cancela casi todo el campo de la pista fuera de la estrecha franja entre las dos, y hay poco volumen con campo donde guardar energía.

## Con el ordenador

Las bobinas de la transferencia inalámbrica del capítulo 19 son dos iguales, de **20 espiras** de hilo esmaltado de **0,8 mm** en una sola capa, bobinadas juntas (paso de 0,9 mm) sobre un trozo de tubo de PVC de evacuación de **75 mm**: el radio medio de cada espira es 37,5 + 0,4 = 37,9 mm, y el bobinado mide unos 18 mm de largo. Las colocarás una frente a otra, coaxiales, y la separación s que usamos es la que hay entre los centros de los hilos de las dos espiras enfrentadas: con un separador de grosor e entre los hilos, s = e + 0,9 mm.

![Corte de las dos bobinas de la transferencia inalámbrica, una frente a otra sobre el mismo eje horizontal. Cada una es un tubo de 75 mm de diámetro, dibujado como dos líneas finas, con 20 espiras de hilo de 0,8 mm en una sola capa, que en el corte son dos filas de círculos pequeños arriba y abajo, a 37,9 mm del eje; el bobinado mide 17 mm de largo. Entre las espiras enfrentadas de los dos bobinados hay una separación s de 20 mm. Las espiras de la izquierda, la emisora, llevan la corriente i1, marcada con puntos arriba (sale del papel) y cruces abajo (entra); las de la derecha, la receptora, están dibujadas como círculos vacíos, sin corriente. Una línea discontinua marca el eje común. Las líneas del campo de la emisora salen por su derecha a lo largo del eje y vuelven por fuera: las dos más cercanas al eje atraviesan también la receptora (el flujo mutuo) y las otras se cierran alrededor de los hilos de la emisora sin llegar a ella (el flujo de dispersión). Una flecha amarilla marca la separación s.](figures/17-wpt-coils.svg "Las dos bobinas de la transferencia inalámbrica: el flujo que llega a la segunda es la mutua; el que se vuelve antes, la dispersión")

Con las funciones de antes, la inductancia propia de una bobina es la suma de las 20 propias y de las 380 mutuas entre parejas de espiras, y la mutua entre las dos bobinas, la suma de las 400 mutuas entre una espira de cada una:

```python
N_WPT, R_WPT, PASO_WPT, A_HILO_WPT = 20, 37.9e-3, 0.9e-3, 0.4e-3
LARGO_WPT = (N_WPT - 1) * PASO_WPT

def m_bobinas(b1, b2):
    return sum(m_espiras(r1, r2, z2 - z1) for r1, z1 in b1 for r2, z2 in b2)

emisora = bobina(N_WPT, R_WPT, PASO_WPT)
l_wpt = l_bobina(emisora, A_HILO_WPT)
print(round(l_wpt * 1e6, 1), "µH")  # => 43.7 µH

separaciones = (5, 10, 20, 30, 40, 60, 80)
k_wpt = {}
for s in separaciones:
    receptora = bobina(N_WPT, R_WPT, PASO_WPT, LARGO_WPT + s * 1e-3)
    k_wpt[s] = m_bobinas(emisora, receptora) / l_wpt
print({s: round(k, 3) for s, k in k_wpt.items()})  # => {5: 0.362, 10: 0.284, 20: 0.186, 30: 0.127, 40: 0.09, 60: 0.049, 80: 0.029}
```

**L = 43,7 µH** y un acoplamiento que baja de 0,36 con las bobinas casi tocándose a 0,03 con 8 cm entre ellas. Fíjate en cómo cae: entre 40 y 80 mm, k se divide por tres. Lejos, cada bobina se ve desde la otra como un dipolo magnético, cuyo campo cae con el cubo de la distancia (capítulo 14), y la mutua también:

```python
lejos = [m_bobinas(emisora, bobina(N_WPT, R_WPT, PASO_WPT, LARGO_WPT + d)) for d in (0.3, 0.6)]
print(round(lejos[0] / lejos[1], 2))  # => 7.16
```

Al doblar la separación de 30 a 60 cm (entre los centros de las bobinas, de 31,7 a 61,7 cm), la mutua cae 7,2 veces. El cociente de las distancias entre centros es 1,95, y su cubo, 7,4: la mutua cae casi como el cubo de la distancia, y se acerca más cuanto más lejos. Esta es la razón física de que la carga inalámbrica sea **de proximidad**: el acoplamiento depende del cubo de la distancia relativa al tamaño de las bobinas, y a una distancia de un par de diámetros prácticamente no queda nada. El capítulo 19 verá qué significa eso para el rendimiento, y por qué con bobinas resonantes se puede sacar partido de acoplamientos pequeños.

Dos avisos sobre estos números. Son de un modelo de espiras filiformes con la corriente en la superficie del hilo: el bobinado real no es perfecto y la corriente, en alta frecuencia, se reparte de forma desigual por el efecto de proximidad entre espiras vecinas (capítulo 21). Da por bueno un ±10 % en L; k, que es un cociente, es menos sensible. Y la superficie metálica cercana cambia todo: una mesa con estructura de acero o una placa de aluminio cerca de las bobinas baja L y k por las corrientes de Foucault que se inducen en ellas.

## En la mesa

Vas a medir la inductancia de cada bobina y la mutua entre las dos con el generador de funciones, el osciloscopio y el condensador de resonancia del capítulo 19 (27 nF de polipropileno, ±5 %). Si tienes un medidor LCR, úsalo para comprobar; si no, la resonancia da L con la precisión del condensador.

**1. La inductancia propia.** Monta la bobina en paralelo con el condensador y alimenta el conjunto desde el generador a través de una resistencia de 10 kΩ, con una senoide de 5 V de pico. Mira con el osciloscopio la tensión del paralelo y busca la frecuencia a la que es máxima: es la de resonancia, f0 = 1/(2π·√(L·C)). Despeja L.

**2. La mutua.** Conecta las dos bobinas en serie, con s = 20 mm, y repite la medida con el mismo condensador. Después invierte los terminales de una de ellas y repite. En serie, las inductancias se suman con la mutua: L+ = L1 + L2 + 2M si los flujos se suman y L− = L1 + L2 − 2M si se restan. De las dos medidas sale M = (L+ − L−)/4, sin depender de L1 ni de L2.

```python
C_RES = 27e-9

def f_resonancia(l, c=C_RES):
    return 1 / (2 * math.pi * math.sqrt(l * c))

m_20 = k_wpt[20] * l_wpt
for nombre, l in (("una", l_wpt), ("suma", 2 * l_wpt + 2 * m_20), ("resta", 2 * l_wpt - 2 * m_20)):
    print(nombre, round(l * 1e6, 1), "µH", round(f_resonancia(l) / 1e3, 1), "kHz")
```

```text
una 43.7 µH 146.4 kHz
suma 103.8 µH 95.1 kHz
resta 71.2 µH 114.8 kHz
```

Esperas unos **146 kHz** con una sola bobina, **95 kHz** con las dos en serie sumando y **115 kHz** restando. El margen viene del condensador (±5 % en C es ±2,5 % en f) y del modelo (±10 % en L, ±5 % en f). La mutua que sale de las dos medidas en serie no depende de C más que en proporción, y la puedes comparar con la calculada: M = 8,1 µH, k = 0,19.

| Medida | Valor esperado | Margen razonable |
|---|---|---|
| f0 de una bobina con 27 nF | 146 kHz | 135–158 kHz |
| L de una bobina (despejada) | 43,7 µH | 39–48 µH |
| f0 en serie, sumando, a 20 mm | 95 kHz | 88–103 kHz |
| f0 en serie, restando, a 20 mm | 115 kHz | 106–124 kHz |
| M a 20 mm | 8,1 µH | 7–9,5 µH |

Si la tensión del paralelo en resonancia te sale muy baja, la resistencia de 10 kΩ es demasiado grande frente a la impedancia del circuito resonante: bájala a 1 kΩ.

## Avería

Midiendo la bobina emisora sola, un compañero obtiene 146 kHz. Al acercarle la receptora a 10 mm para la siguiente medida, sin conectarla a nada, la frecuencia de resonancia de la emisora **sube** a 153 kHz y el pico de tensión baja a menos de la mitad. Sin la receptora, todo vuelve a la normalidad. La receptora tiene sus dos terminales retorcidos juntos, «para que no molesten».

<details class="ej" markdown="1">
<summary>¿Por qué sube la frecuencia y baja el pico?</summary>

Con los terminales retorcidos, la receptora es una espira cerrada en cortocircuito, como el anillo de un tubo del capítulo 16. La corriente que se induce en ella se opone al flujo de la emisora (Lenz) y lo echa fuera de la zona común: la emisora ve menos flujo por amperio, es decir, **menos inductancia**. Con la receptora en cortocircuito (i2 = −(M/L2)·i1, que es justo la corriente que anula su flujo concatenado), la inductancia que ve la emisora es la de la sección de la energía: L1·(1 − k²).

```python
k_10 = k_wpt[10]
l_vista = l_wpt * (1 - k_10 ** 2)
print(round(k_10, 3), round(l_vista * 1e6, 1), "µH", round(f_resonancia(l_vista) / 1e3, 1), "kHz")  # => 0.284 40.2 µH 152.8 kHz
```

Con k = 0,28, la inductancia baja a 40 µH y la resonancia sube a 153 kHz, como medía. El pico baja porque la resistencia de la receptora, a través del acoplamiento, aparece como una resistencia más en la emisora: el circuito resonante pierde Q. El capítulo 19 vuelve a esta «impedancia reflejada», que es exactamente lo que transmite potencia cuando en lugar de un cortocircuito hay una carga.

Solución: separa los terminales de la receptora (circuito abierto: entonces no circula corriente y no afecta a la emisora) o, mejor, aléjala mientras mides la emisora sola. Es el mismo efecto que hace que una placa metálica cerca de una bobina baje su inductancia, y la razón por la que los lectores de tarjetas sin contacto y los detectores de metales funcionan: miden cuánto cambia L cuando algo conductor se acerca.
</details>

## Resumen

- La **inductancia** es el flujo concatenado por amperio: L = λ/i. Depende solo de la geometría y del medio (mientras no haya saturación) y va con el cuadrado del número de vueltas.
- La del solenoide largo es µ0·N²·A/l; la del coaxial, (µ0/2π)·ln(b/a) por metro (252 nH/m el de referencia), más µ0/(8π) por metro de inductancia interna en continua.
- La **mutua** M es el flujo concatenado por un circuito por amperio del otro. La **fórmula de Neumann** la da como una suma doble sobre los trocitos de los dos circuitos, y muestra que M12 = M21.
- La inductancia propia de un lazo de hilo es finita porque el hilo tiene grosor: se calcula como la mutua entre el eje del hilo y su superficie. Las fórmulas de Grover y Wheeler son resúmenes de esa suma.
- El **coeficiente de acoplamiento** k = M/√(L1·L2) no puede pasar de 1, porque la energía magnética tiene que ser positiva.
- La energía de una bobina, ½·L·I², está guardada en el campo, con una densidad B²/(2µ0): por eso se concentra donde el campo es intenso (el entrehierro, el dieléctrico bajo una pista).
- Un plano bajo una pista hace de espejo de corriente: la corriente de retorno crea una pista imagen y la inductancia del lazo crece solo con el logaritmo de la altura.
- Las bobinas de la transferencia inalámbrica de referencia tienen 43,7 µH; su k cae de 0,36 a 0,03 entre 5 y 80 mm, y lejos, con el cubo de la distancia.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una espira pequeña de 1 cm de radio está en el centro de otra grande de 20 cm, en el mismo plano. Calcula la mutua de las dos maneras: con el flujo que la grande hace pasar por la pequeña (campo casi uniforme en su centro) y con la fórmula exacta. ¿Por qué no hace falta calcular el flujo que la pequeña hace pasar por la grande, que es mucho más difícil?</summary>

El campo en el centro de una espira de radio R con corriente I es µ0·I/(2R) (capítulo 12). Si la pequeña es mucho menor que la grande, ese campo es casi uniforme sobre ella, y el flujo es µ0·I·π·r²/(2R):

```python
m_aprox = MU0 * math.pi * 0.01 ** 2 / (2 * 0.20)
print(round(m_aprox * 1e9, 4), round(m_espiras(0.20, 0.01, 0.0) * 1e9, 4), "nH")  # => 0.987 0.9879 nH
```

0,99 nH las dos (la exacta es un poco mayor, porque el campo de la grande crece ligeramente al alejarse del centro). Calcular el flujo que la pequeña hace pasar por la grande exigiría integrar el campo de un dipolo sobre un círculo de 20 cm, incluida la zona cercana a la pequeña, donde el campo cambia muy deprisa. No hace falta: por la simetría de la fórmula de Neumann, M12 = M21, y siempre puedes elegir el sentido fácil. Es el truco que usan los sensores de corriente: se calcula cuánto flujo crea el conductor en la bobina del sensor, que es lo mismo que cuánto acoplaría la bobina con el conductor.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula, con la suma de Neumann, la inductancia de una espira rectangular de 20 × 40 mm de hilo de 0,5 mm de diámetro. Después, aplasta el rectángulo hasta 2 × 40 mm. ¿Cuánto baja la inductancia? ¿Qué tiene que ver con una pista y su retorno?</summary>

Basta con generalizar el cuadrado a un rectángulo:

```python
def rectangulo(ancho, alto, n_por_metro, desplazamiento=0.0):
    hx, hy = ancho / 2 - desplazamiento, alto / 2 - desplazamiento
    esquinas = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
    trozos = []
    for j in range(4):
        (x0, y0), (x1, y1) = esquinas[j], esquinas[(j + 1) % 4]
        n = max(4, round(math.dist((x0, y0), (x1, y1)) * n_por_metro))
        for k in range(n):
            t = (k + 0.5) / n
            medio = (x0 + t * (x1 - x0), y0 + t * (y1 - y0), 0.0)
            trozos.append((medio, ((x1 - x0) / n, (y1 - y0) / n, 0.0)))
    return trozos

for ancho in (20e-3, 2e-3):
    lazo = neumann(rectangulo(ancho, 40e-3, 4000), rectangulo(ancho, 40e-3, 4000, 0.25e-3))
    print(round(ancho * 1e3), "mm:", round(lazo * 1e9, 1), "nH")
```

```text
20 mm: 92.9 nH
2 mm: 31.5 nH
```

De 93 a 32 nH: un tercio, con el mismo hilo y casi el mismo perímetro (120 frente a 84 mm). Al juntar los dos lados largos, sus corrientes van en sentidos contrarios y sus contribuciones se cancelan cada vez más. Una pista con su retorno es este rectángulo aplastado: cuanto más cerca están ida y vuelta, menor es el área del lazo y menos inductancia. Con un plano, el retorno se coloca solo justo debajo de la pista.
</details>

<details class="ej" markdown="1">
<summary>3. Una bobina de potencia de 100 µH tiene que aguantar 2 A sin saturarse, y casi toda su energía está en un entrehierro de 0,5 mm de largo y 1 cm² de sección. ¿Cuánta energía guarda y qué B hay en el entrehierro? ¿Por qué se saturaría antes sin entrehierro?</summary>

La energía es ½·L·I² = 200 µJ, y si está toda en el entrehierro, con w = B²/(2µ0) uniforme en un volumen de 0,5 mm × 1 cm²:

```python
energia = 0.5 * 100e-6 * 2.0 ** 2
volumen = 0.5e-3 * 1e-4
b_gap = math.sqrt(2 * MU0 * energia / volumen)
print(round(energia * 1e6), "µJ", round(b_gap, 2), "T")  # => 200 µJ 0.1 T
```

200 µJ con 0,1 T en el entrehierro, que es también el B del núcleo (el flujo pasa por los dos): muy por debajo de la saturación de una ferrita de potencia (unos 0,4 T en caliente). Sin entrehierro, la misma energía tendría que guardarse en la ferrita, donde w = B²/(2µr·µ0) es mil o dos mil veces menor para el mismo B: para guardar 200 µJ haría falta un B √2000 ≈ 45 veces mayor en el mismo volumen (4,5 T), imposible sin saturar. El entrehierro no es un defecto del núcleo: es el depósito de energía, y la ferrita solo guía el flujo hasta él (capítulo 4 de *Electrónica de potencia*).
</details>
