# Dieléctricos y capacidad

Un condensador de 100 nF del tamaño de un grano de arroz sería imposible con aire entre sus placas: con la fórmula C = εA/d de *Circuitos* (capítulo 13 de *Circuitos*) harían falta metros cuadrados de placa. Lo que lo hace posible es el material de dentro, el **dieléctrico**, que multiplica la capacidad por su permitividad relativa εr. En *Circuitos*, εr era un número de una tabla; en este capítulo vas a ver de dónde sale, qué le hace el material al campo, por qué hay un campo máximo antes de que el aislante se rompa y por qué la cerámica de un MLCC, con εr de miles, pierde capacidad cuando le pones tensión.

Después, la **capacidad** desde los campos: el condensador plano, el **coaxial** (con el cable de referencia del libro, un RG-58) y el esférico, la **energía** guardada en el dieléctrico, las **condiciones de contorno** que dicen qué pasa con el campo al cruzar de un material a otro, y los **efectos de borde** que la fórmula de las placas ignora, calculados con el ordenador. En la mesa medirás la capacidad de un trozo de coaxial y de un condensador casero, y localizarás un cable cortado por su capacidad.

## La polarización

Un dieléctrico es un aislante: sus electrones están ligados a sus átomos y no pueden recorrer el material como en un metal. Pero sí pueden **desplazarse un poco**. Cuando un campo **E** atraviesa el material, empuja los núcleos en un sentido y las nubes de electrones en el contrario, y cada átomo se convierte en un pequeño dipolo (capítulo 5) alineado con el campo. Es la **polarización electrónica**, y la tienen todos los materiales. Si además las moléculas ya eran dipolos permanentes, como las del agua, el campo tiende a **girarlas** para alinearlas (la agitación térmica se lo impide en parte): es la **polarización por orientación**, mucho más intensa. Hay otras (iónica, de cristales enteros que se deforman), pero la idea es siempre la misma: el material se llena de dipolos orientados con el campo.

Se mide con el vector **polarización** **P**: el momento dipolar por unidad de volumen (C·m/m³ = C/m²). Y su efecto se entiende mirando una lámina de dieléctrico entre dos placas cargadas. Dentro del material, cada dipolo tiene su carga positiva junto a la negativa del siguiente y se cancelan. Pero en las caras no: en la cara que mira a la placa positiva quedan las puntas negativas de los dipolos sin pareja, y en la que mira a la negativa, las positivas. Son las **cargas ligadas** (de polarización), con una densidad superficial σb = **P**·**n̂** (la componente de **P** perpendicular a la cara), y no se pueden sacar del material, porque cada una está atada a su átomo.

![Corte de un condensador de placas paralelas con un dieléctrico. Arriba, la placa positiva con signos más (carga libre); abajo, la negativa con signos menos. Entre las dos, una lámina de dieléctrico llena de pequeños dipolos, dibujados como elipses con un menos arriba y un más abajo, todos orientados igual. En la cara superior de la lámina se ve una fila de cargas ligadas negativas y en la inferior, una de positivas. A la derecha, flechas indican el campo: el de las cargas libres, grande, de arriba abajo, y el de las ligadas, más pequeño y de abajo arriba; el campo neto en el dieléctrico es la diferencia, menor que el que habría sin material.](figures/08-dielectric-polarization.svg "Los dipolos del dieléctrico dejan cargas ligadas en sus caras, que restan campo")

Las cargas ligadas de las caras crean su propio campo, que **se opone** al de las placas. El campo dentro del dieléctrico es menor que el que habría en el vacío con la misma carga en las placas, y con menos campo hay menos tensión entre placas: para la misma tensión caben más cargas. Esa es, en una frase, la razón por la que un dieléctrico aumenta la capacidad.

## El desplazamiento D y la permitividad

La ley de Gauss (capítulo 6) sigue siendo verdad dentro de un material, pero hay que contar **todas** las cargas: las libres (las que pones tú en las placas) y las ligadas (las que aparecen por la polarización). Las ligadas son incómodas, porque dependen del campo, que es lo que quieres calcular. La salida es definir un campo auxiliar que solo «vea» las cargas libres, el **desplazamiento eléctrico**:

```text
D = ε0·E + P            ∮ D · dA = Q_libre        ∇ · D = ρ_libre
```

**D** se mide en C/m², como una densidad de carga. Esto es exacto: es la ley de Gauss reescrita, y vale para cualquier material. Lo que no es exacto es lo siguiente. En muchos materiales, mientras el campo no sea muy intenso, la polarización es **proporcional** al campo, **P** = ε0·χe·**E**, con χe la **susceptibilidad eléctrica**. Entonces

```text
D = ε0·(1 + χe)·E = ε0·εr·E = ε·E
```

