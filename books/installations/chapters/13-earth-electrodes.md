# Tomas de tierra

En el capítulo 11, la tierra de la vivienda de referencia era un número: RA = 10 Ω. Con él salían la corriente de defecto, la tensión de la masa y la resistencia máxima que admite un diferencial de 30 mA. Pero ¿qué es la resistencia de un trozo de cobre enterrado? El cobre apenas tiene resistencia; lo que se opone al paso de la corriente es **el terreno**, y no un trozo concreto de terreno, sino todo el volumen por el que la corriente se abre camino hasta perderse en la tierra lejana. Esa resistencia depende de la forma del electrodo, de su tamaño y, sobre todo, de un dato que nadie elige: la resistividad del suelo, que además cambia con la lluvia y con la estación.

En este capítulo vas a deducir de dónde sale la resistencia de tierra a partir de un electrodo semiesférico, a entender las fórmulas de la ITC-BT-18 y lo que esconden, a ver por qué dos picas no valen la mitad que una, qué son las tensiones de paso y de contacto y cómo se mide una tierra (explicado, porque medirla es trabajo de una empresa instaladora). Y vas a fijar la tierra de la vivienda de referencia: un anillo de cobre en el fondo de la cimentación.

## De dónde sale la resistencia de tierra

La pregunta se resuelve con un electrodo ideal: una **semiesfera** de metal de radio r enterrada a ras de suelo, en un terreno uniforme de resistividad ρ. La corriente I que entra por ella sale en todas direcciones hacia abajo, repartida por igual por la superficie de semiesferas cada vez mayores. A una distancia x del centro, esa superficie mide 2πx², así que la densidad de corriente es `J = I / (2πx²)` y el campo eléctrico, por la ley de Ohm en forma local (capítulo 3 de *Circuitos*), `E = ρ · J`. Integrando el campo desde x hasta el infinito sale el potencial del suelo respecto a la tierra lejana:

```text
V(x) = ρ · I / (2π · x)
```

En la superficie del electrodo, x = r, el potencial es `ρ·I/(2πr)`, y la resistencia de tierra es ese potencial entre la corriente: `R = ρ / (2πr)`. Dos consecuencias se leen directamente.

La primera: la resistencia está **concentrada junto al electrodo**. La que hay entre el electrodo y una semiesfera de radio x es la total menos la que queda fuera, `ρ/(2πr) − ρ/(2πx)`, así que la fracción de la resistencia que hay dentro de x es `1 − r/x`:

```python
import math

def r_semiesfera(rho, radio):
    return rho / (2 * math.pi * radio)

def fraccion_dentro(radio, x):
    return 1 - radio / x

print(round(r_semiesfera(200, 0.5), 1))  # => 63.7
print(round(fraccion_dentro(0.5, 5), 2))  # => 0.9
print(round(fraccion_dentro(0.5, 50), 2))  # => 0.99
```

Una semiesfera de medio metro en un terreno de 200 Ω·m tiene 63,7 Ω, y el 90 % de esa resistencia está en los cinco primeros metros de terreno. Por eso importa tanto el contacto entre el electrodo y la tierra que lo rodea, por eso se mejora una toma de tierra tratando el terreno de alrededor y por eso, como verás al hablar de la medida, el electrodo auxiliar tiene que estar lejos.

La segunda: la resistencia es inversamente proporcional al **tamaño** del electrodo. Para bajarla a la mitad hay que duplicar el radio; para bajarla a 10 Ω en ese terreno haría falta una semiesfera de más de 3 m de radio. Los electrodos reales no son semiesferas, sino picas, conductores y mallas, que consiguen «tamaño» con poco metal: lo que cuenta es lo lejos que llegan, no cuánto cobre tienen.

## La resistividad del terreno

La resistividad de un suelo es, casi siempre, la del **agua** que hay en sus poros y de las sales disueltas en ella: los granos de arena o de roca apenas conducen. Por eso varía tanto. La tabla 3 de la ITC-BT-18 da valores orientativos que abarcan cuatro órdenes de magnitud: de algunas unidades a 30 Ω·m en terrenos pantanosos, de 50 a 500 Ω·m en arenas arcillosas, de 200 a 3000 Ω·m en arena silícea, de 1500 a 10 000 Ω·m en granitos. Y la tabla 4 da tres valores medios para un primer cálculo: 50 Ω·m para terrenos cultivables y fértiles, 500 Ω·m para terraplenes poco fértiles y 3000 Ω·m para suelos pedregosos desnudos y arenas secas.