y aparece la **permitividad relativa** εr = 1 + χe. Es un **modelo**, el de dieléctrico **lineal** (P proporcional a E), **isótropo** (la misma respuesta en todas direcciones) y, para que εr sea un solo número, **sin memoria** (la respuesta no depende de lo rápido que cambie el campo). Funciona muy bien en el aire, el polietileno, el teflón o el vidrio, a las frecuencias habituales. Falla en dos sitios que importan en electrónica (y en los cristales anisótropos, donde εr es una matriz):

- **Frecuencia.** La polarización por orientación necesita tiempo para girar las moléculas; si el campo cambia más deprisa, no le da tiempo, εr baja y aparecen pérdidas (el horno de microondas del capítulo 5). La εr del FR-4 de una placa baja algo con la frecuencia (capítulo 8 de *Diseño de placas*), y sus pérdidas, que se dan con la tangente de pérdidas, crecen con ella (capítulo 21).
- **Ferroeléctricos.** La cerámica de los MLCC de clase 2 no es lineal en absoluto: es la última sección del capítulo.

Algunos valores de referencia, a baja frecuencia y temperatura ambiente: el vacío, 1 por definición; el aire seco, 1,0006 (por eso se trata como vacío); el polietileno, 2,25 (el del coaxial de referencia, más abajo); el FR-4 del apilado de referencia de *Diseño de placas*, 4,5; el agua, unos 80, por sus moléculas polares; el titanato de bario de los cerámicos de clase 2, miles.

Con **D**, la ley de Gauss vuelve a ser útil. En el condensador de placas con dieléctrico, una caja de pastillas alrededor de la placa positiva da D = σ (la carga libre por metro cuadrado), sin preocuparse del material; luego E = D/ε, y la tensión es E·d = σd/ε. La capacidad, Q/V = σA/(σd/ε) = εA/d: la de *Circuitos*, ahora con su porqué.

## La rigidez dieléctrica

Con un campo suficientemente intenso, ningún aislante aguanta. En un gas, los pocos electrones libres que siempre hay ganan entre choque y choque la energía suficiente para arrancar otros: una avalancha, y el gas conduce, una chispa. En un sólido el mecanismo es más complicado y deja un camino carbonizado que no se recupera. El campo al que ocurre es la **rigidez dieléctrica**.

Para el aire, la cifra de los libros es de unos 3 MV/m (capítulo 13 de *Circuitos*), en huecos de algún milímetro. No es una constante del material como εr: depende de la presión, de la humedad, de la separación y de la forma de los electrodos (el efecto punta del capítulo 6), y en huecos muy pequeños el aire aguanta campos mayores, porque los electrones no tienen espacio para multiplicarse (es la ley de Paschen). Los aislantes sólidos aguantan bastante más, del orden de decenas de MV/m, pero el dato fiable es el de la hoja de datos del componente o del cable, que ya lleva su margen.

Un ejemplo con el coaxial de referencia: la hoja da una tensión máxima de 1900 V. ¿Qué campo hay entonces en el polietileno? El campo de un coaxial es el de un hilo (capítulo 6), máximo junto al vivo, y la tensión es su integral desde a hasta b, que da un logaritmo (el mismo cálculo que en el capítulo 7):

```text
V = λ/(2π·ε) · ln(b/a)        E_max = λ/(2π·ε·a) = V / (a · ln(b/a))
```

```python
import math

EPS0 = 8.8541878188e-12      # F/m, CODATA 2022
A_COAX = 0.8382e-3 / 2       # m, radio del vivo del RG-58 de referencia (20 AWG, 0,033 in)
B_COAX = 2.95e-3 / 2         # m, radio del dieléctrico (0,116 in)
ER_PE = 2.25                 # polietileno macizo (la hoja no lo da; su velocidad del 66 % da 2,30)

def e_max_coax(v, a=A_COAX, b=B_COAX):
    return v / (a * math.log(b / a))

print(round(math.log(B_COAX / A_COAX), 4))  # => 1.2583
print(f"{e_max_coax(1900):.2e} V/m")  # => 3.60e+06 V/m
```

A la tensión máxima de la hoja, el polietileno junto al vivo soporta 3,6 MV/m, muy por debajo de su rigidez. El límite lo ponen las burbujas de aire, los conectores y el envejecimiento, no el material sano: la siguiente sección explica por qué una burbuja es el punto débil.

Una curiosidad útil de la misma fórmula: si el radio exterior b está fijado y quieres que el coaxial aguante la máxima tensión con un campo máximo dado, el radio del vivo óptimo es el que hace máximo a·ln(b/a), que se da con ln(b/a) = 1, es decir, b/a = e ≈ 2,718. Un vivo más fino concentra el campo; uno más grueso deja poco aislante.

```python
b = 1.0
mejor = max((a / 1000 for a in range(1, 1000)), key=lambda a: a * math.log(b / a))
print(round(b / mejor, 3))  # => 2.717
```

## Las condiciones de contorno

¿Qué le pasa al campo al cruzar la frontera entre dos materiales, por ejemplo del polietileno a una burbuja de aire, o del FR-4 al aire encima de una pista? Dos condiciones, cada una de una ley:

- La **componente tangencial de E es continua**. Sale de ∮ **E**·d**l** = 0 (capítulo 7) aplicada a un rectángulo muy estrecho que tenga un lado en cada material: si la componente a lo largo de la frontera fuera distinta a cada lado, la circulación no sería cero.
- La **componente normal de D salta en la carga libre de la frontera**: D1n − D2n = σ_libre. Sale de la ley de Gauss con una caja de pastillas que atraviese la frontera. Entre dos dieléctricos sin carga libre, la componente normal de **D** es continua, y por tanto la de **E** salta: ε1·E1n = ε2·E2n.

Con un conductor a un lado, se recuperan las del capítulo 6: dentro no hay campo, así que fuera no hay componente tangencial (el campo es perpendicular) y la normal vale D = σ.

Dos consecuencias prácticas. La primera: las líneas de campo **se doblan** al cruzar la frontera, como la luz al pasar del aire al agua. Si θ es el ángulo con la perpendicular a la frontera, tan θ1 / tan θ2 = ε1 / ε2: en el material de mayor εr, las líneas se tumban hacia la frontera.

![Frontera horizontal entre dos materiales: arriba aire, con εr igual a 1, y abajo un dieléctrico con εr igual a 4. Una línea de campo baja desde arriba formando un ángulo pequeño con la vertical en el aire y, al cruzar la frontera, se tuerce y sigue en el dieléctrico mucho más inclinada, casi tumbada. Junto al punto de cruce, dos flechas descomponen el campo a cada lado: la componente tangencial, horizontal, es igual en los dos materiales; la normal, vertical, es cuatro veces más corta en el dieléctrico.](figures/08-dielectric-refraction.svg "Al cruzar la frontera, la componente tangencial de E se conserva y la normal se divide por la εr")

```python
def angulo_salida(theta1_grados, er1, er2):
    t2 = math.tan(math.radians(theta1_grados)) * er2 / er1
    return math.degrees(math.atan(t2))

print(round(angulo_salida(20, 1.0, 4.0), 1))  # => 55.5
```

La segunda, la de la **burbuja**: una lámina fina de aire metida en un dieléctrico, perpendicular al campo, tiene la misma D que el material de alrededor (la componente normal es continua), así que su campo es εr veces mayor. En el polietileno, 2,25 veces; en una resina epoxi o una cerámica, más. La burbuja tiene más campo y, encima, el aire aguanta menos que el sólido: es donde empiezan las **descargas parciales**, pequeñas chispas internas que van carbonizando el aislante desde dentro hasta que se rompe. Por eso los transformadores y los cables de alta tensión se impregnan al vacío, y por eso la rigidez de una hoja de datos se ensaya con el material sano.

## La capacidad, desde los campos

La **capacidad** de dos conductores es C = Q/V: la carga que hay que llevar de uno al otro por cada voltio de diferencia de potencial. El esquema para calcularla es siempre el mismo: pones +Q en un conductor y −Q en el otro, calculas el campo (con Gauss, si hay simetría), lo integras de un conductor al otro para sacar V, y divides. Como el campo es proporcional a Q, Q se va, y **C solo depende de la geometría y de ε**. En un dieléctrico lineal, claro.

### Placas paralelas

Lo has visto: C = εA/d, suponiendo que el campo es uniforme entre las placas y nulo fuera, que es la aproximación de placas infinitas (capítulo 5). La sección «Con el ordenador» mide cuánto se equivoca en los bordes.

### El coaxial

El caso con solución exacta más útil de la electrónica. Con +λ por metro en el vivo, el campo entre conductores es λ/(2περ) (capítulo 6) y la tensión, λ/(2πε)·ln(b/a). La capacidad por metro:

```text
C′ = 2π·ε / ln(b/a)
```