Dentro del mismo terreno, la resistividad sube cuando el suelo se seca y se dispara cuando se hiela, porque el hielo apenas conduce. Por eso la ITC-BT-18 (apartado 3.1) pide que la profundidad de las tomas de tierra sea tal que la pérdida de humedad o el hielo no las lleven por encima del valor previsto, y nunca menos de 0,5 m; y por eso su apartado 12 manda comprobar la tierra al menos una vez al año, **en la época en que el terreno esté más seco**, que es cuando peor está.

Para la vivienda de referencia, este libro toma una arena arcillosa de **ρ = 200 Ω·m**, dentro del intervalo de la tabla 3; y para el peor verano, una hipótesis del libro (no un dato normativo): que la resistividad se triplique, hasta 600 Ω·m.

### Medir la resistividad: el método de Wenner

La resistividad de un solar se mide antes de construir con el **método de Wenner**: cuatro electrodos clavados en línea, separados una misma distancia a. Un telurómetro inyecta corriente por los dos de los extremos y mide la tensión entre los dos centrales; el cociente es una resistencia R, y si los electrodos son pequeños frente a a, la resistividad aparente es `ρ = 2π · a · R`. Con a = 3 m y una lectura de 10,6 Ω:

```python
def wenner(a, r):
    return 2 * math.pi * a * r

print(round(wenner(3, 10.6)))  # => 200
```

La gracia del método es que la corriente penetra más cuanto más se separan los electrodos: repitiendo la medida con a = 1, 2, 4, 8 m se ve cómo cambia la resistividad con la profundidad, que es lo que decide si conviene una pica larga o un conductor horizontal. Es una medida para una empresa instaladora o una ingeniería, con el terreno libre y sin nada enterrado que la falsee; aquí solo se explica.

## Picas, conductores y placas

La tabla 5 de la ITC-BT-18 da tres fórmulas para estimar la resistencia de un electrodo:

| Electrodo | Resistencia de tierra |
|---|---|
| Placa enterrada de perímetro P | R = 0,8 ρ / P |
| Pica vertical de longitud L | R = ρ / L |
| Conductor enterrado horizontalmente de longitud L | R = 2 ρ / L |

Son fórmulas de bolsillo, deliberadamente simples, y el propio texto avisa de que «no dan más que un valor muy aproximado». La de la pica se puede comparar con la expresión clásica de Dwight para una varilla de longitud L y radio a clavada desde la superficie, que sale de suponer la corriente repartida por igual a lo largo de la varilla y su imagen respecto a la superficie: `R = ρ/(2πL) · (ln(4L/a) − 1)`.

```python
def pica_itc(rho, largo):
    return rho / largo

def pica_dwight(rho, largo, radio):
    return rho / (2 * math.pi * largo) * (math.log(4 * largo / radio) - 1)

print(pica_itc(200, 2))  # => 100.0
print(round(pica_dwight(200, 2, 0.007), 1))  # => 96.2
print(round(pica_dwight(200, 4, 0.007), 1))  # => 53.6
print(round(pica_dwight(200, 2, 0.014), 1))  # => 85.1
```

Para una pica de 2 m y 14 mm de diámetro, la fórmula del Reglamento da 100 Ω y la de Dwight, 96,2 Ω: la de la ITC es un redondeo prudente. Y la de Dwight enseña algo que la de la ITC esconde: duplicar la longitud casi divide por dos la resistencia (53,6 Ω), pero duplicar el diámetro apenas la baja un 12 % (85,1 Ω), porque el radio solo entra en un logaritmo. Una pica más gruesa es más robusta para clavarla, no mejor tierra.

### Varias picas no son resistencias en paralelo

Cuando una pica no basta, se añaden más. Pero dos picas de 96 Ω no dan 48 Ω: cada una sube el potencial del terreno que rodea a la otra, y la corriente de la segunda tiene que atravesar un suelo que ya está «ocupado». La resistencia del conjunto es mayor que la del paralelo, tanto más cuanto más juntas están. Lo calcularás en la sección «Con el ordenador»: con 2 m de separación, la pareja tiene 54,5 Ω, un 13 % más que el paralelo ideal; con 8 m, 50,0 Ω. Es la razón de la regla de la GUÍA-BT-26, que pide separar las picas al menos **dos veces su longitud**.

## Tensiones de paso y de contacto

Cuando la corriente de un defecto entra en la tierra, el electrodo sube de potencial respecto a la tierra lejana: es la **subida de potencial** RA · Id, la «tensión de defecto». Y el terreno de alrededor sube con él, siguiendo un perfil parecido al `ρI/(2πx)` de la semiesfera. Esa forma tiene dos consecuencias para una persona:

- **Tensión de contacto**: la diferencia entre una masa unida al electrodo, que está a RA · Id, y el suelo que pisa la persona que la toca, que está por debajo. Cuanto más lejos del electrodo esté la persona, mayor es la tensión de contacto, hasta llegar a la subida de potencial entera.
- **Tensión de paso**: la diferencia entre dos puntos del suelo separados un metro, la distancia convencional de un paso. Es máxima junto al electrodo, donde el perfil es más empinado.

Con la tierra de una pica sola (96 Ω), la falta franca del capítulo 11 en la vivienda daría:

```python
rb = 20
ra_pica = 96.0
i_d = 230 / (ra_pica + rb)
subida = ra_pica * i_d
radio_eq = 200 / (2 * math.pi * ra_pica)          # la semiesfera de la misma resistencia
paso = subida * (1 - radio_eq / (radio_eq + 1))   # del borde a un metro más allá
print(round(i_d, 2), round(subida), round(radio_eq, 2))  # => 1.98 190 0.33
print(round(paso))  # => 143
```

La masa sube a 190 V y, junto a la pica, un paso de un metro abarca 143 V (es una estimación con la semiesfera equivalente, que exagera algo el perfil junto a una pica real). Son tensiones que dependen del terreno, no del electrodo solo, y por eso el Reglamento de alta tensión, donde las corrientes de defecto son de cientos o miles de amperios, las limita expresamente: la ITC-RAT-13 da las tensiones de paso y de contacto admisibles en función de la duración de la falta (capítulo 10) y del terreno, contando la resistencia del calzado (2000 Ω por pie) y la de contacto de cada pie con el suelo (tres veces la resistividad superficial). En baja tensión, lo que limita el riesgo en una vivienda TT es otra cosa: que el diferencial corte en milisegundos (capítulo 12).

![Gráfica del potencial de la superficie del terreno, en porcentaje de la subida de potencial del electrodo, a lo largo de una línea de 32 metros que cruza la vivienda por el centro, con la planta de la casa sombreada entre 0 y 8 metros. Con el anillo de cobre de la cimentación, el potencial vale un 65 % sobre el anillo, baja a un 53 % en el centro de la casa y cae despacio por fuera, hasta un 18 % a 12 metros. Con una pica de 2 metros sola en el centro de la casa, el potencial es un pico estrecho del 100 % sobre la pica que cae por debajo del 10 % a 4 metros.](figures/13-surface-potential.svg "Potencial de la superficie con el anillo de la cimentación y con una pica sola en el centro, calculado con el modelo de la sección «Con el ordenador»")

La figura compara las dos tierras. Con una pica, el suelo de la casa está casi a potencial cero mientras la masa sube entera: quien toque una lavadora en defecto sufre casi toda la subida de potencial. Con el **anillo bajo la cimentación**, el suelo de toda la casa sube a la mitad de la tensión de la masa: la tensión de contacto se reduce a la otra mitad. El anillo no solo tiene menos resistencia; además **iguala potenciales** bajo los pies de quien está dentro. Es la misma idea que la de la red equipotencial de un centro de transformación (capítulo 24) y la de la equipotencialidad de un baño (capítulo 14).

### La tierra del centro de transformación, lejos