El **coaxial de referencia** del libro es un RG-58, el **Belden 8240**, con los datos de su hoja (https://catalog.belden.com/techdata/en/8240_techdata.pdf): vivo de cobre macizo de 20 AWG y 0,033 in (0,838 mm) de diámetro, dieléctrico de polietileno macizo de 0,116 in (2,95 mm), malla de cobre estañado al 95 %, impedancia nominal de 52 Ω (la hoja precisa 51,5 ± 1,5 Ω), capacidad nominal de 28,5 pF/ft (93,5 pF/m) y velocidad de propagación del 66 %. La hoja no da la εr del polietileno; la de libro es 2,25, y la velocidad del 66 % corresponde a 1/0,66² = 2,30. Los capítulos 10, 13, 17, 23 y 24 usan este mismo cable.

```python
def c_coax(a=A_COAX, b=B_COAX, er=ER_PE):
    return 2 * math.pi * EPS0 * er / math.log(b / a)

print(round(c_coax() * 1e12, 2), "pF/m")  # => 99.48 pF/m
print(round(c_coax(er=1 / 0.66**2) * 1e12, 1), "pF/m")  # => 101.5 pF/m
print(round(c_coax() / 93.5e-12 - 1, 3))  # => 0.064
```

La fórmula da 99,5 pF/m; la hoja, 93,5: un 6 % menos. No es que la fórmula esté mal, sino que el cable no es el de la fórmula. La malla no es un tubo liso de radio b: está tejida con hilos que quedan **por fuera** del dieléctrico, y el radio eficaz del conductor exterior es algo mayor que el del polietileno; además, los diámetros y la εr tienen tolerancias. ¿Qué radio exterior haría falta para los 93,5 pF/m?

```python
b_eficaz = A_COAX * math.exp(2 * math.pi * EPS0 * ER_PE / 93.5e-12)
print(f"{2 * b_eficaz * 1e3:.2f} mm")  # => 3.20 mm
```

Unos 3,20 mm de diámetro eficaz frente a 2,95 mm: 0,12 mm por cada lado, del orden del grosor de los hilos de la malla. Es la discrepancia típica entre un modelo ideal y un componente real, y la forma honrada de presentarla es esta: la fórmula para entender de qué depende, la hoja para el valor.

### La esfera

Dos esferas concéntricas de radios a y b (o una esfera sola, con b → ∞): con Gauss, E = kQ/r² entre ellas, V = kQ(1/a − 1/b) y

```text
C = 4π·ε·a·b/(b − a)        y, aislada,   C = 4π·ε0·a
```

Una esfera del tamaño de la Tierra tiene una capacidad respetable pero no gigantesca:

```python
print(round(4 * math.pi * EPS0 * 6.371e6 * 1e6), "µF")  # => 709 µF
print(round(4 * math.pi * EPS0 * 0.005 * 1e12, 3), "pF")  # => 0.556 pF
```

709 µF, la de un electrolítico de un amplificador. Una esfera de 5 mm de radio, medio picofaradio: las cosas pequeñas aisladas tienen fracciones de picofaradio por centímetro de tamaño, y por eso el efecto de una mano cerca de un circuito de alta impedancia se mide en picofaradios.

## La energía en el dieléctrico

La energía de un condensador cargado es ½CV² (capítulo 7), y está en el campo. Con un dieléctrico lineal, la densidad de energía pasa de ½ε0E² a

```text
w = ½·E·D = ½·ε·E²
```

Para el condensador de placas, ½εE² por el volumen A·d, con E = V/d, da ½(εA/d)V²: lo mismo, por los dos caminos. Esa forma de contar dice cómo hacer un condensador que guarde mucha energía en poco volumen: con un material de εr alta **y** que aguante un campo alto, porque la energía va con E². Los dos requisitos se pelean: los materiales de εr más alta suelen ser los ferroeléctricos, que se saturan.

La energía también da la **fuerza** entre las placas. Con la carga fija (el condensador desconectado), separar las placas una distancia dx aumenta el volumen con campo en A·dx, y la energía en ½ε0E²·A·dx: ese trabajo lo has hecho tú contra una fuerza F = ½ε0E²·A, la **presión electrostática** ½ε0E² por el área.

```python
def presion(e):
    return 0.5 * EPS0 * e * e

e = 100 / 1e-3                        # 100 V entre placas a 1 mm
print(round(presion(e), 3), "Pa")  # => 0.044 Pa
print(round(presion(e) * 0.1 * 0.1 * 1e3, 3), "mN")  # => 0.443 mN
print(round(presion(3e6), 1), "Pa")  # => 39.8 Pa
```

Menos de medio milinewton en placas de 10×10 cm con 100 V, y con aire el techo son unos 40 Pa (a 3 MV/m): las fuerzas electrostáticas son débiles a escala humana, y por eso los motores son magnéticos. Pero en un **MEMS** (el acelerómetro de un móvil) las separaciones son de micras, unos pocos voltios dan campos enormes y las fuerzas electrostáticas mandan: mueven las piezas, y su posición se mide por la capacidad.

## Por qué un MLCC pierde capacidad con la tensión

Los cerámicos de clase 2 (X5R, X7R) usan **titanato de bario** (BaTiO3), un **ferroeléctrico**. En su red cristalina, el ion de titanio puede quedar algo desplazado del centro de su celda, en una de varias posiciones posibles, y cada celda es un dipolo permanente. Las celdas vecinas se ponen de acuerdo y forman **dominios** de polarización uniforme, con orientaciones distintas de un dominio a otro. Con un campo pequeño, los dominios que apuntan a favor crecen a costa de los otros y la polarización cambia muchísimo por cada voltio por metro: εr de miles.

Pero esa respuesta enorme tiene un límite: cuando casi todos los dominios ya apuntan a favor del campo, ya no queda nada que reorientar. La polarización se **satura**, como un núcleo de ferrita (capítulo 2 de *Máquinas eléctricas y accionamientos*), y lo que cuenta para un condensador en un circuito, la capacidad **incremental** dQ/dV (la que ve una señal pequeña o un rizado sobre la tensión continua de trabajo), cae. Cuanto más fina es cada capa de cerámica, mayor es el campo para la misma tensión y antes se satura. Por eso:

- La capacidad baja con la **tensión continua aplicada** (el *DC bias*): mucho en encapsulados pequeños y en condensadores de tensión nominal baja, cuyas capas son más finas (capítulo 13 de *Circuitos* y capítulo 10 de *Diseño de placas*, que dice dónde publican los fabricantes sus curvas).
- Depende de la **temperatura**: la estructura cristalina cambia con ella y los códigos X5R o X7R dicen dentro de qué margen.
- **Envejece**: los dominios se van «asentando» y la capacidad baja con el logaritmo del tiempo desde la última vez que se calentó el condensador por encima de su temperatura de Curie.
- Tiene **histéresis** y es **piezoeléctrico**: se deforma con el campo, y un MLCC con un rizado de audio puede «cantar».

Para hacerse una idea del campo: con una capa ilustrativa de 2 µm (los fabricantes no suelen publicar el grosor, y depende de la serie), 5 V dan 2,5 MV/m, casi la ruptura del aire, dentro de cada capa. Los cerámicos de clase 1 (C0G/NP0) usan materiales paraeléctricos, lineales, con εr de decenas: menos capacidad por volumen, pero estable con la tensión, la temperatura y el tiempo. Es el modelo de dieléctrico lineal de este capítulo, y la razón de que un filtro o un oscilador se monte con C0G.

## Con el ordenador

¿Cuánto se equivoca C = εA/d en un condensador de placas de verdad? En los bordes, el campo se abomba hacia fuera, y la carga se acumula cerca del borde de las placas (el efecto punta del capítulo 6, en las esquinas de una lámina). Se parte cada placa en n×n cuadraditos, cada uno con su densidad σ desconocida, y se impone que el potencial en el centro de cada uno sea el de su placa: +V/2 arriba y −V/2 abajo. El potencial que crea un cuadradito en otro es el de una carga puntual σh² (capítulo 7); el que crea sobre sí mismo, el del centro de un cuadrado de lado h con carga uniforme, σ·h·ln(1 + √2)/(π·ε0). Es un sistema de ecuaciones lineales, que se resuelve por eliminación de Gauss. Por simetría, la placa de abajo tiene exactamente −σ en cada cuadradito, así que solo hacen falta las incógnitas de la de arriba. El método se llama **de los momentos**, y el capítulo 28 lo usa con una antena.

```python
K = 1 / (4 * math.pi * EPS0)

def resolver(a, b):
    """Eliminación de Gauss con pivote parcial: devuelve x tal que a·x = b."""
    n = len(b)
    for c in range(n):
        piv = max(range(c, n), key=lambda r: abs(a[r][c]))
        a[c], a[piv], b[c], b[piv] = a[piv], a[c], b[piv], b[c]
        for r in range(c + 1, n):
            f = a[r][c] / a[c][c]
            a[r] = [x - f * y for x, y in zip(a[r], a[c])]
            b[r] -= f * b[c]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        x[r] = (b[r] - sum(a[r][k] * x[k] for k in range(r + 1, n))) / a[r][r]
    return x

def placas(lado, d, n, v=1.0):
    """Capacidad (F) y densidades de la placa de arriba, con n×n cuadraditos por placa."""
    h = lado / n
    celdas = [((i + 0.5) * h - lado / 2, (j + 0.5) * h - lado / 2)
              for i in range(n) for j in range(n)]
    propio = K * 4 * h * math.log(1 + math.sqrt(2))

    def influencia(p, q):
        misma = propio if p is q else K * h * h / math.dist(p, q)
        enfrente = K * h * h / math.sqrt(math.dist(p, q) ** 2 + d * d)
        return misma - enfrente                 # la placa de abajo tiene −σ

    sigma = resolver([[influencia(p, q) for q in celdas] for p in celdas],
                     [v / 2] * len(celdas))
    return sum(sigma) * h * h / v, sigma

ideal = EPS0 * 0.1 * 0.1 / 0.01                # placas de 10×10 cm a 1 cm
print(round(ideal * 1e12, 3), "pF")  # => 8.854 pF
for n in (6, 10, 14, 20):
    c, _ = placas(0.1, 0.01, n)
    print(n, round(c / ideal, 3))
```

```text
6 1.41
10 1.328
14 1.317
20 1.313
```

Con placas de 10 cm separadas 1 cm, la capacidad real es un 31 % mayor que la de la fórmula. Con rejillas más finas el resultado se estabiliza en torno a 1,31: el método trata cada cuadradito como una carga puntual al calcular su efecto sobre los demás, y eso solo es bueno cuando los cuadraditos son pequeños frente a la separación d (con 20 por lado, miden 5 mm). Con cuadraditos más grandes que d, el resultado no vale: la placa de enfrente está «dentro» de cada cuadradito. Cambiando la separación se ve cómo crece el efecto de borde con d/lado:

```python
for d in (0.02, 0.005):
    c, sigma = placas(0.1, d, 20)
    print(d, round(c / (EPS0 * 0.01 / d), 3))
```

```text
0.02 1.539
0.005 1.217
```

El exceso crece con la separación: 22 % a 5 mm, 31 % a 1 cm, 54 % a 2 cm. La fórmula εA/d es buena cuando d es muy pequeña frente al lado, como en un condensador real (micras frente a milímetros), y mala en un condensador casero de placas separadas. Ese exceso es la **capacidad de borde**, y la de una pista sobre un plano de masa tiene el mismo origen: el campo no se queda debajo de la pista, se abomba por los lados, y por eso las calculadoras de microstrip de *Diseño de placas* (capítulo 13) no usan εA/d. El capítulo 10 calcula esas geometrías con un resolvedor de la ecuación de Laplace.

La densidad de carga confirma la idea del capítulo 6. En el centro de la placa, σ es un 12 % mayor que la del condensador ideal, ε0·V/d: el método da la carga total de cada cuadradito, la de la cara de dentro más la de la cara de fuera, y en una placa de verdad algo de carga se va a la cara de fuera. Hacia el borde crece, y en las esquinas se dispara:

```python
c, sigma = placas(0.1, 0.01, 20)
ideal_sigma = EPS0 * 1.0 / 0.01
fila = [s / ideal_sigma for s in sigma[10::20]]       # la fila que cruza el centro
print(round(fila[10], 2), round(fila[0], 2), round(sigma[0] / ideal_sigma, 2))  # => 1.12 1.84 2.56
```

![Gráfica de la densidad de carga en la placa de arriba de un condensador de placas cuadradas de 10 cm separadas 1 cm, a lo largo de una recta que cruza la placa por el centro, de borde a borde. La densidad está dividida por la del condensador ideal, ε0·V/d. En el centro vale 1,12 y se mantiene casi plana en la mitad central de la placa; a partir de unos 2 cm del borde empieza a subir, y en los cuadraditos del borde llega a 1,84 (en las esquinas, fuera de esta recta, a 2,56). Una recta horizontal discontinua en 1 marca el valor ideal.](figures/08-plate-charge.svg "La carga se acumula en los bordes de las placas: es la capacidad de borde")

## En la mesa

Vas a medir capacidades con el multímetro (la mayoría de los multímetros digitales tienen una escala de capacidad, marcada con el símbolo del condensador o con «F»), y a comparar con la fórmula y con la hoja de datos.

Material: un trozo de **2 m de RG-58** (mejor si es el Belden 8240; si es otro RG-58, mira su hoja: todos rondan los 100 pF/m), con los extremos pelados y sin conectores; el multímetro con escala de capacidad; **dos hojas de papel de aluminio** de cocina de 18×25 cm; una **bolsa de congelación** de polietileno; un libro pesado, cinta adhesiva y un calibre o una regla.

**Etapa 1: el coaxial.** Pon el multímetro en la escala de capacidad más baja con las puntas al aire y apunta lo que marca: es la capacidad de las puntas y del propio aparato, unos pocos picofaradios (si tiene tecla REL o Δ, úsala para restarla). Conecta una punta al vivo y otra a la malla, en el mismo extremo, sin tocar el cable con las manos. El otro extremo, al aire, con el vivo y la malla sin tocarse. Lo esperado:

```python
for nombre, c_m in (("hoja", 93.5e-12), ("fórmula", c_coax())):
    print(nombre, round(2.0 * c_m * 1e12), "pF")
```

```text
hoja 187 pF
fórmula 199 pF
```

Unos 187 pF, más los picofaradios de las puntas si no los has restado. El margen razonable es de un ±5 % por la tolerancia del cable y la precisión del multímetro en su escala más baja, que suele ser peor (mira el manual: algo como ±3 % más unos cuantos dígitos). Con un RG-58 de otra marca, entre 185 y 205 pF. Divide por la longitud: tienes la capacidad por metro de tu cable.

**Etapa 2: el condensador casero.** Corta un rectángulo de la bolsa (una sola capa de plástico) más grande que el aluminio, pon una hoja de aluminio a cada lado, sin que se toquen por los bordes, y una tira de cinta para sacar un trocito de cada hoja como terminal. Mide el grosor de la bolsa: dobla el plástico en 16 capas, mide el paquete con el calibre y divide por 16. Pon el libro encima y mide la capacidad. Después, repite con dos y con cuatro capas de plástico. Con un grosor de 40 µm por capa (es un ejemplo: usa el tuyo) y εr = 2,25:

```python
def c_placas(area, d, er):
    return EPS0 * er * area / d

area = 0.18 * 0.25
for capas in (1, 2, 4):
    print(capas, round(c_placas(area, capas * 40e-6, 2.25) * 1e9, 1), "nF")
```

```text
1 22.4 nF
2 11.2 nF
4 5.6 nF
```

Ahí los bordes no importan (40 µm frente a 18 cm). Lo que importa es el **aire**: el plástico y el aluminio nunca están perfectamente planos, y entre ellos quedan huecos de micras con εr = 1. Lo más probable es que midas bastante menos que la fórmula con una capa, y que te acerques más con cuatro, porque los huecos pesan menos frente a un grosor mayor de plástico. Prueba con y sin el libro encima: si la capacidad sube mucho al apretar, eran huecos. Despeja la εr «eficaz» de cada medida, εr = C·d/(ε0·A), y verás que con más capas se acerca al 2,25 del polietileno. El modelo de placas paralelas es exacto; lo que no es exacto es suponer que la separación es el grosor del plástico.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué el valor cambia cuando acercas la mano?</summary>

Porque la mano es un conductor (malo, pero de sobra para la electrostática) unido a la capacidad de tu cuerpo respecto a todo lo demás. Al acercarla a una hoja, añades una capacidad entre esa hoja y tú. Con el coaxial pasa menos, porque el campo está dentro de la malla (capítulo 6) y la mano solo ve la malla. Por eso los instrumentos que miden picofaradios usan cables apantallados y una técnica de «guarda», y por eso un sensor capacitivo de botón táctil funciona: detecta precisamente esa capacidad añadida por el dedo.
</details>

## Avería

Te dan una bobina de 10 m de RG-58 que alguien guardó porque «a veces falla». Mides la capacidad entre vivo y malla desde un extremo: 0,37 nF. Desde el otro extremo: 0,56 nF. Con el óhmetro, entre los vivos de los dos extremos, circuito abierto; entre las mallas, 0,2 Ω.

<details class="ej" markdown="1">
<summary>¿Qué le pasa al cable y dónde?</summary>

Diez metros de este cable deberían dar unos 935 pF desde cualquiera de los dos extremos. Que desde cada extremo se mida menos, y distinto, dice que el multímetro solo ve **una parte** del cable: la capacidad es proporcional a la longitud de vivo que está conectada a la punta, y el vivo está **cortado** en algún punto (lo confirma el óhmetro: los dos vivos no tienen continuidad, y las mallas sí). Cada medida da la distancia al corte desde su extremo:

```python
c_por_metro = 93.5e-12
d1 = 0.37e-9 / c_por_metro
d2 = 0.56e-9 / c_por_metro
print(round(d1, 1), round(d2, 1), round(d1 + d2, 1))  # => 4.0 6.0 9.9
```

El corte está a unos 4 m del primer extremo. La suma, 9,9 m, cuadra con la longitud total, lo que confirma que no falta nada más: si la suma diera bastante menos, habría un segundo corte o un trozo dañado en medio. Con la tolerancia de la capacidad por metro (±5 %), la posición es buena a unos ±20 cm, suficiente para buscar el punto con los dedos: un vivo roto suele estar en un doblez o bajo una brida apretada, y a veces se nota un pellizco en la cubierta. Que «a veces falle» encaja con un vivo partido cuyos extremos se tocan o se separan según cómo se doble el cable.

Es una técnica real de localización de averías en cables: los localizadores comerciales de cortes miden capacidad, y los de impedancia y reflexiones (los reflectómetros, TDR), el tiempo que tarda un pulso en volver del corte. El segundo método lo explica el capítulo 13 de *Diseño de placas*, y su porqué desde los campos, el capítulo 23 de este libro. Un cortocircuito entre vivo y malla se localiza, en cambio, por la resistencia del vivo hasta el corto: 9,4 Ω por cada 1000 ft según la hoja, unos 31 mΩ por metro.
</details>

## Resumen

- Un dieléctrico se **polariza**: sus átomos y moléculas se convierten en dipolos alineados con el campo. **P** es el momento dipolar por unidad de volumen, y deja **cargas ligadas** σb = **P**·**n̂** en las caras, cuyo campo se opone al aplicado.
- **D** = ε0**E** + **P** cumple ∇·**D** = ρ_libre (exacto). En un dieléctrico **lineal**, **D** = ε**E** con ε = εr·ε0 (modelo: falla en frecuencia, en cristales y en ferroeléctricos).
- La **rigidez dieléctrica** es el campo al que el aislante se rompe; la del aire, unos 3 MV/m, depende de la forma, la separación y el ambiente. El coaxial de referencia a su tensión máxima tiene 3,6 MV/m junto al vivo.
- **Condiciones de contorno**: E tangencial continua; D normal salta en σ_libre. Las líneas se doblan (tan θ1/tan θ2 = ε1/ε2) y una burbuja de aire tiene εr veces más campo: descargas parciales.
- **C = Q/V** depende solo de la geometría y de ε. Plano εA/d; coaxial 2πε/ln(b/a); esfera aislada 4πε0a (la Tierra, 709 µF).
- **Coaxial de referencia** (Belden 8240, RG-58): a = 0,419 mm, b = 1,475 mm, εr = 2,25; la fórmula da 99,5 pF/m y la hoja 93,5 pF/m (la malla no es un tubo liso).
- **Energía** ½εE² por metro cúbico; **presión electrostática** ½ε0E² (débil a escala humana, dominante en un MEMS).
- **Efectos de borde**: con placas de 10 cm a 1 cm, la capacidad real es un 31 % mayor que εA/d; la carga se acumula en los bordes.
- Un **MLCC de clase 2** es ferroeléctrico: su polarización se satura con la tensión, y la capacidad incremental cae (*DC bias*), además de variar con la temperatura y envejecer. Los C0G son lineales.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Cargas un condensador de placas de aire a 100 V, lo desconectas de la fuente y metes entre sus placas una lámina de polietileno que lo llena del todo. ¿Qué pasa con la carga, la tensión, el campo y la energía? ¿Y si lo haces sin desconectarlo?</summary>

**Desconectado**, la carga libre no tiene adónde ir: Q constante. **D** = σ no cambia (solo depende de la carga libre), **E** = D/ε se divide por 2,25, y la tensión E·d también: baja a 44,4 V. La capacidad se ha multiplicado por 2,25, y la energía, Q²/(2C), se divide por 2,25. La energía que falta la ha hecho el campo sobre el dieléctrico: la lámina es **atraída** hacia dentro del condensador (por el campo de borde, que tira de sus cargas ligadas), y si la sueltas, entra sola.

**Conectado** a la fuente, la tensión es la que fija la fuente: 100 V. El campo E = V/d no cambia, D = εE se multiplica por 2,25, y con él la carga: la fuente entrega 1,25 veces la carga inicial adicional. La energía guardada, ½CV², se multiplica por 2,25. La fuente ha entregado Q·V de más, el doble de lo que ha subido la energía guardada; la otra mitad es, de nuevo, el trabajo sobre el dieléctrico que entra.
</details>

<details class="ej" markdown="1">
<summary>2. Tienes un coaxial con aire (un tubo de cobre de 10 mm de diámetro interior y una varilla de 3 mm centrada). Calcula su capacidad por metro, el campo máximo junto a la varilla con 1 kV y qué diámetro de varilla le permitiría aguantar más tensión antes de llegar a 3 MV/m.</summary>

Con las fórmulas del capítulo, para aire (εr = 1):

```python
a, b = 1.5e-3, 5e-3
print(round(c_coax(a, b, 1.0) * 1e12, 1), "pF/m")  # => 46.2 pF/m
print(f"{e_max_coax(1000, a, b):.3e}")  # => 5.537e+05
v_max = lambda a_: 3e6 * a_ * math.log(b / a_)
print(round(v_max(a)), round(v_max(b / math.e)))  # => 5418 5518
```

Con 1 kV, 0,55 MV/m junto a la varilla, lejos de la ruptura. La tensión máxima, con 3 MV/m en la superficie de la varilla, es de 5,4 kV; con el diámetro óptimo, 2b/e = 3,68 mm, sube a 5,5 kV, poco más, porque el máximo de a·ln(b/a) es muy plano. Pero cuidado: en un tubo de aire, 3 MV/m es una estimación de libro (capítulo 13 de *Circuitos*), y cualquier rugosidad de la varilla o mota de polvo concentra el campo (efecto punta, capítulo 6). Un diseño real deja mucho margen por debajo.
</details>

<details class="ej" markdown="1">
<summary>3. En una fuente de 3,3 V, un compañero sustituye un cerámico de 22 µF X5R de 25 V y encapsulado 1206 por uno de 22 µF X5R de 6,3 V en 0603, «que es lo mismo y más pequeño». El rizado de salida se duplica. Explica desde los campos por qué, y qué dato pedirías al fabricante para elegir bien.</summary>

Los dos son «22 µF», pero esa es la capacidad sin tensión continua. El de 6,3 V en 0603 cabe en un volumen mucho menor porque sus capas de titanato de bario son más finas y hay más; con la misma tensión de 3,3 V, el campo en cada capa es mayor (E = V/espesor), y la polarización del ferroeléctrico está mucho más cerca de saturarse. La capacidad incremental, la que filtra el rizado, cae más. El de 25 V tiene capas más gruesas: con 3,3 V, su campo es pequeño y conserva casi toda su capacidad.

Si el rizado se ha duplicado y se debe solo al condensador (el rizado de un buck es inversamente proporcional a la capacidad de salida mientras domine la capacidad, capítulo 12 de *Electrónica de potencia*), el nuevo conserva aproximadamente la mitad de capacidad efectiva que el viejo a 3,3 V. El dato que hay que pedir es la **curva de capacidad frente a tensión continua** de cada referencia concreta (los fabricantes la publican, y muchos tienen simuladores en su web), y elegir por la capacidad **a la tensión de trabajo**, no por la nominal. Es el mismo razonamiento de *Diseño de placas* (capítulo 10), ahora con su porqué: la «permitividad» de una cerámica de clase 2 no es una constante, sino la pendiente de una curva que se aplana.
</details>