La subida de potencial también viaja por el terreno. Si un defecto en la parte de alta tensión del centro de transformación lleva a tierra cientos de amperios por su toma de tierra de protección, el terreno de alrededor sube cientos de voltios, y una toma de tierra de una vivienda cercana se los llevaría a sus masas. La ITC-BT-18 (apartado 11) prohíbe unir las masas de la instalación con la tierra de protección del centro de transformación, y pide que estén separadas al menos 15 m si la resistividad es inferior a 100 Ω·m; si el terreno es peor conductor, que la distancia se calcule con `D = ρ · Id / (2π · U)`, donde Id es la corriente de defecto a tierra en el lado de alta tensión (la facilita la empresa distribuidora) y U vale 1200 V en redes TT si el defecto se elimina en 5 s o menos (250 V si no). La fórmula es la de la semiesfera despejada: la distancia a la que el terreno ha bajado hasta U.

El alimentador de 20 kV de referencia tiene el neutro a tierra a través de 25,4 Ω. Sin contar la resistencia de la propia toma de tierra ni la de la línea, la corriente de defecto no pasa de `20 000/√3 / 25,4`:

```python
i_at = 20_000 / math.sqrt(3) / 25.4
print(round(i_at))  # => 455
print(round(200 * i_at / (2 * math.pi * 1200), 1))  # => 12.1
print(round(600 * i_at / (2 * math.pi * 1200), 1))  # => 36.2
```

Con 200 Ω·m bastarían 12 m; con el terreno seco, 36 m. El capítulo 24 calcula la tierra del centro de transformación con su corriente de defecto real.

## La medida, explicada

La resistencia de una toma de tierra se mide con un telurómetro por el **método de caída de potencial**. El aparato inyecta una corriente entre el electrodo que se quiere medir y un **electrodo auxiliar de corriente**, clavado lejos; con una **sonda de tensión**, clavada entre los dos, mide la tensión entre el electrodo y la sonda, y la divide por la corriente. Para hacerla hay que abrir el dispositivo de medida (el puente desmontable que la ITC-BT-18 exige en el borne principal de tierra), de modo que el electrodo quede separado de la instalación: es trabajo de una empresa instaladora, con la instalación en condiciones de seguridad.

¿Dónde se clava la sonda? Si está demasiado cerca del electrodo, queda dentro de su «zona de influencia» y mide solo una parte de su resistencia; demasiado cerca del auxiliar, suma parte de la de este. Si el electrodo y el auxiliar se modelan como semiesferas, la tensión medida con la sonda a una distancia x, con el auxiliar a una distancia D, da una resistencia aparente

```text
R(x) = ρ/(2π) · (1/r − 1/(D − r) − 1/x + 1/(D − x))
```

que coincide con la verdadera, ρ/(2πr), cuando los tres últimos términos se anulan: con r pequeño frente a D, eso ocurre para **x = 0,618 · D**. Es la regla del 62 %:

```python
def resistencia_aparente(r_real, rho, d, x):
    k = rho / (2 * math.pi)
    radio = k / r_real
    return k * (1 / radio - 1 / (d - radio) - 1 / x + 1 / (d - x))

for x in (30, 62, 90):
    print(x, round(resistencia_aparente(10, 200, 100, x), 2))
print(round(resistencia_aparente(10, 200, 100, 62), 2))  # => 10.0
```

![Gráfica de la resistencia aparente de una toma de tierra de 10 ohmios, medida por caída de potencial con el electrodo auxiliar a 100 metros, frente a la distancia de la sonda de tensión. La curva sube deprisa desde 3,6 ohmios con la sonda a 5 metros, se aplana entre 20 y 80 metros alrededor de 9 a 11 ohmios, cruza los 10 ohmios con la sonda a 62 metros y se dispara por encima de 15 ohmios cerca del electrodo auxiliar.](figures/13-fall-of-potential.svg "Método de caída de potencial: la resistencia aparente según dónde se clave la sonda (modelo de semiesferas)")

La curva tiene un tramo casi plano en el medio, y la buena práctica de las guías de los fabricantes de telurómetros es repetir la medida moviendo la sonda un poco hacia cada lado del 62 %: si las tres lecturas casi coinciden, el auxiliar está lo bastante lejos; si no, hay que alejarlo. Para un anillo de 12 × 8 m, «lejos» son decenas de metros, que en una parcela urbana no siempre existen. Por eso hay otros métodos (la pinza de bucle, que mide sin desconectar cuando hay varias tierras en paralelo, o la impedancia de bucle desde un enchufe) que el capítulo 25 explica con las verificaciones.

## La tierra de la vivienda de referencia

La ITC-BT-26 pide que en todo edificio nuevo se instale la toma de tierra en el fondo de las zanjas de la cimentación, **antes de empezar esta**: un conductor de cobre desnudo formando un **anillo cerrado** a lo largo de todo el perímetro. La GUÍA-BT-26 precisa una sección mínima de 35 mm², una profundidad recomendada de 0,8 m y picas repartidas por el anillo, separadas al menos dos veces su longitud, cuando haga falta bajar la resistencia. Y da una tabla con el número orientativo de picas según el terreno y la longitud del anillo, con un objetivo práctico de menos de 15 Ω en edificios con pararrayos y de **37 Ω sin pararrayos**.

La vivienda de referencia tiene una planta de 12 × 8 m:

```python
largo_anillo = 2 * (12 + 8)
ra = 2 * 200 / largo_anillo                 # ITC-BT-18, tabla 5
ra_seco = 2 * 600 / largo_anillo
print(largo_anillo, ra, ra_seco)  # => 40 10.0 30.0
print(round(50 / 0.030), round(50 / ra_seco, 2))  # => 1667 1.67
```

- **Anillo de cobre desnudo de 35 mm², a 0,8 m, de 40 m**, sin picas. Para arenas arcillosas sin pararrayos, la tabla A de la GUÍA-BT-26 pide un anillo de al menos 28 m sin picas; los 40 m cumplen. (El 37 Ω de la guía, con 28 m de anillo, es coherente con una resistividad de unos 500 Ω·m, el extremo alto de la tabla 3 para este terreno; es una deducción de este libro, no algo que la guía diga.)
- **RA = 10 Ω** con la fórmula de la ITC; en un verano muy seco, 30 Ω. Los dos, muy por debajo de los 1667 Ω que bastarían con un diferencial de 30 mA (capítulo 11) y de los 37 Ω de la guía.
- **Línea de enlace** de cobre aislado de 16 mm² hasta el **borne principal de tierra**, junto a la caja de protección y medida, con el dispositivo de medida desmontable. De ese borne salen el conductor de protección de la derivación individual y las uniones equipotenciales principales (agua, gas, calefacción), que es lo que el capítulo 11 suponía.
- A ese anillo se conectan, según la ITC-BT-26 y su guía, las armaduras de la cimentación y las estructuras metálicas del edificio, que lo convierten en parte de una malla más grande.

Lo importante no es el número exacto, sino que sobra margen: incluso con el terreno el triple de seco, la tierra cumple la ITC-BT-24 con holgura. Y que el anillo, a diferencia de una pica en el jardín, hace equipotencial el suelo de toda la casa. El capítulo 27 recoge esta tierra en la memoria técnica.

## Con el ordenador

### Un electrodo cualquiera, partido en trozos

Las fórmulas de la tabla 5 solo sirven para electrodos simples. Para un anillo con picas, o dos picas juntas, se puede programar un modelo sencillo y bastante bueno, el **método del potencial medio**: se parte el electrodo en trozos rectos, se supone que cada trozo lleva su propia corriente, repartida por igual a lo largo de él, y se buscan las corrientes que ponen todos los trozos al mismo potencial (el electrodo es de cobre: es una superficie equipotencial). El suelo se trata con una **imagen**: la superficie del terreno no deja salir corriente al aire, y eso equivale a un espejo de cada trozo encima de la superficie, con la misma corriente, en un terreno infinito.

El potencial que crea 1 A repartido en un segmento recto de longitud L, en un medio infinito, tiene una expresión cerrada con el arco seno hiperbólico:

```python
def potencial_trozo(a, b, radio, p):
    """Potencial en p de 1 A repartido en el trozo a-b de un medio infinito, por rho/(4·pi)."""
    largo = math.dist(a, b)
    u = [(q - s) / largo for s, q in zip(a, b)]
    d = [pi - ai for pi, ai in zip(p, a)]
    a_lo_largo = sum(x * y for x, y in zip(d, u))
    lejos = math.sqrt(max(sum(x * x for x in d) - a_lo_largo**2, radio**2))
    return (math.asinh((largo - a_lo_largo) / lejos) + math.asinh(a_lo_largo / lejos)) / largo


def espejo(p):
    return (p[0], p[1], -p[2])


def resolver(m, b):
    """Gauss con pivote parcial."""
    n = len(b)
    m = [fila[:] + [b[k]] for k, fila in enumerate(m)]
    for col in range(n):
        piv = max(range(col, n), key=lambda f: abs(m[f][col]))
        m[col], m[piv] = m[piv], m[col]
        for f in range(col + 1, n):
            factor = m[f][col] / m[col][col]
            for c in range(col, n + 1):
                m[f][c] -= factor * m[col][c]
    x = [0.0] * n
    for f in range(n - 1, -1, -1):
        x[f] = (m[f][n] - sum(m[f][c] * x[c] for c in range(f + 1, n))) / m[f][f]
    return x


def potencial(trozo, p, rho):
    a, b, radio = trozo
    directo = potencial_trozo(a, b, radio, p)
    imagen = potencial_trozo(espejo(a), espejo(b), radio, p)
    return (directo + imagen) * rho / (4 * math.pi)


def tierra(trozos, rho):
    """(resistencia, reparto de 1 A entre los trozos)."""
    medios = [tuple((s + q) / 2 for s, q in zip(a, b)) for a, b, _ in trozos]
    m = [[potencial(t, p, rho) for t in trozos] for p in medios]
    corrientes = resolver(m, [1.0] * len(trozos))
    total = sum(corrientes)
    return 1 / total, [i / total for i in corrientes]
```

Con dos ayudantes que parten una pica y el anillo, se calcula todo lo del capítulo (la profundidad z es positiva hacia abajo):

```python
def pica(x, y, arriba=0.0, largo=2.0, radio=0.007, n=8):
    paso = largo / n
    return [((x, y, arriba + k * paso), (x, y, arriba + (k + 1) * paso), radio) for k in range(n)]


def anillo(ancho=12.0, fondo=8.0, prof=0.8, seccion=35.0, n=8):
    radio = math.sqrt(seccion / math.pi) / 1000
    esquinas = [(0, 0), (ancho, 0), (ancho, fondo), (0, fondo), (0, 0)]
    trozos = []
    for (x0, y0), (x1, y1) in zip(esquinas, esquinas[1:]):
        for k in range(n):
            a = (x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n, prof)
            b = (x0 + (x1 - x0) * (k + 1) / n, y0 + (y1 - y0) * (k + 1) / n, prof)
            trozos.append((a, b, radio))
    return trozos


r_pica, _ = tierra(pica(0, 0), 200)
print(round(r_pica, 1))  # => 96.0
for separacion in (2, 4, 8):
    r_dos, _ = tierra(pica(0, 0) + pica(separacion, 0), 200)
    print(separacion, round(r_dos, 1))
print(round(tierra(pica(0, 0) + pica(2, 0), 200)[0], 1))  # => 54.5
print(round(tierra(pica(0, 0) + pica(8, 0), 200)[0], 1))  # => 50.0
```

El modelo reproduce la fórmula de Dwight para una pica (96,0 frente a 96,2 Ω) y cuantifica lo que se contaba antes: dos picas a 2 m tienen 54,5 Ω; a 4 m, 51,7 Ω; a 8 m, 50,0 Ω; el paralelo ideal sería 48 Ω. Ahora, el anillo de la vivienda:

```python
r_anillo, reparto = tierra(anillo(), 200)
print(round(r_anillo, 2))  # => 10.86
roto = anillo()[1:]                      # un corte en una esquina
print(round(tierra(roto, 200)[0], 2))  # => 11.05
esquinas = [t for x, y in ((0, 0), (12, 0), (12, 8), (0, 8)) for t in pica(x, y, arriba=0.8)]
print(round(tierra(anillo() + esquinas, 200)[0], 2))  # => 9.69


def fraccion_superficie(trozos, reparto, r, x, y):
    return sum(i * potencial(t, (x, y, 0.0), 200) for i, t in zip(reparto, trozos)) / r

print(round(fraccion_superficie(anillo(), reparto, r_anillo, 6, 4), 2))  # => 0.53
```

Tres resultados para pensar. El anillo tiene 10,86 Ω, un 9 % más que los 10 Ω de la fórmula de la ITC: la fórmula `2ρ/L` es para un conductor recto, y en un anillo los lados se «estorban» como dos picas juntas. Un corte en el anillo apenas cambia la resistencia (11,05 Ω): por eso la resistencia de tierra, sola, no detecta un anillo roto, y por eso la inspección de la ITC-BT-18 pide además descubrir los electrodos cada cinco años donde el terreno no favorezca su conservación. Y cuatro picas de 2 m en las esquinas solo bajan la resistencia a 9,69 Ω, porque la mayor parte de su terreno ya lo «ocupa» el anillo: en este solar no merecen la pena. El último número es el de la figura de las tensiones de contacto: el centro de la casa sube al 53 % de la tensión de la masa.

## Avería

Una vivienda de los años noventa con el mismo terreno que la de referencia tiene como toma de tierra una sola pica de 2 m en el jardín, unida al borne principal de tierra por un conductor de 16 mm². En la revisión, en febrero, después de semanas de lluvia, la empresa instaladora mide por caída de potencial, con el puente de medida abierto, 380 Ω, y la lectura apenas cambia al mover la sonda. Cinco años antes, en la misma época, había medido 95 Ω. Los diferenciales de 30 mA disparan bien en la prueba. ¿Qué ha pasado y qué riesgo hay?

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Primero, descartar el terreno. Si la pica estuviera bien, la resistencia medida daría la resistividad del suelo, despejando de la fórmula de Dwight:

```python
rho_aparente = 380 / pica_dwight(1, 2, 0.007)
print(round(rho_aparente))  # => 790
```

Haría falta una resistividad de 790 Ω·m, cuatro veces la de una arena arcillosa en invierno húmedo y por encima del verano seco más pesimista del libro. Que la lectura no cambie al mover la sonda dice que la medida es buena. Y cinco años antes, en la misma época, la misma pica daba 95 Ω, coherente con 200 Ω·m. Lo que ha cambiado es **el electrodo o su unión**: una pica de acero cobrizado cuyo recubrimiento se ha perdido y se ha corroído, o la unión del conductor con la pica, enterrada y oxidada, que ahora es una resistencia de contacto de cientos de ohmios. Es lo que el apartado 12 de la ITC-BT-18 manda vigilar descubriendo los electrodos.

El riesgo inmediato es moderado porque hay diferenciales de 30 mA: con 380 Ω, la tensión de contacto con IΔn es `380 · 0,030 = 11,4 V`, muy por debajo de 50 V, y la condición RA · IΔn ≤ 50 V sigue cumpliéndose. Pero el margen depende ya solo de que el diferencial funcione; la tierra sigue empeorando, y si la unión llega a abrirse del todo, las masas quedan sin tierra y el diferencial solo actuará cuando la corriente pase por una persona (el caso de la lavadora del capítulo 10). La solución, que hace una empresa instaladora, es descubrir la unión, rehacerla con una grapa adecuada o sustituir la pica y, ya que se abre el jardín, añadir una segunda pica a más de 4 m de la primera.
</details>

## Resumen

- La resistencia de tierra es la del **terreno** que rodea al electrodo. Con una semiesfera, el suelo está a `ρI/(2πx)` y R = ρ/(2πr); el 90 % de la resistencia está a menos de diez radios.
- La resistividad depende del agua y las sales del suelo: va de unidades a miles de Ω·m (ITC-BT-18, tablas 3 y 4), sube al secarse y con el hielo. Por eso la tierra se revisa cada año en la época seca. Se mide con el método de Wenner (ρ = 2πaR).
- Las fórmulas de la tabla 5 (placa 0,8ρ/P, pica ρ/L, conductor 2ρ/L) son aproximaciones prudentes. La longitud manda; el grosor de una pica apenas importa.
- Varias picas juntas no son resistencias en paralelo: se estorban. Se separan al menos dos veces su longitud.
- El terreno sube de potencial alrededor del electrodo: de ahí las tensiones de paso y de contacto. El anillo bajo la cimentación iguala el potencial del suelo de la casa y reduce la de contacto a la mitad.
- La tierra de las masas de una instalación se separa de la de protección del centro de transformación: 15 m o `D = ρ·Id/(2πU)`.
- La medida por caída de potencial pone la sonda al 62 % de la distancia al electrodo auxiliar, abriendo el puente de medida. Es trabajo de una empresa instaladora.
- Vivienda de referencia: anillo de cobre desnudo de 35 mm² a 0,8 m, 40 m, ρ = 200 Ω·m, **RA = 10 Ω** (10,86 Ω con el modelo; 30 Ω en el verano más seco).

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué una toma de tierra se mide con el puente de medida abierto, y qué mediría el telurómetro con el puente cerrado en una vivienda con agua y gas por tuberías metálicas?</summary>

Con el puente cerrado, el electrodo está unido al borne principal de tierra y, a través de él, a los conductores de protección y a las uniones equipotenciales: las tuberías metálicas de agua y gas, enterradas en parte, y las masas de todos los aparatos. La corriente del telurómetro se repartiría entre el electrodo y todos esos caminos a tierra en paralelo, y la lectura sería la del conjunto, menor que la del electrodo y cambiante según el estado de las tuberías (que un día pueden sustituirse por plástico). Lo que se quiere conocer es el electrodo que la instalación controla, que es el único que el Reglamento admite como toma de tierra: la ITC-BT-18 (3.1) prohíbe usar las canalizaciones de otros servicios como electrodo.
</details>

<details class="ej" markdown="1">
<summary>2. Una caseta de riego en un terreno pedregoso de 1000 Ω·m necesita una tierra de 37 Ω como mucho. ¿Cuántas picas de 2 m, en línea y separadas 4 m, hacen falta? Usa el modelo de la sección «Con el ordenador».</summary>

Una pica sola tendría unos 480 Ω (cinco veces los 96 Ω en 200 Ω·m: la resistencia es proporcional a ρ). El paralelo ideal pediría 13 picas; con la influencia mutua, más:

```python
def picas_en_linea(n, separacion=4.0, rho=1000):
    trozos = [t for k in range(n) for t in pica(k * separacion, 0)]
    return tierra(trozos, rho)[0]

n = 1
while picas_en_linea(n) > 37:
    n += 1
print(n, round(picas_en_linea(n), 1))  # => 19 35.5
```

Hacen falta 19 picas (35,5 Ω) en una fila de 72 m. Es la señal de que en ese terreno las picas cortas no son la solución: o picas mucho más largas, si el subsuelo es más húmedo (lo dirá una medida de Wenner con separaciones grandes), o un conductor horizontal largo, o mejorar el terreno alrededor de los electrodos. Y, sobre todo, es la razón por la que en una instalación TT con diferencial de 30 mA basta con mucho menos (hasta 1667 Ω); los 37 Ω son un objetivo práctico de la GUÍA-BT-26 para edificios, no un límite de la ITC-BT-24.
</details>

<details class="ej" markdown="1">
<summary>3. En la reforma de un piso antiguo, un asistente de IA propone: «Como el edificio no tiene tierra, conecta el conductor de protección a la tubería de cobre del agua, que está enterrada y hace de pica». ¿Qué le contestarías?</summary>

Que el Reglamento lo prohíbe expresamente: la ITC-BT-18 (3.1) dice que las canalizaciones metálicas de otros servicios (agua, líquidos o gases inflamables, calefacción central) no deben utilizarse como tomas de tierra, por razones de seguridad. La razón técnica es doble. La tubería no es un electrodo que la instalación controle: cualquier reparación con un tramo de plástico la deja sin tierra sin que nadie lo sepa, y una corriente de defecto pondría en tensión toda la red de agua del edificio, con los vecinos tocando grifos. Lo correcto es que una empresa instaladora conecte la vivienda a la tierra del edificio si existe (las tuberías sí se unen a ella con conexiones equipotenciales, que es otra cosa: igualan potenciales, no sirven de electrodo) o, si no existe, que haga una toma de tierra propia según la GUÍA-BT-26, que en rehabilitación admite electrodos en patios o jardines.
</details>
